"""Instrumentos e equipamento de palco. Uso: python arte/instrumentos.py [nome ...] [--previa pasta]"""
import math, sys
import numpy as np
from comum import *
from mathutils.geometry import tessellate_polygon

SUN = [(.52, .10, .02), (.95, .42, .07)]


def curva(pts, n=6):
    """Catmull-Rom fechada."""
    P = np.array(pts, float)
    k = len(P)
    out = []
    for i in range(k):
        a, b, c, d = P[(i - 1) % k], P[i], P[(i + 1) % k], P[(i + 2) % k]
        for j in range(n):
            t = j / n
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def recua(C, d):
    t = np.roll(C, -1, 0) - np.roll(C, 1, 0)
    n = np.stack([t[:, 1], -t[:, 0]], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True).clip(1e-9)
    return C - n * d


def corpo_plano(m, C, y0, y1, r, mat, cor=None, cor_borda=None, frente=None):
    """Chapa com contorno C no plano XZ, de y0 (frente) a y1 (costas), bordas arredondadas de raio r."""
    niv = []
    for k in range(5):
        a = math.pi / 2 * k / 4
        niv.append((r * (1 - math.sin(a)), y0 + r * (1 - math.cos(a))))
    niv += [(r * (1 - math.sin(a)), y1 - r * (1 - math.cos(a))) for a in [math.pi / 2 * (4 - k) / 4 for k in range(5)]]
    G = []
    for d, y in niv:
        q = recua(C, d)
        G.append([(x, y, z) for x, z in q])
    cc = (lambda i, j: (*(cor_borda or cor), 1)) if cor else None
    m.malha_grade([g[::-1] for g in G][::-1], mat, fecha=True, cores=cc)
    ctr = C.mean(0)
    R = np.linalg.norm(C - ctr, axis=1).max()
    for d, y, vira in ((niv[0][0], y0, False), (niv[-1][0], y1, True)):
        # tampas com anéis, para o degradê do verniz
        q = recua(C, d)
        aneis = [ctr + (q - ctr) * f for f in (1.0, .86, .68, .45, .2)]
        P = [[(x, y, z) for x, z in a] for a in aneis]
        n = (0, -1 if not vira else 1, 0)
        fr = [1, .75, .4, .12, 0]
        for i in range(len(P) - 1):
            for j in range(len(q)):
                k = (j + 1) % len(q)
                f = [P[i][j], P[i][k], P[i + 1][k], P[i + 1][j]]
                cs = [fr[i], fr[i], fr[i + 1], fr[i + 1]]
                # orientação: frente olha para -Y
                nn = np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))
                if (nn[1] < 0) == vira:
                    f, cs = f[::-1], cs[::-1]
                mt = mat if vira or not frente else frente
                cor_ = [(*(np.array(cor) * (1 - c) + np.array(cor_borda or cor) * c), 1) for c in cs] if cor else None
                m.face(f, mt, [(a[0], a[2]) for a in f], normais=[n] * 4, cores=cor_)
        f = P[-1] if vira else P[-1]
        nn = np.cross(np.subtract(f[1], f[0]), np.subtract(f[2], f[0]))
        if (nn[1] < 0) == vira:
            f = f[::-1]
        m.face(f, mat, [(a[0], a[2]) for a in f], normais=[n] * len(f), cores=[(*cor, 1)] * len(f) if cor else None)


def _corda_instrumento(nome, baixo):
    m = Malha(nome)
    esc = 1.0 if not baixo else 1.12
    esb = .648 if not baixo else .864
    if baixo:
        C = curva([(-.265, 0), (-.25, .11), (-.16, .165), (-.05, .135), (.03, .125), (.12, .165), (.235, .185), (.262, .150), (.195, .105), (.125, .062), (.115, 0), (.125, -.055), (.175, -.085), (.185, -.125),
                   (.12, -.150), (.03, -.128), (-.06, -.145), (-.16, -.172), (-.25, -.12)])
        cor, borda = (.055, .060, .070), (.012, .013, .016)
    else:
        C = curva([(-.235, 0), (-.225, .105), (-.15, .160), (-.05, .130), (.02, .120), (.10, .150), (.185, .160), (.205, .130), (.150, .092), (.105, .055), (.098, 0), (.105, -.048), (.150, -.075), (.165, -.112),
                   (.10, -.140), (.02, -.120), (-.06, -.135), (-.15, -.165), (-.225, -.11)])
        cor, borda = SUN[1], (.10, .012, .006)
    corpo_plano(m, C, -.022, .022, .011, "verniz", cor, borda)
    ponte = -.13 if not baixo else -.17
    pest = ponte + esb
    # escudo
    E = curva([(-.10, -.085), (-.02, -.075), (.04, -.05), (.09, -.045), (.088, .035), (.05, .075), (-.02, .062), (-.05, .03), (-.10, .0)] if not baixo else
              [(-.12, -.09), (-.02, -.08), (.05, -.05), (.10, -.045), (.10, .035), (.05, .085), (-.03, .07), (-.06, .03), (-.12, 0)], 4)
    corpo_plano(m, E, -.0245, -.0215, .001, "plastico_claro" if not baixo else "plastico_escuro")
    # braço: seção em D, com escala escura e trastes
    n = 14
    G = []
    nc = 9
    for i in range(n + 1):
        t = i / n
        x = .06 + (pest - .06) * t
        w = (.0285 - .0070 * t) * esc
        d = .021 - .002 * t
        G.append([(x, .0 + d * math.sin(math.pi * k / (nc - 1)) - .012, w * math.cos(math.pi * k / (nc - 1))) for k in range(nc)])
    m.malha_grade(G, "bordo")
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        x0, x1 = .06 + (pest - .06) * t0, .06 + (pest - .06) * t1
        w0, w1 = (.0285 - .007 * t0) * esc, (.0285 - .007 * t1) * esc
        m.face([(x0, -.0285, -w0), (x1, -.0285, -w1), (x1, -.0285, w1), (x0, -.0285, w0)], "jacaranda", [(x0, -w0), (x1, -w1), (x1, w1), (x0, w0)])
        for s, a, b in ((-1, w0, w1), (1, w0, w1)):
            q = [(x0, -.012, s * a), (x1, -.012, s * b), (x1, -.0285, s * b), (x0, -.0285, s * a)]
            m.face(q if s < 0 else q[::-1], "jacaranda", [(x0, 0), (x1, 0), (x1, .016), (x0, .016)])
    for k in range(1, 22 if not baixo else 21):
        x = pest - esb * (1 - 2 ** (-k / 12))
        if x < .065:
            break
        t = (x - .06) / (pest - .06)
        w = (.0280 - .007 * t) * esc
        m.caixa(x - .0011, -.0300, -w, x + .0011, -.0284, w, "cromo", mini=True)
        if k in (3, 5, 7, 9, 12, 15, 17, 19):
            xm = x + esb * 2 ** (-k / 12) * .028
            for z in ((0,) if k != 12 else (-.011, .011)):
                m.torno([(.0032, 0), (0, .0006)], "plastico_claro", 8, (0, 0, 0)) if False else m.tubo((xm, -.0284, z), (xm, -.0289, z), .0032, .0030, "plastico_claro", 8, True, mini=True)
    m.caixa(pest - .002, -.0310, -.0215 * esc, pest + .003, -.012, .0215 * esc, "plastico_claro", mini=True)
    # mão com tarraxas
    nt = 6 if not baixo else 4
    cm = .185 if not baixo else .215
    H = curva([(pest, -.021), (pest + .05, -.030), (pest + cm * .75, -.040), (pest + cm, -.022), (pest + cm - .01, .022), (pest + cm * .7, .038), (pest + .035, .034), (pest, .021)], 4)
    corpo_plano(m, H, -.016, -.001, .003, "bordo")
    for i in range(nt):
        x = pest + .038 + (cm - .065) * i / (nt - 1)
        z = .024 - .004 * i / nt
        m.tubo((x, -.016, z - .012), (x, -.030, z - .012), .0048, .0042, "cromo", 10, True, mini=True)
        m.tubo((x, -.006, z), (x, -.006, z + .026), .0032, .0032, "cromo", 8, mini=True)
        with m.em(x, -.006, z + .034):
            m.bloco(0, 0, 0, .020 * esc, .007, .016, "cromo", 4, 10)
        m.bloco(x, .006, z - .008, .018, .014, .022, "cromo", 6, 8)
    # captadores, ponte e botões
    cps = [(.055, 0), (-.015, 0), (-.085, 10)] if not baixo else [(-.02, 0), (-.095, 0)]
    for x, a in cps:
        with m.em(x, -.0255, 0, ry=a):
            m.bloco(0, 0, 0, .020 if not baixo else .028, .012, .078 if not baixo else .095, "plastico_claro" if not baixo else "plastico_escuro", 7, 16)
            for k in range(nt):
                z = (-.026 + .0104 * k) if not baixo else (-.03 + .02 * k)
                m.tubo((0, -.006, z), (0, -.0075, z), .0024, .0022, "cromo", 8, True, mini=True)
    m.bloco(ponte - .012, -.026, 0, .048, .010, .076 if not baixo else .086, "cromo", 8, 16)
    for k in range(nt):
        z = (-.026 + .0104 * k) if not baixo else (-.03 + .02 * k)
        m.caixa(ponte - .010, -.0355, z - .0036, ponte + .006, -.030, z + .0036, "cromo", mini=True)
        z1 = z * .66
        r = (.00055 + .00022 * (nt - k)) * (1.8 if baixo else 1)
        x1 = pest + .038 + (cm - .065) * (nt - 1 - k if False else k) / (nt - 1)
        m.tubo((ponte - .004, -.0362, z), (pest, -.0325, z1), r, r, "corda", 5, mini=True)
        m.tubo((pest, -.0325, z1), (x1, -.026, .012), r, r, "corda", 4, mini=True)
    for x, z in ((-.10, -.095), (-.14, -.105), (-.175, -.105)):
        m.torno([(0, 0), (.0115, 0), (.0100, .012), (.008, .0135), (0, .0135)], "plastico_claro" if not baixo else "cromo", 14) if False else m.tubo((x, -.021, z), (x, -.036, z), .0115, .0100, "plastico_claro" if not baixo else "cromo", 14, True)
    m.tubo((-.055, -.022, -.105), (-.035, -.052, -.103), .0022, .0022, "cromo", 6, True, mini=True)
    if not baixo:  # alavanca
        m.tubo((ponte - .01, -.034, -.034), (ponte + .10, -.062, -.052), .0028, .0028, "cromo", 6, True, mini=True)
    # correia
    P = [(-.235, .012, .0), (-.30, .075, .12), (-.27, .16, .30), (-.10, .215, .46), (.05, .17, .50), (.15, .05, .40), (.205, .015, .155)] if not baixo else [(-.262, .012, 0), (-.32, .075, .12), (-.29, .16, .30), (-.10, .215, .46), (.05, .17, .50), (.18, .05, .40), (.25, .015, .17)]
    m.pontos["correia"] = P
    return m


def guitarra():
    return _corda_instrumento("inst_guitarra", False)


def baixo():
    return _corda_instrumento("inst_baixo", True)


def baqueta():
    m = Malha("inst_baqueta")  # ao longo de +X, começa no punho
    m.pontos["ponta"] = .40
    pr = [(0, 0), (.0062, .002), (.0072, .010), (.0072, .30), (.0042, .382), (.0052, .390), (.0045, .399), (0, .402)]
    with m.em(0, 0, 0, ry=90):
        m.torno(pr, "bordo", 8)
    return m


def microfone():
    m = Malha("inst_microfone")  # cabeça na origem, corpo descendo em -Z
    m.torno([(0, -.235), (.0115, -.235), (.0125, -.225), (.0140, -.12), (.0190, -.052), (.0215, -.046), (.0215, -.040)], "plastico_escuro", 18)
    m.torno([(.0225, -.043), (.0255, -.030), (.0262, -.012), (.0255, .006), (.0215, .020), (.0130, .030), (0, .033)], "tela_metal", 18)
    m.torno([(.0265, -.017), (.0272, -.012), (.0265, -.007)], "cromo", 18)
    return m


def prato(m, x, y, z, r, tomba=(0, 0), haste=True, base=None):
    with m.em(x, y, z, rx=tomba[0], ry=tomba[1]):
        n = 10
        p = [(.012, .020), (.030, .017), (.042, .006), (.055, .0035)] + [(.055 + (r - .055) * i / n, .0035 - .012 * (i / n) ** 1.6) for i in range(1, n + 1)]
        m.torno(p[::-1], "prato", 40)
        m.torno([(a, b - .0012) for a, b in p], "prato", 40)
        m.tubo((0, 0, -.03), (0, 0, .045), .004, .004, "cromo", 8, True, mini=True)
        m.torno([(0, .022), (.012, .022), (.012, .030), (0, .030)], "tecido_preto", 10)
        m.bloco(0, 0, .040, .022, .008, .010, "cromo", 4, 8)
    if haste:
        b = base or (x * 1.02, y * 1.05)
        tripe(m, b[0], b[1], z - .03, (x, y))


def tripe(m, x, y, h, topo=None, r=.011):
    """Pedestal de ferragem cromada: três pernas duplas, tubo telescópico e borboletas."""
    m.tubo((x, y, .10), (x, y, h * .55), r * 1.15, r * 1.15, "cromo", 12)
    m.tubo((x, y, h * .55), (x, y, h * .8), r * .85, r * .85, "cromo", 12)
    m.bloco(x, y, h * .55, r * 3.6, r * 3.6, .030, "cromo", 6, 10)
    m.bloco(x + r * 2.6, y, h * .55, r * 2.2, r * .8, r * 1.6, "cromo", 3, 8)
    t = topo or (x, y)
    m.tubo((x, y, h * .8), (t[0], t[1], h), r * .62, r * .62, "cromo", 10)
    m.bloco(x, y, h * .8, r * 2.6, r * 2.6, .026, "cromo", 6, 10)
    for i in range(3):
        a = 2 * math.pi * i / 3 + .4
        c, s = math.cos(a), math.sin(a)
        for o in (-.007, .007):
            m.tubo((x + c * .015 - s * o, y + s * .015 + c * o, .34), (x + c * .25 - s * o, y + s * .25 + c * o, .012), .0042, .0042, "cromo", 6, mini=True)
            m.tubo((x + c * .012 - s * o, y + s * .012 + c * o, .12), (x + c * .135 - s * o, y + s * .135 + c * o, .165), .0038, .0038, "cromo", 6, mini=True)
        m.bloco(x + c * .255, y + s * .255, .010, .030, .030, .020, "borracha", 5, 8)


def tambor(m, r, h, mat="tambor", aro=.016, afin=8, pele=("pele", "pele")):
    """Casco com esteiras de afinação, aros e peles. Eixo em Z, centro na origem."""
    s = 36
    m.torno([(r, -h / 2), (r, h / 2)], mat, s)
    for sg, pl in ((1, pele[0]), (-1, pele[1])):
        z = sg * h / 2
        pf = [(r + .004, 0), (r + .009, .001), (r + .010, aro), (r + .003, aro + .002), (r - .001, aro * .55), (r - .004, aro * .35)]
        m.torno([(a, z + b) for a, b in pf] if sg > 0 else [(a, z - b) for a, b in pf[::-1]], "cromo", s)
        d = [(r - .003, z + sg * aro * .35), (0, z + sg * aro * .35)]
        m.torno(d if sg > 0 else d[::-1], pl, s)
    for i in range(afin):
        a = 2 * math.pi * (i + .5) / afin
        c, sn = math.cos(a) * (r + .012), math.sin(a) * (r + .012)
        for sg in (1, -1):
            m.tubo((c, sn, sg * h * .16), (c, sn, sg * (h / 2 + aro * .8)), .0028, .0028, "cromo", 6, True, mini=True)
            m.bloco(c, sn, sg * h * .16, .016, .016, min(.045, h * .22), "cromo", 4, 8)


def bateria():
    """Bateria completa. O baterista senta na origem olhando para -Y (a plateia); x positivo é a esquerda dele... no Blender, a direita da tela."""
    m = Malha("inst_bateria")
    # no Godot x é o mesmo; -Y do Blender vira +Z. Posições em (x, y_blender, z)
    # bumbo
    with m.em(-.06, -.80, .30, rx=90):
        tambor(m, .285, .42, "tambor", .020, 10)
        q = [(.268 * math.cos(2 * math.pi * i / 36), .268 * math.sin(2 * math.pi * i / 36), .222) for i in range(36)]
        m.face(q, "pele_bumbo", [(.5 + x / .56, .5 + y / .56) for x, y, _ in q])
    for s in (-1, 1):
        m.tubo((-.06 + s * .25, -.93, .22), (-.06 + s * .42, -1.05, .01), .008, .006, "cromo", 8, True)
        m.bloco(-.06 + s * .42, -1.05, .012, .022, .022, .022, "borracha", 4, 8)
    m.pontos["bumbo"] = [-.06, .30, 1.03]
    # caixa em estante
    with m.em(.17, -.40, .60, rx=6):
        tambor(m, .178, .145, "cromo_escuro", .014, 10)
    tripe(m, .17, -.40, .52)
    for i in range(3):
        a = 2 * math.pi * i / 3 + .9
        m.tubo((.17, -.40, .46), (.17 + .165 * math.cos(a), -.40 + .165 * math.sin(a), .535), .005, .005, "cromo", 6, True, mini=True)
    # tons sobre o bumbo
    for x, r, h in ((.12, .127, .20), (-.24, .152, .22)):
        with m.em(x, -.72, .82, rx=20, ry=6 if x > 0 else -6):
            tambor(m, r, h, "tambor", .013, 6)
        m.tubo((x * .55 - .03, -.80, .58), (x * .55 - .03, -.80, .84), .010, .010, "cromo", 10, True)
        m.tubo((x * .55 - .03, -.80, .82), (x, -.80, .82), .008, .008, "cromo", 8, True)
    # surdo
    with m.em(-.55, -.34, .43, rx=3):
        tambor(m, .203, .37, "tambor", .016, 8)
        for i in range(3):
            a = 2 * math.pi * i / 3 + .2
            c, s = .222 * math.cos(a), .222 * math.sin(a)
            m.tubo((c, s, .06), (c * 1.10, s * 1.10, -.42), .006, .006, "cromo", 8, True)
    # pratos: chimbal, condução, ataques e splash
    prato(m, .46, -.42, .90, .178, (4, -4), True, (.46, -.42))
    with m.em(.46, -.42, .882, rx=180):
        m.torno([(.178, -.0085), (.055, .0035), (.030, .017), (.012, .020)], "prato", 36)
    m.tubo((.46, -.42, .55), (.46, -.42, 1.02), .0035, .0035, "cromo", 6, True, mini=True)
    prato(m, -.66, -.66, 1.06, .254, (16, -14), True, (-.80, -.82))
    prato(m, .56, -.80, 1.34, .203, (18, 12), True, (.74, -.98))
    prato(m, -.36, -1.00, 1.38, .228, (20, -8), True, (-.44, -1.22))
    prato(m, .10, -.98, 1.22, .127, (16, 0), True, (.24, -1.20))
    # banco, um pouco atrás da origem do kit
    with m.em(0, .14, 0):
        m.torno([(0, .44), (.155, .44), (.170, .455), (.172, .490), (.155, .512), (0, .515)], "tecido_preto", 28)
        m.tubo((0, 0, .12), (0, 0, .45), .016, .016, "cromo", 12)
        for i in range(3):
            a = 2 * math.pi * i / 3 + 1.2
            m.tubo((0, 0, .20), (.22 * math.cos(a), .22 * math.sin(a), .01), .009, .009, "cromo", 8, True)
    # pedais
    for x, y in ((-.10, -.44), (.42, -.24)):
        with m.em(x, y, 0):
            m.caixa(-.045, -.15, .0, .045, .15, .012, "cromo_escuro", "z")
            with m.em(0, .13, .015, rx=-14):
                m.caixa(-.040, -.26, 0, .040, 0, .010, "cromo", "z")
            for s in (-1, 1):
                m.tubo((s * .05, -.13, .0), (s * .05, -.13, .17), .007, .007, "cromo", 8, True)
            m.tubo((-.05, -.13, .165), (.05, -.13, .165), .005, .005, "cromo", 8, True)
    m.tubo((-.10, -.57, .165), (-.10, -.60, .32), .004, .004, "cromo", 6, mini=True)
    m.bloco(-.10, -.585, .33, .045, .055, .045, "tecido", 3, 10)
    # tapete
    m.caixa(-1.05, -1.25, 0, 1.05, .42, .012, "tapete", "z")
    # microfones da bateria
    for x, y, z in ((.10, -1.0, .30), (.34, -.62, .74), (-.62, -.66, .72)):
        tripe(m, x + .05 * np.sign(x), y - .18, z * .9, (x, y - .03), .007)
        m.tubo((x, y - .03, z * .9), (x, y + .03, z * .9 - .02), .016, .020, "tela_metal", 12, True)
    return m


def teclado():
    """Dois teclados em suporte de coluna; o músico fica na origem olhando para -Y."""
    m = Malha("inst_teclado")

    def teclas(x0, x1, y, z, oitavas):
        n = oitavas * 7
        w = (x1 - x0) / n
        for i in range(n):
            a = x0 + i * w
            m.caixa(a + .0005, y - .072, z - .008, a + w - .0005, y + .070, z + .002, "tecla_branca", "zxX", mini=True)
            if i % 7 in (0, 1, 3, 4, 5) and i < n - 1:
                m.caixa(a + w * .70, y - .072, z, a + w * 1.30, y + .018, z + .012, "tecla_preta", "z", mini=True)
    for k, (z, y, L, P, H, oit, c) in enumerate(((.92, -.40, 1.32, .33, .105, 7, "cromo_escuro"), (1.10, -.50, .98, .30, .085, 5, "vermelho_palco"))):
        with m.em(0, y, z, rx=0 if k == 0 else 9):
            x0, x1 = -L / 2, L / 2
            m.caixa(x0, -P / 2, -H / 2, x1, P / 2, 0, "plastico_escuro", "Z")
            m.caixa(x0, -P / 2, 0, x1, -P / 2 + P * .52, H / 2, "plastico_escuro", "z")  # painel
            for s, a in ((-1, x0), (1, x1)):
                q = [a - .006, a + .032] if s < 0 else [a - .032, a + .006]
                m.caixa(q[0], -P / 2 - .004, -H / 2 - .003, q[1], P / 2 + .004, H / 2 + .006, "madeira" if k == 0 else c)
            teclas(x0 + .10, x1 - .04, P / 2 - .080, .006, oit)
            m.caixa(-.10, -P / 2 + .03, H / 2, .10, -P / 2 + .095, H / 2 + .003, "tela_acesa", "z")
            for i in range(16):
                xx = x0 + .07 + i * (L / 2 - .22) / 8 if i < 8 else .14 + (i - 8) * (L / 2 - .24) / 8
                m.tubo((xx, -P / 2 + .045, H / 2), (xx, -P / 2 + .045, H / 2 + .014), .0085, .0075, "cromo_escuro", 10, True, mini=True)
                m.caixa(xx - .008, -P / 2 + .085, H / 2, xx + .008, -P / 2 + .100, H / 2 + .005, "led_botao" if i % 5 == 0 else "plastico_claro", "z", mini=True)
            m.tubo((x0 + .055, .03, .004), (x0 + .055, .03, .022), .016, .014, "plastico_claro", 14, True)
    for s in (-1, 1):  # suporte em X duplo
        for y in (-.30, -.52):
            m.tubo((s * .42, y, .02), (-s * .42, y, .86), .013, .013, "ferro", 8, True)
        m.tubo((s * .42, -.18, .015), (s * .42, -.66, .015), .014, .014, "ferro", 8, True)
        m.tubo((s * .42, -.24, .855), (s * .42, -.58, .855), .013, .013, "ferro", 8, True)
        m.tubo((s * .40, -.60, .86), (s * .40, -.62, 1.06), .011, .011, "ferro", 8, True)
        m.tubo((s * .40, -.62, 1.05), (s * .40, -.36, 1.05), .011, .011, "ferro", 8, True)
    m.bloco(.12, -.10, .02, .09, .20, .035, "cromo_escuro", 6, 12)
    return m


def amplificador():
    """Cabeçote valvulado sobre caixa 4x12, com cantoneiras, tela e botões."""
    m = Malha("inst_amplificador")
    W, P, H = .76, .36, .76
    m.caixa(-W / 2, -P / 2, .05, W / 2, P / 2, .05 + H, "courvin", "y")
    m.caixa(-W / 2 + .025, -P / 2 + .012, .075, W / 2 - .025, -P / 2 + .014, .05 + H - .025, "tela_falante", "YxXzZ")
    for (a, b, c, d) in ((-W / 2, .05, W / 2, .075), (-W / 2, .025 + H, W / 2, .05 + H), (-W / 2, .075, -W / 2 + .025, .025 + H), (W / 2 - .025, .075, W / 2, .025 + H)):
        m.caixa(a, -P / 2 - .002, b, c, -P / 2 + .014, d, "courvin", "Y")
    m.caixa(-.09, -P / 2 + .006, .70, .09, -P / 2 + .012, .735, "dourado", "Y", mini=True)
    z = .05 + H
    m.caixa(-W / 2, -P / 2 + .05, z, W / 2, P / 2, z + .25, "courvin", "z")
    m.caixa(-W / 2 + .03, -P / 2 + .043, z + .025, W / 2 - .03, -P / 2 + .05, z + .10, "dourado", "Y")
    for i in range(9):
        x = -W / 2 + .10 + i * .062
        m.tubo((x, -P / 2 + .043, z + .062), (x, -P / 2 + .020, z + .062), .012, .0105, "plastico_escuro", 12, True)
    m.caixa(W / 2 - .10, -P / 2 + .036, z + .045, W / 2 - .06, -P / 2 + .043, z + .08, "led_botao", "Y", mini=True)
    m.caixa(-W / 2 + .03, -P / 2 + .045, z + .115, W / 2 - .03, -P / 2 + .05, z + .225, "tela_falante", "Y")
    m.bloco(0, 0, z + .262, .22, .035, .022, "courvin", 5, 12)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for zz in (.05, z):
                m.bloco(sx * (W / 2 - .014), sy * (P / 2 - .014), zz + (.014 if zz < .1 else -.014), .040, .040, .040, "cromo_escuro", 7, 8)
            m.tubo((sx * (W / 2 - .06), sy * (P / 2 - .06), 0), (sx * (W / 2 - .06), sy * (P / 2 - .06), .05), .022, .022, "borracha", 10, True)
    m.caixa_col(-W / 2, -P / 2, 0, W / 2, P / 2, 1.1)
    return m


def retorno():
    m = Malha("inst_retorno")  # monitor de chão; a tela aponta para trás e para cima (+Y = músico)
    W = .62
    p = [(-.21, 0), (.24, 0), (.24, .10), (.02, .36), (-.21, .36)]
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        tela = i == 2
        q = [(W / 2, a[0], a[1]), (-W / 2, a[0], a[1]), (-W / 2, b[0], b[1]), (W / 2, b[0], b[1])]
        q = q[::-1] if i else q[::-1]
        m.quad(*q, "tela_falante" if tela else "courvin")
    for s in (-1, 1):
        f = [(s * W / 2, y, z) for y, z in p]
        m.face(f if s > 0 else f[::-1], "courvin", [(y, z) for _, y, z in (f if s > 0 else f[::-1])])
        m.bloco(s * (W / 2 + .001), -.05, .20, .012, .14, .05, "plastico_escuro", 5, 10)
    return m


def pedestal():
    """Pedestal de microfone com girafa e microfone; boca do cantor na altura 1,5 m, para +Y."""
    m = Malha("inst_pedestal")
    m.torno([(.145, 0), (.145, .012), (.05, .026), (.02, .034), (0, .034)], "ferro", 28)
    m.tubo((0, 0, .03), (0, 0, .85), .011, .011, "cromo_escuro", 12)
    m.tubo((0, 0, .85), (0, 0, 1.38), .008, .008, "cromo", 12)
    m.bloco(0, 0, .85, .030, .030, .045, "plastico_escuro", 6, 10)
    m.bloco(0, 0, 1.39, .034, .034, .034, "plastico_escuro", 4, 10)
    m.tubo((0, -.10, 1.36), (0, .32, 1.47), .006, .006, "cromo", 8, True)
    with m.em(0, .37, 1.485, rx=-65):
        m.torno([(0, -.20), (.0115, -.20), (.0140, -.12), (.0190, -.052), (.0215, -.040)], "plastico_escuro", 16)
        m.torno([(.0225, -.043), (.0262, -.012), (.0215, .020), (0, .033)], "tela_metal", 16)
    return m


def pedaleira():
    m = Malha("inst_pedaleira")
    m.caixa(-.34, -.16, .02, .34, .16, .05, "courvin", "z")
    cs = ["vermelho_palco", "verniz_azul", "dourado", "plastico_claro", "verniz_verde", "cromo_escuro"]
    for i in range(6):
        x = -.27 + .108 * i
        m.bloco(x, .02, .072, .075, .125, .045, cs[i], 8, 14)
        m.tubo((x, .055, .09), (x, .055, .106), .010, .009, "cromo", 10, True, mini=True)
        for k in (-1, 0, 1):
            m.tubo((x + k * .021, -.018, .09), (x + k * .021, -.018, .105), .0065, .006, "plastico_escuro", 8, True, mini=True)
        m.tubo((x, .015, .0935), (x, .015, .0965), .003, .003, "led_botao", 6, True, mini=True)
    return m


PECAS = {f.__name__: f for f in (guitarra, baixo, baqueta, microfone, bateria, teclado, amplificador, retorno, pedestal, pedaleira)}
VISTA = {"guitarra": ((.35, -1.05, .25), (.2, 0, 0)), "baixo": ((.4, -1.3, .25), (.25, 0, 0)), "baqueta": ((.2, -.5, .1), (.2, 0, 0)), "microfone": ((.1, -.35, .05), (0, 0, -.1)), "bateria": ((1.3, -2.9, 1.7), (0, -.6, .6)),
         "teclado": ((.8, 1.3, 1.9), (0, -.45, .8)), "amplificador": ((.9, -1.7, .9), (0, 0, .5)), "retorno": ((.8, 1.2, .8), (0, 0, .15)), "pedestal": ((.8, 1.2, 1.4), (0, 0, .9)), "pedaleira": ((.3, .6, .5), (0, 0, .05))}

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    pasta = None
    if "--previa" in sys.argv:
        pasta = args.pop()
    for n in args or list(PECAS):
        limpa()
        m = PECAS[n]()
        ob = m.objeto(0)
        if pasta:
            CORES = {"verniz": None, "cromo": (.8, .8, .82, 1, 1), "cromo_escuro": (.2, .2, .22, 1, 1), "prato": (.75, .55, .22, 1, 1), "tambor": (.35, .02, .02, 0, 0), "plastico_escuro": (.02, .02, .02, 0, 0), "courvin": (.02, .02, .022, 0, 0),
                     "bordo": (.65, .42, .22, 0, 0), "jacaranda": (.08, .04, .025, 0, 0), "tela_falante": (.05, .05, .05, 0, 0), "borracha": (.02, .02, .02, 0, 0), "tapete": (.25, .04, .05, 0, 0), "tecla_preta": (.01, .01, .01, 0, 0), "tecido_preto": (.02, .02, .02, 0, 0)}
            for mt in ob.data.materials:
                k = mt.name.split(".")[0]
                bs = mt.node_tree.nodes["Principled BSDF"]
                if CORES.get(k):
                    c = CORES[k]
                    bs.inputs["Base Color"].default_value = (*c[:3], 1)
                    bs.inputs["Metallic"].default_value = c[3]
                    bs.inputs["Roughness"].default_value = .2 if c[4] else .4
                elif k == "verniz":
                    vc = mt.node_tree.nodes.new("ShaderNodeVertexColor")
                    vc.layer_name = "Cor"
                    mt.node_tree.links.new(vc.outputs[0], bs.inputs["Base Color"])
                    bs.inputs["Roughness"].default_value = .15
            a, b = VISTA[n]
            previa(ob, f"{pasta}/{n}.png", a, b, res=(800, 560), amostras=16, lente=50)
        else:
            obs = [ob]
            if m.cf:
                obs.append(m.obj_colisao())
            exporta(m, obs)
