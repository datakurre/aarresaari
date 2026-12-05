#!/usr/bin/env python3
"""Render the Marsin kartta (martian) theme's original soundtrack and effects.

Music is generated from fixed-seed original chord progressions and chord-tone
melodies (the moon renderer's `make_melody` walk): no traditional tune, film
or game score is quoted, and there is no sound-alike motif. Instruments are
synthesised here: a soft analogue-style pulse lead, a copper FM bell, a
"dust harp" pluck, low drones, a pulsing sub drum, metal ticks and a filtered
dust-wind. Dice and coin sounds layer the documented CC0 recordings from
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
MADD9 = (0, 3, 7, 14)
SUS2 = (0, 2, 7)
SUS4 = (0, 5, 7)
MIN7 = (0, 3, 7, 10)
MIN = (0, 3, 7)
MAJ = (0, 4, 7)


# ============================================================ instruments
def pulse_lead(freq, dur, vel=1.0, rng=None, width=0.3, cutoff=2400.0):
    """Soft analogue-style pulse lead: band-limited pulse wave, slow vibrato."""
    n_hold = int(dur * SR)
    rel = 0.18
    n = n_hold + int(rel * SR) + 1
    t = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(TWO_PI * 5.1 * t) * np.clip((t - 0.25) / 0.3, 0, 1)
    ph = TWO_PI * np.cumsum(freq * vib) / SR
    x = np.zeros(n)
    for k in range(1, 18):
        if k * freq > 12000:
            break
        a = np.sin(np.pi * k * width) / k * np.exp(-k * freq / cutoff)
        x += a * np.sin(k * ph)
    env = S.adsr(n_hold, 0.04, 0.15, 0.75, rel, n)
    return x * env * vel * 0.28


def copper_bell(freq, dur, vel=1.0, rng=None, length=2.2):
    """Warm metallic FM bell (low ratio, so it reads as copper, not glass)."""
    return M.fm_bell(freq, dur, vel, rng=rng, length=length, bright=0.8, ratio=1.41)


def dust_harp(freq, dur, vel=1.0, rng=None, length=1.2):
    """A dry, slightly detuned pluck with a short noise attack."""
    x = M.arp_pluck(freq, dur, vel, rng=rng, length=length, warmth=0.7)
    n = len(x)
    t = np.arange(n) / SR
    if rng is not None:
        x += S.fft_filter(rng.standard_normal(n), lo=2000, hi=7000) * np.exp(-t / 0.004) * 0.05 * vel
    return x


def metal_tick(vel=1.0, rng=None, length=0.09):
    """A small metallic tick (a rover's instrument clicking)."""
    n = int(length * SR)
    t = np.arange(n) / SR
    f = float(rng.uniform(3100, 3500))
    x = np.sin(TWO_PI * f * t) * np.exp(-t / 0.012) * 0.4
    x += S.fft_filter(rng.standard_normal(n), lo=5000, hi=12000) * np.exp(-t / 0.006)
    return x * vel * 0.12


def dust_wind(n, rng, lo=250, hi=2400, depth=0.75, periods=(11, 5)):
    """Loopable thin-air wind (circular filtered noise with whole-number swells)."""
    return M.cosmic_wind(n, rng, lo=lo, hi=hi, depth=depth, periods=periods)


def martian_finish(song, sends, title, key, instruments, ambience, delay, peak_db=-2.5, drive_db=0.0):
    audio = R.mixdown(song, sends, delay=delay, ambience=ambience, peak_db=peak_db, hp=30.0)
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


# ============================================================ music
def render_menu():
    """Calm dawn over the dunes in E lydian: copper bells, pulse lead, drone."""
    E, Fs, Cs, A, B = (4, MAJ7), (6, ADD9), (1, MIN7), (9, MAJ7), (11, SUS4)
    prog = [E, Fs, E, B, Cs, A, Fs, B, E, Fs, Cs, A, E, Fs, B, E]
    song = R.Song(bpm=72, beats=64, rng_seed=3301)
    mel = M.make_melody(prog, M.scale_pcs(4, "lydian"), 1409, 68, 86, 76)
    for on, du, pitch in mel:
        song.note("lead", pulse_lead, on, du, pitch, 0.55, pan=-0.1, width=0.42, cutoff=1800)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 57)):
            song.note("pad", M.space_pad, beat, 4, pitch, 0.5, pan=-0.5 + i * 0.33,
                      legato=1.0, cutoff=650, attack=1.0, release=1.8)
        song.note("bass", M.deep_bass, beat, 3.6, R.bass_note(chord[0], 36, 48), 0.5)
        tones = M.voice(chord, 79)
        for j, step in enumerate((0, 1.5, 3)):
            song.note("bells", copper_bell, beat + step, 0.4, tones[(j + bar) % len(tones)],
                      0.45 if j == 0 else 0.3, pan=0.45 - j * 0.3)
        song.hit("drums", M.sub_pulse(0.4, song.rng, f0=52), beat, 0.0)
    ambience = dust_wind(song.tr.n, song.rng, periods=(13, 4)) * 0.035
    return martian_finish(song, {"lead": 0.42, "pad": 0.42, "bells": 0.4, "bass": 0.08, "drums": 0.1},
                          "Dyynien aamunkoitto", "E lydian",
                          {"pulse lead": "original melody", "copper FM bells": "three-note bar figure",
                           "slow pad": "held chords", "deep bass": "roots",
                           "sub pulse": "one soft beat a bar", "dust wind": "ambience"},
                          ambience, (0.75 * song.spb, 0.24), peak_db=-2.6)


def render_main():
    """Rolling rover groove in G dorian: dust harp arpeggio, pulse lead, sub drum."""
    Gm, F, Eb, C, Bb, Dm = (7, MIN7), (5, ADD9), (3, MAJ7), (0, MAJ), (10, MAJ7), (2, MIN7)
    prog = [Gm, F, Eb, F, Gm, C, Bb, F, Gm, F, Eb, Dm, C, Bb, Gm, Gm,
            Eb, F, Gm, C, Bb, F, Dm, Gm]
    song = R.Song(bpm=100, beats=96, rng_seed=5233)
    mel = M.make_melody(prog, M.scale_pcs(7, "dorian"), 2287, 62, 82, 70)
    for on, du, pitch in mel:
        song.note("lead", pulse_lead, on, du, pitch, 0.66, pan=0.1)
        if du >= 1.5:
            song.note("lead", copper_bell, on, du, pitch + 12, 0.25, pan=-0.25, length=1.4)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 57)):
            song.note("pad", M.space_pad, beat, 4, pitch, 0.42, pan=-0.5 + i * 0.32,
                      legato=1.0, cutoff=600, attack=0.4, release=1.2)
        root = R.bass_note(chord[0], 31, 43)
        for off, interval, v in ((0, 0, 0.7), (0.75, 12, 0.35), (2, 0, 0.55), (2.75, 7, 0.4), (3.5, 12, 0.3)):
            song.note("bass", S.pluck, beat + off, 0.5, root + interval, v, bright=0.4, body=0.7)
        tones = M.voice(chord, 74)
        for j in range(8):
            song.note("harp", dust_harp, beat + j * 0.5, 0.3, tones[(j + (j // 4)) % len(tones)],
                      0.36 if j % 2 == 0 else 0.26, pan=-0.5 + 0.14 * j, length=0.7)
        song.hit("drums", M.sub_pulse(0.7, song.rng, f0=55, length=0.5), beat, 0.0)
        song.hit("drums", S.tom(0.24, song.rng, pitch=140, length=0.35), beat + 1, 0.25)
        song.hit("drums", M.sub_pulse(0.5, song.rng, f0=55, length=0.4), beat + 2.5, 0.0)
        song.hit("drums", S.tom(0.22, song.rng, pitch=150, length=0.35), beat + 3, -0.25)
        for k in range(8):
            song.hit("ticks", metal_tick(0.8 if k % 2 else 0.5, song.rng), beat + k * 0.5 + 0.25, 0.35)
    ambience = dust_wind(song.tr.n, song.rng, periods=(17, 6)) * 0.025
    return martian_finish(song, {"lead": 0.35, "pad": 0.35, "harp": 0.25, "bass": 0.06,
                                 "drums": 0.1, "ticks": 0.12},
                          "Mönkijän polku", "G dorian",
                          {"pulse lead": "original walking melody",
                           "copper FM bell": "octave doubling on long notes",
                           "dust harp": "eighth-note arpeggio", "plucked bass": "syncopated roots",
                           "slow pad": "chords", "sub pulse and toms": "rolling beat",
                           "metal ticks": "off-beat eighths", "dust wind": "ambience"},
                          ambience, (0.5 * song.spb, 0.16), drive_db=3.0)


def render_treasure():
    """Bright D major lift: high bells, open pulse lead and a quick sub drum."""
    D, G, A, Bm, Em = (2, ADD9), (7, MAJ7), (9, SUS4), (11, MIN7), (4, MIN7)
    prog = [D, G, A, D, Bm, Em, A, A, D, G, Bm, A, G, A, D, D]
    song = R.Song(bpm=108, beats=64, rng_seed=7019)
    mel = M.make_melody(prog, M.scale_pcs(2, "major"), 3061, 71, 90, 78,
                        rhythm_ids=[4, 1, 0, 3])
    for on, du, pitch in mel:
        song.note("lead", pulse_lead, on, du, pitch, 0.6, pan=0.05, width=0.5, cutoff=3000)
        song.note("sparkle", copper_bell, on, 0.3, pitch + 12, 0.24, pan=0.45, length=0.9)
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
            song.note("harp", dust_harp, beat + j * 0.5, 0.25, tones[(j * 3) % len(tones)],
                      0.3 if j % 2 else 0.4, pan=-0.45 + j * 0.12, length=0.55)
        for off in (0, 1.5, 2, 3):
            song.hit("drums", M.sub_pulse(0.5, song.rng, f0=60, length=0.35), beat + off, 0.0)
        for off in (1, 3):
            song.hit("ticks", metal_tick(1.0, song.rng), beat + off, 0.3)
    ambience = dust_wind(song.tr.n, song.rng, lo=900, hi=4500, periods=(16, 8)) * 0.02
    return martian_finish(song, {"lead": 0.4, "sparkle": 0.3, "pad": 0.38, "harp": 0.25,
                                 "bass": 0.06, "drums": 0.1, "ticks": 0.12},
                          "Kuparinen löytö", "D major",
                          {"pulse lead": "original treasure melody", "copper FM bell": "octave sparkle",
                           "dust harp": "eighth-note figure", "slow pad": "chords",
                           "plucked bass": "roots and fifths", "sub pulse": "quick pattern",
                           "metal ticks": "back beats", "dust wind": "ambience"},
                          ambience, (0.5 * song.spb, 0.2), peak_db=-3.0)


def render_tension():
    """Low C minor storm pulse: deep toms, muted pluck ostinato, dark lead."""
    Cm, Ab, Fm, G, Bb = (0, MIN), (8, MAJ), (5, MIN), (7, SUS4), (10, MAJ)
    prog = [Cm, Cm, Ab, Ab, Fm, Fm, G, G, Cm, Bb, Ab, G, Fm, Ab, G, G,
            Cm, Cm, Ab, Fm, Bb, Ab, G, G]
    song = R.Song(bpm=88, beats=96, rng_seed=9157)
    mel = M.make_melody(prog, M.scale_pcs(0, "minor"), 4421, 55, 72, 63,
                        rhythm_ids=[2, 5, 3, 0])
    for on, du, pitch in mel:
        song.note("lead", pulse_lead, on, du, pitch, 0.5, pan=0.15, width=0.2, cutoff=1200)
    for bar, chord in enumerate(prog):
        beat = bar * 4
        for i, pitch in enumerate(M.voice(chord, 50)):
            song.note("pad", M.space_pad, beat, 3.8, pitch, 0.55, pan=-0.5 + i * 0.4,
                      legato=1.02, cutoff=450, attack=0.6, release=1.3)
        root = R.bass_note(chord[0], 31, 43)
        for j, interval in enumerate((0, 0, 7, 0, 12, 0, 7, 3)):
            song.note("harp", dust_harp, beat + j * 0.5, 0.3, root + 12 + interval,
                      0.4 if j % 2 == 0 else 0.26, pan=-0.1, length=0.45)
        song.hit("drums", S.tom(0.75, song.rng, pitch=58, length=0.8), beat, 0.0)
        song.hit("drums", S.tom(0.45, song.rng, pitch=72, length=0.6), beat + 1.5, -0.2)
        if bar % 2:
            song.hit("drums", S.tom(0.5, song.rng, pitch=66, length=0.6), beat + 3, 0.2)
        for off in (1, 3):
            song.hit("ticks", metal_tick(0.7, song.rng, length=0.12), beat + off, 0.3)
    ambience = dust_wind(song.tr.n, song.rng, lo=120, hi=1000, depth=0.9, periods=(12, 5)) * 0.05
    return martian_finish(song, {"lead": 0.35, "pad": 0.32, "harp": 0.15, "drums": 0.12, "ticks": 0.1},
                          "Pölymyrskyn varjo", "C minor",
                          {"dark pulse lead": "original restrained melody", "dark pad": "minor chords",
                           "muted dust harp": "low repeating pulse", "deep toms": "heavy beat",
                           "metal ticks": "off-beats", "low storm wind": "ambience"},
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
    """Four rising copper bell notes and a high glass top."""
    parts = []
    for i, pitch in enumerate((76, 81, 85, 88)):
        parts.append((copper_bell(mtof(pitch), 0.2, 0.9, length=0.75), i * 0.07, (i - 1.5) * 0.2, 0.8))
    parts.append((M.glass(mtof(100), 0.1, 0.6, length=0.6), 0.26, 0.3, 0.35))
    return S.oneshot(mix(parts, 0.9), -3.0, fade_out=0.08)


def sfx_dust_storm(rng):
    """A dust devil whisks the purse away: rising grit whirl, a falling pulse
    line and a low gust."""
    duration = 2.0
    count = int(duration * SR)
    t = np.arange(count) / SR
    w = rng.standard_normal(count)
    whirl = np.zeros(count)
    centers = [500, 1100, 2400, 1300, 600]
    pos = np.clip(t / 1.6, 0, 1) * (len(centers) - 1)
    for i, c in enumerate(centers):
        g = np.clip(1 - np.abs(pos - i), 0, 1)
        whirl += S.fft_filter(w, lo=c * 0.6, hi=c * 1.7) * g
    whirl *= np.sin(np.pi * np.clip(t / 1.8, 0, 1)) ** 1.2 * (0.7 + 0.3 * np.sin(TWO_PI * 7 * t) ** 2)
    grit = S.fft_filter(rng.standard_normal(count), lo=4000, hi=10000)
    grit *= (rng.random(count) < 0.004) * 1.0
    grit = np.convolve(grit, np.exp(-np.arange(200) / 30.0))[:count]
    grit *= np.sin(np.pi * np.clip(t / 1.6, 0, 1))
    gust = S.fft_filter(rng.standard_normal(count), lo=40, hi=220) * np.exp(-((t - 0.6) / 0.4) ** 2)
    parts = [(whirl, 0.0, -0.2, 0.5), (grit, 0.0, 0.4, 0.25), (gust, 0.0, 0.0, 1.0)]
    for i, pitch in enumerate((74, 70, 67, 62, 58)):
        parts.append((pulse_lead(mtof(pitch), 0.14, 0.8, rng=rng, width=0.25, cutoff=1600),
                      0.75 + i * 0.13, -0.2 + 0.1 * i, 0.55))
    return S.oneshot(mix(parts, duration), -3.0, fade_out=0.25)


def sfx_balloon(rng):
    """A burner puff, a thin rising wind and two soft bell blips."""
    duration = 1.9
    count = int(duration * SR)
    t = np.arange(count) / SR
    puff = S.fft_filter(rng.standard_normal(count), lo=70, hi=900)
    puff *= np.exp(-t / 0.28) * np.clip(t / 0.015, 0, 1)
    rising = S.fft_filter(rng.standard_normal(count), lo=700, hi=4200)
    rising *= np.sin(np.pi * np.clip(t / duration, 0, 1)) ** 1.5
    f = 320 * 2 ** (t / duration)
    tone = np.sin(TWO_PI * np.cumsum(f) / SR) * 0.04 * np.sin(np.pi * t / duration)
    parts = [(puff, 0, 0, 0.8), (rising, 0, 0.25, 0.14), (tone, 0, -0.1, 1.0)]
    for start, pitch in ((0.4, 79), (0.62, 86)):
        parts.append((copper_bell(mtof(pitch), 0.3, 0.7, length=1.0), start, 0.0, 0.6))
    return S.oneshot(mix(parts, duration), -3.0, fade_out=0.16)


def sfx_win(rng):
    """A short original fanfare: bell run, pulse-lead call, sub roll, warm chord."""
    parts = []
    for i, pitch in enumerate((69, 73, 76, 81, 85, 88)):
        parts.append((copper_bell(mtof(pitch), 0.3, 0.9, length=1.6), i * 0.09, (i - 2.5) * 0.16, 0.8))
    for start, dur, pitch in ((0.6, 0.25, 81), (0.85, 0.25, 85), (1.1, 1.2, 88)):
        parts.append((pulse_lead(mtof(pitch), dur, 0.8, rng=rng, width=0.45), start, 0.1, 1.0))
    for i in range(8):
        parts.append((M.sub_pulse(0.5 + i * 0.05, rng, f0=70 + 6 * (i % 3), length=0.3), 0.55 + i * 0.07,
                      (i % 2) * 0.4 - 0.2, 0.7))
    for pitch in (57, 61, 64, 69, 73):
        parts.append((M.space_pad(mtof(pitch), 1.2, 0.7, rng=rng, cutoff=1100,
                                  attack=0.24, release=0.8), 1.1, (pitch - 65) / 16, 1.4))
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
    "sfx-dust-storm": sfx_dust_storm,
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
