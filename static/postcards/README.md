# Event postcards

The pictures of the event cards (`src/Postcard.elm`). Only the **landscape**
pictures ship:

    static/postcards/<theme>/<slug>-landscape.webp          (the primary card)
    static/postcards/<theme>/<slug>-landscape-alt-<n>.webp  (its alternatives, n = 1, 2, ...)

`<theme>` is `pirate`, `moon`, `christmas`, `jungle`, `martian` or `subnautical`; `<slug>` is one of the 19 event
slugs in `tools/art/postcards/README.md`. They are 612 px wide WebP at quality
80 (612x408 for the 3:2 card, `Postcard.aspect`), made by
`tools/art/postcards/ship.sh` from `tools/art/postcards/raw/<theme>/<slug>-landscape.png`
(or `.jpg`), and the alternatives from `raw/<theme>/<slug>-landscape-alt-<n>.png`
(or `.jpg`). The portrait pictures are not shipped.

- **Alternatives ship only with their sidecar.** `ship.sh` converts an
  alternative only when `raw/<theme>/<slug>-landscape-alt-<n>.generation.json`
  exists, and `tests/static-files.mjs` fails for a shipped alternative without
  one, or without its primary card.
- **Selection.** When an event's card is queued, the game picks one of its
  pictures (the primary and every shipped alternative) at random with equal
  chance (`Postcard.pickVariant`, seeded per game from the map seed, so a game
  picks reproducibly). The picked picture stays the card's. If it fails to
  load, the card falls back to the primary picture once; if the primary fails,
  the card is skipped. An alternative never stands in for a missing primary.

- The build lists the landscape files it finds here (`vite.config.js`), and the
  game opens a card only for a listed primary file (`Theme.postcardVariants`). An event
  without a landscape file in the active theme shows no card.
- They are not in the `static/sw.js` precache: each card is cached the first
  time it is shown. Offline, a card never shown before fails to load and is
  skipped, so the game never breaks.
- `devenv shell -- test` checks that every file here is named for a known theme
  and slug (`tests/static-files.mjs`).

**Credit:** artwork (primary cards and alternatives) generated with FLUX 3.1
Image by Black Forest Labs, via OpenRouter and OpenCode. Each picture's prompt, model and generation details
are in its `.generation.json` sidecar under `tools/art/postcards/raw/<theme>/`;
the art record is `tools/art/postcards/README.md`. The pictures are original
and text-free.
