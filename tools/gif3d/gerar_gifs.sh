#!/bin/sh
# Gera os GIFs 3D do README (docs/imagens/readme/). Rodar de dentro desta pasta.
# Precisa: node com playwright e three@0.160.0 em ./node_modules, python3 com Pillow, numpy e OpenCV, e ffmpeg.
# A cena da caixa sai de hardware/caixa-impressao-3d/render (python3 cenas.py).
set -e
SAIDA=../../docs/imagens/readme
TMP=${TMPDIR:-/tmp}/livesafe-gif
mkdir -p "$SAIDA"
rm -rf "$TMP"
node girar.mjs ../../hardware/caixa-impressao-3d/render/cenas/caixa-animacao.glb "$TMP/caixa" 96 "w=1600&h=900&tampa=55&led=1&elev=24&zoom=1.02&dx=0.1&dy=0.05"
node girar.mjs ../../docs/3d/modelos/livesafe-placa.glb "$TMP/placa" 84 "w=1600&h=900&elev=30&zoom=1.2&dx=0.08&dy=0.05"
node girar.mjs ../../docs/3d/modelos/livesafe-lite.glb "$TMP/lite" 84 "w=1600&h=900&elev=30&zoom=1.1&dx=0.08&dy=0.05"
python3 montar_gif.py "$TMP/caixa" "$SAIDA/caixa-3d.gif" "Caixa para impressora 3D" "Raspberry Pi 4 + conversor HDMI USB" "163 × 98 × 40 mm|PETG sem suporte|ventoinha 40 mm"
python3 montar_gif.py "$TMP/placa" "$SAIDA/placa-3d.gif" "Placa completa" "Compute Module 4 · RF ISDB-Tb, HDMI e ASI" "160 × 100 mm|4 camadas|JLCPCB"
python3 montar_gif.py "$TMP/lite" "$SAIDA/lite-3d.gif" "Lite" "HAT do Raspberry Pi 4 · HDMI interno" "65 × 56,5 mm|2 camadas|só furo passante"
python3 banner.py "$TMP/caixa/q022.png" "$SAIDA/banner.png"
