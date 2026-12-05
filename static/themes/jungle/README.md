# Viidakkosaari theme

Viidakkosaari is a rainforest expedition along a wide teal river. Dense
canopy covers the islands, a vine-hung stone ruin and palms mark the high
ground, and ports are a vine-grown stone fort or a thatched stilt hut. The
travelling party is an original explorer in a deep-blue shirt, terracotta
scarf and ochre hat (the lead of the three-person crew on the jungle
postcards); a dugout sailboat crosses the river and a leaf-marked hot-air
balloon handles long flights. The map contains no words or borrowed
characters; the masks, ruins and animals are generic, original shapes.

The palette is taken from the jungle postcard style block in
`tools/art/postcards/README.md` (and the cards in
`tools/art/postcards/raw/jungle/`), so board and cards read as one set.

All map art in this folder is original, standalone SVG with no scripts,
external fonts, links, or raster dependencies (each under 2 KB, well under
the 30 KB limit). `frame.webp` is generated from this folder's `frame.svg` by
`tools/frame/build.sh jungle`. Blender renders the menu coin and revealed coin
faces from `tools/menu/blender/coins.py` and `tools/coins/render_faces.py`. To
inspect the vector pieces as a contact sheet, run
`tools/art/preview_theme_svgs.sh jungle`.

## Palette

| Token | Hex | Role |
| --- | --- | --- |
| `--river` / `--river-deep` | `#2a6966` / `#1d4a46` | page, river water |
| `--river-teal` | `#398b87` | water details, river-route coin |
| `--canopy` | `#285b42` | deep foliage, coin backs, pip colour |
| `--jade` | `#43866a` | palms and leaves, emerald coins |
| `--fern` | `#8ca878` | light foliage, nodes |
| `--ochre` | `#d7ad69` | hats, treasure, reachable routes |
| `--terracotta` | `#bd694d` | scarf, flags, air routes |
| `--linen` | `#eee0be` | footpaths, sails, die, compass |
| `--ink` | `#26372d` | outlines and shadows |
| `--bark` | `#7a5a3a` | trunks, wood, canoe hull |

## Art roles

| File | Role |
| --- | --- |
| `sea-tile.svg` | Seamless teal river with ripples and floating leaves |
| `island-palm.svg` | Broad rainforest island with two palms and undergrowth |
| `island-rocky.svg` | Island with a vine-hung stone ruin and trees |
| `island-small.svg` | Small islet with one palm |
| `port-fort.svg` | Vine-grown stone fort with a terracotta pennant |
| `port-town.svg` | Thatched stilt hut with a palm |
| `party-walk.svg` | Six-frame walking explorer sprite sheet (720x120) |
| `ship.svg` | Dugout sailboat with linen and fern sails |
| `balloon.svg` | Ochre balloon with canopy-green seams and a leaf mark |
| `compass-rose.svg` | Linen compass with leaf points |
| `frame.svg` / `frame.webp` | Linen-and-canopy leaf border and its rendered version |
| `coin-back.svg` | Bronze token back with three leaves |
| `coin-treasuremap.svg` | Folded map with a river and terracotta cross |
| `coin-treasure.svg` | Wooden chest of gold under jungle leaves (goal treasure) |
| `coin-pirates.svg` | A cheeky monkey running off with the purse (loss event) |
| `../menu/coin-jungle.webp` | Blender-rendered bronze-gold coin with three gold leaves on canopy enamel |

Blender-rendered close-up coin faces live in `static/coins/faces/`:

| File | Role |
| --- | --- |
| `jungle-topaz.webp` | Ochre round gem with rays on a bronze-gold coin |
| `jungle-emerald.webp` | Jade step-cut gem in a ring of raised leaves |
| `jungle-ruby.webp` | Red oval gem with chased petals |
| `jungle-pirates.webp` | Raised gold leaf on canopy-green enamel, terracotta ring |
| `jungle-horseshoe.webp` | Three-leaf gold sprig on river-teal enamel |
| `jungle-blank.webp` | Linen enamel on a beaded bronze disc |
| `jungle-treasure.webp` | Jade star gem with an ochre centre in a ring of leaves |

The faces were rendered at 32 Cycles samples with OpenImageDenoise; the menu
coin used 48 samples.

## Music and sound ids

The original soundtrack is rendered by `tools/music/jungle/build.sh` and the
theme refers to these ids from `src/Theme.elm`:

| Id | Use | Sound |
| --- | --- | --- |
| `music-menu` | Menu | Calm reed flute over marimba, log drums and bird calls (F major) |
| `music-main` | Exploring | Walking marimba melody, hand drums and shaker (A dorian) |
| `music-treasure` | Treasure nearby | Bright flute and high marimba with quick log drums (C major) |
| `music-tension` | Danger | Low flute, muted marimba pulse and deep toms (D minor) |
| `sfx-dice-roll` | Die throw | Wooden dice tumble and settle |
| `sfx-coin-flip` | Coin turn | A short metallic coin ting |
| `sfx-coin-gain` | Money or gem gain | Rising marimba notes with a bell top |
| `sfx-monkeys` | Pirates take the money | Synthetic monkey chatter, leaf rustle, falling marimba |
| `sfx-balloon` | Balloon flight | A burner puff, rising breeze and two bird calls |
| `sfx-win-fanfare` | Treasure or win | Marimba run, flute call, log-drum roll and a warm chord |

Every melody is original, generated from fixed seeds with new chord
progressions and rhythms; there are no song quotations or sound-alike score
motifs. Recording sources and licences are listed in `audio/README.md`.
