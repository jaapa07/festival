# PROGRESSO — Festival dos Mundos

Legenda: ✅ feito e validado · 🔶 feito, validação parcial · ⏳ em andamento · ❌ não feito

## Etapa 1 — Base do projeto
- ✅ Projeto Godot 4.3, autoloads (Data, Rng, InputRouter, Audio, Save, Game, Transition)
- ✅ Pipeline Blender headless (`tools/blender/lib.py`, `lib_props.py`, `board_common.py`)
- ✅ Ferramentas de teste: `tools/check.sh`, `tests/sim/sim_board.tscn`, `tests/sim/run_minigame.tscn`, `tools/godot/shot.gd`

## Etapa 2 — Personagens
- ✅ 8 jogáveis + Madame Confete + Barão Breu, rig e 13 animações cada (`tools/blender/characters.py`)

## Etapa 3 — Fatia vertical
- ✅ Porto das Nuvens (grafo 65 nós / 56 casas, pontes levadiças, dirigível) — 100 partidas simuladas sem erro
- ✅ m01 Corrida das Lanternas — executado com 4 CPUs
