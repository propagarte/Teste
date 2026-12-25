"""As tomadas do trailer: cenário, câmera e movimento de cada uma. Tempo em segundos dentro da tomada."""
import os
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector
import cena as K, cenarios as C, natureza_hd as N
from cena import P

T = {}


def curva(pts):
    """Curva suave (Catmull-Rom) por pontos (t, x, y, z...) — devolve f(t)."""
    a = np.array(pts, float); ts, v = a[:, 0], a[:, 1:]
    d = np.zeros_like(v)
    for i in range(len(v)):
        i0, i1 = max(i - 1, 0), min(i + 1, len(v) - 1); d[i] = (v[i1] - v[i0]) / max(ts[i1] - ts[i0], 1e-6)

    def f(t):
        i = int(np.clip(np.searchsorted(ts, t) - 1, 0, len(ts) - 2)); h = ts[i + 1] - ts[i]; u = (t - ts[i]) / h
        if u < 0:
            return v[0] + d[0] * (t - ts[0])
        if u > 1:
            return v[-1] + d[-1] * (t - ts[-1])
        return (2 * u ** 3 - 3 * u ** 2 + 1) * v[i] + (u ** 3 - 2 * u ** 2 + u) * h * d[i] + (-2 * u ** 3 + 3 * u ** 2) * v[i + 1] + (u ** 3 - u ** 2) * h * d[i + 1]
    return f


def treme(t, a=.012, s=0):
    """Mão do operador: tremor pequeno e lento."""
    return Vector([a * (math.sin(t * 2.1 + s + k * 1.7) + .5 * math.sin(t * 4.7 + s * 2 + k)) for k in range(3)])


# ------------------------------------------------------------------ VILA DO SOL: a rua colonial no fim da tarde

def monta_vila(T):
    C.abre()
    cam = [P(x, 0, -29) for x in range(-40, 46, 8)]
    col, _ = C.mundo(cam, 130, 260, arvores_hd=60)
    C.longe(col, cam, 150, 700, 2)
    s = C.Solo()
    T["solo"] = s
    C.chao_fino(s, col, -8, 44, 24.6, 33.2, .022)
    C.grama(s, col, cam, 24, 10)
    K.ceu_do_dia("table_mountain_2", 188, 1.0, .9); K.sol(188, 11, 7.0, (1.0, .66, .36), .55)
    T["drone"] = C.Drone("corpo", col, 1, 1.0)


def cam_vila(t, T):
    c = curva([(0, 40, 1.05, -29.6), (1.5, 30, 1.25, -28.8), (3, 19, 1.7, -28.4), (4.5, 7, 2.6, -28.8), (6, -6, 4.2, -29.2)])
    p = c(t); a = c(t + .55)
    return dict(de=P(*p) + treme(t), para=P(a[0], a[1] + .28 + .05 * t, a[2]), lente=26, rola=1.6 * math.sin(t * 1.3))


def anima_vila(t, T):
    d = curva([(0, 36.6, 1.5, -29.4), (1.5, 26.8, 1.75, -28.4), (3, 15.2, 2.15, -28.9), (4.5, 2.2, 3.3, -28.6), (6, -12, 5.6, -29.4)])
    p, q = d(t), d(t + .1)
    T["drone"].pos(C.atitude(P(*p), 90 - 60 * (q[2] - p[2]), -13, 14 * math.sin(t * 1.9)), t, 5200)


T["vila"] = dict(dur=132, passo=5, monta=monta_vila, cam=cam_vila, anima=anima_vila)


# ------------------------------------------------------------------ PORTO AZUL: do mar ao navio, meio-dia

def monta_porto(T):
    C.abre()
    K.Aguas.vento, K.Aguas.forca = 6.0, 1.0
    cam = [P(*p) for p in T.get("perto", [(300, 0, 300), (240, 0, 300), (360, 0, 300), (264, 0, 400), (200, 0, 250)])]
    col, _ = C.mundo(cam, 260, 420, arvores_hd=60)
    C.longe(col, cam, 60, 900, 1)
    K.ceu_do_dia("kloofendal_48d_partly_cloudy", 205, 1.0, 1.15); K.sol(205, 34, 6.2, (1.0, .90, .78), .55)
    T["drone"] = C.Drone("raio", col, 1, 2.1 if "perto" not in T else 1.7)


def cam_porto(t, T):
    c = curva([(0, 262, 2.2, 438), (1.5, 274, 4.5, 418), (3, 290, 12, 392), (4.5, 306, 21, 366), (6, 322, 27, 345)])
    a = curva([(0, 283, 8.5, 380), (1.5, 292, 11, 350), (3, 304, 14, 320), (4.5, 315, 15, 300), (6, 326, 15, 290)])
    return dict(de=P(*c(t)) + treme(t), para=P(*a(t)), lente=25, rola=-3 * math.sin(t * .8))


def anima_porto(t, T):
    p = na_tela(cam_porto(t, T), .10 - .035 * t + .05 * math.sin(t * 1.1), -.055 + .045 * math.sin(t * 1.5 + 1), 4.1 + .5 * math.sin(t * .9))
    T["drone"].pos(C.atitude(p, -28, -14, 10 * math.sin(t * 1.6 + 1)), t, 5200)


T["porto"] = dict(dur=132, passos=[(24, 3), (48, 2), (120, 6)], monta=monta_porto, cam=cam_porto, anima=anima_porto)


# ------------------------------------------------------------------ VALE DOS TRILHOS: o trem a vapor no viaduto

def monta_vale(T):
    C.abre()
    cam = [P(x, 0, z) for x in (-250, -275, -300, -325, -350) for z in (25, 60)]
    trem = [n for n in C.W.nos if "@Node3D@6602/" in n["nome"]]
    ids = {id(n) for n in trem}
    resto = C.W.nos; C.W.nos = [n for n in resto if id(n) not in ids]
    col, _ = C.mundo(cam, 170, 330, arvores_hd=70)
    C.longe(col, cam, 60, 800, 1)
    C.W.nos = resto
    T["pai"] = bpy.data.objects.new("trem", None); col.objects.link(T["pai"]); T["rodas"], T["bielas"] = [], []
    for n in trem:
        if n["shaders"] & C.SHP:
            continue
        for o in C.W.poe(n, col):
            m = o.matrix_world.copy(); g = next((i for i, x in enumerate(EIXOS) if n["malha"] == 299 and abs(n["t"][9] - x) < .1), None)
            if n["malha"] == 300:
                o.pass_index = 6; T["bielas"].append((o, m))
            elif g is not None:
                o.pass_index = 3 + g; T["rodas"].append((o, m))
            else:
                o.parent = T["pai"]; o.matrix_basis = m; o.pass_index = 2
    s = C.Solo("vale_chao", "vale_mapa", tuple(next(C.W.d["materiais"][n["mats"][0]]["p"]["area"] for n in C.W.nos if n["peca"] == "vale_chao")))
    C.grama(s, col, [P(x, 0, z) for x in (-262, -272, -282, -292, -302, -312, -322) for z in (56, 66)], 20, 9, tipos=[("grass_medium_02", f"grass_medium_02_{k}") for k in "bcde"] + [("grass_medium_01", f"grass_medium_01_{k}_LOD0") for k in ("tall_a", "tall_b", "large_a")], escala=(.9, 2.0))
    K.ceu_do_dia("kloppenheim_06", 203, 1.0, 1.0); K.sol(203, 17, 6.4, (1.0, .74, .47), .6)
    T["drone"] = C.Drone("corpo", col, 1, 1.0)


EIXOS = (-221.2, -222.65, -224.1)


def trem_x(t):
    return -46 - 9.0 * t


def anda_rodas(t, T):
    """Rodas motrizes giram e as bielas descrevem o círculo do pino, junto com o trem."""
    a = 9.0 * t / .60
    for o, m in T["rodas"]:
        c = P(EIXOS[o.pass_index - 3], 7.62, 40); o.matrix_world = Matrix.Translation((trem_x(t), 0, 0)) @ Matrix.Translation(c) @ Matrix.Rotation(-a, 4, "Y") @ Matrix.Translation(-c) @ m
    for o, m in T["bielas"]:
        o.matrix_world = Matrix.Translation((trem_x(t) + .25 * (1 - math.cos(a)), 0, -.25 * math.sin(a))) @ m


def cam_vale(t, T):
    t += .9
    c = curva([(0, -276, 7.4, 55), (2, -291, 8.6, 54), (4, -309, 10.6, 53.5), (6, -329, 13, 56)])
    a = curva([(0, -271.2, 9.3, 40), (2, -289.4, 9.4, 40), (4, -307.8, 9.0, 40), (6, -325.8, 8.6, 40)])
    return dict(de=P(*c(t)) + treme(t), para=P(*a(t)), lente=28, rola=2 * math.sin(t))


def na_tela(c, nx, ny, dist):
    """Ponto do mundo que aparece na posição (nx, ny) do quadro (-1 a 1), à distância dada."""
    de, para = Vector(c["de"]), Vector(c["para"]); f = (para - de).normalized(); r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f); k = 18 / c["lente"]
    return de + dist * (f + r * nx * k + u * ny * k)


def anima_vale(t, T):
    T["pai"].matrix_world = Matrix.Translation((trem_x(t + .9), 0, 0)); anda_rodas(t + .9, T)
    p = na_tela(cam_vale(t, T), -.36 + .035 * t + .03 * math.sin(t * 1.3), .10 + .05 * math.sin(t * .9), 3.6 + .5 * math.sin(t * .8))
    T["drone"].pos(C.atitude(p, 90 + 12 * math.sin(t * .7), -12, 9 * math.sin(t * 1.4)), t, 5200)


T["vale"] = dict(dur=132, lista=list(range(12, 133, 6)), inicio=12, monta=monta_vale, cam=cam_vale, anima=anima_vale)


# ------------------------------------------------------------------ DISTRITO NEON: a avenida molhada

def monta_neon(T):
    C.abre()
    K.L.lampada, K.L.neon, K.L.janela = 1.0, 1.0, 1.0
    cam = [P(x, 0, -300) for x in range(200, 330, 15)]
    col, q = C.mundo(cam, T.get("raio", 95), 60)
    K.ceu_do_dia("qwantani_dusk_2", 170, .055, 1.0, 30)
    T["drone"] = C.Drone("corpo", col, 1, 2.3)


def cam_neon(t, T):
    c = curva([(0, 208, 1.1, -297.2), (2, 226, 1.5, -297.6), (4, 246, 2.6, -299.2), (6, 268, 5.5, -300.5)])
    a = curva([(0, 214, 1.6, -297.8), (2, 232, 2.0, -298.6), (4, 252, 3.4, -300), (6, 274, 6.4, -300.4)])
    return dict(de=P(*c(t)) + treme(t), para=P(*a(t)), lente=24, rola=4 * math.sin(t * .9))


def VOO_NEON(t):
    """Posição da nave no espaço do jogo, amarrada ao quadro da câmera."""
    p = na_tela(cam_neon(t, None), -.05 + .03 * t + .07 * math.sin(t * 1.3), -.075 + .03 * math.sin(t * 1.9), 3.5 + .35 * math.sin(t * .9)); return np.array([p[0], p[2], -p[1]])


def anima_neon(t, T):
    T["drone"].pos(C.atitude(P(*(float(q) for q in VOO_NEON(t))), -90, -14, 10 * math.sin(t * 1.3)), t)


T["neon"] = dict(dur=144, passo=6, monta=monta_neon, cam=cam_neon, anima=anima_neon, noite=True, arvore_luz=True, amostras=14)


# ------------------------------------------------------------------ ESTÚDIO: os cinco modelos

def placa(col, nome, p, alvo, lx, ly, cor, forca):
    """Luz de estúdio retangular apontada para o alvo."""
    l = bpy.data.lights.new(nome, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y, l.energy, l.color = lx, ly, forca, cor
    o = bpy.data.objects.new(nome, l); o.location = p; o.rotation_euler = (Vector(p) - Vector(alvo)).to_track_quat("Z", "Y").to_euler(); col.objects.link(o)
    return o


def piso_escuro(col, rug=.12):
    s = K.No("piso_estudio"); pos = s.pos()
    r = s.faixa(s.ruido(pos, 1.3, 8), .3, .7, rug * .6, rug * 1.9)
    m = s.fim(s.pbr(cor=(.012, .012, .014), rug=r, normal=s.relevo(s.ruido(pos, 160.0, 6), .0006, .35)))
    me = bpy.data.meshes.new("piso"); me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m)
    o = bpy.data.objects.new("piso", me); col.objects.link(o)
    return o


ORDEM = ["corpo", "raio", "cometa", "vortice", "flecha"]


def sala_preta():
    w = bpy.data.worlds.new("preto"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.0035, .0045, .007, 1)


def monta_estudio(T):
    """Desfile dos cinco modelos: cada um acende quando a câmera chega, com a parede na cor da pintura."""
    C.abre(); col = C.colecao("estudio"); sala_preta(); piso_escuro(col, .16)
    s = K.No("parede_estudio"); m = s.fim(s.pbr(cor=(.10, .10, .11), rug=.6, normal=s.relevo(s.ruido(s.pos(), 3.0, 8), .02, .3)))
    me = bpy.data.meshes.new("parede"); me.from_pydata([(-2.6, -12, -.1), (-2.6, 16, -.1), (-2.6, 16, 6), (-2.6, -12, 6)], [], [(0, 1, 2, 3)]); me.materials.append(m); col.objects.link(bpy.data.objects.new("parede", me))
    T["ds"] = [C.Drone(q, col, i + 1, 1.0) for i, q in enumerate(ORDEM)]; T["luz"] = []
    for i, q in enumerate(ORDEM):
        y = i * 1.15; l = [placa(col, "topo", (-.15, y + .05, 1.15), (0, y, .32), 1.0, 1.05, (1, .97, .92), 0), placa(col, "tras", (-1.15, y + .85, .62), (0, y, .34), .16, .9, (.55, .75, 1.0), 0), placa(col, "frente", (1.15, y - .95, 1.0), (0, y, .30), .7, .5, (1.0, .84, .66), 0)]
        lz = bpy.data.lights.new("lavada", "SPOT"); lz.spot_size, lz.spot_blend, lz.shadow_soft_size, lz.color, lz.energy = 1.5, 1.0, .1, [x ** 1.6 for x in C.Drone.TINTA[q]], 0
        o = bpy.data.objects.new("lavada", lz); l[1].visible_glossy = False; o.location = (-1.9, y + .32, .03); o.rotation_euler = (Vector((-1.9, y + .32, .03)) - Vector((-2.6, y + .32, .85))).to_track_quat("Z", "Y").to_euler(); col.objects.link(o); T["luz"].append(l + [o])


def anima_estudio(t, T):
    for i, d in enumerate(T["ds"]):
        d.pos(C.atitude((0, i * 1.15, .34 + .018 * math.sin(t * 2.2 + i * 1.4)), 128 + 14 * math.sin(t * .5 + i * .3), 2 * math.sin(t * 1.7 + i), 3 * math.sin(t * 1.3 + i)), t)
        k = min(max((t - (i - 5 / 24)) / .25, 0), 1); k = k * k * (3 - 2 * k)
        for o, e in zip(T["luz"][i], (24, 20, 22, 150)):
            o.data.energy = e * k


def cam_estudio(t, T):
    """Para em cada modelo por um segundo (duas batidas) e chicoteia para o próximo."""
    q = min(max(t, 0), 5.49); i = min(int(q + 4 / 24), 4); d = q - i; w = 4 / 24
    y = i * 1.15 + .16 * (min(d, 1.4) - .45)
    if d < w and i > 0:  # chegada
        a = (i - 1) * 1.15 + .16 * (q - i + 1 - .45); k = (d + w) / (2 * w); k = k * k * (3 - 2 * k); y = a + (y - a) * k
    return dict(de=Vector((.95, y - .16, .48)) + treme(t, .004), para=(0, y - .01, .325), lente=33)


T["estudio"] = dict(dur=132, lista=sorted({0, 3} | {24 * i + d for i in range(1, 5) for d in (-4, -2, 0, 2)} | {24 * i + d for i in range(5) for d in (5, 8, 11, 14, 17)} | set(range(116, 132, 3)) | {132}), monta=monta_estudio, cam=cam_estudio, anima=anima_estudio, noite=True, amostras=24)


def monta_abertura(T):
    """Detalhes do drone no escuro, com uma luz que atravessa a carcaça."""
    C.abre(); col = C.colecao("estudio"); sala_preta(); piso_escuro(col, .2)
    T["d"] = C.Drone("corpo", col, 1, 1.0, giro=False); T["d"].pos(C.atitude((0, 0, .30), 0)); T["d2"] = C.Drone("corpo", col, 1, 1.0); T["d2"].pos(C.atitude((0, 0, .30), 0))
    T["fio"] = placa(col, "fio", (0, -1, .9), (0, 0, .3), .06, 1.4, (.80, .90, 1.0), 9); placa(col, "teto", (-.2, .1, 1.3), (0, 0, .3), .5, 1.1, (.75, .85, 1.0), 6); placa(col, "tras", (0, 1.6, .75), (0, 0, .3), 1.6, .12, (1.0, .45, .16), 13); placa(col, "azul", (-1.5, .2, .5), (0, 0, .3), .12, 1.0, (.25, .5, 1.0), 7)


def anima_abertura(t, T):
    for d, on in ((T["d"], t < 1.75 - 1e-6), (T["d2"], t >= 1.75 - 1e-6)):  # no segundo corte as hélices já giram
        for o in ([d.o] + list(d.o.children_recursive) if hasattr(d, "o") else []):
            o.hide_render = not on
    y = -1.25 + .72 * t; T["fio"].location = (.15, y, .95); T["fio"].rotation_euler = (Vector((.15, y, .95)) - Vector((0, y * .3, .3))).to_track_quat("Z", "Y").to_euler(); T["fio"].data.energy = 16 * min(1, t / .5)


def cam_abertura(t, T):
    if t < 1.75 - 1e-6:  # corte interno: braço e motor, depois o olho da câmera
        k = t / 1.75; return dict(de=(.46 - .10 * k, -.40 + .05 * k, .395 + .02 * k), para=(.17 - .06 * k, -.02 + .10 * k, .325), lente=42)
    k = (t - 1.75) / 1.75; return dict(de=(-.16 + .12 * k, .62 - .06 * k, .285 + .02 * k), para=(.0, .10, .285), lente=44)


T["abertura"] = dict(dur=84, passo=3, corte=[42], monta=monta_abertura, cam=cam_abertura, anima=anima_abertura, noite=True, amostras=32)


# ------------------------------------------------------------------ FESTIVAL AURORA: por cima do público, à noite

CORES_LUZ = [(1.0, .10, .45), (.10, .55, 1.0), (1.0, .50, .08), (.45, .12, 1.0), (.05, .95, .65)]


def feixes(t):
    """Refletores do palco no instante t: [(origem, direção, raio, abertura, alcance, cor)], no espaço do Blender."""
    b = t * 125 / 60; r = []
    for fila, z in ((0, -345.4), (1, -350.4)):
        for i in range(9):
            x = -12.8 + 3.2 * i; az = math.sin(b * .4 + i * .35 + fila) * .75; el = -.42 + .34 * math.cos(b * .4 + i * .35 + fila * 1.5)
            r.append(((x, 13.1, z), (math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)), .16, .040, 60, CORES_LUZ[(i + fila + int(b / 8)) % 5], .9))
    for i in range(9):
        x = -13 + 3.25 * i; az = x * .055 + .35 * math.sin(b * .4 + i * .7); el = .95 + .25 * math.cos(b * .4 + i * .5)
        r.append(((x, 2.0, -345.2), (math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)), .15, .028, 75, CORES_LUZ[(i + 1 + int(b / 8)) % 5], 1.0))
    for l in (-1, 1):
        for i, y in enumerate((4.5, 8.0, 11.5)):
            az = -l * (.35 + .35 * math.sin(b * .5 + i)); el = .12 + .22 * math.sin(b * .7 + i * 1.3)
            r.append(((15.4 * l, y, -345.1), (math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)), .10, .012, 90, CORES_LUZ[(i + int(b / 8)) % 5], 1.5))
    return [(P(*o), P(*d), r0, tg, al, c, k) for o, d, r0, tg, al, c, k in r]


def monta_festival(T):
    C.abre()
    cam = [P(x, 0, z) for x in (-15, 15) for z in (-350, -320, -290)]
    col, _ = C.mundo(cam, 75, 150, tira=("inst_guitarra", "inst_baixo", "inst_microfone", "inst_baqueta"), arvores_hd=40)
    T["n"] = C.plateia(col, [P(0, 0, z) for z in range(-335, -270, 8)], 46)
    C.banda(col, 0.3)
    s = C.Solo(); C.grama(s, col, [P(0, 0, z) for z in (-275, -285, -295, -305)], 14, 6)
    K.ceu_do_dia("kloppenheim_02", 150, .05, 1.0, 30)
    T["spots"] = []
    for i in range(12):
        l = bpy.data.lights.new("spot", "SPOT"); l.spot_size, l.spot_blend, l.shadow_soft_size = .42, .7, .15; o = bpy.data.objects.new("spot", l); col.objects.link(o); T["spots"].append(o)
    for x, z, e, cor, al in ((-9, -334, 5200, (1, .88, .74), (-1, 3, -351)), (9, -334, 5200, (1, .88, .74), (1, 3, -351)), (0, -358.5, 3500, (.55, .68, 1.0), (0, 2, -350))):
        l = bpy.data.lights.new("frente", "SPOT"); l.spot_size, l.spot_blend, l.energy, l.color, l.shadow_soft_size = .75, .6, e, cor, .2
        o = bpy.data.objects.new("frente", l); o.location = P(x, 11.5, z); o.rotation_euler = (P(x, 11.5, z) - P(*al)).to_track_quat("Z", "Y").to_euler(); col.objects.link(o)
    placa(col, "palco_luz", P(0, 9, -343.5), P(0, 1, -318), 26, 5, (.95, .35, .85), 13000); placa(col, "azul", P(-24, 11, -330), P(0, 1, -305), 3, 3, (.15, .45, 1.0), 7000); placa(col, "rosa", P(24, 11, -330), P(0, 1, -305), 3, 3, (1.0, .30, .10), 7000)
    T["publico"] = [(o, o.matrix_world.copy()) for o in col.objects if o.pass_index >= 100]
    T["drone"] = C.Drone("corpo", col, 1, 1.6)


def cam_festival(t, T):
    c = curva([(0, 4.5, 2.7, -295), (2, 3.0, 3.4, -304.5), (4, 1.0, 4.9, -315), (6, -1.5, 7.0, -324)])
    a = curva([(0, 1.5, 5.2, -350), (2, 1.0, 5.6, -350), (4, 0, 6.0, -350), (6, 0, 6.4, -350)])
    return dict(de=P(*c(t)) + treme(t), para=P(*a(t)), lente=26, rola=2.5 * math.sin(t * .8))


def anima_festival(t, T):
    for i, o in enumerate(T["spots"]):
        f = feixes(t)[(i * 2 + 1) % 27]; o.location = f[0]; o.rotation_euler = (-f[1]).to_track_quat("Z", "Y").to_euler(); o.data.color = f[5]; o.data.energy = 5200 if i < 9 else 2500
    for o, m in T["publico"]:
        o.matrix_world = C.pulo(t, o.pass_index) @ m
    K.Telao.atualiza(t * 125 / 60)
    p = na_tela(cam_festival(t, T), -.10 + .05 * t + .03 * math.sin(t * 1.7), .02 + .035 * math.sin(t * 1.3), 3.7 + .5 * math.sin(t))
    T["drone"].pos(C.atitude(p, 10 - 8 * math.sin(t), -13, 9 * math.sin(t * 1.5)), t)


T["festival"] = dict(dur=132, lista=sorted(set(range(0, 121, 6)) | set(range(9, 88, 6))), monta=monta_festival, cam=cam_festival, anima=anima_festival, noite=True, arvore_luz=True, amostras=14)


# ------------------------------------------------------------------ PONTE: por baixo do arco, contra o sol

def monta_ponte(T):
    C.abre(); K.Aguas.vento, K.Aguas.forca = 3.2, .8
    cam = [P(x, 0, -152) for x in (-60, -35, -10, 10, 25)]
    col, _ = C.mundo(cam, 90, 260, arvores_hd=60); C.longe(col, cam, 90, 700, 2)
    s = C.Solo(); C.grama(s, col, [P(x, 0, z) for x in range(-50, 25, 12) for z in (-136, -168)], 14, 9)
    K.ceu_do_dia("table_mountain_2", 184, 1.0, .9); K.sol(184, 9, 7.0, (1.0, .62, .32), .6)
    T["drone"] = C.Drone("cometa", col, 1, 1.5)


def cam_ponte(t, T):
    c = curva([(0, 21, -.35, -151.0), (1, 11, -.55, -151.7), (2, 0, -.5, -152.0), (3, -12, .1, -152.3), (3.6, -19, .9, -152.4)])
    p, q = c(t), c(t + .45)
    return dict(de=P(*p) + treme(t), para=P(q[0], q[1] + .12, q[2]), lente=22, rola=-5 * math.sin(t * 1.7))


def anima_ponte(t, T):
    d = curva([(0, 18.6, -.22, -151.2), (1, 8.5, -.36, -151.9), (2, -2.7, -.22, -152.1), (3, -15.0, .62, -152.5), (3.6, -22.4, 1.7, -152.7)])
    T["drone"].pos(C.atitude(P(*d(t)), 90, -8, 24 * math.sin(t * 1.9 + .6)), t)


T["ponte"] = dict(dur=72, passo=4, monta=monta_ponte, cam=cam_ponte, anima=anima_ponte)


# ------------------------------------------------------------------ PORTO, entre contêineres e guindastes

def monta_porto2(T):
    T["perto"] = [(250, 0, 262), (290, 0, 262), (330, 0, 262), (310, 0, 300)]
    monta_porto(T); col = bpy.data.collections.new("lampadas"); bpy.context.scene.collection.children.link(col)
    for i in range(7):  # luminárias do teto do contêiner-túnel: no jogo elas só brilham, aqui também iluminam
        l = bpy.data.lights.new(f"lamp{i}", "AREA"); l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", 1.1, .16, 34, (1.0, .80, .55)
        o = bpy.data.objects.new(l.name, l); o.location = (303.2 + 3.6 * i, -260.4, 3.24); col.objects.link(o)
    T["drone"].o.matrix_world = Matrix.Translation((0, 0, -500))


def cam_porto2(t, T):
    t = .76 + .85 * t
    c = curva([(0, 268, 2.2, 260.4), (1, 285, 2.35, 260.4), (2, 303, 2.45, 260.4), (3, 322, 2.6, 260.5)])
    p, q = c(t), c(t + .5)
    return dict(de=P(*p) + treme(t, .02), para=P(q[0], q[1] + .1, q[2]), lente=20, rola=5 * math.sin(t * 2.2))


def anima_porto2(t, T):
    t = .76 + .85 * t
    d = curva([(0, 270.3, 2.35, 260.35), (1, 287.4, 2.52, 260.5), (2, 305.5, 2.58, 260.3), (3, 324.6, 2.85, 260.45)])
    T["drone"].pos(C.atitude(P(*d(t)), -90, -20, 18 * math.sin(t * 2.6)), t)


T["porto2"] = dict(dur=60, lista=sorted(set(range(0, 61, 4)) | {22, 26, 29, 30, 31}), monta=monta_porto2, cam=cam_porto2, anima=anima_porto2)


# ------------------------------------------------------------------ CORRIDA: arcos de luz por dentro do navio, ao entardecer

ARCOS = [((357.4, 8.3, 283), (.25, 0, 1)), ((363.5, 8.8, 300.5), (0, 0, 1)), ((363.5, 8.8, 327), (0, 0, 1)), ((357, 9.0, 351), (-.35, 0, 1)), ((345, 10.5, 372), (-.5, .1, 1))]


def monta_corrida(T):
    T["perto"] = [(360, 0, 270), (363, 0, 300), (360, 0, 330), (350, 0, 370), (300, 0, 330)]
    C.abre(); K.Aguas.vento, K.Aguas.forca = 5.5, 1.0
    cam = [P(*p) for p in T["perto"]]; col, _ = C.mundo(cam, 200, 380, arvores_hd=40); C.longe(col, cam, 60, 900, 1)
    K.ceu_do_dia("rocky_ridge", 38, 1.0, .85); K.sol(38, 15, 6.6, (1.0, .66, .38), .6)
    for i, (p, d) in enumerate(ARCOS):
        C.arco_luz(col, P(*p), 2.5 if i not in (1, 2) else 1.8, P(*d), [(.05, .55, 1.0), (1.0, .32, .04)][i % 2], 14)
    T["ds"] = [C.Drone(q, col, i + 1, 1.6) for i, q in enumerate(("raio", "flecha", "cometa"))]


ROTA = curva([(-.6, 352.6, 8.6, 262), (0, 355.4, 8.2, 273), (.55, 357.6, 8.2, 283.5), (1.35, 363.4, 8.7, 300), (2.4, 363.6, 8.8, 327), (3.3, 357.5, 9.1, 350.5), (4.2, 345.2, 10.5, 372), (5, 332, 12, 390)])


def cam_corrida(t, T):
    p, q = ROTA(t - .14), ROTA(t + .36)
    return dict(de=P(p[0], p[1] + .42, p[2]) + treme(t, .02), para=P(q[0], q[1] + .1, q[2]), lente=21, rola=4 * math.sin(t * 1.5))


def anima_corrida(t, T):
    for i, (dt, dx, dy, r) in enumerate(((.0, -.55, .0, 0), (.09, .60, -.25, 1.3), (.20, -.15, .42, 2.4))):
        s = t + dt + .03 * math.sin(t * 1.3 + r); p, q = ROTA(s), ROTA(s + .05); v = Vector((q[0] - p[0], -(q[2] - p[2])))
        ang = math.degrees(math.atan2(-v.x, v.y)); k = .55 if 1.0 < t < 2.7 else 1.0
        T["ds"][i].pos(C.atitude(P(p[0] + dx * k, p[1] + dy, p[2]), ang, -22, 20 * math.sin(t * 2.1 + r)), t)


T["corrida"] = dict(dur=96, lista=sorted(set(range(0, 96, 5)) | {52, 54, 56, 57, 58, 96}), monta=monta_corrida, cam=cam_corrida, anima=anima_corrida)


# ------------------------------------------------------------------ MOEDAS: a praça da igreja

RETA = curva([(0, -21, 1.7, 13.5), (1, -11, 2.0, 11), (2, 1, 2.6, 8.4), (3, 14, 3.2, 5.0), (4, 28, 3.8, 1.5)])


def FILA(t):
    """Fila de moedas em zigue-zague: a nave costura de um lado para o outro e as próximas aparecem no quadro."""
    return RETA(t) + np.array([0, .34 * math.sin(t * 3.4), 1.15 * math.sin(t * 2.5 + .4)])


def monta_moedas(T):
    C.abre()
    cam = [P(x, 0, 6) for x in (-25, -5, 15, 35)]
    col, _ = C.mundo(cam, 95, 240, arvores_hd=60, tira=("neon_carro", "neon_furgao")); C.longe(col, cam, 150, 700, 2)
    import json
    d = json.load(open(f"{K.JOGO}/modelos/mundo.json"))
    T["povo"] = C.Povo(col, d["passeio"], cam, 45, .02, longe_de=0)
    s = C.Solo(); C.grama(s, col, cam, 24, 10); C.chao_fino(s, col, -20, 24, -16, 0, .026, .012)
    K.ceu_do_dia("table_mountain_1" if False else "kloofendal_48d_partly_cloudy", 160, 1.0, .85); K.sol(172, 19, 6.6, (1.0, .74, .46), .55)
    me = C.moeda(); T["moedas"] = []
    for i in range(9):
        o = bpy.data.objects.new("moeda", me); o.pass_index = 10 + i; col.objects.link(o); T["moedas"].append((o, .62 + i * .40))
    T["drone"] = C.Drone("vortice", col, 1, 1.7)


def moeda_m(i, t):
    p = FILA(.62 + i * .40); return Matrix.Translation(P(p[0], p[1] + .06 * math.sin(t * 2 + i), p[2])) @ Matrix.Rotation(t * 2.6 + i * .7, 4, "Z") @ Matrix.Scale(1.05, 4)


def anima_moedas(t, T):
    for i, (o, h) in enumerate(T["moedas"]):
        o.matrix_world = moeda_m(i, t); o.hide_render = t > h
    p, q = FILA(t), FILA(t + .1); T["drone"].pos(C.atitude(P(p[0], p[1] - .05, p[2]), -90 - 12, -12, 12 * math.sin(t * 2)), t)
    T["povo"].anda(t)


def cam_moedas(t, T):
    p, a, b = FILA(t - .29) * .45 + RETA(t - .29) * .55, FILA(t + .12), RETA(t + 1.1); q = a * .5 + b * .5
    return dict(de=P(p[0], p[1] + .62, p[2] + .25) + treme(t, .015), para=P(q[0], q[1] + .16, q[2]), lente=27, rola=3 * math.sin(t * 1.4))


def chaves_moedas():
    """Quadros-chave a cada 5, com um par colado no instante em que cada moeda é apanhada (ela some entre um e outro)."""
    h = [(.62 + i * .40) * 24 for i in range(9)]; s = {0, 84} | {int(x) + d for x in h for d in (0, 1) if int(x) + d < 84}; s = sorted(s); r = set(s)
    for a, b in zip(s, s[1:]):
        n = math.ceil((b - a) / 5); r |= {round(a + (b - a) * k / n) for k in range(1, n)}
    return sorted(r)


T["moedas"] = dict(dur=84, lista=chaves_moedas(), monta=monta_moedas, cam=cam_moedas, anima=anima_moedas)


# ------------------------------------------------------------------ BATALHA: oito drones no cruzamento do Distrito Neon

def monta_batalha(T):
    C.abre()
    cam = [P(290, 0, z) for z in range(-345, -250, 18)] + [P(x, 0, -300) for x in (265, 315)]
    C.mundo(cam, 85, 60); col = C.colecao("naves")
    K.ceu_do_dia("qwantani_dusk_2", 90, .07, 1.0, 30)
    T["ds"] = [C.Drone(q, col, i + 1, 4.0) for i, q in enumerate(("corpo", "raio", "cometa", "vortice", "flecha", "raio", "cometa"))]
    T["clarao"] = []
    for i in range(3):
        l = bpy.data.lights.new("clarao", "POINT"); l.shadow_soft_size = .3; o = bpy.data.objects.new("clarao", l); col.objects.link(o); T["clarao"].append(o)


class Rival:
    """Rota de um rival desenhada no quadro da câmera: (instante, x, y, distância)."""
    def __init__(s, *c):
        s.c = curva(c)

    def __call__(s, t):
        x, y, d = (float(q) for q in s.c(t)); p = na_tela(cam_batalha(t, None), x, y, d); return np.array([p[0], p[2], -p[1]])


LUTA = [curva([(0, 291.5, 8.0, -262), (1.5, 289, 9.0, -279), (3, 292, 11.0, -296), (4.5, 288, 13, -314)]),
        Rival((0, -.25, .02, 11), (1.5, .24, .10, 9), (3, -.16, .03, 11), (4.5, .30, .08, 14)), Rival((0, .36, .09, 14), (1.2, -.12, .13, 10), (2.4, .14, .05, 8.5), (4.5, .3, .1, 12)),
        Rival((0, -.50, .18, 18), (1.5, -.32, .04, 12), (3, .30, .11, 10), (4.5, .10, .0, 9)), Rival((0, .10, .22, 20), (1.5, .42, .0, 13), (3, .02, .16, 10), (4.5, -.35, .06, 9)),
        Rival((0, -.10, .05, 22), (1.5, -.46, .13, 15), (3, -.24, .02, 9), (3.6, -.06, .06, 8), (4.5, .1, .1, 9)), Rival((0, .5, .26, 24), (1.5, .20, .24, 17), (3, .45, .02, 12), (4.5, .20, .16, 10))]
# (instante, de quem, em quem, cor)
TIROS = [(.25, 0, 1, 0), (.50, 0, 1, 0), (.85, 5, 2, 1), (1.05, 6, 1, 1), (1.30, 0, 4, 0), (1.55, 3, 5, 1), (1.80, 0, 2, 0), (2.05, 0, 2, 0), (2.30, 4, 3, 1), (2.60, 1, 6, 0), (2.85, 0, 5, 0), (3.10, 0, 5, 0), (3.35, 2, 1, 1), (3.60, 0, 3, 0), (3.90, 5, 4, 1)]
VEL_TIRO = 62.0
COR_TIRO = [(.10, .75, 1.0), (1.0, .28, .06)]
EXPLODE = [(2.32, 2), (3.42, 5)]


def nave_batalha(i, t):
    p, q = LUTA[i](t), LUTA[i](t + .08); v = Vector((q[0] - p[0], -(q[2] - p[2]))); ang = math.degrees(math.atan2(-v.x, v.y)); r, s = LUTA[i](t - .1), LUTA[i](t + .2); g = (s[0] - 2 * p[0] + r[0])
    return P(*p), ang, -16, max(-32, min(32, 60 * g + 14 * math.sin(t * 2 + i)))


def anima_batalha(t, T):
    for i, d in enumerate(T["ds"]):
        p, a, f, r = nave_batalha(i, t); morto = any(j == i and t > h for h, j in EXPLODE)
        d.pos(C.atitude(p if not morto else (0, 0, -900), a, f, r), t)
    ts = sorted(((t - h, a, b, c) for h, a, b, c in TIROS if 0 <= t - h < .16), key=lambda x: x[0]) + [(0, 0, 0, 0)] * 3
    for o, (d, a, b, c) in zip(T["clarao"], ts):
        o.data.energy = 0
        if d > 0:
            o.location = nave_batalha(a, t)[0] + Vector((0, 0, .1)); o.data.color = COR_TIRO[c]; o.data.energy = 900 * (1 - d / .16)
    for h, j in EXPLODE:
        if 0 <= t - h < .5:
            o = T["clarao"][2]; o.location = nave_batalha(j, h)[0]; o.data.color = (1.0, .5, .16); o.data.energy = 9000 * (1 - (t - h) / .5) ** 2


def cam_batalha(t, T):
    p, q = LUTA[0](t - .06), LUTA[0](t + .9); r = LUTA[0](t + .35)
    c = P(p[0] + .7 * math.sin(t * .9), p[1] + 1.35, p[2] + 5.0); a = P((q[0] + r[0]) / 2, (q[1] + r[1]) / 2 + .7, q[2])
    return dict(de=c + treme(t, .03), para=a, lente=24, rola=7 * math.sin(t * 1.25))


T["batalha"] = dict(dur=108, passo=5, monta=monta_batalha, cam=cam_batalha, anima=anima_batalha, noite=True, arvore_luz=True, amostras=12)


# ------------------------------------------------------------------ FINAL: o mar, o farol e o sol

def monta_final(T):
    C.abre(); K.Aguas.vento, K.Aguas.forca = 6.0, 1.0
    cam = [P(*p) for p in ((264, 0, 404), (300, 0, 410), (330, 0, 420))]
    col, _ = C.mundo(cam, 150, 500, arvores_hd=30); C.longe(col, cam, 60, 1100, 1)
    K.ceu_do_dia("kloppenheim_06", 176, 1.0, .80, 9.0); K.sol(176, 6.8, 5.5, (1.0, .52, .24), .7)
    T["ds"] = [C.Drone(q, col, i + 1, 1.75) for i, q in enumerate(ORDEM)]
    c0 = P(325, 0, 418)
    for o in bpy.data.objects:  # morros distantes fora do reflexo: na água rasante eles formavam uma borda reta
        if o.type == "MESH" and o.data.vertices and min((o.matrix_world @ Vector(q) - c0).length for q in o.bound_box) > 160:
            o.visible_glossy = False


def cam_final(t, T):
    c = curva([(0, 338, 2.0, 419), (2, 331, 2.8, 418.5), (4, 325, 3.9, 418), (6, 321, 4.8, 417.6), (8.5, 318, 5.4, 417.2)])
    a = curva([(0, 300, 5.0, 416.5), (3, 296, 7.0, 415.5), (8.5, 290, 9.4, 414.5)])
    return dict(de=P(*c(t)) + treme(t, .015), para=P(*a(t)), lente=27, rola=1.5 * math.sin(t * .6))


def anima_final(t, T):
    """Os cinco modelos passam pela câmera, formam um arco no contraluz e viram de frente."""
    c = cam_final(t, T); vaga = (0, -1, 1, -2, 2); fx, fy, fd = (0, .27, .45), (-.30, -.225, -.325), (5.0, 6.3, 6.6)
    for i, d in enumerate(T["ds"]):
        v = vaga[i]; k = min(max((t - .05 - .13 * i) / 2.3, 0), 1); k = 1 - (1 - k) ** 3; g = min(max((t - 2.1 - .10 * i) / 1.4, 0), 1); g = g * g * g * (g * (6 * g - 15) + 10); la = 1 if v > 0 else -1 if v < 0 else .4
        nx = (la * 1.9) * (1 - k) + (fx[abs(v)] * (1 if v > 0 else -1)) * k; ny = (.55 - .25 * abs(v)) * (1 - k) + fy[abs(v)] * k; ds = 1.6 * (1 - k) + fd[abs(v)] * k
        p = na_tela(c, nx, ny + .010 * math.sin(t * 1.9 + i * 1.7), ds)
        d.pos(C.atitude(p, 90 + 6 * la * (1 - k) - 180 * g * (1 if v <= 0 else -1) - 12 * v * g, -16 * (1 - k) - 15 * g, -26 * la * k * (1 - k) * 2 + 3 * math.sin(t * 1.4 + i)), t)


T["final"] = dict(dur=204, passos=[(96, 4), (204, 9)], monta=monta_final, cam=cam_final, anima=anima_final)

# luz de cinema das naves: potência (W) para uma nave de tamanho 1, da principal e dos contornos
for k, h in dict(vila=dict(key=14, rim=10), ponte=dict(key=16, rim=10), porto=dict(key=18, rim=14), porto2=dict(key=34, rim=34), vale=dict(key=9, rim=12), festival=dict(key=26, rim=40, c1=(1, .25, .6), c2=(.2, .6, 1)),
                 neon=dict(key=44, rim=60, c1=(1, .20, .75), c2=(.15, .75, 1)), corrida=dict(key=10, rim=14, c1=(.3, .6, 1), c2=(1, .5, .2)), moedas=dict(key=8, rim=10), batalha=dict(key=60, rim=70, c1=(1, .25, .55), c2=(.15, .7, 1), n=7), final=dict(key=9, rim=8, n=5)).items():
    T[k]["holo"] = h

# roteiro.json: ordem e duração em quadros. Tudo múltiplo de 12 quadros (meio segundo): os cortes caem na batida de uma música de 120 BPM
import json
for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "roteiro.json"))):
    T[k]["dur"] = v; assert v % 12 == 0
