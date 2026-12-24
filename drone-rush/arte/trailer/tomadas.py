"""As tomadas do trailer: cenário, câmera e movimento de cada uma. Tempo em segundos dentro da tomada."""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector
import cena as K, cenarios as C, natureza_hd as N
from cena import P

T = {}


def curva(pts):
    """Curva suave (Catmull-Rom) por pontos (t, x, y, z...) — devolve f(t)."""
    a = np.array(pts, float); ts, v = a[:, 0], a[:, 1:]
    d = np.zeros_like(v)
    for i in range(len(v)):
        i0, i1 = max(i - 1, 0), min(i + 1, len(v) - 1); d[i] = (v[i1] - v[i0]) / max(ts[i1] - ts[i0], 1e-6)

    def f(t):
        i = int(np.clip(np.searchsorted(ts, t) - 1, 0, len(ts) - 2)); h = ts[i + 1] - ts[i]; u = (t - ts[i]) / h
        if u < 0:
            return v[0] + d[0] * (t - ts[0])
        if u > 1:
            return v[-1] + d[-1] * (t - ts[-1])
        return (2 * u ** 3 - 3 * u ** 2 + 1) * v[i] + (u ** 3 - 2 * u ** 2 + u) * h * d[i] + (-2 * u ** 3 + 3 * u ** 2) * v[i + 1] + (u ** 3 - u ** 2) * h * d[i + 1]
    return f


def treme(t, a=.012, s=0):
    """Mão do operador: tremor pequeno e lento."""
    return Vector([a * (math.sin(t * 2.1 + s + k * 1.7) + .5 * math.sin(t * 4.7 + s * 2 + k)) for k in range(3)])


# ------------------------------------------------------------------ VILA DO SOL: a rua colonial no fim da tarde

def monta_vila(T):
    C.abre()
    cam = [P(x, 0, -29) for x in range(-40, 46, 8)]
    col, _ = C.mundo(cam, 130, 260, arvores_hd=60)
    C.longe(col, cam, 150, 700, 2)
    s = C.Solo()
    T["solo"] = s
    C.chao_fino(s, col, -8, 44, 24.6, 33.2, .022)
    C.grama(s, col, cam, 24, 10)
    K.ceu_do_dia("table_mountain_2", 188, 1.0, .9); K.sol(188, 11, 7.0, (1.0, .66, .36), .55)
    T["drone"] = C.Drone("corpo", col, 1, 1.0)


def cam_vila(t, T):
    c = curva([(0, 40, 1.05, -29.6), (1.5, 30, 1.25, -28.8), (3, 19, 1.7, -28.4), (4.5, 7, 2.6, -28.8), (6, -6, 4.2, -29.2)])
    p = c(t); a = c(t + .55)
    return dict(de=P(*p) + treme(t), para=P(a[0], a[1] + .28 + .05 * t, a[2]), lente=26, rola=1.6 * math.sin(t * 1.3))


def anima_vila(t, T):
    d = curva([(0, 36.6, 1.5, -29.4), (1.5, 26.8, 1.75, -28.4), (3, 15.2, 2.15, -28.9), (4.5, 2.2, 3.3, -28.6), (6, -12, 5.6, -29.4)])
    p, q = d(t), d(t + .1)
    T["drone"].pos(C.atitude(P(*p), 90 - 60 * (q[2] - p[2]), -13, 14 * math.sin(t * 1.9)), t, 5200)


T["vila"] = dict(dur=132, passo=5, monta=monta_vila, cam=cam_vila, anima=anima_vila)
