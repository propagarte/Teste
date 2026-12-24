"""Peças do Vale dos Trilhos: viaduto, túneis, estação, oficina, caixa-d'água, passarela, pontilhão, maria-fumaça e vagões.
Convenções de comum.py. Veículos andam para +Y do Blender (−Z do Godot) e ficam com o zero no topo do trilho.
Uso: python vale.py [nome ...] [--previa pasta] [--sem-luz]"""
import sys
from comum import *
from casas import arco, moldura, folha, caixilho, grade, lanterna, pendente, mesa, cadeira, armario, ret
from vale_placas import uv as recorte, PLACAS

ALBEDO.update({"brita": .35, "telha_barro": .2, "tabua_velha": .25, "zinco_velho": .35, "placas": .5, "loco_preto": .05, "vermelho_trem": .15, "vagao": .3, "vagao_creme": .7, "janela_vagao": .1,
               "carvao": .04, "tora": .3, "ferro_verde": .15, "concreto": .5, "ferrugem": .15})
BITOLA = .5   # metade da distância entre trilhos
PISO = .95    # altura da plataforma sobre o chão


def vao(m, c, n, w, h):
    m.vaos.append({"c": godot(m.P(c)), "n": godot(m.tf[-1].to_3x3() @ Vector(n)), "w": w, "h": h})


def volume(m, x0, y0, z0, x1, y1, z1):
    m.volumes.append({"min": godot((x0, y1, z0)), "max": godot((x1, y0, z1))})


def placa(m, nome, x, y, z, larg=None, moldura_=True):
    """Placa pintada voltada para -Y, centrada em x, z."""
    w, h = PLACAS[nome][1]
    if larg:
        w, h = larg, h * larg / w
    q = [(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)]
    c = m.carta(w, h)
    m.face(q, "placas", recorte(nome), [(0, 0), (w, 0), (w, h), (0, h)], c)
    if moldura_:
        m.caixa(x - w / 2 - .03, y + .004, z - h / 2 - .03, x + w / 2 + .03, y + .06, z + h / 2 + .03, "ferro", mini=True)


def agua_lisa(m, a, b, desce, comp, mat="telha_barro", esp=.10, forro="tabua_velha", beira="branco"):
    """Água de telhado lisa, com forro e testeira; a textura faz as telhas."""
    a, b, d = Vector(a), Vector(b), Vector(desce).normalized()
    eu = (b - a).normalized()
    n = eu.cross(d)
    if n.z < 0:
        a, b = b, a
        eu = -eu
        n = -n
    L = (b - a).length
    # a face superior vê-se de cima: anti-horário em torno de n
    q = [a + d * comp, b + d * comp, b, a]
    if (q[1] - q[0]).cross(q[2] - q[0]).dot(n) < 0:
        q = q[::-1]
        uv = [(0, comp), (L, comp), (L, 0), (0, 0)]
    else:
        uv = [(0, 0), (L, 0), (L, comp), (0, comp)]
    c = m.carta(L, comp)
    m.face([tuple(p) for p in q], mat, uv, uv, c)
    m.colide([tuple(p) for p in q])
    k = [p - n * esp for p in q]
    m.quad(*[tuple(p) for p in k[::-1]], forro)
    m.colide([tuple(p) for p in k[::-1]])
    for i in range(4):
        p0, p1 = q[i], q[(i + 1) % 4]
        m.quad(tuple(p0 - n * (esp + .06)), tuple(p1 - n * (esp + .06)), tuple(p1 + n * .01), tuple(p0 + n * .01), beira, col=True)


def lambrequim(m, p0, p1, h=.30, passo=.28, mat="branco"):
    """Renda de madeira no beiral: pontas recortadas penduradas de p0 a p1 (dupla face)."""
    a, b = Vector(p0), Vector(p1)
    L = (b - a).length
    e = (b - a) / L
    k = max(1, round(L / passo))
    s = L / k
    c = m.carta(.1, .1)
    for i in range(k):
        o = a + e * (s * i)
        P = [(0, 0), (0, -h * .45), (s * .22, -h * .62), (s * .5, -h), (s * .78, -h * .62), (s, -h * .45), (s, 0)]
        q = [tuple(o + e * u + Vector((0, 0, v))) for u, v in P]
        uv = [(u, v) for u, v in P]
        st = [(.05, .05)] * len(P)
        m.face(q, mat, uv, st, c)
        m.face(q[::-1], mat, uv[::-1], st, c)


def rebites(m, pts, r=.018, mat="ferro"):
    for p in pts:
        m.torno([(r, 0), (r * .8, r * .6), (0, r * .8)], mat, 5, p)


# ------------------------------------------------------------------ obras de pedra

def viaduto():
    """Um vão de 10 m do viaduto: arco pleno, meia pilastra em cada ponta, cornija e parapeito. z=0 é o leito da via."""
    m = Malha("vale_viaduto")
    V, L, fundo = 10.0, 5.2, -9.8
    a = arco(V / 2, fundo + .01, 8.1, 8.5, None, 14)
    for s in (0, 180):
        with m.em(giro=s):
            m.parede((-V / 2, -L / 2), (V / 2, -L / 2), L / 2, [(0, fundo), (V, fundo), (V, 0), (0, 0)], [a], "parede_pedra", "parede_pedra", "parede_pedra", topo=False)
            with m.em(0, -L / 2, 0):
                moldura(m, [(u - V / 2, z) for u, z in a], .52, .10, "laje_pedra", True)
            for x0, x1 in ((-V / 2, -V / 2 + .72), (V / 2 - .72, V / 2)):
                fora = x0 < 0
                m.caixa(x0, -L / 2 - .34, fundo, x1, -L / 2, -.42, "parede_pedra", "zZY" + ("x" if fora else "X"), col=True)
                m.caixa(x0, -L / 2 - .62, fundo, x1 + (.14 if fora else 0), -L / 2 - .34, -6.6, "parede_pedra", "zY" + ("x" if fora else "X"), col=True)
                m.caixa(x0, -L / 2 - .46, -.62, x1, -L / 2, -.42, "laje_pedra", "Y" + ("x" if fora else "X"))
            m.caixa(-V / 2, -L / 2 - .24, -.24, V / 2, -L / 2, 0, "laje_pedra", "YxX")
            m.caixa(-V / 2, -L / 2 - .06, 0, V / 2, -L / 2 + .34, .92, "parede_pedra", "zZxX", col=True)
            m.caixa(-V / 2, -L / 2 - .14, .92, V / 2, -L / 2 + .42, 1.06, "laje_pedra", "xX", col=True)
            m.caixa(-V / 2, -L / 2 - .02, .92, -V / 2 + .4, -L / 2 + .38, 1.26, "laje_pedra", "x")
            m.caixa(V / 2 - .4, -L / 2 - .02, .92, V / 2, -L / 2 + .38, 1.26, "laje_pedra", "X")
    m.quad((-V / 2, -L / 2, .0), (V / 2, -L / 2, .0), (V / 2, L / 2, .0), (-V / 2, L / 2, .0), "brita", col=True)
    vao(m, (0, 0, -4.6), (0, 1, 0), 8.0, 7.4)
    return m


def _portal(m, r, h, larg, alt, nome):
    """Frontispício de túnel: pano de pedra com alas inclinadas, arco de aduelas, cornija e placa. Vão em arco pleno."""
    W = larg / 2
    a = arco(W, .01, 2 * r, h, None, 16)
    m.parede((-W, 0), (W, 0), 1.9, [(0, -1), (larg, -1), (larg, 2.2), (W + r + 3.0, alt - 1.2), (W + r + 3.0, alt), (W - r - 3.0, alt), (W - r - 3.0, alt - 1.2), (0, 2.2)], [a], "parede_pedra", "parede_pedra", "laje_pedra")
    moldura(m, [(u - W, z) for u, z in a], .62, .16, "laje_pedra", True)
    m.caixa(-.34, -.26, h - .06, .34, 0, h + .86, "laje_pedra", "Y")
    m.caixa(-r - 3.15, -.24, alt - .55, r + 3.15, 0, alt - .25, "laje_pedra", "Y")
    m.caixa(-r - 3.15, -.14, alt, r + 3.15, 1.98, alt + .18, "laje_pedra", col=True)
    for s in (-1, 1):
        x0, x1 = sorted((s * (r + 1.7), s * (r + 2.9)))
        m.caixa(x0, -.42, -1, x1, 0, alt - .55, "parede_pedra", "Yz", col=True)
        m.caixa(x0 - .08, -.52, alt - 1.6, x1 + .08, 0, alt - 1.4, "laje_pedra", "Y")
        # capa das alas
        p, q = Vector((s * (r + 3.0), 0, alt - 1.2)), Vector((s * W, 0, 2.2))
        k = [(p.x, -.10, p.z), (q.x, -.10, q.z), (q.x, 1.98, q.z), (p.x, 1.98, p.z)]
        k = [(x, y, z + .02) for x, y, z in k]
        m.quad(*(k if s > 0 else k[::-1]), "laje_pedra", col=True)
    placa(m, nome, 0, -.28, alt - 1.0 if nome == "tunel" else h + 1.25, 2.4 if nome == "tunel" else None)
    return a


def _tubo(m, r, h, y0, y1, fecha, mat="tijolo"):
    a = arco(0, 0, 2 * r, h, None, 12)[1:]
    a.append((-r, 0))
    c = m.carta(sum(math.dist(p, q) for p, q in zip(a, a[1:])), y1 - y0)
    s = 0
    n = max(1, round((y1 - y0) / 4.5))
    for p, q in zip(a, a[1:]):
        d = math.dist(p, q)
        for i in range(n):
            ya, yb = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
            k = [(p[0], ya, p[1]), (p[0], yb, p[1]), (q[0], yb, q[1]), (q[0], ya, q[1])]
            uv = [(s, ya - y0), (s, yb - y0), (s + d, yb - y0), (s + d, ya - y0)]
            nn = Vector(((p[0] + q[0]) / -2, 0, 1.6 - (p[1] + q[1]) / 2))
            if (Vector(k[1]) - Vector(k[0])).cross(Vector(k[2]) - Vector(k[0])).dot(nn) < 0:
                k, uv = k[::-1], uv[::-1]
            m.face(k, mat, uv, uv, c)
            m.colide(k)
        s += d
    m.quad((-r, y0, .02), (r, y0, .02), (r, y1, .02), (-r, y1, .02), "brita", col=True)
    if fecha:
        f = [(x, y1, z) for x, z in [(-r, 0), (r, 0)] + arco(0, 0, 2 * r, h, None, 12)[2:]]
        m.face(f, "carvao", [(x, z) for x, _, z in f], [(.05, .05)] * len(f), m.carta(.1, .1))
        m.caixa_col(-r, y1, 0, r, y1 + .5, h)


def tunel():
    """Boca do túnel da ferrovia; os trilhos somem no escuro."""
    m = Malha("vale_tunel")
    _portal(m, 2.7, 6.4, 24, 9.8, "data")
    _tubo(m, 2.7, 6.4, 1.9, 27, True)
    return m


def tunel_velho():
    """Túnel desativado, aberto nas duas pontas e aceso por lampiões. Vai de y=0 a y=34."""
    m = Malha("vale_tunel_velho")
    _portal(m, 2.35, 5.2, 21, 8.6, "tunel")
    with m.em(0, 34, 0, giro=180):
        _portal(m, 2.35, 5.2, 21, 8.6, "tunel")
    _tubo(m, 2.35, 5.2, 1.9, 32.1, False)
    for i in range(5):
        y = 4.5 + i * 6.25
        pendente(m, 0, y, 3.9, 5.15, 60)
    for i in range(4):  # cambotas de madeira
        y = 7.6 + i * 6.25
        for s in (-1, 1):
            m.caixa(s * 2.2 - .11, y - .11, 0, s * 2.2 + .11, y + .11, 3.1, "tabua_velha", mini=True)
            m.tubo((s * 2.2, y, 3.0), (s * 1.0, y, 4.55), .11, .11, "tabua_velha", 4, mini=True)
        m.caixa(-1.15, y - .11, 4.42, 1.15, y + .11, 4.66, "tabua_velha", mini=True)
    vao(m, (0, .9, 2.5), (0, -1, 0), 4.6, 5.0)
    vao(m, (0, 33.1, 2.5), (0, 1, 0), 4.6, 5.0)
    volume(m, -2.4, 1.0, 0, 2.4, 33, 5.2)
    return m


# ------------------------------------------------------------------ estação

def estacao():
    """Estação de 1881: corpo central de dois pisos com frontão e relógio, alas térreas, telhas de barro. Frente (−Y) para os trilhos."""
    m = Malha("vale_estacao")
    L, P, e, H, H2, z0 = 26.0, 9.0, .38, 5.5, 8.6, PISO
    m.caixa(-L / 2 - .15, -P / 2 - .0, 0, L / 2 + .15, P / 2 + .15, z0, "parede_pedra", "z", col=True)
    cont = [(0, z0), (L, z0), (L, H), (17.2, H), (17.2, H2), (13, H2 + 2.4), (8.8, H2), (8.8, H), (0, H)]
    ocu = [(13 + .62 * math.cos(2 * math.pi * i / 20), H2 + .75 + .62 * math.sin(2 * math.pi * i / 20)) for i in range(20)]
    porta = lambda u, w=1.5, h=3.3: arco(u, z0 + .01, w, h, w * .5, 8)
    jan = lambda u, w=1.15, h=2.1: arco(u, z0 + 1.0, w, h, w * .5, 8)
    alto = [arco(u, 6.1, 1.05, 1.75, .52, 8) for u in (11.2, 14.8)]
    for giro in (0, 180):
        with m.em(giro=giro):
            pc = porta(13, 2.6, 3.7)
            po = [porta(4.7), porta(21.3)]
            js = [jan(u) for u in (2.1, 7.1, 18.9, 23.9)]
            m.parede((-L / 2, -P / 2), (L / 2, -P / 2), e, cont, [pc] + po + js + alto + [ocu], "tijolo", "reboco_int", "branco")
            with m.em(0, -P / 2, 0):
                k = lambda c: [(a - L / 2, b) for a, b in c]
                for c in [pc] + po:
                    moldura(m, k(c), .20, .09, "branco", True)
                for c in js + alto:
                    moldura(m, k(c), .15, .07, "branco")
                    m.caixa(k(c)[0][0] - .22, -.14, c[0][1] - .12, k(c)[1][0] + .22, .0, c[0][1], "branco", "Y")
                for u in (2.1, 7.1, 18.9, 23.9):
                    caixilho(m, u - 13, z0 + 1.0, 1.15, 2.1, .22, 2, 4)
                for u in (11.2, 14.8):
                    caixilho(m, u - 13, 6.1, 1.05, 1.75, .22, 2, 4)
                for u in (4.7, 21.3):  # portas das salas
                    folha(m, u - 13 - .74, z0 + .02, .73, 2.6, 0, 1, y=.24, mat="pintura")
                    folha(m, u - 13 + .74, z0 + .02, .73, 2.6, 0, -1, y=.24, mat="pintura")
                    m.quad((u - 13 - .75, .2, z0 + 2.6), (u - 13 + .75, .2, z0 + 2.6), (u - 13 + .75, .2, z0 + 3.35), (u - 13 - .75, .2, z0 + 3.35), "vidro")
                m.quad((-.7, .10, H2 + .05), (.7, .10, H2 + .05), (.7, .10, H2 + 1.45), (-.7, .10, H2 + 1.45), "ferro")
                placa(m, "relogio", 0, .09, H2 + .75, 1.24, False)
                moldura(m, k(ocu), .16, .10, "branco")
                # cunhais, embasamento e cimalhas
                for u0, u1, zt in ((0, .55, H), (8.8, 9.35, H2), (16.65, 17.2, H2), (25.45, 26, H)):
                    m.caixa(u0 - 13, -.07, z0, u1 - 13, 0, zt, "branco", "Yz")
                for u0, u1 in ((0, 3.75), (5.65, 8.8), (17.2, 20.35), (22.25, 26)):
                    m.caixa(u0 - 13, -.05, z0, u1 - 13, 0, z0 + .55, "parede_pedra", "Yz")
                for u0, u1 in ((8.8, 11.4), (14.6, 17.2)):
                    m.caixa(u0 - 13 + .55, -.05, z0, u1 - 13, 0, z0 + .55, "parede_pedra", "Yz")
                m.caixa(-4.2, -.12, 5.35, 4.2, 0, 5.62, "branco", "Y")
                m.caixa(-4.2, -.10, H2 - .22, 4.2, 0, H2 - .02, "branco", "Y")
                if giro:  # do lado dos trilhos, a cobertura da plataforma já traz as placas
                    placa(m, "estacao", 0, -.12, 5.05, 3.6)
                for s in (-1, 1):
                    lanterna(m, s * 1.95, -.02, z0 + 2.7, 40)
            vao(m, (0, -P / 2 + e / 2, z0 + 1.85), (0, -1, 0), 2.6, 3.7)
    # oitões e as paredes do corpo central que passam do telhado
    for s in (1, -1):
        a, b = ((L / 2, -P / 2 + e), (L / 2, P / 2 - e)) if s > 0 else ((-L / 2, P / 2 - e), (-L / 2, -P / 2 + e))
        w = P - 2 * e
        m.parede(a, b, e, [(0, z0), (w, z0), (w, H), (w / 2, H + 2.15), (0, H)], [jan(w * .28), jan(w * .72)], "tijolo", "reboco_int", "branco")
        with m.em(s * L / 2, 0, 0, giro=90 * s):
            for u in (-w * .22, w * .22):
                moldura(m, [(p - w / 2, q) for p, q in jan(u + w / 2)], .15, .07, "branco")
                caixilho(m, u, z0 + 1.0, 1.15, 2.1, .22, 2, 4)
        x = s * 4.2
        q = [(x, -P / 2, H - .3), (x, P / 2, H - .3), (x, P / 2, H2), (x, -P / 2, H2)]
        m.quad(*(q if s > 0 else [q[1], q[0], q[3], q[2]]), "tijolo", col=True)
        # paredes que separam o saguão das salas
        q = [(s * 4.2, -P / 2 + e, z0), (s * 4.2, P / 2 - e, z0), (s * 4.2, P / 2 - e, 5.2), (s * 4.2, -P / 2 + e, 5.2)]
        m.quad(*(q if s < 0 else [q[1], q[0], q[3], q[2]]), "reboco_int", col=True)
        m.quad(*(([q[1], q[0], q[3], q[2]]) if s < 0 else q), "reboco_int")
    # telhados
    inc = 2.15 / (P / 2)
    comp = math.hypot(P / 2 + .85, (P / 2 + .85) * inc)
    for x0, x1 in ((-L / 2 - .7, -4.2), (4.2, L / 2 + .7)):
        for s in (-1, 1):
            agua_lisa(m, (x0, 0, H + 2.27), (x1, 0, H + 2.27), (0, s, -inc), comp)
        xe = x0 if x0 < -5 else x1
        for s in (-1, 1):  # renda nos oitões
            lambrequim(m, (xe, 0, H + 2.16), (xe, s * (P / 2 + .8), H + 2.16 - (P / 2 + .8) * inc), .34, .30)
        for s in (-1, 1):
            lambrequim(m, (x0, s * (P / 2 + .84), H + 2.16 - (P / 2 + .84) * inc), (x1, s * (P / 2 + .84), H + 2.16 - (P / 2 + .84) * inc), .24, .26)
    inc2 = 2.4 / 4.2
    comp = math.hypot(4.95, 4.95 * inc2)
    for s in (-1, 1):
        agua_lisa(m, (0, -P / 2 - .6, H2 + 2.52), (0, P / 2 + .6, H2 + 2.52), (s, 0, -inc2), comp)
        for y in (-P / 2 - .6, P / 2 + .6):
            lambrequim(m, (0, y, H2 + 2.40), (s * 4.9, y, H2 + 2.40 - 4.9 * inc2), .36, .30)
    m.tubo((0, -P / 2 - .55, H2 + 2.5), (0, -P / 2 - .55, H2 + 3.5), .035, .012, "ferro", 6)
    for x in (-9.2, 9.2):  # chaminés
        m.caixa(x - .4, 1.2, H + 1.2, x + .4, 2.0, H + 3.3, "tijolo", "z", col=True)
        m.caixa(x - .5, 1.1, H + 3.3, x + .5, 2.1, H + 3.5, "laje_pedra")
    # saguão
    m.quad((-L / 2 + e, -P / 2 + .02, z0 + .012), (L / 2 - e, -P / 2 + .02, z0 + .012), (L / 2 - e, P / 2 - .02, z0 + .012), (-L / 2 + e, P / 2 - .02, z0 + .012), "ladrilho", col=True)
    m.quad((-L / 2, P / 2, 5.2), (L / 2, P / 2, 5.2), (L / 2, -P / 2, 5.2), (-L / 2, -P / 2, 5.2), "branco", col=True)
    for y in (-2.2, 2.2):
        pendente(m, 0, y, 3.9, 5.2, 110)
    for x in (-8.5, 8.5):
        pendente(m, x, 0, 3.6, 5.2, 110)
    with m.em(4.19, 0, 0, giro=-90):  # bilheteria e quadro de horários no fundo do saguão
        m.caixa(-1.5, -.34, z0, 1.5, 0, z0 + 1.1, "madeira", "Yz", col=True)
        m.caixa(-1.62, -.46, z0 + 1.1, 1.62, 0, z0 + 1.16, "madeira", "Y")
        for s in (-1, 1):
            m.quad((s * .75 - .5, -.02, z0 + 1.3), (s * .75 + .5, -.02, z0 + 1.3), (s * .75 + .5, -.02, z0 + 2.3), (s * .75 - .5, -.02, z0 + 2.3), "luz")
            moldura(m, ret(s * .75, z0 + 1.3, 1.0, 1.0), .10, .05, "madeira")
            grade(m, s * .75 - .5, s * .75 + .5, -.06, z0 + 1.3, 1.0, .14)
        placa(m, "bilheteria", 0, -.05, z0 + 2.75, 1.7)
    with m.em(-4.19, 0, 0, giro=90):
        placa(m, "horarios", 1.4, -.05, z0 + 1.9, .9)
        placa(m, "espera", -1.0, -.05, z0 + 2.75, 1.5)
        for s in (-1.9, .0):
            m.caixa(s - .85, -.62, z0 + .40, s + .85, -.14, z0 + .46, "madeira", col=True)
            m.caixa(s - .85, -.16, z0 + .46, s + .85, -.10, z0 + 1.0, "madeira")
            for x in (s - .75, s + .75):
                m.caixa(x - .04, -.58, z0, x + .04, -.12, z0 + .42, "ferro", mini=True)
    # escada para o largo
    for i in range(5):
        m.caixa(-2.6 - i * .32, P / 2, 0, 2.6 + i * .32, P / 2 + .5 + i * .32, z0 - .19 * i - .002, "laje_pedra", "yz", col=True)
    volume(m, -4.2, -P / 2, z0, 4.2, P / 2, 5.2)
    return m


def plataforma():
    """Plataforma de 56 m com cobertura de ferro fundido e renda de madeira. Borda dos trilhos em y=0 (−Y olha para a via)."""
    m = Malha("vale_plataforma")
    C, D, z = 28.0, 5.2, PISO
    m.caixa(-C, 0, 0, C, D, z - .16, "parede_pedra", "zZ", col=True)
    m.caixa(-C - .05, -.10, z - .16, C + .05, .62, z, "laje_pedra", "z")
    m.quad((-C, .62, z), (C, .62, z), (C, D, z), (-C, D, z), "ladrilho")
    m.quad((-C, .62, z + .004), (C, .62, z + .004), (C, .74, z + .004), (-C, .74, z + .004), "faixa_amarela")
    m.caixa_col(-C, -.1, z - .2, C, D, z)
    for s in (-1, 1):  # rampas nas pontas
        q = [(s * C, 0, z), (s * (C + 5), 0, 0), (s * (C + 5), D, 0), (s * C, D, z)]
        m.quad(*(q if s > 0 else q[::-1]), "laje_pedra", col=True)
        for y, vira in ((0, s > 0), (D, s < 0)):
            t = [(s * C, y, 0), (s * (C + 5), y, 0), (s * C, y, z)]
            t = t if vira else t[::-1]
            m.face(t, "parede_pedra", [(p[0], p[2]) for p in t])
    # cobertura: colunas, mãos-francesas em arco, duas águas para a calha central
    X = [-19.8 + 4.4 * i for i in range(10)]
    yc, zt = 2.7, z + 3.55
    for x in X:
        m.torno([(.20, 0), (.20, .22), (.12, .30), (.105, .5), (.085, 2.9), (.13, 3.0), (.13, 3.1), (.08, 3.16), (.08, 3.6)], "ferro_verde", 10, (x, yc, z))
        m.caixa_col(x - .1, yc - .1, z, x + .1, yc + .1, zt)
        for d in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            ant = None
            for i in range(7):
                t = math.pi / 2 * i / 6
                r = 1.15 if d[1] else .85
                p = (x + d[0] * r * (1 - math.cos(t)), yc + d[1] * r * (1 - math.cos(t)), zt - r * .95 + r * .95 * math.sin(t))
                if ant:
                    m.tubo(ant, p, .032, .032, "ferro_verde", 5, mini=True)
                ant = p
            m.torno([(0, 0), (.09, .09), (0, .18)], "ferro_verde", 6, (x + d[0] * .30, yc + d[1] * .30, zt - .42))
        m.tubo((x, .15, zt + .42), (x, yc, zt), .05, .05, "ferro_verde", 6, mini=True)
        m.tubo((x, yc, zt), (x, D + .1, zt + .36), .05, .05, "ferro_verde", 6, mini=True)
    for y, zz in ((.15, zt + .42), (yc, zt), (D + .05, zt + .36)):
        m.caixa(-21.2, y - .05, zz - .02, 21.2, y + .05, zz + .12, "ferro_verde")
    agua_lisa(m, (-21.4, -.35, zt + .66), (21.4, -.35, zt + .66), (0, 1, -.154), 3.09, "zinco_velho", .04, "tabua_velha", "ferro_verde")
    agua_lisa(m, (-21.4, D + .1, zt + .52), (21.4, D + .1, zt + .52), (0, -1, -.137), 2.42, "zinco_velho", .04, "tabua_velha", "ferro_verde")
    lambrequim(m, (-21.4, -.40, zt + .56), (21.4, -.40, zt + .56), .36, .34)
    for x in (-21.42, 21.42):
        lambrequim(m, (x, -.35, zt + .58), (x, yc, zt + .12), .30, .30)
        lambrequim(m, (x, yc, zt + .12), (x, D + .1, zt + .46), .30, .30)
    for i, x in enumerate(X[:-1]):  # lâmpadas de esmalte
        with m.em(x + 2.2, 1.6, 0):
            m.tubo((0, 0, zt - .55), (0, 0, zt + .28), .012, .012, "ferro", 4, mini=True)
            m.torno([(.26, zt - .80), (.22, zt - .70), (.07, zt - .60), (0, zt - .55)], "ferro_verde", 12)
            m.torno([(0, zt - .86), (.07, zt - .83), (.075, zt - .77), (.04, zt - .70)], "luz", 8)
            m.luzes.append((m.P((0, 0, zt - .95)), 75))
    for x in (-15.4, -6.6, 6.6, 15.4):  # bancos de ripas
        with m.em(x, 4.35, z):
            for k in range(4):
                m.caixa(-.95, -.40 + k * .11, .42, .95, -.31 + k * .11, .455, "tabua_velha", mini=True)
            for k in range(3):
                m.caixa(-.95, .06 + k * .025, .56 + k * .13, .95, .09 + k * .025, .66 + k * .13, "tabua_velha", mini=True)
            for s in (-.8, .8):
                m.caixa(s - .03, -.40, 0, s + .03, .02, .42, "ferro", mini=True)
                m.caixa(s - .03, .02, 0, s + .03, .08, .92, "ferro", mini=True)
            m.caixa_col(-.95, -.4, 0, .95, .1, .9)
    for s in (-1, 1):  # placas com o nome nas pontas
        with m.em(s * 24.5, 3.4, z):
            for x in (-1.5, 1.5):
                m.tubo((x, .04, 0), (x, .04, 2.6), .05, .05, "ferro", 6)
            placa(m, "estacao", 0, 0, 2.25, 3.4)
            placa(m, "km", 0, 0, 1.55, 1.2)
            with m.em(0, .1, 0, giro=180):
                placa(m, "estacao", 0, 0, 2.25, 3.4)
    return m


# ------------------------------------------------------------------ oficina e pátio

def oficina():
    """Oficina das locomotivas: 14 x 30 m, arcos altos nas duas pontas, tesouras de ferro e lanternim."""
    m = Malha("vale_oficina")
    L, P, e, H, R = 14.0, 30.0, .45, 6.8, 3.4
    arcada = lambda u: arco(u, .4, 2.2, 4.9, 1.1, 10)
    for giro in (0, 180):
        with m.em(giro=giro):
            pt = arco(7, .01, 5.4, 6.6, None, 14)
            ol = [(7 + .8 * math.cos(2 * math.pi * i / 18), H + 1.5 + .8 * math.sin(2 * math.pi * i / 18)) for i in range(18)]
            js = [arco(u, 1.3, 1.3, 3.2, .65, 8) for u in (2.1, 11.9)]
            m.parede((-L / 2, -P / 2), (L / 2, -P / 2), e, [(0, 0), (L, 0), (L, H), (7, H + R), (0, H)], [pt, ol] + js, "tijolo", "tijolo", "tijolo")
            with m.em(0, -P / 2, 0):
                moldura(m, [(a - 7, b) for a, b in pt], .42, .10, "laje_pedra", True)
                moldura(m, [(a - 7, b) for a, b in ol], .22, .08, "laje_pedra")
                for j in js:
                    moldura(m, [(a - 7, b) for a, b in j], .18, .07, "laje_pedra")
                for u in (2.1, 11.9):
                    caixilho(m, u - 7, 1.3, 1.3, 3.2, .26, 3, 6)
                for s in (-1, 1):
                    m.caixa(s * 7 - (.7 if s > 0 else 0), -.14, 0, s * 7 + (.7 if s < 0 else 0), 0, H, "tijolo", "Yz")
                    folha(m, s * 2.7, .02, 2.66, 5.0, -s * 100, -s, y=-.12, mat="tabua_velha", esp=.09)
                    lanterna(m, s * 3.6, -.02, 4.4, 60)
                placa(m, "oficina", 0, -.12, H + .32, 3.2)
            vao(m, (0, -P / 2 + e / 2, 3.2), (0, -1, 0), 5.4, 6.4)
    m.caixa(-L / 2 - .25, -P / 2 - .25, -.7, L / 2 + .25, P / 2 + .25, .02, "laje_pedra", "z", col=True)
    w = P - 2 * e
    us = [3.0 + 4.62 * i for i in range(6)]
    abertas = (1, 4)
    for s in (1, -1):
        a, b = ((L / 2, -P / 2 + e), (L / 2, P / 2 - e)) if s > 0 else ((-L / 2, P / 2 - e), (-L / 2, -P / 2 + e))
        m.parede(a, b, e, [(0, 0), (w, 0), (w, H), (0, H)], [arcada(u) for u in us], "tijolo", "tijolo", "tijolo")
        with m.em(s * L / 2, 0, 0, giro=90 * s):
            for i, u in enumerate(us):
                moldura(m, [(p - w / 2, q) for p, q in arcada(u)], .2, .07, "laje_pedra")
                if i in abertas:
                    vao(m, (u - w / 2, e / 2, 2.85), (0, -1, 0), 2.2, 4.8)
                else:
                    caixilho(m, u - w / 2, .4, 2.2, 4.9, .26, 4, 9)
                m.caixa(u - w / 2 - 2.31 - .28, -.16, 0, u - w / 2 - 2.31 + .28, 0, H - .2, "tijolo", "Yz", col=True)
            m.caixa(-w / 2, -.12, H - .28, w / 2, 0, H, "laje_pedra", "Y")
    inc = R / (L / 2)
    comp = math.hypot(L / 2 + .55 - 1.5, (L / 2 + .55 - 1.5) * inc)
    for s in (-1, 1):
        agua_lisa(m, (s * 1.5, -P / 2 - .4, H + R + .1 - 1.5 * inc), (s * 1.5, P / 2 + .4, H + R + .1 - 1.5 * inc), (s, 0, -inc), comp, "zinco_velho", .05, "tabua_velha", "tabua_velha")
        agua_lisa(m, (0, -P / 2 + 2, H + R + 1.1), (0, P / 2 - 2, H + R + 1.1), (s, 0, -.38), 2.1, "zinco_velho", .04, "tabua_velha", "tabua_velha")
        x = s * 1.5
        zb = H + R + .1 - 1.5 * inc
        for i in range(12):  # vidros do lanternim
            y0, y1 = -P / 2 + 2 + 26 * i / 12, -P / 2 + 2 + 26 * (i + 1) / 12
            q = [(x, y0 + .06, zb), (x, y1 - .06, zb), (x, y1 - .06, zb + .95), (x, y0 + .06, zb + .95)]
            m.quad(*(q if s > 0 else [q[1], q[0], q[3], q[2]]), "vidro")
            m.caixa(x - .05, y0 - .06, zb, x + .05, y0 + .06, zb + .95, "tabua_velha", mini=True)
    for y in (-P / 2 + 1.98, P / 2 - 1.98):
        q = [(-1.5, y, zb), (1.5, y, zb), (1.5, y, zb + .95), (0, y, zb + 1.5), (-1.5, y, zb + .95)]
        m.face(q if y < 0 else q[::-1], "tabua_velha", [(p[0], p[2]) for p in (q if y < 0 else q[::-1])])
    for i in range(6):  # tesouras de ferro
        y = -P / 2 + 2.55 + i * 5.0
        zt = lambda x: H + R - .06 - abs(x) * inc
        m.tubo((-L / 2 + e, y, H - .1), (L / 2 - e, y, H - .1), .05, .05, "ferro", 5, mini=True)
        for s in (-1, 1):
            m.tubo((s * (L / 2 - e), y, H - .1), (0, y, zt(0)), .055, .055, "ferro", 5, mini=True)
            for k in (2.2, 4.4):
                m.tubo((s * k, y, H - .1), (s * k, y, zt(k)), .03, .03, "ferro", 4, mini=True)
                m.tubo((s * k, y, H - .1), (s * (k - 2.2), y, zt(k - 2.2)), .03, .03, "ferro", 4, mini=True)
        if i % 2 == 0:
            m.torno([(.42, -.10), (.30, .06), (.08, .20), (0, .24)], "ferro_verde", 12, (0, y, 5.6))
            m.torno([(0, -.16), (.10, -.12), (.10, -.02), (0, .05)], "luz", 8, (0, y, 5.6))
            m.tubo((0, y, 5.8), (0, y, H - .1), .012, .012, "ferro", 4, mini=True)
            m.luzes.append(((0, y, 5.3), 260))
    m.quad((-L / 2 + e, -P / 2, .03), (L / 2 - e, -P / 2, .03), (L / 2 - e, P / 2, .03), (-L / 2 + e, P / 2, .03), "concreto", col=True)
    for y in (-9.6, .2, 9.2):  # bancadas, tonéis e rodas encostadas
        with m.em(-L / 2 + e + .02, y, .03, giro=90):
            m.caixa(-1.4, -.75, .82, 1.4, 0, .9, "tabua_velha", col=True)
            for x in (-1.3, 1.24):
                m.caixa(x, -.7, 0, x + .08, -.05, .82, "tabua_velha", mini=True)
            m.caixa(-1.2, -.5, .9, -.7, -.2, 1.2, "ferro")
            m.caixa(-.2, -.45, .9, .5, -.15, 1.02, "vermelho_trem")
            m.tubo((.8, -.4, .9), (.8, -.4, 1.25), .09, .09, "dourado", 10, True)
    for k, (x, y) in enumerate(((5.4, -11.5), (5.9, -10.7), (5.2, 11.8), (6.0, 2.2))):
        m.torno([(0, 0), (.29, 0), (.31, .3), (.29, .32), (.31, .34), (.31, .6), (.29, .62), (.29, .9), (0, .88)], ["ferrugem", "azul_caixa", "ferrugem", "ferro_verde"][k], 12, (x, y, .03))
        m.caixa_col(x - .28, y - .28, 0, x + .28, y + .28, .92)
    volume(m, -L / 2, -P / 2, 0, L / 2, P / 2, H + 2)
    return m


def caixa_dagua():
    m = Malha("vale_caixa")
    zb = 6.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            p, q = (sx * 1.95, sy * 1.95, 0), (sx * 1.55, sy * 1.55, zb)
            m.tubo(p, q, .15, .13, "ferro_verde", 4, col=True)
            m.caixa(p[0] - .35, p[1] - .35, 0, p[0] + .35, p[1] + .35, .35, "laje_pedra", "z", col=True)
    k = lambda z: 1.95 - .4 * z / zb
    for z0, z1 in ((4.2, 6.1),):
        for g in range(4):
            with m.em(giro=90 * g):
                a, b = k(z0), k(z1)
                m.tubo((-a, -a, z0), (b, -b, z1), .035, .035, "ferro_verde", 5, mini=True)
                m.tubo((a, -a, z0), (-b, -b, z1), .035, .035, "ferro_verde", 5, mini=True)
                m.tubo((-a, -a, z0), (a, -a, z0), .06, .06, "ferro_verde", 5, mini=True)
    m.caixa(-2.1, -2.1, zb, 2.1, 2.1, zb + .16, "tabua_velha", col=True)
    m.torno([(0, 0), (1.95, 0), (1.95, .06), (1.9, .1), (1.9, .95), (1.96, .98), (1.96, 1.04), (1.9, 1.08), (1.9, 2.0), (1.96, 2.03), (1.96, 2.1), (1.9, 2.14), (1.9, 2.8), (2.0, 2.84), (2.0, 2.92), (1.9, 2.95)], "ferrugem", 24, (0, 0, zb + .16))
    m.torno([(2.15, 0), (1.1, .55), (.12, 1.05), (0, 1.12)], "zinco_velho", 24, (0, 0, zb + 3.1))
    m.torno([(0, 0), (.09, .05), (.12, .16), (.05, .3), (0, .55)], "ferro_verde", 8, (0, 0, zb + 4.15))
    m.caixa_col(-1.6, -1.6, zb, 1.6, 1.6, zb + 3.6)
    m.tubo((0, 0, zb), (0, 0, .2), .11, .11, "ferro_verde", 8, col=True)  # coluna de adução
    m.tubo((0, -1.6, zb + .3), (0, -3.0, zb - .5), .12, .12, "ferro_verde", 8, mini=True)  # tromba que abastece a locomotiva
    m.tubo((0, -3.0, zb - .5), (0, -3.1, zb - 1.7), .13, .15, "courvin", 8, mini=True)
    for x in (1.7, 2.1):  # escada
        m.tubo((x, 1.2, 0), (x, 1.2, zb + 3.0), .025, .025, "ferro", 4, mini=True)
    for i in range(22):
        m.tubo((1.7, 1.2, .3 + i * .4), (2.1, 1.2, .3 + i * .4), .016, .016, "ferro", 4, mini=True)
    for g in range(4):
        with m.em(giro=90 * g):
            vao(m, (0, -1.8, 2.1), (0, -1, 0), 3.4, 4.0)
    return m


def passarela():
    """Passarela de ferro sobre a linha: vão de 15 m ao longo de Y, piso a 6 m, escadas nas pontas."""
    m = Malha("vale_passarela")
    V, zp, w = 7.5, 6.0, 1.9
    m.caixa(-w / 2, -V, zp - .10, w / 2, V, zp, "tabua_velha", gira="y", col=True)
    for s in (-1, 1):
        x = s * w / 2
        m.caixa(x - .05, -V, zp - .42, x + .05, V, zp - .02, "ferro_verde", col=True)
        m.caixa(x - .04, -V, zp + 1.12, x + .04, V, zp + 1.22, "ferro_verde")
        for i in range(10):
            y0, y1 = -V + 1.5 * i, -V + 1.5 * (i + 1)
            m.tubo((x, y0, zp), (x, y1, zp + 1.12), .022, .022, "ferro_verde", 4, mini=True)
            m.tubo((x, y1, zp), (x, y0, zp + 1.12), .022, .022, "ferro_verde", 4, mini=True)
            m.caixa(x - .03, y0 - .03, zp, x + .03, y0 + .03, zp + 1.12, "ferro_verde", mini=True)
        m.colide([(x, -V, zp), (x, V, zp), (x, V, zp + 1.2), (x, -V, zp + 1.2)])
    for sy in (-1, 1):
        y = sy * (V + .8)
        m.caixa(-w / 2, y - .8, zp - .10, w / 2, y + .8, zp, "tabua_velha", col=True)
        for sx in (-1, 1):
            for yy in (y - .7, y + .7):
                m.tubo((sx * (w / 2 - .06), yy, 0), (sx * (w / 2 - .06), yy, zp + 1.2), .085, .085, "ferro_verde", 8, col=True)
            for z0, z1 in ((.3, 2.9), (2.9, 5.5)):
                m.tubo((sx * (w / 2 - .06), y - .7, z0), (sx * (w / 2 - .06), y + .7, z1), .025, .025, "ferro_verde", 4, mini=True)
                m.tubo((sx * (w / 2 - .06), y + .7, z0), (sx * (w / 2 - .06), y - .7, z1), .025, .025, "ferro_verde", 4, mini=True)
        n, c = 30, 8.6  # escada para o lado de fora da estação (+X)
        for i in range(n):
            x = w / 2 + c * i / n
            zz = zp - zp * (i + 1) / n
            m.caixa(x, y - .75, zz + .16, x + c / n + .05, y + .75, zz + .20, "tabua_velha", mini=True)
        for yy in (y - .78, y + .78):
            q = [(w / 2, yy, zp - .28), (w / 2 + c, yy, -.0), (w / 2 + c, yy, .24), (w / 2, yy, zp + .06)]
            m.quad(*q, "ferro_verde")
            m.quad(*q[::-1], "ferro_verde")
            m.tubo((w / 2, yy, zp + 1.1), (w / 2 + c, yy, 1.1), .035, .035, "ferro_verde", 6, mini=True)
            for i in range(0, n + 1, 5):
                x = w / 2 + c * i / n
                m.tubo((x, yy, zp - zp * i / n), (x, yy, zp - zp * i / n + 1.1), .025, .025, "ferro_verde", 4, mini=True)
        m.colide([(w / 2, y - .8, zp), (w / 2 + c, y - .8, 0), (w / 2 + c, y + .8, 0), (w / 2, y + .8, zp)])
        m.colide([(-w / 2, y - .8, zp), (-w / 2, y + .8, zp), (-w / 2, y + .8, zp + 1.2), (-w / 2, y - .8, zp + 1.2)])
        m.caixa(-w / 2 - .04, y - .8, zp + 1.12, -w / 2 + .04, y + .8, zp + 1.22, "ferro_verde", mini=True)
    vao(m, (0, 0, 2.95), (1, 0, 0), 14.6, 5.4)
    return m


def pontilhao():
    """Pontilhão de madeira da rua sobre o córrego: 46 m ao longo de X, cavaletes a cada 7,6 m. z=0 é o piso."""
    m = Malha("vale_pontilhao")
    C, w, fundo = 23.0, 6.4, -9.8
    rng = np.random.default_rng(12)
    n = 92
    for i in range(n):  # pranchas soltas
        x0, x1 = -C + 2 * C * i / n, -C + 2 * C * (i + 1) / n
        z = .10 + rng.uniform(0, .025)
        m.quad((x0 + .02, -w / 2, z), (x1 - .02, -w / 2, z), (x1 - .02, w / 2, z), (x0 + .02, w / 2, z), "tabua_velha", origem=(rng.uniform(0, 2), rng.uniform(0, 2)))
    m.caixa(-C, -w / 2, -.05, C, w / 2, .09, "tabua_velha", "Z", gira="y")
    m.caixa_col(-C, -w / 2, -.35, C, w / 2, .11)
    for y in (-2.6, -.9, .9, 2.6):
        m.caixa(-C, y - .14, -.42, C, y + .14, -.05, "tabua_velha", "Z")
    for s in (-1, 1):
        y = s * (w / 2 - .12)
        for zz, h in ((1.0, .14), (.55, .10)):
            m.caixa(-C, y - .05, zz, C, y + .05, zz + h, "tabua_velha", mini=True)
        for i in range(24):
            x = -C + .1 + (2 * C - .2) * i / 23
            m.caixa(x - .07, y - .07, .05, x + .07, y + .07, 1.16, "tabua_velha", mini=True)
        m.colide([(-C, y, 0), (C, y, 0), (C, y, 1.15), (-C, y, 1.15)])
    for k in range(5):
        x = -15.2 + 7.6 * k
        m.caixa(x - .18, -w / 2 - .2, -.80, x + .18, w / 2 + .2, -.42, "tabua_velha", col=True)
        for y, ab in ((-2.7, -.13), (-1.0, -.03), (1.0, .03), (2.7, .13)):
            m.tubo((x, y, -.8), (x, y - ab * fundo, fundo), .17, .19, "tabua_velha", 7, col=True)
        for z0, z1 in ((-1.2, -4.6), (-4.8, -8.4)):
            for s in (-1, 1):
                m.tubo((x + .2 * s, s * (2.7 + .13 * -z0), z0), (x + .2 * s, -s * (2.7 + .13 * -z1), z1), .07, .07, "tabua_velha", 4, mini=True)
        m.caixa(x - .1, -3.4, -4.85, x + .1, 3.4, -4.6, "tabua_velha", col=True)
    for k in range(6):
        vao(m, (-19 + 7.6 * k, 0, -4.4), (0, 1, 0), 6.8, 7.0)
    return m


# ------------------------------------------------------------------ material rodante

def _roda(m, x, y, r, raios=0, mat="ferro", esp=.11):
    """Roda de trem com o eixo em X, tocando o trilho em z=0."""
    s = 1 if x > 0 else -1
    with m.em(x, y, r, ry=90 * s):
        if raios:
            m.torno([(r * .82, -esp / 2), (r + .035, -esp / 2), (r + .035, -esp / 2 + .03), (r, -esp / 2 + .035), (r, esp / 2), (r * .82, esp / 2), (r * .82, -esp / 2)][::1], mat, 26)
            m.torno([(0, esp * .8), (.13, esp * .7), (.15, 0), (.15, -esp / 2)][::-1], mat, 12)
            for i in range(raios):
                a = 2 * math.pi * i / raios
                m.tubo((.12 * math.cos(a), .12 * math.sin(a), 0), (r * .84 * math.cos(a), r * .84 * math.sin(a), 0), .034, .026, mat, 5, mini=True)
        else:
            m.torno([(r + .035, -esp / 2), (r + .035, -esp / 2 + .03), (r, -esp / 2 + .035), (r, esp / 2), (r * .80, esp / 2), (r * .72, esp / 2 - .05), (.16, esp / 2 - .03), (.12, esp / 2 + .05), (0, esp / 2 + .05)], mat, 16)


def _truque(m, y, d=.75, r=.36):
    for yy in (y - d, y + d):
        for s in (-1, 1):
            _roda(m, s * BITOLA, yy, r)
        m.tubo((-BITOLA, yy, r), (BITOLA, yy, r), .06, .06, "ferro", 6, mini=True)
    for s in (-1, 1):
        x = s * .74
        m.caixa(x - .05, y - d - .28, r - .06, x + .05, y + d + .28, r + .12, "ferro", mini=True)
        m.caixa(x - .07, y - .28, r - .16, x + .07, y + .28, r + .22, "ferro", mini=True)


def loco():
    """Maria-fumaça 4-6-0. As rodas motrizes e as bielas são peças à parte, para girar no jogo."""
    m = Malha("vale_loco")
    zc, r = 1.92, .70
    with m.em(0, 0, zc, rx=-90):  # caldeira ao longo de +Y
        m.torno([(0, -1.35), (.92, -1.35), (.92, -.1), (r, .25), (r, 3.15), (r + .06, 3.16), (r + .06, 4.28), (r + .02, 4.32), (r * .80, 4.36), (r * .3, 4.44), (0, 4.46)], "loco_preto", 28)
        for y in (.32, 1.2, 2.1, 3.0):
            m.torno([(r, y), (r + .012, y + .005), (r + .012, y + .06), (r, y + .065)], "dourado", 28)
    placa_y = 4.47
    with m.em(0, placa_y + .02, zc, giro=180):
        placa(m, "numero", 0, 0, 0, .50, False)
    for i in range(10):
        a = 2 * math.pi * i / 10
        with m.em(.60 * math.cos(a), 4.35, zc + .60 * math.sin(a), rx=-90):
            m.torno([(.045, 0), (.045, .05), (0, .06)], "ferro", 6)
    # chaminé balão, domos, sino, farol
    m.torno([(.26, 0), (.19, .12), (.17, .40), (.36, .78), (.40, .92), (.36, 1.02), (.30, 1.05), (.24, 1.0), (.20, .5)], "loco_preto", 20, (0, 3.72, zc + r - .06))
    m.torno([(.41, .88), (.43, .92), (.41, .96)], "dourado", 20, (0, 3.72, zc + r - .06))
    m.torno([(.36, 0), (.30, .08), (.29, .42), (.24, .56), (.10, .66), (0, .68)], "dourado", 20, (0, 1.55, zc + r - .05))
    m.torno([(.30, 0), (.25, .08), (.24, .34), (.18, .46), (.05, .52), (0, .53)], "loco_preto", 18, (0, 2.62, zc + r - .05))
    for s in (-1, 1):
        m.caixa(s * .15 - .02, .74, zc + r - .02, s * .15 + .02, .80, zc + r + .40, "ferro", mini=True)
    m.torno([(.15, 0), (.12, .06), (.09, .17), (.03, .22), (0, .22)], "dourado", 14, (0, .77, zc + r + .12))
    with m.em(0, 4.18, zc + r + .30, rx=-90):
        m.torno([(0, -.26), (.17, -.26), (.21, -.16), (.21, .12), (.18, .13)], "loco_preto", 18)
        m.torno([(.18, .12), (0, .15)], "luz", 18)
    m.caixa(-.10, 4.02, zc + r - .04, .10, 4.30, zc + r + .12, "ferro", mini=True)
    # passadiços, estrado e cilindros
    for s in (-1, 1):
        x0, x1 = sorted((s * .66, s * 1.18))
        m.caixa(x0, -1.3, 1.30, x1, 4.25, 1.35, "loco_preto")
        m.caixa(s * 1.18 - .02, -1.3, 1.22, s * 1.18 + .02, 4.25, 1.38, "vermelho_trem")
        m.tubo((s * .80, .2, zc + .42), (s * .80, 4.1, zc + .42), .018, .018, "dourado", 6, mini=True)
        for y in (.3, 1.6, 2.9, 4.0):
            m.tubo((s * .70, y, zc + .36), (s * .80, y, zc + .42), .014, .014, "dourado", 4, mini=True)
        with m.em(s * .93, 3.55, .74, rx=-90):
            m.torno([(0, -.46), (.10, -.46), (.12, -.40), (.27, -.38), (.29, -.36), (.29, .36), (.27, .38), (.16, .40), (0, .44)], "loco_preto", 16)
            m.torno([(.292, -.30), (.30, -.29), (.30, -.24), (.292, -.23)], "dourado", 16)
            m.torno([(.292, .23), (.30, .24), (.30, .29), (.292, .30)], "dourado", 16)
        m.caixa(s * .93 - .17, 3.16, .98, s * .93 + .17, 3.94, 1.28, "loco_preto")
        m.tubo((s * .93, 3.1, .74), (s * .93, 2.45, .74), .035, .035, "cromo", 8, mini=True)
        m.caixa(s * .93 - .05, 2.0, .86, s * .93 + .05, 3.1, .92, "ferro", mini=True)
        m.caixa(s * .36 - .05, -3.3, .72, s * .36 + .05, 4.6, 1.12, "loco_preto")
    m.caixa(-.36, -1.3, .82, .36, 4.5, 1.20, "loco_preto")
    for y in (3.05, 3.95):
        for s in (-1, 1):
            _roda(m, s * BITOLA, y, .33)
        m.tubo((-BITOLA, y, .33), (BITOLA, y, .33), .05, .05, "ferro", 6, mini=True)
    # para-choque e limpa-trilhos
    m.caixa(-1.05, 4.52, .72, 1.05, 4.68, 1.06, "vermelho_trem")
    for i in range(11):
        x = -.95 + 1.9 * i / 10
        m.tubo((x * .95, 4.66, .80), (x * .55, 5.30 - abs(x) * .42, .14), .032, .032, "vermelho_trem", 5, mini=True)
    m.tubo((-.55, 4.90, .12), (0, 5.32, .12), .04, .04, "vermelho_trem", 5, mini=True)
    m.tubo((.55, 4.90, .12), (0, 5.32, .12), .04, .04, "vermelho_trem", 5, mini=True)
    # cabine
    y0, y1, zt = -3.35, -1.30, 3.45
    m.caixa(-1.2, y0 - .35, 1.18, 1.2, y1, 1.26, "tabua_velha")
    for s in (-1, 1):
        a, b = ((1.2, y0), (1.2, y1)) if s > 0 else ((-1.2, y1), (-1.2, y0))
        jn = ret(1.02, .98, 1.15, .85)
        with m.em(0, 0, 1.25):
            m.parede(a, b, .05, [(0, 0), (2.05, 0), (2.05, 2.2), (0, 2.2)], [jn], "vermelho_trem", "vagao_creme", "dourado", col=False)
        with m.em(s * 1.2, (y0 + y1) / 2, 0, giro=90 * s):
            placa(m, "numero", 0, -.006, 1.75, .52, False)
    with m.em(0, 0, 1.25):
        m.parede((1.2, y1), (-1.2, y1), .05, [(0, 0), (2.4, 0), (2.4, 2.2), (0, 2.2)], [ret(.42, 1.35, .5, .6), ret(1.98, 1.35, .5, .6)], "loco_preto", "vagao_creme", "dourado", col=False)
    n = 10
    for i in range(n):  # teto abaulado
        a0, a1 = [math.radians(30 + 120 * (i + k) / n) for k in (0, 1)]
        q = lambda a, rr: (1.62 * math.cos(a) * rr, zt - .81 + 1.62 * math.sin(a) * rr * .62 + .30)
        (xa, za), (xb, zb) = q(a0, 1), q(a1, 1)
        P = [(xa, y0 - .55, za), (xa, y1 + .3, za), (xb, y1 + .3, zb), (xb, y0 - .55, zb)]
        m.quad(*P, "loco_preto")
        m.quad(*[(x, y, z - .04) for x, y, z in P[::-1]], "vagao_creme")
    m.caixa(-.6, y1 - .08, 1.26, .6, y1 - .04, 2.5, "ferro")  # frente da fornalha
    m.luzes = []
    m.caixa_col(-1.2, -3.4, .1, 1.2, 4.7, 3.6)
    m.caixa_col(-.42, 3.3, 2.5, .42, 4.1, 3.6)
    m.pontos["chamine"] = godot((0, 3.72, zc + r + 1.0))
    m.pontos["vapor"] = [godot((s * 1.0, 4.0, .5)) for s in (-1, 1)]
    m.pontos["farol"] = godot((0, 4.4, zc + r + .30))
    m.pontos["motrizes"] = [[godot((0, y, 0))[2], .60] for y in (-1.45, 0, 1.45)]
    return m


def rodeiro():
    """Eixo motriz da locomotiva: gira em torno de X; o zero é o centro do eixo."""
    m = Malha("vale_rodeiro")
    for s in (-1, 1):
        with m.em(0, 0, -.60):
            _roda(m, s * BITOLA, 0, .60, 13, "vermelho_trem", .13)
        with m.em(s * (BITOLA + .10), 0, 0, ry=90 * s):  # contrapeso e pino da manivela
            m.torno([(.05, 0), (.05, .16), (0, .17)], "cromo", 8, (0, .25, 0))
            a = [(.50 * math.cos(math.radians(t)), .50 * math.sin(math.radians(t))) for t in range(215, 326, 11)]
            m.face([(x, y, -.03) for x, y in a], "vermelho_trem", a)
    m.tubo((-BITOLA, 0, 0), (BITOLA, 0, 0), .08, .08, "ferro", 8, mini=True)
    return m


def bielas():
    """Bielas de acoplamento dos dois lados; o jogo move a peça em círculo de 25 cm junto com as rodas."""
    m = Malha("vale_bielas")
    for s in (-1, 1):
        x = s * (BITOLA + .22)
        m.caixa(x - .025, -1.55, -.055, x + .025, 1.55, .055, "cromo")
        for y in (-1.45, 0, 1.45):
            with m.em(x, y, 0, ry=90 * s):
                m.torno([(.10, -.04), (.10, .05), (.04, .06), (0, .06)], "cromo", 12)
        m.caixa(x + s * .05 - .02, -.05, -.045, x + s * .05 + .02, 2.45, .045, "cromo")
    return m


def tender():
    m = Malha("vale_tender")
    L = 4.9
    _truque(m, -1.35)
    _truque(m, 1.35)
    m.caixa(-1.1, -L / 2, .78, 1.1, L / 2, .98, "loco_preto")
    m.caixa(-1.15, -L / 2 + .1, .98, 1.15, L / 2 - .1, 2.35, "loco_preto", "zZ")
    for s in (-1, 1):
        x = s * 1.15
        m.caixa(x - .02, -L / 2 + .1, 2.35, x + .02, L / 2 - .1, 2.62, "loco_preto")
        m.caixa(x - .03, -L / 2 + .1, 1.02, x + .03, L / 2 - .1, 1.08, "vermelho_trem", mini=True)
        m.caixa(x - .03, -L / 2 + .1, 2.28, x + .03, L / 2 - .1, 2.34, "dourado", mini=True)
        with m.em(x, 0, 0, giro=90 * s):
            placa(m, "tender", 0, -.012, 1.68, 2.0, False)
    rng = np.random.default_rng(4)
    n = 11
    P = []
    for i in range(n):
        lin = []
        for j in range(9):
            y, x = -L / 2 + .12 + (L - .24) * i / (n - 1), -1.12 + 2.24 * j / 8
            b = min(i, n - 1 - i, j, 8 - j)
            lin.append((x, y, 2.2 + (.45 * (1 - math.exp(-b * .8)) + rng.uniform(-.06, .10) * (b > 0)) * (.6 + .5 * i / n)))
        P.append(lin)
    m.malha_grade(P, "carvao")
    m.torno([(.3, 0), (.3, .14), (.26, .18), (0, .20)], "ferro", 12, (0, -L / 2 + .5, 2.5))
    m.caixa_col(-1.15, -L / 2, .1, 1.15, L / 2, 2.6)
    return m


def _teto(m, L, w, z, h, mat, n=8):
    """Teto abaulado de vagão, com capa e testeiras."""
    pts = [(-w * math.cos(math.pi * i / n), z + h * math.sin(math.pi * i / n) ** .8) for i in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        m.quad((a[0], L, a[1]), (a[0], -L, a[1]), (b[0], -L, b[1]), (b[0], L, b[1]), mat, gira=True)
    for y in (-L, L):
        q = [(x, y, zz) for x, zz in pts]
        q = q[::-1] if y < 0 else q
        m.face(q, "vagao_creme", [(p[0], p[2]) for p in q])


def vagao():
    """Carro de passageiros de madeira, 11 m, com varandas e lanternim. A cor do costado vem da instância."""
    m = Malha("vale_vagao")
    L, w = 11.0, 1.28
    _truque(m, -3.6)
    _truque(m, 3.6)
    m.caixa(-w, -L / 2, .82, w, L / 2, 1.02, "ferro")
    c = L / 2 - .95
    for s in (-1, 1):
        a, b = ((w, -c), (w, c)) if s > 0 else ((-w, c), (-w, -c))
        with m.em(0, 0, 0):
            q0 = lambda z0, z1, mat, d=0.0: m.quad((a[0] + s * d, a[1], z0), (b[0] + s * d, b[1], z0), (b[0] + s * d, b[1], z1), (a[0] + s * d, a[1], z1), mat)
            q0(1.02, 1.82, "vagao")
            q0(1.82, 2.82, "vagao_creme")
            q0(2.82, 3.14, "vagao")
        for z in (1.04, 1.80, 2.80):
            m.caixa(s * w - .02, -c, z, s * w + .03, c, z + .06, "dourado" if z > 1.5 else "vagao_creme", mini=True)
        n = 8
        for i in range(n):
            y = -c + 2 * c * (i + .5) / n
            hw = .40
            q = [(s * (w + .012), y - hw * s, 1.94), (s * (w + .012), y + hw * s, 1.94), (s * (w + .012), y + hw * s, 2.72), (s * (w + .012), y - hw * s, 2.72)]
            u0 = 1.733 * (i * 3 % 7) + .12
            m.face(q, "janela_vagao", [(u0, .36), (u0 + 1.45, .36), (u0 + 1.45, 1.22), (u0, 1.22)], [(.05, .05)] * 4, m.carta(.1, .1))
            for yy in (y - hw - .03, y + hw + .03):
                m.caixa(s * w - .01, yy - .03, 1.90, s * w + .035, yy + .03, 2.78, "madeira", mini=True)
        with m.em(s * w, 0, 0, giro=90 * s):
            placa(m, "vagao", 0, -.018, 2.98, 3.4, False)
    for s in (-1, 1):
        with m.em(0, 0, 0, giro=0 if s < 0 else 180):
            m.quad((-w, -c, 1.02), (w, -c, 1.02), (w, -c, 3.14), (-w, -c, 3.14), "vagao")
            m.quad((-.38, -c - .012, 1.04), (.38, -c - .012, 1.04), (.38, -c - .012, 2.9), (-.38, -c - .012, 2.9), "madeira")
            m.face([(-.25, -c - .02, 2.0), (.25, -c - .02, 2.0), (.25, -c - .02, 2.7), (-.25, -c - .02, 2.7)], "janela_vagao", [(.2, .36), (1.1, .36), (1.1, 1.22), (.2, 1.22)], [(.05, .05)] * 4, m.carta(.1, .1))
            grade(m, -w + .05, w - .05, -L / 2 + .05, 1.02, .95, .20)
            for x in (-w + .06, w - .06):
                m.tubo((x, -L / 2 + .06, 1.02), (x, -L / 2 + .06, 3.16), .03, .03, "dourado", 6, mini=True)
                m.caixa(x - .30, -L / 2 + .15, .45, x + .30, -L / 2 + .75, .50, "ferro", mini=True)
            m.tubo((0, -L / 2 - .32, .90), (0, -L / 2 + .1, .90), .07, .07, "ferro", 6, mini=True)
    _teto(m, L / 2 + .12, w + .12, 3.12, .40, "zinco_velho")
    m.caixa(-.55, -c + .3, 3.42, .55, c - .3, 3.74, "vagao_creme", "zZ")
    for i in range(9):
        y = -c + .9 + (2 * c - 1.8) * i / 8
        for s in (-1, 1):
            q = [(s * .556, y - .3 * s, 3.50), (s * .556, y + .3 * s, 3.50), (s * .556, y + .3 * s, 3.68), (s * .556, y - .3 * s, 3.68)]
            m.quad(*q, "luz", carta=m.carta(.1, .1), st=[(.05, .05)] * 4)
    with m.em():
        _teto(m, c - .15, .68, 3.72, .16, "zinco_velho", 6)
    m.caixa_col(-w, -L / 2, .1, w, L / 2, 3.7)
    return m


def vagao_fechado():
    """Vagão de carga fechado, tábuas gastas e cantoneiras enferrujadas."""
    m = Malha("vale_vagao_carga")
    L, w = 8.4, 1.25
    _truque(m, -2.6)
    _truque(m, 2.6)
    m.caixa(-w, -L / 2, .82, w, L / 2, 1.0, "ferrugem")
    m.caixa(-w, -L / 2 + .1, 1.0, w, L / 2 - .1, 3.15, "vagao", "zZ")
    for s in (-1, 1):
        x = s * w
        for y in np.linspace(-L / 2 + .15, L / 2 - .15, 7):
            m.caixa(x - .02, y - .05, 1.0, x + .05, y + .05, 3.15, "ferrugem", mini=True)
        for y0, y1 in ((-3.9, -1.4), (3.9, 1.4)):
            m.tubo((x + s * .03, y0, 1.05), (x + s * .03, y1, 3.05), .035, .035, "ferrugem", 4, mini=True)
        m.caixa(x - .02, -1.05, 1.02, x + .08, 1.05, 2.95, "tabua_velha")
        m.caixa(x + s * .02 - .02, -2.6, 2.97, x + s * .07 + .02, 2.6, 3.05, "ferrugem", mini=True)
    _teto(m, L / 2 + .05, w + .1, 3.13, .34, "zinco_velho")
    m.caixa_col(-w, -L / 2, .1, w, L / 2, 3.5)
    return m


def vagao_toras():
    """Prancha carregada de toras."""
    m = Malha("vale_vagao_toras")
    L, w = 8.4, 1.2
    _truque(m, -2.6)
    _truque(m, 2.6)
    m.caixa(-w, -L / 2, .82, w, L / 2, 1.05, "ferrugem")
    m.caixa(-w + .05, -L / 2 + .05, 1.05, w - .05, L / 2 - .05, 1.10, "tabua_velha", "z")
    rng = np.random.default_rng(6)
    for k, (nn, z) in enumerate(((5, 1.32), (4, 1.70), (3, 2.08))):
        for i in range(nn):
            x = (i - (nn - 1) / 2) * .46
            r = .22 * rng.uniform(.88, 1.05)
            d = rng.uniform(-.25, .25)
            m.tubo((x, -L / 2 + .35 + d, z), (x + rng.uniform(-.03, .03), L / 2 - .35 + d, z), r, r * .9, "casca", 9)
            for y, s in ((-L / 2 + .35 + d, -1), (L / 2 - .35 + d, 1)):
                rr = r if s < 0 else r * .9
                q = [(x + rr * math.cos(2 * math.pi * t / 9), y, z + rr * math.sin(2 * math.pi * t / 9)) for t in range(9)]
                q = q if s < 0 else q[::-1]
                m.face(q, "tora", [(p[0], p[2]) for p in q])
    for s in (-1, 1):
        for y in (-3.4, -1.1, 1.1, 3.4):
            m.caixa(s * w - .05, y - .05, 1.0, s * w + .05, y + .05, 2.35, "ferrugem", mini=True)
    m.caixa_col(-w, -L / 2, .1, w, L / 2, 2.3)
    return m


# ------------------------------------------------------------------ miudezas

def sinal():
    """Semáforo ferroviário de braço."""
    m = Malha("vale_sinal")
    m.torno([(.26, 0), (.26, .25), (.10, .4), (.075, 5.9), (0, 6.3)], "ferro", 10)
    with m.em(0, -.10, 5.2, ry=-32):
        m.caixa(-.05, -.02, -.13, 1.45, .02, .13, "vermelho_trem")
        m.caixa(1.05, -.025, -.13, 1.20, .025, .13, "branco", mini=True)
    m.torno([(0, 0), (.13, .02), (.13, .24), (0, .28)], "ferro", 10, (-.28, -.05, 5.05))
    with m.em(-.28, -.19, 5.19, rx=90):
        m.torno([(.09, 0), (.05, .03), (0, .04)], "luz_verde", 12)
    for i in range(12):
        m.tubo((-.16, .1, .6 + i * .36), (.16, .1, .6 + i * .36), .012, .012, "ferro", 4, mini=True)
    m.caixa_col(-.1, -.1, 0, .1, .1, 6)
    return m


def cruz():
    """Cruz de Santo André da passagem de nível."""
    m = Malha("vale_cruz")
    m.tubo((0, 0, 0), (0, 0, 3.3), .055, .055, "branco", 8)
    for s in (-1, 1):
        with m.em(0, -.06 - .01 * (s > 0), 2.75, ry=s * 24):
            placa(m, "pare", 0, 0, 0, 1.6)
    for s in (-1, 1):
        with m.em(s * .32, -.12, 1.95, rx=90):
            m.torno([(0, -.08), (.16, -.06), (.17, .0), (.12, .02), (.12, -.01), (0, .02)], "ferro", 14)
            m.torno([(.11, .02), (0, .04)], "luz_vermelha", 12)
    m.caixa(-.34, -.05, 1.90, .34, .0, 2.0, "ferro", mini=True)
    m.caixa_col(-.1, -.1, 0, .1, .1, 3.3)
    return m


def cerca():
    """Módulo de 4 m de cerca de madeira."""
    m = Malha("vale_cerca")
    rng = np.random.default_rng(2)
    for x in (-2, 0):
        m.caixa(x - .07, -.07, -.3, x + .07, .07, 1.15 + rng.uniform(0, .08), "tabua_velha", "z")
    for z in (.35, .68, 1.0):
        a, b = rng.uniform(-.03, .03, 2)
        m.tubo((-2.05, -.08, z + a), (2.05, -.08, z + b), .055, .05, "tabua_velha", 5, mini=True)
    m.caixa_col(-2, -.08, 0, 2, .08, 1.1)
    return m


def bagagem():
    """Carrinho de bagagem com malas, latões de leite e caixotes."""
    m = Malha("vale_bagagem")
    m.caixa(-1.0, -.45, .42, 1.0, .45, .50, "tabua_velha", col=True)
    for x in (-.65, .65):
        for y in (-.5, .5):
            with m.em(x, y, .22, rx=90):
                m.torno([(.17, -.04), (.22, -.03), (.22, .03), (.17, .04), (0, .03)], "ferro", 14)
    m.tubo((1.0, -.35, .5), (1.35, -.35, 1.15), .025, .025, "ferro", 5, mini=True)
    m.tubo((1.0, .35, .5), (1.35, .35, 1.15), .025, .025, "ferro", 5, mini=True)
    m.tubo((1.35, -.35, 1.15), (1.35, .35, 1.15), .025, .025, "ferro", 5, mini=True)
    for x, y, z, a, b, h, mat in ((-.55, -.1, .5, .8, .5, .30, "courvin"), (-.5, .0, .8, .65, .42, .24, "madeira"), (.35, .05, .5, .7, .55, .42, "tabua_velha"), (.35, .0, .92, .55, .4, .22, "tecido_vermelho")):
        m.caixa(x - a / 2, y - b / 2, z, x + a / 2, y + b / 2, z + h, mat, "z")
        for s in (-.3, .3):
            m.caixa(x + s * a - .02, y - b / 2 - .008, z, x + s * a + .02, y + b / 2 + .008, z + h + .008, "ferro", "z", mini=True)
    for i, (x, y) in enumerate(((-1.7, .1), (-1.68, -.38), (-2.1, -.1))):
        m.torno([(0, 0), (.17, 0), (.18, .04), (.18, .42), (.10, .54), (.10, .60), (.135, .62), (.135, .68), (0, .70)], "metal", 14, (x, y, 0))
    m.caixa_col(-1.0, -.45, 0, 1.0, .45, 1.1)
    return m


def feno():
    m = Malha("vale_feno")
    with m.em(0, 0, .62, rx=90):
        m.torno([(0, -.62), (.52, -.61), (.62, -.55), (.62, .55), (.52, .61), (0, .62)], "feno", 18)
    m.caixa_col(-.5, -.6, 0, .5, .6, 1.15)
    return m


def pedras():
    """Pedras roladas do córrego."""
    m = Malha("vale_pedras")
    rng = np.random.default_rng(31)
    for x, y, r in ((0, 0, .9), (1.5, .5, .55), (-1.2, .7, .6), (.6, -1.2, .42), (-.8, -1.0, .35), (2.1, -.7, .32)):
        P = []
        f = rng.uniform(0, 6.28, 6)
        for i in range(7):
            v = -math.pi / 2 + math.pi * i / 6
            P.append([(x + r * math.cos(v) * math.cos(a) * (1 + .20 * math.sin(2 * a + f[0]) + .10 * math.sin(5 * a + f[1])), y + r * math.cos(v) * math.sin(a) * (1 + .18 * math.sin(3 * a + f[2])), r * .62 * math.sin(v) * (1 + .12 * math.sin(3 * a + f[3]))) for a in [2 * math.pi * j / 11 for j in range(11)]])
        m.malha_grade(P, "rocha", fecha=True)
        if r > .5:
            m.caixa_col(x - r * .7, y - r * .7, -.3, x + r * .7, y + r * .7, r * .5)
    return m


PECAS = {"vale_viaduto": (viaduto, 512), "vale_tunel": (tunel, 1024), "vale_tunel_velho": (tunel_velho, 1024), "vale_estacao": (estacao, 1536), "vale_plataforma": (plataforma, 1024), "vale_oficina": (oficina, 1024),
         "vale_caixa": (caixa_dagua, 256), "vale_passarela": (passarela, 0), "vale_pontilhao": (pontilhao, 512), "vale_loco": (loco, 0), "vale_rodeiro": (rodeiro, 0), "vale_bielas": (bielas, 0), "vale_tender": (tender, 0),
         "vale_vagao": (vagao, 0), "vale_vagao_carga": (vagao_fechado, 0), "vale_vagao_toras": (vagao_toras, 0), "vale_sinal": (sinal, 0), "vale_cruz": (cruz, 0), "vale_cerca": (cerca, 0), "vale_bagagem": (bagagem, 0),
         "vale_feno": (feno, 0), "vale_pedras": (pedras, 0)}
CORES = {"tijolo": (.35, .16, .11), "parede_pedra": (.42, .37, .30), "laje_pedra": (.55, .50, .42), "telha_barro": (.40, .16, .09), "zinco_velho": (.40, .39, .38), "tabua_velha": (.33, .26, .20), "branco": (.85, .83, .78),
         "ferro_verde": (.05, .20, .15), "ferro": (.04, .04, .045), "loco_preto": (.02, .02, .023), "vermelho_trem": (.45, .03, .02), "dourado": (.85, .55, .18), "vagao": (.32, .05, .04), "vagao_creme": (.80, .72, .55),
         "brita": (.32, .30, .27), "carvao": (.02, .02, .02), "ferrugem": (.28, .12, .06), "luz": (1, .75, .4), "vidro": (.3, .4, .45), "janela_vagao": (.7, .5, .25), "pintura": (.05, .25, .20), "casca": (.24, .18, .13),
         "tora": (.62, .45, .28), "cromo": (.7, .7, .7), "madeira": (.32, .18, .09), "ladrilho": (.5, .42, .36), "reboco_int": (.8, .76, .68), "feno": (.6, .47, .2), "rocha": (.35, .33, .30), "concreto": (.42, .42, .40), "metal": (.7, .7, .7)}

if __name__ == "__main__":
    arg = sys.argv[1:]
    pv = arg[arg.index("--previa") + 1] if "--previa" in arg else None
    for n in [a for a in arg if a in PECAS] or list(PECAS):
        limpa()
        f, res = PECAS[n]
        m = f()
        ob = m.objeto(res)
        if res and not pv and "--sem-luz" not in arg:
            assa(m, ob, res, 40, chao=n not in ("vale_viaduto", "vale_pontilhao"))
        obs = [ob] + ([m.obj_colisao()] if m.cf else [])
        exporta(m, obs)
        if pv:
            for o in obs[1:]:
                o.hide_render = True
            for mt in ob.data.materials:
                c = CORES.get(mt.name.split(".")[0])
                b = mt.node_tree.nodes["Principled BSDF"]
                if mt.name.startswith("placas"):
                    t = mt.node_tree.nodes.new("ShaderNodeTexImage")
                    t.image = bpy.data.images.load(f"{AQUI}/../jogo/texturas/vale_placas.webp", check_existing=True)
                    mt.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
                elif c:
                    b.inputs["Base Color"].default_value = (*c, 1)
            V = np.array(m.v)
            lo, hi = V.min(0), V.max(0)
            c = (lo + hi) / 2
            r = max(hi - lo) * .5
            previa(None, f"{pv}/{n}.png", (c[0] + r * 1.5, c[1] - r * 2.2, c[2] + r * .75), tuple(c), res=(800, 560), amostras=10, lente=36, chao=False)
