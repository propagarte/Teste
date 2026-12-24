"""Monta cada cenário do trailer a partir do mundo exportado do jogo."""
import bpy, json, math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
import cena as K, natureza_hd as N

P = K.P
SHP = {"pessoa", "pessoa_cabelo", "pessoa_longe", "pessoa_ponto", "pessoa_sombra", "pessoa_fone", "impostor", "capim", "feixe", "chama", "facho_chao", "vapor", "tiro", "anel", "arco", "helice", "telao", "gaivota", "esteira", "item", "maquina", "folhagem_nada"}
ARV = {"arvore_a", "arvore_b", "ipe", "arbusto", "arbusto_flor", "araucaria", "araucaria_b"}
W = None


def abre():
    global W
    N.solta()
    W = K.Mundo(K.DADOS + "/cena")
    return W


def colecao(nome):
    c = bpy.data.collections.new(nome); bpy.context.scene.collection.children.link(c)
    return c


def dentro(onde, raio):
    """Filtro por distância a uma lista de pontos (em coordenadas do Blender)."""
    q = np.array([[v[0], v[1]] for v in onde])
    return lambda p: ((q[:, 0] - p[0]) ** 2 + (q[:, 1] - p[1]) ** 2).min() < raio * raio


def mundo(caminho, raio=170, raio_arv=320, tira=(), so=None, arvores_hd=70, extra=None):
    """Põe no lugar tudo o que está perto do caminho da câmera. Árvores próximas viram modelos detalhados."""
    col = colecao("mundo"); f = dentro(caminho, raio); fa = dentro(caminho, raio_arv); perto = dentro(caminho, arvores_hd)
    jac = lambda: N.modelo("jacaranda_tree", "jacaranda_tree_LOD1"); ipe = lambda: N.modelo("jacaranda_tree", "jacaranda_tree_LOD1", (1.0, .50, .02, 4.2)); ilh = lambda: N.modelo("island_tree_02", "island_tree_02_LOD1")
    arb = [("searsia_lucida", f"searsia_lucida_{k}_LOD1") for k in "abcd"] + [("shrub_02", f"shrub_02_{k}_LOD0") for k in "abcd"]
    rg = np.random.default_rng(11); conta = {}
    for n in W.nos:
        sh = n["shaders"]; pc = n["peca"]
        if pc in tira or (so and pc not in so) or sh & SHP or pc.startswith(("drone", "capim")) or not n["visivel"]:
            continue
        if pc in ARV:
            for m, c, d in W.instancias(n):
                p = Vector(m[:3, 3]); e = float(np.linalg.norm(m[:3, 2])); r = rg.random(3)
                if not fa(p):
                    continue
                g = r[0] * 6.283
                if pc == "ipe":
                    N.poe(ipe(), col, p, g, e * .40)
                elif pc.startswith("arbusto"):
                    if perto(p):
                        a = arb[int(r[1] * len(arb))]; N.poe(N.modelo(*a), col, p, g, e * (.8 if a[0][0] == "s" and a[0][1] == "e" else 1.0))
                elif pc.startswith("araucaria"):
                    o = bpy.data.objects.new(pc, W.malha(n["malha"], n["mats"])); o.matrix_world = Matrix(m); col.objects.link(o)
                elif r[1] < .5:
                    N.poe(jac(), col, p, g, e * .44)
                else:
                    N.poe(ilh(), col, p - Vector((0, 0, .1)), g, e * 2.1)
            continue
        solo = "chao" in sh or "serra" in sh or "agua" in sh or "chao_neon" in sh
        obs = W.poe(n, col, None if solo else f)
        conta[pc] = conta.get(pc, 0) + len(obs)
    return col, conta


def longe(col, caminho, minimo, maximo, cada=1, escala=.42):
    """Mata das encostas: uma árvore de verdade em cada ponto onde o jogo desenha uma figura plana."""
    pts = []
    for n in W.nos:
        if n["shaders"] & {"impostor"}:
            for m, c, d in W.instancias(n):
                pts.append(m[:3, 3])
    pts = np.array(pts)[::cada]
    q = np.array([[v[0], v[1]] for v in caminho])
    d = np.sqrt(((pts[:, None, :2] - q[None]) ** 2).sum(-1)).min(1)
    pts = pts[(d > minimo) & (d < maximo)]
    ms = [N.modelo("jacaranda_tree", "jacaranda_tree_LOD1")]
    return N.espalha("mata", pts, ms, col, (escala * .7, escala * 1.25), 3), len(pts)


# ------------------------------------------------------------------ chão com relevo de verdade e grama

_mapas = {}


def mapa(nome):
    if nome not in _mapas:
        _mapas[nome] = np.asarray(Image.open(f"{K.JOGO}/texturas/{nome}.webp").convert("RGBA")).astype("f4") / 255
    return _mapas[nome]


def le_mapa(a, u, v):
    h, w = a.shape[:2]
    x = np.clip(u * w - .5, 0, w - 1.001); y = np.clip(v * h - .5, 0, h - 1.001); i, j = x.astype(int), y.astype(int); fx, fy = (x - i)[..., None], (y - j)[..., None]
    return (a[j, i] * (1 - fx) + a[j, i + 1] * fx) * (1 - fy) + (a[j + 1, i] * (1 - fx) + a[j + 1, i + 1] * fx) * fy


def le_rep(a, u, v):
    h, w = a.shape
    x, y = (u % 1) * w - .5, (v % 1) * h - .5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - i, y - j
    i0, i1, j0, j1 = i % w, (i + 1) % w, j % h, (j + 1) % h
    return (a[j0, i0] * (1 - fx) + a[j0, i1] * fx) * (1 - fy) + (a[j1, i0] * (1 - fx) + a[j1, i1] * fx) * fy


class Solo:
    """Altura do terreno e camadas do chão perto de um lugar."""

    def __init__(s, chave="terreno", nome="chao_mapa", area=(-160.0, -480.0, 640.0, 640.0), camadas=(0, 1, 2, 3, 4)):
        s.area, s.camadas, s.m = area, camadas, mapa(nome)
        v, f = [], []
        for n in W.nos:
            if n["peca"] == chave and "chao" in n["shaders"]:
                for (M, _, _) in W.instancias(n)[:1]:
                    for a in W.arrays(n["malha"]):
                        p = a["v"] @ M[:3, :3].T + M[:3, 3]
                        f.append(a["f"] + sum(len(x) for x in v)); v.append(p)
        s.v, s.f = np.concatenate(v), np.concatenate(f)
        s.arv = BVHTree.FromPolygons(s.v.tolist(), s.f.tolist())

    def altura(s, x, y):
        r = s.arv.ray_cast(Vector((x, y, 300)), Vector((0, 0, -1)))
        return r[0].z if r[0] else 0.0

    def alturas(s, x, y, passo=1.0):
        """Interpola a altura numa grade grossa: o terreno do jogo é suave."""
        x0, y0 = x.min() - passo, y.min() - passo; nx, ny = int((x.max() - x0) / passo) + 3, int((y.max() - y0) / passo) + 3
        g = np.array([[s.altura(x0 + i * passo, y0 + j * passo) for i in range(nx)] for j in range(ny)])
        a, b = (x - x0) / passo, (y - y0) / passo; i, j = a.astype(int), b.astype(int); fx, fy = a - i, b - j
        return (g[j, i] * (1 - fx) + g[j, i + 1] * fx) * (1 - fy) + (g[j + 1, i] * (1 - fx) + g[j + 1, i + 1] * fx) * fy

    def pesos(s, x, y):
        a = s.area
        m = le_mapa(s.m, (x - a[0]) / a[2], (-y - a[1]) / a[3])
        return np.concatenate([1 - m.sum(-1, keepdims=True), m], -1)


def chao_fino(solo, col, x0, x1, y0, y1, passo=.02, forca=.030):
    """Malha fina do chão com as pedras saltando de verdade (coordenadas do Blender)."""
    nx, ny = int((x1 - x0) / passo) + 1, int((y1 - y0) / passo) + 1
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    w = solo.pesos(X, Y); h = np.zeros_like(X)
    k = np.argmax(w, -1)
    for i, c in enumerate(solo.camadas):
        q = k == i
        if q.any():
            im = K.imagem(f"res://texturas/{K.CHAO[c]}_orm.webp", False)
            a = np.asarray(Image.open(im.filepath).convert("RGB"))[..., 2].astype("f4") / 255
            a = a[::-1]  # v cresce para cima no Blender
            t = le_rep(a, X[q] / K.METROS[c], Y[q] / K.METROS[c])
            h[q] = (t - a.mean()) * {0: .5, 1: 1.0, 2: .35, 3: .7, 4: .4, 5: .15, 6: .3}[c]
    Z = solo.alturas(X, Y) + h * forca * 2 + .012
    b = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y)); Z -= np.clip(1 - b / .5, 0, 1) * .05
    v = np.stack([X, Y, Z], -1).reshape(-1, 3).astype("f4")
    i = np.arange(nx * ny).reshape(ny, nx); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("chao_fino"); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.astype("i4").ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype="i4"))
    me.polygons.foreach_set("use_smooth", np.ones(len(f), "?")); me.update()
    m = next(W.material(n["mats"][0]) for n in W.nos if "chao" in n["shaders"] and solo_de(n, solo))
    me.materials.append(m); o = bpy.data.objects.new("chao_fino", me); col.objects.link(o)
    return o, len(f)


def solo_de(n, solo):
    p = W.d["materiais"][n["mats"][0]]["p"]
    return abs(p.get("area", [-160.0, -480.0])[0] - solo.area[0]) < 1


def grama(solo, col, caminho, raio=22, por_m2=14, limite=.55, seca=False, nome="grama", tipos=None, escala=(.7, 1.35), semente=2):
    rg = np.random.default_rng(semente); q = np.array([[v[0], v[1]] for v in caminho])
    a, b = q.min(0) - raio, q.max(0) + raio; n = int((b - a).prod() * por_m2)
    p = rg.uniform(a, b, (n, 2)); d = np.concatenate([np.sqrt(((p[i:i + 50000, None] - q[None]) ** 2).sum(-1)).min(1) for i in range(0, n, 50000)])
    p = p[(d < raio) & (rg.random(n) < np.clip(1.25 - d / raio, .15, 1))]
    w = solo.pesos(p[:, 0], p[:, 1])[:, 0]; p = p[w > limite + rg.random(len(p)) * .25]
    if not len(p):
        return 0
    z = solo.alturas(p[:, 0], p[:, 1])
    tipos = tipos or [("grass_medium_01", f"grass_medium_01_{k}_LOD0") for k in ("large_a", "large_b", "large_c", "mid_a", "mid_b", "tall_a", "tall_b")]
    N.espalha(nome, np.stack([p[:, 0], p[:, 1], z - .01], 1), [N.modelo(*t) for t in tipos], col, escala, semente)
    return len(p)


# ------------------------------------------------------------------ drones

CORES = [(.90, .16, .05), (.02, .02, .022), (.78, .80, .82), (.03, .20, .62), (.86, .52, .04), (.30, .05, .42)]


class Drone:
    """Um dos cinco modelos do jogo, com chanfros, pintura e hélices girando em borrão."""
    NOS = dict(corpo="@Node3D@7481/@Node3D@7537/@Node3D@7536", raio="@Node3D@7481/@Node3D@7503/@Node3D@7502", flecha="@Node3D@7481/@Node3D@7514/@Node3D@7513", cometa="@Node3D@7481/@Node3D@7492/@Node3D@7491", vortice="@Node3D@7481/@Node3D@7525/@Node3D@7524")

    def __init__(s, qual, col, idx=1, esc=1.0, giro=True):
        s.o = bpy.data.objects.new(f"drone_{qual}", None); col.objects.link(s.o); s.o.pass_index = 0
        s.helices, s.idx = [], idx
        for n in W.nos:
            if not n["nome"].startswith(s.NOS[qual] + "/") or "helice" in n["shaders"] or n["shaders"] & {"chama"}:
                continue
            for (M, _, _) in W.instancias(n):
                me = W.malha(n["malha"], n["mats"]); ob = bpy.data.objects.new(n["peca"], me); col.objects.link(ob)
                ob.parent = s.o; ob.pass_index = idx
                L = np.array(M); ob.matrix_basis = Matrix(L)
                for p in ("cor_parede", "cor_tinta"):
                    if p in n:
                        ob[p] = [float(x) for x in K.lin(n[p])]
                if n["peca"] == "drone_helice":
                    s.helices.append(ob)
        s.esc = esc

    def pos(s, m, t=0.0, rpm=0):
        s.o.matrix_world = m @ Matrix.Scale(s.esc, 4)
        for i, h in enumerate(s.helices):
            l, r, e = h.matrix_basis.decompose()
            h.matrix_basis = Matrix.LocRotScale(l, Matrix.Rotation(t * rpm / 60 * 6.283 * (1 if i % 2 else -1) + i, 3, "Z").to_quaternion(), e)


def atitude(p, rumo, arfa=0.0, rola=0.0):
    """Matriz de um drone: posição, rumo (graus, 0 = norte/-z do jogo, positivo para a esquerda), arfagem e rolagem."""
    return Matrix.Translation(Vector(p)) @ Matrix.Rotation(math.radians(rumo), 4, "Z") @ Matrix.Rotation(math.radians(arfa), 4, "X") @ Matrix.Rotation(math.radians(rola), 4, "Y")
