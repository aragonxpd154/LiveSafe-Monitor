#!/usr/bin/env python3
"""Gera o EDID que a LiveSafe Lite carrega no TC358743 (deploy/lite/edid-livesafe-lite.txt).

O Raspberry Pi 4 recebe o TC358743 em 2 vias CSI-2: aguenta até 74,25 MHz de pixel (720p60 ou 1080p30).
Este EDID só anuncia o que cabe nisso, com 720p60 como preferido, para o conversor/receptor de TV não
mandar 1080p60 (que não seria capturado):
  preferido 1280x720p60; também 720p50, 1080p30/25/24, 576p50, 480p60 e 640x480; áudio LPCM 2 canais.

Uso: python3 tools/edid_lite.py   (confira com: edid-decode --check deploy/lite/edid-livesafe-lite.txt)
Projeto: Marcos Silva dos Santos (MarcosObel) - MIT
"""
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAIDA = os.path.join(RAIZ, 'deploy', 'lite', 'edid-livesafe-lite.txt')


def soma(b):
    return (256 - sum(b) % 256) % 256


def dtd(clk_khz, ha, hb, va, vb, hso, hsw, vso, vsw, mm=(800, 450)):
    c = clk_khz // 10
    hmm, vmm = mm
    return bytes([c & 0xFF, c >> 8, ha & 0xFF, hb & 0xFF, ((ha >> 8) << 4) | (hb >> 8), va & 0xFF, vb & 0xFF,
                  ((va >> 8) << 4) | (vb >> 8), hso & 0xFF, hsw & 0xFF, ((vso & 0xF) << 4) | (vsw & 0xF),
                  ((hso >> 8) << 6) | ((hsw >> 8) << 4) | ((vso >> 4) << 2) | (vsw >> 4),
                  hmm & 0xFF, vmm & 0xFF, ((hmm >> 8) << 4) | (vmm >> 8), 0, 0, 0x1E])


def texto(tag, s):
    s = s.encode('ascii')[:13]
    if len(s) < 13:
        s += b'\n' + b' ' * (12 - len(s))
    return bytes([0, 0, 0, tag, 0]) + s


def base():
    b = bytearray(b'\x00\xff\xff\xff\xff\xff\xff\x00')
    letras = 'LSF'
    mid = ((ord(letras[0]) - 64) << 10) | ((ord(letras[1]) - 64) << 5) | (ord(letras[2]) - 64)
    b += bytes([mid >> 8, mid & 0xFF, 0x01, 0x00, 0, 0, 0, 0, 48, 2026 - 1990, 1, 3])
    b += bytes([0x80, 80, 45, 120, 0x0E])                                   # digital, 80x45 cm, gama 2,2, RGB, sRGB
    b += bytes([0xEE, 0x91, 0xA3, 0x54, 0x4C, 0x99, 0x26, 0x0F, 0x50, 0x54])  # cromaticidade sRGB
    b += bytes([0x21, 0x08, 0x00])                                         # 640x480, 800x600, 1024x768 @60
    b += bytes([0x81, 0xC0]) + bytes([0x01, 0x01]) * 7                     # 1280x720@60
    b += dtd(74250, 1280, 370, 720, 30, 110, 40, 5, 5)                     # 720p60 (preferido)
    b += dtd(74250, 1920, 280, 1080, 45, 88, 44, 4, 5)                     # 1080p30
    b += bytes([0, 0, 0, 0xFD, 0, 23, 61, 15, 50, 8, 0, 0x0A]) + b' ' * 6   # limites: 23-61 Hz, 15-50 kHz, 80 MHz
    b += texto(0xFC, 'LiveSafe Lite')
    b += bytes([1])
    b.append(soma(b))
    assert len(b) == 128
    return bytes(b)


def cta():
    vics = [4, 19, 34, 33, 32, 18, 17, 3, 2, 1]   # 720p60 (o nativo é o DTD 1), 720p50, 1080p30/25/24, 576p, 480p, VGA
    blocos = bytes([(2 << 5) | len(vics)]) + bytes(vics)
    blocos += bytes([(1 << 5) | 3, 0x09, 0x07, 0x07])     # LPCM 2 canais, 32/44,1/48 kHz, 16/20/24 bits
    blocos += bytes([(4 << 5) | 3, 0x01, 0x00, 0x00])     # alto-falantes: FL/FR
    blocos += bytes([(7 << 5) | 2, 0x00, 0x4A])           # VCDB: RGB com faixa selecionável, TI/CE sem overscan
    blocos += bytes([(3 << 5) | 5, 0x03, 0x0C, 0x00, 0x10, 0x00])  # HDMI VSDB, endereço físico 1.0.0.0
    b = bytearray([0x02, 0x03, 4 + len(blocos), 0x80 | 0x40 | 1]) + blocos   # underscan, áudio básico, 1 DTD nativo
    b += bytes(127 - len(b))
    b.append(soma(b))
    assert len(b) == 128
    return bytes(b)


def main():
    edid = base() + cta()
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    with open(SAIDA, 'w') as f:
        for i in range(0, len(edid), 16):
            f.write(' '.join(f'{x:02x}' for x in edid[i:i + 16]) + '\n')
    print(SAIDA)


if __name__ == '__main__':
    main()
