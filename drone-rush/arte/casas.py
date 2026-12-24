"""Vila do Sol: casario colonial com interiores atravessáveis e igreja com campanário.
Uso: python casas.py [nome ...] [--previa pasta] [--sem-luz]"""
import sys
from comum import *


def ret(u, z, w, h):
    return [(u - w / 2, z), (u + w / 2, z), (u + w / 2, z + h), (u - w / 2, z + h)]


def arco(u, z, w, h, flecha=None, seg=10):
    """Vão com verga em arco. flecha = altura do arco (padrão: meia-volta)."""
    f = w / 2 if flecha is None else flecha
    zb = z + h - f
    return [(u - w / 2, z), (u + w / 2, z)] + [
        (u + w / 2 * math.cos(math.pi * i / seg), zb + f * math.sin(math.pi * i / seg)) for i in range(seg + 1)]


def moldura(m, cont, larg=.13, prof=.045, mat="pintura", aberta_embaixo=False, y=0.0):
    """Cercadura em volta de um vão, no plano y (fachada em -Y local)."""
    n = len(cont)
    fora = []
    for i in range(n):
        a, b, c = Vector(cont[i - 1]), Vector(cont[i]), Vector(cont[(i + 1) % n])
        d0, d1 = (b - a).normalized(), (c - b).normalized()
        n0, n1 = Vector((d0.y, -d0.x)), Vector((d1.y, -d1.x))
        k = (n0 + n1)
        k = k / max(k.length_squared / 2, .3)
        fora.append(b + k * larg)
    for i in range(n):
        if aberta_embaixo and i == 0:
            continue
        j = (i + 1) % n
        a, b, A, B = cont[i], cont[j], fora[i], fora[j]
        c = m.carta(.1, .1)
        t = [(.02, .02), (.08, .02), (.08, .08), (.02, .08)]
        g = abs(b[0] - a[0]) > abs(b[1] - a[1])
        yf = y - prof
        m.quad((A[0], yf, A[1]), (B[0], yf, B[1]), (b[0], yf, b[1]), (a[0], yf, a[1]), mat, gira=g, carta=c, st=t)
        m.quad((A[0], y, A[1]), (B[0], y, B[1]), (B[0], yf, B[1]), (A[0], yf, A[1]), mat, gira=g, carta=c, st=t)
        m.quad((a[0], yf, a[1]), (b[0], yf, b[1]), (b[0], y + .02, b[1]), (a[0], y + .02, a[1]), mat, gira=g, carta=c, st=t)


def folha(m, x, z, w, h, abre, lado, y=-.05, mat="pintura", esp=.04):
    """Folha de porta ou janela; dobradiça em x, `abre` graus a partir do plano da parede."""
    with m.em(x, y, z, giro=abre):
        x0, x1 = (0, w) if lado > 0 else (-w, 0)
        m.caixa(x0, -esp, 0, x1, 0, h, mat, col=True)
        for zz in (.14 * h, .5 * h, .84 * h):
            m.caixa(x0 + .05, -esp - .018, zz - .045, x1 - .05, -esp, zz + .045, mat, sem="Y", mini=True)


def caixilho(m, u, z, w, h, y=.16, nx=4, nz=6, arqueada=False):
    """Janela de guilhotina fechada, com vidros."""
    b = .05
    for x0, x1 in ((u - w / 2, u - w / 2 + b), (u + w / 2 - b, u + w / 2)):
        m.caixa(x0, y - .03, z, x1, y + .03, z + h, "branco", mini=True)
    for z0 in (z, z + h / 2 - b / 2, z + h - b):
        m.caixa(u - w / 2, y - .035, z0, u + w / 2, y + .035, z0 + b, "branco", mini=True)
    for i in range(1, nx):
        x = u - w / 2 + w * i / nx
        m.caixa(x - .011, y - .018, z, x + .011, y + .018, z + h, "branco", mini=True)
    for i in range(1, nz):
        zz = z + h * i / nz
        m.caixa(u - w / 2, y - .018, zz - .011, u + w / 2, y + .018, zz + .011, "branco", mini=True)
    m.quad((u - w / 2, y, z), (u + w / 2, y, z), (u + w / 2, y, z + h), (u - w / 2, y, z + h), "vidro", col=True)


def grade(m, x0, x1, y, z, h=1.0, passo=.13, eixo="x"):
    """Guarda-corpo de ferro."""
    n = max(2, round((x1 - x0) / passo))
    P = (lambda t, zz: (t, y, zz)) if eixo == "x" else (lambda t, zz: (y, t, zz))
    for zz, r in ((z + .08, .014), (z + h - .16, .012), (z + h, .026)):
        m.tubo(P(x0, zz), P(x1, zz), r, r, "ferro", 6, mini=True)
    for i in range(n + 1):
        t = x0 + (x1 - x0) * i / n
        m.tubo(P(t, z), P(t, z + h), .009, .009, "ferro", 4, mini=True)
    m.colide([P(x0, z), P(x1, z), P(x1, z + h), P(x0, z + h)])


def lanterna(m, x, y, z, energia=16):
    """Arandela colonial de ferro na fachada."""
    m.tubo((x, y, z), (x, y - .30, z + .05), .014, .014, "ferro", 6, mini=True)
    m.tubo((x, y, z - .18), (x, y - .22, z + .03), .010, .010, "ferro", 6, mini=True)
    m.torno([(.0, -.30), (.055, -.29), (.075, -.05), (.0, -.05)], "luz", 6, (x, y - .30, z))
    m.torno([(.09, -.06), (.10, -.04), (.03, .05), (0.0, .07)], "ferro", 6, (x, y - .30, z))
    m.luzes.append((m.P((x, y - .42, z - .2)), energia))


def pendente(m, x, y, z, teto, energia=55):
    m.tubo((x, y, z + .1), (x, y, teto), .008, .008, "ferro", 4, mini=True)
    m.torno([(.17, -.02), (.10, .10), (.03, .14), (0, .15)], "ferro", 14, (x, y, z))
    m.torno([(0, -.06), (.05, -.04), (.06, .0), (.0, .05)], "luz", 10, (x, y, z))
    m.luzes.append((m.P((x, y, z - .15)), energia))


# ------------------------------------------------------------------ mobília

def mesa(m, w=1.5, p=.85, h=.76):
    m.caixa(-w / 2, -p / 2, h - .045, w / 2, p / 2, h, "madeira", col=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (w / 2 - .08), sy * (p / 2 - .08)
            m.caixa(x - .035, y - .035, 0, x + .035, y + .035, h - .045, "madeira", "Zz", mini=True)
    m.caixa(-w / 2 + .08, -p / 2 + .06, h - .13, w / 2 - .08, p / 2 - .06, h - .045, "madeira", "Z", mini=True)


def cadeira(m):
    m.caixa(-.21, -.21, .42, .21, .21, .46, "madeira")
    for x in (-.18, .18):
        m.caixa(x - .02, -.20, 0, x + .02, -.16, .42, "madeira", "Zz", mini=True)
        m.caixa(x - .02, .17, 0, x + .02, .21, .95, "madeira", "z", mini=True)
    for z in (.60, .74, .88):
        m.caixa(-.18, .175, z, .18, .195, z + .07, "madeira", mini=True)


def armario(m, w=1.2, h=1.95, p=.45):
    m.caixa(-w / 2, -p, 0, w / 2, 0, h, "madeira", "Y", col=True)
    m.caixa(-w / 2 - .04, -p - .04, h, w / 2 + .04, 0, h + .06, "madeira")
    for s in (-1, 1):
        x = s * w / 4
        m.caixa(x - w / 4 + .05, -p - .02, .14, x + w / 4 - .05, -p, h - .1, "pintura", "Y")
        m.torno([(0, -.02), (.018, 0), (0, .02)], "metal", 8, (s * .06, -p - .035, h * .5))


def cama(m):
    m.caixa(-.72, -1.0, .24, .72, 1.0, .44, "madeira", col=True)
    m.caixa(-.69, -.97, .44, .69, .97, .60, "tecido", "z")
    m.caixa(-.72, -1.0, .60, .72, .42, .64, "tecido_a", "z")
    m.caixa(-.74, .98, 0, .74, 1.05, 1.15, "madeira")
    for x in (-.35, .35):
        m.caixa(x - .28, .55, .61, x + .28, .92, .74, "tecido", "z")


def quadro(m, w, h, mat="tecido_b"):
    m.caixa(-w / 2, -.035, -h / 2, w / 2, 0, h / 2, "madeira", "Y", mini=True)
    m.quad((-w / 2 + .05, -.037, -h / 2 + .05), (w / 2 - .05, -.037, -h / 2 + .05), (w / 2 - .05, -.037, h / 2 - .05), (-w / 2 + .05, -.037, h / 2 - .05), mat)


def vaso(m, r=.2, h=.36, mat="barro"):
    m.torno([(0, 0), (r * .62, 0), (r * .9, h * .55), (r, h * .9), (r * 1.08, h * .92), (r * 1.08, h), (r * .9, h), (r * .88, h * .86), (0, h * .86)], mat, 14)


def rede(m, comp=2.6, larg=.9, flecha=.75, z=1.75):
    """Rede de descanso entre dois ganchos no eixo X."""
    n, k = 14, 6
    c = m.carta(comp, larg)

    def p(i, j):
        t = i / n * 2 - 1
        s = j / k * 2 - 1
        ab = max(0, 1 - abs(t) ** 6 * 1.0) ** .5
        return (t * comp / 2, s * larg / 2 * ab, z - flecha * (1 - t * t) + .22 * s * s * ab)
    for lado in (1, -1):
        for i in range(n):
            for j in range(k):
                q = [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)]
                uv = [(a / n * comp, b / k * larg) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                if lado < 0:
                    q = [(a, b, d - .006) for a, b, d in q][::-1]
                    uv = uv[::-1]
                m.face(q, "tecido_a", uv, uv, c)


def escada(m, w, z, dz, comp):
    """Lance reto subindo em +X a partir da origem."""
    n = max(3, round(dz / .19))
    for i in range(n):
        x = comp * i / n
        zz = z + dz * (i + 1) / n
        m.caixa(x, 0, zz - .05, x + comp / n + .03, w, zz, "madeira")
        m.caixa(x + .01, .02, zz - dz / n, x + .035, w - .02, zz - .05, "branco", "Zz", mini=True)
    q = [(0, 0, z), (comp, 0, z + dz), (comp, w, z + dz), (0, w, z)]
    m.colide(q)
    for y in (0, w):
        m.tubo((0, y, z + .9), (comp, y, z + dz + .9), .03, .03, "madeira", 8, mini=True)
        for i in range(0, n + 1, 2):
            x = comp * i / n
            m.tubo((x, y, z + dz * i / n), (x, y, z + dz * i / n + .9), .018, .018, "madeira", 6, mini=True)


# ------------------------------------------------------------------ casa

ESP = .36


def casa(nome, L, P, pisos, vaos, varanda=0.0, semente=0, piso_mat="madeira", pe=3.35, inclina=.52, barra=True, mob=0):
    """vaos[(lado, piso)] = [(tipo, u)], lado em f/t/e/d (frente, trás, esquerda, direita); u medido do centro."""
    m = Malha(nome)
    z0 = .28
    H = z0 + pe * pisos
    x0, x1, y0, y1 = -L / 2, L / 2, -P / 2, P / 2
    alt = P / 2 * inclina
    lados = {
        "f": ((x0, y0), (x1, y0), L, 0), "d": ((x1, y0), (x1, y1), P, 90),
        "t": ((x1, y1), (x0, y1), L, 180), "e": ((x0, y1), (x0, y0), P, 270)}
    n_vao = 0
    for k, (a, b, w, ang) in lados.items():
        cont = [(0, 0), (w, 0), (w, H)] + ([(w / 2, H + alt)] if k in "ed" else []) + [(0, H)]
        furos, pecas = [], []
        for (kk, ps), lst in vaos.items():
            if kk != k:
                continue
            zb = z0 + pe * ps
            for t, u in lst:
                if t in ("porta", "porta_fechada", "sacada", "portao"):
                    ww, hh, zz = (1.35 if t != "portao" else 2.3), 2.55, zb
                    c = arco(u + w / 2, zz, ww, hh, .22)
                else:
                    ww, hh, zz = 1.2, 1.62, zb + .92
                    c = arco(u + w / 2, zz, ww, hh, .16)
                furos.append(c)
                pecas.append((t, u, zz, ww, hh, [(p - w / 2, q) for p, q in c]))
        m.parede(a, b, ESP, cont, furos, "reboco", "reboco_int", "reboco", topo=False)
        meio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        with m.em(meio[0], meio[1], 0, giro=ang):
            for t, u, zz, ww, hh, c in pecas:
                eh_porta = t in ("porta", "porta_fechada", "sacada", "portao")
                moldura(m, c, .14, .05, "pintura", aberta_embaixo=eh_porta)
                if not eh_porta:
                    m.caixa(u - ww / 2 - .20, -.11, zz - .17, u + ww / 2 + .20, .0, zz - .10, "pintura", "Y")
                if t == "aberta":
                    for s in (-1, 1):
                        folha(m, u + s * (ww / 2 + .02), zz + .02, ww / 2 - .02, hh - .12, s * 172, -s, y=-.075)
                    for s in (-1, 1):  # batente
                        m.caixa(u + s * ww / 2 - (.05 if s > 0 else 0), .12, zz, u + s * ww / 2 + (.05 if s < 0 else 0), .18, zz + hh - .1, "branco", mini=True)
                elif t == "vidro":
                    caixilho(m, u, zz, ww, hh)
                    if (int(u * 10) + ang) % 3 == 0:
                        for s in (-1, 1):
                            folha(m, u + s * (ww / 2 + .02), zz + .02, ww / 2 - .02, hh - .12, s * 170, -s, y=-.075)
                elif t == "fechada":
                    for s in (-1, 1):
                        folha(m, u + s * (ww / 2 - .005), zz, ww / 2 - .01, hh, 0, -s, y=.10)
                elif t == "porta_fechada":
                    for s in (-1, 1):
                        folha(m, u + s * (ww / 2 - .005), zz, ww / 2 - .01, hh, 0, -s, y=.16)
                elif t in ("porta", "sacada", "portao"):
                    for s in (-1, 1):
                        folha(m, u + s * (ww / 2 - .01), zz, ww / 2 - .03, hh - .16, -s * 96, -s, y=ESP - .06)
                if t == "sacada":
                    m.caixa(u - 1.05, -.72, zz - .14, u + 1.05, 0, zz - .01, "laje_pedra", "Y", col=True)
                    for s in (-1, 1):
                        m.caixa(u + s * .8 - .06, -.55, zz - .34, u + s * .8 + .06, 0, zz - .14, "laje_pedra", "Y", mini=True)
                    grade(m, u - 1.0, u + 1.0, -.67, zz)
                    for s in (-1, 1):
                        grade(m, -.67, 0, u + s * 1.0, zz, eixo="y")
                if t in ("aberta", "porta", "sacada", "portao"):
                    q = m.P((u, ESP / 2, zz + hh / 2))
                    nn = m.tf[-1].to_3x3() @ Vector((0, -1, 0))
                    m.vaos.append({"c": godot(q), "n": godot(nn), "w": ww, "h": hh})
            # barra pintada na base, cunhais e cimalha
            if barra:
                e = [x for x in pecas if x[4] > 2 and abs(x[2] - z0) < .01]
                cortes = sorted([(-w / 2, -w / 2)] + [(x[1] - x[3] / 2 - .14, x[1] + x[3] / 2 + .14) for x in e] + [(w / 2, w / 2)])
                for (p0, p1), (q0, q1) in zip(cortes, cortes[1:]):
                    if q0 - p1 > .02:
                        m.caixa(p1, -.018, 0, q0, .0, z0 + .52, "barra", "Yz")
            for s in (-1, 1):
                xx = s * (w / 2)
                m.caixa(min(xx, xx - s * .34), -.035, 0, max(xx, xx - s * .34), 0, H, "pintura", "Yz")
            if k in "ft":
                m.caixa(-w / 2, -.10, H - .30, w / 2, 0, H - .16, "branco", "Y")
                m.caixa(-w / 2, -.19, H - .16, w / 2, 0, H - .02, "branco", "Y")
                if pisos > 1:
                    m.caixa(-w / 2, -.06, z0 + pe - .14, w / 2, 0, z0 + pe - .02, "pintura", "Y")
    # soleiras
    m.caixa(x0 - .02, y0 - .02, -.3, x1 + .02, y1 + .02, .06, "parede_pedra", "z")
    # pisos e tetos
    xi0, xi1, yi0, yi1 = x0 + ESP, x1 - ESP, y0 + ESP, y1 - ESP
    m.quad((xi0 - ESP, yi0 - ESP, z0), (xi1 + ESP, yi0 - ESP, z0), (xi1 + ESP, yi1 + ESP, z0), (xi0 - ESP, yi1 + ESP, z0), piso_mat, col=True)
    for ps in range(1, pisos):
        zz = z0 + pe * ps
        # vão da escada no canto do fundo, à esquerda
        vx, vy = xi0 + 3.3, yi1 - 2.1
        for (a, b, c, d) in ((xi0, yi0, xi1, vy), (vx, vy, xi1, yi1)):
            m.quad((a, b, zz), (c, b, zz), (c, d, zz), (a, d, zz), "madeira", col=True)
            m.quad((a, d, zz - .2), (c, d, zz - .2), (c, b, zz - .2), (a, b, zz - .2), "branco", col=True)
        m.quad((vx, vy, zz - .2), (xi0, vy, zz - .2), (xi0, vy, zz), (vx, vy, zz), "madeira", col=True)
        m.quad((vx, yi1, zz - .2), (vx, vy, zz - .2), (vx, vy, zz), (vx, yi1, zz), "madeira", col=True)
        grade(m, xi0, vx, vy, zz, .95)
        with m.em(xi0 + .1, yi1 - 1.05, 0):
            escada(m, .95, zz - pe, pe, 3.2)
        n = max(3, round((yi1 - yi0) / .9))
        for i in range(1, n):
            y = yi0 + (vy - yi0) * i / n
            m.caixa(xi0, y - .07, zz - .36, xi1, y + .07, zz - .2, "madeira", "xXZ")
    m.quad((xi0, yi1, H - .1), (xi1, yi1, H - .1), (xi1, yi0, H - .1), (xi0, yi0, H - .1), "madeira", gira=True, col=True)
    n = max(3, round((xi1 - xi0) / 1.5))
    for i in range(1, n):
        x = xi0 + (xi1 - xi0) * i / n
        m.caixa(x - .08, yi0, H - .30, x + .08, yi1, H - .1, "madeira", "yYZ")
    # telhado
    bei, lat = .62, .22
    comp = math.hypot(P / 2 + bei, (P / 2 + bei) * inclina)
    c = Vector((0, 0, H + alt + .10))
    A, B = c + Vector((x0 - lat, 0, 0)), c + Vector((x1 + lat, 0, 0))
    m.agua(A, B, (0, -1, -inclina), comp, semente)
    m.agua(A, B, (0, 1, -inclina), comp, semente + 1)
    nt = round((L + 2 * lat) / .38)
    for i in range(nt):  # cumeeira
        x = A.x + (L + 2 * lat) * i / nt
        m.tubo((x, 0, A.z + .04), (x + .43, 0, A.z + .065), .125, .105, "barro", 8, mini=True)
    for lado in (-1, 1):  # cachorros do beiral
        for i in range(round(L / .8) + 1):
            x = x0 + L * i / round(L / .8)
            y = lado * (P / 2)
            m.caixa(x - .045, min(y, y + lado * .52), H - .20, x + .045, max(y, y + lado * .52), H - .08, "madeira", mini=True)
    # varanda
    if varanda:
        V = varanda
        zt, zb = z0 + 3.05, z0 + 2.45
        with m.em(0, y0, 0):
            m.caixa(x0, -V, -.3, x1, 0, z0 - .02, "laje_pedra", "Yz", col=True)
            np_ = max(3, round(L / 4.0)) | 1  # número ímpar de vãos: a porta fica livre no meio
            for i in range(np_ + 1):
                x = x0 + .15 + (L - .3) * i / np_
                m.caixa(x - .09, -V + .06, z0, x + .09, -V + .24, zb - .06, "madeira", "zZ", col=True)
                m.caixa(x - .15, -V + .0, z0, x + .15, -V + .30, z0 + .28, "laje_pedra", "z")
                for s in (-1, 1):
                    m.tubo((x, -V + .15, zb - .55), (x + s * .45, -V + .15, zb - .1), .04, .04, "madeira", 4, mini=True)
            m.caixa(x0 - .1, -V + .05, zb - .1, x1 + .1, -V + .25, zb + .08, "madeira", col=True)
            q = (zt - zb) / V
            m.agua((x0 - .2, -.0, zt + .22), (x1 + .2, -.0, zt + .22), (0, -1, -q), math.hypot(V + .5, (V + .5) * q), semente + 2)
            pendente(m, 0, -V / 2, z0 + 2.25, z0 + 2.75, 30)
            with m.em(L / 2 - 1.8, -V / 2 + .2, z0):
                rede(m, 2.3, .9, .7, 1.75)
            for x in (-L / 2 + .9, -L / 2 + 1.6):
                with m.em(x, -V / 2 + .6, z0, giro=8):
                    cadeira(m)
    if not varanda:
        lanterna(m, -.95, y0 - .02, z0 + 2.45)
    if pisos > 1:
        lanterna(m, L / 2 - .8, y0 - .02, z0 + pe * 1 + 2.3, 12)
    # interior
    for ps in range(pisos):
        zz = z0 + pe * ps
        teto = (z0 + pe * (ps + 1) - .2) if ps < pisos - 1 else H - .1
        pendente(m, L * .16, -P * .1, zz + 2.35, teto, 75)
        if L > 9.5:
            pendente(m, -L * .27, -P * .05, zz + 2.35, teto, 55)
    with m.em(L * .30, -P * .20, z0):
        mesa(m, 1.6, .9)
        for sx, g in ((-.45, 180), (.45, 180)):
            with m.em(sx, -.68, 0, giro=g + 7):
                cadeira(m)
        for sx in (-.45, .45):
            with m.em(sx, .68, 0, giro=-5):
                cadeira(m)
        with m.em(.2, .1, .76):
            m.torno([(0, 0), (.09, 0), (.15, .06), (.14, .065), (.08, .012), (0, .012)], "barro", 14)
        with m.em(-.35, -.1, .76):
            vaso(m, .07, .2, "vidrado")
    with m.em(xi1 - .02, P * .22, z0, giro=-90):
        armario(m)
    for (x, y, g, w, h, mt) in ((xi0 + .01, -P * .12, 90, .9, .62, "tecido_b"), (xi0 + .01, P * .10, 90, .5, .66, "tecido_a")):
        with m.em(x, y, z0 + 1.75, giro=g):
            quadro(m, w, h, mt)
    m.caixa(-L * .22, -P * .16, z0 + .002, L * .08, P * .10, z0 + .014, "tecido_b", "z")
    if pisos > 1:
        with m.em(L * .27, P * .12, z0 + pe, giro=-90):
            cama(m)
        with m.em(xi1 - .02, -P * .22, z0 + pe, giro=-90):
            armario(m, 1.0, 1.8)
    for x in ((-1.25, 1.25) if not varanda else ()):
        with m.em(x, y0 - .36, 0):
            vaso(m)
        m.pontos.setdefault("vasos", []).append(godot(m.P((x, y0 - .36, .31))))
    m.volumes.append({"min": [round(xi0, 2), z0, round(-yi1, 2)], "max": [round(xi1, 2), round(H - .1, 2), round(-yi0, 2)]})
    m.pontos["dim"] = [L, P, round(H + alt, 2)]
    return m


# ------------------------------------------------------------------ igreja

def igreja():
    m = Malha("igreja")
    L, P, H, e = 11.0, 24.0, 9.0, .7
    z0 = .45
    x0, x1, y0, y1 = -L / 2, L / 2, -P / 2, P / 2
    inc = .62
    alt = L / 2 * inc
    # frontispício com frontão em curvas
    f = [(0, 0), (L, 0), (L, H + .3)]
    for i in range(11):  # voluta direita
        t = i / 10
        f.append((L - .2 - 2.9 * t, H + .5 + 2.2 * t ** 2.2 + .35 * math.sin(math.pi * t)))
    for i in range(13):  # arremate central
        a = math.pi * i / 12
        f.append((L / 2 + 2.1 * math.cos(a), H + 3.0 + 1.6 * math.sin(a)))
    for i in range(11):
        t = 1 - i / 10
        f.append((.2 + 2.9 * t, H + .5 + 2.2 * t ** 2.2 + .35 * math.sin(math.pi * t)))
    f.append((0, H + .3))
    porta = arco(L / 2, z0, 2.6, 4.5, .7)
    jan = [arco(L / 2 + s, 5.9, 1.35, 2.4, .5) for s in (-3.1, 0, 3.1)]
    oculo = [(L / 2 + .62 * math.cos(2 * math.pi * i / 20), H + 2.7 + .62 * math.sin(2 * math.pi * i / 20)) for i in range(20)]
    m.parede((x0, y0), (x1, y0), e, f, [porta] + jan + [oculo], "reboco", "reboco_int")
    with m.em(0, y0, 0):
        k = lambda c: [(a - L / 2, b) for a, b in c]
        moldura(m, k(porta), .32, .12, "laje_pedra", True)
        for j in jan:
            moldura(m, k(j), .20, .08, "laje_pedra")
        moldura(m, k(oculo), .18, .08, "laje_pedra")
        moldura(m, k(f)[2:], .16, .14, "laje_pedra", True, y=.04)
        for s in (-1, 1):
            folha(m, s * 1.29, z0, 1.26, 3.9, -s * 97, -s, y=e - .08, esp=.07)
            m.caixa(s * L / 2 - (.6 if s > 0 else 0), -.07, 0, s * L / 2 + (.6 if s < 0 else 0), 0, H + .3, "laje_pedra", "Yz")
        caixilho(m, -3.1, 5.9, 1.35, 2.4, .3, 4, 7)
        caixilho(m, 3.1, 5.9, 1.35, 2.4, .3, 4, 7)
        m.caixa(-L / 2, -.16, H + .05, L / 2, 0, H + .32, "laje_pedra", "Y")
        for i in range(3):  # adro
            m.caixa(-2.6 - i * .4, -.8 - .38 * i, -.2, 2.6 + i * .4, 0, z0 - .15 * i - .01, "laje_pedra", "Yz", col=True)
        for s in (-1, 1):
            lanterna(m, s * 2.05, -.02, 3.6, 45)
        for c, w, h in ((porta, 2.6, 4.5), (jan[1], 1.35, 2.4)):
            u, z = c[0][0] - L / 2 + w / 2, c[0][1] + h / 2
            m.vaos.append({"c": godot(m.P((u, e / 2, z))), "n": [0, 0, 1], "w": w, "h": h})
    # naves
    for lado, a, b in (("d", (x1, y0 + e), (x1, y1)), ("e", (x0, y1), (x0, y0 + e))):
        w = P - e
        us = [4.2, 9.2, 14.2]
        fur = [arco(u if lado == "d" else w - u, 3.6, 1.5, 3.3, .6) for u in us]
        prt = arco(18.9 if lado == "d" else w - 18.9, z0, 1.9, 3.2, .5)
        m.parede(a, b, e, [(0, 0), (w, 0), (w, H), (0, H)], fur + [prt], "reboco", "reboco_int")
        meio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        with m.em(meio[0], meio[1], 0, giro=90 if lado == "d" else 270):
            for q, w2, h2 in [(j, 1.5, 3.3) for j in fur] + [(prt, 1.9, 3.2)]:
                c = [(p - w / 2, r) for p, r in q]
                moldura(m, c, .2, .08, "laje_pedra", q is prt)
                m.vaos.append({"c": godot(m.P((c[0][0] + w2 / 2, e / 2, c[0][1] + h2 / 2))), "n": godot(m.tf[-1].to_3x3() @ Vector((0, -1, 0))), "w": w2, "h": h2})
            m.caixa(-w / 2, -.13, H - .34, w / 2, 0, H - .02, "laje_pedra", "Y")
            m.caixa(-w / 2, -.03, 0, w / 2, 0, 1.0, "parede_pedra", "Yz")
    m.parede((x1, y1), (x0, y1), e, [(0, 0), (L, 0), (L, H), (L / 2, H + alt), (0, H)], [], "reboco", "reboco_int")
    comp = math.hypot(L / 2 + .55, (L / 2 + .55) * inc)
    c0, c1 = (0, y0 + e - .02, H + alt + .1), (0, y1 + .3, H + alt + .1)
    m.agua(c1, c0, (1, 0, -inc), comp, 31)
    m.agua(c1, c0, (-1, 0, -inc), comp, 32)
    for i in range(62):
        y = y0 + e + (P - e) * i / 62
        m.tubo((0, y, H + alt + .14), (0, y + .44, H + alt + .165), .13, .11, "barro", 8, mini=True)
    # interior
    m.quad((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), "ladrilho", col=True)
    n = 12  # abóbada de madeira
    pts = [((L / 2 - e) * math.cos(math.pi * i / n), H - 1.0 + 3.0 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    c = m.carta(14, P - 2 * e)
    s = 0
    for (a, b) in zip(pts, pts[1:]):
        d = math.dist(a, b)
        q = [(a[0], y0 + e, a[1]), (a[0], y1 - e, a[1]), (b[0], y1 - e, b[1]), (b[0], y0 + e, b[1])]
        w = P - 2 * e
        uv = [(s, 0), (s, w), (s + d, w), (s + d, 0)]
        nn = [Vector((-a[0], 0, -(a[1] - H + 1) * 1.3)), ] * 2 + [Vector((-b[0], 0, -(b[1] - H + 1) * 1.3))] * 2
        area = (Vector(q[1]) - Vector(q[0])).cross(Vector(q[2]) - Vector(q[0]))
        if area.dot(nn[0]) < 0:
            q, uv, nn = q[::-1], uv[::-1], nn[::-1]
        m.face(q, "azul_teto", uv, uv, c, nn)
        m.colide(q)
        s += d
    for i in range(7):  # arcos torais
        y = y0 + e + (P - 2 * e) * (i + .5) / 7
        for (a, b) in zip(pts, pts[1:]):
            m.tubo((a[0] * .985, y, a[1] - .03), (b[0] * .985, y, b[1] - .03), .09, .09, "madeira", 4, mini=True)
    for i in range(8):  # bancos
        y = y0 + 4.2 + i * 1.35
        for s in (-1, 1):
            with m.em(s * 2.65, y, z0):
                m.caixa(-1.7, -.2, .42, 1.7, .2, .47, "madeira", col=True)
                m.caixa(-1.7, -.26, .47, 1.7, -.21, .98, "madeira")
                for x in (-1.66, 1.6):
                    m.caixa(x, -.26, 0, x + .06, .2, .42, "madeira", mini=True)
    m.caixa(-.75, y0 + 3.0, z0 + .003, .75, y1 - 5.2, z0 + .02, "tecido_vermelho", "z")
    # altar
    with m.em(0, y1 - e, z0):
        for i in range(3):
            m.caixa(-4.4 + i * .4, -4.6 + i * .45, 0, 4.4 - i * .4, 0, .18 * (i + 1), "laje_pedra", "Yz", col=True)
        m.caixa(-1.3, -2.6, .54, 1.3, -1.8, 1.55, "branco", "z", col=True)
        m.caixa(-1.4, -2.7, 1.55, 1.4, -1.7, 1.62, "laje_pedra")
        for s in (-1, 1):
            for xx in (1.55, 2.35):
                m.torno([(.24, .54), (.24, .8), (.17, .9), (.15, 4.6), (.24, 4.75), (.26, 4.95), (0, 4.95)], "dourado", 14, (s * xx, -.7, 0))
        m.caixa(-2.8, -1.0, 5.45, 2.8, -.1, 5.85, "dourado", "Y")
        m.caixa(-2.0, -.28, .54, 2.0, -.02, 5.45, "azul_teto", "Y")
        for i in range(14):
            a0, a1 = math.pi * i / 14, math.pi * (i + 1) / 14
            m.tubo((2.6 * math.cos(a0), -.6, 5.85 + 1.5 * math.sin(a0)), (2.6 * math.cos(a1), -.6, 5.85 + 1.5 * math.sin(a1)), .13, .13, "dourado", 6, mini=True)
        m.caixa(-.06, -.45, 2.3, .06, -.33, 4.2, "dourado", mini=True)
        m.caixa(-.55, -.45, 3.4, .55, -.33, 3.52, "dourado", mini=True)
        for x in (-.9, -.6, .6, .9):
            m.tubo((x, -2.2, 1.62), (x, -2.2, 1.95), .022, .022, "branco", 6, mini=True)
            m.torno([(0, 0), (.018, .03), (0, .09)], "luz", 6, (x, -2.2, 1.95))
        m.luzes.append((m.P((0, -2.7, 2.9)), 170))
    for y in (-6, 0):  # lustres
        with m.em(0, y, 0):
            m.tubo((0, 0, 6.4), (0, 0, H + 1.9), .012, .012, "ferro", 4, mini=True)
            for i in range(20):
                a0, a1 = 2 * math.pi * i / 20, 2 * math.pi * (i + 1) / 20
                m.tubo((.8 * math.cos(a0), .8 * math.sin(a0), 6.2), (.8 * math.cos(a1), .8 * math.sin(a1), 6.2), .022, .022, "dourado", 5, mini=True)
                if i % 2 == 0:
                    m.torno([(0, 0), (.035, .03), (.03, .07), (0, .14)], "luz", 6, (.8 * math.cos(a0), .8 * math.sin(a0), 6.24))
                if i % 5 == 0:
                    m.tubo((.8 * math.cos(a0), .8 * math.sin(a0), 6.2), (0, 0, 7.0), .01, .01, "dourado", 4, mini=True)
            m.luzes.append((m.P((0, 0, 5.9)), 260))
    # torre sineira
    tw, th = 5.2, 17.0
    cx, cy = x1 + tw / 2 + .02, y0 + tw / 2
    with m.em(cx, cy, 0):
        r = tw / 2
        for i in range(4):
            a = [(-r, -r), (r, -r), (r, r), (-r, r)]
            sino = arco(tw / 2, 11.6, 2.1, 3.9)
            fr = [sino]
            if i == 0:
                fr += [arco(tw / 2, z0, 1.3, 2.6, .3)]
            m.parede(a[i], a[(i + 1) % 4], .6, [(0, 0), (tw, 0), (tw, th), (0, th)], fr, "reboco", "reboco_int", topo=False)
            with m.em(0, 0, 0, giro=90 * i):
                with m.em(0, -r, 0):
                    c = [(p - tw / 2, q) for p, q in sino]
                    moldura(m, c, .22, .09, "laje_pedra")
                    m.vaos.append({"c": godot(m.P((0, .3, 13.5))), "n": godot(m.tf[-1].to_3x3() @ Vector((0, -1, 0))), "w": 2.1, "h": 3.9})
                    for z in (5.4, 10.4, th - .35):
                        m.caixa(-r - .14, -.14, z, r + .14, 0, z + .32, "laje_pedra", "Y")
                    for s in (-1, 1):
                        m.caixa(s * r - (.55 if s > 0 else 0), -.06, 0, s * r + (.55 if s < 0 else 0), 0, th, "laje_pedra", "Yz")
                    if i == 0:
                        moldura(m, [(p - tw / 2, q) for p, q in fr[1]], .18, .07, "laje_pedra", True)
                        for s in (-1, 1):
                            folha(m, s * .645, z0, .64, 2.6, 0, -s, y=.2)
                        # relógio
                        with m.em(0, -.10, 8.0, rx=90):
                            m.torno([(0, 0), (.95, 0), (.95, .06), (.85, .07), (.85, .04), (0, .04)], "branco", 28)
                        for q, w2, l2 in ((-35, .035, .75), (62, .05, .5)):
                            with m.em(0, -.165, 8.0, ry=q):
                                m.caixa(-w2, -.012, 0, w2, 0, l2, "ferro", mini=True)
        m.quad((-r, -r, 11.0), (r, -r, 11.0), (r, r, 11.0), (-r, r, 11.0), "laje_pedra", col=True)
        m.quad((-r, r, th - .3), (r, r, th - .3), (r, -r, th - .3), (-r, -r, th - .3), "branco", col=True)
        # cúpula e cruz
        perfil = [(r * 1.08, th), (r * 1.12, th + .25)] + [(r * 1.02 * math.cos(math.pi / 2 * i / 10) ** .75, th + .35 + 3.3 * math.sin(math.pi / 2 * i / 10)) for i in range(10)]
        perfil += [(.42, th + 3.7), (.38, th + 4.5), (.52, th + 4.6), (.0, th + 5.4)]
        m.torno(perfil, "azulejo", 28)
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.torno([(.28, th), (.28, th + .5), (.14, th + .7), (.24, th + 1.0), (0, th + 1.7)], "laje_pedra", 10, (sx * (r - .15), sy * (r - .15), 0))
        m.caixa(-.05, -.05, th + 5.3, .05, .05, th + 7.0, "ferro")
        m.caixa(-.5, -.05, th + 6.3, .5, .05, th + 6.42, "ferro")
        # sino
        m.torno([(.80, 0), (.72, .10), (.56, .45), (.50, .85), (.38, 1.08), (0, 1.15)], "bronze", 24, (0, 0, 13.0))
        m.torno([(0, 1.05), (.34, 1.0), (.46, .8), (.52, .45), (.68, .08), (.80, 0)], "bronze", 24, (0, 0, 13.0))
        m.caixa(-r + .3, -.1, 14.2, r - .3, .1, 14.42, "madeira", col=True)
        m.luzes.append((m.P((0, 0, 12.0)), 120))
        t = th + 4.4
        for i in range(4):
            a, b = math.radians(45 + 90 * i), math.radians(135 + 90 * i)
            R = r * 1.45
            m.colide([(R * math.cos(a), R * math.sin(a), th), (R * math.cos(b), R * math.sin(b), th), (0, 0, t)])
    lim = [round(x0 + e, 2), z0, round(-(y1 - e), 2)], [round(x1 - e, 2), H + 1.5, round(-(y0 + e), 2)]
    m.volumes.append({"min": lim[0], "max": lim[1]})
    m.pontos["dim"] = [L + 2 * tw, P, th]
    return m


V, A, Pt, Pf, S, F = "vidro", "aberta", "porta", "porta_fechada", "sacada", "fechada"
CASAS = {
    # térrea simples, porta e janelas dos dois lados
    "casa_a": lambda: casa("casa_a", 8.4, 9.0, 1, {("f", 0): [(A, -2.6), (Pt, 0), (V, 2.6)], ("t", 0): [(V, -2.6), (Pt, 0), (A, 2.6)]}, semente=1),
    # sobrado com sacadas
    "casa_b": lambda: casa("casa_b", 10.2, 10.0, 2, {("f", 0): [(Pt, -3.3), (V, 0), (Pf, 3.3)], ("f", 1): [(S, -3.3), (S, 0), (V, 3.3)],
                                                       ("t", 0): [(V, 3.3), (Pt, 0)], ("t", 1): [(A, -3.0), (V, 0)]}, semente=2, piso_mat="ladrilho"),
    # casa de varanda, com janelas laterais (experimento de pilotagem do guia)
    "casa_c": lambda: casa("casa_c", 13.0, 10.0, 1, {("f", 0): [(A, -4.4), (V, -2.2), (Pt, 0), (V, 2.2), (A, 4.4)], ("t", 0): [(V, -4.2), (Pt, 0), (V, 4.2)],
                                                       ("d", 0): [(A, -2.2), (V, 2.2)], ("e", 0): [(A, 2.2), (V, -2.2)]}, varanda=2.6, semente=3, piso_mat="ladrilho", inclina=.48),
    # sobrado estreito
    "casa_d": lambda: casa("casa_d", 7.0, 9.4, 2, {("f", 0): [(Pt, -1.7), (V, 1.5)], ("f", 1): [(A, -1.7), (A, 1.5)],
                                                     ("t", 0): [(Pt, 0)], ("t", 1): [(V, -1.6), (A, 1.6)]}, semente=4),
    # térrea fechada (fecha o quarteirão sem custo de interior aberto)
    "casa_e": lambda: casa("casa_e", 9.6, 9.0, 1, {("f", 0): [(V, -3.3), (Pf, -1.1), (F, 1.1), (V, 3.3)], ("t", 0): [(V, -2.6), (Pf, 0), (V, 2.6)]}, semente=5),
    # casarão de esquina
    "casa_f": lambda: casa("casa_f", 14.0, 11.0, 2, {("f", 0): [(V, -5.2), (Pt, -2.6), (Pt, 0), (Pt, 2.6), (V, 5.2)], ("f", 1): [(V, -5.2), (S, -2.6), (S, 0), (S, 2.6), (V, 5.2)],
                                                       ("t", 0): [(Pt, -2.6), (V, 0), (Pt, 2.6)], ("t", 1): [(A, -2.6), (V, 0.4), (A, 3.6)],
                                                       ("d", 0): [(V, -2.6), (V, 2.6)], ("d", 1): [(A, -2.6), (V, 2.6)], ("e", 0): [(V, -2.6)], ("e", 1): [(V, 2.6), (A, -2.6)]}, semente=6, piso_mat="ladrilho", inclina=.46),
    "igreja": igreja,
}

if __name__ == "__main__":
    arg = sys.argv[1:]
    pv = arg[arg.index("--previa") + 1] if "--previa" in arg else None
    nomes = [a for a in arg if a in CASAS] or list(CASAS)
    for n in nomes:
        limpa()
        m = CASAS[n]()
        res = 2048 if n == "igreja" else 1024
        ob = m.objeto(res)
        if pv:
            D = m.pontos["dim"]
            exporta(m, [ob, m.obj_colisao()])
            bpy.data.objects[n + "_col"].hide_render = True
            previa(ob, f"{pv}/{n}.png", (D[0] * .9, -D[1] * 1.7, D[2] * .75), (0, 0, D[2] * .38), sol=(50, 0, 40), amostras=16, lente=30)
            continue
        if "--sem-luz" not in arg:
            assa(m, ob, res, 48)
        exporta(m, [ob, m.obj_colisao()])
