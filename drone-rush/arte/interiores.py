"""Ambientes vistos pelas janelas do Distrito Neon: 16 cômodos modelados e fotografados de frente.
O jogo usa a imagem com paralaxe (o cômodo parece ter fundo), sem geometria extra.
A câmera fica à distância igual à profundidade do cômodo: a parede do fundo ocupa metade da imagem.
Uso: python interiores.py [índices]  -> pasta de trabalho; python interiores.py --junta -> jogo/texturas/neon_interiores.webp"""
import math, os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
TMP = os.environ.get("TMP_INT", "/tmp/interiores")
N = 512
NOMES = ["boteco", "ramen", "mercadinho", "livraria", "fliperama", "lavanderia", "barbearia", "farmacia", "sala", "quarto", "cozinha", "escritorio", "reuniao", "atelie", "hotel", "academia"]


def junta():
    from PIL import Image
    a = Image.new("RGB", (4 * N, 4 * N))
    for i in range(16):
        im = np.asarray(Image.open(f"{TMP}/{i}.png").convert("RGB").resize((N, N), Image.LANCZOS), float) / 255
        im = im ** (np.log(np.clip(im.mean(), .30, .52)) / np.log(im.mean()))  # nenhum cômodo escuro demais nem estourado
        a.paste(Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8")), (i % 4 * N, i // 4 * N))
    a.save(f"{AQUI}/../jogo/texturas/neon_interiores.webp", quality=90, method=6)


if "--junta" in sys.argv:
    junta()
    sys.exit()

import bpy
from mathutils import Euler, Vector


class Comodo:
    def __init__(self, i, w, h, d, piso, parede, teto=(.8, .8, .78)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.i, self.w, self.h, self.d = i, w, h, d
        self.r = np.random.default_rng(100 + i)
        self.mats = {}
        self.V, self.Fa, self.Mi, self.Li = [], [], [], []
        t = .05
        self.c(0, 0, -t, w, d, 0, piso, rug=.35)
        self.c(0, 0, h, w, d, h + t, teto)
        self.c(-t, 0, 0, 0, d, h, parede)
        self.c(w, 0, 0, w + t, d, h, parede)
        self.c(0, d, 0, w, d + t, h, parede)

    def mat(self, cor, luz, rug):
        k = (tuple(round(v, 3) for v in cor), luz, rug)
        if k not in self.mats:
            m = bpy.data.materials.new("m")
            m.use_nodes = True
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (*cor, 1)
            b.inputs["Roughness"].default_value = rug
            if luz:
                b.inputs["Emission Color"].default_value = (*cor, 1)
                b.inputs["Emission Strength"].default_value = luz
            self.mats[k] = (len(self.mats), m)
        return self.mats[k][0]

    def _malha(self, v, f, cor, luz, rug, liso=False):
        b = len(self.V)
        m = self.mat(cor, luz, rug)
        self.V += v
        self.Fa += [tuple(b + i for i in q) for q in f]
        self.Mi += [m] * len(f)
        self.Li += [liso] * len(f)

    def c(self, x0, y0, z0, x1, y1, z1, cor, luz=0, rug=.6):
        v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        self._malha(v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], cor, luz, rug)

    def cil(self, x, y, z, r, h, cor, luz=0, rug=.4, eixo="z", r2=None):
        r2, n = r if r2 is None else r2, 24
        v = []
        for q, t in ((r, 0), (r2, 1)):
            for k in range(n):
                a = 2 * math.pi * k / n
                ca, sa = q * math.cos(a), q * math.sin(a)
                v.append((x + ca, y + sa, z + t * h) if eixo == "z" else (x + ca, y + h / 2 - t * h, z + sa))
        self._malha(v, [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], cor, luz, rug, True)
        self._malha(v, [tuple(range(n))[::-1], tuple(range(n, 2 * n))], cor, luz, rug)

    def bola(self, x, y, z, r, cor, luz=0, rug=.5, esc=(1, 1, 1), giro=None, n=16):
        v, f = [], []
        for i in range(n // 2 + 1):
            t = math.pi * i / (n // 2)
            for k in range(n):
                a = 2 * math.pi * k / n
                q = Vector((r * esc[0] * math.sin(t) * math.cos(a), r * esc[1] * math.sin(t) * math.sin(a), r * esc[2] * math.cos(t)))
                q = giro @ q if giro else q
                v.append((x + q.x, y + q.y, z + q.z))
        for i in range(n // 2):
            for k in range(n):
                f.append((i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n))
        self._malha(v, f, cor, luz, rug, True)

    def viva(self, s=.75, v=.8):
        import colorsys
        return colorsys.hsv_to_rgb(int(self.r.integers(0, 14)) / 14, s, v)  # paleta curta: poucos materiais, render rápido

    def garrafas(self, x0, x1, y, z, h=.28):
        x = x0
        while x < x1:
            c = self.viva(.8, .5)
            self.cil(x, y, z, .035, h * .65, c, .15, .1)
            self.cil(x, y, z + h * .62, .014, h * .38, c, 0, .1)
            x += self.r.uniform(.09, .13)

    def estante(self, x0, y0, x1, y1, z1, linhas, tipo, cor=(.18, .10, .06)):
        self.c(x0, y0, 0, x1, y1, z1, tuple(v * .5 for v in cor))
        for k in range(linhas):
            z = .12 + (z1 - .1) * k / linhas
            lado = x1 - x0 > y1 - y0
            self.c(x0 - .02, y0 - .14, z - .02, x1 + .02, y1 + (0 if lado else .0), z, cor)
            alto = (z1 - .1) / linhas - .05
            if lado:
                a = x0 + .03
                while a < x1 - .05:
                    L = self.r.uniform(.04, .07) if tipo == "livro" else self.r.uniform(.09, .17)
                    self.c(a, y0 - .12, z, a + L - .008, y0, z + alto * self.r.uniform(.6, .95), self.viva(.65, .55), 0, .7)
                    a += L

    def luminaria(self, x, y, z, cor, forca, r=.14):
        self.cil(x, y, z + .12, .008, self.h - z - .12, (.02, .02, .02))
        self.cil(x, y, z, r, .16, (.05, .05, .05), r2=.03)
        self.bola(x, y, z, .05, cor, forca)

    def banco(self, x, y, h=.72, cor=(.35, .05, .04)):
        self.cil(x, y, 0, .03, h, (.6, .6, .6), rug=.2)
        self.cil(x, y, h, .17, .07, cor)

    def planta(self, x, y, h=1.0):
        self.cil(x, y, 0, .15, .32, (.55, .28, .16))
        for k in range(26):
            a, e = self.r.uniform(0, 6.28), self.r.uniform(.3, 1.3)
            self.bola(x + math.cos(a) * h * .26 * math.cos(e), y + math.sin(a) * h * .26 * math.cos(e), .32 + h * .55 * math.sin(e), 1, (.05, .24, .06), esc=(.13, .045, .015),
                      giro=Euler((self.r.uniform(-1, 1), self.r.uniform(-1, 1), a)).to_matrix(), n=8)

    def tira(self, x0, y0, z0, x1, y1, z1, cor, f=14):
        self.c(x0, y0, z0, x1, y1, z1, cor, f)

    def foto(self):
        sc = bpy.context.scene
        me = bpy.data.meshes.new("c")
        me.from_pydata(self.V, [], self.Fa)
        for _, mt in self.mats.values():
            me.materials.append(mt)
        me.polygons.foreach_set("material_index", self.Mi)
        me.polygons.foreach_set("use_smooth", self.Li)
        sc.collection.objects.link(bpy.data.objects.new("c", me))
        sc.render.engine = "CYCLES"
        sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 22, True, 4
        sc.render.resolution_x, sc.render.resolution_y = int(400 * self.w / self.h), 400
        w = bpy.data.worlds.new("w")
        sc.world = w
        w.use_nodes = True
        bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
        bg.inputs[0].default_value, bg.inputs[1].default_value = (.35, .3, .5, 1), .12
        cam = bpy.data.cameras.new("c")
        cam.angle = 2 * math.atan(self.w / 2 / self.d)
        cam.sensor_fit = "HORIZONTAL"
        cam.clip_start = self.d * .98
        o = bpy.data.objects.new("c", cam)
        o.location, o.rotation_euler = (self.w / 2, -self.d, self.h / 2), (math.pi / 2, 0, 0)
        sc.collection.objects.link(o)
        sc.camera = o
        sc.view_settings.view_transform = "Filmic"
        sc.view_settings.look = "Medium High Contrast"
        sc.view_settings.exposure = .55
        os.makedirs(TMP, exist_ok=True)
        sc.render.filepath = f"{TMP}/{self.i}.png"
        bpy.ops.render.render(write_still=True)


QUENTE, FRIO, ROSA, CIANO = (1, .62, .30), (.85, .93, 1), (1, .08, .35), (.05, .75, 1)


def faz(i):
    n = NOMES[i]
    loja = i < 8
    W, H, D = (4.6, 3.1, 4.6) if loja else (3.2, 2.7, 3.6)
    if n == "boteco":
        k = Comodo(i, W, H, D, (.10, .07, .05), (.16, .05, .07), (.05, .04, .05))
        k.c(.5, 2.5, 0, 4.2, 3.0, 1.05, (.20, .09, .04)); k.c(.4, 2.42, 1.05, 4.3, 3.05, 1.11, (.35, .18, .08), 0, .2)
        for z in (1.35, 1.80, 2.25):
            k.c(.4, 4.25, z - .03, 4.2, 4.58, z, (.25, .13, .06)); k.garrafas(.5, 4.15, 4.42, z)
        k.tira(.4, 4.5, 2.66, 4.2, 4.55, 2.70, ROSA, 30); k.tira(.4, 2.40, .98, 4.3, 2.42, 1.01, ROSA, 14)
        for x in (.9, 1.6, 2.3, 3.0, 3.7):
            k.banco(x, 2.05)
        for x in (1.1, 2.3, 3.5):
            k.luminaria(x, 2.7, 2.0, QUENTE, 60)
    elif n == "ramen":
        k = Comodo(i, W, H, D, (.16, .12, .09), (.30, .17, .09), (.12, .08, .05))
        k.c(.3, 2.2, 0, 4.3, 2.8, 1.0, (.45, .24, .10)); k.c(.25, 2.1, 1.0, 4.35, 2.85, 1.06, (.55, .32, .14), 0, .25)
        for x in range(7):
            k.c(.35 + x * .57, 4.5, 1.75, .82 + x * .57, 4.58, 2.45, (.9, .82, .62), .8)
            for z in range(4):
                k.c(.42 + x * .57, 4.46, 1.88 + z * .13, .42 + x * .57 + .3, 4.5, 1.92 + z * .13, (.5, .04, .03))
        for x in (.7, 1.6, 2.5, 3.4, 4.1):
            k.bola(x, 2.2, 2.35, .19, (1, .16, .05), 7)
        for x in (.8, 1.6, 2.4, 3.2, 3.9):
            k.banco(x, 1.7, .7, (.5, .3, .12)); k.cil(x, 2.4, 1.06, .10, .07, (.9, .9, .88), r2=.13)
        k.c(.4, 4.0, 0, 4.2, 4.5, .95, (.6, .6, .62), 0, .25)
        for x in (1.0, 2.0, 3.1):
            k.cil(x, 4.2, .95, .2, .35, (.75, .75, .77), 0, .2)
        k.tira(.3, 3.5, 3.02, 4.3, 3.6, 3.06, QUENTE, 26)
    elif n == "mercadinho":
        k = Comodo(i, W, H, D, (.62, .62, .60), (.75, .78, .78))
        k.estante(.08, 4.05, 4.5, 4.3, 2.1, 5, "caixa", (.75, .75, .76))
        for y in (1.4, 2.7):
            k.c(1.5, y, 0, 3.1, y + .3, 1.4, (.7, .7, .7))
            for z in range(3):
                x = 1.52
                while x < 3.0:
                    L = k.r.uniform(.09, .16); k.c(x, y - .1, .12 + z * .43, x + L - .01, y, .12 + z * .43 + k.r.uniform(.2, .34), k.viva(.8, .8)); x += L
        for y in np.arange(.6, 4.0, .7):  # geladeiras
            k.c(.0, y, .1, .55, y + .64, 2.1, (.75, .9, 1), 1.6)
            for z in range(5):
                for q in range(4):
                    k.c(.5, y + .05 + q * .14, .2 + z * .37, .6, y + .15 + q * .14, .46 + z * .37, k.viva(.8, .7))
        k.estante(4.3, .8, 4.55, 3.9, 1.9, 4, "x", (.75, .75, .76))
        for y in np.arange(.85, 3.8, .16):
            for z in range(4):
                k.c(4.18, y, .14 + z * .45, 4.3, y + .13, .14 + z * .45 + k.r.uniform(.2, .33), k.viva(.8, .75))
        for y in (1, 2.4, 3.8):
            k.tira(.8, y, 3.03, 3.8, y + .14, 3.07, FRIO, 16)
    elif n == "livraria":
        k = Comodo(i, W, H, D, (.22, .12, .06), (.20, .16, .12), (.25, .22, .18))
        k.estante(.1, 4.2, 4.5, 4.5, 2.6, 7, "livro")
        for y0 in (1.0,):
            for lado in (0, 1):
                x = .0 if lado == 0 else 4.3
                k.c(x, y0, 0, x + .3, 4.2, 2.5, (.12, .07, .04))
                for z in range(7):
                    y = y0 + .03
                    while y < 4.1:
                        L = k.r.uniform(.04, .08); xx = .3 if lado == 0 else 4.18
                        k.c(xx - .02, y, .1 + z * .345, xx + .12, y + L - .008, .1 + z * .345 + k.r.uniform(.2, .3), k.viva(.6, .5)); y += L
        k.c(1.4, 1.8, 0, 3.2, 2.7, .75, (.28, .15, .07))
        for q in range(16):
            x, y = 1.5 + (q % 8) * .21, 1.9 + (q // 8) * .4; k.c(x, y, .75, x + .17, y + .26, .75 + k.r.uniform(.03, .2), k.viva(.6, .6))
        for x in (1.5, 3.1):
            k.luminaria(x, 2.3, 2.1, QUENTE, 90, .2)
        k.luminaria(2.3, 3.8, 2.3, QUENTE, 60)
    elif n == "fliperama":
        k = Comodo(i, W, H, D, (.05, .03, .09), (.09, .04, .16), (.02, .02, .03))
        for q in range(5):
            x = .25 + q * .86; c = k.viva(.9, .5)
            k.c(x, 3.6, 0, x + .72, 4.4, .95, c); k.c(x, 3.9, .95, x + .72, 4.4, 1.9, c); k.c(x + .08, 3.86, 1.02, x + .64, 3.9, 1.5, k.viva(.7, .9), 5); k.c(x, 3.62, 1.62, x + .72, 3.9, 1.88, k.viva(.9, .9), 4); k.c(x + .1, 3.58, .9, x + .62, 3.75, .97, (.05, .05, .05))
        for y in (.9, 1.8, 2.7):
            for x, s in ((.0, 1), (3.95, -1)):
                c = k.viva(.9, .45); k.c(x, y, 0, x + .65, y + .7, 1.8, c); a = x + .65 if s > 0 else x - .03; k.c(a, y + .08, 1.0, a + .03, y + .62, 1.45, k.viva(.7, .9), 5)
        k.tira(.1, 4.52, 2.4, 4.5, 4.56, 2.45, CIANO, 30); k.tira(.02, .3, 2.6, .06, 4.4, 2.65, ROSA, 22); k.tira(4.54, .3, 2.6, 4.58, 4.4, 2.65, ROSA, 22)
    elif n == "lavanderia":
        k = Comodo(i, W, H, D, (.75, .75, .73), (.55, .72, .82))
        for linha in range(2):
            for q in range(6):
                x, z = .25 + q * .70, .08 + linha * .98
                k.c(x, 3.9, z, x + .66, 4.55, z + .94, (.88, .88, .88), 0, .3); k.cil(x + .33, 3.88, z + .44, .25, .05, (.6, .6, .62), 0, .2, "y"); k.cil(x + .33, 3.84, z + .44, .19, .03, (.10, .22, .34), .3, .05, "y"); k.c(x + .08, 3.88, z + .80, x + .58, 3.9, z + .89, (.1, .5, .9), 1.5)
        k.c(1.3, 1.7, .42, 3.3, 2.2, .48, (.95, .55, .1)); k.c(1.4, 1.75, 0, 1.5, 2.1, .42, (.3, .3, .3)); k.c(3.1, 1.75, 0, 3.2, 2.1, .42, (.3, .3, .3))
        k.c(4.2, 1.2, 0, 4.6, 2.1, 1.9, (.8, .1, .1), .4)
        for y in (.9, 2.4, 3.6):
            k.tira(.5, y, 3.03, 4.1, y + .16, 3.07, FRIO, 14)
    elif n == "barbearia":
        k = Comodo(i, W, H, D, (.55, .55, .53), (.10, .22, .22), (.2, .2, .2))
        for a in range(9):
            for b in range(9):
                if (a + b) % 2:
                    k.c(a * .512, b * .512, 0, a * .512 + .512, b * .512 + .512, .004, (.04, .04, .04), 0, .2)
        k.c(.2, 4.2, .85, 4.4, 4.58, .92, (.3, .16, .07))
        for x in (.5, 1.9, 3.3):
            k.c(x, 4.52, 1.1, x + .8, 4.56, 2.2, (.75, .82, .85), 0, .03)
            for s in (-.08, .84):
                k.tira(x + s, 4.48, 1.15, x + s + .05, 4.52, 2.15, QUENTE, 16)
            c = (.45, .04, .04); k.cil(x + .4, 3.1, 0, .22, .05, (.7, .7, .7), 0, .2); k.cil(x + .4, 3.1, .05, .06, .4, (.7, .7, .7), 0, .2); k.c(x + .1, 2.85, .45, x + .7, 3.4, .6, c); k.c(x + .1, 2.75, .6, x + .7, 2.88, 1.25, c); k.garrafas(x + .1, x + .75, 4.38, .92, .2)
        k.tira(1.2, 2, 3.03, 3.4, 2.1, 3.07, QUENTE, 16)
    elif n == "farmacia":
        k = Comodo(i, W, H, D, (.8, .8, .8), (.85, .88, .86))
        k.estante(.1, 4.2, 4.5, 4.45, 2.4, 6, "caixa", (.88, .9, .88)); k.c(1.0, 2.6, 0, 3.6, 3.1, 1.0, (.92, .95, .93), 0, .3); k.c(1.0, 2.58, .3, 3.6, 2.6, .8, (.05, .7, .35), 1.2)
        for s, x in ((0, .0), (1, 4.35)):
            k.c(x, .8, 0, x + .25, 3.6, 2.0, (.9, .9, .9))
            for z in range(5):
                for y in np.arange(.85, 3.5, .17):
                    xx = .25 if s == 0 else 4.22; k.c(xx, y, .1 + z * .38, xx + .12, y + .14, .1 + z * .38 + k.r.uniform(.15, .28), k.viva(.35, .9))
        k.c(2.05, 4.0, 2.62, 2.55, 4.05, 2.78, (.05, 1, .4), 6); k.c(2.22, 4.0, 2.45, 2.38, 4.05, 2.95, (.05, 1, .4), 6)
        for y in (1, 2.4, 3.6):
            k.tira(.6, y, 3.03, 4.0, y + .2, 3.07, FRIO, 13)
    elif n == "sala":
        k = Comodo(i, W, H, D, (.35, .20, .10), (.62, .52, .42))
        k.c(.4, 3.0, 0, 2.4, 3.5, .42, (.12, .22, .30)); k.c(.4, 3.35, .42, 2.4, 3.55, .85, (.12, .22, .30)); k.c(.7, 3.1, .42, 1.1, 3.3, .72, (.8, .4, .1)); k.c(.3, 1.6, .0, 2.5, 2.8, .015, (.5, .18, .15))
        k.c(1.0, 2.0, .3, 1.9, 2.5, .36, (.25, .14, .07)); k.c(.9, 3.56, 1.3, 2.0, 3.59, 2.0, (.7, .55, .3)); k.cil(2.8, 3.2, 0, .02, 1.4, (.1, .1, .1)); k.cil(2.8, 3.2, 1.35, .2, .28, QUENTE, 9, r2=.12)
        k.planta(.3, 2.6, .9); k.luminaria(1.5, 1.8, 2.0, QUENTE, 40)
    elif n == "quarto":
        k = Comodo(i, W, H, D, (.30, .18, .10), (.32, .30, .45))
        k.c(.8, 1.7, .1, 2.5, 3.5, .45, (.75, .72, .70)); k.c(.8, 1.6, .45, 2.5, 2.9, .52, (.35, .12, .30)); k.c(.75, 3.5, 0, 2.55, 3.58, 1.1, (.25, .13, .06))
        for x in (.9, 1.75):
            k.c(x, 3.05, .45, x + .65, 3.4, .62, (.9, .88, .85))
        for x in (.35, 2.85):
            k.c(x - .2, 3.1, 0, x + .2, 3.5, .5, (.25, .13, .06)); k.cil(x, 3.3, .5, .02, .2, (.3, .3, .3)); k.cil(x, 3.3, .66, .14, .2, QUENTE, 9, r2=.09)
        k.tira(.7, 3.56, 1.2, 2.6, 3.59, 1.23, ROSA, 16)
    elif n == "cozinha":
        k = Comodo(i, W, H, D, (.55, .52, .48), (.80, .76, .66))
        k.c(.1, 3.0, 0, 3.1, 3.58, .88, (.10, .30, .28)); k.c(.08, 2.95, .88, 3.12, 3.6, .93, (.75, .73, .70), 0, .2); k.c(.1, 3.25, 1.5, 2.2, 3.58, 2.3, (.10, .30, .28)); k.c(2.35, 2.9, 0, 3.05, 3.58, 1.9, (.8, .8, .8), 0, .25)
        for x in np.arange(.2, 2.2, .5):
            k.c(x + .4, 3.23, 1.55, x + .42, 3.25, 1.75, (.8, .7, .4))
        k.tira(.15, 3.27, 1.47, 2.2, 3.3, 1.49, QUENTE, 18); k.c(.9, 1.5, .7, 2.3, 2.3, .74, (.5, .3, .15)); k.cil(1.6, 1.9, 0, .05, .7, (.3, .3, .3)); k.luminaria(1.6, 1.9, 1.8, QUENTE, 55, .22); k.garrafas(.3, 1.0, 3.4, .93)
    elif n == "escritorio":
        k = Comodo(i, W, H, D, (.18, .20, .24), (.60, .62, .66), (.75, .77, .8))
        for y in (1.6, 2.9):
            k.c(.3, y, .72, 2.9, y + .6, .76, (.75, .72, .68))
            for x in (.6, 1.45, 2.3):
                k.c(x - .27, y + .4, .9, x + .27, y + .43, 1.24, (.3, .6, 1), 3); k.c(x - .28, y + .43, .88, x + .28, y + .45, 1.26, (.02, .02, .02)); k.c(x - .2, y - .45, .42, x + .2, y - .05, .5, (.05, .05, .06)); k.c(x - .2, y - .48, .5, x + .2, y - .42, 1.0, (.05, .05, .06))
        for y in (.8, 2.0, 3.1):
            for x in (.4, 1.9):
                k.tira(x, y, 2.66, x + .9, y + .3, 2.69, FRIO, 7)
    elif n == "reuniao":
        k = Comodo(i, W, H, D, (.12, .13, .16), (.30, .34, .40), (.6, .6, .62))
        k.c(.7, 1.6, .72, 2.5, 3.0, .77, (.25, .14, .07), 0, .2); k.c(.6, 3.55, 1.0, 2.6, 3.59, 2.1, (.15, .55, .9), 2.2)
        for t in range(4):
            k.c(.8, 3.52, 1.2 + t * .18, 1.4 + .25 * t, 3.55, 1.28 + t * .18, (1, 1, 1), 2)
        for y in (1.7, 2.2, 2.7):
            for x in (.35, 2.65):
                k.c(x - .18, y, .42, x + .18, y + .4, .5, (.8, .35, .08)); k.c(x - .2 if x < 1 else x + .15, y, .5, x - .15 if x < 1 else x + .2, y + .4, .95, (.8, .35, .08))
        k.tira(.8, 2.2, 2.4, 2.4, 2.28, 2.43, FRIO, 20)
    elif n == "atelie":
        k = Comodo(i, W, H, D, (.42, .30, .20), (.80, .78, .72))
        for q in range(7):
            x, z = .2 + (q % 4) * .75, 1.0 + (q // 4) * .85; k.c(x, 3.54, z, x + .6, 3.59, z + .7, k.viva(.7, .7)); k.c(x + .12, 3.52, z + .15, x + .4, 3.55, z + .5, k.viva(.8, .9))
        k.c(.3, 2.9, 0, 2.9, 3.4, .8, (.5, .33, .2)); k.planta(.5, 2.0, 1.4); k.planta(2.7, 2.3, 1.1); k.planta(2.2, 1.6, .7); k.luminaria(1.6, 2.4, 2.0, QUENTE, 60, .25)
        k.c(1.2, 1.8, .9, 1.9, 1.85, 1.7, (.9, .88, .8)); k.c(1.3, 1.78, 1.0, 1.8, 1.8, 1.55, (.1, .5, .6))
    elif n == "hotel":
        k = Comodo(i, W, H, D, (.30, .06, .08), (.42, .16, .12), (.4, .3, .25))
        k.c(.5, 1.8, .1, 2.7, 3.4, .5, (.85, .82, .78)); k.c(.5, 1.7, .5, 2.7, 2.3, .56, (.55, .30, .08)); k.c(.3, 3.45, 0, 2.9, 3.58, 1.5, (.45, .22, .08))
        for x in (.62, 1.72):
            k.c(x, 2.95, .5, x + .85, 3.35, .72, (.95, .93, .9))
        k.tira(.3, 3.4, 1.52, 2.9, 3.44, 1.55, QUENTE, 26); k.luminaria(.4, 2.8, 1.5, QUENTE, 40, .1); k.luminaria(2.8, 2.8, 1.5, QUENTE, 40, .1)
    else:  # academia
        k = Comodo(i, W, H, D, (.06, .06, .07), (.25, .27, .30), (.1, .1, .1))
        for x in (.5, 1.45, 2.4):
            k.c(x, 1.8, .1, x + .55, 3.1, .22, (.05, .05, .05)); k.c(x + .05, 3.0, .2, x + .1, 3.1, 1.3, (.7, .7, .7), 0, .2); k.c(x + .45, 3.0, .2, x + .5, 3.1, 1.3, (.7, .7, .7), 0, .2); k.c(x + .05, 2.98, 1.2, x + .5, 3.02, 1.45, (.1, .9, .6), 3)
        k.tira(.1, 3.54, 2.2, 3.1, 3.58, 2.25, (.4, 1, .1), 22); k.tira(.3, 1.0, 2.64, 2.9, 1.1, 2.68, FRIO, 18); k.tira(.3, 2.4, 2.64, 2.9, 2.5, 2.68, FRIO, 18)
    k.foto()


for a in [int(v) for v in sys.argv[1:]] or range(16):
    faz(a)
