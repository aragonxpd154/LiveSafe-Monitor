#!/usr/bin/python3
"""PCB da LiveSafe Lite v1.0 (KiCad 7) - Marcos Silva dos Santos (MarcosObel).

Placa de 2 camadas no formato HAT do Raspberry Pi 4 (65 x 56,5 mm, cantos R3, furos M2,5), só com
componentes de furo passante. O soquete de 40 pinos fica embaixo da placa e encaixa no GPIO do Pi.
Etapas: placa e regras, footprints, posicionamento fixo (tabela POS), contorno com o rasgo do cabo da
câmera, roteamento com o Freerouting, planos de GND nas duas faces, serigrafia, preenchimento e DRC.

Rodar com o Python do sistema (módulo pcbnew):
    /usr/bin/python3 pcbgen_lite.py <pasta_kicad> <uuids.json> [--noroute]
"""
import json
import math
import os
import re
import subprocess
import sys
import time

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import designs_lite  # noqa: E402
import pcbgen as PG  # noqa: E402
import sch  # noqa: E402

sch.PROJECT = 'livesafe-lite'
sch.DATE = '2026-11-30'
FREEROUTING = os.environ.get('FREEROUTING_JAR', os.path.join(HERE, 'freerouting-1.9.0.jar'))
MM, TO, V = PG.MM, PG.TO, PG.V

# ------------------------------------------------------------------ mecânica (HAT, y para baixo)
W, H = 65.0, 56.5
R_CANTO = 3.0
FUROS = [(3.5, 3.5), (61.5, 3.5), (3.5, 53.0), (61.5, 53.0)]
GPIO_P1 = (8.37, 4.77)          # pino 1 (fileira de dentro); pino 2 em (8,37; 2,23)
RASGO = (45.0, 45.0, 18.0, 2.5)  # centro x, centro y, largura, altura: cabo de 15 vias da câmera (CSI)
POE = (54.0, 5.0, 64.0, 12.0)    # pinos do PoE do Pi 4 embaixo: sem terminais de componente aqui

# ------------------------------------------------------------------ regras (cabem em qualquer fabricante)
CLEAR = 0.25   # sinais: 0,3 mm com 0,25 mm de folga passam entre os pinos do GPIO
TRACK = 0.3
PAD_FURO = 4.2  # anel dos furos M2,5 (o padrão de 5,4 mm não deixa os 5 V chegarem ao pino 2)
VIA_D, VIA_DRILL = 0.8, 0.4
EDGE_CLEAR = 0.5
CLASSES = {  # nome -> (largura, folga, redes)
    'Potencia': (1.2, 0.3, ['+12V_IN', 'VIN_F', '+12V', '5V_SW', '+5V', '+5V_PI']),
    'Terra': (0.8, 0.3, ['GND']),
    'Ventoinha': (0.6, 0.3, ['FAN_N']),
}

# ------------------------------------------------------------------ posicionamento: ref -> (x, y, rotação)
# (x, y) é a posição do pino 1 do footprint; rotação em graus (anti-horário, como no KiCad)
POS = {
    # entrada de 12 V (alto à esquerda) -> fusível -> diodo série -> +12V à direita
    'J1': (5.0, 24.08, 90),
    'F1': (3.0, 11.75, 0),
    'D1': (40.0, 11.75, 180),
    'C1': (45.5, 11.75, 0),
    'D2': (61.5, 14.5, 270),
    'C2': (56.5, 15.0, 270),
    # regulador deitado, aparafusado na placa (o cobre de GND embaixo é o dissipador)
    'U1': (52.0, 20.0, 180),
    'D3': (41.0, 22.0, 180),
    'L1': (40.0, 32.0, 180),
    'C3': (25.0, 32.0, 180),
    'C4': (14.0, 30.0, 270),
    'F2': (12.5, 21.0, 0),
    # LEDs de painel (embaixo à esquerda)
    'R1': (8.5, 42.6, 0), 'R2': (20.0, 42.6, 0),
    'R3': (8.5, 46.4, 0), 'R4': (20.0, 46.4, 0),
    'D4': (9.0, 52.0, 0), 'D5': (15.5, 52.0, 0), 'D6': (22.0, 52.0, 0), 'D7': (28.5, 52.0, 0),
    # ventoinha (faixa da direita)
    'J4': (61.4, 30.0, 270),
    'D8': (56.3, 28.0, 270),
    'Q1': (58.0, 39.5, 0),
    'R5': (55.5, 44.0, 0),
    'R6': (50.5, 48.5, 0),
    # áudio I2S do módulo de captura (embaixo, abaixo do rasgo)
    'J3': (40.0, 52.0, 90),
}
SILK = [  # (texto, x, y, tamanho, rotação, face, alinhamento L/C)
    ('12V', 1.2, 28.0, 1.0, 0, 'F', 'L'), ('+', 9.6, 24.1, 1.2, 0, 'F', 'L'), ('-', 9.6, 19.0, 1.2, 0, 'F', 'L'),
    ('PWR', 10.27, 54.9, 0.8, 0, 'F', 'C'), ('OK', 16.77, 54.9, 0.8, 0, 'F', 'C'),
    ('ALM', 23.27, 54.9, 0.8, 0, 'F', 'C'), ('STR', 29.77, 54.9, 0.8, 0, 'F', 'C'),
    ('FAN', 61.4, 35.6, 0.8, 0, 'F', 'C'),
    ('BCK', 40.0, 54.6, 0.8, 0, 'F', 'C'), ('LRC', 42.54, 54.6, 0.8, 0, 'F', 'C'),
    ('DAT', 45.08, 54.6, 0.8, 0, 'F', 'C'), ('GND', 47.62, 54.6, 0.8, 0, 'F', 'C'),
    ('CAMERA (CSI)', 42.5, 47.8, 0.8, 0, 'F', 'C'),
    ('LiveSafe Lite v1.0', 6.5, 39.4, 1.2, 0, 'F', 'L'),
    ('MarcosObel', 25.5, 39.4, 0.8, 0, 'F', 'L'),
    ('LiveSafe Lite v1.0 - github.com/aragonxpd154/LiveSafe-Monitor', 32.5, 27.0, 0.9, 0, 'B', 'C'),
    ('Marcos Silva dos Santos (MarcosObel) - CERN-OHL-S-2.0', 32.5, 37.5, 0.9, 0, 'B', 'C'),
]


# posição das referências: None = escondida; (x, y, ângulo) = absoluta. Resistores, diodos axiais e
# capacitores de disco levam a referência no meio do corpo.
REFS = {'J1': None, 'U1': (48.6, 28.6, 0), 'C1': (49.0, 18.0, 0), 'C3': (22.5, 25.8, 0), 'Q1': (56.0, 39.5, 90),
        'J4': (61.4, 26.9, 0), 'L1': (35.0, 39.6, 0)}
NO_CORPO = ('R', 'D1', 'D2', 'D3', 'D8', 'C2', 'C4')


def match(pattern, name):
    rx = '^' + re.escape(pattern).replace('\\*', '.*').replace('\\?', '.') + '$'
    return re.match(rx, name) is not None


def net_class(name):
    for cls, (_, _, pats) in CLASSES.items():
        if any(match(p, name) for p in pats):
            return cls
    return 'Default'


def rot_pt(x, y, ang):
    a = math.radians(ang)
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)


class Gen:
    def __init__(self, kd, uuids):
        self.kd, self.uuids = kd, uuids
        self.d = designs_lite.build()
        self.board = pcbnew.BOARD()
        self.fps = {}
        self.name = sch.PROJECT

    def setup(self):
        b = self.board
        b.SetCopperLayerCount(2)
        ds = b.GetDesignSettings()
        ds.m_MinClearance = MM(0.2)
        ds.m_TrackMinWidth = MM(0.25)
        ds.m_ViasMinSize = MM(0.6)
        ds.m_MinThroughDrill = MM(0.3)
        ds.m_HoleToHoleMin = MM(0.5)
        ds.m_CopperEdgeClearance = MM(EDGE_CLEAR)
        ds.m_HoleClearance = MM(0.25)
        ds.m_MinResolvedSpokes = 1
        ds.SetBoardThickness(MM(1.6))
        nc = ds.m_NetSettings.m_DefaultNetClass
        nc.SetClearance(MM(CLEAR))
        nc.SetTrackWidth(MM(TRACK))
        nc.SetViaDiameter(MM(VIA_D))
        nc.SetViaDrill(MM(VIA_DRILL))
        tb = b.GetTitleBlock()
        tb.SetTitle('LiveSafe Lite v1.0')
        tb.SetRevision(designs_lite.Lite.rev)
        tb.SetDate(sch.DATE)
        tb.SetCompany(sch.COMPANY)
        tb.SetComment(0, f'Projeto e PCB: {sch.AUTHOR} ({sch.NICK})')
        tb.SetComment(1, sch.REPO + ' - CERN-OHL-S-2.0')
        tb.SetComment(2, '2 camadas, 1,6 mm, 1 oz - formato HAT do Raspberry Pi 4 - só furo passante')

    def nets(self):
        names = sorted({n for c in self.d.comps.values() for n in c.pins.values() if n})
        self.netinfo = {}
        for n in names:
            ni = pcbnew.NETINFO_ITEM(self.board, n)
            self.board.Add(ni)
            self.netinfo[n] = ni

    def footprints(self):
        for ref, c in self.d.comps.items():
            lib, name = c.fp.split(':')
            fp = pcbnew.FootprintLoad(f'{PG.FPDIR}/{lib}.pretty', name)
            if fp is None:
                raise RuntimeError('footprint não encontrado: ' + c.fp)
            fp.SetFPID(pcbnew.LIB_ID(lib, name))
            fp.SetReference(ref)
            fp.SetValue(c.value)
            fp.Reference().SetTextSize(V(1.0, 1.0))
            fp.Reference().SetTextThickness(MM(0.15))
            fp.Value().SetVisible(False)
            fp.Value().SetLayer(pcbnew.F_Fab)
            for k, v in (('MPN', c.mpn), ('Fabricante', c.fab)):
                if v:
                    fp.SetProperty(k, v)
            if ref in self.uuids:
                fp.SetPath(pcbnew.KIID_PATH(self.uuids[ref]))
            for pad in fp.Pads():
                n = c.pins.get(pad.GetNumber())
                if n:
                    pad.SetNet(self.netinfo[n])
            self.board.Add(fp)
            self.fps[ref] = fp

    def place(self):
        # nos footprints de furo passante da biblioteca do KiCad a origem é o pino 1
        for ref, (x, y, r) in POS.items():
            fp = self.fps[ref]
            fp.SetOrientationDegrees(r)
            fp.SetPosition(V(x, y))
        for i, (x, y) in enumerate(FUROS, start=1):
            fp = self.fps[f'H{i}']
            fp.SetPosition(V(x, y))
            fp.Reference().SetVisible(False)
            for pad in fp.Pads():
                pad.SetSize(V(PAD_FURO, PAD_FURO))
        self.place_gpio()
        self.refs()
        faltam = [r for r in self.fps if r not in POS and not r.startswith('H') and r != 'J2']
        if faltam:
            raise SystemExit(f'sem posição: {faltam}')

    def refs(self):
        for ref, fp in self.fps.items():
            t = fp.Reference()
            if ref in REFS:
                if REFS[ref] is None:
                    t.SetVisible(False)
                    continue
                x, y, a = REFS[ref]
            elif ref.startswith(NO_CORPO) and not ref.startswith('D4') and ref[0] in 'RDC' and ref not in (
                    'D4', 'D5', 'D6', 'D7', 'C1', 'C3'):
                pads = {p.GetNumber(): p.GetPosition() for p in fp.Pads()}
                a1, a2 = pads['1'], pads['2']
                x, y = TO((a1.x + a2.x) / 2), TO((a1.y + a2.y) / 2)
                a = 90 if abs(a1.x - a2.x) < abs(a1.y - a2.y) else 0
                t.SetTextSize(V(0.8, 0.8))
                t.SetTextThickness(MM(0.12))
            else:
                continue
            t.SetPosition(V(x, y))
            t.SetTextAngleDegrees(a)

    def place_gpio(self):
        """Soquete fêmea 2x20 na face de baixo: pino 1 em GPIO_P1, pino 2 na fileira da borda."""
        fp = self.fps['J2']
        fp.Flip(fp.GetPosition(), False)
        want = {'1': GPIO_P1, '2': (GPIO_P1[0], GPIO_P1[1] - 2.54), '3': (GPIO_P1[0] + 2.54, GPIO_P1[1])}
        for ang in (0, 90, 180, 270):
            fp.SetOrientationDegrees(ang)
            fp.SetPosition(V(0, 0))
            pads = {p.GetNumber(): p.GetPosition() for p in fp.Pads()}
            off = pads['1']
            fp.SetPosition(pcbnew.VECTOR2I(MM(GPIO_P1[0]) - off.x, MM(GPIO_P1[1]) - off.y))
            pads = {p.GetNumber(): (TO(p.GetPosition().x), TO(p.GetPosition().y)) for p in fp.Pads()}
            if all(abs(pads[k][0] - v[0]) < 0.01 and abs(pads[k][1] - v[1]) < 0.01 for k, v in want.items()):
                fp.Reference().SetVisible(False)
                return
        raise SystemExit('não achei a orientação do soquete do GPIO')

    # ------------------------------------------------------------ contorno, rasgo e área do regulador
    def _seg(self, a, b, layer=pcbnew.Edge_Cuts, w=0.1):
        s = pcbnew.PCB_SHAPE(self.board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*a))
        s.SetEnd(V(*b))
        s.SetLayer(layer)
        s.SetWidth(MM(w))
        self.board.Add(s)

    def _arc(self, c, start, ang=90):
        a = pcbnew.PCB_SHAPE(self.board, pcbnew.SHAPE_T_ARC)
        a.SetCenter(V(*c))
        a.SetStart(V(*start))
        a.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T), True)
        a.SetLayer(pcbnew.Edge_Cuts)
        a.SetWidth(MM(0.1))
        self.board.Add(a)

    def outline(self):
        r = R_CANTO
        for a, b in (((r, 0), (W - r, 0)), ((W, r), (W, H - r)), ((W - r, H), (r, H)), ((0, H - r), (0, r))):
            self._seg(a, b)
        for (cx, cy), sa in (((r, r), 180), ((W - r, r), 270), ((W - r, H - r), 0), ((r, H - r), 90)):
            self._arc((cx, cy), (cx + r * math.cos(math.radians(sa)), cy + r * math.sin(math.radians(sa))))
        # rasgo do cabo da câmera: retângulo de cantos arredondados (raio = metade da altura)
        cx, cy, w, h = RASGO
        rr = h / 2
        x1, x2 = cx - w / 2 + rr, cx + w / 2 - rr
        self._seg((x1, cy - rr), (x2, cy - rr))
        self._seg((x2, cy + rr), (x1, cy + rr))
        self._arc((x2, cy), (x2, cy - rr), 180)
        self._arc((x1, cy), (x1, cy + rr), 180)

    def tab_area(self):
        """Aba do LM2576 (GND) apoiada em cobre de GND com vias térmicas: o cobre das duas faces dissipa.
        Passe pasta térmica entre a aba e a placa antes de apertar o parafuso M3."""
        fp = self.fps['U1']
        ang = POS['U1'][2]
        p1 = POS['U1'][:2]
        loc = [(-1.2, -21.5), (8.0, -21.5), (8.0, -9.0), (-1.2, -9.0)]  # aba no sistema do footprint (pino 1 = 0,0)
        pts = [(p1[0] + q[0], p1[1] + q[1]) for q in (rot_pt(x, y, ang) for x, y in loc)]
        PG.add_zone(self.board, 'GND', pcbnew.F_Cu, pts, priority=2, clearance=0.3, min_w=0.3, thermal=False,
                    name='ABA_U1')
        hole = [p for p in fp.Pads() if not p.GetNumber()]
        hx, hy = (TO(hole[0].GetPosition().x), TO(hole[0].GetPosition().y)) if hole else (None, None)
        xs = sorted({round(x, 2) for x, _ in pts})
        ys = sorted({round(y, 2) for _, y in pts})
        gnd = self.netinfo['GND']
        for i in range(4):
            for j in range(5):
                x = xs[0] + 1.6 + i * (xs[-1] - xs[0] - 3.2) / 3
                y = ys[0] + 1.6 + j * (ys[-1] - ys[0] - 3.2) / 4
                if hx is not None and math.hypot(x - hx, y - hy) < 3.6:
                    continue
                v = pcbnew.PCB_VIA(self.board)
                v.SetPosition(V(x, y))
                v.SetWidth(MM(VIA_D))
                v.SetDrill(MM(VIA_DRILL))
                v.SetNet(gnd)
                self.board.Add(v)

    def keepouts(self):
        """Áreas proibidas para trilhas: aba do regulador (face de cima) e borda do rasgo da câmera."""
        ang, p1 = POS['U1'][2], POS['U1'][:2]
        loc = [(-1.6, -21.9), (8.4, -21.9), (8.4, -8.6), (-1.6, -8.6)]
        aba = [(p1[0] + q[0], p1[1] + q[1]) for q in (rot_pt(x, y, ang) for x, y in loc)]
        cx, cy, w, h = RASGO
        m = 0.9
        rasgo = [(cx - w / 2 - m, cy - h / 2 - m), (cx + w / 2 + m, cy - h / 2 - m),
                 (cx + w / 2 + m, cy + h / 2 + m), (cx - w / 2 - m, cy + h / 2 + m)]
        for pts, layers, vias, nm in ((aba, (pcbnew.F_Cu,), False, 'ABA_U1_SEM_TRILHA'),
                                      (rasgo, (pcbnew.F_Cu, pcbnew.B_Cu), True, 'RASGO_CSI')):
            z = pcbnew.ZONE(self.board)
            z.SetIsRuleArea(True)
            z.SetDoNotAllowTracks(True)
            z.SetDoNotAllowVias(vias)
            z.SetDoNotAllowCopperPour(False)
            z.SetDoNotAllowPads(False)
            z.SetDoNotAllowFootprints(False)
            ls = pcbnew.LSET()
            for ly in layers:
                ls.AddLayer(ly)
            z.SetLayerSet(ls)
            z.SetZoneName(nm)
            o = z.Outline()
            o.NewOutline()
            for x, y in pts:
                o.Append(MM(x), MM(y))
            self.board.Add(z)

    # ------------------------------------------------------------ roteamento
    def dsn_classes(self):
        groups = {k: [] for k in CLASSES}
        groups['Default'] = []
        for n in sorted(self.netinfo):
            groups[net_class(n)].append(n)
        out = []
        for cls, members in groups.items():
            if not members:
                continue
            w, c = (TRACK, CLEAR) if cls == 'Default' else CLASSES[cls][:2]
            q = ' '.join(f'"{m}"' if re.search(r'[\s()"]', m) else m for m in members)
            out.append(f'    (class {cls} {q}\n      (circuit\n        (use_via "Via[0-1]_800:400_um")\n      )\n'
                       f'      (rule\n        (width {w * 1000:.0f})\n        (clearance {c * 1000 + 10:.0f})\n      )\n    )')
        return '\n'.join(out)

    def route(self, pcb):
        base = os.path.splitext(pcb)[0]
        dsn, ses = base + '.dsn', base + '.ses'
        board = pcbnew.LoadBoard(pcb)
        assert pcbnew.ExportSpecctraDSN(board, dsn), 'falha exportando DSN'
        txt = open(dsn).read()
        txt = re.sub(r'\(plane GND \(polygon [FB]\.Cu [^)]*\)\)\s*', '', txt)
        i = txt.index('    (class kicad_default')
        j = txt.index('  (wiring')
        txt = txt[:i] + self.dsn_classes() + '\n' + txt[txt.rindex('  )', i, j):]
        open(dsn, 'w').write(txt)
        passes = os.environ.get('FR_PASSES', '40')
        cmd = ['xvfb-run', '-a', 'java', '-jar', FREEROUTING, '-de', dsn, '-do', ses, '-mp', passes, '-mt', '1',
               '-dct', '1']
        if os.path.exists(ses):
            os.remove(ses)
        t0 = time.time()
        with open(base + '-freerouting.log', 'w') as log:
            subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, timeout=1800)
        if not os.path.exists(ses) or os.path.getsize(ses) < 100:
            raise SystemExit('freerouting sem resultado')
        PG.VIA_D, PG.VIA_DRILL = VIA_D, VIA_DRILL
        n = PG.import_ses(board, ses)
        pcbnew.SaveBoard(pcb, board)
        return n, round(time.time() - t0)


def finalize(board):
    """Planos de GND nas duas faces, serigrafia e preenchimento."""
    m = 0.4
    full = [(m, m), (W - m, m), (W - m, H - m), (m, H - m)]
    names = {z.GetZoneName() for z in board.Zones()}
    texts = {d.GetText() for d in board.GetDrawings() if isinstance(d, pcbnew.PCB_TEXT)}
    for ly, nm in ((pcbnew.F_Cu, 'GND_TOP'), (pcbnew.B_Cu, 'GND_BOT')):
        if nm not in names:
            PG.add_zone(board, 'GND', ly, full, 0, clearance=0.3, min_w=0.3, name=nm)
    for txt, x, y, s, rot, side, just in SILK:
        if txt in texts:
            continue
        t = pcbnew.PCB_TEXT(board)
        t.SetText(txt)
        t.SetPosition(V(x, y))
        t.SetTextSize(V(s, s))
        t.SetTextThickness(MM(max(0.15, s * 0.15)))
        t.SetTextAngleDegrees(rot)
        if side == 'B':
            t.SetLayer(pcbnew.B_SilkS)
            t.SetMirrored(True)
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        else:
            t.SetLayer(pcbnew.F_SilkS)
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if just == 'L' else pcbnew.GR_TEXT_H_ALIGN_CENTER)
        board.Add(t)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def patch_pro(pro):
    d = json.load(open(pro))
    ns = d.setdefault('net_settings', {})
    base = {'clearance': CLEAR, 'track_width': TRACK, 'via_diameter': VIA_D, 'via_drill': VIA_DRILL,
            'microvia_diameter': 0.3, 'microvia_drill': 0.1, 'diff_pair_gap': 0.25, 'diff_pair_via_gap': 0.25,
            'diff_pair_width': 0.2, 'line_style': 0, 'wire_width': 6, 'bus_width': 12,
            'pcb_color': 'rgba(0, 0, 0, 0.000)', 'schematic_color': 'rgba(0, 0, 0, 0.000)'}
    ns['classes'] = [dict(base, name='Default')] + [dict(base, name=k, track_width=w, clearance=c)
                                                    for k, (w, c, _) in CLASSES.items()]
    ns['netclass_patterns'] = [{'netclass': k, 'pattern': p} for k, (_, _, ps) in CLASSES.items() for p in ps]
    ns.setdefault('meta', {'version': 3})
    json.dump(d, open(pro, 'w'), indent=2)


def main():
    kd, uu = sys.argv[1], sys.argv[2]
    pcb = os.path.join(kd, sch.PROJECT + '.kicad_pcb')
    if '--finalizar' in sys.argv:
        # as classes de rede vão para o .kicad_pro antes de carregar: o preenchimento usa as folgas certas
        patch_pro(os.path.splitext(pcb)[0] + '.kicad_pro')
        board = pcbnew.LoadBoard(pcb)
        finalize(board)
        pcbnew.SaveBoard(pcb, board)
        r = subprocess.run([sys.executable, '-c', f'import sys; sys.path.insert(0, {HERE!r}); import pcbgen, json; '
                            f'e, u, _ = pcbgen.drc({pcb!r}); print(json.dumps({{"drc_erros": e, "sem_conexao": u}}))'],
                           capture_output=True, text=True)
        print([ln for ln in r.stdout.splitlines() if ln.startswith('{')][-1])
        return
    uuids = json.load(open(uu)) if os.path.exists(uu) else {}
    g = Gen(kd, uuids)
    g.setup()
    g.nets()
    g.footprints()
    g.place()
    g.outline()
    g.tab_area()
    g.keepouts()
    pcbnew.SaveBoard(pcb, g.board)
    st = {'pcb': pcb}
    if '--noroute' not in sys.argv:
        n, secs = g.route(pcb)
        r = subprocess.run([sys.executable, os.path.abspath(__file__), kd, uu, '--finalizar'],
                           capture_output=True, text=True)
        fim = json.loads([ln for ln in r.stdout.splitlines() if ln.startswith('{')][-1])
        st.update({'segmentos': n, 'freerouting_s': secs, **fim})
    else:
        patch_pro(os.path.splitext(pcb)[0] + '.kicad_pro')
    print(json.dumps(st, ensure_ascii=False))


if __name__ == '__main__':
    main()
