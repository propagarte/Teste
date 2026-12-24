"""Placas, relógio e letreiros pintados do Vale dos Trilhos: jogo/texturas/vale_placas.webp e o recorte de cada um em PLACAS.
Uso: python vale_placas.py"""
import math, os

AQUI = os.path.dirname(os.path.abspath(__file__))
N = 1024
# nome: (x, y, largura, altura) em pixels, com y para baixo; e o tamanho real em metros
PLACAS = {
    "estacao": ((0, 0, 1024, 160), (4.6, .72)), "data": ((0, 168, 300, 130), (1.5, .65)), "numero": ((310, 168, 190, 130), (.60, .41)), "oficina": ((510, 168, 514, 130), (3.6, .91)),
    "vagao": ((0, 306, 1024, 84), (4.2, .345)), "relogio": ((0, 400, 300, 300), (1.24, 1.24)), "bilheteria": ((310, 400, 400, 80), (1.5, .30)), "espera": ((310, 488, 400, 80), (1.5, .30)),
    "km": ((310, 576, 400, 124), (1.3, .40)), "pare": ((720, 400, 304, 80), (1.5, .39)), "tender": ((720, 488, 304, 100), (1.6, .53)), "horarios": ((720, 596, 304, 420), (.80, 1.10)),
    "tunel": ((0, 710, 700, 110), (3.0, .47)),
}


def uv(nome):
    x, y, w, h = PLACAS[nome][0]
    a, b, c, d = x / N, 1 - (y + h) / N, (x + w) / N, 1 - y / N
    return [(a, b), (c, b), (c, d), (a, d)]


def desenha():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import numpy as np
    B = lambda t, p=700: ImageFont.truetype(os.path.join(AQUI, "..", "jogo", "fontes", f"barlow-condensed-latin-{p}-normal.woff2"), t)
    im = Image.new("RGB", (N, N), (90, 80, 70))
    d = ImageDraw.Draw(im)

    def placa(n, fundo, borda, linhas, cor, raio=14, esp=6):
        x, y, w, h = PLACAS[n][0]
        d.rectangle((x, y, x + w, y + h), fill=borda)
        d.rounded_rectangle((x + 4, y + 4, x + w - 4, y + h - 4), raio, fill=fundo)
        d.rounded_rectangle((x + 10, y + 10, x + w - 10, y + h - 10), raio, outline=cor, width=esp)
        for t, tam, dy, peso in linhas:
            d.text((x + w / 2, y + h * dy), t, font=B(tam, peso), fill=cor, anchor="mm")

    placa("estacao", (18, 38, 84), (10, 20, 46), [("VALE DOS TRILHOS", 118, .48, 800)], (240, 236, 222))
    placa("data", (150, 138, 118), (120, 108, 92), [("1881", 96, .48, 800)], (72, 62, 50), 4, 4)
    placa("numero", (128, 16, 14), (190, 140, 60), [("315", 104, .47, 800)], (236, 190, 96), 8, 5)
    placa("oficina", (232, 222, 198), (120, 40, 26), [("OFICINAS", 104, .47, 800)], (120, 36, 24), 6)
    x, y, w, h = PLACAS["vagao"][0]
    d.rectangle((x, y, x + w, y + h), fill=(58, 14, 12))
    d.text((x + w / 2, y + h / 2), "E.  F.   V A L E   D O   S O L", font=B(66, 700), fill=(226, 178, 88), anchor="mm")
    placa("bilheteria", (18, 38, 84), (10, 20, 46), [("BILHETERIA", 60, .47, 700)], (240, 236, 222), 8, 3)
    placa("espera", (18, 38, 84), (10, 20, 46), [("SALA DE ESPERA", 54, .47, 700)], (240, 236, 222), 8, 3)
    placa("km", (238, 232, 214), (40, 40, 40), [("KM 304", 58, .33, 800), ("ALTITUDE 922 M", 38, .70, 600)], (32, 32, 34), 6, 4)
    placa("pare", (242, 240, 232), (30, 30, 30), [("PARE OLHE ESCUTE", 36, .48, 800)], (24, 24, 26), 2, 1)
    x, y, w, h = PLACAS["tender"][0]
    d.rectangle((x, y, x + w, y + h), fill=(14, 15, 17))
    d.text((x + w / 2, y + h / 2), "E.F.V.S.", font=B(84, 800), fill=(226, 178, 88), anchor="mm")
    placa("tunel", (96, 84, 70), (70, 60, 50), [("TÚNEL VELHO", 78, .47, 800)], (232, 214, 170), 6)
    x, y, w, h = PLACAS["horarios"][0]
    d.rectangle((x, y, x + w, y + h), fill=(34, 26, 20))
    d.rectangle((x + 12, y + 12, x + w - 12, y + h - 12), fill=(226, 214, 186))
    d.text((x + w / 2, y + 44), "HORÁRIOS", font=B(46, 800), fill=(110, 26, 20), anchor="mm")
    for i, (a, b) in enumerate((("07:15", "Neo City"), ("08:40", "Porto Azul"), ("10:05", "Obra Alta"), ("12:30", "Vila do Sol"), ("14:20", "Estaleiro"), ("16:10", "Festival"), ("18:45", "Porto Azul"), ("21:00", "Distrito Neon"))):
        yy = y + 92 + i * 38
        d.text((x + 26, yy), a, font=B(30, 700), fill=(30, 26, 22), anchor="lm")
        d.text((x + w - 26, yy), b, font=B(28, 600), fill=(30, 26, 22), anchor="rm")
        d.line((x + 24, yy + 19, x + w - 24, yy + 19), fill=(170, 156, 128), width=2)
    # relógio de estação
    x, y, w, h = PLACAS["relogio"][0]
    d.rectangle((x, y, x + w, y + h), fill=(24, 22, 20))
    c = (x + w / 2, y + h / 2)
    d.ellipse((x + 4, y + 4, x + w - 4, y + h - 4), fill=(24, 22, 20))
    d.ellipse((x + 18, y + 18, x + w - 18, y + h - 18), fill=(244, 238, 220))
    rom = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    for i in range(60):
        a = math.radians(i * 6 - 90)
        r0 = 122 if i % 5 else 114
        d.line((c[0] + r0 * math.cos(a), c[1] + r0 * math.sin(a), c[0] + 128 * math.cos(a), c[1] + 128 * math.sin(a)), fill=(20, 20, 20), width=2 if i % 5 else 5)
    for i, t in enumerate(rom):
        a = math.radians(i * 30 - 90)
        d.text((c[0] + 94 * math.cos(a), c[1] + 94 * math.sin(a)), t, font=B(34, 700), fill=(20, 20, 20), anchor="mm")
    for a, r, l in ((math.radians(150 + 10 - 90), 62, 10), (math.radians(120 - 90), 100, 7)):
        d.line((c[0] - 14 * math.cos(a), c[1] - 14 * math.sin(a), c[0] + r * math.cos(a), c[1] + r * math.sin(a)), fill=(16, 16, 18), width=l)
    d.ellipse((c[0] - 9, c[1] - 9, c[0] + 9, c[1] + 9), fill=(16, 16, 18))
    # desgaste leve
    rng = np.random.default_rng(9)
    a = np.asarray(im).astype(float)
    g = np.asarray(Image.fromarray((rng.random((128, 128)) * 255).astype("uint8")).resize((N, N), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))).astype(float) / 255
    a *= (.93 + .12 * g)[..., None]
    a += rng.normal(0, 2.0, (N, N, 1))
    Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(os.path.join(AQUI, "..", "jogo", "texturas", "vale_placas.webp"), quality=92, method=6)
    print("  placas do Vale ok", flush=True)


if __name__ == "__main__":
    desenha()
