"""Letreiros de neon e anúncios do Distrito Neon.
Saídas: jogo/texturas/neon_letreiros.webp (atlas), jogo/texturas/lista_anuncios.webp (6 telas) e arte/neon_letreiros.json (recortes e cores).
Uso: python arte/neon_letreiros.py [pasta com nave_cometa.png, nave_vortice.png, nave_flecha.png]"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(AQUI, "..", "jogo", "texturas")
F = lambda n, t: ImageFont.truetype(f"{AQUI}/fontes/{n}.ttf", t)
B = lambda peso, t: ImageFont.truetype(os.path.join(AQUI, "..", "jogo", "fontes", f"barlow-condensed-latin-{peso}-normal.woff2"), t)
PM = 84  # pixels por metro
ROSA, CIANO, AMBAR, VERDE, ROXO, VERM, AZUL, BRANCO, LIMAO = (255, 40, 120), (30, 215, 255), (255, 150, 30), (40, 255, 130), (165, 70, 255), (255, 45, 35), (50, 110, 255), (255, 236, 214), (200, 255, 60)

# nome: (largura m, altura m, texto, fonte, cor do texto, cor da moldura ou None, estilo)
# estilos: tubo (neon de vidro), caixa (acrílico aceso por trás), letra (letra-caixa luminosa)
H = {
    "acai": (4.6, 1.1, "AÇAÍ 24H", "Bungee", ROXO, None, "caixa"), "lanches": (4.6, 1.1, "Lanches do Zé", "Pacifico", AMBAR, ROSA, "tubo"),
    "pastel": (4.6, 1.1, "PASTEL & CALDO", "Bungee", VERM, None, "caixa"), "farmacia": (4.6, 1.1, "FARMÁCIA", "Righteous", VERDE, VERDE, "letra"),
    "barbearia": (4.6, 1.1, "Barbearia", "Yellowtail", CIANO, VERM, "tubo"), "lavanderia": (4.6, 1.1, "LAVANDERIA 24H", "Righteous", AZUL, None, "caixa"),
    "eclipse": (6.4, 1.6, "CINE ECLIPSE", "Monoton", AMBAR, ROSA, "tubo"), "fliperama": (5.6, 1.3, "FLIPERAMA", "Audiowide", VERDE, ROSA, "tubo"),
    "karaoke": (5.6, 1.3, "Karaokê Saturno", "Pacifico", ROSA, CIANO, "tubo"), "tatuagem": (4.6, 1.1, "TATUAGEM", "TiltNeon", VERM, None, "tubo"),
    "sebo": (4.6, 1.1, "Sebo Estelar", "Yellowtail", AMBAR, None, "tubo"), "chaveiro": (3.4, .9, "CHAVEIRO", "Bungee", AMBAR, None, "caixa"),
    "boteco": (5.6, 1.4, "Boteco Neon", "Neonderthaw", ROSA, None, "tubo"), "padaria": (4.6, 1.1, "Padaria Lua Cheia", "Pacifico", BRANCO, None, "letra"),
    "discos": (3.4, 1.1, "DISCOS", "Monoton", ROXO, None, "tubo"), "ramen": (4.6, 1.1, "RAMEN DA VILA", "DelaGothicOne", BRANCO, None, "caixa_v"),
    "miragem": (6.4, 1.6, "Hotel Miragem", "Neonderthaw", CIANO, ROXO, "tubo"), "estacione": (6.4, 1.3, "ESTACIONE  24H", "Righteous", AZUL, BRANCO, "letra"),
    "mercado": (8.4, 1.8, "MERCADO NEON", "Bungee", AMBAR, VERM, "tubo"), "galeria": (8.4, 1.6, "GALERIA AURORA", "TiltNeon", ROSA, CIANO, "tubo"),
    "estacao": (6.4, 1.0, "ESTAÇÃO NEON", "Righteous", BRANCO, None, "caixa_a"), "eletronica": (4.6, 1.1, "ELETRÔNICA", "Audiowide", CIANO, None, "letra"),
    "relogios": (3.4, .9, "RELÓGIOS", "Righteous", BRANCO, None, "letra"), "flores": (3.4, 1.1, "Flores", "Pacifico", ROSA, VERDE, "tubo"),
    "sushi": (3.4, 1.1, "SUSHI", "DelaGothicOne", VERM, None, "tubo"), "otica": (3.4, .9, "ÓTICA", "Audiowide", CIANO, None, "caixa"),
    "banca": (3.4, .9, "BANCA", "Bungee", AMBAR, None, "caixa"), "pizza": (3.4, 1.1, "Pizza", "Yellowtail", VERM, VERDE, "tubo"),
    "cafe": (3.4, 1.1, "Café", "Neonderthaw", AMBAR, None, "tubo"), "pet": (3.4, .9, "PET SHOP", "Bungee", LIMAO, None, "caixa"),
    "aberto": (1.7, .7, "ABERTO", "TiltNeon", VERM, AZUL, "tubo"), "h24": (1.2, .7, "24H", "TiltNeon", CIANO, ROSA, "tubo"),
    "distrito": (12.0, 2.4, "DISTRITO NEON", "Monoton", ROSA, CIANO, "tubo"), "torre": (8.4, 1.6, "TORRE ÁTRIO", "Audiowide", CIANO, None, "letra"),
}
V = {  # verticais: letras empilhadas
    "v_hotel": (1.3, 6.4, "HOTEL", "Righteous", ROSA, CIANO, "tubo"), "v_ramen": (1.3, 5.6, "RAMEN", "DelaGothicOne", VERM, None, "caixa_v"),
    "v_karaoke": (1.3, 7.4, "KARAOKÊ", "Bungee", CIANO, ROSA, "tubo"), "v_cinema": (1.3, 6.4, "CINEMA", "Audiowide", AMBAR, VERM, "tubo"),
    "v_bar": (1.3, 3.6, "BAR", "Bungee", VERM, AMBAR, "tubo"), "v_jogos": (1.3, 5.6, "JOGOS", "Audiowide", VERDE, ROXO, "tubo"),
    "v_livros": (1.3, 6.0, "LIVROS", "TiltNeon", AMBAR, None, "tubo"), "v_drogaria": (1.3, 7.4, "DROGARIA", "Righteous", VERDE, None, "caixa"),
    "v_pizza": (1.3, 5.6, "PIZZA", "Bungee", BRANCO, None, "caixa_v"), "v_teatro": (1.3, 6.4, "TEATRO", "TiltNeon", ROXO, ROSA, "tubo"),
}
ICO = {"i_lua": AMBAR, "i_xicara": BRANCO, "i_tigela": AMBAR, "i_saturno": ROXO, "i_seta": VERM, "i_nota": ROSA, "i_drone": CIANO, "i_coracao": ROSA, "i_raio": LIMAO, "i_cruz": VERDE}


def brilho(masc, cor, w, forte=1.0):
    """Tubo de vidro aceso: miolo quase branco, cor saturada em volta e halo largo."""
    m = np.asarray(masc, float) / 255
    a = np.asarray(masc.filter(ImageFilter.GaussianBlur(w * .55)), float) / 255
    b = np.asarray(masc.filter(ImageFilter.GaussianBlur(w * 3.0)), float) / 255
    miolo = np.asarray(masc.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8)), float) / 255
    c = np.array(cor, float) / 255
    out = c * np.clip(a * 1.05 + b * .55 * forte, 0, 1.2)[..., None]
    out = out * (1 - m[..., None]) + (c * 1.0) * m[..., None]
    return out + (np.array([1, 1, 1]) * .55 + c * .1) * (miolo ** 2)[..., None] * .75


def contorno(masc, w):
    d = masc.filter(ImageFilter.MaxFilter(w | 1))
    return ImageChops.subtract(d, masc.filter(ImageFilter.MinFilter(3)))


def cabe(fonte, texto, L, A):
    t = 400
    f = F(fonte, t)
    x0, y0, x1, y1 = f.getbbox(texto)
    return F(fonte, max(8, int(t * min(L / (x1 - x0), A / (y1 - y0)))))


def placa(w, h, texto, fonte, cor, mold, estilo, vertical=False):
    W, A = int(w * PM), int(h * PM)
    S = 2
    masc = Image.new("L", (W * S, A * S), 0)
    d = ImageDraw.Draw(masc)
    mx = my = int(.16 * PM * S)
    if vertical:
        n = len(texto)
        passo = (A * S - 2 * my) / n
        f = min((cabe(fonte, c, W * S - 2 * mx, passo * .80) for c in "MOHA"), key=lambda q: q.size)
        for i, c in enumerate(texto):
            x0, y0, x1, y1 = f.getbbox(c)
            d.text((W * S / 2 - (x0 + x1) / 2, my + passo * (i + .5) - (y0 + y1) / 2), c, font=f, fill=255)
    else:
        f = cabe(fonte, texto, W * S - 2 * mx - (my if mold else 0), A * S - 2 * my - (my * .8 if mold else 0))
        x0, y0, x1, y1 = f.getbbox(texto)
        d.text((W * S / 2 - (x0 + x1) / 2, A * S / 2 - (y0 + y1) / 2), texto, font=f, fill=255)
    fundo = np.zeros((A * S, W * S, 3)) + np.array([.012, .012, .016])
    if estilo == "tubo":
        fino = fonte in ("TiltNeon", "Neonderthaw", "Monoton", "Yellowtail")
        if not fino:
            masc = contorno(masc, 5)
        im = fundo + brilho(masc, cor, 7 if fino else 5)
    elif estilo == "letra":
        im = fundo + brilho(masc, cor, 6, .8) * .95
    else:
        base = {"caixa": cor, "caixa_v": VERM, "caixa_a": AZUL}[estilo]
        yy = np.linspace(-1, 1, A * S)[:, None]
        xx = np.linspace(-1, 1, W * S)[None]
        luz = (.62 + .38 * np.cos(xx * 9) * .15 + .20 * (1 - yy ** 2) - .12 * xx ** 6)[..., None]
        im = np.array(base, float) / 255 * luz * .80
        m = np.asarray(masc.filter(ImageFilter.GaussianBlur(1)), float)[..., None] / 255
        im = im * (1 - m) + np.array([1.0, .97, .90]) * m
        q = np.asarray(ImageChops.invert(retang(W * S, A * S, 6, 0)), float)[..., None] / 255
        im = im * (1 - q * .9)
    if mold:
        b = retang(W * S, A * S, int(.055 * PM * S), 5, borda=True)
        im = im + brilho(b, mold, 5, .7)
    return Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8")).resize((W, A), Image.LANCZOS)


def retang(W, A, rec, esp, borda=False):
    m = Image.new("L", (W, A), 0)
    d = ImageDraw.Draw(m)
    if borda:
        d.rounded_rectangle((rec, rec, W - rec, A - rec), radius=16, outline=255, width=esp)
    else:
        d.rounded_rectangle((rec, rec, W - rec, A - rec), radius=8, fill=255)
    return m


def icone(nome, cor):
    N = int(2.0 * PM) * 2
    m = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(m)
    q = lambda *p: [(x * N, y * N) for x, y in p]
    L = 8
    if nome == "i_lua":
        d.arc((N * .18, N * .15, N * .82, N * .85), 40, 320, fill=255, width=L)
        d.arc((N * .40, N * .22, N * .92, N * .78), 78, 282, fill=255, width=L)
    elif nome == "i_xicara":
        d.line(q((.2, .42), (.26, .78), (.62, .78), (.70, .42), (.2, .42)), fill=255, width=L, joint="curve")
        d.arc((N * .60, N * .46, N * .84, N * .70), 260, 100, fill=255, width=L)
        for x in (.34, .46, .58):
            d.line([(N * (x + .025 * math.sin(k * .9)), N * (.34 - k * .025)) for k in range(8)], fill=255, width=L - 2)
    elif nome == "i_tigela":
        d.chord((N * .14, N * .20, N * .86, N * .84), 0, 180, outline=255, width=L)
        for k in range(3):
            d.line([(N * (.22 + t * .02), N * (.46 - k * .05 + .018 * math.sin(t * .8 + k))) for t in range(29)], fill=255, width=L - 2)
        d.line(q((.50, .42), (.86, .10)), fill=255, width=L)
        d.line(q((.58, .44), (.92, .16)), fill=255, width=L)
    elif nome == "i_saturno":
        d.ellipse((N * .28, N * .28, N * .72, N * .72), outline=255, width=L)
        pts = [(N * (.5 + .44 * math.cos(a) * .94 + .10 * math.sin(a)), N * (.5 - .16 * math.cos(a) + .11 * math.sin(a))) for a in np.linspace(math.radians(-28), math.radians(208), 60)]
        d.line(pts, fill=255, width=L, joint="curve")
    elif nome == "i_seta":
        for k in range(3):
            d.line(q((.30 + 0, .16 + k * .24), (.5, .32 + k * .24), (.70, .16 + k * .24)), fill=255, width=L + 4, joint="curve")
    elif nome == "i_nota":
        d.ellipse((N * .20, N * .66, N * .40, N * .82), outline=255, width=L)
        d.ellipse((N * .58, N * .58, N * .78, N * .74), outline=255, width=L)
        d.line(q((.40, .74), (.40, .26), (.78, .18), (.78, .66)), fill=255, width=L, joint="curve")
    elif nome == "i_drone":
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = .5 + sx * .28, .5 + sy * .22
                d.ellipse((N * (x - .14), N * (y - .14), N * (x + .14), N * (y + .14)), outline=255, width=L)
                d.line(q((.5 + sx * .07, .5 + sy * .05), (x, y)), fill=255, width=L)
        d.rounded_rectangle((N * .42, N * .38, N * .58, N * .62), radius=18, outline=255, width=L)
    elif nome == "i_coracao":
        d.line([(N * (.5 + .021 * 16 * math.sin(t) ** 3), N * (.47 - .021 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)))) for t in np.linspace(0, 6.3, 80)], fill=255, width=L, joint="curve")
    elif nome == "i_raio":
        d.line(q((.58, .10), (.30, .54), (.50, .54), (.40, .90), (.72, .42), (.52, .42), (.58, .10)), fill=255, width=L, joint="curve")
    elif nome == "i_cruz":
        d.line(q((.38, .14), (.62, .14), (.62, .38), (.86, .38), (.86, .62), (.62, .62), (.62, .86), (.38, .86), (.38, .62), (.14, .62), (.14, .38), (.38, .38), (.38, .14)), fill=255, width=L, joint="curve")
    im = brilho(m, cor, 7) + np.array([.010, .010, .014])
    return Image.fromarray((np.clip(im, 0, 1) * 255).astype("uint8")).resize((N // 2, N // 2), Image.LANCZOS)


def atlas():
    itens = [(k, v[0], v[1], placa(*v)) for k, v in H.items()] + [(k, v[0], v[1], placa(*v, vertical=True)) for k, v in V.items()] + [(k, 2.0, 2.0, icone(k, c)) for k, c in ICO.items()]
    itens.sort(key=lambda q: -q[3].height)
    N, G = 2048, 6
    a = Image.new("RGB", (N, N))
    livres = [(G, G, N - 2 * G, N - 2 * G)]
    rec = {}
    for k, w, h, im in itens:  # guilhotina: melhor encaixe pelo lado menor
        iw, ih = im.width + G, im.height + G
        c = [(min(q[2] - iw, q[3] - ih), i) for i, q in enumerate(livres) if q[2] >= iw and q[3] >= ih]
        assert c, "atlas cheio em " + k
        x, y, L, A = livres.pop(min(c)[1])
        a.paste(im, (x, y))
        if L - iw < A - ih:
            livres += [(x + iw, y, L - iw, ih), (x, y + ih, L, A - ih)]
        else:
            livres += [(x + iw, y, L - iw, A), (x, y + ih, iw, A - ih)]
        lin = (np.asarray(im, float) / 255) ** 2.2
        cor = lin.mean((0, 1))
        rec[k] = {"r": [x / N, y / N, (x + im.width) / N, (y + im.height) / N], "w": w, "h": h, "cor": [round(float(v), 4) for v in cor]}
    a.save(f"{TEX}/neon_letreiros.webp", quality=93, method=6)
    return rec


# ---------------------------------------------------------------- anúncios
def degrade(W, A, c0, c1, c2=None):
    t = np.linspace(0, 1, A)[:, None, None]
    c0, c1 = np.array(c0, float), np.array(c1, float)
    g = c0 * (1 - t) + c1 * t if c2 is None else np.where(t < .5, c0 * (1 - 2 * t) + c1 * 2 * t, c1 * (2 - 2 * t) + np.array(c2, float) * (2 * t - 1))
    return Image.fromarray(np.broadcast_to(g, (A, W, 3)).astype("uint8").copy())


def anuncios(pasta):
    W, A = 1024, 512
    telas = []
    rng = np.random.default_rng(5)

    def nave(arq, larg, cx, cy, im):
        p = f"{pasta}/{arq}.png"
        if os.path.exists(p):
            n = Image.open(p).convert("RGBA")
            n = n.crop(n.getbbox())
            n = n.resize((larg, int(n.height * larg / n.width)), Image.LANCZOS)
            im.paste(n, (int(cx - n.width / 2), int(cy - n.height / 2)), n)

    # 1 Cometa
    im = degrade(W, A, (30, 4, 60), (210, 30, 90), (255, 150, 60))
    d = ImageDraw.Draw(im)
    for k in range(60):
        y = rng.integers(0, A)
        d.line((0, y, W, y), fill=tuple(int(v) for v in (255, 190 + rng.integers(0, 60), 160)), width=int(rng.integers(1, 3))) if k % 3 == 0 else None
    nave("nave_cometa", 620, 640, 250, im)
    d.text((48, 40), "COMETA", font=F("Righteous", 150), fill="white")
    d.text((52, 430), "Voe na frente do pôr do sol", font=B(700, 54), fill="white", anchor="lm")
    telas.append(im)
    # 2 Vórtice
    im = degrade(W, A, (2, 14, 40), (4, 60, 110))
    d = ImageDraw.Draw(im)
    for r in range(60, 560, 34):
        d.ellipse((330 - r * 1.5, 270 - r * .62, 330 + r * 1.5, 270 + r * .62), outline=(20, 150 + r // 8, 220), width=3)
    nave("nave_vortice", 560, 330, 262, im)
    d.text((980, 90), "VÓRTICE", font=F("Audiowide", 104), fill=(160, 240, 255), anchor="rm")
    d.text((980, 440), "O futuro gira", font=B(700, 60), fill="white", anchor="rm")
    telas.append(im)
    # 3 refrigerante
    im = degrade(W, A, (255, 60, 80), (255, 140, 40))
    d = ImageDraw.Draw(im)
    for k in range(18):
        a = k * 2 * math.pi / 18
        d.polygon([(760, 270), (760 + 900 * math.cos(a), 270 + 900 * math.sin(a)), (760 + 900 * math.cos(a + .17), 270 + 900 * math.sin(a + .17))], fill=(255, 170, 60))
    d.rounded_rectangle((680, 60, 850, 470), radius=30, fill=(20, 150, 70), outline=(230, 255, 230), width=6)
    d.rectangle((686, 100, 844, 116), fill=(200, 220, 205))
    lt = Image.new("RGBA", (330, 120), (0, 0, 0, 0))
    ImageDraw.Draw(lt).text((165, 60), "Tupã", font=F("Pacifico", 84), fill="white", anchor="mm")
    lt = lt.rotate(90, expand=True)
    im.paste(lt, (765 - lt.width // 2, 285 - lt.height // 2), lt)
    for _ in range(70):
        x, y, r = rng.integers(686, 840), rng.integers(130, 460), rng.integers(2, 6)
        d.ellipse((x, y, x + r, y + r), fill=(215, 255, 225))
    d.text((40, 60), "GUARANÁ", font=F("Bungee", 108), fill="white")
    d.text((40, 180), "TUPÃ", font=F("Bungee", 190), fill=(255, 240, 80))
    d.text((46, 440), "Gelado como a madrugada", font=B(700, 52), fill="white", anchor="lm")
    telas.append(im)
    # 4 festival
    im = degrade(W, A, (10, 6, 40), (90, 20, 130), (255, 90, 120))
    d = ImageDraw.Draw(im)
    for k in range(9):
        x = 512 + (k - 4) * 60
        d.polygon([(x, A), (x + (k - 4) * 130 - 50, 0), (x + (k - 4) * 130 + 50, 0)], fill=(120 + k * 14, 50, 190))
    for x in range(0, W, 26):  # plateia
        h = 60 + int(rng.integers(0, 40))
        d.ellipse((x, A - h, x + 30, A - h + 34), fill=(12, 6, 26))
        d.rectangle((x - 4, A - h + 26, x + 34, A), fill=(12, 6, 26))
        if rng.random() < .45:
            d.line((x + 26, A - h + 34, x + 40, A - h - 40), fill=(12, 6, 26), width=9)
    d.text((512, 150), "AURORA", font=F("Monoton", 170), fill="white", anchor="mm")
    d.text((512, 290), "FESTIVAL  ·  HOJE  ·  ENTRADA LIVRE", font=B(800, 54), fill=(255, 220, 120), anchor="mm")
    telas.append(im)
    # 5 corrida
    im = degrade(W, A, (4, 30, 24), (0, 120, 90))
    d = ImageDraw.Draw(im)
    for k in range(6):
        x, r = 140 + k * 70, 60 + k * 34
        d.ellipse((x - r * .5, 260 - r, x + r * .5, 260 + r), outline=(90 + k * 26, 255, 170), width=5 + k * 2)
    nave("nave_flecha", 430, 700, 210, im)
    d.text((980, 400), "COPA DRONE", font=F("Audiowide", 92), fill="white", anchor="rm")
    d.text((980, 468), "14 arcos. Um recorde. O seu.", font=B(700, 44), fill=(190, 255, 220), anchor="rm")
    telas.append(im)
    # 6 café
    im = degrade(W, A, (24, 12, 8), (92, 46, 22))
    d = ImageDraw.Draw(im)
    d.ellipse((560, 60, 980, 480), fill=(236, 214, 178))
    d.ellipse((600, 100, 940, 440), fill=(60, 28, 14))
    d.ellipse((622, 122, 918, 418), fill=(150, 92, 50))
    for k in range(7):  # folha de leite
        w = 118 - abs(k - 2) * 24
        d.chord((770 - w, 160 + k * 32, 770 + w, 214 + k * 32), 20, 160, fill=(245, 226, 196))
    d.text((44, 70), "Café", font=F("Pacifico", 150), fill=(255, 226, 180))
    d.text((44, 262), "LUA CHEIA", font=F("Righteous", 88), fill="white")
    d.text((48, 420), "Abre quando todo mundo dorme", font=B(700, 48), fill=(255, 210, 150), anchor="lm")
    telas.append(im)
    t = Image.new("RGB", (W, A * len(telas)))
    for i, x in enumerate(telas):
        t.paste(x, (0, i * A))
    t.save(f"{TEX}/lista_anuncios.webp", quality=90, method=6)
    return [[round(float(v), 4) for v in ((np.asarray(x, float) / 255) ** 2.2).mean((0, 1))] for x in telas]


if __name__ == "__main__":
    r = atlas()
    an = anuncios(sys.argv[1] if len(sys.argv) > 1 else "")
    json.dump({"letreiros": r, "anuncios": an}, open(f"{AQUI}/neon_letreiros.json", "w"), separators=(",", ":"))
    print(len(r), "letreiros,", len(an), "anúncios")
