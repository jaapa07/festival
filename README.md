# Festival dos Mundos

Party game de tabuleiro **3D original** para 1–4 jogadores (locais e/ou CPU), feito em **Godot 4.3**.
Quatro exploradores viajam por mundos-tabuleiro disputando **Cristais de Festival**, com minigames entre as rodadas.

- 8 personagens jogáveis + Madame Confete (anfitriã) + Barão Breu (antagonista), modelados, rigados e animados (13 animações cada)
- 7 tabuleiros autorados com mecânicas próprias (Porto das Nuvens, Floresta dos Relógios, Mercado Flutuante, Vulcão de Vidro, Estação Aurora, Arquipélago de Coral, Cidadela do Barão)
- 28 minigames (14 livres, 7 em duplas, 5 de 1 contra 3, 2 duelos), cada um com cenário 3D próprio
- Modos: Festa Clássica, Arena de Minigames (com torneio), Festa em Duplas, Caravana do Festival, Fuja do Barão e Campanha
- IA em 3 níveis, itens, loja, banco, duelos, bônus finais, Reta Final, salvamento e retomada de partida, opções de acessibilidade e remapeamento de teclas
- Dois idiomas: **Português (Brasil)** (padrão) e **English**, escolhidos na primeira execução e trocáveis em Opções

Documento de requisitos: [`PROMPT_MESTRE.md`](PROMPT_MESTRE.md). Andamento: [`PROGRESSO.md`](PROGRESSO.md). Testes: [`RELATORIO_TESTES.md`](RELATORIO_TESTES.md). Limitações conhecidas: [`LIMITACOES.md`](LIMITACOES.md).

## Jogar

### No navegador (PC e celular)
**https://jaapa07.github.io/festival/** — sem instalar nada. No celular, aparecem controles de toque (analógico + botões A/B/X/Pausa). Recomenda-se Chrome, Edge ou Firefox atualizados; o primeiro carregamento baixa ~120 MB.

Publicação: a versão Web fica na branch `gh-pages` (gerada por `godot --headless --path . --export-release "Web" build/web/index.html`). Para ativar, em *Settings → Pages* do repositório escolha *Deploy from a branch* → `gh-pages` / `(root)`.

### Executável
- Windows: `build/windows/FestivalDosMundos.exe`
- Linux: `build/linux/FestivalDosMundos.x86_64`

(Os executáveis não ficam no Git por tamanho; gere-os com o comando de exportação abaixo ou baixe-os dos *Releases*, se publicados.)

### Pelo editor
1. Instale o [Godot 4.3](https://godotengine.org/download) (versão padrão, não a .NET).
2. Abra o Godot, clique em **Importar** e escolha `project.godot`.
3. Aperte **F5**.

### Controles
| | Jogador 1 | Jogador 2 | Jogador 3 | Jogador 4 |
|---|---|---|---|---|
| Mover | WASD | Setas | IJKL | Numpad 8/4/5/6 |
| A (confirmar/bater dado/pular) | Espaço | Enter | U | Numpad 0 |
| B (voltar) | Shift | Ctrl | O | Numpad . |
| X (treinar) | E | Backspace | Y | Numpad + |
| Start (pausa) | Esc | P | [ | Numpad Enter |

Controles de videogame: o controle N é o jogador N (direcional/analógico, A, B, X, Start). As teclas podem ser remapeadas em **Opções → Remapear teclado**.

## Idiomas / Languages

O jogo está completo em **Português (Brasil)** — idioma padrão — e em **inglês**.
Na primeira execução aparece a tela *"Escolha o idioma / Choose your language"* (teclado, controle ou toque);
depois é possível trocar a qualquer momento em **Opções → Idioma / Language** (a tela recarrega na hora).
A escolha fica salva em `Game.settings["language"]` (`"pt_BR"` ou `"en"`).

Como funciona (para quem for mexer no texto):
- O **texto em português é a própria chave** de tradução (msgid). As traduções ficam em
  [`locale/translations.csv`](locale/translations.csv) (colunas `keys,en`), importado pelo Godot como
  `Translation` e registrado em `project.godot` (`internationalization/locale/translations`; o *fallback* é `pt_BR`).
- `Label`, `Button`, `RichTextLabel` e `Label3D` traduzem sozinhos quando o texto é idêntico a uma chave.
  Texto montado com `%` ou `+` passa por **`Loc.t()`** antes de formatar: `Loc.t("Vez de %s!") % nome`
  (`scripts/core/loc.gd`; funciona também em funções estáticas). Mantenha os `%d/%s` na mesma ordem e as tags `[b]` na tradução.
- Os textos dos JSON (`data/*.json`: nomes, conceitos, descrições, controles) são localizados em `Data.reload()`
  e nos acessores (`Data.char_name`, `Data.item_name`, `Data.board_name`, `Data.minigame_info`...).
- Ao adicionar ou mudar um texto visível:
  ```bash
  python3 tools/i18n_extract.py                                   # lista chaves sem tradução (deve dar 0)
  python3 tools/i18n_extract.py --keys tests/unit/i18n_keys.json  # atualiza a lista usada pelo teste
  ```
  Strings que parecem texto mas não são exibidas vão em `locale/i18n_ignore.txt` ou recebem o comentário `# i18n: ignore`.
- Para testar/capturar num idioma sem mexer no salvamento: `FESTIVAL_LANG=en godot ...`.

## Desenvolvimento

Requisitos: Godot 4.3 no PATH como `godot`, Blender 4.x (`blender`), Python 3 com `numpy` e `Pillow`, `fluidsynth` + soundfont FluidR3 GM, `ffmpeg`.

### Regenerar assets
```bash
bash tools/build_characters.sh pipa brasa lume nina tubo quartzo bento salvia confete barao   # personagens
blender -b -P tools/blender/props.py                       # casas, dado, cristal, itens, prédios
for f in tools/blender/board_*.py; do blender -b -P "$f"; done        # tabuleiros (+ data/boards/*.json)
for f in tools/blender/minigames/m*.py; do blender -b -P "$f"; done   # cenários dos minigames
python3 tools/make_2d_assets.py                            # texturas de efeitos e ícones SVG
xvfb-run -a godot --path . -s tools/godot/portraits.gd     # retratos dos personagens
python3 tools/audio/compose.py && python3 tools/audio/sfx.py   # músicas, efeitos e vozes
python3 tools/make_manifest.py                             # assets/manifest.json + assets/LICENSES.md
```

### Testes
```bash
bash tools/check.sh                                                   # erros de script em todo o projeto
godot --headless --path . res://tests/unit/test_runner.tscn           # testes unitários (inclui test_i18n)
python3 tools/i18n_extract.py                                         # cobertura da tradução EN
godot --headless --path . res://tests/sim/sim_board.tscn -- porto_nuvens 100 10 classic   # 100 partidas só com CPU
godot --headless --path . res://tests/sim/run_minigame.tscn -- all 3  # todos os minigames com 4 CPUs
```
Modos aceitos pela simulação: `classic`, `teams`, `caravan`, `baron`.

### Exportar
```bash
godot --headless --path . --export-release "Windows Desktop" build/windows/FestivalDosMundos.exe
godot --headless --path . --export-release "Linux" build/linux/FestivalDosMundos.x86_64
godot --headless --path . --export-release "Web" build/web/index.html
```
Os modelos de exportação do Godot 4.3 precisam estar instalados.

## Estrutura
```
assets/      modelos .glb, retratos, texturas, ícones SVG, fontes, áudio (+ LICENSES.md, manifest.json)
locale/      traduções (translations.csv: chave em português -> inglês)
data/        personagens, itens, minigames, tabuleiros (grafo autorado de cada mapa)
scenes/      cenas Godot (boot, menus, tabuleiro, minigames, ambientes)
scripts/     core (Game, Economy, BoardGraph, Rng, Save, InputRouter, Audio...), board, boards, minigames, ai, ui
tools/       scripts Blender/Python/Godot que geram todos os assets
tests/       testes unitários e simulações
```

## Licença dos assets
Todos os assets são originais deste projeto, exceto as fontes (SIL OFL 1.1). Detalhes em `assets/LICENSES.md`.
