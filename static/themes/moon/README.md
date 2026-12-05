# Kuu (moon) theme

A second look and sound for Aarrekartta: a lunar map with crater highlands as
islands, dark maria as the sea, small domed bases as ports, a rover for the
party, a hovering lander for the sea piece and a glowing star-balloon for
flights. Calm, sparse and a little cosmic. Clean vector shapes with soft glows.
There is no text on the map.

Everything here is self-contained. The SVGs are standalone and have no
scripts, fonts, rasters or external links. Vite copies `static/` verbatim, so
at runtime the files are served at `themes/moon/<name>`.

## Switching the theme on

1. CSS: load `theme.css`, either with `import '../static/themes/moon/theme.css';`
   in `src/main.js` or with `<link rel="stylesheet" href="themes/moon/theme.css">`.
   Every rule is scoped under `.theme-moon`, so it can sit next to the pirate
   `src/theme.css` without either one affecting the other.
2. Put the class `theme-moon` on the `.app` root instead of `theme-comic`.
3. Art: read map art from `themes/moon/` instead of `art/`. Each file the
   pirate code names (`sea-tile.svg`, `ship.svg`, `party-walk.svg`, …) also
   exists here under that name as an identical copy of its moon file (see
   *Aliases*). Changing only the folder prefix is enough.
4. Sounds: the moon `Theme` record (below) gives the sound ids. They are paths
   relative to the `audio/` base in `src/audio.js`, so no JS change is needed.

## Files

| File | Role (pirate equivalent) | viewBox | Anchor / notes |
| --- | --- | --- | --- |
| `board-sea.svg` | Seamless lunar sea (mare) background tile (`sea-tile.svg`) | 0 0 200 200 | Tiles at any size. Edge-crossing shapes repeat on the opposite edge, and the grain uses `stitchTiles` |
| `island-crater.svg` | Large crater highland (`island-palm.svg`) | 0 0 240 170 | Transparent texture, stretched and masked to the landmass |
| `island-ridge.svg` | Ridged highland with montes (`island-rocky.svg`) | 0 0 260 180 | Same |
| `island-dome.svg` | Small highland with lunar domes (`island-small.svg`) | 0 0 160 120 | Same. Also used as the 80x60 detail |
| `port-dome.svg` | Port: glass-domed lunar base (`port-fort.svg`, `port-town.svg`) | 0 0 140 120 | Ground point (70,104) |
| `piece-rover.svg` | Party piece, still frame (one frame of `party-walk.svg`) | 0 0 120 120 | Ground point (60,100). Nose right; mirror to go left |
| `piece-rover-walk.svg` | Rover drive cycle, sprite sheet (`party-walk.svg`) | 0 0 720 120 | 6 frames of 120x120 side by side. Wheels turn 20° per frame (3 spokes, so the cycle loops). Use `steps(6)` and `translateX(-720px)` |
| `piece-lander.svg` | Sea/air piece: hovering lander (`ship.svg`) | 0 0 120 120 | Surface (waterline) centre (60,92). Cockpit right; mirror to go left |
| `balloon-star.svg` | Flight craft: star-balloon with a pod (`balloon.svg`) | 0 0 100 140 | Pod (basket) centre (50,124). Drawn by the game at 96x134 with the base at (48,119) |
| `coin-face-down.svg` | Hidden coin: night disc, crescent and stars | 0 0 100 100 | Centre (48,48), r 44, plus an ink drop shadow (same for all coins) |
| `coin-gold.svg` | Star-gold token, topaz role (300 €) (`coin-topaz.svg`) | 0 0 100 100 | same |
| `coin-emerald.svg` | Aurora-green emerald, emerald role (500 €) | 0 0 100 100 | same |
| `coin-ruby.svg` | Ruby, ruby role (1000 €) | 0 0 100 100 | same |
| `coin-silver.svg` | Silver star token. Spare, e.g. a purse or money icon in the UI | 0 0 100 100 | same |
| `coin-pirates.svg` | Space-pirate comet: takes all money (`coin-pirates.svg`) | 0 0 100 100 | same. Also the "lost" end-screen image |
| `coin-horseshoe.svg` | Lucky crescent moon: reveals one hidden coin | 0 0 100 100 | same |
| `coin-blank.svg` | Blank moon-rock coin | 0 0 100 100 | same |
| `coin-treasure.svg` | Goal (*Aarressaaren aarre*): glowing star-gem | 0 0 120 110 | Gem centre (62,70). The game anchor (62,80) is the shadow just below it |
| `compass-rose.svg` | Star compass for a board corner | 0 0 160 160 | North (aurora green) up |
| `frame.svg` | Board frame: space band with stars, silver rules and crescent corner brackets | none (percent based) | Source of `frame.webp`; no longer loaded by the game. Same build as the pirate frame: 0–33 coin band (slot centres at 19), inner rule at 33–39.5 |
| `frame.webp` | The board frame the game draws: `frame.svg` pre-rendered by `tools/frame/build.sh` (headless Chromium, 956x956 units at 2 px per unit, middle cleared, WebP q75 with lossless alpha) | 1912x1912 px | CSS `border-image` with a 256 px (128 unit) slice: corners keep their size, only the edge middles stretch. Derived from this project's own `frame.svg`, so it has the same licence as the rest of the moon art. Rebuild it whenever `frame.svg` changes |
| `theme.css` | Palette variables and `.theme-moon` rules | | See below |
| `audio/` | Music loops and sound effects (Ogg Vorbis) | | See *Audio* |

### Aliases (identical copies under the pirate names)

`sea-tile.svg` = `board-sea.svg`, `island-palm.svg` = `island-crater.svg`,
`island-rocky.svg` = `island-ridge.svg`, `island-small.svg` = `island-dome.svg`,
`port-fort.svg` = `port-town.svg` = `port-dome.svg`, `ship.svg` = `piece-lander.svg`,
`party-walk.svg` = `piece-rover-walk.svg`, `balloon.svg` = `balloon-star.svg`,
`coin-topaz.svg` = `coin-gold.svg`. The pirate set's `pirate-flag.svg` and
`die-face-*.svg` have no moon versions. The moon die is styled by CSS.

## Palette (`.theme-moon` custom properties)

| Token | Hex | Use |
| --- | --- | --- |
| `--space` | `#0b1026` | deep space: frame band, page background, dark coins |
| `--lunar` | `#c9d1dc` | lunar grey: highlands, nodes, buttons |
| `--crater` | `#6b7487` | crater shade |
| `--silver` | `#eef3fb` | silver highlight: land routes, UI text |
| `--teal` | `#2f7f9b` | teal sea: glass, horseshoe coin, glow |
| `--aurora` | `#7ef2c0` | aurora green: reachable (lit) routes, step rings, emerald |
| `--star-gold` | `#f5d76e` | star gold: treasure, topaz coin, known nodes |
| `--ink` | `#101320` | ink outlines |

Derived tones: `--mare #142a4f` (sea base), `--teal-bright #5cc3df` (sea route
dashes; plain teal is too dark on the mare), `--gold-deep #b8962f`,
`--silver-deep #8f99ab`, `--ruby #e2546f`.

Routes: land is a solid silver ridge line, sea is dashed bright teal and air is
pale dotted. All routes share one group filter that adds a dark ridge shadow
and a faint aurora glow, so the silver lines stay readable on the grey land.
Reachable routes turn wide aurora green, and the dimmed board drops to 45%
brightness.

## Audio (`audio/`)

Every sound is synthesised from scratch by `tools/music/moon/render.py`. It
uses FM bells, glass partials, synth plucks, detuned pads, a soft sub pulse
and filtered noise, with no samples. Melodies come from a seeded chord-tone
random walk, so they are original. No film theme or existing song is used.
Format: Ogg Vorbis, stereo, 44.1 kHz. Each loop is rendered on a circular
buffer, so it loops seamlessly. To rebuild: `tools/music/moon/build.sh`.

| File (sound id) | Game slot (`Theme` field) | Character |
| --- | --- | --- |
| `music-menu` | `music.menu` | *Kuunvalo*: D lydian, 72 bpm, pads, FM bells, slow pulse |
| `music-main` | `music.mainLoop` | *Meren yli*: A minor, 84 bpm, eighth-note arpeggio, bell/glass melody, heartbeat |
| `music-treasure` | `music.treasureNear` | *Tähtijalokivi*: E major, 66 bpm, glass melody, bell sparkle |
| `music-tension` | `music.tension` | *Komeetta*: D minor, 92 bpm, low pulsing ostinato, inharmonic bells |
| `sfx-dice-roll` | `sfx.diceRoll` | glassy clicks tumbling, three soft taps |
| `sfx-coin-flip` | `sfx.coinFlip` | glass "ting" with shimmer |
| `sfx-coin-gain` | `sfx.coinGain` | two rising bells and a sparkle |
| `sfx-comet-take` | `sfx.pirates` | descending synth glide over a whoosh, then a dark minor chord |
| `sfx-lander` | `sfx.balloon` | soft thruster whoosh with rumble |
| `sfx-win-fanfare` | `sfx.winFanfare` | bell arpeggio to a shimmering major chord |

## Exact keys for the game code

Palette class: `theme-moon`. Art folder: `themes/moon/` (pirate: `art/`).
Audio folder: `themes/moon/audio/` (pirate: `audio/`).

`src/audio.js` fetches `audio/<id>.ogg` (or `.m4a` where Ogg cannot play; both copies ship but only the played format is cached, on first use; see `static/audio/README.md`), and the Map art helper uses
`art/<file>`. The ids below start with `../themes/moon/`, so they resolve to
this folder with no JS or helper change:

```elm
moon : Theme
moon =
    { music =
        { menu = "../themes/moon/audio/music-menu"
        , mainLoop = "../themes/moon/audio/music-main"
        , treasureNear = "../themes/moon/audio/music-treasure"
        , tension = "../themes/moon/audio/music-tension"
        }
    , sfx =
        { diceRoll = "../themes/moon/audio/sfx-dice-roll"
        , coinFlip = "../themes/moon/audio/sfx-coin-flip"
        , coinGain = "../themes/moon/audio/sfx-coin-gain"
        , pirates = "../themes/moon/audio/sfx-comet-take"
        , balloon = "../themes/moon/audio/sfx-lander"
        , winFanfare = "../themes/moon/audio/sfx-win-fanfare"
        }
    , craftArt = "../themes/moon/balloon-star.svg"
    , craftFlight = "../themes/moon/balloon-star.svg"
    , craftBob = 6
    }
```

If the game adds folder fields instead, use the bare ids (`music-menu`, …,
`sfx-comet-take`, `sfx-lander`) and the files `balloon-star.svg`, with
`artDir = "themes/moon/"`, `audioDir = "themes/moon/audio/"` and
`cssClass = "theme-moon"`.

For offline play, add the files to `SHELL` in `static/sw.js`.
