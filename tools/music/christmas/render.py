#!/usr/bin/env python3
"""Render Joulusaari's original winter soundtrack and sound effects.

Music is generated from fixed-seed original chord progressions and melodies.
Dice and coin sounds combine the existing synthesised cores with documented
CC0 recordings; the remaining effects are synthesised from scratch.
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


MAJ7 = (0, 4, 7, 11)
ADD9 = (0, 4, 7, 14)
SUS2 = (0, 2, 7)
SUS4 = (0, 5, 7)
MIN7 = (0, 3, 7, 10)
MIN = (0, 3, 7)
MAJ = (0, 4, 7)


def winter_finish(song, sends, title, key, instruments, ambience, delay, peak_db=-2.5):
    audio = R.mixdown(song, sends, delay=delay, ambience=ambience, peak_db=peak_db)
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


def render_menu():
    """Quiet welcome in G major: celesta, held chords, and small bell replies."""
    G, C, D, Em, Am = (7, MAJ7), (0, ADD9), (2, SUS4), (4, MIN7), (9, SUS2)
    prog = [G, C, D, G, Em, C, G, D, G, C, D, Em, C, D, G, G]
    song = R.Song(bpm=74, beats=64, rng_seed=1421)
    mel = M.make_melody(prog, M.scale_pcs(7, "major"), 271, 74, 91, 81)
    for on, du, pitch in mel:
        song.note("lead", M.glass, on, du, pitch, 0.72, pan=-0.08, length=2.2)
        if on % 8 == 0:
            song.note("lead", M.fm_bell, on + 0.5, max(0.5, du - 0.4), pitch + 12, 0.22,
                      pan=0.36, bright=0.45, length=1.5)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        if bar % 2 == 0:
            for i, pitch in enumerate(M.voice(chord, 62)):
                song.note("pad", M.space_pad, beat, 8, pitch, 0.67, pan=-0.55 + i * 0.35,
                          legato=1.0, cutoff=820, attack=1.3, release=2.3)
            song.note("bass", M.deep_bass, beat, 7.8, R.bass_note(chord[0], 36, 48), 0.55,
                      legato=1.0)
        tones = M.voice(chord, 77)
        for step in (0, 1.5, 2.5):
            song.note("plucks", M.arp_pluck, beat + step, 0.45, tones[int(step * 2) % len(tones)],
                      0.34, pan=0.48 - step * 0.18, warmth=0.72, length=0.65)
        if bar % 2 == 0:
            song.hit("pulse", M.sub_pulse(0.35, song.rng, f0=56, length=0.6), beat, 0.0, 0.45)
    ambience = M.cosmic_wind(song.tr.n, song.rng, lo=500, hi=2800, periods=(15, 7)) * 0.035
    return winter_finish(song, {"lead": 0.48, "pad": 0.42, "plucks": 0.35, "bass": 0.1, "pulse": 0.1},
                         "Hiljainen ilta", "G major",
                         {"glass bells": "original melody", "FM bell": "sparse replies",
                          "soft pad": "slow chords", "synth pluck": "three-note bar pattern",
                          "deep bass and pulse": "quiet roots", "filtered wind": "low ambience"},
                         ambience, (0.75 * song.spb, 0.24), peak_db=-2.6)


def render_main():
    """Moving winter walk in D major with a gentle pizzicato pulse."""
    D, G, A, Bm, Em, Fsm = (2, MAJ7), (7, ADD9), (9, SUS2), (11, MIN7), (4, MIN7), (6, MIN)
    prog = [D, G, A, D, Bm, G, D, A, D, G, A, Bm, G, A, D, D,
            Bm, G, D, A, Em, G, A, D]
    song = R.Song(bpm=88, beats=96, rng_seed=3842)
    mel = M.make_melody(prog, M.scale_pcs(2, "major"), 419, 68, 87, 76)
    for on, du, pitch in mel:
        if on % 8 in (0, 1):
            song.note("lead", M.fm_bell, on, du, pitch, 0.68, pan=0.12,
                      bright=0.72, length=2.25)

        else:
            song.note("lead", M.glass, on, du, pitch, 0.68, pan=0.12, length=2.25)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        if bar == 0 or prog[bar - 1] != chord:
            span = 1
            while bar + span < len(prog) and prog[bar + span] == chord:
                span += 1
            for i, pitch in enumerate(M.voice(chord, 60)):
                song.note("pad", M.space_pad, beat, 4 * span, pitch, 0.6, pan=-0.5 + i * 0.32,
                          legato=1.0, cutoff=760, attack=0.45, release=1.7)
        root = R.bass_note(chord[0], 34, 46)
        song.note("bass", M.deep_bass, beat, 1.3, root, 0.7)
        song.note("bass", M.deep_bass, beat + 2, 1.2, root + (7 if bar % 2 else 12), 0.5)
        tones = M.voice(chord, 75)
        for j in range(8):
            pitch = tones[(j * 3 + bar) % len(tones)]
            song.note("plucks", M.arp_pluck, beat + j * 0.5, 0.4, pitch, 0.35 if j % 2 else 0.46,
                      pan=-0.4 + j * 0.11, warmth=0.9, length=0.55)
        song.hit("pulse", M.sub_pulse(0.5, song.rng, f0=58, length=0.55), beat, 0.0, 0.7)
        for off in (1, 3):
            song.hit("taps", M.tick(0.35, song.rng, length=0.07), beat + off, 0.18 if off == 1 else -0.18)
    ambience = M.cosmic_wind(song.tr.n, song.rng, lo=650, hi=3600, periods=(19, 8)) * 0.025
    return winter_finish(song, {"lead": 0.42, "pad": 0.38, "plucks": 0.3, "bass": 0.09,
                                "pulse": 0.1, "taps": 0.16},
                         "Lumipolku", "D major",
                         {"glass / FM bells": "original walking melody", "synth pluck": "light eighth notes",
                          "soft pad": "held chords", "deep bass": "roots and fifths",
                          "pulse and filtered taps": "gentle walking beat", "filtered wind": "ambience"},
                         ambience, (0.5 * song.spb, 0.18))


def render_treasure():
    """Warm candlelit sparkle in C major, with a bright original bell figure."""
    C, F, G, Am, Dm, Em = (0, MAJ7), (5, ADD9), (7, SUS4), (9, MIN7), (2, MIN7), (4, MIN7)
    prog = [C, G, Am, F, C, Dm, G, G, C, Em, F, F, Dm, G, C, C]
    song = R.Song(bpm=68, beats=64, rng_seed=5077)
    mel = M.make_melody(prog, M.scale_pcs(0, "major"), 622, 76, 94, 84)
    for on, du, pitch in mel:
        song.note("lead", M.glass, on, du, pitch, 0.78, pan=0.05, length=2.65)
        if on >= 32 or du >= 2:
            song.note("sparkle", M.fm_bell, on + 0.18, max(0.35, du - 0.3), pitch + 12, 0.28,
                      pan=0.42, bright=0.58, length=1.8)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 64)):
            song.note("pad", M.space_pad, beat, 3.8, pitch, 0.6, pan=-0.5 + i * 0.32,
                      legato=1.02, cutoff=1150, attack=0.45, release=1.5)
        song.note("bass", M.deep_bass, beat, 3.6, R.bass_note(chord[0], 36, 48), 0.52)
        tones = M.voice(chord, 82)
        for j in range(6):
            song.note("plucks", M.arp_pluck, beat + j * (2 / 3), 0.46,
                      tones[(j * 2 + 1) % len(tones)] + (12 if j == 5 else 0), 0.27,
                      pan=0.58 - 0.2 * j, warmth=0.65, length=0.72)
        song.hit("pulse", M.sub_pulse(0.3, song.rng, f0=52, length=0.5), beat, 0.0, 0.55)
    ambience = M.cosmic_wind(song.tr.n, song.rng, lo=950, hi=5500, periods=(16, 9)) * 0.025
    return winter_finish(song, {"lead": 0.5, "sparkle": 0.38, "pad": 0.4, "plucks": 0.32,
                                "bass": 0.08, "pulse": 0.08},
                         "Kynttilätähti", "C major",
                         {"glass bells": "original treasure melody", "FM bell": "high accents",
                          "synth pluck": "six-note sparkle", "soft pad": "warm chords",
                          "deep bass": "quiet roots", "filtered wind": "ambience"},
                         ambience, (0.5 * song.spb, 0.25), peak_db=-3.1)


def render_tension():
    """Restrained E minor loop with a low pulse and a descending bell line."""
    Em, C, Am, B, D = (4, MIN), (0, MAJ), (9, MIN), (11, SUS4), (2, MAJ7)
    prog = [Em, Em, C, C, Am, Am, B, B, Em, D, C, B, Am, C, B, B,
            Em, Em, C, Am, D, C, B, B]
    song = R.Song(bpm=90, beats=96, rng_seed=7213)
    mel = M.make_melody(prog, M.scale_pcs(4, "minor"), 883, 61, 80, 71,
                        rhythm_ids=[2, 0, 5, 3])
    for on, du, pitch in mel:
        song.note("lead", M.fm_bell, on, du, pitch, 0.48, pan=0.15,
                  bright=1.0, ratio=2.2, length=2.0)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 56)):
            song.note("pad", M.space_pad, beat, 3.8, pitch, 0.57, pan=-0.5 + i * 0.4,
                      legato=1.02, cutoff=570, attack=0.65, release=1.4)
        root = R.bass_note(chord[0], 31, 44)
        for j, interval in enumerate((0, 0, 7, 0, 12, 0, 7, 0)):
            song.note("bass", M.arp_pluck, beat + j * 0.5, 0.42, root + interval,
                      0.42 if j % 2 == 0 else 0.29, pan=-0.05, warmth=0.38, length=0.5)
        song.hit("pulse", M.sub_pulse(0.56, song.rng, f0=48, length=0.6), beat, 0.0)
        for off in (1.5, 3.5):
            song.hit("taps", M.tick(0.27, song.rng, length=0.08), beat + off, -0.2)
    ambience = M.cosmic_wind(song.tr.n, song.rng, lo=120, hi=1000, depth=0.85,
                             periods=(12, 5)) * 0.045
    return winter_finish(song, {"lead": 0.36, "pad": 0.34, "bass": 0.12, "pulse": 0.1,
                                "taps": 0.12},
                         "Talvituuli", "E minor",
                         {"low FM bell": "original restrained melody", "dark pad": "slow minor chords",
                          "soft synth pluck": "low repeating pulse", "sub pulse": "sparse beat",
                          "filtered taps": "distant ticks", "low wind": "ambience"},
                         ambience, (0.75 * song.spb, 0.2), peak_db=-2.2)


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
    parts = []
    for i, pitch in enumerate((84, 91, 96, 100)):
        parts.append((M.fm_bell(mtof(pitch), 0.1, 0.8, length=0.75, bright=0.65),
                      i * 0.075, (i - 1.5) * 0.18, 0.52 if i > 1 else 0.75))
    return S.oneshot(mix(parts, 0.85), -3.0, fade_out=0.08)


def sfx_snowstorm(rng):
    """A low, short snow gust with a soft descending minor chord."""
    duration = 2.1
    count = int(duration * SR)
    t = np.arange(count) / SR
    noise = rng.standard_normal(count)
    wind = S.fft_filter(noise, lo=250, hi=3400) * np.sin(np.pi * np.clip(t / duration, 0, 1))
    parts = [(wind, 0.0, -0.18, 0.65)]
    for start, pitch in ((0.55, 59), (0.72, 55), (0.9, 52)):
        parts.append((M.space_pad(mtof(pitch), 0.45, 0.75, rng=rng, cutoff=620,
                                   attack=0.08, release=0.55), start, (pitch - 55) / 18, 1.15))
    return S.oneshot(mix(parts, duration), -3.0, fade_out=0.22)


def sfx_balloon(rng):
    """A small warm burner puff followed by two bright lift chimes."""
    duration = 1.9
    count = int(duration * SR)
    t = np.arange(count) / SR
    puff = S.fft_filter(rng.standard_normal(count), lo=70, hi=950)
    puff *= np.exp(-t / 0.28) * np.clip(t / 0.015, 0, 1)
    parts = [(puff, 0, 0, 0.8)]
    for start, pitch in ((0.42, 76), (0.62, 83), (0.88, 88)):
        parts.append((M.glass(mtof(pitch), 0.1, 0.7, length=1.15), start,
                      (pitch - 82) / 14, 0.72))
    rising = S.fft_filter(rng.standard_normal(count), lo=1200, hi=7000)
    rising *= np.sin(np.pi * np.clip(t / duration, 0, 1)) ** 1.5
    parts.append((rising, 0, 0.25, 0.12))
    return S.oneshot(mix(parts, duration), -3.0, fade_out=0.16)


def sfx_win(rng):
    """A short original bell fanfare that settles into a warm major chord."""
    parts = []
    for i, pitch in enumerate((72, 76, 79, 84, 88, 91)):
        parts.append((M.fm_bell(mtof(pitch), 0.1, 0.78, length=2.4, bright=0.78),
                      i * 0.11, (i - 2.5) * 0.16, 0.62))
    for pitch in (60, 64, 67, 72, 76):
        parts.append((M.space_pad(mtof(pitch), 1.2, 0.7, rng=rng, cutoff=1250,
                                  attack=0.24, release=0.8), 0.62, (pitch - 68) / 16, 1.4))
    for i, pitch in enumerate((96, 100, 103, 107, 110)):
        parts.append((M.glass(mtof(pitch), 0.1, 0.8, length=0.65),
                      0.75 + 0.12 * i, 0.5 - i * 0.22, 0.35))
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
    "sfx-snowstorm": sfx_snowstorm,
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
