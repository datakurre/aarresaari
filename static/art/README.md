# Aarrekartta art

Old hand-drawn treasure map: sepia pen-and-ink on aged parchment, hatching and
stipple shading, muted watercolour washes, gold leaf. Every file is a hand-written,
standalone SVG (no fonts, scripts, rasters or external links). Vite copies `static/`
verbatim, so at runtime the files are served at `art/<name>.svg`. The one raster,
`frame.webp`, is rendered from `frame.svg` (see below).

## Files

| File | Use | viewBox | Anchor / notes |
| --- | --- | --- | --- |
| `sea-tile.svg` | Seamless parchment sea: teal wash, grain, inked waves, stipple, lat/long hairline on the tile edges | 0 0 200 200 | Tile at 240 (the hairlines then form a 240-unit grid) |
| `island-palm.svg` / `island-rocky.svg` / `island-small.svg` | Transparent ink hatching, stipple, palm and hill icons | 240x170 / 260x180 / 160x120 | Masked to the island hull, `mix-blend-mode: multiply` |
| `port-fort.svg` / `port-town.svg` | Stone fort / huts with flag markers | 0 0 140 120 | Ground point (70,104) |
| `compass-rose.svg` | Golden compass rose (gold leaf, highlight, ink outline), fleur-de-lis north | 0 0 160 160 | |
| `frame.svg` | Treasure-map border: torn uneven edge with a burnt rim, coin band with a wash of age, hand-inked irregular double border, curled parchment scroll corners with ink flourishes | **none** (percent based) | Source of `frame.webp`; no longer loaded by the game. 1 unit = 1 drawing unit; torn edge 0-9, band 0-32, border lines 33-38; slot centres 19 from the edge; corners ~70x70 (flourishes to ~125) |
| `frame.webp` | The board frame the game draws: `frame.svg` pre-rendered, so the browser never recomputes its noise filters | 1912x1912 px | Made by `tools/frame/build.sh` (headless Chromium, 956x956 units at 2 px per unit, middle cleared, WebP q75 with lossless alpha). Derived from this project's own `frame.svg`, same licence. Rebuild it whenever `frame.svg` changes |
| `ship.svg` | Player piece: inked sloop, bow right | 0 0 120 120 | Waterline centre (60,92) |
| `ship-sketch.svg` | Decorative galleon sketch (not the piece) | 0 0 120 110 | Waterline y 92; ~80x74 |
| `sea-monster.svg` | Decorative sea serpent | 0 0 160 90 | Waterline y 70; ~110x62 |
| `x-mark.svg` | Faded red "X marks the spot" | 0 0 80 80 | Centre (40,40); ~50x50 |
| `coin-face-down.svg` | Plain uniform coin back (faded red disc) | 0 0 100 100 | Centre (48,48), r 44 |
| `coin-treasure.svg` | Aarressaaren aarre: inked chest, gold leaf | 0 0 120 110 | Chest centre (62,80) |
| `coin-*.svg` (others), `balloon.svg`, `pirate-flag.svg`, `die-face-*.svg`, `party-walk.svg` | Older comic-style art, unchanged | as before | |

On the map the coins themselves are plain `<circle class="coin coin--*">`, styled in `src/theme.css`.

## Palette

`src/theme.css` `:root`: `--parchment #f1e3c0`, `--sepia #3b2a1a`, `--faded-red #9c3b2b`,
`--faded-teal #2f6b6b` (= `--sea-ink`), `--gold-leaf #c9a14a`, `--gold-hi #f3d98a`,
`--gold-shade #8f6a24`, `--table #2a1c10`, `--burnt #5a2e12`, `--age-wash`, `--route-land #5a3418`, `--route-sea #1f5a70`,
`--route-air` (faded red), `--sand-wash`, `--green-wash`.

## Integration

Theme root class `.theme-map` (`.theme-comic` still works as an alias). Frame
(`View.Map.viewFrame`): a `<foreignObject class="art-frame">` over the viewport
(scaled by `phoneFrameScale` on phones) holding a `div` with
`border: 128px solid transparent; border-image: url(art/frame.webp) 256 stretch`,
as the last map layer before the slots. The 128-unit corners keep their size and
only the edge middles stretch, so the coin band (slot centres at 19) lines up as before. Decorations: `<image class="art-piece map__deco">`
in free sea spots. `x-mark.svg` is no longer drawn on the board (the treasure map's X is on the coin face).
