"""Modelagem procedural no Blender: malhas com UV em metros, atlas de luz próprio e exportação GLB.

Convenções: metros, Z para cima no Blender, frente do objeto em -Y (vira +Z no Godot).
UV0 está em metros (o shader do jogo aplica a escala de cada material).
UV1 é o atlas de luz: R = luz do céu com rebatidas, G = luz das lâmpadas (ambos em raiz quadrada).
"""
import json, math, os, time
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "..", "jogo", "modelos")

ALBEDO = {  # refletância usada só no cálculo da luz rebatida
    "reboco": .78, "reboco_int": .74, "barra": .35, "pintura": .35, "madeira": .28, "barro": .33, "parede_pedra": .42,
    "laje_pedra": .42, "ladrilho": .5, "vidro": 0, "ferro": .08, "concreto": .5, "metal": .55, "tecido": .6,
    "tecido_a": .5, "tecido_b": .5, "luz": .8, "telao": .05, "pedra_rua": .35, "tijolo": .35,
}


def limpa():
    bpy.ops.wm.read_factory_settings(use_empty=True)


class Malha:
    def __init__(self, nome):
        self.nome = nome
        self.v, self.f, self.uv, self.n, self.m, self.luzuv, self.cor = [], [], [], [], [], [], []
        self.tinta = (1, 1, 1, 1)  # cor de vértice corrente
        self.usa_cor = False
        self.cartas = []  # (largura, altura) em metros
        self.cv, self.cf = [], []  # colisão simplificada
        self.tf = [Matrix.Identity(4)]
        self.luzes, self.vaos, self.volumes, self.pontos = [], [], [], {}

    # ---- transformações
    def empurra(self, m):
        self.tf.append(self.tf[-1] @ m)
        return self

    def tira(self):
        self.tf.pop()

    def em(self, x=0, y=0, z=0, giro=0.0, rx=0.0, ry=0.0):
        return _Bloco(self, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, "Z")
                      @ Matrix.Rotation(math.radians(ry), 4, "Y") @ Matrix.Rotation(math.radians(rx), 4, "X"))

    def P(self, p):
        return self.tf[-1] @ Vector(p)

    # ---- faces
    def carta(self, w, h):
        self.cartas.append((max(w, .02), max(h, .02)))
        return len(self.cartas) - 1

    def face(self, pts, mat, uv, st=None, carta=None, normais=None, cores=None):
        P = [self.P(p) for p in pts]
        if normais is None:
            n = Vector((0, 0, 0))
            for i in range(len(P)):  # Newell
                a, b = P[i], P[(i + 1) % len(P)]
                n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
            n.normalize()
            N = [n] * len(P)
        else:
            r = self.tf[-1].to_3x3()
            N = [(r @ Vector(q)).normalized() for q in normais]
        base = len(self.v)
        self.v += [tuple(p) for p in P]
        self.f.append(tuple(range(base, base + len(P))))
        self.uv += [tuple(u) for u in uv]
        self.n += [tuple(q) for q in N]
        self.cor += cores if cores else [self.tinta] * len(P)
        self.usa_cor = self.usa_cor or bool(cores) or self.tinta != (1, 1, 1, 1)
        self.m.append(mat)
        if carta is None:
            s = [u[0] for u in uv]
            t = [u[1] for u in uv]
            carta = self.carta(max(s) - min(s), max(t) - min(t))
            st = [(a - min(s), b - min(t)) for a, b in zip(s, t)]
        self.luzuv.append((carta, st))

    def quad(self, a, b, c, d, mat, gira=False, col=False, origem=None, carta=None, st=None):
        A, B, D = Vector(a), Vector(b), Vector(d)
        w, h = (B - A).length, (D - A).length
        o = origem if origem else (A.x + A.y, A.z + A.y * .37)
        uv = [(o[0], o[1]), (o[0] + w, o[1]), (o[0] + w, o[1] + h), (o[0], o[1] + h)]
        if carta is None:
            carta = self.carta(w, h)
            st = [(0, 0), (w, 0), (w, h), (0, h)]
        if gira:
            uv = [(v, u) for u, v in uv]
        self.face([a, b, c, d], mat, uv, st, carta)
        if col:
            self.colide([a, b, c, d])

    def colide(self, pts):
        b = len(self.cv)
        self.cv += [tuple(self.P(p)) for p in pts]
        self.cf.append(tuple(range(b, b + len(pts))))

    def caixa(self, x0, y0, z0, x1, y1, z1, mat, sem="", gira=None, col=False, mini=False):
        """Caixa alinhada. sem: faces omitidas (x X y Y z Z; minúscula = lado mínimo)."""
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        p = lambda i, j, k: (x1 if i else x0, y1 if j else y0, z1 if k else z0)
        F = {
            "y": (p(0, 0, 0), p(1, 0, 0), p(1, 0, 1), p(0, 0, 1)), "Y": (p(1, 1, 0), p(0, 1, 0), p(0, 1, 1), p(1, 1, 1)),
            "x": (p(0, 1, 0), p(0, 0, 0), p(0, 0, 1), p(0, 1, 1)), "X": (p(1, 0, 0), p(1, 1, 0), p(1, 1, 1), p(1, 0, 1)),
            "Z": (p(0, 0, 1), p(1, 0, 1), p(1, 1, 1), p(0, 1, 1)), "z": (p(0, 1, 0), p(1, 1, 0), p(1, 0, 0), p(0, 0, 0)),
        }
        eixo = gira if gira else ("z" if dz >= max(dx, dy) else ("x" if dx >= dy else "y"))
        c = self.carta(.1, .1) if mini else None
        for k, q in F.items():
            if k in sem:
                if col:
                    self.colide(q)
                continue
            # veio da madeira (eixo V da textura) acompanha o lado mais comprido
            lado_v = {"x": "z", "X": "z", "y": "z", "Y": "z", "z": "y", "Z": "y"}[k]
            lado_u = {"x": "y", "X": "y", "y": "x", "Y": "x", "z": "x", "Z": "x"}[k]
            g = eixo == lado_u and eixo != lado_v
            if mini:
                self.quad(*q, mat, gira=g, carta=c, st=[(.02, .02), (.08, .02), (.08, .08), (.02, .08)])
            else:
                self.quad(*q, mat, gira=g)
            if col:
                self.colide(q)

    def tubo(self, p0, p1, r0, r1, mat, seg=10, tampas=False, mini=False, col=False):
        a, b = Vector(p0), Vector(p1)
        d = (b - a)
        L = d.length
        d.normalize()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        c = self.carta(.1, .1) if mini else self.carta(2 * math.pi * max(r0, r1), L)
        lar = 2 * math.pi * max(r0, r1)
        for i in range(seg):
            t0, t1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
            n0, n1 = u * math.cos(t0) + w * math.sin(t0), u * math.cos(t1) + w * math.sin(t1)
            q = [a + n0 * r0, a + n1 * r0, b + n1 * r1, b + n0 * r1]
            s0, s1 = lar * i / seg, lar * (i + 1) / seg
            st = [(.05, .05)] * 4 if mini else [(s0, 0), (s1, 0), (s1, L), (s0, L)]
            self.face(q, mat, [(s0, 0), (s1, 0), (s1, L), (s0, L)], st, c, [n0, n1, n1, n0])
        if tampas:
            for o, r, s in ((a, r0, -1), (b, r1, 1)):
                if r < 1e-4:
                    continue
                pts = [o + (u * math.cos(2 * math.pi * i / seg) + w * math.sin(2 * math.pi * i / seg)) * r for i in range(seg)]
                uv = [(math.cos(2 * math.pi * i / seg) * r + r, math.sin(2 * math.pi * i / seg) * r + r) for i in range(seg)]
                if s < 0:
                    pts, uv = pts[::-1], uv[::-1]
                self.face(pts, mat, uv)
        if col:
            r = max(r0, r1) * .8
            k = [a + u * r + w * r, a - u * r + w * r, a - u * r - w * r, a + u * r - w * r]
            j = [p + (b - a) for p in k]
            for i in range(4):
                self.colide([k[i], k[(i + 1) % 4], j[(i + 1) % 4], j[i]])

    def torno(self, perfil, mat, seg=16, centro=(0, 0, 0)):
        """Sólido de revolução em Z. perfil = [(raio, z), ...] de baixo para cima."""
        cx, cy, cz = centro
        L = [0]
        for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
            L.append(L[-1] + math.hypot(r1 - r0, z1 - z0))
        R = max(p[0] for p in perfil)
        c = self.carta(2 * math.pi * R, L[-1])
        ns = []
        for k in range(len(perfil)):
            a, b = perfil[max(k - 1, 0)], perfil[min(k + 1, len(perfil) - 1)]
            t = Vector((b[1] - a[1], -(b[0] - a[0])))
            ns.append(t.normalized() if t.length > 1e-9 else Vector((1, 0)))
        for k in range(len(perfil) - 1):
            (r0, z0), (r1, z1) = perfil[k], perfil[k + 1]
            for i in range(seg):
                t0, t1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
                P = lambda r, z, t: (cx + r * math.cos(t), cy + r * math.sin(t), cz + z)
                Nn = lambda q, t: (q.x * math.cos(t), q.x * math.sin(t), q.y)
                s0, s1 = 2 * math.pi * R * i / seg, 2 * math.pi * R * (i + 1) / seg
                uv = [(s0, L[k]), (s1, L[k]), (s1, L[k + 1]), (s0, L[k + 1])]
                pts = [P(r0, z0, t0), P(r0, z0, t1), P(r1, z1, t1), P(r1, z1, t0)]
                nn = [Nn(ns[k], t0), Nn(ns[k], t1), Nn(ns[k + 1], t1), Nn(ns[k + 1], t0)]
                if r0 < 1e-5:
                    pts, uv, nn = pts[1:], uv[1:], nn[1:]
                elif r1 < 1e-5:
                    pts, uv, nn = pts[:3], uv[:3], nn[:3]
                self.face(pts, mat, uv, uv, c, nn)

    def malha_grade(self, P, mat, fecha=False, uv=None, cores=None):
        """Superfície suave a partir de uma grade de pontos P[i][j]; mat pode ser função (i, j) -> nome ou None."""
        P = np.array(P, dtype=float)
        ni, nj = P.shape[:2]
        if fecha:
            du = np.roll(P, -1, 1) - np.roll(P, 1, 1)
        else:
            du = np.gradient(P, axis=1)
        dv = np.gradient(P, axis=0)
        N = np.cross(du, dv)
        ln = np.linalg.norm(N, axis=2, keepdims=True)
        for i in range(ni):  # polos: usa a normal do anel vizinho
            if (ln[i] < 1e-12).any():
                viz = 1 if i == 0 else -1 if i == ni - 1 else 0
                N[i] = np.where(ln[i] < 1e-12, (P[i] - P[(i + (1 if i == 0 else -1)) % ni]).mean(0) if viz else N[i - 1], N[i])
        N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
        lu = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([P[ni // 2], P[ni // 2][:1]]) if fecha else P[ni // 2], axis=0), axis=1))])
        lv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).max(1))])
        c = self.carta(lu[-1], lv[-1])
        for i in range(ni - 1):
            for j in range(nj if fecha else nj - 1):
                k = (j + 1) % nj
                mt = mat(i, j) if callable(mat) else mat
                if mt is None:
                    continue
                idx = [(i, j), (i, k), (i + 1, k), (i + 1, j)]
                st = [(lu[j], lv[i]), (lu[j + 1], lv[i]), (lu[j + 1], lv[i + 1]), (lu[j], lv[i + 1])]
                u = [uv(a, b) for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))] if uv else st
                self.face([tuple(P[a, b]) for a, b in idx], mt, u, st, c, [tuple(N[a, b]) for a, b in idx],
                          [cores(a, b) for a, b in idx] if cores else None)

    def bloco(self, x, y, z, w, d, h, mat, exp=6, seg=20, col=False):
        """Bloco de cantos arredondados (superelipsoide), centrado."""
        ang = [2 * math.pi * j / seg + math.pi / seg for j in range(seg)]
        s = lambda t, e: math.copysign(abs(t) ** (2 / e), t)
        P = []
        for i in range(9):
            v = -math.pi / 2 + math.pi * i / 8
            r, zz = s(math.cos(v), exp), s(math.sin(v), exp)
            P.append([(x + w / 2 * r * s(math.cos(a), exp), y + d / 2 * r * s(math.sin(a), exp), z + h / 2 * zz) for a in ang])
        self.malha_grade(P, mat, fecha=True)
        if col:
            self.caixa_col(x - w / 2, y - d / 2, z - h / 2, x + w / 2, y + d / 2, z + h / 2)

    def caixa_col(self, x0, y0, z0, x1, y1, z1):
        p = lambda i, j, k: (x1 if i else x0, y1 if j else y0, z1 if k else z0)
        for q in ((p(0, 0, 0), p(1, 0, 0), p(1, 0, 1), p(0, 0, 1)), (p(1, 1, 0), p(0, 1, 0), p(0, 1, 1), p(1, 1, 1)),
                  (p(0, 1, 0), p(0, 0, 0), p(0, 0, 1), p(0, 1, 1)), (p(1, 0, 0), p(1, 1, 0), p(1, 1, 1), p(1, 0, 1)),
                  (p(0, 0, 1), p(1, 0, 1), p(1, 1, 1), p(0, 1, 1)), (p(0, 1, 0), p(1, 1, 0), p(1, 0, 0), p(0, 0, 0))):
            self.colide(q)

    def parede(self, p0, p1, esp, contorno, buracos, fora, dentro=None, reveste=None, col=True, topo=True):
        """Parede vertical de p0 a p1 (XY) com vãos. O lado de fora fica à direita de p0->p1.
        contorno = [(u, z)...] anti-horário; buracos = lista de contornos também anti-horários."""
        a, b = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
        d = (b - a).normalized()
        n = Vector((d.y, -d.x, 0))
        dentro = dentro or fora
        reveste = reveste or fora
        E = lambda u, z, k: tuple(a + d * u - n * (esp * k) + Vector((0, 0, z)))
        us, zs = [c[0] for c in contorno], [c[1] for c in contorno]
        w, h = max(us) - min(us), max(zs) - min(zs)
        todos = contorno[:]
        for f in buracos:
            todos += f
        tri = tessellate_polygon([[Vector((u, z, 0)) for u, z in contorno]] + [[Vector((u, z, 0)) for u, z in f] for f in buracos])
        c0, c1 = self.carta(w, h), self.carta(w, h)
        o = (a.x + a.y) * .7
        for t in tri:
            q = [todos[i] for i in t]
            area = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * (q[1][1] - q[0][1])
            if abs(area) < 1e-9:
                continue
            if area < 0:
                q = q[::-1]
            st = [(u - min(us), z - min(zs)) for u, z in q]
            self.face([E(u, z, 0) for u, z in q], fora, [(u + o, z) for u, z in q], st, c0)
            r = q[::-1]
            self.face([E(u, z, 1) for u, z in r], dentro, [(u + o, z) for u, z in r], st[::-1], c1)
            if col:
                self.colide([E(u, z, 0) for u, z in q])
                self.colide([E(u, z, 1) for u, z in r])
        for f in buracos:
            for i in range(len(f)):
                (u0, z0), (u1, z1) = f[i], f[(i + 1) % len(f)]
                self.quad(E(u0, z0, 0), E(u1, z1, 0), E(u1, z1, 1), E(u0, z0, 1), reveste, col=col)
        if topo:
            for i in range(len(contorno)):
                (u0, z0), (u1, z1) = contorno[i], contorno[(i + 1) % len(contorno)]
                self.quad(E(u1, z1, 0), E(u0, z0, 0), E(u0, z0, 1), E(u1, z1, 1), fora, col=col)

    def agua(self, a, b, desce, comp, semente=0, passo=.22, fiada=.35, forro="madeira", esp=.09):
        """Água do telhado com telhas de barro modeladas. a->b é a cumeeira; `desce` aponta para o beiral."""
        a, b, desce = Vector(a), Vector(b), Vector(desce).normalized()
        L = (b - a).length
        eu = (b - a) / L
        n = eu.cross(desce)
        if n.z < 0:
            n = -n
        cols, fil = max(1, round(L / passo)), max(1, round(comp / fiada))
        pu, pv = L / cols, comp / fil
        amostras = 4
        rng = np.random.default_rng(semente + 7)
        c = self.carta(L, comp)
        u = np.arange(cols * amostras + 1) / amostras
        fase = 2 * math.pi * u
        z = .048 * np.sin(fase)
        dz = .048 * np.cos(fase) * 2 * math.pi / pu
        troca = eu.cross(desce).dot(n) > 0
        for j in range(fil):
            jit = np.repeat(rng.uniform(-.006, .010, cols), amostras)
            jit = np.append(jit, jit[-1])
            v0, v1 = j * pv, (j + 1) * pv + .035
            for i in range(len(u) - 1):
                pts, nn, uv, st = [], [], [], []
                for ii, vv, al in ((i, v0, .0), (i + 1, v0, .0), (i + 1, v1, .040), (i, v1, .040)):
                    p = a + eu * (u[ii] * pu) + desce * vv + n * (z[ii] + al + jit[ii] + .05)
                    pts.append(tuple(p))
                    nn.append(tuple(n - eu * dz[ii] - desce * .10))
                    uv.append((u[ii] * .22, -vv / pv * .35))
                    st.append((u[ii] * pu, min(vv, comp)))
                if not troca:
                    pts, nn, uv, st = pts[::-1], nn[::-1], uv[::-1], st[::-1]
                self.face(pts, "barro", uv, st, c, nn)
            if j == fil - 1:  # boca das telhas no beiral
                for i in range(len(u) - 1):
                    t = [a + eu * (u[k] * pu) + desce * v1 + n * (z[k] + .04 + jit[k] + .05) for k in (i, i + 1)]
                    q = [tuple(t[0]), tuple(t[1]), tuple(t[1] - n * .025), tuple(t[0] - n * .025)]
                    self.face(q if troca else q[::-1], "barro", [(u[i] * .22, 0), (u[i + 1] * .22, 0), (u[i + 1] * .22, .03), (u[i] * .22, .03)],
                              [(u[i] * pu, comp)] * 4, c)
        # forro de tábuas por baixo e testeira
        q = [a, b, b + desce * comp, a + desce * comp]
        k = [tuple(p - n * esp) for p in q]
        self.quad(*(k[::-1] if troca else k), forro, gira=True)
        t0, t1 = q[3] - n * esp, q[2] - n * esp
        s = [tuple(t0), tuple(t1), tuple(t1 + n * (esp + .03)), tuple(t0 + n * (esp + .03))]
        self.quad(*(s if not troca else [s[1], s[0], s[3], s[2]]), "pintura", gira=True)
        self.colide([tuple(p) for p in q])
        self.colide(k)
        for i in range(4):
            self.colide([tuple(q[i]), tuple(q[(i + 1) % 4]), k[(i + 1) % 4], k[i]])

    # ---- montagem
    def _empacota(self, res):
        """Prateleiras: ordena por altura e procura a maior densidade que cabe."""
        cart = np.array(self.cartas)
        rot = cart[:, 1] > cart[:, 0]
        w = np.where(rot, cart[:, 1], cart[:, 0])
        h = np.where(rot, cart[:, 0], cart[:, 1])
        ordem = np.argsort(-h)

        def tenta(dens):
            x = y = 0
            alt = 0
            pos = np.zeros((len(cart), 4))
            for i in ordem:
                pw, ph = max(math.ceil(w[i] * dens), 2) + 3, max(math.ceil(h[i] * dens), 2) + 3
                if pw > res:
                    return None
                if x + pw > res:
                    x, y, alt = 0, y + alt, 0
                if y + ph > res:
                    return None
                pos[i] = (x + 1.5, y + 1.5, pw - 3, ph - 3)
                x += pw
                alt = max(alt, ph)
            return pos

        lo, hi, melhor = 1.0, 400.0, None
        for _ in range(22):
            m = (lo + hi) / 2
            r = tenta(m)
            if r is None:
                hi = m
            else:
                lo, melhor = m, r
        if melhor is None:
            raise RuntimeError(f"{self.nome}: {len(cart)} cartas não cabem em {res}px")
        return melhor, rot, w, h, lo

    def objeto(self, res=1024):
        me = bpy.data.meshes.new(self.nome)
        me.from_pydata(self.v, [], self.f)
        mats = sorted(set(self.m))
        for k in mats:
            me.materials.append(bpy.data.materials.get(k) or self._mat(k))
        me.polygons.foreach_set("material_index", [mats.index(k) for k in self.m])
        me.polygons.foreach_set("use_smooth", [True] * len(self.f))
        u0 = me.uv_layers.new(name="UV0")
        u0.data.foreach_set("uv", np.array(self.uv, dtype=np.float32).ravel())
        if res:
            pos, rot, w, h, dens = self._empacota(res)
            luz = np.empty((len(self.uv), 2), dtype=np.float32)
            i = 0
            for c, st in self.luzuv:
                x, y, pw, ph = pos[c]
                for s, t in st:
                    a, b = (t, s) if rot[c] else (s, t)
                    luz[i] = ((x + pw * min(a / w[c], 1)) / res, (y + ph * min(b / h[c], 1)) / res)
                    i += 1
            u1 = me.uv_layers.new(name="UV1")
            u1.data.foreach_set("uv", luz.ravel())
            self.densidade = dens
        if self.usa_cor:
            ca = me.color_attributes.new("Cor", "FLOAT_COLOR", "CORNER")
            ca.data.foreach_set("color", np.array(self.cor, dtype=np.float32).ravel())
            me.color_attributes.active_color = ca
        me.normals_split_custom_set(self.n)
        me.validate()
        ob = bpy.data.objects.new(self.nome, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    @staticmethod
    def _mat(k):
        m = bpy.data.materials.new(k)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        a = ALBEDO.get(k, .5)
        b.inputs["Base Color"].default_value = (a, a, a, 1)
        b.inputs["Roughness"].default_value = .9
        return m

    def obj_colisao(self):
        me = bpy.data.meshes.new(self.nome + "_col")
        me.from_pydata(self.cv, [], self.cf)
        ob = bpy.data.objects.new(self.nome + "_col", me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


class _Bloco:
    def __init__(self, m, t):
        self.m, self.t = m, t

    def __enter__(self):
        self.m.empurra(self.t)
        return self.m

    def __exit__(self, *a):
        self.m.tira()


def assa(m, ob, res=1024, amostras=64, chao=True, albedo_chao=.33):
    """Calcula no Cycles a luz do céu (com rebatidas) e a das lâmpadas; grava <nome>_luz.webp."""
    from PIL import Image
    t = time.time()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.max_bounces = sc.cycles.diffuse_bounces = 5
    sc.cycles.use_adaptive_sampling = False
    sc.world = sc.world or bpy.data.worlds.new("ceu")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background") or sc.world.node_tree.nodes.new("ShaderNodeBackground")
    img = bpy.data.images.new("luz", res, res, float_buffer=True)
    extras = []
    if chao:
        bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -.002))
        g = bpy.context.object
        mt = Malha._mat("chao")
        mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (albedo_chao,) * 3 + (1,)
        g.data.materials.append(mt)
        extras.append(g)
    for mt in ob.data.materials:
        nt = mt.node_tree
        for velho in [x for x in nt.nodes if x.type in ("TEX_IMAGE", "UVMAP")]:
            nt.nodes.remove(velho)
        no = nt.nodes.new("ShaderNodeTexImage")
        no.image = img
        uvn = nt.nodes.new("ShaderNodeUVMap")
        uvn.uv_map = "UV1"
        nt.links.new(uvn.outputs[0], no.inputs[0])
        nt.nodes.active = no
        if mt.name.split(".")[0] == "vidro":  # vidro não bloqueia a luz do céu
            tr = nt.nodes.new("ShaderNodeBsdfTransparent")
            nt.links.new(tr.outputs[0], nt.nodes["Material Output"].inputs[0])
    lamp = []
    for (p, e) in m.luzes:
        li = bpy.data.lights.new("l", "POINT")
        li.energy, li.shadow_soft_size = e, .12
        o = bpy.data.objects.new("l", li)
        o.location = p
        sc.collection.objects.link(o)
        lamp.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    ob.data.uv_layers.active = ob.data.uv_layers["UV1"]
    canais = []
    for passo in ("ceu", "lampadas"):
        bg.inputs[0].default_value = (1, 1, 1, 1)
        bg.inputs[1].default_value = 1.0 if passo == "ceu" else 0.0
        for o in lamp:
            o.hide_render = passo == "ceu"
        if passo == "lampadas" and not lamp:
            canais.append(np.zeros((res, res)))
            break
        sc.cycles.samples = amostras
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=4, use_clear=True)
        a = np.empty(res * res * 4, dtype=np.float32)
        img.pixels.foreach_get(a)
        canais.append(a.reshape(res, res, 4)[::-1, :, :3].mean(2))
    from scipy.ndimage import median_filter
    ceu = np.clip(median_filter(canais[0], 3) * 1.18, 0, 1)
    lam = np.clip(median_filter(canais[1], 3), 0, 1)
    out = np.dstack([np.sqrt(ceu), np.sqrt(lam), np.zeros_like(ceu)])
    Image.fromarray((out * 255 + .5).astype("uint8")).save(f"{SAIDA}/{m.nome}_luz.webp", quality=92, method=6)
    for o in extras + lamp:
        bpy.data.objects.remove(o, do_unlink=True)
    ob.data.uv_layers.active = ob.data.uv_layers["UV0"]
    print(f"  luz {m.nome}: {time.time() - t:.0f}s, {m.densidade:.0f} px/m", flush=True)


def godot(p):
    return [round(p[0], 3), round(p[2], 3), round(-p[1], 3)]


def cor_unica(arq):
    """O exportador grava uma cor branca do material antes da nossa: fica só a pintada na malha, como COLOR_0."""
    import struct
    b = open(arq, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    mudou = False
    for me in j["meshes"]:
        for p in me["primitives"]:
            if "COLOR_1" in p["attributes"]:
                p["attributes"]["COLOR_0"] = p["attributes"].pop("COLOR_1")
                mudou = True
    if mudou:
        t = json.dumps(j, separators=(",", ":")).encode()
        t += b" " * (-len(t) % 4)
        resto = b[20 + n:]
        open(arq, "wb").write(b[:8] + struct.pack("<III", 20 + len(t) + len(resto), len(t), 0x4E4F534A) + t + resto)


def exporta(m, obs, dados=True):
    os.makedirs(SAIDA, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f"{SAIDA}/{m.nome}.glb", use_selection=True, export_format="GLB",
                              export_materials="EXPORT", export_image_format="NONE", export_yup=True, export_apply=True,
                              export_tangents=False, export_animations=False, export_vertex_color="ACTIVE" if m.usa_cor else "MATERIAL")
    cor_unica(f"{SAIDA}/{m.nome}.glb")
    if dados:
        d = {"luzes": [godot(p) for p, _ in m.luzes], "vaos": m.vaos, "volumes": m.volumes, "pontos": m.pontos}
        json.dump(d, open(f"{SAIDA}/{m.nome}.json", "w"), ensure_ascii=False, separators=(",", ":"))
    tris = sum(len(f) - 2 for f in m.f)
    print(f"  {m.nome}: {tris} triângulos, {len(m.cf)} faces de colisão", flush=True)


def previa(ob, arq, olho, alvo, sol=(55, 0, 35), res=(1100, 700), amostras=24, lente=35, chao=True):
    """Render rápido só para conferência."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = amostras
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = lente
    cam.location = olho
    cam.rotation_euler = (Vector(alvo) - Vector(olho)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    s = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    s.data.energy, s.data.angle = 4, .02
    s.rotation_euler = [math.radians(a) for a in sol]
    sc.collection.objects.link(s)
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background") or sc.world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.55, .68, .9, 1), .7
    if chao:
        bpy.ops.mesh.primitive_plane_add(size=200)
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = arq
    bpy.ops.render.render(write_still=True)


ALBEDO.update({"branco": .75, "vidrado": .4, "tecido_vermelho": .25, "dourado": .5, "azul_teto": .45, "azulejo": .5, "bronze": .3})
