# Licenças e origem do áudio — Festival dos Mundos

Todo o áudio em `assets/audio/` é **original**, gerado por código deste repositório
(`tools/audio/`). Nenhum arquivo de áudio foi baixado da internet; não há samples de
terceiros além dos timbres do soundfont abaixo.

## Licença dos arquivos gerados
- Músicas, SFX e vozes: criação original da equipe do Festival dos Mundos (composição
  nota a nota e síntese em código). Podem ser redistribuídos junto com o jogo sob a
  mesma licença do projeto.

## Ferramentas e recursos de terceiros
| Recurso | Uso | Licença |
|---|---|---|
| **FluidR3_GM.sf2** (Frank Wen e colaboradores; pacote Debian `fluid-soundfont-gm`, `/usr/share/sounds/sf2/FluidR3_GM.sf2`) | timbres GM usados para renderizar as músicas e 3 fanfarras (`fanfare_short`, `fanfare_crystal`, `results`) | **MIT** ("I hereby release Fluid under the MIT license") |
| FluidSynth 2.3.4 | renderizador MIDI → WAV (ferramenta, não incluída no jogo) | LGPL-2.1 (só ferramenta) |
| FFmpeg + libvorbis | conversão WAV → OGG Vorbis e medição EBU R128 (ferramenta) | LGPL/GPL, BSD (só ferramenta) |
| Python 3 + numpy | síntese e mixagem (ferramenta) | PSF / BSD |

Aviso MIT do FluidR3 (resumo): Copyright © 2000-2002, 2008 Frank Wen; Copyright © 2008
Toby Smithe. É concedida permissão, gratuitamente, para usar, copiar, modificar, mesclar,
publicar, distribuir, sublicenciar e/ou vender, desde que o aviso de copyright e esta
permissão sejam incluídos; o software é fornecido "como está", sem garantias.

## Como regenerar
```bash
python3 tools/audio/compose.py && python3 tools/audio/sfx.py
python3 tools/audio/validate.py   # confere todos os IDs, formato, picos, loudness, emenda do loop
```
Os MIDIs intermediários ficam em `tools/audio/build/*.mid` (rastreabilidade da composição).

## Música — `assets/audio/music/*.ogg`
OGG Vorbis q5, 44,1 kHz estéreo, ~-14 LUFS integrado, pico decodificado ≤ -0,5 dBFS.
Loops: a forma é renderizada 2× e o arquivo é o trecho da 2ª passagem (contém a cauda de
reverb da 1ª), então o loop emenda sem clique. `victory` é curta (one-shot, ~20 s).
As variações `<mapa>_final` usam a mesma composição ~14% mais rápida, +1 semitom, bateria
mais densa (chimbal em 16 avos, pratos a cada 4 compassos), harmonia em todas as passagens.

| Arquivo | Título | Tonalidade | BPM | Instrumentação GM | Gerador |
|---|---|---|---|---|---|
| `music/title.ogg` | Festival dos Mundos (Tema) | Bb maior | 124 | Trompete, Flauta, Glockenspiel; baixo Baixo eletrico; acomp. Piano; bateria `pop` | `compose.py` → `tools/audio/build/title.mid` |
| `music/menu.ogg` | Praca do Festival (Menu) | G maior | 104 | Vibrafone, Clarinete, Violao nylon; baixo Baixo acustico; acomp. E.Piano 1; bateria `brush` | `compose.py` → `tools/audio/build/menu.mid` |
| `music/char_select.ogg` | Quem Vem Pra Festa? (Selecao) | C maior | 132 | Flautim, Xilofone, Pizzicato; baixo Synth bass 1; acomp. E.Piano 1; bateria `light` | `compose.py` → `tools/audio/build/char_select.mid` |
| `music/porto.ogg` | Porto das Nuvens | D maior (6/8) | 144 | Acordeao, Flauta, Violino; baixo Tuba; acomp. Violao aco; bateria `shanty68` | `compose.py` → `tools/audio/build/porto.mid` |
| `music/floresta.ogg` | Floresta dos Relogios | E menor (3/4) | 96 | Caixa de musica, Celesta, Flauta; baixo Pizzicato; acomp. Harpa; bateria `waltz3` | `compose.py` → `tools/audio/build/floresta.mid` |
| `music/mercado.ogg` | Mercado Flutuante | F maior | 128 | Naipe de metais, Sax alto, Trompete; baixo Baixo acustico; acomp. Piano; bateria `festa` | `compose.py` → `tools/audio/build/mercado.mid` |
| `music/vulcao.ogg` | Vulcao de Vidro | D menor | 140 | Cordas, Synth brass, Fagote; baixo Synth bass 2; acomp. Taiko; bateria `tribal` | `compose.py` → `tools/audio/build/vulcao.mid` |
| `music/aurora.ogg` | Estacao Aurora | E maior | 112 | Sinos tubulares, Flauta, Glockenspiel; baixo Baixo acustico; acomp. E.Piano 2; bateria `sleigh` | `compose.py` → `tools/audio/build/aurora.mid` |
| `music/coral.ogg` | Arquipelago de Coral | G maior | 116 | Steel drum, Marimba, Flauta; baixo Baixo acustico; acomp. Violao nylon; bateria `calypso` | `compose.py` → `tools/audio/build/coral.mid` |
| `music/cidadela.ogg` | Cidadela do Barao | C menor | 120 | Orgao de igreja, Fagote, Tuba; baixo Tuba; acomp. Cravo; bateria `march` | `compose.py` → `tools/audio/build/cidadela.mid` |
| `music/porto_final.ogg` | Porto das Nuvens (Reta Final) | D maior (6/8) (+1 semitom) | 164.2 | Acordeao, Flauta, Violino; baixo Tuba; acomp. Violao aco; bateria `shanty68` | `compose.py` → `tools/audio/build/porto_final.mid` |
| `music/floresta_final.ogg` | Floresta dos Relogios (Reta Final) | E menor (3/4) (+1 semitom) | 109.4 | Caixa de musica, Celesta, Flauta; baixo Pizzicato; acomp. Harpa; bateria `waltz3` | `compose.py` → `tools/audio/build/floresta_final.mid` |
| `music/mercado_final.ogg` | Mercado Flutuante (Reta Final) | F maior (+1 semitom) | 145.9 | Naipe de metais, Sax alto, Trompete; baixo Baixo acustico; acomp. Piano; bateria `festa` | `compose.py` → `tools/audio/build/mercado_final.mid` |
| `music/vulcao_final.ogg` | Vulcao de Vidro (Reta Final) | D menor (+1 semitom) | 159.6 | Cordas, Synth brass, Fagote; baixo Synth bass 2; acomp. Taiko; bateria `tribal` | `compose.py` → `tools/audio/build/vulcao_final.mid` |
| `music/aurora_final.ogg` | Estacao Aurora (Reta Final) | E maior (+1 semitom) | 127.7 | Sinos tubulares, Flauta, Glockenspiel; baixo Baixo acustico; acomp. E.Piano 2; bateria `sleigh` | `compose.py` → `tools/audio/build/aurora_final.mid` |
| `music/coral_final.ogg` | Arquipelago de Coral (Reta Final) | G maior (+1 semitom) | 132.2 | Steel drum, Marimba, Flauta; baixo Baixo acustico; acomp. Violao nylon; bateria `calypso` | `compose.py` → `tools/audio/build/coral_final.mid` |
| `music/cidadela_final.ogg` | Cidadela do Barao (Reta Final) | C menor (+1 semitom) | 136.8 | Orgao de igreja, Fagote, Tuba; baixo Tuba; acomp. Cravo; bateria `march` | `compose.py` → `tools/audio/build/cidadela_final.mid` |
| `music/minigame_calmo.ogg` | Brincadeira no Gramado | D maior | 110 | Ocarina, Clarinete, Marimba; baixo Baixo eletrico; acomp. E.Piano 1; bateria `light` | `compose.py` → `tools/audio/build/minigame_calmo.mid` |
| `music/minigame_tenso.ogg` | Corrida Contra o Relogio | A menor | 152 | Lead quadrada, Xilofone, Naipe de metais; baixo Synth bass 1; acomp. Clavinete; bateria `rock` | `compose.py` → `tools/audio/build/minigame_tenso.mid` |
| `music/boss.ogg` | O Grande Desafio (Chefe) | E menor | 144 | Naipe de metais, Cordas, Coro; baixo Synth bass 2; acomp. Orchestra hit; bateria `rock` | `compose.py` → `tools/audio/build/boss.mid` |
| `music/tension.ogg` | Contagem dos Bonus | A menor | 126 | Pizzicato, Vibrafone, Celesta; baixo Synth bass 1; acomp. Harpa; bateria `tick` | `compose.py` → `tools/audio/build/tension.mid` |
| `music/results.ogg` | Placar do Festival | C maior | 116 | Trompete c/ surdina, Sax alto, Vibrafone; baixo Baixo eletrico; acomp. Piano; bateria `pop` | `compose.py` → `tools/audio/build/results.mid` |
| `music/victory.ogg` | Fanfarra da Vitoria | D maior | 120 | Trompete, Naipe de metais, Glockenspiel; baixo Tuba; acomp. Cordas; bateria `fanfare` | `compose.py` → `tools/audio/build/victory.mid` |
| `music/defeat.ogg` | Fica Pra Proxima | G menor | 84 | Fagote, Oboe, Clarinete; baixo Tuba; acomp. Piano; bateria `brush` | `compose.py` → `tools/audio/build/defeat.mid` |
| `music/campaign.ogg` | A Jornada do Festival (Campanha) | Eb maior | 112 | Trompa, Cordas, Flauta; baixo Baixo acustico; acomp. Harpa; bateria `march` | `compose.py` → `tools/audio/build/campaign.mid` |

## Efeitos — `assets/audio/sfx/*.wav`
WAV PCM 16-bit, 44,1 kHz, mono. Pico normalizado em -1 dBFS (sons frequentes/discretos
mais baixos: `ui_move`/`tick` -6, `step` -7, `flip` -5, `wind` -5, `pop`/`gear`/`row`/
`engine`/`lava`/`bubble` -4, `ui_cancel`/`countdown` -3 dBFS). Fade-in/out curtos (sem cliques).
IDs = lista oficial de `docs/BRIEF_EQUIPE.md`.

| Arquivo | Gerador | Técnica |
|---|---|---|
| `sfx/ui_move.wav` | `sfx.py` → `ui_move()` | numpy (sintese) |
| `sfx/ui_confirm.wav` | `sfx.py` → `ui_confirm()` | numpy (sintese) |
| `sfx/ui_cancel.wav` | `sfx.py` → `ui_cancel()` | numpy (sintese) |
| `sfx/whoosh.wav` | `sfx.py` → `whoosh()` | numpy (sintese) |
| `sfx/tick.wav` | `sfx.py` → `tick()` | numpy (sintese) |
| `sfx/ding.wav` | `sfx.py` → `ding()` | numpy (sintese) |
| `sfx/coin_gain.wav` | `sfx.py` → `coin_gain()` | numpy (sintese) |
| `sfx/coin_lose.wav` | `sfx.py` → `coin_lose()` | numpy (sintese) |
| `sfx/step.wav` | `sfx.py` → `step()` | numpy (sintese) |
| `sfx/jump.wav` | `sfx.py` → `jump()` | numpy (sintese) |
| `sfx/dice_hit.wav` | `sfx.py` → `dice_hit()` | numpy (sintese) |
| `sfx/turn_start.wav` | `sfx.py` → `turn_start()` | numpy (sintese) |
| `sfx/shield.wav` | `sfx.py` → `shield()` | numpy (sintese) |
| `sfx/crystal_appear.wav` | `sfx.py` → `crystal_appear()` | numpy (sintese) |
| `sfx/fanfare_short.wav` | `sfx.py` → `fanfare_short()` | numpy + fluidsynth/FluidR3_GM (partitura original) |
| `sfx/fanfare_crystal.wav` | `sfx.py` → `fanfare_crystal()` | numpy + fluidsynth/FluidR3_GM (partitura original) |
| `sfx/shop_bell.wav` | `sfx.py` → `shop_bell()` | numpy (sintese) |
| `sfx/purchase.wav` | `sfx.py` → `purchase()` | numpy (sintese) |
| `sfx/space_blue.wav` | `sfx.py` → `space_blue()` | numpy (sintese) |
| `sfx/space_red.wav` | `sfx.py` → `space_red()` | numpy (sintese) |
| `sfx/space_event.wav` | `sfx.py` → `space_event()` | numpy (sintese) |
| `sfx/space_lucky.wav` | `sfx.py` → `space_lucky()` | numpy (sintese) |
| `sfx/thunder.wav` | `sfx.py` → `thunder()` | numpy (sintese) |
| `sfx/chest_open.wav` | `sfx.py` → `chest_open()` | numpy (sintese) |
| `sfx/item_get.wav` | `sfx.py` → `item_get()` | numpy (sintese) |
| `sfx/portal.wav` | `sfx.py` → `portal()` | numpy (sintese) |
| `sfx/magnet.wav` | `sfx.py` → `magnet()` | numpy (sintese) |
| `sfx/bell.wav` | `sfx.py` → `bell()` | numpy (sintese) |
| `sfx/item_use.wav` | `sfx.py` → `item_use()` | numpy (sintese) |
| `sfx/duel.wav` | `sfx.py` → `duel()` | numpy (sintese) |
| `sfx/drumroll.wav` | `sfx.py` → `drumroll()` | numpy (sintese) |
| `sfx/countdown.wav` | `sfx.py` → `countdown()` | numpy (sintese) |
| `sfx/countdown_go.wav` | `sfx.py` → `countdown_go()` | numpy (sintese) |
| `sfx/whistle.wav` | `sfx.py` → `whistle()` | numpy (sintese) |
| `sfx/results.wav` | `sfx.py` → `results()` | numpy + fluidsynth/FluidR3_GM (partitura original) |
| `sfx/bonk.wav` | `sfx.py` → `bonk()` | numpy (sintese) |
| `sfx/bridge.wav` | `sfx.py` → `bridge()` | numpy (sintese) |
| `sfx/splash.wav` | `sfx.py` → `splash()` | numpy (sintese) |
| `sfx/pop.wav` | `sfx.py` → `pop()` | numpy (sintese) |
| `sfx/swoosh.wav` | `sfx.py` → `swoosh()` | numpy (sintese) |
| `sfx/boing.wav` | `sfx.py` → `boing()` | numpy (sintese) |
| `sfx/crash.wav` | `sfx.py` → `crash()` | numpy (sintese) |
| `sfx/cheer.wav` | `sfx.py` → `cheer()` | numpy + vozes de `voices.py` |
| `sfx/buzzer.wav` | `sfx.py` → `buzzer()` | numpy (sintese) |
| `sfx/correct.wav` | `sfx.py` → `correct()` | numpy (sintese) |
| `sfx/wrong.wav` | `sfx.py` → `wrong()` | numpy (sintese) |
| `sfx/engine.wav` | `sfx.py` → `engine()` | numpy (sintese) |
| `sfx/boost.wav` | `sfx.py` → `boost()` | numpy (sintese) |
| `sfx/gear.wav` | `sfx.py` → `gear()` | numpy (sintese) |
| `sfx/cook.wav` | `sfx.py` → `cook()` | numpy (sintese) |
| `sfx/paint.wav` | `sfx.py` → `paint()` | numpy (sintese) |
| `sfx/row.wav` | `sfx.py` → `row()` | numpy (sintese) |
| `sfx/rope.wav` | `sfx.py` → `rope()` | numpy (sintese) |
| `sfx/snow_hit.wav` | `sfx.py` → `snow_hit()` | numpy (sintese) |
| `sfx/laser.wav` | `sfx.py` → `laser()` | numpy (sintese) |
| `sfx/explosion.wav` | `sfx.py` → `explosion()` | numpy (sintese) |
| `sfx/collect.wav` | `sfx.py` → `collect()` | numpy (sintese) |
| `sfx/stomp.wav` | `sfx.py` → `stomp()` | numpy (sintese) |
| `sfx/robot.wav` | `sfx.py` → `robot()` | numpy (sintese) |
| `sfx/chest_close.wav` | `sfx.py` → `chest_close()` | numpy (sintese) |
| `sfx/flip.wav` | `sfx.py` → `flip()` | numpy (sintese) |
| `sfx/slide.wav` | `sfx.py` → `slide()` | numpy (sintese) |
| `sfx/train.wav` | `sfx.py` → `train()` | numpy (sintese) |
| `sfx/lava.wav` | `sfx.py` → `lava()` | numpy (sintese) |
| `sfx/wind.wav` | `sfx.py` → `wind()` | numpy (sintese) |
| `sfx/magic.wav` | `sfx.py` → `magic()` | numpy (sintese) |
| `sfx/bubble.wav` | `sfx.py` → `bubble()` | numpy (sintese) |

## Vozes — `assets/audio/voice/<personagem>_<tipo>.wav`
WAV PCM 16-bit, 44,1 kHz, mono, pico -1,5 dBFS. Gibberish sintetizado (sem palavras reais)
por `tools/audio/voices.py` (chamado por `sfx.py`): síntese aditiva com 3 formantes
(vogais a/e/i/o/u), consoantes de ruído/nasais/glides, f0 e "tamanho do trato" por personagem.

Personagens: `pipa brasa lume nina tubo quartzo bento salvia confete barao generic` ×
tipos `alegria frustracao vitoria fala` = 44 arquivos.
- Tubo: f0 em degraus, modulação em anel e bitcrush leve (robô).
- Barão Breu: f0 ~92 Hz, vibrato largo, eco teatral; `barao_vitoria` é uma risada descendente.
- Madame Confete: contorno de pitch amplo e rápido (animada).
- Quartzo: grave, soprosa e abafada (tímido). Lume: a mais aguda e rápida.
