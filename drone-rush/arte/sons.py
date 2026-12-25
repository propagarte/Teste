"""Sintetiza todos os efeitos sonoros do jogo (as músicas estão em musicas.py). Nada é amostrado de terceiros.
Uso: python sons.py <pasta de saída>"""
import sys, os, subprocess
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt

SR = 44100
rng = np.random.default_rng(9)
T = lambda s: np.arange(int(s * SR)) / SR


def passa(x, lo=None, hi=None, o=2):
    if lo:
        x = sosfilt(butter(o, lo, "high", fs=SR, output="sos"), x, axis=0)
    if hi:
        x = sosfilt(butter(o, hi, "low", fs=SR, output="sos"), x, axis=0)
    return x


def laco(x, f=.25):
    """Emenda o fim no começo para repetir sem clique."""
    n = int(f * SR)
    r = np.linspace(0, 1, n)
    r = r[:, None] if x.ndim == 2 else r
    y = x[:-n].copy()
    y[:n] = x[:n] * np.sqrt(r) + x[-n:] * np.sqrt(1 - r)
    return y


def salva(nome, x, pico=.85, q=5, forca=0):
    """forca: quanto achatar os picos. O alto-falante do celular quase não reproduz graves e o ouvido julga pela média: sem isso, efeito curto soa fraco."""
    x = x / (np.abs(x).max() + 1e-9)
    if forca:
        x = np.tanh(x * forca) / np.tanh(forca)
    x = x * pico
    ch = 1 if x.ndim == 1 else x.shape[1]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", str(ch), "-i", "-", "-c:a", "libvorbis", "-q:a", str(q), f"{sys.argv[1]}/{nome}.ogg"], stdin=subprocess.PIPE)
    p.communicate(x.astype(np.float32).tobytes())
    print("  ", nome, f"{len(x) / SR:.1f}s", flush=True)


def motor():
    t = T(3.25)
    x = np.zeros_like(t)
    for k, f0 in enumerate((187, 189.6, 192.2, 185.3)):  # quatro motores levemente desafinados
        fm = f0 * (1 + .004 * np.sin(2 * np.pi * (1.0 + .37 * k) * t + k))
        ph = 2 * np.pi * np.cumsum(fm) / SR
        for h, a in ((1, .55), (2, .8), (3, 1.0), (4, .42), (6, .5), (9, .28), (12, .2), (18, .10), (24, .06)):
            x += a * np.sin(h * ph + k * h)
    ar = passa(rng.standard_normal(len(t)), 500, 5200) * (1 + .5 * np.sin(2 * np.pi * 189 * 3 * t))
    return laco(passa(x, 120, 7500) * .5 + ar * 1.6)


def vento():
    t = T(6.5)
    x = passa(rng.standard_normal(len(t)), 90, 900) * (1 + .35 * np.sin(2 * np.pi * .31 * t) + .2 * np.sin(2 * np.pi * .73 * t + 1))
    return laco(x + .25 * passa(rng.standard_normal(len(t)), 900, 3500), .5)


def sino(f, d=1.8, br=1.0):
    t = T(d)
    return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * k) for r, a, k in ((1, 1, 2.6), (2.0, .45 * br, 3.6), (3.01, .28 * br, 5), (4.2, .14 * br, 8), (.5, .2, 2))) * np.minimum(1, t * 400)


def batida_colisao():
    t = T(.5)
    x = np.sin(2 * np.pi * (95 * np.exp(-t * 9) + 45) * t) * np.exp(-t * 14) * 1.3
    casca = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d in ((612, 30), (971, 38), (1540, 48), (2310, 60)))  # plástico e fibra
    return x + passa(rng.standard_normal(len(t)), 500, 6000) * np.exp(-t * 26) * 1.5 + casca * .55


def vila():
    """Fim de tarde: grilos, pássaros e folhas."""
    n = 14.5
    t = T(n)
    L = np.zeros((len(t), 2))
    folhas = passa(rng.standard_normal((len(t), 2)), 700, 4500) * (.55 + .3 * np.sin(2 * np.pi * .13 * t + 1) + .15 * np.sin(2 * np.pi * .41 * t))[:, None] * .10
    L += folhas
    for f, r, p, v in ((4350, 27, .25, .020), (4900, 33, .78, .016), (3900, 22, .55, .012)):
        env = np.clip(np.sin(2 * np.pi * r * t), 0, 1) ** 2 * (np.sin(2 * np.pi * .9 * t * (1 + .1 * p)) > -.2)
        s = np.sin(2 * np.pi * f * t) * passa(env.astype(float), None, 300)
        L += np.stack([s * (1 - p), s * p], 1) * v * 3
    for _ in range(15):  # pássaros
        i = int(rng.uniform(.5, n - 1.4) * SR)
        base, p = rng.uniform(2300, 3900), rng.uniform(.1, .9)
        for k in range(rng.integers(2, 6)):
            tt = T(rng.uniform(.06, .13))
            f = base * (1 + .18 * np.sin(np.pi * tt / tt[-1] * rng.uniform(.8, 2)) + rng.uniform(-.06, .06))
            s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / tt[-1]) ** 2 * .055
            j = i + int(k * rng.uniform(.11, .17) * SR)
            L[j:j + len(s)] += np.stack([s * (1 - p), s * p], 1)[:max(0, len(L) - j)]
    return laco(L, .5)


def cidade():
    """Distrito Neon à noite: rumor de trânsito, carros no asfalto molhado, zumbido dos letreiros, vozes e música abafada."""
    n = 16.5
    t = T(n)
    L = passa(rng.standard_normal((len(t), 2)), 40, 260) * .30
    L += passa(rng.standard_normal((len(t), 2)), 260, 1400) * .035 * (1 + .3 * np.sin(2 * np.pi * .11 * t))[:, None]
    for _ in range(9):  # carro que passa: chiado do pneu na água, de um lado para o outro
        c, d = rng.uniform(.8, n - .8), rng.uniform(.55, 1.1)
        env = np.exp(-((t - c) / d) ** 2) * rng.uniform(.05, .13)
        s = passa(rng.standard_normal(len(t)), 700, 5200) * env + passa(rng.standard_normal(len(t)), 60, 190) * env * 2.2
        p = np.clip(.5 + rng.choice([-1, 1]) * (t - c) / (3 * d), 0, 1)
        L += np.stack([s * np.sqrt(1 - p), s * np.sqrt(p)], 1)
    for f, p in ((120, .3), (240, .6), (360, .45)):  # transformadores dos letreiros
        s = np.sin(2 * np.pi * f * t) * .010 * (1 + .2 * np.sin(2 * np.pi * 7.3 * t))
        L += np.stack([s * (1 - p), s * p], 1)
    b = 60 / 104  # música vazando de um bar, só os graves passam pela parede
    m = np.zeros(len(t))
    for k in range(int(n / b)):
        i = int(k * b * SR)
        tt = T(.34)
        s = np.sin(2 * np.pi * (48 * tt + 5 * (1 - np.exp(-tt * 26)))) * np.exp(-tt * 9)
        m[i:i + len(s)] += s[:len(m) - i] * .16
        f = [55, 55, 65.4, 49][k // 4 % 4] * (2 if k % 4 == 3 else 1)
        tt = T(b * .9)
        s = np.sin(2 * np.pi * f * tt) * np.minimum(1, tt * 60) * np.exp(-tt * 2.2) * .10
        m[i:i + len(s)] += s[:len(m) - i]
    L += passa(m, None, 420)[:, None] * np.array([.7, 1.0])
    v = passa(rng.standard_normal((len(t), 2)), 280, 1300)  # conversa indistinta
    silaba = np.clip(passa(rng.standard_normal((len(t), 2)), None, 5) * 14, 0, 1.4)
    L += v * silaba * .035
    return laco(L, .6)


def publico():
    t = T(8.5)
    L = np.zeros((len(t), 2))
    for c in range(2):
        x = passa(rng.standard_normal(len(t)), 350, 2600)
        for f, b in ((620, 200), (1150, 260), (2300, 500)):
            x += 1.4 * passa(rng.standard_normal(len(t)), f - b / 2, f + b / 2) * (1 + .5 * np.sin(2 * np.pi * rng.uniform(.1, .5) * t + c))
        L[:, c] = x
    for _ in range(34):  # assobios e gritos
        i, d = int(rng.uniform(0, 7.5) * SR), rng.uniform(.25, .7)
        tt = T(d)
        f = rng.uniform(700, 1700) * (1 + .22 * np.sin(np.pi * tt / d) + .015 * np.sin(2 * np.pi * 6 * tt))
        s = (np.sin(2 * np.pi * np.cumsum(f) / SR) + .4 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.sin(np.pi * tt / d) * .5
        p = rng.uniform(.1, .9)
        L[i:i + len(s)] += np.stack([s * (1 - p), s * p], 1)
    return laco(L, .6)


def agua():
    x = passa(rng.standard_normal((int(5.5 * SR), 2)), 600, 7000)
    m = np.abs(passa(rng.standard_normal((len(x), 2)), 6, 40))
    return laco(x * (.5 + m / m.max()), .4)


def trem():
    """Maria-fumaça em marcha: quatro bufadas por volta de roda, chocalho de ferro e o rolar nos trilhos."""
    n = SR * 2
    t = np.arange(n) / SR
    x = passa(rng.normal(0, 1, n), 40, 260) * .22
    for k in range(8):
        i = int(k * .25 * SR)
        m = int(.24 * SR)
        e = np.exp(-np.arange(m) / SR * 17) * (1 - np.exp(-np.arange(m) / SR * 260))
        b = passa(rng.normal(0, 1, m), 130, 2100) * e * (1.0 if k % 4 == 0 else .72)
        x[i:i + m] += b * 1.6
        c = int(.045 * SR)
        j = i + int(.12 * SR)
        x[j:j + c] += np.sin(2 * np.pi * (410 + 37 * (k % 3)) * np.arange(c) / SR) * np.exp(-np.arange(c) / SR * 90) * .10
    return x


def apito():
    """Apito a vapor de três vozes: um curto e um longo."""
    d = 3.4
    t = np.arange(int(SR * d)) / SR
    e = np.where(t < .55, np.minimum(t / .05, 1) * np.clip((.55 - t) / .10, 0, 1), np.where(t < .75, 0, np.minimum((t - .75) / .08, 1) * np.clip((d - .5 - t) / .45, 0, 1)))
    f = 1 - .035 * np.exp(-((t - .75) % 2.7) * 9) - .05 * np.clip((t - 2.4) / .5, 0, 1)
    fase = 2 * np.pi * np.cumsum(f) / SR
    x = sum(a * np.sin(fase * h * (1 + .0015 * k)) for k, (h, a) in enumerate(((392, 1), (466, .8), (587, .7), (784, .30), (1174, .18))))
    x = x * (1 + .10 * np.sin(2 * np.pi * 6.1 * t)) + passa(rng.normal(0, 1, len(t)), 900, 5200) * .55
    return x * e


def mar():
    """Ondas quebrando na areia: três arrebentações que se encavalam, com o chiado da espuma no recuo."""
    n = int(13.6 * SR)
    t = np.arange(n) / SR
    x = np.stack([passa(rng.standard_normal(n), 60, 420) for _ in range(2)], 1) * .5
    alto = np.stack([passa(rng.standard_normal(n), 500, 6500) for _ in range(2)], 1)
    e = np.zeros(n)
    for c, f in ((2.1, 1.0), (6.4, .72), (10.6, .9)):
        q = t - c
        e += f * np.where(q < 0, np.exp(q * 2.4), np.exp(-q * .75))
    m = 1 + .5 * passa(rng.standard_normal((n, 2)), 8, 40)
    return laco(x * (.35 + e[:, None] * .7) + alto * e[:, None] ** 1.5 * .55 * m, 1.2)


def gaivota():
    """Três gritos descendentes, o último mais longo."""
    x = np.zeros(int(1.9 * SR))
    for i, (c, d) in enumerate(((.02, .30), (.42, .30), (.84, .62))):
        t = T(d)
        u = t / d
        f = (1180 - 330 * u + 260 * np.exp(-u * 14)) * (1 + .02 * np.sin(2 * np.pi * 31 * t))
        p = 2 * np.pi * np.cumsum(f) / SR
        g = np.sin(p) + .75 * np.sin(2 * p) + .5 * np.sin(3 * p) + .28 * np.sin(4 * p)
        g = (g * (1 + .35 * np.sin(2 * np.pi * 62 * t)) + passa(rng.standard_normal(len(t)), 1500, 5200) * .5) * np.sin(np.pi * u ** .6) ** .8
        k = int(c * SR)
        x[k:k + len(g)] += g * (.8, .8, 1)[i]
    x = passa(x, 600, 7000)
    eco = np.zeros_like(x)
    k = int(.19 * SR)
    eco[k:] = x[:-k] * .22
    return x + eco


def buzina():
    """Buzina de navio: um toque longo e grave, com o eco do outro lado da barra."""
    d = 6.5
    t = T(d)
    e = np.minimum(t / .22, 1) * np.clip((3.6 - t) / .5, 0, 1)
    f = 1 - .03 * np.exp(-t * 6)
    p = 2 * np.pi * np.cumsum(f) / SR
    x = np.tanh(2.2 * sum(a * (np.sin(p * h) + .6 * np.sin(2 * p * h) + .5 * np.sin(3 * p * h) + .35 * np.sin(5 * p * h) + .2 * np.sin(7 * p * h)) for h, a in ((87.3, 1), (110.2, .8), (130.8, .5))))
    x = passa(x, 50, 1700) * e * (1 + .05 * np.sin(2 * np.pi * 4.3 * t))
    y = x.copy()
    for s, g in ((.9, .30), (1.9, .16), (2.6, .08)):
        k = int(s * SR)
        y[k:] += passa(x, 50, 420)[:-k] * g
    return y


def eco(x, voltas=((.11, .30), (.19, .20), (.31, .12)), cauda=.35):
    """Pequena sala: dá corpo sem embolar."""
    y = np.concatenate([x, np.zeros(int(cauda * SR))])
    z = y.copy()
    for s, g in voltas:
        k = int(s * SR)
        z[k:] += passa(y, 300, 6000)[:-k] * g
    return z


def moeda():
    """Metal batendo, duas notas de sino e uma chuva de brilhos que sobe."""
    t = T(.95)
    x = np.zeros_like(t)
    for t0, f, v in ((0, 1318.5, 1), (.065, 1975.5, 1.15)):
        u = np.maximum(t - t0, 0)
        x += v * sum(a * np.sin(2 * np.pi * f * h * u) * np.exp(-u * d) for h, a, d in ((1, 1, 7), (.5, .35, 9), (2.0, .55, 11), (3.01, .32, 16), (5.4, .16, 30))) * (t >= t0) * np.minimum(1, u * 900)
    for k in range(9):  # brilho
        u = t - (.10 + .042 * k)
        f = 2637 * 2 ** ([0, 4, 7, 12, 16, 19, 24, 19, 24][k] / 24)
        x += np.where(u > 0, np.sin(2 * np.pi * f * u) * np.exp(-np.maximum(u, 0) * 26), 0) * .26 * (1 - k * .05)
    x += passa(rng.standard_normal(len(t)), 5000) * np.exp(-t * 60) * .35
    return eco(x, ((.09, .22), (.17, .14)), .2)


def carga():
    """Energia subindo: varredura ascendente, quatro notas em arpejo e um brilho no fim."""
    t = T(1.15)
    x = np.zeros_like(t)
    for k, f in enumerate((523.25, 659.25, 784.0, 1046.5)):
        u = np.maximum(t - .075 * k, 0)
        x += (np.sin(2 * np.pi * f * u) + .5 * np.sin(4 * np.pi * f * u + .4) + .25 * np.sin(6 * np.pi * f * u)) * np.exp(-u * 4.6) * np.minimum(u * 120, 1) * (.75 + .12 * k)
    f = 260 * 2 ** (t / .42 * 2)
    x += passa(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 400, 4200) * np.clip(1 - t / .42, 0, 1) * np.minimum(t * 12, 1) * .42
    return eco(x)


def tiro():
    """Disparo de energia: estalo, queda rápida de tom com dente de serra e um soco grave."""
    t = T(.36)
    f = 260 + 2500 * np.exp(-t * 24)
    p = np.cumsum(f) / SR
    x = (np.sin(2 * np.pi * p) + .6 * (2 * (p * 1.005 % 1) - 1) + .35 * np.sin(4.03 * np.pi * p)) * np.exp(-t * 13)
    return passa(x * np.minimum(t * 1500, 1), 110, 9000) + passa(rng.normal(0, 1, len(t)), 1200, 9000) * np.exp(-t * 45) * .8 + np.sin(2 * np.pi * np.cumsum(70 + 160 * np.exp(-t * 30)) / SR) * np.exp(-t * 18) * 1.0


def explosao():
    t = T(2.8)
    r = rng.normal(0, 1, len(t))
    grave = passa(r, 28, 190) * np.exp(-t * 2.0) * 5 + np.sin(2 * np.pi * np.cumsum(36 + 80 * np.exp(-t * 9)) / SR) * np.exp(-t * 3.8) * 1.5
    meio = passa(r, 190, 2200) * (np.exp(-t * 5.0) * 2.6 + np.exp(-t * 1.7) * .5)
    agudo = passa(r, 2200, 10000) * np.exp(-t * 20) * 1.9
    cacos = np.zeros_like(t)
    for _ in range(26):
        i = int(rng.uniform(.10, 1.3) * SR)
        m = int(.10 * SR)
        cacos[i:i + m] += np.sin(2 * np.pi * rng.uniform(1500, 5200) * np.arange(m) / SR) * np.exp(-np.arange(m) / SR * rng.uniform(35, 90)) * rng.uniform(.08, .28)
    return np.tanh((grave + meio + agudo) * 1.5) * np.minimum(t * 900, 1) + cacos


def acerto():
    """Confirmação seca de que o tiro acertou."""
    t = T(.22)
    return (np.sin(2 * np.pi * 1480 * t) + .8 * np.sin(2 * np.pi * 2220 * t) + .4 * np.sin(2 * np.pi * 4440 * t)) * np.exp(-t * 32) + passa(rng.normal(0, 1, len(t)), 2000, 9000) * np.exp(-t * 90) * .9


def turbo():
    """Sopro de turbina que abre e sobe, com um chute grave na saída."""
    t = T(1.25)
    e = np.minimum(t / .07, 1) * np.exp(-np.maximum(t - .18, 0) * 3.1)
    r = rng.standard_normal(len(t))
    x = np.zeros_like(t)
    for k in range(6):  # filtro que varre: faixas de ruído entrando uma depois da outra
        c = 420 * 1.75 ** k
        x += passa(r, c * .75, c * 1.35) * np.exp(-((t - .04 - .07 * k) / (.10 + .10 * k)) ** 2) * 1.7
    f = 210 * 2 ** (np.minimum(t, .5) / .5 * 1.55)
    p = np.cumsum(f) / SR
    x += passa(2 * (p % 1) - 1 + .7 * (2 * (p * 1.008 % 1) - 1), 250, 5200) * e * .42
    x += passa(r, 900, 7000) * e * .35
    return x * e ** .5 + np.sin(2 * np.pi * np.cumsum(48 + 110 * np.exp(-t * 20)) / SR) * np.exp(-t * 9) * 1.2


def alerta():
    """Dois avisos: a zona vai fechar."""
    t = T(.85)
    x = np.zeros_like(t)
    for t0 in (0, .24):
        u = np.maximum(t - t0, 0)
        p = 2 * np.pi * (740 - 120 * u) * u
        x += (np.sin(p) + .5 * np.sin(2 * p) + .35 * np.sin(3 * p)) * (t >= t0) * np.minimum(u * 200, 1) * np.exp(-u * 11)
    return eco(x)


def entrou():
    """Alguém chegou na sala."""
    t = T(.8)
    x = np.zeros_like(t)
    for t0, f in ((0, 587.3), (.11, 880.0)):
        u = np.maximum(t - t0, 0)
        x += (np.sin(2 * np.pi * f * u) + .4 * np.sin(4 * np.pi * f * u) + .15 * np.sin(8 * np.pi * f * u)) * (t >= t0) * np.minimum(u * 300, 1) * np.exp(-u * 7)
    return eco(x)


def show():
    """Música original do Aurora: 124 bpm, lá menor, 32 compassos (~62 s), em laço."""
    bpm = 124
    b = 60 / bpm
    n = int(32 * 4 * b * SR)
    mix = np.zeros((n + SR * 3, 2))
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)

    def poe(s, t, v=1.0, p=.5):
        i = int(t * SR)
        s = s if s.ndim == 2 else np.stack([s * np.cos(p * np.pi / 2), s * np.sin(p * np.pi / 2)], 1) * 1.2
        k = min(len(s), len(mix) - i)
        mix[i:i + k] += s[:k] * v
    tt = T(.42)
    bumbo = np.sin(2 * np.pi * np.cumsum(48 + 130 * np.exp(-tt * 34)) / SR) * np.exp(-tt * 7.5) + .12 * passa(rng.standard_normal(len(tt)), 2500) * np.exp(-tt * 180)
    tt = T(.32)
    palma = passa(rng.standard_normal((len(tt), 2)), 900, 7500) * (np.exp(-tt * 16) * (1 + .6 * (np.sin(2 * np.pi * 85 * tt) > 0) * (tt < .035)))[:, None]
    tt = T(.05)
    chim = passa(rng.standard_normal(len(tt)), 8000) * np.exp(-tt * 90)
    tt = T(.24)
    chim_a = passa(rng.standard_normal(len(tt)), 7000) * np.exp(-tt * 15)

    def serra(f, d, det=.006, vozes=5):
        t = T(d)
        s = np.zeros((len(t), 2))
        for k in range(vozes):
            q = (k / (vozes - 1) - .5) * 2
            ph = (f * (1 + det * q) * t + rng.random()) % 1
            w = 2 * ph - 1
            s += np.stack([w * (.5 - .4 * q), w * (.5 + .4 * q)], 1)
        return s / vozes
    prog = [(57, (0, 3, 7, 10)), (53, (0, 4, 7, 11)), (60, (0, 4, 7, 11)), (55, (0, 4, 7, 9))]  # Am7 F7M C7M G6
    mel = [(0, 76), (.75, 79), (1.5, 81), (2.5, 79), (3, 76), (4, 72), (4.75, 76), (5.5, 77), (6.5, 76), (7, 72), (8, 79), (8.75, 83), (9.5, 84), (10.5, 83), (11, 79), (12, 74), (12.75, 79), (13.5, 81), (14.5, 83), (15.5, 79)]
    for c in range(32):
        t0 = c * 4 * b
        raiz, ac = prog[c % 4]
        cheio_ = c >= 8 and not 20 <= c < 24
        if not 20 <= c < 23:
            for k in range(4):
                poe(bumbo, t0 + k * b, .95)
        if c >= 4 and not 20 <= c < 24:
            for k in (1, 3):
                poe(palma, t0 + k * b, .42)
            for k in range(8):
                poe(chim_a if k % 2 else chim, t0 + (k + 0) * b / 2, .17 if k % 2 else .2, .62)
            for k in range(16):
                if (k * 7 + c) % 5 < 2:
                    poe(chim, t0 + k * b / 4, .13, .3)
        duck = lambda d, o=0: (.28 + .72 * np.clip(((T(d) + o) % b) / b * 1.7, 0, 1))[:, None] if not 20 <= c < 24 else np.ones((len(T(d)), 1))
        for q in ac:  # acordes
            s = serra(hz(raiz + q), 4 * b)
            s = passa(s, 180, 900 + 2600 * (cheio_ or 20 <= c < 24) * (.5 + .5 * np.sin(c * .8)))
            poe(s * duck(4 * b) * np.minimum(1, T(4 * b) * 30)[:, None], t0, .20)
        if c >= 4:  # baixo sincopado
            for k in (0, .75, 1.5, 2, 2.75, 3.5):
                t = T(b * .62)
                f = hz(raiz - 24 + (12 if k in (1.5, 3.5) else 0))
                s = np.tanh(2.2 * (np.sin(2 * np.pi * f * t) + .5 * np.sin(4 * np.pi * f * t))) * np.exp(-t * 3.5) * np.minimum(1, t * 300)
                poe(passa(s, None, 900), t0 + k * b, .34)
        if c >= 2:  # arpejo
            for k in range(16):
                t = T(.30)
                f = hz(raiz + 12 + ac[(k * 3) % 4] + (12 if k % 8 > 4 else 0))
                s = (np.sin(2 * np.pi * f * t) + .35 * np.sign(np.sin(2 * np.pi * f * t))) * np.exp(-t * 13) * np.minimum(1, t * 500)
                for e, (dt, v) in enumerate(((0, .12), (b * .75, .055), (b * 1.5, .028))):
                    poe(passa(s, 300, 5000), t0 + k * b / 4 + dt, v, .25 + .5 * ((k + e) % 2))
        if (c >= 12) and c % 4 == 0 and not 20 <= c < 24:  # melodia
            for k, m_ in mel:
                t = T(b * .95)
                vib = 1 + .006 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t * 4)
                ph = 2 * np.pi * np.cumsum(hz(m_) * vib) / SR
                s = (np.sin(ph) + .5 * np.sin(2 * ph) + .3 * np.sin(3 * ph) + .15 * np.sin(5 * ph)) * np.minimum(1, t * 60) * np.exp(-t * 2.2)
                for dt, v, p in ((0, .17, .5), (b * .75, .07, .2), (b * 1.5, .04, .8)):
                    poe(s, t0 + k * b + dt, v, p)
        if c == 23:  # subida
            t = T(4 * b)
            poe(passa(rng.standard_normal((len(t), 2)), 1200) * (t / t[-1])[:, None] ** 2, t0, .28)
    mix[:SR * 3] += mix[n:n + SR * 3]
    return np.tanh(mix[:n] * 1.15)


def fogos():
    t = T(2.6)
    x = passa(rng.standard_normal(len(t)), 40, 700) * np.exp(-t * 3.2) * 1.8
    est = np.zeros_like(t)
    for _ in range(90):
        i = int((.18 + rng.exponential(.45)) * SR)
        if i < len(t) - 900:
            est[i:i + 800] += rng.standard_normal(800) * np.exp(-np.arange(800) / 110) * rng.uniform(.2, .7)
    return x + passa(est, 1500, 9000) * .8


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    salva("motor", motor())
    salva("vento", vento())
    salva("colisao", batida_colisao(), .95, forca=2.2)
    salva("vila", vila(), .6)
    salva("publico", publico(), .7)
    salva("agua", agua(), .5)
    salva("fogos", fogos(), .95, forca=3)
    salva("sino_igreja", sino(233, 5.0, 1.5) + .6 * sino(311, 5.0) * .5, .9, forca=1.5)
    salva("arco", eco(sino(880, 1.4, 1.8) + .5 * np.pad(sino(1318.5, 1.4, 1.6), (int(.1 * SR), 0))[:len(T(1.4))]), .9, forca=2)
    salva("centro", eco(np.concatenate([sino(1318.5, .09, 1.8), sino(1760, 1.4, 1.8)])), .9, forca=2)
    t = T(.07)
    salva("toque", np.sin(2 * np.pi * 1250 * t) * np.exp(-t * 90) + .4 * np.sin(2 * np.pi * 2500 * t) * np.exp(-t * 130), .8, forca=1.5)
    salva("fim", sum(np.pad(sino(f, 2.2), (int(i * .13 * SR), int((4 - i) * .13 * SR))) for i, f in enumerate((523.3, 659.3, 784, 987.8, 1046.5))), .92, forca=1.8)
    salva("cidade", cidade(), .6)
    salva("trem", trem(), .75)
    salva("apito", apito(), .7)
    salva("mar", mar(), .6)
    salva("gaivota", gaivota(), .8, forca=1.4)
    salva("buzina", buzina(), .8)
    salva("moeda", moeda(), .95, forca=2)
    salva("carga", carga(), .95, forca=2)
    salva("tiro", tiro(), .95, forca=2.4)
    salva("explosao", explosao(), .8, forca=1.6)
    salva("acerto", acerto(), .95, forca=2.2)
    salva("turbo", turbo(), .95, forca=1.8)
    salva("alerta", alerta(), .9, forca=1.8)
    salva("entrou", entrou(), .9, forca=1.6)
