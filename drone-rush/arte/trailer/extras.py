"""Efeitos desenhados por quadro: feixes de luz, fumaça do trem, vapor, faíscas, disparos, rastros e poeira."""
import math, os
import numpy as np
from scipy.ndimage import rotate, gaussian_filter
import revela as R, tomadas
from cena import P as Pj

T = 160
_banco = None
GLOW, FUMO, FAISCA = 0, 1, 9


def _ruido3(n, semente):
    r = np.random.default_rng(semente); s = np.zeros((n, n, n), "f4"); a = 1.0
    for f in (4, 8, 16, 32):
        g = r.normal(size=(f + 3,) * 3).astype("f4"); u = np.linspace(1, f + 1, n); i = u.astype(int); w = u - i; w = w * w * (3 - 2 * w)
        for ax in range(3):
            q = np.take(g, i, ax); q1 = np.take(g, i + 1, ax); sh = [1, 1, 1]; sh[ax] = n; ww = w.reshape(sh); g = q * (1 - ww) + q1 * ww
        s += a * g; a *= .56
    return s


def _fumaca(semente, luz=(-.80, .42, .42)):
    """Bolha de fumaça com sombra própria: densidade 3D atravessada pela luz. Eixos: z da imagem para a câmera, y para cima, x à direita."""
    n = 72; g = np.linspace(-1, 1, n); z, y, x = np.meshgrid(g, g, g, indexing="ij"); r = np.sqrt(x * x + y * y + z * z)
    d = np.clip(1.02 - r + .27 * _ruido3(n, semente) - .30, 0, .5) * 13
    az = math.degrees(math.atan2(luz[0], luz[2])); el = math.degrees(math.asin(luz[1]))
    q = rotate(d, az, (2, 0), reshape=False, order=1); q = rotate(q, -el, (1, 0), reshape=False, order=1)  # luz passa a vir de +z
    s = np.cumsum(q[::-1], 0)[::-1] * 2 / n; tr = np.exp(-1.5 * s) + .22 * np.exp(-.25 * s)
    tr = rotate(tr, el, (1, 0), reshape=False, order=1, mode="nearest"); tr = rotate(tr, -az, (2, 0), reshape=False, order=1, mode="nearest")
    a = 1 - np.exp(-d * 2 / n * 2.6); ac = np.ones((n, n)); c = np.zeros((n, n))
    for k in range(n - 1, -1, -1):
        c += ac * a[k] * tr[k]; ac *= 1 - a[k]
    from PIL import Image
    f = lambda m: np.asarray(Image.fromarray(m[::-1].astype("f4")).resize((T, T), 2))
    al = f(1 - ac); return np.stack([f(c)] * 3 + [al], -1)


def banco():
    global _banco
    if _banco is None:
        arq = f"{R.DADOS}/particulas.npy"
        if os.path.exists(arq):
            _banco = np.ascontiguousarray(np.load(arq))
        else:
            g = (np.arange(T) + .5) / T * 2 - 1; x, y = np.meshgrid(g, g); r2 = x * x + y * y; b = [np.clip(np.exp(-r2 * 7) - .0009, 0, 1) + 1.6 * np.exp(-r2 * 90)]
            l = [np.stack([b[0]] * 4, -1)] + [_fumaca(i) for i in range(8)]; s = np.exp(-(y / .12) ** 2) * np.clip(1 - x * x, 0, 1) ** 1.5; l.append(np.stack([s] * 4, -1))
            _banco = np.ascontiguousarray(np.stack(l).astype("f4")); np.save(arq, _banco)
    return _banco


class Tela:
    def __init__(s, cor, z, cam, f):
        s.c, s.z, s.f, s.n, s.l = cor, z, f, len(cor), []; s.inv = np.linalg.inv(np.array(cam)); s.xa, s.xb = R.faixas(s.n)

    def pro(s, p):
        q = s.inv[:3, :3] @ np.asarray(p, float) + s.inv[:3, 3]; return s.n / 2 + s.f * q[0] / max(-q[2], 1e-3), s.n / 2 - s.f * q[1] / max(-q[2], 1e-3), -q[2]

    def pt(s, p, raio, cor, alfa=1.0, soma=1.0, qual=GLOW, giro=0.0, minimo=0.0):
        x, y, z = s.pro(p)
        if z > .1:
            s.l.append((x, y, z, max(raio * s.f / z, minimo), giro, *cor, alfa, soma, qual))

    def risco(s, a, b, raio, cor, alfa=1.0):
        """Traço luminoso de a até b."""
        x0, y0, z0 = s.pro(a); x1, y1, z1 = s.pro(b)
        if z0 < .1 or z1 < .1:
            return
        L = math.hypot(x1 - x0, y1 - y0); w = raio * s.f / min(z0, z1); n = max(1, int(L / max(w * 1.2, 1.5)))
        for i in range(min(n, 160)):
            k = (i + .5) / n; s.l.append((x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, z0 + (z1 - z0) * k, max(w, 1.3), 0, *cor, alfa * (.35 + .65 * k), 1.0, GLOW))

    def fim(s, mole=.6):
        if s.l:
            a = np.array(sorted(s.l, key=lambda q: -q[2]), "f4"); R.Q.particulas(s.c, s.z, s.n, s.n, s.xa, s.xb, banco(), T, np.ascontiguousarray(a), len(a), mole)


def poe(nome, t, cor, z, cam, f, P):
    g = globals().get("fx_" + nome)
    if g:
        g(t, cor, z, cam, f, P)


def poeira(t, cor, z, cam, f, n=130, brilho=.5, tinta=(1.0, .72, .42), semente=1, caixa=(7, 4, 9)):
    """Grãos no ar iluminados pelo sol, em volta da câmera."""
    r = np.random.default_rng(semente); s = Tela(cor, z, cam, f); o = np.array(cam)[:3, 3]; b = np.array(caixa, float)
    p = r.uniform(0, 1, (n, 3)) * b * 2 + np.array([.10, .06, .03]) * t + np.stack([np.sin(t * .8 + r.uniform(0, 6, n)) * .12] * 3, 1)
    p = o + (p - o + b) % (2 * b) - b; k = r.uniform(.3, 1, n)
    for q, a in zip(p, k):
        d = np.linalg.norm(q - o)
        if d > .7:
            s.pt(q, .0035 * a + .0022 * abs(1 - d / 3.0), tinta, brilho * a * min(1, 1.6 / d), 1.0, minimo=1.2)
    s.fim(.05)


def fx_vila(t, *a):
    poeira(t, *a[:4], n=170, brilho=.9)


def fx_moedas(t, cor, z, cam, f, P):
    poeira(t, cor, z, cam, f, n=120, brilho=.6)
    s = Tela(cor, z, cam, f)
    for i in range(9):
        h = .62 + i * .40; d = t - h
        if 0 <= d < .55:
            p = np.array(tomadas.moeda_m(i, h))[:3, 3]; r = np.random.default_rng(i)
            s.pt(p, .5 * (1 + d * 3), (1.0, .62, .18), 1.2 * (1 - d / .55) ** 2)
            for _ in range(26):
                v = r.normal(size=3); v /= np.linalg.norm(v); q = p + v * r.uniform(1.0, 3.2) * d * (1 - .5 * d) + np.array([0, 0, -2.0 * d * d]); s.pt(q, .022, (1.0, .60, .18), 7 * (1 - d / .55), minimo=1.6)
    s.fim()


def fx_vale(t, cor, z, cam, f, P):
    """Fumaça da locomotiva: bolhas que nascem na chaminé, sobem, crescem e ficam para trás."""
    s = Tela(cor, z, cam, f); r = np.random.default_rng(3); dt = .045; n0 = int((t - 6.5) / dt)
    for i in range(n0, int(t / dt) + 1):
        q = np.random.default_rng(1000 + i); a = t - i * dt
        if a < 0:
            continue
        puxa = .55 + .45 * max(0, math.sin(i * dt * 11)); x0 = tomadas.trem_x(i * dt) + CHAMINE[0]
        g = a ** .72; p = Pj(x0 + q.normal(0, .06) - 1.4 * a + q.normal(0, .22) * g, CHAMINE[1] + 3.0 * (1 - math.exp(-a * 1.1)) + .55 * a + q.normal(0, .14) * g, CHAMINE[2] + q.normal(0, .20) * g + .35 * a)
        ra = .24 + .62 * g + q.uniform(0, .12) * a; al = min(1, a * 9) * (.92 * puxa) * max(0, 1 - a / 6.5) ** 1.25
        tom = .55 + .45 * min(1, a / 2.2); s.pt(p, ra, np.array([1.05, .92, .80]) * tom, al, 0.0, FUMO + int(q.integers(8)), q.uniform(-.5, .5))
    for i in range(int((t - 1.4) / .06), int(t / .06) + 1):  # vapor dos cilindros, rente ao trilho
        q = np.random.default_rng(9000 + i); a = t - i * .06
        if 0 <= a and math.sin(i * .06 * 5) > .2:
            for l in (-1, 1):
                s.pt(Pj(tomadas.trem_x(i * .06) + CHAMINE[0] - .3 + q.normal(0, .1), 7.55 + .25 * a, 40 + l * (1.5 + 1.6 * a ** .6)), .18 + .55 * a, (1.05, .95, .85), .42 * (1 - a / 1.4) * min(1, a * 8), 0.0, FUMO + int(q.integers(8)), q.uniform(-1, 1))
    s.fim(1.2)


CHAMINE = (-226.37, 10.7, 40.0)
VAPOR = [(228.0, 2.2, -297.4), (243.0, 0, -303.6), (262, 0, -296.6), (281, 0, -302.5)]


def fx_neon(t, cor, z, cam, f, P):
    s = Tela(cor, z, cam, f)
    for j, (x, _, zz) in enumerate(VAPOR):
        for i in range(int((t - 3.2) / .16), int(t / .16) + 1):
            q = np.random.default_rng(5000 * j + i + 700); a = t - i * .16
            if a >= 0:
                s.pt(Pj(x + q.normal(0, .15) + .35 * a, .3 + .95 * a, zz + q.normal(0, .15) + q.normal(0, .15) * a), .30 + .50 * a, [(.42, .20, .38), (.20, .30, .48)][j % 2], .20 * min(1, a * 3) * (1 - a / 3.2), 0.0, FUMO + int(q.integers(8)), q.uniform(-.6, .6))
    chuva(s, t, cam); s.fim(1.0)


def chuva(s, t, cam, n=520, brilho=.10):
    """Garoa: riscos finos perto da câmera."""
    r = np.random.default_rng(2); o = np.array(cam)[:3, 3]; b = np.array([7.0, 7.0, 5.0]); p = r.uniform(0, 1, (n, 3)) * 2 * b + np.array([.6, .2, -8.5]) * t; p = o + (p - o + b) % (2 * b) - b
    for q in p:
        x0, y0, z0 = s.pro(q); x1, y1, z1 = s.pro(q + np.array([-.012, -.004, .17]))
        if z0 > .8 and z1 > .8:
            L = math.hypot(x1 - x0, y1 - y0) / 2 + 1.5; s.l.append(((x0 + x1) / 2, (y0 + y1) / 2, z0, L, math.atan2(y1 - y0, x1 - x0), .75, .72, .95, brilho * min(1, 3 / z0), 1.0, FAISCA))


def fogos(s, t, p, t0, cor, semente, n=150, v=15.0):
    d = t - t0
    if d < 0 or d > 2.4:
        return
    r = np.random.default_rng(semente); k = (1 - math.exp(-2.2 * d)) / 2.2; br = max(0, 1 - d / 2.4)
    if d < .12:
        s.pt(p, 9, cor, 1.2 * (1 - d / .12))
    for _ in range(n):
        u = r.normal(size=3); u /= np.linalg.norm(u); e = v * r.uniform(.86, 1.05); at = lambda dd: np.array(p) + u * e * ((1 - math.exp(-2.2 * dd)) / 2.2) + np.array([0, 0, -1.7 * dd * dd])
        pisca = .5 + .5 * math.sin(d * 40 + r.uniform(0, 6)) if d > 1.3 else 1.0; s.risco(at(max(0, d - .10)), at(d), .06, np.array(cor) * .8 + .2, 3.4 * br ** 1.4 * pisca)


def fx_festival(t, cor, z, cam, f, P):
    R.luzes(cor, z, cam, f, tomadas.feixes(t), t, P.get("feixes", 1.0))
    s = Tela(cor, z, cam, f)
    for t0, x, y, c, k in ((1.9, -15, 33, (1.0, .45, .12), 1), (2.35, 14, 37, (.15, .65, 1.0), 2), (3.0, -3, 40, (1.0, .15, .45), 3), (3.5, 21, 31, (.35, 1.0, .55), 4), (3.9, -19, 36, (.7, .3, 1.0), 5)):
        fogos(s, t, Pj(x, y, -385), t0, c, k)
    s.fim(3.0)


def fx_corrida(t, cor, z, cam, f, P):
    s = Tela(cor, z, cam, f)
    for i, (dt, dx, dy, r) in enumerate(((.02, -.42, .02, 0), (.13, .55, -.22, 1.3), (.27, -.10, .38, 2.4))):
        c = ((.10, .45, 1.0), (1.0, .55, .08), (1.0, .14, .10))[i]; ant = None
        for k in range(13):
            q = t + dt - .025 * k + .03 * math.sin(t * 1.3 + r); p = tomadas.ROTA(q); e = .55 if 1.0 < t < 2.7 else 1.0; w = Pj(p[0] + dx * e, p[1] + dy, p[2])
            if ant is not None:
                s.risco(w, ant, .022, c, .8 * (1 - k / 13) ** 1.6)
            ant = w
    s.fim(.3)


def fx_batalha(t, cor, z, cam, f, P):
    s = Tela(cor, z, cam, f); chuva(s, t, cam, 380, .08)
    for h, a, b, c in tomadas.TIROS:
        d = t - h
        if 0 <= d < .7:
            A = np.array(tomadas.nave_batalha(a, h)[0]); al = [e for e in tomadas.EXPLODE if e[1] == b]; q = np.linalg.norm(np.array(tomadas.nave_batalha(b, h + .25)[0]) - A) / tomadas.VEL_TIRO
            B = np.array(tomadas.nave_batalha(b, h + q)[0]); certo = any(abs(e[0] - h - q) < .4 for e in al); B = B + (0 if certo else np.array([.8, .5, .6])); u = (B - A) / np.linalg.norm(B - A); D = np.linalg.norm(B - A) + (0 if certo else 40)
            k = d * tomadas.VEL_TIRO
            if d < .10:
                s.pt(A + u * .3, .8, tomadas.COR_TIRO[c], 2.2 * (1 - d / .10))
            if k < D:
                s.risco(A + u * max(0, k - 3.0), A + u * k, .07, tomadas.COR_TIRO[c], 5.5); s.risco(A + u * max(0, k - 2.4), A + u * k, .022, (1, 1, 1), 9)
                s.pt(A + u * k, .55, tomadas.COR_TIRO[c], 1.3)
    for h, j in tomadas.EXPLODE:
        d = t - h; p = np.array(tomadas.nave_batalha(j, h)[0])
        if 0 <= d < 2.2:
            r = np.random.default_rng(j); s.pt(p, 2.6 + 5 * d, (1.0, .52, .18), 3.0 * max(0, 1 - d / .35) ** 2)
            for i in range(26):
                u = r.normal(size=3); u /= np.linalg.norm(u); q = p + u * (1.5 * (1 - math.exp(-5 * d)) * r.uniform(.3, 1)) + np.array([0, 0, .7 * d]); k = max(0, 1 - d / 2.2)
                fogo = max(0, 1 - d / .45); c = np.array([.10, .085, .11]) * (1 - fogo) + np.array([9.0, 3.4, .8]) * fogo; s.pt(q, .35 + 1.0 * d ** .6, c, .75 * k * min(1, d * 30), 0.0, FUMO + int(r.integers(8)), r.uniform(-3, 3))
            for i in range(110):
                u = r.normal(size=3); u /= np.linalg.norm(u); e = r.uniform(4, 15); at = lambda dd: p + u * e * (1 - math.exp(-2.4 * dd)) / 2.4 + np.array([0, 0, -4.9 * dd * dd]); s.risco(at(max(0, d - .05)), at(d), .018, (1.0, .52, .16), 8 * max(0, 1 - d / r.uniform(.5, 1.6)))
    s.fim(.5)


def fx_final(t, cor, z, cam, f, P):
    poeira(t, cor, z, cam, f, n=90, brilho=.5, caixa=(9, 9, 4))


def fx_ponte(t, cor, z, cam, f, P):
    poeira(t, cor, z, cam, f, n=110, brilho=.7, caixa=(6, 4, 2.5))
