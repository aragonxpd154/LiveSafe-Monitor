#!/usr/bin/env python3
"""
LiveSafe Monitor - caixa para impressora 3D (mesa de 220 × 220 mm). Marcos Santos.

Guarda um Raspberry Pi 4 com o conversor HDMI → USB (MS2109, "HDMI Video Capture") espetado direto na porta
USB 2.0 de baixo. Peças: base + tampa, impressas sem suporte.

  traseira  HDMI do conversor faceado com a parede (por fora só a boca do HDMI e o cabo), RJ45 (keystone) e
            entrada DC IN (jack P4 de painel)
  frente    chave LIGA (gangorra KCD1-101), LED de ligado e entrada USB-C 5 V (USB-C fêmea de painel)
  lado      berço para a placa de alimentação (ex.: módulo buck LM2596), ao lado do Pi
  tampa     ventoinha de 40 mm sobre o processador (grade sextavada) e o nome gravado
  laterais  saída de ar perto do conversor
  fundo     nome gravado, pés de borracha e os furos do Pi em rasgo (ajuste do encosto do conversor)
O Pi é alimentado por um par de fios (+5 V e GND) nos pinos 2/4 e 6 do GPIO, depois da chave.

Para mudar uma medida, edite as constantes abaixo e rode de novo:

    pip install manifold3d trimesh matplotlib
    python3 hardware/caixa-impressao-3d/gerar_caixa.py          # → hardware/caixa-impressao-3d/stl/*.stl

Sistema de coordenadas (destro, em mm): X da frente (0) para a traseira, Y de um lado ao outro (Y = 0 é o lado
do USB-C do Pi) e Z para cima. Quem olha a caixa de frente tem +Y à esquerda.
A placa do Pi usa as coordenadas do desenho mecânico oficial: px ao longo dos 85 mm (0 na borda do microSD,
85 na borda dos USB/Ethernet) e py ao longo dos 56 mm (0 na borda do USB-C e dos micro-HDMI).
"""
import sys
from pathlib import Path

import numpy as np
import manifold3d as mf
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath

M, CS = mf.Manifold, mf.CrossSection
mf.set_circular_segments(72)
AQUI = Path(__file__).resolve().parent
OUT = AQUI / "stl"
FONTE = FontProperties(family="DejaVu Sans", weight="bold")

# ======================================================================= medidas que valem conferir antes de imprimir
# Conversor HDMI → USB (MS2109, corpo de alumínio). O comprimento saiu do paquímetro (foto); largura e espessura,
# da proporção com o Pi. Confira com o paquímetro e ajuste.
DONGLE_C = 51.0            # comprimento do corpo (sem o plugue USB)
DONGLE_L = 30.0            # largura do corpo
DONGLE_E = 12.0            # espessura do corpo
# Distância da borda do microSD do Pi (px = 0) até a face do HDMI do conversor, com ele espetado no Pi.
# É a medida que decide onde fica a parede de trás. Os rasgos dos espaçadores dão ±2 mm de ajuste.
PI_ATE_HDMI = 141.5
PORTA_USB = "baixo"        # porta USB 2.0 (preta) onde o conversor fica: "baixo" ou "cima"
Z_PORTA = {"baixo": 4.0, "cima": 12.1}   # centro da porta acima da face de cima da placa do Pi
DESVIO_Y = 0.0             # se o plugue USB não estiver no meio da largura do conversor: deslocamento do corpo
DESVIO_Z = 0.0             # idem na espessura (positivo = corpo mais alto que o plugue)

# ======================================================================= construção
PAREDE, PISO, TAMPA = 2.4, 2.4, 2.4
R_CANTO = 5.0
ESPACADOR = 6.0            # espaçador de latão M2,5 × 6 mm fêmea-fêmea
ILHA = 1.2                 # ressalto no fundo onde o espaçador apoia
PCB = 1.6
ALTURA_LIVRE = 26.0        # acima da placa: dissipador de até 12 mm + ventoinha de 10 mm + folga
FOLGA_LADO_USBC = 13.0     # lado do USB-C: plugue USB-C de 90° e fiação
FOLGA_LADO_GPIO = 24.0     # lado do GPIO: berço da placa de alimentação
COMPART_FRENTE = 18.0      # entre a parede da frente e a borda do Pi: chave, LED, USB-C e emendas
ABA, ABA_ESP, ABA_FOLGA = 3.0, 1.6, 0.3
FURO_AUTO = 2.6            # M3 autoatarraxante (use 4,0 para inserto térmico M3)
FURO_P4 = 11.2             # jack P4 de painel com porca (DC-022, rosca de 11 mm); confira o que comprar
USBC_RECORTE = (13.2, 7.2) # USB-C fêmea de painel com travas de pressão (recorte oblongo)
USBC_PAREDE = 1.6          # as travas do USB-C prendem em parede de 1,2 a 2 mm
FURO_LED = 5.1             # LED de 5 mm entrando por dentro (a aba de 5,8 mm segura); 8,0 para suporte cromado
CHAVE = (19.2, 13.0)       # recorte da gangorra KCD1-101
BERCO = (52.0, 21.6)       # berço da placa de alimentação (módulo LM2596 tem 43 × 21 mm)
KEYSTONE = (14.8, 16.4)    # recorte padrão de keystone RJ45 (largura × altura)
JANELA_HDMI = (17.0, 8.0)  # boca do HDMI: passa só a parte metálica do plugue (13,9 × 4,5 mm), não a capa
PAREDE_HDMI = 1.0          # parede fina na frente do conversor: o plugue alcança o fundo do conector
VENT_D = 40.0              # ventoinha 40 × 40 × 10 mm, furação 32 mm

# ---------------------------------------------------------------- posições derivadas
X0 = PAREDE + COMPART_FRENTE                      # borda px = 0 do Pi
Y0 = PAREDE + FOLGA_LADO_USBC                     # borda py = 0 do Pi
L = X0 + PI_ATE_HDMI - PAREDE_HDMI + PAREDE       # comprimento externo
W = Y0 + 56.0 + FOLGA_LADO_GPIO + PAREDE          # largura externa
Z_PLACA = PISO + ILHA + ESPACADOR                 # face de baixo da placa do Pi
Z_TOPO = Z_PLACA + PCB
H = Z_TOPO + ALTURA_LIVRE                         # altura das paredes da base
P = lambda px, py: (X0 + px, Y0 + py)             # Pi → caixa

FUROS_PI = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]
SOC = (27.0, 32.0)                                # centro do processador (sob a ventoinha)
USB2_PY, ETH_PY = 9.0, 45.75
DY = Y0 + USB2_PY + DESVIO_Y                      # centro do conversor (Y)
DZ = Z_TOPO + Z_PORTA[PORTA_USB] + DESVIO_Z       # centro do conversor (Z)
DX1 = L - PAREDE + (PAREDE - PAREDE_HDMI)         # face do HDMI (encosta na parede fina)
DX0 = DX1 - DONGLE_C
KEY_Y, KEY_Z = Y0 + 34.0, Z_TOPO + 11.0           # keystone RJ45 na traseira
P4_Y, P4_Z = W - 22.0, Z_TOPO + 9.0                # jack P4 na traseira
CHAVE_Y, LED_Y, USBC_Y = 30.0, 52.0, W - 26.0      # na frente (quem olha de frente tem +Y à esquerda)
Z_FRENTE = Z_TOPO + 11.0
BERCO_C = (X0 + 50.0, (Y0 + 56.0 + W - PAREDE) / 2)    # centro do berço (X, Y), entre o Pi e a parede
CANTOS = [(6.2, 6.2), (6.2, W - 6.2), (L - 6.2, 5.6), (L - 6.2, W - 6.2)]   # parafusos da tampa
VENT_C = P(*SOC)


# ======================================================================= utilidades (as mesmas da caixa da COMEL)


def caixa(x0, y0, z0, x1, y1, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return M.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def caixa_arred(x0, y0, z0, x1, y1, z1, r):
    """Bloco com as arestas verticais arredondadas (raio r)."""
    r = min(r, (x1 - x0) / 2 - 0.01, (y1 - y0) / 2 - 0.01)
    if r <= 0:
        return caixa(x0, y0, z0, x1, y1, z1)
    cs = CS.square([x1 - x0 - 2 * r, y1 - y0 - 2 * r]).translate([r, r]).offset(r, mf.JoinType.Round)
    return cs.extrude(z1 - z0).translate([x0, y0, z0])


def cil(x, y, z0, z1, d, d2=None):
    return M.cylinder(z1 - z0, d / 2, (d2 if d2 else d) / 2).translate([x, y, z0])


def furo_parede(eixo, cx, cz, w, h, r=0.0, p0=-1.0, p1=10.0):
    """Recorte retangular (cantos de raio r) atravessando uma parede.
    eixo='x': parede de frente/trás (w ao longo de Y); eixo='y': parede lateral (w ao longo de X)."""
    cs = CS.square([w - 2 * r, h - 2 * r], center=True)
    if r > 0:
        cs = cs.offset(r, mf.JoinType.Round)
    s = cs.extrude(p1 - p0)                                       # plano (u, v), espessura em z
    if eixo == "x":                                               # u→Y, v→Z, z→X
        mat = [[0, 0, 1, p0], [1, 0, 0, cx], [0, 1, 0, cz]]
    else:                                                         # u→X, v→Z, z→Y
        mat = [[1, 0, 0, cx], [0, 0, 1, p0], [0, 1, 0, cz]]
    return s.transform(mat)


def furo_redondo_parede(eixo, cx, cz, d, p0=-1.0, p1=10.0):
    s = M.cylinder(p1 - p0, d / 2)
    mat = [[0, 0, 1, p0], [1, 0, 0, cx], [0, 1, 0, cz]] if eixo == "x" else [[1, 0, 0, cx], [0, 0, 1, p0], [0, 1, 0, cz]]
    return s.transform(mat)


def texto_cs(s, altura):
    tp = TextPath((0, 0), s, size=altura, prop=FONTE)
    polys = [p for p in tp.to_polygons() if len(p) >= 3]
    cs = CS(polys, mf.FillRule.EvenOdd)
    (x0, y0, x1, y1) = cs.bounds()
    return cs.translate([-(x0 + x1) / 2, -(y0 + y1) / 2])


def gravar(s, altura, origem, u, v, w, prof=0.6):
    """Texto gravado (para subtrair). u = direção da leitura, v = para cima do texto,
    w = para dentro da peça; origem = centro do texto na face."""
    sol = texto_cs(s, altura).extrude(prof + 1.0).translate([0, 0, -1.0])
    o, u, v, w = map(np.asarray, (origem, u, v, w))
    mat = np.column_stack([u, v, w, o])
    return sol.transform(mat.tolist())


def hexagonos(cx, cy, z0, z1, raio_area, passo=5.2, parede=1.2):
    """Grade sextavada (para subtrair) dentro de um círculo."""
    r_hex = (passo - parede) / np.sqrt(3)                         # hexágono de lado a lado = passo - parede
    furos = []
    dy = passo * np.sqrt(3) / 2
    n = int(raio_area / passo) + 2
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            x = cx + i * passo + (passo / 2 if j % 2 else 0)
            y = cy + j * dy
            if np.hypot(x - cx, y - cy) + r_hex <= raio_area:
                furos.append(M.cylinder(z1 - z0, r_hex, r_hex, 6).rotate([0, 0, 30]).translate([x, y, z0]))
    return M.batch_boolean(furos, mf.OpType.Add)


def salvar(m, nome, cor):
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts), process=False)
    OUT.mkdir(parents=True, exist_ok=True)
    tm.export(OUT / f"{nome}.stl")
    tm.visual.face_colors = cor
    bb = tm.bounds
    print(f"✓ {nome}.stl  {bb[1][0]-bb[0][0]:.1f} × {bb[1][1]-bb[0][1]:.1f} × {bb[1][2]-bb[0][2]:.1f} mm  "
          f"{tm.volume/1000:.0f} cm³  {'fechada' if tm.is_watertight else 'ABERTA'}")
    return tm


# ======================================================================= base


def base():
    casca = caixa_arred(0, 0, 0, L, W, H, R_CANTO)
    b = casca - caixa_arred(PAREDE, PAREDE, PISO, L - PAREDE, W - PAREDE, H + 1, R_CANTO - PAREDE + 0.4)

    # espaçadores do Pi: rasgos de ±2 mm em X (empurra o Pi até o conversor encostar na parede de trás)
    for px, py in FUROS_PI:
        x, y = P(px, py)
        b += caixa_arred(x - 5.5, y - 3.5, PISO - 0.1, x + 5.5, y + 3.5, PISO + ILHA, 3.4)      # ilha de apoio
        rasgo = CS.square([4.0, 0.01], center=True).offset(1.45, mf.JoinType.Round)
        b -= rasgo.extrude(PISO + 3).translate([x, y, -1])                                       # M2,5
        cab = CS.square([4.0, 0.01], center=True).offset(2.9, mf.JoinType.Round)
        b -= cab.extrude(1.4 + 1).translate([x, y, -1])                                          # cabeça por baixo

    # colunas dos parafusos da tampa
    for x, y in CANTOS:
        b += cil(x, y, PISO - 0.1, H, 7.0)
        b -= cil(x, y, H - 12.0, H + 0.1, FURO_AUTO)

    # berço do conversor: apoio com túnel para abraçadeira + 2 guias laterais
    z_baixo = DZ - DONGLE_E / 2
    for xa in (DX0 + 8.0, DX1 - 14.0):
        apoio = caixa(xa, DY - DONGLE_L / 2 + 2, PISO - 0.1, xa + 6.0, DY + DONGLE_L / 2 - 2, z_baixo - 1.0)
        apoio -= caixa(xa + 1.5, DY - DONGLE_L / 2 - 1, PISO + 0.6, xa + 4.5, DY + DONGLE_L / 2 + 1, PISO + 2.6)  # túnel
        b += apoio
    for s in (-1, 1):
        yg = DY + s * (DONGLE_L / 2 + 0.6 + 0.8)
        b += caixa(DX0 + 20.0, yg - 0.8, PISO - 0.1, DX0 + 34.0, yg + 0.8, z_baixo + 4.0)

    # ---- traseira (X = L): HDMI faceado e RJ45; quem olha de trás tem +Y à direita
    # bolso do conversor: a parede fica com PAREDE_HDMI na frente do HDMI
    b -= caixa(L - PAREDE - 0.1, DY - DONGLE_L / 2 - 0.4, DZ - DONGLE_E / 2 - 0.4,
               L - PAREDE_HDMI, DY + DONGLE_L / 2 + 0.4, DZ + DONGLE_E / 2 + 0.4)
    b -= furo_parede("x", DY, DZ, JANELA_HDMI[0], JANELA_HDMI[1], 1.6, L - PAREDE - 1, L + 1)
    b -= gravar("HDMI IN", 3.4, (L, DY, DZ + DONGLE_E / 2 + 4.0), (0, 1, 0), (0, 0, 1), (-1, 0, 0))
    # keystone RJ45: parede afinada para 1,8 mm (a trava do keystone pede 1,5 a 2,2 mm)
    b -= furo_parede("x", KEY_Y, KEY_Z, KEYSTONE[0] + 5.0, KEYSTONE[1] + 7.0, 1.0, L - PAREDE - 1, L - 1.8)
    b -= furo_parede("x", KEY_Y, KEY_Z, KEYSTONE[0], KEYSTONE[1], 0.5, L - PAREDE - 1, L + 1)
    b -= gravar("REDE", 3.4, (L, KEY_Y, KEY_Z + KEYSTONE[1] / 2 + 4.0), (0, 1, 0), (0, 0, 1), (-1, 0, 0))
    # jack P4 (entrada da placa de alimentação)
    b -= furo_redondo_parede("x", P4_Y, P4_Z, FURO_P4, L - PAREDE - 1, L + 1)
    b -= gravar("DC IN", 3.4, (L, P4_Y, P4_Z + 11.5), (0, 1, 0), (0, 0, 1), (-1, 0, 0))
    b -= gravar("LiveSafe", 4.2, (L, KEY_Y, PISO + 3.6), (0, 1, 0), (0, 0, 1), (-1, 0, 0), 0.6)

    # ---- frente (X = 0): chave LIGA, LED de ligado e USB-C 5 V; quem olha de frente tem +Y à esquerda
    b -= furo_parede("x", CHAVE_Y, Z_FRENTE, CHAVE[0], CHAVE[1], 0.5, -1, PAREDE + 1)
    b -= gravar("LIGA", 3.4, (0, CHAVE_Y, Z_FRENTE + CHAVE[1] / 2 + 5.0), (0, -1, 0), (0, 0, 1), (1, 0, 0))
    b -= furo_redondo_parede("x", LED_Y, Z_FRENTE, FURO_LED, -1, PAREDE + 1)
    b -= gravar("ON", 3.4, (0, LED_Y, Z_FRENTE + CHAVE[1] / 2 + 5.0), (0, -1, 0), (0, 0, 1), (1, 0, 0))
    b -= furo_parede("x", USBC_Y, Z_FRENTE, USBC_RECORTE[0] + 6.0, USBC_RECORTE[1] + 6.0, 3.0, PAREDE - USBC_PAREDE - 9,
                     PAREDE - USBC_PAREDE)                                       # parede afinada atrás do USB-C
    b -= furo_parede("x", USBC_Y, Z_FRENTE, USBC_RECORTE[0], USBC_RECORTE[1], USBC_RECORTE[1] / 2 - 0.01, -1,
                     PAREDE + 1)
    b -= gravar("USB-C 5V", 3.4, (0, USBC_Y, Z_FRENTE + CHAVE[1] / 2 + 5.0), (0, -1, 0), (0, 0, 1), (1, 0, 0))

    # ---- berço da placa de alimentação (lado do GPIO): cerca baixa + 2 túneis para abraçadeira
    bx, by = BERCO_C
    cerca = caixa_arred(bx - BERCO[0] / 2 - 1.2, by - BERCO[1] / 2 - 1.2, PISO - 0.1, bx + BERCO[0] / 2 + 1.2,
                        by + BERCO[1] / 2 + 1.2, PISO + 3.0, 2.0)
    cerca -= caixa_arred(bx - BERCO[0] / 2, by - BERCO[1] / 2, PISO, bx + BERCO[0] / 2, by + BERCO[1] / 2, PISO + 4, 1.0)
    b += cerca
    for dx in (-BERCO[0] / 4, BERCO[0] / 4):
        ponte = caixa(bx + dx - 3.0, by - BERCO[1] / 2, PISO - 0.1, bx + dx + 3.0, by + BERCO[1] / 2, PISO + 2.6)
        ponte -= caixa(bx + dx - 2.0, by - BERCO[1] / 2 - 1, PISO + 0.6, bx + dx + 2.0, by + BERCO[1] / 2 + 1, PISO + 2.0)
        b += ponte

    # ---- laterais: saída de ar ao lado do conversor e do RJ45 (a ventoinha sopra de cima)
    for i in range(8):
        x = DX0 - 4.0 + i * 6.0
        for y0, y1 in ((-1.0, PAREDE + 1.0), (W - PAREDE - 1.0, W + 1.0)):
            b -= furo_parede("y", x, Z_TOPO + 12.0, 2.8, 15.0, 1.4, y0, y1)

    # ---- fundo: pés de borracha (Ø 10 mm) e nome gravado; quem olha o fundo (de baixo, com a frente para
    # baixo na imagem) lê com +Y à direita e +X para cima
    for x, y in ((12, 12), (L - 12, 12), (12, W - 12), (L - 12, W - 12)):
        b -= cil(x, y, -0.1, 0.8, 10.6)
    xm = (P(61.5, 0)[0] + DX1) / 2 + 2
    b -= gravar("LiveSafe", 13.0, (xm, W / 2, 0), (0, 1, 0), (1, 0, 0), (0, 0, 1), 0.8)
    return b


# ======================================================================= tampa


def tampa():
    t = caixa_arred(0, 0, H, L, W, H + TAMPA, R_CANTO)
    g = ABA_FOLGA
    aba = caixa_arred(PAREDE + g, PAREDE + g, H - ABA, L - PAREDE - g, W - PAREDE - g, H + 0.1, R_CANTO - PAREDE)
    aba -= caixa_arred(PAREDE + g + ABA_ESP, PAREDE + g + ABA_ESP, H - ABA - 1, L - PAREDE - g - ABA_ESP,
                       W - PAREDE - g - ABA_ESP, H + 1, R_CANTO - PAREDE - ABA_ESP)
    t += aba
    for x, y in CANTOS:                                     # recorte da aba nas colunas + furo escareado
        t -= cil(x, y, H - ABA - 1, H, 8.6)
        t -= cil(x, y, H - 1, H + TAMPA + 0.1, 3.4)
        t -= cil(x, y, H + TAMPA - 1.7, H + TAMPA + 0.01, 3.4, 6.8)
    # o bolso do conversor e o keystone sobem perto do topo: a aba não pode bater neles
    t -= caixa(L - PAREDE - 3, KEY_Y - 12, H - ABA - 1, L, KEY_Y + 12, H)
    t -= caixa(L - PAREDE - 3, P4_Y - 9, H - ABA - 1, L, P4_Y + 9, H)

    # ventoinha de 40 mm por dentro, presa por 4 parafusos M3 × 16 escareados + porca (furação de 32 mm);
    # grade sextavada por cima
    vx, vy = VENT_C
    t -= hexagonos(vx, vy, H - 1, H + TAMPA + 1, VENT_D / 2 - 1.5)
    t -= cil(vx, vy, H + TAMPA - 0.6, H + TAMPA + 0.01, VENT_D - 2.0, VENT_D + 0.4)          # chanfro do aro
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = vx + sx * 16.0, vy + sy * 16.0
            t -= cil(x, y, H - 1, H + TAMPA + 0.1, 3.4)
            t -= cil(x, y, H + TAMPA - 1.7, H + TAMPA + 0.01, 3.4, 6.8)
    # nome gravado (a face de cima vai para a mesa: o fatiador imprime certo);
    # quem olha de cima, de frente para a caixa, tem +X para cima e −Y à direita
    xm = (vx + VENT_D / 2 + L) / 2 + 2
    t -= gravar("LiveSafe", 13.0, (xm, W / 2, H + TAMPA), (0, -1, 0), (1, 0, 0), (0, 0, -1), 0.8)
    # linha fina contornando a tampa (acabamento)
    friso = caixa_arred(3.2, 3.2, H + TAMPA - 0.4, L - 3.2, W - 3.2, H + TAMPA + 1, R_CANTO - 3.2)
    friso -= caixa_arred(3.8, 3.8, H + TAMPA - 1, L - 3.8, W - 3.8, H + TAMPA + 2, R_CANTO - 3.8)
    t -= friso
    return t


def teste_traseira(b):
    """Fatia da parede de trás (12 mm) para imprimir antes: confere a boca do HDMI e o keystone em ~40 min."""
    return b ^ caixa(L - 12.0, -1, -1, L + 1, W + 1, H + 1)


if __name__ == "__main__":
    print(f"Caixa LiveSafe: {L:.1f} × {W:.1f} × {H + TAMPA:.1f} mm (placa do Pi {Z_PLACA:.1f} mm acima do fundo; "
          f"conversor de X {DX0:.1f} a {DX1:.1f}, centro Y {DY:.1f} Z {DZ:.1f})")
    b = base()
    pecas = [(b, "livesafe-caixa-base", [40, 44, 52, 255]), (tampa(), "livesafe-caixa-tampa", [30, 33, 40, 255]),
             (teste_traseira(b), "livesafe-teste-traseira", [40, 44, 52, 255])]
    so = sys.argv[1] if len(sys.argv) > 1 else None
    for m, nome, cor in pecas:
        if so and so not in nome:
            continue
        salvar(m, nome, cor)
