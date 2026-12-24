"""Vegetação e pedras de alta definição (Poly Haven, CC0) no lugar das versões leves do jogo."""
import bpy, glob, math, os
import numpy as np
from mathutils import Matrix, Vector
import cena as K

_pecas = {}


def _mat(nome, pasta, tinta=None, seca=None):
    """Refaz o material com poucos nós: cor, recorte, relevo e a luz que atravessa a folha."""
    ch = (nome, tinta)
    if ch in _pecas:
        return _pecas[ch]
    fs = {os.path.basename(f): f for f in glob.glob(f"{pasta}/textures/*")}
    def acha(q):
        for b in (nome, nome.replace("_twigs", ""), nome.replace("_leaves", ""), nome.replace("_trunk", "")):
            r = [f for k, f in fs.items() if k.startswith(f"{b}_{q}")]
            if r:
                return r[0]
    s = K.No(nome)
    uv = s.uv("")
    c = s.img(acha("diff"), uv).outputs[0]
    if tinta:
        lum = s.vet("DOT_PRODUCT", c, (.25, .6, .15))
        c = s.vet("SCALE", K_cor(s, tinta), s.mat("MULTIPLY", lum, tinta[3]))
    al = acha("alpha")
    folha = al is not None and "branches" not in nome and "bark" not in nome
    var = s.n("ObjectInfo").outputs["Random"]
    if folha:
        c = s.vet("SCALE", c, s.mat("ADD", .85, s.mat("MULTIPLY", var, .35)))
        a = s.sep(s.img(al, uv, False).outputs[0], True)[0]
        a = s.mat("GREATER_THAN", a, .4)
        d = s.pbr(cor=c, rug=.48, esp=.35)
        t = s.n("BsdfTranslucent"); s.liga(s.mix(1.0, c, (1.55, 1.5, .55), "MULTIPLY"), t.inputs[0])
        sh = s.mescla(a, s.n("BsdfTransparent").outputs[0], s.mescla(.38, d, t.outputs[0]))
    else:
        nor = acha("nor_gl")
        sh = s.pbr(cor=c, rug=.85, normal=s.normal(s.img(nor, uv, False).outputs[0], 1.0, "") if nor else None)
    m = s.fim(sh)
    m.cycles.emission_sampling = "NONE"
    _pecas[ch] = m
    return m


def K_cor(s, t):
    x = s.n("RGB"); x.outputs[0].default_value = (*t[:3], 1)
    return x.outputs[0]


def modelo(arq, objeto, tinta=None):
    """Malha pronta de um modelo, com o pé na origem."""
    ch = (arq, objeto, tinta)
    if ch in _pecas:
        return _pecas[ch]
    pasta = f"{K.DADOS}/ph/modelo/{arq}"
    with bpy.data.libraries.load(f"{pasta}/{arq}.blend") as (a, b):
        b.objects = [objeto]
    o = b.objects[0]
    me = o.data
    for i, m in enumerate(me.materials):
        n = m.name.split(".")[0]
        me.materials[i] = _mat(n, pasta, tinta if tinta and "leaves" in n else None)
    me.name = f"{objeto}_{len(_pecas)}"
    _pecas[ch] = me
    return me


def solta():
    _pecas.clear()


def poe(me, col, p, giro=0.0, esc=1.0, inc=(0, 0)):
    o = bpy.data.objects.new(me.name, me)
    o.location = p; o.rotation_euler = (inc[0], inc[1], giro)
    o.scale = esc if hasattr(esc, "__len__") else (esc,) * 3
    col.objects.link(o)
    return o


def espalha(nome, pontos, malhas, col, escala=(.8, 1.2), semente=1, normal=None):
    """Milhares de cópias por nós de geometria: uma nuvem de pontos com giro e escala, sem criar objetos."""
    r = np.random.default_rng(semente)
    n = len(pontos)
    if not n:
        return None
    me = bpy.data.meshes.new(nome); me.vertices.add(n); me.vertices.foreach_set("co", np.asarray(pontos, "f4").ravel())
    a = me.attributes.new("giro", "FLOAT_VECTOR", "POINT")
    g = np.stack([r.normal(0, .09, n), r.normal(0, .09, n), r.uniform(0, 6.283, n)], 1); a.data.foreach_set("vector", g.astype("f4").ravel())
    me.attributes.new("esc", "FLOAT", "POINT").data.foreach_set("value", r.uniform(*escala, n).astype("f4"))
    me.attributes.new("qual", "INT", "POINT").data.foreach_set("value", r.integers(0, len(malhas), n).astype("i4"))
    ob = bpy.data.objects.new(nome, me); col.objects.link(ob)
    fonte = bpy.data.collections.new(nome + "_fonte")
    for i, m in enumerate(malhas):
        q = bpy.data.objects.new(f"{nome}_{i:02d}", m); fonte.objects.link(q)
    ng = bpy.data.node_groups.new(nome, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes.new; lk = ng.links.new
    ent, sai = N("NodeGroupInput"), N("NodeGroupOutput")
    pt = N("GeometryNodeMeshToPoints"); inst = N("GeometryNodeInstanceOnPoints"); ci = N("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = fonte; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    at = {}
    for k, t in (("giro", "FLOAT_VECTOR"), ("esc", "FLOAT"), ("qual", "INT")):
        x = N("GeometryNodeInputNamedAttribute"); x.data_type = t; x.inputs["Name"].default_value = k; at[k] = x.outputs["Attribute"]
    lk(ent.outputs[0], pt.inputs[0]); lk(pt.outputs[0], inst.inputs["Points"]); lk(ci.outputs[0], inst.inputs["Instance"])
    inst.inputs["Pick Instance"].default_value = True
    rot = N("FunctionNodeEulerToRotation"); lk(at["giro"], rot.inputs[0]); lk(rot.outputs[0], inst.inputs["Rotation"])
    lk(at["esc"], inst.inputs["Scale"]); lk(at["qual"], inst.inputs["Instance Index"]); lk(inst.outputs[0], sai.inputs[0])
    md = ob.modifiers.new("g", "NODES"); md.node_group = ng
    return ob
