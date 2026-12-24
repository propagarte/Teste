"""Renderiza os quadros-chave de uma tomada.
  python tomada.py NOME                 todos os quadros-chave (retoma de onde parou)
  python tomada.py NOME teste T [LADO] [AMOSTRAS] [SAIDA.png]   um quadro de prova no instante T (segundos)
"""
import json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
import cena as K

FPS = 24
GATE = 1440          # lado do quadro quadrado que vira horizontal (1440x810) e vertical (810x1440)
FOLGA = 1.035        # sobra em volta para a câmera andar entre quadros-chave
SAI = f"{K.DADOS}/quadros"


def poe_camera(c):
    """c = dict(de, para, lente, rola). Devolve a matriz 4x4."""
    s = bpy.context.scene
    o = s.camera
    if not o:
        cam = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", cam); s.collection.objects.link(o); s.camera = o
        cam.clip_start, cam.clip_end, cam.sensor_width = .02, 20000, 36
    m = matriz_camera(c)
    o.matrix_world = m
    o.data.lens = c.get("lente", 24) / FOLGA
    return m


def matriz_camera(c):
    d = Vector(c["para"]) - Vector(c["de"])
    q = d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    return Matrix.Translation(Vector(c["de"])) @ q @ Matrix.Rotation(math.radians(c.get("rola", 0)), 4, "Z")


def mascara():
    """Quatro anteparos pretos presos à câmera: os cantos que nenhum dos dois formatos usa não gastam render."""
    s = bpy.context.scene; cam = s.camera
    m = K.No("mascara"); mat = m.fim(m.emissao((0, 0, 0), 0))
    z = .05; meio = z * 18 / cam.data.lens; a = meio / FOLGA * 810 / 1440 * 1.06 + meio * .012
    v = []; f = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            i = len(v); v += [(sx * a, sy * a, -z), (sx * meio * 1.1, sy * a, -z), (sx * meio * 1.1, sy * meio * 1.1, -z), (sx * a, sy * meio * 1.1, -z)]; f.append((i, i + 1, i + 2, i + 3))
    me = bpy.data.meshes.new("mascara"); me.from_pydata(v, [], f); me.materials.append(mat)
    o = bpy.data.objects.new("mascara", me); s.collection.objects.link(o); o.parent = cam; o.pass_index = 255
    for k in ("diffuse", "glossy", "transmission", "volume_scatter", "shadow"):
        setattr(o, "visible_" + k, False)
    return o


def ajusta(t, T):
    s = K.render(int(round(GATE * FOLGA)), int(round(GATE * FOLGA)), T.get("amostras", 14))
    c = s.cycles
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = T.get("saltos", (4, 2, 2, 4, 10))
    c.adaptive_threshold = T.get("limiar", .04)
    c.sample_clamp_indirect = 4.0
    c.use_light_tree = T.get("arvore_luz", False)
    v = bpy.context.view_layer
    v.use_pass_z = True; v.use_pass_object_index = True
    v.pass_alpha_threshold = .1
    if not T.get("noite"):
        for m in bpy.data.materials:
            if not m.get("acende"):
                m.cycles.emission_sampling = "NONE"
    return s


def le_exr(arq):
    import OpenEXR
    with OpenEXR.File(arq, separate_channels=True) as f:
        a = {k: v.pixels for q in f.parts for k, v in q.channels.items()}
    c = [next(v for k, v in a.items() if k.endswith("Combined." + x)) for x in "RGB"]
    return np.stack(c, -1), next(v for k, v in a.items() if ".Depth." in k), next((v for k, v in a.items() if "Object Index" in k), None)


def main():
    import tomadas
    nome = sys.argv[1]; T = tomadas.T[nome]
    dur = T["dur"] / FPS
    teste = len(sys.argv) > 2 and sys.argv[2] == "teste"
    t0 = time.time()
    K.zera(); K.L.lampada = K.L.neon = K.L.janela = 1.0
    T["monta"](T)
    t = float(sys.argv[3]) if teste else 0.0
    T["anima"](t, T) if "anima" in T else None
    poe_camera(T["cam"](t, T))
    s = ajusta(t, T)
    print("montou em %.1f s" % (time.time() - t0), flush=True)
    if teste:
        lado = int(sys.argv[4]) if len(sys.argv) > 4 else 720
        s.render.resolution_x = s.render.resolution_y = int(lado * FOLGA)
        if len(sys.argv) > 5 and int(sys.argv[5]):
            s.cycles.samples = int(sys.argv[5])
        saida = sys.argv[6] if len(sys.argv) > 6 else f"{K.DADOS}/prova_{nome}_{t:g}.exr"
        ks = [(0, t, saida)]
    else:
        mascara()
        p = T.get("passo", 6); n = int(math.ceil(T["dur"] / p)) + 1
        os.makedirs(f"{SAI}/{nome}", exist_ok=True)
        ks = [(k, min(k * p, T["dur"]) / FPS, f"{SAI}/{nome}/{k:03d}.npz") for k in range(n)]
        parte = [int(x) for x in sys.argv[2:4]] if len(sys.argv) > 3 else [0, n]
        ks = [q for q in ks[parte[0]:parte[1]] if not os.path.exists(q[2])]
    s.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
    s.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"; s.render.image_settings.color_depth = "32"; s.render.image_settings.exr_codec = "NONE"
    for k, t, saida in ks:
        t1 = time.time()
        if "anima" in T:
            T["anima"](t, T)
        K.Aguas.atualiza(t)
        m = poe_camera(T["cam"](t, T))
        tmp = f"{K.DADOS}/tmp_{nome}_{os.getpid()}.exr"
        s.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        cor, z, i = le_exr(tmp); os.remove(tmp)
        objs = {str(o.pass_index): np.array(o.matrix_world).tolist() for o in bpy.data.objects if 0 < o.pass_index < 100}
        meta = dict(t=t, cam=np.array(m).tolist(), lente=s.camera.data.lens, objs=objs, lado=cor.shape[0])
        saida = saida.replace(".exr", ".npz")
        np.savez(saida + ".tmp.npz", cor=np.clip(cor, 0, 6e4).astype("f2"), z=np.minimum(z, 1e5).astype("f4"), id=(np.zeros(z.shape, "u1") if i is None else np.rint(i).astype("u1")), meta=json.dumps(meta))
        os.replace(saida + ".tmp.npz", saida)
        print(f"{nome} {k} t={t:.2f} {time.time() - t1:.1f} s", flush=True)


if __name__ == "__main__":
    main()
