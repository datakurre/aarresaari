# Joulusaari soundtrack renderer

`render.py` writes original fixed-seed music and synth effects to WAV. It uses
the shared NumPy synthesiser and the moon renderer's instrument primitives;
its chord progressions, tempo, melodies, and arrangements are distinct. The
music is composed by a seeded chord-tone walk with original rhythms, not by
quoting a traditional tune or another score.

The dice and coin-flip effects use `tools/sfx/layer_sfx.py`: the same
synthesised cores are layered with the documented CC0 dice and coin recordings
in `tools/sfx/README.md`. All other effects are synthesised. No soundfont or
sample source files are copied to the game.

Run `tools/music/christmas/build.sh` to render, encode Ogg and AAC, and check
file sizes, peaks, RMS levels, and seamless loop joins. Encoded audio goes to
`static/themes/christmas/audio/`; `render-info.json` records the generated
instrument and stem-level details beside this script. Temporary WAV files are
removed at the end of the build.
