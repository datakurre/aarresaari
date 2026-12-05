# Event postcards

The pictures of the event cards (`src/Postcard.elm`). Only the **landscape**
pictures ship:

    static/postcards/<theme>/<slug>-landscape.webp

`<theme>` is `pirate`, `moon` or `christmas`; `<slug>` is one of the 19 event
slugs in `tools/art/postcards/README.md`. They are 612 px wide WebP at quality
80 (612x408 for the 3:2 card, `Postcard.aspect`), made by
`tools/art/postcards/ship.sh` from `tools/art/postcards/raw/<theme>/<slug>-landscape.png`.
The portrait pictures are not shipped.

- The build lists the landscape files it finds here (`vite.config.js`), and the
  game opens a card only for a listed file (`Theme.postcardFor`). An event
  without a landscape file in the active theme shows no card.
- They are not in the `static/sw.js` precache: each card is cached the first
  time it is shown. Offline, a card never shown before fails to load and is
  skipped, so the game never breaks.
- `devenv shell -- test` checks that every file here is named for a known theme
  and slug (`tests/static-files.mjs`).

No landscape pictures have been added yet, so no card is shown today.

**Credit:** artwork generated with FLUX 3.1 Image by Black Forest Labs, via
OpenRouter and OpenCode. Each picture's prompt, model and generation details
are in its `.generation.json` sidecar under `tools/art/postcards/raw/<theme>/`;
the art record is `tools/art/postcards/README.md`. The pictures are original
and text-free.
