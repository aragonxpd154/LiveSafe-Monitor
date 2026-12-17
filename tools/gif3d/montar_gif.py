#!/usr/bin/env python3
"""Monta o GIF do README: fundo escuro no estilo do painel do LiveSafe, título e os quadros do giro por cima.

python3 montar_gif.py <pasta-quadros> <saida.gif> "<título>" "<subtítulo>" "<etiqueta 1|etiqueta 2|...>" [fps]
Requer: Pillow, numpy, OpenCV e ffmpeg. Fonte DM Sans se houver (senão DejaVu Sans).
"""
import glob
import os
import subprocess
import sys
import tempfile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 800, 450
FUNDO_A, FUNDO_B = (13, 18, 23), (36, 47, 59)        # --bg do painel e um cinza-azulado
VERDE, TINTA, APAGADO, LINHA = (52, 194, 122), (228, 233, 238), (139, 153, 167), (52, 65, 78)


def fonte(tam, peso="Regular"):
    for f in ("/usr/share/fonts/truetype/google-fonts/ofl/dmsans/DMSans[opsz,wght].ttf",):
        if os.path.exists(f):
            ft = ImageFont.truetype(f, tam)
            try:
                ft.set_variation_by_name(peso)
            except Exception:
                pass
            return ft
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if peso == "Bold" else "DejaVuSans.ttf", tam)


def fundo(titulo, sub, etiquetas):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.clip(np.hypot((xx - W * 0.58) / W, (yy - H * 0.62) / H) / 0.75, 0, 1)[..., None]
    img = (np.array(FUNDO_B) * (1 - d) + np.array(FUNDO_A) * d).astype(np.uint8)
    im = Image.fromarray(img).convert("RGBA")
    # grade de pontos discreta
    pts = Image.new("RGBA", (W, H))
    dp = ImageDraw.Draw(pts)
    for y in range(18, H, 22):
        for x in range(18, W, 22):
            dp.point((x, y), fill=(255, 255, 255, 16))
    im.alpha_composite(pts)
    # luz no chão, embaixo do modelo
    luz = Image.new("L", (W, H))
    ImageDraw.Draw(luz).ellipse((W * 0.18, H * 0.56, W * 0.98, H * 1.02), fill=60)
    luz = luz.filter(ImageFilter.GaussianBlur(60))
    im.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (W, H), 180)] * 3, luz)))
    return np.array(im)


def letreiro(titulo, sub, etiquetas):
    """Título e etiquetas, numa camada que vai por cima do modelo."""
    im = Image.new("RGBA", (W, H))
    sombra = Image.new("RGBA", (W, H))
    ImageDraw.Draw(sombra).rounded_rectangle((10, 18, 360, 112), 20, fill=(13, 18, 23, 120))
    im.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(14)))
    dr = ImageDraw.Draw(im)
    # marca: LED verde + LiveSafe
    dr.ellipse((28, 34, 40, 46), fill=VERDE)
    halo = Image.new("RGBA", (W, H))
    ImageDraw.Draw(halo).ellipse((22, 28, 46, 52), fill=(*VERDE, 90))
    im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(5)))
    dr = ImageDraw.Draw(im)
    dr.ellipse((29, 35, 39, 45), fill=VERDE)
    dr.text((52, 27), "LiveSafe", font=fonte(26, "Bold"), fill=TINTA)
    dr.text((28, 64), titulo, font=fonte(19, "Medium"), fill=TINTA)
    dr.text((28, 89), sub, font=fonte(14), fill=APAGADO)
    # etiquetas no rodapé
    x = 28
    for t in [e for e in etiquetas.split("|") if e]:
        ft = fonte(12, "Medium")
        w = dr.textlength(t, font=ft)
        dr.rounded_rectangle((x, H - 40, x + w + 20, H - 16), 12, fill=(34, 43, 53, 230), outline=LINHA)
        dr.text((x + 10, H - 35), t, font=ft, fill=TINTA)
        x += w + 28
    return np.array(im)


def main():
    pasta, saida, titulo, sub, etiquetas = sys.argv[1:6]
    fps = sys.argv[6] if len(sys.argv) > 6 else "15"
    bg = fundo(titulo, sub, etiquetas).astype(np.float32)
    topo = letreiro(titulo, sub, etiquetas).astype(np.float32)
    ta = topo[..., 3:4] / 255.0
    with tempfile.TemporaryDirectory() as tmp:
        for i, f in enumerate(sorted(glob.glob(os.path.join(pasta, "q*.png")))):
            q = cv2.imread(f, cv2.IMREAD_UNCHANGED)                         # BGRA, 2× o tamanho final
            q = cv2.resize(q, (W, H), interpolation=cv2.INTER_AREA)
            q = cv2.cvtColor(q, cv2.COLOR_BGRA2RGBA).astype(np.float32)
            a = q[..., 3:4] / 255.0
            rgb = q[..., :3] * a + bg[..., :3] * (1 - a)
            rgb = topo[..., :3] * ta + rgb * (1 - ta)
            cv2.imwrite(os.path.join(tmp, f"f{i:03d}.png"), cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2BGR))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", fps, "-i", os.path.join(tmp, "f%03d.png"),
                        "-vf", "split[a][b];[a]palettegen=max_colors=200:stats_mode=full[p];"
                               "[b][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle",
                        "-loop", "0", saida], check=True)
    print("✓", saida, f"{os.path.getsize(saida) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
