"""Peças do Porto Azul: contêineres, guindastes, navio, armazéns, mercado do peixe, farol, molhe, píer e barcos.
Convenções de comum.py. Barcos e carretas andam para +Y do Blender (−Z do Godot); o zero dos barcos é a linha-d'água.
Uso: python porto.py [nome ...] [--previa pasta] [--sem-luz]"""
import sys
from neon_base import *
from casas import arco, moldura, folha, caixilho, ret
from vale import vao, volume, agua_lisa
from porto_placas import uv as recorte, PLACAS

ALBEDO.update({"azul_guindaste": .2, "branco_guindaste": .7, "amarelo_rtg": .5, "casco": .1, "casco_fundo": .15, "conves": .15, "navio_branco": .75, "cinza_navio": .4, "porto_placas": .5, "concreto_mar": .4,
               "palha": .4, "vela": .8, "gelo": .85, "peixe": .5, "caixa_plastica": .4, "rede": .15, "zinco_velho": .35, "tabua_velha": .25, "tijolo": .3, "azul_porto": .2})
AZ, BR, AM = "azul_guindaste", "branco_guindaste", "amarelo_rtg"


def placa(m, nome, x, y, z, larg=None, borda=True):
    """Placa pintada voltada para -Y, centrada em x, z."""
    w, h = PLACAS[nome][1]
    if larg:
        w, h = larg, h * larg / w
    q = [(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)]
    m.face(q, "porto_placas", recorte(nome), [(0, 0), (w, 0), (w, h), (0, h)], m.carta(w, h))
    if borda:
        m.caixa(x - w / 2 - .04, y + .004, z - h / 2 - .04, x + w / 2 + .04, y + .08, z + h / 2 + .04, "ferro", mini=True)


def corrimao(m, p, q, h=1.05, mat="ferro", passo=2.2, r=.022):
    """Guarda-corpo leve entre dois pontos."""
    a, b = Vector(p), Vector(q)
    L = (b - a).length
    n = max(1, round(L / passo))
    for z in (h * .52, h):
        m.tubo(a + Vector((0, 0, z)), b + Vector((0, 0, z)), r, r, mat, 4, mini=True)
    for i in range(n + 1):
        c = a + (b - a) * i / n
        m.tubo(c, c + Vector((0, 0, h)), r, r, mat, 4, mini=True)


# ------------------------------------------------------------------ contêineres

CL, CW, CH = 12.19, 2.44, 2.59


def container(perto=True):
    """Contêiner de 40 pés ao longo de X. A cor de vértice diz o que é cada parte: R lateral com a marca, G moldura lisa, B portas."""
    m = Peca("porto_container" if perto else "porto_container_longe")
    x, y, r = CL / 2, CW / 2, .05 if perto else 0
    M = "container_porto"

    def pl(a, b, c, d, w, h, cor, u0=0.0):
        m.face([a, b, c, d], M, [(u0, 0), (u0 + w, 0), (u0 + w, h), (u0, h)], MIN, m.mini(), cores=[(*cor, 1)] * 4)
    for s in (-1, 1):  # laterais
        a, b = (-x, x) if s < 0 else (x, -x)
        yy = s * (y - r)
        pl((a, yy, 0), (b, yy, 0), (b, yy, CH), (a, yy, CH), CL, CH, (1, 0, 0))
    pl((-x + r, y, 0), (-x + r, -y, 0), (-x + r, -y, CH), (-x + r, y, CH), CW, CH, (0, 0, 0), 20)
    pl((x - r, -y, 0), (x - r, y, 0), (x - r, y, CH), (x - r, -y, CH), CW, CH, (0, 0, 1), 30)
    pl((-x, -y, CH - r), (x, -y, CH - r), (x, y, CH - r), (-x, y, CH - r), CL, CW, (0, 0, 0), 40)
    pl((-x, y, 0), (x, y, 0), (x, -y, 0), (-x, -y, 0), CL, CW, (0, 1, 0), 60)
    if not perto:
        return m
    m.tinta = (0, 1, 0, 1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            (a, b), (c, d) = sorted((sx * x, sx * (x - .17))), sorted((sy * y, sy * (y - .15)))
            m.caixa(a, c, 0, b, d, CH, M, "zZ", mini=True)
    for sy in (-1, 1):
        a, b = sorted((sy * y, sy * (y - .10)))
        for z0, z1 in ((0, .15), (CH - .11, CH)):
            m.caixa(-x + .17, a, z0, x - .17, b, z1, M, "xX", mini=True)
    for sx in (-1, 1):
        a, b = sorted((sx * x, sx * (x - .10)))
        for z0, z1 in ((0, .15), (CH - .12, CH)):
            m.caixa(a, -y + .15, z0, b, y - .15, z1, M, "yY", mini=True)
    m.tinta = (0, .6, 1, 1)
    for yy in (-.82, -.32, .32, .82):  # trancas da porta
        m.caixa(x - r, yy - .025, .1, x - .005, yy + .025, CH - .1, M, "xzZ", mini=True)
    m.tinta = (1, 1, 1, 1)
    return m


def tunel():
    """Dois contêineres abertos, ponta com ponta: passagem de 24 m com portas dobradas para trás."""
    m = Peca("porto_tunel")
    x, y, e = CL, CW / 2, .06
    for s in (-1, 1):
        with m.em(giro=0 if s < 0 else 180):
            m.quad((-x, -y, 0), (x, -y, 0), (x, -y, CH), (-x, -y, CH), "container", col=True)
            m.quad((x, -y + e, .16), (-x, -y + e, .16), (-x, -y + e, CH - .1), (x, -y + e, CH - .1), "container", col=True)
            for xx in (-x, -.17, x - .17) if s < 0 else (-x, 0, x - .17):
                m.caixa(xx, -y - .01, 0, xx + .17, -y + .14, CH, "container", mini=True)
            with m.em(-x + .02, -y - .03, 0, giro=6):  # folha aberta, encostada na lateral
                m.caixa(0, -.07, .06, 1.16, -.02, CH - .06, "container", col=True)
                for a in (.35, .85):
                    m.tubo((a, -.10, .1), (a, -.10, CH - .1), .02, .02, "aluminio", 4, mini=True)
    m.quad((-x, y, CH), (-x, -y, CH), (x, -y, CH), (x, y, CH), "container", col=True)
    m.quad((-x, -y + e, CH - .1), (-x, y - e, CH - .1), (x, y - e, CH - .1), (x, -y + e, CH - .1), "container", col=True)
    m.quad((-x, -y, .16), (x, -y, .16), (x, y, .16), (-x, y, .16), "tabua_velha", gira=True, col=True)
    for s in (-1, 1):
        m.caixa(s * x - (.12 if s > 0 else 0), -y, 0, s * x + (.12 if s < 0 else 0), y, .16, "container", "z", mini=True)
        m.caixa(s * x - (.12 if s > 0 else 0), -y, CH - .12, s * x + (.12 if s < 0 else 0), y, CH, "container", mini=True)
        vao(m, (s * (x - .1), 0, CH / 2 + .05), (s, 0, 0), CW - .1, CH - .2)
    for i in range(5):  # lâmpadas de obra
        a = -9.6 + 4.8 * i
        m.torno([(0, -.10), (.05, -.06), (.05, .0), (0, .03)], "luz", 6, (a, .0, CH - .16))
        m.luzes.append(((a, 0, CH - .45), 110))
    volume(m, -x, -y, 0, x, y, CH)
    return m


# ------------------------------------------------------------------ guindastes

GV = 8.0        # meia bitola (trilhos do mar e da terra)
GX = 8.0        # meia largura entre as pernas
GZ = 30.6       # face de baixo das vigas da lança


def guindaste():
    """Portêiner: pernas, pórtico, viga traseira, casa de máquinas e torre. O mar fica em -Y."""
    m = Peca("porto_guindaste")
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * GX, sy * GV
            m.caixa(x - .6, y - .7, 2.9, x + .6, y + .7, 13, AZ, "zZ", col=True)
            m.caixa(x - .5, y - .55, 13, x + .5, y + .55, GZ - 1.4, AZ, "zZ", col=True)
            m.caixa(x - 3.3, y - .42, .75, x + 3.3, y + .42, 1.5, AM, col=True)
            with m.detalhe():
                for k in range(4):
                    m.tubo((x - 2.6 + 1.73 * k, y - .22, .42), (x - 2.6 + 1.73 * k, y + .22, .42), .42, .42, "ferro", 10, True, mini=True)
            m.caixa_col(x - 3.3, y - .4, 0, x + 3.3, y + .4, .8)
        x = sx * GX
        m.caixa(x - .55, -GV + .7, 11.8, x + .55, GV - .7, 13.4, AZ, "yY", col=True)
        m.tubo((x, -GV, 13.4), (x, GV, GZ - 1.6), .34, .34, AZ, 8, col=True)
        m.caixa(x - .45, -GV + .5, GZ - 2.6, x + .45, GV - .5, GZ - 1.4, AZ, "yY", col=True)
    for sy in (-1, 1):
        y = sy * GV
        m.caixa(-GX - 1.4, y - .6, 1.5, GX + 1.4, y + .6, 2.9, AZ, col=True)
        for k in range(8):  # listras de segurança na viga de baixo
            m.caixa(-GX + .6 + 2.0 * k, y - .62, 1.52, -GX + 1.5 + 2.0 * k, y + .62, 2.0, AM, "zZ", mini=True)
        m.caixa(-GX + .6, y - .5, 11.9, GX - .6, y + .5, 13.2, AZ, "xX", col=True)
        m.caixa(-GX - .5, y - .6, GZ - 1.4, GX + .5, y + .6, GZ, AZ, col=True)
    for sx in (-1, 1):  # vigas gêmeas por onde corre o carrinho
        x = sx * 2.4
        m.caixa(x - .4, -10, GZ, x + .4, 24, GZ + 1.7, BR, col=True)
        with m.detalhe():
            corrimao(m, (sx * 3.5, -10, GZ + .1), (sx * 3.5, 24, GZ + .1), passo=3.4)
        m.caixa(sx * 2.8 - (.75 if sx < 0 else 0), -10, GZ, sx * 2.8 + (.75 if sx > 0 else 0), 24, GZ + .10, "chapa_xadrez", col=True)
        # torre: das pernas do mar ao topo, e tirantes até a ponta de trás
        m.tubo((sx * GX, -GV, GZ), (sx * 1.7, -GV - .6, 47), .46, .34, AZ, 8, col=True)
        m.tubo((sx * GX * .9, GV - 1, GZ), (sx * 1.7, -GV - .6, 46.6), .26, .26, AZ, 6)
        m.tubo((sx * 2.4, 23, GZ + 1.7), (sx * 1.7, -GV - .4, 46.8), .12, .12, AZ, 5, mini=True)
    for y in (-9.6, 23.6, 7.0, 15.0):
        m.caixa(-2.0, y - .35, GZ + .2, 2.0, y + .35, GZ + 1.5, BR, "xX", mini=True)
    m.caixa(-2.3, -GV - 1.1, 46.4, 2.3, -GV - .1, 47.6, AZ, mini=True, col=True)
    m.tubo((0, -GV - .6, 47.6), (0, -GV - .6, 50.4), .07, .03, BR, 5, mini=True)
    m.torno([(0, 0), (.16, .04), (.16, .3), (0, .38)], "luz_vermelha", 8, (0, -GV - .6, 50.4))
    z = GZ + 1.7  # casa de máquinas
    m.caixa(-4.6, 9.0, z, 4.6, 20.4, z + 4.2, "telha_metal", "zZ", col=True)
    m.caixa(-4.8, 8.8, z + 4.2, 4.8, 20.6, z + 4.5, BR, col=True)
    for g in (90, -90):
        with m.em(0, 14.7, z + 2.2, giro=g):
            placa(m, "guindaste", 0, -4.64, 0, 8.2, False)
    with m.detalhe():
        for k in range(3):
            m.caixa(-2.6 + 2.0 * k, 8.94, z + 2.6, -1.4 + 2.0 * k, 9.0, z + 3.5, "vidro_carro", mini=True)
        # escada em zigue-zague na perna de terra
        for k in range(9):
            z0, z1 = 2.9 + 3.0 * k, 5.9 + 3.0 * k
            a, b = (GV + .9, GV + 3.9) if k % 2 == 0 else (GV + 3.9, GV + .9)
            for w in (GX - .55, GX + .35):
                m.tubo((w, a, z0), (w, b, z1), .05, .05, BR, 4, mini=True)
                m.tubo((w, a, z0 + 1), (w, b, z1 + 1), .025, .025, BR, 4, mini=True)
            for i in range(10):
                t = i / 10
                m.caixa(GX - .5, a + (b - a) * t - .11, z0 + 3 * t + .1, GX + .3, a + (b - a) * t + .11, z0 + 3 * t + .13, "chapa_xadrez", mini=True)
            m.caixa(GX - .6, min(b, b + .8 * (1 if k % 2 == 0 else -1)), z1 - .04, GX + .4, max(b, b + .8 * (1 if k % 2 == 0 else -1)), z1, "chapa_xadrez", mini=True)
        for sx in (-1, 1):  # refletores sob a viga
            for y in (-6, 2, 10):
                m.caixa(sx * 4.4 - .25, y - .2, GZ - .35, sx * 4.4 + .25, y + .2, GZ - .05, "luz", mini=True)
    placa(m, "cuidado", GX - 3.0, -GV - .63, 12.5, .95, False)
    with m.em(giro=180):
        placa(m, "terminal", 0, -GV - .52, 12.55, 9.0, False)
    vao(m, (0, 0, 7.3), (1, 0, 0), 14.4, 8.6)
    return m


def lanca():
    """Lança do portêiner. A origem é a dobradiça; vai até y = -38."""
    m = Peca("porto_lanca")
    for sx in (-1, 1):
        x = sx * 2.4
        m.caixa(x - .4, -38, 0, x + .4, -.1, 1.7, BR, col=True)
        m.caixa(x - .41, -38, 0, x + .41, -34.5, 1.71, "vermelho_trem", mini=True)
        m.caixa(sx * 2.8 - (.75 if sx < 0 else 0), -38, 0, sx * 2.8 + (.75 if sx > 0 else 0), -.1, .10, "chapa_xadrez")
        with m.detalhe():
            corrimao(m, (sx * 3.5, -38, .1), (sx * 3.5, -.1, .1), passo=3.8)
        for y in (-19.5, -36.5):
            m.caixa(x - .25, y - .4, 1.7, x + .25, y + .4, 2.5, AZ, mini=True)
    for k in range(5):
        y = -37.6 + 9.2 * k
        m.caixa(-2.0, y - .3, .2, 2.0, y + .3, 1.5, BR, "xX", mini=True)
    for sx in (-1, 1):
        m.torno([(0, 0), (.14, .04), (.14, .26), (0, .34)], "luz_vermelha", 8, (sx * 2.4, -37.9, 1.7))
    return m


def tirantes():
    """Tirantes que seguram a lança baixada (origem na dobradiça)."""
    m = Peca("porto_tirantes")
    for sx in (-1, 1):
        a = (sx * 1.7, 1.6, 15.6)
        for y in (-19.5, -36.5):
            m.tubo(a, (sx * 2.4, y, 2.4), .13, .13, AZ, 6, mini=True)
    return m


def carrinho():
    """Carrinho e cabine do operador, pendurados na lança (origem na face de baixo das vigas)."""
    m = Peca("porto_carrinho")
    m.caixa(-3.3, -2.9, -.75, 3.3, 2.9, -.25, AM)
    for sx in (-1, 1):
        for y in (-2.2, 2.2):
            m.tubo((sx * 2.1, y, .06), (sx * 2.75, y, .06), .34, .34, "ferro", 8, True, mini=True)
    m.caixa(1.1, -5.5, -3.5, 3.5, -3.0, -1.0, BR)
    q = [(1.2, -5.52, -3.3), (3.4, -5.52, -3.3), (3.4, -5.52, -1.6), (1.2, -5.52, -1.6)]
    m.quad(*q, "vidro_carro")
    m.quad((1.2, -3.2, -3.52), (3.4, -3.2, -3.52), (3.4, -5.4, -3.52), (1.2, -5.4, -3.52), "vidro_carro")
    for sx, f in ((3.52, 1), (1.08, -1)):
        w = [(sx, -5.3, -3.1), (sx, -3.3, -3.1), (sx, -3.3, -1.7), (sx, -5.3, -1.7)]
        m.quad(*(w if f > 0 else [w[1], w[0], w[3], w[2]]), "vidro_carro")
    m.caixa(1.9, -4.0, -1.0, 2.7, -2.7, -.7, BR, mini=True)
    return m


def spreader():
    """Quadro que agarra o contêiner (origem no topo do contêiner)."""
    m = Peca("porto_spreader")
    for y in (-1.0, 1.0):
        m.caixa(-3.0, y - .16, .10, 3.0, y + .16, .46, AM, mini=True)
    m.caixa(-6.0, -.45, .12, 6.0, .45, .52, AM, mini=True)
    for sx in (-1, 1):
        m.caixa(sx * 6.0 - .16, -1.2, .04, sx * 6.0 + .16, 1.2, .44, AM, mini=True)
    m.caixa(-2.0, -1.15, .5, 2.0, 1.15, .95, AZ, mini=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tubo((sx * 1.6, sy * .85 - .12, 1.1), (sx * 1.6, sy * .85 + .12, 1.1), .3, .3, "ferro", 8, True, mini=True)
    return m


def cabos():
    """Quatro cabos com 1 m de altura; o jogo estica até o carrinho."""
    m = Peca("porto_cabos")
    for sx in (-1.6, 1.6):
        for sy in (-.85, .85):
            m.tubo((sx, sy, 0), (sx, sy, 1), .03, .03, "ferro", 3, mini=True)
    return m


def rtg():
    """Pórtico sobre pneus que empilha contêineres: 23,2 m de vão ao longo de Y."""
    m = Peca("porto_rtg")
    V, X, H = 11.6, 4.4, 17.6
    for sy in (-1, 1):
        y = sy * V
        m.caixa(-X - 1.6, y - .45, 1.35, X + 1.6, y + .45, 2.15, AM, col=True)
        for sx in (-1, 1):
            m.caixa(sx * X - .42, y - .40, 2.15, sx * X + .42, y + .40, H, AM, "zZ", col=True)
            m.tubo((sx * X, y, 6.6), (sx * (X - 3.4), y, 2.1), .16, .16, AM, 5, mini=True)
            for k in (-.95, .95):
                m.tubo((sx * X + k, y - .32, .78), (sx * X + k, y + .32, .78), .78, .78, "borracha", 14, True, mini=True)
            m.caixa_col(sx * X - 1.7, y - .35, 0, sx * X + 1.7, y + .35, 1.4)
        m.caixa(-X, y - .32, H - 1.1, X, y + .32, H - .2, AM, "xX", col=True)
    for sx in (-1, 1):
        m.caixa(sx * 3.0 - .42, -V - .8, H, sx * 3.0 + .42, V + .8, H + 1.5, AM, col=True)
        with m.detalhe():
            corrimao(m, (sx * 4.0, -V, H + 1.5), (sx * 4.0, V, H + 1.5), passo=3.8)
    for y in (-V - .5, V + .5):
        m.caixa(-2.6, y - .25, H + .1, 2.6, y + .25, H + 1.3, AM, "xX", mini=True)
    # gerador, carrinho e cabine
    m.caixa(X + .7, V - 3.6, 2.2, X + 2.0, V - .6, 4.4, BR, col=True)
    m.caixa(-X + .6, -V - 1.0, 2.3, X - .6, -V - .48, 4.0, BR, mini=True)
    with m.em(0, 3.4, 0):
        m.caixa(-3.5, -2.2, H + 1.5, 3.5, 2.2, H + 1.9, BR)
        m.caixa(-1.8, -1.6, H + 1.9, 1.8, 1.6, H + 3.2, BR)
        m.caixa(3.5, -1.6, H - 1.6, 5.4, .8, H + .6, BR, col=True)
        m.quad((3.6, -1.62, H - 1.4), (5.3, -1.62, H - 1.4), (5.3, -1.62, H), (3.6, -1.62, H), "vidro_carro")
        m.quad((5.42, -1.5, H - 1.4), (5.42, .7, H - 1.4), (5.42, .7, H), (5.42, -1.5, H), "vidro_carro")
        m.quad((3.6, .7, H - 1.62), (5.3, .7, H - 1.62), (5.3, -1.5, H - 1.62), (3.6, -1.5, H - 1.62), "vidro_carro")
    with m.em(0, 0, 0, giro=90):
        placa(m, "guindaste", 0, -3.45, H + .75, 5.4, False)
    with m.em(0, 0, 0, giro=-90):
        placa(m, "guindaste", 0, -3.45, H + .75, 5.4, False)
    vao(m, (0, 0, 9.6), (1, 0, 0), 2 * V - 1.4, 2 * 7.6)
    return m


# ------------------------------------------------------------------ barcos

def casco(m, ys, linhas, meia, topo, mats, conves=None, popa=True, solido=3):
    """Casco por seções. ys da popa à proa; linhas = frações da altura; meia(y, f) = meia largura; topo(y) = altura do convés."""
    zmin = linhas[0]
    P = {s: [] for s in (-1, 1)}
    for y in ys:
        zt = topo(y)
        for s in (-1, 1):
            P[s].append([(s * meia(y, f), y, zmin + (zt - zmin) * f) for f in linhas[1]])
    for s in (-1, 1):
        G = P[s] if s < 0 else P[s][::-1]
        m.malha_grade(G, lambda i, j: mats(j))
        passo = [k for k in range(0, len(ys), solido)]
        if passo[-1] != len(ys) - 1:
            passo.append(len(ys) - 1)
        nf = len(linhas[1]) - 1
        for a, b in zip(passo, passo[1:]):
            m.colide([P[s][a][0], P[s][b][0], P[s][b][nf], P[s][a][nf]])
    if popa:  # espelho de popa
        a, b = P[-1][0], P[1][0]
        for j in range(len(a) - 1):
            m.quad(a[j], b[j], b[j + 1], a[j + 1], mats(j))
        m.colide([a[0], b[0], b[-1], a[-1]])
    a, b = P[-1][-1], P[1][-1]  # roda de proa
    for j in range(len(a) - 1):
        m.quad(b[j], a[j], a[j + 1], b[j + 1], mats(j))
    if conves:
        for i in range(len(ys) - 1):
            q = [P[-1][i][-1], P[1][i][-1], P[1][i + 1][-1], P[-1][i + 1][-1]]
            z = conves[1]
            q = [(p[0] * .985, p[1], p[2] - z) for p in q]
            m.quad(*q, conves[0], origem=(0, q[0][1]))
            m.colide(q)
    return P


def navio():
    """Porta-contêineres de 140 m. A carga vem por cima, em cópias do contêiner."""
    m = Peca("porto_navio")
    L, B, ZD = 70.0, 12.0, 8.6

    def meia(y, f):
        proa, popa_ = max(0, (y - 40) / 30), max(0, (-48 - y) / 22)
        cima = B * (1 - proa ** 2.3) ** .75 * (1 - .10 * popa_ ** 2) + .12
        fina = max(0, (y - 22) / 45)
        agua = B * max(0, 1 - min(fina, 1) ** 1.7) * (1 - .72 * popa_ ** 1.5) + .12
        k = f ** (1.0 + .8 * min(1, proa + popa_))
        return agua + (cima - agua) * min(1, k * 1.15)
    ys = [-70, -66, -60, -54, -48, -36, -20, 0, 16, 26, 34, 40, 45, 50, 52, 54, 58, 62, 65, 67.5, 69.4, 70]
    topo = lambda y: ZD + 2.7 * float(np.clip((y - 50) / 4, 0, 1)) + .9 * float(np.clip((y - 54) / 16, 0, 1))
    fr = [0, .235, .28, .45, .62, .80, 1.0]
    casco(m, ys, (-2.0, fr), meia, topo, lambda j: "casco_fundo" if j < 1 else "navio_branco" if j == 1 else "casco", ("conves", .0))
    m.bloco(0, 66.5, -1.5, 3.4, 13, 4.6, "casco_fundo", 2.3, 14)
    for s in (-1, 1):  # borda falsa da proa
        for y0, y1 in ((54, 58), (58, 62), (62, 65), (65, 67.5), (67.5, 69.4)):
            a, b = (s * meia(y0, 1), y0, topo(y0)), (s * meia(y1, 1), y1, topo(y1))
            q = [a, b, (b[0], b[1], b[2] + 1.1), (a[0], a[1], a[2] + 1.1)]
            m.quad(*(q if s < 0 else [q[1], q[0], q[3], q[2]]), "casco", col=True)
            m.quad(*([q[1], q[0], q[3], q[2]] if s < 0 else q), "navio_branco")
        with m.em(0, 0, 0, giro=90 * s):
            placa(m, "navio", s * 22.0, -B - .17, 6.0, 13.5, False)
            placa(m, "calado", s * 14.0, -B - .16, 1.7, .55, False)
        with m.detalhe():
            corrimao(m, (s * 11.7, -69, ZD), (s * 11.7, 49.5, ZD), mat="cinza_navio", passo=3.2)
            for y in (57, -65):
                for k in (-1, 1):
                    m.tubo((s * 4.6, y + k * .6, topo(y)), (s * 4.6, y + k * .6, topo(y) + .9), .24, .24, "ferro", 8, True, mini=True)
    with m.em(0, -70, 0):
        placa(m, "navio_popa", 0, -.05, 6.4, 8.0, False)
    # escotilhas e pontes de peação entre as pilhas
    for i in range(7):
        yc = 43 - 13.4 * i
        w = 11.4 if i else 10.2
        m.caixa(-w, yc - 6.1, ZD, w, yc + 6.1, ZD + 1.45, "conves", "z", col=True)
        if i < 6:
            y = yc - 6.7
            for zz in (ZD + 2.9, ZD + 5.5):
                m.caixa(-11.6, y - .42, zz, 11.6, y + .42, zz + .18, "cinza_navio")
            for k in range(6):
                x = -11.5 + 4.6 * k
                m.caixa(x - .12, y - .36, ZD, x + .12, y + .36, ZD + 6.6, "cinza_navio", "zZ", mini=True)
            m.caixa_col(-11.6, y - .4, ZD, 11.6, y + .4, ZD + 5.7)
    with m.detalhe():
        m.tubo((0, 63, topo(63)), (0, 63, topo(63) + 9), .22, .12, "navio_branco", 8, mini=True)
        m.caixa(-2.6, 58.5, topo(60), 2.6, 60.5, topo(60) + 1.3, "cinza_navio", mini=True)
    # castelo de popa: dois blocos com a passagem no meio, cinco conveses e a ponte de comando
    BR_ = "navio_branco"
    y0, y1, ya, yb = -57.5, -45.5, -53.6, -49.6
    for a, b in ((y0, ya), (yb, y1)):
        m.caixa(-10, a, ZD, 10, b, ZD + 3.9, BR_, "zZ", col=True)
    zt = ZD + 3.9
    m.caixa(-10, y0, zt, 10, y1, zt + 14.5, BR_, "Z", col=True)
    for k in range(5):
        z = zt + 2.9 * k
        m.caixa(-10.9, y0 - .7, z - .10, 10.9, y1 + .7, z + .08, BR_)
        with m.detalhe():
            for s in (-1, 1):
                corrimao(m, (s * 10.8, y0 - .6, z + .08), (s * 10.8, y1 + .6, z + .08), mat="cinza_navio", passo=3)
        for s, g in ((1, 0), (-1, 180)):  # janelas da frente e de trás
            with m.em(0, (y0 + y1) / 2, 0, giro=g):
                for i in range(9):
                    x = -8.4 + 2.1 * i
                    m.quad((x - .42, -6.02, z + 1.2), (x + .42, -6.02, z + 1.2), (x + .42, -6.02, z + 2.1), (x - .42, -6.02, z + 2.1), "janela_navio")
            with m.em(0, (y0 + y1) / 2, 0, giro=90 * s):
                for i in range(5):
                    x = -4.4 + 2.2 * i
                    m.quad((x - .40, -10.02, z + 1.2), (x + .40, -10.02, z + 1.2), (x + .40, -10.02, z + 2.1), (x - .40, -10.02, z + 2.1), "janela_navio")
    zp = zt + 14.5
    m.caixa(-13.2, y0 + 3.2, zp - .12, 13.2, y1 + .8, zp + .1, BR_, col=True)
    m.caixa(-10.4, y0 + 3.6, zp + .1, 10.4, y1 + .3, zp + 3.0, BR_, "zZ", col=True)
    for s in (-1, 1):  # asas da ponte
        a, b = sorted((s * 10.4, s * 13.1))
        m.caixa(a, y1 - 2.6, zp + .1, b, y1 + .3, zp + 1.25, BR_, "z", col=True)
    m.caixa(-11.0, y0 + 3.2, zp + 3.0, 11.0, y1 + .9, zp + 3.25, BR_, col=True)
    m.quad((10.0, y1 + .33, zp + 1.25), (-10.0, y1 + .33, zp + 1.25), (-10.0, y1 + .33, zp + 2.6), (10.0, y1 + .33, zp + 2.6), "vidro_carro")
    for s in (-1, 1):
        q = [(s * 10.43, y0 + 4.2, zp + 1.25), (s * 10.43, y1, zp + 1.25), (s * 10.43, y1, zp + 2.6), (s * 10.43, y0 + 4.2, zp + 2.6)]
        m.quad(*(q if s > 0 else [q[1], q[0], q[3], q[2]]), "vidro_carro")
    m.tubo((0, -50, zp + 3.2), (0, -50, zp + 10), .30, .14, BR_, 8, mini=True)
    for z, w in ((zp + 6, 2.6), (zp + 8, 1.8)):
        m.caixa(-w, -50.2, z, w, -49.8, z + .22, BR_, mini=True)
    m.torno([(0, 0), (.75, .2), (.85, .8), (.5, 1.35), (0, 1.5)], BR_, 12, (5.6, -51, zp + 3.25))
    m.torno([(0, 0), (.14, .04), (.14, .26), (0, .34)], "luz_vermelha", 8, (0, -50, zp + 10))
    m.caixa(-3.4, -63.5, ZD, 3.4, -58.4, zp + 1.5, "casco", "z", col=True)  # chaminé
    m.caixa(-3.45, -63.55, zp - 2.6, 3.45, -58.35, zp - .8, "vermelho_trem", "zZ")
    for x in (-1.6, 0, 1.6):
        m.tubo((x, -61, zp + 1.5), (x, -61.4, zp + 3.2), .42, .42, "ferro", 8, True, mini=True)
    for s in (-1, 1):  # baleeiras
        m.bloco(s * 11.4, -51.5, zt + 4.9, 2.5, 7.4, 2.3, "laranja", 3.0, 12)
        for y in (-54, -49):
            m.caixa(s * 11 - .6, y - .12, zt + 3.0, s * 11 + .6, y + .12, zt + 3.4, "cinza_navio", mini=True)
    for s in (-1, 1):
        vao(m, (s * 9.8, (ya + yb) / 2, ZD + 1.9), (s, 0, 0), yb - ya, 3.7)
    volume(m, -10, ya, ZD, 10, yb, ZD + 3.9)
    return m


def meia_barco(L, W, fina=.25, popa=.86, agua=.80):
    def f_(y, f):
        t = y / (L / 2)
        k = max(0, (t - fina) / (1 - fina))
        cima = W / 2 * (1 - k ** 2.2) ** .8 * (1 - (1 - popa) * max(0, -t) ** 2) + .05
        ka = max(0, (t - fina + .22) / (1.12 - fina))
        a = W / 2 * agua * max(0, 1 - min(1, ka) ** 1.8) * (1 - .3 * max(0, -t) ** 3) + .05
        return a + (cima - a) * min(1, f ** .8)
    return f_


def pesqueiro():
    """Traineira de 13 m com casaria à ré, mastro e guincho."""
    m = Peca("porto_pesqueiro")
    L, W = 13.0, 4.2
    ys = [-6.5, -5, -3, -.5, 1.5, 3, 4.2, 5.2, 6.0, 6.45]
    topo = lambda y: 1.25 + 1.15 * max(0, y / 6.5) ** 2 + .18 * max(0, -y / 6.5) ** 2
    P = casco(m, ys, (-.9, [0, .38, .55, .86, 1.0]), meia_barco(L, W, .1), topo, lambda j: "casco_fundo" if j < 1 else "barco" if j < 3 else "branco", ("tabua_velha", .62))
    for s in (-1, 1):  # face de dentro da borda e verdugo
        for i in range(len(ys) - 1):
            a, b = P[s][i][-1], P[s][i + 1][-1]
            q = [(a[0] * .985, a[1], a[2] - .62), (b[0] * .985, b[1], b[2] - .62), (b[0], b[1], b[2]), (a[0], a[1], a[2])]
            m.quad(*(q[::-1] if s < 0 else q), "branco")
            m.tubo(a, b, .05, .05, "barco", 5, mini=True)
    with m.em(0, -2.6, .7):  # casaria
        m.caixa(-1.35, -1.6, 0, 1.35, 1.5, 2.25, "branco", "z", col=True)
        m.caixa(-1.6, -1.95, 2.25, 1.6, 1.95, 2.37, "barco", col=True)
        m.quad((1.15, 1.52, 1.15), (-1.15, 1.52, 1.15), (-1.15, 1.52, 1.95), (1.15, 1.52, 1.95), "vidro_carro")
        for s in (-1, 1):
            q = [(s * 1.37, -1.2, 1.15), (s * 1.37, 1.2, 1.15), (s * 1.37, 1.2, 1.95), (s * 1.37, -1.2, 1.95)]
            m.quad(*(q if s > 0 else [q[1], q[0], q[3], q[2]]), "vidro_carro")
        m.torno([(0, 0), (.13, .02), (.13, .2), (0, .26)], "luz", 6, (0, 1.6, 2.37))
        m.tubo((0, -.8, 2.37), (0, -.8, 5.2), .06, .04, "branco", 6, mini=True)
        with m.em(0, 0, 1.62, giro=180):
            placa(m, "pesqueiro", 0, -1.55, .52, 1.9, False)
    m.tubo((0, .4, .6), (0, .4, 6.2), .10, .07, "madeira", 8, mini=True)  # mastro de carga
    m.tubo((0, .5, 1.8), (0, 4.6, 4.4), .07, .05, "madeira", 6, mini=True)
    for a, b in (((0, .4, 6.1), (0, 6.2, 2.4)), ((0, .4, 6.1), (0, -4.0, 3.1)), ((0, 4.6, 4.4), (0, .4, 6.1)), ((0, .4, 6.0), (1.9, -.4, 1.2)), ((0, .4, 6.0), (-1.9, -.4, 1.2))):
        m.tubo(a, b, .012, .012, "ferro", 3, mini=True)
    m.tubo((-.7, 1.3, 1.0), (.7, 1.3, 1.0), .28, .28, "rede", 10, True, mini=True)
    for x, y, c in ((-.9, 2.8, (.8, .18, .06)), (-.3, 3.0, (.05, .2, .5)), (.8, 2.6, (.8, .18, .06)), (.9, -5.2, (.9, .5, .05)), (-.8, -5.3, (.05, .2, .5))):
        m.tinta = (*c, 1)
        m.caixa(x - .3, y - .2, .66, x + .3, y + .2, 1.0, "caixa_plastica", mini=True)
    m.tinta = (1, 1, 1, 1)
    m.caixa_col(-.2, .2, .6, .2, .6, 6)
    return m


def veleiro():
    """Veleiro de 10 m na marina, com as velas recolhidas."""
    m = Peca("porto_veleiro")
    ys = [-4.8, -3.6, -2, 0, 1.6, 2.9, 3.9, 4.6, 5.0]
    topo = lambda y: 1.05 + .28 * max(0, y / 5) ** 2
    casco(m, ys, (-.5, [0, .36, .48, .9, 1.0]), meia_barco(10, 3.2, .0, .72, .78), topo, lambda j: "casco_fundo" if j < 1 else "navio_branco" if j != 1 else "barco", ("tabua_velha", .02))
    m.bloco(0, .5, 1.22, 1.9, 4.6, .8, "navio_branco", 3.2, 14)
    for s in (-1, 1):
        q = [(s * .93, -.8, 1.24), (s * .93, 1.5, 1.24), (s * .90, 1.4, 1.46), (s * .90, -.7, 1.46)]
        m.quad(*(q if s > 0 else [q[1], q[0], q[3], q[2]]), "vidro_carro")
    m.tubo((0, 1.0, 1.4), (0, 1.0, 13.2), .075, .055, "aluminio", 8, mini=True)
    m.tubo((0, .9, 2.4), (0, -3.2, 2.3), .05, .05, "aluminio", 6, mini=True)
    m.tubo((0, .7, 2.55), (0, -3.1, 2.42), .19, .13, "azul_porto", 8, True, mini=True)
    m.tubo((0, 4.7, 1.5), (0, 1.05, 12.6), .05, .035, "vela", 5, mini=True)
    for a, b in (((0, -4.6, 1.1), (0, 1, 13.1)), ((1.45, .7, 1.1), (.0, 1, 12.0)), ((-1.45, .7, 1.1), (0, 1, 12.0))):
        m.tubo(a, b, .010, .010, "aluminio", 3, mini=True)
    m.tubo((-.8, 1.0, 7.4), (.8, 1.0, 7.4), .025, .025, "aluminio", 4, mini=True)
    m.caixa_col(-.08, .92, 1.2, .08, 1.08, 13)
    return m


def rebocador():
    """Rebocador de 22 m: casco preto, verdugo de pneus, casaria alta e chaminé."""
    m = Peca("porto_rebocador")
    ys = [-11, -9.5, -6, -2, 2, 5, 7.4, 9.2, 10.4, 11]
    topo = lambda y: 1.7 + 1.9 * max(0, y / 11) ** 1.8
    casco(m, ys, (-1.2, [0, .42, .52, .84, 1.0]), meia_barco(22, 7.4, .15, .88, .86), topo, lambda j: "casco_fundo" if j < 1 else "loco_preto" if j < 3 else "amarelo", ("conves", .55))
    for s in (-1, 1):
        for i in range(9):  # pneus
            y = -9 + 2.1 * i
            x = s * (meia_barco(22, 7.4, .15, .88, .86)(y, .8) + .10)
            m.tubo((x - .02 * s, y, .85), (x + .22 * s, y, .85), .46, .40, "borracha", 8, True, mini=True)
    m.bloco(0, 11.0, 2.4, 2.6, 1.0, 1.6, "borracha", 3, 10)
    m.caixa(-2.5, -2.6, 1.3, 2.5, 5.2, 3.9, "navio_branco", "z", col=True)
    m.caixa(-2.7, -2.8, 3.9, 2.7, 5.4, 4.02, "navio_branco", col=True)
    m.caixa(-1.9, .4, 4.0, 1.9, 4.4, 6.5, "navio_branco", "z", col=True)
    m.caixa(-2.2, .1, 6.5, 2.2, 4.8, 6.65, "amarelo", col=True)
    with m.em(0, 2.4, 0):
        for g, w, d in ((0, 1.7, 2.02), (180, 1.7, 2.02), (90, 1.8, 1.92), (-90, 1.8, 1.92)):
            with m.em(giro=g):
                m.quad((-w, -d, 5.2), (w, -d, 5.2), (w, -d, 6.2), (-w, -d, 6.2), "vidro_carro")
    for s in (-1, 1):
        with m.em(0, 1.4, 0, giro=90 * s):
            for i in range(4):
                x = -2.6 + 1.6 * i
                m.quad((x - .25, -2.52, 2.5), (x + .25, -2.52, 2.5), (x + .25, -2.52, 3.0), (x - .25, -2.52, 3.0), "janela_navio")
            placa(m, "rebocador", 0, -2.53, 3.45, 3.0, False)
        m.tubo((s * 1.5, -1.6, 4.0), (s * 1.5, -1.7, 6.6), .48, .42, "amarelo", 10, True, mini=True)
        m.tubo((s * 1.5, -1.7, 6.6), (s * 1.5, -1.75, 7.0), .36, .36, "ferro", 10, True, mini=True)
    m.tubo((0, 1.6, 6.6), (0, 1.4, 10.6), .10, .06, "navio_branco", 6, mini=True)
    m.caixa(-.9, 1.4, 8.6, .9, 1.6, 8.74, "navio_branco", mini=True)
    m.torno([(0, 0), (.13, .04), (.13, .22), (0, .3)], "luz_vermelha", 8, (0, 1.4, 10.6))
    m.tubo((-1.1, -5.6, 1.9), (1.1, -5.6, 1.9), .55, .55, "ferro", 12, True, mini=True)
    m.caixa_col(-2.0, -2.4, 4.0, 2.0, -1.0, 7.0)
    return m


# ------------------------------------------------------------------ construções

def armazem():
    """Armazém de tijolos de 1908: 16 x 22 m, porta em arco nas duas pontas, tesouras de ferro e carga empilhada."""
    m = Peca("porto_armazem")
    L, P, e, H, R = 16.0, 22.0, .45, 6.0, 3.8
    pt = arco(L / 2, .01, 4.6, 5.0, 1.3, 12)
    for giro in (0, 180):
        with m.em(giro=giro):
            ol = [(L / 2 + .75 * math.cos(2 * math.pi * i / 16), H + 1.55 + .75 * math.sin(2 * math.pi * i / 16)) for i in range(16)]
            js = [arco(u, 1.5, 1.4, 2.8, .5, 8) for u in (2.4, 13.6)]
            m.parede((-L / 2, -P / 2), (L / 2, -P / 2), e, [(0, 0), (L, 0), (L, H), (L / 2, H + R), (0, H)], [pt, ol] + js, "tijolo", "tijolo", "tijolo")
            with m.em(0, -P / 2, 0):
                moldura(m, [(a - L / 2, b) for a, b in pt], .38, .10, "laje_pedra", True)
                moldura(m, [(a - L / 2, b) for a, b in ol], .20, .08, "laje_pedra")
                for j, u in zip(js, (2.4, 13.6)):
                    moldura(m, [(a - L / 2, b) for a, b in j], .16, .07, "laje_pedra")
                    caixilho(m, u - L / 2, 1.5, 1.4, 2.8, .26, 3, 5)
                for s in (-1, 1):  # porta de correr aberta, pendurada num trilho
                    m.caixa(s * 3.65 - 1.18, -.20, .06, s * 3.65 + 1.18, -.12, 4.7, "pintura", col=True)
                    for z in (.5, 2.4, 4.3):
                        m.caixa(s * 3.65 - 1.14, -.24, z - .09, s * 3.65 + 1.14, -.20, z + .09, "pintura", mini=True)
                    m.tubo((s * 6.6, -.02, 5.0), (s * 6.6, -.5, 5.1), .02, .02, "ferro", 5, mini=True)
                    m.torno([(.20, -.05), (.10, .08), (0, .12)], "ferro_verde", 10, (s * 6.6, -.5, 5.1))
                    m.torno([(0, -.12), (.08, -.08), (.08, -.03), (0, 0)], "luz", 6, (s * 6.6, -.5, 5.1))
                    m.luzes.append((m.P((s * 6.6, -.55, 4.8)), 60))
                m.caixa(-6.0, -.16, 4.86, 6.0, -.06, 5.0, "ferro", mini=True)
                placa(m, "armazem", 0, -.12, H + .10, 3.6)
                for s in (-1, 1):
                    m.caixa(*((L / 2 - .7, -.14, 0, L / 2, 0, H) if s > 0 else (-L / 2, -.14, 0, -L / 2 + .7, 0, H)), "tijolo", "Yz")
            vao(m, (0, -P / 2 + e / 2, 2.5), (0, -1, 0), 4.6, 4.8)
    w = P - 2 * e
    us = [2.65 + 5.26 * i for i in range(4)]
    for s in (1, -1):
        a, b = ((L / 2, -P / 2 + e), (L / 2, P / 2 - e)) if s > 0 else ((-L / 2, P / 2 - e), (-L / 2, -P / 2 + e))
        fs = [arco(u, 2.2, 2.4, 2.6, .6, 8) for u in us]
        m.parede(a, b, e, [(0, 0), (w, 0), (w, H), (0, H)], fs, "tijolo", "tijolo", "tijolo")
        with m.em(s * L / 2, 0, 0, giro=90 * s):
            for f, u in zip(fs, us):
                moldura(m, [(p - w / 2, q) for p, q in f], .18, .07, "laje_pedra")
                caixilho(m, u - w / 2, 2.2, 2.4, 2.6, .26, 5, 5)
            for i in range(5):
                u = -w / 2 + .3 + (w - .6) * i / 4
                m.caixa(u - .3, -.16, 0, u + .3, 0, H - .2, "tijolo", "Yz", col=True)
            m.caixa(-w / 2, -.12, H - .28, w / 2, 0, H, "laje_pedra", "Y")
    inc = R / (L / 2)
    comp = math.hypot(L / 2 + .5, (L / 2 + .5) * inc)
    for s in (-1, 1):
        agua_lisa(m, (0, -P / 2 - .35, H + R + .1), (0, P / 2 + .35, H + R + .1), (s, 0, -inc), comp, "zinco_velho", .06, "tabua_velha", "tabua_velha")
        for y in (-6.6, 0, 6.6):  # claraboias
            x0, x1 = 2.0, 4.6
            z = lambda x: H + R + .17 - x * inc
            q = [(s * x0, y - .9, z(x0)), (s * x0, y + .9, z(x0)), (s * x1, y + .9, z(x1)), (s * x1, y - .9, z(x1))]
            m.quad(*(q if s < 0 else q[::-1]), "vidro_carro")
    m.caixa(-.25, -P / 2 - .35, H + R + .06, .25, P / 2 + .35, H + R + .24, "zinco_velho", mini=True)
    for i in range(4):  # tesouras
        y = -P / 2 + 2.9 + i * 5.4
        zt = lambda x: H + R - .06 - abs(x) * inc
        m.tubo((-L / 2 + e, y, H - .1), (L / 2 - e, y, H - .1), .06, .06, "ferro", 5, mini=True)
        for s in (-1, 1):
            m.tubo((s * (L / 2 - e), y, H - .1), (0, y, zt(0)), .06, .06, "ferro", 5, mini=True)
            for k in (2.6, 5.2):
                m.tubo((s * k, y, H - .1), (s * k, y, zt(k)), .035, .035, "ferro", 4, mini=True)
                m.tubo((s * k, y, H - .1), (s * (k - 2.6), y, zt(k - 2.6)), .035, .035, "ferro", 4, mini=True)
        m.torno([(.40, -.10), (.28, .06), (.08, .20), (0, .24)], "ferro_verde", 12, (0, y, 5.4))
        m.torno([(0, -.16), (.10, -.12), (.10, -.02), (0, .05)], "luz", 8, (0, y, 5.4))
        m.luzes.append(((0, y, 5.1), 260))
    m.caixa(-L / 2 - .2, -P / 2 - .2, -.6, L / 2 + .2, P / 2 + .2, .03, "concreto", "z", col=True)
    rng = np.random.default_rng(8)
    for s in (-1, 1):  # caixotes, sacaria e tonéis dos dois lados do corredor
        y = -P / 2 + 1.8
        while y < P / 2 - 2.6:
            t = rng.integers(0, 3)
            x = s * rng.uniform(5.4, 5.9)
            if t == 0:
                h = float(rng.choice([1.1, 2.2]))
                for k in range(int(h / 1.1)):
                    m.caixa(x - .75, y - .75, .03 + 1.1 * k, x + .75, y + .75, 1.10 + 1.1 * k, "tabua_velha", "z")
                m.caixa_col(x - .75, y - .75, 0, x + .75, y + .75, h)
            elif t == 1:
                for k in range(3):
                    for j in range(3 - k):
                        m.bloco(x + s * .1, y - .7 + .7 * j + .35 * k, .22 + .34 * k, 1.3, .66, .38, "tecido", 3.5, 10)
                m.caixa_col(x - .7, y - 1, 0, x + .7, y + 1, 1.05)
            else:
                for j in range(3):
                    cx, cy = x + (.36 if j == 2 else 0) * -s, y - .4 + .75 * min(j, 1) + (.36 if j == 2 else 0)
                    m.torno([(0, 0), (.29, 0), (.31, .3), (.29, .32), (.31, .62), (.29, .9), (0, .88)], ["azul_caixa", "ferrugem", "ferro_verde"][j], 12, (cx, cy, .03))
                m.caixa_col(x - .7, y - .75, 0, x + .7, y + .75, .92)
            y += rng.uniform(2.3, 3.2)
    volume(m, -L / 2, -P / 2, 0, L / 2, P / 2, H + 2.2)
    return m


def mercado():
    """Mercado do Peixe: 32 x 14 m, arcadas abertas nos quatro lados, telhado de zinco com lanternim e bancas com gelo."""
    m = Peca("porto_mercado")
    L, P, e, H, R = 32.0, 14.0, .42, 5.4, 3.0
    us = [3.6 + 6.2 * i for i in range(5)]
    for giro in (0, 180):
        with m.em(giro=giro):
            fs = [arco(u, .01, 3.9 if i != 2 else 4.4, 4.0 if i != 2 else 4.5, 1.6 if i != 2 else 1.9, 12) for i, u in enumerate(us)]
            m.parede((-L / 2, -P / 2), (L / 2, -P / 2), e, [(0, 0), (L, 0), (L, H), (us[2] + 4.2, H), (us[2] + 4.2, H + 1.0), (us[2], H + 2.3), (us[2] - 4.2, H + 1.0), (us[2] - 4.2, H), (0, H)], fs, "tijolo", "reboco_int", "tijolo")
            with m.em(0, -P / 2, 0):
                for i, (f, u) in enumerate(zip(fs, us)):
                    moldura(m, [(a - L / 2, b) for a, b in f], .30, .09, "branco", True)
                    vao(m, (u - L / 2, e / 2, 2.1 if i != 2 else 2.35), (0, -1, 0), 3.9 if i != 2 else 4.4, 3.9 if i != 2 else 4.4)
                    if i != 2:  # toldo listrado
                        for k in range(8):
                            m.tinta = ((.86, .85, .80, 1), (.03, .16, .34, 1))[k % 2]
                            x0, x1 = u - L / 2 - 2.2 + .55 * k, u - L / 2 - 1.65 + .55 * k
                            m.quad((x0, -1.7, 3.55), (x1, -1.7, 3.55), (x1, -.02, 4.35), (x0, -.02, 4.35), "toldo")
                            m.quad((x1, -1.7, 3.54), (x0, -1.7, 3.54), (x0, -.02, 4.34), (x1, -.02, 4.34), "toldo")
                            m.quad((x0, -1.7, 3.33), (x1, -1.7, 3.33), (x1, -1.7, 3.55), (x0, -1.7, 3.55), "toldo")
                        m.tinta = (1, 1, 1, 1)
                for i in range(6):
                    u = [0, 6.7, 12.9, 19.1, 25.3, 32][i] - L / 2
                    a, b = (u, u + .6) if i == 0 else (u - .6, u) if i == 5 else (u - .3, u + .3)
                    m.caixa(a, -.13, 0, b, 0, H - .2, "tijolo", "Yz")
                m.caixa(-L / 2 - .1, -.18, H - .22, L / 2 + .1, 0, H + .04, "branco", "Y")
                placa(m, "mercado", 0, -.14, H + .52, 7.2)
                m.tubo((-4.3, -.10, H + 1.0), (0, -.10, H + 2.36), .11, .11, "branco", 6, mini=True)
                m.tubo((4.3, -.10, H + 1.0), (0, -.10, H + 2.36), .11, .11, "branco", 6, mini=True)
    w = P - 2 * e
    for s in (1, -1):
        a, b = ((L / 2, -P / 2 + e), (L / 2, P / 2 - e)) if s > 0 else ((-L / 2, P / 2 - e), (-L / 2, -P / 2 + e))
        f = arco(w / 2, .01, 4.0, 4.1, 1.7, 12)
        js = [arco(u, 1.2, 1.5, 2.6, .6, 8) for u in (1.9, w - 1.9)]
        m.parede(a, b, e, [(0, 0), (w, 0), (w, H), (w / 2, H + R), (0, H)], [f] + js, "tijolo", "reboco_int", "tijolo")
        with m.em(s * L / 2, 0, 0, giro=90 * s):
            moldura(m, [(p - w / 2, q) for p, q in f], .30, .09, "branco", True)
            for j, u in zip(js, (1.9, w - 1.9)):
                moldura(m, [(p - w / 2, q) for p, q in j], .16, .07, "branco")
                caixilho(m, u - w / 2, 1.2, 1.5, 2.6, .24, 3, 5)
            placa(m, "peixe", 0, -.12, H + .9, 2.2)
            vao(m, (0, e / 2, 2.15), (0, -1, 0), 4.0, 4.0)
    inc = R / (P / 2)
    k0 = 1.4
    zc = H + R + .1 - k0 * inc
    for s in (-1, 1):
        agua_lisa(m, (-L / 2 - .4, s * k0, zc), (L / 2 + .4, s * k0, zc), (0, s, -inc), math.hypot(P / 2 + .5 - k0, (P / 2 + .5 - k0) * inc), "zinco_velho", .05, "branco", "branco")
        agua_lisa(m, (-L / 2 + 2, 0, H + R + 1.15), (L / 2 - 2, 0, H + R + 1.15), (0, s, -.40), 2.0, "zinco_velho", .04, "branco", "branco")
        for i in range(14):
            x0, x1 = -L / 2 + 2 + 28 * i / 14, -L / 2 + 4 + 28 * i / 14
            for k in (.18, .42, .66):  # venezianas: a luz entra pelo alto
                m.caixa(x0 + .05, s * k0 - .06, zc + k, x1 - .05, s * k0 + .06, zc + k + .03, "branco", "xX", mini=True)
            m.caixa(x0 - .05, s * k0 - .05, zc, x0 + .05, s * k0 + .05, zc + .95, "branco", mini=True)
    for x in (-L / 2 + 2, L / 2 - 2):
        q = [(x, k0, zc), (x, -k0, zc), (x, -k0, zc + .95), (x, 0, zc + 1.5), (x, k0, zc + .95)]
        q = q if x < 0 else q[::-1]
        m.face(q, "branco", [(p[1], p[2]) for p in q])
    m.caixa(-L / 2 - .3, -P / 2 - .3, -.6, L / 2 + .3, P / 2 + .3, .04, "ladrilho_gal", "z", col=True)
    for i in range(4):  # colunas e tesouras de ferro
        x = -9.3 + 6.2 * i
        for s in (-1, 1):
            m.tubo((x, s * 3.4, .04), (x, s * 3.4, H + 1.4), .10, .08, "ferro_verde", 8, mini=True, col=True)
            m.torno([(.20, 0), (.20, .3), (.12, .42), (.10, .6)], "ferro_verde", 8, (x, s * 3.4, .04))
            m.tubo((x, s * 3.4, H + 1.35), (x, 0, H + R - .1), .05, .05, "ferro_verde", 5, mini=True)
            m.tubo((x, s * 3.4, H - .1), (x, s * 6.6, H - .1), .05, .05, "ferro_verde", 5, mini=True)
        m.tubo((x, -3.4, H + .1), (x, 3.4, H + .1), .05, .05, "ferro_verde", 5, mini=True)
    rng = np.random.default_rng(5)
    CORES_P = [(.62, .66, .70), (.55, .60, .66), (.72, .34, .24), (.80, .62, .50), (.40, .46, .52)]
    for i in range(4):  # bancas: duas fileiras, corredor central livre
        for s in (-1, 1):
            x = -9.3 + 6.2 * i
            if abs(x) < 1:
                continue
            with m.em(x, s * 3.4, .04, giro=180 if s < 0 else 0):  # o gelo se inclina para quem está no corredor
                m.caixa(-1.9, -.55, 0, 1.9, .55, .80, "azulejo", "z", col=True)
                m.caixa(-1.98, -.63, .80, 1.98, .63, .88, "aluminio", mini=True, col=True)
                gelo = m.carta(3.7, 1.12)  # os peixes recebem a mesma luz do gelo em que estão
                Q = [(-1.85, -.55), (1.85, -.55), (1.85, .55), (-1.85, .55)]
                m.face([(a, b, .94 + (b + .55) / 1.1 * .18) for a, b in Q], "gelo", [(a + 1.85, b + .55) for a, b in Q], [(a + 1.85, b + .55) for a, b in Q], gelo)
                m.quad((-1.9, .56, .88), (1.9, .56, .88), (1.9, .56, 1.12), (-1.9, .56, 1.12), "aluminio")
                m.quad((1.9, .57, .88), (-1.9, .57, .88), (-1.9, .57, 1.12), (1.9, .57, 1.12), "aluminio")
                with m.detalhe():
                    for j in range(16):  # peixes no gelo
                        px, py = -1.62 + .432 * (j % 8) + rng.uniform(-.05, .05), -.30 + .52 * (j // 8)
                        z = 1.03 + (py + .55) / 1.1 * .18 - .05
                        c = ((.86, .88, .90), (.92, .50, .42), (.90, .78, .50), (.62, .74, .84), (.80, .82, .80))[int(rng.integers(0, 5))]
                        q = rng.uniform(.8, 1.15)
                        g = rng.uniform(-14, 14)
                        lz = [(px + 1.85, py + .55)] * 3
                        m.tinta = (*c, 1)
                        with m.em(px, py, z, giro=g):
                            a, b, h = .10 * q, .24 * q, .05
                            T = [(0, -b, 0), (a, -.02, 0), (0, b * .8, 0), (-a, -.02, 0)]
                            for u, v in zip(T, T[1:] + T[:1]):
                                m.face([u, v, (0, -.02, h)], "peixe", [(0, 0), (.1, 0), (0, .1)], lz, gelo, cores=[(*c, 1)] * 3)
                            m.face([(0, b * .72, .02), (.08 * q, b * 1.15, .01), (-.08 * q, b * 1.15, .01)], "peixe", [(0, 0), (.1, 0), (0, .1)], lz, gelo, cores=[(*c, 1)] * 3)
                        m.tinta = (1, 1, 1, 1)
                m.torno([(.17, -.02), (.10, .10), (.03, .14), (0, .15)], "ferro_verde", 10, (0, 0, 2.5))
                m.torno([(0, -.06), (.05, -.04), (.06, 0), (0, .05)], "luz", 8, (0, 0, 2.5))
                m.tubo((0, 0, 2.6), (0, 0, H - .1), .01, .01, "ferro", 3, mini=True)
                m.luzes.append((m.P((0, 0, 2.3)), 170))
                placa(m, "precos", 0, .30, 2.05, 1.1)
    volume(m, -L / 2, -P / 2, 0, L / 2, P / 2, H + 2)
    return m


def portico():
    """Entrada do bairro: dois pilares de tijolo e uma treliça com o nome, sobre a rua."""
    m = Peca("porto_portico")
    for s in (-1, 1):
        x = s * 5.4
        m.caixa(x - .8, -.8, -.6, x + .8, .8, .7, "laje_pedra", "z", col=True)
        m.caixa(x - .62, -.62, .7, x + .62, .62, 6.4, "tijolo", "zZ", col=True)
        m.caixa(x - .78, -.78, 6.4, x + .78, .78, 6.75, "laje_pedra", col=True)
        m.torno([(.42, 0), (.46, .10), (.20, .22), (.16, .5), (.34, .7), (.36, .98), (.0, 1.3)], "ferro_verde", 12, (x, 0, 6.75))
        m.torno([(0, 0), (.20, .05), (.24, .3), (.14, .5), (0, .55)], "luz", 10, (x, -.82, 4.6))
        m.torno([(0, 0), (.20, .05), (.24, .3), (.14, .5), (0, .55)], "luz", 10, (x, .82, 4.6))
        m.luzes += [((x, -1.0, 4.5), 40), ((x, 1.0, 4.5), 40)]
    for y in (-.28, .28):
        for z in (5.0, 6.35):
            m.tubo((-4.8, y, z), (4.8, y, z), .06, .06, "azul_porto", 6, mini=True)
        for i in range(8):
            x0, x1 = -4.8 + 1.2 * i, -4.8 + 1.2 * (i + 1)
            m.tubo((x0, y, 5.0 if i % 2 else 6.35), (x1, y, 6.35 if i % 2 else 5.0), .035, .035, "azul_porto", 5, mini=True)
    m.caixa_col(-4.8, -.32, 4.95, 4.8, .32, 6.4)
    for g in (0, 180):
        with m.em(giro=g):
            placa(m, "porto", 0, -.42, 5.7, 7.6)
    vao(m, (0, 0, 2.45), (0, -1, 0), 9.4, 4.8)
    return m


def farol():
    """Farol de 1908: casa de pedra com passagem em arco, torre branca de faixas vermelhas e lanterna de vidro."""
    m = Peca("porto_farol")
    L, P, H = 9.0, 6.4, 5.0
    m.parede((-L / 2, -P / 2), (L / 2, -P / 2), P, [(0, 0), (L, 0), (L, H), (0, H)], [arco(L / 2, .01, 3.0, 3.7, None, 12)], "reboco", "reboco", "parede_pedra", topo=True)
    for g in (0, 180):
        with m.em(giro=g):
            with m.em(0, -P / 2, 0):
                moldura(m, arco(0, .01, 3.0, 3.7, None, 12), .34, .10, "laje_pedra", True)
                for s in (-1, 1):
                    a, b = sorted((s * (L / 2 + .08), s * (L / 2 - .6)))
                    m.caixa(a, -.10, 0, b, 0, H - .02, "laje_pedra", "Yz")
                    m.caixa(s * 3.0 - .45, -.03, 1.7, s * 3.0 + .45, .02, 3.1, "pintura", "Y")
                placa(m, "farol", 0, -.12, 4.42, 1.5)
            vao(m, (0, -P / 2 + .2, 1.8), (0, -1, 0), 3.0, 3.6)
        with m.em(giro=g + 90):
            m.caixa(-1.6, -L / 2 - .03, 1.5, -.7, -L / 2 + .02, 3.0, "pintura", "Y")
            m.caixa(.7, -L / 2 - .03, 1.5, 1.6, -L / 2 + .02, 3.0, "pintura", "Y")
    m.caixa(-L / 2 - .25, -P / 2 - .25, H, L / 2 + .25, P / 2 + .25, H + .28, "laje_pedra", col=True)
    m.caixa(-L / 2 - .8, -P / 2 - .8, -1.2, L / 2 + .8, P / 2 + .8, .02, "laje_pedra", "z", col=True)
    z0, z1, r0, r1 = H + .28, 23.0, 2.75, 1.95
    r = lambda z: r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    faixas = [z0, 8.8, 12.4, 16.0, 19.6, z1]
    m.torno([(r0 + .35, 0), (r0 + .30, .35), (r0, .5)], "laje_pedra", 24, (0, 0, z0))
    for i, (a, b) in enumerate(zip(faixas, faixas[1:])):
        m.torno([(r(a), a), (r(b), b)], "farol_branco" if i % 2 == 0 else "farol_vermelho", 24)
    for i in range(4):  # janelinhas em espiral
        z = 7.4 + 4.0 * i
        with m.em(giro=90 * i + 45):
            m.caixa(-.32, -r(z) - .10, z - .55, .32, -r(z) + .15, z + .55, "laje_pedra", mini=True)
            m.quad((-.22, -r(z) - .105, z - .45), (.22, -r(z) - .105, z - .45), (.22, -r(z) - .105, z + .45), (-.22, -r(z) - .105, z + .45), "janela_navio")
    m.torno([(r1, -.9), (2.5, -.25), (3.0, 0), (3.0, .16), (1.5, .16)], "farol_branco", 24, (0, 0, z1))
    n = 20
    for i in range(n):  # guarda-corpo da galeria
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p, q = (2.85 * math.cos(a), 2.85 * math.sin(a), z1 + .16), (2.85 * math.cos(b), 2.85 * math.sin(b), z1 + .16)
        for h in (.5, 1.0):
            m.tubo((p[0], p[1], p[2] + h), (q[0], q[1], q[2] + h), .022, .022, "ferro", 4, mini=True)
        m.tubo(p, (p[0], p[1], p[2] + 1.0), .022, .022, "ferro", 4, mini=True)
    m.torno([(1.75, 0), (1.75, .75), (1.65, .8)], "farol_branco", 20, (0, 0, z1 + .16))
    m.torno([(1.62, 0), (1.62, 2.3)], "vidro_escuro", 12, (0, 0, z1 + .95))
    for i in range(12):
        a = 2 * math.pi * i / 12
        x, y = 1.64 * math.cos(a), 1.64 * math.sin(a)
        m.tubo((x, y, z1 + .95), (x, y, z1 + 3.25), .035, .035, "farol_vermelho", 4, mini=True)
    m.torno([(0, 0), (.55, .1), (.62, .7), (.55, 1.3), (0, 1.4)], "luz_farol", 12, (0, 0, z1 + 1.2))
    m.torno([(2.05, 0), (2.05, .12), (1.7, .55), (.9, 1.15), (.22, 1.4), (.22, 1.6), (.36, 1.75), (.28, 2.05), (0, 2.15)], "farol_vermelho", 20, (0, 0, z1 + 3.25))
    m.tubo((0, 0, z1 + 5.3), (0, 0, z1 + 7.0), .03, .015, "ferro", 4, mini=True)
    for a, b, q in ((z0, 14, r0), (14, z1, r(14))):
        m.caixa_col(-q * .88, -q * .88, a, q * .88, q * .88, b)
    m.caixa_col(-2.6, -2.6, z1 - .2, 2.6, 2.6, z1 + .2)
    m.caixa_col(-1.5, -1.5, z1, 1.5, 1.5, z1 + 5.2)
    m.pontos["lanterna"] = godot((0, 0, z1 + 1.9))
    m.luzes += [((0, -1.6, 3.2), 60), ((0, 1.6, 3.2), 60)]
    volume(m, -1.5, -P / 2, 0, 1.5, P / 2, 3.7)
    return m


def tetrapode():
    m = Peca("porto_tetrapode")
    for d in ((0, 0, 1), (.943, 0, -.333), (-.471, .816, -.333), (-.471, -.816, -.333)):
        m.tubo((0, 0, 0), tuple(1.35 * k for k in d), .56, .36, "concreto_mar", 7, False, mini=True)
        v = Vector(d) * 1.35
        u = Vector(d).orthogonal().normalized()
        w = Vector(d).cross(u)
        P = [tuple(v + (u * math.cos(2 * math.pi * i / 7) + w * math.sin(2 * math.pi * i / 7)) * .36) for i in range(7)]
        m.face(P, "concreto_mar", [(p[0], p[1]) for p in P], [(.05, .05)] * 7, m.mini())
    return m


def pier():
    """Trecho de 8 m do píer de madeira, ao longo de Y; um cavalete no meio. z=0 é o piso."""
    m = Peca("porto_pier")
    C, w = 4.0, 4.0
    rng = np.random.default_rng(4)
    for i in range(20):
        y0, y1 = -C + .4 * i, -C + .4 * (i + 1)
        z = rng.uniform(-.02, .0)
        m.quad((-w / 2, y0 + .015, z), (w / 2, y0 + .015, z), (w / 2, y1 - .015, z), (-w / 2, y1 - .015, z), "tabua_velha", gira=True, origem=(rng.uniform(0, 2), rng.uniform(0, 2)))
    m.caixa(-w / 2, -C, -.12, w / 2, C, -.03, "tabua_velha", "yY")
    m.caixa_col(-w / 2, -C, -.35, w / 2, C, 0)
    for x in (-1.6, 0, 1.6):
        m.caixa(x - .11, -C, -.38, x + .11, C, -.12, "tabua_velha", "ZyY")
    m.caixa(-w / 2 - .25, -.15, -.66, w / 2 + .25, .15, -.38, "tabua_velha")
    for s in (-1, 1):
        m.tubo((s * 1.95, 0, -8.5), (s * 1.75, 0, -.3), .17, .15, "estaca", 8, col=True)
        m.tubo((s * 1.9, .12, -3.6), (-s * 1.75, .12, -.9), .055, .055, "tabua_velha", 4, mini=True)
        x = s * (w / 2 - .06)
        for z, h in ((.98, .10), (.52, .07)):
            m.caixa(x - .035, -C, z, x + .035, C, z + h, "tabua_velha", "yY", mini=True)
        for y in (-3, -1, 1, 3):
            m.caixa(x - .05, y - .05, -.02, x + .05, y + .05, .98, "tabua_velha", "zZ", mini=True)
        m.colide([(x, -C, 0), (x, C, 0), (x, C, 1.1), (x, -C, 1.1)])
    vao(m, (0, C, -2.3), (1, 0, 0), 7.0, 3.4)
    return m


def pier_ponta():
    """Fim do píer: plataforma de 14 x 12 m com o Bar do Pescador."""
    m = Peca("porto_pier_ponta")
    A, B = 7.0, 6.0
    rng = np.random.default_rng(9)
    for i in range(30):
        y0, y1 = -B + .4 * i, -B + .4 * (i + 1)
        m.quad((-A, y0 + .015, 0), (A, y0 + .015, 0), (A, y1 - .015, 0), (-A, y1 - .015, 0), "tabua_velha", gira=True, origem=(rng.uniform(0, 2), rng.uniform(0, 2)))
    m.caixa(-A, -B, -.32, A, B, -.03, "tabua_velha", "Z", col=True)
    for x in (-6.2, -2.1, 2.1, 6.2):
        for y in (-5.2, 0, 5.2):
            m.tubo((x, y, -8.5), (x, y, -.3), .18, .16, "estaca", 8, col=True)
    for s in (-1, 1):
        for a, b in (((s * A, -B), (s * A, B)), ((s * 2.2, B), (s * A, B))):
            for z, h in ((.98, .10), (.52, .07)):
                m.caixa(min(a[0], b[0]) - .035, min(a[1], b[1]) - .035, z, max(a[0], b[0]) + .035, max(a[1], b[1]) + .035, z + h, "tabua_velha", mini=True)
            n = 6
            for i in range(n + 1):
                x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                m.caixa(x - .05, y - .05, 0, x + .05, y + .05, .98, "tabua_velha", "zZ", mini=True)
            m.colide([(*a, 0), (*b, 0), (*b, 1.1), (*a, 1.1)])
    for z, h in ((.98, .10), (.52, .07)):
        m.caixa(-A, -B - .035, z, A, -B + .035, z + h, "tabua_velha", mini=True)
    m.colide([(-A, -B, 0), (A, -B, 0), (A, -B, 1.1), (-A, -B, 1.1)])
    with m.em(0, -1.6, 0):  # bar: balcão, pilares e telhado de zinco
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.caixa(sx * 3.2 - .08, sy * 2.2 - .08, 0, sx * 3.2 + .08, sy * 2.2 + .08, 2.8, "tabua_velha", "zZ", col=True)
            m.caixa(*((2.6, -2.2, 0, 3.2, 2.2, 1.05) if sx > 0 else (-3.2, -2.2, 0, -2.6, 2.2, 1.05)), "azul_teto", "z", col=True)
        m.caixa(-2.6, 1.7, 0, 2.6, 2.2, 1.05, "azul_teto", "z", col=True)
        m.caixa(-3.4, 1.6, 1.05, 3.4, 2.4, 1.11, "madeira")
        m.caixa(-3.2, -2.25, 0, 3.2, -2.15, 2.8, "azul_teto", "z", col=True)
        for i in range(12):
            m.torno([(.045, 0), (.045, .18), (.018, .26), (.018, .33)], ["vidrado", "ferro_verde", "luz"][i % 3], 6, (-2.4 + .42 * i, -2.0, 1.5))
        m.caixa(-2.9, -2.15, 1.44, 2.9, -1.85, 1.5, "madeira", mini=True)
        for s in (-1, 1):
            agua_lisa(m, (-3.8, 0, 3.7), (3.8, 0, 3.7), (0, s, -.32), 3.0, "zinco_velho", .05, "tabua_velha", "tabua_velha")
        with m.em(giro=180):
            placa(m, "cafe", 0, -2.95, 2.62, 3.4)
        for x in (-1.8, 1.8):
            m.torno([(0, -.10), (.07, -.06), (.07, .0), (0, .04)], "luz", 8, (x, .4, 2.6))
            m.luzes.append((m.P((x, .4, 2.4)), 60))
    for x, y in ((-4.9, 3.6), (4.9, 3.6)):  # mesinhas
        m.torno([(.28, 0), (.05, .06), (.05, .70), (.42, .72), (.42, .76), (0, .76)], "madeira", 12, (x, y, 0))
        for g in range(3):
            with m.em(x, y, 0, giro=120 * g + 20):
                m.torno([(.16, 0), (.03, .05), (.03, .42), (.17, .44), (.17, .48), (0, .48)], "madeira", 8, (0, -.78, 0))
    volume(m, -3.2, -3.8, 0, 3.2, .6, 3)
    return m


def trapiche():
    """Trapiche de 24 m da doca dos pescadores, saindo do cais para -Y. z=0 é o piso."""
    m = Peca("porto_trapiche")
    w, C = 2.6, 24.0
    rng = np.random.default_rng(2)
    for i in range(48):
        y0, y1 = -C + .5 * i, -C + .5 * (i + 1)
        m.quad((-w / 2, y0 + .02, 0), (w / 2, y0 + .02, 0), (w / 2, y1 - .02, 0), (-w / 2, y1 - .02, 0), "tabua_velha", gira=True, origem=(rng.uniform(0, 2), rng.uniform(0, 2)))
    m.caixa(-w / 2, -C, -.30, w / 2, 0, -.03, "tabua_velha", "Y", col=True)
    for i in range(7):
        y = -C + .6 + 3.8 * i
        for s in (-1, 1):
            m.tubo((s * (w / 2 + .12), y, -7), (s * (w / 2 + .12), y, .85), .15, .14, "estaca", 8, mini=True, col=True)
            m.tubo((s * (w / 2 + .12), y, .85), (s * (w / 2 + .12), y, .90), .16, .16, "branco", 8, True, mini=True)
            if i % 2 == 0:
                m.tubo((s * (w / 2 + .02), y + 1.8, -.35), (s * (w / 2 + .24), y + 1.8, -.35), .34, .34, "borracha", 10, True, mini=True)
    return m


def muro():
    """Doze metros de cais: capa de concreto, parede, defensa de borracha e cabeço. O mar fica em -Y; z=0 é o piso."""
    m = Peca("porto_muro")
    m.caixa(-6, -.35, -.55, 6, 2.3, .07, "concreto", "xXYz", col=True)
    m.quad((-6, -.02, -7), (6, -.02, -7), (6, -.02, -.5), (-6, -.02, -.5), "concreto_mar", col=True)
    m.caixa(-6, -.34, .072, 6, -.10, .078, "faixa_amarela", "xXYyz", mini=True)
    for x in (-3, 3):
        m.caixa(x - .55, -.30, -2.6, x + .55, -.02, -.7, "borracha", "Y", mini=True)
        m.tubo((x, -.62, -2.7), (x, -.62, -.6), .34, .34, "borracha", 12, True, mini=True)
    m.torno([(.36, 0), (.36, .05), (.20, .10), (.17, .42), (.30, .50), (.30, .62), (.12, .68), (0, .68)], "ferro", 12, (0, .75, .07))
    m.torno([(.305, .52), (.305, .60)], "faixa_amarela", 12, (0, .75, .07))
    m.caixa_col(-.25, .5, 0, .25, 1.0, .7)
    return m


def torre_luz():
    """Mastro de iluminação do pátio, 24 m."""
    m = Peca("porto_torre")
    m.caixa(-.7, -.7, -.2, .7, .7, .5, "concreto", "z", col=True)
    m.tubo((0, 0, .5), (0, 0, 24), .30, .15, "cinza_navio", 8, mini=True, col=True)
    m.torno([(1.1, 0), (1.25, .1), (1.1, .2)], "cinza_navio", 12, (0, 0, 23.2))
    for i in range(6):
        with m.em(0, 0, 23.0, giro=60 * i):
            m.caixa(-.38, -1.55, -.35, .38, -1.2, .35, "cinza_navio", mini=True)
            m.quad((-.32, -1.56, -.30), (.32, -1.56, -.30), (.32, -1.50, .28), (-.32, -1.50, .28), "luz")
            m.tubo((0, 0, .1), (0, -1.2, .0), .03, .03, "cinza_navio", 4, mini=True)
    m.pontos["lampada"] = godot((0, 0, 12.0))
    return m


def quiosque():
    """Quiosque de praia: balcão redondo e telhado de palha."""
    m = Peca("porto_quiosque")
    m.torno([(3.0, -.4), (3.0, .10), (0, .10)], "tabua_velha", 20)
    m.torno([(1.85, .10), (1.85, 1.1), (2.05, 1.12), (2.05, 1.18), (1.5, 1.18), (1.5, .12)], "madeira", 16)
    for i in range(6):
        a = 2 * math.pi * (i + .5) / 6
        x, y = 2.45 * math.cos(a), 2.45 * math.sin(a)
        m.tubo((x, y, .1), (x, y, 2.75), .08, .07, "estaca", 6, mini=True, col=True)
    m.torno([(3.7, 2.35), (3.72, 2.5), (2.2, 3.35), (.5, 4.5), (0, 4.7)], "palha", 18)
    m.torno([(0, 4.3), (2.2, 3.15), (3.7, 2.35)], "palha", 18)
    m.torno([(.62, 4.35), (.45, 4.75), (0, 4.95)], "palha", 10)
    m.torno([(0, -.12), (.08, -.07), (.08, 0), (0, .05)], "luz", 8, (0, 0, 2.6))
    m.luzes.append(((0, 0, 2.3), 70))
    m.caixa(-.5, -.5, .1, .5, .5, 2.0, "azul_teto", col=True)
    for i in range(7):
        a = 2 * math.pi * i / 7
        m.torno([(0, 0), (.10, .03), (.13, .13), (.09, .22), (0, .25)], "ferro_verde", 8, (.95 * 1.85 * math.cos(a), .95 * 1.85 * math.sin(a), 1.18))
        x, y = 2.55 * math.cos(a + .3), 2.55 * math.sin(a + .3)
        m.torno([(.16, 0), (.03, .05), (.03, .66), (.18, .68), (.18, .73), (0, .73)], "madeira", 8, (x, y, .1))
    for g in (0, 180):
        with m.em(giro=g):
            placa(m, "quiosque", 0, -2.62, 2.18, 1.7)
    m.caixa_col(-1.5, -1.5, 0, 1.5, 1.5, 1.2)
    m.colide([(-3.4, -3.4, 2.4), (3.4, -3.4, 2.4), (3.4, 3.4, 2.4), (-3.4, 3.4, 2.4)])
    for g in range(4):
        with m.em(giro=90 * g):
            m.colide([(-2.8, -2.8, 2.6), (2.8, -2.8, 2.6), (0, 0, 4.7)])
    return m


def guarda_sol():
    """Guarda-sol e duas cadeiras de praia. As fatias escuras levam a cor da cópia."""
    m = Peca("porto_guarda_sol")
    m.tubo((0, 0, -.3), (.0, .12, 2.25), .022, .022, "aluminio", 5, mini=True)
    for i in range(8):
        a, b = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8
        R, T = 1.25, (0, .12, 2.38)
        p, q = (R * math.cos(a), R * math.sin(a) + .10, 1.92), (R * math.cos(b), R * math.sin(b) + .10, 1.92)
        mt = "lona_cor" if i % 2 else "lona_branca"
        m.face([p, q, T], mt, [(0, 0), (.9, 0), (.45, 1.2)], [(.05, .05)] * 3, m.mini())
        m.face([q, p, T], mt, [(0, 0), (.9, 0), (.45, 1.2)], [(.05, .05)] * 3, m.mini())
    for s in (-1, 1):
        with m.em(s * .85, -.5, 0, giro=s * 12):
            q = [(-.28, -.45, .30), (.28, -.45, .30), (.28, .10, .22), (-.28, .10, .22)]
            for k in (q, [(-.28, .10, .22), (.28, .10, .22), (.28, .45, .85), (-.28, .45, .85)]):
                m.quad(*k, "lona_cor")
                m.quad(*k[::-1], "lona_cor")
            for x in (-.29, .29):
                m.tubo((x, -.45, .32), (x, .3, .0), .014, .014, "aluminio", 4, mini=True)
                m.tubo((x, -.40, .0), (x, .46, .88), .014, .014, "aluminio", 4, mini=True)
    return m


def carreta():
    """Cavalo de pátio com carroceria porta-contêiner, 15 m. O contêiner assenta em z = 1,42."""
    m = Peca("porto_carreta")
    with m.em(0, 5.6, 0):
        m.caixa(-1.2, -1.6, .55, 1.2, 1.9, .95, "ferro", col=True)
        m.caixa(-1.2, .1, .95, .35, 1.9, 2.95, AM, "z", col=True)
        m.caixa(.35, .1, .95, 1.2, 1.9, 1.55, AM, "z", col=True)
        m.quad((.30, 1.92, 1.75), (-1.15, 1.92, 1.75), (-1.15, 1.92, 2.75), (.30, 1.92, 2.75), "vidro_carro")
        m.quad((-1.22, 1.75, 1.75), (-1.22, .35, 1.75), (-1.22, .35, 2.75), (-1.22, 1.75, 2.75), "vidro_carro")
        m.quad((.37, .35, 1.75), (.37, 1.75, 1.75), (.37, 1.75, 2.75), (.37, .35, 2.75), "vidro_carro")
        m.tubo((.8, -.1, .95), (.8, -.1, 3.1), .07, .07, "aluminio", 6, mini=True)
        for x in (-.95, .95):
            m.caixa(x - .16, 1.9, 1.1, x + .16, 1.93, 1.3, "farol", mini=True)
        m.torno([(0, 0), (.09, .02), (.09, .16), (0, .2)], "luz_vermelha", 6, (-.4, 1, 2.95))
    for s in (-1, 1):
        m.caixa(s * .55 - .12, -7.0, .95, s * .55 + .12, 5.4, 1.38, AZ, mini=True)
        for y in (6.9, 4.9, -4.6, -5.9):
            a, b = sorted((s * .75, s * 1.18))
            m.tubo((a, y, .5), (b, y, .5), .5, .5, "borracha", 12, True, mini=True)
        m.caixa(s * 1.0 - .2, -7.05, .8, s * 1.0 + .2, -7.0, .95, "lanterna_carro", mini=True)
    for y in (-6.6, -2.6, 1.0, 4.8):
        m.caixa(-1.2, y - .12, 1.2, 1.2, y + .12, 1.40, AZ, mini=True)
    m.caixa_col(-1.2, -7, .2, 1.2, 5.4, 1.4)
    return m


def gaivota():
    """Gaivota de 14 triângulos: a cor de vértice em alfa diz quanto cada ponta bate."""
    m = Peca("porto_gaivota")
    B, C, K = (.92, .92, .92), (.62, .65, .70), (.10, .10, .11)

    def t(p, c, a):
        m.face(p, "gaivota", [(q[0], q[1]) for q in p], [(.05, .05)] * len(p), m.mini(), cores=[(*k, x) for k, x in zip(c, a)])
    for s in (-1, 1):
        r = [(0, .14, .02), (0, -.12, .02), (s * .32, -.10, .06), (s * .34, .16, .06)]
        p = [(s * .34, .16, .06), (s * .32, -.10, .06), (s * .74, -.18, .02)]
        for q, c, a in ((r, [C, C, C, C], (0, 0, .45, .45)), (p, [C, C, K], (.45, .45, 1))):
            t(q if s < 0 else q[::-1], c if s < 0 else c[::-1], a if s < 0 else a[::-1])
            t(q[::-1] if s < 0 else q, [B if k != K else K for k in (c[::-1] if s < 0 else c)], a[::-1] if s < 0 else a)
    n = (0, .30, .02)
    for a, b in (((-.06, .05, .0), (0, .05, .07)), ((0, .05, .07), (.06, .05, .0)), ((.06, .05, 0), (0, .05, -.06)), ((0, .05, -.06), (-.06, .05, 0))):
        t([a, n, b], [B, (.95, .6, .1), B], (0, 0, 0))
        t([b, (0, -.30, .02), a], [B, B, B], (0, 0, 0))
    return m


def caixas():
    """Estrado com caixas de peixe e um rolo de cabo."""
    m = Peca("porto_caixas")
    for x in (-.5, 0, .5):
        m.caixa(x - .06, -.5, 0, x + .06, .5, .1, "tabua_velha", mini=True)
    m.caixa(-.62, -.52, .1, .62, .52, .14, "tabua_velha", "z")
    CO = [(.05, .22, .50), (.82, .32, .05), (.85, .85, .82), (.05, .22, .50), (.55, .05, .05)]
    for i in range(2):
        for j in range([4, 3][i]):
            m.tinta = (*CO[(i * 3 + j) % 5], 1)
            x = -.31 + .62 * i
            z = .14 + .28 * j
            m.caixa(x - .28, -.44, z, x + .28, .44, z + .26, "caixa_plastica", "z")
    m.tinta = (1, 1, 1, 1)
    m.caixa_col(-.6, -.5, 0, .6, .5, 1.2)
    return m


def rede():
    """Monte de rede com boias de isopor."""
    m = Peca("porto_rede")
    rng = np.random.default_rng(6)
    f = rng.uniform(0, 6, 4)
    P = []
    for i in range(6):
        v = i / 5
        P.append([(1.15 * (1 - v ** 1.6) * math.cos(a) * (1 + .16 * math.sin(3 * a + f[0])), .85 * (1 - v ** 1.6) * math.sin(a) * (1 + .16 * math.sin(2 * a + f[1])), .62 * v ** .8 + .05 * math.sin(5 * a + f[2]) * (1 - v)) for a in [2 * math.pi * j / 14 for j in range(14)]])
    m.malha_grade(P, "rede", fecha=True)
    for i in range(9):
        a, r = rng.uniform(0, 6.28), rng.uniform(.2, 1.15)
        z = .62 * (1 - r / 1.2) + .06
        m.torno([(0, 0), (.09, .03), (.11, .10), (.09, .17), (0, .20)], "laranja" if i % 3 else "branco", 8, (r * math.cos(a), .8 * r * math.sin(a), z))
    m.caixa_col(-.8, -.6, 0, .8, .6, .5)
    return m


def boia():
    """Boia de sinalização da barra."""
    m = Peca("porto_boia")
    m.torno([(0, -.9), (1.1, -.7), (1.25, -.1), (1.1, .35), (0, .4)], "boia", 14)
    for i in range(4):
        a = math.pi / 2 * i + .4
        m.tubo((.85 * math.cos(a), .85 * math.sin(a), .35), (.28 * math.cos(a), .28 * math.sin(a), 2.8), .045, .045, "boia", 4, mini=True)
    m.torno([(.45, 0), (.45, .08), (0, .08)], "boia", 10, (0, 0, 2.75))
    m.torno([(0, 0), (.15, .03), (.15, .28), (0, .36)], "luz", 8, (0, 0, 2.83))
    m.caixa_col(-.8, -.8, -.5, .8, .8, 2.9)
    return m


PECAS = {"porto_container": (container, 0), "porto_container_longe": (lambda: container(False), 0), "porto_tunel": (tunel, 512), "porto_guindaste": (guindaste, 0), "porto_lanca": (lanca, 0), "porto_tirantes": (tirantes, 0),
         "porto_carrinho": (carrinho, 0), "porto_spreader": (spreader, 0), "porto_cabos": (cabos, 0), "porto_rtg": (rtg, 0), "porto_navio": (navio, 1024), "porto_pesqueiro": (pesqueiro, 0), "porto_veleiro": (veleiro, 0),
         "porto_rebocador": (rebocador, 0), "porto_armazem": (armazem, 1024), "porto_mercado": (mercado, 1536), "porto_portico": (portico, 256), "porto_farol": (farol, 1024), "porto_tetrapode": (tetrapode, 0),
         "porto_pier": (pier, 256), "porto_pier_ponta": (pier_ponta, 512), "porto_trapiche": (trapiche, 0), "porto_muro": (muro, 0), "porto_torre": (torre_luz, 0), "porto_quiosque": (quiosque, 256),
         "porto_guarda_sol": (guarda_sol, 0), "porto_carreta": (carreta, 0), "porto_gaivota": (gaivota, 0), "porto_caixas": (caixas, 0), "porto_rede": (rede, 0), "porto_boia": (boia, 0)}
SEM_CHAO = ("porto_navio", "porto_pier", "porto_pier_ponta")
CORES = {"tijolo": (.35, .16, .11), "laje_pedra": (.55, .50, .42), "zinco_velho": (.40, .39, .38), "tabua_velha": (.33, .26, .20), "branco": (.85, .83, .78), "ferro_verde": (.05, .20, .15), "ferro": (.04, .04, .045),
         "azul_guindaste": (.03, .18, .50), "branco_guindaste": (.80, .81, .83), "amarelo_rtg": (.80, .48, .04), "casco": (.015, .05, .14), "casco_fundo": (.35, .04, .03), "conves": (.26, .09, .06), "navio_branco": (.85, .86, .88),
         "cinza_navio": (.45, .47, .50), "container": (.10, .34, .28), "container_porto": (.6, .2, .1), "vidro_carro": (.02, .03, .04), "vidro_escuro": (.1, .15, .2), "janela_navio": (.1, .14, .18), "luz": (1, .75, .4), "borracha": (.02, .02, .02),
         "laranja": (.85, .22, .03), "vermelho_trem": (.5, .04, .03), "barco": (.05, .30, .55), "madeira": (.32, .18, .09), "rede": (.05, .18, .12), "vela": (.85, .85, .82), "azul_porto": (.03, .16, .42), "loco_preto": (.02, .02, .023),
         "amarelo": (.85, .55, .05), "farol_branco": (.86, .85, .82), "farol_vermelho": (.50, .035, .025), "estaca": (.20, .16, .12), "concreto_mar": (.36, .36, .34), "concreto": (.45, .45, .43), "palha": (.45, .34, .16),
         "lona_cor": (.8, .1, .1), "lona_branca": (.9, .9, .9), "gelo": (.85, .92, .97), "peixe": (.6, .65, .7), "azulejo": (.7, .8, .9), "azul_teto": (.3, .5, .65), "pintura": (.05, .3, .25), "faixa_amarela": (.8, .52, .05),
         "reboco": (.85, .82, .75), "parede_pedra": (.42, .37, .30), "boia": (.7, .05, .04), "aluminio": (.6, .6, .62), "telha_metal": (.5, .52, .55), "reboco_int": (.8, .76, .68), "chapa_xadrez": (.3, .3, .31), "azul_caixa": (.05, .2, .5),
         "ferrugem": (.28, .12, .06), "tecido": (.6, .55, .45), "ladrilho_gal": (.4, .38, .36)}

if __name__ == "__main__":
    arg = sys.argv[1:]
    pv = arg[arg.index("--previa") + 1] if "--previa" in arg else None
    for n in [a for a in arg if a in PECAS] or list(PECAS):
        limpa()
        f, res = PECAS[n]
        m = f()
        ob = m.objeto(res)
        if res and not pv and "--sem-luz" not in arg:
            assa(m, ob, res, 40, chao=n not in SEM_CHAO)
        obs = m.separa(ob) + ([m.obj_colisao()] if m.cf else [])
        if not pv:
            exporta(m, obs)
            print(f"    de perto: {sum(len(q) - 2 for q, d in zip(m.f, m.det) if d)}", flush=True)
            continue
        for o in obs:
            o.hide_render = True
        for mt in ob.data.materials:
            c = CORES.get(mt.name.split(".")[0])
            b = mt.node_tree.nodes["Principled BSDF"]
            if mt.name.startswith("porto_placas"):
                t = mt.node_tree.nodes.new("ShaderNodeTexImage")
                t.image = bpy.data.images.load(f"{AQUI}/../jogo/texturas/porto_placas.webp", check_existing=True)
                mt.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
            elif mt.name.split(".")[0] in ("caixa_plastica", "toldo", "gaivota"):
                t = mt.node_tree.nodes.new("ShaderNodeVertexColor")
                t.layer_name = "Cor"
                mt.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
            elif c:
                b.inputs["Base Color"].default_value = (*c, 1)
            else:
                print("sem cor de prévia:", mt.name)
        V = np.array(m.v)
        lo, hi = V.min(0), V.max(0)
        c = (lo + hi) / 2
        r = max(hi - lo) * .5
        previa(None, f"{pv}/{n}.png", (c[0] + r * 1.7, c[1] - r * 2.1, c[2] + r * .7), tuple(c), res=(800, 560), amostras=8, lente=36, chao=False)
        print(n, sum(len(q) - 2 for q in m.f), "triângulos; de perto", sum(len(q) - 2 for q, d in zip(m.f, m.det) if d), flush=True)
