# Marsin kartta theme

Marsin kartta is a survey expedition across a red planet. The "sea" is a
rust-red plain of drifting dust with dune ripples and small craters; the
islands are ochre mesas, rock spires and a wide crater; ports are glass-domed
outposts. The travelling party is a boxy six-wheeled rover driven by an
original explorer in a rust-red suit with a blue-green neck scarf and helmet
visor (the lead of the suited crew on the martian postcards). A dust-sand
skiff on runners crosses the dust plain and an ochre survey balloon with a
sensor pod handles long flights. Blue-green canals are the sea routes, frost-
pale rover tracks the land routes, and crater-chain dots the air routes. The
map contains no words, logos or borrowed characters, vehicles or emblems; the
rover, domes, skiff and balloon are generic, original shapes.

The palette is taken from the martian postcard style block in
`tools/art/postcards/README.md` (and the cards in
`tools/art/postcards/raw/martian/`), so board and cards read as one set.

All map art in this folder is original, standalone SVG with no scripts,
external fonts, links, or raster dependencies (each under 3.5 KB, well under
the 30 KB limit). `frame.webp` is generated from this folder's `frame.svg` by
`tools/frame/build.sh martian`. Blender renders the menu coin and revealed
coin faces from `tools/menu/blender/coins.py` and `tools/coins/render_faces.py`.
To inspect the vector pieces as a contact sheet, run
`tools/art/preview_theme_svgs.sh martian`.

## Palette

| Token | Hex | Role |
| --- | --- | --- |
| `--dust` / `--dust-deep` | `#a04a36` / `#6e2f24` | page, dust sea |
| `--rust` | `#a84f3b` | suit, pips, rings, dust-devil coin |
| `--burnt` | `#d77b4c` | balloon, pennants, planet discs |
| `--ochre` | `#e6c58d` | mesas, sails, treasure, reachable routes |
| `--sand` | `#c8a878` | dunes, rover hull, nodes, blank coin |
| `--canal` | `#5a9da0` | canals, domes, visor, scarf, air-route targets |
| `--navy` | `#172534` | night sky, frame band, coin enamel, air routes |
| `--frost` | `#f1e6d2` | rover tracks, die, compass, helmet |
| `--ink` | `#292724` | outlines and shadows |
| `--copper` | `#c0703f` | coin metal, coin rims |

## Art roles

| File | Role |
| --- | --- |
| `sea-tile.svg` | Seamless rust dust plain with dune ripples, small craters and pebbles |
| `island-palm.svg` | Broad mesa with two banded rock spires and boulders |
| `island-rocky.svg` | Wide crater with a sunlit rim and boulders |
| `island-small.svg` | Small mesa with one rock spire |
| `port-fort.svg` | Glass-domed outpost on a sand base with a burnt-orange pennant |
| `port-town.svg` | Two habitat domes and a beacon mast |
| `party-walk.svg` | Six-frame rover sprite sheet (720x120): explorer at the wheel, turning wheels |
| `ship.svg` | Dust-sand skiff on runners with ochre and blue-green sails |
| `balloon.svg` | Burnt-orange survey balloon with rust seams and a sensor pod |
| `compass-rose.svg` | Frost-white compass with an orbit ring and a small planet |
| `frame.svg` / `frame.webp` | Sand-and-navy border with orbit arcs, planets and stars, ink outline; its rendered version |
| `coin-back.svg` | Copper token back with a ringed planet on night navy |
| `coin-treasuremap.svg` | Folded survey map with a crater, a canal and a rust cross |
| `coin-treasure.svg` | Supply crate with amber, rust and blue-green crystals (goal treasure) |
| `coin-pirates.svg` | A dust devil whirling off with the purse (loss event) |
| `../menu/coin-martian.webp` | Blender-rendered copper coin: cratered planet, orbit and two moons on navy enamel |

Blender-rendered close-up coin faces live in `static/coins/faces/`:

| File | Role |
| --- | --- |
| `martian-topaz.webp` | Amber round gem with rays on a rusty copper coin |
| `martian-emerald.webp` | Blue-green step-cut gem in orbit rings |
| `martian-ruby.webp` | Rust-red oval gem with scattered stars |
| `martian-pirates.webp` | Raised copper dust-devil swirl on night-navy enamel, rust ring |
| `martian-horseshoe.webp` | Copper planet with an orbit and two moons on blue-green enamel |
| `martian-blank.webp` | Dune-sand enamel on a beaded copper disc |
| `martian-treasure.webp` | Copper-gold medallion with a rust-red cabochon, rays and star ring |

The faces were rendered at 32 Cycles samples with OpenImageDenoise; the menu
coin used 48 samples.

## Music and sound ids

The original soundtrack is rendered by `tools/music/martian/build.sh` and the
theme refers to these ids from `src/Theme.elm`:

| Id | Use | Sound |
| --- | --- | --- |
| `music-menu` | Menu | Calm pulse lead over copper bells, slow pad and a soft sub pulse (E lydian) |
| `music-main` | Exploring | Rolling rover groove: pulse lead, dust-harp arpeggio, sub drum, metal ticks (G dorian) |
| `music-treasure` | Treasure nearby | Bright open pulse lead, high copper bells and a quick sub drum (D major) |
| `music-tension` | Danger | Dark pulse lead, muted pluck ostinato, deep toms and storm wind (C minor) |
| `sfx-dice-roll` | Die throw | Dice tumble and settle |
| `sfx-coin-flip` | Coin turn | A short metallic coin ting |
| `sfx-coin-gain` | Money or gem gain | Rising copper bell notes with a glass top |
| `sfx-dust-storm` | Pirates take the money | A dust devil: rising grit whirl, a low gust and a falling pulse line |
| `sfx-balloon` | Balloon flight | A burner puff, thin rising wind and two bell blips |
| `sfx-win-fanfare` | Treasure or win | Copper bell run, pulse-lead call, sub-drum roll and a warm chord |

The loss-event effect has its own theme name, as in the other themes
(`sfx-comet-take`, `sfx-snowstorm`, `sfx-monkeys`); the other five ids match
the jungle set. Every melody is original, generated from fixed seeds with new
chord progressions and rhythms; there are no song quotations or sound-alike
score motifs. Recording sources and licences are listed in `audio/README.md`.
