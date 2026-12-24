"""Ruído fractal que se repete, para os materiais do trailer.  Uso: python ruido.py SAIDA.png"""
import sys, numpy as np
from PIL import Image


def fbm(n, base, oitavas, rug, semente):
    r = np.random.default_rng(semente); s = np.zeros((n, n), "f4"); a = 1.0
    for k in range(oitavas):
        f = base * 2 ** k
        if f > n // 2:
            break
        g = r.uniform(0, 2 * np.pi, (f, f)); gx, gy = np.cos(g).astype("f4"), np.sin(g).astype("f4")
        u = (np.arange(n) + .5) * f / n; i = u.astype(int); t = (u - i).astype("f4"); w = t * t * t * (t * (t * 6 - 15) + 10)
        j = (i + 1) % f
        tx, ty = np.meshgrid(t, t); wx, wy = np.meshgrid(w, w)
        c = lambda a_, b_, dx, dy: gx[np.ix_(a_, b_)] * dx + gy[np.ix_(a_, b_)] * dy
        x0 = c(i, i, tx, ty) * (1 - wx) + c(i, j, tx - 1, ty) * wx
        x1 = c(j, i, tx, ty - 1) * (1 - wx) + c(j, j, tx - 1, ty - 1) * wx
        s += a * (x0 * (1 - wy) + x1 * wy); a *= rug
    return s


if __name__ == "__main__":
    c = [fbm(2048, 12, 5, .52, 3), fbm(2048, 12, 8, .64, 4), fbm(2048, 12, 8, .5, 5)]
    c = [np.clip(.5 + x / x.std() * .115, 0, 1) for x in c]
    Image.fromarray((np.stack(c, -1) * 255 + .5).astype("uint8")).save(sys.argv[1])
