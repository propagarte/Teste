"""Materiais fotografados (Poly Haven, CC0): baixa, ajusta a cor à paleta do jogo e grava <nome>_{cor,normal,orm}.webp.

Uso: python arte/fotos.py jogo/texturas [nome ...]      (os originais ficam em cache, fora do repositório)
"""
import io, json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

CACHE = os.environ.get("FOTOS_CACHE", os.path.expanduser("~/.cache/drone-rush-fotos"))
N = 1024
# nome no jogo: (foto, cor média desejada ou None, giro em quartos de volta, contraste, ganho da rugosidade)
MATERIAIS = {
    "reboco": ("white_stucco_02", (216, 211, 201), 0, .85, 1.0),
    "pedra_rua": ("cobblestone_floor_13", (136, 128, 116), 0, .9, .92),
    "laje_pedra": ("marble_01", (142, 132, 115), 0, 1.0, .95),
    "parede_pedra": ("stone_wall", (137, 126, 109), 0, 1.0, 1.0),
    "madeira": ("wood_floor_worn", (96, 60, 35), 1, .9, 1.0),
    "madeira_pintada": ("distressed_painted_planks", (203, 200, 195), 0, .8, .85),
    "concreto": ("concrete_wall_008", (137, 135, 131), 0, 1.0, 1.0),
    "casca": ("bark_brown_02", (74, 63, 50), 0, 1.0, 1.0),
    "tecido": ("rough_linen", (206, 204, 199), 0, 1.0, 1.0),
    "grama": ("forrest_ground_01", (92, 90, 48), 0, .9, 1.0),
    "terra": ("brown_mud_dry", (112, 88, 62), 0, .9, 1.0),
    "areia": ("sand_01", (131, 115, 86), 0, .9, 1.0),
    # Distrito Neon
    "asfalto": ("clean_asphalt", (44, 45, 48), 0, 1.0, 1.0),
    "asfalto_gasto": ("asphalt_02", (56, 56, 58), 0, 1.0, 1.0),
    "calcada": ("concrete_tiles_02", (92, 91, 92), 0, 1.0, 1.0),
    "concreto_forma": ("concrete_wall_001", (128, 127, 124), 0, 1.0, 1.0),
    "pastilha": ("rectangular_facade_tiles", (150, 150, 150), 0, 1.0, .7),
    "placa_fachada": ("concrete_tile_facade", (120, 121, 126), 0, 1.0, .9),
    "porta_enrolar": ("painted_metal_shutter", (150, 152, 156), 0, 1.0, .9),
    "chapa_xadrez": ("metal_plate", (120, 120, 122), 0, .5, .8),
    "telha_metal": ("corrugated_iron_02", (120, 122, 126), 0, 1.0, .9),
    "granito": ("granite_tile", (62, 63, 68), 0, 1.0, .6),
    "tijolo": ("brick_wall_001", (112, 72, 58), 0, 1.0, 1.0),
    "container": ("container_side", (170, 170, 170), 0, .8, .9),
    # Vale dos Trilhos
    "brita": ("bicolour_gravel", (116, 110, 101), 0, 1.0, 1.0),
    "telha_barro": ("clay_roof_tiles", (112, 62, 38), 0, .9, 1.0),
    "tabua_velha": ("weathered_planks", (104, 90, 76), 0, 1.0, 1.0),
    "zinco_velho": ("worn_corrugated_iron", (112, 108, 104), 0, 1.0, .9),
    # Porto Azul
    "cais": ("concrete_floor_worn_001", (142, 138, 129), 0, 1.0, 1.0),
    "chapa_navio": ("blue_metal_plate", (168, 168, 168), 0, .55, 1.0),
}
CINZA = {"chapa_navio"}  # a tinta quem dá é o jogo: da foto ficam só as emendas, os riscos e a ferrugem
CHAO = ["grama", "pedra_rua", "laje_pedra", "terra", "areia", "cais", "asfalto_gasto"]  # as duas últimas só no Porto Azul


def pega(u):
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "asset-fetch/1.0"}), timeout=60).read()
        except Exception as e:
            erro = e
    raise erro


def guarda(nome, busca):
    p = os.path.join(CACHE, nome)
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        b = busca()
        open(p, "wb").write(b)
    return open(p, "rb").read()


def info(foto):
    return json.loads(guarda(f"{foto}/arquivos.json", lambda: pega(f"https://api.polyhaven.com/files/{foto}")))


def foto(nome, mapa, res="1k", fmt="jpg"):
    d = info(nome)
    k = {c.lower(): c for c in d}.get(mapa.lower())
    if not k:
        return None
    b = guarda(f"{nome}/{mapa}_{res}.{fmt}", lambda: pega(d[k][res][fmt]["url"]))
    im = Image.open(io.BytesIO(b))
    if im.mode.startswith("I"):
        a = np.asarray(im).astype(float)
        return a / 65535.0
    return np.asarray(im.convert("RGB")).astype(float) / 255


def quadrado(a):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8"))
    return a if im.size == (N, N) else np.asarray(im.resize((N, N), Image.LANCZOS)).astype(float) / 255


def grava(a, p, q):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8")).save(p, quality=q, method=6)


def converte(pasta, nome):
    f, media, giro, contraste, rug = MATERIAIS[nome]
    c, n, arm = foto(f, "Diffuse"), foto(f, "nor_gl"), foto(f, "arm")
    alt = foto(f, "Displacement", fmt="jpg") if "Displacement" in info(f) else None
    c, n = quadrado(c), quadrado(n)
    arm = quadrado(arm) if arm is not None else np.dstack([np.ones((N, N)), np.full((N, N), .8), np.zeros((N, N))])
    h = quadrado(alt)[..., 0] if alt is not None else c.mean(2)
    lo, hi = np.percentile(h, 1), np.percentile(h, 99)
    h = np.clip((h - lo) / max(hi - lo, 1e-3), 0, 1)
    if nome in CINZA:
        c = np.repeat((c @ np.array([.3, .4, .3]))[..., None], 3, axis=2)
    if media is not None:  # a paleta do jogo manda na média; a fotografia manda na variação
        m = np.array(media) / 255
        c = m * (1 + (c / np.maximum(c.mean((0, 1)), .02) - 1) * contraste)
    for _ in range(giro):
        c, arm, h, n = np.rot90(c), np.rot90(arm), np.rot90(h), np.rot90(n)
        n = np.dstack([1 - n[..., 1], n[..., 0], n[..., 2]])
    grava(c, f"{pasta}/{nome}_cor.webp", 90)
    grava(n, f"{pasta}/{nome}_normal.webp", 92)
    grava(np.dstack([arm[..., 0], arm[..., 1] * rug, h]), f"{pasta}/{nome}_orm.webp", 88)
    return nome


def chao(pasta):
    """Empilha as camadas do chão para virar um array de texturas no motor."""
    for t, q in (("cor", 90), ("normal", 92), ("orm", 88)):
        fila = [np.asarray(Image.open(f"{pasta}/{n}_{t}.webp").convert("RGB")) for n in CHAO]
        Image.fromarray(np.vstack(fila)).save(f"{pasta}/chao_{t}.webp", quality=q, method=6)


if __name__ == "__main__":
    pasta = sys.argv[1]
    sel = sys.argv[2:] or list(MATERIAIS)
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(lambda n: converte(pasta, n), sel):
            print("ok", r, flush=True)
    if set(sel) & set(CHAO):
        chao(pasta)
        for n in ("grama", "terra", "areia", "cais"):  # só entram no jogo pelo array do chão
            for t in ("cor", "normal", "orm"):
                os.remove(f"{pasta}/{n}_{t}.webp")
