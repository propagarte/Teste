"""Gera as texturas PBR do jogo (cor, normal e ORM) por código, sem imagens de terceiros.

ORM = oclusão (R), rugosidade (G), altura (B). Todas repetem sem emenda.
Uso: python texturas.py <pasta de saída>
"""
import sys, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy import ndimage as ndi

N = 1024


def ruido(seed, beta=2.0, lo=1, hi=None, ax=1.0, ay=1.0, n=N):
    """Ruído espectral periódico em 0..1. beta controla a suavidade; ax/ay esticam."""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((n, n)))
    kx = np.fft.fftfreq(n, 1 / n)[None, :] * ax
    ky = np.fft.fftfreq(n, 1 / n)[:, None] * ay
    k = np.hypot(kx, ky)
    k[0, 0] = 1
    amp = k ** (-beta / 2)
    amp[k < lo] = 0
    if hi:
        amp *= np.exp(-(k / hi) ** 2)
    r = np.fft.ifft2(f * amp).real
    r = (r - r.mean()) / (r.std() + 1e-9)
    return np.clip(0.5 + r / 6, 0, 1)


def borra(a, s):
    return ndi.gaussian_filter(a, s, mode="wrap")


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = t[..., None] if np.ndim(t) == 2 and (np.ndim(a) == 3 or np.shape(a) == (3,)) else t
    return a * (1 - t) + b * t


def rgb(*c):
    return np.array(c, dtype=np.float64)


def cheio(c, n=N):
    return np.ones((n, n, 3)) * np.asarray(c, dtype=np.float64)


def normal(h, metros, relevo):
    """h em 0..1, relevo em metros, textura cobrindo `metros`."""
    n = h.shape[0]
    d = metros / n
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * relevo / (2 * d)
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * relevo / (2 * d)
    v = np.dstack([-gx, gy, np.ones_like(h)])  # convenção OpenGL (Y para cima)
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    return v * 0.5 + 0.5


def oclusao(h, forca=1.0):
    a = np.zeros_like(h)
    for s, w in ((3, .3), (8, .35), (24, .35)):
        a += w * np.clip(borra(h, s) - h, 0, 1)
    return np.clip(1 - a * 3.2 * forca, 0.15, 1)


def celulas(seed, nx, ny, jitter=0.35, n=N, fileira=0.5):
    """Voronoi periódico: devolve distância à borda (0 na junta) e o id de cada pedra."""
    rng = np.random.default_rng(seed)
    gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
    px = (gx + 0.5 + fileira * (gy % 2) + rng.uniform(-jitter, jitter, gx.shape)) / nx
    py = (gy + 0.5 + rng.uniform(-jitter, jitter, gx.shape)) / ny
    p = np.stack([px.ravel() % 1, py.ravel() % 1], 1)
    # deforma as coordenadas para as juntas não ficarem retas
    wx = (ruido(seed + 50, 2.6, 2, 24, n=n) - .5) * 0.05
    wy = (ruido(seed + 51, 2.6, 2, 24, n=n) - .5) * 0.05
    yy, xx = np.mgrid[0:n, 0:n] / n
    q = np.stack([(xx + wx) % 1, (yy + wy) % 1], -1).reshape(-1, 2) % 1.0
    d, i = cKDTree(p, boxsize=1.0).query(q, k=3)
    a, b, c = p[i[:, 0]], p[i[:, 1]], p[i[:, 2]]

    def borda(o):
        v = o - a
        v -= np.round(v)
        m = q - a
        m -= np.round(m)
        l = np.linalg.norm(v, axis=1) + 1e-9
        return (l / 2 - (m * v).sum(1) / l)

    e = np.minimum(borda(b), borda(c)).reshape(n, n)
    return e, i[:, 0].reshape(n, n), rng.uniform(0, 1, (len(p), 6))


def grava(a, caminho, q, tam=None):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8"))
    if tam:
        im = im.resize((tam, tam), Image.LANCZOS)
    im.save(caminho, quality=q, method=6)


def salva(pasta, nome, cor, h, rug, metros, relevo, ao=1.0, n=None):
    cor = np.clip(cor, 0, 1)
    o = oclusao(h, ao)
    grava(cor, f"{pasta}/{nome}_cor.webp", 92)
    grava(normal(h, metros, relevo), f"{pasta}/{nome}_normal.webp", 95)
    orm = np.dstack([o, np.clip(rug, 0.03, 1), np.clip(h, 0, 1)])
    grava(orm, f"{pasta}/{nome}_orm.webp", 90)
    return nome


# --------------------------------------------------------------------------- superfícies

def reboco(p):  # 2,5 m
    ond = ruido(1, 3.0, 1, 12)
    desemp = ruido(2, 1.6, 6, 90, 1.0, 0.45)
    grao = ruido(3, 0.6, 60, 420)
    e, _, _ = celulas(4, 5, 5, .45)
    trinca = smooth(.0035, .0, np.abs(e + (ruido(5, 1.6, 8) - .5) * .012)) * smooth(.60, .72, ruido(6, 2.6, 1, 6))
    h = .35 * ond + .4 * desemp + .25 * grao - .35 * trinca
    suj = smooth(.52, .8, ruido(7, 2.4, 1, 60))
    c = mix(cheio((.86, .845, .81)), cheio((.72, .69, .63)), suj * .45)
    c *= (0.93 + .14 * desemp)[..., None]
    c = mix(c, cheio((.45, .42, .38)), trinca * .55)
    return salva(p, "reboco", c, h, .86 + .1 * grao - .05 * ond, 2.5, .012, .7)


def pedra_rua(p):  # calçamento pé de moleque, 2,8 m
    e, i, r = celulas(11, 8, 8, .40)
    h0 = smooth(.0, .034, e + (ruido(12, 2, 6) - .5) * .012)
    bojo = np.sqrt(np.clip(e / .06, 0, 1))
    det = ruido(13, 1.9, 5)
    tom = r[i]
    h = h0 * (.45 + .28 * bojo + .17 * tom[..., 0]) + .16 * det * h0 + .05 * ruido(14, .8, 40)
    base = np.array([(.40, .385, .36), (.47, .44, .40), (.34, .335, .33), (.50, .455, .39), (.38, .36, .345)])
    c = base[(tom[..., 1] * 4.999).astype(int)] * (.82 + .36 * tom[..., 2])[..., None]
    c *= (.72 + .56 * det)[..., None]
    musgo = smooth(.5, .75, ruido(15, 2.4, 1, 30))
    junta = mix(cheio((.30, .245, .18)), cheio((.17, .20, .085)), musgo * .8)
    junta *= (.7 + .6 * ruido(16, 1, 20))[..., None]
    c = mix(junta, c, smooth(.25, .75, h0))
    rug = np.where(h0 > .5, .62 + .22 * det - .12 * bojo, .95)
    return salva(p, "pedra_rua", c, h, borra(rug, 1), 2.8, .055, 1.1)


def laje_pedra(p):  # passeio de lajes, 3 m
    yy, xx = np.mgrid[0:N, 0:N] / N
    n_l = 5
    lin = np.floor(yy * n_l).astype(int)
    rng = np.random.default_rng(21)
    off = rng.uniform(0, 1, n_l)
    larg = np.array([4, 3, 4, 3, 4])
    u = (xx + off[lin]) * larg[lin]
    col = np.floor(u).astype(int) % larg[lin]
    fu, fv = u % 1, (yy * n_l) % 1
    d = np.minimum(np.minimum(fu, 1 - fu) / larg[lin], np.minimum(fv, 1 - fv) / n_l) + (ruido(22, 2, 4) - .5) * .008
    h0 = smooth(.001, .010, d)
    tom = rng.uniform(0, 1, (n_l, 8, 3))[lin, col]
    det = ruido(23, 2.1, 3)
    h = h0 * (.55 + .18 * tom[..., 0]) + .22 * det * h0 + .05 * ruido(24, .7, 60)
    c = mix(cheio((.50, .475, .435)), cheio((.60, .56, .50)), tom[..., 1]) * (.70 + .58 * det)[..., None]
    c = mix(cheio((.22, .21, .14)), c, smooth(.2, .8, h0))
    return salva(p, "laje_pedra", c, h, .74 + .2 * det, 3.0, .022)


def parede_pedra(p):  # alvenaria de pedra, 2,4 m
    e, i, r = celulas(31, 5, 8, .33)
    h0 = smooth(.004, .026, e + (ruido(32, 2, 5) - .5) * .014)
    det = ruido(33, 1.8, 4)
    tom = r[i]
    h = h0 * (.45 + .28 * tom[..., 0]) + .27 * det * h0 + .12 * (1 - h0) * ruido(34, 1.2, 20)
    base = np.array([(.46, .43, .39), (.55, .50, .43), (.40, .385, .37), (.52, .45, .36)])
    c = base[(tom[..., 1] * 3.999).astype(int)] * (.62 + .72 * det)[..., None] * (.86 + .28 * tom[..., 2])[..., None]
    c = mix(cheio((.62, .585, .52)) * (.8 + .35 * ruido(35, 1, 20))[..., None], c, smooth(.3, .7, h0))
    return salva(p, "parede_pedra", c, h, .82 + .14 * det, 2.4, .05)


def barro(p):  # telha de barro: só cor e detalhe fino, a forma da telha é geometria. 1,76 x 2,1 m = 8 x 6 telhas
    yy, xx = np.mgrid[0:N, 0:N] / N
    cx, cy = np.floor(xx * 8).astype(int), np.floor(yy * 6).astype(int)
    rng = np.random.default_rng(41)
    tom = rng.uniform(0, 1, (6, 8, 3))[cy, cx]
    det = ruido(42, 1.8, 3)
    pal = np.array([(.58, .315, .20), (.64, .375, .245), (.50, .275, .185), (.67, .43, .30), (.56, .35, .25), (.46, .26, .18)])
    c = pal[(tom[..., 0] * 5.999).astype(int)] * (.74 + .32 * tom[..., 1])[..., None] * (.72 + .56 * det)[..., None]
    liq = smooth(.56, .70, ruido(43, 1.9, 5)) * smooth(.35, .65, ruido(44, 2.5, 1, 10))
    c = mix(c, cheio((.60, .575, .47)), liq * .55)
    fv = (yy * 6) % 1
    limo = smooth(.45, .8, ruido(45, 2.2, 2, 50)) * (.35 + .65 * smooth(.5, 0, fv))
    c = mix(c, cheio((.16, .145, .11)), limo * .72)
    h = .55 * det + .3 * ruido(46, .8, 40) + .15 * liq
    return salva(p, "barro", c, h, .80 + .16 * det, 1.9, .010, .7)


def _tabuas(seed, nt, comp):
    yy, xx = np.mgrid[0:N, 0:N] / N
    t = np.floor(xx * nt).astype(int)
    rng = np.random.default_rng(seed)
    off = rng.uniform(0, 1, nt)
    fx = (xx * nt) % 1
    v = (yy + off[t]) * comp
    seg = np.floor(v).astype(int) % comp
    fv = v % 1
    d = np.minimum(np.minimum(fx, 1 - fx) / nt, np.minimum(fv, 1 - fv) / comp)
    veio = np.zeros((N, N))
    base = ruido(seed + 1, 1.7, 2, None, 1.0, 14.0)
    lento = ruido(seed + 2, 2.6, 1, 24, 1.0, 5.0)
    for k in range(nt):  # cada tábua amostra outro pedaço do veio
        m = t == k
        veio[m] = np.roll(base * .55 + .45 * (.5 + .5 * np.sin(lento * 60)), (k * 131, k * 57), (0, 1))[m]
    tom = rng.uniform(0, 1, (nt, comp, 3))[t, seg]
    return d, veio, tom


def madeira(p):  # assoalho e vigas, 1,6 m
    d, veio, tom = _tabuas(61, 8, 1)
    h0 = smooth(.0, .004, d)
    c = mix(cheio((.27, .155, .085)), cheio((.50, .315, .175)), veio * .8 + .2 * tom[..., 0]) * (.74 + .42 * tom[..., 1])[..., None]
    c *= (.45 + .55 * h0)[..., None]
    h = h0 * (.7 + .1 * tom[..., 2]) + .2 * veio
    return salva(p, "madeira", c, h, .50 + .28 * veio + .15 * (1 - h0), 1.6, .006)


def madeira_pintada(p):  # portas e janelas; branca para receber a tinta de cada casa. 1 m
    d, veio, tom = _tabuas(71, 7, 1)
    h0 = smooth(.0, .006, d)
    gasto = smooth(.72, .84, ruido(73, 2.2, 3) + .18 * (1 - h0) + .06 * veio)
    c = cheio((.88, .88, .87)) * (.86 + .18 * veio)[..., None] * (.93 + .08 * tom[..., 0])[..., None]
    c = mix(c, cheio((.42, .33, .24)), gasto * .55) * (.42 + .58 * h0)[..., None]
    h = h0 * .75 + .2 * veio - .12 * gasto
    return salva(p, "madeira_pintada", c, h, .46 + .25 * veio + .3 * gasto, 1.0, .006)


def ladrilho(p):  # ladrilho hidráulico 20 cm, 4 x 4 = 0,8 m
    yy, xx = np.mgrid[0:N, 0:N] / N * 4
    fx, fy = xx % 1 - .5, yy % 1 - .5
    r, a = np.hypot(fx, fy), np.arctan2(fy, fx)
    rc = np.hypot(np.abs(fx) - .5, np.abs(fy) - .5)
    c = cheio((.80, .765, .68))
    flor = r < .30 * (.62 + .38 * np.abs(np.cos(2 * a)))
    c[flor] = (.60, .235, .15)
    c[r < .085] = (.86, .70, .36)
    c[(rc < .27) & (rc > .2)] = (.14, .27, .32)
    c[rc < .115] = (.60, .235, .15)
    c = np.dstack([borra(c[..., k], .9) for k in range(3)])
    d = .5 - np.maximum(np.abs(fx), np.abs(fy))
    h0 = smooth(.0, .012, d)
    uso = ruido(81, 2.2, 1)
    tom = np.random.default_rng(82).uniform(.88, 1.08, (4, 4))[np.floor(yy).astype(int), np.floor(xx).astype(int)]
    c = c * (.78 + .4 * uso)[..., None] * tom[..., None] * (.45 + .55 * h0)[..., None]
    return salva(p, "ladrilho", c, h0 * .8 + .15 * uso, .30 + .32 * uso + .3 * (1 - h0), .8, .003)


def grama(p):  # chão sob a grama 3D, 3 m
    a = ruido(91, 1.2, 8, 300)
    b = ruido(92, 2.4, 1, 40)
    fio = ruido(93, .5, 60, 420, 1, .35) * .5 + ruido(94, .5, 60, 420, .35, 1) * .5
    c = mix(cheio((.115, .165, .045)), cheio((.27, .325, .095)), np.clip(fio * 1.5 - .3 + .4 * (a - .5), 0, 1))
    c = mix(c, cheio((.36, .32, .15)), smooth(.55, .85, b) * .55)
    c = mix(c, cheio((.21, .155, .09)), smooth(.66, .80, ruido(95, 1.8, 3)) * .7)
    return salva(p, "grama", c, .3 * a + .7 * fio, .92 + 0 * a, 3.0, .03, 1.2)


def terra(p):  # terra batida com pedrinhas, 3 m
    a, b = ruido(101, 2.1, 2), ruido(102, .9, 30, 420)
    e, i, r = celulas(103, 46, 46, .48)
    tam = r[i][..., 0]
    seixo = smooth(.0025, .006, e) * (tam > .80)
    c = mix(cheio((.335, .235, .145)), cheio((.50, .385, .26)), a) * (.76 + .48 * b)[..., None]
    c = mix(c, cheio((.55, .50, .43)) * (.6 + .7 * r[i][..., 1])[..., None], seixo * .8)
    return salva(p, "terra", c, .45 * a + .2 * b + .35 * seixo, .93 - .1 * seixo, 3.0, .03)


def concreto(p):  # 3 m
    a, b = ruido(111, 2.3, 1), ruido(112, .7, 50, 420)
    bolha = smooth(.74, .80, ruido(113, .9, 25, 120))
    c = mix(cheio((.47, .465, .45)), cheio((.63, .62, .60)), a) * (.88 + .22 * b)[..., None]
    c = mix(c, cheio((.30, .295, .285)), bolha * .6)
    return salva(p, "concreto", c, .45 * a + .3 * b + .25 * (1 - bolha), .80 + .14 * b, 3.0, .008)


def metal(p):  # metal pintado/escovado neutro, 1 m
    a = ruido(121, 1.3, 4, None, 1, 12)
    b = ruido(122, 2.4, 1)
    risco = smooth(.78, .84, ruido(123, 1.0, 20, None, 1, 9))
    c = cheio((.80, .80, .81)) * (.90 + .16 * b)[..., None]
    return salva(p, "metal", c, .5 + .2 * a - .25 * risco, .36 + .2 * a + .2 * b * b, 1.0, .0015, .5)


def carbono(p):  # sarja 2x2, 6 cm
    yy, xx = np.mgrid[0:N, 0:N]
    k = N // 16
    cx, cy = xx // k, yy // k
    urd = ((cx - cy) % 4) < 2
    fx, fy = (xx % k) / k, (yy % k) / k
    perfil = np.where(urd, 1 - (2 * fx - 1) ** 2, 1 - (2 * fy - 1) ** 2)
    fio = np.where(urd, np.sin(fx * 60), np.sin(fy * 60)) * .5 + .5
    c = cheio((.030, .031, .034)) + (np.where(urd, .030, .012) * (.6 + .4 * fio))[..., None]
    return salva(p, "carbono", c, perfil * .85 + .15 * fio, .34 + .12 * fio, .06, .0004, .6)


def casca(p):  # casca de árvore, 1 m
    a = ruido(131, 1.8, 3, None, 1, 4.5)
    suco = np.abs(ruido(132, 2.0, 3, 60, 1, 5) - .5) * 5
    suco = np.clip(suco, 0, 1)
    c = mix(cheio((.115, .085, .062)), cheio((.36, .30, .235)), np.clip(suco * .7 + .4 * a, 0, 1))
    c = mix(c, cheio((.36, .385, .27)), smooth(.60, .74, ruido(133, 2, 3)) * .55)
    return salva(p, "casca", c, suco * .7 + .3 * a, .92 + 0 * a, 1.0, .04)


def tecido(p):  # lona/tecido neutro, 0,5 m
    yy, xx = np.mgrid[0:N, 0:N] / N
    t = .5 + .25 * np.sin(xx * 2 * np.pi * 128) + .25 * np.sin(yy * 2 * np.pi * 128)
    a = ruido(141, 2.3, 1)
    c = cheio((.85, .84, .82)) * (.82 + .1 * t + .16 * a)[..., None]
    return salva(p, "tecido", c, .7 * t + .3 * a, .90 + 0 * a, .5, .0008)


def areia(p):  # areia úmida das margens, 3 m
    a = ruido(151, 2.6, 1, 60)
    b = ruido(152, .5, 80, 480)
    c = mix(cheio((.42, .345, .245)), cheio((.63, .54, .40)), a) * (.84 + .3 * b)[..., None]
    return salva(p, "areia", c, .7 * a + .3 * b, .9 + 0 * a, 3.0, .03)


def ruidos(p):
    """Texturas auxiliares dos shaders: ruído geral, ondas da água e nuvens."""
    r = np.dstack([ruido(201, 2.2, 1), ruido(202, 1.6, 4), ruido(203, 2.8, 1, 20), ])
    lo, hi = r.min((0, 1)), r.max((0, 1))
    grava((r - lo) / (hi - lo), f"{p}/ruido.webp", 95, 512)
    h = .6 * ruido(211, 2.4, 3, 40) + .4 * ruido(212, 1.8, 10, 120)
    grava(normal(h, 6.0, .55), f"{p}/agua_normal.webp", 95, 512)
    return "ruidos"


CHAO = ["grama", "pedra_rua", "laje_pedra", "terra", "areia"]


def chao(p):
    """Empilha as cinco camadas do chão para virar um array de texturas no motor."""
    for t, q in (("cor", 92), ("normal", 95), ("orm", 90)):
        fila = [np.asarray(Image.open(f"{p}/{n}_{t}.webp").convert("RGB")) for n in CHAO]
        Image.fromarray(np.vstack(fila)).save(f"{p}/chao_{t}.webp", quality=q, method=6)
    return "chao"


TODAS = [reboco, pedra_rua, laje_pedra, parede_pedra, barro, madeira, madeira_pintada, ladrilho, grama, terra,
         concreto, metal, carbono, casca, tecido, areia, ruidos]

if __name__ == "__main__":
    pasta = sys.argv[1]
    os.makedirs(pasta, exist_ok=True)
    sel = [f for f in TODAS if len(sys.argv) < 3 or f.__name__ in sys.argv[2:]]
    with ProcessPoolExecutor(4) as ex:
        for f in [ex.submit(g, pasta) for g in sel]:
            print("ok", f.result(), flush=True)
    chao(pasta)
