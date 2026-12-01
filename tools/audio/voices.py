#!/usr/bin/env python3
"""Festival dos Mundos - vozes estilizadas (gibberish) sintetizadas.

Sintese aditiva por formantes: um trem de harmonicos com f0 variavel e
envelope espectral de 3 formantes (vogais a/e/i/o/u), mais consoantes
de ruido (s, h, plosivas) e nasais/glides. Nenhuma palavra real: as silabas
sao escolhidas de um inventario por personagem com semente fixa.

Saida: assets/audio/voice/<personagem>_<tipo>.wav e generic_<tipo>.wav
       tipos: alegria, frustracao, vitoria, fala
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose as C  # noqa: E402

SR = 44100
OUT = os.path.join(C.ROOT, "assets", "audio", "voice")
KINDS = ["alegria", "frustracao", "vitoria", "fala"]

VOWELS = {"a": (800, 1250, 2600), "e": (480, 1900, 2600), "i": (300, 2300, 3050),
          "o": (500, 860, 2450), "u": (340, 740, 2350), "ae": (680, 1650, 2550)}
BW = (90, 120, 170)
GLIDES = {"l": (360, 1150, 2500), "w": (300, 650, 2300), "y": (280, 2250, 3000), "m": (260, 1000, 2300),
          "n": (260, 1500, 2500), "r": (420, 1300, 1700)}
VOICED = set("bdgmnlwyrz")
UNVOICED = set("ptkshf")


def _smooth(x, ms):
    n = max(1, int(ms / 1000 * SR))
    k = np.hanning(n * 2 + 1)
    k /= k.sum()
    pad = np.concatenate([np.full(n, x[0]), x, np.full(n, x[-1])])
    return np.convolve(pad, k, mode="same")[n:-n]


def _noise(n, rng):
    return rng.uniform(-1, 1, n)


def _band(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-9
    g = 1 / np.sqrt(1 + (lo / f) ** 4) / np.sqrt(1 + (f / hi) ** 4)
    return np.fft.irfft(X * g, len(x))


def render_syllables(syls, f0, contour="flat", size=1.2, seed=0, breath=0.06, vib=(5.5, 0.015),
                     robot=False, tilt=0.75, pitch_steps=None, glide_end=1.0, amp_shape=None):
    """syls: lista de (consoante, vogal, duracao_s). contour: 'up','down','flat','question' ou lista
    de multiplicadores de f0 por silaba."""
    rng = np.random.default_rng(seed)
    ns = len(syls)
    if isinstance(contour, str):
        x = np.linspace(0, 1, ns)
        mult = {"up": 1 + 0.35 * x, "down": 1.12 - 0.35 * x, "flat": 1 + 0.06 * np.sin(np.arange(ns) * 2.1),
                "question": 1 + 0.05 * np.sin(np.arange(ns) * 1.7) + 0.3 * (x == 1)}[contour]
    else:
        mult = np.asarray(contour, dtype=float)
    total = sum(d for _, _, d in syls) + 0.12
    n = int(total * SR)
    f0t = np.full(n, f0 * mult[0])
    F = np.zeros((3, n))
    amp = np.zeros(n)
    noise_amp = np.zeros(n)
    noise_kind = []  # (ini, fim, lo, hi, ganho)
    pos = 0
    prev_v = VOWELS[syls[0][1]]
    for i, (cons, vow, dur) in enumerate(syls):
        ln = int(dur * SR)
        cl = 0
        V = np.array(VOWELS[vow]) * size
        if cons:
            cl = int(min(.07, dur * .35) * SR) if cons not in ("p","t","k","b","d","g") else int(.018 * SR)
        ce = pos + cl
        end = pos + ln
        # formantes
        if cons in GLIDES:
            F[:, pos:ce] = (np.array(GLIDES[cons]) * size)[:, None]
        else:
            F[:, pos:ce] = V[:, None]
        F[:, ce:end] = V[:, None]
        # f0 da silaba (leve glissando interno)
        m = mult[i]
        g = np.linspace(1.0, glide_end if i == ns - 1 else 1.02, end - pos)
        f0t[pos:end] = f0 * m * g
        # amplitudes
        if cons in VOICED:
            amp[pos:ce] = 0.35 if cons in ("m","n","l","w","y","r") else 0.15
        elif cons in UNVOICED:
            amp[pos:ce] = 0.0
        vl = end - ce
        env = np.ones(vl)
        a = min(vl, int(.015 * SR))
        r = min(vl - a, int(.05 * SR))
        env[:a] = np.linspace(0.3, 1, a)
        if r > 0:
            env[-r:] = np.linspace(1, 0.05, r)
        if amp_shape is not None:
            env *= amp_shape[i]
        amp[ce:end] = env
        # consoantes de ruido
        if cons in ("s", "z", "f"):
            noise_kind.append((pos, ce, 4200 * size ** .5, 11000, .5 if cons != "f" else .25))
        elif cons == "h":
            noise_kind.append((pos, ce, 500, 3500, .35))
        elif cons in ("p", "t", "k"):
            lo = {"p": 600, "t": 2500, "k": 1400}[cons]
            noise_kind.append((pos, ce, lo, lo * 3, .7))
        elif cons in ("b", "d", "g"):
            lo = {"b": 400, "d": 2000, "g": 1100}[cons]
            noise_kind.append((pos, ce, lo, lo * 3, .3))
        pos = end
        prev_v = V
    F[:, pos:] = np.array(prev_v)[:, None]
    f0t[pos:] = f0t[pos - 1]
    # suaviza trajetorias
    for j in range(3):
        F[j] = _smooth(F[j], 22)
    f0t = _smooth(f0t, 30)
    if pitch_steps:  # robo: f0 em degraus
        f0t = np.round(np.log2(f0t / f0) * pitch_steps) / pitch_steps
        f0t = f0 * 2 ** f0t
    t = np.arange(n) / SR
    # vibrato crescendo em silabas longas
    vr, vd = vib
    f0t = f0t * (1 + vd * np.sin(2 * np.pi * vr * t) * np.clip(t / .25, 0, 1))
    if not robot:
        f0t *= 1 + 0.004 * _smooth(rng.normal(0, 1, n), 15)  # jitter
    amp = _smooth(amp, 6)
    # sintese aditiva
    ph = 2 * np.pi * np.cumsum(f0t) / SR
    out = np.zeros(n)
    kmax = int(7000 / f0t.min())
    gains = (1.0, 0.55, 0.3)
    for k in range(1, kmax + 1):
        fk = k * f0t
        a = np.zeros(n)
        for j in range(3):
            a += gains[j] / np.sqrt(1 + ((fk - F[j]) / (BW[j] * (1 + .3 * j) / 2)) ** 2)
        a *= k ** -tilt
        a *= fk < 9000
        out += a * np.sin(k * ph + (rng.uniform(0, 6) if robot else 0))
    out *= amp
    # respiracao
    if breath:
        out += breath * _band(_noise(n, rng), 600, 4000) * amp * np.abs(out).max()
    for (a0, a1, lo, hi, g) in noise_kind:
        if a1 > a0:
            seg = _band(_noise(a1 - a0 + 200, rng), lo, hi)[100:-100]
            w = np.hanning(a1 - a0)
            out[a0:a1] += g * seg * w * np.abs(out).max()
    if robot:
        out *= 0.65 + 0.35 * np.sign(np.sin(2 * np.pi * 55 * t))  # modulacao em anel
        out = np.round(out / (np.abs(out).max() + 1e-9) * 24) / 24  # bitcrush leve
        out = _band(out, 80, 7000)
    return out


# Perfis (f0 em Hz, tamanho do trato -> fator de formantes)
PROFILES = {
    "pipa": dict(f0=340, size=1.32, speed=.95, cons="ptklyw", vow="aieo", vib=(6, .02)),
    "brasa": dict(f0=235, size=1.15, speed=1.0, cons="bdmrh", vow="aoe", vib=(5, .015), tilt=.7),
    "lume": dict(f0=440, size=1.5, speed=.78, cons="tkzpi", vow="iea", vib=(7, .02)),
    "nina": dict(f0=375, size=1.4, speed=.9, cons="bwlm", vow="oua", vib=(7.5, .035)),
    "tubo": dict(f0=190, size=1.05, speed=1.0, cons="bdtk", vow="oae", vib=(0, 0), robot=True, tilt=.35,
                 pitch_steps=4),
    "quartzo": dict(f0=140, size=.95, speed=1.25, cons="mnhw", vow="ou", vib=(4.5, .012), breath=.3, tilt=.95,
                    soft=True),
    "bento": dict(f0=290, size=1.25, speed=.9, cons="pbdk", vow="aeo", vib=(5.5, .015)),
    "salvia": dict(f0=225, size=1.1, speed=1.15, cons="hwmls", vow="oue", vib=(5, .025), breath=.12),
    "confete": dict(f0=310, size=1.2, speed=.85, cons="tdlry", vow="aeio", vib=(6.5, .03), range=1.6),
    "barao": dict(f0=92, size=.85, speed=1.35, cons="bmrhg", vow="aou", vib=(4.8, .04), tilt=.85, echo=True,
                  range=1.4),
    "generic": dict(f0=260, size=1.2, speed=1.0, cons="bdlmt", vow="aeo", vib=(5.5, .015)),
}


def _syls(p, count, rng, durs):
    cons = list(p["cons"].replace("i", "")) + [""]
    vow = list(p["vow"])
    return [(str(rng.choice(cons)), str(rng.choice(vow)), d * p["speed"]) for d in durs[:count]]


def make(char: str, kind: str) -> np.ndarray:
    p = PROFILES[char]
    seed = sum(map(ord, char + kind)) * 7
    rng = np.random.default_rng(seed)
    rngv = p.get("range", 1.0)
    kw = dict(size=p["size"], seed=seed, vib=p["vib"], robot=p.get("robot", False), tilt=p.get("tilt", .75),
              breath=p.get("breath", .06), pitch_steps=p.get("pitch_steps"))
    f0 = p["f0"]
    if char == "barao" and kind == "vitoria":
        # risada teatral descendente: "mua-ha-ha-ha-haaa"
        syls = [("m", "u", .16), ("", "a", .2), ("h", "a", .17), ("h", "a", .17), ("h", "a", .17), ("h", "a", .5)]
        contour = [1.0, 1.5, 1.45, 1.35, 1.25, 1.05]
        x = render_syllables(syls, f0, contour=contour, glide_end=.85, **kw)
    elif kind == "alegria":
        syls = _syls(p, 3, rng, [.11, .12, .32])
        syls[-1] = (syls[-1][0], "i" if "i" in p["vow"] else syls[-1][1], syls[-1][2])
        contour = [1.0, 1 + .15 * rngv, 1 + .38 * rngv]
        x = render_syllables(syls, f0, contour=contour, glide_end=1 + .12 * rngv, **kw)
    elif kind == "frustracao":
        syls = _syls(p, 3, rng, [.14, .18, .42])
        syls[-1] = (syls[-1][0] if syls[-1][0] not in ("p", "t", "k") else "h", "o" if "o" in p["vow"] else "u", syls[-1][2])
        contour = [1.08, 1.0, .92]
        x = render_syllables(syls, f0, contour=contour, glide_end=1 - .2 * min(rngv, 1.3), **kw)
    elif kind == "vitoria":
        syls = _syls(p, 4, rng, [.1, .1, .12, .55])
        syls[-1] = ("", "a" if "a" in p["vow"] else syls[-1][1], syls[-1][2])
        contour = [1.0, 1 + .12 * rngv, 1 + .25 * rngv, 1 + .5 * rngv]
        kw2 = dict(kw)
        kw2["vib"] = (p["vib"][0] or 6, max(p["vib"][1], .025))
        x = render_syllables(syls, f0, contour=contour, glide_end=1.06, **kw2)
    else:  # fala
        cnt = int(rng.integers(5, 7))
        durs = list(rng.uniform(.09, .15, cnt))
        durs[-1] = .22
        syls = _syls(p, cnt, rng, durs)
        base = 1 + .08 * rngv * np.sin(np.arange(cnt) * 1.9 + rng.uniform(0, 3))
        base[-1] *= 1.12 if rng.random() < .5 else .9
        amp = 0.8 + 0.2 * np.abs(np.sin(np.arange(cnt) * 1.3))
        x = render_syllables(syls, f0, contour=base, amp_shape=amp, **kw)
    if p.get("soft"):
        x = _band(x, 80, 4500)
    # ambiencia: pequena sala; Barao com eco teatral
    taps = [(.031, .18), (.047, .12)]
    if p.get("echo"):
        taps = [(.11, .35), (.22, .2), (.33, .1)]
    out = np.concatenate([x, np.zeros(int(.4 * SR))])
    for d, g in taps:
        i = int(d * SR)
        out[i:i + len(x)] += x * g
    return out


def finish(x, peak_db=-1.0):
    x = x - x.mean()
    thr = 1e-4 * np.abs(x).max()
    nz = np.nonzero(np.abs(x) > thr)[0]
    x = x[:nz[-1] + 1]
    fi, fo = int(.003 * SR), int(.02 * SR)
    x[:fi] *= np.linspace(0, 1, fi)
    x[-fo:] *= np.linspace(1, 0, fo)
    return x / np.abs(x).max() * 10 ** (peak_db / 20)


def main():
    os.makedirs(OUT, exist_ok=True)
    print(f"{'voz':22s} {'dur(s)':>6s}")
    for char in PROFILES:
        for kind in KINDS:
            x = finish(make(char, kind), -1.5)
            name = f"{char}_{kind}.wav"
            C.write_wav(os.path.join(OUT, name), x)
            print(f"{name:22s} {len(x) / SR:6.2f}", flush=True)


if __name__ == "__main__":
    main()
