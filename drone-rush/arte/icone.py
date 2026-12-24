"""Ícone do aplicativo: o drone renderizado sobre o céu do fim de tarde.

Uso: python arte/icone.py jogo
"""
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageEnhance, ImageFilter

from comum import limpa, previa
from drone import MOTORES, corpo, garfo, gimbal, helice

CORES = {"drone_cor": (.90, .19, .02), "drone_branco": (.82, .82, .80), "drone_escuro": (.03, .03, .035), "grafite": (.07, .075, .085),
         "carbono": (.045, .045, .05), "metal": (.55, .55, .57), "lente": (.004, .004, .010), "cobre": (.75, .30, .12),
         "borracha": (.02, .02, .02), "helice": (.03, .03, .035)}


def monta():
    limpa()
    p = {}
    for f in (corpo, gimbal, garfo, helice):
        m = f()
        p[m.nome] = m.objeto(256)
    for mt in bpy.data.materials:
        no = mt.node_tree and mt.node_tree.nodes.get("Principled BSDF")
        if not no:
            continue
        if mt.name in CORES:
            no.inputs["Base Color"].default_value = CORES[mt.name] + (1,)
        no.inputs["Roughness"].default_value = {"metal": .28, "lente": .03, "drone_cor": .26, "drone_branco": .32, "cobre": .3}.get(mt.name, .42)
        no.inputs["Metallic"].default_value = 1.0 if mt.name in ("metal", "cobre") else 0
        if mt.name.startswith("led"):
            no.inputs["Emission Color"].default_value = (.6, .9, 1, 1) if "frente" in mt.name else (1, .05, .02, 1)
            no.inputs["Emission Strength"].default_value = 6
    g = Vector((0, .128, -.066))
    p["drone_gimbal"].location = g
    p["drone_garfo"].location = g
    h = p["drone_helice"]
    for i, pos in enumerate(MOTORES):
        o = h if i == 0 else h.copy()
        if i:
            bpy.context.scene.collection.objects.link(o)
        o.location = Vector(pos) + Vector((0, 0, .012))
        o.rotation_euler.z = i * .7 + .5


def fundo(n):
    """Céu do fim de tarde com o sol atrás do drone."""
    y, x = np.mgrid[0:n, 0:n] / (n - 1)
    alto, baixo = np.array([38, 34, 66]), np.array([255, 138, 52])
    t = np.clip(y * 1.15, 0, 1)[..., None] ** 1.25
    c = alto * (1 - t) + baixo * t
    d = np.hypot(x - .5, y - .60)[..., None]
    c = c + np.array([255, 190, 110]) * np.exp(-(d / .23) ** 2) * .55
    sol = 1 / (1 + np.exp((d - .165) * n * .8))
    c = c * (1 - sol) + np.array([255, 226, 168]) * sol
    # serra ao longe
    s = .80 + .035 * np.sin(x * 9 + 1.2) + .022 * np.sin(x * 21) + .010 * np.sin(x * 47 + 2)
    m = 1 / (1 + np.exp(-(y - s) * n * .8))[..., None]
    c = c * (1 - m) + np.array([46, 30, 52]) * m
    return Image.fromarray(np.clip(c, 0, 255).astype("uint8")).convert("RGBA")


def encaixa(d, n, larg):
    """Centraliza o drone num quadro de n pixels ocupando a fração `larg`."""
    d = d.crop(d.getbbox())
    e = n * larg / d.width
    d = d.resize((round(d.width * e), round(d.height * e)), Image.LANCZOS)
    q = Image.new("RGBA", (n, n))
    q.alpha_composite(d, ((n - d.width) // 2, round(n * .53 - d.height / 2)))
    return q


if __name__ == "__main__":
    dest = sys.argv[1]
    monta()
    bpy.context.scene.render.film_transparent = True
    arq = os.path.join(tempfile.mkdtemp(), "drone.png")
    previa(None, arq, (.36, .66, .27), (0, 0, -.01), sol=(48, 0, -205), amostras=48, lente=42, chao=False, res=(1500, 1000))
    d = ImageEnhance.Color(Image.open(arq).convert("RGBA")).enhance(1.35)

    N = 1024
    # adaptativo: o Android recorta as bordas, então o drone fica nos 66% do meio
    fundo(N).resize((432, 432), Image.LANCZOS).convert("RGB").save(f"{dest}/icone_fundo.png", optimize=True)
    encaixa(d, N, .60).resize((432, 432), Image.LANCZOS).save(f"{dest}/icone_frente.png", optimize=True)
    # inteiro: mesma cena já recortada, com cantos redondos
    f = fundo(N)
    q = encaixa(d, N, .84)
    sombra = Image.new("RGBA", (N, N), (20, 8, 20, 0))
    sombra.putalpha(q.getchannel("A").filter(ImageFilter.GaussianBlur(16)).point(lambda v: v * .45))
    f.alpha_composite(sombra, (0, 14))
    f.alpha_composite(q)
    yy, xx = np.mgrid[0:N, 0:N] + .5
    r = N * .22
    dx, dy = np.maximum(np.abs(xx - N / 2) - (N / 2 - r), 0), np.maximum(np.abs(yy - N / 2) - (N / 2 - r), 0)
    f.putalpha(Image.fromarray((np.clip(r - np.hypot(dx, dy) + .5, 0, 1) * 255).astype("uint8")))
    f.resize((512, 512), Image.LANCZOS).save(f"{dest}/icone.png", optimize=True)
    f.resize((192, 192), Image.LANCZOS).save(f"{dest}/icone_192.png", optimize=True)
