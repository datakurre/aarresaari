# Aarrekartta: agent guide

Single-player, Finnish-language treasure-map game (Elm 0.19.2 + Vite, PWA, GitHub Pages).
Inspired by the board game Afrikan tähti. The goal is "Aarressaaren aarre".

## Commands (devenv)

```sh
devenv shell          # enter the dev environment (elm, elm-test, node, elm-format)
devenv shell -- test  # elm-test (must stay green)
devenv shell -- build # npm run build -> dist/
devenv shell -- dev   # Vite dev server on :8000
```

Always run `test` and `build` before committing. CI (`.github/workflows/ci.yml`) and the
Pages deploy run the same commands on every push to `main`.

## Playing the game (for agents)

Use this when driving the live app in a browser (for example via `playwright-python` over CDP on `http://127.0.0.1:$AGENT_SANDBOX_BROWSER_CDP_PORT` or headless Chromium) to test gameplay or iterate on the UI.

### Rules summary

- **Goal:** Find **Aarressaaren aarre** under a face-down coin and bring it back to **Tortuga** or **Merirosvojen poukama** within `150` turns (`Game.maxTurns`), or the crew mutinies.
- **Money & travel:** Start with `300 €`. Leaving a port by sea costs `100 €`; if `< 100 €` at a port with sea routes, rolling lets you sail `1–2` sea steps for free. A hot-air balloon (`Ilmapallo`, `500 €`) flies between air-linked ports without a die roll and turns the landing port's coin.
- **Coins & places:** Only the coin at the **end** of a move is turned (free). **Merirosvot** take all your money; **Aarrekartta** adds a coin slot showing a minimap with an `X` for the treasure; **Port Royal** pays `+500 €` on first arrival; **Cartagena** doubles gems; **Hurrikaaniranta** blank skips 3 turns; **Autiosaari** and **Mangrovesuo** trap you until you roll `1–2` (or fly from Autiosaari).

### UI selectors & turn loop

There is no on-screen text; controls use CSS classes and Finnish `aria-label`s:

1. **Theme chooser (`.chooser`):** On startup, click a theme button (e.g. `button[aria-label="Merirosvokartta"]`) or roll the die to dismiss it.
2. **Postcards (`.postcard`):** Event cards appear as `div.postcard[role="dialog"]` (`postcard--loading` while loading) and intercept pointer events. Dismiss by clicking `.postcard__card` (or pressing `Escape`) before interacting with the board.
3. **Roll the die (`.die-drag`):** Ready when it has class `die-drag--ready` (and `die-drag--walk` while picking a destination). Focus `.die-drag` and press `Enter` or `Space` to roll in place; read the result from `.die-drag [role="img"]` (`aria-label="Noppa: <n>"`).
4. **Move:** Click any `.node__hit[data-node]` to walk there. To fly when affordable at an air-linked port, click `.craft__hit` (`aria-label="Ilmapallo"`) and then a `.flymode__target` (or `.flymode__backdrop` to cancel). When `< 100 €` at a port with sea routes, click `.sail__hit` (`aria-label="Ilmainen merimatka"`) and then a `.node__hit` to sail `1–2` sea steps for free.
5. **Inspect & end:** Collected coins/maps appear in `.slot[data-slot]`; `.money__coin` counts `100 €` coins. On win or loss, `.endscreen__coin` appears; click it to start a new game.

## Architecture

- `src/Game.elm`: rules only. Dice, walks, money, coins, win and lose. No map shapes or art.
- `src/Map.elm`: procedural map generator. `Map.generate` builds islands in the sea;
  `LandWithLakes` is the other style. Keep the layout deterministic per seed.
- `src/Stone.elm`: coin types and their effects.
- `src/Theme.elm`: the theme record. Every visual and sound choice a theme makes lives
  here: names, art folder, coin faces, menu coin, craft (balloon) art, music ids, sound
  effect ids, and the CSS class. Add a theme here and nowhere else in game code.
- `src/View/Map.elm`: the SVG board. Reads art paths from the active theme.
- `src/Main.elm`: the app shell (theme chooser, portrait menu, mute, audio ports).
- `src/audio.js`: plays whatever sound id the theme names. It has no theme logic.
- `static/`: everything copied as-is into the build. `static/sw.js` is the offline cache
  (see "Offline cache" below).
- `tests/`: elm-test suites. Map, Game, Stone, Theme, Dice and the view helpers.

## Themes

Six themes ship today: pirate (default), moon, Christmas, jungle (Viidakkosaari), martian (Marsin kartta), and subnautical (Vedenalainen kartta). Each theme has its own folder:

| Theme | Art | Music and sound | Menu coin | Coin faces |
|---|---|---|---|---|
| pirate | `static/art/` (SVG) | `static/audio/` | `static/menu/coin-pirate.webp` | `static/coins/faces/pirate-*.webp` |
| moon | `static/themes/moon/` (SVG) | `static/themes/moon/audio/` | `static/menu/coin-moon.webp` | `static/coins/faces/moon-*.webp` |
| christmas | `static/themes/christmas/` (SVG) | `static/themes/christmas/audio/` | `static/menu/coin-christmas.webp` | `static/coins/faces/christmas-*.webp` |
| jungle | `static/themes/jungle/` (SVG) | `static/themes/jungle/audio/` | `static/menu/coin-jungle.webp` | `static/coins/faces/jungle-*.webp` |
| martian | `static/themes/martian/` (SVG) | `static/themes/martian/audio/` | `static/menu/coin-martian.webp` | `static/coins/faces/martian-*.webp` |
| subnautical | `static/themes/subnautical/` (SVG) | `static/themes/subnautical/audio/` | `static/menu/coin-subnautical.webp` | `static/coins/faces/subnautical-*.webp` |

### Checklist for a new theme

1. **Plan the palette and names first.** Write `static/themes/<name>/README.md` with the
   palette variables, the role of each art file, and the sound ids.
2. **Map art (SVG).** Draw the board pieces as standalone SVG (no scripts, no external
   fonts or links): sea tile, islands, ports, route styles, party sprite sheet, craft,
   frame, compass. Keep the same file role names as the pirate set so the code can switch
   by folder. Keep each file under 30 KB.
3. **Showpiece art (Blender, optional).** Use Blender for close-up pieces (coin faces,
   the menu coins and backdrop). The pilot found Blender is weaker for map pieces: a
   pre-shaped island cannot be masked onto generated shapes, and small sprites look soft.
   Renders are slow on CPU (about 3–8 s per asset plus about 4 s Blender start-up).
4. **Music (synth + soundfont).** Use the pipeline in `tools/music/upgrade/` and
   `tools/music/shanty/`. It renders MIDI with FluidSynth and the FluidR3_GM soundfont
   (MIT, from nixpkgs `soundfont-fluid`). Only rendered audio is shipped, never the .sf2.
   Melodies must be public domain (traditional, published before 1929) or original.
   Record the basis in the theme's audio README.
5. **Sound effects.** Layer a short synthesised core with a CC0 recording where one is
   available (for example the Kenney casino pack or a CC0 coin drop), and record each
   source and licence. `tools/sfx/layer_sfx.py` does the layering.
6. **Loudness and loops.** Music peaks below -1 dBFS, RMS about -16 to -19 dBFS. Each music
   loop must join cleanly (check the first and last 50 ms). Music under 1 MB per file,
   SFX under 100 KB.
7. **Register the theme.** Add the record to `src/Theme.elm` (and `Theme.all`), the
   chooser button in `src/Main.elm`, the CSS import in `src/main.js`, and the theme class
   in the CSS. Add a test that every theme record is fully filled.
8. **Offline cache.** Add the new files to `static/sw.js` precache and bump the cache
   version.
9. **Verify in a browser.** Serve `dist/` with `python3 -m http.server` bound to 127.0.0.1
   and check 360x740 portrait and 1024x768 landscape with headless Chromium. Use
   `animations="disabled"` for screenshots, and synthetic pointer events when real mouse
   input hangs. Kill any server you start, by PID.

## Pipelines

- **Coin faces:** `tools/coins/build.sh [samples]` renders Blender Cycles faces into
  `static/coins/faces/*.webp` (800×800, alpha, under 120 KB each).
- **Menu art:** `tools/menu/blender/build.sh [samples]` renders the menu coins and the
  backdrop into `static/menu/` (512×512 coins, under 90 KB each).
- **Art pilot:** `tools/art/blender/build.sh [samples]` (island, port, walking party). Not
  used in the game; see the pilot report in its README.
- **FLUX illustrations (OpenCode / OpenRouter):** Use OpenCode's `generate_image` tool and
  the model configured in `experimental.image_generate` (currently
  `openrouter/black-forest-labs/flux-3-1-image`); do not call the provider API directly for
  ordinary art-generation tasks. OpenCode and the provider configuration handle
  authentication—never ask for, print, or save API credentials. If the active OpenCode
  build does not register the tool, check the installed version and use a current ad-hoc
  OpenCode build via Nix with the same user configuration; do not silently fall back to a
  direct provider API call. For a themed series, write one stable style block per theme and
  repeat it verbatim in every prompt. Keep the same
  aspect ratio, border, palette, linework, rendering technique, composition guidance, and
  recurring character/prop descriptions; vary only the event scene. Generate one image per
  event, not a contact sheet. Use text-free images and follow the no-third-party-IP rule.
  For alternate orientations, keep the original files, use a `-landscape` suffix, set a
  separate 3:2 landscape style/composition block, and recompose the scene for a wide frame
  instead of cropping the portrait artwork.
  For multiple scene variants, keep the primary card unchanged and name alternatives
  `<slug>-landscape-alt-<n>` with their own sidecars. Preserve the event and theme style,
  but vary the framing, pose, time of day, or background details so alternatives are
  meaningfully different rather than near-duplicates; review them together in a contact
  sheet. Alternatives ship only with their sidecar; the game picks among the primary and
  its shipped alternatives at random (`Postcard.pickVariant`, see `static/postcards/README.md`).
  The current FLUX model is registered for text input and image output, so do not rely on
  image references; reference-image attempts may cause OpenCode to select a different
  provider/model. Prompt-level style consistency is not a guarantee: review a contact sheet
  for palette, border, style, text artifacts, and scene readability, and regenerate clear
  outliers with the same style block. This endpoint does not advertise seed support, so
  exact reproduction is not possible; record `seed: null`, never invent a seed. Save a
  `<name>.generation.json` sidecar beside each source image with its exact prompt, model,
  actual parameters and output format, references actually used, seed note, and usage
  metadata if returned. Preserve the generated PNG or JPEG as the raw source; convert a copy
  to WebP or another delivery format only when appropriate. Keep unintegrated raw art under
  `tools/art/postcards/raw/`, not `static/`. Shipped postcards are the landscape WebP
  copies under `static/postcards/<theme>/<slug>-landscape.webp`, made by
  `tools/art/postcards/ship.sh`. They are NOT in the service-worker precache: each card is
  cached on first show (network-first), so a missing postcard is skipped and never breaks
  offline play. Do not add postcards to `static/sw.js`'s precache list. Bump the cache name
  when the shell changes. See `tools/art/postcards/README.md` for the postcard set and its
  art credit.
- **Music (pirate):** `tools/music/build.sh` regenerates `static/audio/` from scratch.
  `tools/music/shanty/build.sh` renders the shanty tracks.
- **Music (moon):** `tools/music/moon/`. **Christmas:** `tools/music/christmas/`. **Jungle:** `tools/music/jungle/`. **Martian:** `tools/music/martian/`. **Subnautical:** `tools/music/subnautical/`.
- **SFX:** `tools/sfx/layer_sfx.py`.

Every script needs only Nix. Scripts never write outside their own output folder, and
they never touch `src/`.

## Offline cache

`static/sw.js` precaches the shell, art, menu, coin faces and audio. Whenever a file is
added or renamed under `static/`, update the precache list and bump the cache name. A
missing entry means the game breaks offline, so check it every time. The exception is
`static/postcards/`: those cards are cached on first show and are never precached (see
the postcard rule above).

## Rules for agents

- **No third-party IP.** Do not use film or game characters, names, logos, emblems,
  costumes or score motifs (for example "He's a Pirate"), even as sound-alikes. Generic
  pirate tropes, original characters, historical figures and public-domain melodies are
  fine. Check every new name, title and melody against this rule.
- **No on-screen text on the map.** Use symbols, colour and motion. Finnish text belongs in
  code and logs, not the screen (the agents keep labels as aria-label only).
- **Keep licences with assets.** Every downloaded or sampled file needs its licence and
  source written in the nearest README. Do not ship a file whose licence you have not read.
- **Do not commit secrets or the soundfont.** `sandbox-browser.toml` is a sandbox file and
  is not part of the project; leave it out of commits.
- **Commit only on request**, with the Co-Authored-By trailer, and push to `main` only
  when asked. Check CI afterwards with `gh run list`.
- **Keep tests green.** `devenv shell -- test` must pass before any commit.

## Known gaps

- On 360 px phones the die can still touch an island edge.
- Ogg audio does not play on Safari before version 17.
- Walking through the goal port with the treasure must win (check in a browser).
- The Pages source must be set to "GitHub Actions" in repository settings.
