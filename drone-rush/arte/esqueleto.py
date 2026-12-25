"""Esqueleto de 32 ossos, cinemática e as animações das pessoas (matrizes por quadro, gravadas em textura)."""
import math
import numpy as np

# nome, pai, ossos do MakeHuman que ele absorve (os que não aparecem aqui seguem o pai)
_B = [("bacia", None, ["root"]), ("col1", "bacia", ["spine05", "spine04"]), ("col2", "col1", ["spine03", "spine02"]), ("peito", "col2", ["spine01"]),
      ("pescoco", "peito", ["neck01", "neck02", "neck03"]), ("cabeca", "pescoco", ["head"]), ("queixo", "cabeca", ["jaw"])]
for _s in "LR":
    _B += [("clav_" + _s, "peito", [f"clavicle.{_s}"]), ("braco_" + _s, "clav_" + _s, [f"shoulder01.{_s}", f"upperarm01.{_s}", f"upperarm02.{_s}"]),
           ("ante_" + _s, "braco_" + _s, [f"lowerarm01.{_s}"]), ("torce_" + _s, "ante_" + _s, [f"lowerarm02.{_s}"]), ("mao_" + _s, "ante_" + _s, [f"wrist.{_s}"]),
           ("dedosA_" + _s, "mao_" + _s, [f"finger{k}-1.{_s}" for k in (2, 3, 4, 5)]), ("dedosB_" + _s, "dedosA_" + _s, [f"finger{k}-2.{_s}" for k in (2, 3, 4, 5)]),
           ("polegar_" + _s, "mao_" + _s, [f"finger1-2.{_s}"]),
           ("coxa_" + _s, "bacia", [f"upperleg01.{_s}", f"upperleg02.{_s}"]), ("canela_" + _s, "coxa_" + _s, [f"lowerleg01.{_s}"]), ("pe_" + _s, "canela_" + _s, [f"foot.{_s}"])]
NOMES = [b[0] for b in _B]
I = {n: i for i, n in enumerate(NOMES)}
PAI = [None if b[1] is None else I[b[1]] for b in _B]
ABSORVE = [b[2] for b in _B]
NB = 32  # largura da textura em ossos
FPB, BATIDAS = 12, 4
NF = FPB * BATIDAS


def rot(eixo, g):
    x, y, z = np.asarray(eixo, float) / np.linalg.norm(eixo)
    a = math.radians(g)
    c, s = math.cos(a), math.sin(a)
    k = 1 - c
    return np.array([[c + x * x * k, x * y * k - z * s, x * z * k + y * s], [y * x * k + z * s, c + y * y * k, y * z * k - x * s], [z * x * k - y * s, z * y * k + x * s, c + z * z * k]])


def euler(e):  # (giro, inclina para a frente, tomba para a esquerda da pessoa) em graus
    return rot((0, 1, 0), e[0]) @ rot((1, 0, 0), e[1]) @ rot((0, 0, 1), e[2])


def un(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def base(a, b):  # base ortonormal: a no eixo 0; b define o plano
    a = un(a)
    c = un(np.cross(a, b))
    return np.stack([a, np.cross(c, a), c], 1)


class Esqueleto:
    def __init__(s, juntas, frente_pe):
        """juntas: nome do osso -> posição da cabeça do osso (m, y para cima, frente +z, esquerda da pessoa +x)."""
        s.p = np.array([juntas[n] for n in NOMES])
        s.frente_pe = frente_pe
        s.A = np.linalg.norm(s.j("ante_L") - s.j("braco_L")) + np.linalg.norm(s.j("mao_L") - s.j("ante_L"))
        s.quadril = s.j("coxa_L")[1]
        s.tornozelo = s.j("pe_L")[1]
        s.palma = {}
        for l in "LR":
            f = un(s.j("dedosA_" + l) - s.j("mao_" + l))
            pol = un(s.j("polegar_" + l) - s.j("mao_" + l))
            n = np.cross(f, pol) if l == "L" else np.cross(pol, f)  # normal da palma
            s.palma[l] = base(f, un(n))

    def j(s, n):
        return s.p[I[n]]

    def ik(s, G, P, lado, membro, alvo, polo):
        """Dois ossos: devolve as rotações globais de cima e de baixo. A dobra vai na direção do polo (joelho) ou contra ele (cotovelo)."""
        a, b, c = {"braco": ("braco_", "ante_", "mao_"), "perna": ("coxa_", "canela_", "pe_")}[membro]
        a, b, c = I[a + lado], I[b + lado], I[c + lado]
        L1, L2 = np.linalg.norm(s.p[b] - s.p[a]), np.linalg.norm(s.p[c] - s.p[b])
        v = alvo - P[a]
        d = np.clip(np.linalg.norm(v), abs(L1 - L2) + .01, (L1 + L2) * .9985)
        e = un(v)
        x = (L1 * L1 - L2 * L2 + d * d) / (2 * d)
        h = math.sqrt(max(L1 * L1 - x * x, 0))
        q = np.asarray(polo, float)
        q = un(q - e * (q @ e))
        E = P[a] + e * x + q * h
        F = P[a] + e * d
        u1, l1 = un(E - P[a]), un(F - E)
        u0, l0 = un(s.p[b] - s.p[a]), un(s.p[c] - s.p[b])
        z = np.array([0, 0, 1.0])
        frente = -q if membro == "braco" else q  # lado de dentro do cotovelo / rótula
        eixo = un(np.cross(u1, frente))
        G[a] = np.stack([u1, np.cross(eixo, u1), eixo], 1) @ base(u0, z).T
        G[b] = np.stack([l1, np.cross(eixo, l1), eixo], 1) @ base(l0, z).T
        P[b], P[c] = E, F

    def pose(s, q):
        G, P = [np.eye(3)] * len(NOMES), s.p.copy()
        G[0] = euler(q.get("bacia", (0, 0, 0)))
        P[0] = s.p[0] + np.array(q.get("desloca", (0, 0, 0)), float)
        col, cab = np.array(q.get("coluna", (0, 0, 0)), float), np.array(q.get("cabeca", (0, 0, 0)), float)

        def fk(n, r):
            i = I[n]
            p = PAI[i]
            G[i] = G[p] @ r
            P[i] = P[p] + G[p] @ (s.p[i] - s.p[p])
        for n in ("col1", "col2", "peito"):
            fk(n, euler(col / 3))
        fk("pescoco", euler(cab * .4))
        fk("cabeca", euler(cab * .6))
        fk("queixo", rot((1, 0, 0), q.get("boca", 0)))
        GP = G[I["peito"]]
        for l, sx in (("L", 1), ("R", -1)):
            m = q.get("mao_" + l, (.10, -.96, .05))
            alvo_rel = np.array([m[0] * sx, m[1], m[2]]) * s.A
            ombro_ergue = q.get("ombro_" + l, np.clip((m[1] - .1) * 30, 0, 26))
            fk("clav_" + l, rot((0, 0, 1), ombro_ergue * sx) @ rot((0, 1, 0), -sx * np.clip(m[2] - .5, 0, .5) * 30))
            fk("braco_" + l, np.eye(3))
            fk("ante_" + l, np.eye(3))
            fk("mao_" + l, np.eye(3))
            R = np.eye(3) if q.get("mundo_" + l) else GP
            alvo = (np.array(m, float) if q.get("mundo_" + l) else P[I["braco_" + l]] + R @ alvo_rel)
            c = np.array(q.get("cotovelo_" + l, (.45, -.55, -.7)), float)
            s.ik(G, P, l, "braco", alvo, c if q.get("mundo_" + l) else R @ (c * (sx, 1, 1)))
            iM, iA = I["mao_" + l], I["ante_" + l]
            if "palma_" + l in q:
                f, n = [np.array(v, float) for v in q["palma_" + l]]
                if not q.get("mundo_" + l):
                    f, n = f * (sx, 1, 1), n * (sx, 1, 1)
                f, n = R @ f, R @ n
                G[iM] = base(f, n) @ s.palma[l].T
            else:
                G[iM] = G[iA]
            # metade da torção da mão fica no antebraço
            ax = un(P[iM] - P[iA])
            rel = G[iM] @ G[iA].T
            v = np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]])
            ang = math.degrees(2 * math.atan2(float(v @ ax), 1 + np.trace(rel)))
            ang = (ang + 180) % 360 - 180
            fk("torce_" + l, np.eye(3))
            G[I["torce_" + l]] = rot(ax, ang * .5) @ G[iA]
            dA, dB, pol = q.get("dedos_" + l, (18, 24, 10))
            pb = s.palma[l]
            eixo = np.cross(pb[:, 0], pb[:, 1])
            eA, eB = [s.linhas[k + l] * np.sign(s.linhas[k + l] @ eixo) for k in "AB"]
            fk("dedosA_" + l, rot(eA, dA))
            fk("dedosB_" + l, rot(eB, dB))
            fk("polegar_" + l, rot(eixo, pol))
            pe = q.get("pe_" + l, (0, 0, 0, 8, 0))  # dx, dy, dz, giro para fora, ponta para baixo
            fk("coxa_" + l, np.eye(3))
            alvo = s.j("pe_" + l) + np.array([pe[0] * sx, pe[1], pe[2]])
            alvo[0] = (abs(s.j("coxa_" + l)[0]) * 1.12 + pe[0]) * sx
            gy = rot((0, 1, 0), pe[3] * sx)
            RP = gy @ rot((1, 0, 0), pe[4])
            if pe[4] > 0:  # calcanhar sobe girando sobre a ponta do pé
                ponta = np.array([0, -s.tornozelo, s.frente_pe])
                alvo = alvo + gy @ (ponta - rot((1, 0, 0), pe[4]) @ ponta)
            jo = np.array(q.get("joelho_" + l, (.12, 0, 1)), float) * (sx, 1, 1)
            s.ik(G, P, l, "perna", alvo, gy @ jo)
            G[I["pe_" + l]] = RP
        return G, P

    def matrizes(s, q):
        G, P = s.pose(q)
        M = np.zeros((NB, 3, 4), np.float32)
        M[:, :3, :3] = np.eye(3)
        for i in range(len(NOMES)):
            M[i, :, :3] = G[i]
            M[i, :, 3] = P[i] - G[i] @ s.p[i]
        return M


# ------------------------------------------------------------------ animações do público (t = 0..1 em quatro batidas)
S, C = lambda x: math.sin(2 * math.pi * x), lambda x: math.cos(2 * math.pi * x)


def salto(t):
    b = t * 4
    p = b % 1
    ar = max(0.0, math.sin(math.pi * (p - .22) / .56)) if .22 < p < .78 else 0.0
    agacha = .075 * max(0.0, math.cos(math.pi * min(p, 1 - p) / .44)) if min(p, 1 - p) < .22 else 0
    y = .15 * ar - agacha
    k = S(b / 2)
    return dict(desloca=(.02 * k, y, .01), coluna=(4 * k, 3 + 8 * agacha / .075, 2 * k), cabeca=(-3 * k, -10 + 6 * ar, 0), boca=9 + 6 * ar,
                mao_L=(.16 + .10 * S(b / 2 + .1), .90 - .10 * agacha / .075, .16 + .05 * S(b)), mao_R=(.14 - .10 * S(b / 2 + .1), .92 - .10 * agacha / .075, .14 + .05 * S(b + .2)),
                palma_L=((.05, 1, .1), (-.15, 0, 1)), palma_R=((.05, 1, .1), (-.15, 0, 1)), dedos_L=(8, 12, 0), dedos_R=(12, 16, 0),
                pe_L=(.03, .13 * ar, -.03 * ar, 10, 34 * ar), pe_R=(.03, .13 * ar, .01 * ar, 10, 28 * ar))


def palmas(t):
    b = t * 4
    ab = .5 - .5 * C(b)  # 0 na batida (mãos juntas)
    x = -.29 + .30 * ab
    k = S(b / 4)
    y = -.018 * (1 - ab)
    return dict(desloca=(.03 * k, y, 0), bacia=(3 * k, 0, 2 * k), coluna=(-3 * k, 2, -3 * k), cabeca=(4 * k, -9, 0), boca=5,
                mao_L=(x, .70 + .06 * ab, .40), mao_R=(x, .70 + .06 * ab, .40), palma_L=((-.25, .95, .1), (-1, -.15, 0)), palma_R=((-.25, .95, .1), (-1, -.15, 0)),
                cotovelo_L=(.95, -.2, .1), cotovelo_R=(.95, -.2, .1), dedos_L=(6, 8, 5), dedos_R=(6, 8, 5),
                pe_L=(.02, 0, 0, 8, 12 * max(0, k)), pe_R=(.02, 0, 0, 8, 12 * max(0, -k)))


def punho(t):
    b = t * 4
    soco = max(0.0, C(b)) ** 1.5
    k = S(b / 2 + .1)
    return dict(desloca=(.025 * k, -.035 * (1 - soco), 0), bacia=(5 * k, 0, -2 * k), coluna=(-8 * k, 4, 4), cabeca=(4, -12, -3), boca=8,
                mao_R=(.10 + .04 * k, .62 + .32 * soco, .26 - .10 * soco), palma_R=((.0, 1, .15), (-.4, 0, 1)), dedos_R=(82, 88, 30),
                mao_L=(.16, -.55 + .05 * S(b), .42), cotovelo_L=(.6, -.4, -.7), dedos_L=(40, 45, 15), palma_L=((-.3, .35, .9), (-.7, -.6, 0)),
                pe_L=(.03, 0, .04, 10, 0), pe_R=(.04, 0, -.06, 12, 14 * soco))


def celular(t):
    k, m = S(t), S(t * 2 + .2)
    return dict(desloca=(.018 * k, -.012, 0), bacia=(2 * k, 0, 1.5 * k), coluna=(3 * k, 2, -2 * k), cabeca=(-3 - 3 * k, -7, 0),
                mao_R=(-.20 + .02 * k, .24 + .012 * m, .72), palma_R=((-.12, .98, .10), (.1, .08, -1)), cotovelo_R=(.5, -.85, .0), dedos_R=(38, 55, 20),
                mao_L=(-.24 + .02 * k, .02 + .02 * m, .64) if False else (.10, -.62 + .02 * m, .36), dedos_L=(35, 40, 10), cotovelo_L=(.6, -.3, -.8),
                pe_L=(.02, 0, .03, 9, 0), pe_R=(.02, 0, -.02, 9, 0))


def danca(t):
    b = t * 4
    k = S(b / 2)
    d = abs(C(b / 2))
    return dict(desloca=(.062 * k, -.045 + .03 * d, 0), bacia=(9 * k, 2, -6 * k), coluna=(-16 * k, 5, 9 * k), cabeca=(9 * k, 3 - 7 * d, -5 * k),
                mao_L=(.12 + .10 * k, -.22 + .20 * S(b / 2 + .15), .46), mao_R=(.12 - .10 * k, -.22 - .20 * S(b / 2 + .15), .46), dedos_L=(45, 50, 20), dedos_R=(45, 50, 20),
                palma_L=((-.35, .75, .55), (-.75, -.5, .2)), palma_R=((-.35, .75, .55), (-.75, -.5, .2)), cotovelo_L=(.75, -.6, -.4), cotovelo_R=(.75, -.6, -.4),
                pe_L=(.05, 0, .02, 12, 26 * max(0, -k)), pe_R=(.05, 0, -.02, 12, 26 * max(0, k)))


def balanco(t):  # braços no alto, indo de um lado para o outro
    b = t * 4
    k = S(b / 4)
    return dict(desloca=(.05 * k, -.01 - .015 * abs(k), 0), bacia=(0, 0, -3 * k), coluna=(3 * k, 0, -7 * k), cabeca=(0, -10, 5 * k), boca=6,
                mao_L=(.10 + .30 * k, .90, .16), mao_R=(.10 - .30 * k, .90, .16), palma_L=((.25 * k, 1, 0), (0, 0, 1)), palma_R=((-.25 * k, 1, 0), (0, 0, 1)), dedos_L=(10, 12, 5), dedos_R=(10, 12, 5),
                pe_L=(.03, 0, 0, 10, 8 * max(0, -k)), pe_R=(.03, 0, 0, 10, 8 * max(0, k)))


def parado(t):
    k, r = S(t), S(t * 2)
    return dict(desloca=(.022 + .006 * k, -.012, 0), bacia=(3, 0, 3), coluna=(-3 + 2 * k, 1.5 + .6 * r, -3.5), cabeca=(9 * S(t + .15), 2 * r, 1),
                mao_L=(.13, -.955, .07 + .01 * k), mao_R=(.10, -.94, .10 - .01 * k), dedos_L=(24, 30, 12), dedos_R=(28, 34, 12), palma_L=((0, -1, .12), (-1, 0, -.25)), palma_R=((0, -1, .12), (-1, 0, -.25)),
                pe_L=(.0, 0, 0, 7, 0), pe_R=(.03, 0, .06, 18, 0))


def conversa(t):
    k, r = S(t), S(t * 3 + .1)
    return dict(desloca=(-.02, -.012, 0), bacia=(-3, 0, -3), coluna=(4 * k, 3, 3), cabeca=(8 * S(t + .3), 3 * S(t * 2), -2), boca=3 + 3 * r,
                mao_L=(.0 + .05 * r, -.40 + .07 * k, .50), palma_L=((-.35, .35, .85), (-.4, .85, .1)), dedos_L=(20, 25, 8), cotovelo_L=(.4, -.75, -.5),
                mao_R=(.02, -.50 + .06 * S(t * 2 + .4), .46), palma_R=((-.45, .25, .85), (-.55, .75, .1)), dedos_R=(28, 30, 10), cotovelo_R=(.4, -.75, -.5), pe_L=(.02, 0, .05, 16, 0), pe_R=(0, 0, 0, 7, 0))


def andar(t):  # dois passos por volta (cada volta avança PASSO metros)
    q = dict(bacia=(-6 * S(t), 2, 2.5 * C(t)), coluna=(11 * S(t), 3, -2 * C(t)), cabeca=(-4 * S(t), 0, 0))
    q["desloca"] = (.018 * C(t), -.028 - .016 * C(t * 2 + .1), 0)
    for l, f in (("L", 0.0), ("R", .5)):
        u = (t + f) % 1
        if u < .60:  # apoio: o pé vai da frente para trás na velocidade do chão
            v = u / .60
            z, y = PASSO * .60 * (.5 - v), 0.0
            pt = -16 * max(0, 1 - v / .18) + 34 * max(0, (v - .62) / .38) ** 1.3
        else:
            v = (u - .60) / .40
            e = v * v * (3 - 2 * v)
            z, y = PASSO * .60 * (-.5 + e), .085 * math.sin(math.pi * min(1, v * 1.15)) if v < .87 else .085 * math.sin(math.pi * min(1, v * 1.15))
            pt = 34 * (1 - v) ** 1.6 - 16 * v * v
        q["pe_" + l] = (-.035, y, z, 5, pt)
        g = S(u + .25)
        q["mao_" + ("R" if l == "L" else "L")] = (.10, -.93 + .05 * abs(g), .08 + .34 * g)
        q["dedos_" + l] = (28, 34, 12)
        q["palma_" + l] = ((0, -1, .15), (-1, 0, -.15))
    return q


PASSO = 1.42


def sentado(t):
    k = S(t)
    return dict(desloca=(0, -.46, -.30), bacia=(0, -8, 0), coluna=(3 * k, 14, 0), cabeca=(10 * S(t + .2), 4 + 3 * k, 0), mao_L=(-.02, -.62, .50), mao_R=(-.02, -.60, .50), dedos_L=(20, 26, 8), dedos_R=(20, 26, 8),
                palma_L=((-.25, -.2, .95), (0, -1, 0)), palma_R=((-.25, -.2, .95), (0, -1, 0)), cotovelo_L=(.6, -.3, -.7), cotovelo_R=(.6, -.3, -.7), pe_L=(.03, 0, .12, 8, 0), pe_R=(.02, 0, .06, 6, 0))


def sobe_desce(t, a=.10, b=.30, c=.72, d=.94):
    """0 embaixo, 1 no alto: sobe entre a e b, desce entre c e d. Começa e termina embaixo, para emendar com as outras animações."""
    f = lambda x: x * x * (3 - 2 * x)
    return f(min(1, max(0, (t - a) / (b - a)))) * (1 - f(min(1, max(0, (t - c) / (d - c)))))


def ergue(t):  # os braços estão embaixo, sobem, acenam no alto e descem
    b = t * 4
    u = sobe_desce(t)
    k, w = S(b / 4), S(b / 2)
    ab = .30 * math.sin(math.pi * min(1, u))  # no meio do caminho os braços abrem para os lados, sem atravessar o corpo
    mao = lambda s: (.13 + ab + .14 * u * s * w, -.90 + 1.80 * u, .16 + .30 * math.sin(math.pi * u))
    return dict(desloca=(.02 * k, -.012 - .018 * abs(w) * u, 0), bacia=(3 * k, 0, -2 * k), coluna=(-2 * k, 2 - 3 * u, -3 * k * u), cabeca=(5 * k, -2 - 9 * u, 0), boca=2 + 9 * u,
                mao_L=mao(1), mao_R=mao(-1), dedos_L=(24 - 14 * u, 30 - 18 * u, 8), dedos_R=(28 - 16 * u, 34 - 20 * u, 8),
                pe_L=(.02, 0, 0, 9, 10 * u * max(0, w)), pe_R=(.03, 0, .03, 12, 10 * u * max(0, -w)))


def lanterna(t):  # telefone no alto com a luz acesa, balançando devagar
    k = S(t)
    return dict(desloca=(.03 * k, -.010, 0), bacia=(0, 0, -2 * k), coluna=(2 * k, 1, -4 * k), cabeca=(-2, -10, 3 * k), boca=3,
                mao_R=(.12 - .20 * k, .90, .20), palma_R=((-.14 * k, 1, .08), (.05, .06, -1)), dedos_R=(38, 55, 20), cotovelo_R=(.8, -.3, .3),
                mao_L=(.13, -.93, .10 + .02 * k), dedos_L=(26, 32, 10), pe_L=(.02, 0, 0, 9, 7 * max(0, -k)), pe_R=(.02, 0, 0, 9, 7 * max(0, k)))


def grita(t):  # mãos em concha na boca
    b = t * 4
    f = max(0.0, S(b / 4)) ** .5 if t < .5 else max(0.0, S(b / 4 - .5)) ** .5
    return dict(desloca=(0, -.012 - .02 * f, .01 * f), bacia=(2 * S(t), 0, 0), coluna=(3 * S(t), 2 + 7 * f, 0), cabeca=(2 * S(t), -8 - 4 * f, 0), boca=4 + 16 * f,
                mao_L=(-.13, .30, .36), mao_R=(-.13, .30, .36), palma_L=((-.10, .72, -.30), (-.8, .1, -.55)), palma_R=((-.10, .72, -.30), (-.8, .1, -.55)),
                cotovelo_L=(.9, -.6, .2), cotovelo_R=(.9, -.6, .2), dedos_L=(22, 26, 10), dedos_R=(22, 26, 10), pe_L=(.03, 0, .02, 10, 0), pe_R=(.03, 0, -.03, 12, 0))


def acena(t):  # um braço no alto acenando para alguém, o outro embaixo
    w, k = S(t * 4), S(t)
    return dict(desloca=(.015 * k, -.012, 0), bacia=(3 * k, 0, 1.5), coluna=(5, 1, -3), cabeca=(10 + 5 * k, -5, -2), boca=6,
                mao_R=(.24 + .13 * w, .82, .20), palma_R=((.25 * w, 1, .05), (0, .1, 1)), dedos_R=(6, 8, 2), cotovelo_R=(.8, -.5, .2),
                mao_L=(.12, -.90, .16), dedos_L=(26, 32, 10), pe_L=(.02, 0, .03, 9, 0), pe_R=(.02, 0, -.02, 9, 8 * max(0, k)))


def cochicho(t):  # inclina para o lado de quem está perto, com a mão junto da boca, e ri
    k, r = S(t), S(t * 4)
    return dict(desloca=(-.04, -.015, .05 + .01 * k), bacia=(-3, 0, -2), coluna=(-6 + 2 * k, 9 + 2 * k, 5), cabeca=(-12 + 3 * k, 4 + 2 * r, 6), boca=5 + 4 * r,
                mao_L=(-.20, .22, .38), palma_L=((-.15, .85, -.25), (-.7, .1, -.6)), dedos_L=(16, 20, 6), cotovelo_L=(.8, -.8, .1),
                mao_R=(.06, -.62 + .03 * k, .34), dedos_R=(34, 38, 12), cotovelo_R=(.6, -.4, -.7), pe_L=(.02, 0, .04, 12, 0), pe_R=(.02, 0, -.02, 8, 0))


PUBLICO = [salto, palmas, punho, celular, danca, balanco, parado, conversa, andar, sentado, ergue, lanterna, grita, acena, cochicho]


def animacoes(esq, lista):
    """Devolve (quadros x 96 x 4) float16: três linhas da matriz por osso."""
    q = []
    for f in lista:
        for k in range(NF):
            q.append(esq.matrizes(f(k / NF)).reshape(NB * 3, 4))
    return np.array(q, np.float16)
