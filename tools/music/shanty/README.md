# tools/music/shanty: energetic pirate-shanty music (pilot v3)

Pilot only. Output goes to `static/audio-v3/`. Nothing in `static/audio/`,
`static/audio-v2/`, `static/themes/` or the game code is changed. The shipped
copies of these tracks live in `static/audio/` (copied by hand);
`static/audio-v3/` is not kept in git, so delete it after a render (it would
otherwise ship in `dist/`).

```sh
tools/music/shanty/build.sh     # needs only Nix, about 30 s
```

| File | What it is |
| --- | --- |
| `make_shanty.py` | Builds the three arrangements as MIDI, renders each stem with FluidSynth, folds the tails into a circular loop, adds reverb, normalises with a circular peak limiter |
| `music-shanty-*.mid` | All parts of each track in one format-0 MIDI file. The loop starts at tick 0, and notes that run past the end are wrapped to the start |
| `render-info.json` | GM programs, stem levels, final RMS and peak, and limiter gain reduction from the last render |
| `build.sh` | Renders, encodes to Ogg Vorbis (`-q:a 2`, as in `../build.sh`) and runs `../verify.py static/audio-v3` |

## Tracks

| Track | Length | Tempo, key | Material | Instruments (GM) |
| --- | --- | --- | --- | --- |
| `music-shanty-march` | 60.00 s, 8 passes | 128 bpm, 2/4 shuffle, G major | *Blow the man down* (trad.) from `../melodies.py`. Each 6/8 bar becomes one 2/4 bar with triplet eighths | Violin and Accordion lead, Recorder whistle answers in the held notes, Tuba oom, off-beat accordion, kick and floor-tom stomp plus handclap on every beat, tambourine |
| `music-shanty-chorus` | 64.00 s, 8 units of 4 bars | 120 bpm, 4/4, C major | **Original** call and response: a 2-bar call (4 variants), then the crew sings the same 2-bar answer every time | Accordion, then Violin for the call; Choir Aahs (two octaves) and Voice Oohs for the crew, with Recorder and Brass doubling later; Tuba oom-pah, march drums, claps |
| `music-shanty-fanfare` | 27.43 s, 16 bars | 140 bpm, 4/4, D major | **Original** 2-bar brass sting, then a brass riff groove and a turnaround that rolls back into the sting | Trumpet lead, Brass Section, Trombone harmony, fast Violin 16th-note runs, Acoustic Bass, kit drums |

## Sources and rights

* **Melody of the march:** *Blow the man down* (Roud 2624), an anonymous
  19th-century halyard shanty, taken from R. R. Terry, *The Shanty Book* (1921).
  The book was published before 1929 and Terry died in 1938, so it is public
  domain. See `../melodies.py` for the full provenance. Only the bare tune is
  used; the arrangement is new.
* **Chorus and fanfare:** original melodies written for Aarrekartta (2026).
  The pitches are `RESPONSE`, `CALLS`, `STING` and `RIFF_*` in `make_shanty.py`.
* **Sound:** Fluid (R3) GM SoundFont by Frank Wen, MIT licence (nixpkgs
  `soundfont-fluid`, file `FluidR3_GM2-2.sf2`). The soundfont is not stored in
  the repository, and only rendered audio is shipped. See
  `../upgrade/README.md` for the full licence text and the caveat about the 2002
  readme. Credit line: *Rendered with the Fluid R3 GM SoundFont by Frank Wen (MIT).*

## Originality note (chorus and fanfare)

The chorus hook and the fanfare are original. They were written so that they
would not sound like the film theme "He's a Pirate" (*Pirates of the
Caribbean*, 2003). They differ from it in:

* **Key:** major (C and D), not D minor.
* **Meter:** straight 4/4, not driving 6/8.
* **Instruments:** accordion, choir and brass oom-pah, with no string
  ostinato.
* **Hook:** a descending answer, *C C A – G G E – F F D E C*, not a rising
  stepwise one.

They were also checked against the film theme by interval pattern. Each part
and each joined sequence was compared with the theme's main hook phrases and its
string ostinato:

* the call variants
* the crew answer
* the whole chorus
* the sting
* each riff
* the whole fanfare

The check looked for any shared sequence of 6 successive intervals, both as
written and with repeated notes merged. It found **no shared 6-interval
sequence**, and also no shared 5-interval sequence. The film's notes are
deliberately not stored in this repository. The check was run as a throwaway
script outside it.
