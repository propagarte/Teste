"""Revelação de cada tomada: névoa, foco e cor."""
import math


def sol(az, el):
    a, e = math.radians(az), math.radians(el)
    return (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))


POS = dict(
    vila=dict(sol=sol(188, 11), nevoa=dict(beta=.0024, altura=45, base=0, ar=(.30, .30, .34), sol=(1.5, .82, .40), g=.72), foco=dict(d=3.5, forca=9, max=9), exposicao=.15, brilho=.55, veu=.05, branco=(1.03, 1.0, .96)),
)
