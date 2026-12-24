"""Baixa da Poly Haven (CC0) o que só o trailer usa: céus, árvores, plantas e pedras em alta definição.

Uso: python arte/trailer/baixa.py PASTA [hdri:nome:8k | modelo:nome:2k | foto:nome:4k ...]
"""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor


def pega(u, p):
    if os.path.exists(p):
        return p
    os.makedirs(os.path.dirname(p), exist_ok=True)
    for i in range(4):
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "asset-fetch/1.0"}), timeout=180).read()
            open(p + ".parte", "wb").write(b)
            os.replace(p + ".parte", p)
            return p
        except Exception as e:
            erro = e
    raise erro


def lista(base, nome):
    return json.load(open(pega(f"https://api.polyhaven.com/files/{nome}", f"{base}/info/{nome}.json")))


def tarefa(base, q):
    tipo, nome, res = q.split(":")
    d = lista(base, nome)
    if tipo == "hdri":
        f = d["hdri"][res]
        k = "exr" if "exr" in f else "hdr"
        return [(f[k]["url"], f"{base}/hdri/{nome}_{res}.{k}")]
    if tipo == "modelo":
        r = res if res in d["blend"] else sorted(d["blend"])[0]
        f = d["blend"][r]["blend"]
        return [(f["url"], f"{base}/modelo/{nome}/{nome}.blend")] + [(v["url"], f"{base}/modelo/{nome}/{k}") for k, v in f.get("include", {}).items()]
    sai = []
    ch = {c.lower(): c for c in d}
    for m in ("diffuse", "nor_gl", "arm", "displacement"):
        if m in ch and res in d[ch[m]]:
            f = d[ch[m]][res]
            sai.append((f["jpg"]["url"], f"{base}/foto/{nome}/{m}.jpg"))
    return sai


if __name__ == "__main__":
    base = sys.argv[1]
    l = [x for q in sys.argv[2:] for x in tarefa(base, q)]
    with ThreadPoolExecutor(8) as ex:
        t = sum(os.path.getsize(p) for p in ex.map(lambda x: pega(*x), l))
    print(f"{len(l)} arquivos, {t / 1e6:.0f} MB")
