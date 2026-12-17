#!/usr/bin/env python3
"""Faixa do topo do README (docs/imagens/readme/banner.png), no mesmo estilo dos GIFs.

python3 banner.py <quadro-da-caixa.png> <saida.png>   (o quadro sai do girar.mjs, com fundo transparente)
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from montar_gif import APAGADO, FUNDO_A, FUNDO_B, LINHA, TINTA, VERDE, fonte

W, H, R = 1600, 440, 28


def main():
    quadro, saida = sys.argv[1:3]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.clip(np.hypot((xx - W * 0.72) / W, (yy - H * 0.6) / H) / 0.7, 0, 1)[..., None]
    im = Image.fromarray((np.array(FUNDO_B) * (1 - d) + np.array(FUNDO_A) * d).astype(np.uint8)).convert("RGBA")
    pts = Image.new("RGBA", (W, H))
    dp = ImageDraw.Draw(pts)
    for y in range(20, H, 24):
        for x in range(20, W, 24):
            dp.point((x, y), fill=(255, 255, 255, 18))
    im.alpha_composite(pts)
    # caixa à direita
    q = Image.open(quadro).convert("RGBA")
    q = q.crop(q.getchannel("A").getbbox())
    k = 350 / q.height
    q = q.resize((int(q.width * k), 350), Image.LANCZOS)
    luz = Image.new("L", (W, H))
    ImageDraw.Draw(luz).ellipse((W - q.width - 120, H * 0.45, W + 40, H * 1.1), fill=70)
    im.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (W, H), 180)] * 3, luz.filter(ImageFilter.GaussianBlur(70)))))
    im.alpha_composite(q, (W - q.width - 70, (H - q.height) // 2 + 10))
    # textos
    halo = Image.new("RGBA", (W, H))
    ImageDraw.Draw(halo).ellipse((62, 96, 102, 136), fill=(*VERDE, 110))
    im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(9)))
    dr = ImageDraw.Draw(im)
    dr.ellipse((72, 106, 92, 126), fill=VERDE)
    dr.text((112, 80), "LiveSafe Monitor", font=fonte(64, "Bold"), fill=TINTA)
    dr.text((72, 170), "Monitoração de vídeo e áudio para TV e rádio,", font=fonte(28), fill=APAGADO)
    dr.text((72, 206), "feita para rodar no Raspberry Pi.", font=fonte(28), fill=APAGADO)
    x, y = 72, 290
    for t in ("Congelamento", "Tela preta", "Silêncio", "Sem sinal", "Traps SNMP", "HLS ao vivo"):
        ft = fonte(19, "Medium")
        w = dr.textlength(t, font=ft)
        if x + w + 30 > 900:
            x, y = 72, y + 50
        dr.rounded_rectangle((x, y, x + w + 30, y + 38), 19, fill=(34, 43, 53, 235), outline=LINHA, width=2)
        dr.text((x + 15, y + 7), t, font=ft, fill=TINTA)
        x += w + 42
    # cantos arredondados
    mascara = Image.new("L", (W, H))
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, W - 1, H - 1), R, fill=255)
    im.putalpha(mascara)
    im.save(saida)
    print("✓", saida)


if __name__ == "__main__":
    main()
