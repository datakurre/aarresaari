#!/usr/bin/env python3
"""Render the Vedenalainen kartta (subnautical) theme's original soundtrack and effects.

Music is generated from fixed-seed original chord progressions and chord-tone
melodies (the moon renderer's `make_melody` walk): no traditional tune, film
or game score is quoted, and there is no sound-alike motif. Instruments are
synthesised here: a hollow "deep flute" lead, a brass-diving-bell FM chime, a
"kelp harp" pluck, a sonar ping, rising bubble blips, low drones, a soft sub
pulse and a filtered ocean-current wash. Dice and coin sounds layer the
documented CC0 recordings from tools/sfx/ under synthesised cores; the other
effects are pure synthesis.
"""
import argparse
import importlib.util
import json
import pathlib
import sys
import zlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import render as R  # noqa: E402
import synth as S  # noqa: E402

MOON_RENDER = HERE.parent / "moon" / "render.py"
moon_spec = importlib.util.spec_from_file_location("aarrekartta_moon_render", MOON_RENDER)
M = importlib.util.module_from_spec(moon_spec)
moon_spec.loader.exec_module(M)

sys.path.insert(0, str(HERE.parents[1] / "sfx"))
import layer_sfx as Layered  # noqa: E402

from synth import SR, mtof  # noqa: E402

TWO_PI = 2 * np.pi
MAJ7 = (0, 4, 7, 11)
ADD9 = (0, 4, 7, 14)
MADD9 = (0, 3, 7, 14)
SUS2 = (0, 2, 7)
SUS4 = (0, 5, 7)
MIN7 = (0, 3, 7, 10)
MIN = (0, 3, 7)
MAJ = (0, 4, 7)


# ============================================================ instruments
def deep_flute(freq, dur, vel=1.0, rng=None, breath=0.04, cutoff=2600.0):
    """Hollow, rounded lead: odd-leaning sine partials, slow vibrato, a soft
    breath of filtered noise at the start (an original 'deep flute')."""
    n_hold = int(dur * SR)
    rel = 0.22
    n = n_hold + int(rel * SR) + 1
    t = np.arange(n) / SR
    vib = 1 + 0.005 * np.sin(TWO_PI * 4.6 * t) * np.clip((t - 0.3) / 0.4, 0, 1)
    ph = TWO_PI * np.cumsum(freq * vib) / SR
    x = np.zeros(n)
    for k, a in ((1, 1.0), (2, 0.18), (3, 0.32), (4, 0.06), (5, 0.12), (7, 0.05)):
        if k * freq > 11000:
            break
        x += a * np.exp(-k * freq / cutoff) * np.sin(k * ph)
    env = S.adsr(n_hold, 0.07, 0.2, 0.8, rel, n)
    if rng is not None and breath:
        x += S.fft_filter(rng.standard_normal(n), lo=freq * 1.5, hi=freq * 5) * np.exp(-t / 0.08) * breath * 4
    return x * env * vel * 0.3


def diving_bell(freq, dur, vel=1.0, rng=None, length=2.4):
    """Warm brass chime (low FM ratio, slow decay): a diving bell struck."""
    return M.fm_bell(freq, dur, vel, rng=rng, length=length, bright=0.7, ratio=1.99)


def kelp_harp(freq, dur, vel=1.0, rng=None, length=1.1):
    """A soft, rounded pluck with very little attack noise."""
    return M.arp_pluck(freq, dur, vel, rng=rng, length=length, warmth=0.85)


def sonar_ping(freq, dur, vel=1.0, rng=None, length=1.8):
    """A pure sine ping with a tiny downward glide and a long tail."""
    n = int(length * SR)
    t = np.arange(n) / SR
    f = freq * (1 + 0.012 * np.exp(-t / 0.05))
    x = np.sin(TWO_PI * np.cumsum(f) / SR) * np.exp(-t / (length * 0.32))
    x += 0.15 * np.sin(TWO_PI * np.cumsum(2 * f) / SR) * np.exp(-t / 0.12)
    x *= np.clip(t / 0.004, 0, 1)
    return x * vel * 0.32


def bubble(vel=1.0, rng=None, f0=None, length=0.07):
    """A small bubble blip: a sine whose pitch rises quickly as it pops."""
    n = int(length * SR)
    t = np.arange(n) / SR
    base = f0 if f0 is not None else float(rng.uniform(600, 1300))
    f = base * (1 + 1.6 * (t / length) ** 1.5)
    x = np.sin(TWO_PI * np.cumsum(f) / SR)
    x *= np.sin(np.pi * np.clip(t / length, 0, 1)) ** 0.7 * np.exp(-t / (length * 0.6))
    return x * vel * 0.22


def current_wash(n, rng, lo=80, hi=900, depth=0.75, periods=(9, 4)):
    """Loopable low ocean current (circular filtered noise, whole-number swells)."""
    return M.cosmic_wind(n, rng, lo=lo, hi=hi, depth=depth, periods=periods)


def deep_finish(song, sends, title, key, instruments, ambience, delay, peak_db=-2.5, drive_db=0.0):
    audio = R.mixdown(song, sends, delay=delay, ambience=ambience, peak_db=peak_db, hp=30.0)
    if drive_db:
        # Pointwise tanh soft limit (keeps the circular loop seamless) to tame
        # transients, then back to the same peak level.
        g = 10 ** (drive_db / 20)
        audio = np.tanh(audio * g)
        audio *= 10 ** (peak_db / 20) / np.max(np.abs(audio))
    return audio, {
        "title": title,
        "key": key,
        "bpm": round(60 / song.spb),
        "bars": song.beats // 4,
        "melodic_basis": "Original fixed-seed chord-tone melody and rhythm",
        "instruments": instruments,
        "stem_rms_dbfs": song.stem_rms_dbfs,
        "stem_peak_dbfs": song.stem_peak_dbfs,
    }


def bubble_run(song, beat, count, spacing, pan, vel=0.6):
    for i in range(count):
        f0 = 500 + 120 * i + float(song.rng.uniform(-60, 60))
        song.hit("bubbles", bubble(vel, song.rng, f0=f0), beat + i * spacing, pan + 0.05 * i)


# ============================================================ music
def render_menu():
    """Calm descent in A mixolydian: deep flute, diving bells, sonar, drone."""
    A, G, D, Em, Fs = (9, ADD9), (7, MAJ7), (2, SUS2), (4, MIN7), (6, MIN7)
    prog = [A, G, D, A, Em, G, A, A, Fs, D, G, A, Em, D, G, A]
    song = R.Song(bpm=66, beats=64, rng_seed=4411)
    mel = M.make_melody(prog, [(9 + s) % 12 for s in (0, 2, 4, 5, 7, 9, 10)], 1733, 67, 85, 76)
    for on, du, pitch in mel:
        song.note("lead", deep_flute, on, du, pitch, 0.58, pan=-0.1, cutoff=2000)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 55)):
            song.note("pad", M.space_pad, beat, 4, pitch, 0.5, pan=-0.5 + i * 0.33,
                      legato=1.0, cutoff=600, attack=1.2, release=2.0)
        song.note("bass", M.deep_bass, beat, 3.6, R.bass_note(chord[0], 33, 45), 0.5)
        tones = M.voice(chord, 81)
        song.note("bells", diving_bell, beat, 0.5, tones[bar % len(tones)], 0.4, pan=0.4)
        if bar % 2 == 1:
            song.note("bells", sonar_ping, beat + 2, 0.5, tones[0] + 12, 0.45, pan=-0.45)
        if bar % 4 == 2:
            bubble_run(song, beat + 1.5, 4, 0.12, 0.3, vel=0.45)
    ambience = current_wash(song.tr.n, song.rng, periods=(8, 3)) * 0.04
    return deep_finish(song, {"lead": 0.45, "pad": 0.45, "bells": 0.5, "bass": 0.08, "bubbles": 0.4},
                       "Hiljainen syvyys", "A mixolydian",
                       {"deep flute": "original melody", "diving-bell FM chime": "one note a bar",
                        "sonar ping": "every other bar", "slow pad": "held chords",
                        "deep bass": "roots", "bubble blips": "short runs", "current wash": "ambience"},
                       ambience, (0.75 * song.spb, 0.26), peak_db=-3.3)


def render_main():
    """Drifting reef groove in E dorian: kelp harp arpeggio, deep flute, soft pulse."""
    Em, D, C, G, A, Bm = (4, MIN7), (2, ADD9), (0, MAJ7), (7, MAJ), (9, SUS4), (11, MIN7)
    prog = [Em, D, C, D, Em, A, G, D, Em, D, C, Bm, A, G, Em, Em,
            C, D, Em, A, G, D, Bm, Em]
    song = R.Song(bpm=96, beats=96, rng_seed=6271)
    mel = M.make_melody(prog, M.scale_pcs(4, "dorian"), 2593, 62, 81, 71)
    for on, du, pitch in mel:
        song.note("lead", deep_flute, on, du, pitch, 0.68, pan=0.1)
        if du >= 1.5:
            song.note("lead", diving_bell, on, du, pitch + 12, 0.22, pan=-0.25, length=1.4)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 57)):
            song.note("pad", M.space_pad, beat, 4, pitch, 0.42, pan=-0.5 + i * 0.32,
                      legato=1.0, cutoff=650, attack=0.5, release=1.2)
        root = R.bass_note(chord[0], 31, 43)
        for off, interval, v in ((0, 0, 0.7), (1.5, 7, 0.4), (2, 0, 0.55), (3, 12, 0.35)):
            song.note("bass", S.pluck, beat + off, 0.6, root + interval, v, bright=0.35, body=0.8)
        tones = M.voice(chord, 72)
        for j in range(8):
            song.note("harp", kelp_harp, beat + j * 0.5, 0.3, tones[(j * 2 + bar) % len(tones)],
                      0.36 if j % 2 == 0 else 0.26, pan=0.5 - 0.14 * j, length=0.8)
        song.hit("drums", M.sub_pulse(0.7, song.rng, f0=52, length=0.5), beat, 0.0)
        song.hit("drums", S.tom(0.2, song.rng, pitch=120, length=0.4), beat + 1.5, 0.25)
        song.hit("drums", M.sub_pulse(0.5, song.rng, f0=52, length=0.4), beat + 2, 0.0)
        song.hit("drums", S.tom(0.2, song.rng, pitch=135, length=0.4), beat + 3.5, -0.25)
        for k in (1, 3):
            song.hit("bubbles", bubble(0.5, song.rng), beat + k + 0.25, 0.35 if k == 1 else -0.35)
        if bar % 4 == 3:
            bubble_run(song, beat + 2.5, 5, 0.1, -0.3, vel=0.5)
    ambience = current_wash(song.tr.n, song.rng, periods=(12, 6)) * 0.03
    return deep_finish(song, {"lead": 0.38, "pad": 0.38, "harp": 0.28, "bass": 0.06,
                              "drums": 0.1, "bubbles": 0.35},
                       "Riutan virta", "E dorian",
                       {"deep flute": "original drifting melody",
                        "diving-bell FM chime": "octave doubling on long notes",
                        "kelp harp": "eighth-note arpeggio", "plucked bass": "roots and fifths",
                        "slow pad": "chords", "sub pulse and toms": "soft rolling beat",
                        "bubble blips": "off-beat accents and runs", "current wash": "ambience"},
                       ambience, (0.5 * song.spb, 0.18), drive_db=3.0)


def render_treasure():
    """Bright F major shimmer: high diving bells, open flute and quick bubbles."""
    F, Bb, C, Dm, Gm = (5, ADD9), (10, MAJ7), (0, SUS4), (2, MIN7), (7, MIN7)
    prog = [F, Bb, C, F, Dm, Gm, C, C, F, Bb, Dm, C, Bb, C, F, F]
    song = R.Song(bpm=104, beats=64, rng_seed=8053)
    mel = M.make_melody(prog, M.scale_pcs(5, "major"), 3187, 69, 89, 77,
                        rhythm_ids=[4, 1, 0, 3])
    for on, du, pitch in mel:
        song.note("lead", deep_flute, on, du, pitch, 0.62, pan=0.05, cutoff=3200)
        song.note("sparkle", diving_bell, on, 0.3, pitch + 12, 0.22, pan=0.45, length=0.9)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 62)):
            song.note("pad", M.space_pad, beat, 3.8, pitch, 0.5, pan=-0.5 + i * 0.32,
                      legato=1.02, cutoff=1000, attack=0.3, release=1.2)
        song.note("bass", S.pluck, beat, 1.0, R.bass_note(chord[0], 36, 48), 0.6, bright=0.45, body=0.7)
        song.note("bass", S.pluck, beat + 2, 1.0, R.bass_note(chord[0], 36, 48) + 7, 0.45,
                  bright=0.45, body=0.7)
        tones = M.voice(chord, 77)
        for j in range(8):
            song.note("harp", kelp_harp, beat + j * 0.5, 0.25, tones[(j * 3) % len(tones)],
                      0.3 if j % 2 else 0.4, pan=-0.45 + j * 0.12, length=0.6)
        for off in (0, 1.5, 2, 3):
            song.hit("drums", M.sub_pulse(0.5, song.rng, f0=58, length=0.35), beat + off, 0.0)
        bubble_run(song, beat + 1, 3, 0.09, 0.3, vel=0.55)
        bubble_run(song, beat + 3, 3, 0.09, -0.3, vel=0.5)
    ambience = current_wash(song.tr.n, song.rng, lo=600, hi=3500, periods=(16, 8)) * 0.02
    return deep_finish(song, {"lead": 0.42, "sparkle": 0.32, "pad": 0.38, "harp": 0.26,
                              "bass": 0.06, "drums": 0.1, "bubbles": 0.35},
                       "Helmiäisen hohde", "F major",
                       {"deep flute": "original treasure melody", "diving-bell FM chime": "octave sparkle",
                        "kelp harp": "eighth-note figure", "slow pad": "chords",
                        "plucked bass": "roots and fifths", "sub pulse": "quick pattern",
                        "bubble blips": "two runs a bar", "current wash": "bright ambience"},
                       ambience, (0.5 * song.spb, 0.2), peak_db=-3.0)


def render_tension():
    """Low B minor undertow: deep toms, muted harp ostinato, dark flute, sonar."""
    Bm, G, Em, Fs, D = (11, MIN), (7, MAJ), (4, MIN), (6, SUS4), (2, MAJ)
    prog = [Bm, Bm, G, G, Em, Em, Fs, Fs, Bm, D, G, Fs, Em, G, Fs, Fs,
            Bm, Bm, G, Em, D, G, Fs, Fs]
    song = R.Song(bpm=84, beats=96, rng_seed=9731)
    mel = M.make_melody(prog, M.scale_pcs(11, "minor"), 4639, 54, 71, 62,
                        rhythm_ids=[2, 5, 3, 0])
    for on, du, pitch in mel:
        song.note("lead", deep_flute, on, du, pitch, 0.52, pan=0.15, cutoff=1300, breath=0.06)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 50)):
            song.note("pad", M.space_pad, beat, 3.8, pitch, 0.55, pan=-0.5 + i * 0.4,
                      legato=1.02, cutoff=420, attack=0.6, release=1.3)
        root = R.bass_note(chord[0], 31, 43)
        for j, interval in enumerate((0, 0, 7, 0, 12, 0, 7, 1)):
            song.note("harp", kelp_harp, beat + j * 0.5, 0.3, root + 12 + interval,
                      0.4 if j % 2 == 0 else 0.26, pan=-0.1, length=0.45)
        song.hit("drums", S.tom(0.75, song.rng, pitch=55, length=0.9), beat, 0.0)
        song.hit("drums", S.tom(0.45, song.rng, pitch=68, length=0.6), beat + 1.5, -0.2)
        if bar % 2:
            song.hit("drums", S.tom(0.5, song.rng, pitch=62, length=0.6), beat + 3, 0.2)
        if bar % 4 == 0:
            song.note("bells", sonar_ping, beat + 2, 0.5, root + 36, 0.5, pan=0.4, length=2.2)
    ambience = current_wash(song.tr.n, song.rng, lo=50, hi=600, depth=0.9, periods=(12, 5)) * 0.06
    return deep_finish(song, {"lead": 0.35, "pad": 0.32, "harp": 0.15, "drums": 0.12, "bells": 0.5},
                       "Pohjavirran varjo", "B minor",
                       {"dark deep flute": "original restrained melody", "dark pad": "minor chords",
                        "muted kelp harp": "low repeating pulse", "deep toms": "heavy beat",
                        "sonar ping": "every fourth bar", "low current": "ambience"},
                       ambience, (0.75 * song.spb, 0.2), peak_db=-2.2)


# ============================================================ effects
def mix(parts, seconds):
    out = np.zeros((2, int(seconds * SR)))
    for signal, start, pan, gain in parts:
        if signal.ndim == 1:
            angle = (pan + 1) * np.pi / 4
            signal = np.vstack([signal * np.cos(angle), signal * np.sin(angle)])
        offset = int(start * SR)
        count = min(signal.shape[1], out.shape[1] - offset)
        if count > 0:
            out[:, offset:offset + count] += signal[:, :count] * gain
    return out


def sfx_coin_gain(rng):
    """Four rising diving-bell notes, a bubble and a sonar top."""
    parts = []
    for i, pitch in enumerate((74, 79, 83, 86)):
        parts.append((diving_bell(mtof(pitch), 0.2, 0.9, length=0.75), i * 0.07, (i - 1.5) * 0.2, 0.8))
    parts.append((bubble(0.8, rng, f0=900), 0.2, -0.3, 0.6))
    parts.append((sonar_ping(mtof(98), 0.1, 0.6, length=0.6), 0.26, 0.3, 0.45))
    return S.oneshot(mix(parts, 0.9), -3.0, fade_out=0.08)


def sfx_undertow(rng):
    """An undertow sweeps the purse away: a swirling low current, a burst of
    bubbles and a falling flute line."""
    duration = 2.0
    count = int(duration * SR)
    t = np.arange(count) / SR
    w = rng.standard_normal(count)
    swirl = np.zeros(count)
    centers = [180, 420, 900, 520, 240]
    pos = np.clip(t / 1.6, 0, 1) * (len(centers) - 1)
    for i, c in enumerate(centers):
        g = np.clip(1 - np.abs(pos - i), 0, 1)
        swirl += S.fft_filter(w, lo=c * 0.6, hi=c * 1.7) * g
    swirl *= np.sin(np.pi * np.clip(t / 1.8, 0, 1)) ** 1.2 * (0.6 + 0.4 * np.sin(TWO_PI * 3 * t) ** 2)
    surge = S.fft_filter(rng.standard_normal(count), lo=30, hi=160) * np.exp(-((t - 0.5) / 0.35) ** 2)
    parts = [(swirl, 0.0, -0.2, 0.6), (surge, 0.0, 0.0, 1.0)]
    for i in range(14):
        parts.append((bubble(0.7, rng), 0.15 + i * 0.06 + float(rng.uniform(0, 0.03)),
                      float(rng.uniform(-0.6, 0.6)), 0.6))
    for i, pitch in enumerate((76, 72, 69, 64, 60)):
        parts.append((deep_flute(mtof(pitch), 0.15, 0.8, rng=rng, breath=0.02, cutoff=1800),
                      0.75 + i * 0.13, -0.2 + 0.1 * i, 0.6))
    return S.oneshot(mix(parts, duration), -3.0, fade_out=0.25)


def sfx_balloon(rng):
    """The bubble craft lifts off: a soft air puff, a rising stream of bubbles
    and two sonar blips."""
    duration = 1.9
    count = int(duration * SR)
    t = np.arange(count) / SR
    puff = S.fft_filter(rng.standard_normal(count), lo=60, hi=700)
    puff *= np.exp(-t / 0.3) * np.clip(t / 0.02, 0, 1)
    f = 260 * 2 ** (t / duration)
    tone = np.sin(TWO_PI * np.cumsum(f) / SR) * 0.05 * np.sin(np.pi * t / duration)
    parts = [(puff, 0, 0, 0.8), (tone, 0, -0.1, 1.0)]
    for i in range(18):
        start = 0.1 + i * 0.075 + float(rng.uniform(0, 0.02))
        parts.append((bubble(0.6, rng, f0=450 + 40 * i), start, float(rng.uniform(-0.5, 0.5)), 0.55))
    for start, pitch in ((0.45, 81), (0.7, 88)):
        parts.append((sonar_ping(mtof(pitch), 0.3, 0.7, length=1.0), start, 0.0, 0.6))
    return S.oneshot(mix(parts, duration), -3.0, fade_out=0.16)


def sfx_win(rng):
    """A short original fanfare: bell run, flute call, bubble roll, warm chord."""
    parts = []
    for i, pitch in enumerate((65, 69, 72, 77, 81, 84)):
        parts.append((diving_bell(mtof(pitch), 0.3, 0.9, length=1.6), i * 0.09, (i - 2.5) * 0.16, 0.8))
    for start, dur, pitch in ((0.6, 0.25, 77), (0.85, 0.25, 81), (1.1, 1.2, 84)):
        parts.append((deep_flute(mtof(pitch), dur, 0.85, rng=rng), start, 0.1, 1.0))
    for i in range(10):
        parts.append((bubble(0.7, rng, f0=600 + 70 * i), 0.55 + i * 0.06, (i % 2) * 0.5 - 0.25, 0.6))
    for i in range(6):
        parts.append((M.sub_pulse(0.5 + i * 0.05, rng, f0=66 + 6 * (i % 3), length=0.3), 0.55 + i * 0.09,
                      0.0, 0.6))
    for pitch in (53, 57, 60, 65, 69):
        parts.append((M.space_pad(mtof(pitch), 1.2, 0.7, rng=rng, cutoff=1100,
                                  attack=0.24, release=0.8), 1.1, (pitch - 61) / 16, 1.4))
    return S.oneshot(mix(parts, 3.2), -3.0, fade_out=0.45)


MUSIC = {
    "music-menu": render_menu,
    "music-main": render_main,
    "music-treasure": render_treasure,
    "music-tension": render_tension,
}
SFX = {
    "sfx-dice-roll": lambda _rng: Layered.dice_roll(),
    "sfx-coin-flip": lambda _rng: Layered.coin_flip(),
    "sfx-coin-gain": sfx_coin_gain,
    "sfx-undertow": sfx_undertow,
    "sfx-balloon": sfx_balloon,
    "sfx-win-fanfare": sfx_win,
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wav-dir", required=True)
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args()
    output = pathlib.Path(args.wav_dir)
    output.mkdir(parents=True, exist_ok=True)
    info = {}
    for name, function in list(MUSIC.items()) + list(SFX.items()):
        if args.only and name not in args.only:
            continue
        print("rendering", name, flush=True)
        if name in MUSIC:
            audio, metadata = function()
        else:
            audio, metadata = function(np.random.default_rng(zlib.crc32(name.encode()))), {}
        S.write_wav(output / f"{name}.wav", audio)
        metadata["seconds"] = audio.shape[1] / SR
        info[name] = metadata
    (HERE / "render-info.json").write_text(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
