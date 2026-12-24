"""Mar por espectro de ondas (Tessendorf): ladrilhos de normais que evoluem com o tempo."""
import numpy as np

G = 9.81


class Mar:
    def __init__(s, lado, n=1024, vento=7.0, rumo=200.0, corte=(0, 1e9), semente=1, forca=1.0):
        s.L, s.n, s.f = lado, n, forca
        k = 2 * np.pi * np.fft.fftfreq(n, lado / n); s.kx, s.ky = np.meshgrid(k, k)
        kk = np.hypot(s.kx, s.ky); kk[0, 0] = 1; w = np.sqrt(G * kk * (1 + (kk / 370) ** 2)); s.w = w
        # espectro JONSWAP com espalhamento em volta do vento
        wp = 22 * (G * G / (vento * 30000)) ** (1 / 3); sg = np.where(w <= wp, .07, .09)
        S = .0081 * G * G / w ** 5 * np.exp(-1.25 * (wp / w) ** 4) * 3.3 ** np.exp(-((w - wp) ** 2) / (2 * sg ** 2 * wp ** 2))
        a = np.radians(rumo); c = (s.kx * np.cos(a) + s.ky * np.sin(a)) / kk; D = np.where(c > 0, c ** 2, .08 * c ** 2) * 2 / np.pi
        dw = .5 * G * (1 + 3 * (kk / 370) ** 2) / w; P = S * D * dw / kk * (2 * np.pi / lado) ** 2
        P[(kk < corte[0]) | (kk > corte[1])] = 0; P[0, 0] = 0
        r = np.random.default_rng(semente); s.h0 = np.sqrt(P) * (r.normal(size=(n, n)) + 1j * r.normal(size=(n, n))) / np.sqrt(2)

    def normais(s, t):
        e = s.h0 * np.exp(-1j * s.w * t); h = e
        m = lambda q: np.real(np.fft.ifft2(q)) * s.n * s.n
        sx, sy = m(1j * s.kx * h) * s.f, m(1j * s.ky * h) * s.f
        return sx.astype("f4"), sy.astype("f4"), (m(h) * s.f).astype("f4")
