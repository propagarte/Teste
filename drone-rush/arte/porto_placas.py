"""Placas do Porto Azul (jogo/texturas/porto_placas.webp) e marcas pintadas nos contêineres (porto_marcas.webp). Todas as empresas são inventadas.
Uso: python porto_placas.py"""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
N = 1024
# nome: (x, y, largura, altura) em pixels, com y para baixo; e o tamanho real em metros
PLACAS = {
    "porto": ((0, 0, 1024, 150), (7.2, 1.05)), "mercado": ((0, 156, 1024, 130), (7.0, .89)), "terminal": ((0, 292, 1024, 100), (9.0, .88)),
    "armazem": ((0, 398, 500, 120), (3.6, .86)), "navio": ((510, 398, 514, 90), (8.4, 1.47)), "navio_popa": ((510, 494, 514, 90), (6.4, 1.12)),
    "guindaste": ((0, 524, 500, 110), (6.0, 1.32)), "farol": ((510, 590, 250, 110), (1.5, .66)), "quiosque": ((768, 590, 256, 110), (2.0, .86)),
    "peixe": ((0, 640, 330, 200), (1.1, .67)), "cuidado": ((336, 640, 168, 200), (.9, 1.07)), "calado": ((510, 706, 80, 318), (.55, 2.19)), "pesqueiro": ((598, 706, 426, 70), (2.4, .39)),
    "rebocador": ((598, 782, 426, 70), (3.4, .56)), "lim": ((336, 846, 168, 168), (.7, .7)), "precos": ((0, 846, 330, 170), (1.3, .67)), "cafe": ((598, 858, 426, 80), (2.6, .49)),
}
MARCAS = ["MARÉ ALTA", "SOLMAR", "ATLANTES", "LITORAL", "DIAMANTE", "VELEIRO", "ARRAIA", "TRÓPICO"]


def uv(nome):
    x, y, w, h = PLACAS[nome][0]
    a, b, c, d = x / N, 1 - (y + h) / N, (x + w) / N, 1 - y / N
    return [(a, b), (c, b), (c, d), (a, d)]


def desenha():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import numpy as np
    B = lambda t, p=700: ImageFont.truetype(os.path.join(AQUI, "..", "jogo", "fontes", f"barlow-condensed-latin-{p}-normal.woff2"), t)
    im = Image.new("RGB", (N, N), (120, 120, 120))
    d = ImageDraw.Draw(im)

    def placa(n, fundo, linhas, cor, borda=None, esp=5):
        x, y, w, h = PLACAS[n][0]
        d.rectangle((x, y, x + w - 1, y + h - 1), fill=fundo)
        if borda:
            d.rectangle((x + 9, y + 9, x + w - 10, y + h - 10), outline=borda, width=esp)
        for t, tam, dx, dy, peso in linhas:
            d.text((x + w * dx, y + h * dy), t, font=B(tam, peso), fill=cor, anchor="mm")

    MAR, CREME, BR = (16, 62, 116), (238, 232, 214), (244, 246, 248)
    placa("porto", MAR, [("P O R T O   A Z U L", 122, .5, .46, 800)], BR, BR)
    placa("mercado", CREME, [("MERCADO DO PEIXE", 100, .5, .47, 800)], (18, 70, 104), (18, 70, 104))
    placa("terminal", (226, 178, 30), [("TERMINAL DE CONTÊINERES", 82, .5, .48, 800)], (22, 24, 28))
    placa("armazem", (232, 224, 204), [("ARMAZÉM", 96, .5, .47, 800)], (134, 42, 28), (134, 42, 28))
    placa("navio", (17, 40, 74), [("ESTRELA DO SUL", 74, .5, .47, 800)], BR)
    placa("navio_popa", (17, 40, 74), [("ESTRELA DO SUL", 60, .5, .34, 800), ("PORTO AZUL", 34, .5, .78, 700)], BR)
    placa("guindaste", (240, 242, 244), [("PORTO AZUL", 104, .5, .47, 800)], (12, 74, 150))
    placa("farol", (150, 138, 118), [("FAROL", 34, .5, .28, 700), ("1908", 50, .5, .62, 800)], (64, 56, 46), (90, 80, 66), 3)
    placa("quiosque", (250, 214, 70), [("ÁGUA DE COCO", 42, .5, .32, 800), ("GELADA", 40, .5, .70, 800)], (14, 96, 70), (14, 96, 70), 4)
    placa("peixe", (18, 70, 104), [("PEIXE FRESCO", 58, .5, .34, 800), ("DO DIA", 58, .5, .70, 800)], BR, BR, 4)
    x, y, w, h = PLACAS["cuidado"][0]
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=(240, 188, 20))
    d.polygon([(x + 84, y + 18), (x + 24, y + 118), (x + 144, y + 118)], outline=(20, 20, 20), width=9)
    d.text((x + 84, y + 88), "!", font=B(76, 800), fill=(20, 20, 20), anchor="mm")
    d.text((x + 84, y + 146), "CARGA", font=B(40, 800), fill=(20, 20, 20), anchor="mm")
    d.text((x + 84, y + 178), "SUSPENSA", font=B(36, 800), fill=(20, 20, 20), anchor="mm")
    x, y, w, h = PLACAS["calado"][0]
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=(17, 40, 74))
    for i in range(6):
        d.text((x + 40, y + 28 + i * 52), str(18 - i * 2), font=B(44, 700), fill=BR, anchor="mm")
    placa("pesqueiro", (238, 240, 240), [("BOA MARÉ", 60, .5, .47, 800)], (150, 28, 22))
    placa("rebocador", (20, 22, 26), [("VALENTE", 62, .5, .47, 800)], (246, 196, 60))
    x, y, w, h = PLACAS["lim"][0]
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=(150, 152, 156))
    d.ellipse((x + 6, y + 6, x + w - 7, y + h - 7), fill=(200, 24, 20))
    d.ellipse((x + 28, y + 28, x + w - 29, y + h - 29), fill=BR)
    d.text((x + 84, y + 82), "30", font=B(92, 800), fill=(20, 20, 22), anchor="mm")
    x, y, w, h = PLACAS["precos"][0]
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=(28, 34, 32))
    for i, (a, b) in enumerate((("TAINHA", "18"), ("CORVINA", "22"), ("LULA", "39"), ("CAMARÃO", "58"))):
        d.text((x + 18, y + 26 + i * 40), a, font=B(36, 700), fill=(236, 234, 224), anchor="lm")
        d.text((x + w - 18, y + 26 + i * 40), b, font=B(36, 700), fill=(250, 214, 90), anchor="rm")
    placa("cafe", (120, 34, 26), [("BAR DO PESCADOR", 62, .5, .47, 800)], CREME)
    # desgaste: escorridos e poeira, para não parecer impresso ontem
    rng = np.random.default_rng(3)
    r = np.asarray(Image.fromarray((rng.random((24, 128)) * 255).astype("uint8")).resize((N, N), Image.BICUBIC)).astype(float) / 255
    g = np.asarray(Image.fromarray((rng.random((256, 256)) * 255).astype("uint8")).resize((N, N), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1))).astype(float) / 255
    a = np.asarray(im).astype(float) * (.84 + .20 * r + .08 * (g - .5))[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(os.path.join(AQUI, "..", "jogo", "texturas", "porto_placas.webp"), quality=90, method=6)

    # marcas: branco sobre preto, 2 colunas x 4 linhas, cada uma 512 x 128 px = 6,2 x 1,55 m
    im = Image.new("L", (1024, 512), 0)
    d = ImageDraw.Draw(im)
    for i, t in enumerate(MARCAS):
        x, y = i % 2 * 512, i // 2 * 128
        f = B(104, 800)
        cx, cy = x + 316, y + 62
        w = d.textlength(t, font=f)
        if w > 372:
            f = B(int(104 * 372 / w), 800)
        d.text((cx, cy), t, font=f, fill=255, anchor="mm")
        s = (x + 24, y + 22, x + 108, y + 106)  # símbolo de cada empresa
        if i == 0:
            for k in range(3):
                d.arc((s[0], s[1] + 26 * k, s[0] + 44, s[1] + 26 * k + 34), 200, 340, 255, 10)
                d.arc((s[0] + 40, s[1] + 26 * k, s[2], s[1] + 26 * k + 34), 200, 340, 255, 10)
        elif i == 1:
            d.pieslice((s[0], s[1] + 10, s[2], s[3] + 10), 180, 360, 255)
            d.rectangle((s[0], s[1] + 62, s[2], s[1] + 72), fill=255)
        elif i == 2:
            d.polygon([(s[0], s[3]), ((s[0] + s[2]) / 2, s[1]), (s[2], s[3]), ((s[0] + s[2]) / 2, s[3] - 26)], fill=255)
        elif i == 3:
            d.rectangle((s[0], s[1], s[2], s[3]), outline=255, width=12)
            d.rectangle((s[0] + 28, s[1] + 28, s[2] - 28, s[3] - 28), fill=255)
        elif i == 4:
            d.polygon([(s[0] + 42, s[1]), (s[0] + 64, s[1] + 42), (s[0] + 20, s[1] + 42)], fill=255)
            d.polygon([(s[0] + 42, s[3]), (s[0] + 64, s[3] - 38), (s[0] + 20, s[3] - 38)], outline=255, width=7)
        elif i == 5:
            d.polygon([(s[0] + 36, s[1]), (s[0] + 36, s[3] - 16), (s[0], s[3] - 16)], fill=255)
            d.polygon([(s[0] + 46, s[1] + 14), (s[2], s[3] - 16), (s[0] + 46, s[3] - 16)], fill=255)
        elif i == 6:
            d.ellipse(s, outline=255, width=14)
            d.ellipse((s[0] + 28, s[1] + 28, s[2] - 28, s[3] - 28), fill=255)
        else:
            for k in range(3):
                d.polygon([(s[0] + 28 * k, s[3]), (s[0] + 28 * k + 14, s[1]), (s[0] + 28 * k + 26, s[1]), (s[0] + 28 * k + 12, s[3])], fill=255)
    im.save(os.path.join(AQUI, "..", "jogo", "texturas", "porto_marcas.webp"), quality=92, method=6)


if __name__ == "__main__":
    desenha()
