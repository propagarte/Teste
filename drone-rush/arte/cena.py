"""Objetos de cena da vila e do Festival Aurora.
Uso: python cena.py [nome ...] [--previa pasta]"""
import sys
from comum import *
from casas import arco, moldura, grade, vaso

ALBEDO.update({"gente": .4, "bandeira": .5, "lona": .6, "barco": .4, "palco_piso": .06, "aluminio": .55, "caixa_som": .05, "led_cor": .5, "roda": .6, "agua_fonte": .2})


def ponte():
    """Ponte de pedra em três arcos, no eixo Y (norte-sul), 40 m. O drone passa por cima e por baixo."""
    m = Malha("ponte")
    C, L = 40.0, 7.4
    fundo, zt = -5.0, lambda y: .02 + 2.7 * math.cos(math.pi * y / C) ** 2 if abs(y) < C / 2 else .02
    vaos = [(-11.2, 8.4, 4.7), (0, 10.4, 6.1), (11.2, 8.4, 4.7)]
    n = 40
    topo = [(C / 2 - C * i / n, zt(C / 2 - C * i / n) - .02) for i in range(n + 1)]
    cont = [(-C / 2, fundo), (C / 2, fundo)] + topo
    fur = []
    for y, w, h in vaos:
        a = arco(y, fundo + .02, w, h + 1.05, w * .40, 16)
        fur.append(a)
    # faces laterais (duas paredes finas voltadas para fora) e intradorso dos arcos
    for s in (-1, 1):
        with m.em(0, 0, 0, giro=90 if s > 0 else -90):
            q = [(u + C / 2, z) for u, z in (cont if s > 0 else [(-u, z) for u, z in cont][::-1])]
            f2 = [[(u + C / 2, z) for u, z in (f if s > 0 else [(-a, b) for a, b in f][::-1])] for f in fur]
            m.parede((-C / 2, -L / 2), (C / 2, -L / 2), L / 2, q, f2, "parede_pedra", "parede_pedra", "parede_pedra", topo=False)
            with m.em(0, -L / 2, 0):
                for f in fur:
                    g = f if s > 0 else [(-a, b) for a, b in f][::-1]
                    a = min(range(len(g)), key=lambda i: (g[i][1], g[i][0]))
                    moldura(m, g[a:] + g[:a], .42, .07, "laje_pedra", True)
    for i in range(n):  # tabuleiro de calçamento e guarda-corpos
        (y0, z0), (y1, z1) = topo[i + 1], topo[i]
        m.quad((-L / 2 + .45, y0, z0 + .02), (L / 2 - .45, y0, z0 + .02), (L / 2 - .45, y1, z1 + .02), (-L / 2 + .45, y1, z1 + .02), "pedra_rua", origem=(-L / 2, y0), col=True)
        for s in (-1, 1):
            x0, x1 = sorted((s * L / 2, s * (L / 2 - .45)))
            h = .92
            for q in (((x0, y1, z1), (x0, y0, z0), (x0, y0, z0 + h), (x0, y1, z1 + h)), ((x1, y0, z0), (x1, y1, z1), (x1, y1, z1 + h), (x1, y0, z0 + h))):
                m.quad(*q, "parede_pedra", origem=(y0 if q[0][1] < q[1][1] else -y1, 0), col=True)
            m.quad((x0 - .05, y0, z0 + h + .1), (x1 + .05, y0, z0 + h + .1), (x1 + .05, y1, z1 + h + .1), (x0 - .05, y1, z1 + h + .1), "laje_pedra", col=True)
            for xx, d in ((x0 - .05, -1), (x1 + .05, 1)):
                q = [(xx, y0, z0 + h), (xx, y1, z1 + h), (xx, y1, z1 + h + .1), (xx, y0, z0 + h + .1)]
                m.quad(*(q if d > 0 else [q[1], q[0], q[3], q[2]]), "laje_pedra")
    for y in (-5.6, 5.6):  # talha-mares
        for s in (-1, 1):
            a, b, c = (s * L / 2, y - 1.0), (s * (L / 2 + 1.3), y), (s * L / 2, y + 1.0)
            if s < 0:
                a, c = c, a
            for p, q in ((a, b), (b, c)):
                m.quad((*p, fundo), (*q, fundo), (*q, -1.2), (*p, -1.2), "parede_pedra", col=True)
            m.face([(*a, -1.2), (*b, -1.2), (s * L / 2, y, -.5)], "laje_pedra", [(0, 0), (1.6, 0), (.8, 1.5)])
            m.face([(*b, -1.2), (*c, -1.2), (s * L / 2, y, -.5)], "laje_pedra", [(0, 0), (1.6, 0), (.8, 1.5)])
    m.pontos["postes"] = [godot((s * (L / 2 - .22), y, zt(y) + 1.0)) for y in (-17, -5.8, 5.8, 17) for s in (-1, 1)]
    for y, w, h in vaos:
        m.vaos.append({"c": godot((0, y, .15)), "n": [1, 0, 0], "w": w, "h": 4.0})
    return m


def poste(curto=False):
    """Poste colonial de ferro com lampião."""
    m = Malha("poste_curto" if curto else "poste")
    H = 2.1 if curto else 3.7
    if not curto:
        m.torno([(.19, 0), (.19, .10), (.13, .16), (.12, .62), (.15, .68), (.075, .78), (.055, 1.2), (.048, H - .25), (.085, H - .2), (.05, H - .1), (.05, H)], "ferro", 14)
    else:
        m.torno([(.10, 0), (.10, .06), (.05, .14), (.038, H - .25), (.07, H - .2), (.04, H)], "ferro", 12)
    m.torno([(.05, H), (.11, H + .04), (.13, H + .06)], "ferro", 6)
    m.torno([(.115, H + .06), (.185, H + .50)], "vidro_lampiao", 6)
    m.torno([(.0, H + .10), (.05, H + .12), (.065, H + .28), (.03, H + .38), (0, H + .40)], "luz", 10)
    m.torno([(.215, H + .49), (.215, H + .52), (.09, H + .68), (.05, H + .74), (.06, H + .78), (0, H + .90)], "ferro", 6)
    for i in range(6):
        a = 2 * math.pi * i / 6
        m.tubo((.117 * math.cos(a), .117 * math.sin(a), H + .06), (.19 * math.cos(a), .19 * math.sin(a), H + .5), .009, .009, "ferro", 4, mini=True)
    m.caixa_col(-.06, -.06, 0, .06, .06, H)
    m.caixa_col(-.2, -.2, H, .2, .2, H + .8)
    m.pontos["lampada"] = [0, round(H + .28, 2), 0]
    return m


def banco():
    m = Malha("banco")
    for x in (-.72, .72):
        m.tubo((x, -.24, 0), (x, -.20, .42), .022, .02, "ferro", 6, mini=True)
        m.tubo((x, .22, 0), (x, .18, .42), .022, .02, "ferro", 6, mini=True)
        m.tubo((x, .18, .42), (x, .32, .90), .02, .018, "ferro", 6, mini=True)
        m.tubo((x, -.22, .42), (x, .2, .42), .02, .02, "ferro", 6, mini=True)
        m.tubo((x, -.22, .62), (x, .25, .64), .018, .018, "ferro", 6, mini=True)
        m.tubo((x, -.22, .42), (x, -.22, .62), .016, .016, "ferro", 6, mini=True)
    for i in range(5):
        y = -.21 + i * .098
        m.caixa(-.85, y - .04, .435, .85, y + .04, .465, "madeira")
    for i in range(3):
        z = .55 + i * .13
        y = .205 + (z - .42) * .29
        with m.em(0, y, z, rx=-16):
            m.caixa(-.85, -.028, -.045, .85, 0, .045, "madeira")
    m.caixa_col(-.85, -.25, 0, .85, .3, .9)
    return m


def chafariz():
    m = Malha("chafariz")
    m.torno([(3.4, 0), (3.4, .14), (3.05, .15), (3.05, .30), (2.75, .32)], "laje_pedra", 8)
    m.torno([(2.70, .30), (2.70, .85), (2.82, .90), (2.82, 1.02), (2.45, 1.02), (2.42, .5)], "laje_pedra", 32)
    m.torno([(2.44, .84), (.0, .84)][::-1], "agua_fonte", 32)
    m.torno([(.62, .3), (.62, 1.05), (.46, 1.15), (.30, 1.5), (.26, 1.9), (.40, 2.05), (.30, 2.12), (.60, 2.25), (1.22, 2.52), (1.30, 2.62), (1.18, 2.62), (.6, 2.42), (.2, 2.40)], "laje_pedra", 28)
    m.torno([(1.2, 2.56), (0, 2.56)][::-1], "agua_fonte", 28)
    m.torno([(.20, 2.4), (.17, 2.9), (.26, 3.02), (.18, 3.08), (.34, 3.2), (.62, 3.36), (.66, 3.42), (.3, 3.38), (.12, 3.5), (.20, 3.68), (.10, 3.85), (0, 3.98)], "laje_pedra", 22)
    for r, z0, z1 in ((2.8, 0, 1.0), (.7, 1.0, 3.4)):
        for i in range(8):
            a, b = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8
            m.colide([(r * math.cos(a), r * math.sin(a), z0), (r * math.cos(b), r * math.sin(b), z0), (r * math.cos(b), r * math.sin(b), z1), (r * math.cos(a), r * math.sin(a), z1)])
    m.colide([(1.3, -1.3, 2.6), (1.3, 1.3, 2.6), (-1.3, 1.3, 2.6), (-1.3, -1.3, 2.6)])
    m.colide([(2.8, -2.8, 1.0), (2.8, 2.8, 1.0), (-2.8, 2.8, 1.0), (-2.8, -2.8, 1.0)])
    return m


def coreto():
    """Coreto octogonal de ferro e madeira, atravessável."""
    m = Malha("coreto")
    R, z0 = 3.6, .95
    V = lambda r, i, z: (r * math.cos(math.pi / 8 + math.pi / 4 * i), r * math.sin(math.pi / 8 + math.pi / 4 * i), z)
    for i in range(8):
        a, b = V(R + .25, i, 0), V(R + .25, i + 1, 0)
        m.quad(a, b, (*b[:2], z0), (*a[:2], z0), "parede_pedra", col=True)
        m.face([V(R + .32, i, z0), V(R + .32, i + 1, z0), (0, 0, z0)], "madeira", [(0, 0), (2.9, 0), (1.45, 3.6)])
        m.colide([V(R + .32, i, z0), V(R + .32, i + 1, z0), (0, 0, z0)])
        a, b = V(R + .32, i, z0 - .14), V(R + .32, i + 1, z0 - .14)
        m.quad(a, b, (*b[:2], z0), (*a[:2], z0), "laje_pedra")
        c = V(R, i, z0)
        with m.em(c[0], c[1], z0):
            m.torno([(.11, 0), (.11, .12), (.06, .2), (.05, 1.4), (.075, 1.45), (.05, 1.5), (.045, 2.75), (.10, 2.85), (.10, 2.95)], "pintura", 12)
            m.caixa_col(-.06, -.06, 0, .06, .06, 2.95)
        d = V(R, i + 1, z0)
        for k in range(8):  # mão-francesa rendilhada
            for (p, q) in ((c, d), (d, c)):
                u = (Vector(q) - Vector(p)).normalized()
                a0, a1 = math.pi / 2 * k / 8, math.pi / 2 * (k + 1) / 8
                f = lambda a: tuple(Vector(p) + u * (.75 * (1 - math.cos(a))) + Vector((0, 0, 2.15 + .7 * math.sin(a))))
                m.tubo(f(a0), f(a1), .014, .014, "ferro", 5, mini=True)
        if i != 6:  # guarda-corpo, com uma entrada
            for h, r in ((.18, .015), (.92, .028)):
                m.tubo((*c[:2], z0 + h), (*d[:2], z0 + h), r, r, "ferro", 6, mini=True)
            for k in range(1, 15):
                p = Vector(c).lerp(Vector(d), k / 15)
                m.tubo((p.x, p.y, z0 + .18), (p.x, p.y, z0 + .92), .008, .008, "ferro", 4, mini=True)
            m.colide([c, d, (*d[:2], z0 + .95), (*c[:2], z0 + .95)])
        # frechal, forro e cobertura em ogiva
        a, b = V(R + .08, i, z0 + 2.9), V(R + .08, i + 1, z0 + 2.9)
        m.tubo(a, b, .09, .09, "pintura", 6)
        n = 10
        prof = [((R + .75) * (1 - k / n) ** 1.0 + .10 * math.sin(math.pi * k / n) * 3 * (1 - k / n), z0 + 2.80 + 1.9 * (k / n) ** 1.45) for k in range(n + 1)]
        ch = m.carta(3.3, 4.6)
        for k in range(n):
            (r0, h0), (r1, h1) = prof[k], prof[k + 1]
            q = [V(r0, i, h0), V(r0, i + 1, h0), V(r1, i + 1, h1), V(r1, i, h1)]
            w0, w1 = r0 * .765, r1 * .765
            uv = [(-w0 / 2, k * .45), (w0 / 2, k * .45), (w1 / 2, k * .45 + .45), (-w1 / 2, k * .45 + .45)]
            st = [(u + 1.65, v) for u, v in uv]
            if r1 < 1e-6:
                q, uv, st = q[:3], uv[:3], st[:3]
            m.face(q, "zinco", uv, st, ch)
            m.face([(x, y, z - .05) for x, y, z in q][::-1], "branco", uv[::-1], st[::-1], ch)
            m.colide(q)
        a, b = V(R + .75, i, z0 + 2.74), V(R + .75, i + 1, z0 + 2.74)
        m.quad(a, b, (*b[:2], z0 + 2.86), (*a[:2], z0 + 2.86), "pintura")
    m.torno([(.12, z0 + 4.55), (.16, z0 + 4.75), (.05, z0 + 4.95), (.13, z0 + 5.15), (0, z0 + 5.6)], "ferro", 10)
    for i in range(4):
        m.caixa(-1.0, -(R + .3) * .924 - .30 * (4 - i), 0, 1.0, -(R + .2) * .924 - .30 * (3 - i), z0 * (i + 1) / 5, "laje_pedra", "z", col=True)
    m.luzes.append(((0, 0, z0 + 2.7), 90))
    m.torno([(0, z0 + 2.6), (.12, z0 + 2.7), (.12, z0 + 2.8), (0, z0 + 2.9)], "luz", 12)
    m.tubo((0, 0, z0 + 2.88), (0, 0, z0 + 4.4), .012, .012, "ferro", 4, mini=True)
    for i in (0, 2, 4, 6):
        a, b = V(R, i, 0), V(R, i + 1, 0)
        c = godot(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z0 + 1.95))
        n = Vector((c[0], 0, c[2])).normalized()
        m.vaos.append({"c": c, "n": [round(n.x, 3), 0, round(n.z, 3)], "w": 2.6, "h": 1.7})
    return m


def barco(nome="barco", L=6.4, W=1.9, cab=False):
    """Barco de pesca de madeira."""
    m = Malha(nome)
    n, k = 22, 12

    def casco(i, j, inf=0.0):
        t = i / n * 2 - 1
        larg = (W / 2 - inf) * max(0, 1 - abs(t) ** (3.2 if t < 0 else 2.0)) ** .62
        if t < -.98:
            larg = max(larg, .28)
        a = math.pi * j / k
        prof_ = .72 * (1 - .35 * abs(t) ** 2.5) - inf
        alto = .22 + .52 * max(0, t) ** 2.2 + .16 * max(0, -t) ** 2
        x = larg * math.cos(a)
        z = alto - (prof_ + alto * .55) * math.sin(a) ** .72
        return (x, t * L / 2 + (.22 * math.sin(a) * -1 if t > .6 else 0) * (t - .6), z)
    P = [[casco(i, j) for j in range(k + 1)] for i in range(n + 1)]
    m.malha_grade([l[::-1] for l in P], lambda i, j: "barco" if 2 < j < k - 3 else "branco" if j in (1, k - 2, 2, k - 3) else "barco_faixa")
    P2 = [[casco(i, j, .05) for j in range(k + 1)] for i in range(n + 1)]
    m.malha_grade(P2, "madeira")
    for j in (0, k):
        for i in range(n):
            m.tubo(P[i][j], P[i + 1][j], .035, .035, "barco_faixa", 6, mini=True)
    for t in (-.55, -.1, .35):
        w = W / 2 * max(0, 1 - abs(t) ** 2.4) ** .62 - .05
        m.caixa(-w, t * L / 2 - .13, .05, w, t * L / 2 + .13, .09, "madeira")
    for s in (-1, 1):
        m.tubo((s * .35, -L * .28, .16), (s * .55, L * .20, .17), .025, .022, "madeira", 6)
        m.caixa(s * .55 - .07, L * .20, .15, s * .55 + .07, L * .32, .18, "madeira")
    if cab:
        m.caixa(-.55, -L * .30, .1, .55, -L * .08, 1.55, "branco", "z")
        m.caixa(-.72, -L * .34, 1.55, .72, -L * .04, 1.63, "barco_faixa")
        for y, f in ((-L * .08 + .004, 1), (-L * .30 - .004, -1)):
            q = [(.42, y, .85), (-.42, y, .85), (-.42, y, 1.4), (.42, y, 1.4)]
            m.quad(*(q if f > 0 else [q[1], q[0], q[3], q[2]]), "vidro")
        m.tubo((0, L * .05, .1), (0, L * .05, 3.0), .04, .025, "madeira", 6)
    m.caixa_col(-W / 2 * .8, -L / 2 * .9, -.4, W / 2 * .8, L / 2 * .9, .45 if not cab else .5)
    if cab:
        m.caixa_col(-.6, -L * .32, .3, .6, -L * .06, 1.6)
    return m


def cordao():
    """Varal de bandeirinhas de 12 m, no eixo X, caindo ao centro. Cor por vértice."""
    m = Malha("bandeirinhas")
    m.carta(1, 1)
    cor = [(.85, .10, .08), (.96, .72, .06), (.06, .36, .68), (.10, .52, .20), (.92, .92, .88), (.88, .30, .55)]
    f = lambda t: (12 * (t - .5), 0, -.85 * (1 - (2 * t - 1) ** 2))
    N = 40
    for i in range(N):
        a, b = Vector(f(i / N)), Vector(f((i + 1) / N))
        m.tinta = (.1, .1, .1, 1)
        m.tubo(tuple(a), tuple(b), .006, .006, "bandeira", 3, mini=True)
        c = cor[(i * 5) % 6]
        w = (b - a) * .40
        k = (a + b) / 2
        q = [k - w, k + w, k + w + Vector((0, 0, -.30)), k + Vector((0, 0, -.20)), k - w + Vector((0, 0, -.30))]
        cc = [(*c, 0), (*c, 0), (*c, 1), (*c, .7), (*c, 1)]
        t = [tuple(p) for p in q]
        uv = [(0, 0)] * 5
        m.face(t[::-1], "bandeira", uv, uv, 0, [(0, -1, .2)] * 5, cc[::-1])
    return m


# ------------------------------------------------------------------ festival

def trelica(m, a, b, lado=.52, mat="aluminio", passo=1.0, r=.026, col=True):
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    d.normalize()
    u = d.orthogonal().normalized() if abs(d.z) < .9 else Vector((1, 0, 0))
    if abs(d.z) < .9:
        u = d.cross(Vector((0, 0, 1))).normalized()
    w = d.cross(u)
    h = lado / 2
    q = [u * h + w * h, -u * h + w * h, -u * h - w * h, u * h - w * h]
    for p in q:
        m.tubo(tuple(a + p), tuple(b + p), r, r, mat, 5, mini=True)
    n = max(1, round(L / passo))
    for i in range(n):
        c0, c1 = a + d * (L * i / n), a + d * (L * (i + 1) / n)
        for k in range(4):
            p0, p1 = q[k], q[(k + 1) % 4]
            if i % 2:
                p0, p1 = p1, p0
            m.tubo(tuple(c0 + p0), tuple(c1 + p1), r * .55, r * .55, mat, 3, mini=True)
    if col:
        for k in range(4):
            m.colide([tuple(a + q[k]), tuple(a + q[(k + 1) % 4]), tuple(b + q[(k + 1) % 4]), tuple(b + q[k])])


def palco():
    """Palco principal: 30 x 15 m de boca, cobertura a 14 m, telões, PA e posições dos refletores."""
    m = Malha("palco")
    W, P, H, z0 = 30.0, 15.0, 14.0, 1.7
    m.caixa(-W / 2 - 1, -P / 2, 0, W / 2 + 1, P / 2, z0, "palco_piso", "z", col=True)
    m.caixa(-3, -P / 2 - 7, 0, 3, -P / 2, z0 - .02, "palco_piso", "zY", col=True)  # passarela
    for x0, x1 in ((-W / 2 - 1, -3.0), (3.0, W / 2 + 1)):
        m.caixa(x0, -P / 2 - .06, z0 - .12, x1, -P / 2, z0 - .04, "led_cor", "Y")
    for s in (-1, 1):
        m.caixa(s * 3 - .03, -P / 2 - 7, z0 - .12, s * 3 + .03, -P / 2, z0 - .04, "led_cor")
    m.caixa(-3, -P / 2 - 7.06, z0 - .12, 3, -P / 2 - 7, z0 - .04, "led_cor")
    tor = [(sx * (W / 2 + .4), sy) for sx in (-1, 1) for sy in (-P / 2 + .6, P / 2 - .6)]
    for x, y in tor:
        trelica(m, (x, y, 0), (x, y, H + 1.0), .62)
        m.caixa(x - .8, y - .8, 0, x + .8, y + .8, .25, "aluminio", "z")
    ref = []
    for y in (-P / 2 + .6, -1.9, 2.6, P / 2 - .6):
        trelica(m, (-W / 2 - .4, y, H), (W / 2 + .4, y, H), .55)
        if y < 6:
            for i in range(9):
                x = -W / 2 + 2.2 + (W - 4.4) * i / 8
                ref.append(godot((x, y, H - .75)))
    for s in (-1, 1):
        trelica(m, (s * (W / 2 + .4), -P / 2 + .6, H), (s * (W / 2 + .4), P / 2 - .6, H), .55)
    # cobertura em lona
    n = 12
    G = []
    for i in range(n + 1):
        x = -W / 2 - 1.4 + (W + 2.8) * i / n
        G.append([(x, y, H + .55 + 2.4 * math.cos(math.pi * (i / n - .5)) * (1 - .10 * abs(y) / P)) for y in np.linspace(-P / 2 - 1.2, P / 2 + .6, 6)])
    m.malha_grade(G, "lona")
    m.malha_grade([[(a, b, c - .06) for a, b, c in l][::-1] for l in G], "caixa_som")
    for i in range(n):
        m.colide([G[i][0], G[i + 1][0], G[i + 1][-1], G[i][-1]])
    # telões: fundo e laterais (UV 0..1 para o shader de LED)
    def tela(x0, x1, y, z, h, nome="telao"):
        t = [(0, 0), (1, 0), (1, 1), (0, 1)]
        m.face([(x0, y, z), (x1, y, z), (x1, y, z + h), (x0, y, z + h)], nome, t, [(0, 0), (4, 0), (4, 2), (0, 2)], m.carta(4, 2))
        m.caixa(x0 - .12, y + .01, z - .12, x1 + .12, y + .30, z + h + .12, "caixa_som", col=True)
    tela(-11, 11, P / 2 - 1.2, z0 + 1.0, 9.0)
    for s in (-1, 1):
        a, b = sorted((s * (W / 2 + 2.0), s * (W / 2 + 9.5)))
        tela(a, b, -P / 2 + 1.0, 4.0, 9.0, "telao_lateral")
        for x in (a + .3, b - .3):
            trelica(m, (x, -P / 2 + 1.7, 0), (x, -P / 2 + 1.7, 13.6), .5)
        # PA suspenso em curva
        for i in range(12):
            ang = -2 + i * 1.7
            with m.em(s * (W / 2 + 1.35), -P / 2 - .2 - .010 * i * i, 11.8 - i * .52, rx=ang):
                m.caixa(-.62, -.45, -.25, .62, .45, .25, "caixa_som")
                m.caixa(-.56, -.462, -.21, .56, -.45, .21, "ferro", "Y", mini=True)
        m.caixa_col(s * (W / 2 + 1.35) - .62, -P / 2 - 2.0, 5.6, s * (W / 2 + 1.35) + .62, -P / 2 + .4, 12.1)
        for i in range(5):
            x = s * (5.2 + i * 1.9)
            m.caixa(x - .85, -P / 2 - 1.5, 0, x + .85, -P / 2 - .5, 1.15, "caixa_som", "z", col=True)
    # praticável da bateria, amplificadores e monitores
    m.caixa(-2.0, 2.0, z0, 2.0, 5.0, z0 + .7, "palco_piso", "z", col=True)
    m.caixa(-2.0, 1.97, z0 + .5, 2.0, 2.0, z0 + .58, "led_cor", "Y")
    for x in (-7.5, -5.9, 5.9, 7.5):
        m.caixa(x - .4, 3.4, z0, x + .4, 3.95, z0 + 1.25, "caixa_som", "z")
        m.caixa(x - .36, 3.385, z0 + .08, x + .36, 3.4, z0 + .85, "ferro", "Y", mini=True)
    for x in (-6, -2.5, 2.5, 6):
        with m.em(x, -P / 2 + 1.0, z0, rx=28):
            m.caixa(-.35, -.25, 0, .35, .25, .34, "caixa_som")
    # bateria
    with m.em(0, 3.6, z0 + .7):
        with m.em(0, -.35, .36, rx=90):
            m.torno([(0, 0), (.33, 0), (.35, .02), (.35, .42), (.33, .44), (0, .44)], "drone_cor", 26, (0, 0, -.2))
        for x, y, z, r in ((-.32, -.32, .74, .17), (.30, -.32, .74, .17), (-.62, .1, .55, .19), (.70, .05, .42, .23)):
            m.torno([(0, 0), (r, 0), (r, .24), (0, .24)], "drone_cor", 20, (x, y, z - .12))
        for x, y, z in ((-.75, -.35, 1.15), (.78, -.35, 1.2), (-.95, .1, .95), (.35, -.55, 1.3)):
            m.torno([(0, .02), (.06, .015), (.24, 0)], "dourado", 24, (x, y, z))
            m.torno([(0, .015), (.24, -.002)], "dourado", 24, (x, y, z))
            m.tubo((x, y, 0), (x, y, z), .012, .012, "metal", 5, mini=True)
    # teclado e pedestais
    with m.em(4.4, .6, z0):
        m.caixa(-.7, -.2, .92, .7, .2, 1.02, "caixa_som")
        m.caixa(-.66, -.12, 1.02, .66, .12, 1.03, "branco", "z")
        for s in (-1, 1):
            m.tubo((s * .5, 0, 0), (-s * .5, 0, .92), .02, .02, "ferro", 5, mini=True)
    for x, y in ((0, -4.6), (-4.6, -3.6), (4.4, -.05)):
        m.tubo((x, y, z0), (x, y, z0 + 1.5), .012, .012, "metal", 6, mini=True)
        m.torno([(.15, 0), (.14, .02), (0, .03)], "ferro", 14, (x, y, z0))
        m.tubo((x, y, z0 + 1.48), (x, y + .12, z0 + 1.56), .022, .030, "ferro", 8, True, mini=True)
    # grades de contenção
    for x in np.arange(-20, 20.1, 2.0):
        if abs(x) > 4.0:
            grade(m, x - 1, x + 1, -P / 2 - 3.6, 0, 1.15, .22)
    m.pontos["refletores"] = ref
    m.pontos["artistas"] = [godot(p) for p in ((0, -5.0, z0), (-4.6, -4.0, z0), (6.6, -1.2, z0), (4.4, 1.2, z0), (0, 4.4, z0 + .7), (-7.0, .4, z0))]
    m.pontos["laterais"] = [godot((s * (W / 2 + .4), -P / 2 + .4, z)) for s in (-1, 1) for z in (4.5, 8.0, 11.5)]
    m.pontos["piso"] = [godot((x, -P / 2 + .5, z0 + .15)) for x in np.linspace(-13, 13, 9)]
    m.vaos.append({"c": godot((0, -P / 2, 7.5)), "n": [0, 0, 1], "w": 28, "h": 11})
    return m


def roda_gigante():
    m = Malha("roda_gigante")  # parte que gira; eixo em Y
    R = 13.0
    N = 18
    p = lambda r, a, y: (r * math.cos(a), y, r * math.sin(a))
    for y in (-1.1, 1.1):
        for i in range(N * 3):
            a0, a1 = 2 * math.pi * i / (N * 3), 2 * math.pi * (i + 1) / (N * 3)
            m.tubo(p(R, a0, y), p(R, a1, y), .075, .075, "roda", 6, mini=True)
            m.tubo(p(R * .62, a0, y), p(R * .62, a1, y), .045, .045, "roda", 5, mini=True)
            m.tubo(p(R + .02, a0, y * 1.09), p(R + .02, a1, y * 1.09), .05, .05, "led_roda", 5, mini=True)
        for i in range(N):
            a, b = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
            m.tubo(p(.7, a, y * .8), p(R, a, y), .05, .045, "roda", 5, mini=True)
            m.tubo(p(1.4, a, y * 1.02), p(R * .96, a, y * 1.07), .028, .028, "led_roda", 4, mini=True)
            m.tubo(p(R * .62, a, y), p(R, b, y), .03, .03, "roda", 4, mini=True)
            m.tubo(p(R * .62, b, y), p(R, a, y), .03, .03, "roda", 4, mini=True)
    for i in range(N):
        a = 2 * math.pi * i / N
        m.tubo(p(R, a, -1.1), p(R, a, 1.1), .06, .06, "roda", 5, mini=True)
    m.tubo((0, -1.5, 0), (0, 1.5, 0), .55, .55, "roda", 18, True)
    m.pontos["raio"] = R
    m.pontos["gondolas"] = N
    return m


def roda_base():
    m = Malha("roda_base")
    H = 15.0
    for y in (-2.0, 2.0):
        for s in (-1, 1):
            trelica(m, (s * 6.2, y * 1.5, 0), (0, y, H), .6, "roda", 1.3, .05)
        m.torno([(.7, 0), (.7, .3), (0, .3)], "roda", 14, (0, y, H - .15))
    m.caixa(-8, -4.6, 0, 8, 4.6, .55, "aluminio", "z", col=True)
    m.caixa(-8.02, -4.62, .40, 8.02, 4.62, .48, "led_cor", "zZ")
    return m


def gondola():
    m = Malha("gondola")
    m.torno([(0, -2.25), (.55, -2.25), (.92, -2.0), (1.0, -1.45), (.98, -1.40), (.90, -1.42), (.82, -1.95), (0, -2.05)], "drone_cor", 18)
    for i in range(4):
        a = math.pi / 4 + math.pi / 2 * i
        m.tubo((.92 * math.cos(a), .92 * math.sin(a), -1.45), (.80 * math.cos(a), .80 * math.sin(a), -.42), .025, .025, "roda", 5, mini=True)
    m.torno([(1.05, -.45), (.75, -.20), (.10, -.05), (0, .0)], "lona", 18)
    m.torno([(0, -.12), (.72, -.26), (1.03, -.46)], "caixa_som", 18)
    return m


def barraca():
    """Barraca de comida com lona listrada e varal de lâmpadas."""
    m = Malha("barraca")
    W, P, H = 4.0, 3.2, 2.5
    for x in (-W / 2, W / 2):
        for y in (-P / 2, P / 2):
            m.tubo((x, y, 0), (x, y, H), .035, .035, "aluminio", 8)
    n = 16
    for i in range(n):  # quatro águas com listras
        t0, t1 = i / n, (i + 1) / n
        mt = "tecido_vermelho" if i % 2 else "tecido"
        for g, w, d in ((0, W, P), (180, W, P), (90, P, W), (270, P, W)):
            with m.em(0, 0, 0, giro=g):
                w2 = w + .5
                a, b = -w2 / 2 + w2 * t0, -w2 / 2 + w2 * t1
                y = -d / 2 - .25
                m.face([(a, y, H), (b, y, H), (0, 0, H + 1.15)], mt, [(0, 0), (.25, 0), (.12, 2)], [(0, 0), (.25, 0), (.12, 2)], m.carta(.26, 2))
                m.face([(0, 0, H + 1.12), (b, y, H - .02), (a, y, H - .02)], mt, [(0, 0), (.25, 0), (.12, 2)], [(0, 0), (.25, 0), (.12, 2)], m.carta(.26, 2))
                c = (a + b) / 2
                q = [(a, y, H - .24), (c, y, H - .33), (b, y, H - .24), (b, y, H), (a, y, H)]
                uv = [(0, 0), (.12, 0), (.25, 0), (.25, .3), (0, .3)]
                m.face(q, mt, uv)
                m.face(q[::-1], mt, uv[::-1])
    m.caixa(-W / 2 + .1, -P / 2 + .1, 0, W / 2 - .1, -P / 2 + .55, 1.0, "madeira", "z", col=True)
    m.caixa(-W / 2, -P / 2, 1.0, W / 2, -P / 2 + .62, 1.06, "branco")
    m.caixa(-W / 2 + .3, P / 2 - .7, 0, W / 2 - .3, P / 2 - .2, 1.5, "aluminio", "z", col=True)
    for i in range(9):
        x = -W / 2 + W * i / 8
        m.torno([(0, 0), (.035, .02), (.045, .06), (.02, .1)], "luz", 8, (x, -P / 2 - .1, H - .42))
    rng = np.random.default_rng(3)
    for i in range(9):
        vaso_h = rng.uniform(.10, .24)
        with m.em(-W / 2 + .4 + i * .4, -P / 2 + .3, 1.06):
            m.torno([(0, 0), (.05, 0), (.055, vaso_h), (0, vaso_h)], ["dourado", "tecido_vermelho", "vidrado"][i % 3], 10)
    m.luzes.append(((0, -.3, 2.3), 90))
    m.colide([(-W / 2, -P / 2, H), (W / 2, -P / 2, H), (0, 0, H + 1.1)])
    m.colide([(W / 2, -P / 2, H), (W / 2, P / 2, H), (0, 0, H + 1.1)])
    m.colide([(W / 2, P / 2, H), (-W / 2, P / 2, H), (0, 0, H + 1.1)])
    m.colide([(-W / 2, P / 2, H), (-W / 2, -P / 2, H), (0, 0, H + 1.1)])
    return m


def portal():
    """Pórtico de entrada do festival, com letreiro de LED."""
    m = Malha("portal")
    for s in (-1, 1):
        trelica(m, (s * 8, 0, 0), (s * 8, 0, 9.2), .8)
        m.caixa(s * 8 - 1, -1, 0, s * 8 + 1, 1, .5, "caixa_som", "z", col=True)
    trelica(m, (-8, 0, 8.8), (8, 0, 8.8), .8)
    trelica(m, (-8, 0, 6.4), (8, 0, 6.4), .5)
    for s in (-1, 1):
        t = [(0, 0), (1, 0), (1, 1), (0, 1)]
        q = [(-6.6, -.5, 6.5), (6.6, -.5, 6.5), (6.6, -.5, 8.8), (-6.6, -.5, 8.8)] if s > 0 else [(6.6, .5, 6.5), (-6.6, .5, 6.5), (-6.6, .5, 8.8), (6.6, .5, 8.8)]
        m.face(q, "letreiro", t)
    m.caixa(-6.7, -.48, 6.4, 6.7, .48, 8.9, "caixa_som", col=True)
    m.vaos.append({"c": [0, 3.2, 0], "n": [0, 0, 1], "w": 14.6, "h": 6.2})
    return m


def refletor():
    """Moving head: aponta para -Z local do Godot (+Y no Blender)."""
    m = Malha("refletor")
    m.bloco(0, 0, 0, .34, .46, .34, "caixa_som", 5, 16)
    with m.em(0, .22, 0, rx=-90):
        m.torno([(0, .015), (.13, .012), (.15, .03), (.16, 0)][::-1], "led_cor", 20)
    return m


def torre_delay():
    m = Malha("torre_som")
    trelica(m, (0, 0, 0), (0, 0, 11.5), .7)
    m.caixa(-1.4, -1.4, 0, 1.4, 1.4, .3, "aluminio", "z", col=True)
    trelica(m, (-1.4, -.2, 10.8), (1.4, -.2, 10.8), .4)
    for s in (-1, 1):
        for i in range(6):
            with m.em(s * .85, -.75 - .008 * i * i, 10.3 - i * .42, rx=i * 2.2):
                m.caixa(-.5, -.36, -.2, .5, .36, .2, "caixa_som")
    return m


# ------------------------------------------------------------------ gente

PELE = [(.56, .36, .25), (.38, .22, .14), (.68, .47, .35), (.24, .135, .085)]


def pessoa(nome, pose, k):
    """Figura de ~1,72 m. Cor por vértice; alfa 0 marca a roupa tingida por instância."""
    m = Malha(nome)
    m.carta(1, 1)
    pele = PELE[k % 4]
    calca = [(.05, .07, .13), (.03, .03, .035), (.16, .13, .10), (.09, .12, .19)][k % 4]
    cab = [(.03, .02, .015), (.05, .03, .02), (.10, .06, .03), (.02, .02, .02)][k % 4]
    cor = lambda c, a=1: setattr(m, "tinta", (*c, a))

    def capsula(p, q, r0, r1, s=7):
        m.tubo(p, q, r0, r1, "gente", s, mini=True)
        for c, r in ((p, r0), (q, r1)):
            m.torno([(0, -r), (r * .75, -r * .66), (r, 0), (r * .75, r * .66), (0, r)], "gente", s, c)
    # pernas
    for s in (-1, 1):
        a = .06 if pose in ("salto", "danca") else 0
        cor(calca)
        capsula((s * .085, 0, .88), (s * (.10 + a * .5), -.02 - a, .48), .082, .058)
        capsula((s * (.10 + a * .5), -.02 - a, .48), (s * (.105 + a), .03, .10), .056, .040)
        cor((.75, .75, .75) if k % 2 else (.06, .05, .05))
        m.bloco(s * (.107 + a), -.035, .045, .085, .25, .085, "gente", 3.2, 8)
    # tronco
    cor((1, 1, 1), 0)
    P = []
    for z, w, d in ((.84, .30, .20), (.92, .33, .215), (1.06, .29, .195), (1.22, .35, .22), (1.36, .385, .215), (1.44, .30, .17), (1.485, .13, .12)):
        P.append([(w / 2 * math.cos(2 * math.pi * j / 10), d / 2 * math.sin(2 * math.pi * j / 10), z) for j in range(10)])
    m.malha_grade(P, "gente", fecha=True)
    # cabeça
    cor(pele)
    capsula((0, 0, 1.45), (0, -.005, 1.53), .052, .050)
    with m.em(0, -.01, 1.635):
        m.torno([(0, -.125), (.052, -.105), (.076, -.04), (.080, .02), (.070, .075), (0, .115)], "gente", 10)
        m.bloco(0, -.083, -.018, .026, .035, .040, "gente", 2.5, 6)
        cor(cab)
        with m.em(0, .014, .012, rx=-14):
            m.torno([(.086, -.015), (.092, .035), (.076, .090), (.04, .118), (0, .126)], "gente", 10)
        if k % 2:
            m.bloco(0, .062, -.06, .155, .075, .24, "gente", 3, 8)
    # braços
    for s in (-1, 1):
        o = (s * .195, 0, 1.395)
        if pose == "maos_alto":
            c, h = (s * .30, -.05, 1.63), (s * .24, -.10, 1.90)
        elif pose == "salto":
            c, h = ((s * .33, -.10, 1.56), (s * .30, -.18, 1.84)) if s > 0 else ((s * .30, -.10, 1.18), (s * .24, -.30, 1.30))
        elif pose == "celular":
            c, h = (s * .23, -.17, 1.27), (s * .05, -.36, 1.52)
        elif pose == "danca":
            c, h = (s * .34, -.08, 1.24), (s * .30, -.28, 1.42)
        elif pose == "guitarra":
            c, h = ((s * .30, -.02, 1.16), (s * .10, -.24, 1.06)) if s > 0 else ((s * .33, -.12, 1.20), (s * .46, -.30, 1.22))
        else:
            c, h = (s * .235, .02, 1.14), (s * .235, -.06, .88)
        cor((1, 1, 1), 0)
        meio = tuple(Vector(o).lerp(Vector(c), .55))
        capsula(o, meio, .058, .050, 6)
        cor(pele)
        capsula(meio, c, .042, .036, 6)
        capsula(c, h, .036, .026, 6)
        m.bloco(*h, .052, .05, .085, "gente", 2.5, 6)
    if pose == "celular":
        cor((.02, .02, .02))
        m.caixa(-.040, -.395, 1.50, .040, -.387, 1.65, "gente")
        cor((.55, .75, 1.0))
        m.quad((.036, -.386, 1.505), (-.036, -.386, 1.505), (-.036, -.386, 1.645), (.036, -.386, 1.645), "tela_celular")
    if pose == "guitarra":
        cor((.55, .06, .03))
        with m.em(.06, -.17, 1.05, ry=18):
            m.bloco(0, 0, 0, .34, .055, .30, "gente", 2.6, 12)
            cor((.18, .09, .05))
            m.caixa(-.72, -.035, -.022, -.14, -.012, .022, "gente")
            m.caixa(-.86, -.035, -.045, -.72, -.012, .045, "gente")
    return m


GENTE = {f"gente_{p}": (lambda p=p, i=i: pessoa(f"gente_{p}", p, i)) for i, p in enumerate(["maos_alto", "salto", "celular", "danca", "parado", "guitarra"])}
PECAS = {"ponte": (ponte, 1024), "poste": (poste, 0), "poste_curto": (lambda: poste(True), 0), "banco": (banco, 0), "chafariz": (chafariz, 256), "coreto": (coreto, 512),
         "barco": (barco, 0), "barco_cabine": (lambda: barco("barco_cabine", 7.8, 2.3, True), 0), "bandeirinhas": (cordao, 0), "palco": (palco, 0), "roda_gigante": (roda_gigante, 0),
         "roda_base": (roda_base, 0), "gondola": (gondola, 0), "barraca": (barraca, 512), "portal": (portal, 0), "refletor": (refletor, 0), "torre_som": (torre_delay, 0),
         **{k: (v, 0) for k, v in GENTE.items()}}

if __name__ == "__main__":
    arg = sys.argv[1:]
    pv = arg[arg.index("--previa") + 1] if "--previa" in arg else None
    for n in [a for a in arg if a in PECAS] or list(PECAS):
        limpa()
        f, res = PECAS[n]
        m = f()
        ob = m.objeto(res)
        if res and not pv:
            assa(m, ob, res, 48, chao=n != "ponte")
        obs = [ob] + ([m.obj_colisao()] if m.cf else [])
        exporta(m, obs)
        if pv:
            for o in obs[1:]:
                o.hide_render = True
            d = ob.dimensions
            r = max(d) * .5
            c = (0, 0, (max(v[2] for v in m.v) + min(v[2] for v in m.v)) / 2)
            for mt in bpy.data.materials:
                if mt.name == "gente":
                    a = mt.node_tree.nodes.new("ShaderNodeVertexColor")
                    a.layer_name = "Cor"
                    mt.node_tree.links.new(a.outputs[0], mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
            previa(None, f"{pv}/{n}.png", (c[0] + r * 1.7, c[1] - r * 2.6, c[2] + r * .8), c, res=(640, 460), amostras=12, lente=36, chao=False)
