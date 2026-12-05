# Aarrekartta audio

All sounds here are synthesised from scratch by `tools/music/render.py`
(oscillators, filtered noise, envelopes, a synthetic reverb). No samples,
recordings or modern arrangements are used. The music uses public-domain
sea-shanty melodies, without lyrics. Format: Ogg Vorbis, stereo, 44.1 kHz.
Music is about 85 kbps VBR and sound effects are about 105 to 145 kbps.
To regenerate the files, see `tools/music/README.md`.

## Music (seamless loops)

| File | Length | Size | Game moment | Melody (public domain) |
| --- | --- | --- | --- | --- |
| `music-voyage.ogg` | 65.5 s | 686 KiB | **Main loop** while sailing the map and taking turns | *Blow the man down* (trad., Roud 2624) |
| `music-tavern.ogg` | 61.9 s | 650 KiB | Title/start screen, player setup, game-over screen | *What shall we do with the drunken sailor?* (trad., Roud 327) |
| `music-treasure.ogg` | 60.0 s | 578 KiB | Calm or wondering moments: rules or help, the treasure-map view, and closing in on *Aarressaaren aarre* | *Shenandoah* (trad., Roud 324) |
| `music-storm.ogg` | 62.6 s | 652 KiB | Tense moments: pirates nearby, last rounds, low on money | *Haul away, Joe* (trad., Roud 809), minor-mode version |

Each loop is rendered on a circular timeline: reverb and note tails that run
past the end are folded back onto the start, and the last bar leads into the
pickup of the first. Measured at the join, the sample step is smaller than the
99.9th percentile of the track's ordinary sample steps, so there is no click.

**Melodic source for all four:** R. R. Terry (ed.), *The Shanty Book, Part I:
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

Peaks: all files are between -2.4 and -4.3 dBFS after decoding, so none goes
above -1 dBFS. Music RMS is about -15 to -18 dBFS. Total size is about 2.7 MB.

## Integration notes (for the game code)

Use the file name without `.ogg` as the sound id. Suggested mapping:

* `music-voyage`: the main in-game loop (`loop = true`).
* `music-tavern`: title, setup and end screens.
* `music-storm`: optional tension loop, for example after `sfx-pirates` or in the final rounds.
* `music-treasure`: optional calm loop for the rules or help screen, or when the treasure is near.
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
* Older Safari (before 17.x) cannot play Ogg Vorbis. Every `.ogg` has an `.m4a` (AAC) copy next to it, made by `tools/audio/m4a.sh` from the same file (music 96 kbps, effects 128 kbps; music under 1 MB). `src/audio.js` plays `.ogg` where the browser supports it and `.m4a` otherwise. Both are precached in `static/sw.js`. The copies carry the same licence as their source.
