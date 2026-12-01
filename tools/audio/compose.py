#!/usr/bin/env python3
"""Festival dos Mundos - compositor de trilhas originais.

Todas as musicas sao compostas nota a nota neste arquivo (melodias e cifras
escritas a mao), arranjadas por regras simples (baixo, acompanhamento, pad e
bateria GM no canal 10), gravadas como MIDI por um gravador proprio (sem
dependencias), renderizadas com fluidsynth + FluidR3_GM.sf2 (MIT) e
convertidas para .ogg (Vorbis) com loop limpo e loudness ~ -14 LUFS.

Uso:  python3 tools/audio/compose.py [id ...]
Saida: assets/audio/music/<id>.ogg  (MIDIs intermediarios em tools/audio/build/)
"""
from __future__ import annotations

import os
import re
import struct
import subprocess
import sys
import wave

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "assets", "audio", "music")
BUILD = os.path.join(ROOT, "tools", "audio", "build")
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
SR = 44100
TPB = 480
TARGET_LUFS = -14.0
PEAK_CEIL = 10 ** (-1.0 / 20)  # -1 dBFS

# ---------------------------------------------------------------------------
# Gravador MIDI minimo (SMF formato 1)
# ---------------------------------------------------------------------------


def _vlq(n: int) -> bytes:
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


class MidiTrack:
    def __init__(self, name: str = ""):
        self.ev: list[tuple[int, int, bytes]] = []  # (tick, prioridade, dados)
        if name:
            nb = name.encode("ascii", "replace")
            self.ev.append((0, -3, b"\xff\x03" + _vlq(len(nb)) + nb))

    def tempo(self, tick: int, bpm: float):
        us = int(round(60_000_000 / bpm))
        self.ev.append((tick, -2, b"\xff\x51\x03" + us.to_bytes(3, "big")))

    def timesig(self, tick: int, num: int, den: int):
        dd = {2: 1, 4: 2, 8: 3}[den]
        self.ev.append((tick, -2, bytes([0xFF, 0x58, 0x04, num, dd, 24, 8])))

    def program(self, tick: int, ch: int, prog: int):
        self.ev.append((tick, -1, bytes([0xC0 | ch, prog & 0x7F])))

    def cc(self, tick: int, ch: int, num: int, val: int):
        self.ev.append((tick, -1, bytes([0xB0 | ch, num, max(0, min(127, val))])))

    def note(self, tick: int, length: int, ch: int, pitch: int, vel: int):
        if not 0 <= pitch <= 127 or length <= 0:
            return
        vel = max(1, min(127, int(vel)))
        self.ev.append((tick, 1, bytes([0x90 | ch, pitch, vel])))
        self.ev.append((tick + length, 0, bytes([0x80 | ch, pitch, 0])))

    def encode(self) -> bytes:
        data = bytearray()
        last = 0
        for tick, _, b in sorted(self.ev, key=lambda e: (e[0], e[1])):
            data += _vlq(tick - last) + b
            last = tick
        data += b"\x00\xff\x2f\x00"
        return b"MTrk" + struct.pack(">I", len(data)) + bytes(data)


def write_midi(path: str, tracks: list[MidiTrack], tpb: int = TPB):
    with open(path, "wb") as f:
        f.write(b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), tpb))
        for t in tracks:
            f.write(t.encode())


def render_midi(mid: str, wav: str, gain: float = 0.5, reverb: bool = True):
    """Renderiza um .mid com fluidsynth (offline, 44.1 kHz, estereo)."""
    cmd = ["fluidsynth", "-ni", "-g", str(gain), "-r", str(SR), "-F", wav, "-T", "wav",
           "-o", "synth.reverb.active=" + ("1" if reverb else "0"),
           "-o", "synth.chorus.active=1", SF2, mid]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def read_wav(path: str) -> np.ndarray:
    with wave.open(path, "rb") as w:
        n, ch, sw = w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    if sw == 2:
        a = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif sw == 4:  # fluidsynth pode gravar float32 ou int32 dependendo da build
        a = np.frombuffer(raw, dtype="<f4").astype(np.float64)
        if np.abs(a).max() > 64:
            a = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648.0
    else:
        raise ValueError("sample width %d" % sw)
    return a.reshape(-1, ch)


def write_wav(path: str, a: np.ndarray):
    a = np.clip(a, -1.0, 1.0)
    if a.ndim == 1:
        a = a[:, None]
    pcm = (a * 32767.0).round().astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(a.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def measure_lufs(path: str) -> float:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+|-inf)\s+LUFS", r.stderr)
    if not m or m[-1] == "-inf":
        return -70.0
    return float(m[-1])


def limit(a: np.ndarray, ceil: float = PEAK_CEIL, circular: bool = False) -> np.ndarray:
    """Limitador com look-ahead: ganho = media movel (W) do minimo (+-2W) do ganho necessario.
    Como cada valor medio e <= ao ganho necessario no proprio ponto, nao ha clipping;
    o ganho muda em ~W (10 ms) sem degraus (sem cliques). circular=True trata o sinal como loop."""
    W = int(0.010 * SR)
    n = a.shape[0]
    need = np.minimum(1.0, ceil / np.maximum(np.abs(a).max(axis=1), 1e-9))
    nb = (n + W - 1) // W
    padv = np.ones(nb * W)
    padv[:n] = need
    bmin = padv.reshape(nb, W).min(axis=1)
    m = bmin.copy()
    for k in (1, 2):
        if circular:
            m = np.minimum(m, np.minimum(np.roll(bmin, k), np.roll(bmin, -k)))
        else:
            m = np.minimum(m, np.minimum(np.concatenate([np.ones(k), bmin[:-k]]),
                                         np.concatenate([bmin[k:], np.ones(k)])))
    g = np.repeat(m, W)[:n]
    # media movel centrada de comprimento W
    ext = np.concatenate([g[-W:], g, g[:W]]) if circular else np.concatenate([np.full(W, g[0]), g, np.full(W, g[-1])])
    cs = np.cumsum(np.concatenate([[0.0], ext]))
    h = W // 2
    idx = np.arange(n) + W
    g = (cs[idx + h + 1] - cs[idx - h]) / (2 * h + 1)
    _LAST_GAIN[0] = float(g.min())
    return a * g[:, None]


_LAST_GAIN = [1.0]  # menor ganho do ultimo limit() (para relatorio)


def loudness_normalize(a: np.ndarray, tmp: str, circular: bool, ceil: float = PEAK_CEIL) -> tuple[np.ndarray, float]:
    src = a
    gain_db = 0.0
    for _ in range(4):
        write_wav(tmp, limit(src * 10 ** (gain_db / 20), ceil, circular))
        l = measure_lufs(tmp)
        if abs(l - TARGET_LUFS) < 0.3:
            break
        gain_db += TARGET_LUFS - l
    out = limit(src * 10 ** (gain_db / 20), ceil, circular)
    write_wav(tmp, out)
    return out, measure_lufs(tmp)


def decoded_peak(ogg: str) -> float:
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", ogg, "-f", "f32le", "-"], capture_output=True)
    return float(np.abs(np.frombuffer(r.stdout, dtype=np.float32)).max())


def to_ogg(wav: str, ogg: str):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", wav,
                    "-c:a", "libvorbis", "-q:a", "3", ogg], check=True)


# ---------------------------------------------------------------------------
# Teoria musical
# ---------------------------------------------------------------------------
PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
QUAL = {
    "": [0, 4, 7], "m": [0, 3, 7], "7": [0, 4, 7, 10], "m7": [0, 3, 7, 10],
    "maj7": [0, 4, 7, 11], "dim": [0, 3, 6], "m6": [0, 3, 7, 9], "6": [0, 4, 7, 9],
    "sus4": [0, 5, 7], "aug": [0, 4, 8], "9": [0, 4, 7, 10, 14], "add9": [0, 4, 7, 14],
}


def pc_of(name: str) -> int:
    p = PC[name[0]]
    for c in name[1:]:
        p += 1 if c == "#" else -1 if c == "b" else 0
    return p % 12


def note_num(tok: str) -> int:
    m = re.fullmatch(r"([A-G][#b]?)(-?\d)", tok)
    if not m:
        raise ValueError("nota invalida: " + tok)
    return 12 * (int(m.group(2)) + 1) + PC[m.group(1)[0]] + m.group(1).count("#") - m.group(1).count("b")


class Chord:
    def __init__(self, sym: str):
        m = re.fullmatch(r"([A-G][#b]?)([a-z0-9]*)(?:/([A-G][#b]?))?", sym)
        if not m:
            raise ValueError("cifra invalida: " + sym)
        self.sym = sym
        self.root = pc_of(m.group(1))
        self.ints = QUAL[m.group(2)]
        self.bass = pc_of(m.group(3)) if m.group(3) else self.root
        self.pcs = [(self.root + i) % 12 for i in self.ints]

    def tone(self, deg: str) -> int:
        """pitch class de um grau: r, 3, 5, 7, 8"""
        if deg in ("r", "8"):
            return self.root
        if deg == "b":
            return self.bass
        idx = {"3": 1, "5": 2, "7": 3}[deg]
        return self.pcs[idx] if idx < len(self.pcs) else self.root


def parse_chords(s: str, bpb: float) -> list[tuple[float, float, Chord]]:
    out = []
    t = 0.0
    for bar in s.split("|"):
        syms = bar.split()
        if not syms:
            continue
        d = bpb / len(syms)
        for sym in syms:
            out.append((t, d, Chord(sym)))
            t += d
    return out


def parse_melody(s: str) -> list[tuple[float, float, int | None]]:
    out = []
    t = 0.0
    for tok in s.replace("|", " ").split():
        n, d = tok.split(":")
        dur = float(d)
        out.append((t, dur, None if n == "r" else note_num(n)))
        t += dur
    return out


def voice_chord(ch: Chord, lo: int, hi: int) -> list[int]:
    """Voicing fechado com a nota mais grave >= lo."""
    pcs = sorted(set(p % 12 for p in ch.pcs[:4]))
    notes = []
    for pc in pcs:
        n = lo + ((pc - lo) % 12)
        notes.append(n)
    notes.sort()
    while notes[-1] > hi and notes[0] - 12 >= lo - 5:
        notes = sorted(notes[:-1] + [notes[-1] - 12])
    return notes


def bass_note(pc: int, lo: int = 33) -> int:
    return lo + ((pc - lo) % 12)


# ---------------------------------------------------------------------------
# Padroes de arranjo
# ---------------------------------------------------------------------------
# baixo: (offset, duracao, grau) repetidos a cada `len` tempos dentro do acorde
BASS = {
    "pump": (2, [(0, .9, "b"), (1, .9, "5")]),
    "oompah": (4, [(0, 1.8, "b"), (2, 1.8, "5")]),
    "oompah3": (3, [(0, 1.0, "b")]),
    "oompah68": (3, [(0, 1.0, "b"), (1.5, 1.0, "5")]),
    "eighths": (1, [(0, .45, "b"), (.5, .45, "b")]),
    "drive": (2, [(0, .45, "b"), (.5, .45, "b"), (1, .45, "8"), (1.5, .45, "b")]),
    "synco": (4, [(0, 1.4, "b"), (1.5, .45, "b"), (2, .9, "5"), (3, .45, "8"), (3.5, .45, "5")]),
    "calypso": (4, [(0, 1.4, "b"), (1.5, .45, "5"), (2, .9, "8"), (3, .45, "5"), (3.5, .45, "3")]),
    "long": (4, [(0, 3.9, "b")]),
}
# acompanhamento: (len, [(offset, dur)]) ou arpejos
COMP = {
    "block": ("block", None),
    "strum": (4, [(0, .9), (1.5, .4), (2, .9), (3, .4), (3.5, .4)]),
    "offbeat": (1, [(.5, .3)]),
    "stabs": (4, [(0, .25), (1.5, .25), (3, .25)]),
    "charleston": (4, [(0, .7), (1.5, .4), (2.5, .4), (3, .7)]),
    "waltz": (3, [(1, .7), (2, .7)]),
    "strum68": (3, [(0, .45), (1, .45), (1.5, .45), (2.5, .45)]),
    "arp8": ("arp", .5),
    "arp16": ("arp", .25),
    "arp3": ("arp3", .5),
}

DRUM_NOTES = {"K": 36, "S": 38, "s": 40, "R": 37, "H": 42, "O": 46, "P": 44, "C": 49, "D": 51,
              "B": 53, "T": 54, "W": 76, "w": 77, "G": 81, "g": 80, "M": 70, "Z": 82, "L": 39,
              "c": 56, "a": 67, "A": 68, "q": 62, "Q": 63, "u": 64, "V": 75, "1": 50, "2": 47,
              "3": 45, "4": 43, "5": 41}
# grade de 16 avos por compasso (len = tempos*4). X acento, x normal, o fantasma
DRUMS = {
    "pop": {"K": "x.......x.x.....", "S": "....x.......x...", "H": "X.x.X.x.X.x.X.x."},
    "light": {"K": "x.......x.......", "L": "....x.......x...", "H": "x.o.x.o.x.o.x.o.",
              "M": "o.o.o.o.o.o.o.o."},
    "brush": {"K": "o.......o.......", "R": "....x.......x...", "D": "x.o.x.o.x.o.x.o.",
              "P": "....o.......o..."},
    "march": {"K": "x.......x.......", "S": "x..o....x.o.x.oo", "H": "o.o.o.o.o.o.o.o."},
    "shanty68": {"K": "x.....x.....", "T": "....x.....x.", "W": "..o.....o...", "H": "o.o.o.o.o.o."},
    "festa": {"K": "x.....x.x.....x.", "L": "....x.......x...", "a": "x..x..x...x..x..",
              "A": "..x.......x.....", "M": "xoxoxoxoxoxoxoxo", "T": "..o...o...o...o."},
    "tribal": {"K": "x..x..x...x..x..", "3": "..x.....x.x.....", "5": "......x.......x.",
               "L": "....x.......x...", "H": "x.o.x.o.x.o.x.o.", "c": "x.......x......."},
    "sleigh": {"K": "x.......x.......", "s": "....o.......o...", "T": "x.o.x.o.x.o.x.o.",
               "G": "x..............."},
    "calypso": {"K": "x...x...x...x...", "R": "..x..x....x..x..", "Q": "...x.x.....x.x..",
                "u": "x.......x.......", "Z": "x.o.x.o.x.o.x.o.", "V": "x..x..x...x.x..."},
    "waltz3": {"G": "x...........", "g": "....o...o...", "M": "o.o.o.o.o.o.", "K": "o..........."},
    "rock": {"K": "x.x...x.x.x...x.", "S": "....X.......X...", "H": "x.x.x.x.x.x.x.x."},
    "tick": {"K": "x.......x.......", "H": "xoxoxoxoxoxoxoxo", "S": "............x...",
             "w": "x...x...x...x..."},
    "fanfare": {"K": "x...x...x...x...", "S": "....x..o....x.oo", "D": "x.x.x.x.x.x.x.x."},
}
FILL_TOMS = {"tribal", "rock"}
QUIET = {"waltz3", "brush", "light"}


class Song:
    def __init__(self, sid, bpm, meter, chords, melody, leads, form, *, bass="pump", bass_prog=33,
                 comp="block", comp_prog=0, pad=None, drums="pop", harm=None, swing=0.0,
                 transpose=0, reverb=50, loop=True, title="", key="", ending=None, bass_lo=33):
        self.id, self.bpm, self.meter = sid, bpm, meter
        self.bpb = meter[0] * (4 / meter[1])  # tempos (seminimas) por compasso
        self.chords = chords
        self.melody = melody
        self.leads = leads
        self.form = form
        self.bass, self.bass_prog = bass, bass_prog
        self.comp, self.comp_prog = comp, comp_prog
        self.pad, self.drums, self.harm = pad, drums, harm
        self.swing, self.transpose, self.reverb = swing, transpose, reverb
        self.loop, self.title, self.key, self.ending = loop, title, key, ending
        self.bass_lo = bass_lo
        self.intense = False

    def variant_final(self, sid):
        import copy
        s = copy.deepcopy(self)
        s.id = sid
        s.bpm = round(self.bpm * 1.14, 1)
        s.transpose = self.transpose + 1
        s.intense = True
        s.title = self.title + " (Reta Final)"
        s.form = [(sec, lead, True) for sec, lead, _ in self.form]
        # garante >= ~60 s de loop mesmo mais rapido
        bars = {k: len([b for b in v.split("|") if b.strip()]) for k, v in s.chords.items()}
        names = list(s.leads)
        extra = [("B", names[0] + "+" + names[-1], True), ("A", "+".join(names[:2]), True)]
        while sum(bars[sec] * s.bpb for sec, _, _ in s.form) * 60 / s.bpm < 60 and "B" in bars:
            s.form += extra
        if s.bass in ("pump", "oompah", "long"):
            s.bass = "drive" if self.meter[0] == 4 else s.bass
        return s


# ---------------------------------------------------------------------------
# Arranjador
# ---------------------------------------------------------------------------

def arrange(song: Song, reps: int) -> tuple[list[MidiTrack], float]:
    rng = np.random.default_rng(sum(map(ord, song.id)))  # deterministico
    bpb = song.bpb
    sec_len = {}
    sec_ch = {}
    sec_mel = {}
    for k in song.chords:
        sec_ch[k] = parse_chords(song.chords[k], bpb)
        sec_mel[k] = parse_melody(song.melody[k])
        n_bars = len([b for b in song.chords[k].split("|") if b.strip()])
        sec_len[k] = n_bars * bpb
        tot = sum(d for _, d, _ in sec_mel[k])
        if abs(tot - sec_len[k]) > 1e-6:
            raise ValueError(f"{song.id}/{k}: melodia tem {tot} tempos, esperado {sec_len[k]}")

    def sw(t: float) -> float:
        if not song.swing:
            return t
        b = np.floor(t + 1e-9)
        f = t - b
        s = 0.5 + song.swing
        return b + (f / 0.5 * s if f <= 0.5 else s + (f - 0.5) / 0.5 * (1 - s))

    def tk(t: float) -> int:
        return int(round(sw(t) * TPB))

    tracks: dict[str, MidiTrack] = {}
    conductor = MidiTrack(song.title or song.id)
    conductor.tempo(0, song.bpm)
    conductor.timesig(0, song.meter[0], song.meter[1])

    chans = {}
    setup = []  # (nome, canal, programa, volume, pan)
    ci = 0
    for name, spec in song.leads.items():
        setup.append(("lead_" + name, ci, spec[0], 112, [64, 44, 84, 54][ci % 4]))
        chans["lead_" + name] = ci
        ci += 1
    if song.harm is not None:
        setup.append(("harm", ci, song.harm, 90, 76)); chans["harm"] = ci; ci += 1
    setup.append(("comp", ci, song.comp_prog, 82, 40)); chans["comp"] = ci; ci += 1
    setup.append(("bass", ci, song.bass_prog, 104, 64)); chans["bass"] = ci; ci += 1
    if song.pad is not None:
        setup.append(("pad", ci, song.pad, 62, 88)); chans["pad"] = ci; ci += 1
    assert ci <= 9
    for name, ch, prog, vol, pan in setup:
        t = MidiTrack(name)
        t.program(0, ch, prog)
        t.cc(0, ch, 7, vol)
        t.cc(0, ch, 10, pan)
        t.cc(0, ch, 91, song.reverb)
        t.cc(0, ch, 93, 20)
        tracks[name] = t
    dr = MidiTrack("drums")
    dr.cc(0, 9, 7, 100)
    dr.cc(0, 9, 91, max(20, song.reverb - 20))
    tracks["drums"] = dr

    tr = song.transpose
    t0 = 0.0
    pass_idx = 0
    for _rep in range(reps):
        for sec, lead_names, harm_on in song.form:
            L = sec_len[sec]
            chords = sec_ch[sec]
            mel = sec_mel[sec]
            # --- melodia
            for ln in lead_names.split("+"):
                prog, octv, vel, leg = song.leads[ln]
                ch = chans["lead_" + ln]
                for (st, d, n) in mel:
                    if n is None:
                        continue
                    accent = 8 if abs(st - round(st)) < 1e-6 and int(round(st)) % int(bpb) == 0 else 0
                    v = vel + accent + rng.integers(-5, 6)
                    tracks["lead_" + ln].note(tk(t0 + st), max(20, tk(t0 + st + d * leg) - tk(t0 + st)),
                                              ch, n + 12 * octv + tr, v)
            # --- harmonia (terca/sexta abaixo com notas do acorde)
            if harm_on and song.harm is not None:
                ch = chans["harm"]
                for (st, d, n) in mel:
                    if n is None or d < 0.5:
                        continue
                    c = [cc for (cs, cd, cc) in chords if cs <= st + 1e-6 < cs + cd][0]
                    cand = [n - k for k in range(3, 10) if (n - k) % 12 in c.pcs]
                    if not cand:
                        continue
                    hn = cand[0]
                    tracks["harm"].note(tk(t0 + st), max(20, tk(t0 + st + d * .9) - tk(t0 + st)), ch,
                                        hn + tr, 72 + rng.integers(-4, 5))
            # --- baixo
            ch = chans["bass"]
            for i, (cs, cd, c) in enumerate(chords):
                nxt = chords[(i + 1) % len(chords)][2]
                if song.bass == "walk":
                    beats = int(round(cd))
                    root = bass_note(c.bass, song.bass_lo)
                    seq = [root, bass_note(c.tone("3"), song.bass_lo), bass_note(c.tone("5"), song.bass_lo)]
                    seq = [root] + sorted(s if s > root else s + 12 for s in seq[1:])
                    tgt = bass_note(nxt.bass, song.bass_lo)
                    for b in range(beats):
                        if b == beats - 1 and beats > 1:
                            n = tgt + (1 if rng.random() < .5 else -1)
                        else:
                            n = seq[b % len(seq)]
                        tracks["bass"].note(tk(t0 + cs + b), tk(t0 + cs + b + .85) - tk(t0 + cs + b), ch,
                                            n + tr, 92 + (8 if b == 0 else 0) + rng.integers(-4, 5))
                    continue
                plen, pat = BASS[song.bass]
                base = 0.0
                while base < cd - 1e-6:
                    for off, d, deg in pat:
                        st = base + off
                        if st >= cd - 1e-6:
                            continue
                        n = bass_note(c.tone(deg), song.bass_lo)
                        if deg == "8":
                            n += 12
                        d2 = min(d, cd - st)
                        v = 98 if off == 0 else 86
                        if song.intense:
                            v += 6
                        tracks["bass"].note(tk(t0 + cs + st), tk(t0 + cs + st + d2) - tk(t0 + cs + st), ch,
                                            n + tr, v + rng.integers(-4, 5))
                    base += plen
            # --- acompanhamento
            ch = chans["comp"]
            kind, arg = COMP[song.comp]
            for (cs, cd, c) in chords:
                vo = voice_chord(c, 55, 74)
                if kind == "block":
                    for n in vo:
                        tracks["comp"].note(tk(t0 + cs), tk(t0 + cs + cd * .97) - tk(t0 + cs), ch, n + tr,
                                            66 + rng.integers(-4, 5))
                elif kind in ("arp", "arp3"):
                    step = arg
                    if kind == "arp3":
                        lo = voice_chord(c, 48, 64)
                        seq = [lo[0], lo[-1], lo[0] + 12, lo[1] + 12 if len(lo) > 1 else lo[0] + 7,
                               lo[0] + 12, lo[-1]]
                    else:
                        up = vo + [vo[0] + 12]
                        seq = up + up[-2:0:-1]
                    k = 0
                    t = 0.0
                    while t < cd - 1e-6:
                        n = seq[k % len(seq)]
                        tracks["comp"].note(tk(t0 + cs + t), tk(t0 + cs + t + step * 1.6) - tk(t0 + cs + t),
                                            ch, n + tr, (70 if k % 2 == 0 else 58) + rng.integers(-4, 5))
                        k += 1
                        t += step
                else:
                    plen, pat = kind, arg
                    base = 0.0
                    while base < cd - 1e-6:
                        for off, d in pat:
                            st = base + off
                            if st >= cd - 1e-6:
                                continue
                            for n in vo:
                                tracks["comp"].note(tk(t0 + cs + st), tk(t0 + cs + st + d) - tk(t0 + cs + st), ch,
                                                    n + tr, 70 + (6 if off == 0 else 0) + rng.integers(-4, 5))
                        base += plen
            # --- pad
            if song.pad is not None:
                ch = chans["pad"]
                for (cs, cd, c) in chords:
                    for n in voice_chord(c, 52, 70):
                        tracks["pad"].note(tk(t0 + cs), tk(t0 + cs + cd) - tk(t0 + cs) - 4, ch, n + tr,
                                           54 + rng.integers(-3, 4))
            # --- bateria
            if song.drums:
                grid = DRUMS[song.drums]
                steps = int(round(bpb * 4))
                nbars = int(round(L / bpb))
                for bar in range(nbars):
                    bt = t0 + bar * bpb
                    last = bar == nbars - 1
                    for key, pat in grid.items():
                        if len(pat) != steps:
                            raise ValueError(f"{song.drums}: padrao {key} com {len(pat)} passos, esperado {steps}")
                        if song.intense and key == "H":
                            pat = "".join("x" if (i % 4 == 0) else "o" for i in range(steps))
                        for i, chh in enumerate(pat):
                            if chh == ".":
                                continue
                            if last and i >= steps // 2 and key in ("S", "s", "R", "L", "3", "5"):
                                continue  # espaco para a virada
                            v = {"X": 112, "x": 92, "o": 58}[chh] + rng.integers(-5, 6)
                            if song.intense:
                                v += 8
                            dr.note(tk(bt + i * .25), 60, 9, DRUM_NOTES[key], v)
                    # prato no inicio da secao (e a cada 4 compassos na reta final)
                    if song.drums not in QUIET and (bar == 0 or (song.intense and bar % 4 == 0)):
                        dr.note(tk(bt), 120, 9, 49, 96 if bar == 0 else 84)
                    if song.drums in QUIET and bar == 0:
                        dr.note(tk(bt), 120, 9, 81, 70)
                    if last:
                        half = steps // 2
                        for j in range(half, steps):
                            pos = bt + j * .25
                            v = 60 + int(50 * (j - half) / max(1, half))
                            if song.drums in FILL_TOMS:
                                tom = [50, 48, 47, 45, 43, 41][min(5, (j - half) * 6 // half)]
                                dr.note(tk(pos), 60, 9, tom, v)
                            elif song.drums in QUIET:
                                if j % 2 == 0:
                                    dr.note(tk(pos), 60, 9, 76 if j % 4 == 0 else 77, v - 20)
                            else:
                                dr.note(tk(pos), 60, 9, 38, v)
            t0 += L
            pass_idx += 1
    if song.ending:
        # acorde final sustentado (musica nao-loop)
        sym, beats = song.ending
        c = Chord(sym)
        for name in ("comp", "pad"):
            if name in tracks:
                for n in voice_chord(c, 55, 74):
                    tracks[name].note(tk(t0), int(beats * TPB), chans[name], n + tr, 80)
        tracks["bass"].note(tk(t0), int(beats * TPB), chans["bass"], bass_note(c.root, song.bass_lo) + tr, 100)
        for ln, (prog, octv, vel, leg) in list(song.leads.items())[:2]:
            top = max(voice_chord(c, 67, 84))
            tracks["lead_" + ln].note(tk(t0), int(beats * TPB), chans["lead_" + ln], top + 12 * min(octv, 0) + tr, vel)
        dr.note(tk(t0), 200, 9, 49, 110)
        dr.note(tk(t0), 200, 9, 57, 100)
        dr.note(tk(t0), 200, 9, 36, 110)
        t0 += beats
    end_tick = int(round(sw(t0) * TPB)) + TPB * 8  # cauda
    conductor.ev.append((end_tick, 5, b"\xff\x01\x03end"))
    return [conductor] + list(tracks.values()), t0


# ---------------------------------------------------------------------------
# Composicoes (todas originais)
# ---------------------------------------------------------------------------
SONGS: dict[str, Song] = {}


def song(**kw):
    s = Song(**kw)
    SONGS[s.id] = s
    return s


F_STD = [("A", "l1", False), ("A", "l2+l3", True), ("B", "l1", True), ("A", "l1+l3", True)]
F_LONG = F_STD + [("B", "l2+l3", True), ("A", "l1+l2", True)]

# GM (0-index): 0 piano, 4 e.piano, 6 cravo, 7 clavinete, 8 celesta, 9 glock, 10 caixa de musica,
# 11 vibrafone, 12 marimba, 13 xilofone, 14 sinos tubulares, 19 orgao de igreja, 21 acordeao,
# 24 violao nylon, 25 violao aco, 32 baixo acustico, 33 baixo eletrico, 38/39 synth bass,
# 45 pizzicato, 46 harpa, 48 cordas, 52 coro, 55 orchestra hit, 56 trompete, 58 tuba, 59 trompete c/
# surdina, 60 trompa, 61 metais, 62 synth brass, 65 sax alto, 68 oboe, 70 fagote, 71 clarinete,
# 72 flautim, 73 flauta, 79 ocarina, 80 lead quadrada, 89 pad quente, 105 banjo, 114 steel drum

song(sid="title", title="Festival dos Mundos (Tema)", key="Bb maior", bpm=124, meter=(4, 4),
     chords={"A": "Bb | F/A | Gm | Eb F | Bb | Eb | C7 | F",
             "B": "Eb | Bb/D | Cm | F | Gm | Eb | Cm7 F7 | Bb"},
     melody={"A": "F4:.5 Bb4:.5 D5:1 C5:.5 D5:.5 F5:1 | Eb5:1 D5:.5 C5:.5 A4:1 F4:1 | "
                  "G4:.5 Bb4:.5 D5:1 G5:1 F5:.5 D5:.5 | Eb5:1 C5:1 F5:1.5 r:.5 | "
                  "F5:.5 G5:.5 F5:.5 D5:.5 Bb4:1 D5:1 | G5:1.5 F5:.5 Eb5:1 Bb4:1 | "
                  "C5:.5 D5:.5 E5:.5 G5:.5 Bb5:1 A5:.5 G5:.5 | F5:3 r:1",
             "B": "G5:1.5 Eb5:.5 Bb4:1 Eb5:1 | D5:1.5 Bb4:.5 F4:1 Bb4:1 | "
                  "C5:.5 D5:.5 Eb5:.5 G5:.5 C6:1 Bb5:1 | A5:2 F5:1 r:1 | "
                  "D5:.5 G5:.5 Bb5:1 A5:.5 G5:.5 D5:1 | Eb5:.5 F5:.5 G5:1 Bb5:1 G5:1 | "
                  "F5:1 Eb5:.5 D5:.5 C5:1 A4:1 | Bb4:3 r:1"},
     leads={"l1": (56, 0, 100, .9), "l2": (73, 1, 96, .92), "l3": (9, 1, 78, .5)},
     form=F_STD, harm=60, bass="pump", bass_prog=33, comp="strum", comp_prog=0, pad=48,
     drums="pop", reverb=55)

song(sid="menu", title="Praca do Festival (Menu)", key="G maior", bpm=104, meter=(4, 4), swing=.12,
     chords={"A": "G | Em7 | Am7 | D7 | G | B7 | Em | A7 D7",
             "B": "C | Cm6 | G/B | E7 | Am7 | D7 | G Em | Am7 D7"},
     melody={"A": "B4:1 D5:.5 B4:.5 G4:1 A4:1 | B4:1.5 G4:.5 E4:2 | C5:1 E5:.5 C5:.5 A4:1 G4:1 | "
                  "F#4:1 A4:1 D5:2 | D5:.5 E5:.5 D5:.5 B4:.5 G4:1 B4:1 | D#5:1.5 C5:.5 B4:1 F#4:1 | "
                  "G4:.5 A4:.5 B4:1 E5:1 D5:1 | C#5:1 A4:1 C5:1 r:1",
             "B": "E5:1.5 D5:.5 C5:1 G4:1 | Eb5:1.5 D5:.5 C5:1 A4:1 | B4:1 D5:1 G5:1 F#5:.5 E5:.5 | "
                  "D5:1.5 B4:.5 G#4:2 | A4:.5 B4:.5 C5:.5 E5:.5 G5:1 E5:1 | F#5:1 E5:.5 D5:.5 C5:1 A4:1 | "
                  "B4:1 G4:1 E5:1 D5:1 | C5:1 B4:.5 A4:.5 F#4:1 D4:1"},
     leads={"l1": (11, 1, 96, .95), "l2": (71, 0, 94, .92), "l3": (24, 0, 70, .8)},
     form=F_STD, harm=71, bass="walk", bass_prog=32, comp="arp8", comp_prog=4, pad=None,
     drums="brush", reverb=60)

song(sid="char_select", title="Quem Vem Pra Festa? (Selecao)", key="C maior", bpm=132, meter=(4, 4),
     chords={"A": "C | C | F | G | Am | F | D7 | G",
             "B": "Am | Em | F | C | Dm | G | E7 | Am G"},
     melody={"A": "C5:.5 r:.5 E5:.5 r:.5 G5:.5 E5:.5 C5:1 | D5:.5 E5:.5 F5:.5 E5:.5 D5:1 G4:1 | "
                  "A4:.5 r:.5 C5:.5 r:.5 F5:.5 E5:.5 D5:.5 C5:.5 | B4:1 D5:1 G5:1.5 r:.5 | "
                  "A5:.5 G5:.5 E5:.5 C5:.5 A4:1 C5:1 | F5:.5 E5:.5 D5:.5 C5:.5 A4:1 F4:1 | "
                  "F#4:.5 A4:.5 C5:.5 D5:.5 F#5:1 E5:.5 D5:.5 | G5:2 r:2",
             "B": "E5:1 A5:1 G5:.5 E5:.5 C5:1 | B4:1 E5:1 D5:.5 B4:.5 G4:1 | "
                  "A4:.5 C5:.5 F5:1 A5:1 G5:.5 F5:.5 | E5:1.5 D5:.5 C5:2 | "
                  "D5:.5 F5:.5 A5:.5 F5:.5 D5:.5 F5:.5 A5:1 | G5:.5 F5:.5 D5:.5 B4:.5 G4:1 B4:1 | "
                  "G#4:.5 B4:.5 D5:.5 E5:.5 G#5:1 B5:1 | A5:2 G5:2"},
     leads={"l1": (72, 0, 98, .6), "l2": (13, 0, 104, .5), "l3": (45, 0, 86, .5)},
     form=[("A", "l1", False), ("A", "l2+l3", True), ("B", "l1+l3", True), ("B", "l2", True),
           ("A", "l1+l2", True)],
     harm=45, bass="synco", bass_prog=38, comp="offbeat", comp_prog=4, pad=None, drums="light", reverb=45)

song(sid="porto", title="Porto das Nuvens", key="D maior (6/8)", bpm=144, meter=(6, 8),
     chords={"A": "D | G | D | A | D | G | A7 | D",
             "B": "Bm | G | D | A | Bm | Em | G A | D"},
     melody={"A": "A4:.5 D5:.5 F#5:.5 A5:1 F#5:.5 | G5:.5 B5:.5 G5:.5 D5:1.5 | "
                  "F#5:.5 E5:.5 D5:.5 A4:.5 B4:.5 C#5:.5 | E5:1.5 C#5:1 A4:.5 | "
                  "D5:.5 F#5:.5 A5:.5 B5:1 A5:.5 | G5:.5 F#5:.5 E5:.5 D5:1 B4:.5 | "
                  "C#5:.5 E5:.5 G5:.5 E5:.5 C#5:.5 A4:.5 | D5:2.5 r:.5",
             "B": "F#5:1 B5:.5 A5:.5 F#5:.5 D5:.5 | G5:1.5 D5:1.5 | F#5:.5 A5:.5 F#5:.5 D5:1 A4:.5 | "
                  "C#5:.5 D5:.5 E5:.5 A5:1.5 | B5:.5 A5:.5 F#5:.5 D5:.5 F#5:.5 B5:.5 | "
                  "G5:1 E5:.5 B4:1 E5:.5 | D5:.5 B4:.5 G4:.5 A4:.5 C#5:.5 E5:.5 | D5:2.5 r:.5"},
     leads={"l1": (21, 0, 100, .9), "l2": (73, 1, 92, .85), "l3": (40, 0, 84, .9)},
     form=F_LONG, harm=21, bass="oompah68", bass_prog=58, bass_lo=31, comp="strum68", comp_prog=25,
     pad=None, drums="shanty68", reverb=55)

song(sid="floresta", title="Floresta dos Relogios", key="E menor (3/4)", bpm=96, meter=(3, 4),
     chords={"A": "Em | C | G | D | Em | Am | B7 | Em",
             "B": "C | D | G | Em | Am | D | G | B7"},
     melody={"A": "B4:1 E5:1 G5:1 | E5:1.5 D5:.5 C5:1 | D5:1 B4:1 G4:1 | A4:2 F#4:1 | "
                  "G4:.5 A4:.5 B4:1 E5:1 | C5:.5 D5:.5 E5:1 A5:1 | F#5:1 D#5:1 B4:1 | E5:3",
             "B": "G5:1 E5:.5 G5:.5 C6:1 | A5:1.5 F#5:.5 D5:1 | B5:1 G5:.5 B5:.5 D6:1 | B5:2 G5:1 | "
                  "A5:.5 G5:.5 E5:1 C5:1 | F#5:.5 E5:.5 D5:1 A4:1 | B4:1 D5:1 G5:1 | F#5:2 D#5:1"},
     leads={"l1": (10, 1, 104, .95), "l2": (8, 1, 100, .9), "l3": (73, 0, 70, .9)},
     form=F_LONG, harm=8, bass="oompah3", bass_prog=45, bass_lo=40, comp="arp3", comp_prog=46, pad=52,
     drums="waltz3", reverb=80)

song(sid="mercado", title="Mercado Flutuante", key="F maior", bpm=128, meter=(4, 4),
     chords={"A": "F | F | Bb | C7 | F | Dm | G7 | C7",
             "B": "Bb | C | Am | Dm | Gm | C7 | F D7 | Gm C7"},
     melody={"A": "C5:.5 F5:.5 r:.5 F5:.5 A5:.5 G5:.5 F5:1 | A5:.5 C6:.5 r:.5 A5:.5 G5:1 F5:1 | "
                  "D5:.5 F5:.5 r:.5 Bb5:.5 A5:.5 G5:.5 F5:1 | E5:1 G5:.5 Bb5:.5 r:.5 G5:.5 E5:1 | "
                  "F5:.5 A5:.5 r:.5 C6:.5 Bb5:.5 A5:.5 G5:1 | F5:.5 D5:.5 r:.5 A4:.5 D5:1 F5:1 | "
                  "G5:.5 B5:.5 r:.5 D6:.5 C6:.5 B5:.5 G5:1 | C6:1.5 Bb5:.5 G5:1 E5:1",
             "B": "D6:1 C6:.5 Bb5:.5 r:.5 F5:.5 D5:1 | E5:.5 G5:.5 C6:1 Bb5:.5 A5:.5 G5:1 | "
                  "A5:1.5 E5:.5 C5:1 E5:1 | F5:.5 E5:.5 D5:.5 A4:.5 D5:2 | "
                  "Bb4:.5 D5:.5 G5:.5 Bb5:.5 A5:.5 G5:.5 F5:1 | E5:.5 G5:.5 Bb5:.5 C6:.5 Bb5:1 G5:1 | "
                  "A5:1 F5:1 F#5:1 A5:1 | G5:1 Bb5:1 C6:1 E5:1"},
     leads={"l1": (61, 0, 102, .85), "l2": (65, 0, 100, .88), "l3": (56, 0, 88, .85)},
     form=F_LONG, harm=65, bass="synco", bass_prog=32, comp="charleston", comp_prog=0, pad=None,
     drums="festa", reverb=45)

song(sid="vulcao", title="Vulcao de Vidro", key="D menor", bpm=140, meter=(4, 4),
     chords={"A": "Dm | Dm | Bb | A | Dm | Gm | Eb | A7",
             "B": "Gm | Dm | Eb | A | Gm | Dm | Bb A | Dm"},
     melody={"A": "D5:.5 r:.5 D5:.5 F5:.5 A5:1 G5:.5 F5:.5 | E5:.5 F5:.5 D5:1 A4:2 | "
                  "Bb4:.5 r:.5 Bb4:.5 D5:.5 F5:1 Eb5:.5 D5:.5 | C#5:1 E5:1 A5:2 | "
                  "A5:.5 G5:.5 F5:.5 E5:.5 D5:1 F5:1 | G5:.5 A5:.5 Bb5:1 D6:1 Bb5:1 | "
                  "G5:.5 F5:.5 Eb5:1 Bb4:1 G4:1 | A4:.5 C#5:.5 E5:.5 G5:.5 A5:2",
             "B": "Bb5:1.5 A5:.5 G5:1 D5:1 | F5:1.5 E5:.5 D5:1 A4:1 | G4:.5 Bb4:.5 Eb5:.5 G5:.5 Bb5:1 G5:1 | "
                  "A5:.5 G5:.5 F5:.5 E5:.5 C#5:2 | D5:.5 r:.5 G5:.5 r:.5 Bb5:.5 A5:.5 G5:1 | "
                  "A5:.5 r:.5 F5:.5 r:.5 D5:1 A4:1 | Bb4:1 D5:1 C#5:1 E5:1 | D5:2 r:2"},
     leads={"l1": (48, 0, 104, .8), "l2": (62, 0, 98, .8), "l3": (70, -1, 92, .7)},
     form=F_LONG, harm=62, bass="eighths", bass_prog=39, comp="stabs", comp_prog=116, pad=None,
     drums="tribal", reverb=40)

song(sid="aurora", title="Estacao Aurora", key="E maior", bpm=112, meter=(4, 4),
     chords={"A": "E | C#m | A | B | E | G#m | A | B7",
             "B": "A | B | G#m | C#m | F#m | B | E C#m | F#m B7"},
     melody={"A": "B4:1 E5:1 G#5:1 F#5:1 | E5:1.5 C#5:.5 G#4:2 | A4:1 C#5:1 E5:1 A5:1 | "
                  "G#5:1 F#5:1 D#5:2 | E5:.5 F#5:.5 G#5:1 B5:1 G#5:1 | D#5:1.5 E5:.5 F#5:1 B4:1 | "
                  "C#5:1 E5:1 A5:1 G#5:.5 F#5:.5 | F#5:3 r:1",
             "B": "C#6:2 B5:1 A5:1 | B5:1.5 F#5:.5 D#5:2 | D#5:1 G#5:1 B5:1 G#5:1 | E5:2 C#5:2 | "
                  "F#5:1 A5:1 C#6:1 A5:1 | G#5:1 F#5:1 D#5:1 B4:1 | E5:1 G#5:1 C#6:1 B5:1 | "
                  "A5:1 F#5:1 D#5:1 B4:1"},
     leads={"l1": (14, 0, 98, .95), "l2": (73, 0, 96, .92), "l3": (9, 1, 76, .6)},
     form=F_LONG, harm=48, bass="pump", bass_prog=32, comp="arp8", comp_prog=5, pad=89,
     drums="sleigh", reverb=85)

song(sid="coral", title="Arquipelago de Coral", key="G maior", bpm=116, meter=(4, 4),
     chords={"A": "G | C | D | G | Em | C | A7 | D7",
             "B": "C | G | Am | D | C | G/B | Am D7 | G"},
     melody={"A": "D5:.5 G5:.5 r:.5 G5:.5 B5:.5 A5:.5 G5:1 | E5:.5 G5:.5 r:.5 E5:.5 C5:1 E5:1 | "
                  "F#5:.5 A5:.5 r:.5 F#5:.5 D5:.5 E5:.5 F#5:1 | G5:1.5 D5:.5 B4:2 | "
                  "B4:.5 E5:.5 r:.5 G5:.5 B5:1 A5:.5 G5:.5 | E5:.5 G5:.5 r:.5 C6:.5 B5:.5 A5:.5 G5:1 | "
                  "C#5:.5 E5:.5 G5:.5 A5:.5 r:.5 G5:.5 E5:1 | F#5:1 A5:1 C6:1 r:1",
             "B": "E6:1 D6:.5 C6:.5 r:.5 G5:.5 E5:1 | D6:1 B5:.5 G5:.5 r:.5 D5:.5 G5:1 | "
                  "C6:.5 B5:.5 A5:.5 E5:.5 C5:1 E5:1 | F#5:.5 E5:.5 D5:.5 F#5:.5 A5:2 | "
                  "G5:.5 E5:.5 C5:.5 E5:.5 G5:.5 C6:.5 E6:1 | D6:1 B5:1 G5:1 D5:1 | "
                  "C5:1 E5:1 F#5:1 A5:1 | G5:3 r:1"},
     leads={"l1": (114, 0, 104, .85), "l2": (12, 0, 104, .8), "l3": (73, 0, 80, .85)},
     form=F_LONG, harm=12, bass="calypso", bass_prog=32, comp="strum", comp_prog=24, pad=None,
     drums="calypso", reverb=50)

song(sid="cidadela", title="Cidadela do Barao", key="C menor", bpm=120, meter=(4, 4),
     chords={"A": "Cm | Cm | Ab | G | Cm | Fm | Db | G7",
             "B": "Fm | Cm | Fm | G | Ab | Eb | Fm G7 | Cm"},
     melody={"A": "C5:.5 r:.5 Eb5:.5 r:.5 G5:1 F#5:.5 G5:.5 | Ab5:.5 G5:.5 F5:.5 Eb5:.5 D5:1 C5:1 | "
                  "Eb5:.5 r:.5 Ab5:.5 r:.5 C6:1 B5:.5 C6:.5 | D6:1 B5:1 G5:2 | "
                  "G5:.5 F5:.5 Eb5:.5 D5:.5 C5:1 G4:1 | Ab4:.5 C5:.5 F5:1 Ab5:1 G5:.5 F5:.5 | "
                  "F5:1 Db5:1 Ab4:1 F5:1 | D5:.5 Eb5:.5 E5:.5 F5:.5 G5:1 B4:1",
             "B": "F5:1.5 G5:.5 Ab5:1 C6:1 | Bb5:.5 Ab5:.5 G5:1 Eb5:1 C5:1 | Ab5:1.5 Bb5:.5 C6:1 F6:1 | "
                  "D6:.5 C6:.5 B5:.5 A5:.5 G5:2 | C6:1 Ab5:1 Eb5:1 C5:1 | "
                  "Bb4:.5 Eb5:.5 G5:.5 Bb5:.5 G5:1 Eb5:1 | F5:1 Ab5:1 G5:1 B5:1 | C6:2 r:2"},
     leads={"l1": (19, 0, 100, .9), "l2": (70, -1, 104, .7), "l3": (58, -1, 90, .7)},
     form=F_LONG, harm=19, bass="pump", bass_prog=58, bass_lo=31, comp="stabs", comp_prog=6, pad=None,
     drums="march", reverb=70)

song(sid="minigame_calmo", title="Brincadeira no Gramado", key="D maior", bpm=110, meter=(4, 4),
     chords={"A": "D | Bm | G | A | D | F#m | G | A7",
             "B": "G | A | F#m | Bm | Em | A | D/F# G | A"},
     melody={"A": "F#5:1 A5:.5 F#5:.5 D5:1 E5:1 | F#5:1.5 D5:.5 B4:2 | G4:.5 B4:.5 D5:.5 G5:.5 F#5:1 E5:1 | "
                  "C#5:1 E5:1 A4:2 | A4:.5 D5:.5 F#5:.5 A5:.5 B5:1 A5:1 | C#6:1.5 A5:.5 F#5:2 | "
                  "G5:1 B5:.5 G5:.5 E5:1 D5:1 | E5:1 C#5:1 A4:1 r:1",
             "B": "B5:1 G5:1 D5:1 G5:1 | A5:1.5 E5:.5 C#5:2 | C#5:.5 E5:.5 F#5:1 A5:1 F#5:1 | "
                  "D5:1.5 C#5:.5 B4:2 | E5:.5 F#5:.5 G5:1 B5:1 G5:1 | A5:.5 G5:.5 F#5:.5 E5:.5 C#5:2 | "
                  "D5:1 F#5:1 G5:1 B5:1 | A5:3 r:1"},
     leads={"l1": (79, 0, 100, .9), "l2": (71, 0, 96, .9), "l3": (12, 1, 74, .6)},
     form=F_STD, harm=71, bass="synco", bass_prog=33, comp="arp8", comp_prog=4, pad=None,
     drums="light", reverb=50)

song(sid="minigame_tenso", title="Corrida Contra o Relogio", key="A menor", bpm=152, meter=(4, 4),
     chords={"A": "Am | F | C | G | Am | F | E | E7",
             "B": "Dm | Am | Dm | E | F | C | Dm E | Am"},
     melody={"A": "A4:.5 C5:.5 E5:.5 A5:.5 G5:.5 E5:.5 C5:.5 E5:.5 | F5:1 E5:.5 C5:.5 A4:1 C5:1 | "
                  "G4:.5 C5:.5 E5:.5 G5:.5 C6:1 B5:.5 G5:.5 | B5:.5 A5:.5 G5:.5 D5:.5 B4:2 | "
                  "E5:.5 r:.5 E5:.5 A5:.5 r:.5 A5:.5 C6:1 | A5:.5 G5:.5 F5:.5 E5:.5 C5:1 A4:1 | "
                  "G#4:.5 B4:.5 E5:.5 G#5:.5 B5:1 G#5:1 | E5:.5 F5:.5 E5:.5 D5:.5 B4:2",
             "B": "D5:1 F5:1 A5:1.5 G5:.5 | E5:1 C5:1 A4:2 | F5:.5 G5:.5 A5:.5 D6:.5 C6:.5 A5:.5 F5:1 | "
                  "G#5:1 E5:1 B4:1 E5:1 | C6:.5 A5:.5 F5:.5 A5:.5 C6:.5 F6:.5 E6:1 | "
                  "E6:.5 D6:.5 C6:.5 G5:.5 E5:1 C5:1 | D5:.5 F5:.5 A5:1 G#5:.5 B5:.5 E6:1 | A5:2 r:2"},
     leads={"l1": (80, 0, 92, .8), "l2": (13, 0, 106, .5), "l3": (61, 0, 90, .8)},
     form=F_LONG, harm=61, bass="drive", bass_prog=38, comp="offbeat", comp_prog=7, pad=None,
     drums="rock", reverb=35)

song(sid="boss", title="O Grande Desafio (Chefe)", key="E menor", bpm=144, meter=(4, 4),
     chords={"A": "Em | Em | C | D | Em | Am | B | B7",
             "B": "C | D | Bm | Em | C | Am | B | B"},
     melody={"A": "E4:1 G4:.5 B4:.5 E5:1 D5:.5 B4:.5 | C5:.5 B4:.5 A4:.5 G4:.5 F#4:1 E4:1 | "
                  "G4:1 C5:.5 E5:.5 G5:1 F#5:.5 E5:.5 | F#5:1 D5:1 A4:2 | "
                  "B4:.5 E5:.5 G5:.5 B5:.5 A5:1 G5:1 | E5:.5 A5:.5 C6:1 B5:.5 A5:.5 E5:1 | "
                  "D#5:1 F#5:1 B5:2 | A5:.5 G5:.5 F#5:.5 D#5:.5 B4:2",
             "B": "G5:1.5 E5:.5 C5:1 E5:1 | F#5:1.5 D5:.5 A4:1 D5:1 | B4:.5 D5:.5 F#5:.5 B5:.5 A5:1 F#5:1 | "
                  "G5:1.5 B5:.5 E5:2 | E6:1 D6:.5 C6:.5 B5:1 G5:1 | A5:1 C6:1 E6:1 C6:1 | "
                  "D#6:2 B5:1 F#5:1 | B5:.5 A5:.5 G5:.5 F#5:.5 D#5:1 B4:1"},
     leads={"l1": (61, 0, 106, .85), "l2": (48, 0, 100, .9), "l3": (52, 0, 84, .95)},
     form=F_LONG, harm=60, bass="drive", bass_prog=39, comp="stabs", comp_prog=55, pad=None,
     drums="rock", reverb=50)

song(sid="tension", title="Contagem dos Bonus", key="A menor", bpm=126, meter=(4, 4),
     chords={"A": "Am | Am | F | F | Dm | Dm | E | E7",
             "B": "F | G | Em | Am | Dm | E | F E | E"},
     melody={"A": "E5:.5 r:.5 E5:.5 r:.5 E5:.5 F5:.5 E5:1 | C5:.5 r:.5 C5:.5 r:.5 C5:.5 D5:.5 C5:1 | "
                  "A4:.5 r:.5 C5:.5 r:.5 F5:.5 G5:.5 A5:1 | G5:.5 F5:.5 E5:.5 C5:.5 A4:2 | "
                  "F5:.5 r:.5 F5:.5 r:.5 F5:.5 G5:.5 A5:1 | D6:.5 C6:.5 A5:.5 F5:.5 D5:2 | "
                  "E5:.5 F5:.5 G#5:.5 A5:.5 B5:1 C6:1 | B5:.5 A5:.5 G#5:.5 F5:.5 E5:2",
             "B": "A5:1 C6:1 A5:1 F5:1 | B5:1 D6:1 B5:1 G5:1 | G5:.5 B5:.5 E6:1 D6:.5 B5:.5 G5:1 | "
                  "A5:.5 C6:.5 E6:1 C6:1 A5:1 | F5:.5 A5:.5 D6:1 C6:1 A5:1 | G#5:.5 B5:.5 E6:1 D6:1 B5:1 | "
                  "C6:1 A5:1 B5:1 G#5:1 | E5:.5 F5:.5 G#5:.5 A5:.5 B5:.5 C6:.5 D6:.5 E6:.5"},
     leads={"l1": (45, 0, 104, .5), "l2": (11, 0, 100, .9), "l3": (8, 1, 76, .7)},
     form=[("A", "l1", False), ("B", "l2+l3", True), ("A", "l1+l3", True), ("B", "l1+l2", True)],
     harm=45, bass="eighths", bass_prog=38, comp="arp16", comp_prog=46, pad=44, drums="tick", reverb=45)

song(sid="results", title="Placar do Festival", key="C maior", bpm=116, meter=(4, 4), swing=.1,
     chords={"A": "C | Am7 | Dm7 | G7 | Em7 | A7 | Dm7 G7 | C",
             "B": "F | G | Em | Am | Dm | G | C A7 | Dm7 G7"},
     melody={"A": "E5:1 G5:.5 E5:.5 C5:1 D5:1 | E5:1.5 C5:.5 A4:2 | F5:.5 E5:.5 D5:.5 A4:.5 C5:1 D5:1 | "
                  "B4:1 D5:1 F5:1 E5:.5 D5:.5 | E5:.5 G5:.5 B5:1 A5:.5 G5:.5 E5:1 | "
                  "C#5:.5 E5:.5 G5:1 A5:1 G5:1 | F5:1 A5:1 G5:.5 F5:.5 D5:1 | C5:3 r:1",
             "B": "A5:1 C6:1 A5:.5 G5:.5 F5:1 | G5:1 B5:1 D6:1 B5:1 | G5:1.5 E5:.5 B4:2 | "
                  "C5:.5 E5:.5 A5:1 G5:1 E5:1 | F5:1 D5:.5 F5:.5 A5:1 F5:1 | G5:.5 A5:.5 B5:.5 C6:.5 D6:2 | "
                  "E6:1 C6:1 C#6:1 A5:1 | D6:1 A5:1 B5:1 G5:1"},
     leads={"l1": (59, 0, 102, .88), "l2": (65, 0, 98, .9), "l3": (11, 1, 72, .9)},
     form=F_STD, harm=65, bass="walk", bass_prog=33, comp="strum", comp_prog=0, pad=None,
     drums="pop", reverb=50)

song(sid="victory", title="Fanfarra da Vitoria", key="D maior", bpm=120, meter=(4, 4), loop=False,
     chords={"A": "D | G A | D | B7 Em | G | A | D | D"},
     melody={"A": "A4:.5 D5:.5 F#5:.5 A5:.5 D6:2 | B5:1 D6:1 C#6:1 E6:1 | D6:1.5 A5:.5 F#5:1 A5:1 | "
                  "D#6:1 B5:1 E6:1 G5:1 | G5:.5 B5:.5 D6:1 B5:.5 G5:.5 D6:1 | "
                  "C#6:.5 B5:.5 A5:.5 G5:.5 E5:1 C#6:1 | D6:2 A5:1 F#5:1 | D6:4"},
     leads={"l1": (56, -1, 108, .85), "l2": (61, -1, 100, .85), "l3": (9, 0, 80, .5)},
     form=[("A", "l1+l2+l3", True)], harm=60, bass="pump", bass_prog=58, bass_lo=31,
     comp="strum", comp_prog=48, pad=48, drums="fanfare", reverb=60, ending=("D", 6))

song(sid="defeat", title="Fica Pra Proxima", key="G menor", bpm=84, meter=(4, 4), swing=.1,
     chords={"A": "Gm | Cm | D7 | Gm | Eb | Cm | D | D7",
             "B": "Eb | Bb | Cm | D | Gm | Cm | D7 | Gm"},
     melody={"A": "D5:1 Bb4:1 G4:2 | Eb5:1 C5:1 G4:2 | F#4:1 A4:1 C5:1 Bb4:.5 A4:.5 | G4:3 r:1 | "
                  "G4:.5 Bb4:.5 Eb5:1 D5:1 C5:1 | Eb5:1.5 D5:.5 C5:1 G4:1 | A4:1 D5:1 F#5:1 E5:.5 D5:.5 | "
                  "C5:2 A4:1 r:1",
             "B": "Bb4:1 Eb5:1 G5:1.5 F5:.5 | F5:1.5 D5:.5 Bb4:2 | C5:.5 D5:.5 Eb5:1 G5:1 Eb5:1 | "
                  "D5:2 F#4:2 | G4:.5 A4:.5 Bb4:1 D5:1 G5:1 | G5:.5 F5:.5 Eb5:1 C5:1 Eb5:1 | "
                  "D5:.5 C5:.5 Bb4:.5 A4:.5 F#4:1 A4:1 | G4:3 r:1"},
     leads={"l1": (70, 0, 100, .85), "l2": (68, 0, 96, .9), "l3": (71, -1, 80, .9)},
     form=[("A", "l1", False), ("B", "l2+l3", True), ("A", "l1+l3", True), ("B", "l2", True)],
     harm=71, bass="oompah", bass_prog=58, bass_lo=31, comp="charleston",
     comp_prog=0, pad=None, drums="brush", reverb=55)

song(sid="campaign", title="A Jornada do Festival (Campanha)", key="Eb maior", bpm=112, meter=(4, 4),
     chords={"A": "Eb | Bb/D | Cm | Ab | Eb | Fm | Bb | Bb7",
             "B": "Ab | Eb/G | Fm | Bb | Cm | Ab | Fm Bb | Eb"},
     melody={"A": "Bb4:1 Eb5:1 G5:1.5 F5:.5 | F5:1 D5:1 Bb4:2 | C5:.5 D5:.5 Eb5:.5 G5:.5 C6:1.5 Bb5:.5 | "
                  "Ab5:1 G5:.5 F5:.5 Eb5:2 | G5:1 Bb5:1 Eb6:1.5 D6:.5 | C6:1 Ab5:1 F5:1 Ab5:1 | "
                  "G5:1 F5:.5 Eb5:.5 D5:1 F5:1 | Bb5:3 r:1",
             "B": "C6:1.5 Bb5:.5 Ab5:1 Eb5:1 | Bb5:1.5 G5:.5 Eb5:2 | Ab5:1 F5:.5 G5:.5 Ab5:1 C6:1 | "
                  "Bb5:2 F5:2 | G5:.5 Ab5:.5 Bb5:1 C6:1 G5:1 | Ab5:.5 Bb5:.5 C6:1 Eb6:1 C6:1 | "
                  "Ab5:1 C6:1 D6:1 F5:1 | Eb6:3 r:1"},
     leads={"l1": (60, -1, 104, .92), "l2": (48, 0, 98, .95), "l3": (73, 0, 84, .9)},
     form=F_LONG, harm=60, bass="pump", bass_prog=32, comp="arp8", comp_prog=46, pad=48,
     drums="march", reverb=65)

MAPS = ["porto", "floresta", "mercado", "vulcao", "aurora", "coral", "cidadela"]
for _m in MAPS:
    SONGS[_m + "_final"] = SONGS[_m].variant_final(_m + "_final")

ORDER = ["title", "menu", "char_select"] + MAPS + [m + "_final" for m in MAPS] + [
    "minigame_calmo", "minigame_tenso", "boss", "tension", "results", "victory", "defeat", "campaign"]


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------

def build(s: Song) -> dict:
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    reps = 2 if s.loop else 1
    tracks, total_beats = arrange(s, reps)
    mid = os.path.join(BUILD, s.id + ".mid")
    raw = os.path.join(BUILD, s.id + "_raw.wav")
    tmp = os.path.join(BUILD, s.id + "_norm.wav")
    write_midi(mid, tracks)
    render_midi(mid, raw)
    a = read_wav(raw)
    if s.loop:
        # O MIDI contem a forma 2x. O trecho [L, 2L) ja inclui a cauda de reverb da 1a passagem
        # no inicio, entao tocado em loop e continuo (sem clique nem "buraco").
        L = int(round(total_beats / reps * 60.0 / s.bpm * SR))
        if a.shape[0] < 2 * L:
            a = np.vstack([a, np.zeros((2 * L - a.shape[0], a.shape[1]))])
        seg = a[L:2 * L].copy()
    else:
        # one-shot: corta silencio final e aplica fade
        L = int(round(total_beats * 60.0 / s.bpm * SR)) + int(1.6 * SR)
        seg = a[:min(L, a.shape[0])].copy()
        fade = int(1.2 * SR)
        seg[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2
        seg[:64] *= np.linspace(0, 1, 64)[:, None]
    ogg = os.path.join(OUT_DIR, s.id + ".ogg")
    ceil = PEAK_CEIL
    for _ in range(4):
        out, lufs = loudness_normalize(seg, tmp, circular=s.loop, ceil=ceil)
        to_ogg(tmp, ogg)
        pk = decoded_peak(ogg)  # o Vorbis pode ultrapassar o pico do PCM
        if pk <= PEAK_CEIL * 1.06:
            break
        ceil *= PEAK_CEIL / pk
    gr_db = max(0.0, -20 * np.log10(max(_LAST_GAIN[0], 1e-9)))
    seg = out
    for f in (raw, tmp):
        os.remove(f)
    return {"id": s.id, "dur": seg.shape[0] / SR, "lufs": lufs, "peak_db": 20 * np.log10(max(pk, 1e-9)),
            "gr": gr_db, "bpm": s.bpm, "key": s.key + (" +1st" if s.intense else ""), "loop": s.loop}


def main(argv):
    ids = argv or ORDER
    print(f"{'id':18s} {'dur(s)':>7s} {'LUFS':>6s} {'pico dB':>7s} {'lim dB':>6s} {'bpm':>6s}  loop  tonalidade")
    for sid in ids:
        r = build(SONGS[sid])
        print(f"{r['id']:18s} {r['dur']:7.1f} {r['lufs']:6.1f} {r['peak_db']:7.1f} {r['gr']:6.1f} {r['bpm']:6.1f}  "
              f"{'sim' if r['loop'] else 'nao':4s}  {r['key']}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
