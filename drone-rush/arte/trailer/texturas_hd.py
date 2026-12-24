"""Os mesmos materiais fotografados do jogo, em 2048 pixels, para o trailer.  Uso: python arte/trailer/texturas_hd.py PASTA"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from concurrent.futures import ProcessPoolExecutor
import fotos as F
from PIL import Image
import numpy as np

F.N = 2048
_foto = F.foto
F.foto = lambda nome, mapa, res="2k", fmt="jpg": _foto(nome, mapa, "2k", fmt)
F.grava = lambda a, p, q: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8")).save(p.replace(".webp", ".jpg"), quality=95, subsampling=0)


def um(n):
    if not os.path.exists(f"{sys.argv[1]}/{n}_orm.jpg"):
        F.converte(sys.argv[1], n)
    return n


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        print(len(list(ex.map(um, F.MATERIAIS))), "materiais")
