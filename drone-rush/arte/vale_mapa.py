"""Planta do Vale dos Trilhos: chão, trilhos, casas, árvores, gente, luz do chão, capim e percurso.
Saídas: modelos/vale_chao.glb, vale_via.glb, vale.json, vale_capim.bin e texturas vale_{mapa,luz}.webp e mapa_geral.webp (depois de mundo.py). Coordenadas do Godot.
Uso: python vale_mapa.py [--so-mapa] [--mapa arquivo.png]"""
import sys
from relevo import *
from PIL import Image
from scipy import ndimage as ndi

X0, Z0, LX, LZ = VALE
PX = 4
W, H = int(LX * PX), int(LZ * PX)
TEX = os.path.join(AQUI, "..", "jogo", "texturas")
rng = np.random.default_rng(1881)
CHAO = PLATO        # nível do platô
LEITO = 6.82        # topo da brita
TRILHO = 7.02       # topo do trilho
S, N, L, O = 0, 180, 90, -90

# ---------------------------------------------------------------- trilhos


def via(pts):
    """Linha com cantos arredondados: [(x, z, raio)] -> pontos (x, z)."""
    r = [np.array(pts[0][:2], float)]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        a, p, c, R = np.array(a[:2], float), np.array(b[:2], float), np.array(c[:2], float), b[2]
        u, v = (p - a) / np.linalg.norm(p - a), (c - p) / np.linalg.norm(c - p)
        ang = math.acos(np.clip(u @ v, -1, 1))
        t = R * math.tan(ang / 2)
        lado = np.sign(u[0] * v[1] - u[1] * v[0])
        n0 = np.array([-u[1], u[0]]) * lado
        c0 = p - u * t + n0 * R
        k = max(3, math.ceil(R * ang / 1.6))
        for i in range(k + 1):
            g = ang * i / k * lado
            q = -n0 * R
            r.append(c0 + np.array([q[0] * math.cos(g) - q[1] * math.sin(g), q[0] * math.sin(g) + q[1] * math.cos(g)]))
    r.append(np.array(pts[-1][:2], float))
    return np.array(r)


LINHA = via([(-140, 40, 0), (-362, 40, 22), (-392, -50, 18), (-470, -50, 0)])
DESVIO = via([(-205, 40, 0), (-209, 40, 14), (-217, 45, 14), (-259, 45, 14), (-267, 40, 14), (-271, 40, 0)])
RAMAL = via([(-333, 40, 0), (-341, 40, 25), (-362, 54, 25), (-413, 54, 0)])


def caminha(p, passo, ini=0.0):
    d = np.linalg.norm(np.diff(p, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(d)])
    for t in np.arange(ini, s[-1], passo):
        i = min(np.searchsorted(s, t, "right") - 1, len(d) - 1)
        e = (p[i + 1] - p[i]) / d[i]
        yield p[i] + e * (t - s[i]), e


dentro_oficina = lambda x, z: -403.4 < x < -372.6 and 50 < z < 58
dormentes = []
for p, salta in ((LINHA, 0), (DESVIO, 3.2), (RAMAL, 5.5)):
    for q, e in caminha(p, .62, salta):
        if -440 < q[0] < -168 and not dentro_oficina(*q):
            dormentes.append([round(q[0], 2), round(q[1], 2), round(math.degrees(math.atan2(e[0], e[1])) + float(rng.normal(0, .8)), 1)])

# ---------------------------------------------------------------- construções
DIM = {"casa_a": (8.4, 9), "casa_b": (10.2, 10), "casa_c": (13, 10), "casa_d": (7, 9.4), "casa_e": (9.6, 9), "casa_f": (14, 11)}
PAREDE = [(1.0, .985, .95), (.96, .86, .68), (.86, .90, .80), (1.0, .97, .91), (.90, .74, .62), (.80, .87, .90)]
TINTA = [(.42, .09, .06), (.05, .29, .22), (.07, .20, .42), (.20, .13, .09), (.62, .36, .06)]
casas = []


def fileira(tipos, ini, frente, giro, passo):
    p = ini
    for t in tipos:
        L_, P = DIM[t]
        c = p + L_ / 2
        rec = P / 2 + (2.6 if t == "casa_c" else 0)
        z = frente - rec if giro == 0 else frente + rec
        i = len(casas)
        casas.append({"t": t, "p": [round(c, 2), CHAO, round(z, 2)], "g": giro, "cor": PAREDE[(i * 5 + 1) % 6], "tinta": TINTA[(i * 3 + 1) % 5], "tom": round(.88 + .2 * float(rng.random()), 3)})
        p += L_ + passo


fileira(["casa_e", "casa_a", "casa_b", "casa_d", "casa_c", "casa_a", "casa_e"], -290, -12.6, S, 5.2)
fileira(["casa_b", "casa_a"], -289, .8, N, 2.6)
fileira(["casa_e"], -199, .8, N, 2.6)
ESTX = -236.0
BORDA = 40 - 1.72   # borda da plataforma
pecas = [["vale_estacao", ESTX, CHAO - .02, BORDA - 5.2 - 4.5 + .03, S], ["vale_plataforma", ESTX, CHAO - .02, BORDA, S], ["vale_passarela", -276, CHAO, 39.5, S],
         ["vale_tunel", -196, CHAO + .18, 40, O], ["vale_tunel", -412, CHAO + .18, -50, L], ["vale_tunel_velho", -366, CHAO, -88, L],
         ["vale_oficina", -388, CHAO + .2, 54, L], ["vale_caixa", -338.5, CHAO - .02, 36.0, S], ["vale_pontilhao", -320, CHAO - .10, -6, S],
         ["vale_sinal", -199.5, CHAO, 43.4, L], ["vale_sinal", -283, CHAO, 36.4, L], ["vale_sinal", -372, CHAO, 24, 160], ["vale_cruz", -350.6, CHAO, 36.4, N], ["vale_cruz", -343.2, CHAO, 47.6, S],
         ["vale_bagagem", ESTX + 11, CHAO + .93, BORDA - 2.1, 12], ["vale_bagagem", ESTX - 13.4, CHAO + .93, BORDA - 1.9, 170], ["vale_bagagem", -368.5, CHAO, 47.8, 60]]
for i in range(5):
    pecas.append(["vale_viaduto", -284.5 - 10 * i, 6.80, 40, S])
# vagões no desvio e tênder na oficina: [peça, x, z, giro, cor]
VINHO, OCRE, VERDE = (.33, .045, .035), (.42, .22, .07), (.06, .17, .12)
parados = [["vale_vagao_carga", -227, 45, 90, OCRE], ["vale_vagao_toras", -236.4, 45, 90, OCRE], ["vale_vagao_carga", -245.8, 45, 90, VERDE], ["vale_tender", -381, 54, 90, VINHO]]

# ---------------------------------------------------------------- mapa de materiais
gx, gz = np.meshgrid(X0 + (np.arange(W) + .5) / PX, Z0 + (np.arange(H) + .5) / PX)
borda = fbm(gx, gz, 3.0, 3, 60) - .5
alt = altura(gx, gz)


def segmento(a, b):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    t = np.clip(((gx - a[0]) * d[0] + (gz - a[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(gx - a[0] - t * d[0], gz - a[1] - t * d[1])


occ = np.zeros((H, W), bool)


def ocupa(cx, cz, l, p, giro):
    if giro in (90, -90):
        l, p = p, l
    return (np.abs(gx - cx) < l / 2) & (np.abs(gz - cz) < p / 2)


for c in casas:
    l, p = DIM[c["t"]]
    occ |= ocupa(c["p"][0], c["p"][2], l, p, c["g"])
occ |= ocupa(ESTX, pecas[0][3], 26.4, 9.2, 0) | ocupa(ESTX, BORDA - 2.6, 56, 5.4, 0) | ocupa(-388, 54, 30.6, 14.6, 0) | ocupa(-338.5, 36, 3.9, 3.9, 0)
dist_casa = ndi.distance_transform_edt(~occ) / PX
dist_via = np.minimum.reduce([segmento(a, b) for p in (LINHA, DESVIO, RAMAL) for a, b in zip(p, p[1:])])
no_corrego = np.abs(gx - corrego(gz))
RUAS = [([(-158, -7.9), (-184, -6), (-298, -6)], 6.5)]
pedra, laje, terra, areia = (np.zeros((H, W)) for _ in range(4))
for pts, w in RUAS:
    for a, b in zip(pts, pts[1:]):
        r = segmento(a, b)
        laje = np.maximum(laje, suave(w / 2 + 2.25, w / 2 + 2.05, r + borda * .12) * suave(-186, -188, gx))
        pedra = np.maximum(pedra, suave(w / 2 + .12, w / 2 - .12, r + borda * .35))
largo = (np.abs(gx - ESTX) < 25) & (gz > -1) & (gz < 23.8)
cant = np.zeros_like(largo)
for sx in (-1, 1):
    cant |= (np.abs(gx - ESTX - sx * 14) < 7.2) & (np.abs(gz - 10.5) < 6.0)
cant_s = ndi.gaussian_filter(cant.astype(float), 1.0)
laje = np.where(largo, 1 - cant_s, laje)
q = fbm(gx, gz, 14, 4, 80)
patio = np.maximum(suave(17, 10, segmento((-352, 52), (-405, 54))), suave(9, 5, dist_via))
trilha = np.maximum.reduce([suave(3.4, 1.9, segmento(a, b) + borda * 2.4) for a, b in (((-343, -6), (-347, 10)), ((-347, 10), (-347, 47)), ((-343, -6), (-352, -30)), ((-352, -30), (-353, -82)), ((-353, -82), (-366, -88)), ((-400, -88), (-414, -86)),
                                                                                         ((-347, 47), (-370, 46)), ((-276, 30), (-262, 20)), ((-226, 44), (-226, 74)), ((-226, 74), (-262, 86)))])
terra = np.maximum.reduce([patio * (.35 + .8 * q), trilha * .95, suave(1.3, .3, dist_casa + borda) * .85])
areia = suave(6.8, 3.8, no_corrego + borda * 3) * suave(3.2, 1.2, alt) * suave(150, 120, gz) * suave(-146, -138, gz)
m_, w_ = rio(gx)
areia = np.maximum(areia, suave(w_ + 7 + borda * 5, w_ + 2, np.abs(gz - m_)))
laje *= 1 - pedra
terra = np.clip(terra, 0, 1) * (1 - np.maximum(pedra, laje))
areia *= 1 - np.maximum(pedra, laje)
terra *= 1 - areia
mapa = np.dstack([pedra, laje, terra, areia])
Image.fromarray((np.clip(mapa, 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(f"{TEX}/vale_mapa.webp", lossless=True, exact=True, method=6)

# ---------------------------------------------------------------- vegetação
arv, longe = [], []
ordem = ["arvore_a", "arvore_b", "ipe", "palmeira_b", "araucaria", "araucaria_b"]


def amostra(m, x, z):
    i, j = int((z - Z0) * PX), int((x - X0) * PX)
    return m[min(max(i, 0), H - 1), min(max(j, 0), W - 1)]


def planta(t, x, z, esc=1.0, y=None):
    arv.append([t, round(float(x), 2), round(float(altura(x, z) if y is None else y), 2), round(float(z), 2), round(float(rng.uniform(0, 6.28)), 2), round(float(esc), 2)])


ocupado = []
for sx in (-1, 1):  # canteiros do largo
    for dx, dz, t, s in ((10, 8, "araucaria_b", .95), (17.4, 12.6, "ipe", .9), (17.5, 7.4, "arbusto_flor", 1.1), (12.5, 14.2, "arbusto_flor", 1.0), (9.2, 13.6, "arbusto", .9)):
        planta(t, ESTX + sx * dx, dz, s, CHAO)
        ocupado.append((ESTX + sx * dx, dz))
dist_rua = ndi.distance_transform_edt((pedra < .5) & (laje < .5) & (trilha < .5)) / PX
CLAREIRAS = [(-250, -62, 26, 17), (-276, 92, 26, 13), (-205, -58, 15, 20), (-316, 62, 16, 14), (-404, 2, 16, 26), (-411, 40, 9, 12)]  # campos abertos: x, z, raios


def pode(x, z, entre):
    if -346 < x < -294 and abs(z + 6) < 8.5:  # pontilhão
        return False
    return amostra(dist_casa, x, z) > 5 and amostra(dist_rua, x, z) > 3.4 and amostra(dist_via, x, z) > 6.5 and abs(x - corrego(z)) > 8 and all((x - a) ** 2 + (z - b) ** 2 > entre ** 2 for a, b in ocupado[-240:])


def no_portal(x, z):  # frente e alto das bocas de túnel ficam livres
    return any(abs(z - bz) < w + 8 and -26 < (x - bx) * s < 5 for bx, bz, s, w in TUNEIS)


n = 0
for _ in range(40000):
    x, z = rng.uniform(-470, -161), rng.uniform(-134, 158)
    if any(((x - a) / c) ** 2 + ((z - b) / d) ** 2 < 1 for a, b, c, d in CLAREIRAS) or no_portal(x, z) or ruido(x, z, 30, 90) < .30 or not pode(x, z, 5.4):
        continue
    if x > -300 and -40 < z < 24 and rng.random() < .75:
        continue
    mm, ww = rio(x)
    if abs(z - mm) < ww + 6:
        continue
    sul = z > 58 or x < -400
    t = str(rng.choice(["araucaria", "araucaria_b", "arvore_a", "arvore_b", "ipe"], p=[.40, .20, .20, .17, .03] if sul else [.26, .20, .26, .22, .06]))
    e = rng.uniform(.8, 1.15) if "arauc" in t else rng.uniform(.8, 1.3)
    ocupado.append((x, z))
    if x < -430 or z > 122 or z < -128:
        longe.append([ordem.index(t), round(x, 1), round(float(altura(x, z)) - .3, 1), round(z, 1), round(e, 2)])
    else:
        planta(t, x, z, e)
    n += 1
    if n > 620:
        break
for _ in range(1400):  # moitas nas margens do córrego e nos barrancos
    x, z = rng.uniform(-424, -165), rng.uniform(-118, 118)
    r = abs(x - corrego(z))
    if not (6.5 < r < 25 and rng.random() < .5 or rng.random() < .05) or not (amostra(dist_casa, x, z) > 2 and amostra(dist_rua, x, z) > 2 and amostra(dist_via, x, z) > 4) or altura(x, z) < -.3 or no_portal(x, z):
        continue
    planta(str(rng.choice(["arbusto", "arbusto_flor"], p=[.75, .25])), x, z, rng.uniform(.7, 1.3))
    if len(arv) > 780:
        break
# nenhuma árvore no caminho da corrida: folga de 4,2 m em volta da linha que entra e sai de cada arco
ARCOS = [[-276, 9.3, 44.3, 1.8, 1, 0], [-232, 13.5, 46, 1.9], [-213, 16.5, 61, 1.9], [-289, 12.5, 73, 1.9], [-304.5, 2.5, 40, 1.9, 0, -1], [-316.2, 2.2, -6, 1.9, 0, -1], [-333, 11, -52, 1.9],
         [-366, 9.2, -88, 1.65, -1, 0], [-400, 9.2, -88, 1.65, -1, 0], [-411, 21, -62, 1.9], [-407, 17, -4, 1.9], [-404.5, 10.7, 54, 1.8, 1, 0], [-371.5, 10.7, 54, 1.8, 1, 0], [-335, 13, 52, 1.9]]
_chao = [np.array([a[0], a[2]], float) for a in ARCOS]
PERCURSO = []
for i, a in enumerate(ARCOS):
    v = [(_chao[k + 1] - _chao[k]) / np.linalg.norm(_chao[k + 1] - _chao[k]) for k in (i - 1, i) if 0 <= k < len(ARCOS) - 1]
    n_ = np.array(a[4:6], float) if len(a) > 4 else sum(v) / np.linalg.norm(sum(v))
    PERCURSO += [_chao[i] - n_ * 6, _chao[i] + n_ * 2]


def do_percurso(x, z):
    q = np.array([x, z])
    r = 1e9
    for a, b in zip(PERCURSO, PERCURSO[1:]):
        t = np.clip(np.dot(q - a, b - a) / max(np.dot(b - a, b - a), 1e-6), 0, 1)
        r = min(r, np.linalg.norm(q - a - (b - a) * t))
    return r


arv = [a for a in arv if "arbusto" in a[0] or do_percurso(a[1], a[3]) > 4.2]
for _ in range(3000):  # encosta além da área de voo
    x, z = rng.uniform(-478, -432), rng.uniform(-134, 158)
    if any((x - a) ** 2 + (z - b) ** 2 < 36 for a, b in ocupado):
        continue
    ocupado.append((x, z))
    longe.append([int(rng.choice([0, 1, 4, 5])), round(x, 1), round(float(altura(x, z)) - .3, 1), round(z, 1), round(rng.uniform(.9, 1.5), 2)])

# ---------------------------------------------------------------- mobiliário
postes = []


def poste(x, z):
    postes.append(["poste", round(float(x), 2), round(float(altura(x, z)), 2), round(float(z), 2)])


for x in (-190, -206, -222, -250, -266, -282):
    poste(x, -11.0)
for x, z in ((-262, -1.2), (-210, -1.2), (ESTX - 5, 8), (ESTX + 5, 8), (ESTX - 5, 18), (ESTX + 5, 18), (ESTX - 23, 11), (ESTX + 23, 11), (-262, 24.5), (-346, -10.5), (-343, 18), (-352, 62.5), (-368, 45), (-352, -46), (-357, -82), (-226 - 3.4, 60), (-150, -12.6), (-128, -14.6)):
    poste(x, z)
bancos = [[ESTX - 6.1, 11.5, 90], [ESTX + 6.1, 11.5, -90], [ESTX - 6.1, 14.6, 90], [ESTX + 6.1, 14.6, -90], [ESTX - 14, 17.6, 0], [ESTX + 14, 17.6, 0]]
bancos = [[x, z, g, CHAO] for x, z, g in bancos]
cercas = []


def cerca(pts):
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        k = max(1, round(math.hypot(bx - ax, bz - az) / 4))
        g = math.degrees(math.atan2(-(bz - az), bx - ax))
        for i in range(k):
            t = (i + .5) / k
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            cercas.append([round(x, 2), round(float(altura(x, z)), 2), round(z, 2), round(g, 1)])


cerca([(-278, -44), (-222, -44), (-222, -80), (-278, -80), (-278, -56)])
cerca([(-284, 80), (-250, 80), (-250, 104)])
feno = [[round(-250 + rng.uniform(-22, 22), 1), round(-62 + rng.uniform(-13, 13), 1), round(rng.uniform(0, 180))] for _ in range(9)] + [[-286, 92, 30], [-274, 96, 100], [-264, 90, 60]]
feno = [[x, round(float(altura(x, z)), 2), z, g] for x, z, g in feno]
pedras = []
for z in np.arange(-126, 118, 9.5):
    for s in (-1, 1):
        zz = z + rng.uniform(-3, 3)
        if min(abs(zz - 40), abs(zz + 6)) < 6:
            continue
        x = float(corrego(zz)) + s * rng.uniform(4.2, 6.6)
        pedras.append([round(x, 2), round(max(float(altura(x, zz)), AGUA_Y - .5), 2), round(zz, 2), round(rng.uniform(0, 360)), round(rng.uniform(.7, 1.5), 2)])

# ---------------------------------------------------------------- gente: [animação, x, z, giro, escala, y]
gente = []


def olha(x, z, para, pose, y=CHAO):
    gente.append([int(pose), round(x, 2), round(z, 2), round(math.atan2(para[0] - x, para[1] - z) + float(rng.uniform(-.2, .2)), 2), round(float(rng.uniform(.94, 1.06)), 3), round(y, 3)])


def roda(x, z, n, y=CHAO, raio=.62):
    a0 = rng.uniform(0, 6.28)
    for i in range(n):
        a = a0 + 2 * math.pi * i / n + rng.uniform(-.2, .2)
        olha(x + raio * math.sin(a), z + raio * math.cos(a), (x, z), rng.choice([7, 7, 6]), y)


PLAT = CHAO - .02 + .95
for dx in (-25, -22, -18.3, -16, -12, -8.6, -4, -.8, 3, 5.4, 9.2, 14, 17, 20.4, 23):  # à espera do trem
    if rng.random() < .8:
        olha(ESTX + dx, BORDA - rng.uniform(1.1, 1.9), (ESTX + dx + rng.uniform(-3, 5), 40), 6, PLAT)
for dx in (-10.4, -2.2, 7.6, 12.2):
    roda(ESTX + dx, BORDA - 3.8, int(rng.choice([2, 2, 3])), PLAT)
for dx in (-15.4, -6.6, 6.6, 15.4):  # sentados nos bancos da plataforma, de frente para os trilhos
    for s in (-.45, .42):
        if rng.random() < .7:
            gente.append([9, round(ESTX + dx + s, 2), round(BORDA - 4.35 + .52, 2), 0.0, 1.0, PLAT])
for b in bancos:
    g = math.radians(b[2])
    for s in (-.42, .40):
        if rng.random() < .55:
            gente.append([9, round(b[0] + math.sin(g) * .30 + math.cos(g) * s, 2), round(b[1] + math.cos(g) * .30 - math.sin(g) * s, 2), round(g, 3), 1.0, CHAO])
for x, z, n_ in ((ESTX - 3, 4, 3), (ESTX + 2.6, 13, 2), (ESTX + 20, 3, 2), (ESTX - 20.5, 20, 3), (-272, -10.8, 2), (-212, -10.7, 2), (-244, -10.9, 1), (-284, -1.4, 2), (-366, 44.8, 2), (-271, 28.4, 2)):
    roda(x, z, n_)
caminhos = [[[ESTX - 26, BORDA - 2.05], [ESTX + 26, BORDA - 2.05], [ESTX + 26, BORDA - 3.1], [ESTX - 26, BORDA - 3.1]], [[ESTX - 4, 1], [ESTX + 4, 1], [ESTX + 4, 21.6], [ESTX - 4, 21.6]], [[-290, -10.6], [-190, -10.6], [-190, -1.4], [-290, -1.4]]]
caminhos = [[[round(a, 2), round(b, 2), PLAT if k == 0 else CHAO] for a, b in c] for k, c in enumerate(caminhos)]

# ---------------------------------------------------------------- luz do chão: contato, lâmpadas e fundura da água
esc = 2
gx2, gz2 = gx[::esc, ::esc], gz[::esc, ::esc]
ao = 1 - .62 * np.exp(-dist_casa[::esc, ::esc] / 1.15)
for a in arv:
    if "arbusto" in a[0]:
        continue
    R = 2.6 * a[5]
    ao *= 1 - .42 * np.exp(-np.minimum(((gx2 - a[1]) ** 2 + (gz2 - a[3]) ** 2) / R ** 2, 30))
ao *= 1 - .55 * suave(4.2, 2.0, np.abs(gz2 - 40)) * suave(-281, -285, gx2) * suave(-331, -327, gx2)  # sob o viaduto
ao *= 1 - .45 * suave(4.4, 2.2, np.abs(gz2 + 6)) * suave(-297, -300, gx2) * suave(-343, -340, gx2)
for p in parados:
    ao *= 1 - .6 * suave(5.2, 3.8, np.abs(gx2 - p[1])) * suave(2.0, 1.0, np.abs(gz2 - p[2]))
lamp = np.zeros_like(ao)
for t, x, y, z in postes:
    lamp += .95 * 64 / ((gx2 - x) ** 2 + (gz2 - z) ** 2 + 16) ** 1.5
for c in casas:
    l, P = DIM[c["t"]]
    off = P / 2 + (3.0 if c["t"] == "casa_c" else 1.0)
    dz = 1 if c["g"] == 0 else -1
    lamp += .5 * np.exp(-((gx2 - c["p"][0]) ** 2 + (gz2 - c["p"][2] - dz * off) ** 2) / 5.5)
lamp += .8 * np.exp(-((gx2 - ESTX) ** 2 / 30 + (gz2 - 23) ** 2 / 10)) + .7 * np.exp(-((gx2 + 370.5) ** 2 / 12 + (gz2 - 54) ** 2 / 16)) + .7 * np.exp(-((gx2 + 405.5) ** 2 / 12 + (gz2 - 54) ** 2 / 16))
lamp += .55 * suave(33, 26, np.abs(gx2 - ESTX)) * np.exp(-((gz2 - 41.5) / 2.6) ** 2)
sombra = np.ones_like(ao)
for g in gente:
    if g[5] < CHAO + .5:
        sombra *= 1 - .55 * np.exp(-np.minimum(((gx2 - g[1]) ** 2 + (gz2 - g[2]) ** 2) / .075, 30))
fundo = np.clip((AGUA_Y - alt[::esc, ::esc]) / 5.0, 0, 1)
luz = np.dstack([np.clip(ao * np.maximum(sombra, .3), 0, 1), np.sqrt(np.clip(lamp / 1.4, 0, 1)), fundo])
Image.fromarray((luz * 255 + .5).astype("uint8")).save(f"{TEX}/vale_luz.webp", quality=93, method=6)

# ---------------------------------------------------------------- capim
BL = 16
coberto = np.maximum.reduce([pedra, laje, areia * .9, terra * 1.05, suave(3.0, 2.2, dist_via) * 1.0])
blocos, dados, total = [], bytearray(), 0
for bz in range(-136, 136, BL):
    for bx in range(-448, -160, BL):
        k = int(BL * BL * 3.0)
        x, z = bx + rng.random(k) * BL, bz + rng.random(k) * BL
        i, j = ((z - Z0) * PX).astype(int), ((x - X0) * PX).astype(int)
        ok = (rng.random(k) > coberto[i, j] * 1.5) & (dist_casa[i, j] > .35)
        x, z = x[ok], z[ok]
        y = altura(x, z)
        ok = y > AGUA_Y + .9
        for tx, tz, s, w in TUNEIS:
            ok &= ~((np.abs(z - tz) < w + 5) & ((x - tx) * s > -.6) & ((x - tx) * s < 3))
        x, z, y = x[ok], z[ok], y[ok]
        if len(x) < 6:
            continue
        vico = np.clip(.55 + .6 * ruido(x, z, 9, 33) + rng.uniform(-.15, .2, len(x)), .4, 1.4)
        blocos.append([bx, bz, total, len(x)])
        a = np.stack([(x - bx) / BL * 65535, (z - bz) / BL * 65535, (y + 10) / 60 * 65535, np.floor(rng.random(len(x)) * 255) * 256 + np.clip(vico * 160, 0, 255)], 1)
        dados += np.clip(a, 0, 65535).astype("<u2").tobytes()
        total += len(x)
open(f"{SAIDA}/vale_capim.bin", "wb").write(dados)

vale = {"area": list(VALE), "chao": CHAO, "trilho": TRILHO, "pecas": pecas, "parados": parados, "linha": np.round(LINHA, 3).tolist(), "estacao": ESTX, "bocas": [-196, -412], "dormentes": dormentes, "casas": casas, "arvores": arv, "longe": longe,
        "postes": postes, "bancos": bancos, "cercas": cercas, "feno": feno, "pedras": pedras, "gente": gente, "caminhos": caminhos, "capim": blocos, "arcos": ARCOS, "decolagem": [ESTX, CHAO + 4.2, 4, 180]}
json.dump(vale, open(f"{SAIDA}/vale.json", "w"), separators=(",", ":"), default=float)
print(f"  Vale: {len(casas)} casas, {len(arv)} plantas, {len(longe)} ao longe, {len(postes)} postes, {len(gente)} pessoas, {len(dormentes)} dormentes, {total} tufos", flush=True)

# ---------------------------------------------------------------- minimapa e conferência
v = np.array([(.13, .19, .15), (.40, .42, .46), (.30, .32, .36), (.17, .20, .16), (.38, .36, .28)])
mm = v[0] * np.ones((H, W, 3))
gy_, gx_ = np.gradient(alt, 1 / PX)
mm *= (1 + np.clip((gx_ + gy_) * .35, -.35, .45))[..., None]
for k in range(4):
    mm = mm * (1 - mapa[..., k:k + 1]) + v[k + 1] * mapa[..., k:k + 1]
mm[alt < AGUA_Y] = (.07, .20, .30)
tun = ((gx > -196) | (gx < -412) | False)
mm[(dist_via < 1.5) & ~tun] = (.60, .52, .40)
mm[occ] = (.78, .74, .66)
mm[(np.abs(gx + 320) < 23) & (np.abs(gz + 6) < 3.2)] = (.55, .45, .32)
mm[(np.abs(gx + 304.5) < 25) & (np.abs(gz - 40) < 2.6) & (np.abs(gz - 40) > 1.5)] = (.62, .60, .55)
for a in arv:
    if "arbusto" not in a[0]:
        i, j, r = int((a[3] - Z0) * PX), int((a[1] - X0) * PX), int(8 * a[5])
        yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
        s_ = np.s_[max(i - r, 0):i + r + 1, max(j - r, 0):j + r + 1]
        d_ = (xx ** 2 + yy ** 2 <= r * r)[max(r - i, 0):, max(r - j, 0):][:mm[s_].shape[0], :mm[s_].shape[1]]
        mm[s_][d_] = (.08, .21, .16) if "arauc" in a[0] else (.10, .25, .15) if a[0] != "ipe" else (.60, .48, .12)
# um mapa só para o painel de voo e para a tela Mapa: Vila, Festival e Neon (de mundo.py) à direita, o Vale e a serra à esquerda
geral = Image.new("RGB", (1920, 1280))
ex, ez = np.meshgrid(-480 + (np.arange(320) + .5), -480 + (np.arange(280) + .5))
h0 = altura(ex, ez)
a0, a1 = np.gradient(h0)
ser = np.clip(v[0] * (1 + np.clip((a0 + a1) * .30, -.35, .45))[..., None], 0, 1)
ser[h0 < AGUA_Y] = (.07, .20, .30)
geral.paste(Image.fromarray((ser * 255).astype("uint8")).resize((640, 560), Image.BICUBIC), (0, 0))
geral.paste(Image.fromarray((np.clip(mm, 0, 1) * 255).astype("uint8")).resize((W // 2, H // 2), Image.LANCZOS), (0, 560))
geral.paste(Image.open(f"{TEX}/minimapa.webp").convert("RGB"), (640, 0))
geral.save(f"{TEX}/mapa_geral.webp", quality=88, method=6)
if "--mapa" in sys.argv:
    b = mm.copy()
    for g in gente:
        i, j = int((g[2] - Z0) * PX), int((g[1] - X0) * PX)
        b[i - 2:i + 2, j - 2:j + 2] = (1, 1, 1)
    for t, x, y, z in postes:
        i, j = int((z - Z0) * PX), int((x - X0) * PX)
        b[i - 3:i + 3, j - 3:j + 3] = (1, .8, .2)
    for x, y, z, *_ in ARCOS:
        i, j = int((z - Z0) * PX), int((x - X0) * PX)
        b[i - 8:i + 8, j - 8:j + 8] = (0, .8, 1)
    for x, y, z, g in cercas:
        i, j = int((z - Z0) * PX), int((x - X0) * PX)
        b[i - 3:i + 3, j - 3:j + 3] = (.8, .5, .3)
    Image.fromarray((np.clip(b, 0, 1) ** .7 * 255).astype("uint8")).save(sys.argv[sys.argv.index("--mapa") + 1])
    print("arcos: altura sobre o chão", [round(a[1] - float(altura(a[0], a[2])), 1) for a in ARCOS])
    print("linha", sorted({round(float(altura(*p)), 2) for p, _ in caminha(LINHA, 3) if (-411 < p[0] < -197) and not -330 < p[0] < -279}))
    print("ramal", sorted({round(float(altura(*p)), 2) for p, _ in caminha(RAMAL, 3)}), "desvio", sorted({round(float(altura(*p)), 2) for p, _ in caminha(DESVIO, 3)}))
    print("casas", [(c["t"], round(float(min(altura(c["p"][0] + a, c["p"][2] + b) for a in (-6, 0, 6) for b in (-5, 0, 5))), 2)) for c in casas])
if "--so-mapa" in sys.argv:
    sys.exit()

# ---------------------------------------------------------------- malhas: terreno em 16 pedaços e a via
limpa()
obs = []
for i in range(4):
    for j in range(4):
        obs.append(grade_terreno(f"chao_{i}_{j}", np.linspace(X0 + 80 * j, X0 + 80 * (j + 1), 41), np.linspace(Z0 + 90 * i, Z0 + 90 * (i + 1), 46)))
bpy.ops.object.select_all(action="DESELECT")
for o in obs:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=f"{SAIDA}/vale_chao.glb", use_selection=True, export_format="GLB", export_materials="EXPORT", export_image_format="NONE", export_yup=True, export_animations=False, export_texcoords=False)

limpa()
m = Malha("vale_via")
c1 = m.carta(.1, .1)


def varre(p, perfil, mat, y, topo=False):
    """Estende um perfil [(lado, altura)] ao longo da linha p; lado positivo é a direita de quem anda."""
    d = np.diff(p, axis=0)
    e = d / np.linalg.norm(d, axis=1, keepdims=True)
    t = np.vstack([e[:1], e[:-1] + e[1:], e[-1:]])
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    lado = np.stack([-t[:, 1], t[:, 0]], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(d, axis=1))])
    u = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(perfil, perfil[1:])])])
    for i in range(len(p) - 1):
        k = max(1, math.ceil((s[i + 1] - s[i]) / 24))
        for kk in range(k):
            f0, f1 = kk / k, (kk + 1) / k
            for j in range(len(perfil) - 1):
                q = []
                for f, w in ((f0, j), (f0, j + 1), (f1, j + 1), (f1, j)):
                    c = p[i] * (1 - f) + p[i + 1] * f + (lado[i] * (1 - f) + lado[i + 1] * f) * perfil[w][0]
                    q.append((c[0], -c[1], y + perfil[w][1]))
                s0, s1 = s[i] + (s[i + 1] - s[i]) * f0, s[i] + (s[i + 1] - s[i]) * f1
                uv = [(u[j], s0), (u[j + 1], s0), (u[j + 1], s1), (u[j], s1)]
                n = (Vector(q[1]) - Vector(q[0])).cross(Vector(q[2]) - Vector(q[0]))
                fora = Vector((q[0][0] - (p[i] * (1 - f0) + p[i + 1] * f0)[0], q[0][1] + (p[i] * (1 - f0) + p[i + 1] * f0)[1], 0)) + Vector((0, 0, .6))
                if (n.z < -1e-6) if abs(n.normalized().z) > .2 else n.dot(fora) < 0:
                    q, uv = q[::-1], uv[::-1]
                m.face(q, mat, uv, [(.05, .05)] * 4, c1)


def corta(p, x0, x1):
    return np.array([q for q in p if x0 <= q[0] <= x1])


L1 = np.vstack([[-168, 40], LINHA[1:-1], [-439, -50]])
for k, p in enumerate((L1, DESVIO, RAMAL)):
    leito = p if k < 2 else np.vstack([p[:-1], [-372.4, 54]])
    varre(leito, [(-2.0, -.30), (-1.38, 0), (1.38, 0), (2.0, -.30)], "brita", LEITO - .012 * k)
    if k == 2:
        varre(np.array([[-403.6, 54], [-413, 54]]), [(-2.0, -.30), (-1.38, 0), (1.38, 0), (2.0, -.30)], "brita", LEITO - .012 * k)
    for s in (-.535, .535):
        varre(p, [(s - .062, LEITO - .02), (s - .036, LEITO + .06), (s - .036, TRILHO), (s + .036, TRILHO), (s + .036, LEITO + .06), (s + .062, LEITO - .02)], "trilho", 0)
m.caixa(-413.6, -55.4, 6.5, -413.0, -52.6, 7.9, "tabua_velha")  # para-choque no fim do ramal
for x in (-413.3,):
    m.caixa(x + .28, -55.1, 7.45, x + .36, -52.9, 7.75, "vermelho_trem")
for zc, xc in ((40, -347), (44.4, -347)):  # tábuas da passagem de nível
    for a, b in ((-1.45, -.63), (-.42, .42), (.63, 1.45)):
        m.caixa(xc - 2.3, -(zc + b), 6.75, xc + 2.3, -(zc + a), 6.99, "tabua_velha", "z")
ob = m.objeto(0)
exporta(m, [ob], dados=False)

m = Malha("vale_dormente")  # comprido em X (cruza a via), 12 triângulos
m.caixa(-1.08, -.11, 6.74, 1.08, .11, 6.885, "tabua_velha", "z", gira="x")
ob = m.objeto(0)
exporta(m, [ob], dados=False)
