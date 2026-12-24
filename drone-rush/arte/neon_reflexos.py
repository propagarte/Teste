"""Junta as fotos do reflexo (jogo/testes/reflexos.gd) em panoramas: texturas/lista_reflexos.webp, 512x128 por ponto.
x = volta completa; y = altura em raiz quadrada (mais detalhe perto do chão); RGB = sqrt(luz / 6); alfa = onde há construção.
Uso: python neon_reflexos.py pasta"""
import sys, os
import numpy as np
from PIL import Image

P, W, H, SS = sys.argv[1], 512, 128, 3
L = 192
sai = []
x = (np.arange(W * SS) + .5) / (W * SS)
y = (np.arange(H * SS) + .5) / (H * SS)
az = (x - .5) * 2 * np.pi
el = (1 - y) ** 2 * np.pi / 2
az, el = np.meshgrid(az, el)
d = np.stack([np.cos(el) * np.cos(az), np.sin(el), np.cos(el) * np.sin(az)], -1)
# faces: câmera olha para -Z e gira 90 graus por vez para a esquerda; a quinta olha para cima
base = []
for f in range(4):
    a = f * np.pi / 2
    base.append((np.array([np.cos(a), 0, -np.sin(a)]), np.array([0, 1, 0]), np.array([-np.sin(a), 0, -np.cos(a)])))
base.append((np.array([1, 0, 0]), np.array([0, 0, 1]), np.array([0, 1, 0])))
fr = np.stack([d @ b[2] for b in base], -1)
qual = fr.argmax(-1)
i = 0
while os.path.exists(f"{P}/p{i:02d}_4_1.raw"):
    im = np.zeros((*qual.shape, 4))
    for f, (r, u, t) in enumerate(base):
        pr, br = [np.fromfile(f"{P}/p{i:02d}_{f}_{k}.raw", "<f4").reshape(L, L, 3) for k in (0, 1)]
        a = 1 - np.clip((br - pr).mean(-1), 0, 1)
        m = qual == f
        z = d[m] @ t
        px = np.clip(((d[m] @ r) / z * .5 + .5) * L, 0, L - 1).astype(int)
        py = np.clip((.5 - (d[m] @ u) / z * .5) * L, 0, L - 1).astype(int)
        im[m] = np.concatenate([np.clip(pr, 0, 6)[py, px], a[py, px][:, None]], -1)
    im = im.reshape(H, SS, W, SS, 4).mean((1, 3))
    im[..., :3] = np.sqrt(np.clip(im[..., :3] / 6, 0, 1))
    sai.append((im * 255 + .5).astype("uint8"))
    i += 1
print(i, "pontos")
Image.fromarray(np.concatenate(sai), "RGBA").save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "jogo", "texturas", "lista_reflexos.webp"), quality=90, method=5, exact=True)
