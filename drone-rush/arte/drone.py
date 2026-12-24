"""Falcão: o drone do jogador. Nariz em +Y (vira -Z, a frente do Godot).
Uso: python drone.py [--previa arquivo.png]"""
import sys
from comum import *

ALBEDO.update({"drone_cor": .5, "drone_branco": .7, "drone_escuro": .08, "carbono": .06, "lente": .02, "cobre": .4, "borracha": .05,
               "led_frente": .8, "led_tras": .8, "helice": .1, "grafite": .15})


def sec(w, h, zc, e, seg=40, achata=1.0):
    s = lambda t: math.copysign(abs(t) ** (2 / e), t)
    return [(w / 2 * s(math.cos(2 * math.pi * j / seg)), zc + h / 2 * s(math.sin(2 * math.pi * j / seg)) * (achata if math.sin(2 * math.pi * j / seg) < 0 else 1)) for j in range(seg)]


def loft(m, estacoes, mat, seg=40, infl=0.0):
    """estacoes = [(y, largura, altura, zc, expoente)]; interpola suave entre elas."""
    from scipy.interpolate import PchipInterpolator
    E = np.array(estacoes, float)
    ys = np.linspace(E[0, 0], E[-1, 0], 44)
    f = PchipInterpolator(E[:, 0], E[:, 1:])
    P = []
    for y in ys:
        w, h, zc, e = f(y)
        P.append([(x, y, z) for x, z in sec(max(w, 1e-4) + infl, max(h, 1e-4) + infl, zc, e, seg)])
    P = [[(-x, y, z) for x, y, z in l] for l in P]  # orientação para fora
    m.malha_grade(P, (lambda i, j: mat(ys[i], P[i][j][0], P[i][j][2], j)) if callable(mat) else mat, fecha=True)


CASCO = [(-.150, .001, .001, .012, 2.6), (-.147, .060, .040, .012, 3.2), (-.120, .092, .066, .012, 3.4), (-.04, .108, .074, .012, 3.2),
         (.05, .104, .072, .012, 3.0), (.115, .084, .060, .008, 2.8), (.150, .058, .042, .003, 2.5), (.166, .030, .022, .0, 2.2), (.171, .001, .001, .0, 2.0)]
MOTORES = [(-.205, .150, .030), (.205, .150, .030), (-.185, -.155, .046), (.185, -.155, .046)]


def corpo():
    m = Malha("drone_corpo")
    loft(m, CASCO, lambda y, x, z, j: "grafite")
    # carenagem superior: colorida nas laterais, branca no dorso; frestas mostram o casco
    def cor(y, x, z, j):
        if j >= 36 or y > .150 or y < -.135 or .052 < y < .058 or -.062 < y < -.056:
            return None
        t = abs(j + .5 - 18)  # distância angular ao topo: a fresta acompanha a curva do casco
        if 5 < t < 6:
            return None
        return "drone_branco" if t < 5 else "drone_cor"
    loft(m, CASCO, cor, 72, .006)
    # bateria com friso e trava
    m.bloco(0, -.098, .046, .060, .086, .028, "drone_escuro", 7)
    m.bloco(0, -.098, .0605, .044, .060, .004, "grafite", 8)
    for i in range(4):
        m.bloco(-.014 + i * .0093, -.128, .0612, .005, .0025, .0025, "led_frente", 4, 8)
    m.bloco(0, -.050, .056, .030, .010, .010, "drone_cor", 5)
    # entradas de ar e parafusos
    for s in (-1, 1):
        for i in range(5):
            m.bloco(s * .0475, -.018 + i * .010, .030, .012, .0035, .015, "drone_escuro", 6, 10)
        for y in (-.120, .035, .085):
            m.tubo((s * .040, y, .037), (s * .0405, y, .0435), .0028, .0028, "metal", 8, tampas=True)
    # GPS no dorso e antenas
    m.torno([(0, 0), (.019, 0), (.021, .003), (.021, .008), (.017, .011), (0, .012)], "drone_escuro", 28, (0, .012, .0505))
    m.torno([(.0135, .0112), (.0125, .0118), (.0, .0119)], "drone_cor", 24, (0, .012, .0508))
    for s in (-1, 1):
        m.tubo((s * .030, -.135, .034), (s * .052, -.188, .098), .0032, .0022, "borracha", 8, tampas=True)
        m.bloco(s * .0535, -.192, .102, .007, .010, .020, "drone_escuro", 4, 10)
    # nariz: sensores de visão com anel e faixas de LED (os "olhos" do Falcão)
    for s in (-1, 1):
        with m.em(s * .0215, .1525, .0165, giro=-s * 22, rx=-72):
            m.torno([(0, -.004), (.0085, -.004), (.0095, 0), (.0095, .004), (.0075, .005), (.0072, .003)], "drone_escuro", 20)
            m.torno([(0, .0045), (.004, .004), (.0072, .0028)][::-1], "lente", 18)
        with m.em(s * .0365, .1360, .012, giro=-s * 34):
            m.bloco(0, 0, 0, .026, .004, .0042, "led_frente", 5, 12)
    m.bloco(0, -.1495, .014, .040, .004, .005, "led_tras", 5, 12)
    # berço do gimbal
    m.bloco(0, .118, -.026, .058, .058, .010, "drone_escuro", 6)
    for s in (-1, 1):
        for y in (.100, .136):
            m.tubo((s * .021, y, -.030), (s * .021, y, -.0385), .0045, .0045, "borracha", 10)
    m.bloco(0, .118, -.041, .054, .050, .004, "grafite", 7)
    # barriga: sensores e dissipador
    m.bloco(0, -.02, -.026, .056, .110, .008, "drone_escuro", 7)
    for i in range(9):
        m.bloco(0, -.060 + i * .0075, -.0315, .046, .0026, .006, "metal", 7, 10)
    for s in (-1, 1):
        m.torno([(.0075, -.0345), (.0080, -.0310)], "drone_escuro", 16, (s * .014, .040, 0))
        with m.em(s * .014, .040, -.0325, rx=180):
            m.torno([(.0072, 0), (.004, .0015), (0, .002)], "lente", 14)
    # braços: tubo de carbono achatado com abraçadeiras
    for k, (x, y, z) in enumerate(MOTORES):
        s = 1 if x > 0 else -1
        a = Vector((s * .040, .070 if y > 0 else -.072, .010))
        b = Vector((x, y, z - .022))
        d = (b - a)
        L = d.length
        d.normalize()
        lat = d.cross(Vector((0, 0, 1))).normalized()
        up = lat.cross(d)
        P = []
        for i in range(12):
            t = i / 11
            r = .0125 * (1 - .28 * t)
            c = a + d * (L * t) + Vector((0, 0, .006 * math.sin(math.pi * t)))
            P.append([tuple(c + lat * (r * math.cos(q)) * 1.25 + up * (r * .82 * math.sin(q))) for q in [2 * math.pi * j / 18 for j in range(18)]])
        m.malha_grade([l[::-1] for l in P], "carbono", fecha=True, uv=None)
        for t, r in ((.06, .0185), (.90, .0145)):
            c = a + d * (L * t) + Vector((0, 0, .006 * math.sin(math.pi * t)))
            m.tubo(c - d * .010, c + d * .010, r, r * .94, "drone_escuro" if t < .5 else "drone_cor", 20, tampas=True)
        # fio e faixa de LED sob o braço
        c0, c1 = a + d * (L * .30) - up * .0105, a + d * (L * .80) - up * .0085
        m.tubo(c0, c1, .0022, .0022, "led_frente" if y > 0 else "led_tras", 6, tampas=True)
        # base do motor, estator de cobre, sino e eixo
        with m.em(x, y, z):
            m.torno([(0, -.036), (.017, -.036), (.0215, -.030), (.0215, -.017), (.019, -.013), (0, -.013)], "drone_cor", 28)
            m.torno([(.0225, -.031), (.0228, -.027), (.0225, -.023)], "drone_escuro", 28)
            m.torno([(.0145, -.013), (.0145, .001)], "cobre", 24)
            for i in range(12):
                q = 2 * math.pi * i / 12
                m.bloco(.0148 * math.cos(q), .0148 * math.sin(q), -.0065, .0042, .0042, .010, "cobre", 4, 8)
            m.torno([(.0195, -.0095), (.0200, -.0085), (.0200, .0015), (.0185, .0045), (.0075, .0070), (.0060, .0070)], "metal", 32)
            m.torno([(.0196, -.0095), (.0180, -.0090), (.0180, .0)], "drone_escuro", 28)
            for i in range(6):
                with m.em(0, 0, 0, giro=60 * i):
                    m.bloco(.0128, 0, .0058, .0065, .0042, .0022, "drone_escuro", 4, 8)
            m.tubo((0, 0, .004), (0, 0, .020), .0024, .0024, "metal", 10, tampas=True)
            # pé de pouso
            h = .052 if y > 0 else .068
            m.tubo((0, 0, -.034), (0, .004 if y > 0 else -.004, -.034 - h), .0055, .0036, "drone_escuro", 12)
            m.bloco(0, .004 if y > 0 else -.004, -.036 - h, .010, .015, .007, "borracha", 3, 12)
    return m


def gimbal():
    """Câmera estabilizada; gira em torno do próprio centro com a inclinação da lente."""
    m = Malha("drone_gimbal")
    m.bloco(0, .004, 0, .034, .036, .030, "drone_escuro", 5, 28)
    with m.em(0, .021, 0, rx=-90):
        m.torno([(0, 0), (.0150, 0), (.0155, .003), (.0150, .009), (.0128, .010), (.0122, .007)], "metal", 32)
        m.torno([(.0122, .0070), (.009, .0082), (.005, .0090), (0, .0093)], "lente", 28)
        m.torno([(.0158, .0040), (.0160, .0050), (.0158, .0060)], "drone_cor", 32)
    for s in (-1, 1):
        with m.em(s * .0175, .002, 0, ry=90 * s):
            m.torno([(0, 0), (.009, 0), (.009, .004), (.007, .0055), (0, .0055)], "grafite", 20)
    return m


def garfo():
    m = Malha("drone_garfo")
    m.torno([(0, .020), (.010, .020), (.010, .030), (0, .030)], "metal", 20)
    m.bloco(0, -.002, .0205, .056, .014, .005, "drone_escuro", 6)
    for s in (-1, 1):
        m.bloco(s * .0262, 0, .008, .0045, .013, .032, "drone_escuro", 5, 14)
    return m


def helice():
    m = Malha("drone_helice")
    m.torno([(0, -.002), (.0085, -.002), (.0090, .003), (.0065, .0065), (.0030, .0080), (0, .0080)], "drone_escuro", 20)
    R = .118
    for b in range(3):
        with m.em(0, 0, .002, giro=120 * b):
            sup, inf = [], []
            for i in range(15):
                t = i / 14
                r = .006 + (R - .006) * t
                ch = (.011 + .017 * math.sin(math.pi * min(1, t * 1.05 + .10)) ** .8) * (1 - .55 * max(0, t - .8) / .2)
                tor = math.radians(26 - 17 * t)
                desl = -.004 + .010 * t * t
                ls, li = [], []
                for j in range(7):
                    u = j / 6 - .5
                    esp = .0019 * (1 - (2 * u) ** 2) * (1 - .5 * t) + .0003
                    cam = .0016 * (1 - (2 * u) ** 2)
                    x, z = u * ch + desl, 0
                    px, pz = x * math.cos(tor), x * math.sin(tor)
                    ls.append((r, px, pz + cam + esp))
                    li.append((r, px, pz + cam - esp))
                sup.append(ls)
                inf.append(li[::-1])
            f = lambda i, j: "helice" if i < 12 else "drone_cor"
            for G in (sup, inf):
                G = [l[::-1] for l in G]
                m.malha_grade(G, f)
    return m


if __name__ == "__main__":
    pv = sys.argv[sys.argv.index("--previa") + 1] if "--previa" in sys.argv else None
    limpa()
    pos = {"motores": [godot(p) for p in MOTORES], "gimbal": godot((0, .128, -.066))}
    pecas = {}
    for f in (corpo, gimbal, garfo, helice):
        m = f()
        ob = m.objeto(1024 if f is corpo else 256)
        if not pv:
            assa(m, ob, 1024 if f is corpo else 256, 96, chao=False)
        if f is corpo:
            m.pontos.update(pos)
        exporta(m, [ob])
        pecas[m.nome] = ob
        ob.hide_render = not pv
    if pv:
        cores = {"drone_cor": (.85, .20, .03), "drone_branco": (.82, .82, .80), "drone_escuro": (.02, .02, .022), "grafite": (.055, .058, .065), "carbono": (.03, .03, .033),
                 "metal": (.55, .55, .57), "lente": (.004, .004, .010), "cobre": (.75, .30, .12), "borracha": (.015, .015, .015), "helice": (.02, .02, .022)}
        for mt in bpy.data.materials:
            b = mt.node_tree.nodes["Principled BSDF"]
            if mt.name in cores:
                b.inputs["Base Color"].default_value = cores[mt.name] + (1,)
            b.inputs["Roughness"].default_value = {"metal": .28, "lente": .03, "drone_cor": .28, "drone_branco": .32, "cobre": .3}.get(mt.name, .45)
            b.inputs["Metallic"].default_value = 1.0 if mt.name in ("metal", "cobre") else 0
            if mt.name.startswith("led"):
                b.inputs["Emission Color"].default_value = (.6, .9, 1, 1) if "frente" in mt.name else (1, .05, .02, 1)
                b.inputs["Emission Strength"].default_value = 6
        g = Vector((0, .128, -.066))
        pecas["drone_gimbal"].location = g
        pecas["drone_garfo"].location = g
        h = pecas["drone_helice"]
        for i, p in enumerate(MOTORES):
            o = h if i == 0 else h.copy()
            if i:
                bpy.context.scene.collection.objects.link(o)
            o.location = Vector(p) + Vector((0, 0, .012))
            o.rotation_euler.z = i * .7
        previa(None, pv, (.42, .62, .30), (0, .0, -.005), sol=(40, 0, -160), amostras=48, lente=52, chao=False, res=(1300, 850))
