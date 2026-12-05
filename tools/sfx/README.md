# tools/sfx: layered sound effects (pilot)

`layer_sfx.py` builds `sfx-dice-roll` and `sfx-coin-flip`. Each one has three layers:

1. a CC0 recording from `samples/`, cut, faded and level-set;
2. the old synthesised effect from `tools/music/render.py` (same seed) mixed
   under it: the dice core is high-passed at 700 Hz and set to -9 dB, and the
   coin "ting" is set to -6 dB;
3. a 0.35 s synthetic small-room tail, then peak normalisation to -3 dBFS. The
   coin also gets a light tanh soft limit of about 1.5 dB on its first impact.

Run it through `tools/music/upgrade/build.sh`. The build writes to `static/audio-v2/`.

## Samples (all CC0 1.0, licences checked before they were copied here)

| File | Used for | Author | Source | Licence |
| --- | --- | --- | --- | --- |
| `samples/dice-shake-3.ogg` | dice in a cup, 0.40 to 0.85 s | Kenney Vleugels (kenney.nl), *Casino Audio* 1.1 | <https://opengameart.org/content/54-casino-sound-effects-cards-dice-chips> (`kenney_casino-audio.zip`) | CC0. See `samples/kenney-casino-audio-License.txt` |
| `samples/dice-throw-3.ogg` | dice landing on the table, placed at 0.40 s | same pack | same | CC0 |
| `samples/vinrax-coin_drop.wav` | coin hitting the table, 0.43 to 0.82 s (impact, two bounces, start of the spin-down) | Vinrax | <https://opengameart.org/content/coin-drop> ("Dropping coin on table") | CC0 (OpenGameArt licence field) |

The files are copied byte for byte from the downloads. Credit is optional under CC0,
but suggested: "Dice sounds: Kenney (kenney.nl), CC0. Coin: Vinrax (OpenGameArt), CC0."
