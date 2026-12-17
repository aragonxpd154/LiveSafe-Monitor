<a name="topo"></a>
<p align="center">
  <img src="docs/imagens/readme/banner.png" alt="LiveSafe Monitor: monitoração de vídeo e áudio para TV e rádio no Raspberry Pi" width="100%">
</p>

<p align="center">
  <img alt="Versão 5.2.0" src="https://img.shields.io/badge/vers%C3%A3o-5.2.0-34c27a?labelColor=1a2129&style=flat-square">
  <img alt="Raspberry Pi 4" src="https://img.shields.io/badge/Raspberry%20Pi-4%20%C2%B7%20CM4-c51a4a?logo=raspberrypi&logoColor=white&labelColor=1a2129&style=flat-square">
  <img alt="Node.js 18 ou mais novo" src="https://img.shields.io/badge/Node.js-%E2%89%A5%2018-5fa04e?logo=nodedotjs&logoColor=white&labelColor=1a2129&style=flat-square">
  <img alt="SNMP v1 e v2c" src="https://img.shields.io/badge/SNMP-v1%20%C2%B7%20v2c-f0a53a?labelColor=1a2129&style=flat-square">
  <img alt="Licença do software: MIT" src="https://img.shields.io/badge/software-MIT-8b99a7?labelColor=1a2129&style=flat-square">
  <img alt="Licença do hardware: CERN-OHL-S-2.0" src="https://img.shields.io/badge/hardware-CERN--OHL--S--2.0-8b99a7?labelColor=1a2129&style=flat-square">
</p>

<p align="center">
  <a href="#o-que-ele-detecta"><b>Recursos</b></a> ·
  <a href="#instalação"><b>Instalação</b></a> ·
  <a href="#hardware-em-3d"><b>Hardware</b></a> ·
  <a href="#caixa-para-impressora-3d"><b>Caixa 3D</b></a> ·
  <a href="#snmp"><b>SNMP</b></a> ·
  <a href="#api"><b>API</b></a> ·
  <a href="#problemas-comuns"><b>Problemas comuns</b></a>
</p>

<br>

Monitoração de sinal de TV e rádio para rodar em Raspberry Pi. Cada Pi fica num abrigo, recebe o sinal do receptor por uma placa de captura HDMI-USB, detecta falhas sozinho e manda trap SNMP. Um servidor LiveSafe central reúne todos os Pis numa tela só e redistribui o vídeo ao vivo de cada local pelo navegador, com um player parecido com o do YouTube.

<p align="center">
  <img src="image/central.png" alt="Servidor central com dois abrigos" width="100%">
</p>

## Hardware em 3D

<p align="center">
  <a href="#caixa-para-impressora-3d"><img src="docs/imagens/readme/caixa-3d.gif" alt="Caixa LiveSafe para impressora 3D girando, com a tampa abrindo" width="100%"></a>
</p>

<table>
  <tr>
    <td width="50%"><a href="#placa-livesafe-hardware"><img src="docs/imagens/readme/placa-3d.gif" alt="Placa LiveSafe completa girando em 3D" width="100%"></a></td>
    <td width="50%"><a href="#livesafe-lite-hardware-econômico"><img src="docs/imagens/readme/lite-3d.gif" alt="LiveSafe Lite girando em 3D" width="100%"></a></td>
  </tr>
  <tr>
    <td align="center"><b>Placa LiveSafe</b><br><sub>CM4 com RF ISDB-Tb, HDMI e ASI direto na placa</sub></td>
    <td align="center"><b>LiveSafe Lite</b><br><sub>HAT do Pi 4 com HDMI interno, só furo passante</sub></td>
  </tr>
</table>

O mesmo software roda em três montagens:

| | Pi 4 + placa HDMI-USB | LiveSafe Lite | Placa LiveSafe |
|---|:---:|:---:|:---:|
| **Entrada de sinal** | HDMI (placa USB MS2109) | HDMI interno (TC358743) | RF ISDB-Tb, HDMI e ASI |
| **Alimentação** | 5 V (P4 ou USB-C na caixa) | 12 V | 12 V |
| **Extras** | caixa para impressora 3D | LEDs de painel, ventoinha | relés, entradas, RTC, ventoinha |
| **Situação** | ✅ em uso | ⏳ revisão 1.0, a fabricar | ⏳ revisão 1.0, a fabricar |
| **Detalhes** | [Caixa 3D](#caixa-para-impressora-3d) | [LiveSafe Lite](#livesafe-lite-hardware-econômico) | [Placa LiveSafe](#placa-livesafe-hardware) |

## O que ele detecta

| Falha | Como | Trap (alarme / normalizado) |
| --- | --- | --- |
| Imagem congelada | menos de 0,1 % dos pixels mudando por 10 s | 2 / 12 |
| Áudio em silêncio | nível abaixo de −60 dBFS por 10 s | 3 / 13 |
| Tela preta | 98 % da tela escura por 5 s | 4 / 14 |
| Sem sinal na entrada | placa ou stream sem entregar dados por 8 s | 5 / 15 |
| Sem comunicação com o Pi (só no central) | Pi não responde por 10 s | 6 / 16 |

Os tempos e limiares são configuráveis por canal. Tela preta tem prioridade sobre congelamento (uma tela preta também está "parada" e não deve gerar dois alarmes). Durante uma queda de sinal os outros detectores ficam suspensos, então não chegam traps falsas de congelamento ou silêncio.

## Como funciona

```
 Abrigo (um Pi em cada)                         Sala de controle

 Receptor ──HDMI──▶ placa HDMI-USB ──USB──┐
                                          ▼
 ┌─────────────────────────────────────────┐   HTTP/TCP    ┌──────────────────────────────┐
 │ Raspberry Pi 4 - LiveSafe de borda      │──────────────▶│ Servidor LiveSafe central    │
 │  • detecta falhas e manda traps         │ estado (SSE)  │  • estado de todos os Pis    │
 │  • gera o stream HLS na RAM             │ vídeo (HLS)   │  • alarme "sem comunicação"  │──▶ navegadores
 └─────────────────────────────────────────┘               │  • repassa o vídeo com cache │    (painel e player)
                                                           └──────────────────────────────┘
```

- **Um ffmpeg por canal.** Decodifica uma única vez e entrega: quadros 160×90 em cinza para a análise, áudio de 16 kHz para os medidores, um JPEG por segundo para a miniatura e o stream ao vivo em HLS (H.264 + AAC).
- **Sem UDP no enlace.** Tudo entre o Pi e o central é HTTP sobre TCP: o estado vai por uma única conexão Server-Sent Events e o vídeo em segmentos HLS de 1 s. Nada de multicast ou fluxo UDP contínuo saindo do abrigo.
- **O enlace só carrega o que está sendo assistido.** O central busca cada segmento do Pi uma vez e entrega para todos que estão assistindo. Dez pessoas olhando Pedra Azul geram um único download até Pedra Azul.
- **Buffer pequeno.** Segmentos de 1 s e player sincronizado a 3 segmentos do ao vivo: atraso típico de 3 a 4 s. A barra do player permite voltar até 30 s.
- **Feito para o Pi.** Codificação H.264 por hardware (`h264_v4l2m2m`) no Pi 4, com troca automática para software se o hardware não estiver disponível. O HLS fica em `/run/livesafe` (RAM) e o log vai para o journald, então o cartão SD quase não é escrito.
- **Se recupera sozinho**, em camadas (detalhes abaixo).
- **Leve.** Só duas dependências npm (`net-snmp` e o `hls.js` do player), servidor HTTP nativo do Node, painel sem CDN que funciona numa rede sem internet.

## Recuperação automática

Um Pi num abrigo não tem ninguém do lado para apertar botão, então cada tipo de falha tem quem cuide dela:

| O que acontece | Quem resolve | Tempo até voltar |
| --- | --- | --- |
| Pi reinicia (falta de energia, reboot) | systemd sobe o LiveSafe no boot; se a placa HDMI-USB demorar a aparecer, a captura tenta de novo sozinha | o tempo do boot + até 30 s |
| ffmpeg cai | LiveSafe religa com espera crescente (2, 4, 8… até 30 s) | 2 s na primeira vez |
| ffmpeg trava sem cair (comum com placa USB) | vigia interno: 8 s sem quadros ou áudio, mata e religa | ~10 s |
| Entrada normal, mas o stream ao vivo parou | vigia interno: playlist parada por 10 s, reinicia a captura e registra a ocorrência | ~15 s |
| LiveSafe cai | systemd religa em 3 s e derruba junto qualquer ffmpeg órfão | 3 s |
| LiveSafe trava sem cair | `livesafe-watchdog.timer`: a cada 30 s testa o `/healthz`; 3 falhas seguidas, reinicia o serviço | até ~1 min |
| Memória dispara | teto de 1,2 GB no systemd; o serviço é reiniciado | 3 s |
| Pi inteiro congela (kernel, calor) | watchdog de hardware do Raspberry Pi: reinicia a placa | 14 s + boot |
| Enlace com o abrigo cai | central alarma "sem comunicação", reconecta sozinho e traz as ocorrências do período fora; o player tenta de novo a cada 3 s | assim que o enlace volta |

Num Raspberry Pi, o instalador pergunta se deve ligar o watchdog de hardware (recomendado; pode pedir um reboot na primeira vez). O que o vigia fez fica em `journalctl -t livesafe-watchdog`.

## Player ao vivo

Clique em **Assistir ao vivo** em qualquer canal. A barra mostra o que já foi carregado (cinza claro) e onde você está (vermelho); o selo **Ao vivo** fica vermelho quando você está na ponta e, se você voltar no tempo, um clique nele traz de volta. **Estatísticas** mostra resolução, taxa, banda medida, buffer à frente, atraso em relação ao ao vivo e quadros perdidos. Atalhos: espaço pausa, `M` silencia, `F` tela cheia, setas voltam ou avançam 5 s.

![Player ao vivo com estatísticas](image/player.png)

Canais só de áudio (rádios FM) ganham medidores grandes no lugar da imagem e o botão **Ouvir ao vivo**.

| Pi de borda | Celular |
| :---: | :---: |
| ![Painel de um Pi de abrigo](image/pi-borda.png) | <img src="image/celular.png" width="300" alt="Painel no celular"> |

## Instalação

Requisitos: Raspberry Pi 4 (2 GB ou mais) com Raspberry Pi OS Bookworm 64 bits, de preferência a versão Lite. O servidor central pode ser outro Pi ou qualquer Debian/Ubuntu.

A instalação tem duas partes: o **instalador** pergunta pelo terminal (SSH) o papel da máquina, o nome do local e a senha do painel, e instala tudo; depois, o **assistente no navegador** configura a placa de captura (Pi) ou os Pis dos abrigos (central).

![Instalador no terminal](image/instalador.png)

### 1. Instalar

Escolha um dos três caminhos. Os três usam o mesmo instalador e servem tanto para o Pi de borda quanto para o central.

**Com internet (GitHub):**

```bash
curl -fsSL https://raw.githubusercontent.com/aragonxpd154/LiveSafe-Monitor/main/install.sh | sudo bash
```

**Pelo servidor central**, para Pis que enxergam o central mas não a internet. O assistente do central mostra este comando já com o IP certo:

```bash
curl -fsSL http://<ip-do-central>:8080/instalar.sh | sudo bash
```

**Sem internet (pendrive).** Baixe `livesafe-offline-arm64.tar.gz` na página de [releases](https://github.com/aragonxpd154/LiveSafe-Monitor/releases/latest). O arquivo tem cerca de 250 MB e já traz o ffmpeg, o Node.js e todas as dependências para o Raspberry Pi OS Bookworm 64 bits. No Pi:

```bash
tar -xzf livesafe-offline-arm64.tar.gz
sudo ./livesafe-monitor/install.sh
```

Se o central for instalado a partir do pacote offline, ele guarda esses pacotes e os entrega aos Pis que instalarem pelo segundo caminho. Assim, um Pi sem internet instala tudo só falando com o central.

**Gerar o pacote offline no seu PC.** Não precisa de Pi nem de sudo: qualquer computador Debian/Ubuntu com internet (Zorin OS, por exemplo) monta o pacote para o Raspberry Pi OS Bookworm 64 bits, sem instalar nada no PC:

```bash
sudo apt install dpkg-dev debian-archive-keyring gnupg curl   # só na primeira vez
./scripts/build-offline-bundle.sh --pi                         # gera dist/livesafe-offline-arm64.tar.gz
```

O script baixa os pacotes dos repositórios oficiais do Debian e do Raspberry Pi, conferindo as assinaturas, e leva poucos minutos. Rodando com `sudo` e sem `--pi` num Pi com internet, ele gera o pacote para o sistema daquele Pi. O GitHub Actions também gera os dois pacotes a cada tag `v*` (workflow `release.yml`).

Rodar o instalador de novo atualiza o LiveSafe e mantém a configuração, os canais e as senhas.

<details>
<summary>Instalação automatizada, sem perguntas</summary>

```bash
curl -fsSL …/install.sh | sudo LIVESAFE_NONINTERACTIVE=1 LIVESAFE_ROLE=edge LIVESAFE_SITE="Pedra Azul" LIVESAFE_PASSWORD='…' bash
```

`LIVESAFE_ROLE` é `edge` ou `central`. Sem `LIVESAFE_PASSWORD`, uma senha é gerada e mostrada no fim. `LIVESAFE_HW_WATCHDOG=0` não liga o watchdog de hardware.
</details>

### 2. Configurar no navegador

Ao terminar, o instalador mostra o endereço `http://<ip>:8080/setup`. Entre com o usuário `admin` e a senha que você criou.

- **No Pi de borda**, o assistente procura a placa HDMI-USB, sugere o formato e a resolução, e o botão **Testar entrada** mostra um quadro do receptor e o nível do áudio antes de salvar. Também dá para usar um endereço de rede (UDP do IRD, RTSP, HTTP) ou montar um canal só de rádio.
- **No central**, você cadastra cada Pi pelo IP e pela senha dele; **Testar conexão** confirma o nome do abrigo e os canais.
- As etapas seguintes definem os destinos das traps, os tempos de alarme e a qualidade do vídeo ao vivo. Ao salvar, o LiveSafe reinicia já com a configuração nova.

| Pi de borda: entrada de sinal | Central: Pis dos abrigos |
| :---: | :---: |
| ![Assistente testando a entrada](image/assistente-entrada.png) | ![Assistente cadastrando um Pi](image/assistente-central.png) |

O assistente continua disponível em `/setup` para mudanças futuras. Logs ao vivo: `journalctl -u livesafe -f`.

## Configuração manual

O assistente grava `/var/lib/livesafe/config.json`, que também pode ser editado à mão (depois, `sudo systemctl restart livesafe`). Há dois exemplos: [`config.edge.example.json`](config.edge.example.json) (Pi de borda) e [`config.central.example.json`](config.central.example.json) (servidor central). A senha do painel é guardada como hash (`passwordHash`); `password` em texto também é aceito.

### Canal com placa HDMI-USB

As placas baratas com chip MS2109 entregam MJPEG e aparecem como duas entradas: vídeo em `/dev/video0` e áudio no ALSA.

```json
{
  "id": "hdmi",
  "name": "Receptor TV Gazeta (HDMI)",
  "inputArgs": [
    "-f", "v4l2", "-input_format", "mjpeg", "-video_size", "1280x720", "-framerate", "30", "-i", "/dev/video0",
    "-f", "alsa", "-channels", "2", "-sample_rate", "48000", "-i", "hw:CARD=MS2109,DEV=0"
  ],
  "videoStream": "0:v:0",
  "audioStream": "1:a:0"
}
```

### Canal com a LiveSafe Lite (HDMI interno)

Com a [LiveSafe Lite](#livesafe-lite-hardware-econômico), a captura é pelo módulo TC358743 no conector CAMERA. O
LiveSafe monta a entrada sozinho, grava o EDID e acompanha o formato que chega pelo HDMI:

```json
{
  "id": "hdmi",
  "name": "Receptor TV Gazeta (HDMI, LiveSafe Lite)",
  "capture": "tc358743",
  "device": "/dev/video0",
  "audioDevice": "hw:CARD=tc358743,DEV=0"
}
```

Exemplo completo em [`config.lite.example.json`](config.lite.example.json); detalhes em [docs/09](docs/09-livesafe-lite.md).

Outras entradas que o ffmpeg abre também servem, com `"url"` no lugar de `inputArgs`: `udp://@239.10.10.1:1234` (IRD), `rtsp://…`, `http://…`. Para escolher um serviço dentro de um transport stream com vários programas, use por exemplo `"videoStream": "0:p:57345:v:0"`. Rádio só com áudio: `"video": false`.

### Servidor central

```json
"sites": [
  { "id": "pedra-azul", "name": "Pedra Azul", "url": "http://10.10.8.21:8080", "user": "livesafe", "password": "…" }
]
```

`user` e `password` são o usuário e a senha do painel daquele Pi.

### Ajustes mais usados

| Chave | Padrão | Para que serve |
| --- | --- | --- |
| `freeze.seconds`, `freeze.motionPct` | 10 s, 0,1 % | Tolerância a cenas paradas (cartelas, vinhetas). Veja o "Movimento" no painel para calibrar. |
| `black.seconds`, `black.pct` | 5 s, 98 % | Tela preta. |
| `silence.seconds`, `silence.dbfs` | 10 s, −60 dBFS | Silêncio. Rádio costuma precisar de mais tempo. |
| `signal.stallSeconds` | 8 s | Tempo sem dados até "sem sinal". |
| `stream.bitrate`, `stream.width`, `stream.fps` | 2000k, 1280, 25 | Qualidade do vídeo ao vivo. Reduza se o enlace do abrigo for estreito. |
| `stream.windowSeconds` | 30 | Quanto dá para voltar na barra do player. |
| `stream.encoder` | `auto` | `auto`, `h264_v4l2m2m` (hardware do Pi 4) ou `libx264`. |
| `stream.softwareMaxWidth` | 854 | Largura máxima quando a codificação cai para software, para não saturar a CPU. |
| `central.offlineSeconds` | 10 | Tempo sem resposta até "sem comunicação com o Pi". |
| `snmp.traps.version` | `"1"` | `"1"` (como nas versões anteriores) ou `"2c"`. |
| `snmp.agent.enabled` | `false` | Liga o agente SNMP para o NMS consultar o estado (GET/WALK). |

## SNMP

Toda trap leva os mesmos varbinds, sob o enterprise `1.3.6.1.4.1.53864` usado desde a primeira versão:

| OID | Tipo | Conteúdo |
| --- | --- | --- |
| `.1.1` | Integer | código da tabela acima (1 = LiveSafe iniciado, 9 = trap de teste) |
| `.1.2` | Integer | número do canal |
| `.1.3` | OctetString | nome do canal |
| `.1.4` | OctetString | mensagem em português |
| `.1.5` | OctetString | id do canal |

Em SNMPv1 a trap vai como enterprise `1.3.6.1.4.1.53864.0`, specific = código; em v2c o `snmpTrapOID` é `1.3.6.1.4.1.53864.0.<código>`. O botão **Enviar trap de teste** no painel serve para conferir a chegada no NMS.

Com o agente ligado, a tabela `1.3.6.1.4.1.53864.2.1.1.<coluna>.<canal>` traz índice, id, nome, estado geral (1 normal, 2 observação, 3 alarme, 4 iniciando), estado de sinal, congelamento, tela preta e silêncio (0 desligado, 1 normal, 2 suspeita, 3 alarme), movimento ×100, nível de áudio em dBFS ×10 e reinícios. `1.3.6.1.4.1.53864.3.2.0` é o total de alarmes ativos.

```bash
snmpwalk -v2c -c public <ip-do-pi>:1161 1.3.6.1.4.1.53864
```

## API

| Método e rota | O que faz |
| --- | --- |
| `GET /api/state` | Estado completo (canais, Pis, saúde, últimas ocorrências) |
| `GET /api/stream` | Estado ao vivo por Server-Sent Events |
| `GET /api/events?limit=100` | Histórico de ocorrências |
| `GET /hls/<canal>/index.m3u8` | Stream ao vivo do canal (abre também no VLC) |
| `GET /api/channels/<canal>/snapshot.jpg` | Última miniatura |
| `GET /api/channels/<canal>/live.mjpg` | MJPEG contínuo, para multiviewers |
| `POST /api/channels/<canal>/restart` | Reinicia a captura |
| `POST /api/test-trap` | Envia trap de teste |
| `GET /healthz` | Saúde do serviço, sem autenticação; responde 503 se o laço interno parou (usado pelo vigia) |
| `/sites/<pi>/…` | No central: as mesmas rotas de um Pi, repassadas com cache |

## Problemas comuns

**O player fica girando, sem imagem, e "Resolução" mostra "—".** Era o encoder por hardware do Raspberry Pi
(`h264_v4l2m2m`): ele não repete o SPS/PPS e o navegador que entra no meio do ao vivo não consegue montar o
vídeo. Desde a versão 5.1.2 o LiveSafe liga essa repetição dentro do ffmpeg (`deploy/pi/sps-repetido.c`),
com os cabeçalhos junto de cada quadro-chave, e confere os segmentos. Se ainda faltar SPS/PPS, ou se o ffmpeg
cair logo no início com a entrada normal, passa o stream para codificação por software (libx264, até 854 px de
largura) e registra "Stream ao vivo passou para codificação por software" nas ocorrências.

**"Conversion failed!" a cada poucos segundos e a placa de captura "desligando e ligando".** Era a versão 5.1.1
no ffmpeg 7: atualize para a 5.1.2 ou mais nova. A luz da placa apaga e acende a cada nova tentativa do ffmpeg;
uma queda de verdade do USB aparece no `dmesg` como `USB disconnect`.

**Áudio em −∞ dBFS e alarme de silêncio com a imagem normal.** −∞ quer dizer que a placa de captura entrega
zeros. As causas mais comuns, nesta ordem:

1. **A fonte não manda áudio pelo HDMI.** Ligue o mesmo cabo HDMI numa TV: sem som na TV, o problema está na
   fonte (saída de áudio desligada, volume zerado, áudio em "bitstream/Dolby" em vez de PCM ou um equipamento
   que só manda imagem pelo HDMI).
2. **Captura da placa mutada ou no zero.** No Pi: `arecord -l` mostra o nome da placa; `alsamixer -c <número>`,
   tecla **F4** (captura), suba o volume e ligue a captura (barra de espaço). Grave com `sudo alsactl store`.
3. **Outra entrada de áudio escolhida.** Em `/setup`, confira se o áudio do canal é o da placa de captura.

Para medir sem o painel (o serviço precisa estar parado, porque ele ocupa a placa):

```bash
sudo systemctl stop livesafe
arecord -l                                   # ex.: card 2: MS2109 [MS2109], device 0
ffmpeg -f alsa -i hw:CARD=MS2109,DEV=0 -t 5 -af volumedetect -f null - 2>&1 | grep -E 'mean_volume|max_volume'
sudo systemctl start livesafe
```

`max_volume` perto de −91 dB é silêncio digital (fonte ou mixer). Com áudio de verdade aparece algo entre −40 e 0 dB.

## Testar sem placa de captura

```bash
./scripts/test-signal.sh udp://127.0.0.1:5000
```

Gera um sinal em loop com trechos de imagem normal, congelada, preta e silêncio. Aponte um canal para `udp://127.0.0.1:5000` e acompanhe os alarmes. Parar o script testa o "sem sinal". Testes automáticos: `npm test`.

## Caixa para impressora 3D

<p align="center">
<img alt="Caixa LiveSafe impressa em 3D" src="hardware/caixa-impressao-3d/imagens/caixa-frente.png" width="49%">
<img alt="Traseira da caixa" src="hardware/caixa-impressao-3d/imagens/caixa-traseira.png" width="49%">
</p>

Caixa de 163 × 98 × 40 mm para o **Raspberry Pi 4 com o conversor HDMI → USB** espetado nele. Ela imprime numa
mesa de 220 × 220 mm, sem suporte:
- **Traseira:** o HDMI fica faceado com a parede (por fora só aparece a boca do HDMI e o cabo), o RJ45 entra num
  keystone e a alimentação entra num jack P4 (DC IN).
- **Frente:** chave LIGA (gangorra KCD1-101), LED de ligado e entrada USB-C 5 V.
- **Tampa:** ventoinha de 40 mm sobre o processador.
- **Dentro:** berço para a placa de alimentação e túnel de abraçadeira para o conversor HDMI.
- **Nome:** LiveSafe gravado na tampa, no fundo e na traseira.

STL, lista de compras, montagem e as medidas a conferir antes de imprimir estão em
[`hardware/caixa-impressao-3d/`](hardware/caixa-impressao-3d/README.md).

## LiveSafe Lite (hardware econômico)

<p align="center">
<img alt="LiveSafe Lite em 3D" src="docs/imagens/3d/lite-3d.png" width="720">
</p>

Placa de expansão (formato HAT, 65 × 56,5 mm, 2 camadas) para o Raspberry Pi 4 que já roda o LiveSafe. Ela
recebe o HDMI do conversor/receptor por um **módulo de captura TC358743** ligado no conector CAMERA do Pi (vídeo
CSI-2 + áudio I2S) e acrescenta:

- entrada de **12 V** (9 a 18 V) com fusível, proteção contra inversão e surto, e regulador LM2576 de 5 V / 3 A
  que alimenta o Pi pelo GPIO;
- **LEDs de painel**: energia, OK, alarme e streaming, acionados pelo próprio LiveSafe;
- **ventoinha de 12 V**, ligada pelo Linux conforme a temperatura;
- só componentes de **furo passante**, comprados em loja de eletrônica no Brasil e soldados à mão.

| Etapa | Situação |
|---|---|
| Esquemático (3 folhas, netlist conferida pelo KiCad) | ✅ [PDF](hardware/esquema-eletrico-lite.pdf) |
| PCB 2 camadas 65 × 56,5 mm — **DRC limpo (0 erros, 0 ligações pendentes)** | ✅ [docs/09](docs/09-livesafe-lite.md) |
| Gerber, lista de compras, PDFs, STEP e imagens 3D | ✅ `hardware/fabricacao/livesafe-lite/` |
| Suporte no software (captura TC358743, EDID, LEDs, ventoinha, instalador) | ✅ versão 5.1.0 |
| Primeira placa montada e testada | ⏳ |

Para fabricar, envie `hardware/fabricacao/livesafe-lite/livesafe-lite-gerber.zip` (2 camadas, 1,6 mm, HASL) e
compre os itens de [`lista-de-compras.csv`](hardware/fabricacao/livesafe-lite/lista-de-compras.csv). Montagem,
primeiros testes, instalação no Pi e os pontos a conferir antes de fabricar estão em
[docs/09](docs/09-livesafe-lite.md). O [visualizador 3D](docs/3d/visualizador.html?placa=livesafe-lite) também
abre a Lite.

## Placa LiveSafe (hardware)

<p align="center">
<img alt="Placa LiveSafe em 3D" src="docs/imagens/3d/placa-3d.png" width="860">
</p>

Hoje o LiveSafe roda num Raspberry Pi 4 com uma placa de captura HDMI-USB ligada ao receptor. A Placa LiveSafe
junta tudo numa placa só, instalada em cada abrigo, e acrescenta as entradas que faltavam:

| Entrada | Caminho | O que o LiveSafe ganha |
|---|---|---|
| **RF ISDB-Tb (UHF)** | BNC 75 Ω → Si2141 → Si2183-B60 → FX2LP → USB | o sinal do ar, sem IRD; C/N e BER do canal |
| **HDMI** | HDMI → TC358743XBG → CSI-2 (4 vias) + I2S | a saída do IRD/receptor sem placa de captura |
| **ASI** | BNC 75 Ω → GS2961A → FX2LP → USB | o transport stream do encoder ou do multiplexador |

Saídas: Ethernet Gigabit (painel web, HLS, SNMP), 4 relés SPDT e 4 entradas optoacopladas para a remota do
abrigo, RTC com bateria, controle de ventoinha. Alimentação única de **12 V** (9 a 18 V). O software é este
mesmo LiveSafe Monitor; o que muda no lado do software está em [docs/06](docs/06-software-e-drivers.md).

<p align="center">
<img alt="Diagrama de blocos" src="docs/imagens/diagrama-blocos.png" width="820">
</p>

### Situação

| Etapa | Situação |
|---|---|
| Escolha dos chips e arquitetura | ✅ [docs/01](docs/01-arquitetura.md) |
| Pinagens conferidas nos datasheets (Si2183, Si2141, GS2961A) | ✅ `tools/pinagens.py` |
| Esquemático (9 folhas, netlist conferida pelo KiCad) | ✅ [PDF](hardware/esquema-eletrico-completo.pdf) · [docs/02](docs/02-esquematico.md) |
| PCB 4 camadas 160 × 100 mm — **DRC limpo (0 erros, 0 ligações pendentes)** | ✅ [docs/03](docs/03-pcb.md) |
| Arquivos JLCPCB (Gerber, BOM com código LCSC, CPL, STEP) | ✅ [docs/04](docs/04-fabricacao-jlcpcb.md) |
| Protótipo de bancada com módulos prontos | ⏳ [docs/07](docs/07-prototipo-de-bancada.md) |
| Primeira placa fabricada e testada | ⏳ [docs/05](docs/05-montagem-e-testes.md) |

> **Revisão antes de fabricar.** É a revisão 1.0, nunca fabricada. Os pontos em aberto estão em
> [docs/08](docs/08-revisao-e-riscos.md): rede de entrada de RF do Si2141 (datasheet completo sob NDA), pares
> diferenciais roteados automaticamente, disponibilidade do TC358743 e as rotações da montagem JLCPCB.
> Recomenda-se a revisão de um projetista de hardware e um lote pequeno (5 placas) antes da produção.

| Topo | Fundo |
| :---: | :---: |
| ![Topo da placa](docs/imagens/3d/placa-topo.png) | ![Fundo da placa](docs/imagens/3d/placa-fundo.png) |

O [visualizador 3D](docs/3d/visualizador.html) abre o modelo com as camadas reais de cobre, máscara e serigrafia
(com o GitHub Pages ligado no repositório, ele abre direto em
`https://aragonxpd154.github.io/LiveSafe-Monitor/docs/3d/visualizador.html`). O modelo mecânico está em
`hardware/fabricacao/livesafe-placa/livesafe-placa.step`.

### Fabricar

1. Gerber: `hardware/fabricacao/livesafe-placa/livesafe-placa-gerber.zip` — 4 camadas, 1,6 mm, impedância
   controlada **JLC04161H-7628**, ENIG.
2. Montagem: `bom-jlcpcb.csv` + `cpl-jlcpcb.csv` (face de cima), com código LCSC em todas as linhas. Conferir
   as rotações na pré-visualização.
3. `pecas-fora-da-jlcpcb.csv`: conectores de furo (solda manual), TC358743 e indutor de 6,8 µH (*Global
   Sourcing*), CM4 (CM4104032) e bateria CR1220, que entram depois, à mão.

Passo a passo completo em [docs/04](docs/04-fabricacao-jlcpcb.md); primeiros testes em [docs/05](docs/05-montagem-e-testes.md).

### Arquivos da placa

| Pasta | O que tem |
|---|---|
| `hardware/kicad/livesafe-placa/` | projeto KiCad 7 (esquemático hierárquico e PCB) |
| `hardware/kicad/bibliotecas/` | símbolos e footprints próprios (CM4, TC358743 BGA-64 0,65 mm, Si2141 com pads de canto) |
| `hardware/fabricacao/livesafe-placa/` | Gerber, BOM, CPL, STEP, PDFs de conferência, relatório de DRC |
| `hardware/esquema-eletrico-completo.pdf` | o esquema completo |
| `docs/` | arquitetura, esquemático, PCB, fabricação, testes, software, protótipo de bancada, riscos; imagens e 3D |
| `tools/gerador-kicad/` | o gerador: `designs.py` (todas as ligações), `layouts.py` (planta), `pcbgen.py`, `completar.py` (roteador de acabamento), `lcsc.py` (códigos LCSC), `fabricacao.py` |
| `ref/` | pinagens conferidas (JSON) e referências de terceiros |

<details>
<summary>Gerar a placa de novo a partir do código</summary>

```bash
sudo apt install kicad openjdk-21-jre xvfb python3-pip  # KiCad 7 ou mais novo
pip install trimesh cascadio playwright pillow numpy pypdf
cd tools/gerador-kicad
wget https://github.com/freerouting/freerouting/releases/download/v1.9.0/freerouting-1.9.0.jar
/usr/bin/python3 gerar_tudo.py              # esquemático, PCB roteada (Freerouting + completar.py), DRC e JLCPCB
python3 ../diagramas.py                     # diagrama de blocos
python3 ../render3d.py && python3 ../render_imagens3d.py   # modelo 3D e imagens
```

O Freerouting não é determinístico: cada rodada sai diferente e pode precisar de acabamento
([docs/03](docs/03-pcb.md)). A placa versionada é a referência. Para só atualizar valores e códigos das peças
sem mexer no cobre: `sincronizar.py`. Regerar **substitui** os arquivos do KiCad.
</details>

## Estrutura

```
install.sh      instalador com telas no terminal (online, pelo central ou offline)
src/
  index.js      inicialização, laço de 1 s, /healthz e encerramento limpo
  channel.js    um canal: processo ffmpeg, análise, religamento, HLS
  detectors.js  análise de quadro, níveis de áudio e histerese
  encoder.js    escolha do encoder H.264 (hardware do Pi ou software)
  remote.js     servidor central: conexão com os Pis e cache do proxy
  setup.js      assistente: testar entrada, testar Pi, salvar e reiniciar
  devices.js    descoberta de placas V4L2 e ALSA
  installer.js  /instalar.sh e o pacote servidos pelo central
  auth.js       senha do painel (hash scrypt, bloqueio após erros)
  snmp.js       traps e agente SNMP
  web.js        servidor HTTP, SSE, HLS e proxy
  events.js     histórico de ocorrências
  system.js     temperatura, CPU, memória e ventoinha do host
  lite.js       LiveSafe Lite: captura TC358743 (EDID e formato do HDMI), LEDs de painel, ventoinha
public/         painel, player e assistente (sem dependências externas)
deploy/         instalação sem perguntas, serviço systemd e vigia (watchdog); lite/ = preparo do Pi para a Lite
scripts/        descoberta de placas, sinal de teste e geração dos pacotes
legacy/         versões 1 a 4, só para consulta

hardware/       Placa LiveSafe e LiveSafe Lite: projetos KiCad, esquemas em PDF e arquivos de fabricação
hardware/caixa-impressao-3d/   caixa para impressora 3D: gerador (Python), STL, imagens e montagem
docs/           documentação da placa (01 a 08), da Lite (09), imagens e visualizador 3D
tools/          gerador da placa por código (KiCad + Freerouting) e scripts das imagens; gif3d/ = GIFs do README
ref/            pinagens conferidas nos datasheets e referências de terceiros
```

## Histórico

A versão 5 reescreve o projeto. As versões anteriores dependiam de uma aba do navegador aberta (v1/v2) ou do Windows com DirectShow (v3), e o painel vinha de outro projeto, com bibliotecas carregadas de CDNs que já saíram do ar. O código antigo está em [`legacy/`](legacy/), sem os executáveis do ffmpeg para Windows que ocupavam cerca de 500 MB do repositório.

A **5.2.0** (dezembro de 2026) é a versão estável que fecha esta etapa: caixa para impressora 3D com entrada P4 e
USB-C, LED de ligado e chave LIGA, imagens 3D animadas do hardware e o README novo. Antes dela, as versões 5.1.1 e 5.1.2 fizeram o player ao vivo abrir com o encoder por hardware do Pi
(ver [Problemas comuns](#problemas-comuns)). Em novembro de 2026 entraram a **Placa LiveSafe** (revisão 1.0 do hardware) e a **LiveSafe Lite** (versão
econômica, só furo passante), com o software 5.1.0 — descritas acima e no [CHANGELOG](CHANGELOG.md).

## Autor

**Marcos Silva dos Santos** (MarcosObel) — [github.com/aragonxpd154](https://github.com/aragonxpd154)

## Licença

- **Software** (`src/`, `public/`, `deploy/`, `scripts/`, `install.sh` e o resto do LiveSafe Monitor): **MIT**.
  Veja [LICENSE](LICENSE).
- **Placa LiveSafe** (`hardware/`, `docs/`, `tools/`, `ref/`): **CERN-OHL-S-2.0**. Veja
  [hardware/LICENSE](hardware/LICENSE). Partes de terceiros mantêm a licença original: circuito de referência
  do TC358743 e footprint do DF40 (Antmicro, Apache-2.0), footprint do CM4 (Raspberry Pi Ltd., projeto KiCad da
  placa CM4IO, CC BY 4.0), SDK do Si2183/Si2141 (Skyworks, Apache-2.0).

<p align="right"><a href="#topo">↑ voltar ao topo</a></p>
