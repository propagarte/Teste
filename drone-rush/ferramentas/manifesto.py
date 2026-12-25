#!/usr/bin/env python3
"""Ajusta as permissões do APK exportado, que o Godot só sabe listar pelo nome, e comprime as texturas dentro dele.

Aparelhos por perto (Android 13 ou mais novo): declara que não serve para descobrir onde a pessoa está ("neverForLocation");
sem isso o Android exigiria também a localização para o Wi-Fi Direct.
Localização: só existe para o Android 12 ou mais antigo, onde o Wi-Fi Direct ainda depende dela.

Texturas: o Godot guarda as .ctex sem compressão, para abrir mais rápido. Comprimidas, o APK cai cerca de um terço, e o motor as lê do mesmo jeito
que já lê os outros arquivos comprimidos do pacote.

Uso: manifesto.py entrada.apk saida.apk   (a saída precisa ser alinhada e assinada de novo)
"""
import struct
import sys
import zipfile
import zlib

MAX_SDK, FLAGS = 0x01010271, 0x01010644
NOVOS = {
    "android.permission.NEARBY_WIFI_DEVICES": (FLAGS, 0x11, 0x00010000),
    "android.permission.ACCESS_FINE_LOCATION": (MAX_SDK, 0x10, 32),
    "android.permission.ACCESS_COARSE_LOCATION": (MAX_SDK, 0x10, 32),
}
NOMES = {MAX_SDK: "maxSdkVersion", FLAGS: "usesPermissionFlags"}
NADA = 0xFFFFFFFF


def le_textos(b):
    n, estilos, tipo, ini, _ = struct.unpack_from("<5I", b, 8)
    assert estilos == 0, "manifesto com estilos: formato inesperado"
    utf8 = bool(tipo & 0x100)
    r = []
    for o in struct.unpack_from("<%dI" % n, b, 28):
        p = ini + o
        if utf8:
            for _ in range(2):  # primeiro o tamanho em letras, depois em bytes
                t = b[p]
                p += 1
                if t & 0x80:
                    t = (t & 0x7F) << 8 | b[p]
                    p += 1
            r.append(b[p:p + t].decode("utf-8"))
        else:
            t = struct.unpack_from("<H", b, p)[0]
            p += 2
            if t & 0x8000:
                t = (t & 0x7FFF) << 16 | struct.unpack_from("<H", b, p)[0]
                p += 2
            r.append(b[p:p + t * 2].decode("utf-16-le"))
    return r


def faz_textos(l):
    onde, corpo = [], b""
    for t in l:
        onde.append(len(corpo))
        d = t.encode("utf-16-le")
        n = len(d) // 2
        corpo += (struct.pack("<H", n) if n < 0x8000 else struct.pack("<HH", n >> 16 | 0x8000, n & 0xFFFF)) + d + b"\0\0"
    corpo += b"\0" * (-len(corpo) % 4)
    ini = 28 + 4 * len(l)
    return struct.pack("<HHI5I", 1, 28, ini + len(corpo), len(l), 0, 0, ini, 0) + struct.pack("<%dI" % len(l), *onde) + corpo


def ajusta(x):
    assert struct.unpack_from("<HH", x) == (3, 8), "isto não é um manifesto binário"
    p, blocos = 8, []
    while p < len(x):
        tipo, _, tam = struct.unpack_from("<HHI", x, p)
        blocos.append((tipo, bytearray(x[p:p + tam])))
        p += tam
    textos = le_textos(blocos[0][1])
    assert blocos[1][0] == 0x0180
    ids = list(struct.unpack_from("<%dI" % ((len(blocos[1][1]) - 8) // 4), blocos[1][1], 8))
    corte = len(ids)
    faltam = [i for i in NOMES if i not in ids]  # nomes de atributo ficam no começo da lista, um para cada número
    textos[corte:corte] = [NOMES[i] for i in faltam]
    ids += faltam
    anda = lambda i: i if i == NADA or i < corte else i + len(faltam)

    def ref(b, o):
        struct.pack_into("<I", b, o, anda(struct.unpack_from("<I", b, o)[0]))

    feitos = []
    for k in range(2, len(blocos)):
        tipo, b = blocos[k]
        ref(b, 12)
        if tipo in (0x0100, 0x0101, 0x0103):
            ref(b, 16)
            ref(b, 20)
        elif tipo == 0x0102:
            ref(b, 16)
            ref(b, 20)
            ini, tam, n = struct.unpack_from("<HHH", b, 24)
            assert tam == 20
            dono, espaco = "", NADA
            for i in range(n):
                o = 16 + ini + 20 * i
                for q in (0, 4, 8):
                    ref(b, o + q)
                if b[o + 15] == 3:
                    ref(b, o + 16)
                    if ids[struct.unpack_from("<I", b, o + 4)[0]:][:1] == [0x01010003]:  # android:name
                        dono = textos[struct.unpack_from("<I", b, o + 16)[0]]
                        espaco = struct.unpack_from("<I", b, o)[0]
            if textos[struct.unpack_from("<I", b, 20)[0]] == "uses-permission" and dono in NOVOS:
                nome, classe, valor = NOVOS[dono]
                feitos.append(dono)
                if n > 1:
                    assert ids.index(nome) == struct.unpack_from("<I", b, 16 + ini + 24)[0], "permissão com atributo inesperado"
                    continue  # já ajustada
                b += struct.pack("<IIIHBBI", espaco, ids.index(nome), NADA, 8, 0, classe, valor)  # depois do nome: a ordem é pelo número
                struct.pack_into("<H", b, 28, n + 1)
                struct.pack_into("<I", b, 4, len(b))
        elif tipo == 0x0104:
            ref(b, 16)
            if b[23] == 3:
                ref(b, 24)
    fora = set(NOVOS) - set(feitos)
    assert not fora, "faltou no manifesto: %s" % ", ".join(fora)
    corpo = faz_textos(textos) + struct.pack("<HHI", 0x0180, 8, 8 + 4 * len(ids)) + struct.pack("<%dI" % len(ids), *ids) + b"".join(bytes(b) for _, b in blocos[2:])
    return struct.pack("<HHI", 3, 8, 8 + len(corpo)) + corpo


if __name__ == "__main__":
    with zipfile.ZipFile(sys.argv[1]) as a, zipfile.ZipFile(sys.argv[2], "w") as z:
        for i in a.infolist():
            if i.filename.startswith("META-INF/") and i.filename.rsplit(".", 1)[-1] in ("SF", "RSA", "DSA", "EC", "MF"):
                continue  # assinatura antiga
            d = a.read(i)
            if i.filename == "AndroidManifest.xml":
                d = ajusta(d)
            n = zipfile.ZipInfo(i.filename, i.date_time)
            n.compress_type = i.compress_type
            if i.filename.endswith(".ctex") and len(zlib.compress(d, 6)) < 0.9 * len(d):
                n.compress_type = zipfile.ZIP_DEFLATED
            n.external_attr = i.external_attr
            z.writestr(n, d)
    print("permissões ajustadas: %s" % ", ".join(k.rsplit(".", 1)[-1] for k in NOVOS))
