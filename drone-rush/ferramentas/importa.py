"""Cria os .import que faltam (compressão ASTC de alta qualidade, normais marcadas) e manda o Godot importar tudo."""
import glob, os, subprocess, sys

jogo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "jogo")
novos = 0
FORMA = {"lista_anuncios.webp": 2, "lista_reflexos.webp": 4}  # largura / altura de cada imagem da pilha
for f in glob.glob(f"{jogo}/texturas/*.webp") + glob.glob(f"{jogo}/modelos/*.webp"):
    if os.path.exists(f + ".import"):
        if "valid=false" not in open(f + ".import").read():
            continue
        os.remove(f + ".import")  # falhou da outra vez (arquivo ainda sendo gravado): tenta de novo
        for v in glob.glob(f"{jogo}/.godot/imported/{os.path.basename(f)}-*"):
            os.remove(v)
    n = os.path.basename(f)
    ary = n.startswith("chao_") and n.split("_")[1].split(".")[0] in ("cor", "normal", "orm") or n.startswith("lista_")
    imp = "2d_array_texture" if ary else "texture"
    linhas = ["[remap]", "", f'importer="{imp}"', f'type="{"CompressedTexture2DArray" if ary else "CompressedTexture2D"}"', "", "[deps]", "",
              f'source_file="res://{os.path.relpath(f, jogo)}"', "", "[params]", "", "compress/mode=2", "compress/high_quality=true", "mipmaps/generate=true"]
    if ary:
        from PIL import Image
        w, h = Image.open(f).size
        linhas += ["slices/horizontal=1", f"slices/vertical={h * FORMA.get(n, 1) // w}"]
    else:
        linhas += [f"compress/normal_map={1 if '_normal' in n else 0}", "detect_3d/compress_to=0"]
        if n.startswith("pessoa_") or n.endswith("chao_mapa.webp") or n in ("vale_mapa.webp", "porto_mapa.webp", "neon_chao_luz.webp") or n.startswith("neon_") and n.endswith("_luz.webp"):  # o alfa guarda a máscara da roupa: o motor não pode mexer nas cores por causa dele
            linhas.append("process/fix_alpha_border=false")
    open(f + ".import", "w").write("\n".join(linhas) + "\n")
    novos += 1
print("novos:", novos)
r = subprocess.run([os.environ.get("GODOT", "godot"), "--headless", "--path", jogo, "--import"], capture_output=True, text=True)
erros = [l for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l]
print("\n".join(erros[:12]) or "importado sem erros")
