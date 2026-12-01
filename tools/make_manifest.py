"""Gera assets/manifest.json e assets/LICENSES.md a partir dos arquivos existentes.
Uso: python3 tools/make_manifest.py
"""
import os, json, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
A = os.path.join(ROOT, "assets")

RULES = [
    (r"^characters/[^/]+/[^/]+\.glb$", "authored-script", "tools/blender/characters.py", "Original do projeto"),
    (r"^characters/[^/]+/portrait\.png$", "generated", "tools/godot/portraits.gd", "Original do projeto (render do modelo)"),
    (r"^props/", "authored-script", "tools/blender/props.py", "Original do projeto"),
    (r"^boards/([^/]+)/", "authored-script", "tools/blender/board_{0}.py", "Original do projeto"),
    (r"^minigames/(m\d\d)/", "authored-script", "tools/blender/minigames/{0}.py", "Original do projeto"),
    (r"^vfx/textures/", "generated", "tools/make_2d_assets.py", "Original do projeto"),
    (r"^ui/icons/|^ui/icon\.svg", "authored-script", "tools/make_2d_assets.py", "Original do projeto (SVG escrito à mão)"),
    (r"^thirdparty/polygonal_mind_cc0/", "third-party", "github.com/ToxSam/cc0-models-Polygonal-Mind (projects/christmas)", "CC0 1.0 (Polygonal Mind Open Source Initiative)"),
    (r"^boards/castelo_festival/", "authored-script", "tools/blender/hub_castelo_festival.py", "Original do projeto"),
    (r"^ui/fonts/baloo", "third-party", "npm @fontsource/baloo-2 5.3.0", "SIL Open Font License 1.1 (LICENSE-Baloo2-OFL.txt)"),
    (r"^ui/fonts/nunito", "third-party", "npm @fontsource/nunito 5.3.0", "SIL Open Font License 1.1 (LICENSE-Nunito-OFL.txt)"),
    (r"^audio/music/", "generated", "tools/audio/compose.py (FluidSynth + FluidR3 GM)", "Composição original; soundfont FluidR3 GM (MIT)"),
    (r"^audio/sfx/", "generated", "tools/audio/sfx.py", "Original do projeto (síntese)"),
    (r"^audio/voice/", "generated", "tools/audio/sfx.py / tools/audio", "Original do projeto (síntese)"),
]


def classify(rel):
    for pat, origin, gen, lic in RULES:
        m = re.match(pat, rel)
        if m:
            return origin, gen.format(*m.groups()) if m.groups() else gen, lic
    return "unknown", "", "VERIFICAR"


def main():
    items = []
    for dp, _, fs in os.walk(A):
        for f in sorted(fs):
            if f.endswith((".import", ".md", ".txt", ".json")):
                continue
            rel = os.path.relpath(os.path.join(dp, f), A).replace("\\", "/")
            origin, gen, lic = classify(rel)
            items.append({"path": "assets/" + rel, "origin": origin, "generator": gen, "license": lic,
                          "bytes": os.path.getsize(os.path.join(dp, f))})
    items.sort(key=lambda x: x["path"])
    with open(os.path.join(A, "manifest.json"), "w") as fh:
        json.dump({"count": len(items), "assets": items}, fh, ensure_ascii=False, indent=1)
    by = {}
    for it in items:
        by.setdefault(it["origin"], 0)
        by[it["origin"]] += 1
    unknown = [i["path"] for i in items if i["origin"] == "unknown"]
    with open(os.path.join(A, "LICENSES.md"), "w") as fh:
        fh.write("# Licenças e origem dos assets — Festival dos Mundos\n\n")
        fh.write("Todos os modelos 3D, texturas, ícones, músicas, efeitos sonoros e vozes foram criados para este projeto por scripts autorais (ver coluna *gerador*). ")
        fh.write("Nenhum asset de Nintendo ou de outros jogos foi usado.\n\n")
        fh.write("## Terceiros\n\n| Asset | Origem | Licença |\n|---|---|---|\n")
        fh.write("| Fonte Baloo 2 (`assets/ui/fonts/baloo-2-*.woff2`) | The Baloo 2 Project Authors, via pacote npm @fontsource/baloo-2 | SIL OFL 1.1 |\n")
        fh.write("| Fonte Nunito (`assets/ui/fonts/nunito-*.woff2`) | The Nunito Project Authors, via @fontsource/nunito | SIL OFL 1.1 |\n")
        fh.write("| 14 modelos de Natal (`assets/thirdparty/polygonal_mind_cc0/christmas/`) | Polygonal Mind, conversão GLB por ToxSam/cc0-models-Polygonal-Mind | CC0 1.0 |\n")
        fh.write("| Soundfont FluidR3 GM (usado só para renderizar as músicas; não é distribuído) | Frank Wen / pacote fluid-soundfont-gm | MIT |\n\n")
        fh.write("## Resumo por origem\n\n")
        for k, v in sorted(by.items()):
            fh.write("- %s: %d arquivos\n" % (k, v))
        if unknown:
            fh.write("\n## Arquivos sem origem classificada (verificar)\n\n")
            for u in unknown:
                fh.write("- %s\n" % u)
        fh.write("\nLista completa (arquivo a arquivo, com o script gerador): `assets/manifest.json`.\n")
    print("manifest:", len(items), "arquivos", by, "desconhecidos:", len(unknown))


if __name__ == "__main__":
    main()
