"""Planta do Distrito Neon: ruas, quadras, prédios, monotrilho, trânsito, pedestres, luz do chão e pista.
Precisa dos neon_*.json (gerados por neon.py). Saídas: modelos/neon_chao.glb, neon_horizonte.glb, neon.json e texturas neon_chao_{mapa,luz}.webp.
Coordenadas do Godot; (u, v) são relativas ao centro do distrito. Uso: python neon_mapa.py"""
import glob, sys
from neon_base import *
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

CX, CZ, ML = 290.0, -300.0, 120.0
TEX = os.path.join(AQUI, "..", "jogo", "texturas")
rng = np.random.default_rng(404)
Y1 = .16  # altura da calçada
RUAS_E = [(-113, 4.5), (-62, 4.5), (0, 8), (62, 4.5), (113, 4.5)]    # leste-oeste: v do eixo, meia largura
RUAS_N = [(-113, 4.5), (-62, 4.5), (0, 7), (62, 4.5), (113, 4.5)]    # norte-sul: u do eixo
QU = [(-108.5, -66.5), (-57.5, -7), (7, 57.5), (66.5, 108.5)]
QV = [(-108.5, -66.5), (-57.5, -8), (8, 57.5), (66.5, 108.5)]
S, N, L, O = 0, 180, 90, -90  # para onde a frente olha
PRED = [
    ("neon_estacionamento", -88, -33.5, S), ("neon_galeria", -44, -33.5, S), ("neon_torre_a", -23, -24, S), ("neon_loja_a", -28, -48, N), ("neon_loja_c", -17, -48, N),
    ("neon_atrio", 33, -32, S), ("neon_loja_d", 80, -19.5, S), ("neon_loja_b", 98, -19, S), ("neon_torre_c", 94, -42, N), ("neon_loja_a", 76, -48, N),
    ("neon_mercado", -88, 33.5, S), ("neon_torre_b", -25, 24, N), ("neon_loja_b", -46, 19, N), ("neon_loja_d", -44, 47.5, S), ("neon_loja_a", -28, 48, S), ("neon_loja_c", -17, 48, S),
    ("neon_torre_c", 22.6, 25, N), ("neon_loja_b", 46, 19, N), ("neon_loja_c", 17, 48, S), ("neon_loja_d", 32, 47.5, S), ("neon_loja_a", 48, 48, S),
    ("neon_torre_a", 95, 24, N), ("neon_loja_a", 77, 19, N), ("neon_loja_d", 80, 47.5, S), ("neon_loja_b", 98, 48, S),
    ("neon_torre_b", -93, -81, S), ("neon_loja_c", -75, -76, S), ("neon_loja_b", -98, -100, N), ("neon_loja_a", -83, -100, N),
    ("neon_loja_d", -44, -76.5, S), ("neon_loja_a", -28, -76, S), ("neon_loja_c", -17, -76, S), ("neon_torre_c", -37, -95.5, N),
    ("neon_torre_a", 23, -81, S), ("neon_loja_d", 44, -76.5, S), ("neon_loja_b", 45, -100, N),
    ("neon_loja_b", 78, -76, S), ("neon_loja_d", 96, -76.5, S), ("neon_torre_b", 88, -95, N),
    ("neon_torre_a", -95, 81, N), ("neon_loja_a", -77, 76, N), ("neon_loja_d", -80, 99.5, S),
    ("neon_loja_a", -48, 76, N), ("neon_loja_d", -32, 76.5, N), ("neon_loja_c", -17, 76, N), ("neon_torre_b", -33, 95, S),
    ("neon_torre_c", 24, 82, N), ("neon_loja_b", 45, 76, N), ("neon_loja_a", 46, 100, S),
    ("neon_loja_d", 80, 76.5, N), ("neon_loja_b", 98, 76, N), ("neon_torre_a", 88, 95, S),
]
OBRAS = [("neon_portico", -119, 0, 0, O), ("neon_passarela", 0, 21, 29, S)]
for k, (cu, cv, g) in enumerate(((50, 62, 0), (62, -50, 90), (-50, -62, 180), (-62, 50, -90))):
    OBRAS.append(("neon_trilho_curva", cu, 0, cv, g))
P6 = 100 / 6
for i in range(6):
    t = -50 + P6 * (i + .5)
    OBRAS += [("neon_trilho", t, 0, 62, 0), ("neon_trilho", t, 0, -62, 0), ("neon_trilho", -62, 0, t, 90)]
for t in (-41, -23, 23, 41):
    OBRAS.append(("neon_trilho_b", 62, 0, t, 90))
OBRAS.append(("neon_estacao", 62, 0, 0, 90))
for i in range(-7, 7):  # pilares fora da pista da avenida
    OBRAS.append(("neon_viaduto", i * 24 + 12, 0, -113, 0))
TAM = {"neon_loja_a": (12, 12), "neon_loja_b": (16, 12), "neon_loja_c": (10, 12), "neon_loja_d": (20, 13), "neon_torre_a": (22, 22), "neon_torre_b": (26, 22), "neon_torre_c": (24, 24), "neon_atrio": (40, 36), "neon_galeria": (20, 40), "neon_mercado": (34, 38), "neon_estacionamento": (34, 38)}
for a in range(len(PRED)):  # nada de prédio dentro de prédio
    for b in range(a):
        (n, u, v, g), (n2, u2, v2, g2) = PRED[a], PRED[b]
        assert abs(u - u2) >= (TAM[n][0] + TAM[n2][0]) / 2 - .01 or abs(v - v2) >= (TAM[n][1] + TAM[n2][1]) / 2 - .01, (PRED[a], PRED[b])
pecas = [[n, CX + u, Y1, CZ + v, g] for n, u, v, g in PRED] + [[n, CX + u, y, CZ + v, g] for n, u, y, v, g in OBRAS]

# ---------------------------------------------------------------- mobiliário
postes, maq, tendas, cac, vapor, muretas = [], [], [], [], [], []
for u in np.arange(-99, 105, 18.0):
    if abs(u) > 14 and abs(abs(u) - 62) > 9:
        postes += [[-52.0 if abs(u + 45) < 1 else u, -9.0, S], [u + 6, 9.0, N]]  # nada de poste na boca da galeria
for v in np.arange(-99, 105, 18.0):
    if abs(v) > 14 and abs(abs(v) - 62) > 9:
        postes += [[-8.0, v, L], [8.0, v + 5, O]]
for s in (-1, 1):  # travessas: postes na calçada de fora
    for t in np.arange(-100, 101, 25.0):
        if min(abs(abs(t) - 62), abs(t)) > 9:
            postes += [[t, s * 67.6, N if s > 0 else S], [s * 67.6, t, O if s > 0 else L]]
for u, v, g in ((-55.3, -12.2, S), (12.9, 12.4, N), (69.4, -12.4, S), (69.6, 12.4, N), (-11.6, 41.5, L), (-11.6, 42.7, L), (57.2, 40, L), (11.6, -57, O), (-69.4, 60, N)):
    maq.append([u, v, g])
for u, v, g in ((-52, -10.6, S), (-34, 10.4, N), (40, 10.6, N), (75, -10.6, S), (-40, 65.0, S), (14, -64.6, S), (-10.2, 36, L), (10.4, -11, O), (-72, 57.0, S)):
    tendas.append([u, v, g])
for u, v, g in ((-10.6, -38.4, 90), (-54.5, 30, 0), (52, 37, 90), (72, -36, 0), (70.5, 36.5, 90), (-68, -88, 90), (56, -86, 0), (-13.5, 84, 90), (9.5, -96, 90)):
    cac.append([u, v, g])
for u, v in ((-31, 1.4), (24, -2.2), (0.8, 40), (-1.6, -46), (-62, 24), (45, 62.5), (-40, -61), (86, 2.6), (62, 44), (-88, -1.5), (3, 96), (2, -92)):
    vapor.append([CX + u, 0, CZ + v])
vagas = json.load(open(f"{SAIDA}/neon_estacionamento.json"))["pontos"]["vagas"]
parados = []
for x, y, z, g in vagas:
    parados.append([CX - 88 + x, Y1 + y, CZ - 33.5 + z, g + 180 * int(rng.random() < .35)])
for s in (1, -1):  # junto ao meio-fio
    for t in np.arange(-103, 104, 6.2):
        if min(abs(abs(t) - 62), abs(t), abs(abs(t) - 113)) < 12 or rng.random() < .38:
            continue
        parados.append([CX + t, 0, CZ + s * (62 + 3.45), 90 if s > 0 else -90])
        if rng.random() < .5:
            parados.append([CX - s * (62 + 3.45), 0, CZ + t, 0 if s > 0 else 180])
ESTILO = [(.62, .63, .66), (.05, .05, .06), (.75, .75, .74), (.45, .03, .03), (.04, .12, .32), (.20, .21, .23), (.03, .18, .14), (.55, .30, .03)]
parados = [[["neon_carro", "neon_taxi", "neon_furgao"][int(rng.choice(3, p=[.62, .22, .16]))] if y < 1 else "neon_carro", round(x, 2), round(y, 2), round(z, 2), g, int(rng.integers(0, 8))] for x, y, z, g in parados]
# trânsito: voltas fechadas pela mão direita (u, v)
W = lambda pts: [[round(CX + a, 2), round(CZ + b, 2)] for a, b in pts]
trafego = [W([(-111, 4.2), (110.6, 4.2), (110.6, -4.2), (-111, -4.2)]),
           W([(3.6, 110.6), (3.6, -110.6), (-3.6, -110.6), (-3.6, 110.6)]),
           W([(-114.7, 114.7), (114.7, 114.7), (114.7, -114.7), (-114.7, -114.7)]), W([(111.3, 111.3), (-111.3, 111.3), (-111.3, -111.3), (111.3, -111.3)])]
via_elevada = W([(-156, -110.2), (156, -110.2), (156, -115.8), (-156, -115.8)])
trem = []
for (a, b), (c, d), g0 in (((-50, 62), (50, 62), 0), ((62, 50), (62, -50), 90), ((50, -62), (-50, -62), 180), ((-62, -50), (-62, 50), 270)):
    trem.append([CX + a, CZ + b])
    trem.append([CX + c, CZ + d])
    r = math.radians(g0)
    dx, dz = math.cos(r), -math.sin(r)
    ex, ez = math.cos(r + math.pi / 2), -math.sin(r + math.pi / 2)
    for k in range(1, 10):
        t = math.pi / 2 * k / 10
        trem.append([CX + c + 12 * (math.sin(t) * dx + (1 - math.cos(t)) * ex), CZ + d + 12 * (math.sin(t) * dz + (1 - math.cos(t)) * ez)])
trem = [[round(a, 3), round(b, 3)] for a, b in trem]
# pedestres
cam = []
for (a0, a1) in QU:
    for (b0, b1) in QV:
        r = 1.5
        cam.append([[round(CX + x, 2), round(CZ + z, 2), Y1] for x, z in ((a0 + r, b0 + r), (a1 - r, b0 + r), (a1 - r, b1 - r), (a0 + r, b1 - r))])
caminhos = [cam[i] for i in (1, 2, 5, 6, 9, 10, 13, 14, 4, 8)]
caminhos += [W([(-46, -52), (-42, -52), (-42, -15), (-46, -15)]), W([(-93, 50), (-83, 50), (-83, 17), (-93, 17)]), W([(29, -48), (37, -48), (37, -16), (29, -16)])]
caminhos = [[[*q[:2], Y1 + (.03 if k >= 10 else 0)] for q in c] for k, c in enumerate(caminhos)]
gente = []


def roda(u, v, n, raio=.62, pose=(7, 7, 6)):
    a0 = rng.uniform(0, 6.28)
    for i in range(n):
        a = a0 + 2 * math.pi * i / n + rng.uniform(-.2, .2)
        x, z = CX + u + raio * math.sin(a), CZ + v + raio * math.cos(a)
        gente.append([int(rng.choice(pose)), round(x, 2), round(z, 2), round(math.atan2(CX + u - x, CZ + v - z), 2), round(rng.uniform(.94, 1.06), 3), Y1])


def olha(u, v, para, pose=6):
    gente.append([pose, round(CX + u, 2), round(CZ + v, 2), round(math.atan2(para[0] - u, para[1] - v) + rng.uniform(-.25, .25), 2), round(rng.uniform(.94, 1.06), 3), Y1])


for u, v, g in tendas:
    r = math.radians(g)
    fx, fz = math.sin(r), math.cos(r)
    for k in range(int(rng.integers(2, 4))):
        olha(u + fx * (1.4 + .25 * k) + fz * (k - 1) * .8, v + fz * (1.4 + .25 * k) - fx * (k - 1) * .8, (u, v))
    olha(u - fx * .95, v - fz * .95, (u + fx, v + fz), 7)
for _ in range(400):
    if len(gente) > 128:
        break
    ln = rng.integers(0, 4)
    t = rng.uniform(-104, 104)
    u, v = [(t, -rng.uniform(9.2, 11.6)), (t, rng.uniform(9.2, 11.6)), (-rng.uniform(8.4, 10.8), t), (rng.uniform(8.4, 10.8), t)][ln]
    if min(abs(abs(t) - 62), abs(t)) < 9 or any((CX + u - q[1]) ** 2 + (CZ + v - q[2]) ** 2 < 7 for q in gente) or any((u - q[0]) ** 2 + (v - q[1]) ** 2 < 3 for q in postes + maq + cac) or any((u - q[0]) ** 2 + (v - q[1]) ** 2 < 6 for q in tendas):
        continue
    roda(u, v, int(rng.choice([1, 2, 2, 3])))
for k in range(16):  # mercado: fregueses diante das bancas
    s = (-1) ** k
    u, v = -88 + s * rng.choice([3.4, 14.6 - 4.2]), 33.5 + rng.uniform(-16, 16)
    olha(u, v, (-88 + s * (5.2 if abs(u + 88) < 5 else 12.6), v))

# ---------------------------------------------------------------- pista: 14 arcos pelo distrito
ARCOS = [[-100, 6.5, 0], [-47, 4.2, -6, .5, -.85], [-44, 3.2, -33.5, 0, -1], [-36.5, 4.2, -57.8, 1, 0], [-4, 12, -57], [3, 13, -20], [24, 9, -3.5], [33, 8.5, -40, 0, -1], [43.5, 12.5, -57.5, 1, .08], [55.2, 13, -54.6, .7, .7],
         [58.9, 12.9, 11.5, 0, 1], [42, 24, 39], [3, 21.5, 39], [0, 15.5, 12, 0, -1]]  # u, altura, v e, nas passagens estreitas, para onde o arco olha
arcos = [[round(CX + a[0], 2), a[1], round(CZ + a[2], 2), 1.6 if k == 10 else 1.9, *a[3:]] for k, a in enumerate(ARCOS)]

# ---------------------------------------------------------------- mapa pintado do asfalto: R faixa, G amarelo, B poça, A desgaste
M, SS = 2048, 2
E = M * SS / (2 * ML)
fx, am = Image.new("L", (M * SS, M * SS), 0), Image.new("L", (M * SS, M * SS), 0)
d, da = ImageDraw.Draw(fx), ImageDraw.Draw(am)
q = lambda u0, v0, u1, v1: ((min(u0, u1) + ML) * E, (min(v0, v1) + ML) * E, (max(u0, u1) + ML) * E, (max(v0, v1) + ML) * E)


def risca(u0, v0, u1, v1, cor=False):
    d.rectangle(q(u0, v0, u1, v1), fill=255)
    if cor:
        a, b, c, e = q(u0, v0, u1, v1)
        da.rectangle((a - 6, b - 6, c + 6, e + 6), fill=255)


for ew, ruas, trans in ((True, RUAS_E, RUAS_N), (False, RUAS_N, RUAS_E)):
    for c, h in ruas:
        def r(t0, w0, t1, w1, cor=False):
            risca(t0, c + w0, t1, c + w1, cor) if ew else risca(c + w0, t0, c + w1, t1, cor)
        cortes = sorted(trans)
        for (t0, h0), (t1, h1) in zip(cortes, cortes[1:]):
            a, b = t0 + h0 + 5.4, t1 - h1 - 5.4
            for o in ((-.22, -.08), (.08, .22)):  # eixo duplo amarelo
                r(a, o[0], b, o[1], True)
            for s in (-1, 1):
                r(a, s * (h - .35), b, s * (h - .22))
                if h > 6:
                    for t in np.arange(a + 1, b - 2, 5.0):
                        r(t, s * h / 2 - .06, t + 2.4, s * h / 2 + .06)
            for t, sg in ((t0 + h0, 1), (t1 - h1, -1)):  # travessias e linhas de parada
                n = int(2 * h / 1.0)
                for k in range(n):
                    w = -h + .25 + k * (2 * h - .2) / n
                    r(t + sg * 1.0, w, t + sg * 4.2, w + .52)
                s = -sg * (1 if ew else -1)
                r(t + sg * 5.0, 0 if s > 0 else -h + .3, t + sg * 5.35, h - .3 if s > 0 else 0)
if "--sem-mapa" not in sys.argv:
    faixa = np.asarray(fx.filter(ImageFilter.GaussianBlur(1.6)).resize((M, M), Image.BOX), float) / 255
    amar = np.asarray(am.filter(ImageFilter.GaussianBlur(3)).resize((M, M), Image.BOX), float) / 255
    gu, gv = np.meshgrid(-ML + (np.arange(M) + .5) / M * 2 * ML, -ML + (np.arange(M) + .5) / M * 2 * ML)


    def ruido(esc, s, o=3):
        v = 0
        for k in range(o):
            n = int(2 * ML / esc * 2 ** k) + 3
            g = np.random.default_rng(s + k).random((n, n))
            v = v + ndi.zoom(g, M / (n - 2), order=1)[:M, :M] * .5 ** k
        return (v - v.min()) / (v.max() - v.min())


    sarjeta = np.zeros((M, M))
    rua = np.zeros((M, M), bool)
    for c, h in RUAS_E:
        t = np.abs(gv - c)
        rua |= t < h
        sarjeta = np.maximum(sarjeta, np.exp(-((t - h + .35) / .5) ** 2))
    for c, h in RUAS_N:
        t = np.abs(gu - c)
        rua |= t < h
        sarjeta = np.maximum(sarjeta, np.exp(-((t - h + .35) / .5) ** 2))
    pn = ruido(4.2, 1, 4) * .62 + ruido(13, 60) * .38
    corte = np.percentile(pn[rua], 62)  # pouco mais de um terço das ruas com água parada
    poca = np.clip((pn - corte) * 11 + .45, 0, 1) * .9 + sarjeta * rua * np.clip((ruido(14, 9) - .35) * 4, 0, 1)
    poca = np.clip(ndi.gaussian_filter(np.clip(poca, 0, 1), 1.2), 0, 1)
    gasto = ruido(22, 30) * .7 + ruido(3, 40) * .3
    Image.fromarray((np.dstack([faixa, amar, poca, gasto]) * 255).astype("uint8"), "RGBA").save(f"{TEX}/neon_chao_mapa.webp", quality=94, method=6, exact=True)

# ---------------------------------------------------------------- luz do chão: soma de todos os letreiros, vitrines e lâmpadas
ML2 = 1024
gu2, gv2 = np.meshgrid(-ML + (np.arange(ML2) + .5) / ML2 * 2 * ML, -ML + (np.arange(ML2) + .5) / ML2 * 2 * ML)
luz = np.zeros((ML2, ML2, 3))
occ = np.zeros((ML2, ML2), bool)
plantas = []
CORM = {"neon_mercado": (.95, .55, .15), "neon_galeria": (.95, .20, .50), "neon_atrio": (.15, .70, .95), "neon_estacionamento": (.25, .40, .95)}
for n, u, v, g in PRED:
    a, b = TAM[n]
    if g in (90, -90):
        a, b = b, a
    p = CORM.get(n, (.52, .50, .64) if "torre" in n else (.42, .39, .50))
    plantas.append([CX + u - a / 2, CZ + v - b / 2, CX + u + a / 2, CZ + v + b / 2, *p])
    m = (np.abs(gu2 - u) < a / 2) & (np.abs(gv2 - v) < b / 2)
    if n not in ("neon_mercado", "neon_estacionamento"):
        if n == "neon_atrio":
            m &= np.abs(gu2 - u) > 7
        if n == "neon_galeria":
            m &= np.abs(gu2 - u) > 3.5
        occ |= m
fontes = []
cache = {}
for n, x, y, z, g in pecas:
    if n not in cache:
        cache[n] = json.load(open(f"{SAIDA}/{n}.json"))["pontos"].get("fontes", []) if os.path.exists(f"{SAIDA}/{n}.json") else []
    r = math.radians(g)
    co, se = math.cos(r), math.sin(r)
    for f in cache[n]:
        px, py, pz, nx, ny, nz, ar_, cr, cg, cb = f
        fontes.append([x + px * co + pz * se, y + py, z - px * se + pz * co, nx * co + nz * se, ny, -nx * se + nz * co, ar_, cr, cg, cb])
for u, v, g in postes:
    r = math.radians(g)
    fontes.append([CX + u + 1.9 * math.sin(r), 7.4, CZ + v + 1.9 * math.cos(r), 0, 0, 0, 2.6, 2.4, 1.5, .8])
for lista, nm in ((maq, "neon_maquina"), (tendas, "neon_tenda")):
    for u, v, g in lista:
        r = math.radians(g)
        fontes.append([CX + u + .5 * math.sin(r), 1.3, CZ + v + .5 * math.cos(r), math.sin(r), 0, math.cos(r), 1.0, *((1.4, 1.6, 1.9) if nm == "neon_maquina" else (2.6, 1.0, .35))])
for x, y, z, nx, ny, nz, a, cr, cg, cb in fontes:
    if y > 46 or a <= 0:
        continue
    u, v = x - CX, z - CZ
    alc = min(46, 7 + 2.4 * y + 3 * math.sqrt(a))
    i0, i1 = [int(np.clip((t + ML) / (2 * ML) * ML2, 0, ML2)) for t in (v - alc, v + alc)]
    j0, j1 = [int(np.clip((t + ML) / (2 * ML) * ML2, 0, ML2)) for t in (u - alc, u + alc)]
    if i1 <= i0 or j1 <= j0:
        continue
    du, dv = gu2[i0:i1, j0:j1] - u, gv2[i0:i1, j0:j1] - v
    h = max(y - .1, .25)
    r2 = du ** 2 + dv ** 2 + h * h
    rr = np.sqrt(r2)
    cs = np.clip((du * nx + dv * nz - h * ny) / rr, 0, 1) if nx or ny or nz else .5
    e = a * cs * (h / rr) / (math.pi * (r2 + a * .3)) * np.clip(1 - rr / (alc * 1.05), 0, 1)
    luz[i0:i1, j0:j1] += e[..., None] * np.array([cr, cg, cb])
luz = ndi.gaussian_filter(luz, (.8, .8, 0))
g = luz.mean(2, keepdims=True)
luz = np.clip(g + (luz - g) * 2.1, 0, None) * 2.6  # a mistura de muitos letreiros tende ao cinza: devolve a cor
dist = ndi.distance_transform_edt(~occ) / ML2 * 2 * ML
ao = 1 - .55 * np.exp(-dist / 1.6) - .25 * np.exp(-dist / 7)
# sob o viaduto e a estação o céu quase não entra
ao *= 1 - .6 * np.clip((6.5 - np.abs(gv2 + 113)) / 2, 0, 1)
ao *= 1 - .5 * np.clip((6 - np.abs(gu2 - 62)) / 2, 0, 1) * np.clip((14 - np.abs(gv2)) / 2, 0, 1)
for n, u, v, g in PRED:
    if n in ("neon_mercado", "neon_estacionamento"):
        a, b = TAM[n]
        ao *= 1 - .7 * np.clip((a / 2 - np.abs(gu2 - u)) / 2, 0, 1) * np.clip((b / 2 - np.abs(gv2 - v)) / 2, 0, 1)
for g_ in gente:
    j, i = int((g_[1] - CX + ML) / (2 * ML) * ML2), int((g_[2] - CZ + ML) / (2 * ML) * ML2)
    ao[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2] *= .72
for c in parados:
    if c[2] < 1:
        a, b = (2.2, 1.0) if c[4] % 180 == 90 else (1.0, 2.2)
        ao *= 1 - .75 * np.clip((a - np.abs(gu2 + CX - c[1])) / .5, 0, 1) * np.clip((b - np.abs(gv2 + CZ - c[3])) / .5, 0, 1) if abs(c[1] - CX) < ML else 1
print("  luz do chão: média %.3f, máx %.2f, %d fontes" % (luz.mean(), np.percentile(luz, 99.5), len(fontes)))
Image.fromarray((np.dstack([np.sqrt(np.clip(luz / 2.0, 0, 1)), np.sqrt(np.clip(ao, 0, 1))]) * 255 + .5).astype("uint8"), "RGBA").save(f"{TEX}/neon_chao_luz.webp", quality=92, method=6, exact=True)

# lâmpadas reais: grade de 7 m com a cor dominante de cada ponto
cel = {}
for x, y, z, nx, ny, nz, a, cr, cg, cb in fontes:
    if y > 40 or a <= 0:
        continue
    p = a * (cr + cg + cb)
    k = (round(x / 7), round(y / 6), round(z / 7))
    c = cel.setdefault(k, np.zeros(7))
    c += np.array([p * (x + nx * 1.0), p * (y + ny), p * (z + nz * 1.0), p * cr, p * cg, p * cb, p])
lamp = []
for c in cel.values():
    if c[6] > 2.0:
        cor = c[3:6] / max(c[3:6].max(), 1e-6)
        lamp.append([*[round(float(v), 2) for v in c[:3] / c[6]], *[round(float(v), 3) for v in cor], round(float(min(math.sqrt(c[6]) * .42, 3.2)), 2)])

# ---------------------------------------------------------------- piso
limpa()
m = Peca("neon_chao")
m._cm = m.carta(.1, .1)
G = lambda u, v, y=0.0: (u, -v, y)  # Blender: y = -z do Godot; a peça é posta no centro do distrito


def placa(u0, v0, u1, v1, y, mat, passo=12.0):
    nu, nv = max(1, round((u1 - u0) / passo)), max(1, round((v1 - v0) / passo))
    for i in range(nu):
        for j in range(nv):
            a, b = u0 + (u1 - u0) * i / nu, u0 + (u1 - u0) * (i + 1) / nu
            c, e = v0 + (v1 - v0) * j / nv, v0 + (v1 - v0) * (j + 1) / nv
            m.plano(G(a, e, y), G(b, e, y), G(b, c, y), G(a, c, y), mat, a, e, b, c)


def salva(nome):
    global m
    m.nome = nome
    ob = m.objeto(0)
    obs = [ob]
    exporta(m, obs, dados=False)
    bpy.data.objects.remove(ob, do_unlink=True)
    m = Peca("x")
    m._cm = m.carta(.1, .1)


for a in range(3):  # nove pedaços: cada um recebe só as lâmpadas próximas
    for b in range(3):
        t = 2 * ML / 3
        placa(-ML + a * t, -ML + b * t, -ML + (a + 1) * t, -ML + (b + 1) * t, 0, "neon_asfalto")
        salva(f"neon_chao_{a}{b}")
quadras = []
for a, (a0, a1) in enumerate(QU):
    for b, (b0, b1) in enumerate(QV):
        quadras.append([CX + a0, CZ + b0, CX + a1, CZ + b1])
        g = .16
        placa(a0 + g, b0 + g, a1 - g, b1 - g, Y1, "neon_calcada")
        for (u0, v0, u1, v1) in ((a0, b0, a1, b0 + g), (a0, b1 - g, a1, b1), (a0, b0 + g, a0 + g, b1 - g), (a1 - g, b0 + g, a1, b1 - g)):
            m.plano(G(u0, v1, Y1 + .005), G(u1, v1, Y1 + .005), G(u1, v0, Y1 + .005), G(u0, v0, Y1 + .005), "granito", u0, v1, u1, v0)
        for p0, p1 in (((a0, b1), (a1, b1)), ((a1, b1), (a1, b0)), ((a1, b0), (a0, b0)), ((a0, b0), (a0, b1))):
            m.plano(G(*p0, 0), G(*p1, 0), G(*p1, Y1 + .005), G(*p0, Y1 + .005), "granito", 0, 0, abs(p1[0] - p0[0]) + abs(p1[1] - p0[1]), Y1)
        salva(f"neon_quadra_{a}{b}")
# mureta em volta, aberta na entrada
for (u0, v0, u1, v1) in ((-ML, -ML, ML, -ML + .3), (-ML, ML - .3, ML, ML), (ML - .3, -ML, ML, ML), (-ML, -ML, -ML + .3, -13), (-ML, 13, -ML + .3, ML)):
    x0, x1, y0, y1 = u0, u1, -v1, -v0
    m.caixa(x0, y0, -.4, x1, y1, .85, "concreto_forma", mini=True)
    m.caixa(x0 - .04, y0 - .04, .85, x1 + .04, y1 + .04, .93, "granito", mini=True)
    c = CIANO if abs(v0 - v1) > 1 else ROSA
    m.barra_led(x0 - .02, y0 - .02, .62, x1 + .02, y1 + .02, .67, c)
    muretas.append([round(CX + (u0 + u1) / 2, 2), .3, round(CZ + (v0 + v1) / 2, 2), round(u1 - u0, 2), 1.3, round(v1 - v0, 2)])
salva("neon_mureta")

# cidade ao fundo: só volumes com janelas acesas, telões e luzes de topo
r2 = np.random.default_rng(12)
ocup = []
for _ in range(900):
    u, v = r2.uniform(-90, 330), r2.uniform(-265, 120)
    if (-150 < u < 150 and v > -150) or u < -20 and v > -170 or u > 150 and v > 95 or any(abs(u - a) < 24 and abs(v - b) < 24 for a, b in ocup) or (abs(u - 172) < 34 and abs(v + 124) < 34):
        continue
    ocup.append((u, v))
    w, p = r2.uniform(15, 24), r2.uniform(15, 24)
    dd = max(abs(u), abs(v)) - 120
    h = r2.uniform(26, 60) + min(dd, 160) * r2.uniform(.12, .42)
    tipo = ["escritorio", "residencial", "vidro", "hotel"][int(r2.integers(0, 4))]
    with m.em(u, -v, -1.5, 0):
        for lado, a, b, q_ in (("y", -w / 2, w / 2, -p / 2), ("Y", -w / 2, w / 2, p / 2), ("x", -p / 2, p / 2, -w / 2), ("X", -p / 2, p / 2, w / 2)):
            m.fachada(a, b, q_, 0, h, tipo, du=float(int(r2.integers(0, 60)) * 7), lado=lado, col=False)
        m.quad((-w / 2, -p / 2, h), (w / 2, -p / 2, h), (w / 2, p / 2, h), (-w / 2, p / 2, h), "concreto", carta=m._cm, st=MIN)
        if r2.random() < .42:
            cc = [ROSA, CIANO, ROXO, AMBAR, VERDE][int(r2.integers(0, 5))]
            m.barra_led(-w / 2 - .1, -p / 2 - .1, h - .5, w / 2 + .1, p / 2 + .1, h - .1, cc)
        if r2.random() < .30:
            m.anuncio(int(r2.integers(0, 6)), 0, -p / 2 - .1, h * .72, w * .8, w * .4)
        if r2.random() < .30:
            with m.em(0, 0, 0, -90):
                m.anuncio(int(r2.integers(0, 6)), 0, -w / 2 - .1, h * .66, p * .8, p * .4)
        m.caixa(-.2, -.2, h + 3.0, .2, .2, h + 3.4, "luz_vermelha", mini=True)
        m.caixa(-.08, -.08, h, .08, .08, h + 3.0, "ferro", mini=True)
    if len(ocup) >= 64:
        break
salva("neon_horizonte")

Gw = lambda lst: [[round(CX + a, 2), round(CZ + b, 2), c] for a, b, c in lst]
neon = {"centro": [CX, CZ], "meia": ML, "pecas": [[n, round(x, 3), y, round(z, 3), g] for n, x, y, z, g in pecas], "postes": Gw(postes), "maquinas": Gw(maq), "tendas": Gw(tendas), "cacambas": Gw(cac), "vapor": vapor,
        "parados": parados, "cores": ESTILO, "trafego": trafego, "via_elevada": via_elevada, "trem": trem, "caminhos": caminhos, "gente": gente, "arcos": arcos, "lampadas": lamp, "quadras": quadras, "calcada": Y1, "plantas": plantas, "muretas": muretas}
json.dump(neon, open(f"{SAIDA}/neon.json", "w"), separators=(",", ":"), default=float)
print(f"  {len(PRED)} prédios, {len(OBRAS)} obras, {len(postes)} postes, {len(parados)} carros parados, {len(gente)} pessoas, {len(lamp)} lâmpadas, {len(ocup)} torres ao fundo")
