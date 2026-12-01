# PROGRESSO — Festival dos Mundos

Legenda: ✅ feito e validado · 🔶 feito, validação parcial · ❌ não feito (ver LIMITACOES.md)

## Base e pipeline
- ✅ Godot 4.3, autoloads (Data, Rng, InputRouter, Audio, Save, Game, Transition, TouchControls)
- ✅ Pipeline Blender headless autorado (`tools/blender`), texturas/ícones (`tools/make_2d_assets.py`), áudio (`tools/audio`), manifesto (`tools/make_manifest.py`)

## Conteúdo
- ✅ 8 personagens jogáveis + Madame Confete + Barão Breu — rig articulado, 22 animações cada, retratos
- ✅ 7 tabuleiros autorados com mecânica própria e castelo temático (100 partidas simuladas cada, 0 erros)
- ✅ 28 minigames (14 livres, 7 duplas, 5 de 1×3, 2 duelos) — todos executados com 4 CPUs
- ✅ 9 itens com modelo 3D, ícone e efeito; loja, banco, duelo, sorte/azar, bônus finais, Reta Final
- ✅ Castelo do Festival (fundo dos menus) e abertura cinematográfica (~53 s, pulável)
- ✅ Áudio original: 25 músicas, 67 efeitos, 44 vozes

## Modos
- ✅ Festa Clássica · ✅ Arena de Minigames (com torneio) · ✅ Festa em Duplas · ✅ Caravana do Festival · ✅ Fuja do Barão · 🔶 Campanha (6 regiões × 5 etapas; fluxo testado por partes)

## Sistemas
- ✅ IA em 3 níveis (tabuleiro e minigames) · ✅ salvar/continuar partida · ✅ pausa · ✅ opções (áudio, vídeo, acessibilidade, velocidades, remapeamento)
- ✅ Controles de toque para celular · ✅ qualidade gráfica automática/leve/alta
- 🔶 Desempenho 60 FPS — não medível sem GPU

## Entrega
- ✅ Windows `.exe` · ✅ Android `.apk` (Vulkan, qualidade alta) · ✅ Web (GitHub Pages, branch gh-pages) · 🔶 Linux (preset) · 🔶 iOS (preset, requer Mac)
- ✅ README, RELATORIO_TESTES, LIMITACOES, assets/LICENSES.md, assets/manifest.json
