"""Como cada músico toca: animações em que as mãos encontram o instrumento, e o ponto do corpo onde ele fica preso.

Eixos da pessoa: x = esquerda dela, y = cima, z = frente. O instrumento modelado em (x, -y, z) do Blender chega aqui como (x, z, y).
"""
import math
import numpy as np
from esqueleto import rot, un, S, C, NOMES, I


def _m34(R, t):
    return np.c_[R, np.asarray(t, float)]


def _preso(esq, q, osso, R, t):
    """Transformação do instrumento no espaço de repouso, para acompanhar o osso em todos os quadros."""
    M = esq.matrizes(q)[I[osso]].astype(float)
    r = M[:, :3].T
    return [round(float(v), 5) for v in np.c_[r @ R, r @ (np.asarray(t, float) - M[:, 3])].reshape(-1)]


def _corda(esq, baixo):
    """Guitarra e baixo: o instrumento acompanha a bacia/coluna e as mãos seguem os pontos dele."""
    ang, gira = (27, -14) if not baixo else (33, -16)
    RI = rot((0, 1, 0), gira) @ rot((0, 0, 1), ang)
    centro = np.array([-.07 if not baixo else -.09, esq.quadril + (.13 if not baixo else .10), .225 if not baixo else .262])
    casas = (.40, .34, .29, .36) if not baixo else (.47, .40, .33, .43)

    def corpo(t):
        b = t * 4
        k = S(b / 4)
        n = .5 + .5 * C(b)  # cabeça marca a batida
        return dict(desloca=(.035 * k, -.035 + .012 * C(b), 0), bacia=(-6 + 4 * k, 0, 2 * k), coluna=(5 * k, 5 + 2 * n, -3 * k), cabeca=(16 - 8 * k, 10 + 9 * n, 3 * k),
                    pe_L=(.05, 0, .09, 16, 0), pe_R=(.06, 0, -.06, 22, 9 * n))

    def base_inst(q):
        """Posição do instrumento no quadro: preso ao tronco baixo (col1)."""
        G, P = esq.pose(q)
        i = I["col1"]
        return G[i], P[i]

    q0 = corpo(0)
    G0, P0 = base_inst(q0)
    RL, TL = G0.T @ RI, G0.T @ (centro - P0)

    def f(t):
        q = corpo(t)
        G, P = base_inst(q)
        R, T = G @ RL, P + G @ TL
        lev = lambda v: T + R @ np.array(v, float)
        b = t * 4
        # mão esquerda no braço
        c = casas[int(b) % 4]
        a = casas[int(b - .12) % 4]
        u = min(1.0, (b % 1) / .16)
        x = a + (c - a) * u * u * (3 - 2 * u) if b % 1 < .16 else c
        vib = .003 * S(b * 3)
        q["mundo_L"] = True
        q["mao_L"] = lev((x + vib - .012, -.092, -.040))
        q["palma_L"] = (R @ np.array([.16, .62, .77]), R @ np.array([-.05, .80, -.60]))
        q["dedos_L"] = (46, 62, 6)
        q["cotovelo_L"] = R @ np.array([.10, -1.0, -.12])
        # mão direita
        q["mundo_R"] = True
        if baixo:
            d = .010 * S(b * 2)
            q["mao_R"] = lev((-.095, .118 + d, .075))
            q["palma_R"] = (R @ np.array([.42, -.88, -.22]), R @ np.array([.10, .10, -1.0]))
            q["dedos_R"] = (22 + 26 * max(0, S(b * 2)), 26, 2)
        else:
            s = C(b * 2)  # palhetada em colcheias
            q["mao_R"] = lev((-.085, .100 + .042 * s, .078))
            q["palma_R"] = (R @ np.array([.55, -.80 + .20 * s, -.16]), R @ np.array([.12, .0, -1.0]))
            q["dedos_R"] = (62, 70, 22)
        q["cotovelo_R"] = np.array([-.75, -.25, -.55])
        return q
    M = _preso(esq, f(0), "col1", *(lambda G, P: (G @ RL, P + G @ TL))(*base_inst(f(0))))
    return [f], {"presos": [{"peca": "inst_baixo" if baixo else "inst_guitarra", "osso": I["col1"], "m": M}]}


def voz(esq):
    def boca(q):
        G, P = esq.pose(q)
        i = I["cabeca"]
        return P[i] + G[i] @ np.array([0, -.036, .144]), G[i]

    def f(t):
        b = t * 4
        k, n = S(b / 4), .5 + .5 * C(b)
        q = dict(desloca=(.045 * k, -.02 + .012 * C(b), 0), bacia=(7 * k, 0, -3 * k), coluna=(-6 * k, 2 - 5 * abs(k), 4 * k), cabeca=(4 * k, -6 + 5 * n, -5 * k), boca=7 + 9 * abs(S(b * .75 + .1)),
                 mao_L=(.42 + .10 * k, .22 + .28 * S(b / 4 + .1), .52), palma_L=((.25, .55, .80), (-.35, .75, -.35)), dedos_L=(14, 18, 4), cotovelo_L=(.6, -.7, -.3),
                 pe_L=(.03, 0, .10, 14, 0), pe_R=(.02, 0, -.05, 10, 12 * n))
        B, G = boca(q)
        eixo = un(G @ np.array([-.20, -.62, .75]))  # do bocal para o cabo
        pega = B + eixo * .12
        n_ = un(np.array([1.0, 0, 0]) - eixo * eixo[0])  # palma para a esquerda, dedos por cima do cabo
        f_ = np.cross(eixo, n_)
        f_ = f_ if f_[1] > 0 else -f_
        q["mundo_R"] = True
        q["mao_R"] = pega - f_ * .082 - n_ * .030
        q["palma_R"] = (f_, n_)
        q["dedos_R"] = (64, 88, 30)
        q["cotovelo_R"] = np.array([-.60, -.80, .0])
        q["_mic"] = (B, eixo)
        return q
    q = f(0)
    B, eixo = q["_mic"]
    up = -eixo
    x = un(np.cross(up, [0, 0, 1]))
    R = np.stack([x, up, np.cross(x, up)], 1)  # microfone modelado com o cabo para baixo (-y)
    return [f], {"presos": [{"peca": "inst_microfone", "osso": I["mao_R"], "m": _preso(esq, q, "mao_R", R, B)}]}


def bateria(esq):
    # alvos em (x, y, z) da pessoa sentada na origem do kit
    CHIMBAL, CAIXA, COND, ATAQUE, SURDO = (.38, .925, .54), (.16, .690, .54), (-.60, 1.09, .74), (.50, 1.35, .88), (-.52, .635, .46)
    assento = .515
    baixa = assento + .035 - esq.quadril
    dir_ = [(0, ATAQUE)] + [(k * .5, CHIMBAL) for k in range(1, 8)]
    esq_ = [(1, CAIXA), (3, CAIXA), (3.5, SURDO), (3.75, CAIXA)]

    def alvo(golpes, b, alto):
        """Entre dois golpes a ponta sobe e desce rápido em cima do próximo."""
        g = sorted(golpes)
        ant = max([x for x in g if x[0] <= b + 1e-6], key=lambda x: x[0], default=(g[-1][0] - 4, g[-1][1]))
        prox = min([x for x in g if x[0] > b + 1e-6], key=lambda x: x[0], default=(g[0][0] + 4, g[0][1]))
        d = prox[0] - ant[0]
        u = (b - ant[0]) / d
        e = u * u * (3 - 2 * u)
        p = np.array(ant[1]) * (1 - e) + np.array(prox[1]) * e
        h = alto * min(1.0, d) * (math.sin(math.pi * min(1, u ** .8)) ** 1.0) if u < 1 else 0
        return p + np.array([0, h, -.10 * h])

    def bastao(q, l, ponta, ref):
        ref = np.array(ref, float)
        f_ = un(ponta - ref)
        n_ = un(np.array([0, -1.0, 0]) + f_ * f_[1])
        q["mundo_" + l] = True
        q["mao_" + l] = ponta - f_ * .375 - n_ * .030
        q["palma_" + l] = (f_, n_)
        q["dedos_" + l] = (62, 74, 26)
        q["_" + l] = (ponta, f_, n_)

    def f(t):
        b = t * 4
        k, n = S(b / 4), .5 + .5 * C(b)
        q = dict(desloca=(0, baixa, .0), bacia=(0, -4, 0), coluna=(5 * k, 12 + 3 * n, 2 * k), cabeca=(-7 * k, 5 + 8 * n, 3 * k), boca=3 * n)
        bumbo = max(0.0, 1 - min(abs((b + .5) % 1 - .5), .22) / .22)
        q["pe_R"] = (.005, .06 - .025 * bumbo, .52, 4, 14 * (1 - bumbo))
        q["pe_L"] = (.20, .05, .33, 12, 8 * abs(S(b)))
        q["joelho_L"], q["joelho_R"] = (.45, .2, 1), (.35, .2, 1)
        bastao(q, "R", alvo(dir_, b, .15), (-.14, .98, .20))
        bastao(q, "L", alvo(esq_, b, .30), (.28, .90, .20))
        q["cotovelo_L"], q["cotovelo_R"] = np.array([.62, -.85, -.25]), np.array([-.62, -.85, -.25])
        return q
    presos = []
    q = f(0)
    for l in "RL":
        ponta, f_, n_ = q["_" + l]
        z = np.cross(f_, -n_)
        R = np.stack([f_, -n_, z], 1)
        presos.append({"peca": "inst_baqueta", "osso": I["mao_" + l], "m": _preso(esq, q, "mao_" + l, R, ponta - f_ * .40)})
    return [f], {"presos": presos}


def teclado(esq):
    ac = [(.02, -.20), (.10, -.28), (-.06, -.14), (.05, -.24)]

    def f(t):
        b = t * 4
        k, n = S(b / 4), .5 + .5 * C(b)
        i, j = int(b) % 4, int(b - .15) % 4
        u = min(1.0, (b % 1) / .2)
        u = u * u * (3 - 2 * u)
        pl, pr = [ac[j][m] + (ac[i][m] - ac[j][m]) * u for m in (0, 1)]
        q = dict(desloca=(.04 * k, -.03 + .012 * C(b), 0), bacia=(3 * k, 2, -2 * k), coluna=(-4 * k, 9, 3 * k), cabeca=(6 * k, 11 + 7 * n, 2 * k),
                 pe_L=(.03, 0, .02, 10, 0), pe_R=(.03, 0, .10, 10, 10 * n))
        for l, x, fase in (("L", .22 + pl * .8, 0), ("R", pr - .02, .25)):
            h = .022 * max(0, S(b * (1 if l == "L" else 2) + fase))
            q["mundo_" + l] = True
            q["mao_" + l] = np.array([x, 1.005 + h, .245])
            q["palma_" + l] = (np.array([0, -.10, 1.0]), np.array([0, -1.0, -.10]))
            q["dedos_" + l] = (24 + 200 * h, 34, 10)
        q["cotovelo_L"], q["cotovelo_R"] = np.array([.7, -.6, -.5]), np.array([-.7, -.6, -.5])
        return q
    return [f], {"presos": []}


def toca(nome, esq):
    return {"voz": voz, "guitarra": lambda e: _corda(e, False), "baixo": lambda e: _corda(e, True), "bateria": bateria, "teclado": teclado}[nome](esq)
