"""Imagens com texto: pele do bumbo e letreiros. Uso: python arte/letreiros.py jogo/texturas"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
F = lambda peso, t: ImageFont.truetype(os.path.join(AQUI, "..", "jogo", "fontes", f"barlow-condensed-latin-{peso}-normal.woff2"), t)


def bumbo(p):
    N = 1024
    im = Image.new("RGB", (N, N), (14, 13, 16))
    d = ImageDraw.Draw(im)
    for i in range(48):
        a = 2 * math.pi * i / 48
        c = [(236, 150, 44), (214, 84, 60), (150, 44, 96)][i % 3]
        d.polygon([(N / 2, N / 2), (N / 2 + 520 * math.cos(a), N / 2 + 520 * math.sin(a)), (N / 2 + 520 * math.cos(a + .055), N / 2 + 520 * math.sin(a + .055))], fill=c)
    d.ellipse((N / 2 - 330, N / 2 - 330, N / 2 + 330, N / 2 + 330), fill=(14, 13, 16), outline=(240, 226, 196), width=14)
    d.text((N / 2, N / 2 - 30), "AURORA", font=F(800, 226), fill=(240, 226, 196), anchor="mm")
    d.text((N / 2, N / 2 + 112), "AO VIVO", font=F(700, 74), fill=(236, 150, 44), anchor="mm")
    im.save(f"{p}/bumbo.webp", quality=92)


if __name__ == "__main__":
    bumbo(sys.argv[1])
