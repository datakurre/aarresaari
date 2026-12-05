#!/usr/bin/env python3
"""Energetic pirate-shanty music for kids, rendered with FluidSynth.

Three looping tracks (see README.md):
  music-shanty-march    "Blow the man down" (trad., ../melodies.py) as a
                        stomping 2/4 shuffle march, 128 bpm, G major
  music-shanty-chorus   ORIGINAL call-and-response chorus, 120 bpm, C major
  music-shanty-fanfare  ORIGINAL brass sting-and-groove, 140 bpm, D major

Pipeline (same as ../upgrade/make_voyage.py): note events -> one MIDI file per
stem -> FluidSynth CLI (FluidR3_GM, own reverb/chorus off) -> tails folded back
onto the loop start -> circular reverb -> circular high-pass -> loudness
normalised with a circular look-around peak limiter, so the loop seam stays
click-free.

Usage (inside the environment that build.sh sets up):
    python3 make_shanty.py --sf2 PATH.sf2 --wav-dir DIR
"""
import argparse
import json
import pathlib
import subprocess
import sys
import tempfile
import wave

import mido
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import melodies as M  # noqa: E402
import render as R  # noqa: E402
import synth as S  # noqa: E402

SR = 44100
TPB = 480
TAIL_S = 6.0
TARGET_RMS_DB = -17.5     # current pirate music sits at about -17.7 dBFS
PEAK_CEIL_DB = -1.8       # pre-encode ceiling; Vorbis stays below -1 dBFS

# GM programs, 0-based
VIOLIN, ACCORDION, RECORDER, TUBA, AC_BASS = 40, 21, 74, 58, 32
CHOIR, VOICE_OOHS, TRUMPET, TROMBONE, BRASS = 52, 53, 56, 57, 61
BANJO, PIZZ = 105, 45
# GM drum keys
KICK, STOMP, SNARE, CLAP, HAT, OPEN_HAT = 36, 41, 38, 39, 42, 46
TAMB, CRASH, TOM_HI, TOM_MID, TOM_LO = 54, 49, 50, 47, 43


class Events:
    def __init__(self, total_beats, seed=5):
        self.ev = []           # (beat_on, beat_off, channel, key, velocity)
        self.total = total_beats
        self.rng = np.random.default_rng(seed)

    def note(self, ch, beat, beats, key, vel, legato=0.92):
        j = self.rng.normal(0, 0.006)
        v = vel * (1 + self.rng.normal(0, 0.05))
        on = (beat + j) % self.total          # wrap pickups into the loop
        velocity = int(np.clip(round(v * 100), 1, 127))
        self.ev.append((on, on + beats * legato, ch, int(key), velocity))

    def hit(self, key, beat, vel):
        self.note(9, beat, 0.2, key, vel, legato=1.0)


def line(E, ch, notes, base, transpose=0, vel=0.9, legato=0.92):
    """notes: [(onset, beats, midi)]"""
    for on, du, p in notes:
        accent = 1.08 if abs(on - round(on)) < 1e-6 else 0.95
        E.note(ch, base + on, du, p + transpose, vel * accent, legato)


def seq(notes, start=0.0):
    """[(midi, beats)] -> [(onset, beats, midi)], None = rest."""
    out, t = [], start
    for p, d in notes:
        if p is not None:
            out.append((t, d, p))
        t += d
    return out


def chord_at(harm, t):
    cur = harm[0][1]
    for a, c in harm:
        if a <= t + 1e-6:
            cur = c
    return cur


# ===================================================================== march
def arrange_march():
    """Blow the man down (trad.) as a 2/4 shuffle march: each 6/8 bar becomes
    one 2/4 bar (eighths -> triplet eighths). 8 passes x 8 bars, 128 bpm."""
    mel = M.BLOW_THE_MAN_DOWN
    raw, Lq = R.melody_events(mel, 4)            # E-flat -> G major
    k = 2.0 / 3.0
    pick = mel["pickup"] * k
    ev = [(on * k - pick, du * k, p) for on, du, p in raw]   # downbeat at 0
    L = Lq * k                                   # 16 beats = 8 bars of 2/4
    wrapped = [((on % L), du, p) for on, du, p in ev]
    G, C, D7, Em, Am = (R.chord(7, R.MAJ), R.chord(0, R.MAJ), R.chord(2, R.DOM7),
                        R.chord(4, R.MIN), R.chord(9, R.MIN))
    harm = R.harmonize(wrapped, L, 1.0, 0.0, [G, C, D7, Em, Am], G)
    scale = {7, 9, 11, 0, 2, 4, 6}
    passes = 8
    total = L * passes
    E = Events(total, seed=7)
    FI, AC, WH, AC2, CHO, TU, BA = 0, 1, 2, 3, 4, 5, 6
    third = [(o, d, R.third_below(p, scale)) for o, d, p in ev]
    for n in range(passes):
        b0 = n * L
        if n == 0:
            line(E, AC, ev, b0, 0, 0.9)
        elif n == 1:
            line(E, FI, ev, b0, 0, 0.9)
        elif n == 2:
            line(E, FI, ev, b0, 0, 0.95)
            line(E, AC2, third, b0, 0, 0.6)
        elif n == 3:                             # stomp break: whistle lead
            line(E, WH, ev, b0, 12, 0.75)
            line(E, AC2, ev, b0, -12, 0.45)
        elif n == 4:
            line(E, FI, ev, b0, 0, 1.0)
            line(E, AC, ev, b0, 0, 0.7)
        elif n == 5:
            line(E, FI, ev, b0, 12, 0.85)
            line(E, AC, ev, b0, 0, 0.75)
        elif n == 6:
            line(E, AC, ev, b0, 0, 0.9)
            line(E, FI, third, b0, 12, 0.55)
        else:
            line(E, FI, ev, b0, 0, 1.0)
            line(E, AC, ev, b0, 0, 0.75)
            line(E, AC2, third, b0, 0, 0.5)
        # whistle answers: two quick triplet notes inside every held note
        if n != 3:
            for on, du, p in ev:
                if du >= 0.6:
                    E.note(WH, b0 + on + 1 / 3, 1 / 3, p + 12, 0.6, 0.8)
                if du >= 0.9:
                    c = chord_at(harm, on % L)
                    tones = sorted(R.voicing(c, 79))
                    hi = [t for t in tones if t > p + 12][:1] or [tones[-1]]
                    E.note(WH, b0 + on + 2 / 3, 1 / 3, hi[0], 0.65, 0.8)
        # tuba oom + accordion pah (shuffle off-beat), kick + clap on every beat
        full = n not in (0, 3)
        for a, c in harm:
            b = b0 + a
            root = R.bass_note(c[0], 36, 48)
            beatno = int(round(a)) % 2
            E.note(TU, b, 0.5, root if beatno == 0 else root + 7, 0.95)
            if full:
                E.note(BA, b, 0.45, root if beatno == 0 else root + 7, 0.7)
            for p in R.voicing(c, 64):
                E.note(CHO, b + 2 / 3, 0.25, p, 0.55 if n != 3 else 0.3)
            E.hit(KICK, b, 1.0)
            E.hit(STOMP, b, 0.75)
            E.hit(CLAP, b, 0.8 if n != 3 else 0.95)
            E.hit(TAMB if full else HAT, b + 2 / 3, 0.5)
            if n in (4, 5, 7) and beatno == 1:
                E.hit(SNARE, b, 0.75)
        if n in (1, 4, 7):
            E.hit(CRASH, b0, 0.7)
        if n in (2, 6):                          # snare pickup into next pass
            for s in range(3):
                E.hit(SNARE, b0 + L - 1 + s / 3, 0.45 + 0.15 * s)
    ch = {
        FI: ("lead", VIOLIN, "Violin (fiddle)", 0.15),
        AC: ("lead", ACCORDION, "Accordion (lead)", -0.2),
        AC2: ("lead", ACCORDION, "Accordion (harmony)", -0.35),
        WH: ("lead", RECORDER, "Recorder (whistle answers)", 0.3),
        CHO: ("chords", ACCORDION, "Accordion (off-beat chords)", 0.3),
        TU: ("bass", TUBA, "Tuba (oom)", 0.0),
        BA: ("bass", AC_BASS, "Acoustic Bass", 0.0),
        9: ("drums", None, "GM drums: kick+floor tom stomp, claps, tambourine", 0.0),
    }
    meta = dict(song="Blow the man down (trad.), arranged as a shuffle march",
                key="G major", meter="2/4 (triplet shuffle)", bpm=128, passes=passes)
    return E, total, ch, 128, (2, 4), meta


# ==================================================================== chorus
# ORIGINAL material (Aarrekartta, 2026). C major, 4/4, beats = quarter notes.
# The crew's 2-bar answer, sung back after every 2-bar call:
RESPONSE = [(72, .5), (72, .5), (69, 1.0), (67, .5), (67, .5), (64, 1.0),
            (65, .5), (65, .5), (62, .5), (64, .5), (60, 2.0)]
CALLS = [
    [(67, .5), (72, .5), (72, .5), (72, .5), (74, 1.0), (72, 1.0),
     (76, 1.5), (74, .5), (72, 1.0), (None, 1.0)],
    [(67, .5), (72, .5), (72, .5), (72, .5), (74, 1.0), (72, 1.0),
     (69, 1.5), (71, .5), (67, 1.0), (None, 1.0)],
    [(69, .5), (69, .5), (72, .5), (69, .5), (67, 1.0), (64, 1.0),
     (65, .5), (69, .5), (72, .5), (74, .5), (76, 1.5), (None, .5)],
    [(76, .5), (76, .5), (74, .5), (72, .5), (74, 1.0), (67, 1.0),
     (72, .5), (71, .5), (69, .5), (71, .5), (72, 1.0), (None, 1.0)],
]


def arrange_chorus():
    units = 8                                    # 8 x (2-bar call + 2-bar answer)
    U = 16.0
    total = U * units
    C, F, G7, Am, Dm, Em = (R.chord(0, R.MAJ), R.chord(5, R.MAJ), R.chord(7, R.DOM7),
                            R.chord(9, R.MIN), R.chord(2, R.MIN), R.chord(4, R.MIN))
    scale = {0, 2, 4, 5, 7, 9, 11}
    E = Events(total, seed=11)
    ACC, FI, WH, CH1, CH2, CHO, BASS, BR = 0, 1, 2, 3, 4, 5, 6, 7
    resp = seq(RESPONSE)
    for u in range(units):
        b0 = u * U
        call = seq(CALLS[u % 4])
        unit_ev = call + [(8 + o, d, p) for o, d, p in resp]
        harm = R.harmonize(unit_ev, U, 2.0, 0.0, [C, F, G7, Am, Dm, Em], C)
        # ---- the call
        if u < 4:
            line(E, ACC, call, b0, 0, 0.95)
            if u >= 2:
                line(E, WH, call, b0, 12, 0.4)
        else:
            line(E, FI, call, b0, 12 if u >= 6 else 0, 0.95)
            line(E, ACC, call, b0, 0, 0.55)
        # ---- the crew answers (same 2 bars every time)
        line(E, CH1, resp, b0 + 8, 0, 0.95 if u >= 4 else 0.85, 0.97)
        line(E, CH1, resp, b0 + 8, -12, 0.7, 0.97)
        line(E, CH2, [(o, d, R.third_below(p, scale)) for o, d, p in resp],
             b0 + 8, 0, 0.55, 0.97)
        if u >= 4:
            line(E, WH, resp, b0 + 8, 12, 0.5)
        if u >= 6:
            line(E, BR, resp, b0 + 8, 0, 0.5)
        # ---- band: oom-pah bass, off-beat accordion, march drums
        for a, c in harm:
            b = b0 + a
            root = R.bass_note(c[0], 36, 48)
            E.note(BASS, b, 0.9, root, 0.95)
            E.note(BASS, b + 1, 0.9, root + 7, 0.8)
            for p in R.voicing(c, 64):
                E.note(CHO, b + 0.5, 0.4, p, 0.5)
                E.note(CHO, b + 1.5, 0.4, p, 0.45)
            E.hit(KICK, b, 1.0)
            E.hit(STOMP, b, 0.6)
            E.hit(SNARE if u >= 2 else CLAP, b + 1, 0.7)
            E.hit(CLAP, b + 1, 0.75)
            for s in range(4):
                E.hit(TAMB, b + s * 0.5, 0.45 if s % 2 else 0.3)
        # crew "stamp-stamp" on the answer's last bar
        E.hit(STOMP, b0 + 14.5, 0.8)
        E.hit(KICK, b0 + 15, 0.9)
        E.hit(CLAP, b0 + 15.5, 0.9)
        if u % 2 == 0:
            E.hit(CRASH, b0, 0.6 if u else 0.75)
    ch = {
        ACC: ("lead", ACCORDION, "Accordion (call)", -0.2),
        FI: ("lead", VIOLIN, "Violin (call)", 0.2),
        WH: ("lead", RECORDER, "Recorder (doubling)", 0.35),
        CH1: ("crew", CHOIR, "Choir Aahs (crew answer, two octaves)", 0.0),
        CH2: ("crew", VOICE_OOHS, "Voice Oohs (answer, third below)", -0.1),
        BR: ("crew", BRASS, "Brass Section (answer doubling)", 0.1),
        CHO: ("chords", ACCORDION, "Accordion (off-beat chords)", 0.3),
        BASS: ("bass", TUBA, "Tuba (oom-pah)", 0.0),
        9: ("drums", None, "GM drums: kick, snare, claps, tambourine", 0.0),
    }
    meta = dict(song="Original call-and-response chorus (Aarrekartta)", key="C major",
                meter="4/4", bpm=120, units=units)
    return E, total, ch, 120, (4, 4), meta


# =================================================================== fanfare
# ORIGINAL material (Aarrekartta, 2026). D major, 4/4.
T = 1 / 3
STING = [(62, T), (66, T), (69, T), (74, 1.0), (69, .5), (74, .5), (78, 1.0),
         (79, .5), (78, .5), (76, .5), (78, .5), (81, 2.0)]
RIFF_A = [(74, .5), (74, .5), (76, .5), (78, 1.0), (76, .5), (74, 1.0),
          (71, .5), (74, .5), (76, 1.0), (69, 2.0)]
RIFF_B = [(74, .5), (74, .5), (76, .5), (78, 1.0), (79, .5), (81, 1.0),
          (79, .5), (78, .5), (76, 1.0), (74, 2.0)]
RIFF_C = [(78, .5), (79, .5), (81, 1.0), (78, .5), (79, .5), (81, 1.0),
          (83, 1.0), (81, .5), (79, .5), (78, 2.0)]
RIFF_D = [(76, 1.0), (78, .5), (76, .5), (74, 1.0), (71, 1.0),
          (73, .5), (74, .5), (76, 1.0), (69, 2.0)]
TURN = [(79, 1.0), (None, 1.0), (79, .5), (79, .5), (None, 1.0),
        (81, 1.0), (None, 1.0), (81, .5), (81, .5), (None, 1.0)]


def arrange_fanfare():
    total = 64.0                                  # 16 bars
    D, G, A7, Bm, Em = (R.chord(2, R.MAJ), R.chord(7, R.MAJ), R.chord(9, R.DOM7),
                        R.chord(11, R.MIN), R.chord(4, R.MIN))
    TR, TB, BR, FI, CHO, BASS = 0, 1, 2, 3, 4, 5
    E = Events(total, seed=13)
    scale = {2, 4, 6, 7, 9, 11, 1}
    parts = [(0, STING), (8, RIFF_A), (16, RIFF_B), (24, RIFF_C), (32, RIFF_D),
             (40, RIFF_A), (48, RIFF_B), (56, TURN)]
    mel = []
    for start, notes in parts:
        mel += seq(notes, start)
    harm = []
    for a in np.arange(0, total, 2.0):
        if a < 8:
            harm.append((a, D))
        elif a >= 56:
            harm.append((a, G if a < 60 else A7))
    win = [e for e in mel if 8 <= e[0] < 56]
    auto = R.harmonize([(o - 8, d, p) for o, d, p in win], 48.0, 2.0, 0.0,
                       [D, G, A7, Bm, Em], D)
    harm += [(a + 8, c) for a, c in auto]
    harm.sort()
    line(E, TR, mel, 0, 0, 1.0, 0.9)
    line(E, BR, [e for e in mel if e[0] >= 8], 0, -12, 0.6, 0.9)
    line(E, TB, [(o, d, R.third_below(p, scale)) for o, d, p in mel if o < 8 or o >= 24],
         0, -12, 0.65, 0.9)
    # fast fiddle runs (16ths) during every held brass note, and a long run
    # up the D-major scale into the loop restart
    dmaj = [62, 64, 66, 67, 69, 71, 73, 74, 76, 78, 79, 81, 83, 85, 86, 88]
    for on, du, p in mel:
        if du >= 2.0 and 8 <= on < 56:
            start = dmaj.index(min(dmaj, key=lambda x: abs(x - (p - 5))))
            for s in range(8):
                E.note(FI, on + s * 0.25, 0.25, dmaj[(start + s) % len(dmaj)], 0.75, 0.85)
    for s in range(16):
        E.note(FI, 60 + s * 0.25, 0.25, dmaj[s], 0.6 + 0.025 * s, 0.85)
    for s in range(6):                            # sting: fiddle trill-run up
        E.note(FI, 4 + s * 0.25, 0.25, dmaj[7 + s], 0.7, 0.85)
    for a, c in harm:
        root = R.bass_note(c[0], 36, 48)
        for s in range(2):
            E.note(BASS, a + s, 0.45, root if s == 0 else root + 7, 0.95)
            E.note(BASS, a + s + 0.5, 0.3, root + 12 if s == 0 else root + 7, 0.6)
        for p in R.voicing(c, 66):
            E.note(CHO, a + 0.5, 0.35, p, 0.5)
            E.note(CHO, a + 1.5, 0.35, p, 0.5)
        for s in range(2):
            E.hit(KICK, a + s, 1.0)
            E.hit(SNARE if s == 1 else STOMP, a + s, 0.8 if s == 1 else 0.5)
            if s == 1:
                E.hit(CLAP, a + s, 0.5)
            for h in range(2):
                E.hit(HAT, a + s + h * 0.5, 0.45 if h else 0.3)
    for b in (0, 16, 32, 48):
        E.hit(CRASH, b, 0.8)
    for s, key in enumerate([TOM_HI, TOM_HI, TOM_MID, TOM_MID, TOM_LO, TOM_LO]):
        E.hit(key, 6.5 + s * 0.25, 0.7)              # sting fill
    for s in range(8):
        E.hit(SNARE, 62 + s * 0.25, 0.35 + 0.07 * s)  # roll into the loop
    ch = {
        TR: ("lead", TRUMPET, "Trumpet (lead)", 0.0),
        BR: ("lead", BRASS, "Brass Section (octave below)", -0.2),
        TB: ("lead", TROMBONE, "Trombone (harmony)", 0.25),
        FI: ("fiddle", VIOLIN, "Violin (fast runs)", 0.3),
        CHO: ("chords", ACCORDION, "Accordion (off-beat chords)", -0.3),
        BASS: ("bass", AC_BASS, "Acoustic Bass", 0.0),
        9: ("drums", None, "GM drums: kick, snare, claps, hats, toms, crash", 0.0),
    }
    meta = dict(song="Original brass sting-and-groove (Aarrekartta)", key="D major",
                meter="4/4", bpm=140, bars=16)
    return E, total, ch, 140, (4, 4), meta


# ============================================================ render & mix
def write_midi(path, events, total_beats, chans, cfg, bpm, ts, title):
    spb = 60.0 / bpm
    mid = mido.MidiFile(type=0, ticks_per_beat=TPB)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    msgs = [(0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm))),
            (0, mido.MetaMessage("time_signature", numerator=ts[0], denominator=ts[1])),
            (0, mido.MetaMessage("track_name", name=title))]
    for c in chans:
        stem, prog, name, pan = cfg[c]
        if prog is not None:
            msgs.append((0, mido.Message("program_change", channel=c, program=prog)))
        msgs += [(0, mido.Message("control_change", channel=c, control=10,
                                  value=int(round(64 + 63 * pan)))),
                 (0, mido.Message("control_change", channel=c, control=7, value=110)),
                 (0, mido.Message("control_change", channel=c, control=91, value=0)),
                 (0, mido.Message("control_change", channel=c, control=93, value=0))]
    for on, off, c, key, vel in events:
        if c not in chans:
            continue
        msgs.append((int(round(on * TPB)), mido.Message("note_on", channel=c, note=key, velocity=vel)))
        msgs.append((int(round(off * TPB)), mido.Message("note_off", channel=c, note=key, velocity=0)))
    end_tick = int(round((total_beats + TAIL_S / spb) * TPB))
    msgs.append((end_tick, mido.MetaMessage("marker", text="tail end")))
    msgs.sort(key=lambda m: (m[0], 0 if m[1].type == "note_off" else 1))
    last = 0
    for t, m in msgs:
        tr.append(m.copy(time=t - last))
        last = t
    tr.append(mido.MetaMessage("end_of_track", time=0))
    mid.save(str(path))


def fluid_render(sf2, mid, wav):
    subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.6",
                    "-r", str(SR), "-O", "s16", "-T", "wav", "-F", str(wav), str(sf2), str(mid)],
                   check=True, stdout=subprocess.DEVNULL)
    with wave.open(str(wav)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
    return x.reshape(-1, 2).T


def fold(x, n):
    out = np.zeros((2, n))
    for k in range(0, x.shape[1], n):
        seg = x[:, k:k + n]
        out[:, :seg.shape[1]] += seg
    return out


def circular_limiter(x, ceil, block=128, look=3):
    """Gain-envelope peak limiter on a circular buffer (no seam at the loop)."""
    n = x.shape[1]
    nb = int(np.ceil(n / block))
    a = np.zeros(nb * block)
    a[:n] = np.max(np.abs(x), axis=0)
    bp = a.reshape(nb, block).max(axis=1)
    gb = np.minimum(1.0, ceil / np.maximum(bp, 1e-9))
    gm = gb.copy()
    for s in range(-look, look + 1):
        gm = np.minimum(gm, np.roll(gb, s))
    # gentle release: smooth upward only, circularly (two passes)
    for _ in range(2):
        for i in range(-nb, nb):
            j = i % nb
            prev = gm[(j - 1) % nb]
            if gm[j] > prev:
                gm[j] = min(gm[j], prev + 0.08 * (gm[j] - prev) + 0.004)
    centers = (np.arange(nb) + 0.5) * block
    xs = np.arange(n)
    g = np.interp(xs, np.concatenate([[centers[-1] - nb * block], centers, [centers[0] + nb * block]]),
                  np.concatenate([[gm[-1]], gm, [gm[0]]]))
    y = x * g
    y *= min(1.0, ceil / np.max(np.abs(y)))
    return y, float(S.db(np.min(g)))


def render_track(name, arrangement, sf2, wav_dir, gains, sends, reverb):
    E, total, cfg, bpm, ts, meta = arrangement()
    spb = 60.0 / bpm
    n = int(round(total * spb * SR))
    wrapped = [(on, min(off, total + 4), c, k, v) for on, off, c, k, v in E.ev]
    write_midi(HERE / f"{name}.mid", wrapped, total, list(cfg), cfg, bpm, ts, meta["song"])
    stems = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        for stem in sorted({v[0] for v in cfg.values()}):
            chans = [c for c, v in cfg.items() if v[0] == stem]
            write_midi(tmp / f"{stem}.mid", E.ev, total, chans, cfg, bpm, ts, stem)
            x = fluid_render(sf2, tmp / f"{stem}.mid", tmp / f"{stem}.wav")
            stems[stem] = fold(x, n) * gains.get(stem, 1.0)
    if "lead" in stems:
        lead = stems["lead"]
        stems["lead"] = lead + S.circular_delay(lead, 0.5 * spb, feedback=0.18, repeats=3)
    dry = sum(stems.values())
    wet_in = sum(stems[k] * sends.get(k, 0.2) for k in stems)
    wet = S.circular_convolve(wet_in, S.make_ir(rt60=reverb, seed=11)) * 0.3
    out = dry + wet
    for c in range(2):
        out[c] = S.circular_filter(out[c], lo=35.0)
    out -= out.mean(axis=1, keepdims=True)
    g = 10 ** (TARGET_RMS_DB / 20) / np.sqrt(np.mean(out ** 2))
    out, gr = circular_limiter(out * g, 10 ** (PEAK_CEIL_DB / 20))
    S.write_wav(pathlib.Path(wav_dir) / f"{name}.wav", out)
    info = dict(meta, samples=n, seconds=round(n / SR, 4), beats=total,
                gm_programs={f"ch{c + 1}": f"{v[2]} = GM {v[1] + 1 if v[1] is not None else 'drums'}"
                             for c, v in cfg.items()},
                stem_rms_dbfs={k: round(S.db(np.sqrt(np.mean((v * g) ** 2))), 1) for k, v in stems.items()},
                limiter_max_gain_reduction_db=round(gr, 2),
                rms_dbfs=round(S.db(np.sqrt(np.mean(out ** 2))), 2),
                peak_dbfs=round(S.db(np.max(np.abs(out))), 2))
    print(f"{name}: {n / SR:.2f} s, RMS {info['rms_dbfs']} dBFS, peak {info['peak_dbfs']} dBFS, "
          f"limiter {gr:.1f} dB", flush=True)
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sf2", required=True)
    ap.add_argument("--wav-dir", required=True)
    a = ap.parse_args()
    info = {"soundfont": "FluidR3_GM2-2.sf2 (Frank Wen, MIT; nixpkgs soundfont-fluid)"}
    info["music-shanty-march"] = render_track(
        "music-shanty-march", arrange_march, a.sf2, a.wav_dir,
        gains={"lead": 1.0, "chords": 0.5, "bass": 0.7, "drums": 0.9},
        sends={"lead": 0.25, "chords": 0.25, "bass": 0.05, "drums": 0.1}, reverb=1.4)
    info["music-shanty-chorus"] = render_track(
        "music-shanty-chorus", arrange_chorus, a.sf2, a.wav_dir,
        gains={"lead": 0.95, "crew": 1.0, "chords": 0.5, "bass": 0.7, "drums": 0.85},
        sends={"lead": 0.25, "crew": 0.35, "chords": 0.25, "bass": 0.05, "drums": 0.1}, reverb=1.6)
    info["music-shanty-fanfare"] = render_track(
        "music-shanty-fanfare", arrange_fanfare, a.sf2, a.wav_dir,
        gains={"lead": 1.0, "fiddle": 0.8, "chords": 0.45, "bass": 0.7, "drums": 0.9},
        sends={"lead": 0.25, "fiddle": 0.2, "chords": 0.2, "bass": 0.05, "drums": 0.1}, reverb=1.3)
    (HERE / "render-info.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    main()
