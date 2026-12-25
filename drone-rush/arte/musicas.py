"""Compõe e sintetiza as músicas próprias do jogo (nada é amostrado de terceiros) e prepara as músicas que o autor do jogo mandar.

  python musicas.py compoe <pasta jogo/musicas>          sintetiza as músicas próprias
  python musicas.py traz <pasta jogo/musicas> <lugar> <arquivo> ["Nome"]   converte, nivela o volume, mede o andamento e coloca no jogo
Lugares: festival (a banda toca), menu, vila, neon, vale, porto, corrida, batalha.
"""
import sys, os, json, subprocess, re, unicodedata
import numpy as np
from scipy.signal import butter, sosfilt, lfilter

SR = 44100
rng = np.random.default_rng(21)
T = lambda s: np.arange(int(s * SR)) / SR
hz = lambda m: 440 * 2 ** ((m - 69) / 12)


def passa(x, lo=None, hi=None, o=2):
    if lo:
        x = sosfilt(butter(o, lo, "high", fs=SR, output="sos"), x, axis=0)
    if hi:
        x = sosfilt(butter(o, hi, "low", fs=SR, output="sos"), x, axis=0)
    return x


def grava(arq, x, lufs=-14.0):
    """Nivela a sonoridade para todas as músicas tocarem no mesmo volume."""
    dado = np.asarray(x, np.float32).tobytes()
    ent = ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-"]
    r = subprocess.run(["ffmpeg", "-hide_banner", *ent, "-af", "ebur128", "-f", "null", "-"], input=dado, capture_output=True).stderr.decode()
    i = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ent, "-af", f"volume={lufs - i}dB,alimiter=limit=0.89:level=false", "-c:a", "libvorbis", "-q:a", "4", "-map_metadata", "-1", arq], input=dado, check=True)


# ------------------------------------------------------------------ mesa

class Mesa:
    """Trilha estéreo em laço: o que passa do fim volta no começo."""
    def __init__(s, bpm, compassos, por=4):
        s.b = 60 / bpm
        s.por = por
        s.n = int(round(compassos * por * s.b * SR))
        s.x = np.zeros((s.n, 2))
        s.eco = np.zeros((s.n, 2))

    def poe(s, som, batida, v=1.0, p=.5, eco=0.0):
        if som.ndim == 1:
            som = np.stack([som * np.cos(p * np.pi / 2), som * np.sin(p * np.pi / 2)], 1) * 1.3
        i = int(batida * s.b * SR) % s.n
        while len(som):
            k = min(len(som), s.n - i)
            s.x[i:i + k] += som[:k] * v
            if eco:
                s.eco[i:i + k] += som[:k] * v * eco
            som = som[k:]
            i = 0

    def fecha(s, sala=1.6, ganho=1.0, batidas_eco=.75):
        """Eco no compasso e uma sala simples, sempre dando a volta no laço."""
        y = s.eco
        d = int(batidas_eco * s.b * SR)
        e = sum(np.roll(y[:, ::-1] if k % 2 else y, d * k, 0) * g for k, g in ((1, .45), (2, .24), (3, .12)))
        n = int(sala * SR)
        r = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR * 4.6 / sala)[:, None]
        r = passa(r, 250, 5200)
        r /= np.sqrt((r ** 2).sum(0))
        f = np.fft.rfft(y, axis=0) * np.fft.rfft(r, s.n, axis=0)
        x = s.x + passa(e, 200, 6000) + np.fft.irfft(f, s.n, axis=0) * .8
        x = passa(np.concatenate([x[-SR:], x]), 28)[SR:]
        return np.tanh(x * ganho)


# ------------------------------------------------------------------ instrumentos

_corda = {}


def corda(m, d=1.8, brilho=.5, seca=.996, dedo=.18):
    """Corda dedilhada (Karplus-Strong)."""
    c = (m, d, brilho, seca, dedo)
    if c not in _corda:
        f = hz(m)
        n = int(SR / f - .5)
        q = rng.uniform(-1, 1, n)
        q = passa(np.tile(q, 3), None, 900 + 9000 * brilho)[-n:]
        q -= np.roll(q, int(n * dedo)) * .85  # posição do dedo
        x = np.zeros(int(d * SR))
        x[:n] = q
        a = np.zeros(n + 2)
        a[0] = 1
        g = seca ** (110 / f) if f > 110 else seca
        fr = SR / f - .5 - n
        a[n] -= g * .5 * (1 - fr) + 0
        a[n + 1] -= g * .5 * 1 + g * .5 * fr
        y = lfilter([1], a, x)
        y /= np.abs(y).max() + 1e-9
        _corda[c] = y * np.minimum(1, (d - T(d)) * 12)
    return _corda[c]


def violao(m, d=2.2):
    y = corda(m, d, .30, .9955)
    return y + .35 * passa(y, 90, 240) + .15 * passa(y, 380, 520)


def guitarra(notas, d, ganho=9.0, abafa=0.0):
    """Notas somadas antes da distorção, como num amplificador; caixa simulada por filtros."""
    s = sum(corda(m, max(d, .3) + .05, .75, .9985) for m in notas)[:int(d * SR)]
    t = T(d)[:len(s)]
    if abafa:
        s = s * np.exp(-t * abafa)
    s = np.tanh(passa(s, 110) * ganho) + .3 * np.tanh(passa(s, 700) * ganho * 1.5)
    s = passa(passa(s, 90, 4200), None, 5200)
    return s * np.minimum(1, (d - t) * 60) * np.minimum(1, t * 900)


def solo(m0, m1, d, ganho=14.0):
    t = T(d)
    f = hz(m1) * 2 ** ((m0 - m1) / 12 * np.exp(-t * 26)) * (1 + .009 * np.sin(2 * np.pi * 5.6 * t) * np.clip(t * 4 - .6, 0, 1))
    p = np.cumsum(f) / SR
    s = np.tanh((2 * (p % 1) - 1 + .4 * np.sin(2 * np.pi * p)) * ganho * .25)
    return passa(s, 250, 3800) * np.minimum(1, t * 250) * np.minimum(1, (d - t) * 40) * (.75 + .25 * np.exp(-t * 3))


def baixo(m, d, sujo=1.6, dedo=1.0):
    t = T(d)
    f = hz(m)
    s = np.sin(2 * np.pi * f * t) + .55 * np.sin(4 * np.pi * f * t) * np.exp(-t * 5) + .35 * np.sin(6 * np.pi * f * t) * np.exp(-t * 8) + .2 * np.sin(8 * np.pi * f * t) * np.exp(-t * 12)
    return np.tanh(s * sujo) * np.exp(-t * 1.8 * dedo) * np.minimum(1, t * 400) * np.minimum(1, (d - t) * 60)


def serra(m, d, det=.007, vozes=5):
    t = T(d)
    s = np.zeros((len(t), 2))
    for k in range(vozes):
        q = (k / (vozes - 1) - .5) * 2
        w = 2 * ((hz(m) * (1 + det * q) * t + rng.random()) % 1) - 1
        s += np.stack([w * (.5 - .4 * q), w * (.5 + .4 * q)], 1)
    return s / vozes


def almofada(notas, d, corte=1600, ataque=.8):
    t = T(d)
    s = passa(sum(serra(m, d) for m in notas), 140, corte)
    return s * (np.minimum(1, t / ataque) * np.minimum(1, (d - t) / min(1.0, d * .3)))[:, None]


def eletrico(m, d=2.0):
    """Piano elétrico por modulação de fase."""
    t = T(d)
    f = hz(m)
    s = np.sin(2 * np.pi * f * t + 1.6 * np.exp(-t * 5) * np.sin(2 * np.pi * f * t)) + .22 * np.sin(2 * np.pi * f * 14 * t) * np.exp(-t * 22)
    s = s * np.exp(-t * (1.1 + f / 700)) * np.minimum(1, t * 500) * np.minimum(1, (d - t) * 20)
    q = .5 + .28 * np.sin(2 * np.pi * 4.6 * t)
    return np.stack([s * (1 - q), s * q], 1) * 1.3


def flauta(m, d):
    t = T(d)
    f = hz(m) * (1 + .006 * np.sin(2 * np.pi * 5.1 * t) * np.clip(t * 3 - .5, 0, 1))
    p = 2 * np.pi * np.cumsum(f) / SR
    a = np.minimum(1, t / .07) * np.minimum(1, (d - t) / .09)
    return (np.sin(p) + .28 * np.sin(2 * p) + .08 * np.sin(3 * p) + passa(rng.standard_normal(len(t)), hz(m) * .9, hz(m) * 2.2) * .10) * a


def marimba(m, d=.9):
    t = T(d)
    f = hz(m)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 6) + .45 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 18) + .12 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 40)) * np.minimum(1, t * 900)


def bumbo(f=48, soco=130, d=.42):
    t = T(d)
    return np.sin(2 * np.pi * np.cumsum(f + soco * np.exp(-t * 34)) / SR) * np.exp(-t * 7.5) + .18 * passa(rng.standard_normal(len(t)), 2000) * np.exp(-t * 160)


def caixa(d=.30, corpo=190, areia=1.0):
    t = T(d)
    return (np.sin(2 * np.pi * (corpo + 60 * np.exp(-t * 40)) * t) * np.exp(-t * 20) * .8 + passa(rng.standard_normal(len(t)), 1100, 9500) * np.exp(-t * 15) * areia)


def prato(d=.06, k=70, lo=7000):
    t = T(d)
    return passa(rng.standard_normal(len(t)), lo) * np.exp(-t * k)


def ataque():
    t = T(2.4)
    return passa(rng.standard_normal((len(t), 2)), 3500, 14000) * (np.exp(-t * 2.2) * np.minimum(1, t * 400))[:, None]


def chocalho(d=.09):
    t = T(d)
    return passa(rng.standard_normal(len(t)), 5000, 12000) * np.sin(np.pi * t / d) ** 2


def aro():
    t = T(.08)
    return (np.sin(2 * np.pi * 1700 * t) + .6 * np.sin(2 * np.pi * 860 * t)) * np.exp(-t * 80)


def tom(f, d=.4):
    t = T(d)
    return np.sin(2 * np.pi * np.cumsum(f * (1 + .5 * np.exp(-t * 26))) / SR) * np.exp(-t * 8) + .1 * passa(rng.standard_normal(len(t)), 800, 5000) * np.exp(-t * 60)


# ------------------------------------------------------------------ músicas da banda

def aurora():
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
    return np.tanh(mix[:n] * 1.15), bpm


def ceu_aberto():
    """Rock de festival: 138 bpm, mi menor, 40 compassos (~70 s)."""
    s = Mesa(138, 40)
    raizes = [(40, 0), (36, 0), (43, 0), (38, 0)]  # E5 C5 G5 D5
    refrao = [36, 43, 38, 40]
    B, C = bumbo(52, 150), caixa()
    fino, aberto = prato(), prato(.30, 12, 6000)
    mel = [(0, 71, 1.5), (1.5, 74, .5), (2, 76, 2), (4, 79, 1.5), (5.5, 78, .5), (6, 74, 2), (8, 71, 1.5), (9.5, 74, .5), (10, 76, 1), (11, 78, 1), (12, 81, 1.5), (13.5, 79, .5), (14, 78, 2)]
    grito = [(0, 83, 3), (3, 81, 1), (4, 79, 3), (7, 78, 1), (8, 78, 2), (10, 81, 2), (12, 79, 1), (13, 78, 1), (14, 76, 2)]
    for c in range(40):
        t0 = c * 4
        intro, verso, ref, ponte = c < 4, 4 <= c < 12 or 20 <= c < 24, 12 <= c < 20 or 32 <= c < 40, 24 <= c < 32
        r = (refrao if ref else [q[0] for q in raizes])[c % 4]
        if ref:
            for k in (0, 1.5, 2, 3.5):
                s.poe(guitarra([r, r + 7, r + 12], .48 * 60 / 138 * 3), t0 + k, .20, .12, .1)
                s.poe(guitarra([r, r + 7, r + 12, r + 16 if r != 40 else r + 15], .48 * 60 / 138 * 3, 7), t0 + k, .20, .88, .1)
        elif ponte:
            for k in range(8):
                a = [0, 7, 12, 15, 19, 15, 12, 7][k] if r == 40 else [0, 7, 12, 16, 19, 16, 12, 7][k]
                s.poe(corda(r + 12 + a, 1.6, .7), t0 + k / 2, .30, .3 + .4 * (k % 2), .5)
        else:
            for k in range(8):
                s.poe(guitarra([r, r + 7], .20, 9, 9 if k % 4 else 0), t0 + k / 2, .21, .12, .05)
                s.poe(guitarra([r, r + 7], .20, 8, 9 if k % 4 else 0), t0 + k / 2 + .01, .21, .88, .05)
        if not intro:
            for k in range(8):
                s.poe(baixo(r - 12 + (12 if ref and k == 7 else 0), .20 if not ponte else .4), t0 + k / 2, .42)
            for k in ((0, 2.5) if verso else (0, .5, 2, 2.5) if ref else (0,)):
                s.poe(B, t0 + k, .85)
            for k in (1, 3) if not ponte else (2,):
                s.poe(C, t0 + k, .52, .5, .25)
            for k in range(8):
                s.poe(aberto if ref and k % 2 == 0 else fino, t0 + k / 2, .17 if ref else .20, .62)
        else:
            for k in range(4):
                s.poe(fino, t0 + k, .3, .6)
        if c in (4, 12, 16, 20, 32, 36):
            s.poe(ataque(), t0, .30)
        if c in (11, 19, 31, 39, 3):
            for k in range(8):
                s.poe(C if k < 4 else tom([210, 170, 130, 95][k - 4]), t0 + 2 + k / 4, .30 + .03 * k, .35 + .04 * k)
        if verso and c % 4 == 0 and c >= 8:
            for k, m, d in mel:
                s.poe(solo(m - 1, m, d * s.b * .96), t0 + k, .15, .45, .45)
        if ref and c % 4 == 0:
            for k, m, d in grito:
                s.poe(solo(m - 2, m, d * s.b * .97), t0 + k, .19, .55, .5)
        if ponte or ref:
            s.poe(almofada([r + 24, r + 31, r + 36], 4 * s.b, 2200, .3), t0, .10, eco=.3)
    return s.fecha(1.5, 1.25), 138


def noite_alta():
    """Pop de estádio: 104 bpm, ré maior, 32 compassos (~74 s)."""
    s = Mesa(104, 32)
    ac = [(38, (50, 54, 57, 62)), (45, (49, 52, 57, 61)), (47, (50, 54, 59, 62)), (43, (50, 55, 59, 62))]  # D A Bm G
    B, C, P = bumbo(46, 120), caixa(.34, 175), prato()
    mel = [(0, 78, 1), (1, 76, .5), (1.5, 74, 1.5), (3, 73, 1), (4, 74, 1), (5, 76, .5), (5.5, 73, 2.5), (8, 74, 1), (9, 78, .5), (9.5, 81, 1.5), (11, 78, 1), (12, 79, 1.5), (13.5, 78, .5), (14, 74, 2)]
    for c in range(32):
        t0 = c * 4
        b, a = ac[c % 4]
        cheio, calmo = 8 <= c < 16 or c >= 24, 16 <= c < 20
        s.poe(almofada(a, 4 * s.b, 2600 if cheio else 1300, .2), t0, .22 if cheio else .15, eco=.25)
        for k in range(8):  # dedilhado limpo com eco
            s.poe(corda(a[(k * 3) % 4] + 12, 1.4, .6), t0 + k / 2, .20, .25 + .5 * (k % 2), .6)
        if c >= 4 and not calmo:
            for k in (0, 1.5, 2, 3.5) if cheio else (0, 2):
                s.poe(baixo(b, s.b * (.9 if cheio else 1.8), 1.8), t0 + k, .42)
            for k in (0, 1.75, 2.5) if cheio else (0, 2.5):
                s.poe(B, t0 + k, .9)
            for k in (1, 3):
                s.poe(C, t0 + k, .50, .5, .4)
            for k in range(16 if cheio else 8):
                s.poe(P, t0 + k / (4 if cheio else 2), .16 if k % 2 == 0 else .10, .62)
        if cheio:
            s.poe(guitarra([b + 12, b + 19, b + 24], 4 * s.b * .98, 6), t0, .13, .1, .1)
            s.poe(guitarra([b + 12, b + 19, b + 24], 4 * s.b * .98, 5), t0, .13, .9, .1)
        if c % 4 == 0 and (cheio or calmo):
            for k, m, d in mel:
                som = solo(m - .5, m, d * s.b * .96, 7) if cheio else flauta(m, d * s.b * .95) * .8
                s.poe(som, t0 + k, .20, .5, .6)
        if c in (4, 8, 12, 24, 28):
            s.poe(ataque(), t0, .28)
        if c in (7, 23):
            for k in range(8):
                s.poe(C, t0 + 2 + k / 4, .18 + .05 * k, .5, .2)
    return s.fecha(2.2, 1.2), 104


# ------------------------------------------------------------------ músicas de fundo

def fundo_menu():
    s = Mesa(84, 24)
    ac = [(41, (53, 57, 60, 64)), (38, (53, 57, 60, 62)), (43, (53, 58, 62, 65)), (36, (52, 58, 60, 64))]
    mel = [(0, 72, 1.5), (1.5, 76, 1), (2.5, 77, 1.5), (4.5, 74, 1), (5.5, 72, 2), (8, 74, 1.5), (9.5, 77, 1), (10.5, 81, 1.5), (12.5, 79, 1), (13.5, 76, 2)]
    for c in range(24):
        b, a = ac[c % 4]
        t0 = c * 4
        s.poe(almofada(a, 4 * s.b, 900, 1.0), t0, .22, eco=.4)
        for k in (0, 1.5, 2.5):
            for q in a[:3] if k else a:
                s.poe(eletrico(q, 2.2), t0 + k + .015 * (q % 3), .10, eco=.3)
        s.poe(baixo(b, s.b * 1.4, 1.2), t0, .34)
        s.poe(baixo(b + 7, s.b * .8, 1.2), t0 + 2.5, .26)
        if c >= 4:
            s.poe(bumbo(44, 70), t0, .5)
            s.poe(bumbo(44, 70), t0 + 2.5, .42)
            for k in (1, 3):
                s.poe(aro(), t0 + k, .22, .4, .5)
            for k in range(8):
                s.poe(chocalho(), t0 + k / 2 + (.08 if k % 2 else 0), .10, .65)
        if c % 8 == 4:
            for k, m, d in mel:
                s.poe(eletrico(m, d * s.b + .8), t0 + k, .20, eco=.7)
    return s.fecha(2.4, 1.1), 84


def fundo_vila():
    s = Mesa(92, 24)
    ac = [(43, (59, 62, 67)), (40, (59, 64, 67)), (45, (57, 60, 64)), (38, (57, 60, 66)), (43, (59, 62, 67)), (47, (59, 62, 66)), (36, (60, 64, 67)), (38, (57, 62, 66))]
    mel = [(0, 74, 1), (1, 71, .5), (1.5, 74, 1.5), (3, 76, 1), (4, 79, 1.5), (5.5, 78, .5), (6, 76, 2), (8, 72, 1), (9, 76, .5), (9.5, 81, 1.5), (11, 79, 1), (12, 78, 1.5), (13.5, 76, .5), (14, 74, 2)]
    for c in range(24):
        b, a = ac[c % 8]
        t0 = c * 4
        for k, q in ((0, b), (.5, a[0]), (1, a[1]), (1.5, a[2]), (2, b + 7), (2.5, a[1]), (3, a[2]), (3.5, a[0])):
            s.poe(violao(q), t0 + k + rng.uniform(0, .012), .34 if q < 50 else .25, .42 + .02 * k, .25)
        if c >= 8:
            for k in range(8):
                s.poe(chocalho(), t0 + k / 2 + (.06 if k % 2 else 0), .13 if k % 2 else .08, .7)
            s.poe(bumbo(60, 60, .3), t0, .35)
            s.poe(bumbo(60, 60, .3), t0 + 2, .28)
            s.poe(almofada(a, 4 * s.b, 800, 1.2), t0, .10, eco=.4)
        if c in (4, 12, 16):
            for k, m, d in mel:
                s.poe(flauta(m, d * s.b * .95), t0 + k, .20, .55, .5)
    return s.fecha(1.8, 1.1), 92


def fundo_neon():
    s = Mesa(100, 32)
    ac = [(33, (57, 60, 64, 67)), (29, (57, 60, 65, 69)), (36, (55, 60, 64, 67)), (31, (55, 59, 62, 67))]
    mel = [(0, 76, 1.5), (1.5, 79, .5), (2, 81, 2), (4.5, 79, .5), (5, 76, 1), (6, 72, 2), (8, 74, 1.5), (9.5, 76, .5), (10, 79, 2), (12, 78, .5), (12.5, 79, .5), (13, 74, 3)]
    B, C = bumbo(46, 120), caixa(.42, 170, 1.1)
    for c in range(32):
        b, a = ac[c % 4]
        t0 = c * 4
        for k in range(8):
            t = T(s.b * .46)
            w = passa(serra(b + (12 if k % 2 else 0), s.b * .46, .004, 3), None, 420 + 900 * (.5 + .5 * np.sin(c * .4)))
            s.poe(np.tanh(w * 2.5) * np.exp(-t * 4)[:, None], t0 + k / 2, .40)
        s.poe(almofada(a, 4 * s.b, 1500 + 900 * np.sin(c * .39), .3), t0, .17, eco=.4)
        if c >= 4:
            for k in (0, 2):
                s.poe(B, t0 + k, .85)
            for k in (1, 3):
                s.poe(C, t0 + k, .46, .5, .7)
            for k in range(8):
                s.poe(prato(), t0 + k / 2 + .5 * (k % 2 == 0) * 0, .15, .62)
        if c >= 8:
            for k in range(16):
                m = a[(k * 5) % 4] + 12 + (12 if k % 8 > 5 else 0)
                t = T(.24)
                w = 2 * ((hz(m) * t) % 1) - 1
                s.poe(passa(w * np.exp(-t * 14), 300, 3500), t0 + k / 4, .10, .2 + .6 * (k % 2), .8)
        if c % 8 == 4 and c >= 12:
            for k, m, d in mel:
                t = T(d * s.b * .95)
                f = hz(m) * (1 + .007 * np.sin(2 * np.pi * 5.3 * t) * np.minimum(1, t * 3))
                p = np.cumsum(f) / SR
                w = passa(2 * (p % 1) - 1 + .8 * np.sign(np.sin(2 * np.pi * p * 1.004)), 200, 2600)
                s.poe(w * np.minimum(1, t * 90) * np.minimum(1, (t[-1] - t) * 25), t0 + k, .13, .5, .9)
    return s.fecha(2.2, 1.15), 100


def fundo_vale():
    s = Mesa(78, 20)
    ac = [(38, (57, 62, 66)), (43, (59, 62, 67)), (47, (59, 62, 66)), (45, (57, 61, 64)), (38, (57, 62, 66)), (40, (59, 64, 67)), (43, (59, 62, 67)), (45, (57, 61, 64))]
    mel = [(0, 78, 2), (2, 76, 1), (3, 74, 1), (4, 71, 2), (6, 74, 2), (8, 78, 1), (9, 81, 1), (10, 83, 2), (12, 81, 3)]
    for c in range(20):
        b, a = ac[c % 8]
        t0 = c * 4
        for k, q in ((0, b), (.5, a[1]), (1, a[2]), (1.5, a[1]), (2, a[0]), (2.5, a[2]), (3, a[1]), (3.5, a[2] + 12)):
            s.poe(corda(q, 2.4, .55, .997), t0 + k + rng.uniform(0, .010), .30, .35 + .3 * (k % 1), .35)
        if c >= 4:
            s.poe(almofada([b + 12, *a], 4 * s.b, 1100, 1.4), t0, .13, eco=.5)
            s.poe(baixo(b, s.b * 1.8, 1.1, .7), t0, .30)
            s.poe(baixo(b + 7, s.b * 1.5, 1.1, .7), t0 + 2, .22)
        if c >= 8:
            for k, v in ((0, .34), (1.5, .16), (2, .26), (3, .16), (3.5, .12)):  # pandeiro surdo e pratinela
                s.poe(tom(92, .5), t0 + k, v)
            for k in range(8):
                s.poe(chocalho(.07), t0 + k / 2, .12 if k % 2 else .07, .68)
        if c in (4, 12, 16):
            for k, m, d in mel:
                s.poe(flauta(m, d * s.b * .96), t0 + k, .22, .5, .8)
    return s.fecha(2.8, 1.1), 78


def fundo_porto():
    """Bossa à beira-mar."""
    s = Mesa(116, 32)
    ac = [(41, (57, 60, 64, 67)), (41, (57, 60, 64, 67)), (43, (59, 62, 65, 69)), (43, (59, 62, 65, 69)), (43, (58, 62, 65, 69)), (36, (58, 62, 64, 69)), (41, (57, 60, 64, 67)), (36, (58, 61, 64, 67))]
    mel = [(0, 76, 1.5), (1.5, 72, .5), (2, 69, 1.5), (4, 67, .5), (4.5, 69, 3), (8, 77, 1.5), (9.5, 74, .5), (10, 71, 1.5), (12, 69, .5), (12.5, 71, 3), (16, 77, 1.5), (17.5, 74, .5), (18, 70, 1.5), (20, 69, .5), (20.5, 67, 2.5), (24, 72, 1), (25, 76, 1), (26, 81, 3)]
    for c in range(32):
        b, a = ac[c % 8]
        t0 = c * 4
        for k in ((0, 1.5, 3) if c % 2 == 0 else (.5, 2, 3)):
            for i, q in enumerate(a):
                s.poe(violao(q, 1.2), t0 + k + i * .012, .19, .36 + .05 * i, .18)
        for k, q in ((0, b), (1.5, b), (2, b + 7), (3.5, b + 7)):
            s.poe(baixo(q, s.b * (1.3 if k % 1 == 0 else .45), 1.1, 1.2), t0 + k, .30)
        for k in range(8):
            s.poe(chocalho(.06), t0 + k / 2, .12 if k % 2 == 0 else .07, .68)
        if c >= 4:
            for k in ((0, 1.5, 3) if c % 2 == 0 else (1, 2.5)):
                s.poe(aro(), t0 + k, .20, .38, .3)
            s.poe(bumbo(55, 40, .25), t0, .30)
            s.poe(bumbo(55, 40, .25), t0 + 2, .30)
        if c in (8, 24):
            for k, m, d in mel:
                s.poe(marimba(m, 1.1) if c == 8 else flauta(m, d * s.b * .95) * .7, t0 + k, .30, .58, .6)
    return s.fecha(1.8, 1.1), 116


def fundo_acao(bpm=150, semente=0, tonica=38):
    """Perseguição: bateria quebrada, baixo que rosna e cordas curtas. Serve à corrida e à batalha."""
    s = Mesa(bpm, 40)
    batalha = semente == 1
    raiz = [0, 0, 3, -2] if batalha else [0, -4, 3, -2]
    B, C = bumbo(50, 150), caixa(.26, 200)
    for c in range(40):
        t0 = c * 4
        r = tonica + raiz[c // 2 % 4]
        forte = 8 <= c < 20 or c >= 28
        meio = 20 <= c < 24
        for k in range(16):  # baixo em semicolcheias com filtro que mexe
            if (k * 5 + c) % 8 in (0, 2, 3, 5, 6) and not meio:
                w = serra(r - (0 if batalha else 0), s.b * .24, .005, 3)
                w = np.tanh(passa(w, None, 300 + 1700 * (.5 + .5 * np.sin(k * .8 + c * .5)) * (1.0 if forte else .45)) * 3)
                s.poe(w * np.exp(-T(s.b * .24) * 7)[:, None], t0 + k / 4, .30)
        if c >= 2 and not meio:
            for k in ((0, 1.75, 2.5) if batalha else (0, 1, 2, 3)):
                s.poe(B, t0 + k, .85)
            for k in (1, 3):
                s.poe(C, t0 + k, .50, .5, .2)
            if batalha:
                s.poe(C, t0 + 3.75, .18)
            for k in range(16):
                s.poe(prato(.05, 90), t0 + k / 4, .17 if k % 4 == 2 else .09, .62)
        menor = (0, 3, 7, 10)
        for k in range(8 if not forte else 16):  # cordas curtas
            q = r + 24 + menor[(k * 3 + c) % 4] + (12 if k % 8 > 5 else 0)
            t = T(.16)
            w = passa(serra(q, .16, .008, 4), 300, 3600) * (np.exp(-t * 16) * np.minimum(1, t * 300))[:, None]
            s.poe(w, t0 + k / (2 if not forte else 4), .20, eco=.35)
        if forte and c % 2 == 0:
            s.poe(almofada([r + 12, r + 19, r + 24, r + 27], 8 * s.b, 2400, .1), t0, .13, eco=.3)
            for k, m in ((0, 24), (3, 27), (4, 31), (6, 29 if batalha else 34), (7, 27)):
                s.poe(solo(r + m - 1, r + m, s.b * .9, 9), t0 + k, .11, .5, .6)
        if meio:
            s.poe(tom(60, .8), t0, .6, .5, .4)
            s.poe(tom(60, .8), t0 + 1.5, .4, .5, .4)
        if c in (2, 8, 14, 24, 28, 34):
            s.poe(ataque(), t0, .26)
        if c in (7, 23, 27, 39):
            for k in range(16):
                s.poe(C, t0 + k / 4, .08 + .022 * k)
    return s.fecha(1.3, 1.25), bpm


PROPRIAS = [
    ("festival", "aurora", "Aurora", aurora),
    ("festival", "ceu_aberto", "Céu Aberto", ceu_aberto),
    ("festival", "noite_alta", "Noite Alta", noite_alta),
    ("menu", "hangar", "Hangar", fundo_menu),
    ("vila", "vila_do_sol", "Vila do Sol", fundo_vila),
    ("neon", "chuva_de_neon", "Chuva de Neon", fundo_neon),
    ("vale", "serra_acima", "Serra Acima", fundo_vale),
    ("porto", "mare_mansa", "Maré Mansa", fundo_porto),
    ("corrida", "contra_o_relogio", "Contra o Relógio", lambda: fundo_acao(150, 0, 38)),
    ("batalha", "zona_fechada", "Zona Fechada", lambda: fundo_acao(140, 1, 36)),
]


# ------------------------------------------------------------------ músicas recebidas

def compasso(x):
    """Andamento e instante da primeira batida, pela energia dos ataques."""
    m = passa(x.mean(1), None, 180) if x.ndim == 2 else x
    p = 512
    n = len(m) // p
    fx = SR / p

    def ataques(s):
        e = np.sqrt((s[:n * p].reshape(n, p) ** 2).mean(1))
        return np.maximum(0, np.diff(np.log(e + 1e-3), prepend=0))
    o = ataques(m) + .5 * ataques(passa(x.mean(1), 1500))
    o = o - np.convolve(o, np.ones(43) / 43, "same")
    melhor = (0, 120.0, 0.0)
    ts = np.arange(n) / fx
    for bpm in np.arange(70, 180, .1):
        z = np.abs((o * np.exp(-2j * np.pi * ts * bpm / 60)).sum()) + .5 * np.abs((o * np.exp(-4j * np.pi * ts * bpm / 60)).sum())
        z *= np.exp(-.5 * (np.log2(bpm / 122) / .55) ** 2)
        if z > melhor[0]:
            f = np.angle((o * np.exp(-2j * np.pi * ts * bpm / 60)).sum())
            melhor = (z, float(bpm), float((-f / (2 * np.pi)) % 1 * 60 / bpm))
    return round(melhor[1], 2), round(melhor[2], 3)


def lista(pasta):
    p = os.path.join(pasta, "lista.json")
    return p, (json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {})


def anota(pasta, lugar, arq, nome, bpm, inicio):
    p, d = lista(pasta)
    d[f"{lugar}/{arq}"] = {"nome": nome, "bpm": bpm, "inicio": inicio}
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)


def compoe(pasta, so=None):
    for lugar, arq, nome, f in PROPRIAS:
        if so and arq not in so:
            continue
        x, bpm = f()
        os.makedirs(os.path.join(pasta, lugar), exist_ok=True)
        grava(os.path.join(pasta, lugar, arq + ".ogg"), x)
        anota(pasta, lugar, arq + ".ogg", nome, bpm, 0.0)
        print("  ", lugar, arq, f"{len(x) / SR:.1f}s", flush=True)


def traz(pasta, lugar, arq, nome=None):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", arq, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(float)
    forte = np.flatnonzero(np.abs(x).max(1) > .003)
    x = x[forte[0]:forte[-1] + 1]
    nome = nome or os.path.splitext(os.path.basename(arq))[0]
    curto = re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()).strip("_") or "musica"
    bpm, ini = compasso(x)
    os.makedirs(os.path.join(pasta, lugar), exist_ok=True)
    grava(os.path.join(pasta, lugar, curto + ".ogg"), x)
    anota(pasta, lugar, curto + ".ogg", nome, bpm, ini)
    print(f"{lugar}/{curto}.ogg  {len(x) / SR:.0f}s  {bpm} batidas por minuto, primeira em {ini}s")


if __name__ == "__main__":
    if sys.argv[1] == "compoe":
        compoe(sys.argv[2], sys.argv[3:])
    else:
        traz(*sys.argv[2:])
