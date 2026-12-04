# Coin backs

Close-up coin backs, shown big in the middle of the board before a turned coin
flips. Each file is a standalone SVG with no text, rasters, fonts, scripts, or external links.
`viewBox="0 0 400 400"`, coin centre (200,200), radius 184 (a transparent margin of about 4%).
Vite copies `static/` as is, so at runtime the files are at `coins/<name>.svg`.

| File | Theme | Design |
| --- | --- | --- |
| `pirate-back.svg` | PIRATE | Worn gold doubloon: skull and crossed cutlasses inside a twisted-rope ring, 16-point compass star, wave guilloche and hatched field, bead ring, milled rim |
| `moon-back.svg` | MOON | Silver lunar token: crescent moon and five-star cluster, ring of 24 stars, concentric circles, a rosette and wave guilloche, faint craters, bead ring, milled rim |

## Palette

- Pirate gold: highlight `#fff2c2`, bright `#efc455` / `#f6d987`, mid `#b7801c`, shadow `#8a5810`,
  field `#d9a940` → `#a8741b` → `#5e3c0c`, recess / tarnish `#3d2406` / `#2b1600`, specular `#fff1c8`.
- Moon silver: highlight `#ffffff`, bright `#dde4ec` / `#f2f6fa`, mid `#8f9bab`, shadow `#5f6a79`,
  field `#d6dde6` → `#9aa6b4` → `#4c5664`, recess `#232b38` / `#121822`, specular `#e6f2ff`.

## How the game should use them

1. When a coin is turned, choose the back for the current theme: `coins/pirate-back.svg`
   or `coins/moon-back.svg`.
2. Fly the coin to the centre of the board, then scale it up until it is bigger than the die.
   Show this back during the close-up.
3. Flip the coin (rotateY) and swap to the revealed face at 90°. The face is the coin's
   own art, not part of this folder.

Performance: each file has 3 filters (relief lighting with 6 primitives, cast shadow with 4,
and tarnish noise with 5), each on one element. Load the coin as an `<img>` or a CSS
`background-image`, not as inline SVG. The browser then draws the filters once into a
bitmap, and the fly, scale and flip animations use only CSS `transform`. Set the
`<img>` to its largest on-screen size (or use `width/height` 400–800) and scale *down*
from there, so the close-up stays sharp.

Light comes from the upper left (azimuth 225°). Keep the drop shadow under the coin
(if any) toward the lower right.
