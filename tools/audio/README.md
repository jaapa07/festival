# tools/audio — áudio original do Festival dos Mundos

Tudo o que está em `assets/audio/` sai destes scripts (nada é baixado).

```bash
python3 tools/audio/compose.py && python3 tools/audio/sfx.py   # gera tudo (~4 min)
python3 tools/audio/validate.py                                 # confere tudo (sai com erro se faltar algo)
```

Requisitos: Python 3 + numpy, `fluidsynth` (2.x) com `/usr/share/sounds/sf2/FluidR3_GM.sf2`,
`ffmpeg` com libvorbis (e `ffprobe`). Sem outras dependências (o gravador MIDI é próprio).

| Script | Gera | Como |
|---|---|---|
| `compose.py [id ...]` | `assets/audio/music/<id>.ogg` (25 faixas) + `build/<id>.mid` | Melodias e cifras escritas nota a nota em `SONGS`; arranjador por regras (baixo, acompanhamento, pad, harmonia, bateria GM no canal 10 com viradas); MIDI SMF próprio; fluidsynth → WAV; loop recortado da 2ª passagem; normalização EBU R128 (-14 LUFS) com limitador look-ahead e checagem do pico após o Vorbis. |
| `sfx.py [id ...] [--no-voices]` | `assets/audio/sfx/<id>.wav` (67 IDs do brief) e, sem argumentos, as vozes | Síntese numpy: osciladores com limite de banda, ADSR, ruído filtrado (FFT e SVF variável), sweeps, FM, sinos inarmônicos; `fanfare_short`, `fanfare_crystal` e `results` são partituras curtas renderizadas no fluidsynth. Semente fixa por ID (regenerar um só dá o mesmo resultado). |
| `voices.py` | `assets/audio/voice/<char>_<tipo>.wav` (44) | Gibberish por síntese aditiva de formantes; perfil por personagem em `PROFILES`. |
| `validate.py` | (relatório) | ffprobe (codec/Hz/canais/duração), pico, RMS, clipping, silêncio, LUFS, emenda do loop, bordas sem clique, presença de todos os IDs (lê a lista de SFX direto de `docs/BRIEF_EQUIPE.md`). |

## IDs de música
`title menu char_select porto floresta mercado vulcao aurora coral cidadela`
`<mapa>_final` para os 7 mapas, `minigame_calmo minigame_tenso boss tension results victory defeat campaign`.

## Mudar/adicionar uma música
Em `compose.py`, chame `song(sid=..., chords={"A": "C | Am | F G | C", ...}, melody={"A": "C5:1 E5:.5 ...", ...}, ...)`.
Melodia: `Nota+oitava:duração_em_tempos` (`r` = pausa); cada seção é conferida (a soma das durações
precisa bater com o número de compassos da cifra). `leads` = `{nome: (programa GM, oitava, velocity, legato)}`;
`form` = lista de `(seção, "lead1+lead2", harmonia_on)`. Estilos de baixo/acompanhamento/bateria nos dicionários
`BASS`, `COMP`, `DRUMS`. Depois: `python3 tools/audio/compose.py <id>`.

Licenças/origem de cada arquivo: `assets/audio/LICENSES_AUDIO.md`.
