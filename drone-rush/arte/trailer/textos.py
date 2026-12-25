"""Títulos do trailer: letras que sobem uma a uma, com o drone e os objetos da frente passando por cima delas.
  python textos.py [h|v]            monta o vídeo final do formato
  python textos.py h|v quadro N SAIDA.png [FUNDO.png]
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

AQUI = os.path.dirname(os.path.abspath(__file__)); FT = os.path.join(AQUI, "../../jogo/fontes"); F = 24
TIT, SUB = f"{FT}/barlow-condensed-latin-800-normal.woff2", f"{FT}/barlow-condensed-latin-700-normal.woff2"
BRANCO, SOL = (255, 250, 242), (255, 176, 74)
W = dict(h=(1920, 1080), v=(1080, 1920))

# Por tomada: (primeiro quadro, último quadro, linhas do título {h, v}, frase, centro y {h, v}, largura máxima {h, v}, cor)
def T(a, b, tit, frase="", y=(.36, .30), larg=(.80, .88), v=None, cor=BRANCO, corpo=(250, 330), sub=(58, 60), passo=1.15):
    return dict(passo=passo, a=a, b=b, linhas=dict(h=tit.split("|") if v is None else tit.split("|"), v=(v or tit).split("|")), frase=frase, y=dict(h=y[0], v=y[1]), larg=dict(h=larg[0], v=larg[1]), cor=cor, corpo=dict(h=corpo[0], v=corpo[1]), sub=dict(h=sub[0], v=sub[1]))


TEXTOS = dict(
    abertura=[T(9, 41, "LIGUE OS MOTORES", y=(.83, .72), v="LIGUE OS|MOTORES", corpo=(170, 230))],
    vila=[T(14, 100, "VILA DO SOL", "Entre casarões e bandeirinhas", y=(.18, .30))],
    ponte=[T(10, 70, "85 TRAVESSIAS", "Por baixo, por dentro e pelo meio", y=(.19, .26), v="85|TRAVESSIAS")],
    porto=[T(16, 112, "PORTO AZUL", "Do mar aberto ao convés do navio", y=(.185, .27))],
    vale=[T(14, 112, "VALE DOS TRILHOS", "Lado a lado com a maria-fumaça", y=(.165, .22), v="VALE DOS|TRILHOS")],
    festival=[T(14, 112, "FESTIVAL AURORA", "Rasante por cima do público", y=(.20, .24), v="FESTIVAL|AURORA")],
    neon=[T(14, 122, "DISTRITO NEON", "Rente ao asfalto molhado", y=(.205, .25), v="DISTRITO|NEON")],
    corrida=[T(52, 103, "CORRIDA", "4 pistas, 14 arcos em cada uma", y=(.21, .26))],
    moedas=[T(10, 76, "MOEDAS", "Vence quem juntar mais", y=(.215, .255))],
    batalha=[T(8, 76, "BATTLE ROYALE", "Oito drones num anel que encolhe", y=(.20, .20), v="BATTLE|ROYALE", corpo=(200, 300))],
    estudio=[T(24 * i + (0 if i else 2), 24 * i + (21 if i < 4 else 34), n, y=(.765, .74), corpo=(210, 260), passo=.5) for i, n in enumerate(("FALCÃO", "RAIO", "COMETA", "VÓRTICE", "FLECHA"))] + [T(2, 126, "", "5 modelos, 6 cores", y=(.925, .845), sub=(56, 62))],
    final=[T(66, 204, "DRONE RUSH", "Seu próximo voo é no Android", y=(.34, .30), larg=(.86, .90), v="DRONE|RUSH", corpo=(360, 430), sub=(74, 70))],
)
_f = {}


def fonte(arq, t):
    if (arq, t) not in _f:
        _f[arq, t] = ImageFont.truetype(arq, t)
    return _f[arq, t]


def exp(x):
    x = min(max(x, 0), 1); return 1 - 2 ** (-10 * x) if x < 1 else 1.0


def letras(txt, f, abre=0.0):
    """[(letra, x)] com o ajuste entre pares da fonte; abre: espaço extra entre letras."""
    r, x = [], 0.0
    for i, c in enumerate(txt):
        r.append((c, x)); par = txt[i:i + 2]; x += (f.getlength(par) - f.getlength(par[1])) if len(par) == 2 else f.getlength(c); x += abre
    return r, x - abre


def desenha(tela, n, q, fm, parte):
    """Soma na máscara o título q no quadro n (fracionário)."""
    w, h = tela.size; l = q["linhas"][fm]; dur = q["b"] - q["a"]; k = n - q["a"]; sai = 1 - min(max((n - (q["b"] - 6)) / 6, 0), 1); sai = sai * sai * (3 - 2 * sai)
    if k < 0 or sai <= 0:
        return
    d = ImageDraw.Draw(tela); cresce = 1 + .030 * k / dur; tam = q["corpo"][fm]
    maior = max((letras(x, fonte(TIT, 100))[1] for x in l if x), default=0)
    if maior:
        tam = min(tam, int(100 * q["larg"][fm] * w / maior))
    t = max(8, round(tam * cresce)); ent = tam * .86; yc = q["y"][fm] * h; j = 0; base = yc - ent * (len(l) - 1) / 2
    if maior and parte == 0:
        f = fonte(TIT, t); alt = -f.getbbox("H", anchor="ls")[1]
        for a, x in enumerate(l):
            ab = tam * (.10 * (1 - exp(k / 22)) + .012 * (1 - sai) * 6); ls, larg = letras(x, f, ab); y = base + a * ent * cresce + alt / 2
            for c, px in ls:
                e = exp((k - j * q["passo"]) / 13); j += 1
                if e <= 0 or c == " ":
                    continue
                g = Image.new("L", (int(f.getlength(c)) + 40, int(alt * 1.62)), 0); ImageDraw.Draw(g).text((20, alt * 1.30 + (1 - e) * alt * 1.45), c, font=f, fill=int(255 * sai), anchor="ls")
                tela.paste(255, (int(round(w / 2 - larg / 2 + px - 20)), int(round(y - alt * 1.30))), g)
    if q["frase"] and parte == 1:
        base += (len(l) - 1) * ent * cresce; f = fonte(SUB, q["sub"][fm]); ks = k - (9 if maior else 2); e = exp(ks / 16)
        if e > 0:
            ab = q["sub"][fm] * (.035 + .10 * (1 - e)); ls, larg = letras(q["frase"], f, ab); y = (base + tam * .36 + q["sub"][fm] * 1.45) if maior else yc
            for c, px in ls:
                d.text((w / 2 - larg / 2 + px, y), c, font=f, fill=int(255 * min(1, max(ks, 0) / 7) * sai), anchor="ls")


def compoe(img, nome, n, fm, frente=None):
    """img: quadro (float 0..1, RGB). Desenha os títulos da tomada."""
    w, h = W[fm]
    for q in TEXTOS.get(nome, []):
        if not (q["a"] - 1 <= n <= q["b"] + 1):
            continue
        a = np.zeros((h, w), "f4"); sb = np.zeros((h // 4, w // 4), "f4"); ss = np.linspace(-.25, .25, 15) if n - q["a"] < 26 or q["b"] - n < 7 else (0,)
        for parte in (0, 1):  # o título passa por trás do que está na frente; a frase fica sempre inteira
            b = np.zeros((h, w), "f4")
            for s in ss:
                m = Image.new("L", (w, h), 0); desenha(m, n + s, q, fm, parte); b += np.asarray(m, "f4") / 255 / len(ss)
            if parte:
                sb = np.minimum(gaussian_filter(b[::4, ::4], 5) * 2.6 + gaussian_filter(b[::4, ::4], 14) * 2.2, 1)
            a = np.maximum(a, b * (1 - frente) if frente is not None and parte == 0 else b)
        if a.max() <= 0:
            continue
        p = a[::4, ::4]; som = np.asarray(Image.fromarray(gaussian_filter(p, 15) * 1.15).resize((w, h), Image.BILINEAR)); luz = np.asarray(Image.fromarray(gaussian_filter(p, 5) * .55 + gaussian_filter(p, 22) * .9).resize((w, h), Image.BILINEAR))
        c = np.array(q["cor"], "f4") / 255; clar = float(np.clip(img[::8, ::8][a[::8, ::8] > .2].mean() if (a[::8, ::8] > .2).any() else .5, 0, 1))
        sb = np.asarray(Image.fromarray(sb.astype("f4")).resize((w, h), Image.BILINEAR)); img = img * (1 - np.clip(som * (.12 + .36 * clar), 0, .5)[..., None]) * (1 - sb * (.12 + .42 * clar))[..., None]; esc = 1 - img
        img = 1 - esc * (1 - np.clip(luz * .20 * (1 - clar), 0, 1)[..., None] * c); img = img * (1 - a[..., None]) + c * a[..., None]
    return img


def escala(img, e):
    """Amplia em volta do centro (e >= 1)."""
    h, w = img.shape[:2]; k = 1 / e
    return np.stack([np.asarray(Image.fromarray(img[..., c]).transform((w, h), Image.AFFINE, (k, 0, w / 2 * (1 - k), 0, k, h / 2 * (1 - k)), Image.BICUBIC)) for c in range(3)], -1)


def empurra(img, e0, e1, n=6):
    """Avanço rápido da câmera: média de várias ampliações entre e0 e e1."""
    return sum(escala(img, e0 + (e1 - e0) * (i + .5) / n) for i in range(n)) / n


ZOOM = {"porto2", "corrida", "moedas", "batalha", "estudio"}  # cortes com avanço rápido na entrada
SAIDA = 5


def le(arq, w, h, cinza, pasta):
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", f"{pasta}/{arq}.mkv", "-vf", f"scale={w}:{h}:flags=bicubic", "-f", "rawvideo", "-pix_fmt", "gray" if cinza else "rgb48le", "-"], stdout=subprocess.PIPE)
    b = w * h * (1 if cinza else 6)
    while True:
        d = p.stdout.read(b)
        if len(d) < b:
            break
        yield (np.frombuffer(d, "u1").reshape(h, w).astype("f4") / 255) if cinza else (np.frombuffer(d, "<u2").reshape(h, w, 3).astype("f4") / 65535)
    p.wait()


def main():
    fm = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == "prova":  # prova TOMADA N SAIDA FUNDO [FRENTE]
        img = np.asarray(Image.open(sys.argv[6]).convert("RGB").resize(W[fm]), "f4") / 255; fr = np.asarray(Image.open(sys.argv[7]).convert("L").resize(W[fm]), "f4") / 255 if len(sys.argv) > 7 else None
        Image.fromarray((compoe(img, sys.argv[3], int(sys.argv[4]), fm, fr) * 255).astype("u1")).save(sys.argv[5]); return
    import json
    D = os.environ.get("TRAILER_DADOS", os.path.expanduser("~/.cache/drone-rush-trailer")); prev = bool(os.environ.get("PREVIA")); pasta = f"{D}/base" + ("_previa" if prev else ""); w, h = W[fm]; saida = sys.argv[2]
    roteiro = json.load(open(os.path.join(AQUI, "roteiro.json"))); so = sys.argv[3].split(",") if len(sys.argv) > 3 else [q[0] for q in roteiro]; total = sum(q[1] for q in roteiro if q[0] in so); rg = np.random.default_rng(1)
    cano = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(F), "-i", "-", "-c:v", "libx264", "-preset", "veryfast" if prev else "slow", "-crf", "20" if prev else "15", "-profile:v", "high", "-pix_fmt", "yuv420p", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
    g = 0; ult = [q[0] for q in roteiro if q[0] in so]
    for i, (nome, dur) in enumerate([q for q in roteiro if q[0] in so]):
        n = 0
        for img, fr in zip(le(f"{nome}_{fm}", w, h, False, pasta), le(f"{nome}_{fm}m", w, h, True, pasta)):
            if nome in ZOOM and n < 6:
                a, b = [1 + .16 * (1 - (n + d) / 6) ** 3 for d in (0, .6)]; img = empurra(img, a, b)
            seg = ult[i + 1] if i + 1 < len(ult) else None
            if seg in ZOOM and dur - n <= SAIDA:
                k = SAIDA - (dur - n); a, b = [1 + .15 * ((k + d) / SAIDA) ** 2 for d in (0, .7)]; img = empurra(img, a, b)
            img = compoe(img, nome, n, fm, fr); lu = min(1, (g + 1) / 10) if so[0] == roteiro[0][0] else 1
            if g >= total - 18 and nome == "final":
                lu = max(0, (total - 2 - g) / 16)
            img = np.clip(img * lu, 0, 1) * 255 + rg.random(img.shape[:2], "f4")[..., None]  # pontilhado: evita faixas no céu
            cano.stdin.write(np.minimum(img, 255).astype("u1").tobytes()); n += 1; g += 1
        assert n == dur, (nome, n, dur)
    cano.stdin.close(); assert cano.wait() == 0; print(saida, g, "quadros")


if __name__ == "__main__":
    main()
