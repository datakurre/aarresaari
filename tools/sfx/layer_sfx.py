#!/usr/bin/env python3
"""Pilot layered sound effects: synthesised core + CC0 recordings.

Writes ``sfx-dice-roll.wav`` and ``sfx-coin-flip.wav`` into --wav-dir.
The synthesised cores are exactly the current ones from
tools/music/render.py (same seeds), so the old character stays underneath.
Recordings (all CC0, see samples/README.md) are cut, faded and mixed on top,
then glued with a very short room reverb and peak-normalised to -3 dBFS.

Needs numpy and ffmpeg (tools/music/upgrade/build.sh provides both).
"""
import argparse
import pathlib
import subprocess
import sys
import zlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "music"))
import render as R  # noqa: E402
import synth as S  # noqa: E402

SR = 44100
SAMPLES = HERE / "samples"


def load(name, start=0.0, end=None, fade_in=0.004, fade_out=0.04):
    """Decode a sample to float stereo 44.1 kHz, cut [start, end) seconds."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(SAMPLES / name), "-f", "f32le",
                          "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, "<f4").reshape(-1, 2).T.astype(np.float64)
    a = int(start * SR)
    b = x.shape[1] if end is None else int(end * SR)
    x = x[:, a:b].copy()
    fi, fo = int(fade_in * SR), int(fade_out * SR)
    x[:, :fi] *= np.linspace(0, 1, fi)
    x[:, -fo:] *= np.linspace(1, 0, fo) ** 2
    return x / (np.max(np.abs(x)) + 1e-12)


def place(buf, sig, t, gain=1.0):
    k = int(round(t * SR))
    m = min(sig.shape[1], buf.shape[1] - k)
    buf[:, k:k + m] += sig[:, :m] * gain


def room(x, wet=0.08, seconds=0.35, seed=21):
    """Short small-room reverb tail (not circular: these are one-shots)."""
    ir = S.make_ir(seconds, rt60=0.3, seed=seed, bright=0.7)
    n = x.shape[1]
    w = np.vstack([np.convolve(x[c], ir[c])[:n] for c in range(2)])
    return x + wet * w / (np.max(np.abs(w)) + 1e-12) * np.max(np.abs(x))


def core(name):
    fn = R.SFX[name]
    return fn(np.random.default_rng(zlib.crc32(name.encode())))


def dice_roll():
    """0.00-0.45 s: real dice shaken in a cup (Kenney dice-shake-3, cut
    0.40-0.85 s); 0.40 s: real dice thrown on a table (Kenney dice-throw-3,
    impact lands at 0.45 s, where the synth core's first bounce is); synth
    rattle+bounces from the old sfx underneath at -9 dB for extra click."""
    n = int(1.0 * SR)
    out = np.zeros((2, n))
    place(out, load("dice-shake-3.ogg", 0.40, 0.85, fade_out=0.06), 0.0, 0.75)
    place(out, load("dice-throw-3.ogg", 0.0, None, fade_out=0.08), 0.40, 1.0)
    place(out, S.fft_filter(core("sfx-dice-roll"), lo=700), 0.0, 10 ** (-9 / 20))
    return S.oneshot(room(out), -3.0, fade_out=0.05)


def coin_flip():
    """Real coin landing on a table (Vinrax coin_drop, cut 0.43-0.82 s: the
    impact, two small bounces and the start of the spin-down) with the old
    synthesised metallic 'ting' + flutter on top at -6 dB for brightness."""
    n = int(0.42 * SR)
    out = np.zeros((2, n))
    place(out, load("vinrax-coin_drop.wav", 0.43, 0.82, fade_in=0.002, fade_out=0.09), 0.0, 1.0)
    place(out, core("sfx-coin-flip"), 0.004, 10 ** (-6 / 20))
    out = room(out, wet=0.06, seed=22)
    # soft-limit the first impact (about 1.5 dB) so the ring and bounces sit
    # at the old sfx's loudness (old RMS -20 dBFS) under the same -3 dBFS peak
    out /= np.max(np.abs(out))
    out = np.tanh(1.4 * out) / np.tanh(1.4)
    return S.oneshot(out, -3.0, fade_out=0.04)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav-dir", required=True)
    a = ap.parse_args()
    d = pathlib.Path(a.wav_dir)
    d.mkdir(parents=True, exist_ok=True)
    for name, fn in (("sfx-dice-roll", dice_roll), ("sfx-coin-flip", coin_flip)):
        x = fn()
        S.write_wav(d / f"{name}.wav", x)
        print(f"rendered {name}: {x.shape[1] / SR:.2f} s")


if __name__ == "__main__":
    main()
