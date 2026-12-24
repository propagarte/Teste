"""Relevo comum a todo o mundo: ruído, altura do terreno e malhas. Usado por mundo.py, vale_mapa.py e porto_mapa.py.
Coordenadas do Godot (x leste, z sul, y altura)."""
from comum import *

NEON = (290.0, -300.0, 120.0)  # centro e meia largura do Distrito Neon
VALE = (-480.0, -200.0, 320.0, 360.0)  # área do Vale dos Trilhos no mapa de materiais: x, z, largura, fundo
PORTO = (40.0, 160.0, 420.0, 300.0)  # área do Porto Azul no mapa de materiais
CAIS = 0.9     # piso do porto
PLATO = 6.6    # altura do platô do Vale; os trilhos ficam 40 cm acima
TUNEIS = [     # bocas de túnel: (x da boca, z, sentido em x para dentro do morro, meia largura do furo)
    (-196.0, 40.0, 1, 3.4), (-412.0, -50.0, -1, 3.4), (-366.0, -88.0, -1, 3.0), (-400.0, -88.0, 1, 3.0)]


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
    larg = 13.5 + np.maximum(0, -x - 440) * .30 + np.maximum(0, x - 470) * .05
    return meio, larg


def corrego(z):
    """Eixo do córrego que corta o Vale de sul a norte."""
    return -318 + 15 * np.sin(np.asarray(z, float) / 40)


def _plato(x, z, h):
    """Vale dos Trilhos: platô, garganta do córrego, morros dos túneis e a subida da estrada."""
    p = suave(-124, -178, x) * suave(-134, -110, z) * suave(-520, -450, x)
    h = h + PLATO * p
    for bx, bz, alt, rx, rz in ((-168, 47, 22, 19, 20), (-452, -50, 27, 30, 17), (-383, -90, 15.5, 14, 14)):
        h = h + alt * np.exp(-((x - bx) / rx) ** 2 / 2 - ((z - bz) / rz) ** 2 / 2) * suave(-117, -142, x)
    # os trilhos, a esplanada e a rua pedem chão plano
    plano = np.zeros_like(h)
    for (ax, az), (bx, bz), w0, w1 in TERRAPLENO:
        dx, dz = bx - ax, bz - az
        t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
        plano = np.maximum(plano, suave(w1, w0, np.hypot(x - ax - t * dx, z - az - t * dz)))
    alvo = PLATO * suave(-122, -180, x)
    h = h + (alvo - h) * plano
    for bx, bz, s, w in TUNEIS:  # paredão na boca de cada túnel: o portal de pedra cobre o degrau
        dentro = suave(0.0, 1.6, (x - bx) * s) * suave(w + 9, w + 3, np.abs(z - bz)) * suave(30, 22, (x - bx) * s)
        h = np.maximum(h, h + (np.maximum(h, PLATO + 8.6) - h) * dentro)
    # garganta
    r = np.abs(x - corrego(z)) * (1 + 2.6 * suave(62, 128, z))  # afina até a cachoeira ao sul
    corte = suave(23, 4.5, r) * suave(158, 122, z) * suave(-182, -150, z)
    return h + (np.minimum(h, -2.9) - h) * corte


# trechos nivelados (eixos): trilhos, pátio da estação, rua e oficina: (a, b, raio plano, raio da transição)
TERRAPLENO = [((-197, 40), (-282, 40), 14, 25), ((-262, 22), (-210, 22), 12, 24), ((-328, 40), (-350, 40), 7, 15), ((-350, 40), (-366, 32), 6, 14), ((-366, 32), (-388, -40), 5, 13), ((-388, -40), (-411, -50), 5, 12),
              ((-345, 46), (-408, 54), 12, 23), ((-116, -10), (-134, -10), 4, 12), ((-134, -10), (-184, -6), 5, 13), ((-184, -6), (-294, -6), 14, 27), ((-345, -6), (-352, -30), 5, 14), ((-352, -30), (-352, -88), 5, 13),
              ((-352, -88), (-365, -88), 6, 13), ((-401, -88), (-412, -88), 6, 13), ((-345, -6), (-347, 40), 5, 13)]


# ---------------------------------------------------------------- Porto Azul: costa, cais, molhe e ilhas
COSTA = [(-2100, 1300), (-1000, 880), (-500, 650), (-200, 490), (-40, 400), (60, 336), (104, 298), (128, 276), (149, 264), (150, 262), (222, 262), (222.01, 300), (424, 300), (438, 288), (470, 262), (540, 246), (640, 262), (800, 262), (1200, 300), (2100, 420)]
MOLHE = [(112, 296), (126, 330), (154, 366), (196, 392), (262, 404)]  # do continente até o farol
ESTRADA_P = [((100, 100), 0.0), ((113, 114), .1), ((127, 134), .5), ((137, 160), 1.3), ((143, 190), 1.4), ((147, 218), CAIS), ((153, 232), CAIS), ((160, 236), CAIS), ((226, 236), CAIS)]
MORROS = [(585, 300, 150, 64, 5), (668, 372, 92, 46, 4), (520, 188, 60, 60, 2), (150, 960, 62, 120, 2), (395, 1180, 105, 135, 3), (800, 960, 80, 120, 2), (-160, 1160, 70, 150, 2), (560, 760, 22, 48, 2)]  # x, z, altura, raio, quão abrupto


def costa(x):
    return np.interp(x, [p[0] for p in COSTA], [p[1] for p in COSTA])


def trecho(x, z, a, b):
    """Distância ao segmento a-b e posição (0 a 1) ao longo dele."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz), 0, 1)
    return np.hypot(x - a[0] - t * dx, z - a[1] - t * dz), t


def _porto(x, z, h):
    """Costa sul: praia, cais reto, morros de pedra, ilhas e o molhe do farol."""
    s = costa(x) - z  # metros para dentro da terra
    cais = (x > 149) & (x < 424.5)
    # em volta do porto o terreno é plano; os morros nascem ao norte e o litoral desce até a areia
    dx, dz = np.maximum(np.maximum(146 - x, x - 428), 0), np.maximum(np.maximum(204 - z, z - 300), 0)
    d = np.hypot(dx, dz)
    h = np.where(z > 60, CAIS + (h - CAIS) * suave(0, 60, d) ** 1.4, h)
    r_ = 1e9 * np.ones_like(h)
    alvo = np.zeros_like(h)
    for (a, ya), (b, yb) in zip(ESTRADA_P, ESTRADA_P[1:]):
        r, t = trecho(x, z, a, b)
        alvo = np.where(r < r_, ya + (yb - ya) * t, alvo)
        r_ = np.minimum(r_, r)
    k = suave(22, 5.5, r_) * (z > 96)
    h = h + (alvo - h) * k
    ond = 7 * (ruido(x, z, 42, 71) - .5)
    praia = AGUA_Y + np.maximum(s + ond, 0) * .085 + np.maximum(s + ond - 30, 0) * .15 + np.maximum(s + ond - 46, 0) * .35
    fundo = AGUA_Y - np.minimum(np.maximum(-s - ond, 0) * .085, 7.5)
    natural = np.where(s + ond > 0, np.minimum(h, praia), fundo)
    reto = np.where(s > 1, h, -6.4)
    reto = np.where((x > 220) & (x < 223) & (z > 261.9) & (z < 301), -6.4, reto)
    m = suave(141, 150, x) * suave(434, 424, x)
    h = np.where(cais, reto, np.where(m > 0, natural * (1 - m) + np.where(s > 1, h, -6.4) * m, natural))
    for mx, mz, alt, raio, dureza in MORROS:
        r = np.hypot(x - mx, z - mz) / raio * (1 + .22 * (ruido(x, z, raio * .7, int(mx) % 97) - .5))
        h = np.maximum(h, alt * np.exp(-np.minimum(r, 9.) ** (2 * dureza ** .7)) * (1 + .10 * (ruido(x, z, 60, 13) - .5)) - 9)
    q = 1e9 * np.ones_like(h)
    for a, b in zip(MOLHE, MOLHE[1:]):
        q = np.minimum(q, trecho(x, z, a, b)[0])
    q = np.minimum(q, np.maximum(np.hypot(x - 264, z - 404) - 7.5, 0))
    h = np.maximum(h, 1.55 - np.maximum(q - 2.9, 0) * .62)
    return h


def altura(x, z, porto=True):
    x, z = np.asarray(x, float), np.asarray(z, float)
    dx, dz = np.maximum(np.abs(x) - 116, 0), np.maximum(np.maximum(z - 112, -402 - z), 0)
    ex, ez = np.maximum(np.maximum(100 - x, x - 620), 0), np.maximum(np.maximum(z + 172, -560 - z), 0)  # planície do Distrito Neon e da cidade ao fundo
    vx, vz = np.maximum(np.maximum(x + 116, -414 - x), 0), np.maximum(np.maximum(z - 112, -112 - z), 0)
    d = np.minimum(np.minimum(np.hypot(dx, dz), np.hypot(ex, ez)), np.hypot(vx, vz))
    h = (fbm(x, z, 38, 3, 5) - .5) * .32
    colina = fbm(x, z, 90, 4, 21)
    serra = fbm(x, z, 520, 6, 40, True)
    h = h + suave(0, 75, d) * (2 + 15 * colina) + suave(90, 620, d) * (30 + 210 * serra ** 1.5) * (1 - .35 * suave(1200, 1900, d))
    m, w = rio(x)
    r = np.abs(z - m)
    vale = suave(w * 1.0 + 210, w + 18, r) * np.where(z > m, suave(-380, -520, x) + suave(112, 190, x), 1)  # o vale do rio abre a vista para o poente
    fora = suave(112, 190, np.abs(x))
    h = h * (1 - .985 * vale * fora)
    sul = z > 96
    if porto and np.any(sul):
        c_ = costa(x) - z
        baixo = np.where(sul, h * (1 - suave(420, 60, c_) * .72 * suave(160, 300, z)), h)  # a serra se abaixa para o mar
        h = np.where(sul, _porto(x, z, baixo), h)
    k = suave(330, 190, z)
    h = np.where((x < -116) & (z > m) & (k > 0), h + (_plato(x, z, h) - h) * k, h)
    fundo = -5.0
    marg = suave(w + 4.5, w - 1.5, r)
    h = h * (1 - marg) + fundo * marg
    neon = np.maximum(np.abs(x - NEON[0]), np.abs(z - NEON[1]))
    h = np.where(neon < NEON[2] + 6, np.minimum(h, -.35 + .33 * suave(NEON[2] - 1, NEON[2] + 6, neon)), h)  # o piso do distrito é outro modelo
    for bx, bz in ((128, -438), (462, -424)):  # morros por onde a via elevada entra e sai
        h = h + 25 * np.exp(-((x - bx) ** 2 + (z - bz) ** 2) / 900) * suave(NEON[2] + 2, NEON[2] + 26, neon)
    return h


# ---------------------------------------------------------------- malhas
def grade_terreno(nome, xs, zs, buraco=None, baixa=0.0, raso=-99.0):
    X, Z = np.meshgrid(xs, zs)
    Y = altura(X, Z) - baixa
    e = .5 if len(xs) < 80 and xs[1] - xs[0] < 5 else 6.0
    nx, nz = -(altura(X + e, Z) - altura(X - e, Z)) / (2 * e), -(altura(X, Z + e) - altura(X, Z - e)) / (2 * e)
    N = np.dstack([nx, -nz, np.ones_like(nx)])  # eixos do Blender: (x, -z, y)
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    V = np.stack([X, -Z, Y], -1).reshape(-1, 3)
    a = np.arange(X.size).reshape(X.shape)
    F = np.stack([a[1:, :-1], a[1:, 1:], a[:-1, 1:], a[:-1, :-1]], -1).reshape(-1, 4)
    cx, cz = (X[1:, 1:] + X[:-1, :-1]).ravel() / 2, (Z[1:, 1:] + Z[:-1, :-1]).ravel() / 2
    fica = np.ones(len(cx), bool)
    for b in buraco or []:
        fica &= ~((cx > b[0]) & (cx < b[1]) & (cz > b[2]) & (cz < b[3]))
    if not baixa:  # vão das bocas de túnel
        for bx, bz, s, w in TUNEIS:
            fica &= ~(((cx - bx) * s > -.6) & ((cx - bx) * s < 2.6) & (np.abs(cz - bz) < w - .4))
    if baixa or raso > -99:  # o fundo do mar aberto não se vê: a água é quase opaca
        fica &= Y.ravel()[F].max(1) > (raso if raso > -99 else -6.6)
    F = F[fica]
    me = bpy.data.meshes.new(nome)
    me.from_pydata(V.tolist(), [], F.tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(bpy.data.materials.get(nome.split("_")[0]) or bpy.data.materials.new(nome.split("_")[0]))
    me.normals_split_custom_set_from_vertices(N.reshape(-1, 3).tolist())
    ob = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def linhas(a0, a1, perto0, perto1, passo=22.0, maior=66.0, cresce=1.13):
    """Divisões para a serra: passo curto junto da área de voo e cada vez mais largo para longe."""
    v = list(np.arange(perto0, perto1 + .1, passo))
    for s, fim in ((-1, a0), (1, a1)):
        p, x = passo, v[0] if s < 0 else v[-1]
        while (fim - x) * s > 0:
            p = min(p * cresce, maior)
            x += s * p
            v.append(x)
    return np.array(sorted(v))
