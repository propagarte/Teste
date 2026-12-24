"""Base das construções do Distrito Neon: peças em duas partes (casca sempre visível e detalhe só de perto),
letreiros do atlas, vitrines com ambiente em profundidade e luz colorida pré-calculada."""
import json, os
from comum import *

NL = json.load(open(f"{AQUI}/neon_letreiros.json"))
LET, ANU = NL["letreiros"], NL["anuncios"]
ALBEDO.update({"pastilha": .45, "placa_fachada": .4, "concreto_forma": .45, "porta_enrolar": .45, "chapa_xadrez": .4, "telha_metal": .4, "granito": .2, "container": .4, "aluminio": .5,
               "plastico_escuro": .05, "plastico_claro": .7, "asfalto": .08, "calcada": .3, "cromo": .6, "cromo_escuro": .2, "azul_caixa": .3, "toldo": .4, "zinco": .3})
ROSA, CIANO, AMBAR, VERDE, ROXO, VERM, AZUL, BRANCO, LIMAO = (1, .06, .32), (.05, .72, 1), (1, .42, .06), (.05, 1, .35), (.45, .12, 1), (1, .05, .03), (.08, .22, 1), (1, .85, .68), (.6, 1, .08)
QUENTE, FRIO = (1, .66, .36), (.80, .90, 1)
VITRINE = [(.55, .16, .22), (.85, .42, .20), (.72, .80, .85), (.62, .38, .20), (.42, .20, .75), (.62, .78, .92), (.72, .62, .48), (.72, .88, .80), (.6, .4, .25), (.45, .3, .4), (.6, .5, .3), (.5, .6, .75), (.4, .55, .7), (.6, .45, .3), (.6, .3, .2), (.4, .6, .5)]
MIN = [(.02, .02), (.08, .02), (.08, .08), (.02, .08)]


class Peca(Malha):
    def __init__(self, nome):
        super().__init__(nome)
        self.det = []       # por face: verdadeiro = só aparece de perto
        self._d = False
        self.fontes = []    # superfícies luminosas: centro, normal, área, cor (para iluminar o chão e as lâmpadas reais)
        self.lamp = []      # lâmpadas pontuais: posição, potência, cor
        self._cm = None

    def face(self, *a, **k):
        super().face(*a, **k)
        self.det.append(self._d)

    def detalhe(self):
        p = self

        class C:
            def __enter__(s):
                s.v, p._d = p._d, True

            def __exit__(s, *a):
                p._d = s.v
        return C()

    def mini(self):
        if self._cm is None:
            self._cm = self.carta(.1, .1)
        return self._cm

    def plano(self, a, b, c, d, mat, u0=0, v0=0, u1=1, v1=1, col=False, cor=None):
        """Quadrilátero com UV livre e sem lugar próprio no atlas de luz."""
        self.face([a, b, c, d], mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], MIN, self.mini(), cores=[cor] * 4 if cor else None)
        if col:
            self.colide([a, b, c, d])

    def fonte(self, c, n, area, cor, forca=1.0):
        P, r = self.P(c), self.tf[-1].to_3x3()
        N = r @ Vector(n)
        self.fontes.append([*godot(P), *godot(N), round(area, 2), *[round(v * forca, 3) for v in cor]])

    # ---- luz e publicidade
    def letreiro(self, nome, x, y, z, larg=None, prof=.10, dupla=False, caixa=True):
        """Centro (x, z), encostado no plano y, de frente para -Y. dupla: duas faces (placa saliente)."""
        q = LET[nome]
        w, h = q["w"], q["h"]
        if larg:
            w, h = larg, h * larg / w
        u0, y0, u1, y1 = q["r"]
        X0, X1, Z0, Z1 = x - w / 2, x + w / 2, z - h / 2, z + h / 2
        if caixa:
            self.caixa(X0, y - prof, Z0, X1, y, Z1, "plastico_escuro", sem="y" + ("Y" if dupla else ""), mini=True)
        self.plano((X0, y - prof - .004, Z0), (X1, y - prof - .004, Z0), (X1, y - prof - .004, Z1), (X0, y - prof - .004, Z1), "neon_letreiros", u0, 1 - y1, u1, 1 - y0)
        self.fonte((x, y - prof - .05, z), (0, -1, 0), w * h, q["cor"], 3.0)
        if dupla:
            self.plano((X1, y + .004, Z0), (X0, y + .004, Z0), (X0, y + .004, Z1), (X1, y + .004, Z1), "neon_letreiros", u0, 1 - y1, u1, 1 - y0)
            self.fonte((x, y + .05, z), (0, 1, 0), w * h, q["cor"], 3.0)
        return h

    def saliente(self, nome, x, y, z, alt=None, folga=.35):
        """Letreiro vertical de duas faces, saindo da parede do plano y para a rua."""
        q = LET[nome]
        w, h = q["w"], q["h"]
        if alt:
            w, h = w * alt / h, alt
        with self.em(x, y - folga, z, 90):
            # depois do giro: +X local aponta para +Y do prédio; a placa fica no plano perpendicular à parede
            self.letreiro(nome, -w / 2, .06, 0, larg=w, prof=.12, dupla=True)
        for s in (-1, 1):
            self.caixa(x - .03, y - folga - .02, z + s * h * .36 - .03, x + .03, y, z + s * h * .36 + .03, "ferro", mini=True)

    def anuncio(self, i, x, y, z, w, h, quadro=True):
        if quadro:
            self.caixa(x - w / 2 - .12, y - .22, z - h / 2 - .12, x + w / 2 + .12, y, z + h / 2 + .12, "plastico_escuro", mini=True)
            y -= .22
        self.plano((x - w / 2, y - .01, z - h / 2), (x + w / 2, y - .01, z - h / 2), (x + w / 2, y - .01, z + h / 2), (x - w / 2, y - .01, z + h / 2), "painel_led", i + .001, 0, i + .999, 1)
        self.fonte((x, y - .1, z), (0, -1, 0), w * h, ANU[i], 1.6)

    def neon(self, pts, cor, r=.022, seg=6, fecha=False):
        """Tubo luminoso por uma linha de pontos."""
        antes, self.tinta = self.tinta, (*cor, 1)
        P = list(pts) + ([pts[0]] if fecha else [])
        for a, b in zip(P, P[1:]):
            self.tubo(a, b, r, r, "neon_tubo", seg, mini=True)
            c = [(p + q) / 2 for p, q in zip(a, b)]
            self.fontes.append([*godot(self.P(c)), 0, 0, 0, round((Vector(b) - Vector(a)).length * r * 14, 3), *[round(v * 3, 3) for v in cor]])
        self.tinta = antes

    def barra_led(self, x0, y0, z0, x1, y1, z1, cor):
        antes, self.tinta = self.tinta, (*cor, 1)
        self.caixa(x0, y0, z0, x1, y1, z1, "neon_tubo", mini=True)
        d = sorted((x1 - x0, y1 - y0, z1 - z0))
        self.fontes.append([*godot(self.P(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))), 0, 0, 0, round(d[2] * max(d[1], .03) * 2, 3), *[round(v * 3, 3) for v in cor]])
        self.tinta = antes

    def lampada(self, p, e, cor=QUENTE):
        self.lamp.append((tuple(self.P(p)), e, cor))

    # ---- fachadas
    def fachada(self, x0, x1, y, z0, z1, tipo, du=0.0, col=True, lado="y"):
        """Parede com janelas desenhadas em profundidade. lado: y frente, Y fundo, x esquerda, X direita (y = posição do plano)."""
        q = {"y": ((x0, y), (x1, y)), "Y": ((x1, y), (x0, y)), "x": ((y, x1), (y, x0)), "X": ((y, x0), (y, x1))}[lado]
        (ax, ay), (bx, by) = q
        L = abs(x1 - x0)
        du += {"y": 0, "Y": 200, "x": 400, "X": 600}[lado]
        self.plano((ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1), "fachada_" + tipo, du, 0, du + L, z1 - z0, col)

    def torre(self, w, d, z0, z1, tipo, chanfro=0.0):
        for lado, a, b, p in (("y", -w / 2, w / 2, -d / 2), ("Y", -w / 2, w / 2, d / 2), ("x", -d / 2, d / 2, -w / 2), ("X", -d / 2, d / 2, w / 2)):
            self.fachada(a + chanfro, b - chanfro, p, z0, z1, tipo, lado=lado)

    def vitrine(self, x0, x1, y, z0, z1, comodo):
        """Vidro da loja com o ambiente atrás. O índice do ambiente vai na parte inteira de U."""
        self.plano((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), "vitrine", comodo + .001, 0, comodo + .999, 1, True)
        self.fonte(((x0 + x1) / 2, y - .05, (z0 + z1) / 2), (0, -1, 0), (x1 - x0) * (z1 - z0), VITRINE[comodo], .55)

    # ---- montagem
    def partes(self, res):
        """Um objeto para assar a luz e, depois, casca e detalhe separados para o jogo."""
        ob = self.objeto(res)
        return ob

    def separa(self, ob):
        import bmesh
        saida = []
        for det in (False, True):
            if not any(d == det for d in self.det):
                continue
            c = ob.copy()
            c.data = ob.data.copy()
            c.name = c.data.name = self.nome + ("_det" if det else "")
            bpy.context.scene.collection.objects.link(c)
            b = bmesh.new()
            b.from_mesh(c.data)
            b.faces.ensure_lookup_table()
            bmesh.ops.delete(b, geom=[f for f, d in zip(b.faces, self.det) if d != det], context="FACES")
            b.to_mesh(c.data)
            b.free()
            usados = sorted({p.material_index for p in c.data.polygons})  # o exportador ignora materiais sem face
            assert usados
            saida.append(c)
        return saida


def assa_neon(m, ob, res=1024, amostras=48, chao=True, denso=True):
    """Alfa = luz do céu com rebatidas; RGB = luz colorida dos letreiros, vitrines e lâmpadas (tudo em raiz quadrada)."""
    from PIL import Image
    from scipy.ndimage import median_filter
    t = time.time()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.max_bounces = sc.cycles.diffuse_bounces = 3
    sc.cycles.use_adaptive_sampling = False
    sc.world = sc.world or bpy.data.worlds.new("ceu")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background") or sc.world.node_tree.nodes.new("ShaderNodeBackground")
    img = bpy.data.images.new("luz", res, res, float_buffer=True)
    extras = []
    if chao:
        bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, -.002))
        g = bpy.context.object
        mt = Malha._mat("chao")
        mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.16, .16, .17, 1)
        g.data.materials.append(mt)
        extras.append(g)
    atl = bpy.data.images.load(f"{AQUI}/../jogo/texturas/neon_letreiros.webp")
    luzes = []
    for mt in ob.data.materials:
        nt, n = mt.node_tree, mt.name.split(".")[0]
        b = nt.nodes["Principled BSDF"]
        if n in ("vidro", "vidro_escuro"):
            tr = nt.nodes.new("ShaderNodeBsdfTransparent")
            nt.links.new(tr.outputs[0], nt.nodes["Material Output"].inputs[0])
        elif n in ("neon_letreiros", "neon_tubo", "painel_led", "vitrine", "neon_teto", "luz_fria", "luz_quente") or n.startswith("fachada_"):
            b.inputs["Base Color"].default_value = (.05, .05, .05, 1)
            if n == "neon_letreiros":
                e = nt.nodes.new("ShaderNodeTexImage")
                e.image = atl
                uv = nt.nodes.new("ShaderNodeUVMap")
                uv.uv_map = "UV0"
                nt.links.new(uv.outputs[0], e.inputs[0])
                nt.links.new(e.outputs[0], b.inputs["Emission Color"])
                f = 7.0
            elif n == "neon_tubo":
                e = nt.nodes.new("ShaderNodeVertexColor")
                e.layer_name = "Cor"
                nt.links.new(e.outputs[0], b.inputs["Emission Color"])
                f = 9.0
            else:
                b.inputs["Emission Color"].default_value = {"painel_led": (.6, .35, .45, 1), "vitrine": (.9, .62, .42, 1), "luz_fria": (*FRIO, 1), "luz_quente": (*QUENTE, 1)}.get(n, (.8, .6, .4, 1))
                f = {"painel_led": 1.6, "vitrine": 1.1, "luz_fria": 5.0, "luz_quente": 5.0}.get(n, .10)
            luzes.append((b, f))
        no = nt.nodes.new("ShaderNodeTexImage")
        no.image = img
        uvn = nt.nodes.new("ShaderNodeUVMap")
        uvn.uv_map = "UV1"
        nt.links.new(uvn.outputs[0], no.inputs[0])
        nt.nodes.active = no
    lamp = []
    for p, e, c in m.lamp:
        li = bpy.data.lights.new("l", "POINT")
        li.energy, li.shadow_soft_size, li.color = e, .12, c
        o = bpy.data.objects.new("l", li)
        o.location = p
        sc.collection.objects.link(o)
        lamp.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    ob.data.uv_layers.active = ob.data.uv_layers["UV1"]
    r = []
    for ceu in (True, False):
        bg.inputs[0].default_value, bg.inputs[1].default_value = (1, 1, 1, 1), 1.0 if ceu else 0.0
        for o in lamp:
            o.hide_render = ceu
        for b, f in luzes:
            b.inputs["Emission Strength"].default_value = 0 if ceu else f
        sc.cycles.samples = amostras // 2 if ceu else amostras
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=4, use_clear=True)
        a = np.empty(res * res * 4, dtype=np.float32)
        img.pixels.foreach_get(a)
        a = a.reshape(res, res, 4)[::-1, :, :3]
        r.append(np.dstack([median_filter(a[..., k], 3) for k in range(3)]))
    ceu, neon = np.clip(r[0].mean(2) * 1.15, 0, 1), np.clip(r[1] / 2.0, 0, 1)
    out = np.dstack([np.sqrt(neon), np.sqrt(ceu)])
    Image.fromarray((out * 255 + .5).astype("uint8"), "RGBA").save(f"{SAIDA}/{m.nome}_luz.webp", quality=90, method=6, exact=True)
    for o in extras + lamp:
        bpy.data.objects.remove(o, do_unlink=True)
    ob.data.uv_layers.active = ob.data.uv_layers["UV0"]
    print(f"  luz {m.nome}: {time.time() - t:.0f}s, {m.densidade:.0f} px/m", flush=True)


def previa_noite(ob, arq, olho, alvo, res=(960, 600), lente=28, amostras=20):
    """Conferência noturna: letreiros com a textura de verdade, janelas em cor chapada."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = amostras, True
    sc.render.resolution_x, sc.render.resolution_y = res
    atl = bpy.data.images.load(f"{AQUI}/../jogo/texturas/neon_letreiros.webp")
    amb = bpy.data.images.load(f"{AQUI}/../jogo/texturas/neon_interiores.webp") if os.path.exists(f"{AQUI}/../jogo/texturas/neon_interiores.webp") else None
    CO = {"plastico_escuro": (.03, .03, .035), "ferro": (.04, .04, .045), "tijolo": (.35, .16, .11), "toldo": (.5, .06, .05), "azul_caixa": (.05, .2, .55), "vidro": (.02, .03, .04)}
    for mt in ob.data.materials:
        nt, n = mt.node_tree, mt.name.split(".")[0]
        b = nt.nodes["Principled BSDF"]
        if n in CO:
            b.inputs["Base Color"].default_value = (*CO[n], 1)
        if n == "neon_letreiros":
            e = nt.nodes.new("ShaderNodeTexImage")
            e.image = atl
            nt.links.new(e.outputs[0], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = 5
        elif n == "neon_tubo":
            e = nt.nodes.new("ShaderNodeVertexColor")
            e.layer_name = "Cor"
            nt.links.new(e.outputs[0], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = 8
        elif n in ("vitrine", "painel_led", "luz_fria", "luz_quente") or n.startswith("fachada_"):
            if n.startswith("fachada_"):  # grade simples só para ver a escala dos andares
                br = nt.nodes.new("ShaderNodeTexBrick")
                br.offset = 0
                for k, v in (("Scale", 1.0), ("Brick Width", 3.2), ("Row Height", 3.2), ("Mortar Size", .5)):
                    br.inputs[k].default_value = v
                br.inputs["Color1"].default_value, br.inputs["Color2"].default_value, br.inputs["Mortar"].default_value = (.9, .6, .3, 1), (.1, .12, .2, 1), (0, 0, 0, 1)
                uv = nt.nodes.new("ShaderNodeUVMap")
                uv.uv_map = "UV0"
                nt.links.new(uv.outputs[0], br.inputs["Vector"])
                nt.links.new(br.outputs[0], b.inputs["Emission Color"])
                b.inputs["Base Color"].default_value = (.15, .15, .17, 1)
                b.inputs["Emission Strength"].default_value = .6
            else:
                b.inputs["Emission Color"].default_value = {"vitrine": (.9, .55, .3, 1), "painel_led": (.8, .2, .5, 1)}.get(n, (1, .9, .8, 1))
                b.inputs["Emission Strength"].default_value = 1.5
    for p, e, c in ob.get("lamp_", []):
        pass
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background") or sc.world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.12, .14, .30, 1), .55
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, -.01))
    mt = Malha._mat("chao")
    mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.05, .05, .055, 1)
    mt.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .22
    bpy.context.object.data.materials.append(mt)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = lente
    cam.location = olho
    cam.rotation_euler = (Vector(alvo) - Vector(olho)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = .4
    sc.render.filepath = arq
    bpy.ops.render.render(write_still=True)
