"""Revelação de cada tomada: névoa, foco e cor."""
import math


def sol(az, el):
    a, e = math.radians(az), math.radians(el)
    return (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))


POS = dict(
    abertura=dict(exposicao=.3, brilho=.7, corte=1.0, vinheta=.3, grao=.02, foco=dict(d=.44, forca=5.5, max=30)),
    ponte=dict(sol=sol(184, 9), nevoa=dict(beta=.0030, altura=30, base=-2, ar=(.26, .27, .32), sol=(1.5, .80, .38), g=.72), exposicao=.4, brilho=.6, veu=.06),
    porto2=dict(sol=sol(205, 34), nevoa=dict(beta=.00075, altura=120, base=-2, ar=(.46, .60, .80), sol=(.7, .6, .5), g=.6), exposicao=.6, brilho=.4, sat=1.1),
    corrida=dict(sol=sol(222, 11), nevoa=dict(beta=.0014, altura=70, base=-2, ar=(.36, .34, .42), sol=(1.3, .75, .40), g=.7), exposicao=.35, brilho=.8, sat=1.08, veu=.04),
    moedas=dict(sol=sol(172, 19), nevoa=dict(beta=.0016, altura=50, base=0, ar=(.40, .44, .52), sol=(1.2, .8, .5), g=.7), exposicao=.3, brilho=.6),
    batalha=dict(nevoa=dict(beta=.0042, altura=45, base=0, ar=(.030, .022, .060)), exposicao=.2, brilho=.9, corte=.8, sat=1.12, veu=.05),
    final=dict(sol=sol(176, 6.8), nevoa=dict(beta=.0016, altura=60, base=-2, ar=(.34, .30, .36), sol=(1.6, .80, .36), g=.76), exposicao=.35, brilho=.75, veu=.06),
    festival=dict(nevoa=dict(beta=.004, altura=25, base=0, ar=(.020, .016, .050)), exposicao=.6, brilho=.7, corte=1.2, sat=1.1, veu=.04, feixes=.75),
    estudio=dict(exposicao=0, brilho=.6, corte=1.0, vinheta=.25, grao=.02),
    neon=dict(nevoa=dict(beta=.0045, altura=30, base=0, ar=(.035, .022, .060)), exposicao=0, brilho=.9, corte=.8, sat=1.12, veu=.05),
    vale=dict(sol=sol(203, 17), nevoa=dict(beta=.0026, altura=22, base=0, ar=(.36, .42, .48), sol=(1.2, .75, .42), g=.7), exposicao=.55, brilho=.5, veu=.04),
    porto=dict(sol=sol(205, 34), nevoa=dict(beta=.00075, altura=120, base=-2, ar=(.46, .60, .80), sol=(.7, .6, .5), g=.6), exposicao=.35, brilho=.4, sat=1.1),
    vila=dict(sol=sol(188, 11), nevoa=dict(beta=.0017, altura=40, base=0, ar=(.26, .28, .34), sol=(1.1, .60, .28), g=.74), foco=dict(d=3.5, forca=9, max=9), exposicao=.1, brilho=.5, veu=.03, lut='h', sat=1.12),
)
