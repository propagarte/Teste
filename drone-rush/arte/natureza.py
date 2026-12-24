"""Vegetação: atlas de folhagem renderizado no Cycles e árvores montadas com cartões.
Uso: python natureza.py [atlas] [plantas] [--previa pasta]"""
import sys
from comum import *

ALBEDO.update({"agulhas": .2, "folhagem": .3, "casca": .2, "capim": .3})
TEX = os.path.join(AQUI, "..", "jogo", "texturas")
# células do atlas (u0, v0) com v para cima; cada uma ocupa metade
CEL = {"folhas": (0, .5), "ipe": (.5, .5), "bougan": (0, 0), "fronde": (.5, 0)}


def atlas(res=2048):
    """Modela raminhos de verdade, renderiza de frente e grava cor+alfa e normal."""
    from PIL import Image
    limpa()
    rng = np.random.default_rng(5)
    sc = bpy.context.scene
    V, F, C = [], [], []

    def lamina(o, d, up, comp, larg, cor, dobra=.25, n=5, ponta=1.0):
        d, up = Vector(d).normalized(), Vector(up)
        lat = d.cross(up).normalized()
        up = lat.cross(d)
        b = len(V)
        for i in range(n + 1):
            t = i / n
            w = larg * math.sin(math.pi * min(1, t ** .8 * .97 + .03)) ** .75 * (1 if t < .5 else (1 - (t - .5) * .35 * ponta))
            c = Vector(o) + d * (comp * t) - up * (dobra * comp * t * t)
            for s in (-1, 0, 1):
                V.append(tuple(c + lat * (s * w / 2) + up * (abs(s) * w * .16)))
        for i in range(n):
            for s in range(2):
                q = b + i * 3 + s
                F.append((q, q + 1, q + 4, q + 3))
                C.append(cor * (1.0 if s else .88))

    def galho(a, b, r, cor):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        l = d.cross(Vector((0, 0, 1))).normalized() * r
        k = len(V)
        V.extend([tuple(a - l), tuple(a + l), tuple(b + l * .6), tuple(b - l * .6)])
        F.append((k, k + 1, k + 2, k + 3))
        C.append(np.array(cor))

    def cel(nome):
        u, v = CEL[nome]
        return Vector((u * 2 - .5, v * 2 - .5, 0))  # centro da célula em unidades de 1

    # ramo de folhas largas
    o = cel("folhas")
    pal = np.array([(.10, .20, .035), (.14, .26, .05), (.075, .155, .03), (.19, .30, .07), (.24, .32, .09)])
    for k in range(17):
        a = 2 * math.pi * k / 17 + rng.uniform(-.2, .2)
        R = rng.uniform(.22, .40)
        ini = o + Vector((0, 0, -.12))
        fim = o + Vector((R * math.cos(a), R * math.sin(a), rng.uniform(-.10, .08)))
        galho(ini, fim, .004, (.12, .09, .05))
        for i in range(12):
            t = .25 + .78 * i / 11
            p = ini.lerp(fim, min(t, 1.0))
            s = 1 if i % 2 else -1
            q = a + s * rng.uniform(.5, 1.15)
            lamina(p, (math.cos(q), math.sin(q), rng.uniform(-.25, .45)), (rng.uniform(-.4, .4), rng.uniform(-.4, .4), 1), rng.uniform(.085, .125), rng.uniform(.036, .052),
                   pal[rng.integers(5)] * rng.uniform(.8, 1.2))
    # ipê-amarelo: bolas de flores, quase sem folhas
    o = cel("ipe")
    pal = np.array([(.86, .56, .02), (.93, .66, .03), (.78, .45, .015), (.95, .74, .10)])
    for k in range(30):
        c = o + Vector((rng.uniform(-.37, .37), rng.uniform(-.37, .37), rng.uniform(-.12, .1)))
        if (c - o).xy.length > .42:
            continue
        galho(o + Vector((0, 0, -.14)), c, .0035, (.16, .12, .09))
        for i in range(34):
            d = Vector(rng.normal(size=3)).normalized()
            d.z = abs(d.z) * .8
            lamina(c + d * .022, d, Vector(rng.normal(size=3)), rng.uniform(.034, .052), rng.uniform(.022, .034), pal[rng.integers(4)] * rng.uniform(.8, 1.08), .5, 3, 0)
    # primavera (bougainvillea)
    o = cel("bougan")
    pal = np.array([(.62, .03, .22), (.74, .06, .30), (.52, .02, .20), (.80, .13, .38)])
    for k in range(24):
        a = rng.uniform(0, 2 * math.pi)
        R = rng.uniform(.05, .40)
        c = o + Vector((R * math.cos(a), R * math.sin(a), rng.uniform(-.1, .08)))
        galho(o + Vector((0, 0, -.14)), c, .003, (.14, .10, .06))
        for i in range(9):
            q = rng.uniform(0, 2 * math.pi)
            lamina(c, (math.cos(q), math.sin(q), rng.uniform(-.2, .4)), (0, 0, 1), rng.uniform(.05, .085), rng.uniform(.03, .04), np.array((.10, .19, .04)) * rng.uniform(.7, 1.3))
        for i in range(24):
            d = Vector(rng.normal(size=3)).normalized()
            d.z = abs(d.z)
            lamina(c + d * .035 + Vector((0, 0, .03)), d, Vector(rng.normal(size=3)), rng.uniform(.028, .042), rng.uniform(.022, .034), pal[rng.integers(4)] * rng.uniform(.8, 1.1), .3, 3, 0)
    # fronde de palmeira, da base (embaixo) à ponta
    o = cel("fronde")
    for i in range(20):
        y0, y1 = -.49 + .97 * i / 20, -.49 + .97 * (i + 1) / 20
        galho(o + Vector((0, y0, 0)), o + Vector((0, y1, 0)), .011 * (1 - i / 21) + .002, (.26, .28, .10))
    for i in range(64):
        t = i / 63
        y = -.44 + .90 * t
        L = .47 * math.sin(math.pi * (.16 + .80 * t)) ** .7
        for s in (-1, 1):
            q = math.radians(18 + 44 * t + rng.uniform(-6, 6))
            lamina(o + Vector((s * .004, y, 0)), (s * math.cos(q), math.sin(q), rng.uniform(-.10, .12)), (0, 0, 1), L * rng.uniform(.9, 1.04), .026,
                   np.array((.13, .215, .05)) * rng.uniform(.75, 1.3) + np.array((.05, .03, 0)) * (rng.random() < .15), .10, 6)
    me = bpy.data.meshes.new("a")
    me.from_pydata(V, [], F)
    ca = me.color_attributes.new("c", "FLOAT_COLOR", "CORNER")
    ca.data.foreach_set("color", np.repeat(np.c_[np.array(C), np.ones(len(C))], 4, 0).astype(np.float32).ravel())
    ob = bpy.data.objects.new("a", me)
    sc.collection.objects.link(ob)
    mt = bpy.data.materials.new("m")
    mt.use_nodes = True
    nt = mt.node_tree
    me.materials.append(mt)
    at = nt.nodes.new("ShaderNodeVertexColor")
    at.layer_name = "c"
    df = nt.nodes.new("ShaderNodeBsdfDiffuse")
    nt.links.new(at.outputs[0], df.inputs[0])
    saida = nt.nodes["Material Output"]
    nt.links.new(df.outputs[0], saida.inputs[0])
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", 2
    cam.location = (0, 0, 5)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine, sc.render.film_transparent = "CYCLES", True
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.cycles.samples, sc.cycles.use_denoising = 20, True
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background") or sc.world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 1, 1, 1), 1
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.color_mode, sc.render.image_settings.file_format = "RGBA", "PNG"
    tmp = os.environ.get("TMPDIR", "/tmp")
    sc.render.filepath = f"{tmp}/folha_cor.png"
    bpy.ops.render.render(write_still=True)
    # normal voltada para a câmera, como emissão
    geo, em = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeEmission")
    mad = nt.nodes.new("ShaderNodeVectorMath")
    mad.operation = "MULTIPLY_ADD"
    mad.inputs[1].default_value = mad.inputs[2].default_value = (.5, .5, .5)
    nt.links.new(geo.outputs["Normal"], mad.inputs[0])
    nt.links.new(mad.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], saida.inputs[0])
    sc.view_settings.view_transform = "Raw"
    sc.cycles.samples, sc.cycles.use_denoising = 8, False
    sc.render.filepath = f"{tmp}/folha_n.png"
    bpy.ops.render.render(write_still=True)
    from scipy.ndimage import distance_transform_edt
    for arq, sai in (("folha_cor", "folhagem_cor"), ("folha_n", "folhagem_normal")):
        a = np.array(Image.open(f"{tmp}/{arq}.png").convert("RGBA"))
        idx = distance_transform_edt(a[..., 3] < 200, return_distances=False, return_indices=True)
        cor = a[..., :3][idx[0], idx[1]]  # sangra a cor para fora do recorte: sem halo nas bordas
        out = np.dstack([cor, a[..., 3]]) if "cor" in sai else cor
        Image.fromarray(out).resize((1024, 1024), Image.LANCZOS).save(f"{TEX}/{sai}.webp", quality=92, method=6, exact=True)
    print("  atlas de folhagem ok", flush=True)


# ------------------------------------------------------------------ plantas

def cartao(m, c, larg, cel, rng, centro, raio, inclina=None, prof=1.0):
    """Cartão curvo com normal esférica (a copa sombreia como volume)."""
    u0, v0 = CEL[cel]
    n = Vector(rng.normal(size=3)).normalized() if inclina is None else inclina
    fora = (Vector(c) - Vector(centro))
    n = (n * .75 + fora.normalized() * .8).normalized()
    u = n.orthogonal().normalized()
    q = rng.uniform(0, 2 * math.pi)
    u = (u * math.cos(q) + n.cross(u) * math.sin(q)).normalized()
    v = n.cross(u)
    pts, uv, nn, cc = [], [], [], []
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        p = Vector(c) + u * (a * larg / 2) + v * (b * larg / 2)
        pts.append(tuple(p))
        uv.append((u0 + .25 + a * .245, v0 + .25 + b * .245))
        e = (p - Vector(centro))
        nn.append(tuple((e.normalized() * .8 + n * .35).normalized()))
        ao = min(1, max(.25, (e.length / raio) ** 1.4)) * (.72 + .28 * min(1, max(0, (e.z / raio + 1) / 1.6)))
        cc.append((ao, min(1, .35 + .65 * e.length / raio), rng_var(c), 1))
    m.face(pts, "folhagem", uv, uv, 0, nn, cc)


def rng_var(c):
    return (math.sin(c[0] * 12.9 + c[1] * 78.2 + c[2] * 37.7) * 43758.5) % 1


def ramo(m, p, d, L, r, prof, rng, pontas, curva=.25, seg=8, filhos=(2, 4), sobe=.12, afina=.66):
    """Galho recursivo; guarda as pontas para receber folhas."""
    p, d = Vector(p), Vector(d).normalized()
    n = 4
    for i in range(n):
        q = p + d * (L / n)
        r1 = r * (1 - (1 - afina) * (i + 1) / n)
        r0 = r * (1 - (1 - afina) * i / n)
        m.tinta = (min(1, .45 + .1 * p.z), 0, 0, 1)
        m.tubo(tuple(p), tuple(q), r0, r1, "casca", max(4, seg))
        p = q
        d = (d + Vector(rng.normal(size=3)) * curva * .35 + Vector((0, 0, sobe))).normalized()
        if prof <= 1 and i >= 1:
            pontas.append(tuple(p))
    if prof == 0:
        pontas.append(tuple(p))
        return
    k = rng.integers(*filhos) if filhos[1] > filhos[0] else filhos[0]
    base = rng.uniform(0, 2 * math.pi)
    o = d.orthogonal().normalized()
    for i in range(k):
        a = base + 2 * math.pi * i / k + rng.uniform(-.4, .4)
        ab = math.radians(rng.uniform(28, 58))
        nd = d * math.cos(ab) + (o * math.cos(a) + d.cross(o) * math.sin(a)) * math.sin(ab)
        ramo(m, p, nd, L * rng.uniform(.62, .85), r * afina * .78, prof - 1, rng, pontas, curva, max(4, seg - 2), filhos, sobe, afina)


def arvore(nome, seed, cel, alt=3.0, L=2.0, r=.22, prof=3, larg=1.7, por_ponta=2, sobe=.10, filhos=(3, 4)):
    m = Malha(nome)
    rng = np.random.default_rng(seed)
    m.carta(1, 1)
    pontas = []
    m.tinta = (.6, 0, 0, 1)
    m.torno([(r * 2.0, -.3), (r * 1.45, .10), (r * 1.12, .5), (r, 1.0)], "casca", 10)
    p = Vector((0, 0, 1.0))
    d = Vector((rng.uniform(-.1, .1), rng.uniform(-.1, .1), 1))
    m.tubo(tuple(p), tuple(p + d * (alt - 1)), r, r * .85, "casca", 10)
    p = p + d * (alt - 1)
    for i in range(filhos[1]):
        a = 2 * math.pi * i / filhos[1] + rng.uniform(-.3, .3)
        ramo(m, p, (math.cos(a) * .85, math.sin(a) * .85, 1), L, r * .55, prof - 1, rng, pontas, sobe=sobe, filhos=filhos)
    P = np.array(pontas)
    c = P.mean(0)
    c[2] = P[:, 2].min() * .4 + P[:, 2].mean() * .6
    R = np.linalg.norm(P - c, axis=1).max() + larg * .3
    for q in pontas:
        for _ in range(por_ponta):
            cartao(m, tuple(np.array(q) + rng.normal(size=3) * larg * .20), larg * rng.uniform(.75, 1.2), cel, rng, tuple(c), R)
    m.pontos["copa"] = [round(float(c[2]), 2), round(float(R), 2)]
    m.pontos["tronco"] = [r * 1.3, alt]
    return m


def palmeira(nome, seed, alt=11.0, n=20, comp=3.6):
    m = Malha(nome)
    rng = np.random.default_rng(seed)
    m.carta(1, 1)
    p = Vector((0, 0, -.3))
    d = Vector((rng.uniform(-.14, .14), rng.uniform(-.14, .14), 1)).normalized()
    k = 16
    for i in range(k):
        q = p + d * (alt / k)
        f = lambda t: .17 + .12 * math.exp(-t * 9) - .05 * t
        m.tinta = (.75, 0, 0, 1)
        m.tubo(tuple(p), tuple(q), f(i / k) * 1.05, f((i + 1) / k) * .96, "casca", 10)
        p = q
        d = (d + Vector((-d.x * .12, -d.y * .12, .03))).normalized()
    topo = p
    u0, v0 = CEL["fronde"]
    for i in range(n):
        a = 2.399 * i
        el = math.radians(78 - 98 * i / n)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        lat = Vector((-math.sin(a), math.cos(a), 0))
        L = comp * rng.uniform(.85, 1.1)
        c, eixo = topo + Vector((0, 0, .1)), []
        for s in range(8):
            eixo.append((c.copy(), d.copy()))
            c = c + d * (L / 7)
            d = (d + Vector((0, 0, -.17 - .10 * s / 7))).normalized()
        for s in range(7):
            (c0, d0), (c1, d1) = eixo[s], eixo[s + 1]
            up0, up1 = lat.cross(d0) * -1, lat.cross(d1) * -1
            if up0.z < 0 and el < 1.2:
                up0, up1 = -up0, -up1
            w = L * .28
            for h in (-1, 1):
                q = [c0, c0 + lat * (h * w) - up0 * w * .38, c1 + lat * (h * w) - up1 * w * .38, c1]
                t0, t1 = s / 7, (s + 1) / 7
                uv = [(u0 + .25, v0 + .005 + .49 * t0), (u0 + .25 + h * .245, v0 + .005 + .49 * t0), (u0 + .25 + h * .245, v0 + .005 + .49 * t1), (u0 + .25, v0 + .005 + .49 * t1)]
                nn = [tuple((up0 + lat * h * .35).normalized())] * 2 + [tuple((up1 + lat * h * .35).normalized())] * 2
                ao = .55 + .45 * t0
                cc = [(ao, t0, .5, 1), (ao, t0 + .1, .5, 1), (ao, t1 + .1, .5, 1), (ao, t1, .5, 1)]
                if h > 0:
                    q, uv, nn, cc = q[::-1], uv[::-1], nn[::-1], cc[::-1]
                m.face([tuple(x) for x in q], "folhagem", uv, uv, 0, nn, cc)
    m.pontos["copa"] = [alt, comp]
    m.pontos["tronco"] = [.28, alt]
    return m


def arbusto(nome, seed, cel, r=.8, n=34, larg=.85, achata=.75):
    m = Malha(nome)
    rng = np.random.default_rng(seed)
    m.carta(1, 1)
    for i in range(n):
        d = Vector(rng.normal(size=3)).normalized()
        d.z = abs(d.z)
        c = d * (r * rng.uniform(.45, .9))
        c.z = c.z * achata + .12
        cartao(m, tuple(c), larg * rng.uniform(.7, 1.15), cel, rng, (0, 0, -.1), r * 1.25)
    return m


def trepadeira(nome, seed, w=3.2, h=1.5, n=52):
    """Primavera caindo de um beiral: plano XZ, encostada em Y=0, frente -Y."""
    m = Malha(nome)
    rng = np.random.default_rng(seed)
    m.carta(1, 1)
    for i in range(n):
        x = rng.uniform(-1, 1)
        q = rng.uniform(0, 1) ** .8 * (1 - .55 * abs(x))
        c = (x * w / 2, -.12 - .38 * rng.random() * (1 - q * .5), -q * h)
        cartao(m, c, rng.uniform(.5, .85), "bougan" if rng.random() < .82 else "folhas", rng, (x * w / 2 * .8, .7, -q * h + .1), 1.3, Vector((rng.uniform(-.5, .5), -1, .3)))
    return m


def capim(nome, seed, n=16, alt=.30, r=.24, seg=3, grossura=1.0):
    m = Malha(nome)
    rng = np.random.default_rng(seed)
    m.carta(1, 1)
    for i in range(n):
        a, q = rng.uniform(0, 2 * math.pi), rng.uniform(0, 1) ** .5 * r
        o = Vector((q * math.cos(a), q * math.sin(a), -.02))
        b = rng.uniform(0, 2 * math.pi)
        d = Vector((math.cos(b), math.sin(b), 0))
        lat = Vector((-d.y, d.x, 0))
        H, w, k = alt * rng.uniform(.6, 1.15), rng.uniform(.010, .017) * grossura, rng.uniform(.25, .8)
        tom = rng.random()
        P = []
        for s in range(seg + 1):
            t = s / seg
            c = o + d * (H * k * t * t) + Vector((0, 0, H * (t - .22 * k * t * t)))
            P.append((c, w * (1 - t) ** .7, t))
        for (c0, w0, t0), (c1, w1, t1) in zip(P, P[1:]):
            pts = [c0 - lat * w0, c0 + lat * w0, c1 + lat * w1, c1 - lat * w1]
            cc = [(t0, t0 * t0, tom, 1)] * 2 + [(t1, t1 * t1, tom, 1)] * 2
            if w1 < 1e-5:
                pts, cc = pts[:3], cc[:3]
            nn = [(0, 0, 1)] * len(pts)
            m.face([tuple(x) for x in pts], "capim", [(0, t0)] * len(pts), [(.5, .5)] * len(pts), 0, nn, cc)
    return m


def impostores(res=512):
    """Renderiza cada árvore de frente (cor com sombra própria e normal) para o fundo do cenário."""
    from PIL import Image
    from scipy.ndimage import distance_transform_edt
    nomes = ["arvore_a", "arvore_b", "ipe", "palmeira_b", "araucaria", "araucaria_b"]
    limpa()
    sc = bpy.context.scene
    obs = []
    for i, n in enumerate(nomes):
        o = PLANTAS[n]().objeto(0)
        o.location = ((i % 3) * 20, 0, (i // 3) * 20)  # mesma ordem das células do atlas: linha de baixo primeiro
        o.rotation_euler.z = .6
        obs.append(o)
    mats = {}
    for nm in ("folhagem", "casca", "agulhas"):
        nt = bpy.data.materials[nm].node_tree
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(f"{TEX}/{nm}_cor.webp")
        df, tr, mx = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        geo, em, mad = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeVectorMath")
        mad.operation = "MULTIPLY_ADD"
        mad.inputs[1].default_value, mad.inputs[2].default_value = (.5, .5, .5), (.5, .5, .5)
        nt.links.new(geo.outputs["Normal"], mad.inputs[0])
        nt.links.new(mad.outputs[0], em.inputs[0])
        nt.links.new(t.outputs[0], df.inputs[0])
        if nm != "casca":
            nt.links.new(t.outputs[1], mx.inputs[0])
        else:
            mx.inputs[0].default_value = 1
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(df.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
        mats[nm] = (nt, em, mx)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", 60  # três células de 20 m na largura, duas na altura
    cam.location, cam.rotation_euler = (20, -60, 19.6), (math.pi / 2, 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    for i, o in enumerate(obs):  # cada árvore ocupa uma célula de 20 m com a base em -0,4 m
        k = 19.0 / max(o.dimensions.z, o.dimensions.x)
        o.scale = (k, k, k)
        ESCALA[nomes[i]] = 20.0 / k
    sc.render.engine, sc.render.film_transparent = "CYCLES", True
    sc.render.resolution_x, sc.render.resolution_y = res * 3, res * 2
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.transparent_max_bounces = 32, True, 64
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background") or sc.world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 1, 1, 1), 1.15
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.color_mode = "RGBA"
    tmp = os.environ.get("TMPDIR", "/tmp")
    for passo, sai in (("cor", "impostor_cor"), ("n", "impostor_normal")):
        if passo == "n":
            for nt, em, mx in mats.values():
                nt.links.new(em.outputs[0], mx.inputs[2])
            sc.view_settings.view_transform = "Raw"
            sc.cycles.use_denoising = False
        sc.render.filepath = f"{tmp}/imp_{passo}.png"
        bpy.ops.render.render(write_still=True)
        a = np.array(Image.open(sc.render.filepath).convert("RGBA"))
        idx = distance_transform_edt(a[..., 3] < 160, return_distances=False, return_indices=True)
        c = a[..., :3][idx[0], idx[1]]
        if passo == "n":  # eixos: direita = X, cima = Z do Blender, frente = -Y
            c = np.dstack([c[..., 0], c[..., 2], 255 - c[..., 1]])
        Image.fromarray(np.dstack([c, a[..., 3]]) if passo == "cor" else c).save(f"{TEX}/{sai}.webp", quality=92, method=6, exact=True)
    json.dump({n: round(ESCALA[n], 2) for n in nomes}, open(f"{SAIDA}/impostores.json", "w"))
    print("  impostores ok", flush=True)


def agulhas(res=512):
    """Tufo de araucária: raminhos cobertos de folhas curtas e duras, vistos de cima. Cor com recorte e normal."""
    from PIL import Image, ImageDraw, ImageFilter
    rng = np.random.default_rng(83)
    R = res * 4
    cor, alfa, nor = Image.new("RGB", (R, R), (40, 62, 28)), Image.new("L", (R, R), 0), Image.new("RGB", (R, R), (128, 128, 255))
    dc, da, dn = ImageDraw.Draw(cor), ImageDraw.Draw(alfa), ImageDraw.Draw(nor)
    ramos = []
    for k in range(15):
        a = 2 * math.pi * k / 15 + rng.uniform(-.14, .14)
        ramos.append((a, rng.uniform(.36, .485) * R, rng.uniform(-.5, .5)))
    for a, comp, curva in sorted(ramos, key=lambda q: -q[1]):
        n = int(comp / R * 330)
        for i in range(n):
            t = i / n
            b = a + curva * t * .45
            x, y = R / 2 + math.cos(b) * comp * t, R / 2 + math.sin(b) * comp * t
            for lado in (-1, 1):
                g = b + lado * rng.uniform(.5, 1.15)
                L = R * .040 * (1 - .45 * t) * rng.uniform(.75, 1.2)
                x1, y1 = x + math.cos(g) * L, y + math.sin(g) * L
                tom = (.42 + .58 * t) * rng.uniform(.75, 1.2)
                c = tuple(int(min(255, q * tom)) for q in ((58, 96, 42) if rng.random() < .8 else (84, 118, 52)))
                w = max(3, int(R * .0050 * (1 - .4 * t)))
                dc.line((x, y, x1, y1), fill=c, width=w)
                da.line((x, y, x1, y1), fill=255, width=w)
                dn.line((x, y, x1, y1), fill=(int(128 + 70 * math.cos(g + lado * 1.57)), int(128 - 70 * math.sin(g + lado * 1.57)), 215), width=w)
        dc.line((R / 2, R / 2, x, y), fill=(66, 50, 34), width=int(R * .004))
    a = np.array(alfa.resize((res, res), Image.LANCZOS))
    c = np.array(cor.resize((res, res), Image.LANCZOS))
    from scipy.ndimage import distance_transform_edt
    idx = distance_transform_edt(a < 200, return_distances=False, return_indices=True)
    Image.fromarray(np.dstack([c[idx[0], idx[1]], a])).save(f"{TEX}/agulhas_cor.webp", quality=92, method=6, exact=True)
    n = np.array(nor.resize((res, res), Image.LANCZOS))
    Image.fromarray(n[idx[0], idx[1]]).save(f"{TEX}/agulhas_normal.webp", quality=92, method=6)
    print("  agulhas ok", flush=True)


def araucaria(nome, seed, alt=15.0, taca=5.2, andares=4):
    """Pinheiro-do-paraná: tronco reto e limpo, copa em taça com os galhos em candelabro e um tufo em cada ponta."""
    m = Malha(nome)
    rng = np.random.default_rng(seed)
    m.carta(1, 1)
    m.tinta = (.8, 0, 0, 1)
    m.torno([(.52, -.4), (.40, .1), (.33, .8), (.29, alt * .35), (.23, alt * .7), (.13, alt * .98), (.03, alt * 1.02)], "casca", 10)

    def tufo(c, r, pra_cima=.8, n=3):
        for k in range(n):
            a = 2 * math.pi * k / n + rng.uniform(-.4, .4)
            inc = Vector((math.cos(a) * .55, math.sin(a) * .55, pra_cima + rng.uniform(-.1, .2))).normalized()
            u = inc.orthogonal().normalized()
            g = rng.uniform(0, 6.28)
            u = (u * math.cos(g) + inc.cross(u) * math.sin(g)).normalized()
            v = inc.cross(u)
            p0 = Vector(c) + inc * r * .10 * k
            pts, uv, nn, cc = [], [], [], []
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = p0 + u * (i * r) + v * (j * r) + Vector((0, 0, r * .16))
                pts.append(tuple(p))
                uv.append((.5 + i * .5, .5 + j * .5))
                nn.append(tuple((inc * .7 + (p - p0).normalized() * .4 + Vector((0, 0, .5))).normalized()))
                cc.append((min(1, .62 + .38 * (c[2] - alt * .7) / (alt * .34)), .7, rng_var(c), 1))
            m.face(pts, "agulhas", uv, uv, 0, nn, cc)

    for q in range(andares):  # cada verticilo sai mais curto e mais alto
        z0 = alt * (.70 + .28 * q / max(andares - 1, 1))
        L = taca * (1.0 - .62 * q / max(andares - 1, 1))
        k = 8 - q
        for i in range(k):
            a = 2 * math.pi * (i + .5 * (q % 2)) / k + rng.uniform(-.18, .18)
            fora = Vector((math.cos(a), math.sin(a), 0))
            comp = L * rng.uniform(.82, 1.08)
            P = [Vector((0, 0, z0)) + fora * (comp * t) + Vector((0, 0, -comp * .10 * math.sin(math.pi * min(1, t * 1.3)) + comp * .34 * t ** 3.2)) for t in (0, .3, .62, .86, 1.0)]
            for s in range(4):
                m.tinta = (.7, 0, 0, 1)
                m.tubo(tuple(P[s]), tuple(P[s + 1]), .085 * (1 - s * .2), .085 * (1 - (s + 1) * .2), "casca", 5)
            tufo(tuple(P[4]), 1.02 * rng.uniform(.85, 1.1))
            lat = Vector((-fora.y, fora.x, 0))
            for sg in (-1, 1):
                p = P[3] + lat * sg * comp * .20 + Vector((0, 0, .10))
                m.tubo(tuple(P[2]), tuple(p), .045, .03, "casca", 4)
                tufo(tuple(p), .84 * rng.uniform(.85, 1.1), n=2)
    tufo((0, 0, alt * 1.02), .95, 1.2)
    m.pontos["copa"] = [alt * .85, taca]
    m.pontos["tronco"] = [.42, alt * .95]
    return m


ESCALA = {}
PLANTAS = {
    "arvore_a": lambda: arvore("arvore_a", 11, "folhas", 3.2, 2.1, .24, 3, 1.75, 2),
    "arvore_b": lambda: arvore("arvore_b", 23, "folhas", 2.6, 1.6, .18, 3, 1.45, 2, .16),
    "ipe": lambda: arvore("ipe", 37, "ipe", 3.4, 1.9, .20, 3, 1.35, 2, .16),
    "palmeira": lambda: palmeira("palmeira", 41),
    "palmeira_b": lambda: palmeira("palmeira_b", 47, 7.5, 18, 3.1),
    "araucaria": lambda: araucaria("araucaria", 81),
    "araucaria_b": lambda: araucaria("araucaria_b", 87, 10.5, 3.7, 5),
    "arbusto": lambda: arbusto("arbusto", 51, "folhas"),
    "arbusto_flor": lambda: arbusto("arbusto_flor", 53, "bougan", .7, 30, .75),
    "trepadeira": lambda: trepadeira("trepadeira", 61),
    "capim": lambda: capim("capim", 71, 14, .30, .25, 2),
    "capim_longe": lambda: capim("capim_longe", 73, 6, .29, .25, 1, 2.6),
}

if __name__ == "__main__":
    arg = sys.argv[1:]
    pv = arg[arg.index("--previa") + 1] if "--previa" in arg else None
    if "atlas" in arg or not arg:
        atlas()
    if "agulhas" in arg or not arg:
        agulhas()
    if "impostores" in arg or not arg:
        impostores()
    if "plantas" in arg or not arg:
        limpa()
        obs = []
        so = [a for a in arg if a in PLANTAS] or list(PLANTAS)
        for i, (n, f) in enumerate((n, PLANTAS[n]) for n in so):
            m = f()
            ob = m.objeto(0)
            exporta(m, [ob])
            obs.append(ob)
        if pv:
            x = 0
            for o in obs:
                o.location.x = x
                x += 9 if o.dimensions.x > 4 else 3
            for nm, cor, nrm in (("folhagem", "folhagem_cor", 0), ("casca", "casca_cor", 0)):
                mt = bpy.data.materials[nm]
                nt = mt.node_tree
                t = nt.nodes.new("ShaderNodeTexImage")
                t.image = bpy.data.images.load(f"{TEX}/{cor}.webp")
                b = nt.nodes["Principled BSDF"]
                nt.links.new(t.outputs[0], b.inputs["Base Color"])
                if nm == "folhagem":
                    nt.links.new(t.outputs[1], b.inputs["Alpha"])
            previa(None, f"{pv}/plantas.png", (24, -34, 6), (24, 0, 4.4), sol=(50, 0, 30), amostras=24, lente=26, res=(1500, 640))
