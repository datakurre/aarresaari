# Vedenalainen kartta theme

Vedenalainen kartta ("the underwater map") is a diving expedition across a
seabed. The "sea" is open abyssal-teal water with faint light caustics, drifting
specks and bubbles; the islands are pale-sand reef flats on dark rock shelves,
dressed with coral fans, a brass-coloured brain coral, kelp strands, a rock arch
and sponges. Ports are a sunken brass habitat dome with lit portholes and a
marker buoy, and drowned stone ruins with a lit window and a pennant. The
travelling party is an original diver in a brass helmet with a round faceplate,
a navy suit, an air tank and a red scarf (the lead of the three-diver crew on
the subnautical postcards). A small brass submersible with portholes crosses
open water and a glass bubble craft with a brass gondola handles long flights.
Sea-glass current lanes are the sea routes, pearl-pale seabed trails the land
routes, and bubble dots the air routes. The map contains no words, logos or
borrowed characters, vehicles or emblems; the diver, submersible, habitat and
bubble craft are generic, original shapes.

The palette is taken from the subnautical postcard style block in
`tools/art/postcards/README.md` ("antique marine field-guide illustration ...
abyssal navy, teal, sea-glass, kelp, coral and brass; riveted porthole border")
and the cards in `tools/art/postcards/raw/subnautical/`, so board and cards
read as one set.

All map art in this folder is original, standalone SVG with no scripts,
external fonts, links, or raster dependencies (each under 8.5 KB, well under
the 30 KB limit). `frame.webp` is generated from this folder's `frame.svg` by
`tools/frame/build.sh subnautical`. Blender renders the menu coin and revealed
coin faces from `tools/menu/blender/coins.py` and `tools/coins/render_faces.py`.
To inspect the vector pieces as a contact sheet, run
`tools/art/preview_theme_svgs.sh subnautical`.

## Palette

| Token | Hex | Role |
| --- | --- | --- |
| `--abyss` / `--abyss-deep` | `#16465a` / `#0f2a3a` | open water, page, coin enamel |
| `--teal` | `#2e7d80` | enamel rings, frame band, mute ring, pirates coin rim |
| `--seaglass` | `#8fc9b9` | sea routes, air-route targets, blank coin, bubbles |
| `--kelp` | `#6f8f3e` | kelp strands, sea-grass |
| `--coral` | `#d9644a` | coral fans, buoy, sub fin, lost-game glow |
| `--brass` | `#c9a24a` | helmet, submersible, habitat, frame, compass, coin metal |
| `--sand` | `#e3d3a8` | reef flats, nodes, glades |
| `--pearl` | `#f2ece0` | land routes, die, treasure pearls |
| `--scarf` | `#b8402e` | the diver's scarf, map cross |
| `--ink` | `#14222b` | outlines and shadows |

Reachable routes and targets glow a light brass `#e8c878`.

## Art roles

| File | Role |
| --- | --- |
| `sea-tile.svg` | Seamless abyssal-teal water with light caustic lines, specks and bubbles |
| `island-palm.svg` | Reef flat with two coral fans, a brass brain coral, sponges and kelp |
| `island-rocky.svg` | Rock arch with coral, anemones and kelp |
| `island-small.svg` | Small reef with a brain coral, a sponge and a kelp strand |
| `port-fort.svg` | Sunken brass habitat dome with lit portholes and a coral-red marker buoy |
| `port-town.svg` | Drowned stone ruins with arches, a lit window, kelp and a pennant |
| `party-walk.svg` | Six-frame diver sprite sheet (720x120): brass helmet, air tank, red scarf, walking legs, rising bubbles |
| `ship.svg` | Small brass submersible with portholes, a conning hatch and a coral fin |
| `balloon.svg` | Glass bubble craft with a brass gondola and a porthole |
| `compass-rose.svg` | Riveted brass porthole compass with coral, brass, sea-glass and teal points |
| `frame.svg` / `frame.webp` | Riveted brass border with a teal-and-abyss inner band and porthole corners, ink outline; its rendered version |
| `coin-back.svg` | Brass token back: a spiral current and bubbles on abyssal navy inside a riveted teal ring |
| `coin-treasuremap.svg` | Folded sea chart with a reef, a dashed current and a red cross |
| `coin-treasure.svg` | Open chest with pearls, a coral gem and a sea-green gem (goal treasure) |
| `coin-pirates.svg` | An undertow whirlpool carrying the purse away (loss event) |
| `../../menu/coin-subnautical.webp` | Blender-rendered brass coin: spiral seashell and bubbles on abyssal-navy enamel, teal porthole ring |

Blender-rendered close-up coin faces live in `static/coins/faces/`:

| File | Role |
| --- | --- |
| `subnautical-topaz.webp` | Amber round gem with rays on a diving-brass coin |
| `subnautical-emerald.webp` | Sea-green step-cut gem in concentric rings |
| `subnautical-ruby.webp` | Coral-red oval gem with raised bubbles |
| `subnautical-pirates.webp` | Raised brass whirlpool and bubbles on abyssal-navy enamel, teal ring |
| `subnautical-horseshoe.webp` | Brass scallop shell on teal enamel (the lucky coin) |
| `subnautical-blank.webp` | Sea-glass enamel on a beaded brass disc |
| `subnautical-treasure.webp` | Brass-gold medallion with a pearl cabochon, rays and a bead ring |

The faces were rendered at 32 Cycles samples with OpenImageDenoise; the menu
coin used 48 samples.

## Music and sound ids

The original soundtrack is rendered by `tools/music/subnautical/build.sh` and
the theme refers to these ids from `src/Theme.elm`:

| Id | Use | Sound |
| --- | --- | --- |
| `music-menu` | Menu | Calm deep-flute lead over diving-bell chimes, sonar pings, slow pad and bubble runs (A mixolydian) |
| `music-main` | Exploring | Drifting reef groove: deep flute, kelp-harp arpeggio, soft sub pulse and toms, bubble accents (E dorian) |
| `music-treasure` | Treasure nearby | Bright flute, high bell sparkle, quick sub pulse and bubble runs (F major) |
| `music-tension` | Danger | Dark flute, muted harp ostinato, deep toms, sonar pings and a low current (B minor) |
| `sfx-dice-roll` | Die throw | Dice tumble and settle |
| `sfx-coin-flip` | Coin turn | A short metallic coin ting |
| `sfx-coin-gain` | Money or gem gain | Rising diving-bell notes, a bubble and a sonar top |
| `sfx-undertow` | Pirates take the money | An undertow: a swirling low current, a surge, a burst of bubbles and a falling flute line |
| `sfx-balloon` | Bubble-craft flight | An air puff, a rising stream of bubbles and two sonar blips |
| `sfx-win-fanfare` | Treasure or win | Diving-bell run, flute call, bubble roll, sub pulses and a warm chord |

The loss-event effect has its own theme name, as in the other themes
(`sfx-comet-take`, `sfx-snowstorm`, `sfx-monkeys`, `sfx-dust-storm`); the other
five ids match the jungle and martian sets. Every melody is original, generated
from fixed seeds with new chord progressions and rhythms; there are no song
quotations or sound-alike score motifs. Recording sources and licences are
listed in `audio/README.md`.
