#!/bin/sh
# Refaz as imagens do README (rodar de dentro desta pasta, depois de: python3 cenas.py).
# Precisa de three.js aqui (npm install three@0.160.0) e do playwright (local ou global com NODE_PATH).
set -e
O=../imagens
node fotografar.mjs cenas/caixa-fechada.glb $O/caixa-frente.png -150,215,150,80,39,14
node fotografar.mjs cenas/caixa-fechada.glb $O/caixa-traseira.png 330,-150,150,80,39,14
node fotografar.mjs cenas/caixa-aberta.glb $O/caixa-aberta.png -60,200,260,85,39,5
node fotografar.mjs cenas/caixa-explodida.glb $O/caixa-explodida.png -140,230,250,82,39,35
node fotografar.mjs cenas/caixa-fechada.glb $O/caixa-fundo.png 60,140,-230,80,39,0
node fotografar.mjs cenas/tampa-por-dentro.glb $O/tampa-por-dentro.png 60,-120,-160,80,39,38
