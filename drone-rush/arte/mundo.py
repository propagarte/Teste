"""Monta o mundo: relevo, mapa de materiais do chão, casario, árvores, grama e percurso.
Coordenadas do Godot (x leste, z sul, y altura). Saídas: terreno.glb, mundo.json, capim.bin e mapas do chão.
Uso: python mundo.py [--mapa arquivo.png]"""
import sys, struct
from comum import *
from PIL import Image
from scipy import ndimage as ndi

X0, X1, Z0, Z1 = -160.0, 480.0, -480.0, 160.0
VILA_X = 160.0  # daqui para leste, só o Distrito Neon (z < -172) é visitável
NEON = (290.0, -300.0, 120.0)  # centro e meia largura do Distrito Neon
PX = 4  # pixels por metro no mapa de materiais
W, H = int((X1 - X0) * PX), int((Z1 - Z0) * PX)
rng = np.random.default_rng(2026)
TEX = os.path.join(AQUI, "..", "jogo", "texturas")


# ---------------------------------------------------------------- ruído
def _hash(ix, iz, s):
    h = (ix.astype(np.int64) * 374761393 + iz.astype(np.int64) * 668265263 + s * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1103515245) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF


def ruido(x, z, esc, s=0):
    x, z = np.asarray(x) / esc, np.asarray(z) / esc
    ix, iz = np.floor(x), np.floor(z)
    fx, fz = x - ix, z - iz
    fx, fz = fx ** 3 * (fx * (fx * 6 - 15) + 10), fz ** 3 * (fz * (fz * 6 - 15) + 10)
    a, b, c, d = _hash(ix, iz, s), _hash(ix + 1, iz, s), _hash(ix, iz + 1, s), _hash(ix + 1, iz + 1, s)
    return (a * (1 - fx) + b * fx) * (1 - fz) + (c * (1 - fx) + d * fx) * fz


def fbm(x, z, esc, o=5, s=0, cristas=False):
    v, amp, tot = 0, 1, 0
    for i in range(o):
        n = ruido(x, z, esc / 2 ** i, s + i * 17)
        if cristas:
            n = (1 - np.abs(2 * n - 1)) ** 1.6
        v = v + n * amp
        tot += amp
        amp *= .48
    return v / tot


def suave(a, b, x):
    t = np.clip((np.asarray(x) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- relevo
RIO_Z, AGUA_Y = -152.0, -1.7


def rio(x):
    x = np.asarray(x, float)
    meio = RIO_Z + 5.5 * np.sin(x / 48.0) * suave(12, 60, np.abs(x))
    larg = 13.5 + np.maximum(0, -x - 125) * .42 + np.maximum(0, x - 470) * .05
    return meio, larg


def altura(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    dx, dz = np.maximum(np.abs(x) - 116, 0), np.maximum(np.maximum(z - 112, -402 - z), 0)
    ex, ez = np.maximum(np.maximum(100 - x, x - 620), 0), np.maximum(np.maximum(z + 172, -560 - z), 0)  # planície do Distrito Neon e da cidade ao fundo
    d = np.minimum(np.hypot(dx, dz), np.hypot(ex, ez))
    h = (fbm(x, z, 38, 3, 5) - .5) * .32
    colina = fbm(x, z, 90, 4, 21)
    serra = fbm(x, z, 520, 6, 40, True)
    h = h + suave(0, 75, d) * (2 + 15 * colina) + suave(90, 620, d) * (30 + 210 * serra ** 1.5) * (1 - .35 * suave(1200, 1900, d))
    m, w = rio(x)
    r = np.abs(z - m)
    vale = suave(w * 1.0 + 210, w + 18, r)  # o vale do rio abre a vista para o poente
    fora = suave(112, 190, np.abs(x))
    h = h * (1 - .985 * vale * fora)
    fundo = -5.0
    marg = suave(w + 4.5, w - 1.5, r)
    h = h * (1 - marg) + fundo * marg
    neon = np.maximum(np.abs(x - NEON[0]), np.abs(z - NEON[1]))
    h = np.where(neon < NEON[2] + 6, np.minimum(h, -.35 + .33 * suave(NEON[2] - 1, NEON[2] + 6, neon)), h)  # o piso do distrito é outro modelo
    for bx, bz in ((128, -438), (462, -424)):  # morros por onde a via elevada entra e sai
        h = h + 25 * np.exp(-((x - bx) ** 2 + (z - bz) ** 2) / 900) * suave(NEON[2] + 2, NEON[2] + 26, neon)
    return h


# ---------------------------------------------------------------- traçado
RUAS = [  # (pontos, largura)
    ([(-104, -29), (104, -29)], 7.0), ([(-104, 35), (104, 35)], 7.0), ([(-33, -104), (-33, 104)], 7.0), ([(33, -104), (33, 104)], 7.0),
    ([(-92, -104), (92, -104)], 6.5), ([(-100, -126), (100, -126)], 9.0), ([(0, -104), (0, -134)], 8.0), ([(-100, 100), (100, 100)], 6.0),
    ([(-100, -126), (-100, 100)], 6.0), ([(100, -126), (100, 100)], 6.0), ([(0, -170), (0, -214)], 8.0), ([(0, -194), (56, -194), (102, -207), (136, -240), (154, -280), (166, -300), (172, -300)], 8.0)]
DIM = {"casa_a": (8.4, 9), "casa_b": (10.2, 10), "casa_c": (13, 10), "casa_d": (7, 9.4), "casa_e": (9.6, 9), "casa_f": (14, 11)}
PAREDE = [(1.0, .985, .95), (1.0, .985, .95), (1.0, .97, .91), (.98, .90, .72), (.93, .78, .66), (.80, .88, .90), (.97, .93, .84), (.86, .90, .80)]
TINTA = [(.07, .20, .42), (.05, .29, .22), (.42, .09, .06), (.62, .36, .06), (.10, .34, .42), (.20, .13, .09), (.30, .10, .20), (.13, .30, .12)]

casas = []


def fileira(tipos, ini, frente, giro, passo=.12):
    """Casas geminadas. giro: 0 olha sul, 180 norte, 90 leste, -90 oeste. ini = início ao longo da rua."""
    p = ini
    for t in tipos:
        L, P = DIM[t]
        c = p + L / 2
        rec = P / 2 + (2.6 if t == "casa_c" else 0)
        x, z = {0: (c, frente - rec), 180: (c, frente + rec), 90: (frente - rec, c), -90: (frente + rec, c)}[giro]
        i = len(casas)
        casas.append({"t": t, "p": [round(x, 2), 0, round(z, 2)], "g": giro, "cor": PAREDE[(i * 5 + 3) % 8], "tinta": TINTA[(i * 3 + 1) % 8],
                      "tom": round(.88 + .2 * float(rng.random()), 3)})
        p += L + passo


fileira(["casa_a", "casa_b"], -26.6, -35, 0)
fileira(["casa_c"], -6.5, -35, 0)
fileira(["casa_d", "casa_e"], 8.0, -35, 0)
fileira(["casa_f", "casa_a", "casa_d", "casa_b", "casa_e"], -92, -35, 0)
fileira(["casa_b", "casa_e", "casa_a", "casa_f"], 40, -35, 0)
fileira(["casa_d", "casa_e", "casa_a", "casa_b"], -92, -22.5, 180)
fileira(["casa_e", "casa_d", "casa_a"], 68, -22.5, 180)
fileira(["casa_b", "casa_d", "casa_f"], -11, -38.5, 90)
fileira(["casa_e", "casa_a", "casa_b", "casa_d", "casa_f"], -25, 41, 180)
fileira(["casa_d", "casa_a", "casa_b", "casa_e"], -86, 41, 180)
fileira(["casa_d", "casa_f", "casa_a", "casa_b"], 39, 41, 180)
fileira(["casa_a", "casa_e", "casa_d"], -92, 29, 0)
fileira(["casa_e", "casa_d", "casa_b"], 70, 29, 0)
fileira(["casa_a", "casa_e", "casa_b"], -92, -38.5, 90)
fileira(["casa_d", "casa_b", "casa_a"], -92, 38.5, -90)
fileira(["casa_b", "casa_a", "casa_f", "casa_d", "casa_e"], -84, -120, 180)
fileira(["casa_e", "casa_d", "casa_b", "casa_a", "casa_f"], 12.5, -120, 180)
for i, c in enumerate(casas):
    if c["t"] == "casa_c":
        c["cor"], c["tinta"] = (1.0, .985, .95), (.07, .20, .42)
IGREJA = {"p": [54.5, 0, 0], "g": -90}
objetos = [{"t": "igreja", **IGREJA, "cor": (1.0, .985, .95), "tinta": (.05, .29, .22)}, {"t": "ponte", "p": [0, 0, -152], "g": 0},
           {"t": "chafariz", "p": [0, .06, -2], "g": 0}, {"t": "coreto", "p": [16.5, 0, 14], "g": 0, "tinta": (.05, .29, .22)}]

# ocupação das construções (para grama, árvores e sombra de contato)
occ = np.zeros((H, W), bool)
gx, gz = np.meshgrid(X0 + (np.arange(W) + .5) / PX, Z0 + (np.arange(H) + .5) / PX)


def ocupa(cx, cz, L, P, giro, folga=0.0):
    if giro in (90, -90):
        L, P = P, L
    return (np.abs(gx - cx) < L / 2 + folga) & (np.abs(gz - cz) < P / 2 + folga)


for c in casas:
    L, P = DIM[c["t"]]
    occ |= ocupa(c["p"][0], c["p"][2], L, P, c["g"])
    if c["t"] == "casa_c":
        occ |= ocupa(c["p"][0], c["p"][2] + P / 2 + 1.3, L, 2.6, 0)
occ |= ocupa(54.5, 0, 11, 24, -90) | ocupa(54.5 - 9.4, 8.2, 5.4, 5.4, 0)
occ |= np.hypot(gx, gz + 2) < 3.5
occ |= np.hypot(gx - 16.5, gz - 14) < 4.1

# ---------------------------------------------------------------- mapa de materiais: R pedra, G laje, B terra, A areia
borda = (fbm(gx, gz, 3.0, 3, 60) - .5)


def segmento(a, b):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    t = np.clip(((gx - a[0]) * d[0] + (gz - a[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(gx - a[0] - t * d[0], gz - a[1] - t * d[1])


pedra, laje, terra, areia = (np.zeros((H, W)) for _ in range(4))
for pts, w in RUAS:
    for a, b in zip(pts, pts[1:]):
        r = segmento(a, b)
        if a[1] > -172:
            laje = np.maximum(laje, suave(w / 2 + 2.25, w / 2 + 2.05, r + borda * .12))  # passeio
        pedra = np.maximum(pedra, suave(w / 2 + .12, w / 2 - .12, r + borda * .35))
praca = (np.abs(gx) < 27.5) & (np.abs(gz - 3) < 26.5)
cant = np.zeros_like(praca)
for sx in (-1, 1):  # canteiros da praça
    for cz, hz in ((-14.5, 6.0), (18.5, 7.0)):
        cant |= (np.abs(gx - sx * 15.5) < 8.6) & (np.abs(gz - cz) < hz)
cant &= ~(np.hypot(gx, gz + 2) < 9.5) & ~(np.hypot(gx - 16.5, gz - 14) < 6.0)
cant_s = ndi.gaussian_filter(cant.astype(float), 1.0)
laje = np.where(praca, 1 - cant_s, laje)
adro = (gx > 36.5) & (gx < 43.5) & (gz > -9) & (gz < 15)
laje = np.maximum(laje, adro)
pedra = pedra * (1 - (praca & (laje > .5)))
cais = suave(-136.8, -136.2, gz) * suave(-131.0, -131.6, gz) * (np.abs(gx) < 104)
laje = np.maximum(laje, cais)
m, w = rio(gx)
r = np.abs(gz - m)
areia = suave(w + 7 + borda * 5, w + 2, r) * (np.where(gz > m, suave(98, 110, np.abs(gx)), 1.0))
# quintais e festival: terra onde há pisoteio
q = fbm(gx, gz, 14, 4, 80)
no_neon = np.maximum(np.abs(gx - NEON[0]), np.abs(gz - NEON[1])) < NEON[2] + 1
vila = suave(112, 100, np.abs(gx)) * suave(-137, -130, gz) * suave(110, 104, gz)
terra = vila * suave(.50, .62, q) * .9
fest = np.exp(-((gx / 44) ** 4 + ((gz + 312) / 42) ** 4))
trilha = suave(7, 4, segmento((0, -210), (0, -290)) + borda * 6) + suave(4, 2, segmento((-52, -290), (52, -290)) + borda * 5) + suave(4, 2, segmento((-40, -235), (40, -235)) + borda * 5)
terra = np.maximum(terra, np.clip(np.maximum(fest * 1.25 * (.55 + .6 * q), trilha * .9), 0, 1))
dist_casa = ndi.distance_transform_edt(~occ) / PX
terra = np.maximum(terra, suave(1.3, .3, dist_casa + borda) * .85)
terra *= suave(-172, -178, gz) + suave(-140, -134, gz)
laje = laje * (1 - pedra)
terra = terra * (1 - np.maximum(pedra, laje))
areia = areia * (1 - np.maximum(pedra, laje))
terra = terra * (1 - areia)
mapa = np.dstack([pedra, laje, terra, areia])
Image.fromarray((np.clip(mapa, 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(f"{TEX}/chao_mapa.webp", lossless=True, exact=True, method=6)

# ---------------------------------------------------------------- árvores
arv = []


def planta(t, x, z, esc=1.0, y=None, giro=None):
    arv.append([t, round(float(x), 2), round(float(altura(x, z) if y is None else y), 2), round(float(z), 2),
                round(float(rng.uniform(0, 6.28) if giro is None else giro), 2), round(float(esc), 2)])


for x, z, t, s in ((-19, -15, "ipe", 1.0), (19.5, -15, "ipe", 1.08), (-12, -11, "arvore_b", .85), (12.5, -17, "arvore_a", .8), (-20, 21, "arvore_a", .95), (-11, 16, "ipe", .92),
                   (-15, 24, "arvore_b", .9), (23.5, 23, "ipe", .95), (9.5, 22.5, "arvore_b", .8), (-24, -18, "arbusto_flor", 1.2), (24, -18, "arbusto_flor", 1.1)):
    planta(t, x, z, s, 0)
for z in range(-98, -60, 9):  # alameda de palmeiras atrás da casa da varanda
    for sx in (-8, 8):
        planta("palmeira", sx, z, rng.uniform(.92, 1.1), 0)
for x in (40.5,):
    for z in (-14, -7.5, 17.5):
        planta("palmeira", x, z, rng.uniform(.95, 1.15), 0)
for i in range(8):  # entrada do festival
    for sx in (-9, 9):
        if i < 4:
            planta("palmeira_b", sx, -178 - i * 8, rng.uniform(.95, 1.15))
for x in range(-96, 97, 12):  # beira do cais
    if abs(x) > 14:
        planta("palmeira_b" if (x // 12) % 3 else "ipe", x + rng.uniform(-1, 1), -132.6, rng.uniform(.8, 1.0))
for x in (-96, -88, 90, 96, 78):
    planta("ipe", x, 6 + rng.uniform(-8, 8), rng.uniform(.9, 1.1))

dist_rua = ndi.distance_transform_edt((pedra < .5) & (laje < .5)) / PX
ocupado = [(a[1], a[3]) for a in arv]


def amostra(m, x, z):
    i, j = int((z - Z0) * PX), int((x - X0) * PX)
    return m[min(max(i, 0), H - 1), min(max(j, 0), W - 1)]


def livre(x, z, casa=3.2, rua=2.0, entre=4.5):
    return amostra(dist_casa, x, z) > casa and amostra(dist_rua, x, z) > rua and all((x - a) ** 2 + (z - b) ** 2 > entre ** 2 for a, b in ocupado)


n = 0
for _ in range(6000):  # quintais
    x, z = rng.uniform(-112, 112), rng.uniform(-100, 108)
    if abs(x) < 6 and z < -45 or not livre(x, z, 3.6, 2.2, 5.5):
        continue
    planta(rng.choice(["arvore_a", "arvore_b", "ipe", "palmeira_b", "arbusto", "arbusto_flor"], p=[.27, .27, .10, .10, .17, .09]), x, z, rng.uniform(.75, 1.15))
    ocupado.append((x, z))
    n += 1
    if n > 150:
        break
bosque = []
for _ in range(60000):  # mata nas encostas e bordas do festival
    x, z = rng.uniform(-158, 158), rng.uniform(-478, 158)
    if x > 96 and z < -176 and max(abs(x - 128) - 34, abs(z + 438) - 30) > 0:  # caminho e vista para o Distrito Neon
        continue
    fora = max(abs(x) - 106, z - 108, -398 - z)
    fest_borda = z < -176 and (abs(x) > 84 + 10 * math.sin(z / 17))
    if not (fora > 0 or fest_borda):
        continue
    mm, ww = rio(x)
    if abs(z - mm) < ww + 8 or altura(x, z) < .1 and fora > 6:
        continue
    if any((x - a) ** 2 + (z - b) ** 2 < 4.6 ** 2 for a, b in ocupado[-260:]) or not livre(x, z, 4, 3, 0):
        continue
    if ruido(x, z, 26, 90) < .28:
        continue
    planta(rng.choice(["arvore_a", "arvore_b", "ipe", "palmeira_b"], p=[.46, .40, .05, .09]), x, z, rng.uniform(.9, 1.6))
    ocupado.append((x, z))
    n += 1
    if n > 1150:
        break
for _ in range(9000):  # margem do rio, estrada e morros em volta do Distrito Neon
    x, z = rng.uniform(98, 478), rng.uniform(-478, -118)
    mm, ww = rio(x)
    if max(abs(x - NEON[0]), abs(z - NEON[1])) < NEON[2] + 5 or abs(z - mm) < ww + 5.5 or z > -128 and x < 160 or x > 418 and z > -400 and rng.random() < .5:
        continue
    if any((x - a) ** 2 + (z - b) ** 2 < 6.5 ** 2 for a, b in ocupado[-420:]) or not livre(x, z, 4, 3, 0) or -.2 > altura(x, z):
        continue
    planta(rng.choice(["palmeira", "palmeira_b", "arvore_a", "arvore_b", "ipe"], p=[.26, .22, .22, .22, .08] if z > -190 else [.05, .10, .40, .38, .07]), x, z, rng.uniform(.85, 1.3))
    ocupado.append((x, z))
    n += 1
    if n > 1150 + 330:
        break
# floresta distante (só silhueta em impostores)
longe = []
for _ in range(9000):
    a, R = rng.uniform(0, 2 * math.pi), rng.uniform(150, 620)
    x, z = R * math.cos(a) * .95, -160 + R * math.sin(a) * 1.35
    if X0 < x < VILA_X and Z0 < z < Z1 or 98 < x < 640 and -600 < z < -118:
        continue
    y = float(altura(x, z))
    if y < 1.2:
        continue
    longe.append([int(rng.integers(0, 4)), round(x, 1), round(y - .4, 1), round(z, 1), round(rng.uniform(1.0, 1.9), 2)])
    if len(longe) >= 5200:
        break

# ---------------------------------------------------------------- mobiliário urbano
postes = []


def poste(x, z, t="poste", y=0.0):
    postes.append([t, round(float(x), 2), round(float(y), 2), round(float(z), 2)])


for x in range(-94, 95, 17):
    if abs(x) > 30:
        poste(x, -33.6)
        poste(x + 8, 39.4)
for z in range(-96, 97, 16):
    if not (-34 < z < 38):
        poste(-37.4, z)
        poste(37.4, z + 6)
for x in range(-90, 91, 15):
    if abs(x) > 6:
        poste(x, -130.4)
for x, z in ((-8, -11), (8, -11), (-8, 8), (8, 8), (-25, -4), (25, -4), (-25, 10), (-6.5, 27), (6.5, 27), (-25, 27), (25, 27), (-25, -21.5), (25, -21.5), (39, -9.5), (39, 14.5)):
    poste(x, z)
for x, z in ((26, -199), (52, -188.6), (80, -206), (106, -201), (126, -238), (152, -258), (150, -292)):  # estrada para o Distrito Neon
    poste(x, z)
for z in range(-206, -176, 10):
    poste(-5.6, z)
    poste(5.6, z)
json_ponte = json.load(open(f"{SAIDA}/ponte.json"))
for p in json_ponte["pontos"]["postes"]:
    poste(p[0], p[2] - 152, "poste_curto", p[1])
bancos = [[-9.5, -7, 60], [9.5, -7, -60], [-9.5, 3, 120], [9.5, 3, -120], [-6.2, 16, 90], [6.2, 16, -90], [-6.2, 22, 90], [6.2, 22, -90], [-25.5, 3, 90], [-20, 28.6, 180], [20, 28.6, 180]]
bancos += [[x, -133.6, 180] for x in (-60, -42, -24, 24, 42, 60)]
barcos = [["barco", -22, -140.6, 82], ["barco_cabine", -38, -142, 96], ["barco", -52, -140.2, 100], ["barco", 20, -140.4, 95], ["barco_cabine", 37, -141.6, 80], ["barco", -70, -143, 120],
          ["barco", 58, -139.5, 88], ["barco_cabine", -128, -158, 40], ["barco", -150, -176, 160], ["barco", 14, -160.5, 60]]
varais = []
for z in (-60, -72, -84, -96):
    varais += [[-33, 5.6, z, 0], [33, 5.6, z, 0]]
for x in (-80, -66, -52, 48, 62, 76, 90):
    varais.append([x, 5.4, -29, 90])
for x in (-20, -7, 7, 20):
    varais += [[x, 5.4, 35, 90], [x, 5.6, -29, 90]]

# ---------------------------------------------------------------- festival
FEST = {"palco": [0, 0, -352], "roda": [64, 0, -300], "portal": [0, 0, -212], "torres": [[-19, 0, -306], [19, 0, -306]],
        "barracas": [[-48, 0, -286, 90], [-48, 0, -276, 90], [-48, 0, -266, 90], [-48, 0, -256, 90], [48, 0, -262, -90], [48, 0, -252, -90], [48, 0, -242, -90], [-26, 0, -232, 0], [-16, 0, -232, 0], [16, 0, -232, 0], [26, 0, -232, 0]]}
publico = []
for _ in range(9000):
    z = -340.5 + rng.gamma(1.55, 13)
    x = rng.normal(0, 17 + (z + 340) * .12)
    if z > -262 or abs(x) > 40 or (abs(x) < 3.9 and z < -338.5) or z < -336.5 and abs(x) < 4.6:
        continue
    if any(abs(x - t[0]) < 1.9 and abs(z - t[2]) < 1.9 for t in FEST["torres"]):
        continue
    k = (round(x / .62), round(z / .62))
    publico.append((k, x, z))
visto, gente = set(), []
for k, x, z in publico:
    if k in visto:
        continue
    visto.add(k)
    pose = rng.choice([0, 1, 2, 3, 4, 5, 6], p=[.22, .13, .19, .13, .12, .18, .03]) if z < -300 else rng.choice([0, 1, 2, 3, 4, 5, 6, 7], p=[.06, .12, .10, .12, .22, .13, .17, .08])
    px, pz = k[0] * .62 + rng.uniform(-.14, .14), k[1] * .62 + rng.uniform(-.14, .14)
    # rosto no palco: +z da pessoa aponta para um ponto da boca de cena perto dela
    vira = math.atan2(px * .35 - px, -346 - pz) + rng.uniform(-.22, .22)
    if pose == 7:
        vira += rng.choice([-1.2, 1.2])
    gente.append([int(pose), round(px, 2), round(pz, 2), round(vira, 2), round(rng.uniform(.94, 1.06), 3)])
    if len(gente) >= 1500:
        break
passeio = []  # [animação, x, z, giro, escala]


def roda_de_gente(x, z, n, raio=.62):
    """Grupo conversando: todos virados para o centro."""
    a0 = rng.uniform(0, 6.28)
    for i in range(n):
        a = a0 + 2 * math.pi * i / n + rng.uniform(-.2, .2)
        px, pz = x + raio * math.sin(a), z + raio * math.cos(a)
        passeio.append([int(rng.choice([7, 7, 6])), round(px, 2), round(pz, 2), round(math.atan2(x - px, z - pz), 2), round(rng.uniform(.94, 1.06), 3)])


for _ in range(400):
    if len(passeio) >= 46:
        break
    x, z = rng.uniform(-24, 24), rng.uniform(-21, 27)
    if math.hypot(x, z + 2) < 5.2 or math.hypot(x - 16.5, z - 14) < 6 or amostra(laje, x, z) < .5 or any((x - p[1]) ** 2 + (z - p[2]) ** 2 < 7 for p in passeio) or any((x - q[1]) ** 2 + (z - q[3]) ** 2 < 2.2 for q in postes):
        continue
    roda_de_gente(x, z, int(rng.choice([1, 2, 2, 3])))
for b in bancos[::2]:  # sentados: o banco tem 0,46 m; a pessoa fica com os pés à frente
    g = math.radians(b[2])
    for s in (-.42, .40):
        if rng.random() < .75:
            passeio.append([9, round(b[0] + math.sin(g) * .30 + math.cos(g) * s, 2), round(b[1] + math.cos(g) * .30 - math.sin(g) * s, 2), round(g, 3), 1.0])
n0 = len(passeio)
for b in FEST["barracas"]:  # fila e conversa em frente às barracas
    g = math.radians(b[3])
    fx, fz = math.sin(g), math.cos(g)
    for i in range(int(rng.integers(1, 4))):
        d = 2.5 + i * .85
        x, z = b[0] + fx * d + rng.uniform(-.2, .2), b[2] + fz * d + rng.uniform(-.2, .2)
        passeio.append([6, round(x, 2), round(z, 2), round(math.atan2(-fx, -fz) + rng.uniform(-.3, .3), 2), round(rng.uniform(.94, 1.06), 3)])
    if rng.random() < .8:
        roda_de_gente(b[0] + fx * 4.6 + fz * 2.4, b[2] + fz * 4.6 - fx * 2.4, int(rng.choice([2, 3, 3])))
# caminhos de quem passeia (voltas fechadas)
caminhos = [[[-22, -20.5], [22, -20.5], [22, 28], [-22, 28]], [[-9.8, -9], [9.8, -9], [9.8, 6], [-9.8, 6]], [[-90, -24.2], [90, -24.2], [90, -33.4], [-90, -33.4]], [[-28.3, -60], [-28.3, 60], [-37.6, 60], [-37.6, -60]],
            [[-60, -134.5], [60, -134.5], [60, -132], [-60, -132]], [[-3, -180], [3, -180], [3, -228], [-3, -228]], [[-38, -250], [-30, -286], [-22, -250]], [[34, -240], [40, -276], [26, -286], [22, -246]]]

# ---------------------------------------------------------------- luz do chão: R contato/oclusão, G brilho dos postes e portas
esc = 2
hh, ww = H // esc, W // esc
gx2, gz2 = gx[::esc, ::esc], gz[::esc, ::esc]
ao = 1 - .62 * np.exp(-dist_casa[::esc, ::esc] / 1.15)
for a in arv:
    if "arbusto" in a[0]:
        continue
    R = 2.6 * a[5]
    i0, i1 = [int((v - Z0) * PX / esc) for v in (a[3] - 3 * R, a[3] + 3 * R)]
    j0, j1 = [int((v - X0) * PX / esc) for v in (a[1] - 3 * R, a[1] + 3 * R)]
    s = np.s_[max(i0, 0):max(i1, 0), max(j0, 0):max(j1, 0)]
    if gx2[s].size:
        ao[s] *= 1 - .42 * np.exp(-((gx2[s] - a[1]) ** 2 + (gz2[s] - a[3]) ** 2) / R ** 2)
lamp = np.zeros((hh, ww))
for t, x, y, z in postes:
    hl = 4.0
    d2 = (gx2 - x) ** 2 + (gz2 - z) ** 2
    lamp += .95 * hl ** 3 / (d2 + hl ** 2) ** 1.5
for c in casas + [{"t": "igreja", "p": [42.5, 0, 0], "g": -90}]:  # luz que escapa das portas e lanternas
    L, P = DIM.get(c["t"], (6, 0))
    off = P / 2 + (3.0 if c["t"] == "casa_c" else 1.0)
    dx, dz = {0: (0, 1), 180: (0, -1), 90: (1, 0), -90: (-1, 0)}[c["g"]]
    lamp += .5 * np.exp(-((gx2 - c["p"][0] - dx * off) ** 2 + (gz2 - c["p"][2] - dz * off) ** 2) / 5.5)
for b in FEST["barracas"]:
    lamp += .9 * np.exp(-((gx2 - b[0]) ** 2 + (gz2 - b[2]) ** 2) / 14)
sombra = np.ones_like(ao)  # contato dos pés com o chão
for g in gente + passeio:
    i0, j0 = int((g[2] - Z0) * PX), int((g[1] - X0) * PX)
    s = np.s_[max(i0 - 3, 0):i0 + 4, max(j0 - 3, 0):j0 + 4]
    sombra[s] *= 1 - .55 * np.exp(-((gx2[s] - g[1]) ** 2 + (gz2[s] - g[2]) ** 2) / .075)
ao = ao * np.maximum(sombra, .3)
fundo_rio = np.clip((AGUA_Y - altura(gx2, gz2)) / 5.0, 0, 1)  # profundidade da água, para cor e espuma
luz = np.dstack([np.clip(ao, 0, 1), np.sqrt(np.clip(lamp / 1.4, 0, 1)), fundo_rio])
Image.fromarray((luz * 255 + .5).astype("uint8")).save(f"{TEX}/chao_luz.webp", quality=93, method=6)

# ---------------------------------------------------------------- capim (só coordenadas; o jogo monta por blocos)
BL = 16
coberto = np.maximum.reduce([pedra, laje, areia * .9, terra * 1.05])
blocos, dados = [], bytearray()
total = 0
for bz in range(int(Z0) + 16, int(Z1) - 16, BL):
    for bx in range(int(X0) + 16, int(X1) - 16, BL):
        if bx >= VILA_X - 16 and (bz > -140 or max(abs(bx + 8 - NEON[0]), abs(bz + 8 - NEON[1])) < NEON[2] - 6 or bx > 424):
            continue
        dens = 4.2 if (abs(bx + 8) < 116 and bz > -140) else 2.6
        k = int(BL * BL * dens)
        x, z = bx + rng.random(k) * BL, bz + rng.random(k) * BL
        i, j = ((z - Z0) * PX).astype(int), ((x - X0) * PX).astype(int)
        ok = (rng.random(k) > coberto[i, j] * 1.5) & ~no_neon[i, j] & (dist_casa[i, j] > .35)
        x, z = x[ok], z[ok]
        if len(x) < 6:
            continue
        y = altura(x, z)
        ok = y > AGUA_Y + .9
        x, z, y = x[ok], z[ok], y[ok]
        if len(x) < 6:
            continue
        viço = np.clip(.55 + .6 * ruido(x, z, 9, 33) + rng.uniform(-.15, .2, len(x)), .4, 1.4)
        blocos.append([bx, bz, total, len(x)])
        a = np.stack([(x - bx) / BL * 65535, (z - bz) / BL * 65535, (y + 10) / 60 * 65535, np.floor(rng.random(len(x)) * 255) * 256 + np.clip(viço * 160, 0, 255)], 1)
        dados += np.clip(a, 0, 65535).astype("<u2").tobytes()
        total += len(x)
open(f"{SAIDA}/capim.bin", "wb").write(dados)

# ---------------------------------------------------------------- corrida: 14 arcos (x, y, z, raio). A direção sai da curva entre eles
ARCOS = [[0, 5.0, 8, 1.9], [0, 8.5, -19, 1.9], [-33, 7.5, -44, 1.9],
         [-33, 8.5, -86, 1.9], [-23.5, 5.0, -139, 1.9], [0, 0.35, -152, 1.55], [26, 4.5, -148, 1.9], [33, 13.0, -109, 1.9],
         [33, 5.5, -64, 1.9], [38.5, 13.5, -16, 1.9], [40, 19.0, 15, 1.9], [31, 12.0, 40, 1.9], [0, 7.0, 34, 1.9], [-20, 5.5, 13, 1.9]]

mundo = {"limites": [[-150, -430, 300, 580], [110, -430, 312, 262]], "teto": 96, "agua": AGUA_Y, "area": [X0, Z0, X1 - X0, Z1 - Z0], "decolagem": [0, 5, 23, 0], "festival_decolagem": [0, 6, -238, 0],
         "casas": casas, "objetos": objetos, "arvores": arv, "longe": longe, "postes": postes, "bancos": bancos, "barcos": barcos, "varais": varais, "festival": FEST,
         "gente": gente, "passeio": passeio, "caminhos": caminhos, "capim": {"bloco": BL, "blocos": blocos}, "arcos": ARCOS}
json.dump(mundo, open(f"{SAIDA}/mundo.json", "w"), separators=(",", ":"), default=float)
print(f"  {len(casas)} casas, {len(arv)} plantas, {len(longe)} ao longe, {len(postes)} postes, {len(gente)} no show, {total} tufos em {len(blocos)} blocos", flush=True)

# ---------------------------------------------------------------- minimapa
v = np.array([(.13, .19, .15), (.40, .42, .46), (.30, .32, .36), (.17, .20, .16), (.38, .36, .28)])
mm = v[0] * np.ones((H, W, 3))
for k in range(4):
    mm = mm * (1 - mapa[..., k:k + 1]) + v[k + 1] * mapa[..., k:k + 1]
mm[altura(gx, gz) < AGUA_Y] = (.07, .20, .30)
mm[occ] = (.78, .74, .66)
if os.path.exists(f"{SAIDA}/neon.json"):
    nj = json.load(open(f"{SAIDA}/neon.json"))
    k = no_neon
    mm[k] = (.20, .19, .26)
    for x0, z0, x1, z1 in nj["quadras"]:
        mm[(gx > x0) & (gx < x1) & (gz > z0) & (gz < z1)] = (.29, .27, .36)
    for x0, z0, x1, z1, c0, c1, c2 in nj["plantas"]:
        mm[(gx > x0) & (gx < x1) & (gz > z0) & (gz < z1)] = (c0, c1, c2)
for a in arv:
    if "arbusto" not in a[0]:
        i, j, r = int((a[3] - Z0) * PX), int((a[1] - X0) * PX), int(7 * a[5])
        yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
        s_ = np.s_[max(i - r, 0):i + r + 1, max(j - r, 0):j + r + 1]
        d_ = (xx ** 2 + yy ** 2 <= r * r)[max(r - i, 0):, max(r - j, 0):][:mm[s_].shape[0], :mm[s_].shape[1]]
        mm[s_][d_] = (.10, .25, .15) if a[0] != "ipe" else (.60, .48, .12)
for x, z, w, h in ((0, -352, 34, 16), (64, -300, 26, 5), *[(b[0], b[2], 4, 4) for b in FEST["barracas"]]):
    mm[(np.abs(gx - x) < w / 2) & (np.abs(gz - z) < h / 2)] = (.85, .30, .55)
mm[(np.abs(gx) < 3.7) & (np.abs(gz + 152) < 20)] = (.55, .53, .48)
Image.fromarray((np.clip(mm, 0, 1) * 255).astype("uint8")).resize((W // 2, H // 2), Image.LANCZOS).save(f"{TEX}/minimapa.webp", quality=88, method=6)

if "--mapa" in sys.argv:
    v = np.array([(.33, .42, .16), (.42, .41, .40), (.62, .59, .53), (.48, .36, .24), (.70, .62, .46)])
    base = v[0] * np.ones((H, W, 3))
    for k in range(4):
        base = base * (1 - mapa[..., k:k + 1]) + v[k + 1] * mapa[..., k:k + 1]
    base[altura(gx, gz) < AGUA_Y] = (.15, .32, .40)
    base[occ] = (.72, .33, .20)
    for a in arv:
        i, j = int((a[3] - Z0) * PX), int((a[1] - X0) * PX)
        c = {"ipe": (.95, .75, .1), "arbusto_flor": (.8, .1, .4)}.get(a[0], (.12, .28, .08))
        base[max(i - 7, 0):i + 7, max(j - 7, 0):j + 7] = c
    for g in gente + passeio:
        i, j = int((g[2] - Z0) * PX), int((g[1] - X0) * PX)
        base[i - 1:i + 1, j - 1:j + 1] = (1, 1, 1)
    for x, y, z, _ in ARCOS:
        i, j = int((z - Z0) * PX), int((x - X0) * PX)
        base[i - 9:i + 9, j - 9:j + 9] = (0, .8, 1)
    Image.fromarray((base * 255).astype("uint8")).resize((W // 2, H // 2)).save(sys.argv[sys.argv.index("--mapa") + 1])

# ---------------------------------------------------------------- malhas do terreno
limpa()


def grade_terreno(nome, xs, zs, buraco=None, baixa=0.0):
    X, Z = np.meshgrid(xs, zs)
    Y = altura(X, Z) - baixa
    e = .5 if len(xs) < 80 and xs[1] - xs[0] < 5 else 6.0
    nx, nz = -(altura(X + e, Z) - altura(X - e, Z)) / (2 * e), -(altura(X, Z + e) - altura(X, Z - e)) / (2 * e)
    N = np.dstack([nx, -nz, np.ones_like(nx)])  # eixos do Blender: (x, -z, y)
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    V = np.stack([X, -Z, Y], -1).reshape(-1, 3)
    a = np.arange(X.size).reshape(X.shape)
    F = np.stack([a[1:, :-1], a[1:, 1:], a[:-1, 1:], a[:-1, :-1]], -1).reshape(-1, 4)
    if buraco:
        cx, cz = (X[1:, 1:] + X[:-1, :-1]).ravel() / 2, (Z[1:, 1:] + Z[:-1, :-1]).ravel() / 2
        F = F[~((cx > buraco[0]) & (cx < buraco[1]) & (cz > buraco[2]) & (cz < buraco[3]))]
    me = bpy.data.meshes.new(nome)
    me.from_pydata(V.tolist(), [], F.tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(bpy.data.materials.get(nome.split("_")[0]) or bpy.data.materials.new(nome.split("_")[0]))
    me.normals_split_custom_set_from_vertices(N.reshape(-1, 3).tolist())
    ob = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


obs = []
T = 80
for i, zz in enumerate(np.arange(Z0, Z1, T)):
    for j, xx in enumerate(np.arange(X0, X1, T)):
        obs.append(grade_terreno(f"chao_{i}_{j}", np.linspace(xx, xx + T, 41), np.linspace(zz, zz + T, 41)))
L = 1900
xs = np.arange(-L, L + 1, 20.0)
zs = np.arange(-L - 160, L - 160 + 1, 20.0)
obs.append(grade_terreno("serra_0", xs, zs, (X0 + 8, X1 - 8, Z0 + 8, Z1 - 8), .9))
m = Malha("terreno")
bpy.ops.object.select_all(action="DESELECT")
for o in obs:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=f"{SAIDA}/terreno.glb", use_selection=True, export_format="GLB", export_materials="EXPORT", export_image_format="NONE", export_yup=True, export_animations=False, export_texcoords=False)
print("  terreno ok", flush=True)
