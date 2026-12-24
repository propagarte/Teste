"""Reconstrói no Blender o mundo exportado do jogo (testes/exporta.gd) com materiais de cinema, para renderizar no Cycles."""
import bpy, json, math, os, re
import numpy as np
from mathutils import Matrix, Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
JOGO = os.path.join(AQUI, "..", "..", "jogo")
DADOS = os.environ.get("TRAILER_DADOS", os.path.expanduser("~/.cache/drone-rush-trailer"))
HD = f"{DADOS}/ph/tex"
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # jogo (y para cima) -> Blender (z para cima)
CI = C.inverted()


def P(x, y, z):
    """Ponto do jogo em coordenadas do Blender."""
    return Vector((x, -z, y))


# ------------------------------------------------------------------ nós de material

class No:
    """Atalhos para montar materiais sem repetir código."""

    def __init__(s, nome):
        s.m = bpy.data.materials.new(nome)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.t.nodes.clear()
        s.sai = s.t.nodes.new("ShaderNodeOutputMaterial")

    def n(s, tipo, **k):
        x = s.t.nodes.new("ShaderNode" + tipo)
        for a, b in k.items():
            setattr(x, a, b)
        return x

    def liga(s, v, ent):
        if hasattr(v, "is_output"):
            s.t.links.new(v, ent)
        elif v is not None:
            if ent.type == "RGBA" and hasattr(v, "__len__") and len(v) == 3:
                v = (*v, 1)
            if ent.type == "VECTOR" and not hasattr(v, "__len__"):
                v = (v, v, v)
            ent.default_value = v

    def mat(s, op, a, b=None, c=None, clamp=False):
        x = s.n("Math", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            s.liga(v, x.inputs[i])
        return x.outputs[0]

    def vet(s, op, a, b=None, c=None):
        x = s.n("VectorMath", operation=op)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                s.liga(v, x.inputs[3] if op == "SCALE" and i == 1 else x.inputs[i])
        return x.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else x.outputs[0]

    def mix(s, f, a, b, modo="MIX"):
        x = s.n("Mix", data_type="RGBA", blend_type=modo, clamp_factor=True)
        s.liga(f, x.inputs[0]); s.liga(a, x.inputs[6]); s.liga(b, x.inputs[7])
        return x.outputs[2]

    def mixf(s, f, a, b):
        x = s.n("Mix", data_type="FLOAT")
        s.liga(f, x.inputs[0]); s.liga(a, x.inputs[2]); s.liga(b, x.inputs[3])
        return x.outputs[0]

    def faixa(s, v, a, b, c=0.0, d=1.0, suave=True):
        x = s.n("MapRange", interpolation_type="SMOOTHSTEP" if suave else "LINEAR", clamp=True)
        for i, q in enumerate((v, a, b, c, d)):
            s.liga(q, x.inputs[i])
        return x.outputs[0]

    def img(s, arq, vec=None, cor=True, ext="REPEAT", interp="Linear"):
        x = s.n("TexImage", extension=ext, interpolation=interp)
        x.image = imagem(arq, cor)
        s.liga(vec, x.inputs[0])
        return x

    def ruido3(s, vec, escala, det=4.0, rug=.55, dim="3D"):
        x = s.n("TexNoise", noise_dimensions=dim)
        s.liga(vec, x.inputs["Vector"])
        x.inputs["Scale"].default_value, x.inputs["Detail"].default_value, x.inputs["Roughness"].default_value = escala, det, rug
        return x.outputs[0]

    def ruido(s, vec, escala, det=4.0, rug=.55):
        """Ruído fractal lido de uma imagem que se repete a cada 12 manchas: dezenas de vezes mais rápido que calculá-lo por raio."""
        s.semente = getattr(s, "semente", 0) + 1
        k = escala / 12.0
        m = s.n("VectorMath", operation="DOT_PRODUCT"); s.liga(vec, m.inputs[0]); m.inputs[1].default_value = (k, 0.0, .71 * k)
        n = s.n("VectorMath", operation="DOT_PRODUCT"); s.liga(vec, n.inputs[0]); n.inputs[1].default_value = (0.0, k, .53 * k)
        c = s.n("CombineXYZ"); s.liga(s.mat("ADD", m.outputs["Value"], .37 * s.semente), c.inputs[0]); s.liga(s.mat("ADD", n.outputs["Value"], .61 * s.semente), c.inputs[1])
        return s.sep(s.img(f"{DADOS}/ph/ruido.png", c.outputs[0], False).outputs[0], True)[0 if det < 6 else 1]

    def sep(s, v, cor=False):
        x = s.n("SeparateColor" if cor else "SeparateXYZ")
        s.liga(v, x.inputs[0])
        return x.outputs

    def xyz(s, x, y, z=0.0):
        q = s.n("CombineXYZ")
        s.liga(x, q.inputs[0]); s.liga(y, q.inputs[1]); s.liga(z, q.inputs[2])
        return q.outputs[0]

    def uv(s, nome="uv"):
        return s.n("UVMap", uv_map=nome).outputs[0]

    def pos(s):
        return s.n("NewGeometry").outputs["Position"]

    def attr(s, nome, tipo="GEOMETRY"):
        return s.n("Attribute", attribute_name=nome, attribute_type=tipo).outputs

    def pbr(s, **k):
        b = s.n("BsdfPrincipled")
        nomes = dict(cor="Base Color", met="Metallic", rug="Roughness", normal="Normal", emi="Emission Color", forca="Emission Strength", alfa="Alpha", ior="IOR",
                     verniz="Coat Weight", verniz_r="Coat Roughness", esp="Specular IOR Level", trans="Transmission Weight", sss="Subsurface Weight", pelo="Sheen Weight")
        for a, v in k.items():
            s.liga(v, b.inputs[nomes[a]])
        return b.outputs[0]

    def fim(s, sh, media=None):
        """media: cor simples vista só pelos raios de luz indireta difusa (o olho e os reflexos veem o material completo)."""
        if media:
            d = s.n("BsdfDiffuse"); d.inputs[0].default_value = (*media, 1)
            sh = s.mescla(s.n("LightPath").outputs["Is Diffuse Ray"], sh, d.outputs[0])
        s.t.links.new(sh, s.sai.inputs[0])
        return s.m

    def soma(s, a, b):
        x = s.n("AddShader"); s.liga(a, x.inputs[0]); s.liga(b, x.inputs[1])
        return x.outputs[0]

    def mescla(s, f, a, b):
        x = s.n("MixShader"); s.liga(f, x.inputs[0]); s.liga(a, x.inputs[1]); s.liga(b, x.inputs[2])
        return x.outputs[0]

    def emissao(s, cor, forca=1.0):
        x = s.n("Emission"); s.liga(cor, x.inputs[0]); s.liga(forca, x.inputs[1])
        return x.outputs[0]

    def normal(s, cor, forca=1.0, uv="uv"):
        x = s.n("NormalMap", uv_map=uv)
        s.liga(cor, x.inputs[1]); s.liga(forca, x.inputs[0])
        return x.outputs[0]

    def relevo(s, h, dist, forca=1.0, normal=None):
        x = s.n("Bump")
        s.liga(forca, x.inputs["Strength"]); s.liga(dist, x.inputs["Distance"]); s.liga(h, x.inputs["Height"])
        if normal is not None:
            s.liga(normal, x.inputs["Normal"])
        return x.outputs[0]


_imgs = {}


def imagem(arq, cor=True):
    if arq.startswith("res://"):
        arq = os.path.join(JOGO, arq[6:])
    b = os.path.basename(arq)
    hd = f"{HD}/{os.path.splitext(b)[0]}.jpg"
    if "/texturas/" in arq and os.path.exists(hd):
        arq = hd
    ch = (os.path.abspath(arq), cor)
    if ch not in _imgs:
        im = bpy.data.images.load(ch[0], check_existing=False)
        im.colorspace_settings.name = "sRGB" if cor else "Non-Color"
        im.alpha_mode = "CHANNEL_PACKED"
        _imgs[ch] = im
    return _imgs[ch]


def lin(c):
    """sRGB -> linear, como o jogo faz com as cores dos materiais."""
    return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c[:3])


class Luzes:
    """O que muda com a hora: quanto as lâmpadas e letreiros brilham em relação ao céu."""
    lampada = 1.0
    neon = 1.0
    janela = 1.0


L = Luzes


def m_superficie(q):
    p, s = q["p"], No(q["nome"] or "sup")
    m = p.get("metros", [1, 1])
    uv = s.vet("DIVIDE", s.uv(), (m[0], m[1], 1))
    orm = s.sep(s.img(p["t_orm"], uv, False).outputs[0], True)
    c = s.img(p["t_cor"], uv).outputs[0]
    pos = s.pos()
    grande = s.ruido(pos, .35, 5)
    c = s.mix(1.0, c, lin(p.get("cor", [1, 1, 1])), "MULTIPLY")
    k = int(p.get("tingir", 0))
    s.usa_tinta = k
    if k:
        t = s.attr("cor_parede" if k == 1 else "cor_tinta", "OBJECT")["Color"]
        c = s.mix(1.0, c, t, "MULTIPLY")
        if k == 2:
            c = s.vet("SCALE", c, 1.45)
    if p.get("usa_cor_vertice"):
        c = s.mix(p["usa_cor_vertice"], c, s.mix(1.0, c, s.attr("cor")["Color"], "MULTIPLY"))
    rug = s.mat("MULTIPLY", orm[1], p.get("rugosidade", 1.0))
    su = p.get("sujeira", 0.0)
    if su > 0:  # escorridos, umidade junto ao chão e manchas largas
        x = s.sep(pos)
        fio = s.ruido(s.xyz(s.mat("ADD", x[0], x[1]), s.mat("MULTIPLY", x[2], .12)), 2.6, 6, .6)
        pe = s.mat("MULTIPLY", s.faixa(s.attr("altura")["Fac"], 1.5, .05), s.faixa(s.ruido(pos, 1.7, 6), .30, .62))
        f = s.mat("ADD", s.mat("MULTIPLY", s.faixa(fio, .52, .78), .6), s.mat("MULTIPLY", pe, .75))
        f = s.mat("MULTIPLY", f, su, clamp=True)
        c = s.mix(f, c, s.mix(1.0, c, (.42, .37, .29), "MULTIPLY"))
        c = s.mix(s.mat("MULTIPLY", s.faixa(grande, .35, .7), .30 * su), c, s.mix(1.0, c, (.78, .74, .68), "MULTIPLY"))
    c = s.mix(1.0, c, s.faixa(orm[0], 0.0, .85, .45, 1.0, False), "MULTIPLY")  # a oclusão fina da fotografia
    met = p.get("metalico", 0.0)
    usinado = met >= .85  # motor, aro de lente, cromados: peça torneada é lisa; o relevo da foto vira papel-alumínio
    n = s.normal(s.img(p["t_normal"], uv, False).outputs[0], min(.05 if usinado else 1.4, p.get("relevo", 1.0)))
    if p.get("relevo", 1.0) >= .5 and m[0] > .5 and not usinado:
        n = s.relevo(orm[2], .012, .55, n)
    if met or "metal" in p["t_cor"]:  # metal pintado nunca é liso por igual
        rug = s.mat("ADD", rug, s.mat("MULTIPLY", s.mat("SUBTRACT", s.ruido(pos, 3.1, 6), .5), .28), clamp=True)
    k = dict(cor=c, met=met, rug=rug, normal=n)
    if p.get("verniz"):
        k.update(verniz=p["verniz"], verniz_r=.06)
    e = p.get("emissao", [0, 0, 0])
    if max(e[:3]) > 0:
        k.update(emi=lin([min(1, x) for x in e]), forca=6.0 * L.lampada * max(1, max(e[:3])))
    if not k.get("forca") and not s.usa_tinta:
        return s.fim(s.pbr(**k), tuple(min(.8, .32 * x) for x in lin(p.get("cor", [1, 1, 1]))))
    return s.fim(s.pbr(**k))


def m_padrao(q):
    p, s = q["p"], No(q["nome"] or "padrao")
    c = p.get("cor", [1, 1, 1, 1])
    if p.get("sem_luz"):
        f = max(c[:3])
        cor = tuple(x / max(f, 1e-6) for x in c[:3])
        return s.fim(s.emissao(lin(cor), f * 5.0 * L.lampada))
    if p.get("tex"):
        cor = s.mix(1.0, s.img(p["tex"], s.uv()).outputs[0], lin(c), "MULTIPLY")
    else:
        cor = lin(c)
    if "vidro" in q["nome"] and p.get("alfa"):
        return vidro_claro(q["nome"], lin(c), 1 - c[3])
    k = dict(cor=cor, rug=p.get("rug", .5), met=p.get("met", 0))
    if q["nome"] == "vidro_carro":
        k.update(esp=.8, rug=.03)
    return s.fim(s.pbr(**k))


def vidro_claro(nome, cor, passa=.8):
    s = No(nome)
    f = s.n("Fresnel"); f.inputs[0].default_value = 1.5
    t = s.n("BsdfTransparent"); t.inputs[0].default_value = (*[passa + (1 - passa) * x for x in cor], 1)
    g = s.n("BsdfGlossy"); g.inputs["Roughness"].default_value = .02
    return s.fim(s.mescla(f.outputs[0], t.outputs[0], g.outputs[0]))


def m_vidro(q):
    """Vidraça das casas: reflete o céu e, com luz dentro, brilha quente."""
    s = No("vidro")
    f = s.n("Fresnel"); f.inputs[0].default_value = 1.52
    pos = s.pos()
    onda = s.relevo(s.ruido(pos, 1.3, 2), .02, .25)
    s.liga(onda, f.inputs[1])
    g = s.n("BsdfGlossy"); g.inputs["Roughness"].default_value = .015; s.liga(onda, g.inputs["Normal"])
    t = s.n("BsdfTransparent"); t.inputs[0].default_value = (.55, .60, .60, 1)
    dentro = s.mescla(.35, t.outputs[0], s.pbr(cor=(.02, .022, .025), rug=.3))
    quente = s.emissao((1.0, .55, .22), s.mat("MULTIPLY", s.attr("lampada", "OBJECT")["Fac"], .35 * L.janela))
    return s.fim(s.mescla(f.outputs[0], s.soma(dentro, quente), g.outputs[0]))


METROS = [2.2, 2.2, 1.8, 1.5, 1.7, 2.7, 3.0]
CHAO = ["grama", "pedra_rua", "laje_pedra", "terra", "areia", "cais", "asfalto_gasto"]


def m_chao(q):
    """O chão do bairro: o mapa pintado do jogo escolhe as camadas; a altura das pedras decide a mistura."""
    p, s = q["p"], No("chao")
    a = p.get("area", [-160.0, -480.0, 640.0, 640.0])
    pos = s.pos(); x = s.sep(pos)
    trem = [s.mat("SUBTRACT", s.ruido(pos, 1.6, 5), .5) for _ in range(2)]  # quebra os degraus do mapa pintado
    gx, gz = s.mat("ADD", x[0], s.mat("MULTIPLY", trem[0], .55)), s.mat("SUBTRACT", s.mat("MULTIPLY", trem[1], .55), x[1])
    u = s.mat("DIVIDE", s.mat("SUBTRACT", gx, a[0]), a[2])
    v = s.mat("SUBTRACT", 1.0, s.mat("DIVIDE", s.mat("SUBTRACT", gz, a[1]), a[3]))
    mp = s.img(p["t_mapa"], s.xyz(u, v), False, "EXTEND", "Cubic")
    w = s.sep(mp.outputs[0], True)
    pesos = [None, w[0], w[1], w[2], mp.outputs[1]]
    quais = [0, int(p.get("camada_r", 1)), int(p.get("camada_g", 2)), 3, 4]
    chao2 = s.xyz(x[0], x[1])
    cor = nor = rug = alt = None
    r = s.ruido(pos, .07, 5)
    for i, (k, pw) in enumerate(zip(quais, pesos)):
        n = CHAO[k]
        uv = s.vet("SCALE", chao2, 1 / METROS[k])
        im = s.img(f"res://texturas/{n}_cor.webp", uv)
        orm = s.sep(s.img(f"res://texturas/{n}_orm.webp", uv, False).outputs[0], True)
        no = s.img(f"res://texturas/{n}_normal.webp", uv, False).outputs[0]
        c = im.outputs[0]
        # a mesma foto em outra escala e giro disfarça a repetição
        if k in (0, 3, 4, 5, 6):
            rot = s.n("VectorRotate", rotation_type="Z_AXIS"); s.liga(uv, rot.inputs[0]); rot.inputs["Angle"].default_value = 1.1
            c2 = s.img(f"res://texturas/{n}_cor.webp", s.vet("SCALE", rot.outputs[0], .37)).outputs[0]
            c = s.mix(s.faixa(s.ruido(pos, .23, 4), .42, .58), c, c2)
        if k == 0:
            c = s.mix(s.faixa(s.ruido(pos, .12, 5), .45, .62), s.mix(1.0, c, (.62, .92, .48), "MULTIPLY"), s.mix(1.0, c, (1.05, 1.0, .58), "MULTIPLY"))
        if k == 4 and "tom_areia" in p:
            c = s.mix(1.0, c, p["tom_areia"], "MULTIPLY")
        if k == 5:  # juntas das placas de concreto
            jx = s.mat("ABSOLUTE", s.mat("SUBTRACT", s.mat("FRACT", s.mat("DIVIDE", x[0], 6.0)), .5))
            jy = s.mat("ABSOLUTE", s.mat("SUBTRACT", s.mat("FRACT", s.mat("DIVIDE", x[1], 6.0)), .5))
            j = s.faixa(s.mat("MAXIMUM", jx, jy), .4965, .4985)
            c = s.mix(s.mat("MULTIPLY", j, .75), c, (.02, .02, .018))
            c = s.mix(s.mat("MULTIPLY", s.faixa(s.ruido(pos, .5, 6, .65), .52, .72), .45), c, s.mix(1.0, c, (.45, .42, .38), "MULTIPLY"))
        c = s.mix(1.0, c, s.faixa(orm[0], 0, .8, .5, 1, False), "MULTIPLY")
        if cor is None:
            cor, nor, rug, alt = c, no, orm[1], orm[2]
        else:
            f = s.faixa(s.mat("ADD", pw, s.mat("MULTIPLY", s.mat("SUBTRACT", orm[2], alt), .35)), .40, .60)
            cor, nor, rug, alt = s.mix(f, cor, c), s.mix(f, nor, no), s.mixf(f, rug, orm[1]), s.mixf(f, alt, orm[2])
    cor = s.mix(1.0, cor, s.faixa(r, .25, .75, .74, 1.18, False), "MULTIPLY")
    agua = p.get("agua", -1.7)
    mol = s.faixa(s.mat("ADD", x[2], s.mat("MULTIPLY", trem[0], .3)), agua + .75, agua + .1)
    cor = s.mix(mol, cor, s.mix(1.0, cor, (.42, .42, .42), "MULTIPLY"))
    rug = s.mixf(mol, rug, .18)
    n = s.normal(nor, .9, "")
    n = s.relevo(alt, .03, .8, n)
    return s.fim(s.pbr(cor=cor, rug=rug, normal=n), (.16, .14, .11))


def m_serra(q):
    s = No("serra")
    pos = s.pos()
    copa = s.ruido(pos, .085, 6, .62)
    c = s.mix(s.faixa(copa, .32, .68), (.012, .024, .008), (.050, .074, .020))
    c = s.mix(s.mat("MULTIPLY", s.faixa(s.ruido(pos, .011, 4), .5, .7), .4), c, (.085, .088, .030))
    nz = s.sep(s.n("NewGeometry").outputs["True Normal"])[2]
    rocha = s.mix(s.ruido(pos, .05, 8, .7), (.055, .050, .042), (.20, .185, .16))
    c = s.mix(s.faixa(nz, .72, .58), c, rocha)
    z = s.sep(pos)[2]
    c = s.mix(s.faixa(z, 1.4, -.8), c, (.30, .24, .15))
    return s.fim(s.pbr(cor=c, rug=1.0, esp=.1, normal=s.relevo(copa, 5.0, 1.0)), (.03, .045, .015))


class Aguas:
    """Duas camadas de ondas (vento e marola fina) que os materiais de água leem; atualiza(t) avança o mar."""
    vento, forca, cor, mares, ims = 6.5, 1.0, (.004, .024, .030), None, None

    @classmethod
    def cria(s):
        from oceano import Mar
        s.mares = [Mar(83.0, 1024, s.vento, 205, (0, 9), 3, s.forca), Mar(11.3, 1024, s.vento, 215, (6, 400), 4, s.forca * 1.15)]
        s.ims = []
        for i, m in enumerate(s.mares):
            im = bpy.data.images.new(f"onda{i}", m.n, m.n, alpha=False, float_buffer=True); im.colorspace_settings.name = "Non-Color"; s.ims.append(im)
        s.atualiza(0.0)

    @classmethod
    def atualiza(s, t):
        if not s.ims:
            return
        for m, im in zip(s.mares, s.ims):
            x, y, h = m.normais(t); a = np.ones((m.n, m.n, 4), "f4"); a[..., 0], a[..., 1], a[..., 2] = x, y, h
            im.pixels.foreach_set(a.ravel()); im.update()


def m_agua(q=None):
    """Água de verdade: reflexo de Fresnel sobre um corpo escuro que absorve, com ondas de um espectro físico."""
    s = No("agua")
    if not Aguas.ims:
        Aguas.cria()
    pos = s.pos(); som = None
    for im, m, ang in zip(Aguas.ims, Aguas.mares, (0.0, .6)):
        r = s.n("VectorRotate", rotation_type="Z_AXIS"); s.liga(pos, r.inputs[0]); r.inputs["Angle"].default_value = ang
        x = s.n("TexImage", interpolation="Linear"); x.image = im; s.liga(s.vet("SCALE", r.outputs[0], 1 / m.L), x.inputs[0])
        b = s.n("VectorRotate", rotation_type="Z_AXIS"); s.liga(s.vet("MULTIPLY", x.outputs[0], (1, 1, 0)), b.inputs[0]); b.inputs["Angle"].default_value = -ang
        som = b.outputs[0] if som is None else s.vet("ADD", som, b.outputs[0])
        if ang == 0:
            alto = s.sep(x.outputs[0])[2]
    n = s.vet("NORMALIZE", s.vet("SUBTRACT", (0, 0, 1), som))
    esp = s.faixa(s.mat("ADD", alto, s.mat("MULTIPLY", s.mat("SUBTRACT", s.ruido(pos, 1.6, 8), .5), .9)), .62, .95)
    c = s.mix(s.mat("MULTIPLY", esp, .55), Aguas.cor, (.55, .60, .62))
    return s.fim(s.pbr(cor=c, rug=.05, ior=1.333, normal=n), (.01, .03, .035))


def m_folhagem(q):
    s = No(q["nome"] or "folhagem")
    im = s.img(q["p"]["t_cor"], s.uv())
    d = s.n("BsdfDiffuse"); t = s.n("BsdfTranslucent")
    s.liga(im.outputs[0], d.inputs[0]); s.liga(s.mix(1.0, im.outputs[0], (1.2, 1.15, .5), "MULTIPLY"), t.inputs[0])
    a = s.mat("GREATER_THAN", im.outputs[1], .45)
    return s.fim(s.mescla(a, s.n("BsdfTransparent").outputs[0], s.mescla(.4, d.outputs[0], t.outputs[0])))


def m_container(q):
    p, s = q["p"], No("container")
    uv0 = s.uv(); u = s.sep(uv0)
    uv = s.vet("SCALE", uv0, 1 / 3.0)
    f = s.img(p["t_cor"], uv).outputs[0]
    orm = s.sep(s.img(p["t_orm"], uv, False).outputs[0], True)
    v = s.sep(s.attr("cor")["Color"], True)
    cp = s.attr("copia", "OBJECT"); marca = s.attr("marca", "OBJECT")["Fac"]
    base = cp["Color"]
    acaso = s.mat("MULTIPLY", s.mat("FRACT", marca), 7.0)
    pos = s.vet("ADD", s.n("TexCoord").outputs["Object"], s.vet("SCALE", s.attr("acaso", "OBJECT")["Vector"], 50.0))
    liso = s.mat("GREATER_THAN", v[1], .5)
    lum = s.mat("MULTIPLY", s.vet("DOT_PRODUCT", f, (.45, .45, .45)), 2.4)
    lum = s.mat("MINIMUM", s.mat("MAXIMUM", lum, .35), 1.5)
    c = s.vet("SCALE", base, s.mat("MULTIPLY", s.mixf(liso, lum, 1.0), s.faixa(s.ruido(pos, .6, 6), .25, .75, .78, 1.15, False)))
    # marca pintada na lateral
    qx = s.mat("DIVIDE", s.mat("SUBTRACT", u[0], 3.0), 6.2); qy = s.mat("DIVIDE", s.mat("SUBTRACT", u[1], .52), 1.55)
    dentro = s.mat("MULTIPLY", s.mat("MULTIPLY", s.mat("GREATER_THAN", qx, 0), s.mat("LESS_THAN", qx, 1)), s.mat("MULTIPLY", s.mat("GREATER_THAN", qy, 0), s.mat("LESS_THAN", qy, 1)))
    i = s.mat("FLOOR", marca)
    mu = s.mat("DIVIDE", s.mat("ADD", s.mat("MODULO", i, 2.0), qx), 2.0)
    mv = s.mat("SUBTRACT", 1.0, s.mat("DIVIDE", s.mat("ADD", s.mat("FLOOR", s.mat("MULTIPLY", i, .5)), s.mat("SUBTRACT", 1.0, qy)), 4.0))
    k = s.sep(s.img(p["t_marcas"], s.xyz(mu, mv), False, "EXTEND").outputs[0], True)[0]
    k = s.mat("MULTIPLY", s.mat("MULTIPLY", s.mat("MULTIPLY", k, dentro), s.mat("GREATER_THAN", v[0], .5)), s.mat("GREATER_THAN", marca, -.5))
    clara = s.mat("GREATER_THAN", s.vet("DOT_PRODUCT", base, (.3, .6, .1)), .34)
    c = s.mix(s.mat("MULTIPLY", k, .9), c, s.mix(clara, (.72, .72, .70), (.02, .05, .14)))
    # ferrugem que nasce nas ondas da chapa e escorre
    fer = s.faixa(s.ruido(pos, 1.7, 8, .68), .585, .70)
    esc = s.faixa(s.ruido(s.vet("MULTIPLY", pos, (3.0, 3.0, .22)), 1.0, 6, .6), .52, .74)
    c = s.mix(s.mat("MULTIPLY", esc, .42), c, s.mix(1.0, c, (.42, .34, .27), "MULTIPLY"))
    c = s.mix(s.mat("MULTIPLY", fer, .85), c, s.mix(s.ruido(pos, 9.0, 4), (.035, .012, .005), (.16, .055, .018)))
    n = s.normal(s.img(p["t_normal"], uv, False).outputs[0], s.mixf(liso, 1.0, .15))
    return s.fim(s.pbr(cor=c, rug=s.mixf(fer, s.mat("MAXIMUM", s.mat("MULTIPLY", orm[1], .85), .30), .9), normal=n), (.14, .11, .10))


def m_lataria(q):
    s = No("lataria")
    c = s.mix(1.0, s.attr("cor", "OBJECT")["Color"], s.attr("cor")["Color"], "MULTIPLY")
    fl = s.n("TexVoronoi"); fl.inputs["Scale"].default_value = 900
    pos = s.n("TexCoord").outputs["Object"]; s.liga(pos, fl.inputs["Vector"])
    pinga = s.faixa(s.ruido(pos, 55, 2), .60, .66)
    return s.fim(s.pbr(cor=c, met=.35, rug=.32, verniz=1.0, verniz_r=.015, normal=s.relevo(pinga, .002, .5 if L.neon > 1 else 0.0)))


def m_emite_textura(q):
    """Letreiros e painéis: a própria imagem é a luz."""
    p, s = q["p"], No(q["shader"])
    forca = {"letreiro_neon": 9.0, "painel_led": 4.0}.get(q["shader"], 4.0)
    uv = s.uv()
    if q["shader"] == "painel_led":
        u = s.sep(uv)
        i = s.mat("MODULO", s.mat("FLOOR", u[0]), 6.0)
        v = s.mat("SUBTRACT", 1.0, s.mat("DIVIDE", s.mat("ADD", i, s.mat("SUBTRACT", 1.0, u[1])), 6.0))
        c = s.img("res://texturas/lista_anuncios.webp", s.xyz(s.mat("FRACT", u[0]), v), ext="EXTEND").outputs[0]
    else:
        c = s.img(p["t_atlas"], uv, ext="EXTEND").outputs[0]
    l = s.mat("MAXIMUM", s.mat("MAXIMUM", s.sep(c, True)[0], s.sep(c, True)[1]), s.sep(c, True)[2])
    k = s.mat("ADD", .5, s.mat("MULTIPLY", s.mat("MULTIPLY", l, l), forca)) if q["shader"] == "letreiro_neon" else forca
    return s.fim(s.soma(s.emissao(c, s.mat("MULTIPLY", k, L.neon)), s.pbr(cor=(.01, .01, .012), rug=.25)))


def m_tubo(q):
    s = No("tubo_neon")
    return s.fim(s.emissao(s.attr("cor")["Color"], 22.0 * L.neon))


def quarto(s, i, px, py, tam):
    """Interior falso atrás do vidro: um raio contra a caixa do cômodo, lido de uma foto dele. px,py em 0..1 (y para cima)."""
    g = s.n("NewGeometry")
    n, inc = g.outputs["Normal"], g.outputs["Incoming"]
    t = s.vet("NORMALIZE", s.vet("CROSS_PRODUCT", (0, 0, 1), n))
    d = [s.mat("MULTIPLY", s.vet("DOT_PRODUCT", inc, t), -1), s.mat("MULTIPLY", s.sep(inc)[2], -1), s.vet("DOT_PRODUCT", inc, n)]
    r = [s.mat("DIVIDE", a, b) for a, b in zip(d, tam)]
    rz = s.mat("MAXIMUM", r[2], .02)
    k = [s.mat("DIVIDE", s.mat("SUBTRACT", s.mat("GREATER_THAN", a, 0), p), s.mat("ADD", a, 1e-5)) for a, p in zip(r[:2], (px, py))]
    h = s.mat("MINIMUM", s.mat("MINIMUM", k[0], k[1]), s.mat("DIVIDE", 1.0, rz))
    q = []
    for a, p in zip(r[:2], (px, py)):
        z = s.mat("DIVIDE", s.mat("SUBTRACT", s.mat("ADD", p, s.mat("MULTIPLY", a, h)), .5), s.mat("ADD", 1.0, s.mat("MULTIPLY", rz, h)))
        q.append(s.mat("MINIMUM", s.mat("MAXIMUM", s.mat("ADD", z, .5), .01), .99))
    u = s.mat("MULTIPLY", s.mat("ADD", q[0], s.mat("MODULO", i, 4.0)), .25)
    v = s.mat("SUBTRACT", 1.0, s.mat("MULTIPLY", s.mat("ADD", s.mat("SUBTRACT", 1.0, q[1]), s.mat("FLOOR", s.mat("DIVIDE", i, 4.0))), .25))
    return s.img("res://texturas/neon_interiores.webp", s.xyz(u, v), ext="EXTEND").outputs[0]


def m_vitrine(q):
    s = No("vitrine")
    u = s.sep(s.uv())
    c = quarto(s, s.mat("FLOOR", u[0]), s.mat("FRACT", u[0]), u[1], (4.4, 2.87, 4.6))
    f = s.n("Fresnel"); f.inputs[0].default_value = 1.52
    g = s.n("BsdfGlossy"); g.inputs["Roughness"].default_value = .01
    return s.fim(s.mescla(f.outputs[0], s.emissao(c, 3.2 * L.janela), g.outputs[0]))


def m_vidraca():
    """Vidro das janelas do Distrito Neon (geometria criada em neon_fachadas)."""
    s = No("vidraca")
    u = s.sep(s.uv()); t = s.sep(s.uv("tam")); a = s.sep(s.uv("sorte"))
    c = quarto(s, a[0], u[0], u[1], (t[0], t[1], s.mat("MULTIPLY", s.mat("MAXIMUM", t[0], t[1]), 1.15)))
    pano = s.mix(s.mat("GREATER_THAN", s.mat("FRACT", s.mat("MULTIPLY", a[1], 7.3)), .5), (.95, .60, .28), (.70, .76, .95))
    pano = s.vet("SCALE", pano, s.mat("ADD", .30, s.mat("MULTIPLY", s.mat("SINE", s.mat("MULTIPLY", s.mat("MULTIPLY", u[0], t[0]), 26.0)), .10)))
    fecha = s.mat("GREATER_THAN", s.mat("ABSOLUTE", s.mat("SUBTRACT", u[0], .5)), s.mat("SUBTRACT", .5, s.mat("MULTIPLY", s.mat("FRACT", s.mat("MULTIPLY", a[1], 3.7)), .42)))
    c = s.mix(s.mat("MULTIPLY", fecha, .9), c, pano)
    f = s.n("Fresnel"); f.inputs[0].default_value = 1.52
    g = s.n("BsdfGlossy"); g.inputs["Roughness"].default_value = .012
    forca = s.mat("MULTIPLY", s.mat("LESS_THAN", a[1], .55), s.mat("MULTIPLY", s.mat("ADD", .45, a[1]), 3.0 * L.janela))
    return s.fim(s.mescla(f.outputs[0], s.soma(s.emissao(c, forca), s.pbr(cor=(.01, .012, .015), rug=.1)), g.outputs[0]))


def m_chao_neon(q):
    p, s = q["p"], No("chao_neon")
    pos = s.pos(); x = s.sep(pos)
    calc = p.get("calcada", 0) > .5
    u = s.mat("ADD", s.mat("DIVIDE", s.mat("SUBTRACT", x[0], 290.0), 240.0), .5)
    v = s.mat("SUBTRACT", .5, s.mat("DIVIDE", s.mat("SUBTRACT", s.mat("MULTIPLY", x[1], -1), -300.0), 240.0))
    mp = s.img(p["t_mapa"], s.xyz(u, v), False, "EXTEND", "Cubic")
    m = s.sep(mp.outputs[0], True)
    chao = s.xyz(x[0], x[1])
    uv = s.vet("SCALE", chao, 1 / p["metros"])
    c = s.img(p["t_cor"], uv).outputs[0]
    orm = s.sep(s.img(p["t_orm"], uv, False).outputs[0], True)
    n0 = s.img(p["t_normal"], uv, False).outputs[0]
    # poças: o mapa do jogo diz onde, o ruído recorta a beira
    borda = s.mat("MULTIPLY", s.mat("SUBTRACT", s.ruido(pos, .9, 6, .6), .5), .9)
    poca = s.mat("ADD", m[2], borda)
    if not calc:
        c = s.mix(s.faixa(mp.outputs[1], .45, .75), c, s.img(p["t_cor2"], s.vet("SCALE", chao, 1 / 4.1)).outputs[0])
        gasto = s.faixa(s.ruido(pos, 3.0, 8, .7), .30, .52, .25, 1.0)
        c = s.mix(s.mat("MULTIPLY", s.mat("MULTIPLY", s.faixa(m[0], .42, .58), gasto), .85), c, s.mix(m[1], (.62, .62, .60), (.70, .45, .06)))
    cobre = s.faixa(poca, .30, .52) if not calc else s.mat("MULTIPLY", s.faixa(poca, .55, .85), .8)
    umido = s.faixa(poca, -.05, .40)
    c = s.vet("SCALE", c, s.mixf(cobre, s.mixf(umido, .72, .46), .30))
    rug = s.mixf(cobre, s.mixf(umido, s.mat("MULTIPLY", orm[1], .75), .20), .012)
    n = s.normal(n0, .8, "")
    n = s.relevo(orm[2], .006, .7, n)
    plano = s.relevo(s.ruido(pos, 6.0, 2), .0012, .4)
    nm = s.n("Mix", data_type="VECTOR"); s.liga(cobre, nm.inputs[0]); s.liga(n, nm.inputs[4]); s.liga(plano, nm.inputs[5])
    return s.fim(s.pbr(cor=c, rug=rug, normal=nm.outputs[1], ior=1.4), (.05, .05, .055))


def m_janela_trem(q):
    s = No("janela_trem")
    u = s.sep(s.uv())
    v = s.mat("FRACT", s.mat("DIVIDE", u[0], 1.733))
    vid = s.mat("MULTIPLY", s.mat("MULTIPLY", s.mat("GREATER_THAN", v, .04), s.mat("LESS_THAN", v, .96)), s.mat("MULTIPLY", s.mat("GREATER_THAN", u[1], .06), s.mat("LESS_THAN", u[1], 1.24)))
    e = s.mix(s.faixa(u[1], .2, 1.2), (.62, .42, .22), (1.0, .80, .52))
    e = s.vet("SCALE", e, s.mat("MULTIPLY", vid, s.faixa(u[1], .3, .5, .4, 1.0)))
    f = s.n("Fresnel"); f.inputs[0].default_value = 1.5
    g = s.n("BsdfGlossy"); g.inputs["Roughness"].default_value = .02
    return s.fim(s.mescla(f.outputs[0], s.soma(s.emissao(e, 1.6 * L.janela), s.pbr(cor=(.012, .012, .014), rug=.2)), g.outputs[0]))


def m_bandeira(q):
    s = No("bandeira")
    d = s.n("BsdfDiffuse"); t = s.n("BsdfTranslucent"); c = s.attr("cor")["Color"]
    s.liga(c, d.inputs[0]); s.liga(c, t.inputs[0])
    return s.fim(s.mescla(.4, d.outputs[0], t.outputs[0]))


def m_led(q):
    s = No("led")
    x = s.sep(s.n("TexCoord").outputs["Object"])
    h = s.n("HueSaturation")
    cc = s.n("CombineColor", mode="HSV"); s.liga(s.mat("FRACT", s.mat("MULTIPLY", s.mat("ADD", x[0], x[2]), .035)), cc.inputs[0]); cc.inputs[1].default_value = .85; cc.inputs[2].default_value = 1
    return s.fim(s.emissao(cc.outputs[0], 14.0 * L.neon))


def m_arco(q):
    s = No("arco")
    return s.fim(s.emissao(s.attr("cor", "OBJECT")["Color"], 26.0))


class Telao:
    im = None

    @classmethod
    def atualiza(s, b, modo=2):
        """Desenha o quadro do telão na batida b (as mesmas animações do jogo)."""
        if not s.im:
            return
        w, h = s.im.size; x, y = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
        px, py = (x - .5) * 2.4, y - .5; r, a = np.hypot(px, py), np.arctan2(py, px); ss = lambda e0, e1, v: (lambda q: q * q * (3 - 2 * q))(np.clip((v - e0) / (e1 - e0), 0, 1))
        if modo == 2:
            o = np.sin(r * 26 - b * 6.283) * .5 + .5; pet = np.sin(a * 6 + b * .8) * .5 + .5
            c = np.stack([np.full_like(r, 1.0), .45 + (.05 - .45) * pet, .05 + .40 * pet], -1) * (o ** 5)[..., None] + np.array([.05, .75, 1.0]) * ((1 - o) ** 9 * (.4 + pet))[..., None]
            c *= ((.55 + .7 * math.exp(-(b % 1) * 3.5)) * (1 - ss(.2, 1.35, r)))[..., None]
        else:
            py2 = y - .46; r = np.hypot(px, py2); k = ss(.35, 1.0, y)[..., None]; c = np.array([.95, .22, .38]) * (1 - k) + np.array([.10, .03, .30]) * k
            sol_ = (1 - ss(.305, .315, r)) * (np.sin(py2 * 70 + b * .8) + .35 + py2 * 7 > 0); g = np.clip(y * 1.4 - .1, 0, 1)[..., None]
            c = c * (1 - sol_[..., None]) + sol_[..., None] * (np.array([1.0, .24, .40]) * (1 - g) + np.array([1.0, .85, .25]) * g); c += np.array([1.0, .35, .3]) * (np.exp(-r * 4) * .4)[..., None]
            m = y < .34; z = .10 / (np.maximum(.34 - y, 0) + .012); gx, gy = (x - .5) * z * 9, z * 3 + b * .72; q = lambda v: ss(0, .10, .10 - np.abs(np.abs(v % 1 - .5) - .40).clip(0, .10))
            li = np.maximum(q(gx), q(gy)) * ss(0, .25, .39 - y); c[m] = (np.array([.03, .01, .12]) + np.array([.07, .84, .88]) * li[..., None])[m]
        f = np.ones((h, w, 4), "f4"); f[..., :3] = c; s.im.pixels.foreach_set(f.ravel()); s.im.update()


def m_telao(q):
    s = No("telao")
    if not Telao.im:
        Telao.im = bpy.data.images.new("telao", 704, 288, alpha=False, float_buffer=True); Telao.im.colorspace_settings.name = "Non-Color"; Telao.atualiza(0.0)
    uv = s.uv(); x = s.n("TexImage", interpolation="Linear"); x.image = Telao.im; s.liga(uv, x.inputs[0])
    return s.fim(s.emissao(x.outputs[0], 5.5))


FEITOS = dict(telao=m_telao, superficie=m_superficie, padrao=m_padrao, vidro=m_vidro, chao=m_chao, serra=m_serra, agua=m_agua, folhagem=m_folhagem, container=m_container, lataria=m_lataria,
              letreiro_neon=m_emite_textura, painel_led=m_emite_textura, tubo_neon=m_tubo, vitrine=m_vitrine, chao_neon=m_chao_neon, janela_trem=m_janela_trem, bandeira=m_bandeira, led=m_led, arco=m_arco)


# ------------------------------------------------------------------ o mundo

class Mundo:
    def __init__(s, pasta):
        s.d = json.load(open(f"{pasta}/cena.json"))
        s.b = np.memmap(f"{pasta}/cena.bin", dtype="u1", mode="r")
        s._mat, s._malha = {}, {}
        s.nos = s.d["nos"]
        for n in s.nos:
            m = s.d["malhas"][n["malha"]]
            n["peca"] = m["arq"].split("/")[-1].split(".")[0] if m["arq"] else ""
            n["shaders"] = {s.d["materiais"][k]["shader"] for k in n["mats"] if k >= 0}
            n["nomes"] = {s.d["materiais"][k]["nome"] for k in n["mats"] if k >= 0}

    def le(s, em, n, t="f4"):
        k = 4 * n
        return np.frombuffer(s.b[em:em + k].tobytes(), dtype=t)

    def material(s, i):
        if i < 0:
            i = "nada"
        if i not in s._mat:
            q = s.d["materiais"][i] if i != "nada" else dict(nome="nada", shader="padrao", p={})
            f = FEITOS.get(q["shader"])
            if not f:
                print("  sem conversão:", q["shader"], q["nome"])
                f = m_padrao
                q = dict(q, p=dict(cor=[.5, .5, .5, 1]))
            s._mat[i] = f(q)
        return s._mat[i]

    def arrays(s, i):
        sai = []
        for a in s.d["malhas"][i]["sup"]:
            nv = a["nv"]
            v = s.le(a["v"], nv * 3).reshape(-1, 3)
            r = dict(v=np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1))
            if "n" in a:
                n = s.le(a["n"], nv * 3).reshape(-1, 3); r["n"] = np.stack([n[:, 0], -n[:, 2], n[:, 1]], 1)
            for k in ("uv", "uv2"):
                if k in a:
                    u = s.le(a[k], nv * 2).reshape(-1, 2); r[k] = np.stack([u[:, 0], 1 - u[:, 1]], 1)
            if "cor" in a:
                r["cor"] = s.le(a["cor"], nv * 4).reshape(-1, 4)
            f = s.le(a["i"], a["ni"], "i4").reshape(-1, 3) if "i" in a else np.arange(nv).reshape(-1, 3)
            r["f"] = f[:, ::-1]
            sai.append(r)
        return sai

    def malha(s, i, mats):
        ch = (i, tuple(mats))
        if ch in s._malha:
            return s._malha[ch]
        ss = s.arrays(i)
        me = faz_malha(f"m{i}_{(s.d['malhas'][i]['arq'] or 'x').split('/')[-1].split('.')[0]}", ss, [s.material(m) for m in mats])
        s._malha[ch] = me
        return me

    def instancias(s, n):
        """[(matriz 4x4 do Blender, cor, dados)] de um nó, simples ou múltiplo."""
        def M(t):
            return np.array(((t[0], t[3], t[6], t[9]), (t[1], t[4], t[7], t[10]), (t[2], t[5], t[8], t[11]), (0, 0, 0, 1)), dtype=float)
        base = M(n["t"])
        c, ci = np.array(C), np.array(CI)
        if "multi" not in n:
            return [(c @ base @ ci, None, None)]
        a = s.le(n["multi"]["em"], n["multi"]["n"] * 20).reshape(-1, 20)
        return [(c @ base @ M(q) @ ci, q[12:16], q[16:20]) for q in a]

    def poe(s, n, col, filtro=None):
        me, obs = None, []
        for k, (m, cor, dado) in enumerate(s.instancias(n)):
            if filtro and not filtro(Vector(m[:3, 3])):
                continue
            me = me or s.malha(n["malha"], n["mats"])
            o = bpy.data.objects.new(n["peca"] or "no", me)
            o.matrix_world = Matrix(m)
            for p in ("cor_parede", "cor_tinta", "cor"):
                if p in n:
                    o[p] = [float(x) for x in lin(n[p])]
            o["lampada"] = float(n.get("lampada", 1.0))
            if "container" in n["shaders"] and dado is not None:
                o["copia"] = [float(x) for x in dado[:3]]; o["marca"] = float(dado[3]); o["acaso"] = [float(x) for x in np.random.default_rng(int(abs(m[0, 3] * 131 + m[1, 3] * 17 + m[2, 3] * 7))).random(3)]
            elif cor is not None and n["multi"]["cores"]:
                o["cor"] = [float(x) for x in cor[:3]]
            col.objects.link(o)
            obs.append(o)
        return obs


def faz_malha(nome, ss, mats):
    v = np.concatenate([a["v"] for a in ss]); of = np.cumsum([0] + [len(a["v"]) for a in ss])
    f = np.concatenate([a["f"] + o for a, o in zip(ss, of)])
    me = bpy.data.meshes.new(nome)
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype("f4").ravel())
    me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.astype("i4").ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype="i4"))
    for k, nm in (("uv", "uv"), ("uv2", "uv2"), ("tam", "tam"), ("sorte", "sorte")):
        if any(k in a for a in ss):
            u = np.concatenate([a.get(k, np.zeros((len(a["v"]), 2), "f4")) for a in ss])
            me.uv_layers.new(name=nm).data.foreach_set("uv", u[f.ravel()].astype("f4").ravel())
    if any("cor" in a for a in ss):
        c = np.concatenate([a.get("cor", np.ones((len(a["v"]), 4), "f4")) for a in ss])
        me.color_attributes.new("cor", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.astype("f4").ravel())
    me.attributes.new("altura", "FLOAT", "POINT").data.foreach_set("value", (v[:, 2]).astype("f4"))
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", np.concatenate([np.full(len(a["f"]), i, "i4") for i, a in enumerate(ss)]))
    me.polygons.foreach_set("use_smooth", np.ones(len(f), "?"))
    me.update(calc_edges=True); me.validate(clean_customdata=False)
    if all("n" in a for a in ss) and len(me.vertices) == len(v):
        me.normals_split_custom_set_from_vertices(np.concatenate([a["n"] for a in ss]).astype("f4"))
    return me


# ------------------------------------------------------------------ céu, câmera e render

def zera():
    Aguas.ims = None; Telao.im = None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _imgs.clear()


SOIS = {}


def ceu_do_dia(nome, az, forca=1.0, luz=1.0, teto=6.0):
    """Céu fotografado com o sol no azimute pedido (graus, 0 = leste, 90 = norte) e a exposição igualada."""
    if not SOIS:
        SOIS.update(json.load(open(f"{DADOS}/sois.json")))
    q = SOIS[nome]
    return ceu(f"{DADOS}/ph/hdri/{nome}_puresky_8k.exr", q["az"] - az, forca * luz / q["difusa"], teto * q["difusa"])


def sol(az, el, forca=5.5, cor=(1.0, .74, .46), tam=.6):
    """Sol físico: azimute 0 = leste, 90 = norte."""
    l = bpy.data.lights.new("sol", "SUN"); l.energy, l.color, l.angle = forca, cor, math.radians(tam)
    o = bpy.data.objects.new("sol", l); bpy.context.scene.collection.objects.link(o)
    a, e = math.radians(az), math.radians(el)
    o.rotation_euler = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_euler()
    return o


def ceu(arq, giro=0.0, forca=1.0, teto=None):
    w = bpy.data.worlds.new("ceu"); bpy.context.scene.world = w; w.use_nodes = True
    t = w.node_tree; t.nodes.clear()
    e = t.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(arq)
    mp = t.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = math.radians(giro)
    tc = t.nodes.new("ShaderNodeTexCoord"); bg = t.nodes.new("ShaderNodeBackground"); o = t.nodes.new("ShaderNodeOutputWorld")
    t.links.new(tc.outputs["Generated"], mp.inputs[0]); t.links.new(mp.outputs[0], e.inputs[0]); t.links.new(bg.outputs[0], o.inputs[0])
    if teto:  # tira o disco do sol da fotografia: quem ilumina é a lâmpada, com sombra limpa
        x = t.nodes.new("ShaderNodeMix"); x.data_type, x.blend_type = "RGBA", "DARKEN"; x.inputs[0].default_value = 1
        t.links.new(e.outputs[0], x.inputs[6]); x.inputs[7].default_value = (teto, teto, teto, 1); t.links.new(x.outputs[2], bg.inputs[0])
    else:
        t.links.new(e.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = forca
    w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 2048
    return w


def render(largura, altura, amostras=48, threads=0):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = largura, altura, 100
    c = s.cycles
    c.device = "CPU"; c.samples = amostras; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.adaptive_min_samples = max(8, amostras // 3)
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "ACCURATE"
    c.max_bounces = 8; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 6; c.transparent_max_bounces = 24; c.volume_bounces = 0
    c.sample_clamp_indirect = 6.0; c.sample_clamp_direct = 0; c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = .5
    c.use_light_tree = True
    s.render.use_persistent_data = True
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"
    s.render.image_settings.file_format = "PNG"
    return s


def camera(de, para, lente=24.0, foco=None, f=2.8, sensor=36.0):
    s = bpy.context.scene
    cam = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", cam); s.collection.objects.link(o); s.camera = o
    cam.lens, cam.sensor_width, cam.clip_end, cam.clip_start = lente, sensor, 9000, .03
    o.location = de
    o.rotation_euler = (Vector(para) - Vector(de)).to_track_quat("-Z", "Y").to_euler()
    if foco:
        cam.dof.use_dof = True; cam.dof.focus_distance = foco; cam.dof.aperture_fstop = f
    return o
