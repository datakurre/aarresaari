#!/usr/bin/env python3
"""Render the Kuu (moon) theme soundtrack and sound effects.

Usage (from the repository root, see static/themes/moon/README.md):
    tools/music/moon/build.sh                         # render, encode, verify
    python3 tools/music/moon/render.py --wav-dir DIR  # only the WAV step

Everything is synthesised (oscillators, FM, filtered noise, a synthetic
reverb). No samples or recordings. The melodies are generated here from a
fixed seed by a small chord-tone random walk, so they are original material:
no song, film-score theme or existing motif is quoted.

Reuses the pirate tool's engine (../synth.py: circular Track, reverb, WAV
writer; ../render.py: Song, mixdown, voicing) without changing it.
"""
import argparse
import json
import math
import pathlib
import sys
import zlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import synth as S  # noqa: E402
import render as R  # noqa: E402  (pirate render: only helpers are used)
from synth import SR, mtof  # noqa: E402

TWO_PI = 2 * np.pi

MAJ7 = (0, 4, 7, 11)
MIN7 = (0, 3, 7, 10)
ADD9 = (0, 4, 7, 14)
MADD9 = (0, 3, 7, 14)
SUS2 = (0, 2, 7)
SUS4 = (0, 5, 7)
MIN = (0, 3, 7)
MAJ = (0, 4, 7)


# ============================================================ instruments
def fm_bell(freq, dur, vel=1.0, rng=None, length=3.2, bright=1.0, ratio=3.5):
    """Glassy FM bell: decaying modulation index, slow amplitude decay."""
    n = int(length * SR)
    t = np.arange(n) / SR
    idx = bright * 2.0 * np.exp(-t / 0.35) + 0.3 * bright
    mod = np.sin(TWO_PI * freq * ratio * t)
    x = np.sin(TWO_PI * freq * t + idx * mod) * np.exp(-t / (1.1 + 300.0 / freq))
    x += 0.22 * np.sin(TWO_PI * freq * 2.76 * t) * np.exp(-t / 0.5)
    x *= np.clip(t / 0.003, 0, 1)
    return x * vel * 0.22


def glass(freq, dur, vel=1.0, rng=None, length=2.6):
    """Struck wine-glass / glass harmonica partials (inharmonic sines)."""
    n = int(length * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for r, a, d in ((1.0, 1.0, 1.6), (2.32, 0.35, 0.8), (4.25, 0.15, 0.4), (6.63, 0.06, 0.25)):
        if r * freq < 16000:
            x += a * np.sin(TWO_PI * freq * r * t) * np.exp(-t / d)
    shimmer = 1 + 0.08 * np.sin(TWO_PI * 4.5 * t)
    x *= np.clip(t / 0.004, 0, 1) * shimmer
    return x * vel * 0.2


def arp_pluck(freq, dur, vel=1.0, rng=None, length=0.9, warmth=1.0):
    """Soft synth pluck: saw harmonics whose upper partials decay fastest."""
    n = int(length * SR)
    k = np.arange(1, 22)
    amps = (1.0 / k) * np.exp(-k * freq / (2600.0 * warmth))
    decays = 2.5 + 1.8 * k
    x = S.additive(freq, n, amps, decays=decays, detune=0.0015, rng=rng)
    t = np.arange(n) / SR
    x *= np.clip(t / 0.004, 0, 1)
    return x * vel * 0.18


def space_pad(freq, dur, vel=1.0, rng=None, cutoff=900.0, attack=1.6, release=2.6):
    """Wide slow pad: three detuned voices, gentle low-pass, slow swell."""
    n_hold = int(dur * SR)
    n = n_hold + int(release * SR) + 1
    ks = np.arange(1, 16)
    amps = (1.0 / ks) * np.exp(-ks * freq / cutoff)
    x = np.zeros(n)
    for dt in (-0.004, 0.0, 0.0045):
        x += S.additive(freq, n, amps, detune=dt, rng=rng)
    env = S.adsr(n_hold, attack, 0.8, 0.85, release, n)
    t = np.arange(n) / SR
    x *= 1 + 0.06 * np.sin(TWO_PI * 0.3 * t + (rng.uniform(0, 6) if rng is not None else 0))
    return x * env * vel * 0.07


def sub_pulse(vel=1.0, rng=None, f0=58.0, length=0.7):
    """Soft heartbeat: a low sine thump with a short pitch drop."""
    n = int(length * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.6 * np.exp(-t / 0.03))
    x = np.sin(TWO_PI * np.cumsum(f) / SR) * np.exp(-t / 0.22)
    x *= np.clip(t / 0.006, 0, 1)
    return x * vel * 0.55


def tick(vel=1.0, rng=None, length=0.08):
    """Tiny airy tick (soft hat)."""
    n = int(length * SR)
    t = np.arange(n) / SR
    x = S.fft_filter(rng.standard_normal(n), lo=6000, hi=13000) * np.exp(-t / 0.018)
    return x * vel * 0.12


def deep_bass(freq, dur, vel=1.0, rng=None):
    """Round sine/triangle bass with a slow attack."""
    n_hold = int(dur * SR)
    rel = 0.6
    n = n_hold + int(rel * SR) + 1
    x = S.additive(freq, n, [1.0, 0.0, 0.11, 0.0, 0.04], rng=rng)
    env = S.adsr(n_hold, 0.12, 0.3, 0.8, rel, n)
    return x * env * vel * 0.32


def cosmic_wind(n, rng, lo=400, hi=3200, depth=0.7, periods=(13, 5)):
    amb = S.sea_wind(n, rng, lo=lo, hi=hi, swell_periods=periods, depth=depth)
    return np.vstack([amb, np.roll(amb, 7919)])


# ============================================================ composition
def pcs_of(chord):
    r, q = chord
    return [(r + i) % 12 for i in q]


def nearest(pc_list, target, lo, hi):
    best = None
    for p in range(lo, hi + 1):
        if p % 12 in pc_list:
            d = abs(p - target)
            if best is None or d < best[0]:
                best = (d, p)
    return best[1]


RHYTHMS = [  # (onset, beats) inside a 4-beat bar
    [(0, 1.5), (1.5, 0.5), (2, 2)],
    [(0, 1), (1, 1), (2, 1.5), (3.5, 0.5)],
    [(0, 3), (3, 1)],
    [(0.5, 1), (1.5, 1), (2.5, 1.5)],
    [(0, 1), (1.5, 0.5), (2, 1), (3, 1)],
    [(0, 4)],
]


def make_melody(chords, scale, seed, lo, hi, start, rhythm_ids=None):
    """Original melody by a seeded chord-tone walk. chords: one per bar.
    Phrases of 4 bars; bar 4 of each phrase holds a chord tone."""
    rng = np.random.default_rng(seed)
    out = []
    prev = start
    motif = None
    for bar, ch in enumerate(chords):
        ct = pcs_of(ch)
        if bar % 4 == 3:
            rh = [(0, 2), (2, 2)] if rng.random() < 0.5 else [(0, 4)]
        elif bar % 8 >= 4 and motif is not None and bar % 4 == 0:
            rh = motif  # echo the opening rhythm in the answering phrase
        else:
            rh = RHYTHMS[int(rng.integers(0, len(RHYTHMS) - 1))] if rhythm_ids is None \
                else RHYTHMS[rhythm_ids[bar % len(rhythm_ids)]]
        if bar == 0:
            motif = rh
        for on, du in rh:
            strong = abs(on - round(on)) < 1e-9 and int(round(on)) % 2 == 0
            if strong or du >= 2:
                step = int(rng.choice([-4, -2, 0, 2, 3, 5]))
                p = nearest(ct, prev + step, lo, hi)
            else:
                step = int(rng.choice([-2, -1, 1, 2]))
                p = nearest(scale, prev + step, lo, hi)
                if p == prev:
                    p = nearest(scale, prev + 2 * step, lo, hi)
            out.append((bar * 4 + on, du, p))
            prev = p
    return out


def scale_pcs(root, mode):
    steps = {"major": (0, 2, 4, 5, 7, 9, 11), "lydian": (0, 2, 4, 6, 7, 9, 11),
             "minor": (0, 2, 3, 5, 7, 8, 10), "dorian": (0, 2, 3, 5, 7, 9, 10),
             "penta": (0, 2, 4, 7, 9)}[mode]
    return [(root + s) % 12 for s in steps]


def voice(chord, center):
    r, q = chord
    notes = [r + i for i in q]
    best = None
    for octv in range(2, 8):
        cand = [x + 12 * octv for x in notes]
        d = abs(sum(cand) / len(cand) - center)
        if best is None or d < best[0]:
            best = (d, cand)
    return best[1]


def finish(song, sends, meta, ambience, delay=None, peak_db=-2.5):
    out = R.mixdown(song, sends, delay=delay, ambience=ambience, peak_db=peak_db, hp=30.0)
    meta.update(stem_rms_dbfs=song.stem_rms_dbfs, stem_peak_dbfs=song.stem_peak_dbfs)
    return out, meta


# ------------------------------------------------------------ music-menu
def render_menu():
    """'Kuunvalo': D lydian, 72 bpm, 16 bars. Pads, glass bells, slow pulse."""
    D, Bm, G, A = (2, ADD9), (11, MIN7), (7, MAJ7), (9, SUS4)
    E = (4, ADD9)
    prog = [D, D, Bm, Bm, G, G, E, A] * 2
    song = R.Song(bpm=72, beats=64, rng_seed=101)
    rng = song.rng
    mel = make_melody(prog, scale_pcs(2, "lydian"), 7, 69, 88, 78)
    for k, (on, du, p) in enumerate(mel):
        if on < 32:
            song.note("lead", fm_bell, on, du, p, 0.75, pan=0.15, bright=0.8)
        else:
            song.note("lead", glass, on, du, p, 0.9, pan=-0.1)
            song.note("lead", fm_bell, on, du, p + 12, 0.25, pan=0.4, bright=0.4)
    for bar, ch in enumerate(prog):
        b = bar * 4
        if bar % 2 == 0:
            for i, p in enumerate(voice(ch, 62)):
                song.note("pad", space_pad, b, 8.0, p, 0.8, pan=-0.6 + 0.4 * i, legato=1.0)
            song.note("bass", deep_bass, b, 8.0, R.bass_note(ch[0], 36, 48), 0.7, legato=0.98)
        # slow arpeggio in quarter notes, high and soft
        tones = voice(ch, 74)
        for j in range(4):
            song.note("arp", arp_pluck, b + j, 1.0, tones[j % len(tones)] + (12 if j == 3 else 0),
                      0.45, pan=0.5 - 0.3 * j, warmth=0.8)
        song.hit("drums", sub_pulse(0.5, rng), b, 0.0)
    amb = cosmic_wind(song.tr.n, rng) * 0.05
    return finish(song, {"lead": 0.5, "pad": 0.45, "arp": 0.4, "bass": 0.1, "drums": 0.1},
                  dict(title="Kuunvalo", key="D lydian", bpm=72, bars=16,
                       instruments={"FM bell / glass": "melody", "space pad": "chords, two-bar swells",
                                    "synth pluck": "quarter-note arpeggio", "deep bass": "roots",
                                    "sub pulse": "one soft beat per bar", "cosmic wind": "ambience"}),
                  amb, delay=(0.75 * song.spb, 0.32))


# ------------------------------------------------------------ music-main
def render_main():
    """'Meren yli': A aeolian/C major, 84 bpm, 24 bars. Eighth-note arpeggios,
    bell melody, heartbeat pulse on 1 and 3."""
    Am, F, C, G, Dm, Em = (9, MADD9), (5, MAJ7), (0, ADD9), (7, SUS2), (2, MIN7), (4, MIN7)
    prog = [Am, Am, F, F, C, C, G, G, Am, Am, F, F, Dm, Dm, Em, G, F, F, C, G, Am, F, Em, Em]
    song = R.Song(bpm=84, beats=96, rng_seed=202)
    rng = song.rng
    mel = make_melody(prog, scale_pcs(9, "minor"), 21, 67, 86, 76)
    for on, du, p in mel:
        if 16 <= on < 64:
            song.note("lead", fm_bell, on, du, p, 0.7, pan=0.1, bright=0.9)
        else:
            song.note("lead", glass, on, du, p, 0.85, pan=-0.15)
    for bar, ch in enumerate(prog):
        b = bar * 4
        if bar == 0 or prog[bar - 1] != ch:
            span = 1
            while bar + span < len(prog) and prog[bar + span] == ch:
                span += 1
            for i, p in enumerate(voice(ch, 60)):
                song.note("pad", space_pad, b, 4.0 * span, p, 0.75, pan=-0.6 + 0.4 * i, legato=1.0,
                          cutoff=800)
        root = R.bass_note(ch[0], 33, 45)
        song.note("bass", deep_bass, b, 1.5, root, 0.8)
        song.note("bass", deep_bass, b + 2, 1.5, root + (7 if bar % 2 else 12), 0.6)
        tones = voice(ch, 69)
        order = [0, 1, 2, 3, 2, 1, 3, 1]
        for j in range(8):
            p = tones[order[j] % len(tones)]
            song.note("arp", arp_pluck, b + 0.5 * j, 0.5, p, 0.5 if j % 2 == 0 else 0.38,
                      pan=-0.45 + 0.13 * j)
        song.hit("drums", sub_pulse(0.7, rng), b, 0.0)
        song.hit("drums", sub_pulse(0.45, rng), b + 2, 0.0)
        for s in (1, 3):
            song.hit("drums", tick(0.6, rng), b + s, 0.35)
        if bar % 2 == 1:
            song.hit("drums", tick(0.35, rng), b + 3.5, -0.35)
    amb = cosmic_wind(song.tr.n, rng, periods=(17, 6)) * 0.045
    return finish(song, {"lead": 0.45, "pad": 0.4, "arp": 0.3, "bass": 0.08, "drums": 0.12},
                  dict(title="Meren yli", key="A minor", bpm=84, bars=24,
                       instruments={"FM bell / glass": "melody", "synth pluck": "eighth-note arpeggio",
                                    "space pad": "held chords", "deep bass": "roots on 1 and 3",
                                    "sub pulse + ticks": "heartbeat on 1 and 3, ticks on 2 and 4"}),
                  amb, delay=(0.75 * song.spb, 0.28))


# ------------------------------------------------------------ music-treasure
def render_treasure():
    """'Tähtijalokivi': E major, 66 bpm, 16 bars, sparkling and wide."""
    E, Cs, A, B, Gs = (4, MAJ7), (1, MIN7), (9, ADD9), (11, SUS4), (8, MIN7)
    prog = [E, E, Cs, Cs, A, A, B, B, E, Gs, A, A, Cs, B, A, B]
    song = R.Song(bpm=66, beats=64, rng_seed=303)
    rng = song.rng
    mel = make_melody(prog, scale_pcs(4, "major"), 33, 71, 90, 80)
    for on, du, p in mel:
        song.note("lead", glass, on, du, p, 0.9, pan=0.0)
        if on >= 32:
            song.note("lead", fm_bell, on, du, p - 12, 0.35, pan=-0.35, bright=0.6)
    for bar, ch in enumerate(prog):
        b = bar * 4
        for i, p in enumerate(voice(ch, 64)):
            song.note("pad", space_pad, b, 4.0, p, 0.7, pan=-0.6 + 0.4 * i, legato=1.02, cutoff=1100)
        song.note("bass", deep_bass, b, 3.8, R.bass_note(ch[0], 36, 48), 0.7)
        tones = voice(ch, 81)
        for j in range(6):  # triplet-ish sparkle: 6 notes over the bar
            song.note("arp", fm_bell, b + j * (4 / 6), 0.6, tones[(j * 2) % len(tones)] + (12 if j == 5 else 0),
                      0.28, pan=0.6 - 0.24 * j, bright=0.5, length=1.8)
        song.hit("drums", sub_pulse(0.4, rng, f0=52), b, 0.0)
    amb = cosmic_wind(song.tr.n, rng, lo=900, hi=6000, periods=(15, 7)) * 0.04
    return finish(song, {"lead": 0.55, "pad": 0.45, "arp": 0.5, "bass": 0.1, "drums": 0.1},
                  dict(title="Tähtijalokivi", key="E major", bpm=66, bars=16,
                       instruments={"glass + low bell": "melody", "FM bell sparkle": "six-note arpeggio per bar",
                                    "space pad": "chords", "deep bass": "roots", "sub pulse": "one per bar"}),
                  amb, delay=(0.5 * song.spb, 0.35))


# ------------------------------------------------------------ music-tension
def render_tension():
    """'Komeetta': D minor, 92 bpm, 24 bars. Low pulsing eighths, uneasy bells."""
    Dm, Bb, Gm, A, Eb = (2, MIN), (10, MAJ), (7, MIN), (9, SUS4), (3, MAJ7)
    prog = [Dm, Dm, Bb, Bb, Gm, Gm, A, A, Dm, Eb, Dm, Eb, Gm, Bb, A, A,
            Dm, Dm, Bb, Gm, Eb, Eb, A, A]
    song = R.Song(bpm=92, beats=96, rng_seed=404)
    rng = song.rng
    mel = make_melody(prog, scale_pcs(2, "minor"), 44, 62, 81, 69,
                      rhythm_ids=[2, 0, 5, 3])
    for on, du, p in mel:
        song.note("lead", fm_bell, on, du, p, 0.6, pan=0.2, bright=1.3, ratio=1.41)
    for bar, ch in enumerate(prog):
        b = bar * 4
        for i, p in enumerate(voice(ch, 57)):
            song.note("pad", space_pad, b, 4.0, p, 0.8, pan=-0.5 + 0.5 * i, legato=1.02, cutoff=600,
                      attack=0.8, release=1.5)
        root = R.bass_note(ch[0], 33, 45)
        pattern = [0, 0, 12, 0, 7, 0, 12, 7]  # root-root-octave-root-fifth..., original ostinato
        for j, iv in enumerate(pattern):
            song.note("bass", arp_pluck, b + 0.5 * j, 0.5, root + iv, 0.7 if j % 2 == 0 else 0.5,
                      pan=0.0, warmth=0.35, length=0.45)
        song.hit("drums", sub_pulse(0.8, rng, f0=50), b, 0.0)
        song.hit("drums", sub_pulse(0.55, rng, f0=50), b + 2.5, 0.0)
        for s in range(8):
            song.hit("drums", tick(0.5 if s % 2 else 0.25, rng), b + 0.5 * s, 0.3 - 0.08 * s)
    amb = cosmic_wind(song.tr.n, rng, lo=120, hi=900, depth=0.9, periods=(11, 4)) * 0.07
    return finish(song, {"lead": 0.5, "pad": 0.35, "bass": 0.12, "drums": 0.12},
                  dict(title="Komeetta", key="D minor", bpm=92, bars=24,
                       instruments={"FM bell (inharmonic)": "melody", "low synth pluck": "eighth-note ostinato",
                                    "dark pad": "chords", "sub pulse + ticks": "beats 1 and 2.5, eighth ticks",
                                    "low wind": "ambience"}),
                  amb, delay=(0.75 * song.spb, 0.3))


# ============================================================ SFX
def _mix(parts, n):
    out = np.zeros((2, n))
    for sig, t0, pan, g in parts:
        k = int(t0 * SR)
        L = min(len(sig), n - k)
        a = (pan + 1) * np.pi / 4
        out[0, k:k + L] += sig[:L] * np.cos(a) * g
        out[1, k:k + L] += sig[:L] * np.sin(a) * g
    return out


def _verb(x, seconds=1.4, rt=1.2, wet=0.25, seed=5):
    ir = S.make_ir(seconds, rt, seed=seed, bright=0.7)
    w = np.vstack([np.convolve(x[0], ir[0])[: x.shape[1]], np.convolve(x[1], ir[1])[: x.shape[1]]])
    return x + wet * w


def sfx_dice(rng):
    """Moon dice: glassy clicks tumbling, then three settling taps."""
    n = int(0.95 * SR)
    parts = []
    times = list(np.sort(rng.uniform(0.0, 0.34, 9))) + [0.46, 0.6, 0.7, 0.76]
    for j, t0 in enumerate(times):
        m = int(0.12 * SR)
        tt = np.arange(m) / SR
        f = rng.uniform(1800, 3200)
        click = np.sin(TWO_PI * f * tt) * np.exp(-tt / 0.02) * 0.5
        click += np.sin(TWO_PI * f * 1.53 * tt) * np.exp(-tt / 0.012) * 0.3
        click += S.fft_filter(rng.standard_normal(m), lo=2000, hi=8000) * np.exp(-tt / 0.004)
        v = 0.5 + 0.4 * rng.random() if j < 9 else 1.0 - 0.18 * (j - 9)
        parts.append((click, t0, rng.uniform(-0.6, 0.6), v))
    for j, t0 in enumerate((0.46, 0.6, 0.7)):
        parts.append((sub_pulse(0.5 - 0.12 * j, rng, f0=120, length=0.15), t0, 0.0, 0.6))
    return S.oneshot(_verb(_mix(parts, n), 0.8, 0.6, 0.2), -3.0)


def sfx_coin_flip(rng):
    """Short glass 'ting' with a spinning shimmer."""
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    x = glass(mtof(93), 0.3, 1.0, length=0.42) + 0.5 * glass(mtof(100), 0.3, 1.0, length=0.42)
    spin = 0.7 + 0.3 * np.sin(TWO_PI * (14 + 40 * t) * t)
    x = x[:n] * spin * np.exp(-t / 0.18)
    st = np.vstack([x, np.roll(x, 90)])
    return S.oneshot(_verb(st, 0.6, 0.5, 0.2), -4.0)


def sfx_coin_gain(rng):
    """Two rising bell notes and a little star sparkle."""
    n = int(0.85 * SR)
    parts = [(fm_bell(mtof(84), 0.1, 1.0, length=0.85, bright=0.7), 0.0, -0.1, 0.8),
             (fm_bell(mtof(91), 0.1, 1.0, length=0.77, bright=0.7), 0.08, 0.1, 1.0)]
    for j in range(6):
        p = [96, 100, 103, 107, 108, 112][j]
        parts.append((glass(mtof(p), 0.1, 1.0, length=0.3), 0.14 + 0.045 * j, 0.6 - 0.24 * j, 0.35))
    return S.oneshot(_verb(_mix(parts, n), 0.9, 0.7, 0.25), -3.0, fade_out=0.08)


def sfx_comet_take(rng):
    """Descending synth sting: a gliding saw falls an octave and a half over
    a whoosh, landing on a dark minor chord."""
    dur = 2.3
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = mtof(76) * 2 ** (-(18 / 12) * np.clip(t / 0.9, 0, 1) ** 1.4)
    ph = TWO_PI * np.cumsum(f) / SR
    fc = 3000 * np.exp(-t / 0.6) + 400
    saw = np.zeros(n)
    for k in range(1, 30):
        saw += np.sin(k * ph) / k * np.exp(-(k * f) / fc)
    env = np.clip(t / 0.02, 0, 1) * np.exp(-np.maximum(t - 0.9, 0) / 0.5)
    lead = saw * env * 0.3
    w = rng.standard_normal(n)
    whoosh = np.zeros(n)
    centers = [3000, 1600, 800, 400]
    pos = np.clip(t / 1.0, 0, 1) * (len(centers) - 1)
    for i, c in enumerate(centers):
        g = np.clip(1 - np.abs(pos - i), 0, 1)
        whoosh += S.fft_filter(w, lo=c * 0.6, hi=c * 1.6) * g
    whoosh *= np.sin(np.pi * np.clip(t / 1.2, 0, 1)) * 0.25
    parts = [(lead, 0.0, 0.0, 1.0), (whoosh, 0.0, -0.3, 1.0)]
    for p in (50, 53, 57, 62):  # D minor, low and dark
        parts.append((space_pad(mtof(p), 0.9, 1.0, rng=rng, cutoff=700, attack=0.05, release=0.5), 0.95,
                      (p - 55) / 12, 4.0))
    parts.append((sub_pulse(1.0, rng, f0=45, length=1.0), 0.95, 0.0, 0.8))
    x = _mix(parts, n)
    return S.oneshot(_verb(x, 1.4, 1.1, 0.25), -3.0, fade_out=0.3)


def sfx_lander(rng):
    """Soft thruster whoosh: band-passed noise swelling up and away, with a
    low rumble and a faint rising tone."""
    dur = 2.2
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    w = rng.standard_normal((2, n))
    centers = [250, 500, 1000, 2000]
    pos = np.sin(np.pi * t / dur * 0.85) * (len(centers) - 1)
    for i, c in enumerate(centers):
        g = np.clip(1 - np.abs(pos - i), 0, 1)
        for ch in range(2):
            out[ch] += S.fft_filter(w[ch], lo=c * 0.6, hi=c * 1.6) * g
    env = np.clip(t / 0.25, 0, 1) * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.8
    out *= env
    rumble = S.fft_filter(rng.standard_normal(n), lo=30, hi=160) * np.exp(-t / 0.7) * 1.4
    f = 300 * 2 ** (t / dur * 1.0)
    tone = np.sin(TWO_PI * np.cumsum(f) / SR) * 0.05 * np.sin(np.pi * t / dur)
    out += rumble + tone
    return S.oneshot(out, -4.0, fade_out=0.12)


def sfx_win(rng):
    """Bell arpeggio rising to a shimmering E major chord with a pad swell."""
    dur = 3.2
    n = int(dur * SR)
    parts = []
    seq = [(0.0, 76), (0.12, 80), (0.24, 83), (0.36, 88), (0.52, 92), (0.68, 95)]
    for t0, m in seq:
        parts.append((fm_bell(mtof(m), 0.1, 1.0, length=2.4, bright=0.9), t0, (m - 85) / 15, 0.8))
    for m in (64, 68, 71, 76, 80):
        parts.append((space_pad(mtof(m), 1.6, 1.0, rng=rng, cutoff=1500, attack=0.35, release=1.0), 0.6,
                      (m - 70) / 14, 3.0))
    for j in range(10):
        p = int(rng.choice([95, 99, 100, 104, 107]))
        parts.append((glass(mtof(p), 0.1, 1.0, length=0.6), 0.7 + 0.13 * j, rng.uniform(-0.8, 0.8), 0.35))
    parts.append((sub_pulse(0.9, rng, f0=55, length=1.0), 0.68, 0.0, 0.7))
    return S.oneshot(_verb(_mix(parts, n), 1.8, 1.6, 0.3), -3.0, fade_out=0.5)


MUSIC = {
    "music-menu": render_menu,
    "music-main": render_main,
    "music-treasure": render_treasure,
    "music-tension": render_tension,
}
SFX = {
    "sfx-dice-roll": sfx_dice,
    "sfx-coin-flip": sfx_coin_flip,
    "sfx-coin-gain": sfx_coin_gain,
    "sfx-comet-take": sfx_comet_take,
    "sfx-lander": sfx_lander,
    "sfx-win-fanfare": sfx_win,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav-dir", required=True)
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    out = pathlib.Path(args.wav_dir)
    out.mkdir(parents=True, exist_ok=True)
    info = {}
    for name, fn in list(MUSIC.items()) + list(SFX.items()):
        if args.only and name not in args.only:
            continue
        print("rendering", name, flush=True)
        if name in MUSIC:
            audio, meta = fn()
        else:
            audio, meta = fn(np.random.default_rng(zlib.crc32(name.encode()))), {}
        S.write_wav(out / f"{name}.wav", audio)
        meta["seconds"] = round(audio.shape[1] / SR, 3)
        info[name] = meta
    (out / "render-info.json").write_text(json.dumps(info, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
