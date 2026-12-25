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
    d = np.clip(1.02 - r + .27 * _ruido3(n, semente) - .30, 0, .5) * 13 * np.clip((.97 - r) / .24, 0, 1) ** 1.5  # some antes da borda da imagem
    az = math.degrees(math.atan2(luz[0], luz[2])); el = math.degrees(math.asin(luz[1]))
    q = rotate(d, az, (2, 0), reshape=False, order=1); q = rotate(q, -el, (1, 0), reshape=False, order=1)  # luz passa a vir de +z
    s = np.cumsum(q[::-1], 0)[::-1] * 2 / n; tr = np.exp(-1.5 * s) + .22 * np.exp(-.25 * s)
    tr = rotate(tr, el, (1, 0), reshape=False, order=1, mode="nearest"); tr = rotate(tr, -az, (2, 0), reshape=False, order=1, mode="nearest")
    a = 1 - np.exp(-d * 2 / n * 1.5); ac = np.ones((n, n)); c = np.zeros((n, n))
    for k in range(n - 1, -1, -1):
        c += ac * a[k] * tr[k]; ac *= 1 - a[k]
    from PIL import Image
    f = lambda m: np.asarray(Image.fromarray(m[::-1].astype("f4")).resize((T, T), 2))
    al = f(1 - ac); return np.stack([f(c)] * 3 + [al], -1)


def banco():
    global _banco
    if _banco is None:
        arq = f"{R.DADOS}/particulas3.npy"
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
        if qual in range(FUMO, FUMO + 8):  # fumaça colada na lente some, em vez de tapar o quadro
            alfa *= min(max((z - raio * 1.3) / (raio * 2.2), 0), 1) ** 1.5
        if z > .1 and alfa > .002:
            s.l.append((x, y, z, max(raio * s.f / z, minimo), giro, *cor, alfa, soma, qual))

    def risco(s, a, b, raio, cor, alfa=1.0):
        """Traço luminoso de a até b."""
        x0, y0, z0 = s.pro(a); x1, y1, z1 = s.pro(b)
        if z0 < .1 or z1 < .1:
            return
        L = math.hypot(x1 - x0, y1 - y0); w = raio * s.f / min(z0, z1); n = min(max(1, int(L / max(w * .30, .8))), 420)
        for i in range(n):
            k = (i + .5) / n; s.l.append((x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, z0 + (z1 - z0) * k, max(w, 1.3), 0, *cor, alfa * .55 * (.35 + .65 * k), 1.0, GLOW))

    def fim(s, mole=.6):
        if s.l:
            a = np.array(sorted(s.l, key=lambda q: -q[2]), "f4"); R.Q.particulas(s.c, s.z, s.n, s.n, s.xa, s.xb, banco(), T, np.ascontiguousarray(a), len(a), mole)
            if FRENTE is not None:  # fumaça na frente do título
                b = a[(a[:, 9] < .5) & (a[:, 2] < FRENTE[1])]
                if len(b):
                    b = np.ascontiguousarray(b.copy()); b[:, 5:8] = 1e-4; m = np.repeat(1 - FRENTE[0][..., None], 3, 2); m = np.ascontiguousarray(m); R.Q.particulas(m, s.z, s.n, s.n, s.xa, s.xb, banco(), T, b, len(b), mole); q = np.clip(1 - m[..., 0], 0, 1); q0 = FRENTE[0].copy(); FRENTE[0][:] = np.maximum(q0, q0 + (q - q0) * .74)  # a fumaça vela o título sem apagá-lo


FRENTE = None


def poe(nome, t, cor, z, cam, f, P, frente=None):
    global FRENTE
    FRENTE = frente; g = globals().get("fx_" + nome)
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
    s = Tela(cor, z, cam, f); dt = .04; t += .9
    for i in range(int((t - 6.5) / dt), int(t / dt) + 1):
        q = np.random.default_rng(1000 + i); a = t - i * dt
        if a < 0:
            continue
        puxa = .60 + .40 * max(0, math.sin(i * dt * 11)); x0 = tomadas.trem_x(i * dt) + CHAMINE[0]
        g = a ** .72; p = Pj(x0 + q.normal(0, .06) - 1.4 * a + q.normal(0, .26) * g, CHAMINE[1] + 3.0 * (1 - math.exp(-a * 1.1)) + .55 * a + q.normal(0, .18) * g, CHAMINE[2] + q.normal(0, .24) * g + .35 * a)
        ra = .32 + .92 * g + q.uniform(0, .2) * a; al = min(1, a * 9) * (.80 * puxa) * max(0, 1 - a / 6.5) ** 1.25
        tom = .55 + .45 * min(1, a / 2.2); s.pt(p, ra, np.array([1.05, .92, .80]) * tom, al, 0.0, FUMO + int(q.integers(8)), q.uniform(-.5, .5))
    for i in range(int((t - 1.6) / .035), int(t / .035) + 1):  # vapor dos cilindros, rente ao trilho
        q = np.random.default_rng(9000 + i); a = t - i * .035; v = max(0, math.sin(i * .035 * 5)) ** .5
        if a >= 0 and v > .1:
            for l in (-1, 1):
                s.pt(Pj(tomadas.trem_x(i * .035) + CHAMINE[0] - .3 + q.normal(0, .15), 7.6 + .45 * a + q.normal(0, .1), 40 + l * (1.4 + 2.0 * a ** .6)), .25 + 1.1 * a ** .7, (1.05, .95, .85), .30 * v * (1 - a / 1.6) * min(1, a * 8), 0.0, FUMO + int(q.integers(8)), q.uniform(-1, 1))
    s.fim(1.2)


CHAMINE = (-226.37, 10.7, 40.0)
VAPOR = [(228.0, 2.2, -297.4), (243.0, 0, -303.6), (262, 0, -296.6), (281, 0, -302.5)]


def rastro(s, t, onde, cor, dur=.26, lado=0.0, k0=1.0, raio=.018):
    """Fita de luz atrás de uma nave: onde(t) -> posição no espaço do jogo; lado: afastamento para cada braço traseiro."""
    for l in ((-lado, lado) if lado else (0,)):
        ant = None
        for i in range(15):
            q = t - dur * i / 14; a, b = np.array(Pj(*onde(q)), float), np.array(Pj(*onde(q + .04)), float); d = b - a; r = np.array([d[1], -d[0], 0]); r /= max(np.linalg.norm(r), 1e-6); w = a + r * l
            if ant is not None:
                s.risco(w, ant, raio * 3, cor, .30 * k0 * (1 - i / 14) ** 2.2); s.risco(w, ant, raio, cor, .5 * k0 * (1 - i / 14) ** 3)
            ant = w


def fx_neon(t, cor, z, cam, f, P):
    s = Tela(cor, z, cam, f); rastro(s, t, tomadas.VOO_NEON, (1.0, .22, .06), .24, .36, 1.3)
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
    for i, (dt, dx, dy, r) in enumerate(((.0, -.55, .0, 0), (.09, .60, -.25, 1.3), (.20, -.15, .42, 2.4))):
        c = ((.10, .45, 1.0), (1.0, .55, .08), (1.0, .14, .10))[i]; ant = None
        for k in range(11):
            q = t + dt - .012 * k + .03 * math.sin(t * 1.3 + r); p = tomadas.ROTA(q); e = .55 if 1.0 < t < 2.7 else 1.0; w = Pj(p[0] + dx * e, p[1] + dy, p[2])
            if ant is not None:
                s.risco(w, ant, .07, c, .30 * (1 - k / 11) ** 2.2); s.risco(w, ant, .02, c, .5 * (1 - k / 11) ** 3)
            ant = w
    s.fim(.3)


def parede(s, t, raio=46.0, alto=34.0):
    """O anel da batalha: malha de hexágonos de luz que acende em ondas."""
    la = 2.6; dy = la * 1.5; dx = la * math.sqrt(3); nx = int(2 * math.pi * raio / dx); c = np.array(Pj(290, 0, -300), float); az = lambda u: np.array([math.cos(u / raio), math.sin(u / raio), 0.0]) * raio
    for j in range(int(alto / dy) + 1):
        for i in range(nx):
            u = (i + .5 * (j % 2)) * dx * (2 * math.pi * raio / (nx * dx)); y = j * dy; o = c + az(u)
            if s.pro(o + np.array([0, 0, y]))[2] < 1:
                continue
            on = .5 + .5 * math.sin(y * .35 - t * 3.0 + .8 * math.sin(u * .12)); k = max(0, 1 - y / alto) * (.30 + .95 * on ** 3)
            if k > .02:
                q = [c + az(u + la * math.sin(g)) + np.array([0, 0, y + la * math.cos(g)]) for g in (0, math.pi / 3, 2 * math.pi / 3, math.pi)]
                for a, b in zip(q, q[1:]):
                    s.risco(a, b, .09, (.18, .62, 1.0), k)


def fx_batalha(t, cor, z, cam, f, P):
    s = Tela(cor, z, cam, f); parede(s, t, 48 - 1.6 * t)
    for i, c in enumerate(((1.0, .35, .06), (.15, .5, 1.0), (1.0, .12, .10), (.6, .2, 1.0), (1.0, .7, .1), (.15, .9, .5), (1.0, .3, .7))):
        if not any(j == i and t > h for h, j in tomadas.EXPLODE):
            rastro(s, t, tomadas.LUTA[i], c, .42 if i else .17, .62 if i == 0 else 0, 1.2, .05 if i else .035)
    chuva(s, t, cam, 380, .08)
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
        d = t - h; p = np.array(tomadas.nave_batalha(j, h)[0]); v = (p - np.array(tomadas.nave_batalha(j, h - .1)[0])) / .1
        if 0 <= d < 1.5:  # os pedaços seguem o embalo que a nave tinha
            r = np.random.default_rng(j); p = p + v * (1 - math.exp(-.9 * d)) / .9; s.pt(p, 2.2 + 4 * d, (1.0, .52, .18), 2.4 * max(0, 1 - d / .35) ** 2)
            for i in range(24):
                u = r.normal(size=3); u /= np.linalg.norm(u); q = p + u * (1.5 * (1 - math.exp(-5 * d)) * r.uniform(.3, 1)) + np.array([0, 0, .8 * d]); k = max(0, 1 - d / 1.5)
                fogo = max(0, 1 - d / .40); c = np.array([.10, .085, .11]) * (1 - fogo) + np.array([8.0, 3.0, .7]) * fogo; s.pt(q, .32 + .75 * d ** .6, c, .55 * k ** 1.5 * min(1, d * 30), 0.0, FUMO + int(r.integers(8)), r.uniform(-3, 3))
            for i in range(120):
                u = r.normal(size=3); u /= np.linalg.norm(u); e = r.uniform(4, 13); at = lambda dd: p + u * e * (1 - math.exp(-2.4 * dd)) / 2.4 + np.array([0, 0, -4.0 * dd * dd]); s.risco(at(max(0, d - .05)), at(d), .018, (1.0, .52, .16), 9 * max(0, 1 - d / r.uniform(.4, 1.4)))
    s.fim(.5)


def fx_final(t, cor, z, cam, f, P):
    poeira(t, cor, z, cam, f, n=90, brilho=.5, caixa=(9, 9, 4))


def fx_ponte(t, cor, z, cam, f, P):
    poeira(t, cor, z, cam, f, n=110, brilho=.7, caixa=(6, 4, 2.5))
