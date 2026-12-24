"""Tabela 3D com a revelação de cor AgX do Blender, para usar fora dele.  Uso: python lut.py SAIDA.npy [look]"""
import sys, os, bpy, numpy as np
N, A, B = 48, -12.0, 5.0
bpy.ops.wm.read_factory_settings(use_empty=True)
v = 2.0 ** np.linspace(A, B, N).astype("f4")
b, g, r = np.meshgrid(v, v, v, indexing="ij")
a = np.stack([r, g, b, np.ones_like(r)], -1).reshape(N, N * N, 4)
im = bpy.data.images.new("l", N * N, N, float_buffer=True, alpha=False); im.colorspace_settings.name = "Linear Rec.709"
im.pixels.foreach_set(a.astype("f4").ravel())
s = bpy.context.scene
s.view_settings.view_transform = "AgX"; s.view_settings.look = sys.argv[2] if len(sys.argv) > 2 else "AgX - Medium High Contrast"
s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_depth = "16"; s.render.image_settings.color_mode = "RGB"
f = sys.argv[1] + ".png"; im.save_render(f, scene=s)
q = bpy.data.images.load(os.path.abspath(f)); q.colorspace_settings.name = "Non-Color"
o = np.empty(N * N * N * 4, "f4"); q.pixels.foreach_get(o); o = o.reshape(N, N, N, 4)[..., :3]
np.save(sys.argv[1], o); os.remove(f); print(o[0, 0, 0], o[-1, -1, -1], o[N // 2, N // 2, N // 2], o.shape)
