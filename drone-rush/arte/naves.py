"""Os outros modelos do hangar: naves Cometa e Vórtice, drones de corrida Raio e Flecha. Nariz em +Y.
Uso: python naves.py [cometa vortice raio flecha] [--previa pasta]"""
import sys
from comum import *
from drone import sec, loft, MOTORES

ALBEDO.update({"energia": .8, "vidro_nave": .03, "placa": .1, "amarelo": .5, "anodizado": .5})


def face(m, pts, mat):
    """Face plana com UV em metros no próprio plano."""
    P = [Vector(p) for p in pts]
    n = Vector((0, 0, 0))
    for i in range(len(P)):  # normal de Newell: aceita contornos côncavos
        a, b = P[i], P[(i + 1) % len(P)]
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    n.normalize()
    u = n.orthogonal().normalized() if abs(n.z) < .9 else Vector((1, 0, 0))
    v = n.cross(u)
    m.face([tuple(p) for p in P], mat, [(p.dot(u), p.dot(v)) for p in P])


def chapa(m, pts, z0, z1, mat, borda=None):
    """Extrusão de um contorno (anti-horário visto de cima)."""
    face(m, [(x, y, z1) for x, y in pts], mat)
    face(m, [(x, y, z0) for x, y in pts[::-1]], mat)
    n = len(pts)
    for i in range(n):
        (a, b), (c, d) = pts[i], pts[(i + 1) % n]
        face(m, [(a, b, z0), (c, d, z0), (c, d, z1), (a, b, z1)], borda or mat)


def arco(cx, cy, r, a0, a1, n=8):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def motor(m, x, y, z, r=.0195, cor="metal", base="drone_escuro"):
    """Motor sem escova aberto: base, bobinas de cobre, sino com janelas e porca. z = altura do topo do sino."""
    k = r / .0195
    with m.em(x, y, z):
        m.torno([(0, -.022 * k), (.0190 * k, -.022 * k), (.0195 * k, -.019 * k), (.0195 * k, -.016 * k), (0, -.016 * k)], base, 24)
        m.torno([(.0140 * k, -.016 * k), (.0140 * k, -.001)], "cobre", 20)
        for i in range(9):
            q = 2 * math.pi * i / 9
            m.bloco(.0150 * k * math.cos(q), .0150 * k * math.sin(q), -.0095 * k, .0055 * k, .0055 * k, .0115 * k, "cobre", 4, 8)
        m.torno([(.0192 * k, -.0135 * k), (.0198 * k, -.0125 * k), (.0198 * k, -.0020 * k), (.0180 * k, .0020 * k), (.0080 * k, .0035 * k), (0, .0035 * k)], cor, 28)
        m.torno([(.0200 * k, -.0135 * k), (.0201 * k, -.0115 * k), (.0200 * k, -.0095 * k)], "drone_escuro", 28)
        for i in range(6):
            with m.em(0, 0, 0, giro=60 * i):
                m.bloco(.0128 * k, 0, .0024 * k, .0070 * k, .0046 * k, .0030 * k, "drone_escuro", 4, 8)
        m.tubo((0, 0, .002), (0, 0, .018), .0025, .0025, "metal", 10, tampas=True)


def fio(m, pts, r, mat):
    P = [Vector(p) for p in pts]
    n = 5
    A = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for j in range(n):
            t = j / n
            A.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    A.append(P[-1])
    for a, b in zip(A, A[1:]):
        m.tubo(a, b, r, r, mat, 6, mini=True)


# ------------------------------------------------------------------ Raio: quadro de carbono aberto
def raio():
    m = Malha("drone_raio")
    MT = [(-.152, .140), (.152, .140), (-.152, -.140), (.152, -.140)]
    z = -.004
    # chapa de baixo: corpo e quatro braços numa peça só
    for x, y in MT:
        d = Vector((x, y, 0)).normalized()
        l = Vector((-d.y, d.x, 0))
        a, b = d * .030, Vector((x, y, 0))
        w0, w1 = .0135, .0100
        fim = [tuple((b + d * (.0215 * math.cos(t)) + l * (.0215 * math.sin(t)))[:2]) for t in [math.radians(-125 + 250 * i / 12) for i in range(13)]]
        chapa(m, [tuple((a - l * w0)[:2]), *fim, tuple((a + l * w0)[:2])], z - .0045, z, "carbono")
        # controlador, fios e fita do braço
        c = d * .105
        with m.em(c.x, c.y, z, giro=math.degrees(math.atan2(d.y, d.x))):
            m.bloco(0, 0, .0030, .034, .017, .0055, "drone_escuro", 6, 14)
            m.bloco(.004, 0, .0058, .010, .010, .0012, "metal", 8, 10)
            for s in (-1, 0, 1):
                fio(m, [(.016, s * .0045, .003), (.034, s * .0055, .0035), (.060, s * .004, .004), (.076, s * .003, .004)], .0014, "drone_cor" if s else "drone_escuro")
            m.bloco(.040, 0, .0008, .007, .024, .0085, "borracha", 6, 12)
        motor(m, x, y, .0265, .0205, "anodizado")
        m.torno([(.0060, -.0055), (.0060, -.0125), (.0045, -.0140), (0, -.0140)], "borracha", 12, (x, y, z))
        m.bloco(x + d.x * .012, y + d.y * .012, z - .0062, .026, .0075, .0032, "led_frente" if y > 0 else "led_tras", 5, 10)
    corpo = [(-.024, -.080), (.024, -.080), (.028, -.070), (.028, .070), (.020, .088), (-.020, .088), (-.028, .070), (-.028, -.070)]
    chapa(m, corpo, z - .0040, z + .0020, "carbono")
    chapa(m, [(-.020, -.082), (.020, -.082), (.024, -.074), (.024, -.030), (.015, -.020), (.015, .020), (.024, .030), (.024, .064), (.017, .074), (-.017, .074), (-.024, .064), (-.024, .030), (-.015, .020), (-.015, -.020), (-.024, -.030), (-.024, -.074)],
          .0320, .0345, "carbono")
    for x, y in ((-.0195, -.074), (.0195, -.074), (-.0195, .064), (.0195, .064), (-.0195, -.034), (.0195, -.034), (-.0195, .034), (.0195, .034)):
        m.tubo((x, y, z + .001), (x, y, .0325), .0031, .0031, "anodizado", 6)
        m.torno([(0, .0375), (.0030, .0372), (.0036, .0345)][::-1], "metal", 10, (x, y, 0))
    # placas empilhadas com componentes
    for k, zz in enumerate((.0060, .0150)):
        m.caixa(-.0170, -.0170, zz, .0170, .0170, zz + .0016, "placa", mini=True)
        for x, y in ((-.0145, -.0145), (.0145, -.0145), (-.0145, .0145), (.0145, .0145)):
            m.tubo((x, y, z + .002), (x, y, zz + .0045), .0021, .0021, "metal", 6, True, mini=True)
        rng = np.random.default_rng(k)
        for _ in range(16):
            x, y = rng.uniform(-.012, .012, 2)
            w = rng.uniform(.0015, .0055)
            m.caixa(x - w / 2, y - w / 2, zz + .0016, x + w / 2, y + w / 2, zz + rng.uniform(.0024, .0036), ("drone_escuro", "metal", "cobre")[int(rng.integers(3))], mini=True)
    m.caixa(-.0130, -.066, .0045, .0130, -.036, .0110, "metal", mini=True)  # transmissor de vídeo com aletas
    for i in range(7):
        m.caixa(-.0130, -.0645 + i * .0042, .0110, .0130, -.0628 + i * .0042, .0150, "metal", mini=True)
    m.tubo((.0085, -.026, .0105), (.0085, -.0065 - .032, .0105), .0055, .0055, "drone_escuro", 14, True)
    # câmera inclinada entre as laterais
    for s in (-1, 1):
        with m.em(s * .0165, .078, .0140):
            q = [(-.018, -.016), (.014, -.016), (.017, .004), (.004, .017), (-.018, .017)]
            f = [(0, a, b) for a, b in q]
            face(m, f if s > 0 else f[::-1], "carbono")
            face(m, [(-s * .0022, a, b) for a, b in (q[::-1] if s > 0 else q)], "carbono")
            for i in range(5):
                (a, b), (c, d) = q[i], q[(i + 1) % 5]
                f = [(0, a, b), (-s * .0022, a, b), (-s * .0022, c, d), (0, c, d)]
                face(m, f if s > 0 else f[::-1], "carbono")
    with m.em(0, .080, .0150, rx=26):
        m.bloco(0, 0, 0, .0270, .0240, .0260, "drone_cor", 7, 24)
        with m.em(0, .012, 0, rx=-90):
            m.torno([(0, 0), (.0108, 0), (.0112, .003), (.0106, .0105), (.0088, .0115), (.0082, .0090)], "drone_escuro", 28)
            m.torno([(.0084, .0088), (.006, .0108), (.003, .0120), (0, .0123)], "lente", 24)
    # bateria com fita e conector
    m.bloco(0, -.006, .0510, .040, .092, .0300, "drone_escuro", 9, 28)
    m.bloco(0, -.006, .0510, .0405, .058, .0306, "drone_cor", 9, 28)
    m.bloco(0, .010, .0512, .0420, .0170, .0322, "tecido_preto", 9, 28)
    m.bloco(.012, .010, .0680, .012, .0110, .0024, "metal", 5, 12)
    m.bloco(0, -.0225, .0668, .020, .010, .0006, "drone_branco", 6, 12)
    fio(m, [(-.006, -.052, .052), (-.010, -.072, .054), (-.012, -.086, .040), (-.010, -.084, .024)], .0026, "drone_escuro")
    fio(m, [(.006, -.052, .052), (.004, -.076, .056), (.000, -.090, .042), (-.004, -.084, .024)], .0026, "vermelho_palco")
    m.bloco(-.0065, -.086, .0230, .016, .014, .0090, "amarelo", 5, 12)
    # antenas
    for s in (-1, 1):
        fio(m, [(s * .014, -.076, .030), (s * .026, -.094, .046), (s * .036, -.106, .074)], .0019, "borracha")
        m.tubo((s * .036, -.106, .074), (s * .040, -.110, .086), .0026, .0022, "drone_branco", 8, True)
    fio(m, [(.0, -.064, .012), (.0, -.088, .012), (.0, -.100, .034), (.0, -.104, .056)], .0022, "drone_escuro")
    m.torno([(0, .0), (.0125, .0), (.0135, .003), (.0135, .009), (.010, .014), (0, .016)], "drone_cor", 24, (0, -.104, .056))
    m.bloco(0, -.0835, .0100, .034, .003, .0065, "led_tras", 5, 14)
    m.pontos.update(motores=[godot((x, y, .0265 - .003)) for x, y in MT], raio=.112, chao=.030)
    return m


# ------------------------------------------------------------------ Flecha: casco fechado e fino
def flecha():
    m = Malha("drone_flecha")
    MT = [(-.138, .162, .012), (.138, .162, .012), (-.150, -.138, .024), (.150, -.138, .024)]
    C = [(-.190, .001, .001, .034, 2.0), (-.175, .018, .030, .031, 2.0), (-.120, .040, .062, .024, 2.2), (-.040, .062, .078, .017, 2.3), (.040, .066, .072, .011, 2.3), (.110, .054, .056, .004, 2.2),
         (.170, .034, .034, -.002, 2.0), (.205, .014, .015, -.004, 2.0), (.215, .001, .001, -.004, 2.0)]
    loft(m, C, "drone_escuro")

    def cor(y, x, z, j):
        t = abs(j + .5 - 18)
        if j >= 37 or j < 0 or y > .196 or y < -.168 or .070 < y < .075 or -.090 < y < -.085:
            return None
        if .080 < y < .150 and t < 8:
            return None  # moldura da câmera
        faixa = (y * .9 + z * .6) % .115
        if t < 2.4:
            return "drone_branco"
        if 11 < t < 12.4:
            return None
        return "drone_branco" if y < -.088 and t < 14 or -.030 < y < -.010 or -.050 < y < -.043 else "drone_cor"
    loft(m, C, cor, 72, .005)
    # visor escuro com a câmera dentro
    loft(m, [(.072, .001, .001, .026, 2.2), (.082, .040, .026, .025, 2.2), (.115, .044, .032, .018, 2.2), (.150, .030, .024, .009, 2.2), (.166, .001, .001, .006, 2.2)], "vidro_nave", 36)
    # deriva traseira
    P = []
    for i in range(9):
        t = i / 8
        ch, y0, zz, e = .078 - .046 * t, -.112 - .050 * t, .048 + .056 * t, .0046 * (1 - .6 * t)
        P.append([(e * math.sin(2 * math.pi * k / 16) * (1.2 if k < 8 else 1.2), y0 - ch / 2 + ch / 2 * math.cos(2 * math.pi * k / 16), zz) for k in range(16)])
    m.malha_grade([l for l in P], lambda i, j: "drone_branco" if i < 5 else "drone_cor", fecha=True)
    face(m, [p for p in P[-1]][::-1], "drone_cor")
    m.bloco(0, -.158, .060, .004, .006, .032, "led_tras", 4, 10)
    # braços em perfil de asa, com nacele em gota
    for x, y, z in MT:
        s = 1 if x > 0 else -1
        a, b = Vector((s * .018, .066 if y > 0 else -.052, .004)), Vector((x, y, z - .020))
        P = []
        for i in range(12):
            t = i / 11
            c = a.lerp(b, t) + Vector((0, 0, .005 * math.sin(math.pi * t)))
            ch, e = .046 - .022 * t, .0076 - .0026 * t
            P.append([(c.x, c.y + ch / 2 * math.cos(q) - .004 * math.cos(2 * q), c.z + e * math.sin(q)) for q in [2 * math.pi * k / 20 for k in range(20)]])
        P = P if s > 0 else [l[::-1] for l in P]
        m.malha_grade([l[::-1] for l in P], lambda i, j: "drone_cor" if i in (8, 9) else "carbono", fecha=True)
        E = [(-.046, .001, .001, 0, 2), (-.040, .012, .012, 0, 2), (-.016, .033, .030, 0, 2.1), (.012, .042, .034, 0, 2.2), (.026, .028, .024, 0, 2.1), (.032, .001, .001, 0, 2)]
        with m.em(x, y, z - .020):
            loft(m, E, "drone_cor", 24)
            m.bloco(0, -.0385, 0, .009, .010, .009, "led_tras" if y < 0 else "led_frente", 3, 10)
        motor(m, x, y, z + .012, .0185, "metal")
        m.tubo((x, y, z - .034), (x, y - .006, z - .034 - (.026 if y > 0 else .038)), .0042, .0026, "drone_escuro", 10)
        m.bloco(x, y - .006, z - .036 - (.026 if y > 0 else .038), .007, .013, .006, "borracha", 3, 10)
    # tomadas de ar, parafusos e fitas de luz
    for s in (-1, 1):
        with m.em(s * .0335, -.010, .006, giro=s * 3):
            m.bloco(0, 0, 0, .008, .052, .017, "drone_escuro", 6, 20)
            for i in range(4):
                m.bloco(s * .0022, -.017 + i * .0115, 0, .006, .0022, .013, "metal", 5, 8)
        with m.em(s * .0300, .108, -.012, giro=s * 11):
            m.bloco(0, 0, 0, .004, .056, .0035, "led_frente", 5, 12)
        for y in (-.100, .055):
            m.torno([(0, .0022), (.0030, .0018), (.0036, 0)][::-1], "metal", 8, (s * .010, y, .058 if y < 0 else .049))
        m.tubo((s * .010, -.150, .046), (s * .022, -.186, .084), .0020, .0016, "borracha", 8, True)
    with m.em(0, .1995, -.004, rx=-90):
        m.torno([(0, 0), (.0085, 0), (.0090, .004), (.0078, .0075), (.0070, .0065)], "metal", 24)
        m.torno([(.0072, .006), (.004, .0085), (0, .0093)], "lente", 20)
    m.pontos.update(motores=[godot((x, y, z + .009)) for x, y, z in MT], raio=.112, chao=.062)
    return m


# ------------------------------------------------------------------ Cometa: nave com asas em flecha
def duto(m, x, y, z, r, h, fora="drone_escuro", raios=5):
    """Anel com rotor no meio."""
    with m.em(x, y, z):
        k = h / 2
        m.torno([(r, -k), (r + .006, -k), (r + .009, -k * .5), (r + .009, k * .5), (r + .006, k), (r + .001, k), (r, k * .8)], fora, 44)
        m.torno([(r, k * .8), (r, -k)], "grafite", 44)
        m.torno([(r + .0092, -.0012), (r + .0100, 0), (r + .0092, .0012)], "energia", 44)
        m.torno([(r, k * .55), (0, k * .55)][::-1], "carbono", 44)  # fundo escuro: a asa não aparece dentro do duto
        m.torno([(r, -k * .55), (0, -k * .55)], "carbono", 44)
        for i in range(raios):
            a = 2 * math.pi * (i + .3) / raios
            m.tubo((.010 * math.cos(a), .010 * math.sin(a), -k * .7), ((r + .002) * math.cos(a), (r + .002) * math.sin(a), -k * .7), .0024, .0018, "metal", 8)
        m.torno([(0, -k), (.010, -k), (.012, -k * .6), (.012, 0), (0, 0)], "drone_escuro", 20)


def cometa():
    m = Malha("drone_cometa")
    C = [(-.200, .058, .030, .006, 3.0), (-.196, .070, .040, .006, 3.0), (-.120, .088, .058, .008, 2.8), (-.030, .092, .060, .008, 2.6), (.060, .076, .050, .006, 2.4), (.140, .048, .034, .002, 2.3), (.205, .022, .017, -.002, 2.1), (.232, .001, .001, -.003, 2.0)]
    loft(m, C, "grafite")

    def cor(y, x, z, j):
        t = abs(j + .5 - 18)
        if j >= 36 or y > .214 or y < -.186 or .096 < y < .100 or -.066 < y < -.061 or -.146 < y < -.142:
            return None
        if 7.4 < t < 8.5:
            return None
        if t < 7.4:
            return "drone_branco" if y < .097 or t > 3 else "drone_cor"
        return "drone_cor"
    loft(m, C, cor, 72, .005)
    loft(m, [(-.030, .001, .001, .034, 2.2), (-.016, .032, .022, .034, 2.2), (.030, .044, .038, .030, 2.2), (.080, .032, .030, .021, 2.2), (.118, .001, .001, .013, 2.2)], "vidro_nave", 40)
    m.bloco(0, .030, .0495, .0030, .080, .0030, "grafite", 6, 12)
    # asas
    for s in (-1, 1):
        P = []
        for i in range(15):
            t = i / 14
            x = .034 + .176 * t
            ata, fug = .105 - .205 * t ** 1.05, -.150 - .020 * t
            e = .0095 * (1 - .62 * t)
            z = .004 - .010 * t
            P.append([(s * x, (ata + fug) / 2 + (ata - fug) / 2 * math.cos(q), z + e * math.sin(q) * (1 + .35 * math.cos(q))) for q in [2 * math.pi * k / 28 for k in range(28)]])
        G = P if s < 0 else [l[::-1] for l in P]
        m.malha_grade(G, lambda i, j: "grafite" if i in (3, 11) else ("drone_branco" if i > 11 else "drone_cor"), fecha=True)
        duto(m, s * .118, -.058, -.001, .050, .030)
        # ponta com aleta e luz
        F = []
        for i in range(8):
            t = i / 7
            ch, zz = .060 - .026 * t, -.018 + .072 * t
            F.append([(s * (.210 + .012 * t) + .0036 * (1 - .5 * t) * math.sin(q), -.130 - .030 * t + ch / 2 * math.cos(q), zz) for q in [2 * math.pi * k / 16 for k in range(16)]])
        m.malha_grade(F, lambda i, j: "drone_cor" if i > 4 else "drone_escuro", fecha=True)
        face(m, F[-1][::-1], "drone_cor")
        face(m, F[0], "drone_escuro")
        m.bloco(s * .222, -.172, .040, .0045, .006, .026, "led_tras", 4, 10)
        # bordo de ataque aceso
        a, b = Vector((s * .058, .080, .0035)), Vector((s * .196, -.076, -.0045))
        m.tubo(a, b, .0016, .0012, "led_frente", 6, tampas=True)
        # propulsores
        with m.em(s * .026, -.186, .008, rx=90):
            m.torno([(0, -.030), (.0195, -.030), (.0230, -.018), (.0235, .004), (.0205, .022), (.0180, .024), (.0172, .018)], "metal", 32)
            m.torno([(.0174, .0185), (.0150, .004), (0, .000)], "energia", 28)
            for i in range(10):
                q = 2 * math.pi * i / 10
                with m.em(.0218 * math.cos(q), .0218 * math.sin(q), .012, giro=math.degrees(q)):
                    m.bloco(0, 0, 0, .0030, .0080, .020, "grafite", 5, 8)
        # entradas de ar laterais e patins
        with m.em(s * .0450, .040, .004, giro=s * 7):
            m.bloco(0, 0, 0, .016, .058, .024, "drone_escuro", 6, 24)
            for i in range(3):
                m.bloco(s * .003, .022, -.006 + i * .006, .014, .018, .0018, "metal", 5, 8)
        m.tubo((s * .034, .060, -.018), (s * .044, .060, -.052), .0034, .0028, "drone_escuro", 8)
        m.tubo((s * .034, -.090, -.018), (s * .044, -.090, -.052), .0034, .0028, "drone_escuro", 8)
        m.tubo((s * .044, .092, -.050), (s * .044, -.124, -.052), .0036, .0036, "borracha", 8, True)
    # barriga e nariz
    m.bloco(0, -.030, -.026, .050, .150, .012, "drone_escuro", 7)
    for i in range(6):
        m.bloco(0, -.085 + i * .011, -.0325, .036, .0050, .004, "metal", 7, 10)
    with m.em(0, .120, -.018, rx=-50):
        m.torno([(0, -.004), (.013, -.004), (.014, .004), (.0115, .009), (.010, .007)], "drone_escuro", 24)
        m.torno([(.0102, .006), (.006, .0095), (0, .0108)], "lente", 22)
    for s in (-1, 1):
        with m.em(s * .0165, .186, .003, giro=-s * 16):
            m.bloco(0, 0, 0, .0030, .030, .0035, "led_frente", 5, 12)
    m.pontos.update(motores=[godot((s * .118, -.058, .0125)) for s in (-1, 1)], raio=.049, chao=.056, propulsores=[godot((s * .026, -.212, .008)) for s in (-1, 1)])
    return m


# ------------------------------------------------------------------ Vórtice: anel com rotor central
def vortice():
    m = Malha("drone_vortice")
    R, n = .152, 96

    def anel(i):
        a = 2 * math.pi * i / n
        larg = .040 + .016 * max(0, math.cos(a - math.pi / 2)) ** 6
        alt = .023 + .004 * math.cos(3 * (a - math.pi / 2))
        c, s_ = math.cos(a), math.sin(a)
        o = []
        for j in range(28):
            q = 2 * math.pi * j / 28
            u = math.copysign(abs(math.cos(q)) ** .72, math.cos(q)) * larg / 2
            z = math.copysign(abs(math.sin(q)) ** .82, math.sin(q)) * alt
            o.append(((R + u) * c, (R + u) * s_, z))
        return o

    def cor(i, j):
        g = (i * 360 / n - 90) % 120
        if i % 16 == 0 or j in (0, 27, 13, 14):
            return "grafite"
        if j > 14:
            return "drone_escuro"
        if g < 26 or g > 94:
            return "drone_branco" if 3 < j < 11 else "drone_cor"
        return "drone_cor" if j < 8 else "grafite"
    m.malha_grade([anel(i) for i in range(n)] + [anel(0)], cor, fecha=True)
    # fita de energia no lábio interno e externo
    for r, z, e in ((R - .0215, .0120, .0022), (R + .0215, .0, .0018)):
        m.torno([(r - e * .4, z - e), (r + e, z), (r - e * .4, z + e)] if r > R else [(r + e * .4, z - e), (r - e, z), (r + e * .4, z + e)][::-1], "energia", 72)
    # cubo central com três braços em lâmina
    m.torno([(0, -.030), (.018, -.030), (.026, -.022), (.026, -.006), (.018, .002), (0, .002)], "drone_escuro", 32)
    m.torno([(.0262, -.018), (.0275, -.014), (.0262, -.010)], "energia", 32)
    m.torno([(0, .040), (.009, .037), (.017, .026), (.020, .014), (.018, .008)][::-1], "drone_cor", 32)
    m.torno([(.0205, .013), (.0215, .015), (.0205, .017)], "drone_branco", 32)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        d, l = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        P = []
        for i in range(8):
            t = i / 7
            c = d * (.022 + (R - .036) * t) + Vector((0, 0, -.014 + .004 * t))
            ch, e = .017 + .010 * abs(t - .4), .0042
            P.append([tuple(c + l * (ch / 2 * math.cos(q)) + Vector((0, 0, e * math.sin(q)))) for q in [2 * math.pi * j / 16 for j in range(16)]])
        m.malha_grade(P, "carbono", fecha=True)
    # casulos: sensores na frente, motores auxiliares atrás
    loft(m, [(.108, .001, .001, .012, 2.4), (.116, .046, .026, .013, 2.6), (.150, .064, .040, .010, 2.6), (.185, .050, .034, .006, 2.4), (.205, .026, .020, .002, 2.2), (.212, .001, .001, .001, 2)], "drone_branco", 36)
    loft(m, [(.140, .001, .001, .026, 2.2), (.150, .042, .026, .021, 2.2), (.176, .044, .034, .014, 2.2), (.200, .026, .022, .007, 2.2), (.211, .001, .001, .003, 2)], "vidro_nave", 32, .003)
    for s in (-1, 1):
        with m.em(s * .0300, .172, .004, giro=-s * 24):
            m.bloco(0, 0, 0, .0035, .030, .0045, "led_frente", 5, 12)
        a = math.radians(-90 + s * 60)
        x, y = R * math.cos(a), R * math.sin(a)
        with m.em(x, y, .004, giro=s * 12):
            loft(m, [(-.066, .020, .020, .004, 2.2), (-.062, .030, .030, .004, 2.3), (-.020, .040, .046, .004, 2.5), (.030, .036, .040, .004, 2.4), (.056, .016, .018, .002, 2.2), (.064, .001, .001, .001, 2)], lambda yy, xx, zz, j: "grafite" if -.030 < yy < -.026 else ("drone_cor" if yy > -.028 else "drone_escuro"), 32)
            with m.em(0, -.066, .004, rx=90):
                m.torno([(0, -.006), (.0150, -.006), (.0160, .004), (.0135, .010), (.0122, .006)], "metal", 28)
                m.torno([(.0124, .0065), (.0095, .001), (0, -.001)], "energia", 24)
            # aleta
            F = []
            for i in range(8):
                t = i / 7
                ch = .060 - .030 * t
                F.append([(s * .020 * t + .0036 * (1 - .5 * t) * math.sin(q), -.026 - .028 * t + ch / 2 * math.cos(q), .020 + .066 * t) for q in [2 * math.pi * j / 16 for j in range(16)]])
            m.malha_grade(F, lambda i, j: "drone_branco" if i in (4, 5) else "drone_cor", fecha=True)
            face(m, F[-1][::-1], "drone_cor")
            m.bloco(s * .019, -.070, .066, .004, .005, .024, "led_tras", 4, 10)
        m.tubo((x, y, -.014), (x * 1.04, y * 1.04, -.056), .0045, .0030, "drone_escuro", 10)
        m.bloco(x * 1.04, y * 1.04, -.058, .012, .016, .006, "borracha", 3, 10)
    m.tubo((0, .150, -.014), (0, .156, -.050), .0045, .0030, "drone_escuro", 10)
    m.bloco(0, .156, -.053, .012, .016, .006, "borracha", 3, 10)
    with m.em(0, .176, -.012, rx=-60):
        m.torno([(0, -.004), (.011, -.004), (.012, .004), (.010, .008), (.0088, .006)], "drone_escuro", 24)
        m.torno([(.009, .0055), (.005, .009), (0, .0100)], "lente", 20)
    for i in range(12):  # parafusos do anel
        a = 2 * math.pi * (i + .5) / 12
        m.torno([(0, .0020), (.0028, .0016), (.0034, 0)][::-1], "metal", 8, (R * math.cos(a), R * math.sin(a), .0222 + .004 * math.cos(3 * (a - math.pi / 2))))
    m.pontos.update(motores=[godot((0, 0, .004)), godot((0, 0, -.004))], raio=.124, chao=.060, propulsores=[godot(((R + .0) * math.cos(math.radians(-90 + s * 60)) , R * math.sin(math.radians(-90 + s * 60)) - .080, .008)) for s in (-1, 1)])
    return m


MODELOS = {"cometa": cometa, "vortice": vortice, "raio": raio, "flecha": flecha}
CORES = {"drone_cor": (.85, .20, .03), "drone_branco": (.82, .82, .80), "drone_escuro": (.02, .02, .022), "grafite": (.055, .058, .065), "carbono": (.03, .03, .033), "metal": (.55, .55, .57), "lente": (.004, .004, .010), "cobre": (.75, .30, .12),
         "borracha": (.015, .015, .015), "vidro_nave": (.008, .010, .014), "placa": (.02, .10, .06), "amarelo": (.90, .60, .04), "anodizado": (.85, .20, .03), "tecido_preto": (.03, .03, .03), "vermelho_palco": (.6, .03, .03)}

if __name__ == "__main__":
    pv = sys.argv[sys.argv.index("--previa") + 1] if "--previa" in sys.argv else None
    for n in [a for a in sys.argv[1:] if a in MODELOS] or list(MODELOS):
        limpa()
        m = MODELOS[n]()
        ob = m.objeto(1024)
        if not pv:
            assa(m, ob, 1024, 64, chao=False)
            exporta(m, [ob])
            continue
        for mt in bpy.data.materials:
            b = mt.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = CORES.get(mt.name, (.5, .5, .5)) + (1,)
            b.inputs["Roughness"].default_value = {"metal": .28, "lente": .03, "vidro_nave": .04, "drone_cor": .25, "drone_branco": .28, "cobre": .3, "anodizado": .3}.get(mt.name, .45)
            b.inputs["Metallic"].default_value = 1.0 if mt.name in ("metal", "cobre", "anodizado") else 0
            if mt.name.startswith("led") or mt.name == "energia":
                b.inputs["Emission Color"].default_value = (1, .05, .02, 1) if "tras" in mt.name else (.3, .8, 1, 1)
                b.inputs["Emission Strength"].default_value = 6
        previa(None, f"{pv}/{n}.png", (.42, .60, .34), (0, .0, .0), sol=(40, 0, -160), amostras=20, lente=54, chao=False, res=(960, 640))
