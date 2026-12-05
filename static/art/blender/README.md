# Blender art pilot (pirate theme)

Pilot renders made to judge a "hand-painted comic 3D" look against the SVG art in
`../`. They are not wired into the game yet. Vite copies `static/` as is, so at
runtime the files are at `art/blender/<name>.webp`.

## Build

```sh
tools/art/blender/build.sh [samples]     # default 64 samples; ~35 s for all three on 12 CPU cores
```

Needs nix (Blender 5.2.3, libwebp and ImageMagick from nixpkgs). One script per asset in
`tools/art/blender/` (`island.py`, `port.py`, `party_walk.py`) plus shared helpers in
`common.py`; each can also be run alone:
`blender -b --factory-startup -P tools/art/blender/port.py -- --out /tmp/port.png --samples 64`.

## Files

| File | Bytes | Size | Contents |
| --- | --- | --- | --- |
| `island-blender.webp` | 19 680 | 512×400 | Palm island after `island-palm.svg`: irregular sandy rim, grassy interior, rocky hill with pen hatching on the shaded slopes, four palms, bushes, stones |
| `port-blender.webp` | 13 466 | 256×256 | Stone fort after `port-fort.svg`: two crenellated towers, curtain wall with an arched gate, a keep behind with the big red flag, red pennants on the towers, on a low sand mound |
| `party-walk-blender.webp` | 29 154 | 960×160 | Land party walk sheet after `party-walk.svg`: blue flag bearer (black skull flag), red pirate carrying a gold coin, green pirate |

## Render settings (all three)

- Cycles on CPU, adaptive sampling, 64 samples, OpenImageDenoise; bounces: 6 total, 3 diffuse,
  2 glossy, 24 transparent (for the outline shells).
- Colour: Standard view transform, no look, exposure 0, so the palette hex values come out as
  written (sepia `#3b2a1a` ink, sand `#e2cb93`, faded red, `#9aa874`-ish greens).
- Materials: Principled BSDF, flat colours (roughness 0.6–0.9, low specular) with a soft noise
  blotch between two tones; brick texture for the fort stone; height/slope colour bands and a
  diagonal hatch texture for the island terrain.
- Outline: inverted hull (a copy inflated along the normals; back faces sepia emission, front
  faces transparent; invisible to shadow and indirect rays). Width about 2 px.
- Light: sun from the upper left of the screen (angle 14–28° for soft edges) plus a parchment
  `#f1e3c0` world at strength 0.45–0.6 as soft fill.
- Camera: orthographic. Island: azimuth 0°, elevation 52°. Port: azimuth 28°, elevation 24°,
  ground point under the gate at (50%, 82%) of the frame (the SVG's (70,104) in 140×120 is (50%, 87%)).
  Party: azimuth 50° (front-right three-quarter), elevation 18°.
- Background: transparent film; a shadow catcher plane at z = 0 gives the contact shadow.
  `build.sh` then levels alpha below 3% to zero (the catcher leaves a faint world-occlusion haze
  over the whole frame that would show as a box edge on the map).
- WebP: `cwebp -q 85 -alpha_q 90 -m 6`.

## Walk sheet layout

- 6 frames of 160×160 side by side (frame *i*, 0-based, at x = 160·*i*); the sheet is 960×160.
  Same layout as `party-walk.svg` (6 × 120 units) scaled by 4/3, so the existing CSS
  (`steps(6)`, `translateX(-720px)` in 120-unit space) works unchanged when the sheet is drawn at 720×120.
- Ground point (80, 133.3) in each frame = the SVG's (60, 100). The group walks right (+X).
- Frames are frames 1–6 of one keyframed cycle (legs ±30°, free arms ±26°, body bob twice per
  cycle, slight sway and forward lean). The three pirates are out of phase (0, ½π, π), so no
  frame is a static idle pose; in frame 0 the blue and red pirates have their legs together, so it
  works as the idle frame.
