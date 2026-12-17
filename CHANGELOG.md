# Changelog — LiveSafe

## Caixa para impressora 3D

### 2.0 (2026-12-17)

- Frente: chave gangorra KCD1-101 (LIGA), LED de ligado de 5 mm e USB-C fêmea de painel com travas de pressão
  (parede afinada para 1,6 mm em volta do recorte).
- Traseira: entrada DC IN em jack P4 de painel, ao lado do HDMI faceado e do keystone RJ45.
- Berço com abraçadeiras para a placa de alimentação (ex.: módulo buck LM2596) ao lado do Pi; caixa passa a
  163 × 98 × 40 mm. O Pi é alimentado pelos pinos 2, 4 e 6 do GPIO, depois da chave.
- Gravações só com o nome LiveSafe (tampa, fundo e traseira).

### 1.0 (2026-12-17)

- Caixa para Raspberry Pi 4 + conversor HDMI USB (MS2109) espetado, HDMI faceado na traseira, keystone RJ45,
  ventoinha de 40 mm na tampa, impressão sem suporte em mesa de 220 × 220 mm. Gerada por código
  (`gerar_caixa.py`, manifold3d) com conferência de interferência e imagens renderizadas.

## LiveSafe Lite

### 1.0 (2026-11-30) — primeira revisão, não fabricada

- HAT do Raspberry Pi 4 (65 × 56,5 mm, 2 camadas), **só componentes de furo passante** de loja brasileira.
- Entrada de 12 V com fusível 5×20, 1N5822 contra inversão e TVS P6KE18A; LM2576T-5.0 (5 V / 3 A) deitado e
  aparafusado na placa, alimentando o Pi pelos pinos 2 e 4 através de um PTC de 3 A.
- Captura HDMI por módulo pronto TC358743 com áudio I2S (ex.: Geekworm C790) no conector CAMERA; áudio I2S no J3.
- LEDs de painel (energia, OK, alarme, streaming) e ventoinha de 12 V chaveada por BC337 no GPIO 17.
- Esquemático de 3 folhas e PCB gerados por código (`designs_lite.py`, `pcbgen_lite.py`); netlist conferida e
  **DRC limpo: 0 erros, 0 ligações pendentes**. Gerber, lista de compras, PDFs, STEP e imagens 3D.

## Placa LiveSafe

### 1.0 (2026-11-23) — primeira revisão, não fabricada

- Arquitetura: Raspberry Pi CM4 + TC358743 (HDMI → CSI-2) + Si2141/Si2183-B60 (ISDB-Tb) + GS2961A (ASI) + 2× FX2LP + hub USB2514B.
- Pinagens do Si2183, Si2141 e GS2961A conferidas nos datasheets (`tools/pinagens.py`).
- Esquemático hierárquico de 9 folhas gerado por código, netlist conferida pelo KiCad.
- PCB 160 × 100 mm, 4 camadas JLC04161H-7628, planos de GND e alimentação, roteamento automático
  (Freerouting + roteador próprio `completar.py`); **DRC limpo: 0 erros, 0 ligações pendentes**.
- Planta revista para o roteamento: fileira de resistores do TS sob o Si2183, corredores livres, faixa livre em
  volta dos CIs de passo fino, cristal da FX2LP #1 à esquerda, 5 bolas de GND do centro do TC358743 ligadas no L1.
- Arquivos JLCPCB: Gerber, furação, BOM com código LCSC em todas as linhas, CPL, STEP, PDFs de conferência e
  `pecas-fora-da-jlcpcb.csv` (conectores de furo, TC358743 e indutor de 6,8 µH via Global Sourcing, CM4, bateria).
- Trocas por estoque na LCSC: fusível 2 A/24 V (SMD1812P200TF/24), ferrites BLM21AG102SN1D, 33 µF TDK 1206,
  16 pF FH 0402, LED amarelo 19-217/Y5C-AM1N1VY, 47 nF CL05B473KO5NNNC, cristal FC-12M 32.7680KA-A3.
- Pendências antes da produção: ver `docs/08-revisao-e-riscos.md`.

## Software

- **5.2.0 (2026-12-17)** — versão estável. Junta o software 5.1.2 (player ao vivo com o encoder por hardware do
  Pi) com a caixa para impressora 3D 2.0. README novo: faixa de topo, selos, atalhos e a seção "Hardware em 3D"
  com GIFs animados da caixa, da Placa LiveSafe e da LiveSafe Lite (`tools/gif3d/`). O workflow de release passa
  a anexar os pacotes também quando a release é criada pelo site do GitHub.
- **5.1.2 (2026-12-17)** — corrige a 5.1.1 no Raspberry Pi OS com ffmpeg 7: com o SPS/PPS repetido em buffer
  separado (o ffmpeg pede `HEADER_MODE_SEPARATE`), cada cabeçalho saía com o mesmo horário do quadro seguinte e o
  muxer HLS parava com "Conversion failed!" (código 234) poucos segundos depois de começar; a placa de captura
  parecia "desligar e ligar" a cada nova tentativa. O `sps-repetido` agora pede os cabeçalhos junto do quadro
  (`JOINED_WITH_1ST_FRAME`). Se o ffmpeg ainda cair duas vezes logo no início com a entrada normal, o stream passa
  sozinho para libx264. A detecção do ffmpeg no boot tem prazo maior e 3 tentativas.
- **5.1.1 (2026-12-17)** — o player ao vivo abre com o encoder por hardware do Raspberry Pi. O bcm2835-codec
  não repetia o SPS/PPS (`REPEAT_SEQ_HEADER` = 0) e o ffmpeg não liga isso nem preenche o extradata, então só o
  primeiro segmento HLS tinha SPS/PPS e o navegador ficava girando sem imagem. Agora `deploy/pi/sps-repetido.c`
  (LD_PRELOAD, só no ffmpeg do encoder por hardware) liga a repetição; o canal confere os segmentos e, se faltar
  SPS/PPS, passa o stream para libx264 sozinho e registra a ocorrência. O player avisa quando os segmentos chegam
  mas o vídeo não monta. README ganhou "Problemas comuns" (player e áudio em −∞ dBFS).
- **5.1.0 (2026-11-30)** — suporte à LiveSafe Lite: canal `"capture": "tc358743"` (EDID próprio limitado ao que
  o Pi 4 captura, leitura do formato do HDMI e reconfiguração a cada mudança de resolução), assistente acha o
  TC358743, LEDs de painel OK / ALARME / STREAMING, estado da ventoinha no painel, `deploy/lite/configurar-lite.sh`
  e pergunta no instalador.

- **5.0.1 / 5.0.0 (2026-11-02)** — reescrita: Pi de borda + servidor central, streaming HLS, instalador e
  assistente no navegador. Detalhes no histórico do README.
