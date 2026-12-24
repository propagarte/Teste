"""Planta do Porto Azul: chão, cais, pátio de contêineres, carga do navio, molhe, praia, árvores, gente, luz do chão, capim e percurso.
Saídas: modelos/porto_chao.glb, porto_faixas.glb, porto.json, porto_capim.bin e texturas porto_{mapa,luz}.webp. Coordenadas do Godot.
Uso: python porto_mapa.py [--so-mapa] [--mapa arquivo.png]"""
import sys
from relevo import *
from PIL import Image
from scipy import ndimage as ndi

X0, Z0, LX, LZ = PORTO
PX = 4
W, H = int(LX * PX), int(LZ * PX)
TEX = os.path.join(AQUI, "..", "jogo", "texturas")
rng = np.random.default_rng(1908)
MAR = AGUA_Y
DECK = 2.3          # piso do píer
XP = 84.0           # eixo do píer
NAVIO = (312.0, 313.4)  # centro do navio; proa para oeste
GUINDASTES = [[282.4, 1], [322.6, 1], [394.0, 0]]  # x e se a lança está baixada
ZG = 289.0          # meio dos trilhos dos guindastes
FAROL = (264.0, 404.0)

# ---------------------------------------------------------------- contêineres: [x, y, z, giro, cor, marca]
CORES = [(.045, .16, .42), (.52, .055, .035), (.62, .22, .025), (.05, .27, .15), (.60, .60, .58), (.10, .33, .42), (.30, .06, .08), (.66, .46, .05), (.16, .18, .20), (.24, .11, .05)]
CL, CW, CH = 12.19, 2.44, 2.59
conts, blocos = [], []


def carga(x, y, z, giro=0):
    conts.append([round(x, 2), round(y, 3), round(z, 2), giro + (180 if rng.random() < .5 else 0), int(rng.choice(len(CORES), p=[.19, .17, .12, .10, .13, .08, .07, .06, .05, .03])), int(rng.integers(0, 8)) if rng.random() < .8 else -1])


def pilhas(xs, zs, alt, y0):
    """alt[bay][fila] = quantos; guarda só os que aparecem e uma caixa de colisão por grupo da mesma altura."""
    nb, nf = len(xs), len(zs)
    h = lambda i, j: alt[i][j] if 0 <= i < nb and 0 <= j < nf else 0
    perto = lambda i, k: 0 <= k < nb and abs(xs[k] - xs[i]) < 14
    for i in range(nb):
        j = 0
        while j < nf:
            n = alt[i][j]
            k = j
            while k + 1 < nf and alt[i][k + 1] == n:
                k += 1
            if n:
                blocos.append([round(xs[i], 2), round(y0 + n * CH / 2, 2), round((zs[j] + zs[k]) / 2, 2), CL, round(n * CH, 2), round(abs(zs[k] - zs[j]) + CW, 2)])
            j = k + 1
        for j in range(nf):
            for t in range(alt[i][j]):
                topo = t == alt[i][j] - 1
                lados = h(i, j - 1) > t and h(i, j + 1) > t
                pontas = all(perto(i, k) and h(k, j) > t for k in (i - 1, i + 1))
                if topo or not lados or not pontas:
                    carga(xs[i] + rng.uniform(-.05, .05), y0 + t * CH, zs[j])


BX = [243 + 12.9 * i for i in range(13)]
ZA = [213.9 + 2.9 * i for i in range(6)]
ZB = [245.9 + 2.9 * i for i in range(6)]
TUNEL = (5, 6)
altA, altB = [], []
for i, x in enumerate(BX):
    livre_ = i in (3, 9)
    altA.append([0 if livre_ else int(np.clip(round(.4 + 5.6 * float(ruido(x, z, 26, 11)) + rng.uniform(-.6, .6)), 0, 5)) for z in ZA])
    altB.append([0 if livre_ else int(np.clip(round(.2 + 5.4 * float(ruido(x, z, 24, 47)) + rng.uniform(-.6, .6)), 0, 4)) for z in ZB])
for i in TUNEL:
    altB[i][5] = 0
for i in (4, 7):  # aproximação livre dos dois lados do túnel
    altB[i][4] = altB[i][5] = 0
altB[8] = [min(a, 3) for a in altB[8]]
pilhas(BX, ZA, altA, CAIS + .02)
pilhas(BX, ZB, altB, CAIS + .02)
xt = (BX[TUNEL[0]] + BX[TUNEL[1]]) / 2
for i in TUNEL:  # dois andares por cima do túnel
    for t in (1, 2)[:2 if i == TUNEL[0] else 1]:
        carga(BX[i] - .0, CAIS + .02 + t * CH, ZB[5])
    n = 2 if i == TUNEL[0] else 1
    blocos.append([BX[i], round(CAIS + .02 + CH + n * CH / 2, 2), ZB[5], CL, n * CH, CW])
# carga do navio: sete baias, nove filas
nx = [NAVIO[0] - (43 - 13.4 * i) for i in range(7)]
nz = [NAVIO[1] + 2.52 * (j - 4) for j in range(9)]
ALT = [[2, 3, 3, 3, 3, 3, 3, 3, 2], [0, 0, 2, 4, 4, 4, 4, 4, 4], [5, 5, 5, 5, 5, 5, 5, 5, 5], [4, 5, 5, 5, 5, 5, 5, 5, 4], [1, 1, 1, 3, 3, 4, 4, 4, 4], [5, 5, 5, 5, 5, 5, 5, 5, 5], [4, 4, 5, 5, 5, 5, 5, 4, 4]]
ALT[0][0] = ALT[0][8] = 0
pilhas(nx, nz, ALT, MAR + 8.6 + 1.46)
n_carga = len(conts)
# avulsos: carretas paradas sob os guindastes e contêineres no chão
# as duas primeiras recebem o contêiner que o guindaste leva e traz
carretas = [[GUINDASTES[0][0] - .85, 285.6, 90, 0], [GUINDASTES[1][0] + .85, 291.8, -90, 0], [352.0, 285.6, 90, 0], [252.0, 291.8, -90, 1]]
carga_terra = [[285.6, CAIS + 1.44], [291.8, CAIS + 1.44]]
carga_mar = [[round(nz[1], 2), round(MAR + 8.6 + 1.46 + ALT[b][1] * CH + .02, 2)] for b in (1, 4)]
for x, z, g, cheia in carretas:
    if cheia:
        carga(x + (.85 if g > 0 else -.85), CAIS + 1.44, z)
for x, z in ((372.0, 276.4), (385.0, 276.4), (246.0, 276.0)):
    carga(x, CAIS + .02, z)
    blocos.append([x, round(CAIS + CH / 2, 2), z, CL, CH, CW])

# ---------------------------------------------------------------- peças
rumo = math.degrees(math.atan2(4, 28))
pecas = [["porto_portico", 144.4, float(altura(144.4, 200)), 200, rumo], ["porto_mercado", 186, CAIS, 248.6, 0], ["porto_armazem", 167.5, CAIS, 217.4, 0], ["porto_armazem", 187, CAIS, 217.4, 180], ["porto_armazem", 206.5, CAIS, 217.4, 0],
         ["porto_farol", FAROL[0], 1.57, FAROL[1], 0], ["porto_rtg", 294.6, CAIS, 220.2, 0], ["porto_rtg", 346.2, CAIS, 252.2, 180], ["porto_tunel", round(xt, 2), CAIS + .02, ZB[5], 0],
         ["porto_quiosque", 112.0, round(float(altura(112, 262)), 2), 262, 20], ["porto_pier_ponta", XP, DECK, 374.0, 0]]
for i in range(9):
    pecas.append(["porto_pier", XP, DECK, 300.0 + 8 * i, 0])
for x in (166, 186, 206):
    pecas.append(["porto_trapiche", x, .55, 262, 0])
torres = [[281.7, 209.4], [359.1, 209.4], [230.5, 274.5], [340.0, 275.6], [412.5, 275.6], [226.5, 208.5]]
# muro do cais: [x, z, giro, esticado]
muros = []
for x0, x1, z in ((150, 222, 262), (222, 424, 300)):
    n = round((x1 - x0) / 12)
    p = (x1 - x0) / n
    muros += [[x0 + p * (i + .5), z, 0, p / 12] for i in range(n)]
muros += [[222, 262 + 38 / 3 * (i + .5), -90, 38 / 36] for i in range(3)]
muros += [[424, 300 - 12 * (i + .5), 90, 1] for i in range(1)] + [[150, 262 - 5, -90, 10 / 12]]
muros = [[round(a, 2), round(b, 2), g, round(e, 4)] for a, b, g, e in muros]

# barcos: [peça, x, z, giro, cor, faixa]
AZUL, VERM, VERDE, OCRE, TURQ = (.03, .20, .48), (.55, .05, .035), (.04, .28, .17), (.72, .38, .05), (.05, .40, .45)
barcos = [["porto_pesqueiro", 169.9, 271.5, 0, AZUL], ["porto_pesqueiro", 182.1, 274.5, 180, VERM], ["porto_pesqueiro", 189.9, 270.5, 0, VERDE], ["porto_pesqueiro", 202.1, 278.0, 180, OCRE], ["porto_pesqueiro", 162.2, 276, 180, TURQ],
          ["porto_veleiro", 209.9, 270, 0, AZUL], ["porto_veleiro", 214.5, 279.5, 12, VERM], ["porto_veleiro", 160.8, 295, 60, VERDE], ["porto_veleiro", 186.4, 309, 105, AZUL], ["porto_veleiro", 150.4, 318, 40, OCRE],
          ["barco", 192.6, 283.5, 20, VERM], ["barco_cabine", 173.3, 284.4, 160, AZUL], ["barco", 207.0, 303, 70, VERDE], ["barco", 100.5, 338, 100, OCRE], ["barco_cabine", 66, 352, 200, TURQ]]
boias = [[300, 410, VERM], [368, 392, VERDE], [368, 437, VERM], [232, 352, VERDE]]

# ---------------------------------------------------------------- mapa de materiais: R concreto, G asfalto, B terra, A areia
gx, gz = np.meshgrid(X0 + (np.arange(W) + .5) / PX, Z0 + (np.arange(H) + .5) / PX)
borda = fbm(gx, gz, 3.0, 3, 60) - .5
alt = altura(gx, gz)
seg = lambda a, b: trecho(gx, gz, a, b)[0]
occ = np.zeros((H, W), bool)
DIM = {"porto_mercado": (32, 14), "porto_armazem": (16, 22), "porto_farol": (9, 6.4), "porto_tunel": (24.4, 2.44), "porto_quiosque": (6, 6)}
for p in pecas:
    if p[0] in DIM:
        l, q = DIM[p[0]]
        occ |= (np.abs(gx - p[1]) < l / 2) & (np.abs(gz - p[3]) < q / 2)
for x, y, z, l, h_, p in blocos:
    if y - h_ / 2 < 2:
        occ |= (np.abs(gx - x) < l / 2) & (np.abs(gz - z) < p / 2)
dist_casa = ndi.distance_transform_edt(~occ) / PX
estrada = np.minimum.reduce([seg(a, b) for (a, _), (b, _) in zip(ESTRADA_P, ESTRADA_P[1:])])
LANES = [((226, 236), (420, 236)), ((416, 236), (416, 268.5)), ((420, 268.5), (229, 268.5)), ((231, 236), (231, 268.5))]
asf = suave(3.62, 3.38, estrada + borda * .10)
for a, b in LANES:
    asf = np.maximum(asf, suave(4.1, 3.9, seg(a, b) + borda * .06))
piso = suave(148.6, 149.2, gx) * suave(424.9, 424.3, gx) * suave(203.4, 204.4, gz + borda * 1.6 - 1.2 * suave(224, 236, gx) * suave(410, 420, gx)) * (alt > 0) * (gz < 301)
molhe = np.minimum.reduce([seg(a, b) for a, b in zip(MOLHE, MOLHE[1:])])
topo_molhe = np.maximum(suave(2.3, 1.9, molhe + borda * .4), suave(8.4, 7.8, np.hypot(gx - FAROL[0], gz - FAROL[1]) + borda * .5)) * (gz > 290)
s_ = costa(gx) - gz
trilha = np.maximum.reduce([suave(2.6, 1.3, seg(a, b) + borda * 1.8) for a, b in (((146, 216), (130, 240)), ((130, 240), (112, 254)), ((112, 254), (90, 276)), ((90, 276), (84, 296)), ((130, 240), (124, 268)), ((124, 268), (113, 294)))])
areia = suave(1.55, .95, alt + borda * .5) * suave(46, 38, s_ + borda * 5) * ((gx < 149) | (gx > 424))
areia = np.maximum(areia, (alt < MAR + .4) * 1.0)
concreto = np.maximum(piso, topo_molhe) * (1 - asf)
asf = asf * (1 - topo_molhe)
terra = np.maximum(trilha * .95, np.maximum(suave(1.4, .4, dist_casa + borda) * .6, suave(5.4, 3.6, estrada + borda * 1.4) * .85)) * (1 - np.maximum(concreto, asf))
entulho = np.maximum(suave(15, 13, molhe), suave(24, 22, np.hypot(gx - FAROL[0], gz - FAROL[1]))) * (gz > 288)  # o molhe é de pedra, sem grama
terra = np.maximum(terra, entulho * (1 - np.maximum(concreto, asf)))
areia = areia * (1 - np.maximum(concreto, asf)) * (1 - .55 * terra) * (1 - entulho)
terra *= 1 - areia
mapa = np.dstack([concreto, asf, terra, areia])
Image.fromarray((np.clip(mapa, 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(f"{TEX}/porto_mapa.webp", lossless=True, exact=True, method=4)


def amostra(m, x, z):
    i, j = int((z - Z0) * PX), int((x - X0) * PX)
    return m[min(max(i, 0), H - 1), min(max(j, 0), W - 1)]


# ---------------------------------------------------------------- vegetação
arv, longe, ocupado = [], [], []
ordem = ["arvore_a", "arvore_b", "ipe", "palmeira_b", "araucaria", "araucaria_b"]


def planta(t, x, z, esc=1.0):
    arv.append([t, round(float(x), 2), round(float(altura(x, z)), 2), round(float(z), 2), round(float(rng.uniform(0, 6.28)), 2), round(float(esc), 2)])
    ocupado.append((x, z))


for (a, _), (b, _) in zip(ESTRADA_P[3:5], ESTRADA_P[4:6]):  # coqueiros dos dois lados da estrada
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    for t in np.arange(3, np.linalg.norm(b - a) - 1, 9.5):
        for s in (-1, 1):
            p = a + d * t + np.array([-d[1], d[0]]) * s * 6.6
            if abs(p[1] - 200) > 3.5:
                planta("palmeira", p[0], p[1], rng.uniform(.9, 1.15))
for x, z in ((177.3, 229.5), (196.8, 229.5), (216.8, 229.5), (161.5, 257.6), (219, 243.0), (219, 255)):
    planta("palmeira", x, z, rng.uniform(.85, 1.05))
n = 0
for _ in range(900):  # coqueiros na praia
    x = rng.uniform(46, 146)
    z = float(costa(x)) - rng.uniform(17, 40)
    if any((x - a) ** 2 + (z - b) ** 2 < rng.uniform(4, 9) ** 2 for a, b in ocupado) or math.hypot(x - 112, z - 262) < 7 or abs(x - XP) < 5 or amostra(trilha, x, z) > .1 or altura(x, z) < -.4:
        continue
    planta("palmeira", x, z, rng.uniform(.8, 1.2))
    n += 1
    if n > 26:
        break
dist_livre = ndi.distance_transform_edt((asf < .4) & (trilha < .4) & (concreto < .4)) / PX
n = 0
for _ in range(30000):  # mata nos morros
    x, z = rng.uniform(42, 458), rng.uniform(150, 296)
    y = float(altura(x, z))
    if y < 1.7 or costa(x) - z < 40 or amostra(dist_livre, x, z) < 5 or 60 < x < 150 and math.hypot(x - 145, z - 200) < 11 or ruido(x, z, 24, 90) < .30 or any((x - a) ** 2 + (z - b) ** 2 < 5.2 ** 2 for a, b in ocupado[-200:]) or z < 162 and x < 160:
        continue
    t = str(rng.choice(["arvore_a", "arvore_b", "ipe", "palmeira_b"], p=[.42, .38, .05, .15]))
    e = rng.uniform(.85, 1.4)
    if min(abs(z - 204), 99) < 26 and x < 428 or x < 160 and z > 168 or x > 424 and z > 215:
        planta(t, x, z, e)
    else:
        ocupado.append((x, z))
        longe.append([ordem.index(t), round(x, 1), round(y - .3, 1), round(z, 1), round(e, 2)])
    n += 1
    if n > 620:
        break
for _ in range(500):  # moitas na beira da areia e da estrada
    x, z = rng.uniform(44, 150), rng.uniform(165, 300)
    s = float(costa(x)) - z
    if not (30 < s < 52 or amostra(estrada, x, z) < 13) or amostra(dist_livre, x, z) < 1.6 or math.hypot(x - 112, z - 262) < 5 or altura(x, z) < .2:
        continue
    planta(str(rng.choice(["arbusto", "arbusto_flor"], p=[.7, .3])), x, z, rng.uniform(.7, 1.25))
    if len(arv) > 420:
        break
for _ in range(9000):  # morro do leste e ilhas, só silhueta
    if rng.random() < .45:
        x, z = rng.uniform(462, 780), rng.uniform(60, 470)
    else:
        a = MORROS[int(rng.integers(3, len(MORROS)))]
        q, r = rng.uniform(0, 6.28), a[3] * 1.15 * math.sqrt(rng.random())
        x, z = a[0] + r * math.cos(q), a[1] + r * math.sin(q)
        if z > a[1] + a[3] * .5:  # a face de trás das ilhas nunca aparece
            continue
    y = float(altura(x, z))
    if y < 1.5:
        continue
    longe.append([int(rng.choice([0, 1, 3], p=[.45, .4, .15])), round(x, 1), round(y - .8, 1), round(z, 1), round(rng.uniform(1.2, 2.2), 2)])
    if len(longe) > 1900:
        break

# ---------------------------------------------------------------- percurso
ARCOS = [[144.6, 4.3, 200, 1.9, .14, 1], [163.4, 2.85, 248.6, 1.7, 1, 0], [200.4, 2.75, 248.6, 1.6, 1, 0], [262, 6.5, 268.5, 1.9], [297.6, 2.55, ZB[5], 1.5, 1, 0], [330.2, 2.55, ZB[5], 1.5, 1, 0], [357, 8.2, 283, 1.9],
         [363.5, 8.8, 301.6, 1.6, 0, 1], [363.5, 8.8, 326.0, 1.6, 0, 1], [324, 6.0, 337, 1.9], [264, 3.45, 397.4, 1.45, 0, 1], [264, 3.45, 410.6, 1.45, 0, 1], [200, 7.5, 409, 1.9], [92, .15, 344, 1.45, -1, 0]]

# ---------------------------------------------------------------- mobiliário
postes = []


def poste(x, z):
    postes.append(["poste", round(float(x), 2), round(float(altura(x, z)), 2), round(float(z), 2)])


for x, z in ((131, 170), (149, 176), (138.6, 206), (150.5, 212), (160, 229.6), (177.2, 206.5), (196.7, 206.5), (216.6, 206.5), (180, 229.8), (199.6, 229.8), (218, 229.6), (162, 259.4), (178, 259.4), (194, 259.4), (210, 259.4), (130, 236), (106, 268), (90, 282),
             (134, 340), (174, 379), (228, 400)):
    poste(x, z)
bancos = [[172, 258.9, 0], [186, 258.9, 0], [200, 258.9, 0], [166.6, 242.8, -90], [166.6, 254.4, -90], [104, 266.5, 0], [120, 268, 0], [257.8, 408.2, 0]]
bancos = [[x, z, g, round(float(altura(x, z)), 3)] for x, z, g in bancos]
caixas_ = [[160.6, 258.2, 10], [162.2, 257.8, 95], [174.6, 257.4, 0], [180.4, 260.2, 85], [192.8, 257.2, 4], [207.6, 257.8, 92], [209.3, 257.4, 0], [165.6, 265.4, 5, .55], [186.5, 268.2, 80, .55], [205.6, 266.0, 0, .55], [178.0, 229.2, 0], [197.9, 206.2, 90]]
caixas_ = [[q[0], q[3] if len(q) > 3 else CAIS + .02, q[1], q[2]] for q in caixas_]
redes = [[156.6, 259.2, 20], [190.2, 259.8, 110], [213.6, 258.6, 60], [217.0, 252.0, 10], [166.3, 283.6, 90, .55]]
redes = [[q[0], q[3] if len(q) > 3 else CAIS + .02, q[1], q[2]] for q in redes]
carros = [["neon_furgao", 151.8, 256.6, 0, 7], ["neon_carro", 212.4, 239.0 - 7.4, -90, 1], ["neon_furgao", 172.0, 239.0 - 7.4, 90, 0], ["neon_carro", 223.8, 250, 0, 3], ["neon_carro", 223.8, 256, 0, 5]]
sois = []
for _ in range(400):
    x = rng.uniform(50, 138)
    z = float(costa(x)) - rng.uniform(11, 22)
    if abs(x - XP) < 6 or any((x - a[0]) ** 2 + (z - a[2]) ** 2 < 5.5 ** 2 for a in sois) or altura(x, z) < -.95 or any((x - a[1]) ** 2 + (z - a[3]) ** 2 < 6 for a in arv):
        continue
    sois.append([round(x, 2), round(float(altura(x, z)), 2), round(z, 2), round(rng.uniform(-25, 25)), int(rng.integers(0, 4))])
    if len(sois) >= 22:
        break
tetra = []
pts = [np.array(p, float) for p in MOLHE]
for a, b in zip(pts, pts[1:]):
    d = (b - a) / np.linalg.norm(b - a)
    nn = np.array([-d[1], d[0]])
    for t in np.arange(1.5 if a is not pts[0] else 7, np.linalg.norm(b - a), 2.75):
        for s in (-1, 1):
            for off in (4.9, 7.6):
                p = a + d * (t + rng.uniform(-.6, .6)) + nn * s * (off + rng.uniform(-.5, .5))
                if math.hypot(p[0] - FAROL[0], p[1] - FAROL[1]) < 9 or min(float(trecho(p[0], p[1], q, r)[0]) for q, r in zip(MOLHE, MOLHE[1:])) < 4.2:
                    continue
                tetra.append(p)
for r, k in ((9.8, 20), (12.6, 24)):
    for i in range(k):
        g = 2 * math.pi * (i + rng.uniform(-.2, .2)) / k
        p = np.array([FAROL[0] + r * math.cos(g), FAROL[1] + r * math.sin(g)])
        if min(float(trecho(p[0], p[1], q, w_)[0]) for q, w_ in zip(MOLHE, MOLHE[1:])) > 4.0:
            tetra.append(p)
tetra = [[round(p[0], 2), round(max(float(altura(*p)) + .45, MAR - .9), 2), round(p[1], 2), *[round(float(v), 2) for v in rng.uniform(0, 6.28, 3)], round(float(rng.uniform(1.15, 1.5)), 2)] for p in tetra]
pedras = []
for x in np.arange(427, 458, 5.0):
    z = float(costa(x)) + rng.uniform(-3, 3)
    pedras.append([round(x, 2), round(max(float(altura(x, z)), MAR - .5), 2), round(z, 2), round(rng.uniform(0, 360)), round(rng.uniform(1.2, 2.2), 2)])
for x, z, e in ((146.5, 262, 1.6), (147.5, 268, 1.8), (143, 271, 1.3), (425.5, 296, 1.8), (426.5, 290, 1.6), (108, 299, 1.2), (118, 293, 1.0), (52, 330, 1.3)):
    pedras.append([x, round(max(float(altura(x, z)), MAR - .5), 2), z, round(rng.uniform(0, 360)), e])

# ---------------------------------------------------------------- gente: [animação, x, z, giro, escala, y]
gente = []


def olha(x, z, para, pose, y=None):
    y = float(altura(x, z)) if y is None else y
    gente.append([int(pose), round(x, 2), round(z, 2), round(math.atan2(para[0] - x, para[1] - z) + float(rng.uniform(-.2, .2)), 2), round(float(rng.uniform(.94, 1.06)), 3), round(y, 3)])


def roda(x, z, n, y=None, raio=.62):
    a0 = rng.uniform(0, 6.28)
    for i in range(n):
        a = a0 + 2 * math.pi * i / n + rng.uniform(-.2, .2)
        olha(x + raio * math.sin(a), z + raio * math.cos(a), (x, z), rng.choice([7, 7, 6]), y)


PM = CAIS + .05
for x in (176.7, 182.9 - 6.2, 189.1, 195.3):  # fregueses e peixeiros nas bancas
    for s in (-1, 1):
        for dx in (-1.1, .2, 1.3):
            if rng.random() < .62:
                olha(x + dx, 248.6 + s * (3.4 - 1.35), (x + dx, 248.6 + s * 3.4), 6, PM)
        if rng.random() < .9:
            olha(x + rng.uniform(-.8, .8), 248.6 + s * (3.4 + 1.15), (x, 248.6 + s * 3.4), 7, PM)
for x, z, n_ in ((168, 257.6, 3), (183, 258.2, 2), (197, 257.9, 3), (160, 232, 2), (177, 231.2, 2), (207, 231, 3), (165, 203.4, 2), (204, 203.6, 2), (228, 278, 2), (300, 277.5, 2), (268, 293.5, 2), (108.5, 264, 3), (116.5, 262, 2), (112, 267.6, 3)):
    roda(x, z, n_)
for x, z in ((166, 272), (186.3, 277), (205.7, 280)):
    roda(x, z, 2, .56)
for x, z, y in ((XP - 1.1, 318, DECK), (XP + 1.2, 334, DECK), (XP + 1.1, 352, DECK), (XP - 1.2, 357, DECK), (XP - 5.6, 372, DECK), (XP + 5.8, 377, DECK), (XP - 1.5, 379.2, DECK)):
    olha(x, z, (x + (3 if x > XP else -3), z + rng.uniform(-1, 1)), 6, y)
for x, z in ((XP - 4.9, 369.6), (XP + 4.9, 369.6)):
    roda(x, z, 3, DECK, .85)
olha(XP - .8, 373.0, (XP - .8, 370), 7, DECK)
olha(XP + 1.0, 370.6, (XP + 1, 374), 6, DECK)
olha(XP - 1.9, 370.5, (XP - 1.9, 374), 6, DECK)
for s in sois:
    if rng.random() < .55:
        a = rng.uniform(0, 6.28)
        olha(s[0] + 1.9 * math.cos(a), s[2] + 1.9 * math.sin(a), (s[0], s[2]), rng.choice([6, 7]))
for i in range(9):  # beira da água
    x = 48 + 10 * i + rng.uniform(-3, 3)
    if abs(x - XP) > 4:
        olha(x, float(costa(x)) - rng.uniform(5, 8), (x + rng.uniform(-6, 6), 400), 6)
for b in bancos:
    g = math.radians(b[2])
    for s in (-.42, .40):
        if rng.random() < .6:
            gente.append([9, round(b[0] + math.sin(g) * .30 + math.cos(g) * s, 2), round(b[1] + math.cos(g) * .30 - math.sin(g) * s, 2), round(g, 3), 1.0, b[3]])
olha(262.5, 397, (262, 380), 6)
olha(259, 411.3, (255, 440), 6)
praia = [[x, round(float(costa(x)) - 9, 2)] for x in range(52, 137, 12) if abs(x - XP) > 3]
caminhos = [[[156.5, 238.2], [214.5, 238.2], [214.5, 260.6], [156.5, 260.6]], [[160, 231.2], [218, 231.2], [218, 232.0], [160, 232.0]], praia + [[a, round(b - 5, 2)] for a, b in praia[::-1]], [[XP - .6, 304], [XP - .6, 366], [XP + .7, 366], [XP + .7, 304]],
            [[128, 330.4], [155, 364.6], [196.2, 390.8], [254, 402.4], [254, 403.8], [195.6, 392.6], [153.6, 366.2], [126.4, 331]]]
caminhos = [[[round(a, 2), round(b, 2), DECK if k == 3 else round(float(altura(a, b)), 2)] for a, b in c] for k, c in enumerate(caminhos)]

# ---------------------------------------------------------------- luz do chão
esc = 2
gx2, gz2 = gx[::esc, ::esc], gz[::esc, ::esc]
ao = 1 - .62 * np.exp(-dist_casa[::esc, ::esc] / 1.15)
for a in arv:
    if "arbusto" in a[0]:
        continue
    R = 2.4 * a[5]
    ao *= 1 - .38 * np.exp(-np.minimum(((gx2 - a[1]) ** 2 + (gz2 - a[3]) ** 2) / R ** 2, 30))
ao *= 1 - .35 * suave(2.6, 1.6, np.abs(gx2 - XP)) * suave(296, 300, gz2)
for x, d_ in GUINDASTES:
    for s in (-8, 8):
        ao *= 1 - .45 * np.exp(-(((gx2 - x) / 9.5) ** 6 + ((gz2 - ZG - s) / 1.0) ** 2))
for x, z, g, c_ in carretas:
    ao *= 1 - .5 * suave(8.0, 6.6, np.abs(gx2 - x)) * suave(2.0, 1.0, np.abs(gz2 - z))
for s in sois:
    ao *= 1 - .30 * np.exp(-((gx2 - s[0]) ** 2 + (gz2 - s[2]) ** 2) / 1.4)
# marcas de pneu e manchas de óleo nas pistas do terminal
rod = np.zeros_like(ao)
for a, b in LANES + [((234, 285.6), (416, 285.6)), ((234, 291.8), (416, 291.8))]:
    r = trecho(gx2, gz2, a, b)[0]
    rod = np.maximum(rod, np.exp(-((r - 1.0) / .42) ** 2))
ao *= 1 - .30 * rod * (.4 + .6 * fbm(gx2, gz2, 18, 3, 8))
ao *= 1 - .38 * suave(.62, .74, fbm(gx2, gz2, 7, 4, 19)) * suave(203, 206, gz2) * suave(228, 234, gx2) * (gx2 < 424)
lamp = np.zeros_like(ao)
for t, x, y, z in postes:
    lamp += .95 * 64 / ((gx2 - x) ** 2 + (gz2 - z) ** 2 + 16) ** 1.5
for x, z in torres:  # refletores altos: clarão largo no pátio
    lamp += .80 * np.exp(-((gx2 - x) ** 2 + (gz2 - z) ** 2) / (2 * 26 ** 2))
for x, d_ in GUINDASTES:
    lamp += .6 * np.exp(-(((gx2 - x) / 11) ** 2 + ((gz2 - ZG) / 12) ** 2))
for x in (168, 187, 206.5):
    for z in (204.6, 230.2):
        lamp += .7 * np.exp(-((gx2 - x) ** 2 / 9 + (gz2 - z) ** 2 / 5))
for i in range(5):
    for z in (240.6, 256.6):
        lamp += .7 * np.exp(-((gx2 - 173.6 - 6.2 * i) ** 2 / 6 + (gz2 - z) ** 2 / 4))
lamp += .75 * suave(22, 6, np.abs(gz2 - 309)) * suave(18, 0, np.maximum(np.abs(gx2 - 316) - 62, 0))  # refletores das lanças sobre o navio
lamp += .7 * np.exp(-((gx2 - 112) ** 2 + (gz2 - 262) ** 2) / 24)
lamp += .45 * np.exp(-((gx2 - FAROL[0]) ** 2 + (gz2 - FAROL[1]) ** 2) / (2 * 15 ** 2))  # clarão da lanterna nas pedras do farol
sombra = np.ones_like(ao)
for g in gente:
    if abs(g[5] - float(altura(g[1], g[2]))) < .3:
        sombra *= 1 - .55 * np.exp(-np.minimum(((gx2 - g[1]) ** 2 + (gz2 - g[2]) ** 2) / .075, 30))
fundo = np.clip((MAR - alt[::esc, ::esc]) / 5.0, 0, 1)
luz = np.dstack([np.clip(ao * np.maximum(sombra, .3), 0, 1), np.sqrt(np.clip(lamp / 1.4, 0, 1)), fundo])
Image.fromarray((luz * 255 + .5).astype("uint8")).save(f"{TEX}/porto_luz.webp", quality=93, method=6)

# ---------------------------------------------------------------- capim
BL = 16
coberto = np.maximum.reduce([concreto, asf, areia * .97, terra * 1.05])
bl_capim, dados, total = [], bytearray(), 0
for bz in range(160, 320, BL):
    for bx in range(48, 464, BL):
        k = int(BL * BL * 3.0)
        x, z = bx + rng.random(k) * BL, bz + rng.random(k) * BL
        ok = x < X0 + LX
        x, z = x[ok], z[ok]
        i, j = ((z - Z0) * PX).astype(int), ((x - X0) * PX).astype(int)
        ok = (rng.random(len(x)) > coberto[i, j] * 1.5) & (dist_casa[i, j] > .35)
        x, z = x[ok], z[ok]
        y = altura(x, z)
        ok = y > .2
        x, z, y = x[ok], z[ok], y[ok]
        if len(x) < 6:
            continue
        vico = np.clip(.55 + .6 * ruido(x, z, 9, 33) + rng.uniform(-.15, .2, len(x)), .4, 1.4)
        bl_capim.append([bx, bz, total, len(x)])
        a = np.stack([(x - bx) / BL * 65535, (z - bz) / BL * 65535, (y + 10) / 60 * 65535, np.floor(rng.random(len(x)) * 255) * 256 + np.clip(vico * 160, 0, 255)], 1)
        dados += np.clip(a, 0, 65535).astype("<u2").tobytes()
        total += len(x)
open(f"{SAIDA}/porto_capim.bin", "wb").write(dados)

VOLTA = [[231, 236], [416, 236], [416, 268.5], [231, 268.5]]   # circuito das carretas
ROTA = [[330, 364], [372, 350], [410, 356], [421, 386], [400, 414], [352, 419], [324, 398]]  # rebocador
porto = {"area": list(PORTO), "cais": CAIS, "deck": DECK, "pecas": pecas, "guindastes": GUINDASTES, "zg": ZG, "navio": list(NAVIO), "conteineres": conts, "cores": CORES, "blocos": blocos, "carretas": carretas, "carga_terra": carga_terra, "carga_mar": carga_mar, "torres": torres, "muros": muros,
         "barcos": barcos, "boias": boias, "caixas": caixas_, "redes": redes, "carros": carros, "sois": sois, "tetra": tetra, "pedras": pedras, "arvores": arv, "longe": longe, "postes": postes, "bancos": bancos, "gente": gente, "caminhos": caminhos,
         "capim": bl_capim, "volta": VOLTA, "rota": ROTA, "farol": list(FAROL), "arcos": ARCOS}
json.dump(porto, open(f"{SAIDA}/porto.json", "w"), separators=(",", ":"), default=float)
print(f"  Porto: {len(conts)} contêineres ({n_carga} empilhados), {len(blocos)} caixas de colisão, {len(tetra)} tetrápodes, {len(arv)} plantas, {len(longe)} ao longe, {len(postes)} postes, {len(gente)} pessoas, {len(sois)} guarda-sóis, {total} tufos", flush=True)

# ---------------------------------------------------------------- minimapa e conferência
v = np.array([(.13, .19, .15), (.40, .41, .43), (.24, .25, .29), (.22, .21, .15), (.44, .40, .29)])
mm = v[0] * np.ones((H, W, 3))
gy_, gx_ = np.gradient(alt, 1 / PX)
mm *= (1 + np.clip((gx_ + gy_) * .35, -.35, .45))[..., None]
for k in range(4):
    mm = mm * (1 - mapa[..., k:k + 1]) + v[k + 1] * mapa[..., k:k + 1]
mm[alt < MAR] = (.07, .20, .30)


def pinta(x, z, l, p, c):
    mm[(np.abs(gx - x) < l / 2) & (np.abs(gz - z) < p / 2)] = c


ex, ez = gx - NAVIO[0], gz - NAVIO[1]
mm[(np.abs(ez) < 12 * np.where(ex < -40, np.maximum(0, 1 - ((-ex - 40) / 30).clip(0) ** 2), 1)) & (np.abs(ex) < 70)] = (.36, .17, .13)
pinta(NAVIO[0] + 51.5, NAVIO[1], 12, 20, (.80, .81, .83))
for c in sorted(conts, key=lambda c: c[1]):
    pinta(c[0], c[2], CL, CW, tuple(.25 + .85 * k for k in CORES[c[4]]))
for p in pecas:
    if p[0] in ("porto_mercado", "porto_armazem", "porto_farol", "porto_quiosque"):
        pinta(p[1], p[3], *DIM[p[0]], (.78, .74, .66))
    elif p[0] == "porto_trapiche":
        pinta(p[1], p[3] + 12, 2.6, 24, (.55, .47, .36))
    elif p[0] == "porto_rtg":
        for s in (-3, 3):
            pinta(p[1] + s, p[3], 1.4, 24, (.90, .60, .12))
pinta(XP, 332, 4, 72, (.55, .47, .36))
pinta(XP, 374, 14, 12, (.55, .47, .36))
for x, baixa in GUINDASTES:
    for s in (-2.4, 2.4):
        pinta(x + s, 300 if baixa else 282, 1.4, 74 if baixa else 36, (.30, .52, .85))
for a in arv:
    if "arbusto" not in a[0]:
        i, j, r = int((a[3] - Z0) * PX), int((a[1] - X0) * PX), int(8 * a[5])
        yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
        s_ = np.s_[max(i - r, 0):i + r + 1, max(j - r, 0):j + r + 1]
        d_ = (xx ** 2 + yy ** 2 <= r * r)[max(r - i, 0):, max(r - j, 0):][:mm[s_].shape[0], :mm[s_].shape[1]]
        mm[s_][d_] = (.12, .30, .16) if "palm" in a[0] else (.10, .25, .15)
Image.fromarray((np.clip(mm, 0, 1) * 255).astype("uint8")).resize((W // 2, H // 2), Image.LANCZOS).save(f"{AQUI}/mapas/porto.webp", quality=92, method=6)
if "--mapa" in sys.argv:
    def ponto(x, z, r, c):
        i, j = int((z - Z0) * PX), int((x - X0) * PX)
        mm[max(i - r, 0):i + r, max(j - r, 0):j + r] = c
    for g in gente:
        ponto(g[1], g[2], 2, (1, 1, 1))
    for t, x, y, z in postes:
        ponto(x, z, 3, (1, .8, .2))
    for s in sois:
        ponto(s[0], s[2], 4, (1, .2, .2))
    for b in barcos:
        ponto(b[1], b[2], 7, (.9, .9, .95))
    for p in ROTA:
        ponto(p[0], p[1], 5, (.9, .5, .9))
    for t in tetra:
        ponto(t[0], t[2], 3, (.6, .6, .6))
    for a in ARCOS:
        ponto(a[0], a[2], 7, (0, .8, 1))
    Image.fromarray((np.clip(mm, 0, 1) ** .7 * 255).astype("uint8")).save(sys.argv[sys.argv.index("--mapa") + 1])
if "--so-mapa" in sys.argv:
    sys.exit()

# ---------------------------------------------------------------- malhas: terreno em 24 pedaços e as faixas pintadas
limpa()
obs = []
for i in range(4):
    for j in range(6):
        ob = grade_terreno(f"chao_{i}_{j}", np.linspace(X0 + 70 * j, X0 + 70 * (j + 1), 36), np.linspace(Z0 + 75 * i, Z0 + 75 * (i + 1), 38), raso=-6.2)
        if len(ob.data.polygons) > 3:
            obs.append(ob)
bpy.ops.object.select_all(action="DESELECT")
for o in obs:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=f"{SAIDA}/porto_chao.glb", use_selection=True, export_format="GLB", export_materials="EXPORT", export_image_format="NONE", export_yup=True, export_animations=False, export_texcoords=False)

limpa()
m = Malha("porto_faixas")
y = CAIS + .012


def faixa(x0, z0, x1, z1, mat, dy=0.0):
    m.quad((x0, -z1, y + dy), (x1, -z1, y + dy), (x1, -z0, y + dy), (x0, -z0, y + dy), mat, origem=(x0, z0))


def tracejada(x0, x1, z, passo=6.0, mat="faixa"):
    for x in np.arange(x0, x1, passo):
        faixa(x, z - .06, x + passo * .5, z + .06, mat)


for z in (232.5, 239.5, 264.9, 272.2):  # bordas das pistas do terminal
    faixa(236 if z > 233 and z < 265 else 228, z - .06, 411 if 233 < z < 265 else 420, z + .06, "faixa")
tracejada(236, 412, 236)
tracejada(236, 412, 268.5)
for z in (ZG - 8, ZG + 8):  # trilhos dos guindastes: canaleta escura, trilho e faixa de segurança
    faixa(224, z - .30, 422, z + .30, "ferro")
    faixa(224, z - .045, 422, z + .045, "trilho", .012)
    for s in (-1, 1):
        faixa(224, z + s * 1.15 - .08, 422, z + s * 1.15 + .08, "faixa_amarela")
tracejada(236, 416, 288.7, 8.0)
for z0, z1 in ((208.6, 231.8), (240.6, 263.8)):  # caminho dos pneus do pórtico
    for z in (z0, z1):
        for s in (-.62, .62):
            faixa(236, z + s - .05, 411, z + s + .05, "faixa_amarela")
for zs in (ZA, ZB):  # vagas do pátio
    for i, x in enumerate(BX):
        if i not in (3, 9):
            for s in (-1, 1):
                faixa(x + s * 6.3 - .05, zs[0] - 1.45, x + s * 6.3 + .05, zs[-1] + 1.45, "faixa")
for i in range(10):  # faixa de pedestres em frente ao mercado
    faixa(183.2 + .62 * i, 233.0, 183.2 + .62 * i + .34, 239.0, "faixa")
tracejada(160, 224, 236)
ob = m.objeto(0)
exporta(m, [ob], dados=False)
