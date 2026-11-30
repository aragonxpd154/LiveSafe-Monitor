#!/usr/bin/python3
"""Arquivos de fabricação da LiveSafe Lite v1.0 (Marcos Silva dos Santos).

Gera em hardware/fabricacao/livesafe-lite/:
  livesafe-lite-gerber.zip   Gerber das 2 camadas + máscara, serigrafia, contorno e furação (qualquer fabricante)
  lista-de-compras.csv       o que pedir na loja de eletrônica (agrupado por valor, com quantidade e observação)
  lista-de-materiais.csv     lista completa por referência
  montagem-topo.pdf          desenho de montagem (contornos, referências)
  camadas.pdf                uma página por camada de cobre
  mapa-de-furacao-*.pdf      furação
  livesafe-lite.step         modelo 3D mecânico (gerado pelo tools/render3d.py livesafe-lite)
  relatorio-drc.txt          resultado do DRC

Não há montagem SMD: todos os componentes são de furo passante e soldados à mão.
Uso: /usr/bin/python3 fabricacao_lite.py <arquivo.kicad_pcb> <pasta_saida>
"""
import csv
import os
import sys
from collections import OrderedDict

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import designs_lite  # noqa: E402
import fabricacao as F  # noqa: E402

F.LAYERS = 'F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts'

# valor do esquema -> (como pedir na loja, observação)
LOJA = {
    'LM2576T-5.0': ('Regulador LM2576T-5.0 (TO-220, 5 pinos)', 'Versão fixa de 5 V. Serve o LM2596T-5.0 (mesma pinagem).'),
    '1N5822': ('Diodo Schottky 1N5822 (3 A / 40 V)', 'Também serve SR340, SB340 ou 1N5821.'),
    'P6KE18A': ('Diodo TVS P6KE18A (unidirecional, 600 W)', 'Supressor de surto na entrada de 12 V.'),
    '1N4148': ('Diodo 1N4148', 'Roda livre da ventoinha. Serve 1N4007.'),
    'BC337': ('Transistor NPN BC337 (TO-92)', 'Pinagem C-B-E. Serve BC337-25/-40; não use BC547 com ventoinha acima de 100 mA.'),
    '470uF 35V': ('Capacitor eletrolítico 470 µF × 35 V (10 mm, passo 5 mm)', 'Pode ser 25 V.'),
    '1000uF 10V': ('Capacitor eletrolítico 1000 µF × 10 V baixa ESR (10 mm, passo 5 mm)',
                   'Pode ser 16 V se couber no diâmetro de 10 mm.'),
    '100nF': ('Capacitor cerâmico disco 100 nF (104) × 50 V', 'Passo 5 mm.'),
    '100uH 3A': ('Indutor radial 100 µH × 3 A (diâmetro até 12 mm, passo 10 mm)',
                 'Tipo "choque" de núcleo de ferrite. Não use indutor de corrente baixa (esquenta e satura).'),
    '2,5 A retardo': ('Fusível de vidro 5×20 mm 2,5 A retardado (T2,5A) + par de clipes porta-fusível de PCI',
                      'Os clipes são soldados na placa.'),
    '3 A': ('Fusível rearmável PTC 3 A (RXEF300 / MF-R300)', 'Protege os 5 V do Raspberry Pi.'),
    '12 V': ('Borne KRE de 2 vias (passo 5,08 mm)', 'Entrada de 12 V.'),
    'Raspberry Pi GPIO': ('Barra de pinos fêmea 2×20 (passo 2,54 mm, 180°)',
                          'Montada EMBAIXO da placa. Com dissipador no Pi, use a versão "stacking" (pinos longos).'),
    'I2S': ('Barra de pinos macho 1×4 (passo 2,54 mm, 180°)', 'Áudio I2S do módulo de captura.'),
    'Ventoinha 12 V': ('Conector KK/Molex 2 vias macho 90° ou 180° (passo 2,54 mm)', 'Ou solde os fios direto.'),
    'M2,5': (None, None),
}
EXTRAS = [  # o que não está na placa mas a Lite precisa
    (1, 'Módulo de captura HDMI -> CSI-2 com TC358743 e saída de áudio I2S (ex.: Geekworm C790)',
     'Liga no conector CAMERA do Pi pelo cabo flat de 15 vias. Módulo sem I2S captura só o vídeo.'),
    (1, 'Raspberry Pi 4 (2 GB ou mais) + cartão microSD de 16 GB ou mais', ''),
    (4, 'Espaçador M2,5 × 11 mm macho-fêmea + parafuso M2,5 × 6 mm', 'Com o soquete comum. Com soquete alto: 16 mm.'),
    (1, 'Parafuso M3 × 8 mm + porca + arruela, e um pouco de pasta térmica', 'Fixa o LM2576 deitado sobre a placa.'),
    (1, 'Ventoinha 12 V de 40 mm (até 300 mA)', 'Opcional.'),
    (4, 'Jumper fêmea-fêmea 10 cm', 'Liga o I2S (SCK, WFS, SD, GND) do módulo de captura ao J3.'),
    (1, 'Fonte 12 V / 2 A', 'O Pi recebe os 5 V pela placa; não ligue a fonte USB-C junto.'),
]


def lista(pcb, out):
    d = designs_lite.build()
    grupos = OrderedDict()
    for ref in sorted(d.comps, key=F.natkey):
        c = d.comps[ref]
        if c.value == 'M2,5':
            continue
        cor = ''
        if c.sym == 'LED_3MM':
            desc, obs = f'LED 3 mm {c.value.split(" ")[0]} difuso', 'Terminal longo = anodo (+).'
            cor = c.value
        elif c.sym == 'R_AX':
            desc, obs = f'Resistor {c.value} Ω 1/4 W (5% ou 1%)', ''
        else:
            desc, obs = LOJA.get(c.value, (c.value, ''))
        k = desc
        g = grupos.setdefault(k, {'refs': [], 'obs': obs, 'cor': cor})
        g['refs'].append(ref)
    with open(os.path.join(out, 'lista-de-compras.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['Qtd', 'Item (como pedir na loja)', 'Referências na placa', 'Observação'])
        for desc, g in grupos.items():
            w.writerow([len(g['refs']), desc, ' '.join(g['refs']), g['obs']])
        w.writerow([])
        w.writerow(['Qtd', 'Fora da placa', '', 'Observação'])
        for q, desc, obs in EXTRAS:
            w.writerow([q, desc, '', obs])
    board = pcbnew.LoadBoard(pcb)
    with open(os.path.join(out, 'lista-de-materiais.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['Referência', 'Valor', 'Footprint', 'Fabricante', 'Código', 'X (mm)', 'Y (mm)', 'Rotação', 'Face'])
        for ref in sorted(d.comps, key=F.natkey):
            c = d.comps[ref]
            fp = board.FindFootprintByReference(ref)
            p = fp.GetPosition()
            w.writerow([ref, c.value, c.fp, c.fab or '', c.mpn or '', f'{pcbnew.ToMM(p.x):.2f}',
                        f'{pcbnew.ToMM(p.y):.2f}', f'{fp.GetOrientationDegrees():.0f}',
                        'cima' if fp.GetLayer() == pcbnew.F_Cu else 'baixo'])
    return len(grupos)


def pdfs(pcb, out):
    F.run(['kicad-cli', 'pcb', 'export', 'pdf', '--layers', 'F.Fab,F.CrtYd,Edge.Cuts,F.SilkS', '--include-border-title',
           '-o', os.path.join(out, 'montagem-topo.pdf'), pcb])
    pages = []
    for ly in ('F.Cu', 'B.Cu'):
        p = os.path.join(out, f'_camada-{ly}.pdf')
        F.run(['kicad-cli', 'pcb', 'export', 'pdf', '--layers', f'{ly},Edge.Cuts', '--include-border-title', '-o', p,
               pcb])
        pages.append(p)
    from pypdf import PdfWriter
    wtr = PdfWriter()
    for p in pages:
        wtr.append(p)
    wtr.write(os.path.join(out, 'camadas.pdf'))
    for p in pages:
        os.remove(p)


def main():
    pcb, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    base = os.path.splitext(os.path.basename(pcb))[0]
    F.gerbers(pcb, out, base)
    n = lista(pcb, out)
    pdfs(pcb, out)
    res = F.drc(pcb, out)
    print({'itens_de_compra': n, **res})
    if res['erros'] or res['sem_conexao']:
        raise SystemExit('DRC com pendências: ver relatorio-drc.txt')


if __name__ == '__main__':
    main()
