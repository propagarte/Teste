"""Gera os quadros finais de uma tomada a partir dos quadros-chave.
  python monta.py TOMADA                    vídeo-base horizontal e vertical + profundidade
  python monta.py TOMADA quadro N SAIDA.png  um quadro só
  python monta.py TOMADA remenda A B         refaz só os quadros A..B do vídeo-base que já existe
"""
import bisect, json, math, os, subprocess, sys, time
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import tomadas, tomada, revela as R, extras, helices
from tomadas_pos import POS

F = 24


class Falso:
    """Faz as vezes de um objeto do Blender para as funções de movimento: só guarda a matriz."""
    def __init__(s, idx=0):
        s.pass_index, s.data, s.hide_render, s.matrix_world, s.location, s.rotation_euler = idx, NS(energy=0, color=0), False, np.eye(4), None, None

    def pos(s, m, t=0, rpm=0):
        s.matrix_world = m

    def anda(s, t):
        pass


def falsos(nome):
    from mathutils import Matrix
    T = dict(tomadas.T[nome]); T["drone"], T["pai"], T["d"], T["d2"], T["povo"], T["fio"] = Falso(1), Falso(2), Falso(1), Falso(1), Falso(), Falso()
    T["ds"] = [Falso(i + 1) for i in range(dict(corrida=3, batalha=7).get(nome, 5))]; T["moedas"] = [(Falso(10 + i), .62 + i * .40) for i in range(9)]; T["publico"] = [(Falso(g), Matrix.Identity(4)) for g in range(100, 160)]
    T["rodas"], T["bielas"] = [(Falso(i), Matrix.Identity(4)) for i in (3, 4, 5)], [(Falso(6), Matrix.Identity(4))]
    T["luz"] = [[Falso()] * 4 for _ in range(5)]; T["spots"] = [Falso() for _ in range(12)]; T["clarao"] = [Falso() for _ in range(3)]
    return T


USA = dict(vila=["drone"], ponte=["drone"], porto=["drone"], porto2=["drone"], vale=["drone", "pai", "rodas", "bielas"], festival=["drone", "publico"], neon=["drone"], corrida=["ds"], moedas=["drone", "moedas"], batalha=["ds"], estudio=["ds"], final=["ds"], abertura=[])


def estado(nome, T):
    guarda = {}

    def f(t):
        if t not in guarda:
            if "anima" in T:
                T["anima"](t, T)
            o = {}
            for k in USA[nome]:
                v = T[k]
                for q in (v if isinstance(v, list) else [v]):
                    q = q[0] if isinstance(q, tuple) else q; o[q.pass_index] = np.array(q.matrix_world)
            c = T["cam"](t, T); guarda[t] = (np.array(tomada.matriz_camera(c)), c.get("lente", 24), o)
        return guarda[t]
    return f


class Tomada:
    def __init__(s, nome):
        s.nome, s.P, s.T = nome, POS[nome], falsos(nome); s.est = estado(nome, s.T); s.qs = tomada.chaves(s.T); s.ks = {}

    def chave(s, i):
        if i not in s.ks:
            for j in [j for j in s.ks if abs(j - i) > 2]:
                del s.ks[j]
            k = R.Chave(f"{tomada.SAI}/{s.nome}/{i:03d}.npz", s.P, lambda k: helices.tira(k, s.nome, s.est(k.t)[2])); k.objs = s.est(k.t)[2]; s.ks[i] = k
        return s.ks[i]

    def passos_do_obturador(s, k, est, t, obt):
        """Quantas exposições parciais o borrão de movimento precisa para não aparecer em degraus."""
        g = np.arange(12, k.w - 12, max(k.w // 30, 1)); y, x = (q.ravel() for q in np.meshgrid(g, g)); z = k.z[y, x]; m = z < 300
        if not m.any():
            return 5
        p = np.stack([(x - k.w / 2) / k.f * z, -(y - k.h / 2) / k.f * z, -z, np.ones_like(z)])[:, m]; w = k.cam @ p; r = []
        for d in (-.5, .5):
            cam, lente, _ = est(t + d * obt / F); q = np.linalg.inv(cam) @ w; f = lente / 36 * R.LADO; v = -q[2] > .1; r.append(np.where(v, np.stack([q[0], q[1]]) * f / np.maximum(-q[2], .1), np.nan))
        d = np.hypot(*(r[1] - r[0])); d = np.nanpercentile(d, s.P.get('pct', 93)) if np.isfinite(d).any() else 0; return int(np.clip(math.ceil(d / s.P.get('finura', 7)), 5, s.P.get('sub_max', 28)))

    def quadro(s, n, sub=0):
        t = n / F; i = min(bisect.bisect_right(s.qs, n), len(s.qs) - 1) - 1; a, b = s.chave(i), s.chave(i + 1)
        for c in s.T.get("corte", []):  # corte seco dentro da tomada: não mistura os dois lados
            if a.t < c / F <= b.t + 1e-6 and not (n >= c and a.t >= c / F):
                if n < c:
                    b = None if a.t < c / F else b
                else:
                    a, b = s.chave(i + 1), None
        est = s.est
        for c in s.T.get("corte", []):
            est = (lambda e, lim, dep: lambda q: e(max(q, lim) if dep else min(q, lim - 1e-3)))(est, c / F, n >= c)
        obt = s.P.get("obturador", .5); sub = sub or s.passos_do_obturador(a, est, t, obt)
        fr = np.zeros((R.LADO, R.LADO), "f4"); D = s.P.get("titulo", 6.0); D = D(t) if callable(D) else D
        lim = [0] + [c / F for c in s.T.get("corte", [])] + [1e9]; j = bisect.bisect_right(lim, t + 1e-6) - 1
        reserva = [s.chave(j_) for j_ in (i - 1, i + 2) if 0 <= j_ < len(s.qs) and lim[j] - 1e-6 <= s.qs[j_] / F < lim[j + 1] - 1e-6]
        cor, z, f = R.quadro(a, b, t, est, sub=sub, obt=obt, fundo=(fr, D), reserva=reserva); fr /= sub
        cam, lente, _ = est(t); helices.poe(s.nome, t, est, obt, cor, z, fr); extras.poe(s.nome, t, cor, z, cam, lente / 36 * R.LADO, s.P, (fr, D))
        P = {k: v(t) if callable(v) else v for k, v in s.P.items()}  # exposição pode variar no tempo, como a íris da câmera
        return R.acaba(cor, z, P, n), np.clip(fr, 0, 1), f


def main():
    nome = sys.argv[1]; T = Tomada(nome)
    if len(sys.argv) > 2 and sys.argv[2] == "quadro":
        from PIL import Image
        t0 = time.time(); o, fr, f = T.quadro(int(sys.argv[3])); Image.fromarray((o >> 8).astype("u1")).save(sys.argv[4]); Image.fromarray((fr * 255).astype("u1")).save(sys.argv[4][:-4] + "_m.png"); print("%.1f s, buracos %d" % (time.time() - t0, f)); return
    sai = f"{R.DADOS}/base" + ("_previa" if tomada.PREVIA else ""); os.makedirs(sai, exist_ok=True); L = R.LADO; h = L * 1080 // 1920; canos = {}
    for k, w, a, cinza in (("h", L, h, 0), ("v", h, L, 0), ("hm", L, h, 1), ("vm", h, L, 1)):
        canos[k] = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray" if cinza else "rgb48le", "-s", f"{w}x{a}", "-r", str(F), "-i", "-", "-c:v", "libx264", "-threads", "1", "-preset", "veryfast", "-rc-lookahead", "4", "-bf", "0", "-refs", "1", "-crf", "12" if cinza else "8", "-pix_fmt", "yuv420p" if cinza else "yuv444p10le", f"{sai}/{nome}_{k}.tmp.mkv"], stdin=subprocess.PIPE)
    t0 = time.time(); vaos = []; faixa = range(T.T["dur"]); velho = {}
    if len(sys.argv) > 2 and sys.argv[2] == "remenda":
        faixa = range(int(sys.argv[3]), int(sys.argv[4]) + 1); velho = {k: subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", f"{sai}/{nome}_{k}.mkv", "-f", "rawvideo", "-pix_fmt", "gray" if len(k) > 1 else "rgb48le", "-"], stdout=subprocess.PIPE) for k in canos}
    for n in range(T.T["dur"]):
        if velho:
            antigo = {k: velho[k].stdout.read(((L * h) if len(k) > 1 else (L * h * 6))) for k in canos}
            if n not in faixa:
                for k in canos:
                    canos[k].stdin.write(antigo[k])
                continue
        o, fr, f = T.quadro(n + T.T.get("inicio", 0)); vaos.append((f, n)); m = (fr * 255).astype("u1")
        for k, x in zip(("h", "v", "hm", "vm"), R.recorta(o) + R.recorta(m)):
            canos[k].stdin.write(np.ascontiguousarray(x).tobytes())
        if n % 24 == 0:
            print(f"{nome} {n} {(time.time() - t0) / (n + 1):.2f} s/quadro", flush=True)
    for k, p in canos.items():
        p.stdin.close(); assert p.wait() == 0; os.replace(f"{sai}/{nome}_{k}.tmp.mkv", f"{sai}/{nome}_{k}.mkv")
    print(nome, "maiores vãos (pontos, quadro):", sorted(vaos)[:-7:-1], flush=True)
    print(nome, "pronta", T.T["dur"], "quadros", "%.0f s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
