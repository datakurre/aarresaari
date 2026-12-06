# Theme-chooser menu art

Blender renders (Cycles, OpenImageDenoise) for the theme chooser shown before
the first throw: big round coin buttons over a dark sea-chart plate. No
text in any image. Vite copies `static/` as is, so at runtime the files are at
`menu/<name>`.

| File | Size | Bytes | What |
| --- | --- | --- | --- |
| `coin-pirate.webp` | 512×512, alpha | 56.9 KB | Gold doubloon after `coins/pirate-back.svg`: skull and crossed cutlasses on an antique-gold hatched field, twisted rope ring, 16-point compass star, wave guilloche, bead ring, milled rim |
| `coin-moon.webp` | 512×512, alpha | 44.3 KB | Silver lunar token after `coins/moon-back.svg`: cratered crescent and five-star cluster on midnight-blue enamel, double ring, ring of 24 stars, rosette guilloche, bead ring, milled rim |
| `coin-christmas.webp` | 512×512, alpha | 40,674 | Frosted silver snowflake over spruce-green enamel, with cranberry enamel details |
| `coin-jungle.webp` | 512×512, alpha | 37,928 | Bronze-gold coin with three raised gold leaves on canopy-green enamel and a terracotta enamel centre (48 samples) |
| `coin-martian.webp` | 512×512, alpha | 38,660 | Rusty copper coin with a raised cratered planet on a tilted orbit and two small moons, night-navy enamel field, rust enamel ring, star ring (48 samples) |
| `coin-subnautical.webp` | 512×512, alpha | 38,976 | Diving-brass coin with a raised spiral seashell and four bubbles on abyssal-navy enamel, teal enamel porthole ring, brass rivets, bead ring (48 samples) |
| `backdrop.webp` | 720×720, opaque | 40.2 KB | Dark, vignetted portolan sea chart on crumpled parchment: teal watercolour sea in the middle, ragged inked coasts with white shore lines, islands, rhumb lines (sepia, faded red, faded green) from a centre hub and a ring of 16 hubs, fold creases, compass rose lower right, burnt dark rim |

Coins: top-down 85 mm camera, coin radius 92% of half the image (235.5 px),
key light from the upper left, a soft contact shadow toward the lower right
that is faded out inside the inscribed circle (so the image is a clean disc
on any background). The coin is the whole visible button, centred.

## Settings

- Blender 5.2 (nixpkgs), Cycles CPU, 96 samples (adaptive), OIDN denoiser.
- Coins: AgX view transform, "Punchy" look (as `tools/coins/`); height field
  1024² maps, 640² grid mesh; metal / clear-coated enamel materials;
  transparent film + shadow catcher.
- Backdrop: Standard view transform (palette hex values as written); 1440²
  numpy colour/height/roughness maps on a plane, orthographic camera, low warm
  sun from the upper left + an overhead spot.
- WebP via `cwebp -m 6`: coins `-q 82 -alpha_q 90`, backdrop `-q 90 -sharp_yuv`.

## Build

```sh
tools/menu/blender/build.sh [samples] [--only THEME]
# default 96 samples; about 3 min for all art on 12 cores
# Blender coin only: tools/menu/blender/build.sh 48 --only christmas
```

Scripts: `tools/menu/blender/coins.py` (designs), `coinkit.py` (height-field
coin toolkit, a trimmed copy of `tools/coins/render_faces.py` plus coin body
and shadow catcher), `backdrop.py`. Needs nix (Blender, libwebp, ImageMagick).

## Using them in the game

The chooser is `viewChooser` / `viewChooserButtons` in `src/Main.elm`
(`.chooser-layer` > `.chooser__shade` + `.chooser` > `button.chooser__opt` >
`img.chooser__coin`), styled in `src/style.css`.

1. Coin images: give each theme a menu coin (e.g. a `menuCoin` field in
   `Theme.elm`: `"../menu/coin-pirate.webp"`, `"../menu/coin-moon.webp"`)
   and use it for the `img.chooser__coin`
   `src` instead of `t.coinBack` (the close-up flip keeps `coinBack`).
2. Backdrop: put it on `.chooser__shade`, e.g.
   `background: rgba(8, 6, 4, 0.35) url(menu/backdrop.webp) center / cover;`
   (the plate is already dark, so the shade can be much lighter than 0.62;
   or keep the map visible and use the backdrop only for the portrait menu,
   `.portrait-menu { background: #0c0805 url(menu/backdrop.webp) center / cover; }`).
3. Sizes: the art is 512 px, sharp up to ~170 CSS px at 3× DPR; the chooser
   buttons can grow (e.g. `min(9rem, 30vw, 26vh)`). Keep
   `.chooser__opt { border-radius: 50% }`; the `--active` gold ring sits just
   outside the coin edge. Add `menu/*.webp` to the service-worker precache.
