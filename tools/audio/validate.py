#!/usr/bin/env python3
"""Valida todo o audio gerado: existencia de todos os IDs, formato (ffprobe),
duracao, pico, RMS, clipping, silencio, loudness (musica) e emenda do loop.

Uso: python3 tools/audio/validate.py   (codigo de saida != 0 se algo falhar)
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose as C  # noqa: E402
import voices as V  # noqa: E402

A = os.path.join(C.ROOT, "assets", "audio")
CHARS = ["pipa", "brasa", "lume", "nina", "tubo", "quartzo", "bento", "salvia", "confete", "barao", "generic"]


def brief_sfx_ids() -> list[str]:
    txt = open(os.path.join(C.ROOT, "docs", "BRIEF_EQUIPE.md"), encoding="utf-8").read()
    m = re.search(r"## IDs de som dispon[ií]veis[^\n]*\n(.+?)\n", txt)
    return m.group(1).split()


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_name,sample_rate,channels,bits_per_sample:format=duration",
                        "-of", "json", path], capture_output=True, text=True)
    j = json.loads(r.stdout)
    s = j["streams"][0]
    return s["codec_name"], int(s["sample_rate"]), int(s["channels"]), float(j["format"]["duration"])


def decode(path, ch=1):
    """Decodifica nos canais nativos; devolve o canal de maior modulo por amostra (pico real)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-"], capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64).reshape(-1, ch)
    i = np.abs(a).argmax(axis=1)
    return a[np.arange(len(a)), i]


def db(x):
    return 20 * np.log10(max(x, 1e-12))


def main():
    fails = []
    rows = []
    expect = [("music", i, "ogg") for i in C.ORDER]
    expect += [("sfx", i, "wav") for i in brief_sfx_ids()]
    expect += [("voice", f"{c}_{k}", "wav") for c in CHARS for k in V.KINDS]
    for kind, sid, ext in expect:
        p = os.path.join(A, kind, f"{sid}.{ext}")
        if not os.path.exists(p):
            fails.append(f"FALTA {kind}/{sid}.{ext}")
            continue
        codec, sr, ch, dur = probe(p)
        x = decode(p, ch)
        pk = np.abs(x).max()
        rms = np.sqrt(np.mean(x ** 2))
        clip = int(np.sum(np.abs(x) >= 0.999))
        # trecho silencioso mais longo (janelas de 50 ms abaixo de -60 dBFS)
        w = int(0.05 * 44100)
        nb = len(x) // w
        wr = np.sqrt(np.mean(x[:nb * w].reshape(nb, w) ** 2, axis=1)) if nb else np.array([rms])
        sil = (wr < 1e-3)
        run = best = 0
        for s in sil:
            run = run + 1 if s else 0
            best = max(best, run)
        extra = ""
        ok_fmt = (codec == "vorbis") if ext == "ogg" else (codec == "pcm_s16le")
        if sr != 44100 or not ok_fmt:
            fails.append(f"FORMATO {kind}/{sid}: {codec} {sr}")
        if pk < 0.05 or rms < 1e-3:
            fails.append(f"SILENCIO {kind}/{sid}")
        if clip > 0:
            fails.append(f"CLIP {kind}/{sid}: {clip} amostras")
        if kind == "music":
            lufs = C.measure_lufs(p)
            extra = f"LUFS {lufs:6.1f}"
            if abs(lufs - C.TARGET_LUFS) > 1.0:
                fails.append(f"LOUDNESS {sid}: {lufs}")
            if sid != "victory":
                # emenda do loop: salto entre ultima e primeira amostra vs. variacao tipica
                st = x
                jump = abs(st[0] - st[-1])
                typ = np.percentile(np.abs(np.diff(st)), 99)
                extra += f"  emenda {jump:.4f} (p99 {typ:.4f})"
                if jump > typ * 1.5:
                    fails.append(f"EMENDA {sid}: {jump:.4f}")
                if not (55 <= dur <= 125):
                    fails.append(f"DURACAO {sid}: {dur:.1f}s")
            if best * 0.05 > 1.0:
                fails.append(f"SILENCIO-LONGO {sid}: {best * .05:.1f}s")
        else:
            edge = max(abs(x[0]), abs(x[-1]))
            extra = f"bordas {edge:.4f}"
            if edge > 0.01:
                fails.append(f"CLIQUE-BORDA {kind}/{sid}: {edge:.3f}")
            if kind == "sfx" and dur > 6.0:
                fails.append(f"LONGO {sid}: {dur:.1f}s")
        rows.append((kind, sid, codec, sr, ch, dur, db(pk), db(rms), clip, extra))
    print(f"{'tipo':6s} {'id':22s} {'codec':10s} {'Hz':>6s} {'ch':>2s} {'dur(s)':>7s} {'pico':>6s} {'RMS':>6s} "
          f"{'clip':>4s}  extra")
    for r in rows:
        print(f"{r[0]:6s} {r[1]:22s} {r[2]:10s} {r[3]:6d} {r[4]:2d} {r[5]:7.2f} {r[6]:6.1f} {r[7]:6.1f} {r[8]:4d}  {r[9]}")
    counts = {k: sum(1 for r in rows if r[0] == k) for k in ("music", "sfx", "voice")}
    print(f"\narquivos verificados: musica {counts['music']}  sfx {counts['sfx']}  vozes {counts['voice']}")
    if fails:
        print("\nFALHAS:")
        for f in fails:
            print("  " + f)
        sys.exit(1)
    print("VALIDACAO OK (todos os IDs presentes, formatos corretos, sem clipping, sem silencio)")


if __name__ == "__main__":
    main()
