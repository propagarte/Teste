"""Construções do Distrito Neon. Frente em -Y (vira +Z no Godot), metros.
Uso: python neon.py [nomes...] [--previa pasta] [--sem-luz]"""
import sys
from neon_base import *

R = np.random.default_rng(77)


def vao(m, c, n, w, h):
    m.vaos.append({"c": godot(m.P(c)), "n": godot(m.tf[-1].to_3x3() @ Vector(n)), "w": w, "h": h})


def volume(m, x0, y0, z0, x1, y1, z1):
    a, b = godot((x0, y1, z0)), godot((x1, y0, z1))
    m.volumes.append({"min": a, "max": b})


# ---------------------------------------------------------------- elementos
def loja(m, x0, x1, y, h, comodo, sinal=None, fechada=False, toldo=None, icone=None, faixa="placa_fachada", largura_sinal=None):
    """Vão de loja entre duas pilastras: vitrine recuada, soleira, caixilho, faixa do letreiro e toldo."""
    L, rec, zt = x1 - x0, .32, 2.9
    m.caixa(x0, y, zt, x1, y + .35, h, faixa, sem="xXYZ")
    m.quad((x0, y + rec, zt), (x0, y, zt), (x1, y, zt), (x1, y + rec, zt), "placa_fachada")
    m.quad((x0, y, .0), (x0, y + rec, .0), (x0, y + rec, zt), (x0, y, zt), "granito")
    m.quad((x1, y + rec, .0), (x1, y, .0), (x1, y, zt), (x1, y + rec, zt), "granito")
    m.quad((x0, y, .03), (x1, y, .03), (x1, y + rec, .03), (x0, y + rec, .03), "granito")
    if fechada:
        m.quad((x0, y + .16, .03), (x1, y + .16, .03), (x1, y + .16, zt), (x0, y + .16, zt), "porta_enrolar", col=True)
        with m.detalhe():
            m.caixa(x0, y + .08, .03, x0 + .07, y + .18, zt, "aluminio", mini=True)
            m.caixa(x1 - .07, y + .08, .03, x1, y + .18, zt, "aluminio", mini=True)
            m.caixa(x0, y + .02, zt - .28, x1, y + .2, zt, "zinco")
    else:
        m.vitrine(x0, x1, y + rec, .03, zt, comodo)
        px = x1 - 1.05
        with m.detalhe():
            m.caixa(x0, y + rec - .14, .03, px, y + rec, .42, "granito", sem="Y")
            n = max(1, round((px - x0) / 1.5))
            for i in range(n + 1):
                x = x0 + (px - x0) * i / n
                m.caixa(x - .03, y + rec - .07, .42, x + .03, y + rec - .005, zt, "aluminio", sem="Y", mini=True)
            m.caixa(x1 - .06, y + rec - .07, .03, x1, y + rec - .005, zt, "aluminio", sem="Y", mini=True)
            m.caixa(x0, y + rec - .07, 2.28, x1, y + rec - .005, 2.35, "aluminio", sem="Y", mini=True)
            m.caixa(px + .08, y + rec - .12, .95, px + .11, y + rec - .06, 1.45, "cromo", mini=True)
            m.quad((x0 + .2, y + .22, zt - .012), (x0 + .2, y + .12, zt - .012), (x1 - .2, y + .12, zt - .012), (x1 - .2, y + .22, zt - .012), "luz_quente" if comodo in (0, 1, 3, 6) else "luz_fria")
            if L > 3.2:
                m.letreiro("aberto", x0 + .95, y + rec - .06, 2.02, larg=1.0, prof=.03)
    if sinal:
        q = LET[sinal]
        w = largura_sinal or min(L - .15, q["w"], (h - zt - .08) * q["w"] / q["h"] * 1.35)
        m.letreiro(sinal, (x0 + x1) / 2 - (.55 if icone else 0), y, (zt + h) / 2 + .10, larg=w)
        if icone:
            m.letreiro(icone, x1 - .55, y, (zt + h) / 2 + .1, larg=.95)
    if toldo:
        m.tinta = (*toldo, 1)
        a, b, za, zb = y - .02, y - 1.35, 2.98, 2.52
        n = max(2, round(L / .8))
        for i in range(n):  # panos levemente abaulados
            xa, xb = x0 + L * i / n, x0 + L * (i + 1) / n
            m.tinta = (*(toldo if i % 2 == 0 else (.80, .76, .70)), 1)
            m.quad((xa, b, zb), (xb, b, zb), (xb, a, za), (xa, a, za), "toldo")
            m.quad((xb, b, zb - .012), (xa, b, zb - .012), (xa, a, za - .012), (xb, a, za - .012), "toldo")
            m.quad((xa, b - .003, zb - .24), (xb, b - .003, zb - .24), (xb, b - .003, zb), (xa, b - .003, zb), "toldo")
            m.quad((xb, b + .003, zb - .24), (xa, b + .003, zb - .24), (xa, b + .003, zb), (xb, b + .003, zb), "toldo")
        m.tinta = (1, 1, 1, 1)
        m.colide([(x0, b, zb), (x1, b, zb), (x1, a, za), (x0, a, za)])
        with m.detalhe():
            for x in (x0 + .06, x1 - .06):
                m.tubo((x, a, 2.35), (x, b + .05, zb - .03), .018, .018, "aluminio", 5, mini=True)


def ar(m, x, y, z):
    """Condensadora de ar-condicionado na parede do plano y."""
    with m.detalhe():
        m.caixa(x - .42, y - .38, z, x + .42, y - .06, z + .58, "plastico_claro", sem="Y")
        m.tubo((x - .10, y - .395, z + .29), (x - .10, y - .38, z + .29), .24, .24, "plastico_escuro", 14, tampas=True, mini=True)
        for s in (-.34, .34):
            m.caixa(x + s - .02, y - .36, z - .05, x + s + .02, y, z, "ferro", mini=True)
        m.tubo((x + .36, y - .1, z + .1), (x + .36, y - .06, z - 1.2), .018, .018, "plastico_claro", 5, mini=True)


def cano(m, x, y, z0, z1, r=.05, mat="zinco"):
    with m.detalhe():
        m.tubo((x, y - r - .03, z0), (x, y - r - .03, z1), r, r, mat, 8, mini=True)
        for z in np.arange(z0 + .6, z1, 2.4):
            m.caixa(x - r - .03, y - 2 * r - .04, z, x + r + .03, y, z + .05, "ferro", mini=True)


def cabos(m, x0, x1, y, z, n=3):
    with m.detalhe():
        for k in range(n):
            pts = [(x0 + (x1 - x0) * i / 8, y - .05 - .03 * k, z - .05 * k - .22 * math.sin(math.pi * i / 8) * (1 + .3 * k)) for i in range(9)]
            for a, b in zip(pts, pts[1:]):
                m.tubo(a, b, .014, .014, "borracha", 4, mini=True)


def sacada(m, x, y, z, w=2.4, p=1.1, vidro=False):
    m.caixa(x - w / 2, y - p, z - .14, x + w / 2, y, z, "concreto_forma", sem="Y", col=True)
    with m.detalhe():
        if vidro:
            m.caixa(x - w / 2, y - p, z, x + w / 2, y - p + .03, z + .95, "vidro_escuro", mini=True)
        else:
            for i in range(int(w / .16) + 1):
                xx = x - w / 2 + .02 + i * (w - .04) / int(w / .16)
                m.caixa(xx - .009, y - p + .01, z, xx + .009, y - p + .03, z + .95, "ferro", sem="zZ", mini=True)
            for s in (-1, 1):
                for i in range(5):
                    yy = y - p + .05 + i * (p - .1) / 5
                    m.caixa(x + s * (w / 2 - .02) - .009, yy, z, x + s * (w / 2 - .02) + .009, yy + .02, z + .95, "ferro", sem="zZ", mini=True)
    m.caixa(x - w / 2, y - p, z + .95, x + w / 2, y - p + .05, z + 1.0, "ferro", mini=True)
    for s in (-1, 1):
        m.caixa(x + s * w / 2 - (.05 if s > 0 else 0), y - p, z + .95, x + s * w / 2 + (.05 if s < 0 else 0), y, z + 1.0, "ferro", mini=True)
    m.colide([(x - w / 2, y - p, z), (x + w / 2, y - p, z), (x + w / 2, y - p, z + 1), (x - w / 2, y - p, z + 1)])


def cobertura(m, w, d, z, h=.9, agua=1, semente=0, casa=True, torre=False):
    """Platibanda, laje, caixa-d'água, casa de máquinas, condensadoras, antenas."""
    r = np.random.default_rng(semente)
    e = .22
    m.quad((-w / 2, -d / 2, z), (w / 2, -d / 2, z), (w / 2, d / 2, z), (-w / 2, d / 2, z), "concreto")
    for x0, y0, x1, y1, s in ((-w / 2, -d / 2, w / 2, -d / 2 + e, "zxX"), (-w / 2, d / 2 - e, w / 2, d / 2, "zxX"), (-w / 2, -d / 2, -w / 2 + e, d / 2, "zyY"), (w / 2 - e, -d / 2, w / 2, d / 2, "zyY")):
        m.caixa(x0, y0, z, x1, y1, z + h, "concreto_forma", sem=s)
    m.caixa_col(-w / 2, -d / 2, z - .5, w / 2, d / 2, z + h * .5)
    if casa:
        cx, cy = w * .22, d * .20
        m.caixa(cx - 1.8, cy - 1.5, z, cx + 1.8, cy + 1.5, z + 2.7, "concreto_forma", sem="z", col=True)
        m.caixa(cx - 2.0, cy - 1.7, z + 2.7, cx + 2.0, cy + 1.7, z + 2.85, "zinco")
        with m.detalhe():
            m.caixa(cx - .45, cy - 1.54, z, cx + .45, cy - 1.5, z + 2.1, "porta_enrolar")
            m.caixa(cx - .15, cy - 1.62, z + 2.25, cx + .15, cy - 1.5, z + 2.4, "luz_quente", mini=True)
    for k in range(agua):
        cx, cy = -w * .26 + k * 2.4, d * .22
        m.caixa(cx - 1, cy - 1, z, cx + 1, cy + 1, z + .5, "concreto_forma", sem="z")
        m.torno([(.92, 0), (1.12, 1.25), (1.16, 1.3), (1.0, 1.42), (.3, 1.62), (0, 1.64)], "azul_caixa", 20, (cx, cy, z + .5))
        m.caixa_col(cx - .9, cy - .9, z, cx + .9, cy + .9, z + 2)
    for k in range(4 if torre else 2):
        x, y = r.uniform(-w * .36, w * .36), r.uniform(-d * .38, -d * .06)
        a = 1.5 if torre else 1.0
        m.caixa(x - .6 * a, y - .5 * a, z + .15, x + .6 * a, y + .5 * a, z + 1.0 * a, "plastico_claro", sem="z")
        m.tubo((x, y, z + 1.0 * a), (x, y, z + 1.04 * a), .38 * a, .38 * a, "plastico_escuro", 14, tampas=True, mini=True)
    with m.detalhe():
        for k in range(3):
            x, y = r.uniform(-w * .4, w * .4), r.uniform(-d * .4, d * .4)
            H = r.uniform(1.6, 3.2)
            m.tubo((x, y, z), (x, y, z + H), .022, .016, "ferro", 5, mini=True)
            for q in range(4):
                m.tubo((x - .35 + .05 * q, y, z + H - .1 - q * .16), (x + .35 - .05 * q, y, z + H - .1 - q * .16), .009, .009, "aluminio", 4, mini=True)
        m.tubo((w * .36, -d * .3, z), (w * .36, -d * .3, z + .7), .03, .03, "ferro", 6, mini=True)
        with m.em(w * .36, -d * .3 - .05, z + .85, 0, 62):
            m.torno([(.02, 0), (.25, .05), (.45, .16)], "plastico_claro", 16)


def predio(nome, w, d, pisos, lojas, tipo, seed, saliente=(), lado_tipo="tijolo", pilastra="granito", sacadas=(), ars=6, h0=3.75, pe=3.2, topo=None, neon=None, recuo=0):
    """Prédio baixo com comércio no térreo. lojas = [(comodo, letreiro, fechada, cor do toldo, ícone)]"""
    m = Peca(nome)
    r = np.random.default_rng(seed)
    H = h0 + pe * (pisos - 1)
    fy = -d / 2
    n = len(lojas)
    pl = .32
    vao_l = (w - pl) / n
    for i in range(n + 1):
        x = -w / 2 + i * vao_l
        m.caixa(x, fy - .06, 0, x + pl, fy + .5, h0, pilastra, sem="zY")
    for i, (com, sinal, fech, tol, ico) in enumerate(lojas):
        loja(m, -w / 2 + pl + i * vao_l, -w / 2 + (i + 1) * vao_l, fy, h0, com, sinal, fech, tol, ico)
    m.caixa(-w / 2 - .02, fy - .16, h0, w / 2 + .02, fy, h0 + .22, "concreto_forma", sem="Y")
    m.fachada(-w / 2, w / 2, fy, h0 + .0, H, tipo)
    for lado, a, b, p in (("Y", -w / 2, w / 2, d / 2), ("x", -d / 2, d / 2, -w / 2), ("X", -d / 2, d / 2, w / 2)):
        m.fachada(a, b, p, 0, H, lado_tipo, lado=lado)
    m.caixa_col(-w / 2, fy + .3, 0, w / 2, d / 2, H)
    cobertura(m, w, d, H, semente=seed, agua=1 + (w > 14))
    for (x, z, wv) in sacadas:
        sacada(m, x, fy, h0 + pe * z, wv)
    for (s, x, z, alt) in saliente:
        m.saliente(s, x, fy, z, alt)
    for k in range(ars):
        x = r.uniform(-w / 2 + .8, w / 2 - .8)
        p = r.integers(1, pisos) if pisos > 1 else 1
        if not any(abs(x - q[0]) < q[2] / 2 + .5 for q in sacadas):
            ar(m, x, fy, h0 + pe * p - 1.0 - .0)
    for k in range(2):
        cano(m, (-1) ** k * (w / 2 - .18), fy, h0 + .2, H)
    cabos(m, -w / 2, w / 2, fy - .02, h0 + .55)
    if neon:
        m.neon([(-w / 2 + .1, fy - .06, H + .75), (w / 2 - .1, fy - .06, H + .75)], neon)
    for k in range(3):  # fundos: condensadoras e tubulação
        with m.em(r.uniform(-w * .35, w * .35), d / 2, 0, 180):
            ar(m, 0, 0, h0 + r.integers(0, max(1, pisos - 1)) * pe + .4)
    return m


VM, AZ, VD, AM, PT, VN = (.52, .05, .05), (.06, .16, .42), (.05, .28, .16), (.75, .42, .05), (.05, .05, .06), (.38, .04, .10)


def neon_loja_a():
    return predio("neon_loja_a", 12, 12, 4, [(1, "ramen", False, VM, None), (7, "farmacia", False, None, "i_cruz"), (2, "banca", True, None, None)], "pastilha", 1,
                  saliente=[("v_ramen", -5.2, 8.0, None), ("i_tigela", 5.0, 5.6, 1.6)], sacadas=[(-1.8, 1, 2.6), (-1.8, 2, 2.6), (2.6, 1, 2.6), (2.6, 2, 2.6)], ars=3, neon=ROSA)


def neon_loja_b():
    m = predio("neon_loja_b", 16, 12, 3, [(0, "boteco", False, PT, None), (6, "barbearia", False, None, None), (3, "sebo", False, VD, None), (5, "lavanderia", False, None, None)], "tijolo", 2,
               saliente=[("v_bar", -7.2, 7.4, None), ("v_livros", 1.6, 8.2, 4.8)], ars=6, neon=CIANO)
    m.anuncio(5, 5.0, -6.0, 12.6, 5.6, 2.8)
    for x in (2.6, 7.4):
        m.caixa(x - .08, -5.95, 10, x + .08, -5.6, 14.0, "ferro", mini=True)
    return m


def neon_loja_c():
    return predio("neon_loja_c", 10, 12, 6, [(4, "fliperama", False, None, None), (0, "karaoke", False, None, None)], "residencial", 3,
                  saliente=[("v_karaoke", 4.2, 10.5, None), ("v_jogos", -4.4, 12.0, None)], sacadas=[(-1.6, k, 2.2) for k in (2, 4)] + [(1.4, k, 2.2) for k in (1, 3, 5)], ars=4, neon=ROXO)


def neon_loja_d():
    m = predio("neon_loja_d", 20, 13, 5, [(1, "lanches", False, AM, None), (2, "padaria", False, VN, None), (7, "otica", False, None, None), (5, "chaveiro", True, None, None), (3, "discos", False, None, "i_nota")], "hotel", 4,
               saliente=[("v_hotel", -9.2, 9.5, None), ("i_coracao", 9.2, 6.0, 1.7)], ars=4, neon=AMBAR)
    m.letreiro("miragem", 0, -6.5, 13.2, larg=7.6)
    m.neon([(-4.6, -6.62, 12.0), (-4.6, -6.62, 14.5), (4.6, -6.62, 14.5), (4.6, -6.62, 12.0)], ROSA)
    return m


# ---------------------------------------------------------------- torres
def base_torre(m, w, d, h, lojas, frente_neon):
    """Embasamento de granito com lojas em toda a volta (frente e laterais)."""
    for giro, L, P in ((0, w, d), (90, d, w), (180, w, d), (-90, d, w)):
        with m.em(0, 0, 0, giro):
            n = max(2, round(L / 5.6))
            pl = .5
            v = (L - pl) / n
            for i in range(n + 1):
                x = -L / 2 + i * v
                m.caixa(x, -P / 2 - .12, 0, x + pl, -P / 2 + .5, h, "granito", sem="zY")
            for i in range(n):
                com, sinal, fech, tol, ico = lojas[(i + (giro // 90) * 2) % len(lojas)] if giro in (0, 180) else (*lojas[(i * 2 + giro // 90) % len(lojas)][:2], (i + giro // 90) % 2 == 1, None, None)
                loja(m, -L / 2 + pl + i * v, -L / 2 + (i + 1) * v, -P / 2, h - .4, com, sinal, fech, tol, ico, faixa="granito")
            m.caixa(-L / 2 - .15, -P / 2 - .30, h - .4, L / 2 + .15, -P / 2 + .4, h, "placa_fachada", sem="Y")
            m.barra_led(-L / 2 - .1, -P / 2 - .325, h - .24, L / 2 + .1, -P / 2 - .30, h - .18, frente_neon)
    m.caixa_col(-w / 2, -d / 2, 0, w / 2, d / 2, h)


def neon_torre_a():
    m = Peca("neon_torre_a")
    w, d = 22, 22
    base_torre(m, w, d, 5.0, [(2, "eletronica", False, None, None), (6, "relogios", False, None, None), (3, "sebo", False, None, None), (7, "flores", False, VD, None)], CIANO)
    m.torre(20, 20, 5.0, 58, "escritorio")
    m.quad((-11, -11, 5), (11, -11, 5), (11, 11, 5), (-11, 11, 5), "concreto")
    m.caixa_col(-10, -10, 0, 10, 10, 58)
    for s in (-1, 1):  # nervuras de canto com luz
        for t in (-1, 1):
            m.caixa(s * 10 - .45, t * 10 - .45, 5, s * 10 + .45, t * 10 + .45, 60.5, "placa_fachada", sem="z", mini=True)
        m.barra_led(s * 10 - .05, -10.52, 5.4, s * 10 + .05, -10.45, 60.2, CIANO)
        m.barra_led(s * 10 - .05, 10.45, 5.4, s * 10 + .05, 10.52, 60.2, CIANO)
    cobertura(m, 20, 20, 58, 2.0, semente=11, torre=True, agua=2)
    m.anuncio(0, 0, -10.0, 16.5, 14, 7.0)
    m.anuncio(3, 0, -10.0, 26.2, 14, 7.0)
    with m.em(0, 0, 0, 90):
        m.anuncio(2, 0, -10.0, 18, 12, 6.0)
    with m.em(0, 0, 0, -90):
        m.saliente("v_teatro", -7, -10, 14, 9.0)
        m.letreiro("eclipse", 3, -10.05, 9.0, larg=9)
    m.tubo((0, 0, 58), (0, 0, 67), .16, .05, "ferro", 6, mini=True)
    m.caixa(-.12, -.12, 67, .12, .12, 67.24, "luz_vermelha", mini=True)
    return m


def neon_torre_b():
    m = Peca("neon_torre_b")
    w, d = 26, 22
    base_torre(m, w, d, 4.6, [(5, "lavanderia", False, None, None), (0, "pizza", False, VM, None), (1, "sushi", False, PT, None), (6, "tatuagem", False, None, None), (4, "fliperama", False, None, None)], ROSA)
    m.quad((-13, -11, 4.6), (13, -11, 4.6), (13, 11, 4.6), (-13, 11, 4.6), "concreto")
    for x0, x1, h in ((-12.4, -.6, 46), (.6, 12.4, 39)):  # duas lâminas residenciais
        for lado, a, b, p in (("y", x0, x1, -9.5), ("Y", x0, x1, 9.5), ("x", -9.5, 9.5, x0), ("X", -9.5, 9.5, x1)):
            m.fachada(a, b, p, 4.6, h, "residencial", lado=lado, du=abs(x0) * 7)
        m.caixa_col(x0, -9.5, 0, x1, 9.5, h)
        cx = (x0 + x1) / 2
        with m.em(cx, 0, 0):
            cobertura(m, x1 - x0, 19, h, 1.0, semente=int(h), agua=2)
        for k in range(1, int((h - 5) / 3)):
            for s in (-1, 1):
                if (k + (s > 0)) % 2:
                    sacada(m, cx + s * 2.7, -9.5, 4.6 + 3.0 * k + .5, 3.2, 1.2, True)
                with m.em(cx, 0, 0, 180):
                    if (k + (s > 0)) % 3 == 0:
                        sacada(m, s * 2.7, -9.5, 4.6 + 3.0 * k + .5, 3.2, 1.2, True)
        for k in range(9):
            ar(m, cx + R.uniform(-.5, .5), -9.5, 7.0 + k * 3.0)
    for k in range(3):  # passarelas de serviço entre as lâminas
        z = 12 + k * 9
        m.caixa(-.6, -2, z, .6, 2, z + .2, "chapa_xadrez", sem="xX", col=True)
    m.barra_led(-.12, -9.3, 5, .12, -9.2, 38, ROSA)
    m.saliente("v_hotel", -11.6, -9.5, 13, 9.5)
    m.saliente("v_drogaria", 11.6, -9.5, 12, 8.4)
    m.anuncio(5, 6.4, -9.5, 34.4, 10, 5.0)
    with m.em(0, 0, 0, 90):
        m.letreiro("karaoke", 0, -12.45, 9.4, larg=9)
        m.anuncio(4, 0, -12.4, 15.5, 12, 6)
    with m.em(0, 0, 0, -90):
        m.saliente("v_pizza", 6, -12.4, 11, 7.4)
        m.saliente("v_cinema", -6, -12.4, 13, 9.0)
    return m


def neon_torre_c():
    """Torre alta de vidro, com três recuos e coroa luminosa."""
    m = Peca("neon_torre_c")
    base_torre(m, 24, 24, 5.4, [(7, "farmacia", False, None, "i_cruz"), (3, "cafe", False, VN, "i_xicara"), (2, "pet", False, None, None), (6, "otica", False, None, None)], ROXO)
    m.quad((-12, -12, 5.4), (12, -12, 5.4), (12, 12, 5.4), (-12, 12, 5.4), "concreto")
    z = 5.4
    for L, h in ((21, 30), (17.5, 52), (14, 70)):
        m.torre(L, L, z, h, "vidro")
        m.caixa_col(-L / 2, -L / 2, z - 1, L / 2, L / 2, h)
        m.quad((-L / 2, -L / 2, h), (L / 2, -L / 2, h), (L / 2, L / 2, h), (-L / 2, L / 2, h), "concreto")
        for giro in (0, 90, 180, 270):
            with m.em(0, 0, 0, giro):
                m.caixa(-L / 2 - .1, -L / 2 - .1, h - .15, L / 2 + .1, -L / 2 + .25, h + .9, "placa_fachada", sem="z")
                m.barra_led(-L / 2 - .1, -L / 2 - .13, h + .55, L / 2 + .1, -L / 2 - .1, h + .66, ROXO if h < 70 else CIANO)
                m.barra_led(-L / 2 - .06, -L / 2 - .06, z, -L / 2 + .06, -L / 2 + .06, h, ROXO)
        z = h
    for k in range(3):  # coroa
        e = 5.4 - k * 1.2
        m.neon([(e * math.cos(a), e * math.sin(a), 71.6 + k * 1.1) for a in np.linspace(0, 2 * math.pi, 33)], CIANO if k % 2 == 0 else ROSA, .07, 5)
    for i in range(8):
        a = 2 * math.pi * i / 8
        m.tubo((5.4 * math.cos(a), 5.4 * math.sin(a), 70), (2.6 * math.cos(a), 2.6 * math.sin(a), 75), .09, .06, "aluminio", 6, mini=True)
    m.tubo((0, 0, 70), (0, 0, 86), .22, .05, "ferro", 6, mini=True)
    m.caixa(-.14, -.14, 86, .14, .14, 86.28, "luz_vermelha", mini=True)
    m.anuncio(1, 0, -10.5, 14.5, 15, 7.5)
    m.letreiro("i_drone", 0, -10.52, 23.5, larg=6)
    with m.em(0, 0, 0, 90):
        m.anuncio(4, 0, -10.5, 15, 14, 7.0)
    with m.em(0, 0, 0, -90):
        m.anuncio(3, 0, -10.5, 15, 14, 7.0)
        m.letreiro("i_saturno", 0, -10.52, 24, larg=6)
    with m.em(0, 0, 0, 180):
        m.saliente("v_livros", -6, -10.5, 12, 8.0)
        m.letreiro("i_lua", 2, -10.52, 14, larg=7)
    return m


def neon_atrio():
    """Torre com átrio vazado de 22 m: entra-se pela frente e sai-se pelos fundos."""
    m = Peca("neon_atrio")
    W, D, V, HV = 40, 36, 14, 22  # vão central
    for s in (-1, 1):
        x0, x1 = (V / 2, W / 2) if s > 0 else (-W / 2, -V / 2)
        com = [(2, "eletronica", False, None, None), (6, "relogios", False, None, None)] if s > 0 else [(7, "flores", False, VD, None), (3, "cafe", False, VN, "i_xicara")]
        for giro in (0, 180):
            with m.em(0, 0, 0, giro):
                a, b = (x0, x1) if giro == 0 else (-x1, -x0)
                n, pl = 2, .6
                v = (b - a - pl) / n
                for i in range(n + 1):
                    m.caixa(a + i * v, -D / 2 - .1, 0, a + i * v + pl, -D / 2 + .5, 5, "granito", sem="zY")
                for i in range(n):
                    c = com[(i + (giro > 0)) % 2]
                    loja(m, a + pl + i * v, a + (i + 1) * v, -D / 2, 4.6, *c, faixa="granito")
                m.caixa(a, -D / 2 - .3, 4.6, b, -D / 2 + .4, 5, "placa_fachada", sem="Y")
                m.barra_led(a, -D / 2 - .32, 4.76, b, -D / 2 - .30, 4.84, CIANO)
        m.fachada(-D / 2, D / 2, s * W / 2, 0, 24, "concreto", lado="X" if s > 0 else "x")
        m.fachada(x0, x1, -D / 2, 5, 24, "vidro")
        m.fachada(x0, x1, D / 2, 5, 24, "vidro", lado="Y")
        # parede interna do átrio: três galerias com guarda-corpo e lojas
        xi = s * V / 2
        for k in range(4):
            z = k * 5.4
            with m.em(xi, 0, z, -90 * s):  # frente local virada para o vão
                for i in range(6):
                    a = -D / 2 + .3 + i * (D - .6) / 6
                    b = a + (D - .6) / 6 - .4
                    m.vitrine(a, b, 1.6, .05, 3.6, (i * 3 + k * 2 + (s > 0)) % 8)
                    m.caixa(b, 1.1, 0, b + .4, 1.7, 4.0, "granito", sem="zZY")
                    nm = ["discos", "sushi", "pizza", "cafe", "flores", "relogios", "banca", "pet", "otica", "chaveiro"][(i + k * 3 + (s > 0) * 5) % 10]
                    m.letreiro(nm, (a + b) / 2, 1.55, 4.3, larg=3.0)
                m.caixa(-D / 2, 1.6, 3.6, D / 2, 1.7, 5.4, "placa_fachada", sem="zZYxX")
                if k:
                    m.caixa(-D / 2, 0, -.35, D / 2, 1.7, 0, "concreto_forma", sem="Y", col=True)
                    m.barra_led(-D / 2, -.03, -.22, D / 2, 0, -.14, ROSA if k % 2 else CIANO)
                    m.caixa(-D / 2, .02, 0, D / 2, .05, 1.0, "vidro_escuro", mini=True)
                    m.caixa(-D / 2, .0, 1.0, D / 2, .07, 1.06, "cromo", mini=True)
                    m.colide([(-D / 2, .03, 0), (D / 2, .03, 0), (D / 2, .03, 1.06), (-D / 2, .03, 1.06)])
                m.colide([(-D / 2, 1.6, 0), (D / 2, 1.6, 0), (D / 2, 1.6, 5.4), (-D / 2, 1.6, 5.4)])
        for yy in (-1, 1):
            m.quad(*[(xi + s * 1.7, yy * D / 2, 0), (xi, yy * D / 2, 0), (xi, yy * D / 2, 24), (xi + s * 1.7, yy * D / 2, 24)][::(1 if s * yy > 0 else -1)], "granito")
            m.barra_led(xi - .06, yy * (D / 2 + .02) - .05, 0, xi + .06, yy * (D / 2 + .02) + .05, HV, CIANO)
        m.caixa_col(min(xi + s * 1.6, s * W / 2), -D / 2, 0, max(xi + s * 1.6, s * W / 2), D / 2, 24)
    # teto do átrio: forro luminoso
    m.quad((-V / 2, D / 2, HV), (V / 2, D / 2, HV), (V / 2, -D / 2, HV), (-V / 2, -D / 2, HV), "placa_fachada", col=True)
    for y in np.arange(-15, 16, 5.0):
        m.barra_led(-V / 2 + .8, y - .06, HV - .08, V / 2 - .8, y + .06, HV - .02, (.55, .75, 1))
    for yy in (-1, 1):
        m.caixa(-V / 2, yy * D / 2 - (.3 if yy < 0 else 0), HV, V / 2, yy * D / 2 + (.3 if yy > 0 else 0), 24.2, "granito")
        with m.em(0, 0, 0, 0 if yy < 0 else 180):
            m.letreiro("torre", 0, -D / 2 - .3, 23.1, larg=9.6)
    # escultura de anéis no centro (o drone passa por dentro ou ao lado)
    for k in range(4):
        z = 9 + k * 2.6
        m.neon([(3.0 * math.cos(a), 3.0 * math.sin(a), z + .8 * math.sin(a * 1 + k)) for a in np.linspace(0, 2 * math.pi, 41)], (ROSA, CIANO, ROXO, AMBAR)[k], .055, 6)
        for a in (0.5, 2.6, 4.7):
            m.tubo((3 * math.cos(a), 3 * math.sin(a), z + .8 * math.sin(a + k)), (3 * math.cos(a), 3 * math.sin(a), HV), .008, .008, "aluminio", 3, mini=True)
    # canteiros
    for s in (-1, 1):
        m.caixa(s * 4.2 - .8, -8, 0, s * 4.2 + .8, 8, .55, "granito", sem="z", col=True)
        m.quad((s * 4.2 - .7, -7.9, .56), (s * 4.2 + .7, -7.9, .56), (s * 4.2 + .7, 7.9, .56), (s * 4.2 - .7, 7.9, .56), "terra_vaso")
        m.barra_led(s * 4.2 - .82, -8.02, .04, s * 4.2 + .82, 8.02, .08, CIANO)
    # corpo da torre acima
    m.quad((-W / 2, -D / 2, 24), (W / 2, -D / 2, 24), (W / 2, D / 2, 24), (-W / 2, D / 2, 24), "concreto")
    m.caixa_col(-W / 2, -D / 2, 22.2, W / 2, D / 2, 24.6)
    for s in (-1, 1):
        x = s * 11.5
        for lado, a, b, p in (("y", x - 7, x + 7, -14), ("Y", x - 7, x + 7, 14), ("x", -14, 14, x - 7), ("X", -14, 14, x + 7)):
            m.fachada(a, b, p, 24, 66 if s < 0 else 56, "vidro", lado=lado, du=50 * s + 60)
        h = 66 if s < 0 else 56
        m.caixa_col(x - 7, -14, 24, x + 7, 14, h)
        with m.em(x, 0, 0):
            cobertura(m, 14, 28, h, 1.6, semente=31 + s, torre=True, agua=0)
        for a in (-7, 7):
            m.barra_led(x + a - .07, -14.07, 24, x + a + .07, -13.93, h + 1.5, CIANO)
            m.barra_led(x + a - .07, 13.93, 24, x + a + .07, 14.07, h + 1.5, CIANO)
    m.anuncio(1, -11.5, -14, 33, 12, 6)
    m.anuncio(0, 11.5, -14, 33, 12, 6)
    m.caixa(-4.5, -3, 48, 4.5, 3, 51.5, "placa_fachada", col=True)  # ponte entre as lâminas
    m.barra_led(-4.5, -3.03, 49.6, 4.5, -3.0, 49.9, ROSA)
    vao(m, (0, -D / 2, HV / 2), (0, -1, 0), V, HV)
    vao(m, (0, D / 2, HV / 2), (0, 1, 0), V, HV)
    volume(m, -V / 2, -D / 2, 0, V / 2, D / 2, HV)
    return m


def neon_galeria():
    """Galeria comercial que atravessa o quarteirão: corredor de 7 m com lojas e forro de letreiros."""
    m = Peca("neon_galeria")
    W, D, V, HV = 20, 40, 7.0, 5.6
    H = 20
    for giro in (0, 180):
        with m.em(0, 0, 0, giro):
            for s in (-1, 1):
                a, b = (V / 2, W / 2) if s > 0 else (-W / 2, -V / 2)
                m.caixa(a, -D / 2 - .06, 0, a + .4, -D / 2 + .5, HV + .4, "granito", sem="zY")
                m.caixa(b - .4, -D / 2 - .06, 0, b, -D / 2 + .5, HV + .4, "granito", sem="zY")
                loja(m, a + .4, b - .4, -D / 2, 4.4, (4 if s > 0 else 1) if giro == 0 else (3 if s > 0 else 0), ("fliperama" if s > 0 else "ramen") if giro == 0 else ("sebo" if s > 0 else "boteco"), False, None if s > 0 else VM)
                m.caixa(a + .4, -D / 2, 4.4, b - .4, -D / 2 + .4, HV + .4, "placa_fachada", sem="YxX")
            m.caixa(-W / 2, -D / 2 - .1, HV + .4, W / 2, -D / 2 + .3, HV + 2.6, "placa_fachada", sem="Y")
            m.caixa(-V / 2, -D / 2, HV, V / 2, -D / 2 + .3, HV + .4, "granito", sem="Y")
            m.letreiro("galeria", 0, -D / 2 - .1, HV + 1.5, larg=9.2)
            m.neon([(-V / 2 - .1, -D / 2 - .12, 0), (-V / 2 - .1, -D / 2 - .12, HV + .15), (V / 2 + .1, -D / 2 - .12, HV + .15), (V / 2 + .1, -D / 2 - .12, 0)], ROSA, .04)
            m.neon([(-V / 2 - .28, -D / 2 - .12, 0), (-V / 2 - .28, -D / 2 - .12, HV + .32), (V / 2 + .28, -D / 2 - .12, HV + .32), (V / 2 + .28, -D / 2 - .12, 0)], CIANO, .03)
            m.fachada(-W / 2, W / 2, -D / 2, HV + 2.6, H, "tijolo")
            m.saliente("v_jogos", 9.0, -D / 2, 13, 6.5)
            for x in (-6, -1.5, 3, 6.5):
                ar(m, x, -D / 2, 11.2 if x < 0 else 14.4)
    for s in (-1, 1):
        m.fachada(-D / 2, D / 2, s * W / 2, 0, H, "concreto", lado="X" if s > 0 else "x")
        with m.em(s * V / 2, 0, 0, -90 * s):
            n = 8
            v = (D - 1.0) / n
            for i in range(n):
                a = -D / 2 + .5 + i * v
                c = [5, 2, 6, 7, 1, 4, 3, 0][(i + (s > 0) * 3) % 8]
                nm = [["lavanderia", "banca", "barbearia", "farmacia", "sushi", "fliperama", "sebo", "boteco"], ["eletronica", "discos", "tatuagem", "flores", "pastel", "karaoke", "relogios", "acai"]][s > 0][(i + (s > 0) * 3) % 8]
                loja(m, a + .2, a + v - .2, 0, 4.3, c, nm, (i * 5 + (s > 0) * 2) % 7 == 3, [None, VM, None, AZ, None, VD, None, AM][i] if i % 2 else None)
                m.caixa(a - .2, -.05, 0, a + .2, .4, 4.3, "granito", sem="zZY")
            m.caixa(D / 2 - .7, -.05, 0, D / 2, .4, 4.3, "granito", sem="zZY")
            m.caixa(-D / 2, 0, 4.3, D / 2, .3, HV, "placa_fachada", sem="YzZ")
            m.barra_led(-D / 2 + .3, -.05, 4.5, D / 2 - .3, -.02, 4.56, CIANO if s > 0 else ROSA)
        m.caixa_col((V / 2 + .2) if s > 0 else -W / 2, -D / 2 + .3, 0, W / 2 if s > 0 else (-V / 2 - .2), D / 2 - .3, HV)
    m.quad((-V / 2, D / 2, HV), (V / 2, D / 2, HV), (V / 2, -D / 2, HV), (-V / 2, -D / 2, HV), "placa_fachada")
    m.quad((-V / 2, -D / 2, .02), (V / 2, -D / 2, .02), (V / 2, D / 2, .02), (-V / 2, D / 2, .02), "ladrilho_gal")
    for i, y in enumerate(np.arange(-17.5, 18, 5.0)):
        m.neon([(-2.6, y, HV - .35), (0, y + .9, HV - .35), (2.6, y, HV - .35), (0, y - .9, HV - .35)], (ROSA, CIANO, AMBAR, ROXO)[i % 4], .03, fecha=True)
        with m.detalhe():
            for x in (-2.5, 2.5):
                m.tubo((x, y, HV), (x, y, HV - .35), .008, .008, "aluminio", 3, mini=True)
    for i, (y, nm) in enumerate(((-12.5, "i_nota"), (-2.5, "i_xicara"), (7.5, "i_tigela"))):  # placas penduradas, acima da linha de voo
        with m.em(0, y, 0):
            m.letreiro(nm, (-1) ** i * 2.6, .05, HV - 1.25, larg=1.0, dupla=True)
    cobertura(m, W, D, H, 1.0, semente=41, agua=2)
    m.caixa_col(-W / 2, -D / 2, HV, W / 2, D / 2, H)
    vao(m, (0, -D / 2, HV / 2), (0, -1, 0), V, HV)
    vao(m, (0, D / 2, HV / 2), (0, 1, 0), V, HV)
    volume(m, -V / 2, -D / 2, 0, V / 2, D / 2, HV)
    return m


def barraca(m, x, y, giro, cor, itens, lampada=AMBAR):
    """Banca do mercado: tampo com caixas de produtos, lona e lâmpadas."""
    with m.em(x, y, 0, giro):
        m.caixa(-1.6, -.7, 0, 1.6, .7, .85, "madeira", col=True)
        with m.detalhe():
            for i in range(4):
                for j in range(2):
                    xa, ya = -1.5 + i * .76, -.62 + j * .62
                    m.caixa(xa, ya, .85, xa + .7, ya + .56, .98, "madeira", sem="z", mini=True)
                    c = itens[(i + j * 3) % len(itens)]
                    m.tinta = (*c, 1)
                    for k in range(6):
                        m.torno([(.0, -.06), (.08, -.02), (.075, .045), (0, .085)], "fruta", 6, (xa + .13 + (k % 3) * .22 + R.uniform(-.02, .02), ya + .15 + (k // 3) * .25, 1.02 + R.uniform(0, .03)))
                    m.tinta = (1, 1, 1, 1)
        for sx in (-1.6, 1.6):
            for sy in (-.7, .75):
                m.tubo((sx, sy, 0), (sx, sy, 2.45 if sy > 0 else 2.15), .025, .025, "ferro", 5, mini=True)
        for i in range(6):
            m.tinta = (*(cor if i % 2 == 0 else (.82, .78, .70)), 1)
            a, b = -1.75 + i * 3.5 / 6, -1.75 + (i + 1) * 3.5 / 6
            m.quad((a, -1.05, 2.08), (b, -1.05, 2.08), (b, .85, 2.5), (a, .85, 2.5), "toldo")
            m.quad((b, -1.05, 2.07), (a, -1.05, 2.07), (a, .85, 2.49), (b, .85, 2.49), "toldo")
        m.tinta = (1, 1, 1, 1)
        m.colide([(-1.75, -1.05, 2.08), (1.75, -1.05, 2.08), (1.75, .85, 2.5), (-1.75, .85, 2.5)])
        for sx in (-.8, .8):
            m.torno([(0, -.07), (.05, -.05), (.06, 0), (.03, .06), (.02, .1)], "luz_quente", 8, (sx, -.35, 2.0))
            m.lampada((sx, -.35, 1.9), 14, lampada)


def neon_mercado():
    """Mercado municipal: abóbada metálica com 34 x 38 m, aberta nas duas pontas."""
    m = Peca("neon_mercado")
    W, D, HP, F = 34, 38, 6.0, 6.5
    n = 20
    arco = [(-W / 2 + W * i / n, HP + F * math.sin(math.pi * i / n) ** .8) for i in range(n + 1)]
    for a, b in zip(arco, arco[1:]):
        claro = 8 <= arco.index(a) <= 11
        for k in range(4):  # telhas e claraboia
            y0, y1 = -D / 2 - .8 + k * (D + 1.6) / 4, -D / 2 - .8 + (k + 1) * (D + 1.6) / 4
            mt = "vidro_escuro" if claro else "telha_metal"
            m.quad((a[0], y0, a[1] + .12), (b[0], y0, b[1] + .12), (b[0], y1, b[1] + .12), (a[0], y1, a[1] + .12), mt, gira=False)
            m.quad((b[0], y0, b[1] + .10), (a[0], y0, a[1] + .10), (a[0], y1, a[1] + .10), (b[0], y1, b[1] + .10), mt)
        m.colide([(a[0], -D / 2 - .8, a[1] + .1), (b[0], -D / 2 - .8, b[1] + .1), (b[0], D / 2 + .8, b[1] + .1), (a[0], D / 2 + .8, a[1] + .1)])
    for k in range(7):  # treliças em arco
        y = -D / 2 + k * D / 6
        baixo = [(x, z - .75) for x, z in arco]
        for i in range(n):
            m.tubo((arco[i][0], y, arco[i][1]), (arco[i + 1][0], y, arco[i + 1][1]), .07, .07, "ferro_verde", 6, mini=True)
            if 0 < i:
                m.tubo((baixo[i][0], y, baixo[i][1]), (baixo[i + 1][0] if i < n - 1 else arco[n][0], y, baixo[i + 1][1] if i < n - 1 else arco[n][1]), .05, .05, "ferro_verde", 5, mini=True)
                with m.detalhe():
                    m.tubo((baixo[i][0], y, baixo[i][1]), (arco[i][0], y, arco[i][1]), .03, .03, "ferro_verde", 4, mini=True)
                    m.tubo((baixo[i][0], y, baixo[i][1]), (arco[i + (1 if i % 2 else -1)][0], y, arco[i + (1 if i % 2 else -1)][1]), .025, .025, "ferro_verde", 4, mini=True)
        for s in (-1, 1):
            m.caixa(s * W / 2 - .2, y - .2, 0, s * W / 2 + .2, y + .2, HP, "ferro_verde", sem="z", col=True)
    for s in (-1, 1):  # laterais: bancas fixas com vitrine e faixa de tijolo
        with m.em(s * W / 2, 0, 0, 90 * -s):
            for i in range(6):
                a = -D / 2 + .2 + i * D / 6
                b = a + D / 6 - .4
                m.quad((a, .1, 0), (b, .1, 0), (b, .1, 1.0), (a, .1, 1.0), "tijolo")
                m.quad((b, .0, 0), (a, .0, 0), (a, .0, 1.0), (b, .0, 1.0), "tijolo")
                m.quad((a, .1, 4.2), (b, .1, 4.2), (b, .1, HP), (a, .1, HP), "telha_metal")
                m.quad((b, .0, 4.2), (a, .0, 4.2), (a, .0, HP), (b, .0, HP), "telha_metal")
            m.colide([(-D / 2, .05, 0), (D / 2, .05, 0), (D / 2, .05, 1.0), (-D / 2, .05, 1.0)])
            m.colide([(-D / 2, .05, 4.2), (D / 2, .05, 4.2), (D / 2, .05, HP), (-D / 2, .05, HP)])
    FR = [(.85, .10, .04), (.95, .55, .05), (.30, .60, .08), (.90, .78, .10), (.45, .08, .25), (.95, .35, .08)]
    LO = [VM, AZ, VD, AM, VN, (.06, .34, .36)]
    q = 0
    for x in (-12.6, -5.2, 5.2, 12.6):
        for y in np.arange(-14.4, 15, 4.8):
            barraca(m, x, y, 90 if x < 0 else -90, LO[q % 6], FR[q % 5:] + FR[:q % 5], AMBAR if q % 3 else BRANCO)
            q += 1
    # varal de lanternas no corredor central
    for y in np.arange(-16, 17, 4.0):
        for x in (-2.6, 0, 2.6):
            z = 7.2 - (.45 if x == 0 else 0)
            m.torno([(.0, -.26), (.14, -.22), (.24, -.08), (.24, .08), (.14, .22), (0, .26)], "lanterna", 12, (x, y, z))
            m.tubo((x, y, z + .26), (x, y, HP + F - 1.0), .008, .008, "ferro", 3, mini=True)
        m.lampada((0, y, 6.6), 60, (1, .45, .18))
    for giro in (0, 180):
        with m.em(0, 0, 0, giro):
            m.letreiro("mercado", 0, -D / 2 - .85, HP + 2.6, larg=11)
            m.neon([(x, -D / 2 - .9, z + .1) for x, z in arco], AMBAR, .05)
            m.neon([(x * .985, -D / 2 - .9, z - .25) for x, z in arco], VERM, .035)
            for i in range(2, n - 1, 1):
                if abs(arco[i][0]) < 6:
                    m.tubo((arco[i][0], -D / 2 - .7, arco[i][1]), (arco[i][0], -D / 2 - .7, HP + 1.4), .035, .035, "ferro_verde", 5, mini=True)
    m.quad((-W / 2, -D / 2, .02), (W / 2, -D / 2, .02), (W / 2, D / 2, .02), (-W / 2, D / 2, .02), "ladrilho_gal")
    vao(m, (0, -D / 2, 4.4), (0, -1, 0), W - 1, 9)
    vao(m, (0, D / 2, 4.4), (0, 1, 0), W - 1, 9)
    volume(m, -W / 2, -D / 2, 0, W / 2, D / 2, 11)
    return m


def neon_estacionamento():
    """Edifício-garagem com cinco lajes abertas (pé-direito de 3,8 m) e rampa lateral."""
    m = Peca("neon_estacionamento")
    W, D, PE, N = 34, 38, 4.2, 5
    m.quad((-W / 2, -D / 2, .02), (W / 2, -D / 2, .02), (W / 2, D / 2, .02), (-W / 2, D / 2, .02), "concreto")
    for k in range(1, N + 1):
        z = k * PE
        m.caixa(-W / 2, -D / 2, z - .32, W / 2, D / 2, z, "concreto_forma", col=True)
        m.barra_led(-W / 2, -D / 2 - .03, z - .22, W / 2, -D / 2, z - .14, AZUL)
        for giro, L, P in ((0, W, D), (180, W, D), (90, D, W), (-90, D, W)):
            with m.em(0, 0, z, giro):
                m.caixa(-L / 2, -P / 2, 0, L / 2, -P / 2 + .14, .85, "placa_fachada", sem="z", col=True)
                with m.detalhe():
                    m.tubo((-L / 2, -P / 2 + .07, 1.05), (L / 2, -P / 2 + .07, 1.05), .03, .03, "aluminio", 6, mini=True)
    for x in (-16.5, -5.6, 5.6, 16.5):
        for y in (-18.5, -9.2, 0, 9.2, 18.5):
            for k in range(N):
                m.caixa(x - .3, y - .3, k * PE, x + .3, y + .3, (k + 1) * PE - .32, "concreto_forma", sem="zZ", col=True)
    for k in range(N):
        for x in (-11, 0, 11):
            for y in (-14, -4.6, 4.6, 14):
                m.caixa(x - .08, y - .9, (k + 1) * PE - .42, x + .08, y + .9, (k + 1) * PE - .36, "luz_fria", mini=True)
                m.lampada((x, y, (k + 1) * PE - .6), 55, (.75, .92, 1))
        for y in (-9.2, 9.2):  # faixas das vagas
            for x in np.arange(-15.5, 16, 2.6):
                if abs(x) > 3.2 or k == 0:
                    m.quad((x - .05, y - 2.4, k * PE + .025), (x + .05, y - 2.4, k * PE + .025), (x + .05, y + 2.4, k * PE + .025), (x - .05, y + 2.4, k * PE + .025), "faixa")
    # caixa da escada com letreiro
    m.caixa(W / 2 - 4.4, -D / 2 - .4, 0, W / 2 - .2, -D / 2 + 3.4, N * PE + 5.5, "tijolo", sem="z", col=True)
    m.letreiro("estacione", -5, -D / 2 - .02, 5.0 + .0 - .35 + .0, larg=8.4)
    m.letreiro("i_seta", W / 2 - 2.3, -D / 2 - .42, 14.5, larg=3.4)
    m.letreiro("h24", W / 2 - 2.3, -D / 2 - .42, 18.8, larg=3.2)
    m.barra_led(W / 2 - 4.46, -D / 2 - .46, 0, W / 2 - 4.38, -D / 2 - .38, N * PE + 5.4, AZUL)
    m.barra_led(W / 2 - .24, -D / 2 - .46, 0, W / 2 - .16, -D / 2 - .38, N * PE + 5.4, AZUL)
    with m.em(0, 0, 0, 180):
        m.letreiro("estacione", 0, -D / 2 - .02, 4.65, larg=8.4)
    m.anuncio(2, -6, -D / 2 + 1.0, N * PE + 4.0, 11, 5.5)
    for x in (-10, -2):
        m.caixa(x - .12, -D / 2 + 1.0, N * PE, x + .12, -D / 2 + 1.3, N * PE + 6, "ferro", mini=True)
    for k in range(N):  # entrar por um lado e sair por outro, em qualquer andar
        for y, n in ((-D / 2, -1), (D / 2, 1)):
            vao(m, (0, y, k * PE + (2.4 if k else 1.95)), (0, n, 0), W - 9, 2.9 if k else 3.8)
        for x, n in ((-W / 2, -1), (W / 2, 1)):
            vao(m, (x, 0, k * PE + (2.4 if k else 1.95)), (n, 0, 0), D - 6, 2.9 if k else 3.8)
    volume(m, -W / 2, -D / 2, 0, W / 2, D / 2, N * PE - .3)
    m.pontos["vagas"] = [godot((x + 1.3, y, k * PE + .02)) + [0 if y < 0 else 180] for k in (0, 1, 2, 4) for y in (-9.2, 9.2) for x in np.arange(-15.5, 14, 2.6) if (abs(x + 1.3) > 4.0 or k == 0) and abs(abs(x + 1.3) - 5.6) > 1.0 and R.random() < (.42 if k else .6)]
    return m


# ---------------------------------------------------------------- obras viárias
ZT = 10.4  # topo da viga do monotrilho


def trilho(m, L):
    m.caixa(-L / 2, -.45, ZT - 1.5, L / 2, .45, ZT, "concreto_forma", sem="xX", col=True)
    for s in (-1, 1):
        m.caixa(-L / 2, s * .5 - .05, ZT - .85, L / 2, s * .5 + .05, ZT - .65, "aluminio", sem="xX", mini=True)
        m.barra_led(-L / 2, s * .455 - .01, ZT - 1.42, L / 2, s * .455 + .01, ZT - 1.36, CIANO if s > 0 else ROSA)


def neon_trilho(L=100 / 6, nome="neon_trilho"):
    m = Peca(nome)
    trilho(m, L)
    m.caixa(-.55, -.55, 0, .55, .55, ZT - 2.4, "concreto_forma", sem="zZ", col=True)
    m.caixa(-.75, -1.0, ZT - 2.4, .75, 1.0, ZT - 1.5, "concreto_forma", col=True)
    m.caixa(-.57, -.57, .3, .57, .57, 1.5, "faixa_alerta", sem="zZ", mini=True)
    return m


def neon_trilho_b():
    return neon_trilho(18, "neon_trilho_b")


def neon_trilho_curva():
    """Quarto de volta com raio de 12 m, do eixo X (chegando em -X) para o eixo Y."""
    m = Peca("neon_trilho_curva")
    Rr, n = 12.0, 12
    P = lambda a, r, z: (r * math.sin(a), Rr - r * math.cos(a), z)
    for i in range(n):
        a, b = math.pi / 2 * i / n, math.pi / 2 * (i + 1) / n
        r0, r1 = Rr - .45, Rr + .45
        m.quad(P(a, r1, ZT), P(b, r1, ZT), P(b, r0, ZT), P(a, r0, ZT), "concreto_forma", col=True)
        m.quad(P(a, r0, ZT - 1.5), P(b, r0, ZT - 1.5), P(b, r1, ZT - 1.5), P(a, r1, ZT - 1.5), "concreto_forma", col=True)
        m.quad(P(a, r1, ZT - 1.5), P(b, r1, ZT - 1.5), P(b, r1, ZT), P(a, r1, ZT), "concreto_forma", col=True)
        m.quad(P(b, r0, ZT - 1.5), P(a, r0, ZT - 1.5), P(a, r0, ZT), P(b, r0, ZT), "concreto_forma", col=True)
        for r, c in ((r1 + .02, ROSA), (r0 - .02, CIANO)):
            m.neon([P(a, r, ZT - 1.38), P(b, r, ZT - 1.38)], c, .03, 4)
    for a in (math.pi / 4,):
        x, y, _ = P(a, Rr, 0)
        with m.em(x, y, 0, 45):
            m.caixa(-.55, -.55, 0, .55, .55, ZT - 2.4, "concreto_forma", sem="zZ", col=True)
            m.caixa(-.75, -1.0, ZT - 2.4, .75, 1.0, ZT - 1.5, "concreto_forma", col=True)
    return m


def neon_estacao():
    """Estação do monotrilho sobre a avenida. A via passa em X; o drone atravessa pelo mesmo caminho do trem."""
    m = Peca("neon_estacao")
    L, zp = 28, ZT + .55
    trilho(m, L)
    for s in (-1, 1):
        y0, y1 = sorted((s * 1.75, s * 5.4))
        m.caixa(-L / 2, y0, zp - .5, L / 2, y1, zp, "concreto_forma", col=True)
        m.quad((-L / 2, y0, zp + .012), (L / 2, y0, zp + .012), (L / 2, y1, zp + .012), (-L / 2, y1, zp + .012), "ladrilho_gal")
        ya = s * 1.75
        m.quad(*[(-L / 2, ya + s * .1, zp + .02), (L / 2, ya + s * .1, zp + .02), (L / 2, ya + s * .5, zp + .02), (-L / 2, ya + s * .5, zp + .02)][::s], "faixa_amarela")
        m.barra_led(-L / 2, ya - s * .02 - .01, zp - .2, L / 2, ya - s * .02 + .01, zp - .1, CIANO)
        for x in (-13.4, -8.8, 8.8, 13.4):
            m.tubo((x, s * 4.9, 0), (x, s * 4.9, zp - .5), .38, .38, "concreto_forma", 14, col=True)
            m.tubo((x, s * 5.0, zp), (x, s * 3.4, zp + 4.6), .11, .09, "branco_metal", 8, mini=True, col=True)
            m.tubo((x, s * 3.4, zp + 4.6), (x, 0, zp + 5.5), .09, .09, "branco_metal", 8, mini=True)
        # parede de vidro externa e painéis
        for i in range(7):
            a = -L / 2 + i * L / 7
            m.caixa(a + .06, s * 5.4 - .03, zp + .25, a + L / 7 - .06, s * 5.4 + .03, zp + 2.6, "vidro_escuro", mini=True)
            m.caixa(a - .04, s * 5.4 - .06, zp, a + .04, s * 5.4 + .06, zp + 2.8, "aluminio", mini=True)
        m.colide([(-L / 2, s * 5.4, zp), (L / 2, s * 5.4, zp), (L / 2, s * 5.4, zp + 2.7), (-L / 2, s * 5.4, zp + 2.7)])
        with m.em(0, 0, 0, 0 if s > 0 else 180):
            for i, x in enumerate((-9, 0, 9)):
                with m.detalhe():
                    m.caixa(x - .9, 4.55, zp + .42, x + .9, 5.0, zp + .48, "madeira", mini=True)
                    for q in (-.7, .7):
                        m.caixa(x + q - .04, 4.6, zp, x + q + .04, 4.95, zp + .42, "ferro", mini=True)
            m.anuncio([1, 4][s > 0], 4.8, 5.36, zp + 1.7, 2.6, 1.3)
            m.anuncio([5, 2][s > 0], -4.8, 5.36, zp + 1.7, 2.6, 1.3)
            m.letreiro("estacao", 0, 5.1, zp + 3.35, larg=5.2)
        with m.em(0, s * 5.46, 0, 180 if s > 0 else 0):  # para quem vem pela avenida
            m.letreiro("estacao", 0, 0, zp + 1.3, larg=11)
            m.barra_led(-L / 2, -.03, zp - .34, L / 2, 0, zp - .22, ROSA)
    n = 12
    arco = [(-6.4 + 12.8 * i / n, zp + 4.7 + 1.1 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for (a, za), (b, zb) in zip(arco, arco[1:]):
        mt = "vidro_escuro" if 4 <= arco.index((a, za)) <= 7 else "branco_metal"
        m.quad((-L / 2 - 1, b, zb), (-L / 2 - 1, a, za), (L / 2 + 1, a, za), (L / 2 + 1, b, zb), mt)
        m.quad((-L / 2 - 1, a, za - .06), (-L / 2 - 1, b, zb - .06), (L / 2 + 1, b, zb - .06), (L / 2 + 1, a, za - .06), mt)
        m.colide([(-L / 2 - 1, a, za), (L / 2 + 1, a, za), (L / 2 + 1, b, zb), (-L / 2 - 1, b, zb)])
    for x in (-L / 2 - 1, L / 2 + 1):
        m.neon([(x, a, za - .03) for a, za in arco], CIANO, .05)
    for y in (-3.6, 3.6):
        for x in np.arange(-11, 12, 4.4):
            m.caixa(x - 1.0, y - .05, zp + 4.35, x + 1.0, y + .05, zp + 4.42, "luz_fria", mini=True)
            m.lampada((x, y, zp + 4.1), 45, FRIO)
    # escada rolante até a calçada (lado de fora)
    for s in (-1, 1):
        with m.em(-L / 2 + 1.5 if s > 0 else L / 2 - 1.5, s * 6.6, 0, 0 if s > 0 else 180):
            N = 30
            for i in range(N):
                x, z = i * 14.0 / N, zp * (1 - (i + 1) / N)
                m.caixa(x, -.55, z, x + 14.0 / N, .55, z + zp / N, "chapa_xadrez", sem="zyYx", mini=True)
            for q in (-.62, .62):
                m.quad(*[(0, q, zp - .3), (14, q, -.0), (14, q, .95), (0, q, zp + .95)][::(1 if q < 0 else -1)], "vidro_escuro")
                m.tubo((0, q, zp + .97), (14, q, .97), .035, .035, "borracha", 6, mini=True)
            m.colide([(0, -.6, zp), (14, -.6, 0), (14, .6, 0), (0, .6, zp)])
            m.quad((0, -.6, zp - .35), (0, .6, zp - .35), (14, .6, -.0), (14, -.6, -.0), "aluminio")
            m.barra_led(-.0, -.66, .0, .03, -.62, .02, CIANO)
    for x, n in ((-L / 2, -1), (L / 2, 1)):
        vao(m, (x, 0, zp + 2.4), (n, 0, 0), 10.0, 4.8)
    volume(m, -L / 2, -5.4, ZT, L / 2, 5.4, zp + 4.7)
    return m


def neon_passarela():
    """Passarela de vidro entre torres (24 m). As pontas ficam abertas antes das fachadas: entra-se por uma e sai-se pela outra."""
    m = Peca("neon_passarela")
    L, La, H = 18.0, 4.4, 4.0
    m.caixa(-12, -La / 2 - .2, -.5, 12, La / 2 + .2, 0, "concreto_forma", col=True)
    m.quad((-12, -La / 2, .012), (12, -La / 2, .012), (12, La / 2, .012), (-12, La / 2, .012), "ladrilho_gal")
    n = 6
    for i in range(n + 1):
        x = -L / 2 + L * i / n
        for s in (-1, 1):
            m.caixa(x - .08, s * La / 2 - .08, 0, x + .08, s * La / 2 + .08, H, "branco_metal", sem="z", mini=True)
        m.caixa(x - .08, -La / 2, H - .16, x + .08, La / 2, H, "branco_metal", mini=True)
        m.neon([(x, -La / 2 - .1, .0), (x, -La / 2 - .1, H + .1), (x, La / 2 + .1, H + .1), (x, La / 2 + .1, .0)], CIANO if i % 2 else ROSA, .035)
    for i in range(n):
        x0, x1 = -L / 2 + L * i / n + .08, -L / 2 + L * (i + 1) / n - .08
        for s in (-1, 1):
            m.caixa(x0, s * La / 2 - .02, .1, x1, s * La / 2 + .02, H - .16, "vidro_escuro", mini=True)
            m.tubo((x0, s * (La / 2 - .15), 1.0), (x1, s * (La / 2 - .15), 1.0), .025, .025, "cromo", 6, mini=True)
        m.caixa(x0, -La / 2, H - .1, x1, La / 2, H - .06, "vidro_escuro", mini=True)
        m.caixa(x0 + .8, -.05, H - .24, x1 - .8, .05, H - .18, "luz_fria", mini=True)
        m.lampada(((x0 + x1) / 2, 0, H - .5), 30, FRIO)
    for s in (-1, 1):
        m.colide([(-L / 2, s * La / 2, 0), (L / 2, s * La / 2, 0), (L / 2, s * La / 2, H), (-L / 2, s * La / 2, H)])
        m.barra_led(-12, s * (La / 2 + .21) - .015, -.32, 12, s * (La / 2 + .21) + .015, -.18, ROSA if s > 0 else CIANO)
        for t in (-1, 1):  # guarda-corpo das pontas abertas
            a, b = sorted((t * L / 2, t * 12))
            m.caixa(a, s * La / 2 - .02, .05, b, s * La / 2 + .02, 1.0, "vidro_escuro", mini=True)
            m.caixa(a, s * La / 2 - .04, 1.0, b, s * La / 2 + .04, 1.06, "cromo", mini=True)
            m.colide([(a, s * La / 2, 0), (b, s * La / 2, 0), (b, s * La / 2, 1.05), (a, s * La / 2, 1.05)])
    m.colide([(-L / 2, -La / 2, H), (L / 2, -La / 2, H), (L / 2, La / 2, H), (-L / 2, La / 2, H)])
    for x, n_ in ((-L / 2, -1), (L / 2, 1)):
        vao(m, (x, 0, H / 2), (n_, 0, 0), La - .2, H - .2)
    volume(m, -L / 2, -La / 2, 0, L / 2, La / 2, H)
    return m


def neon_viaduto():
    """Trecho de 24 m de via elevada (12 m de largura, 8 m de altura livre)."""
    m = Peca("neon_viaduto")
    L, W, Z = 24, 12, 9.2
    m.caixa(-L / 2, -W / 2, Z - .35, L / 2, W / 2, Z, "concreto_forma", sem="xXZ", col=True)
    m.quad((-L / 2, -W / 2, Z), (L / 2, -W / 2, Z), (L / 2, W / 2, Z), (-L / 2, W / 2, Z), "asfalto_seco")
    for y in (-3.6, 0, 3.6):  # vigas
        m.caixa(-L / 2, y - .45, Z - 1.35, L / 2, y + .45, Z - .35, "concreto_forma", sem="xXZ", col=True)
    for s in (-1, 1):
        m.caixa(-L / 2, s * W / 2 - (.3 if s > 0 else 0), Z, L / 2, s * W / 2 + (.3 if s < 0 else 0), Z + .95, "concreto_forma", sem="xXz", col=True)
        m.barra_led(-L / 2, s * (W / 2 + .015) - .015, Z - .1, L / 2, s * (W / 2 + .015) + .015, Z + .02, AMBAR)
        m.quad((-L / 2, s * 5.2 - .07, Z + .015), (L / 2, s * 5.2 - .07, Z + .015), (L / 2, s * 5.2 + .07, Z + .015), (-L / 2, s * 5.2 + .07, Z + .015), "faixa")
        for x in (-8, 8):  # postes de luz
            m.tubo((x, s * (W / 2 - .15), Z + .9), (x, s * (W / 2 - .15), Z + 7), .07, .05, "aluminio", 7, mini=True)
            m.tubo((x, s * (W / 2 - .15), Z + 7), (x, s * (W / 2 - 1.8), Z + 7.4), .045, .04, "aluminio", 6, mini=True)
            m.caixa(x - .12, s * (W / 2 - 2.0) - .35, Z + 7.34, x + .12, s * (W / 2 - 2.0) + .35, Z + 7.42, "luz_quente", mini=True)
    for x in np.arange(-10, 12, 6.0):
        m.quad((x, -.07, Z + .015), (x + 3, -.07, Z + .015), (x + 3, .07, Z + .015), (x, .07, Z + .015), "faixa")
    m.caixa(-.7, -W / 2 + .8, Z - 2.3, .7, W / 2 - .8, Z - 1.35, "concreto_forma", col=True)
    for y in (-3.4, 3.4):
        m.tubo((0, y, 0), (0, y, Z - 2.3), .62, .62, "concreto_forma", 18, col=True)
        m.barra_led(-.08, y - .68, 1.2, .08, y - .62, Z - 2.6, ROSA)
    m.lampada((-6, 0, Z - 1.6), 160, AMBAR)
    m.lampada((6, 0, Z - 1.6), 160, AMBAR)
    for x in (-6, 6):
        m.caixa(x - .5, -.1, Z - 1.43, x + .5, .1, Z - 1.36, "luz_quente", mini=True)
    vao(m, (0, 0, Z / 2 - .8), (0, -1, 0), L, Z - 2.2)
    return m


def neon_portico():
    """Pórtico de entrada da avenida (vão de 20 m)."""
    m = Peca("neon_portico")
    for s in (-1, 1):
        m.caixa(s * 11.4 - 1.3, -1.3, 0, s * 11.4 + 1.3, 1.3, 13.5, "granito", sem="z", col=True)
        for k in range(5):
            z = 1.6 + k * 2.4
            m.neon([(s * 11.4 - 1.34, -1.34, z), (s * 11.4 + 1.34, -1.34, z), (s * 11.4 + 1.34, 1.34, z), (s * 11.4 - 1.34, 1.34, z)], (ROSA, CIANO)[k % 2], .035, fecha=True)
        m.letreiro("i_drone" if s > 0 else "i_lua", s * 11.4, -1.32, 6.2, larg=2.2)
        with m.em(s * 11.4, 0, 0, 180):
            m.letreiro("i_saturno" if s > 0 else "i_raio", 0, -1.32, 6.2, larg=2.2)
    for z, r in ((9.6, .22), (12.8, .22)):
        for y in (-.8, .8):
            m.tubo((-10.2, y, z), (10.2, y, z), r, r, "branco_metal", 10, mini=True)
    for i in range(16):
        x = -9.6 + i * 1.28
        for y in (-.8, .8):
            m.tubo((x, y, 9.6 if i % 2 else 12.8), (x + 1.28, y, 12.8 if i % 2 else 9.6), .07, .07, "branco_metal", 6, mini=True) if i < 15 else None
    m.caixa_col(-10.2, -1, 9.4, 10.2, 1, 13)
    for giro in (0, 180):
        with m.em(0, 0, 0, giro):
            m.letreiro("distrito", 0, -1.0, 11.2, larg=15)
            m.neon([(-10, -1.06, 9.25), (10, -1.06, 9.25)], CIANO, .05)
            m.neon([(-10, -1.06, 13.2), (10, -1.06, 13.2)], ROSA, .05)
    vao(m, (0, 0, 4.6), (0, -1, 0), 20, 9.2)
    return m


# ---------------------------------------------------------------- rua
def neon_poste():
    m = Peca("neon_poste")
    m.torno([(.19, 0), (.19, .12), (.10, .2), (.085, 2.0), (.06, 7.2)], "ferro", 12)
    m.tubo((0, 0, 7.0), (0, -1.9, 7.55), .045, .035, "ferro", 8, mini=True)
    m.caixa(-.14, -2.3, 7.48, .14, -1.5, 7.58, "ferro", mini=True)
    m.quad((-.11, -1.55, 7.475), (.11, -1.55, 7.475), (.11, -2.25, 7.475), (-.11, -2.25, 7.475), "luz_quente")
    m.neon([(0, -.10, 2.4), (0, -.09, 5.6)], ROSA, .025)
    m.neon([(0, .10, 2.4), (0, .09, 5.6)], CIANO, .025)
    m.caixa_col(-.12, -.12, 0, .12, .12, 7.4)
    m.caixa_col(-.1, -2.3, 7.4, .1, 0, 7.6)
    m.pontos["lampada"] = godot((0, -1.9, 7.2))
    return m


def neon_maquina():
    """Máquina de bebidas."""
    m = Peca("neon_maquina")
    m.caixa(-.5, -.4, .05, .5, .4, 1.95, "vermelho_palco", sem="yz", col=True)
    m.plano((-.5, -.4, .05), (.5, -.4, .05), (.5, -.4, 1.95), (-.5, -.4, 1.95), "maquina")
    m.fonte((0, -.45, 1.2), (0, -1, 0), .9, FRIO, 1.6)
    return m


def neon_tenda():
    """Carrinho de comida com lanterna."""
    m = Peca("neon_tenda")
    m.caixa(-1.1, -.55, .45, 1.1, .55, 1.0, "vermelho_palco", col=True)
    m.caixa(-1.2, -.65, 1.0, 1.2, .65, 1.06, "cromo")
    for s in (-1, 1):
        with m.em(s * .62, -.58, .32, 0, 90):
            m.torno([(.24, -.04), (.32, -.04), (.32, .04), (.24, .04)], "borracha", 18)
            m.torno([(0, 0), (.25, 0)], "cromo", 18)
        for t in (-.6, .6):
            m.tubo((s * 1.1, t, 1.06), (s * 1.1, t, 2.35), .025, .025, "cromo", 6, mini=True)
    for i in range(6):
        m.tinta = (*(VM if i % 2 == 0 else (.8, .76, .7)), 1)
        a, b = -1.4 + i * 2.8 / 6, -1.4 + (i + 1) * 2.8 / 6
        for s in (-1, 1):
            m.quad(*[(a, s * .95, 2.2), (b, s * .95, 2.2), (b, 0, 2.62), (a, 0, 2.62)][::-s], "toldo")
            m.quad(*[(a, s * .95, 2.19), (b, s * .95, 2.19), (b, 0, 2.61), (a, 0, 2.61)][::s], "toldo")
    m.tinta = (1, 1, 1, 1)
    m.colide([(-1.4, -.95, 2.2), (1.4, -.95, 2.2), (1.4, .95, 2.2), (-1.4, .95, 2.2)])
    for x in (-.7, .7):
        m.torno([(.0, -.2), (.11, -.17), (.18, -.06), (.18, .06), (.11, .17), (0, .2)], "lanterna", 12, (x, -.75, 1.95))
    for x in (-.6, 0, .6):
        m.torno([(.0, 0), (.22, 0), (.24, .2), (.22, .2), (.2, .03)], "cromo", 16, (x, .1, 1.06))
    m.lampada((0, -.3, 1.8), 40, AMBAR)
    m.fonte((0, -.75, 1.95), (0, -1, 0), 1.0, (1, .35, .1), 2)
    m.letreiro("pastel", 0, -.56, .74, larg=1.7, prof=.03)
    return m


def neon_cacamba():
    m = Peca("neon_cacamba")
    m.caixa(-1.1, -.65, .18, 1.1, .65, 1.25, "container", col=True)
    m.quad((-1.12, -.7, 1.27), (1.12, -.7, 1.27), (1.12, .68, 1.42), (-1.12, .68, 1.42), "plastico_escuro")
    for x in (-.9, .9):
        for y in (-.5, .5):
            m.tubo((x - .04, y, .09), (x + .04, y, .09), .09, .09, "borracha", 10, tampas=True, mini=True)
    for k, (x, y, r) in enumerate(((1.6, .1, .33), (1.95, -.25, .28), (1.75, .5, .30))):
        m.bloco(x, y, r * .8, r * 2, r * 1.9, r * 1.6, "saco_lixo", 2.4, 14)
    return m


# ---------------------------------------------------------------- veículos
def carro(nome, tipo):
    """Carroceria por seções: cada estação dá largura e altura da cintura, do capô e do teto."""
    m = Peca(nome)
    if tipo == "hatch":
        C, La = 3.95, 1.74
        # y (frente negativa), altura do capô/cintura, meia largura
        E = [(-.50, .52, .60), (-.485, .66, .74), (-.44, .74, .82), (-.36, .82, .86), (-.24, .90, .87), (-.16, .94, .87), (.10, .96, .87), (.34, .98, .86), (.44, .98, .83), (.485, .90, .77), (.50, .66, .68)]
        V = [(-.20, .92, .0), (-.055, 1.38, 1.0), (.05, 1.47, 1.0), (.25, 1.46, 1.0), (.40, 1.36, 1.0), (.485, .96, .0)]
        rodas, rr = (-.315, .315), .31
    else:
        C, La = 4.5, 1.80
        E = [(-.50, .50, .62), (-.485, .64, .76), (-.45, .72, .84), (-.36, .80, .88), (-.24, .87, .89), (-.16, .91, .90), (.10, .93, .90), (.30, .95, .89), (.42, .96, .86), (.48, .92, .80), (.50, .62, .72)]
        V = [(-.19, .89, .0), (-.03, 1.36, 1.0), (.06, 1.43, 1.0), (.18, 1.42, 1.0), (.27, 1.32, 1.0), (.385, .95, .0)]
        rodas, rr = (-.32, .30), .33
    P = []
    seg = 26
    for t, zc, mw in E:
        z0 = .24 if abs(t) < .45 else .30
        an = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            s = lambda v, e: math.copysign(abs(v) ** (2 / e), v)
            x, z = s(math.cos(a), 4.2) * mw * (1 - .05 * max(0, math.sin(a))), s(math.sin(a), 4.0)
            an.append((x, t * C, (z0 + zc) / 2 + z * (zc - z0) / 2))
        P.append(an)
    m.malha_grade(P[::-1], "lataria", fecha=True)
    for k, inv in ((0, False), (-1, True)):
        pts = P[k] if inv else P[k][::-1]
        m.face(pts, "lataria", [(p[0], p[2]) for p in pts])
    # cabine: vidro nos lados, teto da cor do carro
    G = []
    for t, z, topo in V:
        i = max(1, next(k for k in range(1, len(E)) if E[k][0] >= t))
        f = (t - E[i - 1][0]) / (E[i][0] - E[i - 1][0])
        zc, mw = E[i - 1][1] + f * (E[i][1] - E[i - 1][1]), E[i - 1][2] + f * (E[i][2] - E[i - 1][2])
        mb, mt = mw * .97, mw * (.97 if topo == 0 else .74)
        zb = zc - .03
        G.append([(-mb, t * C, zb), (-(mb + mt) / 2 - .02, t * C, (zb + z) / 2), (-mt, t * C, z - .05), (-mt * .82, t * C, z), (0, t * C, z + .018), (mt * .82, t * C, z), (mt, t * C, z - .05), ((mb + mt) / 2 + .02, t * C, (zb + z) / 2), (mb, t * C, zb)])
    nv = len(V)
    m.malha_grade(G, lambda i, j: "vidro_carro" if (i in (0, nv - 2) and 0 < j < 7 or 0 <= j <= 1 or 6 <= j <= 7) else "lataria")
    for q in range(1, nv - 1):  # colunas
        for s in (0, 8):
            a, b = G[q][s], G[q][2 if s == 0 else 6]
            if q in (1, 2 + (nv > 5), nv - 2):
                m.tubo(a, b, .032, .028, "plastico_escuro", 5, mini=True)
    for s in (-1, 1):
        for t in rodas:
            with m.em(s * (E[4][2] - .11), t * C, rr, 0, 0, 90 * s):
                m.torno([(.0, .10), (.05, .115), (rr * .60, .085), (rr * .64, .11), (rr * .68, .10)], "roda_liga", 20)
                m.torno([(rr * .66, .10), (rr * .92, .11), (rr, .07), (rr, -.07), (rr * .8, -.10)], "borracha", 24)
                m.torno([(rr * 1.02, .118), (rr * 1.17, .122), (rr * 1.19, .02)], "plastico_escuro", 24)
        m.bloco(s * (La / 2 + .06), -.12 * C, .98, .18, .11, .13, "lataria", 3, 12)
        # faróis e lanternas
        yf, yt = -.5 * C, .5 * C
        m.bloco(s * .52, yf + .06, .66, .38, .14, .11, "farol", 3.5, 14)
        m.bloco(s * .56, yt - .045, .80, .36, .12, .12, "lanterna_carro", 3.5, 14)
        with m.detalhe():
            m.caixa(s * .90 - .01, -.02 * C, .72, s * .90 + .01, .02 * C, .75, "cromo", mini=True)
    m.bloco(0, -.5 * C + .035, .44, .95, .10, .20, "plastico_escuro", 4, 14)
    m.caixa(-.2, -.5 * C - .02, .40, .2, -.5 * C + .02, .51, "placa_carro", mini=True)
    m.caixa(-.2, .5 * C - .02, .56, .2, .5 * C + .02, .67, "placa_carro", mini=True)
    if tipo == "taxi":
        m.bloco(0, .06 * C, 1.50, .46, .17, .15, "luz_taxi", 5, 14)
    m.quad((-.75, -.46 * C, .25), (-.75, .46 * C, .25), (.75, .46 * C, .25), (.75, -.46 * C, .25), "plastico_escuro")
    m.caixa_col(-La / 2, -C / 2, .15, La / 2, C / 2, .95)
    m.caixa_col(-La / 2 + .15, V[1][0] * C - .3, .9, La / 2 - .15, V[-2][0] * C + .2, 1.45)
    m.pontos["tamanho"] = [La, 1.45, C]
    return m


def neon_carro():
    return carro("neon_carro", "hatch")


def neon_taxi():
    return carro("neon_taxi", "taxi")


def neon_furgao():
    m = Peca("neon_furgao")
    C, W = 4.6, 1.78
    seg = 28
    s = lambda v, e: math.copysign(abs(v) ** (2 / e), v)
    P = []
    for t, z1, w in ((.5, 1.70, .80), (.495, 1.86, .87), (.47, 1.92, .89), (0, 1.95, .89), (-.30, 1.93, .89), (-.40, 1.72, .885), (-.455, 1.12, .88), (-.485, .98, .85), (-.50, .72, .78)):
        P.append([(s(math.cos(2 * math.pi * j / seg), 6) * w, t * C, (.28 + z1) / 2 + s(math.sin(2 * math.pi * j / seg), 6) * (z1 - .28) / 2) for j in range(seg)])
    m.malha_grade(P, "lataria", fecha=True)
    for k, inv in ((0, True), (-1, False)):
        pts = P[k][::-1] if not inv else P[k]
        m.face(pts, "lataria", [(p[0], p[2]) for p in pts])
    m.quad((-.74, -.452 * C, 1.16), (.74, -.452 * C, 1.16), (.70, -.398 * C, 1.74), (-.70, -.398 * C, 1.74), "vidro_carro")
    for q in (-1, 1):
        x = q * .895
        for a, b in ((-.36, -.20), ):
            pts = [(x, a * C, 1.12), (x, b * C, 1.12), (x, b * C, 1.68), (x, (a + .035) * C, 1.68)]
            m.face(pts if q > 0 else pts[::-1], "vidro_carro", [(0, 0)] * 4)
        for t in (-.32, .30):
            with m.em(q * .78, t * C, .33, 0, 0, 90 * q):
                m.torno([(0, .10), (.20, .085), (.22, .11)], "roda_liga", 18)
                m.torno([(.22, .10), (.30, .11), (.33, .07), (.33, -.08)], "borracha", 22)
                m.torno([(.34, .118), (.40, .122), (.41, .02)], "plastico_escuro", 22)
        m.bloco(q * .62, -.49 * C, .72, .30, .10, .18, "farol", 3, 14)
        m.caixa(q * .80 - .07, .497 * C - .02, .80, q * .80 + .07, .503 * C + .01, 1.25, "lanterna_carro", mini=True)
        m.bloco(q * 1.0, -.38 * C, 1.22, .14, .10, .24, "plastico_escuro", 4, 12)
        with m.em(q * .905, .08 * C, 1.22, 90 * q):
            m.letreiro("i_tigela" if q > 0 else "i_xicara", 0, 0, 0, larg=.95, caixa=False)
    m.bloco(0, -.5 * C, .42, 1.6, .12, .20, "plastico_escuro", 5, 14)
    m.bloco(0, .5 * C, .42, 1.6, .12, .20, "plastico_escuro", 5, 14)
    m.caixa(-.2, -.5 * C - .07, .38, .2, -.5 * C - .05, .49, "placa_carro", mini=True)
    m.caixa_col(-W / 2, -C / 2, .15, W / 2, C / 2, 1.9)
    m.pontos["tamanho"] = [W, 1.9, C]
    return m


def neon_trem():
    """Composição de um carro do monotrilho (11,5 m), montada em série no jogo. Abraça a viga."""
    m = Peca("neon_trem")
    C, seg = 11.4, 30
    s = lambda v, e: math.copysign(abs(v) ** (2 / e), v)
    z0, z1 = ZT + .05, ZT + 3.05
    P = []
    for t, k in ((-.5, .90), (-.492, .97), (-.47, 1.0), (0, 1.0), (.47, 1.0), (.492, .97), (.5, .90)):
        P.append([(t * C, s(math.cos(2 * math.pi * j / seg), 5) * 1.35 * k, (z0 + z1) / 2 + s(math.sin(2 * math.pi * j / seg), 5) * (z1 - z0) / 2 * k) for j in range(seg)])
    m.malha_grade(P, "trem_branco", fecha=True)
    for k in (0, -1):
        pts = P[k][::(1 if k == -1 else -1)]
        m.face(pts, "plastico_escuro", [(p[1], p[2]) for p in pts])
    for q in (-1, 1):
        with m.em(0, 0, 0, 0 if q < 0 else 180):
            m.plano((-5.2, -1.362, ZT + 1.15), (5.2, -1.362, ZT + 1.15), (5.2, -1.362, ZT + 2.45), (-5.2, -1.362, ZT + 2.45), "janela_trem", 0, 0, 10.4, 1.3)
            m.barra_led(-5.4, -1.372, ZT + .82, 5.4, -1.355, ZT + .92, CIANO)
            m.barra_led(-5.4, -1.372, ZT + 2.62, 5.4, -1.355, ZT + 2.68, ROSA)
            m.fonte((0, -1.45, ZT + 1.8), (0, -1, 0), 8, QUENTE, 1)
            m.caixa(-5.0, -1.2, ZT - 1.15, 5.0, -.72, ZT + .25, "plastico_escuro", sem="", mini=True)
    m.caixa_col(-C / 2, -1.35, ZT, C / 2, 1.35, ZT + 3.05)
    m.pontos["tamanho"] = [C, 3.0, 2.7]
    return m


def neon_frente_trem():
    """Bico aerodinâmico, apontado para -X."""
    m = Peca("neon_frente_trem")
    seg = 30
    s = lambda v, e: math.copysign(abs(v) ** (2 / e), v)
    P = []
    for x, w, a, b in ((-2.2, .15, .55, .70), (-2.12, .55, .38, .98), (-1.9, .86, .22, 1.40), (-1.5, 1.08, .12, 1.98), (-1.0, 1.22, .07, 2.52), (-.4, 1.32, .05, 2.92), (0, 1.35, .05, 3.05)):
        P.append([(x, s(math.cos(2 * math.pi * j / seg), 3.6) * w, ZT + (a + b) / 2 + s(math.sin(2 * math.pi * j / seg), 3.6) * (b - a) / 2) for j in range(seg)])
    m.malha_grade(P, lambda i, j: "vidro_carro" if 2 <= i <= 4 and 3 <= j <= 11 else "trem_branco", fecha=True)
    pts = P[0][::-1]
    m.face(pts, "trem_branco", [(p[1], p[2]) for p in pts])
    for q in (-1, 1):
        m.bloco(-1.98, q * .55, ZT + .72, .22, .34, .13, "farol", 3, 12)
        m.caixa(-.9, q * .95 - .24, ZT - 1.15, 0, q * .95 + .24, ZT + .25, "plastico_escuro", mini=True)
    m.caixa_col(-1.9, -1.2, ZT, 0, 1.2, ZT + 2.6)
    return m


# ---------------------------------------------------------------- execução
TODAS = {k: v for k, v in globals().items() if k.startswith("neon_") and callable(v)}
RES = {"neon_atrio": 1536, "neon_galeria": 1536, "neon_mercado": 1536, "neon_estacionamento": 1536, "neon_torre_a": 1024, "neon_torre_b": 1024, "neon_torre_c": 1024, "neon_loja_d": 1280,
       "neon_poste": 128, "neon_maquina": 128, "neon_tenda": 256, "neon_cacamba": 256, "neon_carro": 256, "neon_taxi": 256, "neon_furgao": 256, "neon_trem": 256, "neon_frente_trem": 256, "neon_trilho": 512, "neon_trilho_b": 512, "neon_trilho_curva": 512, "neon_portico": 512, "neon_passarela": 512, "neon_viaduto": 768}
SEM_CHAO = {"neon_passarela", "neon_trem", "neon_frente_trem"}
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    pv = sys.argv[sys.argv.index("--previa") + 1] if "--previa" in sys.argv else None
    if pv:
        a.remove(pv)
    for nome in a or TODAS:
        limpa()
        R = np.random.default_rng(77)
        m = TODAS[nome]()
        ob = m.objeto(RES.get(nome, 1024))
        if pv:
            xs, ys, zs = zip(*m.v)
            D = max(max(xs) - min(xs), (max(ys) - min(ys)), 1)
            previa_noite(ob, f"{pv}/{nome}.png", (D * .55, -D * 1.15 - 3, max(1.8, min(max(zs) * .35, 14))), (0, 0, min(max(zs) * .42, 14)))
            print(nome, sum(len(f) - 2 for f in m.f), "triângulos,", sum(sum(len(f) - 2 for f, d in zip(m.f, m.det) if d) for _ in (0,)), "de perto", flush=True)
            continue
        if "--sem-luz" not in sys.argv:
            assa_neon(m, ob, RES.get(nome, 1024), chao=nome not in SEM_CHAO)
        obs = m.separa(ob)
        if m.cf:
            obs.append(m.obj_colisao())
        m.pontos["fontes"] = m.fontes
        exporta(m, obs)
        print(f"  {nome}: densidade {m.densidade:.0f} px/m, {len(m.fontes)} fontes de luz", flush=True)
