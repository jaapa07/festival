# Limitações conhecidas — Festival dos Mundos

## Ambiente de desenvolvimento
- **GUT não instalado**: a rede do ambiente bloqueia downloads do GitHub; os testes usam um executor próprio equivalente (`tests/unit/test_runner.tscn`).
- **Sem GPU**: desempenho (60 FPS) não pôde ser medido; capturas foram feitas por renderização em software.
- **Release no GitHub**: o proxy do ambiente bloqueia a criação de *Releases* e a ativação do GitHub Pages pela API. A versão Web está na branch `gh-pages`; ative em *Settings → Pages*. Executáveis foram entregues diretamente.

## Conteúdo e escopo
- **Textos 3D dentro dos modelos**: as palavras modeladas nos .glb são decorativas e ficam em português também na versão em inglês — "INÍCIO" (casa de largada dos tabuleiros), "LOJA" (placa da loja) e "LARGADA"/"CHEGADA" nos cenários dos minigames m01, m12, m17 e m19.
- **Vozes**: os personagens "falam" com sílabas sintetizadas (sem idioma), então não há dublagem a traduzir.
- **Online**: não implementado (previsto como etapa posterior no próprio documento).
- **iOS**: preset configurado, mas compilar exige macOS + Xcode.
- **Festa em Duplas**: moedas individuais, cristais somados por dupla e minigames sempre 2×2; a variante "andar 2 casas por vez em grade" não foi feita.
- **48 minigames**: entregues 28 (os 24 obrigatórios + 4 extras) (o documento pede 24 e sugere expandir até 48 se possível).
- **Personagens bloqueados**: Quartzo e Sálvia são liberados pela Campanha (progressão), por design.
- **Áudio**: composto e sintetizado por código (FluidR3 GM); nunca foi ouvido por uma pessoa — a mixagem pode precisar de ajuste de ouvido. Músicas recomprimidas em Vorbis q3 para caber no GitHub.
- **Assets de terceiros**: só fontes OFL e 14 modelos CC0 (pacote de Natal da Polygonal Mind) na Estação Aurora. Repositórios sugeridos (tópicos sprite-animation, assets, animation-3d) foram avaliados: eram ferramentas 2D/código, índices sem arquivos, hospedados em sites bloqueados, ou com licença incerta/temática inadequada.

## Técnicas
- **Rig rígido** (estilo boneco): pequenas interpenetrações nas articulações em poses extremas.
- **Web**: renderizador de compatibilidade (WebGL 2), sem SSAO/glow; primeiro carregamento ~120 MB.
- **Castelos** somam ~50 mil triângulos por tabuleiro; a cena dos portais da abertura carrega os 7 dioramas.
- **m21 Esconde-Esconde** em tela compartilhada depende de o caçador não espiar (há venda e tela escura para isso). **m13** idem para o mapa do guia.
- **Fuja do Barão**: balanceamento validado só por simulação de IA.
