"""Itens das partidas: moeda de ouro com o emblema do drone e carga verde de energia. Uso: python partidas.py"""
from comum import *


def moeda():
    """Moeda de 1,1 m em pé, eixo ao longo de Y; as duas faces têm o emblema em relevo."""
    m = Malha("moeda")
    for s in (-1, 1):
        with m.em(0, 0, 0, rx=90 * -s):
            m.torno([(.55, 0), (.55, .050), (.535, .065), (.475, .065), (.46, .045), (0, .045)], "moeda_ouro", 40)
            for a in (45, 135, 225, 315):  # emblema: quatro rotores e o corpo
                c, e = math.cos(math.radians(a)), math.sin(math.radians(a))
                m.tubo((c * .05, e * .05, .050), (c * .24, e * .24, .050), .026, .022, "moeda_ouro", 6)
                m.torno([(.115, .045), (.115, .066), (.085, .066), (.085, .045)], "moeda_ouro", 20, (c * .27, e * .27, 0))
            m.torno([(.085, .045), (.075, .078), (0, .082)], "moeda_ouro", 16)
    return m


def carga():
    """Carga de energia: cápsula de vidro verde entre dois anéis de metal."""
    m = Malha("carga")
    m.torno([(0, -.40), (.16, -.38), (.20, -.33), (.20, -.25), (.17, -.22)], "carga_metal", 20)
    m.torno([(.17, .22), (.20, .25), (.20, .33), (.16, .38), (0, .40)], "carga_metal", 20)
    m.torno([(.150, -.23), (.165, -.12), (.165, .12), (.150, .23)], "carga_verde", 20)
    for i in range(4):
        a = math.pi / 2 * i + math.pi / 4
        m.tubo((.185 * math.cos(a), .185 * math.sin(a), -.26), (.185 * math.cos(a), .185 * math.sin(a), .26), .018, .018, "carga_metal", 6)
    m.torno([(.34, -.02), (.37, 0), (.34, .02), (.33, 0), (.34, -.02)], "carga_verde", 32)
    return m


if __name__ == "__main__":
    for f in (moeda, carga):
        limpa()
        m = f()
        exporta(m, [m.objeto(0)], dados=False)
