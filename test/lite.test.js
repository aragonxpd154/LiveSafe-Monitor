'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const lite = require('../src/lite');
const config = require('../src/config');

const DV_720P60 = `	Active width: 1280
	Active height: 720
	Total width: 1650
	Total height: 750
	Frame format: progressive
	Polarities: +vsync +hsync
	Pixelclock: 74250000 Hz (60.00 frames per second)
	Horizontal frontporch: 110
	Horizontal sync: 40
	Horizontal backporch: 220
	Vertical frontporch: 5
	Vertical sync: 5
	Vertical backporch: 20
	Standards: CTA-861
	Flags: framerate can be reduced by 1/1.001
`;

test('lê o formato do HDMI (query-dv-timings) mesmo sem a linha "Frames per second"', () => {
  const t = lite.parseDvTimings(DV_720P60);
  assert.deepStrictEqual(t, { width: 1280, height: 720, fps: 60, interlaced: false, pixelclock: 74250000 });
  assert.strictEqual(lite.timingsProblem(t), null);
  assert.strictEqual(lite.parseDvTimings('VIDIOC_QUERY_DV_TIMINGS: failed: Link has been severed'), null);
});

test('recusa sem sinal, entrelaçado e acima do limite das 2 vias CSI do Pi 4', () => {
  assert.match(lite.timingsProblem(null), /sem sinal/);
  assert.match(lite.timingsProblem({ width: 1920, height: 1080, fps: 30, interlaced: true, pixelclock: 74250000 }), /entrelaçado/);
  assert.match(lite.timingsProblem({ width: 1920, height: 1080, fps: 60, interlaced: false, pixelclock: 148500000 }), /limite/);
  assert.strictEqual(lite.timingsProblem({ width: 1920, height: 1080, fps: 30, interlaced: false, pixelclock: 74250000 }), null);
});

test('LEDs de painel seguem o estado dos canais', () => {
  const ok = { overall: 'ok', stream: { ready: true } };
  assert.deepStrictEqual(lite.ledState([ok]), { ok: 'on', alarm: 'off', stream: 'on' });
  assert.deepStrictEqual(lite.ledState([ok, { overall: 'alarm', stream: { ready: false } }]), { ok: 'off', alarm: 'on', stream: 'on' });
  assert.deepStrictEqual(lite.ledState([{ overall: 'warn', stream: null }]), { ok: 'off', alarm: 'blink', stream: 'off' });
  assert.deepStrictEqual(lite.ledState([{ overall: 'starting', stream: { ready: false } }]), { ok: 'blink', alarm: 'off', stream: 'blink' });
  assert.deepStrictEqual(lite.ledState([]), { ok: 'blink', alarm: 'off', stream: 'off' });
});

test('painel escreve nos LEDs do kernel só quando o estado muda', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'leds-'));
  for (const l of Object.values(lite.LED_LABEL)) {
    fs.mkdirSync(path.join(root, l));
    fs.writeFileSync(path.join(root, l, 'brightness'), '0');
    fs.writeFileSync(path.join(root, l, 'trigger'), 'none');
  }
  const p = new lite.Panel({ ledsRoot: root });
  p.update([{ overall: 'alarm', stream: { ready: true } }]);
  const rd = (l, f) => fs.readFileSync(path.join(root, lite.LED_LABEL[l], f), 'utf8');
  assert.strictEqual(rd('alarm', 'brightness'), '1');
  assert.strictEqual(rd('ok', 'brightness'), '0');
  assert.strictEqual(rd('stream', 'brightness'), '1');
  fs.writeFileSync(path.join(root, lite.LED_LABEL.alarm, 'brightness'), 'x');
  p.update([{ overall: 'alarm', stream: { ready: true } }]);
  assert.strictEqual(rd('alarm', 'brightness'), 'x', 'sem mudança de estado, nada é reescrito');
  p.update([{ overall: 'warn', stream: { ready: true } }]);
  assert.strictEqual(rd('alarm', 'trigger'), 'timer');
  fs.rmSync(root, { recursive: true });
});

test('acha o TC358743 no unicam e a ventoinha do kernel', () => {
  const sys = fs.mkdtempSync(path.join(os.tmpdir(), 'sys-'));
  assert.strictEqual(lite.tc358743Device(sys), null);
  assert.strictEqual(lite.fanState(sys), null);
  fs.mkdirSync(path.join(sys, 'bus/i2c/drivers/tc358743/10-000f'), { recursive: true });
  for (const [n, name] of [['video0', 'unicam-image'], ['video1', 'unicam-embedded'], ['video10', 'bcm2835-codec-decode']]) {
    fs.mkdirSync(path.join(sys, 'class/video4linux', n), { recursive: true });
    fs.writeFileSync(path.join(sys, 'class/video4linux', n, 'name'), name + '\n');
  }
  assert.strictEqual(lite.tc358743Device(sys), '/dev/video0');
  fs.mkdirSync(path.join(sys, 'class/thermal/cooling_device0'), { recursive: true });
  fs.writeFileSync(path.join(sys, 'class/thermal/cooling_device0/type'), 'gpio-fan\n');
  fs.writeFileSync(path.join(sys, 'class/thermal/cooling_device0/cur_state'), '1\n');
  assert.strictEqual(lite.fanState(sys), true);
  fs.rmSync(sys, { recursive: true });
});

test('canal "capture": "tc358743" monta a entrada do ffmpeg sozinho', () => {
  const cfg = config.fromObject({ channels: [{ id: 'hdmi', capture: 'tc358743' }] });
  const ch = cfg.channels[0];
  assert.strictEqual(ch.device, '/dev/video0');
  assert.deepStrictEqual(ch.inputArgs.slice(0, 8), ['-thread_queue_size', '1024', '-f', 'v4l2', '-input_format', 'uyvy422', '-i', '/dev/video0']);
  assert.ok(ch.inputArgs.includes('hw:CARD=tc358743,DEV=0'));
  assert.strictEqual(ch.audioStream, '1:a:0');
  const mudo = config.fromObject({ channels: [{ capture: 'tc358743', audioDevice: null }] }).channels[0];
  assert.strictEqual(mudo.audio, false);
  assert.ok(!mudo.inputArgs.includes('alsa'));
  assert.throws(() => config.fromObject({ channels: [{ capture: 'outra' }] }), /tc358743/);
  assert.throws(() => config.fromObject({ channels: [{ capture: 'tc358743', device: '/etc/passwd' }] }), /device/);
});

test('o EDID da Lite tem 2 blocos com soma correta e anuncia 720p60 como preferido', () => {
  const hex = fs.readFileSync(lite.EDID_FILE, 'utf8').trim().split(/\s+/).map((h) => parseInt(h, 16));
  assert.strictEqual(hex.length, 256);
  for (const b of [0, 128]) assert.strictEqual(hex.slice(b, b + 128).reduce((a, x) => a + x, 0) % 256, 0);
  const dtd = hex.slice(54, 72);
  assert.strictEqual(dtd[0] | (dtd[1] << 8), 7425); // 74,25 MHz
  assert.strictEqual(dtd[2] | ((dtd[4] >> 4) << 8), 1280);
  assert.strictEqual(dtd[5] | ((dtd[7] >> 4) << 8), 720);
});
