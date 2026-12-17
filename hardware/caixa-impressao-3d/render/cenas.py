#!/usr/bin/env python3
"""Monta as cenas 3D (GLB) da caixa com o Raspberry Pi 4, o conversor HDMI, a ventoinha, o keystone, o P4, o USB-C, o LED e
a chave (modelos simplificados, nas medidas reais) e confere se alguma peça bate na caixa.
Rodar de dentro desta pasta, depois do gerar_caixa.py."""
import sys
from pathlib import Path

import numpy as np
import manifold3d as mf
import trimesh

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import gerar_caixa as g  # noqa: E402

STL = AQUI.parent / "stl"
OUT = AQUI / "cenas"
OUT.mkdir(exist_ok=True)
M = mf.Manifold

VERDE, OURO, PRATA, PRETO, GRAFITE = [24, 110, 60], [212, 175, 55], [190, 192, 196], [22, 22, 26], [58, 58, 66]
BRANCO, VERMELHO, AZUL, CAIXA, TAMPA = [232, 232, 232], [200, 30, 35], [40, 90, 200], [33, 36, 43], [27, 29, 35]


def mat(cor, metal=0.0, rug=0.55):
    return trimesh.visual.material.PBRMaterial(baseColorFactor=[c / 255 for c in cor] + [1.0],
                                               metallicFactor=metal, roughnessFactor=rug)


def tm(m, cor, metal=0.0, rug=0.55):
    mesh = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False)
    t.visual = trimesh.visual.TextureVisuals(material=mat(cor, metal, rug))
    return t


def peca(nome, cor, dz=0.0):
    m = trimesh.load(STL / f"{nome}.stl")
    m.apply_translation([0, 0, dz])
    m.visual = trimesh.visual.TextureVisuals(material=mat(cor, 0.0, 0.62))
    return m


def bloco(px0, py0, pz0, px1, py1, pz1):
    """Bloco no sistema do Pi (px, py, altura acima da face de cima da placa)."""
    x0, y0 = g.P(px0, py0)
    x1, y1 = g.P(px1, py1)
    return g.caixa(x0, y0, g.Z_TOPO + pz0, x1, y1, g.Z_TOPO + pz1)


def raspberry():
    """Raspberry Pi 4 simplificado (posições do desenho mecânico oficial)."""
    itens = []
    x0, y0 = g.P(0, 0)
    pcb = g.caixa_arred(x0, y0, g.Z_PLACA, x0 + 85, y0 + 56, g.Z_TOPO, 3.0)
    for px, py in g.FUROS_PI:
        x, y = g.P(px, py)
        pcb -= g.cil(x, y, g.Z_PLACA - 1, g.Z_TOPO + 1, 2.7)
    itens.append((pcb, VERDE, 0.0, 0.5))
    # espaçadores de latão
    for px, py in g.FUROS_PI:
        x, y = g.P(px, py)
        itens.append((M.cylinder(g.ESPACADOR, 2.5, 2.5, 6).translate([x, y, g.PISO + g.ILHA]), OURO, 0.9, 0.3))
    # conectores e componentes
    itens += [
        (bloco(65.6, 38.0, 0, 87.6, 53.5, 13.5), PRATA, 0.8, 0.35),             # Ethernet
        (bloco(69.6, 20.5, 0, 87.6, 33.5, 16.0), PRATA, 0.8, 0.35),             # USB 3.0
        (bloco(69.6, 2.5, 0, 87.6, 15.5, 16.0), PRATA, 0.8, 0.35),              # USB 2.0
        (bloco(20.0, 25.0, 0, 34.0, 39.0, 9.0), PRATA, 0.6, 0.4),               # dissipador do processador
        (bloco(38.0, 25.0, 0, 50.0, 39.0, 1.2), PRETO, 0.0, 0.4),               # memória
        (bloco(7.1, 49.4, 0, 57.9, 54.4, 8.5), PRETO, 0.0, 0.5),                # GPIO
        (bloco(7.2, -1.2, 0, 15.2, 6.5, 3.2), PRATA, 0.8, 0.35),                # USB-C
        (bloco(22.5, -1.2, 0, 29.5, 6.5, 3.0), PRATA, 0.8, 0.35),               # micro-HDMI 0
        (bloco(36.0, -1.2, 0, 43.0, 6.5, 3.0), PRATA, 0.8, 0.35),               # micro-HDMI 1
        (bloco(50.0, -2.5, 0, 57.0, 10.0, 6.0), PRETO, 0.0, 0.5),               # áudio
        (bloco(44.0, 1.0, 0, 47.0, 23.0, 5.5), BRANCO, 0.0, 0.5),               # câmera (CSI)
        (bloco(1.5, 17.0, 0, 4.5, 39.0, 5.5), BRANCO, 0.0, 0.5),                # display (DSI)
    ]
    return itens


def conversor():
    """Conversor HDMI → USB espetado na porta USB 2.0 do Pi."""
    itens = []
    corpo = g.caixa_arred(g.DX0, g.DY - g.DONGLE_L / 2, g.DZ - g.DONGLE_E / 2, g.DX1, g.DY + g.DONGLE_L / 2,
                          g.DZ + g.DONGLE_E / 2, 3.0)
    corpo -= g.caixa(g.DX1 - 9.0, g.DY - 7.0, g.DZ - 2.3, g.DX1 + 1, g.DY + 7.0, g.DZ + 2.3)   # boca do HDMI
    itens.append((corpo, PRETO, 0.5, 0.35))
    xp = g.X0 + 87.6 - 12.0                                                                    # plugue dentro da porta
    zp = g.Z_TOPO + g.Z_PORTA[g.PORTA_USB]
    itens.append((g.caixa(xp, g.Y0 + 9.0 - 6.0, zp - 2.25, g.DX0, g.Y0 + 9.0 + 6.0, zp + 2.25), PRATA, 0.8, 0.3))
    return itens


def ventoinha():
    vx, vy = g.VENT_C
    z1 = g.H
    q = g.caixa_arred(vx - 20, vy - 20, z1 - 10, vx + 20, vy + 20, z1, 2.0) - g.cil(vx, vy, z1 - 11, z1 + 1, 38.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            q -= g.cil(vx + sx * 16, vy + sy * 16, z1 - 11, z1 + 1, 3.2)
    cubo = g.cil(vx, vy, z1 - 9.5, z1 - 0.5, 15.0)
    pas = []
    for k in range(7):                                   # 7 pás finas em volta do cubo
        a = 360.0 / 7 * k
        pa = g.caixa(-0.8, 7.0, z1 - 8.0, 0.8, 18.0, z1 - 2.0).rotate([0, 0, a]).translate([vx, vy, 0])
        pas.append(pa)
    return [(q, PRETO, 0.0, 0.6), (cubo, GRAFITE, 0.0, 0.5)] + [(p, PRETO, 0.0, 0.6) for p in pas]


def traseira_frente():
    itens = []
    L, Z = g.L, g.KEY_Z
    # keystone RJ45 (corpo atrás da parede + face)
    itens.append((g.caixa(L - 1.8 - 30.0, g.KEY_Y - 8.0, Z - 9.0, L - 1.8, g.KEY_Y + 8.0, Z + 10.5), BRANCO, 0.0, 0.5))
    itens.append((g.caixa(L - 2.4, g.KEY_Y - 7.2, Z - 8.0, L + 0.6, g.KEY_Y + 7.2, Z + 8.0)
                  - g.caixa(L - 2, g.KEY_Y - 5.9, Z - 4.5, L + 1, g.KEY_Y + 5.9, Z + 4.0), BRANCO, 0.0, 0.5))
    # jack P4 de painel (aba e porca por fora/dentro, corpo por dentro)
    py, pz = g.P4_Y, g.P4_Z
    rx = lambda m: m.rotate([0, 90, 0])
    itens.append((rx(M.cylinder(2.0, 6.8, 6.8)).translate([L, py, pz]) - rx(M.cylinder(3, 2.9, 2.9)).translate([L - 0.5, py, pz]),
                  PRETO, 0.0, 0.4))
    itens.append((rx(M.cylinder(3.0, 7.6, 7.6, 6)).translate([L - g.PAREDE - 3.0, py, pz]), PRATA, 0.8, 0.3))
    itens.append((rx(M.cylinder(15.0, 5.4, 5.4)).translate([L - g.PAREDE - 18.0, py, pz]), PRETO, 0.0, 0.5))
    # LED de 5 mm (verde) e USB-C fêmea de painel na frente
    itens.append((rx(M.cylinder(9.0, 2.5, 2.5)).translate([-0.6, g.LED_Y, g.Z_FRENTE]), [40, 200, 90], 0.0, 0.2))
    uc = g.CS.square([12.0, 0.01], center=True).offset(4.6, g.mf.JoinType.Round).extrude(2.0)
    ucf = uc.transform([[0, 0, 1, -2.0], [1, 0, 0, g.USBC_Y], [0, 1, 0, g.Z_FRENTE]])
    boca = g.CS.square([5.6, 0.01], center=True).offset(1.3, g.mf.JoinType.Round).extrude(4.0)
    ucf -= boca.transform([[0, 0, 1, -3.0], [1, 0, 0, g.USBC_Y], [0, 1, 0, g.Z_FRENTE]])
    corpo = g.CS.square([5.6, 0.01], center=True).offset(3.3, g.mf.JoinType.Round).extrude(13.0)
    itens.append((ucf, PRETO, 0.0, 0.4))
    itens.append((corpo.transform([[0, 0, 1, 0.0], [1, 0, 0, g.USBC_Y], [0, 1, 0, g.Z_FRENTE]]), PRETO, 0.0, 0.5))
    # placa de alimentação (módulo buck LM2596, 43 × 21 mm) no berço
    bx, by = g.BERCO_C
    z0 = g.PISO + 2.7
    itens.append((g.caixa(bx - 21.5, by - 10.5, z0, bx + 21.5, by + 10.5, z0 + 1.6), [30, 70, 160], 0.0, 0.5))
    itens.append((g.cil(bx + 8, by, z0 + 1.6, z0 + 13.0, 8.0), [25, 25, 28], 0.2, 0.4))
    itens.append((g.caixa(bx - 12, by - 5, z0 + 1.6, bx - 2, by + 5, z0 + 6.0), [25, 25, 28], 0.0, 0.5))
    # chave gangorra KCD1 (moldura por fora, corpo por dentro)
    cy, cz = g.CHAVE_Y, g.Z_FRENTE
    itens.append((g.caixa(-2.0, cy - 10.5, cz - 7.5, 0.0, cy + 10.5, cz + 7.5), PRETO, 0.0, 0.45))
    itens.append((g.caixa(-3.6, cy - 8.0, cz - 5.0, -1.8, cy + 8.0, cz + 5.0).rotate([0, 0, 0]), VERMELHO, 0.0, 0.35))
    itens.append((g.caixa(g.PAREDE, cy - 9.4, cz - 6.3, g.PAREDE + 13.0, cy + 9.4, cz + 6.3), PRETO, 0.0, 0.5))
    return itens


def cena(nome, itens, sobe=0):
    """sobe: as primeiras N peças levam o nome "sobe-*" (tampa e ventoinha, que a animação levanta)."""
    sc = trimesh.Scene()
    for i, it in enumerate(itens):
        sc.add_geometry(it if isinstance(it, trimesh.Trimesh) else tm(*it),
                        geom_name=f"sobe-{i}" if i < sobe else f"{nome}-{i}")
    sc.export(OUT / f"{nome}.glb")
    print("✓", nome)


def conferir(base_m, tampa_m, itens):
    """Volume de cada peça que entra na caixa (deve ser ~0; P4, USB-C, LED e chave atravessam a parede de propósito)."""
    ruins = []
    for i, (m, *_r) in enumerate(itens):
        for nome, c in (("base", base_m), ("tampa", tampa_m)):
            v = (m ^ c).volume()
            if v > 1.0:
                ruins.append((i, nome, round(v, 1)))
    return ruins


if __name__ == "__main__":
    base_m, tampa_m = g.base(), g.tampa()
    pi, conv, vent, tf = raspberry(), conversor(), ventoinha(), traseira_frente()
    ruins = conferir(base_m, tampa_m, pi + conv)
    print("interferências (Pi + conversor):", ruins or "nenhuma")
    base = lambda: peca("livesafe-caixa-base", CAIXA)
    tampa = lambda dz=0: peca("livesafe-caixa-tampa", TAMPA, dz)
    ventd = lambda dz=0: [(m.translate([0, 0, dz]), *r) for m, *r in vent]
    cena("caixa-fechada", [base(), tampa()] + tf)
    cena("caixa-explodida", [base(), tampa(60)] + pi + conv + ventd(60) + tf)
    cena("caixa-aberta", [base()] + pi + conv + tf)
    cena("caixa-animacao", [tampa()] + vent + [base()] + pi + conv + tf, sobe=1 + len(vent))
    cena("tampa-por-dentro", [peca("livesafe-caixa-tampa", TAMPA)] + vent)
