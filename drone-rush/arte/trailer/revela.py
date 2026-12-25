"""Dos quadros-chave aos quadros finais: movimento, obturador, foco, névoa, brilho e revelação."""
import ctypes, json, math, os, sys
import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, minimum_filter, zoom

DADOS = os.environ.get("TRAILER_DADOS", os.path.expanduser("~/.cache/drone-rush-trailer"))
Q = ctypes.CDLL(f"{DADOS}/quadro.so")
F = 24
LADO = 640 if os.environ.get("PREVIA") else 1920
F4 = np.ctypeslib.ndpointer("f4", flags="C"); U1 = np.ctypeslib.ndpointer("u1", flags="C"); I4 = np.ctypeslib.ndpointer("i4", flags="C"); U2 = np.ctypeslib.ndpointer("u2", flags="C")
ci, cf = ctypes.c_int, ctypes.c_float
Q.bordas.argtypes = [F4, U1, ci, ci, U1, F4]
Q.limpa.argtypes = [F4, F4, F4, ci, ci]
Q.leva.argtypes = [F4, U1, U1, ci, ci, F4, cf, ci, ci, I4, I4, F4, F4, F4, F4]
Q.junta.argtypes = [F4, F4, F4, F4, F4, F4, ci, ci, F4, F4, F4, F4, F4, F4, cf, ci, ci, I4, I4, F4, F4, cf]
Q.lente.argtypes = [F4, F4, ci, ci, I4, I4, cf, cf, cf, F4]
Q.tapa.argtypes = [F4, F4, ci, ci, I4, I4]
Q.revela.argtypes = [F4, ci, ci, I4, I4, F4, ci, cf, cf, cf, cf, ctypes.c_uint, cf, U2]
Q.nevoa.argtypes = [F4, F4, ci, ci, cf, F4, cf, cf, cf, F4, F4, F4, cf, cf]


def faixas(lado, cruz=True):
    a = np.zeros(lado, "i4"); b = np.full(lado, lado, "i4")
    if cruz:
        k = int(lado * (1 - 1080 / 1920) / 2); fora = np.r_[0:k, lado - k:lado]; a[fora] = k; b[fora] = lado - k
    return a, b


def vaza(c, z, forte=2.5, n=7):
    """A luz de uma lâmpada vaza uns 3 pontos para o fundo ao lado; quando o fundo anda, o vazamento viraria um risco. Troca pelo fundo limpo mais próximo."""
    b = c.max(-1) > forte
    if not b.any():
        return
    p = minimum_filter(np.where(b, z, 1e9).astype("f4"), n); m = z > p * 1.06
    if m.any():
        j = distance_transform_edt(m | b, return_distances=False, return_indices=True); y, x = np.where(m); c[y, x] = c[j[0][y, x], j[1][y, x]]


class Chave:
    def __init__(s, arq, P, antes=None):
        d = np.load(arq); s.m = json.loads(str(d["meta"])); s.t = s.m["t"]
        s.cor = np.ascontiguousarray(d["cor"].astype("f4")); s.z = np.ascontiguousarray(np.maximum(d["z"], .02)); s.id = np.ascontiguousarray(d["id"])
        s.id[binary_dilation(s.id == 255, iterations=2)] = 255  # a beirada do anteparo dos cantos vem escurecida
        s.h, s.w = s.z.shape
        s.cam = np.array(s.m["cam"]); s.f = s.m["lente"] / 36 * s.w
        if antes:
            antes(s)
        vaza(s.cor, s.z)
        s.q = np.empty(s.z.shape, "u1"); s.conf = np.empty(s.z.shape, "f4"); Q.bordas(s.z, s.id, s.w, s.h, s.q, s.conf)
        Q.limpa(s.cor, s.z, s.conf, s.w, s.h)
        s.objs = {int(k): np.array(v) for k, v in s.m["objs"].items()}
        n = P.get("nevoa")
        if n:
            sol = np.array(P.get("sol", (0, 0, 1)), "f4")
            Q.nevoa(s.cor, s.z, s.w, s.h, s.f, np.ascontiguousarray(s.cam[:3].astype("f4")), n["beta"], n.get("altura", 60), n.get("base", 0), np.array(n["ar"], "f4"), sol, np.array(n.get("sol", (0, 0, 0)), "f4"), n.get("g", .7), n.get("ceu", 4000))


def leva(k, cam, f, objs, lado, xa, xb, desl=(0, 0)):
    Ki = np.array([[1 / k.f, 0, -k.w / 2 / k.f, 0], [0, -1 / k.f, k.h / 2 / k.f, 0], [0, 0, -1, 0], [0, 0, 0, 1.0]])
    Ko = np.array([[f, 0, -(lado / 2 + desl[0]), 0], [0, -f, -(lado / 2 + desl[1]), 0], [0, 0, -1, 0], [0, 0, 0, 1.0]])
    ci_ = np.linalg.inv(cam); m = np.zeros((256, 12), "f4")
    base = Ko @ ci_ @ k.cam @ Ki; m[:] = base[:3].ravel()
    for i, M in k.objs.items():
        if i in objs:
            m[i] = (Ko @ ci_ @ objs[i] @ np.linalg.inv(M) @ k.cam @ Ki)[:3].ravel()
    z = np.empty((lado, lado), "f4"); u = np.empty_like(z); v = np.empty_like(z); pt = np.empty(k.w * k.h * 3, "f4")
    Q.leva(k.z, k.id, k.q, k.w, k.h, m.ravel(), lado / (k.w / 1.035), lado, lado, xa, xb, z, u, v, pt)
    return z, u, v


Q.feixe.argtypes = [F4, F4, ci, ci, I4, I4, cf, F4, F4, F4, cf, cf, cf, F4, F4, ci, cf]
Q.particulas.argtypes = [F4, F4, ci, ci, I4, I4, F4, ci, F4, ci, cf]
_ru = None


def luzes(cor, z, cam, f, lista, t, k=1.0):
    global _ru
    from PIL import Image
    if _ru is None:
        _ru = np.ascontiguousarray(np.asarray(Image.open(f"{DADOS}/ph/ruido.png").resize((512, 512)))[..., 2].astype("f4") / 255)
    n = len(cor); xa, xb = faixas(n); m = np.ascontiguousarray(np.array(cam)[:3].astype("f4"))
    for o, d, r0, tg, al, c, g in lista:
        Q.feixe(cor, z, n, n, xa, xb, f, m, np.array(o, "f4"), np.array(d, "f4"), r0, tg, al, np.array(c, "f4") * g * k, _ru, 512, t)


def quadro(ka, kb, t, estado, lado=LADO, sub=6, obt=.5, fundo=None, reserva=()):
    """estado(t) -> (matriz da câmera, lente, {id: matriz}). Devolve cor linear e profundidade.
    fundo: (máscara de saída, distância): marca o que está na frente dessa distância (o título passa por trás)."""
    xa, xb = faixas(lado)
    ac = np.zeros((lado, lado, 4), "f4"); zs = np.full((lado, lado), -1, "f4"); zm = None
    for i in range(sub):
        tt = t + ((i + .5) / sub - .5) * obt / F if sub > 1 else t
        cam, lente, objs = estado(tt)
        f = lente / 36 * lado
        a = leva(ka, cam, f, objs, lado, xa, xb)
        if kb is None:
            b = a; s = 0.0; kb_ = ka
        else:
            b = leva(kb, cam, f, objs, lado, xa, xb); kb_ = kb
            s = min(max((tt - ka.t) / max(kb.t - ka.t, 1e-6), 0), 1); s = s * s * (3 - 2 * s)
        Q.junta(ka.cor, kb_.cor, ka.z, kb_.z, ka.conf, kb_.conf, ka.w, ka.h, *a, *b, s, lado, lado, xa, xb, ac, zs, 1.0)
        if zm is None:
            zm = zs.copy()
        elif i <= sub // 2:  # profundidade do meio da exposição; onde ele não viu nada, vale a do instante visto mais perto
            np.copyto(zm, zs, where=zs > 0)
        else:
            np.copyto(zm, zs, where=(zm <= 0) & (zs > 0))
        if fundo:
            np.add(fundo[0], (zs > 0) & (zs < fundo[1]), out=fundo[0])
    falta = ac[..., 3] <= 0; dentro = np.zeros_like(falta); c0 = xa[0]; dentro[:, c0:lado - c0] = True; dentro[c0:lado - c0] = True; falta &= dentro
    if reserva and falta.sum() > 25 * (lado / 1920) ** 2:  # o que os dois vizinhos não viram, os quadros-chave seguintes talvez tenham visto
        cam, lente, objs = estado(t); f = lente / 36 * lado; fz = np.zeros((lado, lado), "f4")
        for k in reserva:
            a = leva(k, cam, f, objs, lado, xa, xb); a2, z2 = np.zeros_like(ac), np.full_like(zs, -1)
            Q.junta(k.cor, k.cor, k.z, k.z, k.conf, k.conf, k.w, k.h, *a, *a, 0.0, lado, lado, xa, xb, a2, z2, 1.0); m = falta & (a2[..., 3] > 0) & (z2 > fz)
            ac[m] = a2[m]; zm[m] = z2[m]; fz[m] = z2[m]
    meia = (ac[..., 3] > .5) & (ac[..., 3] < sub - .5)  # visto só em parte da exposição: o resto do tempo ali era fundo, não a silhueta
    if meia.any():
        p = (ac[..., 3] > sub - .5) * np.clip(zm, 0, 400) ** 2 * 1e-3; p = p.astype("f4"); q = gaussian_filter(p, 2.2, truncate=3); y, x = np.where(meia & (q > 1e-6))
        for c in range(3):
            v = gaussian_filter(ac[..., c] / sub * p, 2.2, truncate=3); ac[y, x, c] += (sub - ac[y, x, 3]) * v[y, x] / q[y, x]
        ac[y, x, 3] = sub
    n = Q.tapa(ac, zm, lado, lado, xa, xb)
    resto = (ac[..., 3] <= 0) & dentro
    if resto.any():  # vão largo demais para o tapa: copia o ponto visto mais próximo, nunca deixa preto
        y, x = np.where(resto); j = distance_transform_edt(ac[..., 3] <= 0, return_distances=False, return_indices=True)[:, y, x]; ac[y, x] = ac[j[0], j[1]]; zm[y, x] = zm[j[0], j[1]]
    cor = ac[..., :3] / np.maximum(ac[..., 3:], 1e-9)
    return np.ascontiguousarray(cor), np.where(zm > 0, zm, 1e5).astype("f4"), n


_lut = {}


def amplia(a, r, n):
    """Amplia a imagem a por r até n pontos de lado, com os centros dos pontos no lugar certo (sem quadriculado)."""
    x = np.clip((np.arange(n) + .5) / r - .5, 0, len(a) - 1); i = np.minimum(x.astype(int), len(a) - 2); f = (x - i).astype("f4")
    b = a[i] * (1 - f)[:, None] + a[i + 1] * f[:, None]; return (b[:, i] * (1 - f) + b[:, i + 1] * f).astype("f4")


def acaba(cor, z, P, n=0, lado=LADO):
    """Foco, brilho, raios de sol, cor e grão."""
    xa, xb = faixas(lado); k = lado / 1920
    fo = P.get("foco")
    if fo:
        o = np.zeros_like(cor); Q.lente(cor, z, lado, lado, xa, xb, fo["d"], fo["forca"] * k, fo.get("max", 26) * k, o); cor = o
    ex = 2.0 ** P.get("exposicao", 0)
    cor = cor * (np.array(P.get("branco", (1, 1, 1)), "f4") * ex)
    # brilho da lente: o que é muito claro espalha
    p = cor[:lado // 4 * 4, :lado // 4 * 4].reshape(lado // 4, 4, lado // 4, 4, 3).mean((1, 3))
    q = np.minimum(np.maximum(p - P.get("corte", 1.2), 0), 30)
    b = np.zeros_like(p)
    for sg, w in ((1.2, .30), (4, .26), (12, .22), (36, .22)):
        r = max(1, int(sg / 2)); d = q if r == 1 else q[:len(q) // r * r, :len(q) // r * r].reshape(len(q) // r, r, len(q) // r, r, 3).mean((1, 3))
        g = np.stack([gaussian_filter(d[..., c], sg * k / r) for c in range(3)], -1)
        if r > 1:
            g = np.stack([amplia(g[..., c], r, len(q)) for c in range(3)], -1)
        b += g * w
    b *= P.get("brilho", .5)
    if P.get("veu"):
        m4 = len(p) // 4 * 4; pq = np.minimum(p[:m4, :m4], 30).reshape(m4 // 4, 4, m4 // 4, 4, 3).mean((1, 3)); v = np.stack([amplia(gaussian_filter(pq[..., c], 14 * k), len(p) / len(pq), len(p)) for c in range(3)], -1); b += v * P["veu"]
    cor = cor + np.stack([amplia(b[..., c], 4, lado) for c in range(3)], -1)
    nm = P.get("lut", "m")
    if nm not in _lut:
        _lut[nm] = np.ascontiguousarray(np.load(f"{DADOS}/lut_{nm}.npy").astype("f4"))
    o = np.zeros((lado, lado, 3), "u2")
    Q.revela(np.ascontiguousarray(cor.astype("f4")), lado, lado, xa, xb, _lut[nm], 48, -12.0, 5.0, P.get("grao", .022), P.get("vinheta", .16), n * 7 + 1, P.get("sat", 1.06), o)
    return o


def recorta(o):
    n = len(o); k = int(n * (1 - 1080 / 1920) / 2)
    return o[k:n - k], o[:, k:n - k]


def prova(arq, P, saida, lado=None, nome=None):
    from PIL import Image
    k = Chave(arq, P); lado = lado or int(k.w / 1.035) // 4 * 4
    cam, lente = k.cam, k.m["lente"] * 1.035
    c, z, n = quadro(k, None, k.t, lambda t: (cam, lente, k.objs), lado, 1)
    if nome:
        import extras
        extras.poe(nome, k.t, c, z, cam, lente / 36 * lado, P)
    P = {q: v(k.t) if callable(v) else v for q, v in P.items()}
    Image.fromarray((acaba(c, z, P, 0, lado) >> 8).astype("u1")).save(saida)


if __name__ == "__main__":  # python revela.py TOMADA prova.npz saida.png [lado]
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from tomadas_pos import POS
    prova(sys.argv[2], POS[sys.argv[1]], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else None, sys.argv[1])
