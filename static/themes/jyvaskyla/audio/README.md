# Jyväskylä theme audio

Ogg Vorbis, stereo, 44.1 kHz. Everything is synthesised from scratch by
`tools/music/jyvaskyla/render.py`, with no samples or recordings. To rebuild,
run `tools/music/jyvaskyla/build.sh`. It renders, encodes and verifies the
files.

## Leading motif: *Iltakellot* ("evening bells")

The soundtrack's leading motif is a short tower-bell tune, written for this
game. It is **original**. It is **inspired by the idea** of the Harju evening
chime (*Harjun iltasoitto*), a bell-tower tune played on summer evenings from
the Vesilinna tower on Harju hill in Jyväskylä: a bell melody at dusk over a
quiet lake town. It does **not** use, sample, transcribe or imitate the
recording or the melody of the real chime. We have neither its notes nor any
rights to it. Only the concept, a summer evening tower-bell tune, inspired
the motif.

- Contour: a held high note, a third down, two steps up, then a leap down to
  the tonic. The notes are in the arrays `BELLS_MENU`, `BELLS_MAIN`,
  `BELLS_SHORT` and `BELLS_SHORT_HOME` in `render.py`.
- Sound: a synthesised tower bell with a hum an octave down, a minor-third
  tierce and long decays of 3–4.5 s. A soft glockenspiel (celesta) plays an
  octave above it.
- Setting: summer-evening ambience with synth birdsong, filtered lake wind
  and a distant motorboat that crosses once per loop. Kantele-like plucks
  play under the bells.

| File (sound id) | Use of the motif |
| --- | --- |
| `music-menu` | Leads bars 1–16 as a 16-bar bell tune over the kantele waltz. The fiddle answers in bars 17–32, and the motif's opening returns in the last bar |
| `music-main` | Leads bars 1–16 with kantele an octave below. Fiddle and accordion play the *Järvien yli* tune in bars 17–32, and the motif's opening returns at the end |
| `music-treasure` | Short one-bar version in bars 4, 8 and 16, where the fiddle holds long notes |
| `music-tension` | Not used. This loop is the 5/4 runo-style *Tuulenpuuska* |

The other tunes (*Kesäilta* fiddle tune, *Järvien yli*, *Helmi*,
*Tuulenpuuska*) are also original. No traditional, recorded or film-score
melody is used.

## Files

| File | Duration | Size | Peak |
| --- | --- | --- | --- |
| `music-menu.ogg` | 53.33 s (loop) | 536 KiB | −2.1 dBFS |
| `music-main.ogg` | 76.80 s (loop) | 781 KiB | −1.9 dBFS |
| `music-treasure.ogg` | 53.33 s (loop) | 534 KiB | −2.3 dBFS |
| `music-tension.ogg` | 54.55 s (loop) | 580 KiB | −1.8 dBFS |
| `sfx-dice-roll.ogg` | 0.95 s | 18 KiB | −3.2 dBFS |
| `sfx-coin-flip.ogg` | 0.50 s | 10 KiB | −4.0 dBFS |
| `sfx-coin-gain.ogg` | 0.90 s | 17 KiB | −2.8 dBFS |
| `sfx-pirates.ogg` (wind-gust sting) | 2.40 s | 35 KiB | −3.2 dBFS |
| `sfx-balloon.ogg` (burner whoosh) | 1.90 s | 32 KiB | −4.8 dBFS |
| `sfx-win-fanfare.ogg` | 3.20 s | 50 KiB | −3.0 dBFS |

Each loop is rendered on a circular buffer, with reverb and bell tails
wrapped back to the start, so the loops join without a click. The ambience
curves complete a whole number of cycles per loop.
