"""Fachadas do Distrito Neon com janelas de verdade: vão recuado, esquadria, vidro e um cômodo atrás."""
import bpy
import numpy as np
import cena as K

_mats = {}


def solta():
    _mats.clear()


def _parede(q):
    ch = q["nome"]
    if ch not in _mats:
        p = dict(q["p"]); p.update(sujeira=.8, relevo=1.0, tingir=0)
        _mats[ch] = K.m_superficie(dict(nome=ch, shader="superficie", p=p))
    return _mats[ch]


def _simples(nome, f):
    if nome not in _mats:
        _mats[nome] = f()
    return _mats[nome]


def _esquadria(cor):
    s = K.No("esquadria"); return s.fim(s.pbr(cor=K.lin(cor), rug=.38, met=.6))


def _quads(o, du, dv, uv0, uvd):
    """Retângulos: canto o (n,3), lados du,dv (n,3)."""
    n = len(o); v = np.stack([o, o + du, o + du + dv, o + dv], 1).reshape(-1, 3)
    u = np.stack([uv0, uv0 + uvd * [1, 0], uv0 + uvd, uv0 + uvd * [0, 1]], 1).reshape(-1, 2)
    nn = np.cross(du, dv); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    i = np.arange(n)[:, None] * 4; f = np.concatenate([i + [0, 1, 2], i + [0, 2, 3]], 0)
    return dict(v=v, n=np.repeat(nn, 4, 0), uv=u, f=f)


def _junta(l):
    l = [a for a in l if len(a["v"])]
    r = dict(f=np.concatenate([a["f"] + o for a, o in zip(l, np.cumsum([0] + [len(a["v"]) for a in l]))]))
    for k in l[0]:
        if k != "f":
            r[k] = np.concatenate([a[k] for a in l])
    return r


def fachada(W, n, k, a, M, col, semente):
    """Refaz uma superfície de fachada (retângulos) já em coordenadas do mundo."""
    q = W.d["materiais"][k]; p = q["p"]; rg = np.random.default_rng(semente)
    v = a["v"] @ M[:3, :3].T + M[:3, 3]; nor = a["n"] @ M[:3, :3].T; uv = a["uv"]
    cw, ch = p.get("celula", [3.0, 3.6]); x0, y0, x1, y1 = p.get("vao", [.06, .18, .94, .92]); rec = p.get("recuo") or .14
    quais = p.get("quais", [8, 9, 10, 13]); div = int(p.get("divisa") or 0); acesas = p.get("acesas", .5)
    par, qua, vid = [], [], []
    for t in range(0, len(v), 4):
        P, U, N = v[t:t + 4], uv[t:t + 4], nor[t]
        u0, v0 = U.min(0); u1, v1 = U.max(0)
        if u1 - u0 < .3 or v1 - v0 < .3:
            continue
        A = np.linalg.lstsq(np.c_[U, np.ones(4)], P, rcond=None)[0]; du, dv, o = A[0], A[1], A[2]  # P = u*du + v*dv + o
        pt = lambda a_, b_: a_[:, None] * du + b_[:, None] * dv + o
        def ret(lst, ua, va, ub, vb, z=0.0):
            m = (ub - ua > 1e-3) & (vb - va > 1e-3)
            if m.any():
                ua, va, ub, vb = [np.broadcast_to(x, m.shape)[m] for x in (ua, va, ub, vb)]
                d = _quads(pt(ua, va) - N * z, (ub - ua)[:, None] * du, (vb - va)[:, None] * dv, np.stack([ua, va], 1), np.stack([ub - ua, vb - va], 1)); lst.append(d)
        i, j = np.meshgrid(np.arange(np.floor(u0 / cw), np.ceil(u1 / cw)), np.arange(np.floor(v0 / ch), np.ceil(v1 / ch))); i, j = i.ravel(), j.ravel()
        ca, cb, da, db = i * cw, (i + 1) * cw, j * ch, (j + 1) * ch
        wa, wb, ha, hb = ca + x0 * cw, ca + x1 * cw, da + y0 * ch, da + y1 * ch
        tem = (wa > u0 + .1) & (wb < u1 - .1) & (ha > v0 + .1) & (hb < v1 - .1)
        ca, cb, da, db = np.maximum(ca, u0), np.minimum(cb, u1), np.maximum(da, v0), np.minimum(db, v1)
        s = ~tem; ret(par, ca[s], da[s], cb[s], db[s])
        c = tem; ret(par, ca[c], da[c], wa[c], db[c]); ret(par, wb[c], da[c], cb[c], db[c]); ret(par, wa[c], da[c], wb[c], ha[c]); ret(par, wa[c], hb[c], wb[c], db[c])
        wa, wb, ha, hb = wa[c], wb[c], ha[c], hb[c]; m = len(wa)
        if not m:
            continue
        Nn = np.repeat(-N[None] * rec, m, 0); h = (hb - ha)[:, None] * dv; w = (wb - wa)[:, None] * du; z2 = np.zeros((m, 2)); r1 = np.ones((m, 2)) * [rec, 1]
        for or_, a_, b_ in ((pt(wa, ha), h, Nn), (pt(wb, ha), Nn, h), (pt(wa, ha), Nn, w), (pt(wa, hb), w, Nn)):  # laterais do vão
            par.append(_quads(or_, a_, b_, np.stack([wa, ha], 1), r1))
        # esquadria: quadro e caixilhos com espessura
        e, pf = .055, .05; tiras = [(wa, ha, wa + e, hb), (wb - e, ha, wb, hb), (wa + e, ha, wb - e, ha + e), (wa + e, hb - e, wb - e, hb)]
        for g in range(1, div):
            xm = wa + (wb - wa) * g / div; tiras.append((xm - e / 2, ha + e, xm + e / 2, hb - e))
        for ta, tb, tc, td in tiras:
            ret(qua, ta, tb, tc, td, rec - pf)
            b0 = pt(ta, tb) - N * rec; F = np.repeat(N[None] * pf, m, 0); H = (td - tb)[:, None] * dv; L = (tc - ta)[:, None] * du; Z = np.zeros((m, 2))
            qua += [_quads(b0, F, H, Z, Z + 1), _quads(b0 + L, H, F, Z, Z + 1), _quads(b0, L, F, Z, Z + 1), _quads(b0 + H, F, L, Z, Z + 1)]
        d = _quads(pt(wa, ha) - N * (rec - .01), w, h, np.zeros((m, 2)), np.ones((m, 2)))
        d["tam"] = np.repeat(np.stack([wb - wa, hb - ha], 1), 4, 0)
        ac = rg.random(m) < acesas; b = rg.random(m); y = np.where(ac, b * .54, .6 + b * .39); sala = np.array(quais)[rg.integers(0, 4, m)]
        d["sorte"] = np.repeat(np.stack([sala, y], 1), 4, 0); vid.append(d)
    ss, ms = [], []
    if par:
        ss.append(_junta(par)); ms.append(_parede(q))
    if qua:
        ss.append(_junta(qua)); ms.append(_simples("esq" + q["nome"], lambda: _esquadria(p.get("moldura", [.05, .052, .058]))))
    if vid:
        ss.append(_junta(vid)); ms.append(_simples("vidraca", K.m_vidraca))
    if ss:
        me = K.faz_malha("fach_" + q["nome"], ss, ms); ob = bpy.data.objects.new(me.name, me); col.objects.link(ob)
        return ob


def poe(W, n, col, filtro):
    """Um prédio: superfícies comuns como estão, fachadas refeitas."""
    k = 0
    ars = None
    for idx, (M, _, _) in enumerate(W.instancias(n)):
        if not filtro(M[:3, 3]):
            continue
        ars = ars or W.arrays(n["malha"]); ms = n["mats"]
        fa = [i for i, m in enumerate(ms) if W.d["materiais"][m]["shader"] == "fachada"]; re = [i for i in range(len(ars)) if i not in fa]
        if re:
            ch = ("resto", n["malha"])
            if ch not in W._malha:
                W._malha[ch] = K.faz_malha(n["peca"], [ars[i] for i in re], [W.material(ms[i]) for i in re])
            o = bpy.data.objects.new(n["peca"], W._malha[ch]); o.matrix_world = K.Matrix(M); col.objects.link(o)
            for p in ("cor_parede", "cor_tinta", "cor"):
                if p in n:
                    o[p] = [float(x) for x in K.lin(n[p])]
            o["lampada"] = 1.0
        for i in fa:
            fachada(W, n, ms[i], ars[i], M, col, int(abs(M[0, 3] * 7 + M[1, 3] * 13 + i)) + idx); k += 1
    return k
