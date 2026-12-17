'use strict';
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');
const { logger } = require('./log');

const log = logger('encoder');

// Escolhe o encoder H.264 do stream ao vivo.
// No Raspberry Pi 4 o encoder por hardware (h264_v4l2m2m) praticamente não
// gasta CPU; se ele não estiver disponível (Pi 5, PC, VM), cai para o libx264
// em modo leve. O teste real (codificar 1 s) evita confiar só na lista de codecs.
function probe(ffmpegPath, name) {
  const args = ['-hide_banner', '-loglevel', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=640x360:rate=25', '-t', '1', '-pix_fmt', 'yuv420p', '-c:v', name];
  if (name === 'h264_v4l2m2m') args.push('-b:v', '1M');
  if (name === 'libx264') args.push('-preset', 'ultrafast');
  args.push('-f', 'null', '-');
  const r = spawnSync(ffmpegPath, args, { encoding: 'utf8', timeout: 15000 });
  return r.status === 0;
}

// Encoders que já se mostraram inúteis para o ao vivo nesta execução (ex.: hardware sem SPS/PPS).
const broken = new Set();

function resolve(ffmpegPath, wanted) {
  const order = (wanted && wanted !== 'auto' ? [wanted] : ['h264_v4l2m2m', 'libx264']).filter((n) => !broken.has(n));
  for (const name of order) {
    if (probe(ffmpegPath, name)) {
      log.info(`stream ao vivo usando ${name}${name === 'h264_v4l2m2m' ? ' (hardware)' : ' (software)'}`);
      return name;
    }
    log.info(`${name} indisponível`);
  }
  log.warn('nenhum encoder H.264 funcionou; stream ao vivo desativado (a monitoração continua)');
  return null;
}

// Argumentos de codificação de vídeo para um encoder já escolhido.
function videoArgs(encoder, s) {
  const gop = String(Math.max(1, Math.round(s.fps * s.segmentSeconds)));
  const common = ['-g', gop, '-keyint_min', gop, '-force_key_frames', `expr:gte(t,n_forced*${s.segmentSeconds})`];
  if (encoder === 'h264_v4l2m2m') {
    return ['-c:v', 'h264_v4l2m2m', '-b:v', s.bitrate, '-maxrate', s.bitrate, '-bufsize', s.bitrate, ...common];
  }
  return ['-c:v', 'libx264', '-preset', s.preset, '-tune', 'zerolatency', '-profile:v', 'main', '-b:v', s.bitrate, '-maxrate', s.bitrate, '-bufsize', s.bitrate, '-sc_threshold', '0', ...common];
}

// O encoder do Pi (bcm2835-codec) não repete o SPS/PPS e o ffmpeg não liga isso: só o 1º segmento HLS
// teria SPS/PPS e o navegador que entra no ao vivo não monta o vídeo. deploy/pi/sps-repetido.c corrige
// isso dentro do ffmpeg (LD_PRELOAD); o canal confere os segmentos e cai para o libx264 se não bastar.
function spsShim(arch = process.arch) {
  const name = arch === 'arm64' ? 'sps-repetido-arm64.so' : arch === 'arm' ? 'sps-repetido-armhf.so' : null;
  if (!name) return null;
  const file = path.join(__dirname, '..', 'deploy', 'pi', name);
  return fs.existsSync(file) ? file : null;
}

// Ambiente do ffmpeg para um encoder.
function spawnEnv(encoder, base = process.env) {
  const shim = encoder === 'h264_v4l2m2m' ? spsShim() : null;
  if (!shim) return base;
  return { ...base, LD_PRELOAD: base.LD_PRELOAD ? `${shim}:${base.LD_PRELOAD}` : shim };
}

// Algum SPS (NAL tipo 7 depois de código de início) num pedaço de transport stream.
function hasSps(buf) {
  for (let i = 0; i + 3 < buf.length; i++) {
    if (buf[i] === 0 && buf[i + 1] === 0 && buf[i + 2] === 1) {
      const h = buf[i + 3];
      if ((h & 0x80) === 0 && (h & 0x1f) === 7) return true;
    }
  }
  return false;
}

function markBroken(name) {
  broken.add(name);
}

module.exports = { resolve, videoArgs, spsShim, spawnEnv, hasSps, markBroken };
