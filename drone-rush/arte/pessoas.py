"""Pessoas realistas: corpos, roupas, cabelos e peles do MakeHuman (CC0), com três níveis de detalhe e animação em textura.

Uso: python arte/pessoas.py jogo/modelos [nome ...]      MAKEHUMAN=/caminho/makehuman/data
Grava <pasta>/pessoa_<nome>.bin (malhas + matrizes) e pessoa_<nome>_{cor,normal}.webp.
"""
import json, os, struct, sys, math
import numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esqueleto as E

MH = os.environ.get("MAKEHUMAN", "")
FONTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "jogo", "fontes")

# corpo: sexo, etnias, músculo (-1..1), peso (-1..1), altura (-1..1); roupa; sapato; cabelo; pele; olhos
G = {
    "ana": dict(sexo="female", raca=(.8, .2, 0), peso=-.2, altura=.0, roupa="female_casualsuit01", sapato="shoes06", cabelo="long01", pele="young_lightskinned_female_diffuse2", olho="brown", estampa=1),
    "bia": dict(sexo="female", raca=(.1, .1, .8), peso=.1, altura=.1, roupa="female_casualsuit02", sapato="shoes05", cabelo="afro01", pele="young_darkskinned_female_diffuse", olho="brown", estampa=0),
    "clara": dict(sexo="female", raca=(.5, .1, .4), peso=.35, altura=-.3, roupa="female_casualsuit01", sapato="shoes05", cabelo="ponytail01", pele="young_lightskinned_female_diffuse3", olho="brownlight", estampa=0),
    "duda": dict(sexo="female", raca=(.3, .6, .1), peso=-.4, altura=-.2, roupa="female_casualsuit02", sapato="shoes02", cabelo="bob01", pele="young_lightskinned_female_diffuse", olho="brown", estampa=1),
    "elis": dict(sexo="female", raca=(.6, 0, .4), peso=.0, altura=.2, roupa="female_elegantsuit01", sapato="shoes03", cabelo="braid01", pele="middleage_lightskinned_female_diffuse", olho="brown", estampa=None),
    "beto": dict(sexo="male", raca=(.7, .1, .2), peso=.0, altura=.1, musculo=.1, roupa="male_casualsuit04", sapato="shoes05", cabelo="short02", pele="young_lightskinned_male_diffuse2", olho="brown", estampa=1),
    "caio": dict(sexo="male", raca=(.05, .05, .9), peso=.0, altura=.3, musculo=.4, roupa="male_casualsuit06", sapato="shoes06", cabelo="short04", pele="young_darkskinned_male_diffuse", olho="brown", estampa=1),
    "davi": dict(sexo="male", raca=(.8, .1, .1), peso=.4, altura=-.1, roupa="male_casualsuit03", sapato="shoes01", cabelo="short03", pele="middleage_lightskinned_male_diffuse", olho="green", estampa=None),
    "enzo": dict(sexo="male", raca=(.4, .3, .3), peso=-.4, altura=.0, roupa="male_casualsuit02", sapato="shoes02", cabelo="short01", pele="young_lightskinned_male_diffuse3", olho="brown", estampa=0),
    "fabio": dict(sexo="male", raca=(.5, 0, .5), peso=.2, altura=.2, musculo=.2, roupa="male_casualsuit05", sapato="shoes04", cabelo="fedora", pele="middleage_lightskinned_male_diffuse2", olho="brown", estampa=None),
}
# músicos: malha completa, textura maior e animação própria (arte/banda.py)
M = {
    "voz": dict(sexo="female", raca=(.5, 0, .5), peso=-.1, altura=.2, roupa="female_elegantsuit01", sapato="shoes03", cabelo="long01", pele="young_lightskinned_female_diffuse3", olho="brown", estampa=None),
    "guitarra": dict(sexo="male", raca=(.8, .1, .1), peso=-.3, altura=.3, roupa="male_casualsuit05", sapato="shoes04", cabelo="short03", pele="young_lightskinned_male_diffuse2", olho="blue", estampa=None),
    "baixo": dict(sexo="male", raca=(.05, .05, .9), peso=.1, altura=.4, musculo=.2, roupa="male_casualsuit02", sapato="shoes05", cabelo="afro01", pele="young_darkskinned_male_diffuse", olho="brown", estampa=1),
    "bateria": dict(sexo="male", raca=(.6, .1, .3), peso=.1, altura=.1, musculo=.3, roupa="male_casualsuit04", sapato="shoes06", cabelo="short02", pele="young_lightskinned_male_diffuse3", olho="brown", estampa=0),
    "teclado": dict(sexo="female", raca=(.2, .7, .1), peso=-.3, altura=.0, roupa="female_casualsuit01", sapato="shoes05", cabelo="bob02", pele="young_lightskinned_female_diffuse", olho="brown", estampa=1),
}


# ------------------------------------------------------------------ leitura do MakeHuman

class Corpo:
    def __init__(s, c):
        b = np.load(f"{MH}/3dobjs/base.npz", allow_pickle=False)
        s.v = b["coord"].astype(float)
        s.f, s.uv, s.fuv, s.grupo = b["fvert"].astype(int), b["texco"].astype(float), b["fuvs"].astype(int), b["group"]
        gs = b["fgstr"].tobytes().decode()
        ix = list(b["fgidx"]) + [len(gs)]
        s.grupos = [gs[ix[i]:ix[i + 1]] for i in range(len(ix) - 1)]
        s.alvos = np.load(f"{MH}/targets.npz", allow_pickle=False)
        sx, mus, peso, alt = c["sexo"], c.get("musculo", 0), c.get("peso", 0), c.get("altura", 0)
        for r, k in zip(("caucasian", "asian", "african"), c["raca"]):
            s.soma(f"macrodetails/{r}-{sx}-young", k)
        mm = {"averagemuscle": 1 - abs(mus), ("maxmuscle" if mus > 0 else "minmuscle"): abs(mus)}
        pp = {"averageweight": 1 - abs(peso), ("maxweight" if peso > 0 else "minweight"): abs(peso)}
        for a, ka in mm.items():
            for w, kw in pp.items():
                s.soma(f"macrodetails/universal-{sx}-young-{a}-{w}", ka * kw)
                s.soma(f"macrodetails/proportions/{sx}-young-{a}-{w}-idealproportions", ka * kw * .6)
                s.soma(f"macrodetails/height/{sx}-young-{a}-{w}-{'max' if alt > 0 else 'min'}height", ka * kw * abs(alt) * .55)
        r = ("caucasian", "asian", "african")[int(np.argmax(c["raca"]))]
        s.soma(f"expression/units/{r}/mouth-corner-puller", .45)
        esq = json.load(open(f"{MH}/rigs/default.mhskel"))
        s.ossos, s.juntas = esq["bones"], esq["joints"]
        w = json.load(open(f"{MH}/rigs/default_weights.mhw"))["weights"]
        dono = {}
        for i, a in enumerate(E.ABSORVE):
            for o in a:
                dono[o] = i

        def acha(o):
            while o not in dono:
                o = s.ossos[o]["parent"]
            return dono[o]
        s.w = np.zeros((len(s.v), len(E.NOMES)))
        for o, l in w.items():
            if l:
                a = np.array(l)
                np.add.at(s.w[:, acha(o)], a[:, 0].astype(int), a[:, 1])

    def soma(s, nome, k):
        ch = f"targets/{nome}"
        if abs(k) < 1e-3 or ch + ".index" not in s.alvos:
            return
        s.v[s.alvos[ch + ".index"].astype(int)] += s.alvos[ch + ".vector"] * 1e-3 * k

    def junta(s, nome):
        return s.v[s.juntas[nome]].mean(0)


class Peca:
    """Malha com textura de origem: verts, faces (tri), uv por canto, pesos, imagem, classe (0 sem tinta, 1 parte de cima, .5 de baixo)."""
    def __init__(s, v, f, uv, fuv, w, img, normal=None, classe=0.0, cabelo=False):
        q = f[:, 3] != f[:, 0]
        q &= f[:, 3] != f[:, 2]
        s.v, s.w, s.img, s.normal, s.cabelo = v, w, img, normal, cabelo
        s.f = np.r_[f[:, [0, 1, 2]], f[q][:, [0, 2, 3]]]
        s.uv = np.r_[uv[fuv[:, [0, 1, 2]]], uv[fuv[q][:, [0, 2, 3]]]]
        k = np.broadcast_to(classe, len(f))
        s.classe = np.r_[k, k[q]]


def le_proxy(corpo, arq):
    """mhclo/proxy: cada vértice preso a três do corpo. Devolve posições, pesos e os vértices do corpo que a roupa esconde."""
    L = [l.split() for l in open(arq) if l.strip() and not l.startswith("#")]
    esc, i = np.ones(3), 0
    while L[i][0] != "verts":
        if L[i][0] in ("x_scale", "y_scale", "z_scale"):
            a, b, d = int(L[i][1]), int(L[i][2]), float(L[i][3])
            k = "xyz".index(L[i][0][0])
            esc[k] = abs(corpo.v[a][k] - corpo.v[b][k]) / d
        i += 1
    i += 1
    ref, pes, off = [], [], []
    while i < len(L) and L[i][0] != "delete_verts":
        l = L[i]
        if not l[0].isdigit():
            i += 1
            continue
        if len(l) == 1:
            ref.append([int(l[0])] * 3), pes.append([1, 0, 0]), off.append([0, 0, 0])
        else:
            ref.append([int(x) for x in l[:3]]), pes.append([float(x) for x in l[3:6]]), off.append([float(x) for x in l[6:9]] if len(l) > 6 else [0, 0, 0])
        i += 1
    some = np.zeros(len(corpo.v), bool)
    while i < len(L):
        if L[i][0] == "delete_verts":
            t = " ".join(" ".join(l) for l in L[i + 1:]).split()
            k = 0
            while k < len(t) and t[k].isdigit():
                if k + 2 < len(t) and t[k + 1] == "-":
                    some[int(t[k]):int(t[k + 2]) + 1] = True
                    k += 3
                else:
                    some[int(t[k])] = True
                    k += 1
            break
        i += 1
    ref, pes, off = np.array(ref), np.array(pes), np.array(off)
    v = (corpo.v[ref] * pes[..., None]).sum(1) + off * esc
    pw = np.clip(pes, 0, None)
    w = (corpo.w[ref] * (pw / pw.sum(1, keepdims=True).clip(1e-6))[..., None]).sum(1)
    return v, w, some, ref


def le_obj(arq):
    n = np.load(arq, allow_pickle=False)
    f, fu = n["fvert"].astype(int), n["fuvs"].astype(int)
    if f.shape[1] == 3:
        f, fu = np.c_[f, f[:, 0]], np.c_[fu, fu[:, 0]]
    return f, n["texco"].astype(float), fu


# ------------------------------------------------------------------ imagens de origem

def imagem(p):
    from PIL import Image
    return np.asarray(Image.open(p).convert("RGBA")).astype(np.float32) / 255


def estampa(sel):
    """Estampas próprias do Festival Aurora no lugar do logotipo original das camisetas."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = [os.path.join(FONTE, x) for x in sorted(os.listdir(FONTE)) if x == "barlow-condensed-latin-800-normal.woff2"][0]
    if sel:
        for i, c in enumerate(((255, 176, 60), (255, 110, 84), (214, 72, 140))):
            r = 170 - i * 44
            d.arc((256 - r, 120 + i * 44, 256 + r, 120 + i * 44 + 2 * r), 180, 360, fill=c + (255,), width=30)
        d.text((256, 350), "AURORA", font=ImageFont.truetype(f, 104), fill=(250, 246, 236, 255), anchor="mm")
        d.text((256, 430), "FESTIVAL", font=ImageFont.truetype(f, 44), fill=(255, 176, 60, 255), anchor="mm")
    else:
        d.rounded_rectangle((90, 170, 422, 342), 20, outline=(250, 246, 236, 255), width=12)
        d.text((256, 256), "DRONE", font=ImageFont.truetype(f, 118), fill=(250, 246, 236, 255), anchor="mm")
    return im


# centro do logotipo (fração da imagem), raio, deslocamento até um pedaço limpo de tecido, giro da estampa
LOGO = {"female_casualsuit01": [(.786, .232, .098, (-.497, 0), -90)], "female_casualsuit02": [(.786, .232, .098, (-.497, 0), -90)], "male_casualsuit04": [(.557, .157, .092, (-.383, 0), 0)],
        "male_casualsuit02": [(.560, .168, .072, (-.402, 0), 0)], "male_casualsuit06": [(.535, .162, .105, (-.29, .13), 0), (.245, .140, .06, (0, .13), None)]}


def roupa_img(nome, sel):
    """Devolve a imagem (RGB, A = 1 onde aceita tinta). Remove o logotipo e aplica a estampa."""
    from PIL import Image
    a = imagem(f"{MH}/clothes/{nome}/{nome}_diffuse.png")
    H, W = a.shape[:2]
    a[..., 3] = 1
    yy, xx = np.mgrid[0:H, 0:W]
    pr = np.zeros((H, W, 4), np.float32)
    for cx, cy, r, (dx, dy), giro in LOGO.get(nome, []):
        d = np.hypot((xx / W - cx), (yy / H - cy))
        k = np.clip((r - d) / .012, 0, 1)[..., None]
        b = np.roll(a, (-int(dy * H), -int(dx * W)), (0, 1))
        a = a * (1 - k) + b * k
        if giro is not None and sel is not None:
            t = int(r * 2.3 * W)
            e = estampa(sel).rotate(giro, expand=True).resize((t, t), Image.LANCZOS)
            y0, x0 = int(cy * H - t / 2), int(cx * W - t / 2)
            pr[y0:y0 + t, x0:x0 + t] = np.asarray(e).astype(np.float32) / 255
    return a, pr


def prepara_roupa(nome, sel):
    a, pr = roupa_img(nome, sel)
    ao = f"{MH}/clothes/{nome}/{nome}_ao.png"
    if os.path.exists(ao):
        a[..., :3] *= .35 + .65 * imagem(ao)[..., :3]
    nm = f"{MH}/clothes/{nome}/{nome}_normal.png"
    return a, pr, (imagem(nm)[..., :3] if os.path.exists(nm) else None)


# ------------------------------------------------------------------ Blender: junta, reduz, empacota UV

def bm(nome, v, f, uv, w, classe, img):
    import bpy
    me = bpy.data.meshes.new(nome)
    me.from_pydata([(x, -z, y) for x, y, z in v], [], f.tolist())
    u = me.uv_layers.new(name="velha")
    u.data.foreach_set("uv", uv.reshape(-1))
    a = me.attributes.new("classe", "FLOAT", "FACE")
    a.data.foreach_set("value", np.asarray(classe, float))
    b = me.attributes.new("img", "INT", "FACE")
    b.data.foreach_set("value", np.broadcast_to(img, len(f)).astype(int))
    ob = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(ob)
    for i, n in enumerate(E.NOMES):
        g = ob.vertex_groups.new(name=n)
        for k in np.nonzero(w[:, i] > .004)[0]:
            g.add([int(k)], float(w[k, i]), "REPLACE")
    return ob


def modifica(ob, tipo, **k):
    import bpy
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new("m", tipo)
    for a, b in k.items():
        setattr(m, a, b)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier="m")


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def reduz(ob, alvo):
    n = tris(ob)
    if n > alvo:
        modifica(ob, "DECIMATE", ratio=alvo / n, use_collapse_triangulate=True)
    return ob


def junta(obs, nome):
    import bpy
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = nome
    return obs[0]


def duplica(ob):
    import bpy
    n = ob.copy()
    n.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(n)
    return n


def empacota(ob, peso_cabeca):
    """Novo mapa UV só com o que aparece, sem girar as ilhas (as normais continuam valendo)."""
    import bpy
    me = ob.data
    me.uv_layers.new(name="nova", do_init=True)
    me.uv_layers.active = me.uv_layers["nova"]
    u = np.zeros(len(me.loops) * 2)
    me.uv_layers["velha"].data.foreach_get("uv", u)
    u = u.reshape(-1, 2)
    im = np.zeros(len(me.polygons), int)
    me.attributes["img"].data.foreach_get("value", im)
    ls = np.array([p.loop_start for p in me.polygons])
    lt = np.array([p.loop_total for p in me.polygons])
    co = np.array([v.co for v in me.vertices])
    vi = np.array([l.vertex_index for l in me.loops])
    for k in np.unique(im):  # mesma densidade em metros para todas as peças; rosto e mãos ganham mais
        fs = np.nonzero(im == k)[0]
        A3 = A2 = 0.0
        for f in fs:
            i = np.arange(ls[f], ls[f] + lt[f])
            a, b = co[vi[i]], u[i]
            for j in range(1, len(i) - 1):
                A3 += np.linalg.norm(np.cross(a[j] - a[0], a[j + 1] - a[0]))
                x, y = b[j] - b[0], b[j + 1] - b[0]
                A2 += abs(x[0] * y[1] - x[1] * y[0])
        e = math.sqrt(A3 / max(A2, 1e-9)) * (peso_cabeca if k == 0 else 1.0)
        l = np.concatenate([np.arange(ls[f], ls[f] + lt[f]) for f in fs])
        u[l] = u[l] * e + (k * 7.0, 0)
    me.uv_layers["nova"].data.foreach_set("uv", u.reshape(-1))
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=False, scale=True, margin_method="FRACTION", margin=.004, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")


def extrai(ob, camadas):
    """Triângulos com posições, normais suaves, UVs e pesos (4 maiores)."""
    me = ob.data
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    lo, tv, po = np.zeros(nt * 3, int), np.zeros(nt * 3, int), np.zeros(nt, int)
    me.loop_triangles.foreach_get("loops", lo)
    me.loop_triangles.foreach_get("vertices", tv)
    me.loop_triangles.foreach_get("polygon_index", po)
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    co = np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1)
    uv = []
    for c in camadas:
        u = np.zeros(len(me.loops) * 2)
        me.uv_layers[c].data.foreach_get("uv", u)
        uv.append(u.reshape(-1, 2)[lo])
    W = np.zeros((len(co), len(E.NOMES)))
    for v in me.vertices:
        for g in v.groups:
            W[v.index, g.group] = g.weight
    im, cl = np.zeros(len(me.polygons), int), np.zeros(len(me.polygons))
    me.attributes["img"].data.foreach_get("value", im)
    me.attributes["classe"].data.foreach_get("value", cl)
    # normais: média ponderada pela área, juntando vértices na mesma posição (costuras do UV não aparecem)
    T = tv.reshape(-1, 3)
    n = np.cross(co[T[:, 1]] - co[T[:, 0]], co[T[:, 2]] - co[T[:, 0]])
    _, inv = np.unique(np.round(co, 5), axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    N = np.zeros((inv.max() + 1, 3))
    for k in range(3):
        np.add.at(N, inv[T[:, k]], n)
    N = N[inv]
    N /= np.linalg.norm(N, axis=1, keepdims=True).clip(1e-9)
    return dict(co=co, n=N, w=W, tv=tv, uv=uv, img=im[po], classe=cl[po])


def compacta(d, uv, cam):
    """Junta cantos iguais e devolve os vetores prontos para o motor."""
    tv = d["tv"]
    ch = np.c_[tv, np.round(uv * 8192).astype(int)]
    _, ix, inv = np.unique(ch, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    v = tv[ix]
    P, N, U = d["co"][v], d["n"][v], uv[ix]
    W = d["w"][v]
    o = np.argsort(-W, 1)[:, :4]
    w = np.take_along_axis(W, o, 1)
    w = w / w.sum(1, keepdims=True).clip(1e-6)
    wb = np.floor(w * 255 + .5).astype(int)
    wb[:, 0] += 255 - wb.sum(1)
    I = inv.reshape(-1, 3)
    # tangentes
    e1, e2 = P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]
    d1, d2 = U[I[:, 1]] - U[I[:, 0]], U[I[:, 2]] - U[I[:, 0]]
    r = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    r = np.where(np.abs(r) < 1e-12, 1e-12, r)
    t = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]
    t /= np.linalg.norm(t, axis=1, keepdims=True).clip(1e-9)
    T = np.zeros_like(P)
    for k in range(3):
        np.add.at(T, I[:, k], t)
    T -= N * (T * N).sum(1, keepdims=True)
    T /= np.linalg.norm(T, axis=1, keepdims=True).clip(1e-9)
    s = np.zeros(len(P))
    for k in range(3):
        np.add.at(s, I[:, k], np.sign(r))
    # o Godot usa v para baixo: a binormal inverte junto
    tg = np.c_[T, np.where(s >= 0, 1.0, -1.0)].astype("<f4")
    U = np.c_[U[:, 0], 1 - U[:, 1]]
    return dict(pos=P.astype("<f4"), nor=N.astype("<f4"), tan=tg, uv=U.astype("<f4"), osso=o.astype("u1"), peso=wb.astype("u1"), ind=I[:, ::-1].astype("<i4").reshape(-1), cam=cam)


# ------------------------------------------------------------------ textura final

def amostra(img, uv):
    H, W = img.shape[:2]
    x, y = (uv[:, 0] % 1) * W - .5, ((1 - uv[:, 1]) % 1) * H - .5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    p = lambda a, b: img[a % H, b % W]
    return (p(y0, x0) * (1 - fx) + p(y0, x0 + 1) * fx) * (1 - fy) + (p(y0 + 1, x0) * (1 - fx) + p(y0 + 1, x0 + 1) * fx) * fy


def assa_textura(d, T, fontes):
    """Rasteriza o UV novo e busca a cor no antigo. Devolve RGBA (A = tinta) e normal."""
    nova, velha = d["uv"][0].reshape(-1, 3, 2), d["uv"][1].reshape(-1, 3, 2)
    px = np.stack([nova[..., 0] * T, (1 - nova[..., 1]) * T], -1)
    dono, bar = np.full((T, T), -1, int), np.zeros((T, T, 3), np.float32)
    for i, (a, b, c) in enumerate(px):
        x0, y0 = np.floor(np.minimum(np.minimum(a, b), c) - 1.0).astype(int).clip(0, T - 1)
        x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c) + 1.0).astype(int).clip(0, T - 1)
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        D = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(D) < 1e-9:
            continue
        w1 = ((xs - a[0]) * (c[1] - a[1]) - (ys - a[1]) * (c[0] - a[0])) / D
        w2 = ((b[0] - a[0]) * (ys - a[1]) - (b[1] - a[1]) * (xs - a[0])) / D
        w0 = 1 - w1 - w2
        dentro = np.minimum(np.minimum(w0, w1), w2)
        tol = .9 / max(math.sqrt(abs(D)), 1.0)
        s = np.s_[y0:y1 + 1, x0:x1 + 1]
        livre = dono[s] < 0
        m = (dentro >= -1e-6) | ((dentro > -tol) & livre)
        dono[s][m] = i
        bar[s][m] = np.stack([w0, w1, w2], -1)[m]
    cor, nor = np.zeros((T, T, 4), np.float32), np.zeros((T, T, 3), np.float32)
    nor[:] = (.5, .5, 1)
    ok = dono >= 0
    t = dono[ok]
    uv = (velha[t] * bar[ok][..., None]).sum(1)
    out, outn, im, cl = np.zeros((len(t), 4), np.float32), np.tile(np.array([.5, .5, 1], np.float32), (len(t), 1)), d["img"][t], d["classe"][t]
    for k, (img, pr, nm) in enumerate(fontes):
        s = im == k
        if not s.any():
            continue
        c = amostra(img, uv[s])
        c[:, 3] = np.array([.10, .40, 1.0])[np.rint(cl[s] * 2).astype(int)]  # pele/sapato, calça, camisa
        if pr is not None:
            p = amostra(pr, uv[s])
            c[:, :3] = c[:, :3] * (1 - p[:, 3:]) + p[:, :3] * p[:, 3:] / np.maximum(p[:, 3:], 1e-3) * p[:, 3:]
            c[:, 3] = np.where(p[:, 3] > .3, .70, c[:, 3])  # estampa: não recebe tinta
        out[s] = c
        if nm is not None:
            outn[s] = amostra(nm, uv[s])[:, :3]
    cor[ok], nor[ok] = out, outn
    from scipy import ndimage as ndi
    _, (iy, ix) = ndi.distance_transform_edt(~ok, return_indices=True)
    return cor[iy, ix], nor[iy, ix]


def neutraliza(img, mascara, alvo):
    """Tecido em tons de cinza claros, prontos para receber a cor de cada pessoa."""
    l = (img[..., :3] * (.35, .5, .15)).sum(-1)
    m = np.median(l[mascara]) if mascara.any() else .5
    return np.repeat((l / max(m, .05) * alvo)[..., None], 3, -1)


# ------------------------------------------------------------------ montagem

def esqueleto(corpo, leva):
    """leva: das medidas do MakeHuman para metros, com o chão em zero."""
    jt = {n: leva(corpo.junta(corpo.ossos[a[0]]["head"])) for n, a in zip(E.NOMES, E.ABSORVE)}
    ponta = leva(corpo.junta("toe2-1.L____head"))
    linhas = {}
    for l in "LR":  # a dobra dos dedos gira em torno da linha dos nós, não de um ponto só
        for f, k in (("A", 1), ("B", 2)):
            q = [leva(corpo.junta(f"finger{d}-{k}.{l}____head")) for d in (2, 3, 4, 5)]
            jt[f"dedos{f}_{l}"] = np.mean(q, 0)
            linhas[f + l] = q[3] - q[0]
    esq = E.Esqueleto(jt, ponta[2] - jt["pe_L"][2] + .03)
    esq.linhas = linhas
    return esq


def monta(nome, c, pasta, musico=False):
    from PIL import Image
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    corpo = Corpo(c)
    some = np.zeros(len(corpo.v), bool)
    pecas, fontes = [], []
    # roupa e sapatos
    rv, rw, rs, _ = le_proxy(corpo, f"{MH}/clothes/{c['roupa']}/{c['roupa']}.mhclo")
    rf, ruv, rfuv = le_obj(f"{MH}/clothes/{c['roupa']}/{c['roupa']}.npz")
    sv, sw, ss, _ = le_proxy(corpo, f"{MH}/clothes/{c['sapato']}/{c['sapato']}.mhclo")
    sf, suv, sfuv = le_obj(f"{MH}/clothes/{c['sapato']}/{c['sapato']}.npz")
    some |= rs | ss
    pes = rv[:, 1] < corpo.junta("lowerleg01.L____head")[1]
    if pes.any():  # calça comprida: a meia que sobe por dentro dela só atrapalha
        barra = np.percentile(rv[pes, 1], 2) + .12
        kf = (sv[sf][..., 1] < barra).any(1)
        sf, sfuv = sf[kf], sfuv[kf]
    # corpo: malha leve para o público, completa para os músicos
    pele = imagem(f"{MH}/skins/textures/{c['pele']}.png")
    fontes.append((pele, None, None))
    if musico:
        f, uv, fuv = corpo.f, corpo.uv, corpo.fuv
        k = corpo.grupo == corpo.grupos.index("body")
        f, fuv = f[k], fuv[k]
        v, w = corpo.v, corpo.w
        vis = ~some
    else:
        px = "male1591" if c["sexo"] == "male" else "female1605"
        v, w, _, ref = le_proxy(corpo, f"{MH}/proxymeshes/{px}/{px}.proxy")
        f, uv, fuv = le_obj(f"{MH}/proxymeshes/{px}/{px}.npz")
        vis = ~some[ref].all(1)
    k = vis[f].any(1)
    k &= ~(v[f][..., 1] < sv[:, 1].max() - .35).all(1)  # pele por dentro do sapato e da meia
    pecas.append(Peca(v, f[k], uv, fuv[k], w, 0))
    # roupa: partes soltas da malha separam camisa e calça
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    ed = np.r_[rf[:, :2], rf[:, 1:3], rf[:, [2, 0]]]
    kk, lab = connected_components(coo_matrix((np.ones(len(ed)), (ed[:, 0], ed[:, 1])), (len(rv), len(rv))), False)
    quadril = corpo.junta("upperleg01.L____head")[1]
    cl = np.zeros(len(rf))
    for j in range(kk):
        ys = rv[lab == j, 1]
        cl[lab[rf[:, 0]] == j] = .5 if ys.min() < quadril - .3 and ys.max() < quadril + 3.4 else 1.0
    img, pr, nm = prepara_roupa(c["roupa"], c["estampa"])
    # clareia cada parte para receber a tinta
    masc = Image.new("L", (img.shape[1] // 4, img.shape[0] // 4), 0)
    from PIL import ImageDraw
    dd = ImageDraw.Draw(masc)
    for q, u in zip(cl, rfuv):
        dd.polygon([(x * masc.width, (1 - y) * masc.height) for x, y in ruv[u]], fill=255 if q > .7 else 128)
    masc = np.asarray(masc.resize((img.shape[1], img.shape[0]), Image.NEAREST))
    cima, baixo = masc > 200, (masc > 60) & (masc < 200)
    from scipy import ndimage as ndi
    _, (iy, ix) = ndi.distance_transform_edt(masc == 0, return_indices=True)
    cx = cima[iy, ix]
    n1, n2 = neutraliza(img, cima, .78), neutraliza(img, baixo, .62)
    if c["roupa"] in ("male_casualsuit03", "female_elegantsuit01"):  # listras: mantém o desenho
        n1 = np.clip(img[..., :3] * 2.2, 0, 1)
    if c["roupa"] == "male_casualsuit05":
        n1 = np.clip(img[..., :3] * 1.5, 0, 1)
    img[..., :3] = np.clip(np.where(cx[..., None], n1, n2), 0, 1)
    fontes.append((img, pr, nm))
    pecas.append(Peca(rv, rf, ruv, rfuv, rw, 1, classe=cl))
    si = imagem(f"{MH}/clothes/{c['sapato']}/{c['sapato']}_diffuse.png")
    sn = f"{MH}/clothes/{c['sapato']}/{c['sapato']}_normal.png"
    fontes.append((si, None, imagem(sn)[..., :3] if os.path.exists(sn) else None))
    pecas.append(Peca(sv, sf, suv, sfuv, sw, 2))
    # olhos
    ov, ow, _, _ = le_proxy(corpo, f"{MH}/eyes/{'low-poly/low-poly'}.mhclo")
    of, ouv, ofuv = le_obj(f"{MH}/eyes/{'low-poly/low-poly'}.npz")
    oi = f"{MH}/eyes/materials/{c['olho']}_eye.png"
    fontes.append((imagem(oi), None, None))
    pecas.append(Peca(ov, of, ouv, ofuv, ow, 3))
    # cabelo e sobrancelhas (cartões com transparência)
    chapeu = c["cabelo"] == "fedora"
    cab = []
    if chapeu:
        hv, hw, hs, _ = le_proxy(corpo, f"{MH}/clothes/fedora01/fedora.mhclo")
        hf, huv, hfuv = le_obj(f"{MH}/clothes/fedora01/fedora.npz")
        fontes.append((imagem(f"{MH}/clothes/fedora01/materials/fedora_texture_black.png"), None, imagem(f"{MH}/clothes/fedora01/materials/fedora_normal.png")[..., :3]))
        pecas.append(Peca(hv, hf, huv, hfuv, hw, 4))
        cab.append("short04")
    else:
        cab.append(c["cabelo"])
    # escala e chão: pés em y = 0, metros
    chao = min(p.v[:, 1].min() for p in pecas)
    meio = corpo.junta("root____head")
    leva = lambda v: (v - (0, chao, meio[2])) * .1
    for p in pecas:
        p.v = leva(p.v)
    limite = {0: 1500, 1: 2300, 2: 620, 3: 170, 4: 500} if not musico else {0: 26000, 1: 9000, 2: 3400, 3: 2100, 4: 1200}
    obs = [reduz(bm(f"p{p.img}", p.v, p.f, p.uv, p.w, p.classe, p.img), limite[p.img]) for p in pecas]
    ob = junta(obs, "l0")
    empacota(ob, 1.9 if not musico else 2.1)
    T = 2048 if musico else 1536
    fator = .75  # o mapa novo ocupa 3/4 da folha; a faixa da direita guarda cabelo e sobrancelhas
    d0 = extrai(ob, ["nova", "velha"])
    Tn = int(T * fator)
    cor, nor = assa_textura(d0, Tn, fontes)
    folha = np.zeros((T, T, 4), np.float32)
    fn = np.zeros((T, T, 3), np.float32) + (.5, .5, 1)
    folha[T - Tn:, :Tn], fn[T - Tn:, :Tn] = cor, nor
    reg = lambda uv: uv * fator  # v do MakeHuman cresce para cima: canto inferior esquerdo
    # região do cabelo: faixa superior
    tira = T - Tn
    L = {}

    def cola(ch, arq, x, y, t, realce=1.0):
        im = Image.open(arq).convert("RGBA").resize((t, t), Image.LANCZOS)
        a = np.asarray(im).astype(np.float32) / 255
        a = a.copy()
        op = a[..., 3] > .5
        if op.any() and not op.all():
            _, (iy, ix) = ndi.distance_transform_edt(~op, return_indices=True)
            a[..., :3] = a[iy, ix, :3]
        a[..., :3] = np.clip(a[..., :3] * realce, 0, 1)
        folha[y:y + t, x:x + t] = a
        L[ch] = (x / T, 1 - (y + t) / T, t / T, a[op][:, :3].mean(0) if op.any() else a[..., :3].mean((0, 1)))
    dh = f"{MH}/hair/{cab[0]}"
    cola("cabelo", [f"{dh}/{x}" for x in os.listdir(dh) if x.endswith("diffuse.png")][0], 0, 0, tira)
    cola("sobr", f"{MH}/eyebrows/eyebrow{'001' if c['sexo'] == 'male' else '006'}/eyebrow{'001' if c['sexo'] == 'male' else '006'}.png", tira, 0, tira // 2)
    cola("cilio", f"{MH}/eyelashes/eyelashes02/eyelashes02.png", tira, tira // 2, tira // 2)
    mechas = []
    for ch, arq in (("cabelo", f"{dh}/{cab[0]}"), ("sobr", f"{MH}/eyebrows/eyebrow{'001' if c['sexo'] == 'male' else '006'}/eyebrow{'001' if c['sexo'] == 'male' else '006'}"), ("cilio", f"{MH}/eyelashes/eyelashes02/eyelashes02")):
        v, w, _, _ = le_proxy(corpo, arq + ".mhclo")
        f, uv, fuv = le_obj(arq + ".npz")
        x, y, e, _ = L[ch]
        p = Peca(leva(v), f, uv * e + (x, y), fuv, w, 0)
        o = bm(ch, p.v, p.f, p.uv, p.w, p.classe, 0)
        if ch == "cabelo":
            if chapeu:  # sob o chapéu só fica o cabelo da nuca e das têmporas
                pass
            reduz(o, 3400 if not musico else 9000)
        mechas.append(o)
    capa = mechas[0].data
    capa.calc_loop_triangles()
    cv = np.array([(v.co[0], v.co[2], -v.co[1]) for v in capa.vertices])
    ct = np.array([t.vertices for t in capa.loop_triangles])
    cl = np.array([t.loops for t in capa.loop_triangles])
    cu = np.array([d.uv for d in capa.uv_layers["velha"].data])[cl]
    mechas = junta(mechas, "mechas")
    dm = extrai(mechas, ["velha"])
    # níveis de detalhe: 1 = até ~28 m; 2 = fundo da plateia
    x, y, e, cm = L["cabelo"]
    kx, ky = int(T * .25) + tira // 2 + 8, tira + 8  # quadradinho de cor chapada do cabelo
    kx, ky = tira * 2, 0
    folha[0:tira // 4, kx:kx + tira // 4] = (*cm, .10)
    uvc = ((kx + tira / 8) / T, 1 - (tira / 8) / T)
    niveis = [[compacta(d0, reg(d0["uv"][0]), "corpo"), compacta(dm, dm["uv"][0], "cabelo")]]
    for alvo in (1130, 320):
        o = reduz(duplica(ob), alvo)
        do = extrai(o, ["nova"])
        dk = casca_cabelo(cv, ct, cu, folha, ob, 16 if alvo > 400 else 9, .034 if alvo > 400 else .07, corpo_y(corpo, chao, "neck01____head"))
        a = compacta(do, reg(do["uv"][0]), "corpo")
        b = compacta(dk, np.tile(np.array(uvc), (len(dk["tv"]), 1)), "corpo")
        n = len(a["pos"])
        niveis.append([dict({x: np.concatenate([a[x], b[x]]) for x in ("pos", "nor", "tan", "uv", "osso", "peso")}, ind=np.r_[a["ind"], b["ind"] + n], cam="corpo")])
    Image.fromarray((np.clip(folha, 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(f"{pasta}/pessoa_{nome}_cor.webp", quality=88, method=5, exact=True)
    ni = Image.fromarray((np.clip(fn, 0, 1) * 255 + .5).astype("uint8"))
    (ni if musico else ni.resize((1024, 1024), Image.LANCZOS)).save(f"{pasta}/pessoa_{nome}_normal.webp", quality=88, method=5)
    # esqueleto
    esq = esqueleto(corpo, leva)
    extra = {}
    if musico:
        import banda
        lista, extra = banda.toca(nome, esq)
    else:
        lista = E.PUBLICO
    fone = None
    if not musico:
        q0 = E.celular(0)
        G_, P_ = esq.pose(q0)
        im = E.I["mao_R"]
        f_, n_, l_ = (G_[im] @ esq.palma["R"]).T
        c_ = P_[im] + f_ * .105 + n_ * .030
        cantos, uvs, tri = [], [], []
        for lado, (nn, d) in enumerate(((n_, .0045), (-n_, .0045))):
            b0 = len(cantos)
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                cantos.append((c_ + nn * d + l_ * a * .038 + f_ * b * .078, nn))
                uvs.append(((a + 1) / 2, (1 - b) / 2 + lado * 2))
            tri += [b0, b0 + 1, b0 + 2, b0, b0 + 2, b0 + 3] if np.dot(np.cross(l_, f_), nn) > 0 else [b0, b0 + 2, b0 + 1, b0, b0 + 3, b0 + 2]
        Mi = esq.matrizes(q0)[im].astype(float)
        r = Mi[:, :3].T
        n = len(cantos)
        fone = dict(pos=np.array([r @ (c - Mi[:, 3]) for c, _ in cantos]).astype("<f4"), nor=np.array([r @ v for _, v in cantos]).astype("<f4"), tan=np.zeros((n, 4), "<f4"), uv=np.array(uvs).astype("<f4"),
                    osso=np.tile(np.array([im, 0, 0, 0], "u1"), (n, 1)), peso=np.tile(np.array([255, 0, 0, 0], "u1"), (n, 1)), ind=np.array(tri[::-1]).astype("<i4"), cam="fone")
        niveis.append([fone])
    q = E.animacoes(esq, lista)
    grava_bin(f"{pasta}/pessoa_{nome}.bin", niveis, q, dict(nome=nome, animacoes=len(lista), quadros=E.NF, ossos=E.NB, altura=float(max(p["pos"][:, 1].max() for p in niveis[0])), passo=E.PASSO, **extra))
    return nome, [sum(len(p["ind"]) // 3 for p in n) for n in niveis]


def corpo_y(corpo, chao, j):
    return (corpo.junta(j)[1] - chao) * .1


def casca_cabelo(cv, ct, cu, folha, corpo_ob, nl, passo, yb):
    """Cabelo dos níveis simples: um manto fechado medido por raios que vêm de fora até a primeira mecha opaca."""
    from mathutils.bvhtree import BVHTree
    me = corpo_ob.data
    me.calc_loop_triangles()
    pele = BVHTree.FromPolygons([(v.co[0], v.co[2], -v.co[1]) for v in me.vertices], [tuple(t.vertices) for t in me.loop_triangles])
    fios = BVHTree.FromPolygons(cv.tolist(), ct.tolist())
    H = folha.shape[0]
    topo, pe = cv[:, 1].max(), cv[:, 1].min()
    cab = cv[cv[:, 1] > topo - .12]
    c = np.array([0, topo - .105, (cab[:, 2].min() + cab[:, 2].max()) / 2])
    linhas = [(c, math.radians(e)) for e in (np.linspace(84, 0, max(3, int(.16 / passo)) + 1))]
    y = c[1] - passo
    while y > pe:
        linhas.append((np.array([c[0], y, c[2]]), 0.0))
        y -= passo
    P, N, ok = [], [], []
    for o, el in linhas:
        for i in range(nl):
            a = 2 * math.pi * i / nl
            d = np.array([math.sin(a) * math.cos(el), math.sin(el), math.cos(a) * math.cos(el)])
            q, resta, achou = o + d * .6, .6, None
            hp = pele.ray_cast(q.tolist(), (-d).tolist(), .6)
            lim = hp[3] if hp[0] is not None else .6
            anda = 0.0
            for _ in range(14):
                h = fios.ray_cast((q - d * anda).tolist(), (-d).tolist(), .6 - anda)
                if h[0] is None or anda + h[3] > lim + .012:
                    break
                anda += h[3]
                pt, t = np.array(h[0]), h[2]
                A, B, C = cv[ct[t]]
                M = np.stack([B - A, C - A], 1)
                w = np.linalg.lstsq(M, pt - A, rcond=None)[0]
                u = cu[t][0] * (1 - w.sum()) + cu[t][1] * w[0] + cu[t][2] * w[1]
                if folha[min(H - 1, int((1 - u[1]) % 1 * H)), min(H - 1, int(u[0] % 1 * H)), 3] > .5:
                    achou = pt
                    break
                anda += .0015
            P.append(achou if achou is not None else o)
            N.append(d)
            ok.append(achou is not None)
    P, N, ok = np.array(P), np.array(N), np.array(ok)
    tv = []
    for r in range(len(linhas) - 1):
        for i in range(nl):
            k = (i + 1) % nl
            q = [r * nl + i, r * nl + k, (r + 1) * nl + k, (r + 1) * nl + i]
            for t in ((q[0], q[3], q[2]), (q[0], q[2], q[1])):
                if ok[list(t)].all():
                    tv.append(t)
    if ok[:nl].all():
        tv += [(0, i, i + 1) for i in range(1, nl - 1)]
    tv = np.array(tv)
    # mesma estrutura que extrai() devolve
    w = np.zeros((len(P), len(E.NOMES)))
    q = np.clip((P[:, 1] - yb) / .12, 0, 1)
    w[:, E.I["cabeca"]], w[:, E.I["peito"]] = q, 1 - q
    n = np.zeros_like(P)
    fn = np.cross(P[tv[:, 1]] - P[tv[:, 0]], P[tv[:, 2]] - P[tv[:, 0]])
    for j in range(3):
        np.add.at(n, tv[:, j], fn)
    n = n / np.linalg.norm(n, axis=1, keepdims=True).clip(1e-9)
    return dict(co=P, w=w, tv=tv.reshape(-1), n=n)


def grava_bin(arq, niveis, q, info):
    cab, dados = dict(info, niveis=[]), bytearray()

    def poe(a):
        while len(dados) % 4:
            dados.append(0)
        i = len(dados)
        b = a.tobytes()
        dados.extend(b)
        return [i, len(b)]
    for n in niveis:
        cab["niveis"].append([dict(cam=s["cam"], **{k: poe(s[k]) for k in ("pos", "nor", "tan", "uv", "osso", "peso", "ind")}) for s in n])
    cab["matrizes"] = poe(q.astype("<f2"))
    j = json.dumps(cab, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    open(arq, "wb").write(struct.pack("<I", len(j)) + j + bytes(dados))


def _uma(a):
    n, c, p, m = a
    r = monta(n, c, p, m)
    sys.stdout.flush()
    return r


if __name__ == "__main__":
    import multiprocessing as mp
    pasta = sys.argv[1]
    sel = sys.argv[2:] or list(G) + list(M)
    trab = [(n, (G | M)[n], pasta, n in M) for n in sel]
    with mp.get_context("spawn").Pool(min(4, len(trab)), maxtasksperchild=2) as pool:
        for n, t in pool.imap_unordered(_uma, trab):
            print("ok", n, "triângulos por nível:", t, flush=True)
