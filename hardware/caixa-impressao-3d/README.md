# LiveSafe Monitor - caixa para impressora 3D

Caixa para o **Raspberry Pi 4 com o conversor HDMI → USB** (MS2109, "HDMI Video Capture") espetado direto no
Pi. Toda a ligação fica nas paredes:
- **Traseira:** o HDMI do conversor fica faceado com a parede, então por fora só aparece a boca do HDMI e o cabo. Ao lado
  ficam o RJ45 e a entrada **DC IN** (jack P4).
- **Frente:** chave **LIGA** (gangorra KCD1-101), LED **ON** e uma entrada **USB-C 5V**.
- **Tampa:** uma ventoinha de 40 mm sopra sobre o processador.
- **Dentro:** um berço para a placa de alimentação, ao lado do Pi.

O nome LiveSafe fica gravado na tampa, no fundo e na traseira. Cabe numa mesa de **220 × 220 mm** e imprime
**sem suporte**.

<p align="center">
  <img src="imagens/caixa-frente.png" width="49%"> <img src="imagens/caixa-traseira.png" width="49%">
</p>

## Arquivos

| Arquivo | Peça | Medida (mm) | Como imprimir |
|---|---|---|---|
| [`stl/livesafe-teste-traseira.stl`](stl/livesafe-teste-traseira.stl) | **fatia de teste** da parede de trás | 12 × 97,8 × 37,2 | em pé, como sai; **imprima antes** (~40 min) |
| [`stl/livesafe-caixa-base.stl`](stl/livesafe-caixa-base.stl) | base | 163,3 × 97,8 × 37,2 | fundo na mesa |
| [`stl/livesafe-caixa-tampa.stl`](stl/livesafe-caixa-tampa.stl) | tampa | 163,3 × 97,8 × 5,4 | de cabeça para baixo (face com o nome na mesa) |

As peças saem do [`gerar_caixa.py`](gerar_caixa.py). Para mudar uma medida, edite as constantes no começo do
script e rode de novo:

```bash
pip install "manifold3d<4" trimesh matplotlib
python3 hardware/caixa-impressao-3d/gerar_caixa.py
```

## Antes de imprimir: confira as medidas

O comprimento do conversor (51 mm de corpo) saiu do paquímetro. A largura e a espessura foram tiradas da
proporção com o Pi nas fotos. Confira com o paquímetro e, se for diferente, mude no script:

| Constante | O que medir | Valor no projeto |
|---|---|---|
| `DONGLE_L` | largura do corpo do conversor | 30,0 mm |
| `DONGLE_E` | espessura do corpo do conversor | 12,0 mm |
| `PI_ATE_HDMI` | com o conversor espetado no Pi: da borda do microSD do Pi até a face do HDMI do conversor | 141,5 mm |
| `PORTA_USB` | em qual porta USB 2.0 (a preta) o conversor fica | `"baixo"` |
| `FURO_P4` | diâmetro da rosca do jack P4 de painel | 11,2 mm (DC-022, rosca de 11 mm). O P4 metálico pequeno (DC-099) tem rosca de 8 mm: use 8,2 |
| `USBC_RECORTE` | o corpo do USB-C fêmea de painel, logo atrás da aba (largura × altura) | 13,2 × 7,2 mm |
| `USBC_PAREDE` | a parede em que as travas do USB-C prendem | 1,6 mm |
| `FURO_LED` | o LED: 5,1 mm para LED de 5 mm entrando por dentro; 8,0 se usar suporte cromado de LED | 5,1 mm |

O jeito mais seguro é imprimir primeiro o **`livesafe-teste-traseira.stl`**. É só a parede de trás, sai em uns 40
minutos e mostra se a boca do HDMI bate com o conversor, se o keystone trava e se o P4 entra. Os furos do Pi no fundo são
rasgos de ±2 mm: você empurra o Pi até a face do HDMI encostar na parede e só então aperta os parafusos.

## Configuração de impressão

| Item | Valor |
|---|---|
| Material | **PETG preto ou grafite** (recomendado: aguenta melhor o calor do abrigo) ou PLA |
| Camada | 0,2 mm |
| Paredes (perímetros) | 3 |
| Preenchimento | 20 % |
| Suporte | não precisa |
| Aderência | borda (brim) de 5 mm se a mesa costuma levantar os cantos |
| Filamento | cerca de 140 g (base + tampa) |

Os nomes são gravados com 0,6 a 0,8 mm de fundo. Para um acabamento de fábrica, passe uma caneta de tinta
branca (Posca ou similar) e limpe o excesso com álcool.

## O que tem em cada lado

<p align="center"><img src="imagens/caixa-explodida.png" width="75%"></p>

| Lado | O que tem |
|---|---|
| **Traseira** | **HDMI IN** faceado (janela de 17 × 8 mm: passa só a parte metálica do plugue, a capa encosta na parede), **REDE** (keystone RJ45, parede afinada para 1,8 mm) e **DC IN** (jack P4 de painel com porca) |
| **Frente** | chave **LIGA** (gangorra KCD1-101, recorte 19,2 × 13 mm), LED **ON** (5 mm) e **USB-C 5V** (USB-C fêmea de painel com travas de pressão; a parede afina para 1,6 mm em volta do recorte) |
| **Tampa** | ventoinha de 40 mm sobre o processador, com grade sextavada; nome **LiveSafe**; friso em volta |
| **Laterais** | 8 fendas de saída de ar de cada lado, perto do conversor e do RJ45 |
| **Fundo** | nome **LiveSafe** gravado, rasgos dos espaçadores do Pi e rebaixos para 4 pés de borracha de Ø 10 mm |

<p align="center"><img src="imagens/caixa-aberta.png" width="49%"> <img src="imagens/caixa-fundo.png" width="49%"></p>

Por dentro:
- **Pi:** fica sobre 4 espaçadores de latão de 6 mm, com 26 mm livres acima da placa. A ventoinha fica a 7 mm do
  dissipador.
- **Conversor:** apoiado num berço com duas guias e um túnel para abraçadeira. É a abraçadeira que segura o puxão
  do cabo HDMI, não a porta USB do Pi.
- **Placa de alimentação:** berço de 52 × 21,6 mm ao lado do Pi (lado do GPIO), com cerca baixa e 2 túneis para
  abraçadeira. Cabe o módulo buck LM2596 (43 × 21 mm) ou outra placa do mesmo tamanho.
- **Compartimento da frente:** 18 mm entre a parede e a borda do Pi, para a chave, o LED, o USB-C e as emendas.

## Compras

| Qtd | Item |
|:---:|---|
| 4 | Espaçador de latão M2,5 × 6 mm fêmea-fêmea |
| 8 | Parafuso M2,5 × 5 mm cabeça panela (4 por baixo da caixa, 4 por cima do Pi) |
| 4 | Parafuso M3 × 10 mm autoatarraxante para plástico, cabeça chata (tampa) |
| 1 | Ventoinha 40 × 40 × 10 mm de **5 V** (2 fios) |
| 4 | Parafuso M3 × 16 mm cabeça chata + 4 porcas M3 (ventoinha na tampa) |
| 1 | Chave gangorra **KCD1-101** preta, LIGA/DESLIGA, 2 terminais |
| 1 | Jack P4 fêmea de painel (5,5 × 2,1 mm) com porca |
| 1 | USB-C fêmea de painel com travas de pressão e rabicho vermelho/preto |
| 1 | LED verde de 5 mm + resistor de 330 Ω |
| 1 | Placa de alimentação para a entrada P4, se a fonte não for de 5 V (ex.: módulo buck LM2596 regulado para 5,15 V) |
| 1 | Conector Dupont fêmea de 3 vias (ou 3 fêmeas soltas com termorretrátil) para os pinos 2, 4 e 6 do GPIO |
| 1 | Keystone RJ45 Cat6 fêmea-fêmea (emenda keystone) |
| 1 | Cabo de rede **flat** de 15 a 20 cm (do Pi até o keystone) |
| 1 | Abraçadeira de nylon de 2,5 mm + um pedaço de fita dupla face de espuma (berço do conversor) |
| 4 | Pé de borracha adesivo de Ø 10 mm |
| 1 | Fonte: carregador USB-C de 5 V / 3 A **ou** fonte com plugue P4 (5 V direto, ou 12 V com a placa buck) |
| - | Fio vermelho e preto de 0,75 mm², terminais faston de 4,8 mm para a chave, termorretrátil |

## Ligação da alimentação

```
 DC IN (P4) ──► placa de alimentação ──┐                      ┌──► pinos 2 e 4 do GPIO (+5 V)
                 (5,15 V na saída)      ├──► chave LIGA (+) ──┼──► LED ON + 330 Ω ──► GND
 USB-C 5V (rabicho vermelho) ───────────┘                      └──► ventoinha (+)
 GND de tudo (P4, placa, USB-C, LED, ventoinha) ───────────────────► pino 6 do GPIO
```

- **Uma entrada de cada vez:** use o P4 **ou** o USB-C. Ligadas juntas, uma fonte empurra corrente na outra. Se
  quiser as duas ao mesmo tempo, ponha um diodo Schottky de 3 A em cada (+) e regule a placa para 5,4 V, que o
  diodo derruba uns 0,3 V.
- **Fonte de 5 V no P4:** dispensa a placa. Ligue o P4 direto na chave.
- **USB-C fêmea:** com carregador USB-C → USB-C, o rabicho só recebe 5 V se o módulo tiver os resistores de 5,1 kΩ
  no CC. Se não acender, use um carregador com saída USB-A e cabo USB-A → USB-C.
- **LED:** o (+) do LED (perna longa) vai depois da chave, com o resistor de 330 Ω em série. Acende quando a chave
  liga e tem tensão.
- **GPIO:** os pinos 2 e 4 são o 5 V do Pi; o 6 é GND. Por aí a alimentação não passa pelo fusível do Pi, então
  confira a tensão antes de ligar (5,1 a 5,25 V).

## Montagem

1. **Ventoinha na tampa:** por dentro, com os parafusos M3 × 16 escareados por cima e as porcas por dentro. O
   rótulo da ventoinha fica virado para o Pi, assim ela puxa ar de fora e sopra no processador.
2. **Frente:** encaixe a chave KCD1-101 e o USB-C fêmea pela frente até as travas estalarem. Empurre o LED por
   dentro até a aba encostar na parede e prenda com uma gota de cola quente.
3. **Traseira:** jack P4 por dentro, com a porca por fora; keystone por dentro até travar.
4. **Placa de alimentação no berço:** uma abraçadeira em cada túnel. Regule a saída para 5,15 V antes de ligar no
   Pi.
5. **Espaçadores no fundo:** parafusos M2,5 por baixo, ainda soltos nos rasgos.
6. **Pi sobre os espaçadores**, com o conversor espetado na porta USB 2.0 de baixo (a preta). Empurre o conjunto
   até a face do HDMI encostar na parede de trás e aperte os parafusos de baixo e de cima.
7. **Conversor no berço:** uma tira de fita dupla face embaixo e a abraçadeira passando pelo túnel do apoio.
8. **Fios:** como no esquema acima. Meça 5,1 a 5,25 V no conector Dupont antes de espetar nos pinos 2, 4 e 6.
   Cabo de rede flat entre a porta do Pi e o keystone.
9. **Tampa:** 4 parafusos M3 × 10.

<p align="center"><img src="imagens/tampa-por-dentro.png" width="60%"></p>

> **Alimentação.** O Pi 4 pede 5,1 V e até 3 A. Com 5,0 V e fio fino aparece o raio de subtensão, e a placa de
> captura pode cair do USB. Use fio de 0,75 mm² e meça a tensão no conector do GPIO com o Pi ligado.
>
> **microSD.** O cartão fica a 18 mm da parede da frente. Para trocá-lo, abra a tampa.

## Imagens

As imagens saem das peças reais, com o Pi, o conversor e a ventoinha simplificados nas medidas reais. A pasta
[`render/`](render/) monta as cenas e confere se alguma peça bate na caixa (`python3 cenas.py` mostra
"interferências: nenhuma"). Depois, `sh fotos.sh` refaz as fotos.

---
Projeto: **Marcos Santos**. Hardware sob CERN-OHL-S-2.0, como o resto da pasta `hardware/`.
