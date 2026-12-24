"""Monta cada cenário do trailer a partir do mundo exportado do jogo."""
import bpy, json, math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
import cena as K, natureza_hd as N, predios, gente as G

P = K.P
SHP = {"pessoa", "pessoa_cabelo", "pessoa_longe", "pessoa_ponto", "pessoa_sombra", "pessoa_fone", "impostor", "capim", "feixe", "chama", "facho_chao", "vapor", "tiro", "anel", "arco", "helice", "gaivota", "esteira", "item", "maquina", "folhagem_nada"}
ARV = {"arvore_a", "arvore_b", "ipe", "arbusto", "arbusto_flor", "araucaria", "araucaria_b"}
W = None


def abre():
    global W
    N.solta(); predios.solta(); G.solta()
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
        if "fachada" in sh:
            predios.poe(W, n, col, f)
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


def disco(r, z):
    """Hélice em alta rotação: um disco quase transparente, mais denso perto do cubo."""
    n = 48; a = np.linspace(0, 6.2832, n, endpoint=False); rs = np.array([.12, .35, .6, .85, 1.0]) * r
    v = np.concatenate([np.stack([q * np.cos(a), q * np.sin(a), np.full(n, z)], 1) for q in rs]); f = []
    for k in range(4):
        for i in range(n):
            j = (i + 1) % n; f.append((k * n + i, (k + 1) * n + i, (k + 1) * n + j)); f.append((k * n + i, (k + 1) * n + j, k * n + j))
    m = bpy.data.materials.get("disco_helice")
    if not m:
        s = K.No("disco_helice"); x = s.sep(s.n("TexCoord").outputs["Object"]); ra = s.mat("SQRT", s.mat("ADD", s.mat("MULTIPLY", x[0], x[0]), s.mat("MULTIPLY", x[1], x[1])))
        an = s.mat("ARCTAN2", x[1], x[0]); faixa = s.mat("ADD", .75, s.mat("MULTIPLY", s.mat("SINE", s.mat("MULTIPLY", an, 2.0)), .45))
        al = s.mat("MULTIPLY", s.faixa(ra, .015, .13, .30, .07, False), faixa)
        m = s.fim(s.mescla(al, s.n("BsdfTransparent").outputs[0], s.pbr(cor=(.05, .05, .055), rug=.35, esp=.6)))
    return K.faz_malha("disco", [dict(v=v.astype("f4"), f=np.array(f))], [m])


class Drone:
    """Um dos cinco modelos do jogo, com chanfros, pintura e hélices girando em borrão."""
    NOS = dict(corpo="@Node3D@7481/@Node3D@7537/@Node3D@7536", raio="@Node3D@7481/@Node3D@7503/@Node3D@7502", flecha="@Node3D@7481/@Node3D@7514/@Node3D@7513", cometa="@Node3D@7481/@Node3D@7492/@Node3D@7491", vortice="@Node3D@7481/@Node3D@7525/@Node3D@7524")

    TINTA = dict(corpo=(1.0, .30, .06), raio=(.06, .36, .95), cometa=(.92, .13, .11), vortice=(.47, .16, .86), flecha=(.96, .64, .06))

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
                        ob[p] = [float(x) for x in K.lin(s.TINTA[qual] if p == "cor_tinta" else n[p])]
                if n["peca"] == "drone_helice":
                    s.helices.append(ob)
        s.esc = esc
        if giro:
            for h in s.helices:
                v = np.empty(len(h.data.vertices) * 3, "f4"); h.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
                r = float(np.hypot(v[:, 0], v[:, 1]).max()); z = float(np.median(v[np.hypot(v[:, 0], v[:, 1]) > r * .5, 2]))
                d = bpy.data.objects.new("disco", disco(r, z)); col.objects.link(d); d.parent = s.o; d.matrix_basis = h.matrix_basis.copy(); d.pass_index = idx
                d.visible_shadow = False; bpy.data.objects.remove(h)
            s.helices = []

    def pos(s, m, t=0.0, rpm=0):
        s.o.matrix_world = m @ Matrix.Scale(s.esc, 4)
        for i, h in enumerate(s.helices):
            l, r, e = h.matrix_basis.decompose()
            h.matrix_basis = Matrix.LocRotScale(l, Matrix.Rotation(t * rpm / 60 * 6.283 * (1 if i % 2 else -1) + i, 3, "Z").to_quaternion(), e)


def atitude(p, rumo, arfa=0.0, rola=0.0):
    """Matriz de um drone: posição, rumo (graus, 0 = norte/-z do jogo, positivo para a esquerda), arfagem e rolagem."""
    return Matrix.Translation(Vector(p)) @ Matrix.Rotation(math.radians(rumo), 4, "Z") @ Matrix.Rotation(math.radians(arfa), 4, "X") @ Matrix.Rotation(math.radians(rola), 4, "Y")


# ------------------------------------------------------------------ o show

GC = np.array(K.C), np.array(K.CI)


def banda(col, t0=0.0):
    """Os cinco músicos com os instrumentos presos aos ossos."""
    l = json.load(open(f"{K.JOGO}/modelos/palco.json"))["pontos"]["artistas"]; T0 = np.eye(4); T0[:3, 3] = (0, 0, -352); obs = []
    cores = dict(voz=((.80, .10, .14), (.05, .05, .06)), guitarra=((.10, .10, .12), (.11, .13, .20)), baixo=((.90, .88, .82), (.18, .24, .36)), bateria=((.08, .09, .11), (.25, .26, .28)), teclado=((.95, .66, .16), (.05, .05, .06)))
    pecas = {}
    for n in W.nos:
        if n["peca"].startswith("inst_"):
            pecas.setdefault(n["peca"], n)
    for nome, p in l.items():
        A = np.array(Matrix.Rotation(p[3], 4, "Y")); A[:3, 3] = p[:3]; A = T0 @ A; f = (t0 * .25 * 2.08) % 1
        o = bpy.data.objects.new(nome, G.malha(nome, 0, f)); o.matrix_world = Matrix(GC[0] @ A @ GC[1]); col.objects.link(o)
        o["cima"] = [min(1.0, x * 1.6) for x in K.lin(cores[nome][0])]; o["baixo"] = [min(1.0, x * 2.2) for x in K.lin(cores[nome][1])]
        d = G.dados(nome); fr = int(f * 48) % 48; obs.append(o)
        for q in d["presos"]:
            B = np.eye(4); B[:3] = d["M"][fr][q["osso"]]; X = np.eye(4); X[:3] = np.array(q["m"]).reshape(3, 4); n = pecas[q["peca"]]
            i = bpy.data.objects.new(q["peca"], W.malha(n["malha"], n["mats"])); i.matrix_world = Matrix(GC[0] @ A @ B @ X @ GC[1]); col.objects.link(i); obs.append(i)
    return obs


def plateia(col, perto, raio, grupos=60, extra=0):
    """O público do festival, em grupos que pulam e balançam com fases diferentes (ids 100 em diante)."""
    d = json.load(open(f"{K.JOGO}/modelos/mundo.json"))["gente"]; rg = np.random.default_rng(8); n = 0; f = dentro(perto, raio); f1 = dentro(perto, 26)
    for a, x, z, ang, e in d:
        p = P(x, 0, z)
        if not f(p):
            continue
        a = int(a) if a in (0, 1, 2, 3, 4, 5) else 5
        G.poe(col, p, ang, e, G.PUBLICO[rg.integers(10)], a, rg.integers(0, 8) / 8, rg, 0 if f1(p) else 1, 100 + int(rg.integers(grupos))); n += 1
    return n


def pulo(t, g, bpm=125):
    """Movimento de um grupo: salto e balanço (matriz afim aplicada à pose parada)."""
    r = np.random.default_rng(g); f, k, b = r.random(), r.uniform(.05, .26) if r.random() < .6 else .02, t * bpm / 60
    m = Matrix.Identity(4); m[2][3] = k * abs(math.sin(math.pi * (b + f * .25))) ; m[0][2] = .035 * math.sin(math.pi * b * .5 + f * 6.28); m[1][2] = .025 * math.sin(math.pi * b + f * 3)
    return m


# ------------------------------------------------------------------ gente, moedas e arcos

class Povo:
    """Pessoas paradas, conversando ou sentadas, com o gesto avançando no tempo."""

    def __init__(s, col, lista, perto, raio, y=0.0, semente=4, longe_de=0.0):
        rg = np.random.default_rng(semente); f = dentro(perto, raio); s.p = []; g = dentro(perto, longe_de) if longe_de else None
        for q in lista:
            a, x, z, ang, e = q[:5]; p = P(x, q[5] if len(q) > 5 else y, z)
            if not f(p) or (g and g(p)):
                continue
            n = G.PUBLICO[rg.integers(10)]; fs = rg.random(); o = G.poe(col, p, ang, e, n, int(a), fs, rg, 0); s.p.append((o, n, int(a), fs))

    def anda(s, t):
        for o, n, a, f in s.p:
            o.data = G.malha(n, a, (f + t * .22) % 1, 0)


def glb(nome, mat=None):
    antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f"{K.JOGO}/modelos/{nome}.glb"); novos = [o for o in bpy.data.objects if o not in antes]
    m = next(o for o in novos if o.type == "MESH"); me = m.data
    for o in novos:
        bpy.data.objects.remove(o)
    if mat:
        me.materials.clear(); me.materials.append(mat); me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), "i4"))
    return me


def ouro():
    """Ouro cunhado: relevos polidos, fundo acetinado e riscos finos de uso."""
    s = K.No("ouro"); pos = s.n("TexCoord").outputs["Object"]; alto = s.faixa(s.mat("ABSOLUTE", s.sep(pos)[1]), .048, .064, 0, 1); r = s.ruido(pos, 5.0, 4)
    rug = s.mat("ADD", s.mixf(alto, .30, .13), s.faixa(r, .35, .75, 0, .10)); cor = s.mix(alto, (.93, .50, .10), (1.0, .70, .24))
    return s.fim(s.pbr(cor=cor, met=1.0, rug=rug, normal=s.relevo(s.ruido(pos, 14.0, 8), .0004, .25), emi=(1.0, .55, .10), forca=.06))


def moeda():
    """A moeda do jogo (mesmo desenho: quatro rotores e o corpo), recunhada em alta definição, com orla de pérolas e serrilha."""
    nr, na = 150, 540; a = np.linspace(0, 2 * np.pi, na, endpoint=False); r = np.concatenate([np.linspace(.0005, .535, nr - 3), [.543, .549, .55]])
    R, A = np.meshgrid(r, a, indexing="ij"); x, y = R * np.cos(A), R * np.sin(A); sv = lambda d, e=.006: np.clip(.5 - d / e, 0, 1) ** 2 * (3 - 2 * np.clip(.5 - d / e, 0, 1))
    h = np.full_like(R, .045); pe = np.round(A / (2 * np.pi) * 60) * 2 * np.pi / 60; h += .010 * np.sqrt(np.clip(1 - ((x - .43 * np.cos(pe)) ** 2 + (y - .43 * np.sin(pe)) ** 2) / .0125 ** 2, 0, 1))
    for k in range(4):
        c, e = np.cos(np.pi / 4 + k * np.pi / 2), np.sin(np.pi / 4 + k * np.pi / 2); u = np.clip(x * c + y * e, .05, .27); d = np.hypot(x - u * c, y - u * e) - .024
        q = np.hypot(x - .27 * c, y - .27 * e); h = np.maximum(h, .045 + .018 * sv(d)); h = np.maximum(h, .045 + .024 * sv(np.abs(q - .100) - .016)); h = np.maximum(h, .045 + .024 * sv(q - .022))
        w = np.arctan2(y - .27 * e, x - .27 * c) + .5 * k; h = np.maximum(h, .045 + .012 * sv(np.maximum(np.abs(np.sin(w)) * q - .012, q - .1)))  # hélice dentro do anel
    b = np.maximum(np.abs(x) * 1.25, np.abs(y)) - .088; h = np.maximum(h, .045 + .032 * sv(b, .02)); h = np.maximum(h, .045 + .042 * np.sqrt(np.clip(1 - (R / .05) ** 2, 0, 1)))
    h = np.maximum(h, .045 + .022 * sv(.476 - R, .012)); h[-3:] = np.array([.062, .056, .050])[:, None]
    esp = 1 - .006 * (.5 + .5 * np.cos(A * 90)) * (R > .5499); x, y = x * esp, y * esp; vs, fs, o = [], [], 0; i = np.arange(nr * na).reshape(nr, na); a_, b_, c_, d_ = i[:-1], i[1:], np.roll(i[1:], -1, 1), np.roll(i[:-1], -1, 1)
    f = np.concatenate([np.stack([a_, b_, c_], -1).reshape(-1, 3), np.stack([a_, c_, d_], -1).reshape(-1, 3)])
    for lado in (1, -1):
        vs.append(np.stack([x * lado, h * lado, y], -1).reshape(-1, 3)); fs.append(f[:, ::-1] + o); o += nr * na
    e0, e1 = i[-1], nr * na + i[-1][(na // 2 - np.arange(na)) % na]; fs.append(np.concatenate([np.stack([e0, e1, np.roll(e1, -1)], -1), np.stack([e0, np.roll(e1, -1), np.roll(e0, -1)], -1)]))
    return K.faz_malha("moeda", [dict(v=np.concatenate(vs).astype("f4"), f=np.concatenate(fs))], [ouro()])


def arco_luz(col, p, r, frente, cor, forca=16.0, t=.055):
    """Arco da corrida: anel de luz com carcaça escura. frente: direção de passagem (Blender)."""
    def toro(R, a, m, n=96, k=14):
        u, v = np.meshgrid(np.linspace(0, 6.2832, n, endpoint=False), np.linspace(0, 6.2832, k, endpoint=False), indexing="ij")
        x = np.stack([(R + a * np.cos(v)) * np.cos(u), (R + a * np.cos(v)) * np.sin(u), a * np.sin(v)], -1).reshape(-1, 3); i = np.arange(n * k).reshape(n, k); a_, b, c, d = i, np.roll(i, -1, 0), np.roll(np.roll(i, -1, 0), -1, 1), np.roll(i, -1, 1)
        f = np.concatenate([np.stack([a_, b, c], -1).reshape(-1, 3), np.stack([a_, c, d], -1).reshape(-1, 3)]); return K.faz_malha("toro", [dict(v=x.astype("f4"), f=f)], [m])
    ch = "luz_arco_%.2f_%.2f_%.2f" % cor; m = bpy.data.materials.get(ch)
    if not m:
        s = K.No(ch); m = s.fim(s.emissao(cor, forca)); m["acende"] = 1
        s = K.No("carcaca"); s.fim(s.pbr(cor=(.02, .02, .022), rug=.35, met=.7))
    c = [m for m in bpy.data.materials if m.name.startswith("carcaca")][0]; q = Vector(frente).to_track_quat("Z", "Y").to_matrix().to_4x4(); obs = []
    for me in (toro(r, t, m), toro(r + t * 1.5, t * 1.25, c)):
        o = bpy.data.objects.new("arco", me); o.matrix_world = Matrix.Translation(Vector(p)) @ q; col.objects.link(o); obs.append(o)
    return obs
