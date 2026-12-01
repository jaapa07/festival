# Festival dos Mundos — Prompt Mestre de Implementação

> Documento único para uma IA de código criar, do zero e em uma única execução longa, um **party game de tabuleiro 3D completo**, no gênero dos party games de tabuleiro com minigames (referências de estudo: a série Mario Party 1998–2025 e o trailer de Super Mario Party Jamboree).
>
> **Leia este arquivo inteiro antes de escrever qualquer linha de código.** Siga as seções na ordem. Tudo marcado como **OBRIGATÓRIO** é critério de aceite.

---

## 0. Regras absolutas (leia primeiro)

1. **Jogo 100% original.** Não use nenhum nome, personagem, inimigo, logotipo, música, efeito sonoro, interface, tabuleiro ou arte de Nintendo/Mario. Nada de chapéus vermelhos com "M", cogumelos vermelhos com pintas brancas, tartarugas com casco, dinossauros verdes com sela, blocos "?" amarelos, canos verdes ou estrelas amarelas com olhos. As referências servem **só** para estudar ritmo, sistemas e sensação de jogo.
2. **Não é um jogo em canvas 2D.** Nada de `<canvas>` desenhado à mão, HTML5 Canvas 2D, nem pygame. O jogo é **3D real**, feito em **Godot 4.3+ (GDScript)**, com cenas `.tscn`, modelos `.glb`, materiais, luzes, sombras, animações esqueléticas e partículas GPU.
3. **Pouquíssimo procedural.** Tabuleiros, personagens, props e minigames são **autorados**: cada tabuleiro é uma cena montada com modelos, cada casa é posicionada à mão (via dados de nó com coordenadas fixas), cada minigame tem cenário próprio. Procedural só é permitido para: posição aleatória de moedas dentro de um minigame, variação de partículas, ordem de sorteio de minigames e RNG de dado (com semente).
4. **Proibido placeholder na entrega.** Nada de cubos cinzas, cápsulas, texto "TODO", telas "em breve", botões que não fazem nada. Se algo não puder ser feito, **remova da UI** e documente em `LIMITACOES.md`.
5. **Não invente resultados.** Não declare nada pronto sem ter rodado. Se um teste falhar, registre e corrija. Se não conseguir gerar um asset, diga exatamente qual.
6. **Tudo com licença rastreável.** Todo asset de terceiros vai para `assets/LICENSES.md` com nome, autor, URL de origem e licença (somente CC0, CC-BY ou criado no projeto).

---

## 1. Visão do produto

**Festival dos Mundos** é um party game 3D, colorido e estilizado (visual "brinquedo de plástico/vinil premium", cel-shading leve com contorno), para **1 a 4 jogadores locais** e/ou **IA**. Quatro exploradores viajam por mundos-tabuleiro disputando **Cristais de Festival**. Quem tiver mais cristais no fim vence.

Sensação alvo (extraída das referências):
- **Tabuleiro como diorama**: cada mapa parece uma maquete viva, com animações de ambiente (água, moinhos, balões, NPCs andando), câmera panorâmica que mostra o mapa inteiro no início.
- **Ritmo dado → caminho → evento → minigame** curto e explosivo, sem esperas longas.
- **Reviravoltas** anunciadas com antecedência: eventos de chefe, roubo de cristais, bônus finais.
- **Feedback exagerado**: cada moeda faz "plim" e salta, cada cristal tem cutscene curta, cada vitória tem animação, confete e fanfarra.
- **Leitura instantânea**: HUD sempre mostra os 4 jogadores, moedas, cristais, posição e itens.

Público: família, 8+ anos. Duração: partidas de 10, 15 ou 20 rodadas (≈ 30/45/60 min).

---

## 2. Stack técnica (OBRIGATÓRIO)

| Item | Escolha |
|---|---|
| Motor | Godot **4.3+**, renderer **Forward+** (fallback Mobile) |
| Linguagem | GDScript tipado (`var x: int`), sem C# |
| Modelos | `.glb` (glTF 2.0) com rig e animações embutidas |
| Criação de modelos | **Blender 4.x em modo headless via script Python** (`blender -b -P tools/blender/*.py`) para gerar/exportar modelos autorados, **e/ou** packs CC0 (ver §8) |
| Texturas | PNG 512–2048 px, paletas definidas em §7 |
| Áudio | `.ogg` para música, `.wav` para SFX |
| Fontes | Google Fonts OFL (ex.: *Baloo 2* para títulos, *Nunito* para texto) |
| Testes | GUT (Godot Unit Test) em `addons/gut` |
| Export | Windows `.exe` + Linux + Web (HTML5 export do Godot, opcional) |

Estrutura de pastas:

```
festival-dos-mundos/
├── project.godot
├── addons/gut/
├── assets/
│   ├── characters/<nome>/<nome>.glb, textures/
│   ├── boards/<mapa>/props/*.glb, terrain.glb, textures/
│   ├── minigames/<id>/*.glb
│   ├── ui/icons/*.svg, frames/*.png, fonts/
│   ├── vfx/textures/*.png, shaders/*.gdshader
│   ├── audio/music/*.ogg, audio/sfx/*.wav, audio/voice/*.wav
│   └── LICENSES.md
├── data/
│   ├── boards/<mapa>.json        # grafo autorado: nós, arestas, tipos, posições
│   ├── items.json
│   ├── minigames.json
│   └── characters.json
├── scenes/
│   ├── boot/, menus/, board/, minigames/<id>/, ui/, vfx/, cutscenes/
├── scripts/
│   ├── core/  (GameSession, BoardGraph, Economy, RNGService, SaveService, InputRouter, AudioBus)
│   ├── ai/    (AIController, BoardAI, MinigameAI)
│   ├── board/ (BoardPawn, Space, BoardEvent, Shop, CameraRig)
│   └── minigames/ (MinigameBase + um script por minigame)
├── tests/
├── tools/blender/   # scripts Python que geram os .glb autorados
├── LIMITACOES.md
├── RELATORIO_TESTES.md
└── README.md
```

---

## 3. Personagens (8 originais, OBRIGATÓRIO)

Cada personagem é um **modelo 3D rigado** (esqueleto humanoide simples, ~1500–4000 tris, proporção chibi 2,5 cabeças), com **animações**: `idle`, `idle_bored`, `walk`, `run`, `jump`, `land`, `roll_dice`, `celebrate`, `sad`, `hit`, `victory_pose`, `defeat`, `wave` (seleção). Cada um tem **cor-assinatura**, **ícone SVG**, **retrato** para HUD, **3 falas curtas gravadas/sintetizadas** (alegria, frustração, vitória) e **dado pessoal** opcional.

| Nome | Conceito | Cor | Dado pessoal (1 face por lado) |
|---|---|---|---|
| **Pipa** | Raposinha aviadora com óculos e cachecol | Laranja | 0,0,6,6,7,8 |
| **Brasa** | Salamandra cozinheira com avental | Vermelho-coral | 3,3,3,4,4,4 |
| **Lume** | Vagalume inventor com mochila de engrenagens | Amarelo-limão | 1,2,3,4,5,10 |
| **Nina Coral** | Polvinha mergulhadora com escafandro | Turquesa | 2,2,4,4,6,6 |
| **Tubo** | Robô-regador de jardim | Verde-folha | 5,5,5,0,0,0 (+2 moedas no 0) |
| **Quartzo** | Golem de cristal tímido | Lilás | 1,1,5,5,5,5 |
| **Bento** | Pinguim carteiro com bolsa | Azul-marinho | 0,4,4,4,6,6 |
| **Sálvia** | Coruja bibliotecária com cajado-lanterna | Verde-sálvia | 2,3,4,5,6,7 |

**Anfitriã**: **Madame Confete**, uma lhama-mestre-de-cerimônias com cartola de festa (apresenta regras, anuncia eventos).
**Antagonista**: **Barão Breu**, uma nuvem de tempestade de cartola e monóculo, que aparece em eventos de chefe e no modo Barão (§10).

Dados de equilíbrio: soma esperada de todos os dados pessoais entre 3,5 e 4,2; testar com simulação (§13).

---

## 4. Regras do modo principal (Clássico)

### 4.1 Ciclo da partida
1. **Abertura**: sobrevoo de câmera pelo mapa (8–12 s, pulável), Madame Confete explica o objetivo do mapa.
2. **Ordem de turno**: todos batem um dado 1–10 ao mesmo tempo; maior começa.
3. **Rodada**: cada jogador, na ordem:
   1. Pode usar **1 item** (ou o dado pessoal).
   2. Bate o dado (bloco 3D com faces numeradas flutuando acima da cabeça; jogador aperta para parar).
   3. Anda casa a casa (animação `run`, contador decrescente acima da cabeça). Em bifurcações, setas 3D aparecem e o jogador escolhe.
   4. Ao **passar** pelo Cristal, loja ou banco, pode interagir sem gastar passos.
   5. Ao **parar**, resolve a casa.
4. **Minigame**: após todos jogarem, a cor das casas define o formato (4 livres, 2×2, 1×3). Roleta 3D sorteia o minigame. Tela de regras com controles e botão "Treinar".
5. **Fim de rodada**: distribuição de moedas, placar animado.
6. **Últimas 5 rodadas**: evento "Reta Final" (Madame Confete anuncia, casas vermelhas valem o dobro, música acelera).
7. **Fim**: 3 **Bônus** sorteados entre 6 possíveis (Mais moedas ganhas em minigames, Mais casas andadas, Mais casas de evento, Mais itens usados, Mais moedas recebidas em um turno, Menos casas andadas) — cada um vale +1 cristal, revelados um por um com suspense. Pódio 3D com animações de vitória/derrota e confete.

### 4.2 Economia
- Início: 10 moedas, 0 cristais. Saldo nunca negativo.
- Cristal custa **20 moedas**. Após compra, ele **muda** para outro ponto pré-definido do mapa (cutscene de 2 s).
- Casa azul **+3**, vermelha **−3** (dobra na Reta Final).
- Minigame individual: 1º **10**, 2º **6**, 3º **3**, 4º **1**. Equipes: vencedores **8** cada, perdedores **2**. 1×3: solo vencedor **12**; trio vencedor **5** cada.
- Desempate: cristais → moedas → vitórias em minigames → empate compartilhado.

### 4.3 Casas (cada uma com modelo, cor, ícone e efeito sonoro próprios)
| Casa | Efeito |
|---|---|
| Azul (moeda) | +3 moedas |
| Vermelha | −3 moedas |
| Evento (`!` verde) | Aciona evento próprio do mapa |
| Sorte (`?` dourado) | Roleta: ganhar item, ganhar 5–10 moedas, trocar moedas com rival, teleporte curto |
| Azar (raio roxo) | Roleta do Barão Breu: perder moedas, trocar posição, imposto para todos |
| Item (`baú`) | Ganha um item aleatório |
| Duelo (espadas) | Desafia um rival para minigame 1×1 apostando moedas |
| Loja | Loja com 3 itens (passar não gasta passo) |
| Banco | Ao passar, deposita 3; quem parar leva tudo |
| Cristal | Comprar cristal (passar não gasta passo) |

### 4.4 Itens (inventário máx. 3, cada um com modelo 3D, ícone e VFX)
| Item | Preço | Efeito |
|---|---|---|
| Dado Duplo | 5 | Bate dois dados |
| Dado Triplo | 10 | Bate três dados |
| Bússola | 8 | Escolhe resultado 1–6 |
| Mini-Dado | 3 | Dado 1–5 |
| Escudo de Bolha | 7 | Anula próximo efeito negativo |
| Portal de Bolso | 12 | Troca de posição com rival escolhido |
| Ímã Dourado | 10 | Rouba 1 item de um rival |
| Balão-Chave | 6 | Abre portões/atalhos fechados |
| Sino do Cristal | 20 | Leva o Cristal para 10 casas à frente |

---

## 5. Tabuleiros (6 + 1 final, todos autorados)

Requisitos comuns (OBRIGATÓRIO por mapa):
- Grafo em `data/boards/<mapa>.json` (nós com `id`, `type`, `pos: [x,y,z]`, `next: [ids]`, `tags`), **46–60 casas**, **2–4 bifurcações relevantes**, ao menos 1 atalho condicional.
- Cena 3D completa: terreno modelado, 30+ props, decoração animada, iluminação própria, skybox/ambiente, NPCs decorativos com animação de loop.
- Mecânica única que muda o jogo, com **aviso 1 rodada antes** de qualquer bloqueio. Nenhum evento deixa jogador sem saída.
- Música própria (loop de 2–3 min) + variação "Reta Final".
- 3–5 posições possíveis do Cristal.
- Câmera: seguir jogador, visão geral do mapa (botão), zoom no evento.

| Mapa | Tema e visual | Mecânica única |
|---|---|---|
| **Porto das Nuvens** | Cidade portuária sobre nuvens, docas de madeira, balões, gaivotas | Pontes levadiças alternam a cada 2 rodadas; balão dirigível leva de uma doca a outra por 5 moedas |
| **Floresta dos Relógios** | Floresta encantada com árvores-relógio e cogumelos azuis (não vermelhos) | Ciclo dia/noite a cada 3 rodadas; à noite atalhos abrem e lojas fecham; corujas mudam o efeito das casas |
| **Mercado Flutuante** | Feira sobre barcos coloridos, toldos, lanternas | 4 bancas disputáveis; quem investir mais em cada banca recebe 1 cristal no fim |
| **Vulcão de Vidro** | Vulcão de vidro colorido, lava rosa, minas | Calor sobe por rodada; caminhos fecham com aviso; carrinho de mina atravessa o mapa |
| **Estação Aurora** | Estação de trem na neve sob aurora boreal | Trem com paradas fixas; bilhete de 5 moedas leva à próxima estação; vagões mudam de ordem |
| **Arquipélago de Coral** | Ilhas tropicais, recifes, cavalos-marinhos (inspirado no visual-diorama das referências, com design próprio) | Maré alterna a cada 2 rodadas; na baixa abrem passagens; cristal muda de ilha |
| **Cidadela do Barão** (desbloqueável) | Castelo flutuante tempestuoso | Barão Breu age a cada 3 rodadas (roleta de punições), cristais custam 30, roubos possíveis |

---

## 6. Minigames

Cada minigame é uma **cena 3D própria** com cenário, câmera, regras e música. Herdam de `MinigameBase` (estados: `INTRO → RULES → PRACTICE (opcional) → COUNTDOWN 3-2-1 → PLAY → FINISH → RESULTS`). Duração alvo 30–60 s. Todos jogáveis por humano e IA, com controles só por botões/analógico (sem gestos obrigatórios).

**Entrega mínima: 24 minigames** (12 4-livres, 6 2×2, 4 1×3, 2 duelo 1×1). Se o tempo permitir, chegar a 48.

Catálogo inicial (expandir mantendo a proporção):

| Id | Nome | Tipo | Descrição |
|---|---|---|---|
| m01 | Corrida das Lanternas | 4 livres | Pista com obstáculos móveis; primeiro a cruzar vence |
| m02 | Ponte de Espuma | 4 livres | Plataformas afundam; último em pé vence |
| m03 | Colheita Lunar | 4 livres | Coletar frutas e entregar no cesto |
| m04 | Mosaico da Memória | 4 livres | Repetir sequência de símbolos |
| m05 | Torre de Caixas | 4 livres | Empilhar caixas com física; maior altura estável |
| m06 | Ritmo das Engrenagens | 4 livres | Apertar no tempo da música |
| m07 | Pinball do Cometa | 4 livres | Mesa 3D, cada um com sua aba; mais pontos |
| m08 | Panelaço | 4 livres | Pegar ingredientes que caem numa frigideira gigante |
| m09 | Labirinto Inclinado | 4 livres | Inclinar labirinto para levar a bola ao buraco |
| m10 | Pique-Neve | 4 livres | Arena de gelo escorregadio; empurrar rivais para fora |
| m11 | Tiro ao Balão | 4 livres | Mira em balões numerados no céu |
| m12 | Kart de Papelão | 4 livres | Corrida curta de 1 volta |
| m13 | Farol Perdido | 2×2 | Um guia vê o mapa, o outro navega |
| m14 | Correio Aéreo | 2×2 | Dupla carrega pacote juntos |
| m15 | Cozinha Orbital | 2×2 | Montar pedidos em dupla |
| m16 | Cabo de Guerra no Lago | 2×2 | Apertar botão em ritmo |
| m17 | Barco a Remo | 2×2 | Remar sincronizado |
| m18 | Pinturas Rivais | 2×2 | Pintar o chão com a cor da equipe |
| m19 | Guardião da Ponte | 1×3 | Guardião abre alçapões; trio tenta cruzar |
| m20 | Caçador de Cometas | 1×3 | Solo lança cometas; trio desvia |
| m21 | Esconde-Esconde no Baú | 1×3 | Trio esconde, solo procura |
| m22 | Robô Gigante | 1×3 | Solo pilota robô; trio desvia dos golpes |
| m23 | Duelo de Reflexo | 1×1 | Saque rápido ao sinal |
| m24 | Duelo de Braço de Ferro | 1×1 | Martelar botão com stamina |

Cada minigame tem: tela de regras com ilustração 3D dos controles, HUD (tempo, pontos), placar final animado, empate explícito, e reinício pela pausa.

---

## 7. Direção de arte (OBRIGATÓRIO)

- **Estilo**: diorama de brinquedo — superfícies arredondadas, bevels generosos, contorno leve (shader de inverted hull), sombras macias, cores saturadas, céu com gradiente.
- **Paleta global**: céu `#7EC8FF→#C9ECFF`, grama `#5DCB4A / #3FA535`, terra `#E8C27A`, casas azuis `#2F7BFF`, vermelhas `#FF4A5A`, evento `#2DBE6C`, sorte `#FFC83D`, azar `#8A4FFF`, UI creme `#FFF6E5` com contorno marrom `#5A3A22`.
- **Casas do tabuleiro**: discos 3D com borda dourada, ícone em relevo, brilho pulsante quando o jogador para.
- **Dado**: cubo arredondado com faces numeradas 3D, gira com motion blur e "crava" o número com flash.
- **UI**: molduras arredondadas estilo adesivo, ícones SVG próprios, números grandes com contorno. Transições com wipes temáticos (confete, cortina).
- **Iluminação**: `DirectionalLight3D` com sombras suaves, `WorldEnvironment` com SSAO, glow leve, tonemap Filmic/AgX, fog de profundidade em mapas grandes.

### VFX (cenas `.tscn` reutilizáveis, `GPUParticles3D` + shaders)
`vfx_coin_burst`, `vfx_coin_drain`, `vfx_crystal_reveal` (raios + brilho), `vfx_confetti`, `vfx_dust_step`, `vfx_landing_puff`, `vfx_item_use` (um por item), `vfx_shield_bubble`, `vfx_portal_swap`, `vfx_lightning_baron`, `vfx_splash_water`, `vfx_lava_bubble`, `vfx_snow`, `vfx_fireflies`, `vfx_firework_finale`, `vfx_sparkle_ui`.

### Animação e "juice"
- Tweens com easing elástico/back em toda UI.
- Screen shake leve em impactos, slow-motion de 0,3 s no último segundo de minigame decisivo.
- Moedas voam do evento até o contador do HUD.
- Câmera com `Camera3D` + `SpringArm`/rig próprio e transições suaves (`Tween` em posição/fov).

---

## 8. Pipeline de assets (como uma IA produz arte real)

A IA não "desenha à mão", então siga esta ordem de prioridade e registre tudo em `assets/LICENSES.md`:

1. **Modelos autorados por script Blender** (`tools/blender/`): cada personagem, prop, casa, dado e item é modelado em código Python do Blender com formas explícitas (não ruído aleatório), materiais nomeados, UVs, rig com bones nomeados e ações de animação keyframadas, exportado para `.glb`. Um script por asset; rodar com `blender -b -P tools/blender/build_all.py`.
2. **Packs CC0** para complementar ambiente e props: Kenney (kenney.nl), Quaternius (quaternius.com), Poly Pizza (filtro CC0), KayKit (CC0). Recolorir para a paleta de §7.
3. **Texturas**: geradas como imagens autorais (gradientes, padrões desenhados em script de imagem com formas definidas) ou de ambientCG / Poly Haven (CC0).
4. **Áudio**: SFX de Kenney / freesound (CC0); música composta pela IA em formato de módulo/MIDI e renderizada para `.ogg` (ex.: com `fluidsynth` + soundfont livre), uma trilha por mapa + menu + minigame + tensão + vitória. Vozes: síntese curta estilizada (sons de "gibberish" agudos), nunca palavras reais de marcas.
5. Se uma ferramenta (Blender, fluidsynth) não estiver disponível, **instale-a**; se não for possível, registre em `LIMITACOES.md` e use a próxima opção da lista — nunca cubos placeholder.

Manifesto `assets/manifest.json`: lista todo asset com caminho, origem (`authored-script`, `cc0-pack`, `generated`), licença e script gerador.

---

## 9. Áudio

- Buses: `Master`, `Music`, `SFX`, `Voice`, `UI` com sliders nas opções.
- Música: menu, seleção de personagem, 7 mapas (+ variação Reta Final), minigame calmo, minigame tenso, chefe, resultados, vitória, derrota.
- SFX mínimos: dado girando, dado parando, passo (por superfície), moeda ganha/perdida, cristal comprado (fanfarra), item usado (um por item), escolha de caminho, abrir loja, botão UI (hover/confirmar/cancelar), countdown 3-2-1-JÁ, apito final, confete, trovão do Barão.
- Ducking: música abaixa quando Madame Confete fala.

---

## 10. Modos de jogo

| Modo | Descrição | Prioridade |
|---|---|---|
| **Festa Clássica** | Regras de §4, 1–4 humanos + IA, 10/15/20 rodadas | P0 |
| **Arena de Minigames** | Escolher minigames livremente, praticar, torneio de 5 | P0 |
| **Festa em Duplas** | 2×2, moedas individuais, cristais compartilhados, andar 2 casas por vez em grade | P1 |
| **Caravana do Festival** | Veículo coletivo com capitão rotativo, minicristais pelo caminho, chefe no fim | P1 |
| **Fuja do Barão** | 4 jogadores fogem do Barão Breu (1 humano ou IA) pelo tabuleiro, corações coletivos | P2 |
| **Campanha** | 6 regiões, cada uma com partida introdutória, 3 desafios e final contra campeão original; desbloqueia mapas, personagens e cosméticos | P2 |

Implemente P0 completo e validado antes de P1; P1 antes de P2.

---

## 11. IA dos oponentes

- **Tabuleiro**: avalia caminhos por distância esperada ao cristal, moedas, risco, itens e rivais.
  - Fácil: aleatório ponderado. Normal: avaliação de 1 turno. Difícil: simulação de 2–3 turnos.
  - Nunca manipula RNG nem lê entradas futuras; recebe só estado permitido.
- **Minigames**: cada minigame implementa `ai_tick(delta, state)` com tempo de reação e precisão por dificuldade (fácil 450 ms / 60%, normal 280 ms / 80%, difícil 160 ms / 93%).
- Personalidade: cada personagem tem viés leve (Brasa arrisca mais, Quartzo é conservador).

---

## 12. Menus e fluxo (todos funcionais)

`Boot (logo animado do estúdio fictício "Estúdio Cata-Vento")` → `Tela título (diorama 3D girando + "Pressione qualquer botão")` → `Menu principal (Festa, Arena, Duplas, Caravana, Campanha, Galeria, Opções, Créditos, Sair)` → `Seleção de modo` → `Seleção de jogadores/controles` → `Seleção de personagem (modelos 3D em pedestais, animação wave ao selecionar)` → `Seleção de mapa (miniaturas 3D)` → `Regras da partida (rodadas, dificuldade da IA, bônus on/off)` → partida → `Resultados` → `Pódio` → `Voltar ao menu`.

Também: **Pausa** (continuar, regras, opções, sair), **Opções** (áudio, vídeo, idioma PT-BR/EN, remapeamento, daltonismo, redução de movimento, velocidade do texto, velocidade da IA), **Galeria** (personagens desbloqueados, músicas), **Créditos** (lista de licenças).

Entrada: teclado (P1 WASD+Espaço, P2 setas+Enter), até 4 controles via `InputRouter`. Suporte a reconexão de controle com pausa automática.

---

## 13. Arquitetura

- `GameSession` (autoload): máquina de estados da partida (`SETUP, OPENING, TURN_START, ITEM_PHASE, ROLL, MOVE, SPACE_RESOLVE, MINIGAME_SELECT, MINIGAME, ROUND_END, FINAL_FIVE, BONUS, PODIUM`).
- `BoardGraph`: carrega JSON, valida conectividade (todo nó alcança o cristal), fornece caminhos.
- `Economy`: única porta para moedas/cristais; nunca negativo; emite sinais para a UI.
- `RNGService`: semente reproduzível; replays determinísticos.
- `MinigameRegistry`: lê `minigames.json`, carrega cenas, filtra por formato.
- `InputRouter`: mapeia dispositivo → jogador.
- `SaveService`: salva desbloqueios, opções e partida em andamento (`user://save.json` com `schema_version`).
- `AIController`: interface única para tabuleiro e minigames.
- Sinais em vez de acoplamento; nenhuma cena de UI lê estado direto sem passar por `GameSession`.

---

## 14. Testes e critérios de aceite

Automatizados (GUT, rodando headless `godot --headless -s addons/gut/gut_cmdln.gd`):
- Economia: saldo nunca negativo, inventário ≤ 3, preços corretos.
- Grafo: todo mapa conexo, todas as bifurcações alcançáveis, nenhum beco sem saída em qualquer estado de evento (maré, ponte, calor, noite).
- **Simulação**: 100 partidas só com IA por mapa, em modo acelerado, sem crash nem softlock; registrar distribuição de vencedores por personagem e posição inicial em `RELATORIO_TESTES.md`.
- Minigames: cada um inicia, termina e retorna resultado válido com 4 IAs.
- Save/load ida e volta.

Manuais (documentar no relatório): fluxo completo de menu até pódio, pausa em cada estado, desconectar controle, empates, 60 FPS em 1080p no hardware de teste (informar qual).

**Definição de pronto**: P0 jogável do início ao fim, 6 mapas + 24 minigames, 8 personagens animados, todos os menus, áudio completo, zero placeholder, testes passando, export Windows gerado.

---

## 15. Ordem de execução para a IA

1. Criar projeto Godot, estrutura de pastas, autoloads, GUT.
2. Instalar/verificar Blender e ferramentas de áudio; escrever `tools/blender/build_all.py`.
3. **Fatia vertical**: 1 mapa (Porto das Nuvens), 4 personagens, 4 minigames, ciclo completo de partida com IA, HUD, resultados. Testar e corrigir.
4. Completar 8 personagens e 6 mapas (+ Cidadela).
5. Completar 24 minigames.
6. Itens, loja, banco, duelos, bônus, Reta Final.
7. Menus completos, opções, save, acessibilidade.
8. VFX e polimento de "juice" em todo o jogo.
9. Áudio completo e mixagem.
10. Modos P1, depois P2.
11. Simulações, testes, relatório, export, README, LIMITACOES.

Após cada etapa: rodar o jogo/testes, corrigir, fazer commit com mensagem descritiva.

---

## 16. Entregáveis finais

- Projeto Godot completo abrindo sem erros.
- `build/windows/FestivalDosMundos.exe` (+ Linux; Web opcional).
- `README.md`: como abrir, rodar, testar, exportar e regenerar assets.
- `assets/LICENSES.md` e `assets/manifest.json`.
- `RELATORIO_TESTES.md` com resultados reais.
- `LIMITACOES.md` com tudo que ficou de fora e por quê.

---

## 17. Prompt de uma linha (cole na IA junto com este arquivo)

> Leia `PROMPT_MESTRE.md` por completo e implemente o **Festival dos Mundos** exatamente como especificado: party game de tabuleiro 3D original em Godot 4 (sem canvas 2D, sem placeholders, mínimo de procedural), com 8 personagens rigados e animados, 6+1 tabuleiros autorados, 24+ minigames em cenas 3D próprias, itens, IA em 3 níveis, menus completos, VFX, música e SFX, save, acessibilidade e testes. Não use nenhum elemento da Nintendo/Mario. Siga a ordem da §15, teste após cada etapa, faça commits frequentes e registre honestamente qualquer limitação em `LIMITACOES.md`.
