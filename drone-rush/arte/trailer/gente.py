"""Pessoas do jogo em pose, com a malha completa, para o render."""
import bpy, json, math, struct
import numpy as np
from mathutils import Matrix, Vector
import cena as K

PUBLICO = ["ana", "bia", "clara", "duda", "elis", "beto", "caio", "davi", "enzo", "fabio"]
SALTO, PALMAS, PUNHO, CELULAR, DANCA, BALANCO, PARADO, CONVERSA, ANDAR, SENTADO = range(10)
CAMISAS = [(.85, .84, .80), (.10, .11, .13), (.72, .10, .09), (.95, .62, .12), (.12, .28, .58), (.10, .42, .32), (.86, .30, .42), (.42, .20, .52), (.30, .55, .72), (.45, .47, .50), (.93, .80, .52), (.28, .30, .16)]
CALCAS = [(.19, .26, .39), (.10, .13, .20), (.06, .06, .07), (.36, .44, .55), (.52, .44, .32), (.26, .27, .29)]
_dados, _malhas, _mats = {}, {}, {}


def solta():
    _malhas.clear(); _mats.clear()


def dados(nome):
    if nome not in _dados:
        b = open(f"{K.JOGO}/modelos/pessoa_{nome}.bin", "rb").read(); n = struct.unpack("<I", b[:4])[0]
        i = json.loads(b[4:4 + n]); o = 4 + n
        le = lambda r, t: np.frombuffer(b[o + r[0]:o + r[0] + r[1]], t)
        i["M"] = le(i["matrizes"], "f2").astype("f4").reshape(-1, i["ossos"], 3, 4)
        i["le"] = le
        _dados[nome] = i
    return _dados[nome]


def _mat(nome, cam):
    if (nome, cam) in _mats:
        return _mats[nome, cam]
    s = K.No(f"pessoa_{nome}_{cam}"); uv = s.uv()
    im = s.img(f"res://modelos/pessoa_{nome}_cor.webp", uv, ext="EXTEND"); t = im.outputs[1]
    if cam == "corpo":
        m1 = s.faixa(t, .80, .92); m2 = s.mat("MULTIPLY", s.faixa(t, .20, .32), s.mat("SUBTRACT", 1.0, s.faixa(t, .48, .60)))
        b = s.attr("baixo", "OBJECT")["Color"]; c = s.attr("cima", "OBJECT")["Color"]
        cor = s.mix(1.0, im.outputs[0], s.mix(m1, s.mix(m2, (1, 1, 1), b), c), "MULTIPLY")
        pano = s.mat("MAXIMUM", m1, m2)
        trama = s.ruido(s.vet("SCALE", uv, 40.0), 9.0, 6)
        n = s.relevo(trama, .002, .5, s.normal(s.img(f"res://modelos/pessoa_{nome}_normal.webp", uv, False, "EXTEND").outputs[0], 1.0))
        sh = s.pbr(cor=cor, rug=s.mixf(pano, .45, .9), normal=n, sss=s.mixf(pano, .12, 0.0), pelo=s.mixf(pano, 0.0, .25))
    else:
        a = s.mat("GREATER_THAN", t, .42)
        sh = s.mescla(a, s.n("BsdfTransparent").outputs[0], s.pbr(cor=im.outputs[0], rug=.42))
    _mats[nome, cam] = s.fim(sh, (.15, .11, .09))
    return _mats[nome, cam]


def malha(nome, anim, fase, nivel=0):
    f = int(fase * 48) % 48; ch = (nome, anim, f, nivel)
    if ch in _malhas:
        return _malhas[ch]
    i = dados(nome); M = i["M"][int(anim) * int(i["quadros"]) + f]; ss, ms = [], []
    for s in i["niveis"][nivel]:
        le = i["le"]; v = le(s["pos"], "f4").reshape(-1, 3); n = le(s["nor"], "f4").reshape(-1, 3); uv = le(s["uv"], "f4").reshape(-1, 2)
        b = le(s["osso"], "u1").reshape(-1, 4); w = le(s["peso"], "u1").reshape(-1, 4).astype("f4") / 255; w = w / np.maximum(w.sum(1, keepdims=True), 1e-3)
        m = (M[b] * w[..., None, None]).sum(1)
        v = np.einsum("nij,nj->ni", m[:, :, :3], v) + m[:, :, 3]; n = np.einsum("nij,nj->ni", m[:, :, :3], n); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
        fc = le(s["ind"], "i4").reshape(-1, 3)
        ss.append(dict(v=np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1), n=np.stack([n[:, 0], -n[:, 2], n[:, 1]], 1), uv=np.stack([uv[:, 0], 1 - uv[:, 1]], 1), f=fc[:, ::-1])); ms.append(_mat(nome, s["cam"]))
    me = K.faz_malha(f"p_{nome}_{anim}_{f}_{nivel}", ss, ms)
    _malhas[ch] = me
    return me


def poe(col, p, ang, esc, nome, anim, fase, rg, nivel=0, grupo=0):
    o = bpy.data.objects.new("gente", malha(nome, anim, fase, nivel))
    o.matrix_world = Matrix.Translation(Vector(p)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Scale(esc, 4)
    t = rg.uniform(.6, 1.08)
    o["cima"] = [float(x) for x in K.lin(CAMISAS[rg.integers(len(CAMISAS))])]
    o["baixo"] = [float(x) for x in K.lin(CALCAS[rg.integers(len(CALCAS))])]
    o.pass_index = grupo; col.objects.link(o)
    return o
