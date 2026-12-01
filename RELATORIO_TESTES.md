# Relatório de testes — Festival dos Mundos

Data: 2026-12-01 · Godot 4.3 stable · Linux (container de nuvem, sem GPU).
Todos os resultados abaixo vieram de execuções reais; os comandos estão no README.

## 1. Verificação de scripts
`bash tools/check.sh` — carrega todos os `.gd` e `.tscn` do projeto: **`CHECK DONE bad=0`**.

## 2. Testes unitários (`tests/unit`, executor próprio — ver LIMITACOES)
**16 passaram, 0 falharam.** Cobrem: saldo nunca negativo, compra de Cristal, inventário ≤ 3, transferência limitada ao saldo, tabela de prêmios (livre/2×2/1×3), desempate final (cristais → moedas → vitórias em minigames → empate compartilhado), conectividade dos 7 tabuleiros em todos os estados de flags (sem beco sem saída, cristal sempre alcançável, 46–60 casas, ≥ 2 bifurcações, loja presente), condições de aresta, salvar/carregar ida e volta, migração de esquema v1→v2, serialização de jogador, RNG reproduzível por semente, ações de entrada dos 4 jogadores, helpers de colocação dos minigames, conteúdo completo (10 modelos + retratos, 9 itens, 24 cenas de minigame, 7 dioramas) e IA escolhendo caminhos válidos nos 3 níveis.

## 3. Simulação de partidas completas só com IA (`tests/sim/sim_board.tscn`)
100 partidas × 10 rodadas por tabuleiro (níveis de IA misturados, personagens sorteados). Erros = crash, softlock (timeout), saldo negativo, inventário > 3 ou grafo inválido.

| Tabuleiro | Nós / casas | Erros | Cristais médios | Vitórias por ordem de turno (1º,2º,3º,4º) |
|---|---|---|---|---|
| Porto das Nuvens | 65 / 56 | 0 | 1,88 | 22, 36, 23, 19 |
| Floresta dos Relógios | 65 / 57 | 0 | 1,75 | 21, 20, 33, 26 |
| Mercado Flutuante | 60 / 50 | 0 | 2,75 | 22, 26, 27, 25 |
| Vulcão de Vidro | 67 / 58 | 0 | 2,19 | 22, 25, 22, 31 |
| Estação Aurora | 60 / 49 | 0 | 1,96 | 32, 27, 15, 26 |
| Arquipélago de Coral | 61 / 55 | 0 | 1,57 | 29, 28, 23, 20 |
| Cidadela do Barão | 58 / 50 | 0 | 1,17 | 22, 19, 24, 35 |

Vitórias por personagem (700 partidas somadas): todos entre ~8% e ~17% por tabuleiro; nenhum personagem dominante persistente. Desvios observados (ex.: 2º lugar no Porto com 36/100, Brasa 6/100 no Vulcão) não se repetem entre mapas e ficam dentro do esperado para amostras de 100; recomenda-se repetir com 1000 partidas antes de ajustes finos.

Modos (Arquipélago de Coral, 30 partidas cada): Duplas 0 erros · Caravana 0 erros · Fuja do Barão 0 erros (Barão venceu 20/30 nesta amostra; no Porto, 31/60 após o balanceamento de 6 corações e dado +3).

## 4. Minigames com 4 CPUs (`tests/sim/run_minigame.tscn -- all 1 -1`)
**24/24 OK, 0 falhas** (cada execução precisa terminar em < 120 s com colocações válidas; não participantes recebem 0). Os agentes que criaram cada lote rodaram ainda 3 repetições por minigame (72 execuções, todas OK) e testes com times intercalados e os 3 níveis de IA.

## 5. Exportação
| Alvo | Resultado |
|---|---|
| Windows (`FestivalDosMundos.exe`, PCK embutido) | gerado, PE32+ x86-64 |
| Android (`FestivalDosMundos.apk`, arm64, Vulkan Mobile) | gerado e assinado (apksigner verify OK) |
| Web (`index.html` + PCK 85 MB) | gerado; **carregado e executado no Chromium** (Playwright, WebGL via SwiftShader): abertura renderizada corretamente |
| Linux | preset pronto (mesmo processo do Windows) |
| iOS | preset pronto; exige macOS + Xcode (não executado) |

## 6. Testes visuais (capturas reais)
Capturas renderizadas por software (llvmpipe) de: menus (título, menu principal, configuração), todos os 7 tabuleiros, os 24 minigames, o Castelo do Festival, a abertura em várias fases, retratos e poses de animação dos 10 personagens. Cada problema visto foi corrigido (céu estourado, partículas grandes demais, câmeras mal enquadradas, oclusões).

## 7. Não verificado (honestamente)
- **60 FPS em 1080p**: não medido — o ambiente não tem GPU (renderização por software dá 1–2 fps). Referência alvo: GPU dedicada ou integrada recente com Vulkan.
- Jogo em celular físico e em Windows real: os pacotes foram gerados mas não executados num aparelho.
- Controles físicos (gamepad) e desconexão de controle: o código trata (`InputRouter`, pausa), mas não houve controle real para testar.
- Fluxo humano completo de menu até pódio com teclado: testado por partes (cenas e sistemas), não numa sessão humana contínua.
