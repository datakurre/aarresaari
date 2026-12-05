# Joulusaari theme

Joulusaari is a winter expedition across a cold blue sea. Snow gathers on the
islands, evergreen groves mark the high ground, and warm windows make the ports
feel safe. The travelling party is an original snow explorer in a cranberry
coat; a decorated sailboat crosses the sea and a small hot-air balloon handles
long flights. The map contains no words or borrowed characters.

All map art in this folder is original, standalone SVG with no scripts,
external fonts, links, or raster dependencies. `frame.webp` is generated from
this folder's `frame.svg` by `tools/frame/build.sh`. Blender renders the menu
coin and revealed coin faces from `tools/menu/blender/coins.py` and
`tools/coins/render_faces.py`. To inspect the vector pieces as a contact sheet,
run `tools/art/preview_theme_svgs.sh christmas`; it uses Inkscape for the SVG
renders and writes only to `/tmp` by default.

## Palette

| Token | Hex | Role |
| --- | --- | --- |
| `--winter-night` | `#10283b` | page, deep sea, and dark coin faces |
| `--ice-blue` | `#397b91` | sea details and water routes |
| `--snow` | `#edf6f5` | snow, land routes, and bright details |
| `--frost` | `#aacbd0` | island plateaus, nodes, and die |
| `--spruce` | `#31594d` | evergreen foliage and emerald coins |
| `--cranberry` | `#b63c50` | coat, air routes, and ruby coins |
| `--candle` | `#f2c86e` | windows, treasure, and reachable routes |
| `--ink` | `#17252c` | outlines and shadows |

## Art roles

| File | Role |
| --- | --- |
| `sea-tile.svg` | Seamless night-blue sea with fine snowflakes |
| `island-palm.svg` | Broad snow island with a cluster of evergreen trees |
| `island-rocky.svg` | Ridge island with icy rock faces and pines |
| `island-small.svg` | Small snowy islet with a few spruces |
| `port-fort.svg` | Larger warm-window lodge at a port |
| `port-town.svg` | Smaller winter cabin at a port |
| `party-walk.svg` | Six-frame walking snow-explorer sprite sheet |
| `ship.svg` | Small evergreen-sailed boat for sea paths |
| `balloon.svg` | Snowflake-marked hot-air balloon used for flights |
| `compass-rose.svg` | Frosted four-point compass |
| `frame.svg` / `frame.webp` | Snowy board border and its rendered version |
| `coin-back.svg` | Snowflake token back for the enlarged coin reveal |
| `coin-treasuremap.svg` | Folded map and cranberry route mark |
| `coin-treasure.svg` | Golden winter star, used for the goal treasure |
| `coin-pirates.svg` | A gust cloud and scattered coins for the loss event |
| `../menu/coin-christmas.webp` | Blender-rendered silver-and-spruce snowflake coin in the theme chooser |

Blender-rendered close-up coin faces live in `static/coins/faces/`:

| File | Role |
| --- | --- |
| `christmas-topaz.webp` | Candle-gold round gem on a gold snow-star coin |
| `christmas-emerald.webp` | Spruce-green step-cut gem on a gold star-ring coin |
| `christmas-ruby.webp` | Cranberry oval gem with chased petals |
| `christmas-pirates.webp` | Silver snowflake in midnight-blue enamel with a cranberry ring |
| `christmas-horseshoe.webp` | Raised silver snowflake on an icy-blue enamel coin |
| `christmas-blank.webp` | Pale enamel and star ring on worn silver |
| `christmas-treasure.webp` | Spruce star gem with a candle-gold centre |

The selected faces were rendered at 32 Cycles samples with OpenImageDenoise;
the menu coin used 48 samples. The shared Blender pipelines default to 96.

## Music and sound ids

The original soundtrack is rendered by `tools/music/christmas/build.sh` and
the theme refers to these ids from `src/Theme.elm`:

| Id | Use | Sound |
| --- | --- | --- |
| `music-menu` | Menu | A slow, original celesta and soft bell welcome |
| `music-main` | Exploring | A brighter, gently moving original winter tune |
| `music-treasure` | Treasure nearby | A warm, sparkling original major-key melody |
| `music-tension` | Danger | A low, restrained original minor-key pulse |
| `sfx-dice-roll` | Die throw | Wooden dice tumble and settle |
| `sfx-coin-flip` | Coin turn | A short bright metallic chime |
| `sfx-coin-gain` | Money or gem gain | Two rising chimes with a soft sparkle |
| `sfx-snowstorm` | Pirates take the money | A descending snowy gust and low chord |
| `sfx-balloon` | Balloon flight | A brief warm burner puff and airy lift |
| `sfx-win-fanfare` | Treasure or win | A short original bell fanfare |

Every melody and arrangement is original, generated from fixed seeds with
new chord progressions and rhythms. Music and most effects use synthesised
oscillators and filtered noise; the dice and coin-flip effects layer checked
CC0 recordings with synthesised cores. There are no song quotations or
sound-alike score motifs. The output is Ogg Vorbis plus AAC copies for older
Safari; only rendered audio is shipped. Recording sources and licences are
listed in `audio/README.md`.
