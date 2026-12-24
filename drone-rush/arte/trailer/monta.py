"""Gera os quadros finais de uma tomada a partir dos quadros-chave.
  python monta.py TOMADA                    vídeo-base horizontal e vertical + profundidade
  python monta.py TOMADA quadro N SAIDA.png  um quadro só
"""
import glob, json, math, os, subprocess, sys, time
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import tomadas, tomada, revela as R, extras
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
    T = dict(tomadas.T[nome]); T["drone"], T["pai"], T["d"], T["povo"], T["fio"] = Falso(1), Falso(2), Falso(1), Falso(), Falso()
    T["ds"] = [Falso(i + 1) for i in range(8)]; T["moedas"] = [(Falso(10 + i), .62 + i * .40) for i in range(9)]; T["publico"] = [(Falso(g), Matrix.Identity(4)) for g in range(100, 160)]
    T["rodas"], T["bielas"] = [(Falso(i), Matrix.Identity(4)) for i in (3, 4, 5)], [(Falso(6), Matrix.Identity(4))]
    T["luz"] = [[Falso()] * 3 for _ in range(5)]; T["spots"] = [Falso() for _ in range(12)]; T["clarao"] = [Falso() for _ in range(3)]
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
        s.nome, s.P, s.T = nome, POS[nome], falsos(nome); s.est = estado(nome, s.T); s.passo = s.T.get("passo", 6); s.ks = {}

    def chave(s, i):
        if i not in s.ks:
            for j in [j for j in s.ks if abs(j - i) > 2]:
                del s.ks[j]
            k = R.Chave(f"{tomada.SAI}/{s.nome}/{i:03d}.npz", s.P); k.objs = s.est(k.t)[2]; s.ks[i] = k
        return s.ks[i]

    def quadro(s, n, sub=6):
        t = n / F; i = min(n // s.passo, int(math.ceil(s.T["dur"] / s.passo)) - 1); a, b = s.chave(i), s.chave(i + 1)
        for c in s.T.get("corte", []):  # corte seco dentro da tomada: não mistura os dois lados
            if a.t < c / F <= b.t + 1e-6 and not (n >= c and a.t >= c / F):
                if n < c:
                    b = None if a.t < c / F else b
                else:
                    a, b = s.chave(i + 1), None
        cor, z, f = R.quadro(a, b, t, s.est, sub=sub, obt=s.P.get("obturador", .5))
        cam, lente, _ = s.est(t); extras.poe(s.nome, t, cor, z, cam, lente / 36 * R.LADO, s.P)
        return R.acaba(cor, z, s.P, n), z, f


def main():
    nome = sys.argv[1]; T = Tomada(nome)
    if len(sys.argv) > 2 and sys.argv[2] == "quadro":
        from PIL import Image
        t0 = time.time(); o, z, f = T.quadro(int(sys.argv[3])); Image.fromarray((o >> 8).astype("u1")).save(sys.argv[4]); print("%.1f s, buracos %d" % (time.time() - t0, f)); return
    sai = f"{R.DADOS}/base"; os.makedirs(sai, exist_ok=True); L = R.LADO; h = L * 1080 // 1920
    def cano(w, a, f):
        return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{w}x{a}", "-r", str(F), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "9", "-pix_fmt", "yuv444p10le", f + ".tmp.mkv"], stdin=subprocess.PIPE)
    fh, fv = f"{sai}/{nome}_h", f"{sai}/{nome}_v"; ph, pv = cano(L, h, fh), cano(h, L, fv); zs = []; t0 = time.time()
    for n in range(T.T["dur"]):
        o, z, f = T.quadro(n); a, b = R.recorta(o); ph.stdin.write(np.ascontiguousarray(a).tobytes()); pv.stdin.write(np.ascontiguousarray(b).tobytes()); zs.append((np.clip(1 / z[1::4, 1::4], 0, 1) * 65535).astype("u2"))
        if n % 24 == 0:
            print(f"{nome} {n} {(time.time() - t0) / (n + 1):.2f} s/quadro", flush=True)
    for p, f in ((ph, fh), (pv, fv)):
        p.stdin.close(); assert p.wait() == 0; os.replace(f + ".tmp.mkv", f + ".mkv")
    np.savez_compressed(f"{sai}/{nome}_z.npz", z=np.stack(zs)); print(nome, "pronta", T.T["dur"], "quadros", "%.0f s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
