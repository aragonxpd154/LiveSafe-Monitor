'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const encoder = require('../src/encoder');
const config = require('../src/config');
const { Channel } = require('../src/channel');

const SPS = Buffer.from([0x47, 0x41, 0x00, 0x10, 0x00, 0x00, 0x01, 0xe0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01, 0x09, 0xf0, 0x00, 0x00, 0x00, 0x01, 0x67, 0x64, 0x00, 0x1f]);
const SEM = Buffer.from([0x47, 0x41, 0x00, 0x10, 0x00, 0x00, 0x01, 0xe0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01, 0x09, 0xf0, 0x00, 0x00, 0x00, 0x01, 0x65, 0x88, 0x84, 0x00]);

test('acha o SPS (NAL 7) no transport stream e ignora PES e IDR', () => {
  assert.strictEqual(encoder.hasSps(SPS), true);
  assert.strictEqual(encoder.hasSps(SEM), false);
  assert.strictEqual(encoder.hasSps(Buffer.from([0, 0, 1, 0xe0, 0, 0, 1, 0xc0])), false);
});

test('o shim do SPS só entra no ffmpeg do encoder por hardware num Pi', () => {
  const env = encoder.spawnEnv('libx264', { PATH: '/bin' });
  assert.strictEqual(env.LD_PRELOAD, undefined);
  if (process.arch === 'arm64' || process.arch === 'arm') {
    assert.match(encoder.spawnEnv('h264_v4l2m2m', {}).LD_PRELOAD || '', /sps-repetido-arm/);
  } else {
    assert.strictEqual(encoder.spawnEnv('h264_v4l2m2m', {}).LD_PRELOAD, undefined);
  }
  assert.ok(fs.existsSync(path.join(__dirname, '..', 'deploy', 'pi', 'sps-repetido-arm64.so')));
  assert.ok(fs.existsSync(path.join(__dirname, '..', 'deploy', 'pi', 'sps-repetido-armhf.so')));
});

function canal(dir, enc) {
  const cfg = config.fromObject({ channels: [{ id: 'rx', inputArgs: ['-f', 'lavfi', '-i', 'testsrc2'] }] }).channels[0];
  const ch = new Channel(cfg, { encoder: enc, streamDir: dir });
  let killed = 0;
  ch.kill = () => killed++;
  return { ch, killed: () => killed };
}

function segmentos(dir, bufs) {
  fs.mkdirSync(dir, { recursive: true });
  const names = bufs.map((b, i) => {
    fs.writeFileSync(path.join(dir, `seg_${1000 + i}.ts`), b);
    return `seg_${1000 + i}.ts`;
  });
  fs.writeFileSync(path.join(dir, 'index.m3u8'), `#EXTM3U\n${names.map((n) => `#EXTINF:1.0,\n${n}`).join('\n')}\n`);
}

test('hardware sem SPS/PPS nos segmentos: o canal passa o stream para o libx264', () => {
  const base = fs.mkdtempSync(path.join(os.tmpdir(), 'hls-'));
  const { ch, killed } = canal(base, 'h264_v4l2m2m');
  const notices = [];
  ch.on('notice', (n) => notices.push(n));
  segmentos(ch.streamDir, [SPS]);
  ch.checkSps(); // guarda o 1º segmento, que sempre tem SPS
  segmentos(ch.streamDir, [SPS, SEM, SEM]);
  ch.checkSps();
  assert.strictEqual(ch.encoder, 'libx264');
  assert.strictEqual(ch.streamWidth, ch.cfg.stream.softwareMaxWidth);
  assert.strictEqual(killed(), 1);
  assert.strictEqual(notices.length, 1);
  assert.deepStrictEqual(encoder.resolve('/caminho/que/nao/existe', 'h264_v4l2m2m'), null); // marcado como inútil
  fs.rmSync(base, { recursive: true });
});

test('segmentos com SPS/PPS: o encoder continua o mesmo', () => {
  const base = fs.mkdtempSync(path.join(os.tmpdir(), 'hls-'));
  const { ch, killed } = canal(base, 'libx264');
  segmentos(ch.streamDir, [SPS]);
  ch.checkSps();
  segmentos(ch.streamDir, [SPS, SPS, SPS]);
  ch.checkSps();
  assert.strictEqual(ch.encoder, 'libx264');
  assert.strictEqual(ch.spsChecked, true);
  assert.strictEqual(killed(), 0);
  fs.rmSync(base, { recursive: true });
});

test('ffmpeg caindo logo depois de começar, com a entrada normal: passa o stream para libx264', () => {
  const base = fs.mkdtempSync(path.join(os.tmpdir(), 'hls-'));
  const { ch } = canal(base, 'h264_v4l2m2m');
  ch.firstDataAt = Date.now();
  assert.strictEqual(ch.hardwareStreamFailed(234, 3000), false); // 1ª queda: ainda tenta o hardware
  assert.strictEqual(ch.encoder, 'h264_v4l2m2m');
  assert.strictEqual(ch.hardwareStreamFailed(234, 3000), true);
  assert.strictEqual(ch.encoder, 'libx264');
  fs.rmSync(base, { recursive: true });
});

test('sem dados da entrada (placa fora, sem sinal), a culpa não é do encoder', () => {
  const base = fs.mkdtempSync(path.join(os.tmpdir(), 'hls-'));
  const { ch } = canal(base, 'h264_v4l2m2m');
  ch.firstDataAt = 0;
  for (let i = 0; i < 4; i++) assert.strictEqual(ch.hardwareStreamFailed(240, 2000), false);
  assert.strictEqual(ch.encoder, 'h264_v4l2m2m');
  fs.rmSync(base, { recursive: true });
});
