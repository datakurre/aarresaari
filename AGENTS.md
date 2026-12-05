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

Three themes ship today: pirate (default), moon, and Christmas. Each theme has its own folder:

| Theme | Art | Music and sound | Menu coin | Coin faces |
|---|---|---|---|---|
| pirate | `static/art/` (SVG) | `static/audio/` | `static/menu/coin-pirate.webp` | `static/coins/faces/pirate-*.webp` |
| moon | `static/themes/moon/` (SVG) | `static/themes/moon/audio/` | `static/menu/coin-moon.webp` | `static/coins/faces/moon-*.webp` |
| christmas | `static/themes/christmas/` (SVG) | `static/themes/christmas/audio/` | `static/menu/coin-christmas.webp` | `static/coins/faces/christmas-*.webp` |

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
- **FLUX illustrations (OpenRouter):** For consistent game style, pass `static/menu/backdrop.webp`
  as an image reference for palette and texture, and reuse a stable style description:
  muted sea-glass teal, parchment ochre, dark-brown ink outlines, subtle antique print grain
  and vignetted edges. Change the scene description, not the style block; for a series, also
  reference an earlier generated image. Keep art text-free and follow the no-third-party-IP
  rule. Use the OpenRouter Images API (`POST /api/v1/images`) for image-only models. The
  dated `black-forest-labs/flux-3-1-image-20261203` alias resolved to canonical model
  `black-forest-labs/flux-3-1-image`; check the model catalog if it changes. This FLUX
  endpoint does not advertise seed support, so exact reproduction is not guaranteed. Save a
  `<name>.generation.json` sidecar with the prompt, model, parameters, reference paths, and
  `seed: null`. This endpoint accepts PNG or JPEG output, not WebP; convert with `cwebp` if
  WebP is needed. Never store API credentials in the config, prompt, or sidecar.
- **Music (pirate):** `tools/music/build.sh` regenerates `static/audio/` from scratch.
  `tools/music/shanty/build.sh` renders the shanty tracks.
- **Music (moon):** `tools/music/moon/`.
- **SFX:** `tools/sfx/layer_sfx.py`.

Every script needs only Nix. Scripts never write outside their own output folder, and
they never touch `src/`.

## Offline cache

`static/sw.js` precaches the shell, art, menu, coin faces and audio. Whenever a file is
added or renamed under `static/`, update the precache list and bump the cache name. A
missing entry means the game breaks offline, so check it every time.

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
