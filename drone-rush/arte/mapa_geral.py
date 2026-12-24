"""Junta num mapa só, para o painel de voo e a tela Mapa: Vila, Festival e Neon (mundo.py), Vale (vale_mapa.py) e Porto (porto_mapa.py).
Cobre x -480..480 e z -480..480, a 2 px/m. Uso: python mapa_geral.py (depois dos três)"""
from relevo import *
from PIL import Image

LADO = 960
TEX = os.path.join(AQUI, "..", "jogo", "texturas")


def natureza(x0, z0, w, d, passo=2.0):
    """Mata, praia e mar vistos de cima, para o que fica entre os bairros."""
    ex, ez = np.meshgrid(x0 + (np.arange(int(w / passo)) + .5) * passo, z0 + (np.arange(int(d / passo)) + .5) * passo)
    h = altura(ex, ez)
    a0, a1 = np.gradient(h, passo)
    c = np.array([.13, .19, .15]) * (1 + np.clip((a0 + a1) * .35, -.35, .45))[..., None]
    c[(h < .9) & (ez > 200)] = (.38, .36, .28)
    c[h < AGUA_Y] = (.07, .20, .30)
    return Image.fromarray((np.clip(c, 0, 1) * 255).astype("uint8")).resize((int(w * 2), int(d * 2)), Image.BICUBIC)


if __name__ == "__main__":
    m = natureza(-480, -480, LADO, LADO)
    for n, x, z in (("vila", -160, -480), ("vale", VALE[0], VALE[1]), ("porto", PORTO[0], PORTO[1])):
        m.paste(Image.open(f"{AQUI}/mapas/{n}.webp").convert("RGB"), (int((x + 480) * 2), int((z + 480) * 2)))
    m.save(f"{TEX}/mapa_geral.webp", quality=88, method=6)
    print("  mapa geral", m.size, flush=True)
