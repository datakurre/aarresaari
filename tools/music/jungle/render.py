#!/usr/bin/env python3
"""Render Viidakkosaari's original jungle soundtrack and sound effects.

Music is generated from fixed-seed original chord progressions and chord-tone
melodies (the moon renderer's `make_melody` walk): no traditional tune, film
or game score is quoted. Instruments are synthesised here: a wooden marimba,
a breathy reed flute, log and hand drums, shakers, a warm pad and synthetic
bird calls. Dice and coin sounds layer the documented CC0 recordings from
tools/sfx/ under synthesised cores; the other effects are pure synthesis.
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
SUS2 = (0, 2, 7)
SUS4 = (0, 5, 7)
MIN7 = (0, 3, 7, 10)
MIN = (0, 3, 7)
MAJ = (0, 4, 7)


# ============================================================ instruments
def marimba(freq, dur, vel=1.0, rng=None, length=1.1, wood=1.0):
    """Wooden bar: fundamental plus the tuned 4th and 10th partials, short decay."""
    n = int(length * SR)
    t = np.arange(n) / SR
    decay = 0.25 + 70.0 / freq
    x = np.sin(TWO_PI * freq * t) * np.exp(-t / decay)
    x += 0.32 * wood * np.sin(TWO_PI * freq * 3.93 * t) * np.exp(-t / (decay * 0.35))
    if freq * 9.2 < 15000:
        x += 0.08 * wood * np.sin(TWO_PI * freq * 9.2 * t) * np.exp(-t / 0.03)
    x *= np.clip(t / 0.002, 0, 1)
    return x * vel * 0.3


def reed_flute(freq, dur, vel=1.0, rng=None):
    """Breathy bamboo flute: soft harmonics, slow vibrato and a chiff."""
    n_hold = int(dur * SR)
    rel = 0.14
    n = n_hold + int(rel * SR) + 1
    x = S.additive(freq, n, [1.0, 0.26, 0.09, 0.04], vib=0.005, vib_rate=4.6,
                   vib_delay=0.22, rng=rng)
    noise = rng.standard_normal(n)
    breath = S.fft_filter(noise, lo=freq * 0.9, hi=freq * 4) * 0.22
    t = np.arange(n) / SR
    chiff = 1 + 3.0 * np.exp(-t / 0.03)
    env = S.adsr(n_hold, 0.06, 0.1, 0.82, rel, n)
    return (x + breath * chiff) * env * vel * 0.3


def log_drum(vel=1.0, rng=None, pitch=180.0, length=0.45):
    """Slit log drum: a hollow wooden tone with a quick pitch fall."""
    n = int(length * SR)
    t = np.arange(n) / SR
    f = pitch * (1 + 0.12 * np.exp(-t / 0.02))
    x = np.sin(TWO_PI * np.cumsum(f) / SR) * np.exp(-t / 0.12)
    x += 0.3 * np.sin(TWO_PI * np.cumsum(f * 2.4) / SR) * np.exp(-t / 0.04)
    x += S.fft_filter(rng.standard_normal(n), lo=400, hi=3000) * np.exp(-t / 0.006) * 0.25
    return x * np.clip(t / 0.0015, 0, 1) * vel * 0.5


def bird(rng, vel=1.0, kind=0):
    """A short synthetic bird call: two to four fast upward or trilled sweeps."""
    parts = []
    count = int(rng.integers(2, 5))
    base = float(rng.uniform(2300, 3600))
    for i in range(count):
        length = float(rng.uniform(0.05, 0.11))
        n = int(length * SR)
        t = np.arange(n) / SR
        if kind == 0:
            f = base * (1 + 0.45 * t / length)
        else:
            f = base * (1 + 0.12 * np.sin(TWO_PI * 38 * t))
        x = np.sin(TWO_PI * np.cumsum(f) / SR) * np.sin(np.pi * t / length) ** 2
        parts.append((x, i * (length + 0.035)))
    total = int((parts[-1][1] + 0.15) * SR)
    out = np.zeros(total)
    for x, start in parts:
        s = int(start * SR)
        out[s:s + len(x)] += x
    return out * vel * 0.12


def canopy(n, rng, lo=900, hi=5200, depth=0.6, periods=(17, 7)):
    """Loopable leafy air (circular filtered noise with whole-number swells)."""
    return M.cosmic_wind(n, rng, lo=lo, hi=hi, depth=depth, periods=periods)


def jungle_finish(song, sends, title, key, instruments, ambience, delay, peak_db=-2.5, drive_db=0.0):
    audio = R.mixdown(song, sends, delay=delay, ambience=ambience, peak_db=peak_db)
    if drive_db:
        # Pointwise tanh soft limit (keeps the circular loop seamless) to tame
        # drum transients, then back to the same peak level.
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


def add_birds(song, beats, seed):
    rng = np.random.default_rng(seed)
    for beat in beats:
        song.hit("birds", bird(rng, 0.8, kind=int(rng.integers(0, 2))), beat,
                 float(rng.uniform(-0.8, 0.8)))


# ============================================================ music
def render_menu():
    """Calm canopy welcome in F major: marimba, reed flute and soft log drums."""
    F, Bb, C, Dm, Gm = (5, MAJ7), (10, ADD9), (0, SUS4), (2, MIN7), (7, MIN7)
    prog = [F, Bb, C, F, Dm, Bb, Gm, C, F, Bb, C, Dm, Bb, C, F, F]
    song = R.Song(bpm=76, beats=64, rng_seed=2611)
    mel = M.make_melody(prog, M.scale_pcs(5, "major"), 913, 69, 86, 77)
    for on, du, pitch in mel:
        song.note("lead", reed_flute, on, du, pitch, 0.62, pan=-0.1)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 58)):
            song.note("pad", M.space_pad, beat, 4, pitch, 0.5, pan=-0.5 + i * 0.33,
                      legato=1.0, cutoff=700, attack=0.9, release=1.6)
        song.note("bass", M.deep_bass, beat, 3.6, R.bass_note(chord[0], 36, 48), 0.5)
        tones = M.voice(chord, 72)
        for j, step in enumerate((0, 1, 1.5, 2.5, 3)):
            song.note("marimba", marimba, beat + step, 0.4, tones[(j + bar) % len(tones)],
                      0.5 if j == 0 else 0.36, pan=0.4 - j * 0.15)
        song.hit("drums", log_drum(0.5, song.rng, pitch=150), beat, -0.2)
        song.hit("drums", log_drum(0.3, song.rng, pitch=200), beat + 2.5, 0.2)
    add_birds(song, [5.5, 22, 37.5, 53], 41)
    ambience = canopy(song.tr.n, song.rng, periods=(14, 7)) * 0.03
    return jungle_finish(song, {"lead": 0.4, "pad": 0.4, "marimba": 0.3, "bass": 0.08,
                                "drums": 0.15, "birds": 0.5},
                         "Lehvästön aamu", "F major",
                         {"reed flute": "original melody", "marimba": "five-note bar figure",
                          "warm pad": "held chords", "deep bass": "roots",
                          "log drums": "two soft strokes a bar", "synthetic birds": "sparse calls",
                          "leafy air": "ambience"},
                         ambience, (0.75 * song.spb, 0.22), peak_db=-2.6)


def render_main():
    """Walking jungle groove in A minor (dorian colour) with marimba and hand drums."""
    Am, G, F, C, Em, D = (9, MIN7), (7, ADD9), (5, MAJ7), (0, MAJ), (4, MIN7), (2, MAJ)
    prog = [Am, G, F, G, Am, C, D, Em, Am, G, F, C, D, Em, Am, Am,
            F, G, Am, C, D, G, Em, Am]
    song = R.Song(bpm=96, beats=96, rng_seed=4127)
    mel = M.make_melody(prog, M.scale_pcs(9, "dorian"), 557, 64, 84, 72)
    for on, du, pitch in mel:
        song.note("lead", marimba, on, du, pitch, 0.72, pan=0.1, length=1.0)
        if du >= 1.5:
            song.note("lead", reed_flute, on, du, pitch + 12, 0.25, pan=-0.2)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 58)):
            song.note("pad", M.space_pad, beat, 4, pitch, 0.42, pan=-0.5 + i * 0.32,
                      legato=1.0, cutoff=650, attack=0.4, release=1.2)
        root = R.bass_note(chord[0], 33, 45)
        for off, interval, v in ((0, 0, 0.7), (1.5, 0, 0.45), (2.5, 7, 0.5), (3.5, 12, 0.35)):
            song.note("bass", S.pluck, beat + off, 0.5, root + interval, v, bright=0.5, body=0.6)
        tones = M.voice(chord, 79)
        for j in range(4):
            song.note("marimba", marimba, beat + 0.5 + j, 0.3, tones[(j * 2 + bar) % len(tones)],
                      0.3, pan=0.5 - 0.3 * j, length=0.6)
        song.hit("drums", S.tom(0.36, song.rng, pitch=95, length=0.5), beat, -0.15)
        song.hit("drums", S.bodhran(0.28, song.rng, low=False, length=0.3), beat + 1, 0.25)
        song.hit("drums", S.tom(0.26, song.rng, pitch=130, length=0.4), beat + 2.5, 0.1)
        song.hit("drums", S.bodhran(0.25, song.rng, low=False, length=0.3), beat + 3, 0.25)
        for k in range(8):
            song.hit("shaker", S.shaker(0.55 if k % 2 else 0.35, song.rng), beat + k * 0.5,
                     0.35)
    add_birds(song, [10.5, 41, 70.5], 97)
    ambience = canopy(song.tr.n, song.rng, periods=(19, 8)) * 0.025
    return jungle_finish(song, {"lead": 0.35, "pad": 0.35, "marimba": 0.25, "bass": 0.06,
                                "drums": 0.12, "shaker": 0.1, "birds": 0.5},
                         "Polku lehvästössä", "A dorian",
                         {"marimba": "original walking melody", "reed flute": "octave doubling on long notes",
                          "plucked bass": "syncopated roots", "warm pad": "chords",
                          "toms and hand drum": "walking beat", "shaker": "eighth notes",
                          "synthetic birds": "occasional calls", "leafy air": "ambience"},
                         ambience, (0.5 * song.spb, 0.16), drive_db=4.0)


def render_treasure():
    """Bright, sunlit C major figure: high marimba, flute and quick log drums."""
    C, F, G, Am, Dm = (0, ADD9), (5, MAJ7), (7, SUS4), (9, MIN7), (2, MIN7)
    prog = [C, F, G, C, Am, Dm, G, G, C, F, Am, G, F, G, C, C]
    song = R.Song(bpm=104, beats=64, rng_seed=6091)
    mel = M.make_melody(prog, M.scale_pcs(0, "major"), 731, 72, 91, 79,
                        rhythm_ids=[1, 4, 0, 3])
    for on, du, pitch in mel:
        song.note("lead", reed_flute, on, du, pitch, 0.66, pan=0.05)
        song.note("sparkle", marimba, on, 0.3, pitch + 12, 0.28, pan=0.45, length=0.7)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 62)):
            song.note("pad", M.space_pad, beat, 3.8, pitch, 0.5, pan=-0.5 + i * 0.32,
                      legato=1.02, cutoff=1000, attack=0.3, release=1.2)
        song.note("bass", S.pluck, beat, 1.0, R.bass_note(chord[0], 36, 48), 0.6, bright=0.5, body=0.6)
        song.note("bass", S.pluck, beat + 2, 1.0, R.bass_note(chord[0], 36, 48) + 7, 0.45,
                  bright=0.5, body=0.6)
        tones = M.voice(chord, 76)
        for j in range(8):
            song.note("marimba", marimba, beat + j * 0.5, 0.25, tones[(j * 3) % len(tones)],
                      0.32 if j % 2 else 0.42, pan=-0.45 + j * 0.12, length=0.55)
        for off, p in ((0, 170), (0.75, 230), (1.5, 200), (2, 170), (3, 230), (3.5, 260)):
            song.hit("drums", log_drum(0.42, song.rng, pitch=p), beat + off, (p - 210) / 120)
    add_birds(song, [3.5, 19, 35.5, 50], 223)
    ambience = canopy(song.tr.n, song.rng, lo=1400, hi=6500, periods=(16, 9)) * 0.02
    return jungle_finish(song, {"lead": 0.4, "sparkle": 0.3, "pad": 0.38, "marimba": 0.25,
                                "bass": 0.06, "drums": 0.12, "birds": 0.5},
                         "Auringon aukio", "C major",
                         {"reed flute": "original treasure melody", "high marimba": "octave sparkle",
                          "marimba": "eighth-note figure", "warm pad": "chords",
                          "plucked bass": "roots and fifths", "log drums": "quick pattern",
                          "synthetic birds": "calls", "leafy air": "ambience"},
                         ambience, (0.5 * song.spb, 0.2), peak_db=-3.0)


def render_tension():
    """Low D minor pulse: deep toms, muted marimba and a sparse low flute."""
    Dm, Bb, Gm, A, C = (2, MIN), (10, MAJ), (7, MIN), (9, SUS4), (0, MAJ)
    prog = [Dm, Dm, Bb, Bb, Gm, Gm, A, A, Dm, C, Bb, A, Gm, Bb, A, A,
            Dm, Dm, Bb, Gm, C, Bb, A, A]
    song = R.Song(bpm=92, beats=96, rng_seed=8347)
    mel = M.make_melody(prog, M.scale_pcs(2, "minor"), 977, 57, 74, 65,
                        rhythm_ids=[2, 5, 3, 0])
    for on, du, pitch in mel:
        song.note("lead", reed_flute, on, du, pitch, 0.52, pan=0.15)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 52)):
            song.note("pad", M.space_pad, beat, 3.8, pitch, 0.55, pan=-0.5 + i * 0.4,
                      legato=1.02, cutoff=480, attack=0.6, release=1.3)
        root = R.bass_note(chord[0], 31, 43)
        for j, interval in enumerate((0, 0, 7, 0, 12, 0, 7, 0)):
            song.note("marimba", marimba, beat + j * 0.5, 0.3, root + 12 + interval,
                      0.4 if j % 2 == 0 else 0.26, pan=-0.1, length=0.45, wood=0.5)
        song.hit("drums", S.tom(0.75, song.rng, pitch=62, length=0.8), beat, 0.0)
        song.hit("drums", S.tom(0.45, song.rng, pitch=75, length=0.6), beat + 1.5, -0.2)
        if bar % 2:
            song.hit("drums", S.tom(0.5, song.rng, pitch=70, length=0.6), beat + 3, 0.2)
        for off in (1, 3):
            song.hit("shaker", S.shaker(0.35, song.rng, length=0.16), beat + off, 0.3)
    ambience = canopy(song.tr.n, song.rng, lo=150, hi=1200, depth=0.85, periods=(12, 5)) * 0.045
    return jungle_finish(song, {"lead": 0.35, "pad": 0.32, "marimba": 0.15, "drums": 0.12,
                                "shaker": 0.1},
                         "Varjojen polku", "D minor",
                         {"low reed flute": "original restrained melody", "dark pad": "minor chords",
                          "muted marimba": "low repeating pulse", "deep toms": "heavy beat",
                          "shaker": "off-beats", "low wind": "ambience"},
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
    """Three rising marimba notes and a bright bell top."""
    parts = []
    for i, pitch in enumerate((79, 84, 88, 91)):
        parts.append((marimba(mtof(pitch), 0.2, 0.9, length=0.7), i * 0.07, (i - 1.5) * 0.2, 0.8))
    parts.append((M.glass(mtof(103), 0.1, 0.6, length=0.6), 0.25, 0.3, 0.35))
    return S.oneshot(mix(parts, 0.85), -3.0, fade_out=0.08)


def sfx_monkeys(rng):
    """Original synthetic monkey chatter, a leaf rustle, and a falling marimba line."""
    duration = 1.9
    count = int(duration * SR)
    t = np.arange(count) / SR
    rustle = S.fft_filter(rng.standard_normal(count), lo=1500, hi=7000)
    rustle *= np.sin(np.pi * np.clip(t / 1.2, 0, 1)) ** 2 * (0.6 + 0.4 * np.sin(TWO_PI * 13 * t) ** 2)
    parts = [(rustle, 0.0, 0.3, 0.35)]
    for i in range(6):
        length = float(rng.uniform(0.07, 0.12))
        n = int(length * SR)
        tt = np.arange(n) / SR
        f0 = float(rng.uniform(700, 1000))
        f = f0 * (1 + 0.8 * np.sin(np.pi * tt / length))
        voice = np.zeros(n)
        for k, a in ((1, 1.0), (2, 0.5), (3, 0.25)):
            voice += a * np.sin(TWO_PI * k * np.cumsum(f) / SR)
        voice *= np.sin(np.pi * tt / length) ** 1.5
        parts.append((voice * 0.18, 0.05 + i * 0.13, float(rng.uniform(-0.6, 0.6)), 0.8))
    for i, pitch in enumerate((74, 70, 67, 62)):
        parts.append((marimba(mtof(pitch), 0.3, 0.8, length=0.8), 0.9 + i * 0.12, -0.2, 0.7))
    return S.oneshot(mix(parts, duration), -3.0, fade_out=0.2)


def sfx_balloon(rng):
    """A warm burner puff, a rising breeze and two bird calls."""
    duration = 1.9
    count = int(duration * SR)
    t = np.arange(count) / SR
    puff = S.fft_filter(rng.standard_normal(count), lo=70, hi=950)
    puff *= np.exp(-t / 0.28) * np.clip(t / 0.015, 0, 1)
    rising = S.fft_filter(rng.standard_normal(count), lo=900, hi=5000)
    rising *= np.sin(np.pi * np.clip(t / duration, 0, 1)) ** 1.5
    parts = [(puff, 0, 0, 0.8), (rising, 0, 0.25, 0.12)]
    parts.append((bird(rng, 1.0, kind=0), 0.55, 0.5, 1.4))
    parts.append((bird(rng, 1.0, kind=1), 1.0, -0.4, 1.2))
    for start, pitch in ((0.35, 72), (0.5, 79)):
        parts.append((marimba(mtof(pitch), 0.3, 0.7, length=0.8), start, 0.0, 0.6))
    return S.oneshot(mix(parts, duration), -3.0, fade_out=0.16)


def sfx_win(rng):
    """A short original fanfare: marimba run, flute call, log-drum roll, warm chord."""
    parts = []
    for i, pitch in enumerate((72, 76, 79, 84, 88, 91)):
        parts.append((marimba(mtof(pitch), 0.3, 0.9, length=0.9), i * 0.09, (i - 2.5) * 0.16, 0.8))
    for start, dur, pitch in ((0.6, 0.25, 84), (0.85, 0.25, 88), (1.1, 1.2, 91)):
        parts.append((reed_flute(mtof(pitch), dur, 0.8, rng=rng), start, 0.1, 1.2))
    for i in range(8):
        parts.append((log_drum(0.5 + i * 0.05, rng, pitch=160 + 12 * (i % 3)), 0.55 + i * 0.07,
                      (i % 2) * 0.4 - 0.2, 0.7))
    for pitch in (60, 64, 67, 72, 76):
        parts.append((M.space_pad(mtof(pitch), 1.2, 0.7, rng=rng, cutoff=1100,
                                  attack=0.24, release=0.8), 1.1, (pitch - 68) / 16, 1.4))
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
    "sfx-monkeys": sfx_monkeys,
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
