# 09 — LiveSafe Lite (versão econômica, só furo passante)

A **LiveSafe Lite** é uma placa de expansão (formato HAT) que encaixa no GPIO de um Raspberry Pi 4 comum. Ela
recebe o vídeo do conversor/receptor de TV pelo **HDMI**, por um módulo de captura pronto ligado no conector
CAMERA do Pi. O LiveSafe Monitor analisa esse vídeo e gera o streaming como antes. Todos os componentes são de
**furo passante** e se encontram em loja de eletrônica comum no Brasil. A montagem é feita com ferro de solda.

<p align="center">
<img alt="LiveSafe Lite em 3D" src="imagens/3d/lite-3d.png" width="760">
</p>

| | Placa LiveSafe (completa) | **LiveSafe Lite** |
|---|---|---|
| Processador | Raspberry Pi CM4 na placa | Raspberry Pi 4 comum, embaixo da placa |
| Entradas | RF ISDB-Tb, HDMI e ASI | HDMI |
| Captura HDMI | TC358743 BGA na placa | módulo TC358743 pronto, no conector CAMERA |
| Placa | 4 camadas, 160 × 100 mm, SMD montado pela JLCPCB | 2 camadas, 65 × 56,5 mm, só furo passante |
| Extras | 4 relés, 4 entradas, RTC, USB | 4 LEDs de painel, ventoinha |
| Montagem | fábrica (SMD) + conectores à mão | toda à mão, em bancada |

## O que tem na placa

```
 12 V ──► F1 2,5 A T ──► D1 1N5822 ──┬──► LM2576T-5.0 ──► L1 100 µH ──┬──► F2 PTC 3 A ──► pinos 2 e 4 do GPIO (5 V do Pi)
 (J1)                   (inversão)   │      (U1)        D3 1N5822    │   C3 1000 µF
                          D2 P6KE18A ┘ C1 470 µF                     └──► LED de energia
                                     └──► ventoinha 12 V (J4) ◄── BC337 ◄── GPIO 17

 HDMI do conversor ──► módulo TC358743 ──► cabo flat de 15 vias (pelo rasgo) ──► conector CAMERA do Pi
                                       └─► I2S (SCK, WFS, SD, GND) ──► J3 ──► GPIO 18 / 19 / 20

 GPIO 5 / 6 / 13 ──► 330 Ω ──► LEDs OK (verde), ALARME (vermelho), STREAMING (amarelo)
```

Esquema completo: [`hardware/esquema-eletrico-lite.pdf`](../hardware/esquema-eletrico-lite.pdf) (3 folhas).

### Escolhas e cálculos

- **Entrada de 12 V (9 a 18 V).** O fusível de vidro 5×20 de 2,5 A retardado protege a fonte e a placa. O 1N5822
  em série bloqueia a inversão de polaridade (perde ~0,4 V). O TVS P6KE18A corta surtos da linha de 12 V do
  abrigo.
- **5 V / 3 A pelo LM2576T-5.0** (52 kHz). O Pi 4 com o módulo de captura e o encoder de hardware consome perto
  de 1 a 1,5 A. O LM2596T-5.0 (150 kHz) tem a mesma pinagem e serve no lugar. O regulador fica **deitado e
  aparafusado** (M3) sobre uma área de cobre de GND nas duas faces, ligada por 14 vias térmicas. Esse cobre faz o
  papel de dissipador. Passe pasta térmica entre a aba e a placa.
- **5 V para o Pi pelos pinos 2 e 4** do GPIO, através de um fusível rearmável (PTC) de 3 A. É o mesmo caminho
  usado pelas HATs de alimentação. **Não ligue a fonte USB-C do Pi junto com os 12 V.**
- **LEDs de 3 mm direto no GPIO** (3,3 V, 330 Ω, cerca de 4 mA cada). O LED de energia fica ligado nos 5 V (1 kΩ).
- **Ventoinha de 12 V** chaveada por um BC337 (470 Ω na base, 10 kΩ para o GND, 1N4148 de roda livre). Quem
  liga e desliga é o próprio Linux, pela temperatura do processador (`dtoverlay=gpio-fan`, liga a 60 °C).

## Mecânica

<p align="center">
<img alt="Topo" src="imagens/3d/lite-topo.png" width="420">
<img alt="Fundo" src="imagens/3d/lite-fundo.png" width="420">
</p>

- 65 × 56,5 mm, cantos com raio de 3 mm e furos M2,5 nas posições da HAT do Pi: (3,5; 3,5), (61,5; 3,5),
  (3,5; 53) e (61,5; 53) mm.
- O soquete fêmea 2×20 é soldado **embaixo** da placa. Com o soquete comum (8,5 mm), use espaçadores de 11 mm.
  Se o Pi tiver dissipador alto, use um soquete "stacking" (pinos longos) e espaçadores de 16 mm.
- O **rasgo de 18 × 2,5 mm** em (45; 45) mm deixa passar o cabo flat do módulo de captura até o conector CAMERA.
- Nenhum terminal de componente fica sobre os pinos do PoE do Pi 4 (canto de cima à direita).
- Os componentes mais altos são o indutor (~16 mm) e os capacitores eletrolíticos (~20 mm). Conte com uns 25 mm
  acima da placa na caixa.

## PCB

| Item | Valor |
|---|---|
| Camadas | 2 (1,6 mm, cobre de 1 oz), máscara verde, serigrafia branca, HASL |
| Trilhas | sinais 0,3 mm / folga 0,25 mm; alimentação 1,2 mm; GND 0,8 mm + planos de GND nas duas faces |
| Vias | 0,8 / 0,4 mm |
| Componentes | 31 (todos de furo passante) |
| Trilhas | 247 trechos, ~1 m no total, 16 vias (14 delas térmicas, sob o regulador) |
| DRC | **0 erros, 0 ligações pendentes** — `hardware/fabricacao/livesafe-lite/relatorio-drc.txt` |

As regras cabem em qualquer fabricante (JLCPCB, PCBWay e fabricantes nacionais). O único ponto apertado é a
passagem de trilhas entre os pinos do GPIO (0,3 mm com 0,25 mm de folga).

## Fabricar e comprar

1. **PCB:** envie `hardware/fabricacao/livesafe-lite/livesafe-lite-gerber.zip`. Configuração: 2 camadas,
   1,6 mm, HASL, 65 × 56,5 mm. Não há montagem SMD.
2. **Componentes:** [`lista-de-compras.csv`](../hardware/fabricacao/livesafe-lite/lista-de-compras.csv) traz
   cada item do jeito de pedir no balcão, com as equivalências aceitas e a lista do que fica fora da placa
   (módulo de captura, espaçadores, parafuso M3, ventoinha, fonte). A lista por referência, com posição e
   footprint, está em `lista-de-materiais.csv`.
3. **Módulo de captura:** TC358743 **com saída de áudio I2S** (por exemplo, o Geekworm C790). Um módulo sem I2S
   também funciona, mas captura só o vídeo.

Ordem de grandeza do custo (estimativa, conferir na compra): os componentes de furo passante custam algumas
dezenas de reais. A PCB sai por poucos dólares o lote de 5, mais o frete. Fora o Raspberry Pi, o item mais caro
é o módulo de captura.

## Montagem

Solde dos componentes mais baixos para os mais altos:

1. Resistores, 1N4148 (D8) e diodos 1N5822 (D1 e D3) e P6KE18A (D2). A **faixa do diodo** fica do lado do "K" na
   serigrafia.
2. Capacitores de disco, LEDs, BC337 (face plana como na serigrafia), PTC, barra 1×4 (J3) e conector da
   ventoinha (J4). Nos LEDs, o terminal longo (anodo) vai no furo redondo; o furo quadrado é o catodo.
3. Clipes do fusível, borne KRE (J1), capacitores eletrolíticos (o "+" da serigrafia é o terminal longo) e
   indutor.
4. **LM2576 deitado:** dobre os 5 terminais a 90° a cerca de 7 mm do corpo. Passe pasta térmica e aparafuse a
   aba com M3, porca e arruela. Só depois solde os terminais.
5. **Soquete 2×20 por baixo da placa.** Encaixe o soquete no GPIO do Pi para alinhar e solde por cima.

### Antes de ligar o Pi

1. Sem o Pi, ligue 12 V no J1 (fonte com limite de corrente em ~300 mA, se tiver). O LED de energia acende.
2. Meça entre os pinos 2 (5 V) e 6 (GND) do soquete: de **4,9 a 5,25 V**.
3. Desligue, encaixe o Pi com os espaçadores e ligue os 12 V. O Pi deve dar boot normalmente.

## Instalar o software

No instalador (`curl … | sudo bash`), responda **Sim** em "Este Pi usa a placa LiveSafe Lite?". Num Pi que já
tem o LiveSafe, rode:

```bash
sudo /opt/livesafe/deploy/lite/configurar-lite.sh
sudo reboot
```

O script grava um bloco marcado "LiveSafe Lite" no `/boot/firmware/config.txt`:

```ini
camera_auto_detect=0
dtoverlay=tc358743
dtoverlay=tc358743-audio
dtoverlay=gpio-fan,gpiopin=17,temp=60000
dtoverlay=gpio-led,gpio=5,label=livesafe-ok
dtoverlay=gpio-led,gpio=6,label=livesafe-alarme
dtoverlay=gpio-led,gpio=13,label=livesafe-stream
```

Ele também põe `cma=96M` no `cmdline.txt` quando a memória CMA atual é menor que isso, cria a regra do udev que
deixa o serviço acender os LEDs e instala o `v4l-utils`. Para desfazer tudo, rode o mesmo script com
`--remover`.

Conferência depois do reinício:

```bash
dmesg | grep -i tc358743          # driver carregado
v4l2-ctl --list-devices           # unicam em /dev/video0
v4l2-ctl -d /dev/video0 --query-dv-timings   # formato que chega do HDMI (depois do EDID)
arecord -l                        # placa de som "tc358743"
ls /sys/class/leds/               # livesafe-ok, livesafe-alarme, livesafe-stream
```

Depois, no navegador, abra `/setup`. O assistente mostra a entrada **"TC358743 HDMI -> CSI-2 (LiveSafe Lite)"**
com o formato que está chegando, e o áudio "tc358743".

### Configuração manual

```json
{
  "id": "hdmi",
  "name": "Receptor TV Gazeta (HDMI, LiveSafe Lite)",
  "capture": "tc358743",
  "device": "/dev/video0",
  "audioDevice": "hw:CARD=tc358743,DEV=0"
}
```

Exemplo completo em [`config.lite.example.json`](../config.lite.example.json). Com `"audioDevice": null`, o
canal fica só com vídeo.

### Como o LiveSafe usa o módulo

- **EDID próprio** (`deploy/lite/edid-livesafe-lite.txt`, gerado por `tools/edid_lite.py`). Ele anuncia ao
  conversor só os formatos que o Pi 4 captura em 2 vias CSI-2: **720p60** (preferido), 720p50, 1080p30/25/24,
  576p50 e 480p60, com áudio LPCM estéreo. Passa na conferência do `edid-decode --check`.
- Antes de cada início do ffmpeg, o canal lê o formato do HDMI (`--query-dv-timings`), aplica esse formato e
  configura o unicam em UYVY. Quando a resolução muda na fonte, o ffmpeg cai, o canal reinicia e o formato é
  relido.
- Sem sinal, a entrada interlaçada (1080i) ou acima de 74,25 MHz (1080p50/60) viram alarme de **perda de
  sinal**, com o motivo no histórico.
- **LEDs:** OK aceso com todos os canais normais (pisca enquanto inicia). ALARME aceso com alarme ativo (pisca
  com alarme prestes a disparar). STREAMING aceso com o vídeo ao vivo saindo (pisca enquanto o stream sobe).
  Sem o `gpio-led`, os LEDs são acionados pelo `pinctrl`.
- O painel mostra a ventoinha ligada ou desligada ao lado da temperatura.

## Limites e cuidados

- **HDCP:** o TC358743 não captura HDMI com HDCP. Se o conversor forçar HDCP, a imagem não chega (o mesmo
  acontece com as placas HDMI-USB). Desligue o HDCP no menu do conversor, se houver, ou use um divisor HDMI que
  remova o HDCP.
- **Resolução máxima:** 1080p30 ou 720p60. Configure a saída do conversor para **720p** (o EDID já pede isso).
- **Áudio:** vem pelo I2S do módulo. Se a fonte mandar HDMI sem áudio e a captura travar, use
  `"audioDevice": null`.

## Antes de fabricar (revisão 1.0, nunca fabricada)

- **Rasgo do cabo da câmera:** a posição (45; 45) mm segue o desenho mecânico da HAT para o conector CAMERA do
  Pi 4. Confira com o Pi na mão (régua ou paquímetro) antes de mandar fabricar. Se não bater, o cabo pode passar
  pela lateral da placa.
- **Indutor:** o footprint é para indutor radial de até 12 mm de diâmetro com terminais a 10 mm. Confira a
  peça comprada; outro passo pede ajuste em `parts.py` (`L_RAD12`).
- **Software:** a captura foi testada com o `v4l2-ctl` simulado, não num Pi com o módulo. No primeiro teste
  de bancada, confira o nome da placa de som (`arecord -l`) e os LEDs (`ls /sys/class/leds`).
- O roteamento é automático (Freerouting). Cada geração sai diferente; a placa versionada é a referência.

## Gerar de novo a partir do código

```bash
cd tools/gerador-kicad
/usr/bin/python3 gerar_lite.py                   # esquemático, PCB roteada, DRC e fabricação
python3 ../render3d.py livesafe-lite             # STEP, modelo do visualizador e texturas
python3 ../render_imagens3d.py livesafe-lite     # imagens docs/imagens/3d/lite-*.png
python3 ../edid_lite.py                          # EDID do TC358743
```

| Arquivo | O que tem |
|---|---|
| `tools/gerador-kicad/designs_lite.py` | todas as ligações da Lite (31 componentes) |
| `tools/gerador-kicad/pcbgen_lite.py` | contorno HAT, posicionamento, regras, roteamento e planos |
| `tools/gerador-kicad/fabricacao_lite.py` | Gerber, lista de compras, PDFs e DRC |
| `hardware/kicad/livesafe-lite/` | projeto KiCad 7 (esquemático e PCB) |
| `hardware/fabricacao/livesafe-lite/` | Gerber, listas, PDFs, STEP e relatório de DRC |
| `src/lite.js` | captura TC358743, LEDs de painel e ventoinha no LiveSafe Monitor |
| `deploy/lite/` | `configurar-lite.sh` e o EDID |
