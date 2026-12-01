# Brief comum da equipe — Festival dos Mundos

Projeto Godot 4.3 em `/home/user/festival` (GDScript tipado). Requisitos oficiais: `PROMPT_MESTRE.md` (leia §0, §5–§9).
Ferramentas: `godot` (4.3, em /usr/local/bin), `blender` 4.0 (headless, `blender -b -P script.py`), `fluidsynth` + `/usr/share/sounds/sf2/FluidR3_GM.sf2`, `ffmpeg`, Python 3 com numpy/Pillow.

## Regras absolutas
- 100% original. Nada de Nintendo/Mario (nem cogumelos vermelhos com pintas, canos verdes, blocos "?" amarelos, estrelas com olhos, tartarugas de casco).
- 3D real. Nada de Canvas 2D como mundo. Cenários **autorados** em scripts Blender com formas explícitas (posições escritas à mão). Procedural só para posições aleatórias de coletáveis/obstáculos em jogo e partículas.
- Nada de placeholder (cubo cinza, cápsula, "TODO"). Cores da paleta do PROMPT_MESTRE §7. Estilo diorama de brinquedo, cantos arredondados (`box(..., bevel)`), contorno toon (já aplicado por `Toon.apply`/`load_prop`).
- **Não edite arquivos compartilhados** (scripts/core/*, scripts/board/*, scripts/minigames/minigame_base.gd|minigame_hud.gd|minigame_avatar.gd, tools/blender/lib.py|lib_props.py|board_common.py, project.godot, data/*.json de outros). Se precisar de helper novo, crie no SEU arquivo. Se achar um bug num arquivo compartilhado, descreva-o no seu relatório final (arquivo, linha, correção sugerida) em vez de editar.
- **Não faça git commit/push.** O coordenador commita.
- Não invente resultados. Relate exatamente o que rodou e o que falhou.

## Como testar sem atrapalhar os outros (OBRIGATÓRIO)
Vários agentes trabalham ao mesmo tempo. Nunca rode o Godot direto em `/home/user/festival` (o cache `.godot` é compartilhado). Use uma cópia privada:
```bash
PRIV=/tmp/claude-0/-home-user-Claude/934c1803-ab6c-572e-a2f0-c896ad02ccbe/scratchpad/<seu_nome>/proj
mkdir -p $PRIV && (cd /home/user/festival && tar cf - --exclude=./.godot --exclude=./.git .) | (cd $PRIV && tar xf -)
cd $PRIV && timeout 600 godot --headless --path . --import >/dev/null 2>&1
bash tools/check.sh            # erros de parse em todos os scripts ("CHECK DONE bad=0")
```
Blender pode rodar direto no repositório principal (cada um escreve só nos seus próprios arquivos de saída); depois re-sincronize a cópia com rsync e reimporte.
- Logs do Godot ficam em buffer: redirecione para arquivo (`> log.txt 2>&1`) e depois use grep.
- Captura de tela (renderização por software, ~1-2 fps, o tempo de jogo corre em tempo real):
  `timeout 400 xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --resolution 960x540 -s tools/godot/shot.gd -- <res://cena.tscn> <saida_sem_ext> 8,25 <board_id> 0`
  Depois veja o PNG com a ferramenta Read. Faça isso para conferir o visual (pelo menos uma captura por cena entregue).
- Pré-visualizar um .glb: `xvfb-run -a godot --path . -s tools/godot/preview.gd -- res://caminho.glb saida.png "" 1.2`

## IDs de som disponíveis (use só estes em Audio.sfx)
ui_move ui_confirm ui_cancel whoosh tick ding coin_gain coin_lose step jump dice_hit turn_start shield crystal_appear fanfare_short fanfare_crystal shop_bell purchase space_blue space_red space_event space_lucky thunder chest_open item_get portal magnet bell item_use duel drumroll countdown countdown_go whistle results bonk bridge splash pop swoosh boing crash cheer buzzer correct wrong engine boost gear cook paint row rope snow_hit laser explosion collect stomp robot chest_close flip slide train lava wind magic bubble
Efeitos visuais: `Fx.spawn(parent, kind, pos)` com kind em scripts/core/fx.gd (DEFS) e `Fx.ambient(parent, kind)`.
