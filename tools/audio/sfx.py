#!/usr/bin/env python3
"""Festival dos Mundos - sintetizador de efeitos sonoros (SFX) original.

Tudo e gerado do zero com numpy (osciladores, envelopes ADSR, ruido filtrado,
pitch sweeps, FM simples, sinos inarmonicos). As fanfarras
usam pequenas partituras originais renderizadas com fluidsynth + FluidR3_GM
(MIT) via o gravador MIDI de compose.py.

Uso:  python3 tools/audio/sfx.py            (SFX + vozes)
      python3 tools/audio/sfx.py --no-voices
Saida: assets/audio/sfx/<id>.wav (44.1 kHz, 16-bit, mono)
       assets/audio/voice/*.wav  (gerado por voices.py)
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose as C  # noqa: E402

SR = 44100
OUT = os.path.join(C.ROOT, "assets", "audio", "sfx")
RNG = np.random.default_rng(20261201)

# Lista oficial (docs/BRIEF_EQUIPE.md)
SFX_IDS = """ui_move ui_confirm ui_cancel whoosh tick ding coin_gain coin_lose step jump dice_hit turn_start
shield crystal_appear fanfare_short fanfare_crystal shop_bell purchase space_blue space_red space_event
space_lucky thunder chest_open item_get portal magnet bell item_use duel drumroll countdown countdown_go
whistle results bonk bridge splash pop swoosh boing crash cheer buzzer correct wrong engine boost gear cook
paint row rope snow_hit laser explosion collect stomp robot chest_close flip slide train lava wind magic
bubble""".split()

# Sons discretos/frequentes ficam com pico mais baixo (dB FS); o resto em -1 dBFS.
PEAK_DB = {"ui_move": -6, "tick": -6, "step": -7, "gear": -4, "row": -4, "wind": -5, "engine": -4,
           "lava": -4, "flip": -5, "pop": -4, "ui_cancel": -3, "countdown": -3, "bubble": -4}

# ---------------------------------------------------------------------------
# Blocos basicos
# ---------------------------------------------------------------------------


def T(dur: float) -> np.ndarray:
    return np.arange(int(dur * SR)) / SR


def n_of(dur):
    return int(dur * SR)


def as_arr(x, n):
    return np.full(n, float(x)) if np.isscalar(x) else np.asarray(x, dtype=float)


def phase(freq, n):
    return 2 * np.pi * np.cumsum(as_arr(freq, n)) / SR


def osc(freq, dur, kind="sine", harmonics=8):
    n = n_of(dur)
    ph = phase(freq, n)
    if kind == "sine":
        return np.sin(ph)
    out = np.zeros(n)
    f = as_arr(freq, n)
    for k in range(1, harmonics + 1):
        if kind == "square" and k % 2 == 0:
            continue
        if kind == "tri" and k % 2 == 0:
            continue
        amp = {"saw": 1 / k, "square": 1 / k, "tri": (1 / k ** 2) * (-1) ** ((k - 1) // 2)}[kind]
        mask = (k * f) < SR * 0.45  # sem aliasing
        out += amp * np.sin(k * ph) * mask
    return out / (np.abs(out).max() + 1e-9)


def adsr(dur, a=.005, d=.05, s=.7, r=.1):
    n = n_of(dur)
    t = np.arange(n) / SR
    e = np.ones(n) * s
    e[t < a] = t[t < a] / max(a, 1e-6)
    m = (t >= a) & (t < a + d)
    e[m] = 1 - (1 - s) * (t[m] - a) / max(d, 1e-6)
    rs = dur - r
    m = t >= rs
    e[m] *= np.clip(1 - (t[m] - rs) / max(r, 1e-6), 0, 1)
    return e


def expdec(dur, tau, attack=.002):
    t = T(dur)
    e = np.exp(-t / tau)
    a = t < attack
    e[a] *= t[a] / attack
    return e


def noise(dur):
    return RNG.uniform(-1, 1, n_of(dur))


def fft_filter(x, lo=None, hi=None, slope=2):
    """Filtro estatico suave no dominio da frequencia."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-9
    g = np.ones_like(f)
    if lo:
        g *= 1 / np.sqrt(1 + (lo / f) ** (2 * slope))
    if hi:
        g *= 1 / np.sqrt(1 + (f / hi) ** (2 * slope))
    return np.fft.irfft(X * g, len(x))


def svf(x, fc, q=1.0, mode="bp"):
    """Filtro de variaveis de estado com corte variavel no tempo."""
    fc = as_arr(fc, len(x))
    F = 2 * np.sin(np.pi * np.clip(fc, 20, SR / 6) / SR)
    damp = 1.0 / q
    lp = bp = 0.0
    out = np.empty(len(x))
    for i in range(len(x)):
        hp = x[i] - lp - damp * bp
        bp += F[i] * hp
        lp += F[i] * bp
        out[i] = bp if mode == "bp" else lp if mode == "lp" else hp
    return out


def bell(freq, dur, tau=0.6, bright=1.0):
    """Sino/cristal: parciais inarmonicos com decaimentos diferentes."""
    t = T(dur)
    parts = [(1.0, 1.0, 1.0), (2.0, .5, .7), (2.76, .35 * bright, .5), (5.40, .22 * bright, .3),
             (8.93, .12 * bright, .18), (3.0, .15, .6)]
    out = np.zeros_like(t)
    for ratio, amp, tm in parts:
        f = freq * ratio
        if f > SR * .45:
            continue
        out += amp * np.sin(2 * np.pi * f * t + RNG.uniform(0, 6)) * np.exp(-t / (tau * tm))
    a = t < .002
    out[a] *= t[a] / .002
    return out


def fm(fc, fm_ratio, index, dur):
    n = n_of(dur)
    fcv = as_arr(fc, n)
    idx = as_arr(index, n)
    mod = np.sin(phase(fcv * fm_ratio, n)) * idx
    return np.sin(phase(fcv, n) + mod)


def glide(f0, f1, dur, curve="exp"):
    t = np.linspace(0, 1, n_of(dur))
    if curve == "exp":
        return f0 * (f1 / f0) ** t
    return f0 + (f1 - f0) * t


def mix(parts, dur=None):
    """parts: lista de (offset_s, sinal, ganho)"""
    end = max(int(o * SR) + len(s) for o, s, _ in parts)
    if dur:
        end = max(end, n_of(dur))
    out = np.zeros(end)
    for o, s, g in parts:
        i = int(o * SR)
        out[i:i + len(s)] += g * s
    return out


def echo(x, delay=.09, fb=.3, taps=4):
    out = np.concatenate([x, np.zeros(int(delay * SR * taps))])
    for k in range(1, taps + 1):
        i = int(delay * SR * k)
        out[i:i + len(x)] += x * fb ** k
    return out


def note_hz(name):
    return 440.0 * 2 ** ((C.note_num(name) - 69) / 12)


def finish(x, peak_db=-1.0, fade_in=.002, fade_out=.012):
    x = np.asarray(x, dtype=float)
    x = x - np.mean(x)
    # remove ganho DC residual lentamente (passa-altas suave em 20 Hz)
    x = fft_filter(x, lo=20, slope=1)
    # corta silencio final
    thr = 10 ** (-58 / 20) * (np.abs(x).max() + 1e-12)
    nz = np.nonzero(np.abs(x) > thr)[0]
    if len(nz):
        x = x[:nz[-1] + 1]
    fade_out = max(fade_out, min(.3, .12 * len(x) / SR))
    fi, fo = max(2, int(fade_in * SR)), max(2, int(fade_out * SR))
    x[:fi] *= np.linspace(0, 1, fi)
    x[-fo:] *= np.linspace(1, 0, fo)
    x = x / (np.abs(x).max() + 1e-12) * 10 ** (peak_db / 20)
    return x


# ---------------------------------------------------------------------------
# Fanfarras via fluidsynth (partituras originais curtas)
# ---------------------------------------------------------------------------


def fluid_render(name, bpm, parts, tail=2.0):
    """parts: lista de (programa, [(inicio_tempo, dur_tempos, 'C5', vel)]) ; prog None => bateria"""
    os.makedirs(C.BUILD, exist_ok=True)
    cond = C.MidiTrack(name)
    cond.tempo(0, bpm)
    tracks = [cond]
    end = 0
    ch = 0
    for prog, notes in parts:
        tr = C.MidiTrack()
        c = 9 if prog is None else ch
        if prog is not None:
            tr.program(0, c, prog)
            ch += 1
        tr.cc(0, c, 91, 60)
        for st, d, nm, v in notes:
            p = nm if isinstance(nm, int) else C.note_num(nm)
            tr.note(int(st * C.TPB), int(d * C.TPB), c, p, v)
            end = max(end, int((st + d) * C.TPB))
        tracks.append(tr)
    cond.ev.append((end + int(tail * bpm / 60 * C.TPB), 5, b"\xff\x01\x03end"))
    mid = os.path.join(C.BUILD, "sfx_" + name + ".mid")
    wav = os.path.join(C.BUILD, "sfx_" + name + ".wav")
    C.write_midi(mid, tracks)
    C.render_midi(mid, wav, gain=0.6)
    a = C.read_wav(wav).mean(axis=1)
    os.remove(wav)
    return a


def chord_notes(st, d, names, v):
    return [(st, d, n, v) for n in names]


# ---------------------------------------------------------------------------
# Receitas
# ---------------------------------------------------------------------------
R = {}


def sfx(fn):
    R[fn.__name__] = fn
    return fn


@sfx
def ui_move():
    s = osc(glide(1300, 1700, .05), .05, "tri", 5) * expdec(.05, .015)
    return s


@sfx
def ui_confirm():
    a = bell(note_hz("A5"), .18, .08) * .8
    b = bell(note_hz("E6"), .35, .14)
    return mix([(0, a, 1), (.065, b, 1)])


@sfx
def ui_cancel():
    a = osc(note_hz("E5"), .1, "tri", 7) * adsr(.1, .003, .03, .6, .04)
    b = osc(glide(note_hz("A4"), note_hz("G4"), .16), .16, "tri", 7) * adsr(.16, .003, .05, .5, .08)
    return fft_filter(mix([(0, a, .8), (.08, b, 1)]), hi=3000)


@sfx
def whoosh():
    d = .5
    t = np.linspace(0, 1, n_of(d))
    fc = 350 + 2200 * np.sin(np.pi * t) ** 1.5
    return svf(noise(d), fc, q=2.5) * np.sin(np.pi * t) ** 2


@sfx
def swoosh():
    d = .26
    t = np.linspace(0, 1, n_of(d))
    fc = 900 + 4500 * t
    return svf(noise(d), fc, q=3) * np.sin(np.pi * t) ** 1.5


@sfx
def tick():
    s = np.sin(2 * np.pi * 2400 * T(.03)) * expdec(.03, .004)
    k = fft_filter(noise(.012), lo=3000) * expdec(.012, .002)
    return mix([(0, s, 1), (0, k, .5)])


@sfx
def ding():
    return bell(note_hz("G6"), 1.0, .35) + .4 * bell(note_hz("G5"), 1.0, .5, .3)


@sfx
def coin_gain():
    notes = ["C6", "E6", "G6", "C7"]
    parts = [(i * .045, bell(note_hz(n), .45, .12 + .05 * i, .6), .9) for i, n in enumerate(notes)]
    sp = fft_filter(noise(.35), lo=6000) * expdec(.35, .08)
    sp *= np.sin(2 * np.pi * 15 * T(.35)) ** 4  # cintilar suave (sem cliques)
    parts.append((.12, sp, .15))
    return mix(parts)


@sfx
def coin_lose():
    notes = [("G5", 0), ("E5", .1), ("C5", .2)]
    parts = []
    for n, o in notes:
        f = note_hz(n)
        d = .2 if n != "C5" else .4
        s = osc(glide(f, f * .94, d), d, "tri", 7) * adsr(d, .004, .05, .5, .1)
        parts.append((o, s, 1))
    return fft_filter(mix(parts), hi=4000)


@sfx
def step():
    th = np.sin(phase(glide(140, 70, .07), n_of(.07))) * expdec(.07, .02)
    sc = fft_filter(noise(.05), lo=200, hi=1800) * expdec(.05, .012)
    return mix([(0, th, 1), (0, sc, .5)])


@sfx
def jump():
    d = .22
    f = glide(280, 820, d)
    s = np.sin(phase(f, n_of(d)) + 1.2 * np.sin(phase(f * 2, n_of(d)))) * adsr(d, .005, .05, .7, .1)
    return s


@sfx
def dice_hit():
    def clack(g):
        d = .09
        t = T(d)
        modes = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / tt) for f, a, tt in
                    [(930, 1, .03), (1720, .6, .02), (2650, .4, .012), (3900, .25, .008)])
        ns = fft_filter(noise(d), lo=1500, hi=6000) * np.exp(-t / .006)
        return g * (modes + .6 * ns)
    return mix([(0, clack(1), 1), (.075, clack(.55), 1), (.13, clack(.3), 1)])


@sfx
def turn_start():
    parts = [(i * .08, bell(note_hz(n), .9, .3, .7), 1) for i, n in enumerate(["G5", "C6", "E6"])]
    pad = sum(np.sin(2 * np.pi * note_hz(n) * T(.9)) for n in ["C5", "E5", "G5"]) * adsr(.9, .15, .2, .6, .4)
    parts.append((0.08, pad, .12))
    return mix(parts)


@sfx
def shield():
    d = .8
    t = T(d)
    f = glide(420, 840, d)
    s = fm(f, 1.5, 2.5 * np.exp(-t * 3) + .4, d) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * t))
    s2 = np.sin(phase(f * 1.502, n_of(d)))
    shim = fft_filter(noise(d), lo=5000) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t))
    return (s + .5 * s2 + .12 * shim) * adsr(d, .04, .2, .7, .35)


@sfx
def crystal_appear():
    d = 2.2
    parts = []
    for i, n in enumerate(["C6", "G6", "E6", "C7", "G7"]):
        parts.append((i * .07, bell(note_hz(n), d - i * .07, .7, 1.2), .7))
    sw = sum(np.sin(2 * np.pi * note_hz(n) * T(d)) for n in ["C4", "G4", "C5"]) * adsr(d, .35, .3, .6, 1.0)
    parts.append((0, sw, .25))
    sh = fft_filter(noise(d), lo=7000) * adsr(d, .2, .4, .3, 1.2)
    parts.append((0, sh, .08))
    return mix(parts)


@sfx
def fanfare_short():
    tr, br, gl = [], [], []
    for st, n in [(0, "G4"), (.25, "C5"), (.5, "E5")]:
        tr.append((st, .22, n, 100))
    tr.append((.75, 1.6, "G5", 112))
    br += chord_notes(.75, 1.6, ["C4", "E4", "G4", "C5"], 96)
    gl += [(.75, .5, "C6", 90), (1.0, .5, "E6", 80), (1.25, .8, "G6", 80)]
    dr = [(0, .2, 38, 70), (.25, .2, 38, 80), (.5, .2, 38, 90), (.75, 1, 49, 100), (.75, .5, 36, 110)]
    return fluid_render("fanfare_short", 140, [(56, tr), (61, br), (9, gl), (None, dr)], tail=1.2)


@sfx
def fanfare_crystal():
    tr, br, st, gl, dr = [], [], [], [], []
    run = ["Bb4", "Eb5", "G5", "Bb5"]
    for i, n in enumerate(run):
        tr.append((i * .25, .24, n, 96 + i * 4))
    tr += [(1.0, .5, "Ab5", 108), (1.5, .5, "Bb5", 110), (2.0, 3.0, "Eb6", 120)]
    br += chord_notes(1.0, .5, ["Ab3", "C4", "Eb4", "Ab4"], 96) + chord_notes(1.5, .5, ["Bb3", "D4", "F4", "Bb4"], 100)
    br += chord_notes(2.0, 3.0, ["Eb3", "G3", "Bb3", "Eb4", "G4"], 112)
    st += chord_notes(2.0, 3.0, ["Eb4", "G4", "Bb4", "Eb5"], 90)
    gl += [(2.0 + i * .125, .3, n, 92) for i, n in enumerate(["Eb6", "G6", "Bb6", "Eb7", "Bb6", "G6", "Eb6", "Bb5"])]
    dr += [(i * .125, .1, 38, 60 + i * 5) for i in range(16)] + [(2.0, 2, 49, 120), (2.0, 2, 57, 110), (2.0, 1, 36, 120)]
    dr += [(1.0, .2, 41, 100), (1.5, .2, 41, 110)]
    return fluid_render("fanfare_crystal", 132, [(56, tr), (61, br), (48, st), (9, gl), (None, dr)], tail=1.8)


@sfx
def results():
    tr, br, mb, dr = [], [], [], []
    seq = ["C5", "E5", "G5", "C6", "E6"]
    for i, n in enumerate(seq):
        mb.append((i * .25, .25, n, 100))
    tr += [(1.25, .25, "D6", 100), (1.5, 1.8, "C6", 112)]
    br += chord_notes(1.5, 1.8, ["C4", "E4", "G4", "C5"], 100) + chord_notes(1.25, .25, ["G3", "B3", "D4", "G4"], 90)
    dr += [(i * .25, .2, 76, 70 + 8 * i) for i in range(5)] + [(1.5, 1.5, 49, 110), (1.5, .5, 36, 110), (1.25, .2, 38, 100)]
    return fluid_render("results", 132, [(13, mb), (56, tr), (61, br), (None, dr)], tail=1.2)


@sfx
def shop_bell():
    a = bell(1250, 1.0, .28, .8) + .7 * bell(1580, 1.0, .25, .8)
    return mix([(0, a, 1), (.11, a, .6), (.2, a, .3)])


@sfx
def purchase():
    ch = fft_filter(noise(.08), lo=2000, hi=9000) * expdec(.08, .02)
    clk = np.sin(2 * np.pi * 1800 * T(.04)) * expdec(.04, .008)
    b = sum(bell(note_hz(n), .8, .25, .7) for n in ["E6", "G#6", "B6"])
    return mix([(0, clk, .7), (0.01, ch, .6), (.07, b, .5)])


@sfx
def space_blue():
    parts = [(i * .06, osc(note_hz(n), .22, "tri", 9) * adsr(.22, .003, .05, .5, .12), 1)
             for i, n in enumerate(["E5", "G#5", "B5", "E6"])]
    return mix(parts)


@sfx
def space_red():
    d = .55
    t = T(d)
    f = glide(note_hz("A4"), note_hz("D4"), d) * (1 + .03 * np.sin(2 * np.pi * 7 * t))
    s = osc(f, d, "square", 9) * adsr(d, .01, .1, .7, .2)
    return fft_filter(s, hi=1800)


@sfx
def space_event():
    d = .9
    t = T(d)
    a = fm(note_hz("C5") * (1 + .02 * np.sin(2 * np.pi * 6 * t)), 2.0, 1.5, d) * adsr(d, .01, .2, .5, .3)
    b = bell(note_hz("F#6"), .7, .25, .6)
    c = bell(note_hz("C#7"), .5, .2, .6)
    return mix([(0, a, .7), (.18, b, .6), (.32, c, .5)])


@sfx
def space_lucky():
    notes = ["C6", "D6", "E6", "G6", "A6", "C7", "D7", "E7"]
    parts = [(i * .045, bell(note_hz(n), .6, .15, .9), .7) for i, n in enumerate(notes)]
    sh = fft_filter(noise(.8), lo=6500) * adsr(.8, .05, .2, .4, .4)
    parts.append((.1, sh, .1))
    return mix(parts)


@sfx
def thunder():
    d = 3.0
    t = T(d)
    rum = fft_filter(noise(d), hi=180, slope=3)
    am = fft_filter(RNG.normal(0, 1, len(t)), hi=6, slope=2)
    am = 0.5 + np.abs(am) / (np.abs(am).max() + 1e-9)
    rum = rum * am * (np.exp(-t / 1.0) * np.clip(t / .05, 0, 1))
    crack = fft_filter(noise(.4), lo=600, hi=6000) * expdec(.4, .06)
    boom = np.sin(phase(glide(70, 35, 1.2), n_of(1.2))) * expdec(1.2, .35)
    rum2 = fft_filter(noise(d), lo=60, hi=600) * np.exp(-t / .7) * am
    return mix([(0, crack, .6), (.02, boom, .9), (0, rum / (np.abs(rum).max() + 1e-9), 1),
                (0.05, rum2 / (np.abs(rum2).max() + 1e-9), .35)])


@sfx
def chest_open():
    d = .45
    t = T(d)
    f = 240 + 80 * np.sin(2 * np.pi * 3 * t) + 120 * t
    creak = svf(osc(f, d, "saw", 30) * (0.6 + 0.4 * (np.sin(2 * np.pi * 37 * t) > 0)), 900 + 600 * t, q=4)
    creak *= adsr(d, .03, .1, .8, .1)
    sp = [(0.4 + i * .06, bell(note_hz(n), .9, .25, 1.0), .5) for i, n in enumerate(["E6", "A6", "C#7", "E7"])]
    return mix([(0, creak, .8)] + sp)


@sfx
def chest_close():
    d = .25
    t = T(d)
    knock = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / tt) for f, a, tt in [(160, 1, .06), (420, .5, .03), (980, .3, .015)])
    lat = fft_filter(noise(.03), lo=2500) * expdec(.03, .005)
    clk = np.sin(2 * np.pi * 2200 * T(.03)) * expdec(.03, .006)
    return mix([(0, knock, 1), (0, fft_filter(noise(d), hi=800) * np.exp(-t / .03), .5), (.12, lat, .5), (.12, clk, .4)])


@sfx
def item_get():
    notes = ["G5", "C6", "E6", "G6"]
    parts = [(i * .07, osc(note_hz(n), .3, "tri", 9) * adsr(.3, .003, .05, .6, .15), .6) for i, n in enumerate(notes)]
    chord = sum(bell(note_hz(n), 1.1, .4, .8) for n in ["C6", "E6", "G6", "C7"])
    parts.append((.3, chord, .35))
    parts.append((.3, fft_filter(noise(.8), lo=6000) * adsr(.8, .02, .2, .3, .5), .08))
    return mix(parts)


@sfx
def portal():
    d = 1.4
    t = T(d)
    f = glide(180, 900, d)
    s = fm(f, 0.5, 3 * (1 - t / d) + .5, d) * (0.6 + 0.4 * np.sin(2 * np.pi * (4 + 10 * t) * t))
    sw = svf(noise(d), 300 + 3000 * (t / d) ** 2, q=5)
    return (s * .7 + sw * .5) * adsr(d, .15, .2, .8, .4)


@sfx
def magnet():
    d = .8
    t = T(d)
    f = 110 * (1 + .25 * t / d)
    s = osc(f, d, "saw", 20) * (0.6 + 0.4 * np.sin(2 * np.pi * (8 + 18 * t) * t))
    s = fft_filter(s, hi=1500)
    s2 = np.sin(phase(f * 4.01, n_of(d))) * .3
    return (s + s2) * adsr(d, .05, .1, .8, .25)


@sfx
def bell_():
    b = bell(note_hz("A5"), 2.0, .7, .9) + .5 * bell(note_hz("A4"), 2.0, .9, .4)
    return b


R["bell"] = R.pop("bell_")


@sfx
def item_use():
    d = .3
    up = np.sin(phase(glide(400, 1600, d), n_of(d))) * adsr(d, .005, .05, .7, .1)
    sp = [(.18 + i * .04, bell(note_hz(n), .4, .1, 1), .4) for i, n in enumerate(["A6", "E7", "A7"])]
    pop = np.sin(phase(glide(300, 900, .04), n_of(.04))) * expdec(.04, .01)
    return mix([(0, pop, .6), (0.02, up, .6)] + sp)


@sfx
def duel():
    def hit(d, notes, g):
        t = T(d)
        s = sum(osc(note_hz(n), d, "saw", 25) for n in notes)
        s = fft_filter(s, hi=2500) * np.exp(-t / .25)
        k = np.sin(phase(glide(120, 45, d), n_of(d))) * np.exp(-t / .2)
        nz = fft_filter(noise(d), lo=200, hi=5000) * np.exp(-t / .05)
        return g * (s * .5 + k + nz * .5)
    gong_t = T(2.0)
    gong = sum(a * np.sin(2 * np.pi * f * gong_t) * np.exp(-gong_t / tt) for f, a, tt in
               [(110, 1, 1.0), (163, .6, .8), (237, .5, .6), (311, .35, .5), (452, .25, .4)])
    rise = np.sin(phase(glide(220, 440, .5), n_of(.5))) * adsr(.5, .3, .1, .8, .05)
    return mix([(0, hit(.5, ["D3", "A3", "D4", "F4"], .8), 1), (.28, hit(1.0, ["D3", "A3", "D4", "F4"], 1), 1),
                (.28, gong, .4), (.75, rise, 0)])


@sfx
def drumroll():
    d = 2.0
    out = np.zeros(n_of(d + 1.2))
    rate = 26
    k = 0
    tt = 0.0
    while tt < d:
        g = 0.25 + 0.75 * (tt / d) ** 1.5
        hitd = .06
        h = fft_filter(noise(hitd), lo=300, hi=7000) * expdec(hitd, .015)
        body = np.sin(2 * np.pi * 190 * T(hitd)) * expdec(hitd, .02) * .5
        i = int(tt * SR)
        out[i:i + len(h)] += g * (h + body) * (1.0 if k % 2 == 0 else .82)
        tt += 1 / rate + RNG.uniform(-.002, .002)
        k += 1
    # golpe final + prato
    i = int(d * SR)
    t = T(1.2)
    crash = fft_filter(noise(1.2), lo=3000) * np.exp(-t / .45)
    kick = np.sin(phase(glide(110, 50, .3), n_of(.3))) * expdec(.3, .1)
    out[i:i + len(crash)] += crash * .8
    out[i:i + len(kick)] += kick * 1.2
    return out


@sfx
def countdown():
    d = .2
    s = (np.sin(2 * np.pi * 880 * T(d)) + .3 * np.sin(2 * np.pi * 1760 * T(d))) * adsr(d, .003, .04, .7, .08)
    return s


@sfx
def countdown_go():
    d = .65
    t = T(d)
    s = sum(a * osc(f, d, "tri", 9) for f, a in [(1760, 1), (1318.5, .6), (880, .6), (2637, .25)])
    return s * adsr(d, .004, .1, .7, .3) * (1 + .1 * np.sin(2 * np.pi * 12 * t))


@sfx
def whistle():
    d = .75
    t = T(d)
    f = 2900 * (1 + .025 * np.sign(np.sin(2 * np.pi * 32 * t)) * .8) * (1 + .01 * np.sin(2 * np.pi * 5 * t))
    tone = np.sin(phase(f, n_of(d)))
    br = svf(noise(d), np.full(n_of(d), 2900.0), q=8)
    return (tone + .25 * br / (np.abs(br).max() + 1e-9)) * adsr(d, .02, .05, .9, .08)


@sfx
def bonk():
    d = .35
    t = T(d)
    s = np.sin(phase(glide(420, 170, d), n_of(d))) * np.exp(-t / .1)
    w = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / tt) for f, a, tt in [(780, .5, .03), (1460, .3, .015)])
    return s + w


@sfx
def bridge():
    d = .9
    t = T(d)
    f = 150 + 60 * np.sin(2 * np.pi * 1.7 * t)
    creak = svf(osc(f, d, "saw", 30) * (0.5 + 0.5 * (np.sin(2 * np.pi * 23 * t) > 0)), 700, q=5) * adsr(d, .05, .2, .7, .2)
    th = T(.4)
    thud = np.sin(phase(glide(110, 55, .4), n_of(.4))) * np.exp(-th / .12) + fft_filter(noise(.4), hi=500) * np.exp(-th / .05)
    return mix([(0, creak, .6), (.8, thud, 1)])


@sfx
def splash():
    d = .9
    t = T(d)
    body = svf(noise(d), 2500 * np.exp(-t * 3) + 400, q=1.2) * np.exp(-t / .2)
    parts = [(0, body, 1)]
    for _ in range(10):
        dd = RNG.uniform(.03, .07)
        f0 = RNG.uniform(600, 1500)
        dr = np.sin(phase(glide(f0, f0 * 2.2, dd), n_of(dd))) * expdec(dd, dd / 3)
        parts.append((RNG.uniform(.05, .6), dr, RNG.uniform(.2, .4)))
    return mix(parts)


@sfx
def pop():
    d = .06
    s = np.sin(phase(glide(380, 1300, d), n_of(d))) * expdec(d, .018)
    c = fft_filter(noise(.006), lo=2000) * expdec(.006, .001)
    return mix([(0, c, .4), (0, s, 1)])


@sfx
def boing():
    d = .7
    t = T(d)
    f = (170 + 260 * t / d) * (1 + .18 * np.sin(2 * np.pi * 13 * t) * np.exp(-t * 3))
    s = np.sin(phase(f, n_of(d)) + .8 * np.sin(phase(f * 2, n_of(d))))
    return s * adsr(d, .005, .1, .7, .3) * np.exp(-t * 1.5)


@sfx
def crash():
    d = 1.1
    t = T(d)
    imp = fft_filter(noise(d), lo=150, hi=6000) * np.exp(-t / .12)
    metal = sum(a * np.sin(2 * np.pi * f * t + RNG.uniform(0, 6)) * np.exp(-t / tt)
                for f, a, tt in [(523, .5, .4), (781, .4, .35), (1290, .35, .3), (2117, .25, .25), (3411, .2, .2)])
    thud = np.sin(phase(glide(100, 45, d), n_of(d))) * np.exp(-t / .15)
    parts = [(0, imp, 1), (0, metal, .5), (0, thud, .9)]
    for _ in range(9):
        dd = .03
        parts.append((RNG.uniform(.1, .7), fft_filter(noise(dd), lo=1500, hi=7000) * expdec(dd, .006), RNG.uniform(.2, .45)))
    return mix(parts)


@sfx
def cheer():
    import voices as V
    d = 2.2
    out = np.zeros(n_of(d + .5))
    for k in range(26):
        f0 = RNG.uniform(180, 520)
        syl = [("y", "e", .12), ("", "a", RNG.uniform(.4, .8))] if k % 3 else [("w", "o", .1), ("h", "u", RNG.uniform(.4, .7))]
        v = V.render_syllables(syl, f0, contour="up", size=RNG.uniform(1.0, 1.4), seed=k, breath=.15)
        st = RNG.uniform(0, .5)
        i = int(st * SR)
        out[i:i + len(v)] += v * RNG.uniform(.4, 1.0)
    # palmas
    for _ in range(70):
        st = RNG.uniform(.1, d)
        c = fft_filter(noise(.03), lo=800, hi=5000) * expdec(.03, .006)
        i = int(st * SR)
        out[i:i + len(c)] += c * RNG.uniform(.2, .5)
    t = np.arange(len(out)) / SR
    return out * np.clip(t / .15, 0, 1) * np.clip((d + .4 - t) / .8, 0, 1)


@sfx
def buzzer():
    d = .6
    s = osc(150, d, "square", 25) + osc(156, d, "saw", 25)
    return fft_filter(s, hi=2200) * adsr(d, .01, .05, .9, .06)


@sfx
def correct():
    a = bell(note_hz("E6"), .4, .15, .6)
    b = bell(note_hz("B6"), .8, .3, .6)
    ta = osc(note_hz("E5"), .12, "tri", 9) * adsr(.12, .003, .03, .6, .05)
    tb = osc(note_hz("B5"), .3, "tri", 9) * adsr(.3, .003, .05, .6, .15)
    return mix([(0, a, .7), (0, ta, .5), (.1, b, .7), (.1, tb, .5)])


@sfx
def wrong():
    parts = []
    for i, (n, d) in enumerate([("D#4", .2), ("D4", .45)]):
        f = note_hz(n)
        tt = T(d)
        s = osc(f * (1 + .015 * np.sin(2 * np.pi * 8 * tt)), d, "square", 15) * adsr(d, .01, .05, .8, .12)
        parts.append((i * .22, fft_filter(s, hi=1600), 1))
    return mix(parts)


@sfx
def engine():
    d = 1.3
    t = T(d)
    rate = 18 + 6 * t / d
    pulses = (np.sin(phase(rate, n_of(d))) > .2).astype(float)
    pulses = fft_filter(pulses, hi=60)
    body = fft_filter(osc(rate * 4, d, "saw", 30) + .6 * noise(d), hi=900)
    return body * (0.25 + pulses) * adsr(d, .08, .1, .9, .25)


@sfx
def boost():
    d = .8
    t = T(d)
    f = glide(180, 1300, d)
    s = osc(f, d, "saw", 18)
    s = svf(s, f * 2.5, q=2, mode="lp")
    w = svf(noise(d), 600 + 4000 * t / d, q=2)
    return (s * .7 + w * .6) * adsr(d, .02, .1, .9, .25)


@sfx
def gear():
    parts = []
    tt = 0.0
    for k in range(9):
        d = .045
        t = T(d)
        c = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / ta) for f, a, ta in [(2100, 1, .006), (3300, .6, .004), (1200, .4, .01)])
        parts.append((tt, c + .3 * fft_filter(noise(d), lo=2500) * np.exp(-t / .004), .5 + .5 * (k % 2)))
        tt += .085 - k * .004
    ring = bell(1400, .5, .1, .5)
    parts.append((tt, ring, .3))
    return mix(parts)


@sfx
def cook():
    d = 1.3
    t = T(d)
    siz = fft_filter(noise(d), lo=3500, hi=11000)
    am = fft_filter(RNG.normal(0, 1, n_of(d)), hi=40)
    siz *= 0.4 + np.abs(am) / (np.abs(am).max() + 1e-9)
    parts = [(0, siz * adsr(d, .08, .1, .9, .3), 1)]
    for _ in range(14):
        dd = .012
        parts.append((RNG.uniform(0, d - .05), fft_filter(noise(dd), lo=1500) * expdec(dd, .002), RNG.uniform(.4, .9)))
    return mix(parts)


@sfx
def paint():
    d = .4
    t = T(d)
    sq = svf(noise(d), 1500 * np.exp(-t * 6) + 250, q=3) * np.exp(-t / .1)
    blip = np.sin(phase(glide(500, 250, .12), n_of(.12))) * expdec(.12, .04)
    brush = fft_filter(noise(.25), lo=1500, hi=6000) * np.sin(np.pi * np.linspace(0, 1, n_of(.25)))
    return mix([(0, sq, 1), (0, blip, .5), (.1, brush, .25)])


@sfx
def row():
    d = .7
    t = T(d)
    sw = svf(noise(d), 300 + 600 * np.sin(np.pi * t / d), q=2) * np.sin(np.pi * t / d) ** 2
    parts = [(0, sw, .8)]
    for _ in range(5):
        dd = .05
        f0 = RNG.uniform(500, 1000)
        parts.append((RNG.uniform(.25, .55), np.sin(phase(glide(f0, f0 * 1.8, dd), n_of(dd))) * expdec(dd, .015), .3))
    return mix(parts)


@sfx
def rope():
    d = .6
    t = T(d)
    f = glide(500, 900, d) * (1 + .03 * np.sin(2 * np.pi * 17 * t))
    sq = fm(f, 1.0, 1.2, d) * adsr(d, .05, .1, .6, .2)
    fib = svf(noise(d), 1800, q=3) * (0.5 + 0.5 * np.sin(2 * np.pi * 40 * t) ** 2)
    return sq * .5 + fib * .6 * adsr(d, .02, .1, .8, .2)


@sfx
def snow_hit():
    d = .3
    t = T(d)
    poof = fft_filter(noise(d), lo=200, hi=2500) * np.exp(-t / .06)
    grains = fft_filter(noise(d) * (RNG.random(n_of(d)) > .985), lo=2000, hi=8000) * np.exp(-t / .1)
    thud = np.sin(phase(glide(200, 90, .12), n_of(.12))) * expdec(.12, .04)
    return mix([(0, poof, 1), (0, grains, 1.5), (0, thud, .5)])


@sfx
def laser():
    d = .3
    t = T(d)
    f = glide(1900, 260, d)
    return fm(f, 0.5, 2.0, d) * np.exp(-t / .12)


@sfx
def explosion():
    d = 1.8
    t = T(d)
    boom = np.sin(phase(glide(90, 32, d), n_of(d))) * np.exp(-t / .35)
    body = fft_filter(noise(d), hi=900, slope=2) * np.exp(-t / .5)
    body /= np.abs(body).max() + 1e-9
    burst = fft_filter(noise(.3), lo=500, hi=8000) * expdec(.3, .05)
    parts = [(0, boom, 1), (0, body, .8), (0, burst, .6)]
    for _ in range(14):
        dd = .02
        parts.append((RNG.uniform(.05, 1.0), fft_filter(noise(dd), lo=1200) * expdec(dd, .004), RNG.uniform(.1, .35)))
    return mix(parts)


@sfx
def collect():
    notes = ["A5", "C#6", "E6", "A6"]
    parts = [(i * .035, np.sin(2 * np.pi * note_hz(n) * T(.12)) * expdec(.12, .05), .7) for i, n in enumerate(notes)]
    parts.append((.14, bell(note_hz("E7"), .4, .12, .5), .4))
    return mix(parts)


@sfx
def stomp():
    d = .4
    t = T(d)
    th = np.sin(phase(glide(95, 42, d), n_of(d))) * np.exp(-t / .1)
    dust = fft_filter(noise(d), hi=1200) * np.exp(-t / .04)
    return th + .5 * dust


@sfx
def robot():
    parts = []
    tt = 0.0
    for k, n in enumerate(["C6", "G5", "E6", "A5", "D6"]):
        d = RNG.choice([.06, .09, .12])
        f = note_hz(n)
        t = T(d)
        s = osc(f, d, "square", 11) * np.sin(2 * np.pi * 70 * t) * adsr(d, .003, .01, .8, .02)
        parts.append((tt, s, .8))
        tt += d + .03
    return fft_filter(mix(parts), hi=5000)


@sfx
def flip():
    d = .14
    t = T(d)
    sw = svf(noise(d), 2500 + 3000 * t / d, q=2) * np.sin(np.pi * t / d)
    clk = fft_filter(noise(.01), lo=2000) * expdec(.01, .002)
    return mix([(0, sw, 1), (.12, clk, .7)])


@sfx
def slide():
    d = .6
    t = T(d)
    f = glide(1250, 380, d) * (1 + .01 * np.sin(2 * np.pi * 6 * t))
    s = np.sin(phase(f, n_of(d))) + .15 * np.sin(phase(f * 2, n_of(d)))
    air = svf(noise(d), f, q=6) * .3
    return (s + air) * adsr(d, .02, .1, .9, .1)


@sfx
def train():
    def toot(d):
        t = T(d)
        s = sum(np.sin(2 * np.pi * f * t) for f in (note_hz("A5"), note_hz("C#6"), note_hz("E6")))
        ns = svf(noise(d), np.full(n_of(d), 1100.0), q=4) * .4
        return (s / 3 + ns) * adsr(d, .04, .05, .9, .1)
    parts = [(0, toot(.28), 1), (.35, toot(.55), 1)]
    for k in range(6):
        dd = .1
        ch = fft_filter(noise(dd), lo=300, hi=3000) * expdec(dd, .03)
        parts.append((.2 + k * .18, ch, .25 + .1 * (k % 2)))
    return mix(parts)


@sfx
def lava():
    d = 1.6
    t = T(d)
    rum = fft_filter(noise(d), hi=200) * adsr(d, .2, .2, .8, .5)
    rum /= np.abs(rum).max() + 1e-9
    parts = [(0, rum, .5)]
    for _ in range(9):
        dd = RNG.uniform(.08, .16)
        f0 = RNG.uniform(70, 140)
        b = np.sin(phase(glide(f0, f0 * 2.6, dd), n_of(dd))) * np.sin(np.pi * np.linspace(0, 1, n_of(dd)))
        parts.append((RNG.uniform(0, d - .2), b, RNG.uniform(.5, 1)))
    return mix(parts)


@sfx
def wind():
    d = 2.2
    t = T(d)
    fc = 500 + 400 * np.sin(2 * np.pi * .7 * t) + 250 * np.sin(2 * np.pi * 1.9 * t + 1)
    w = svf(noise(d), fc, q=6)
    return w * np.sin(np.pi * t / d) ** 1.5


@sfx
def magic():
    notes = ["E6", "G#6", "B6", "D#7", "F#7"]
    parts = [(i * .06, np.sin(2 * np.pi * note_hz(n) * T(.5)) * expdec(.5, .15), .5) for i, n in enumerate(notes)]
    d = .9
    gl = fft_filter(noise(d) * (RNG.random(n_of(d)) > .97), lo=6000) * adsr(d, .1, .2, .6, .4)
    parts.append((0, gl, 1.2))
    parts.append((0, fm(glide(600, 1400, .5), 2.01, 1.0, .5) * adsr(.5, .05, .1, .5, .3), .25))
    return mix(parts)


@sfx
def bubble():
    parts = []
    for k in range(6):
        dd = RNG.uniform(.04, .08)
        f0 = RNG.uniform(320, 700)
        b = np.sin(phase(glide(f0, f0 * 2.4, dd), n_of(dd))) * np.sin(np.pi * np.linspace(0, 1, n_of(dd)))
        parts.append((k * .07 + RNG.uniform(0, .03), b, RNG.uniform(.5, 1)))
    return mix(parts)


# ---------------------------------------------------------------------------


def main(argv):
    os.makedirs(OUT, exist_ok=True)
    missing = [i for i in SFX_IDS if i not in R]
    if missing:
        raise SystemExit("receitas faltando: %s" % missing)
    ids = [a for a in argv if not a.startswith("--")] or SFX_IDS
    print(f"{'sfx':16s} {'dur(s)':>6s} {'pico dB':>7s}")
    global RNG
    for sid in ids:
        # semente por id: regenerar um so som da o mesmo resultado que gerar todos
        RNG = np.random.default_rng(20261201 + sum(ord(c) * (i + 1) for i, c in enumerate(sid)))
        x = finish(R[sid](), PEAK_DB.get(sid, -1.0))
        C.write_wav(os.path.join(OUT, sid + ".wav"), x)
        print(f"{sid:16s} {len(x) / SR:6.2f} {20 * np.log10(np.abs(x).max()):7.1f}", flush=True)
    if "--no-voices" not in argv and not [a for a in argv if not a.startswith("--")]:
        import voices
        voices.main()


if __name__ == "__main__":
    main(sys.argv[1:])
