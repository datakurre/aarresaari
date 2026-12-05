# FLUX postcard source art

This is the source-art workspace for the game's event postcards. The generated
PNG/JPEG files are high-resolution originals for review, cropping, paint-over,
or downscaling.

## In the game

The postcard presentation exists (`src/Postcard.elm`: the event mapping and
the card queue; `src/Main.elm` `viewPostcard`: the card overlay). The card is
**landscape** (3:2, `Postcard.aspect`), and only landscape pictures ship:

    raw/<theme>/<slug>-landscape.{png,jpg}        ->  static/postcards/<theme>/<slug>-landscape.webp
    raw/<theme>/<slug>-landscape-alt-<n>.{png,jpg} ->  static/postcards/<theme>/<slug>-landscape-alt-<n>.webp

`ship.sh` makes the shipped copies (612 px wide WebP, quality 80), only for
the themes registered in `src/Theme.elm`. It ships an alternative only when its
`<slug>-landscape-alt-<n>.generation.json` sidecar exists (the PNG is used when
both a PNG and a JPEG exist) and lists the alternatives it left out. The build
picks up every landscape file in `static/postcards/` (see `vite.config.js`);
an event without one in the active theme shows no card, never a portrait
picture. The cards are cached on first show, not precached, so adding one needs
no `static/sw.js` change. See `static/postcards/README.md`.

Portrait raws (816x1224) and landscape source images are kept for review; only
the processed WebP copies ship. `ship.sh` accepts PNG and JPEG landscape raws,
and sidecars record any format conversion.

## Art credit and generation record

Artwork is generated with **FLUX 3.1 Image by Black Forest Labs**, through
OpenRouter and OpenCode's `generate_image` tool, configured by
`experimental.image_generate`. The theme folders under `raw/` contain one
`.generation.json` sidecar per image. Each sidecar records the exact prompt,
model, output/parameter details, references actually used, and usage metadata
if the tool returns it. The model endpoint does not expose reproducible seeds;
sidecars must say `seed: null` rather than inventing a seed. Keep provider
credentials out of prompts and sidecars.

If the active OpenCode build does not expose `generate_image`, check its
version; use a current ad-hoc OpenCode build through Nix with the existing user
configuration rather than bypassing OpenCode with a direct provider API call.

## Making a consistent series

Each theme's cards repeat one stable style block. Keep the aspect ratio, border,
palette, linework, rendering technique, composition guidance, and recurring
characters/props fixed; change only the event scene. Generate one image per
event, not a contact sheet. Use text-free images and follow the project's
no-third-party-IP rule.

| Theme | Fixed visual language |
|---|---|
| `pirate` | Hand-painted storybook, sepia pen-and-ink cross-hatching and stipple, sea-glass teal, parchment ochre, faded red and gold, deckle-edged parchment border; recurring cobalt/cranberry/green crew. |
| `moon` | Sparse, clean outlined vector illustration, restrained glows and little grain, deep navy, lunar silver, teal, aurora mint and star-gold; matching navy star/crescent border and suited rover crew. |
| `christmas` | Crisp, friendly hand-inked storybook shapes, muted flat winter colors and light snow grain, ice blue, frost, spruce, cranberry and candle gold; matching frosted border and cranberry-coated explorer. |
| `subnautical` | Antique marine field-guide illustration, cross-hatching and watercolor, abyssal navy, teal, sea-glass, kelp, coral and brass; riveted porthole border and a recurring three-diver crew. |
| `martian` | Retro planetary field-guide illustration, charcoal contours and dusty gouache, rust, burnt orange, ochre, dune sand, muted blue-green and night-sky navy; orbit/star border and a recurring suited crew with rover. |
| `jungle` | Hand-painted botanical travel plate, dark-green ink, cross-hatching and layered foliage, canopy/jade/fern greens, river teal, ochre, terracotta and linen; leaf-engraved border and a recurring three-person expedition. |

`subnautical` is a visual-only theme study under `raw/`; it is not yet
registered in `src/Theme.elm` or selectable in-game. `jungle` (Viidakkosaari)
and `martian` (Marsin kartta) are registered and their landscape cards ship
from `ship.sh`; their board art in `static/themes/<theme>/` takes its palette
from these style blocks.

The configured FLUX model accepts text input and image output, so reference
images are not available for this set. A reference-image attempt may cause
OpenCode to select another model. Series consistency is therefore prompt-led,
not guaranteed: after generation, compare each theme as a contact sheet for
palette, border, style, text artifacts, character/prop drift, and event
readability. Regenerate clear outliers using the same theme style block. Since
seeds are unavailable, even an identical prompt cannot reproduce an image
exactly.

Preserve the tool's original PNG/JPEG as the raw. Convert or downscale a copy
for game use with `ship.sh` (landscape raws only). Keep the credit line below
with any shipped copy (it is repeated in `static/postcards/README.md`).

Each event has a portrait original (`<slug>.png`) and a separately composed
landscape companion (`<slug>-landscape.png` or `.jpg`). Landscape prompts specify a wide
3:2 scene and retain the same event, palette, border, linework, and cast; they
are new compositions, not crops or rotations of the portraits. A tool test
confirmed FLUX responds to the explicit wide prompt with 1224×816 JPEG output.
Check each sidecar for the actual output details, since the image tool does not
expose an aspect-ratio parameter.

Optional landscape alternatives use `<slug>-landscape-alt-1.png` and
`<slug>-landscape-alt-2.png`, each with its own sidecar. Keep the primary
`<slug>-landscape` source unchanged; alternatives must show the same event in a
meaningfully different composition while preserving the theme's style block.
They ship (with `ship.sh`) once their sidecar exists. The game picks among
the primary and the shipped alternatives at random, with equal chance, when the
card is queued (`Postcard.pickVariant`, seeded per game from the map seed); a
picked alternative that fails to load falls back to the primary once, then the
card is skipped. Keep the credit line in `static/postcards/README.md` for
every shipped copy, alternatives included.

The raw archive contains two landscape alternatives for every one of the 19
events in all six theme folders (228 alternate images total), alongside each
theme's primary landscape and portrait set. Pirate, Moon, Christmas, Jungle
and Martian are the registered themes; Subnautical remains a visual study until
it is registered in the game.

## Event slugs

`island-landfall`, `first-sea-voyage`, `first-balloon-flight`, `free-sail`,
`pirates-cove-discovery`, `port-royal-bounty`, `topaz-haul`, `emerald-haul`,
`ruby-haul`, `cartagena-double-haul`, `treasure-map-clue`, `treasure-found`,
`pirates-steal-purse`, `marooned`, `mangrove-trapped`, `hurricane-strike`,
`escaped-trap`, `treasure-returned`, and `mutiny`.

## Generation

Generated with OpenCode's `generate_image` tool using the model configured in
`experimental.image_generate` (`openrouter/black-forest-labs/flux-3-1-image`).
The theme subfolders under `raw/` hold the original image files and metadata
sidecars. A landscape raw is named `<slug>-landscape.png` or
`<slug>-landscape.jpg` beside the portrait `<slug>.png`, with its own sidecar.
