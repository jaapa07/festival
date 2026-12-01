"""Desliga LODs e malhas de sombra geradas na importacao dos .glb (os modelos ja sao low-poly).
Reduz o pacote em ~60% (necessario para a versao Web caber no GitHub Pages).
Uso: python3 tools/web_optimize.py && godot --headless --path . --import
"""
import glob, re, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
n = 0
for f in glob.glob(os.path.join(ROOT, "assets", "**", "*.glb.import"), recursive=True):
    s = open(f).read()
    s2 = re.sub(r"meshes/generate_lods=\w+", "meshes/generate_lods=false", s)
    s2 = re.sub(r"meshes/create_shadow_meshes=\w+", "meshes/create_shadow_meshes=false", s2)
    if s2 != s:
        open(f, "w").write(s2)
        n += 1
print("arquivos de importacao ajustados:", n)
