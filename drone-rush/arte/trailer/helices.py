"""Hélices fora do render: tira o disco transparente dos quadros-chave (devolvendo o fundo que está atrás) e o desenha de novo, no lugar exato, em cada quadro final.
Sem isso o disco leva com ele um pedaço do cenário. `python helices.py` mede os modelos no Blender e grava DADOS/helices.npz."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.ndimage import binary_closing, distance_transform_edt

ORDEM = ["corpo", "raio", "cometa", "vortice", "flecha"]
TOMADAS = dict(vila=(["corpo"], 1.0), ponte=(["cometa"], 1.5), porto=(["raio"], 2.1), porto2=(["raio"], 1.7), vale=(["corpo"], 1.0), festival=(["corpo"], 1.6), neon=(["corpo"], 2.3), corrida=(["raio", "flecha", "cometa"], 1.6),
               moedas=(["vortice"], 1.7), batalha=(["corpo", "raio", "cometa", "vortice", "flecha", "raio", "cometa"], 4.0), estudio=(ORDEM, 1.0), final=(ORDEM, 1.75))
_d = None


def dados():
    global _d
    if _d is None:
        d = np.load(os.environ["TRAILER_DADOS"] + "/helices.npz"); _d = {q: (d[q + "_disco"], d[q + "_corpo"]) for q in ORDEM}
    return _d


def alfa(ra, an):
    """O mesmo desenho do material do Blender: denso no cubo, quase nada na ponta."""
    return np.clip(.30 + (ra - .015) / .115 * (.07 - .30), .07, .30) * (.75 + .45 * np.sin(2 * an))


def borrao(ra, an, r, giro=0.0):
    """O que a foto de uma hélice girando mostra: véu translúcido, as duas pás insinuadas em leque e a ponta mais marcada."""
    k = np.clip(ra / r, 0, 1.1); pa = np.abs(np.cos(an - giro)) ** 5; return np.minimum(np.clip(.66 - .36 * k, .30, .60) + .34 * pa * np.clip(1.25 - k, 0, 1) + .26 * np.exp(-((k - .94) / .05) ** 2), .9)


def _planos(nome, objs, cam):
    """Cada disco visto pela câmera: índice do drone, centro, eixos x e y, normal, raio."""
    quais, esc = TOMADAS[nome]; inv = np.linalg.inv(np.array(cam))
    for i, q in enumerate(quais, 1):
        if i not in objs:
            continue
        for d in dados()[q][0]:
            L = np.eye(4); L[:3] = d[:12].reshape(3, 4); r, z = d[12], d[13]; S = np.diag([esc, esc, esc, 1.0]); M = inv @ np.array(objs[i]) @ S @ L; c = M @ np.array([0, 0, z, 1.0]); yield i, c[:3], M[:3, 0], M[:3, 1], np.cross(M[:3, 0], M[:3, 1]), r


def _janela(c, ex, ey, n, r, f, w, h, folga=2):
    """Pontos da imagem que caem no disco: recorte, profundidade, raio local e ângulo."""
    a = np.linspace(0, 6.2832, 24, endpoint=False); p = c + r * (np.cos(a)[:, None] * ex + np.sin(a)[:, None] * ey)
    if p[:, 2].max() > -.05:
        return None
    x = w / 2 + f * p[:, 0] / -p[:, 2]; y = h / 2 - f * p[:, 1] / -p[:, 2]; x0, x1, y0, y1 = max(int(x.min()) - folga, 0), min(int(x.max()) + folga + 1, w), max(int(y.min()) - folga, 0), min(int(y.max()) + folga + 1, h)
    if x0 >= x1 or y0 >= y1:
        return None
    X, Y = np.meshgrid((np.arange(x0, x1) + .5 - w / 2) / f, -(np.arange(y0, y1) + .5 - h / 2) / f); den = X * n[0] + Y * n[1] - n[2]; den = np.where(np.abs(den) < 1e-9, 1e-9, den); s = c @ n / den
    q = np.stack([X * s, Y * s, -s], -1) - c; u, v = q @ ex / (ex @ ex), q @ ey / (ey @ ey); return (slice(y0, y1), slice(x0, x1)), s, np.hypot(u, v), np.arctan2(v, u)


def tira(k, nome, objs):
    """No quadro-chave k: onde o disco cobre o cenário, volta a cor, a profundidade e o dono do que está atrás."""
    if nome not in TOMADAS:
        return
    quais, esc = TOMADAS[nome]; m = np.zeros(k.z.shape, bool); veu = np.ones(k.z.shape, "f4"); tol = .006 * esc
    for i, c, ex, ey, n, r in _planos(nome, objs, k.cam):
        j = _janela(c, ex, ey, n, r, k.f, k.w, k.h)
        if j:
            s_, z, ra, an = j; d = (k.id[s_] == i) & (ra <= r * 1.03) & (np.abs(k.z[s_] - z) < tol + .004 * np.abs(z) + np.abs(np.gradient(z, axis=0)) * 1.5); m[s_] |= d; veu[s_] *= np.where(ra <= r, 1 - alfa(ra, an), 1).astype("f4")
    if not m.any():
        return
    y, x = np.where(m); s_ = (slice(max(y.min() - 60, 0), y.max() + 61), slice(max(x.min() - 60, 0), x.max() + 61)); M = m[s_]; Z, I, C = k.z[s_], k.id[s_], k.cor[s_]; h, w = M.shape
    zb = np.full(M.shape, 1e9, "f4"); ib = np.zeros(M.shape, "u1"); inv = np.linalg.inv(k.cam)
    for i, q in enumerate(quais, 1):  # o corpo do drone atrás do disco: pontos da malha projetados
        if i in objs:
            p = dados()[q][1] * esc; T = inv @ np.array(objs[i]); p = p @ T[:3, :3].T + T[:3, 3]; p = p[p[:, 2] < -.05]; px = (k.w / 2 + k.f * p[:, 0] / -p[:, 2]).astype(int) - s_[1].start; py = (k.h / 2 - k.f * p[:, 1] / -p[:, 2]).astype(int) - s_[0].start; d = (px >= 0) & (py >= 0) & (px < w) & (py < h)
            t = np.full(M.shape, 1e9, "f4"); np.minimum.at(t, (py[d], px[d]), -p[d, 2]); t[t > 1e8] = 0; f = binary_closing(np.pad(t > 0, 2), iterations=2)[2:-2, 2:-2]; g = distance_transform_edt(t <= 0, return_distances=False, return_indices=True); t = np.where(f, t[g[0], g[1]], 1e9); d = t < zb; zb[d] = t[d]; ib[d] = i
    donos = np.isin(I, np.arange(1, len(quais) + 1)); g = distance_transform_edt(donos | M, return_distances=False, return_indices=True); corpo = M & (ib > 0); fundo = M & (ib == 0)
    Zf, If = Z[g[0], g[1]], I[g[0], g[1]]; C[M] /= np.maximum(veu[s_][M], .4)[:, None]; Z[corpo] = zb[corpo]; I[corpo] = ib[corpo]; Z[fundo] = Zf[fundo]; I[fundo] = If[fundo]


def poe(nome, t, est, obt, cor, z, frente=None):
    """Desenha os discos no quadro pronto, com o borrão do obturador e atrás do que estiver na frente."""
    if nome not in TOMADAS:
        return
    lado = len(cor); al = {}
    for k in range(5):
        cam, lente, objs = est(t + (k - 2) / 5 * obt / 24)
        for i, c, ex, ey, n, r in _planos(nome, objs, cam):
            j = _janela(c, ex, ey, n, r, lente / 36 * lado, lado, lado)
            if not j:
                continue
            s_, s, ra, an = j; px = np.hypot(*np.gradient(ra)) if min(ra.shape) > 1 else 1; a = borrao(ra, an, r, t * 41 + i) * np.clip((r - ra) / np.maximum(px, 1e-6) + .5, 0, 1) * (z[s_] > s * .997) * (s > 0)
            A = al.setdefault("a", np.zeros((lado, lado), "f4")); A[s_] = 1 - (1 - A[s_]) * (1 - a / 5)
    if "a" in al:
        A = al["a"]; y, x = np.where(A > 1e-4)
        if len(y):
            s_ = (slice(y.min(), y.max() + 1), slice(x.min(), x.max() + 1)); amb = float(np.minimum(cor[s_], 2).mean()) * np.array([.42, .41, .40], 'f4'); B = A[s_][..., None]; cor[s_] = cor[s_] * (1 - B) + amb * B
            if frente is not None:
                frente[s_] = np.maximum(frente[s_], (A[s_] > .02) * .85)


def mede():
    import cenarios as C, bpy
    C.abre(); col = C.colecao("medida"); r = {}; g = np.random.default_rng(1)
    for q in ORDEM:
        d = C.Drone(q, col, 1, 1.0); l, tri = [], []
        for o in d.o.children:
            v = np.empty(len(o.data.vertices) * 3, "f4"); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); M = np.array(o.matrix_basis)
            if o.name.startswith("disco"):
                l.append([*M[:3].ravel(), np.hypot(v[:, 0], v[:, 1]).max(), v[:, 2].mean()]); continue
            o.data.calc_loop_triangles(); f = np.empty(len(o.data.loop_triangles) * 3, "i4"); o.data.loop_triangles.foreach_get("vertices", f); tri.append((v @ M[:3, :3].T + M[:3, 3])[f.reshape(-1, 3)])
        tri = np.concatenate(tri); ar = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1); e = g.choice(len(tri), 500000, p=ar / ar.sum()); a, b = g.random((2, len(e), 1)); s = a + b > 1; a, b = np.where(s, 1 - a, a), np.where(s, 1 - b, b); p = tri[e, 0] + a * (tri[e, 1] - tri[e, 0]) + b * (tri[e, 2] - tri[e, 0])
        r[q + "_disco"], r[q + "_corpo"] = np.array(l, "f8").reshape(-1, 14), p.astype("f4"); print(q, len(l), len(tri))
    np.savez(os.environ["TRAILER_DADOS"] + "/helices.npz", **r)


if __name__ == "__main__":
    mede()
