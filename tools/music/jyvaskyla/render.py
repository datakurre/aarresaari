#!/usr/bin/env python3
"""Render the Jyväskylä theme soundtrack and sound effects.

Usage (from the repository root, see static/themes/jyvaskyla/README.md):
    tools/music/jyvaskyla/build.sh                         # render, encode, verify
    python3 tools/music/jyvaskyla/render.py --wav-dir DIR  # only the WAV step

Everything is synthesised (additive strings and reeds, plucked partials,
filtered noise, a synthetic reverb). No samples or recordings.

Leading motif: "Iltakellot", an ORIGINAL evening-bell motif in the spirit
of the Harju evening chime idea (a summer tower-bell tune at dusk). It does
not use, sample or transcribe any recording or score of a real chime.

Melodies: all tunes below are ORIGINAL, written for this game in a
Finnish folk style (a dorian waltz, a major-key schottische-like tune with a
mixolydian flat seventh, a slow major air, and a 5/4 runo-song line on the
five-string kantele pentachord D-E-F-G-A). No traditional song, recorded
song or film-score motif is quoted.

Reuses the pirate tool's engine (../synth.py: circular Track, fiddle,
accordion, brass, reverb, WAV writer; ../render.py: Song, mixdown, bass_note)
read-only, without changing it.
"""
import argparse
import json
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
MAJ, MIN, SUS2, ADD9, MIN7 = (0, 4, 7), (0, 3, 7), (0, 2, 7), (0, 4, 7, 14), (0, 3, 7, 10)

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(name):
    """'F#4' -> 66, 'Bb4' -> 70."""
    pc = NOTE[name[0]]
    rest = name[1:]
    while rest and rest[0] in "#b":
        pc += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + pc


def tune(text):
    """'D4:1 E4:0.5 r:1 ...' -> [(onset_beat, beats, midi or None)]."""
    out, t = [], 0.0
    for tok in text.split():
        n, d = tok.split(":")
        d = float(d)
        out.append((t, d, None if n == "r" else midi(n)))
        t += d
    return out


# ============================================================ instruments
def kantele(freq, dur, vel=1.0, rng=None, length=2.6, bright=1.0):
    """Five-string kantele-like pluck: bright metallic partials, plucked near
    the end of the string, slightly stretched overtones, long ring, and a
    faint sympathetic shimmer an octave up."""
    n = int(length * SR)
    t = np.arange(n) / SR
    ks = np.arange(1, 19)
    amps = np.abs(np.sin(np.pi * ks * 0.13)) / ks ** 0.9
    amps *= np.exp(-ks * freq / (5200.0 * bright))
    x = np.zeros(n)
    for k, a in zip(ks, amps):
        fk = freq * k * (1 + 0.0004 * k * k)  # wire-string stretch
        if fk > 15000:
            break
        p0 = rng.uniform(0, TWO_PI) if rng is not None else 0.0
        x += a * np.sin(TWO_PI * fk * t + p0) * np.exp(-t * (0.9 + 0.55 * k ** 1.25 * (freq / 330) ** 0.4))
    x += 0.05 * np.sin(TWO_PI * freq * 2.003 * t) * np.exp(-t / 1.6) * np.clip(t / 0.2, 0, 1)
    x *= np.clip(t / 0.0025, 0, 1)
    return x * vel * 0.30


def soft_bell(freq, dur, vel=1.0, rng=None, length=2.2):
    """Small round bell (lehmänkello / tuning-fork-like), inharmonic partials."""
    n = int(length * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for r, a, d in ((1.0, 1.0, 1.3), (2.0, 0.25, 0.7), (2.92, 0.18, 0.45), (5.4, 0.06, 0.2)):
        if r * freq < 15000:
            x += a * np.sin(TWO_PI * freq * r * t) * np.exp(-t / d)
    x *= np.clip(t / 0.003, 0, 1)
    return x * vel * 0.2


def reed_pad(freq, dur, vel=1.0, rng=None, attack=0.5, release=0.9):
    """Accordion held chord: two detuned reeds, slow bellows swell."""
    n_hold = int(dur * SR)
    n = n_hold + int(release * SR) + 1
    ks = np.arange(1, 18)
    amps = np.where(ks % 2 == 1, 1.0 / ks, 0.5 / ks) * np.exp(-ks * freq / 2600.0)
    x = S.additive(freq, n, amps, detune=-0.0026, rng=rng) + S.additive(freq, n, amps, detune=0.003, rng=rng)
    env = S.adsr(n_hold, attack, 0.3, 0.9, release, n)
    t = np.arange(n) / SR
    env *= 1 + 0.07 * np.sin(TWO_PI * 0.4 * t)
    return x * env * vel * 0.06


def soft_kick(vel=1.0, rng=None, f0=62.0, length=0.45):
    """Gentle pulse: a felt-mallet low drum."""
    n = int(length * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.8 * np.exp(-t / 0.025))
    x = np.sin(TWO_PI * np.cumsum(f) / SR) * np.exp(-t / 0.16)
    x += 0.15 * S.fft_filter(rng.standard_normal(n), lo=150, hi=1200) * np.exp(-t / 0.01)
    return x * np.clip(t / 0.003, 0, 1) * vel * 0.5


def chirp(rng, vel=1.0):
    """One synth bird call: 2-5 quick pitch sweeps between 2.5 and 6 kHz."""
    k = int(rng.integers(2, 6))
    segs = []
    base = rng.uniform(2600, 4200)
    for _ in range(k):
        L = rng.uniform(0.045, 0.09)
        m = int(L * SR)
        tt = np.arange(m) / SR
        up = rng.random() < 0.6
        f = base * (1 + (0.45 if up else -0.3) * tt / L) * (1 + 0.04 * np.sin(TWO_PI * 38 * tt))
        s = np.sin(TWO_PI * np.cumsum(f) / SR) * np.sin(np.pi * tt / L) ** 1.5
        segs.append(s)
        segs.append(np.zeros(int(rng.uniform(0.02, 0.05) * SR)))
        base *= rng.uniform(0.92, 1.12)
    return np.concatenate(segs) * vel * 0.12


def birds(song, rng, count, vel=0.5):
    """Scatter bird calls around the loop (circular, so they wrap)."""
    for _ in range(count):
        song.hit("birds", chirp(rng, vel * rng.uniform(0.6, 1.0)), rng.uniform(0, song.beats),
                 pan=rng.uniform(-0.85, 0.85))


def tower_bell(freq, dur, vel=1.0, rng=None, length=5.0):
    """Tower bell (carillon-like): hum an octave below, prime, minor-third
    tierce, quint, nominal and upper partials, each with its own long decay,
    plus a soft clapper strike."""
    n = int(length * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for r, a, d in ((0.5, 0.45, 4.5), (1.0, 0.8, 3.0), (1.19, 0.38, 2.2), (1.5, 0.22, 1.6),
                    (2.0, 0.7, 1.8), (2.51, 0.2, 0.9), (3.01, 0.14, 0.6), (4.05, 0.07, 0.35)):
        if r * freq < 15000:
            beat = 1 + 0.04 * np.sin(TWO_PI * rng.uniform(0.3, 1.1) * t) if rng is not None else 1
            x += a * np.sin(TWO_PI * freq * r * t + (rng.uniform(0, TWO_PI) if rng is not None else 0)) \
                * np.exp(-t / d) * beat
    m = int(0.03 * SR)
    if rng is not None:
        x[:m] += 0.15 * S.fft_filter(rng.standard_normal(m), lo=1500, hi=7000) * np.exp(-np.arange(m) / SR / 0.006)
    x *= np.clip(t / 0.002, 0, 1)
    return x * vel * 0.16


def glock(freq, dur, vel=1.0, rng=None):
    """Glockenspiel / celesta doubling (shared celesta voice, longer ring)."""
    return S.celesta(freq, dur, vel, rng=rng)


def evening_bells(song, mel, offset=0.0, transpose=0, vel=0.85, pan=0.05, glock_vel=0.22):
    """The Iltakellot motif: tower bell lead with a soft glockenspiel an octave up."""
    for on, du, p in mel:
        if p is None:
            continue
        song.note("bells", tower_bell, offset + on, du, p + transpose, vel, pan=pan)
        song.note("bells", glock, offset + on, du, p + transpose + 12, glock_vel, pan=-pan - 0.25)


def distant_boat(n, rng, f0=46.0, putt=6.5):
    """A far-off motorboat crossing the lake once per loop: a low putt-putt
    engine (pulsed harmonics, low-passed) whose loudness and stereo position
    follow whole-loop curves, so the loop stays seamless."""
    t = np.arange(n) / SR
    T = n / SR
    cyc_f = max(1, round(f0 * T)) / T          # whole number of cycles per loop
    cyc_p = max(1, round(putt * T)) / T
    eng = np.zeros(n)
    for k in range(1, 9):
        eng += np.sin(TWO_PI * cyc_f * k * t) / k
    pulse = (0.5 + 0.5 * np.sin(TWO_PI * cyc_p * t)) ** 3
    eng = S.circular_filter(eng * (0.3 + pulse), hi=420) + 0.15 * S.circular_filter(
        rng.standard_normal(n) * pulse, lo=150, hi=700)
    env = np.sin(np.pi * t / T) ** 2           # 0 at both ends of the loop
    pos = np.cos(TWO_PI * t / T)               # drifts right to left and back
    eng = eng / (np.max(np.abs(eng)) + 1e-9) * env
    return np.vstack([eng * (0.5 + 0.35 * pos), eng * (0.5 - 0.35 * pos)])


def summer_wind(n, rng, lo=500, hi=4000, depth=0.8, periods=(13, 6)):
    amb = S.sea_wind(n, rng, lo=lo, hi=hi, swell_periods=periods, depth=depth)
    return np.vstack([amb, np.roll(amb, 9973)])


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


def finish(song, sends, meta, ambience, delay=None, peak_db=-2.0):
    out = R.mixdown(song, sends, delay=delay, ambience=ambience, peak_db=peak_db, hp=32.0)
    meta.update(stem_rms_dbfs=song.stem_rms_dbfs, stem_peak_dbfs=song.stem_peak_dbfs)
    return out, meta


def play(song, bus, inst, mel, offset=0.0, transpose=0, vel=0.8, pan=0.0, **kw):
    for on, du, p in mel:
        if p is not None:
            song.note(bus, inst, offset + on, du, p + transpose, vel, pan=pan, **kw)


# ------------------------------------------------------------ music-menu
MENU_TUNE = tune(  # 'Kesäilta' (original), D dorian waltz, 16 bars of 3/4
    "D4:1 E4:1 F4:1  A4:2 G4:1  E4:1 G4:1 C5:1  A4:1 G4:2 "
    "F4:1 G4:1 A4:1  D5:2 C5:1  A4:1 E4:1 G4:1  A4:3 "
    "C5:1 A4:1 C5:1  F5:2 E5:1  D5:1 C5:1 G4:1  E5:2 D5:1 "
    "C5:1 A4:1 F4:1  E4:1 G4:1 A4:1  G4:1 E4:1 F4:1  D4:3")


def render_menu():
    """'Kesäilta': D dorian waltz, 108 bpm, 32 bars of 3/4. The Iltakellot
    evening-bell motif leads (tower bell + glockenspiel over kantele waltz
    plucks), then the fiddle answers; birds, lake wind and a distant boat."""
    Dm, C, Am, F = (2, MIN), (0, MAJ), (9, MIN), (5, MAJ)
    prog16 = [Dm, Dm, C, C, Dm, Dm, Am, Am, F, F, C, C, Dm, Am, C, Dm]
    prog = prog16 * 2
    song = R.Song(bpm=108, beats=96, rng_seed=1101)
    rng = song.rng
    evening_bells(song, BELLS_MENU, 0)                                     # bells lead, bars 1-16
    play(song, "lead", kantele, BELLS_MENU[::2], 0, -12, 0.3, pan=-0.4, length=1.6)  # low kantele echo
    play(song, "lead", S.fiddle, MENU_TUNE, 48, 0, 0.6, pan=0.15)         # fiddle answer, bars 17-32
    evening_bells(song, BELLS_MENU[:2], 93, 0, 0.45, glock_vel=0.1)      # motif head recalled over the last bar

    for bar, ch in enumerate(prog):
        b = bar * 3
        if bar % 2 == 0:
            for i, p in enumerate(voice(ch, 58)):
                song.note("pad", reed_pad, b, 6.0, p, 0.7, pan=-0.5 + 0.35 * i, legato=1.0)
        song.note("bass", S.pluck, b, 1.0, R.bass_note(ch[0], 38, 50), 0.6, bright=0.5)
        tones = voice(ch, 67)
        for j in (1, 2):  # waltz "um-pa-pa" on kantele
            song.note("arp", kantele, b + j, 1.0, tones[j % len(tones)], 0.32, pan=0.45, length=1.4)
        song.hit("drums", soft_kick(0.45, rng), b, 0.0)
    birds(song, rng, 12, 0.55)
    amb = summer_wind(song.tr.n, rng) * 0.035 + distant_boat(song.tr.n, rng) * 0.03
    return finish(song, {"lead": 0.4, "pad": 0.35, "arp": 0.35, "bass": 0.1, "drums": 0.08,
                         "bells": 0.55, "birds": 0.5},
                  dict(title="Kesäilta (original)", key="D dorian", bpm=108, meter="3/4", bars=32,
                       leitmotif="Iltakellot (original evening-bell motif)",
                       instruments={"tower bell + glockenspiel": "Iltakellot motif, bars 1-16",
                                    "fiddle": "answering tune, bars 17-32",
                                    "accordion reeds": "chords", "kantele": "waltz off-beats",
                                    "plucked bass": "roots", "felt drum": "downbeat pulse",
                                    "bell": "pentachord motif", "bird chirps + wind": "ambience"}),
                  amb, delay=(0.5 * song.spb, 0.25))


# Iltakellot ("evening bells"): the theme's ORIGINAL leading motif, written for
# this game in the spirit of a summer-evening tower chime (the Harju evening
# chime idea). It is not taken from any recording or score of a real chime.
# Contour of the motif: a held high note, a third down, two steps up, a leap
# down to the tonic. Menu version: 16 bars of 3/4 over the menu chords.
BELLS_MENU = tune(
    "A5:2 F5:1  G5:1.5 A5:0.5 D5:1  E5:2 G5:1  C5:3 "
    "F5:2 A5:1  D6:2 C6:1  A5:1.5 G5:0.5 E5:1  A5:3 "
    "A5:2 F5:1  C6:1.5 A5:0.5 F5:1  G5:2 E5:1  C5:3 "
    "D5:1 F5:1 A5:1  E5:2 C5:1  G5:1 E5:1 C5:1  D5:3")
# Main version: 16 bars of 4/4 in G major, same contour, broader.
BELLS_MAIN = tune(
    "D5:3 B4:1  C5:2 D5:1 G4:1  B4:3 D5:1  A4:4 "
    "B4:3 D5:1  G5:2 E5:1 C5:1  A5:2 F#5:1 E5:1  G5:4 "
    "B5:3 G5:1  A5:2 E5:1 C5:1  D5:3 F#5:1  G5:4 "
    "E5:3 C5:1  D5:2 B4:1 G4:1  A4:2 F#4:1 A4:1  G4:4")
# Short version (one bar) for the treasure loop, in A major.
BELLS_SHORT = tune("B5:1 G#5:0.5 A5:0.5 B5:1 E5:1")
BELLS_SHORT_HOME = tune("E5:1 C#5:0.5 D5:0.5 E5:1 A4:1")


# ------------------------------------------------------------ music-main
MAIN_TUNE = tune(  # 'Järvien yli' (original), G major, 16 bars of 4/4
    "G4:1 B4:0.5 D5:0.5 B4:1 G4:1  E5:1 D5:0.5 C5:0.5 B4:1 A4:1 "
    "B4:1.5 A4:0.5 G4:1 D4:1  F#4:0.5 G4:0.5 A4:1 D4:2 "
    "G4:1 B4:0.5 D5:0.5 G5:1 D5:1  E5:0.5 F5:0.5 E5:0.5 D5:0.5 C5:1 E5:1 "
    "D5:1 A4:0.5 B4:0.5 C5:1 F#4:1  G4:2 B4:1 D5:1 "
    "E5:1.5 D5:0.5 B4:1 G4:1  A4:1 C5:1 E5:2 "
    "D5:1 C5:0.5 B4:0.5 A4:1 F#4:1  G4:1 A4:1 B4:2 "
    "C5:1 E5:0.5 D5:0.5 C5:1 A4:1  B4:1 D5:0.5 C5:0.5 B4:1 G4:1 "
    "A4:1 B4:0.5 A4:0.5 F#4:1 D4:1  G4:4")


def render_main():
    """'Järvien yli': G major, 100 bpm, 32 bars. The Iltakellot bell motif leads
    the first pass (kantele an octave below), then fiddle with accordion play
    the Järvien yli tune; gentle pulse on 1 and 3, shaker off-beats."""
    G, C, D, Em, Am = (7, MAJ), (0, MAJ), (2, MAJ), (4, MIN), (9, MIN)
    prog16 = [G, C, G, D, G, C, D, G, Em, Am, D, G, C, G, D, G]
    prog = prog16 * 2
    song = R.Song(bpm=100, beats=128, rng_seed=2202)
    rng = song.rng
    evening_bells(song, BELLS_MAIN, 0)                                    # bells lead, bars 1-16
    play(song, "lead", kantele, BELLS_MAIN, 0, -12, 0.35, pan=-0.35, length=1.4)
    play(song, "lead", S.fiddle, MAIN_TUNE, 64, 0, 0.6, pan=0.15)         # fiddle + accordion, bars 17-32
    play(song, "lead", S.accordion, MAIN_TUNE, 64, -12, 0.28, pan=-0.3)
    evening_bells(song, BELLS_MAIN[:2], 124, 0, 0.45, glock_vel=0.1)      # motif head returns at the end
    for bar, ch in enumerate(prog):
        b = bar * 4
        for i, p in enumerate(voice(ch, 60)):
            song.note("pad", reed_pad, b, 4.0, p, 0.6, pan=-0.5 + 0.35 * i, legato=1.02, attack=0.25)
        root = R.bass_note(ch[0], 36, 48)
        song.note("bass", S.pluck, b, 1.0, root, 0.75, bright=0.5)
        song.note("bass", S.pluck, b + 2, 1.0, root + 7 if root + 7 < 50 else root - 5, 0.6, bright=0.5)
        tones = voice(ch, 69)
        for j in (1, 3):
            song.note("arp", kantele, b + j, 0.5, tones[j % len(tones)], 0.3, pan=0.4, length=1.0)
            song.note("arp", kantele, b + j + 0.5, 0.5, tones[(j + 1) % len(tones)], 0.22, pan=0.5,
                      length=0.8)
        song.hit("drums", soft_kick(0.55, rng), b, 0.0)
        song.hit("drums", soft_kick(0.38, rng), b + 2, 0.0)
        for s in range(4):
            song.hit("drums", S.shaker(0.5 if s % 2 else 0.3, rng), b + s + 0.5, 0.3)
    birds(song, rng, 14, 0.5)
    amb = summer_wind(song.tr.n, rng, periods=(16, 8)) * 0.03 + distant_boat(song.tr.n, rng, f0=52) * 0.028
    return finish(song, {"lead": 0.35, "pad": 0.3, "arp": 0.3, "bass": 0.08, "drums": 0.08,
                         "bells": 0.5, "birds": 0.5},
                  dict(title="Järvien yli (original)", key="G major (mixolydian touch)", bpm=100,
                       meter="4/4", bars=32,
                       leitmotif="Iltakellot (original evening-bell motif)",
                       instruments={"tower bell + glockenspiel (kantele below)": "Iltakellot motif, first pass",
                                    "fiddle + accordion": "Järvien yli tune, second pass",
                                    "accordion reeds": "chords", "plucked bass": "roots and fifths",
                                    "kantele (accompaniment)": "off-beat pairs", "felt drum + shaker": "pulse",
                                    "bird chirps + wind + distant boat": "ambience"}),
                  amb, delay=(0.75 * song.spb, 0.22))


# ------------------------------------------------------------ music-treasure
TREASURE_TUNE = tune(  # 'Helmi' (original), A major, 16 bars of 4/4
    "E5:2 C#5:1 A4:1  F#5:3 E5:1  C#5:2 B4:1 A4:1  B4:4 "
    "A4:1 C#5:1 F#5:2  E5:1 D5:1 A4:2  B4:1 D5:1 F#5:1 E5:1  E5:4 "
    "A5:2 G#5:1 E5:1  F#5:2 E5:1 D5:1  E5:2 C#5:1 B4:1  C#5:2 A4:2 "
    "D5:1 F#5:1 A5:2  E5:2 C#5:2  B4:1 C#5:1 D5:1 B4:1  A4:4")


def render_treasure():
    """'Helmi': A major, 72 bpm, 16 bars. Fiddle air over shimmering kantele."""
    A, D, E, Fsm, Bm, Csm = (9, ADD9), (2, MAJ), (4, SUS2), (6, MIN7), (11, MIN), (1, MIN)
    prog = [A, D, A, E, Fsm, D, Bm, E, A, D, Csm, Fsm, D, A, E, A]
    song = R.Song(bpm=72, beats=64, rng_seed=3303)
    rng = song.rng
    play(song, "lead", S.fiddle, TREASURE_TUNE, 0, 0, 0.6, pan=0.1)
    play(song, "lead", kantele, TREASURE_TUNE[16:], 0, 12, 0.35, pan=-0.35)  # second half doubled high
    for bar, ch in enumerate(prog):
        b = bar * 4
        for i, p in enumerate(voice(ch, 62)):
            song.note("pad", reed_pad, b, 4.0, p, 0.55, pan=-0.5 + 0.35 * i, legato=1.02, attack=0.8,
                      release=1.4)
        song.note("bass", S.bowed_bass, b, 3.8, R.bass_note(ch[0], 36, 48), 0.5)
        tones = voice(ch, 76)
        for j in range(8):  # rippling kantele eighths
            p = tones[[0, 1, 2, 1, 3 % len(tones), 2, 1, 2][j] % len(tones)]
            song.note("arp", kantele, b + 0.5 * j, 0.5, p, 0.36 if j % 2 == 0 else 0.26,
                      pan=-0.5 + 0.14 * j, length=1.6)
        song.hit("drums", soft_kick(0.35, rng, f0=55), b, 0.0)
    # short Iltakellot motif in the bars where the fiddle holds a long note
    evening_bells(song, BELLS_SHORT, 12, 0, 0.6, glock_vel=0.16)   # bar 4 (E)
    evening_bells(song, BELLS_SHORT, 28, 0, 0.6, glock_vel=0.16)   # bar 8 (E)
    evening_bells(song, BELLS_SHORT_HOME, 60, 12, 0.55, glock_vel=0.14)  # bar 16 (A)
    birds(song, rng, 8, 0.45)
    amb = summer_wind(song.tr.n, rng, lo=900, hi=5000, periods=(15, 7)) * 0.03
    return finish(song, {"lead": 0.45, "pad": 0.4, "arp": 0.45, "bass": 0.1, "drums": 0.08,
                         "bells": 0.6, "birds": 0.5},
                  dict(title="Helmi (original)", key="A major", bpm=72, meter="4/4", bars=16,
                       instruments={"fiddle": "melody", "high kantele": "doubling in the second half",
                                    "kantele": "eighth-note ripples", "accordion reeds": "chords",
                                    "bowed bass": "roots", "felt drum": "one per bar",
                                    "tower bell + glockenspiel": "short Iltakellot motif (bars 4, 8, 16)",
                                    "bird chirps + wind": "ambience"}),
                  amb, delay=(0.5 * song.spb, 0.3))


# ------------------------------------------------------------ music-tension
RUNO_A = tune("D4:0.5 E4:0.5 F4:0.5 G4:0.5 A4:1 A4:1 G4:1  F4:0.5 E4:0.5 F4:0.5 G4:0.5 E4:1 D4:2")
RUNO_B = tune("A4:0.5 A4:0.5 G4:0.5 F4:0.5 G4:1 A4:1 C5:1  A4:0.5 G4:0.5 F4:0.5 E4:0.5 F4:1 D4:2")
RUNO_C = tune("D5:0.5 C5:0.5 A4:0.5 G4:0.5 A4:1 F4:1 G4:1  A4:0.5 Bb4:0.5 A4:0.5 G4:0.5 F4:1 E4:2")


def render_tension():
    """'Tuulenpuuska': D aeolian runo-song in 5/4, 132 bpm, 24 bars. Original
    line on the kantele pentachord over a drone and a driving low ostinato."""
    Dm, F, A, Bb = (2, MIN), (5, MAJ), (9, MAJ), (10, MAJ)
    phrase_chords = {"A": (Dm, Dm), "B": (F, Dm), "C": (Bb, A)}
    order = ["A", "A", "B", "B", "C", "B", "C", "A", "A", "B", "C", "A"]
    tunes = {"A": RUNO_A, "B": RUNO_B, "C": RUNO_C}
    song = R.Song(bpm=132, beats=120, rng_seed=4404)
    rng = song.rng
    for k, name in enumerate(order):
        b0 = 10 * k
        mel = tunes[name]
        if k < 4:
            play(song, "lead", kantele, mel, b0, 12, 0.85, pan=-0.1, length=1.6)
        elif k < 8:
            play(song, "lead", S.fiddle, mel, b0, 12, 0.6, pan=0.15)
            play(song, "lead", kantele, mel, b0, 0, 0.35, pan=-0.4, length=1.2)
        else:
            play(song, "lead", S.fiddle, mel, b0, 12, 0.55, pan=0.15)
            play(song, "lead", S.accordion, mel, b0, 0, 0.35, pan=-0.3)
        for half, ch in enumerate(phrase_chords[name]):
            b = b0 + 5 * half
            for i, p in enumerate(voice(ch, 55)):
                song.note("pad", reed_pad, b, 5.0, p, 0.6, pan=-0.45 + 0.3 * i, legato=1.02, attack=0.3,
                          release=0.6)
            root = R.bass_note(ch[0], 33, 45)
            for j, iv in enumerate([0, 0, 12, 0, 7, 0, 12, 0, 7, 12]):  # eighth-note ostinato
                song.note("bass", S.pluck, b + 0.5 * j, 0.5, root + iv, 0.7 if j % 2 == 0 else 0.48,
                          bright=0.6)
            song.hit("drums", soft_kick(0.75, rng, f0=55), b, 0.0)
            song.hit("drums", soft_kick(0.5, rng, f0=55), b + 2, 0.0)
            song.hit("drums", soft_kick(0.4, rng, f0=55), b + 3.5, 0.0)
            for s in range(10):
                song.hit("drums", S.shaker(0.55 if s % 2 else 0.3, rng), b + 0.5 * s, 0.35)
    for b in range(0, 120, 10):  # open fifth drone, re-bowed each phrase
        song.note("drone", S.bowed_bass, b, 10, 38, 0.35, legato=1.0)
        song.note("drone", reed_pad, b, 10, 45, 0.5, legato=1.0, attack=0.4)
    amb = summer_wind(song.tr.n, rng, lo=200, hi=1800, depth=0.95, periods=(9, 4)) * 0.06
    return finish(song, {"lead": 0.4, "pad": 0.3, "bass": 0.08, "drums": 0.08, "drone": 0.3},
                  dict(title="Tuulenpuuska (original)", key="D aeolian (kantele pentachord)", bpm=132,
                       meter="5/4", bars=24,
                       instruments={"kantele / fiddle / accordion": "runo-style melody",
                                    "plucked bass": "eighth-note ostinato", "accordion reeds": "chords",
                                    "bowed drone": "open fifth D-A", "felt drum + shaker": "pulse",
                                    "low wind": "ambience"}),
                  amb, delay=(0.75 * song.spb, 0.25))


def _beats(mel):
    return sum(d for _, d, _ in mel)


assert _beats(BELLS_MENU) == 48 and _beats(BELLS_MAIN) == 64
assert _beats(BELLS_SHORT) == 4 and _beats(BELLS_SHORT_HOME) == 4
assert _beats(MENU_TUNE) == 48 and _beats(MAIN_TUNE) == 64 and _beats(TREASURE_TUNE) == 64
assert all(_beats(m) == 10 for m in (RUNO_A, RUNO_B, RUNO_C))


# ============================================================ SFX
def _mix(parts, n):
    out = np.zeros((2, n))
    for sig, t0, pan, g in parts:
        k = int(t0 * SR)
        L = min(len(sig), n - k)
        if L <= 0:
            continue
        a = (pan + 1) * np.pi / 4
        out[0, k:k + L] += sig[:L] * np.cos(a) * g
        out[1, k:k + L] += sig[:L] * np.sin(a) * g
    return out


def _verb(x, seconds=1.2, rt=1.0, wet=0.22, seed=5):
    ir = S.make_ir(seconds, rt, seed=seed, bright=0.6)
    w = np.vstack([np.convolve(x[0], ir[0])[: x.shape[1]], np.convolve(x[1], ir[1])[: x.shape[1]]])
    return x + wet * w


def wood_knock(rng, f=None, length=0.12):
    m = int(length * SR)
    tt = np.arange(m) / SR
    f = f or rng.uniform(500, 900)
    x = np.sin(TWO_PI * f * tt) * np.exp(-tt / 0.025)
    x += 0.5 * np.sin(TWO_PI * f * 2.7 * tt) * np.exp(-tt / 0.012)
    x += 0.4 * S.fft_filter(rng.standard_normal(m), lo=800, hi=5000) * np.exp(-tt / 0.004)
    return x


def sfx_dice(rng):
    """Wooden die tumbling on a sauna bench: knocks, then three settling taps."""
    n = int(0.95 * SR)
    parts = []
    times = list(np.sort(rng.uniform(0.0, 0.36, 9)))
    for t0 in times:
        parts.append((wood_knock(rng), t0, rng.uniform(-0.6, 0.6), 0.5 + 0.4 * rng.random()))
    for j, t0 in enumerate((0.47, 0.61, 0.71)):
        parts.append((wood_knock(rng, f=420 - 30 * j, length=0.15), t0, 0.0, 0.9 - 0.2 * j))
    return S.oneshot(_verb(_mix(parts, n), 0.6, 0.4, 0.15), -3.0)


def sfx_coin_flip(rng):
    """A token flicked: one bright kantele ping with a spinning shimmer."""
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    x = kantele(mtof(86), 0.3, 1.0, rng=rng, length=0.5) + 0.4 * soft_bell(mtof(93), 0.3, 1.0, length=0.5)
    spin = 0.7 + 0.3 * np.sin(TWO_PI * (12 + 36 * t) * t)
    x = x[:n] * spin * np.exp(-t / 0.2)
    st = np.vstack([x, np.roll(x, 80)])
    return S.oneshot(_verb(st, 0.5, 0.4, 0.15), -4.0)


def sfx_coin_gain(rng):
    """Two rising kantele notes on the pentachord and a bird-like trill."""
    n = int(0.9 * SR)
    parts = [(kantele(mtof(81), 0.2, 1.0, rng=rng, length=0.9), 0.0, -0.15, 0.8),
             (kantele(mtof(86), 0.2, 1.0, rng=rng, length=0.82), 0.09, 0.15, 1.0)]
    for j, p in enumerate((93, 95, 98, 100)):
        parts.append((soft_bell(mtof(p), 0.1, 1.0, length=0.35), 0.18 + 0.05 * j, 0.6 - 0.3 * j, 0.35))
    return S.oneshot(_verb(_mix(parts, n), 0.8, 0.6, 0.2), -3.0, fade_out=0.08)


def sfx_wind_gust(rng):
    """Wind-gust sting (takes all money): a rising, then falling gust of
    filtered noise with a whistling edge, landing on a low D minor reed chord."""
    dur = 2.4
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    w = rng.standard_normal((2, n))
    centers = [300, 700, 1500, 2800, 1500, 600]
    pos = np.clip(t / 1.4, 0, 1) * (len(centers) - 1)
    for i, c in enumerate(centers):
        g = np.clip(1 - np.abs(pos - i), 0, 1)
        for ch in range(2):
            out[ch] += S.fft_filter(w[ch], lo=c * 0.6, hi=c * 1.5) * g
    env = np.sin(np.pi * np.clip(t / 1.5, 0, 1)) ** 1.2
    pan_sweep = np.vstack([0.5 + 0.5 * np.cos(np.pi * np.clip(t / 1.5, 0, 1)),
                           0.5 + 0.5 * np.sin(np.pi * np.clip(t / 1.5, 0, 1))])
    out *= env * pan_sweep * 0.6
    f = 900 * 2 ** (np.sin(np.pi * np.clip(t / 1.4, 0, 1)) * 1.1)  # whistle in the gust
    whistle = np.sin(TWO_PI * np.cumsum(f) / SR) * 0.05 * env
    out += whistle
    parts = []
    for p in (38, 50, 53, 57):
        parts.append((reed_pad(mtof(p), 0.7, 1.0, rng=rng, attack=0.04, release=0.5), 1.15, (p - 50) / 14, 3.2))
    parts.append((soft_kick(0.9, rng, f0=48, length=0.8), 1.15, 0.0, 0.9))
    out += _mix(parts, n)
    return S.oneshot(_verb(out, 1.2, 1.0, 0.22), -3.0, fade_out=0.3)


def sfx_balloon(rng):
    """Soft propane-burner whoosh: band-passed roar swelling and easing off,
    with a low flutter."""
    dur = 1.9
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    w = rng.standard_normal((2, n))
    for ch in range(2):
        out[ch] = S.fft_filter(w[ch], lo=180, hi=1400) + 0.35 * S.fft_filter(w[ch], lo=1400, hi=4000)
    flutter = 1 + 0.25 * np.sin(TWO_PI * 17 * t) * np.sin(TWO_PI * 3.1 * t)
    env = np.clip(t / 0.18, 0, 1) * np.exp(-np.maximum(t - 0.9, 0) / 0.35)
    out *= env * flutter
    rumble = S.fft_filter(rng.standard_normal(n), lo=35, hi=140) * env * 1.2
    out += rumble
    return S.oneshot(out, -4.0, fade_out=0.15)


def sfx_win(rng):
    """Kantele run up the scale into a warm brass-and-accordion G major chord."""
    dur = 3.2
    n = int(dur * SR)
    parts = []
    for j, m in enumerate((67, 69, 71, 74, 76, 79, 83, 86)):
        parts.append((kantele(mtof(m), 0.3, 1.0, rng=rng, length=2.0), 0.07 * j, (m - 76) / 16, 0.8))
    for m in (55, 59, 62, 67):
        parts.append((S.brass(mtof(m), 1.7, 0.85, rng=rng, bright=0.8), 0.62, (m - 61) / 14, 0.55))
        parts.append((reed_pad(mtof(m + 12), 1.8, 1.0, rng=rng, attack=0.2, release=0.8), 0.62,
                      (61 - m) / 14, 2.2))
    parts.append((S.brass(mtof(74), 0.25, 0.8, rng=rng), 0.5, 0.1, 0.4))
    for j in range(6):
        parts.append((soft_bell(mtof(int(rng.choice([91, 95, 98]))), 0.1, 1.0, length=0.6),
                      0.9 + 0.17 * j, rng.uniform(-0.7, 0.7), 0.3))
    parts.append((soft_kick(0.9, rng, f0=55, length=0.7), 0.62, 0.0, 0.7))
    return S.oneshot(_verb(_mix(parts, n), 1.6, 1.4, 0.28), -3.0, fade_out=0.5)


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
    "sfx-pirates": sfx_wind_gust,
    "sfx-balloon": sfx_balloon,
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
