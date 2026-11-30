'use strict';
const fs = require('fs');
const path = require('path');
const { execFile } = require('child_process');
const { logger } = require('./log');

// Suporte à placa LiveSafe Lite (HAT do Raspberry Pi 4):
//  - captura HDMI pelo módulo TC358743 (HDMI -> CSI-2) ligado no conector CAMERA do Pi;
//  - LEDs de painel OK / ALARME / STREAMING nos GPIO 5 / 6 / 13;
//  - ventoinha no GPIO 17, ligada pelo próprio kernel (dtoverlay=gpio-fan), só lida aqui.
// A preparação do Pi (config.txt, cmdline.txt, udev) é feita por deploy/lite/configurar-lite.sh.

const log = logger('lite');
const EDID_FILE = path.join(__dirname, '..', 'deploy', 'lite', 'edid-livesafe-lite.txt');
const LED_GPIO = { ok: 5, alarm: 6, stream: 13 };
const LED_LABEL = { ok: 'livesafe-ok', alarm: 'livesafe-alarme', stream: 'livesafe-stream' };

function run(cmd, args, timeout = 8000) {
  return new Promise((resolve) => {
    execFile(cmd, args, { timeout, encoding: 'utf8' }, (err, stdout, stderr) =>
      resolve({ ok: !err, code: err ? err.code : 0, out: stdout || '', err: (stderr || (err && err.message) || '').trim() })
    );
  });
}

function read(file) {
  try {
    return fs.readFileSync(file, 'utf8').trim();
  } catch (e) {
    return null;
  }
}

// ---------------------------------------------------------------- captura TC358743

// O driver tc358743 está carregado e ligado a um dispositivo I2C?
function tc358743Present(sysRoot = '/sys') {
  try {
    return fs.readdirSync(path.join(sysRoot, 'bus/i2c/drivers/tc358743')).some((n) => /^\d+-[0-9a-f]{4}$/.test(n));
  } catch (e) {
    return false;
  }
}

// Nó /dev/videoN do unicam que recebe o TC358743 (no Pi 4 costuma ser /dev/video0).
function tc358743Device(sysRoot = '/sys') {
  if (!tc358743Present(sysRoot)) return null;
  const base = path.join(sysRoot, 'class/video4linux');
  let names = [];
  try {
    names = fs.readdirSync(base).filter((n) => /^video\d+$/.test(n));
  } catch (e) {
    return null;
  }
  names.sort((a, b) => Number(a.slice(5)) - Number(b.slice(5)));
  const n = names.find((x) => /unicam/i.test(read(path.join(base, x, 'name')) || ''));
  return n ? `/dev/${n}` : null;
}

// Interpreta a saída de `v4l2-ctl --query-dv-timings`.
function parseDvTimings(text) {
  const get = (re) => {
    const m = text.match(re);
    return m ? m[1] : null;
  };
  const width = Number(get(/Active width:\s*(\d+)/));
  const height = Number(get(/Active height:\s*(\d+)/));
  if (!width || !height) return null;
  let fps = Number(get(/Frames per second:\s*([\d.]+)/));
  if (!fps) {
    const clk = Number(get(/Pixelclock:\s*(\d+)\s*Hz/));
    const tw = Number(get(/Total width:\s*(\d+)/));
    const th = Number(get(/Total height:\s*(\d+)/));
    fps = clk && tw && th ? clk / (tw * th) : 0;
  }
  return {
    width,
    height,
    fps: Math.round(fps * 100) / 100,
    interlaced: /Interlaced:\s*true/i.test(text),
    pixelclock: Number(get(/Pixelclock:\s*(\d+)/)) || null,
  };
}

// Limite do Pi 4 com o TC358743 em 2 vias CSI-2: até 74,25 MHz de pixel (720p60 ou 1080p30).
function timingsProblem(t) {
  if (!t) return 'HDMI sem sinal no TC358743 (confira o cabo e se o conversor está ligado)';
  if (t.interlaced) return `o conversor está mandando ${t.height}i (entrelaçado); ajuste a saída dele para 720p ou 1080p30`;
  if (t.pixelclock && t.pixelclock > 75000000) {
    return `${t.width}x${t.height} a ${t.fps} q/s passa do limite do Pi 4 (2 vias CSI); ajuste o conversor para 720p ou 1080p30`;
  }
  return null;
}

const edidLoaded = new Set();

// Antes de cada início do ffmpeg: carrega o EDID (uma vez por dispositivo), lê o formato que está chegando
// pelo HDMI e configura o unicam com ele. Mudou a resolução na fonte -> o ffmpeg cai, o canal reinicia e
// isto roda de novo. Com { apply: false } só lê o formato (não mexe no unicam, que pode estar em uso).
async function prepareCapture(device = '/dev/video0', opts = {}) {
  const edid = opts.edidFile || EDID_FILE;
  if (!edidLoaded.has(device)) {
    const r = await run('v4l2-ctl', ['-d', device, `--set-edid=pad=0,file=${edid}`, '--fix-edid-checksums']);
    if (!r.ok) {
      const missing = /ENOENT/.test(r.err) || r.code === 'ENOENT';
      return { ok: false, error: missing ? 'v4l2-ctl não encontrado: sudo apt install v4l-utils' : `não foi possível gravar o EDID no TC358743: ${r.err}` };
    }
    edidLoaded.add(device);
    log.info(`EDID da LiveSafe Lite carregado em ${device}`);
    // O conversor relê o EDID e refaz a negociação HDMI.
    await new Promise((res) => setTimeout(res, opts.settleMs === undefined ? 2500 : opts.settleMs));
  }
  const q = await run('v4l2-ctl', ['-d', device, '--query-dv-timings']);
  const t = q.ok ? parseDvTimings(q.out) : null;
  const problem = timingsProblem(t);
  if (problem) return { ok: false, error: problem, timings: t };
  if (opts.apply === false) return { ok: true, timings: t };
  const s = await run('v4l2-ctl', ['-d', device, '--set-dv-bt-timings', 'query']);
  if (!s.ok) return { ok: false, error: `não foi possível aplicar o formato HDMI: ${s.err}`, timings: t };
  const f = await run('v4l2-ctl', ['-d', device, `--set-fmt-video=width=${t.width},height=${t.height},pixelformat=UYVY`]);
  if (!f.ok) return { ok: false, error: `não foi possível configurar o unicam: ${f.err}`, timings: t };
  return { ok: true, timings: t };
}

// Argumentos de entrada do ffmpeg para um canal "capture": "tc358743".
function inputArgs(device, audioDevice) {
  const args = ['-thread_queue_size', '1024', '-f', 'v4l2', '-input_format', 'uyvy422', '-i', device];
  if (audioDevice) args.push('-thread_queue_size', '1024', '-f', 'alsa', '-channels', '2', '-sample_rate', '48000', '-i', audioDevice);
  return args;
}

// ---------------------------------------------------------------- LEDs de painel

// Estado de cada LED a partir do status dos canais locais: 'on' | 'off' | 'blink'.
//   OK (verde):         aceso com todos os canais normais; piscando enquanto algum inicia ou sem canais
//   ALARME (vermelho):  aceso com qualquer alarme ativo; piscando com alarme prestes a disparar
//   STREAMING (amarelo): aceso com o vídeo ao vivo saindo; piscando enquanto o stream sobe
function ledState(statuses) {
  const list = statuses || [];
  const overall = list.map((s) => s.overall);
  const ok = !list.length ? 'blink' : overall.every((o) => o === 'ok') ? 'on' : overall.some((o) => o === 'starting') && !overall.some((o) => o === 'alarm' || o === 'warn') ? 'blink' : 'off';
  const alarm = overall.includes('alarm') ? 'on' : overall.includes('warn') ? 'blink' : 'off';
  const streams = list.map((s) => s.stream).filter(Boolean);
  const stream = !streams.length ? 'off' : streams.some((s) => s.ready) ? 'on' : 'blink';
  return { ok, alarm, stream };
}

class Panel {
  constructor(opts = {}) {
    this.root = opts.ledsRoot || '/sys/class/leds';
    this.gpio = { ...LED_GPIO, ...(opts.gpio || {}) };
    this.label = { ...LED_LABEL, ...(opts.labels || {}) };
    this.last = {};
    this.mode = null;
    this.warned = false;
  }

  backend() {
    if (this.mode) return this.mode;
    const all = Object.values(this.label).every((l) => fs.existsSync(path.join(this.root, l, 'brightness')));
    this.mode = all ? 'sysfs' : 'pinctrl';
    log.info(all ? `LEDs pelo kernel (${this.root}/livesafe-*)` : 'LEDs pelo pinctrl (sem dtoverlay=gpio-led)');
    return this.mode;
  }

  writeSysfs(name, state) {
    const dir = path.join(this.root, this.label[name]);
    if (state === 'blink') {
      fs.writeFileSync(path.join(dir, 'trigger'), 'timer');
      try {
        fs.writeFileSync(path.join(dir, 'delay_on'), '500');
        fs.writeFileSync(path.join(dir, 'delay_off'), '500');
      } catch (e) {}
    } else {
      fs.writeFileSync(path.join(dir, 'trigger'), 'none');
      fs.writeFileSync(path.join(dir, 'brightness'), state === 'on' ? '1' : '0');
    }
  }

  writePinctrl(name, state, phase) {
    const on = state === 'on' || (state === 'blink' && phase);
    execFile('pinctrl', ['set', String(this.gpio[name]), 'op', on ? 'dh' : 'dl'], { timeout: 3000 }, (err) => {
      if (err && !this.warned) {
        this.warned = true;
        log.warn(`não foi possível acionar os LEDs (${err.message}). Rode deploy/lite/configurar-lite.sh`);
      }
    });
  }

  update(statuses, now = Date.now()) {
    const want = ledState(statuses);
    const mode = this.backend();
    const phase = Math.floor(now / 500) % 2 === 0;
    for (const name of Object.keys(want)) {
      const st = want[name];
      if (mode === 'sysfs') {
        if (this.last[name] === st) continue;
        try {
          this.writeSysfs(name, st);
          this.last[name] = st;
        } catch (e) {
          if (!this.warned) {
            this.warned = true;
            log.warn(`não foi possível escrever no LED ${this.label[name]}: ${e.message}`);
          }
        }
      } else {
        const key = st === 'blink' ? `blink${phase}` : st;
        if (this.last[name] === key) continue;
        this.last[name] = key;
        this.writePinctrl(name, st, phase);
      }
    }
    return want;
  }

  off() {
    this.update([{ overall: 'off', stream: null }]);
  }
}

// ---------------------------------------------------------------- ventoinha

// Estado da ventoinha controlada pelo kernel (dtoverlay=gpio-fan): true, false ou null (não há).
function fanState(sysRoot = '/sys') {
  const base = path.join(sysRoot, 'class/thermal');
  let names = [];
  try {
    names = fs.readdirSync(base).filter((n) => /^cooling_device\d+$/.test(n));
  } catch (e) {
    return null;
  }
  for (const n of names) {
    if (/gpio-fan/i.test(read(path.join(base, n, 'type')) || '')) {
      const v = Number(read(path.join(base, n, 'cur_state')));
      return Number.isFinite(v) ? v > 0 : null;
    }
  }
  return null;
}

// Liga o painel da Lite quando ela está presente (ou quando "lite.enabled" é true no config.json).
function createPanel(cfg = {}) {
  const enabled = cfg.enabled === true || (cfg.enabled !== false && (tc358743Present() || fs.existsSync(path.join('/sys/class/leds', LED_LABEL.ok))));
  return enabled ? new Panel(cfg) : null;
}

module.exports = {
  EDID_FILE,
  LED_GPIO,
  LED_LABEL,
  tc358743Present,
  tc358743Device,
  parseDvTimings,
  timingsProblem,
  prepareCapture,
  inputArgs,
  ledState,
  Panel,
  fanState,
  createPanel,
};
