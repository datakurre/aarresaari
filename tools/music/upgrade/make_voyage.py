#!/usr/bin/env python3
"""Pilot: sample-based "music-voyage" (Blow the Man Down) rendered with FluidSynth.

Same arrangement plan, key (F major), tempo (132 bpm quarter), 6/8 meter,
6 passes and exact loop length (144 quarter beats = 65.4545 s) as
``render_voyage()`` in ../render.py, but every instrument is a General MIDI
program played from the FluidR3_GM soundfont (MIT licence, see README.md).

Steps
  1. Build the note events (melody from ../melodies.py, harmony and patterns
     from ../render.py helpers) and write them to ``voyage.mid`` (all parts),
     plus one MIDI file per stem into a temporary folder.
  2. Render each stem with the FluidSynth CLI (its own reverb and chorus off),
     with a 6 s tail after the loop end.
  3. Fold every tail back onto the loop start (circular buffer, as in the old
     synth pipeline), add the shared circular reverb, the dotted-eighth echo on
     the lead and the sea-wind bed from ../synth.py, high-pass and normalise.

Usage (inside the environment that build.sh sets up):
    python3 make_voyage.py --sf2 PATH.sf2 --wav OUT.wav [--mid voyage.mid]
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
BPM = 132
TPB = 480                      # MIDI ticks per quarter note
TAIL_S = 6.0

# ------------------------------------------------------------- GM mapping
# channel: (stem, GM program 0-based, name, pan -1..1, reverb send 0..1)
CH = {
    0: ("lead", 74, "Recorder (tin-whistle part)", 0.0),
    1: ("lead", 40, "Violin (fiddle part)", 0.15),
    2: ("lead", 21, "Accordion (melody / third-below harmony)", -0.25),
    3: ("lead", 8, "Celesta", 0.0),
    4: ("chords", 21, "Accordion (chord stabs)", 0.3),
    5: ("chords", 89, "Pad 2 (warm)", 0.0),
    6: ("bass", 32, "Acoustic Bass (plucked)", 0.0),
    9: ("drums", None, "GM drum kit (Standard)", 0.0),
}
# GM percussion keys standing in for the folk percussion of the old track
BODHRAN_LOW = 41   # Low Floor Tom   -> bodhran "DUM"
BODHRAN_TAP = 62   # Mute Hi Conga   -> bodhran finger/tipper taps
SHAKER = 70        # Maracas
TAMBOURINE = 54    # Tambourine


class Events:
    def __init__(self, seed=2):
        self.ev = []           # (beat_on, beat_off, channel, key, velocity)
        self.rng = np.random.default_rng(seed)

    def note(self, ch, beat, beats, key, vel, legato=0.92):
        j = self.rng.normal(0, 0.008)                # ~4 ms humanising
        v = vel * (1 + self.rng.normal(0, 0.06))
        on = max(0.0, beat + j)
        velocity = int(np.clip(round(v * 100), 1, 127))
        self.ev.append((on, on + beats * legato, ch, int(key), velocity))

    def hit(self, key, beat, vel):
        self.note(9, beat, 0.25, key, vel, legato=1.0)


def lead_pass(E, ev, base, ch, transpose=0, vel=0.9, legato=0.92):
    for on, du, p in ev:
        accent = 1.08 if abs(on - round(on)) < 1e-6 else 0.95
        E.note(ch, base + on, du, p + transpose, vel * accent, legato)


def arrange():
    """Mirror of render.render_voyage(), but emitting MIDI note events."""
    mel = M.BLOW_THE_MAN_DOWN
    ev, L = R.melody_events(mel, 2)
    passes = 6
    F, Bb, C7, Dm, Gm = (R.chord(5, R.MAJ), R.chord(10, R.MAJ), R.chord(0, R.DOM7),
                         R.chord(2, R.MIN), R.chord(7, R.MIN))
    harm = R.harmonize(ev, L, 3.0, mel["pickup"], [F, C7, Bb, Dm, Gm], F)
    scale = {0, 2, 4, 5, 7, 9, 10}
    E = Events()
    WH, FI, AC, CE, CHO, PAD, BASS = 0, 1, 2, 3, 4, 5, 6
    for k in range(passes):
        base = k * L
        full = k in (2, 4)
        if k == 0:
            lead_pass(E, ev, base, WH, 12, vel=0.85)
        elif k == 1:
            lead_pass(E, ev, base, FI, 0)
        elif k == 2:
            lead_pass(E, ev, base, FI, 0)
            harm_ev = [(o, d, R.third_below(p, scale)) for o, d, p in ev]
            lead_pass(E, harm_ev, base, AC, 0, vel=0.6)
        elif k == 3:
            lead_pass(E, ev, base, CE, 12, vel=0.9, legato=1.0)
            lead_pass(E, ev, base, WH, 0, vel=0.45)
        elif k == 4:
            lead_pass(E, ev, base, FI, 0)
            lead_pass(E, ev, base, AC, 0, vel=0.7)
            lead_pass(E, ev, base, WH, 12, vel=0.4)
        else:
            lead_pass(E, ev, base, FI, 0, vel=0.8)
        for (a, c) in harm:
            b = base + a
            root = R.bass_note(c[0], 36, 48)
            E.note(BASS, b, 1.4, root, 1.0)
            if k != 3:
                E.note(BASS, b + 1.5, 1.4, root + 7, 0.8)
            vo = R.voicing(c, 60)
            if k in (0, 3):
                for p in vo:
                    E.note(PAD, b, 3.0, p, 0.8, legato=1.0)
            else:
                for off in (0.0, 1.5):
                    for p in vo:
                        E.note(CHO, b + off, 1.3, p, 0.55 if off == 0 else 0.45)
            pat = [(0.0, 1.0, True), (0.5, 0.3, False), (1.0, 0.5, False),
                   (1.5, 0.8, True), (2.0, 0.3, False), (2.5, 0.5, False)]
            for off, v, low in pat:
                if k == 3 and not low:
                    continue
                E.hit(BODHRAN_LOW if low else BODHRAN_TAP, b + off,
                      (0.95 if low else 0.75) * v * (1.0 if k != 3 else 0.6))
            if k != 0:
                for s in range(6):
                    E.hit(SHAKER, b + s * 0.5, 0.55 if s % 3 == 0 else 0.3)
            if full:
                E.hit(TAMBOURINE, b + 1.5, 0.55)
    return E, L * passes


def write_midi(path, events, total_beats, channels):
    """Format-0 MIDI. Notes past the loop end are wrapped to the start in the
    combined file (so it loops in a sequencer too); per-stem files keep them
    past the end so the WAV render has a tail to fold."""
    spb = 60.0 / BPM
    mid = mido.MidiFile(type=0, ticks_per_beat=TPB)
    tr = mido.MidiTrack()
    mid.tracks.append(tr)
    msgs = [(0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(BPM))),
            (0, mido.MetaMessage("time_signature", numerator=6, denominator=8)),
            (0, mido.MetaMessage("track_name", name="Blow the man down (trad.) - Aarrekartta voyage"))]
    for ch in channels:
        stem, prog, name, pan = CH[ch]
        if prog is not None:
            msgs.append((0, mido.Message("program_change", channel=ch, program=prog)))
        msgs += [(0, mido.Message("control_change", channel=ch, control=10,
                                  value=int(round(64 + 63 * pan)))),
                 (0, mido.Message("control_change", channel=ch, control=7, value=110)),
                 (0, mido.Message("control_change", channel=ch, control=91, value=0)),
                 (0, mido.Message("control_change", channel=ch, control=93, value=0))]
    for on, off, ch, key, vel in events:
        if ch not in channels:
            continue
        msgs.append((int(round(on * TPB)), mido.Message("note_on", channel=ch, note=key, velocity=vel)))
        msgs.append((int(round(off * TPB)), mido.Message("note_off", channel=ch, note=key, velocity=0)))
    # silent marker so the renderer keeps going through the tail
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
        assert w.getnchannels() == 2 and w.getframerate() == SR
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
    return x.reshape(-1, 2).T


def fold(x, n):
    out = np.zeros((2, n))
    for k in range(0, x.shape[1], n):
        seg = x[:, k:k + n]
        out[:, :seg.shape[1]] += seg
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sf2", required=True)
    ap.add_argument("--wav", required=True)
    ap.add_argument("--mid", default=str(HERE / "voyage.mid"))
    ap.add_argument("--info", default=str(HERE / "render-info.json"))
    a = ap.parse_args()

    E, total_beats = arrange()
    spb = 60.0 / BPM
    n = int(round(total_beats * spb * SR))          # 2886545 samples, as before

    # combined, loop-wrapped MIDI for the repository
    wrapped = []
    for on, off, ch, key, vel in E.ev:
        if on >= total_beats:
            on, off = on - total_beats, off - total_beats
        wrapped.append((on, min(off, total_beats + 4), ch, key, vel))
    write_midi(a.mid, wrapped, total_beats, list(CH))

    stems = {}
    sends = {"lead": 0.3, "chords": 0.3, "bass": 0.06, "drums": 0.14}
    gains = {"lead": 1.0, "chords": 0.6, "bass": 0.55, "drums": 0.95}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        for stem in ("lead", "chords", "bass", "drums"):
            chans = [c for c, v in CH.items() if v[0] == stem]
            write_midi(tmp / f"{stem}.mid", E.ev, total_beats, chans)
            x = fluid_render(a.sf2, tmp / f"{stem}.mid", tmp / f"{stem}.wav")
            stems[stem] = fold(x, n) * gains[stem]
            print(f"rendered {stem}: {x.shape[1] / SR:.2f} s raw", flush=True)

    # shared circular reverb + lead echo + sea wind, as in render.mixdown()
    rng = np.random.default_rng(2)
    lead = stems["lead"]
    stems["lead"] = lead + S.circular_delay(lead, 0.75 * spb, feedback=0.25, repeats=4)
    dry = sum(stems.values())
    wet_in = sum(stems[k] * sends[k] for k in sends)
    amb = S.sea_wind(n, rng, lo=150, hi=1000, depth=0.7)
    amb = np.vstack([amb, np.roll(amb, 3000)]) * 0.11
    # the old track's sea bed sat ~22 dB under the lead; keep that ratio
    lead_rms = np.sqrt(np.mean(stems["lead"] ** 2))
    amb *= lead_rms * 10 ** (-22.2 / 20) / np.sqrt(np.mean(amb ** 2))
    stems["sea-wind"] = amb
    dry = dry + amb
    wet_in = wet_in + amb * 0.3
    wet = S.circular_convolve(wet_in, S.make_ir(rt60=1.9, seed=11)) * 0.35
    out = dry + wet
    for c in range(2):
        out[c] = S.circular_filter(out[c], lo=35.0)
    out -= out.mean(axis=1, keepdims=True)
    # -1.6 dBFS pre-encode peak lands the RMS on the old track (-17.7 dBFS);
    # Vorbis decoding stays below -1 dBFS (checked by verify.py)
    g = 10 ** (-1.6 / 20) / np.max(np.abs(out))
    out *= g
    S.write_wav(a.wav, out)

    info = {
        "song": M.BLOW_THE_MAN_DOWN["title"], "key": "F major", "meter": "6/8",
        "bpm": f"{BPM} (quarter)", "passes": 6, "samples": n, "seconds": n / SR,
        "soundfont": "FluidR3_GM2-2.sf2 (Frank Wen, MIT; nixpkgs soundfont-fluid)",
        "gm_programs": {f"ch{c + 1}": f"{v[2]} = GM {v[1] + 1 if v[1] is not None else 'drums'}"
                        for c, v in CH.items()},
        "drum_keys": {"bodhran DUM": "41 Low Floor Tom", "bodhran taps": "62 Mute Hi Conga",
                      "shaker": "70 Maracas", "tambourine": "54 Tambourine"},
        "stem_rms_dbfs": {k: round(S.db(np.sqrt(np.mean((v * g) ** 2))), 1) for k, v in stems.items()},
        "stem_peak_dbfs": {k: round(S.db(np.max(np.abs(v * g))), 1) for k, v in stems.items()},
    }
    pathlib.Path(a.info).write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info["stem_rms_dbfs"]))


if __name__ == "__main__":
    main()
