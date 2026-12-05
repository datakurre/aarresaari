# Aarrekartta audio

This folder holds only the sounds the pirate theme plays (`src/Theme.elm`,
`pirateTheme`). `music-storm` and the sound effects are synthesised from scratch
by `tools/music/render.py` (oscillators, filtered noise, envelopes, a synthetic
reverb), with no samples or recordings. The three `music-shanty-*` tracks are
rendered by `tools/music/shanty/` with the Fluid R3 GM SoundFont (MIT); see
`tools/music/shanty/README.md` for their sources and rights. The music uses
public-domain sea-shanty melodies or original tunes, without lyrics. Format:
Ogg Vorbis, stereo, 44.1 kHz. Music is about 85 kbps VBR and sound effects are
about 105 to 145 kbps. To regenerate the files, see `tools/music/README.md`.

`tools/music/build.sh` also renders `music-voyage`, `music-tavern` and
`music-treasure`. No theme plays them, so they were removed from this folder
(December 2026); delete them again after a rebuild. The shanty pipeline writes
to `static/audio-v3/` and the upgrade pilot to `static/audio-v2/`; those
folders are no longer kept, so copy a new shanty render into this folder by
hand and do not commit the pilot folders (everything under `static/` ships).

## Music (seamless loops)

| File | Length | Size | Game slot (`Theme` field) | Melody |
| --- | --- | --- | --- | --- |
| `music-shanty-chorus.ogg` | 64.0 s | 730 KiB | `music.menu` | Original call and response (see `tools/music/shanty/README.md`) |
| `music-shanty-march.ogg` | 60.0 s | 704 KiB | `music.mainLoop` | *Blow the man down* (trad., Roud 2624) |
| `music-shanty-fanfare.ogg` | 27.4 s | 292 KiB | `music.treasureNear` | Original brass sting and riff (see `tools/music/shanty/README.md`) |
| `music-storm.ogg` | 62.6 s | 652 KiB | `music.tension` | *Haul away, Joe* (trad., Roud 809), minor-mode version |

Each loop is rendered on a circular timeline: reverb and note tails that run
past the end are folded back onto the start, and the last bar leads into the
pickup of the first. Measured at the join, the sample step is smaller than the
99.9th percentile of the track's ordinary sample steps, so there is no click.

**Melodic source for the traditional tunes:** R. R. Terry (ed.), *The Shanty Book, Part I:
Sailor Shanties* (London: Curwen, 1921), Project Gutenberg eBook #20774. Only
the voice line is used. Terry's piano accompaniment is not used. The tunes are
anonymous 19th-century work-songs. The book was published before 1929, and
Terry died in 1938, so it is public domain in the US and also under life+70
rules (EU/Finland). Other early printings: Davis & Tozer 1887 (*Drunken
Sailor*), W. L. Alden in *Harper's* 1882 (*Shenandoah*), Whall 1910 (*Haul away,
Joe*), Bullen 1914 (*Blow the man down*). Note data and per-song notes are in
`tools/music/melodies.py`.

The music is written only from these shanty tunes and plain folk-band
instrumentation (fiddle, accordion, tin whistle, bodhrán). It does not use or
imitate any film-score themes, motifs or ostinato rhythms.

## Sound effects (one-shots)

| File | Length | Size | Sound | Suggested use |
| --- | --- | --- | --- | --- |
| `sfx-dice-roll.ogg` | 0.90 s | 13 KiB | Wooden dice rattling in a cup, then bouncing | When the die is thrown |
| `sfx-coin-flip.ogg` | 0.35 s | 6 KiB | Short metallic "ting" with a spin | Each step or coin turn on the map |
| `sfx-coin-gain.ogg` | 0.75 s | 11 KiB | Two-note bright pickup chime with sparkle | Gaining money or a gem |
| `sfx-pirates.ogg` | 2.40 s | 31 KiB | Comic descending brass "wah-wah-wah-waaah" and drum hit | Pirates take all the money |
| `sfx-balloon.ogg` | 2.20 s | 35 KiB | Burner puff and airy rising and falling whoosh | Balloon flight |
| `sfx-win-fanfare.ogg` | 3.00 s | 48 KiB | Brass arpeggio to a held chord, drum roll and cymbal | Treasure found or game won |

Peaks: all files from `render.py` are between -2.4 and -4.3 dBFS after
decoding, so none goes above -1 dBFS (the shanty tracks are limited below
-1 dBFS too; see their `render-info.json`). Music RMS is about -15 to -18 dBFS.
Total size is about 2.6 MB of Ogg plus 2.8 MB of AAC copies.

## Integration notes (for the game code)

Use the file name without `.ogg` as the sound id. The mapping is in
`src/Theme.elm` (see the music table above) and:

* `sfx-dice-roll`: on a throw.
* `sfx-coin-flip`: on each step or turned coin.
* `sfx-coin-gain`: when money or gems are gained.
* `sfx-pirates`: when the pirates take all the money.
* `sfx-balloon`: during a balloon flight.
* `sfx-win-fanfare`: when *Aarressaaren aarre* is found or the game is won.

Tips:

* Browsers start audio only after a user gesture (a click or tap), so start music from the first click.
* Crossfade between music tracks over 0.5 to 1 s instead of cutting.
* For a perfectly gapless loop, decode with Web Audio (`decodeAudioData` + `AudioBufferSourceNode.loop = true`). A plain `<audio loop>` can leave a tiny gap in some browsers.
* Suggested volumes: music about 0.5, sound effects about 0.8. Add a mute toggle.
* The server must answer HTTP Range requests (Vite does). Without them, Chromium misreports the `<audio>` duration of Ogg files.
* Older Safari (before 17.x) cannot play Ogg Vorbis. Every `.ogg` has an `.m4a` (AAC) copy next to it, made by `tools/audio/m4a.sh` from the same file (music 96 kbps, effects 128 kbps; music under 1 MB). `src/audio.js` plays `.ogg` where the browser supports it and `.m4a` otherwise. Neither is precached: `static/sw.js` caches each file the first time
`src/audio.js` asks for it (so only the one format the browser plays), then
serves it from the cache, offline too. The copies carry the same licence as their source.
* Memory: `src/audio.js` keeps the decoded sound effects but drops a decoded
  music track (about 0.35 MB per second) once it has faded out, and decodes it
  again when it is next played.
