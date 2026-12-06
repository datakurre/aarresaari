# Coin faces (close-up)

Physically based renders of the revealed coin faces, shown big in the middle of the
board after the coin back (`../pirate-back.svg`, `../moon-back.svg`) flips.
No text or numbers. Vite copies `static/` as is, so at runtime the files are at
`coins/faces/<theme>-<type>.webp`.

## Method

Blender 5.2.3 (nixpkgs) with Cycles, built by `tools/coins/render_faces.py`;
`tools/coins/build.sh [samples] [--only NAME ...]` renders selected faces and
converts both the full-size and slot-size WebP files.

- Each coin is a height field (numpy signed-distance shapes: rim, milled/reeded edge,
  bead or star ring, relief, engraving) turned into a 900×900-quad mesh, plus layer masks
  for a second metal, enamels and stone, and a fine bump map (lathe lines, hatching,
  grain). Procedural noise adds wear, small scratches and roughness variation; recesses
  are tarnished and high points rubbed bright.
- Metals: Principled BSDF, metallic 1, roughness 0.18–0.42 (gold, silver, steel, pewter,
  blackened silver). Enamel: dielectric with a clear coat. Moon rock: rough stone.
- Gems: faceted glass meshes (round brilliant, octagonal step cut, oval, five-point star,
  cabochon), IOR 1.55–1.77, volume absorption for the colour, in a bezel cup with a
  polished silver foil.
- Light: procedural studio world (soft box upper left, strip light right, dim sky) plus
  a key area light from the upper left and a cool fill from the lower right.
- Camera: 85 mm, straight down. Coin centre at the image centre, radius 92% of half
  the width (the same 184/200 framing as the backs). Transparent background, no shadow.
- Render: 800×800, 96 samples, OpenImageDenoise, AgX view with the Punchy look,
  PNG RGBA → WebP (`cwebp -q 85 -alpha_q 90 -m 6`).

## Files

| File | Bytes | Design |
| --- | --- | --- |
| `pirate-topaz.webp` | 74 460 | Gold coin, round amber-yellow topaz, sunburst rays, bead ring |
| `pirate-emerald.webp` | 68 360 | Gold coin, step-cut emerald, concentric rings and dots |
| `pirate-ruby.webp` | 61 858 | Gold coin, oval ruby, ring of twelve chased leaves |
| `pirate-pirates.webp` | 47 310 | Blackened silver token, skull and crossbones, red enamel ring, hammered field |
| `pirate-horseshoe.webp` | 52 160 | Gold rim, blue enamel field, steel horseshoe with nail holes, gold stars |
| `pirate-blank.webp` | 67 554 | Plain worn pewter disc with a rim and lathe marks |
| `pirate-treasure.webp` | 73 986 | Gold medallion: chest with brown enamel wood, heaped coins, ruby, rays, rope ring |
| `moon-silver.webp` | 91 760 | Silver coin, chiselled five-point star, small stars, star ring |
| `moon-gold.webp` | 117 746 | Star-gold coin, chiselled eight-point star, ray ring |
| `moon-ruby.webp` | 78 632 | Silver coin, round ruby, scattered four-point stars |
| `moon-emerald.webp` | 58 018 | Silver coin, mint aurora emerald, wave guilloche, star ring |
| `moon-pirates.webp` | 45 422 | Dark silver, navy enamel space, grumpy comet, red enamel ring |
| `moon-horseshoe.webp` | 43 602 | Silver rim, teal enamel, gold crescent moon, gold stars |
| `moon-blank.webp` | 44 998 | Silver rim, grey moon-rock field with craters |
| `moon-treasure.webp` | 80 660 | Gold medallion, star-shaped gem with a mint cabochon, rays, silver ring |
| `christmas-topaz.webp` | 75 810 | Gold coin with a candle-gold round gem, snow stars and rays |
| `christmas-emerald.webp` | 81 552 | Gold coin with a spruce-green step-cut gem and star ring |
| `christmas-ruby.webp` | 61 000 | Gold coin with a cranberry oval gem and chased petals |
| `christmas-pirates.webp` | 50 800 | Frosted silver snowflake over midnight-blue enamel and cranberry ring |
| `christmas-horseshoe.webp` | 52 730 | Gold rim, icy-blue enamel and raised silver snowflake |
| `christmas-blank.webp` | 31 908 | Worn silver disc with pale winter enamel and star ring |
| `christmas-treasure.webp` | 77 128 | Candle-gold medallion with a spruce star gem and gold centre |
| `jungle-topaz.webp` | 74 294 | Bronze-gold coin with an ochre round gem and rays |
| `jungle-emerald.webp` | 57 230 | Bronze-gold coin with a jade step-cut gem in a ring of leaves |
| `jungle-ruby.webp` | 61 222 | Bronze-gold coin with a red oval gem and chased petals |
| `jungle-pirates.webp` | 45 048 | Dark bronze, raised gold leaf over canopy-green enamel and terracotta ring |
| `jungle-horseshoe.webp` | 49 142 | Gold rim, river-teal enamel and a raised three-leaf gold sprig |
| `jungle-blank.webp` | 37 976 | Beaded bronze-gold disc with linen enamel |
| `jungle-treasure.webp` | 65 624 | Bronze-gold medallion with a jade star gem, ochre centre and leaf ring |
| `martian-topaz.webp` | 73 152 | Rusty copper coin with an amber round gem and sunburst rays |
| `martian-emerald.webp` | 62 336 | Copper coin with a blue-green step-cut gem in orbit rings |
| `martian-ruby.webp` | 82 120 | Copper coin with a rust-red oval gem and scattered four-point stars |
| `martian-pirates.webp` | 50 338 | Dark metal, raised copper dust-devil swirl over night-navy enamel and rust ring |
| `martian-horseshoe.webp` | 47 180 | Copper rim, blue-green enamel, cratered copper planet with an orbit and two moons |
| `martian-blank.webp` | 38 944 | Beaded copper disc with dune-sand enamel |
| `martian-treasure.webp` | 71 192 | Pale copper-gold medallion with a rust-red cabochon, rays and star ring |
| `subnautical-topaz.webp` | 74 266 | Diving-brass coin with an amber round gem and sunburst rays |
| `subnautical-emerald.webp` | 61 198 | Brass coin with a sea-green step-cut gem in concentric rings |
| `subnautical-ruby.webp` | 57 720 | Brass coin with a coral-red oval gem and raised bubbles |
| `subnautical-pirates.webp` | 60 990 | Dark metal, raised brass five-arm whirlpool and bubbles over abyssal-navy enamel and teal ring |
| `subnautical-horseshoe.webp` | 52 494 | Brass rim, teal enamel, raised brass scallop shell |
| `subnautical-blank.webp` | 38 388 | Beaded brass disc with sea-glass enamel |
| `subnautical-treasure.webp` | 72 602 | Pale brass-gold medallion with a pearl cabochon, rays and a bead ring |

The moon theme's `topaz` role uses `moon-gold.webp`, as `coin-topaz.svg` = `coin-gold.svg`
there. The Christmas theme adds a `christmas-*` set with winter-coloured metals,
gems, and snowflake reliefs, and the jungle theme a `jungle-*` set with
bronze-gold metals, canopy enamels and leaf reliefs, and the martian theme a
`martian-*` set with rusty copper, night-navy and blue-green enamels, orbit,
planet and dust-swirl reliefs, and the subnautical theme a `subnautical-*` set
with diving brass, abyssal-navy, teal and sea-glass enamels, bubble, whirlpool
and shell reliefs and a pearl cabochon; all are rendered by the same Blender
script (jungle, martian and subnautical at 32 samples).

## Slot copies (`*-256.webp`)

Each face also has a 256×256 copy, `<theme>-<type>-256.webp`, for the coins in the
board-frame slots (`View.Map.slotFace`). A slot coin is drawn about 35 CSS px wide,
about 70 device px on a retina screen, so 256 px is generous; the 800 px render
decodes to about 2.5 MB of memory each (about 18 MB per theme), which hurt older
iPads. The 800 px originals are still used for the big coin show after a flip and
for the admired (8× zoomed) slot coin.

The build script creates these from the just-rendered originals with libwebp
1.6.0 (nixpkgs `libwebp`), using the same encoder settings as above. For a
manual conversion:

```sh
dwebp <name>.webp -o /tmp/<name>.png
cwebp -q 85 -alpha_q 90 -m 6 -resize 256 256 /tmp/<name>.png -o <name>-256.webp
```

| File | Bytes |
| --- | --- |
| `pirate-topaz-256.webp` | 15 670 |
| `pirate-emerald-256.webp` | 12 664 |
| `pirate-ruby-256.webp` | 12 190 |
| `pirate-pirates-256.webp` | 10 944 |
| `pirate-horseshoe-256.webp` | 11 386 |
| `pirate-blank-256.webp` | 8 078 |
| `pirate-treasure-256.webp` | 13 800 |
| `moon-silver-256.webp` | 8 770 |
| `moon-gold-256.webp` | 13 748 |
| `moon-ruby-256.webp` | 11 056 |
| `moon-emerald-256.webp` | 10 938 |
| `moon-pirates-256.webp` | 10 278 |
| `moon-horseshoe-256.webp` | 9 866 |
| `moon-blank-256.webp` | 9 520 |
| `moon-treasure-256.webp` | 13 996 |
| `christmas-topaz-256.webp` | 16 170 |
| `christmas-emerald-256.webp` | 11 818 |
| `christmas-ruby-256.webp` | 12 724 |
| `christmas-pirates-256.webp` | 11 364 |
| `christmas-horseshoe-256.webp` | 10 886 |
| `christmas-blank-256.webp` | 7 700 |
| `christmas-treasure-256.webp` | 15 952 |
| `jungle-topaz-256.webp` | 16 090 |
| `jungle-emerald-256.webp` | 11 854 |
| `jungle-ruby-256.webp` | 12 812 |
| `jungle-pirates-256.webp` | 10 580 |
| `jungle-horseshoe-256.webp` | 10 584 |
| `jungle-blank-256.webp` | 9 200 |
| `jungle-treasure-256.webp` | 12 872 |
| `martian-topaz-256.webp` | 15 960 |
| `martian-emerald-256.webp` | 12 502 |
| `martian-ruby-256.webp` | 12 096 |
| `martian-pirates-256.webp` | 11 692 |
| `martian-horseshoe-256.webp` | 10 638 |
| `martian-blank-256.webp` | 9 450 |
| `martian-treasure-256.webp` | 14 622 |
| `subnautical-topaz-256.webp` | 15 686 |
| `subnautical-emerald-256.webp` | 12 278 |
| `subnautical-ruby-256.webp` | 11 940 |
| `subnautical-pirates-256.webp` | 13 380 |
| `subnautical-horseshoe-256.webp` | 11 194 |
| `subnautical-blank-256.webp` | 9 308 |
| `subnautical-treasure-256.webp` | 15 602 |

Re-make both sizes whenever `tools/coins/build.sh` re-renders the originals.

## Use

Show as `<img>` / SVG `<image>` at 800 px or smaller, scaled down; use the `-256`
copy when the coin is drawn smaller than about 120 CSS px. The face and
the back share the same framing, so they can swap at the 90° point of the flip with
the same box (`x = y = -r·200/184`, `size = r·400/184`).
