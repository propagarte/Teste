"""Regrava só as animações do público (arte/esqueleto.py) nas pessoas já prontas, sem refazer malhas nem texturas.

Uso: MAKEHUMAN=/caminho/makehuman/data python arte/pessoas_gestos.py jogo/modelos [nome ...]
"""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pessoas as P
import esqueleto as E
from pessoas_longe import le


def uma(a):
    pasta, nome = a
    arq = f"{pasta}/pessoa_{nome}.bin"
    cab, niveis, q = le(arq)
    q = q.reshape(cab["animacoes"], E.NF, E.NB * 3, 4).astype(float)
    c = P.G[nome]
    corpo = P.Corpo(c)
    # o ponto do chão depende da sola do sapato: sai da comparação com o que já estava gravado.
    # mover o corpo em o soma (I - G) o à posição de cada osso
    quais = [E.PUBLICO.index(f) for f in (E.parado, E.danca, E.andar, E.punho)]
    n = len(E.NOMES)

    def tudo(esq):
        return np.array([[esq.matrizes(E.PUBLICO[k](f / E.NF)).reshape(E.NB, 3, 4)[:n] for f in range(0, E.NF, 6)] for k in quais])
    velho = np.array([[q[k, f].reshape(E.NB, 3, 4)[:n] for f in range(0, E.NF, 6)] for k in quais])
    o = np.zeros(3)
    for _ in range(4):
        novo = tudo(P.esqueleto(corpo, lambda v: v * .1 + o))
        A = (np.eye(3) - novo[..., :3]).reshape(-1, 3)
        o = o + np.r_[0, np.linalg.lstsq(A[:, 1:], (velho[..., 3] - novo[..., 3]).reshape(-1), rcond=None)[0]]
    esq = P.esqueleto(corpo, lambda v: v * .1 + o)
    h, erro = o.round(3), np.abs(tudo(esq) - velho).max()
    m = E.animacoes(esq, E.PUBLICO)
    info = {x: v for x, v in cab.items() if x not in ("niveis", "matrizes")}
    info["animacoes"] = len(E.PUBLICO)
    P.grava_bin(arq, niveis, m, info)
    return nome, "chão", h.tolist(), "maior diferença para o que estava gravado", round(float(erro), 4)


if __name__ == "__main__":
    import multiprocessing as mp
    pasta = sys.argv[1]
    with mp.get_context("spawn").Pool(4) as pool:
        for r in pool.imap_unordered(uma, [(pasta, n) for n in sys.argv[2:] or list(P.G)]):
            print(*r, flush=True)
