"""Acrescenta um nível de malha às pessoas já gravadas, sem precisar do MakeHuman: no público, um bem leve para quem está a mais de ~25 m; nos músicos, um intermediário.

Uso: python arte/pessoas_longe.py jogo/modelos [nome ...]
"""
import json, struct, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pessoas as P
import esqueleto as E

ALVO = 118


def le(arq):
    b = open(arq, "rb").read()
    n = struct.unpack("<I", b[:4])[0]
    cab, base = json.loads(b[4:4 + n]), 4 + n
    t = dict(pos=("<f4", 3), nor=("<f4", 3), tan=("<f4", 4), uv=("<f4", 2), osso=("u1", 4), peso=("u1", 4), ind=("<i4", 0))
    pega = lambda r, d, k: np.frombuffer(b, d, r[1] // np.dtype(d).itemsize, base + r[0]).reshape((-1, k) if k else -1)
    niveis = [[dict(cam=s["cam"], **{k: pega(s[k], *t[k]) for k in t}) for s in l] for l in cab["niveis"]]
    q = pega(cab["matrizes"], "<f2", 0)
    return cab, niveis, q


def leve(s, alvo):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _, ix, inv = np.unique(np.round(s["pos"], 4), axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    W = np.zeros((len(ix), len(E.NOMES)))
    for k in range(4):
        W[np.arange(len(ix)), s["osso"][ix, k]] += s["peso"][ix, k] / 255
    f = s["ind"].reshape(-1, 3)[:, ::-1]
    uv = np.c_[s["uv"][:, 0], 1 - s["uv"][:, 1]]
    ok = np.array([len(set(inv[t])) == 3 for t in f])
    f = f[ok]
    ob = P.bm("l", s["pos"][ix].astype(float), inv[f], uv[f].astype(float), W, np.zeros(len(f)), 0)
    P.reduz(ob, alvo)
    d = P.extrai(ob, ["velha"])
    return P.compacta(d, d["uv"][0], "corpo")


if __name__ == "__main__":
    pasta = sys.argv[1]
    for nome in sys.argv[2:] or list(P.G) + list(P.M):
        arq = f"{pasta}/pessoa_{nome}.bin"
        cab, niveis, q = le(arq)
        if nome in P.M:  # músicos: um degrau entre a malha completa (até 8 m) e a simples
            niveis = niveis[:3] + [[dict(leve(s, 4600 if s["cam"] == "corpo" else 1500), cam=s["cam"]) for s in niveis[0]]]
        else:
            niveis = niveis[:4] + [[leve(niveis[2][0], ALVO)]]
        info = {k: v for k, v in cab.items() if k not in ("niveis", "matrizes")}
        P.grava_bin(arq, niveis, q, info)
        print(nome, [sum(len(s["ind"]) // 3 for s in l) for l in niveis], flush=True)
