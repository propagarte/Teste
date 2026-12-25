"""Revelação de cada tomada: névoa, foco e cor."""
import math


def sol(az, el):
    a, e = math.radians(az), math.radians(el)
    return (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))


def suave(x):
    x = min(max(x, 0), 1); return x * x * (3 - 2 * x)


POS = dict(
    abertura=dict(exposicao=.3, brilho=.7, corte=1.0, vinheta=.3, grao=.02, foco=dict(d=.44, forca=5.5, max=30)),
    ponte=dict(pct=96, sub_max=56, finura=4, sol=sol(184, 9), nevoa=dict(beta=.0016, altura=30, base=-2, ar=(.22, .25, .32), sol=(.95, .50, .24), g=.72), exposicao=.25, brilho=.45, corte=1.6, veu=.03, lut='h', sat=1.12),
    porto2=dict(pct=92, sub_max=28, sol=sol(205, 34), nevoa=dict(beta=.00075, altura=120, base=-2, ar=(.46, .60, .80), sol=(.7, .6, .5), g=.6), exposicao=lambda t: .5 + 2.0 * suave((t - 1.45) / .45), brilho=.4, sat=1.1),
    corrida=dict(pct=98, sub_max=36, sol=sol(38, 15), nevoa=dict(beta=.0011, altura=70, base=-2, ar=(.38, .36, .46), sol=(1.1, .65, .40), g=.7), exposicao=.45, brilho=.8, sat=1.08, veu=.04),
    moedas=dict(foco=dict(d=3.6, forca=10, max=12), sol=sol(172, 19), nevoa=dict(beta=.0016, altura=50, base=0, ar=(.40, .44, .52), sol=(1.2, .8, .5), g=.7), exposicao=.15, brilho=.6, lut='h', sat=1.14, branco=(1.05, 1.0, .93)),
    batalha=dict(pct=96, sub_max=52, finura=4, foco=dict(d=6.5, forca=60, max=14), nevoa=dict(beta=.0042, altura=45, base=0, ar=(.030, .022, .060)), exposicao=.2, brilho=.9, corte=.8, sat=1.12, veu=.05),
    final=dict(pct=96, sub_max=52, finura=4, sol=sol(176, 6.8), nevoa=dict(beta=.0016, altura=60, base=-2, ar=(.24, .22, .30), sol=(1.15, .54, .24), g=.76), exposicao=.05, brilho=.55, corte=1.5, veu=.03, lut='h', sat=1.14),
    festival=dict(pct=96, sub_max=52, finura=4, foco=dict(d=3.6, forca=13, max=12), nevoa=dict(beta=.004, altura=25, base=0, ar=(.020, .016, .050)), exposicao=.6, brilho=.7, corte=1.2, sat=1.1, veu=.04, feixes=.75),
    estudio=dict(sub_max=36, exposicao=0, brilho=.6, corte=1.0, vinheta=.25, grao=.02),
    neon=dict(pct=96, sub_max=52, finura=4, foco=dict(d=3.4, forca=30, max=16), nevoa=dict(beta=.0045, altura=30, base=0, ar=(.035, .022, .060)), exposicao=0, brilho=.9, corte=.8, sat=1.12, veu=.05),
    vale=dict(sol=sol(203, 17), nevoa=dict(beta=.0026, altura=22, base=0, ar=(.36, .42, .48), sol=(1.2, .75, .42), g=.7), exposicao=.55, brilho=.5, veu=.04),
    porto=dict(foco=dict(d=4.5, forca=8, max=12), sol=sol(205, 34), nevoa=dict(beta=.00075, altura=120, base=-2, ar=(.46, .60, .80), sol=(.7, .6, .5), g=.6), exposicao=.35, brilho=.4, sat=1.1),
    vila=dict(pct=96, sub_max=52, finura=4, sol=sol(188, 11), nevoa=dict(beta=.0017, altura=40, base=0, ar=(.26, .28, .34), sol=(1.1, .60, .28), g=.74), foco=dict(d=3.5, forca=9, max=9), exposicao=.1, brilho=.5, veu=.03, lut='h', sat=1.12),
)


# distância (m) em que o título "está" na cena: o que fica mais perto da câmera passa por cima das letras
for k, d in dict(abertura=0, vila=6.5, ponte=10, porto=9, porto2=0, vale=17.5, festival=7, neon=6.5, corrida=12, moedas=5.5, batalha=9, estudio=0, final=40).items():
    POS[k]["titulo"] = d
