#!/usr/bin/env python3
"""Render the Aarrekartta soundtrack and sound effects.

Usage (from the repository root, see tools/music/README.md):
    tools/music/build.sh            # renders WAVs, encodes OGG into static/audio
    python3 tools/music/render.py --wav-dir DIR   # only the WAV rendering step

Everything is synthesised here; no samples or recordings are used.
"""
import argparse
import zlib
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import melodies as M  # noqa: E402
import synth as S  # noqa: E402
from synth import SR, mtof  # noqa: E402

MAJ = (0, 4, 7)
MIN = (0, 3, 7)
DOM7 = (0, 4, 7, 10)


# ------------------------------------------------------------------ helpers
def chord(root_pc, q):
    return (root_pc % 12, q)


def chord_pcs(c):
    r, q = c
    return {(r + i) % 12 for i in q}


def melody_events(mel, transpose=0):
    """[(beat_onset, beats, midi)] for one pass of a melody (beats = quarters)."""
    t = 0.0
    ev = []
    for p, d in mel["notes"]:
        if p is not None:
            ev.append((t, d, p + transpose))
        t += d
    return ev, t


def harmonize(events, length, window, offset, candidates, tonic):
    """Pick one chord per window on a circular grid starting at `offset`."""
    nwin = int(round(length / window))
    result = []
    prev = tonic
    for w in range(nwin):
        a = offset + w * window
        b = a + window
        score = {}
        for c in candidates:
            pcs = chord_pcs(c)
            s = 0.0
            for (on, du, p) in events:
                for shift in (0.0, length, -length):  # wrap-around
                    lo, hi = max(a, on + shift), min(b, on + shift + du)
                    if hi > lo:
                        wgt = hi - lo
                        if abs(on + shift - a) < 1e-6:
                            wgt *= 1.6  # downbeat note matters more
                        s += wgt if p % 12 in pcs else -0.45 * wgt
            s += 0.12 if c == tonic else 0.0
            s += 0.06 if c == prev else 0.0
            score[c] = s
        best = max(candidates, key=lambda c: score[c])
        if w == nwin - 1 and score[tonic] >= score[best] - 0.6:
            best = tonic
        result.append((a, best))
        prev = best
    return result


def voicing(c, center=60):
    """Close-position triad nearest to `center`."""
    r, q = c
    base = [r + i for i in q]
    best = None
    for octv in range(2, 7):
        for inv in range(3):
            notes = sorted(base[inv:] + [x + 12 for x in base[:inv]])
            notes = [x + 12 * octv for x in notes]
            dist = abs(sum(notes) / len(notes) - center)
            if best is None or dist < best[0]:
                best = (dist, notes)
    return best[1]


def bass_note(pc, low=36, high=48):
    n = low + ((pc - low) % 12)
    return n if n < high else n - 12


def third_below(p, scale_pcs):
    """Diatonic third below (two scale steps)."""
    cand = p - 1
    steps = 0
    while steps < 2 and cand > p - 6:
        if cand % 12 in scale_pcs:
            steps += 1
            if steps == 2:
                return cand
        cand -= 1
    return p - 3


class Song:
    def __init__(self, bpm, beats, rng_seed):
        self.spb = 60.0 / bpm
        self.beats = beats
        self.seconds = beats * self.spb
        self.tr = S.Track(self.seconds)
        self.rng = np.random.default_rng(rng_seed)

    def t(self, beat, jitter=0.004):
        return beat * self.spb + self.rng.normal(0, jitter)

    def note(self, bus, inst, beat, beats, midi, vel=1.0, pan=0.0, gain=1.0,
             legato=0.92, **kw):
        v = vel * (1 + self.rng.normal(0, 0.06))
        sig = inst(mtof(midi), beats * self.spb * legato, v, rng=self.rng, **kw)
        self.tr.add(bus, sig, self.t(beat), pan=pan, gain=gain)

    def hit(self, bus, sig, beat, pan=0.0, gain=1.0, jitter=0.003):
        self.tr.add(bus, sig, self.t(beat, jitter), pan=pan, gain=gain)


def mixdown(song, sends, delay=None, hp=35.0, peak_db=-2.5, ambience=None):
    """Sum buses with reverb sends, optional lead delay; returns stereo loop."""
    tr = song.tr
    n = tr.n
    dry = np.zeros((2, n))
    wet_in = np.zeros((2, n))
    stems = {}
    for name in tr.buses:
        x = tr.folded(name)
        if delay is not None and name == "lead":
            x = x + S.circular_delay(x, delay[0], feedback=delay[1], repeats=4)
        stems[name] = x
        dry += x
        wet_in += x * sends.get(name, 0.2)
    if ambience is not None:
        stems["sea-wind"] = ambience
        dry += ambience
        wet_in += ambience * 0.3
    ir = S.make_ir(rt60=1.9, seed=11)
    wet = S.circular_convolve(wet_in, ir) * 0.35
    out = dry + wet
    for ch in range(2):
        out[ch] = S.circular_filter(out[ch], lo=hp)
    out -= out.mean(axis=1, keepdims=True)
    gain = 10 ** (peak_db / 20) / np.max(np.abs(out))
    out *= gain
    song.stem_rms_dbfs = {k: round(S.db(np.sqrt(np.mean((v * gain) ** 2))), 1)
                          for k, v in stems.items()}
    song.stem_peak_dbfs = {k: round(S.db(np.max(np.abs(v * gain))), 1)
                           for k, v in stems.items()}
    return out


def lead_pass(song, mel_ev, base, inst, transpose=0, bus="lead", vel=0.9,
              pan=0.0, gain=1.0, legato=0.92):
    for on, du, p in mel_ev:
        # slight phrasing: notes on the beat a bit louder
        accent = 1.08 if abs(on - round(on)) < 1e-6 else 0.95
        song.note(bus, inst, base + on, du, p + transpose, vel * accent, pan, gain, legato)


# ============================================================ music-tavern
def render_tavern():
    """Drunken Sailor, D dorian, 2/4, polka-ish tavern band."""
    mel = M.DRUNKEN_SAILOR
    ev, L = melody_events(mel)
    passes = 4
    song = Song(bpm=124, beats=L * passes, rng_seed=1)
    Dm, C = chord(2, MIN), chord(0, MAJ)
    harm = harmonize(ev, L, 2.0, 0.0, [Dm, C], Dm)
    rng = song.rng
    for k in range(passes):
        base = k * L
        # --- lead
        if k == 0:
            lead_pass(song, ev, base, S.accordion, 0, pan=-0.1, vel=0.95)
        elif k == 1:
            lead_pass(song, ev, base, S.fiddle, 12, pan=0.15, vel=0.9)
            lead_pass(song, ev, base, S.accordion, 0, bus="chords", pan=-0.2, vel=0.35)
        elif k == 2:
            lead_pass(song, ev, base, S.whistle, 12, pan=0.0, vel=0.9)
        else:
            lead_pass(song, ev, base, S.fiddle, 12, pan=0.2, vel=0.85)
            lead_pass(song, ev, base, S.accordion, 0, pan=-0.25, vel=0.8)
        # --- harmony: oom-pah bass + offbeat accordion chords
        for (a, c) in harm:
            b = base + a
            root = bass_note(c[0], 38, 50)
            fifth = root + 7 if root + 7 < 52 else root - 5
            bvel = 0.7 if k == 2 else 1.0
            song.note("bass", S.pluck, b, 0.9, root, bvel, -0.05, gain=1.0, nharm=16, bright=0.7)
            if k != 2:
                song.note("bass", S.pluck, b + 1, 0.9, fifth, bvel * 0.85, 0.05, nharm=16, bright=0.7)
            vo = voicing(c, 62)
            for off in (0.5, 1.5):
                if k == 2 and off == 0.5:
                    continue
                for i, p in enumerate(vo):
                    song.note("chords", S.accordion, b + off, 0.32, p, 0.42, 0.3 - 0.15 * i)
        # --- percussion: bodhran + tambourine + shaker
        nbars = int(L / 2)
        for bar in range(nbars):
            b = base + bar * 2
            last = bar == nbars - 1
            if k == 2 and bar % 2 == 1:
                song.hit("drums", S.bodhran(0.7, rng, True), b, -0.1)
                continue
            song.hit("drums", S.bodhran(1.0, rng, True), b, -0.1)
            song.hit("drums", S.bodhran(0.45, rng, False), b + 0.5, 0.1)
            song.hit("drums", S.bodhran(0.85, rng, True), b + 1.0, -0.1)
            song.hit("drums", S.bodhran(0.45, rng, False), b + 1.5, 0.1)
            if last or (bar % 8 == 7):
                for s16 in (1.25, 1.75):
                    song.hit("drums", S.bodhran(0.4, rng, False), b + s16, 0.15)
            if k != 2:
                song.hit("drums", S.tambourine(0.8, rng), b + 1.0, 0.35)
            if k in (1, 3):
                for s in range(8):
                    song.hit("drums", S.shaker(0.9 if s % 2 == 0 else 0.55, rng), b + s * 0.25, -0.4)
    amb = S.sea_wind(song.tr.n, rng, lo=180, hi=900, depth=0.5) * 0.06
    amb = np.vstack([amb, np.roll(amb, 2000)])
    out = mixdown(song, {"lead": 0.22, "chords": 0.25, "bass": 0.05, "drums": 0.12},
                  ambience=amb)
    return out, dict(
        stem_rms_dbfs=song.stem_rms_dbfs, stem_peak_dbfs=song.stem_peak_dbfs,
        song=mel["title"], key="D dorian", meter="2/4", bpm=124, passes=passes,
        instruments={
            "accordion lead (pass 1, 4) + offbeat accordion chords": "melody; chord stabs on the 'and' of each beat",
            "fiddle lead (pass 2, 4, octave up)": "melody",
            "tin-whistle lead (pass 3, breakdown)": "melody",
            "plucked bass": "oom-pah: root on beat 1, fifth on beat 2 (quarters)",
            "bodhran": "low on 1 and 2, high taps on the eighth offbeats, 16th pickups at phrase ends",
            "tambourine": "backbeat on 2",
            "shaker": "16ths in passes 2 and 4",
            "sea-wind noise": "quiet bed",
        })


# ============================================================ music-voyage
def render_voyage():
    """Blow the Man Down, F major, 6/8 sailing lilt (main game loop)."""
    mel = M.BLOW_THE_MAN_DOWN
    tp = 2
    ev, L = melody_events(mel, tp)
    passes = 6
    song = Song(bpm=132, beats=L * passes, rng_seed=2)
    F, Bb, C7, Dm, Gm = (chord(5, MAJ), chord(10, MAJ), chord(0, DOM7),
                         chord(2, MIN), chord(7, MIN))
    harm = harmonize(ev, L, 3.0, mel["pickup"], [F, C7, Bb, Dm, Gm], F)
    scale = {0, 2, 4, 5, 7, 9, 10}
    rng = song.rng
    for k in range(passes):
        base = k * L
        full = k in (2, 4)
        if k == 0:
            lead_pass(song, ev, base, S.whistle, 12, vel=0.85)
        elif k == 1:
            lead_pass(song, ev, base, S.fiddle, 0, pan=0.15)
        elif k == 2:
            lead_pass(song, ev, base, S.fiddle, 0, pan=0.2)
            harm_ev = [(o, d, third_below(p, scale)) for o, d, p in ev]
            lead_pass(song, harm_ev, base, S.accordion, 0, pan=-0.25, vel=0.6)
        elif k == 3:
            lead_pass(song, ev, base, S.celesta, 12, vel=0.9, legato=1.0)
            lead_pass(song, ev, base, S.whistle, 0, vel=0.45, pan=-0.2)
        elif k == 4:
            lead_pass(song, ev, base, S.fiddle, 0, pan=0.2)
            lead_pass(song, ev, base, S.accordion, 0, pan=-0.2, vel=0.7)
            lead_pass(song, ev, base, S.whistle, 12, vel=0.4, pan=0.0)
        else:
            lead_pass(song, ev, base, S.fiddle, 0, pan=0.1, vel=0.8)
        for (a, c) in harm:
            b = base + a
            root = bass_note(c[0], 36, 48)
            fifth = root + 7
            song.note("bass", S.pluck, b, 1.4, root, 1.0, 0.0, nharm=16, bright=0.6)
            if k != 3:
                song.note("bass", S.pluck, b + 1.5, 1.4, fifth, 0.8, 0.0, nharm=16, bright=0.6)
            vo = voicing(c, 60)
            if k == 0 or k == 3:
                for i, p in enumerate(vo):
                    song.note("chords", S.pad, b, 3.0, p, 0.9, -0.4 + 0.4 * i, legato=1.0)
            else:
                for off in (0.0, 1.5):
                    for i, p in enumerate(vo):
                        song.note("chords", S.accordion, b + off, 1.3, p,
                                  0.38 if off == 0 else 0.3, 0.35 - 0.2 * i)
            # bodhran 6/8: DUM ta ta DUM ta ta
            pat = [(0.0, 1.0, True), (0.5, 0.3, False), (1.0, 0.5, False),
                   (1.5, 0.8, True), (2.0, 0.3, False), (2.5, 0.5, False)]
            for off, v, low in pat:
                if k == 3 and not low:
                    continue
                song.hit("drums", S.bodhran(v * (1.0 if k != 3 else 0.6), rng, low), b + off,
                         -0.15 if low else 0.15)
            if k != 0:
                for s in range(6):
                    song.hit("drums", S.shaker(0.9 if s % 3 == 0 else 0.5, rng), b + s * 0.5, -0.45)
            if full:
                song.hit("drums", S.tambourine(0.7, rng), b + 1.5, 0.4)
    amb = S.sea_wind(song.tr.n, rng, lo=150, hi=1000, depth=0.7)
    amb = np.vstack([amb, np.roll(amb, 3000)]) * 0.11
    out = mixdown(song, {"lead": 0.3, "chords": 0.3, "bass": 0.06, "drums": 0.14},
                  delay=(0.75 * song.spb, 0.25), ambience=amb)
    return out, dict(
        stem_rms_dbfs=song.stem_rms_dbfs, stem_peak_dbfs=song.stem_peak_dbfs,
        song=mel["title"], key="F major", meter="6/8", bpm="132 (quarter)", passes=passes,
        instruments={
            "tin-whistle / fiddle / accordion / celesta leads": "melody, a different lead each pass; accordion plays a diatonic third below in pass 3",
            "accordion chords": "dotted-quarter chords on 1 and 4 (passes 2,3,5,6)",
            "warm pad": "sustained bar chords in passes 1 and 4",
            "plucked bass": "root on 1, fifth on 4 of each 6/8 bar",
            "bodhran": "DUM-ta-ta-DUM-ta-ta (low on 1 and 4, light taps between)",
            "shaker": "every eighth, accents on 1 and 4 (passes 2-6)",
            "tambourine": "on beat 4 in passes 3 and 5",
            "sea-wind noise": "swelling surf bed; dotted-eighth echo on the lead",
        })


# ========================================================== music-treasure
def render_treasure():
    """Shenandoah, E-flat major, slow and wondering (treasure map)."""
    mel = M.SHENANDOAH
    ev, L = melody_events(mel)
    passes = 2
    song = Song(bpm=64, beats=L * passes, rng_seed=3)
    Eb, Ab, Bb, Cm, Fm = (chord(3, MAJ), chord(8, MAJ), chord(10, MAJ),
                          chord(0, MIN), chord(5, MIN))
    harm = harmonize(ev, L, 2.0, mel["pickup"], [Eb, Ab, Bb, Cm, Fm], Eb)
    rng = song.rng
    for k in range(passes):
        base = k * L
        if k == 0:
            lead_pass(song, ev, base, S.whistle, 12, vel=0.85, legato=0.97)
        else:
            lead_pass(song, ev, base, S.fiddle, 0, vel=0.85, legato=0.97, pan=0.1)
            lead_pass(song, ev, base, S.celesta, 24, vel=0.25, legato=1.0, pan=-0.3)
        for wi, (a, c) in enumerate(harm):
            b = base + a
            root = bass_note(c[0], 36, 48)
            song.note("bass", S.bowed_bass, b, 2.0, root, 0.8, 0.0, legato=0.98)
            vo = voicing(c, 63)
            for i, p in enumerate(vo):
                song.note("chords", S.pad, b, 2.0, p, 0.8, -0.5 + 0.5 * i, legato=1.02)
            # harp arpeggio in eighths: root fifth octave tenth
            arp = [root + 12, root + 19, root + 24, vo[-1] + 12]
            for j, p in enumerate(arp):
                song.note("chords", S.pluck, b + j * 0.5, 0.5, p, 0.45, 0.4 - 0.25 * j,
                          bright=2.0, nharm=14, length=1.2, legato=1.0)
            bar_start = (wi % 2 == 0)
            if bar_start:
                song.hit("drums", S.bodhran(0.45 if k == 0 else 0.6, rng, True), b, 0.0)
                if wi % 4 == 0:
                    song.note("lead", S.celesta, b + 0.5, 1.0, vo[-1] + 24, 0.25, 0.5)
            elif k == 1:
                song.hit("drums", S.bodhran(0.35, rng, True), b, 0.0)
            if k == 1:
                for s in (0.5, 1.5):
                    song.hit("drums", S.shaker(0.4, rng), b + s, -0.5)
    amb = S.sea_wind(song.tr.n, rng, lo=120, hi=800, swell_periods=(15, 6), depth=0.8)
    amb = np.vstack([amb, np.roll(amb, 4000)]) * 0.12
    out = mixdown(song, {"lead": 0.4, "chords": 0.35, "bass": 0.1, "drums": 0.2},
                  delay=(0.75 * song.spb, 0.3), ambience=amb)
    return out, dict(
        stem_rms_dbfs=song.stem_rms_dbfs, stem_peak_dbfs=song.stem_peak_dbfs,
        song=mel["title"], key="E-flat major", meter="4/4 (free)", bpm=64, passes=passes,
        instruments={
            "tin whistle (pass 1) / fiddle + high celesta (pass 2)": "melody",
            "harp (plucked)": "eighth-note arpeggio root-fifth-octave-tenth every half bar",
            "bowed double bass": "half-note roots",
            "string pad": "sustained half-bar chords",
            "celesta sparkle": "one high chord tone every second bar",
            "frame drum (low bodhran)": "soft heartbeat on 1 (pass 2 adds beat 3)",
            "shaker": "soft offbeat eighths (pass 2)",
            "sea-wind noise": "slow swells, with dotted-eighth echo on the lead",
        })


# ============================================================ music-storm
def render_storm():
    """Haul Away Joe, C dorian, 6/8 sea-shanty storm: rolling bodhran, drone,
    wind and thunder. Deliberately NOT a film-score style: no galloping
    string ostinato, no brass melody, steady folk-band instrumentation."""
    mel = M.HAUL_AWAY_JOE
    tp = -2
    ev, L = melody_events(mel, tp)
    passes = 6
    song = Song(bpm=138, beats=L * passes, rng_seed=4)
    Cm, Bb, F, Gm, Eb = (chord(0, MIN), chord(10, MAJ), chord(5, MAJ),
                         chord(7, MIN), chord(3, MAJ))
    harm = harmonize(ev, L, 3.0, mel["pickup"], [Cm, Bb, F, Gm, Eb], Cm)
    rng = song.rng
    scale = {0, 2, 3, 5, 7, 9, 10}
    for k in range(passes):
        base = k * L
        if k == 1:
            lead_pass(song, ev, base, S.fiddle, 0, pan=0.15)
        elif k == 2:
            lead_pass(song, ev, base, S.accordion, 0, pan=-0.2, vel=0.9)
            harm_ev = [(o, d, third_below(p, scale)) for o, d, p in ev]
            lead_pass(song, harm_ev, base, S.fiddle, 0, pan=0.25, vel=0.55)
        elif k == 3:
            lead_pass(song, ev, base, S.whistle, 12, vel=0.7)
        elif k == 4:
            lead_pass(song, ev, base, S.fiddle, 0, pan=0.2)
            lead_pass(song, ev, base, S.accordion, 0, pan=-0.25, vel=0.7)
        nb = len(harm)
        for bi, (a, c) in enumerate(harm):
            b = base + a
            root = bass_note(c[0], 33, 45)
            # sustained bowed bass, one long note per bar (+ fifth drone)
            song.note("bass", S.bowed_bass, b, 3.0, root, 0.9, 0.0, legato=0.97)
            if k != 3:
                vo = voicing(c, 57)
                for i, p in enumerate(vo):
                    song.note("chords", S.pad, b, 3.0, p, 1.1, -0.5 + 0.5 * i,
                              legato=1.02, cutoff=900.0)
            # rolling bodhran: low on 1, a crescendo of taps up to 4, low on 4
            pat = [(0.0, 1.0, True), (0.5, 0.25, False), (1.0, 0.4, False),
                   (1.5, 0.75, True), (2.0, 0.3, False), (2.5, 0.5, False)]
            for off, v, low in pat:
                if k in (0, 3) and not low:
                    continue
                song.hit("drums", S.bodhran(v, rng, low), b + off, -0.15 if low else 0.15)
            if bi % 2 == 0:  # big wave crash: low tom every second bar
                song.hit("drums", S.tom(0.8, rng, 62, 1.0), b, 0.0)
            if k not in (0, 3):
                song.hit("drums", S.tambourine(0.55, rng), b + 1.5, 0.4)
                for s2 in range(6):
                    song.hit("drums", S.shaker(0.7 if s2 % 3 == 0 else 0.4, rng), b + s2 * 0.5, -0.4)
            if bi == nb - 1 and k in (1, 4):  # small bodhran fill into next phrase
                for j, off in enumerate((2.0, 2.25, 2.5, 2.75)):
                    song.hit("drums", S.bodhran(0.4 + 0.1 * j, rng, False), b + off, 0.2)
    for when, length, vel in ((0 * L + 2.0, 4.0, 0.9), (3 * L + 3.0, 4.0, 0.9), (5 * L + 6.0, 3.0, 0.6)):
        song.hit("amb", S.thunder(rng, length, vel), when, 0.0)
    amb = S.sea_wind(song.tr.n, rng, lo=250, hi=2200, swell_periods=(9, 4), depth=0.9)
    amb = np.vstack([amb, np.roll(amb, 5000)]) * 0.16
    out = mixdown(song, {"lead": 0.25, "chords": 0.25, "bass": 0.05, "drums": 0.15,
                         "amb": 0.3}, ambience=amb)
    return out, dict(
        stem_rms_dbfs=song.stem_rms_dbfs, stem_peak_dbfs=song.stem_peak_dbfs,
        song=mel["title"], key="C dorian", meter="6/8", bpm="138 (quarter)", passes=passes,
        instruments={
            "fiddle / accordion / tin-whistle leads": "melody (pass 1 = wind, drone and drum intro; pass 4 = whistle over a sparse breakdown)",
            "dark pad": "sustained bar chords",
            "bowed bass": "one sustained root per bar",
            "bodhran": "rolling 6/8: low on 1 and 4, rising taps between, fills before phrases",
            "low tom": "a 'wave crash' every second bar",
            "tambourine": "on 4", "shaker": "every eighth",
            "thunder + strong wind": "three thunder rolls per loop; heavy wind swells",
        })


# ================================================================== SFX
def sfx_coin_flip(rng):
    """Short metallic 'ting' with a spinning flutter (one per step)."""
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f, a, d in ((2637, 1.0, 9), (3951, 0.5, 14), (6210, 0.3, 22), (7400, 0.15, 30)):
        x += a * np.sin(2 * np.pi * f * t) * np.exp(-d * t)
    spin = 0.75 + 0.25 * np.sin(2 * np.pi * (18 + 30 * t) * t)
    click = S.fft_filter(rng.standard_normal(n), lo=3000) * np.exp(-t / 0.003) * 0.4
    return S.oneshot((x * spin + click) * np.clip(t / 0.001, 0, 1), -4.0)


def sfx_coin_gain(rng):
    """Classic two-note coin pickup ding plus a little sparkle."""
    n = int(0.75 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for start, midi in ((0.0, 83), (0.08, 88)):
        k = int(start * SR)
        tt = t[: n - k]
        f = mtof(midi)
        tone = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)
                + 0.12 * np.sin(2 * np.pi * 3 * f * tt)) * np.exp(-tt * (12 if start == 0 else 5))
        x[k:] += tone * np.clip(tt / 0.002, 0, 1)
    sparkle = np.zeros(n)
    for j in range(6):
        k = int((0.12 + 0.05 * j) * SR)
        f = mtof(96 + rng.integers(0, 8))
        tt = t[: n - k]
        sparkle[k:] += 0.15 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 25)
    st = np.vstack([x + sparkle * 0.7, x + np.roll(sparkle, 400)])
    return S.oneshot(st, -3.0)


def sfx_pirates(rng):
    """Descending comic 'wah-wah-wah-waaah' brass sting with a low drum hit."""
    tr = S.Track(2.6, tail=1.0)
    for i, (m, d) in enumerate(((55, 0.28), (54, 0.28), (53, 0.28), (52, 1.1))):
        t0 = i * 0.3
        sig = S.brass(mtof(m), d, 0.9, rng=rng, bright=0.8)
        if i == 3:  # wobbly mute on the last note
            tt = np.arange(len(sig)) / SR
            sig *= 0.7 + 0.3 * np.sin(2 * np.pi * 6 * tt)
        tr.add("a", sig, t0, 0.0)
        tr.add("a", S.brass(mtof(m - 12), d, 0.6, rng=rng, bright=0.5), t0, 0.0, 0.6)
    tr.add("a", S.tom(1.0, rng, 60, 0.9), 0.9, 0.0, 0.9)
    tr.add("a", S.tambourine(0.6, rng), 0.9, 0.3, 0.5)
    x = tr.buses["a"][:, : tr.n + tr.tail]
    x = x[:, : int(2.4 * SR)]
    ir = S.make_ir(1.2, 1.0, seed=3)
    wet = np.vstack([np.convolve(x[0], ir[0])[: x.shape[1]], np.convolve(x[1], ir[1])[: x.shape[1]]])
    return S.oneshot(x + 0.15 * wet, -3.0, fade_out=0.25)


def sfx_balloon(rng):
    """Airy whoosh: noise sweeping up then down, with a soft burner puff."""
    dur = 2.2
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    w = rng.standard_normal((2, n))
    # time-varying band-pass by crossfading several static bands
    centers = [300, 600, 1200, 2400]
    pos = np.sin(np.pi * t / dur) * (len(centers) - 1)
    for i, c in enumerate(centers):
        g = np.clip(1 - np.abs(pos - i), 0, 1)
        for ch in range(2):
            out[ch] += S.fft_filter(w[ch], lo=c * 0.6, hi=c * 1.6) * g
    env = np.sin(np.pi * t / dur) ** 1.5
    out *= env
    burner = S.fft_filter(rng.standard_normal(n), lo=80, hi=500) * np.exp(-t / 0.3) * (t < 0.6)
    out += burner * 0.8
    return S.oneshot(out, -4.0, fade_out=0.1)


def sfx_dice(rng):
    """Wooden dice rattle in a cup, then three bounces on a table."""
    n = int(0.9 * SR)
    out = np.zeros((2, n))
    times = list(np.sort(rng.uniform(0.0, 0.35, 9))) + [0.45, 0.58, 0.68, 0.74]
    for j, t0 in enumerate(times):
        m = int(0.06 * SR)
        tt = np.arange(m) / SR
        f = rng.uniform(900, 1700)
        click = (np.sin(2 * np.pi * f * tt) * 0.6 + S.fft_filter(rng.standard_normal(m), lo=1500, hi=6000))
        click *= np.exp(-tt / rng.uniform(0.006, 0.012))
        v = 0.5 + 0.5 * rng.random() if j < 9 else 1.0 - 0.18 * (j - 9)
        k = int(t0 * SR)
        pan = rng.uniform(-0.6, 0.6)
        out[0, k:k + m] += click * v * np.cos((pan + 1) * np.pi / 4)
        out[1, k:k + m] += click * v * np.sin((pan + 1) * np.pi / 4)
    return S.oneshot(out, -3.0)


def sfx_fanfare(rng):
    """Victory fanfare: brass arpeggio up to a held chord, drum roll, cymbal."""
    tr = S.Track(3.2, tail=1.5)
    seq = [(0.0, 0.14, 62), (0.15, 0.14, 66), (0.30, 0.14, 69), (0.45, 0.3, 74),
           (0.78, 0.14, 69), (0.93, 1.6, 74)]
    for t0, d, m in seq:
        tr.add("a", S.brass(mtof(m), d, 0.9, rng=rng, bright=1.2), t0, 0.1)
        tr.add("a", S.brass(mtof(m - 12), d, 0.5, rng=rng), t0, -0.1, 0.6)
    for m in (66, 69, 78):  # final chord
        tr.add("a", S.brass(mtof(m), 1.6, 0.6, rng=rng), 0.93, (m - 70) / 20.0, 0.5)
    for i in range(14):  # snare-ish roll on the bodhran
        tr.add("a", S.bodhran(0.3 + 0.04 * i, rng, False), 0.93 - 0.42 + i * 0.03, 0.2, 0.6)
    tr.add("a", S.tom(1.0, rng, 70), 0.93, 0.0, 0.9)
    n = int(2.2 * SR)
    tt = np.arange(n) / SR
    cym = S.fft_filter(rng.standard_normal(n), lo=5000, hi=14000) * np.exp(-tt / 0.6) * 0.25
    tr.add("a", cym, 0.93, 0.3)
    tr.add("a", S.tambourine(0.8, rng), 0.93, -0.3)
    x = tr.buses["a"][:, : int(3.0 * SR)]
    ir = S.make_ir(1.6, 1.4, seed=5)
    wet = np.vstack([np.convolve(x[0], ir[0])[: x.shape[1]], np.convolve(x[1], ir[1])[: x.shape[1]]])
    return S.oneshot(x + 0.2 * wet, -3.0, fade_out=0.4)


MUSIC = {
    "music-tavern": render_tavern,
    "music-voyage": render_voyage,
    "music-treasure": render_treasure,
    "music-storm": render_storm,
}
SFX = {
    "sfx-coin-flip": sfx_coin_flip,
    "sfx-coin-gain": sfx_coin_gain,
    "sfx-pirates": sfx_pirates,
    "sfx-balloon": sfx_balloon,
    "sfx-dice-roll": sfx_dice,
    "sfx-win-fanfare": sfx_fanfare,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav-dir", required=True)
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    out = pathlib.Path(args.wav_dir)
    out.mkdir(parents=True, exist_ok=True)
    import json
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
        meta["seconds"] = audio.shape[1] / SR
        info[name] = meta
    (out / "render-info.json").write_text(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
