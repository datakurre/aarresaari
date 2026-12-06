# Vedenalainen kartta soundtrack renderer

`render.py` writes original fixed-seed music and synth effects to WAV. It uses
the shared NumPy synthesiser (`../synth.py`, `../render.py`) and the moon
renderer's composition helpers and pad/bass/bell primitives, and adds its own
deep-flute lead, diving-bell FM chime, kelp-harp pluck, sonar ping, bubble
blips and ocean-current wash.
The melodies are a seeded chord-tone walk with original rhythms, not a quoted
traditional tune or another score.

The dice and coin-flip effects use `tools/sfx/layer_sfx.py`: the synthesised
cores layered with the documented CC0 dice and coin recordings in
`tools/sfx/README.md`. All other effects are synthesised. No soundfont or
sample source files are copied to the game.

Run `tools/music/subnautical/build.sh` to render, encode Ogg and AAC, and check
file sizes, peaks, RMS levels, and seamless loop joins. Encoded audio goes to
`static/themes/subnautical/audio/`; `render-info.json` records the generated
instrument and stem-level details beside this script. Temporary WAV files are
removed at the end of the build.
