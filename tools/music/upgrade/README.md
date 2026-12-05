# tools/music/upgrade: sample-based audio pilot

Pilot only. Output goes to `static/audio-v2/`; nothing in `static/audio/`,
`static/themes/` or the game code is changed. The game never used this output,
and `static/audio-v2/` is no longer kept in git; delete it after a render (it
would otherwise ship in `dist/`).

```sh
tools/music/upgrade/build.sh     # needs only Nix, about 20 s
```

| File | What it is |
| --- | --- |
| `make_voyage.py` | Builds the `music-voyage` arrangement as MIDI, renders each stem with FluidSynth, folds the tails into a circular loop, mixes and normalises |
| `voyage.mid` | All parts in one format-0 MIDI file, 132 bpm. The loop is tick 0 to tick 69120 (144 quarter notes, 65.4545 s). A silent marker sits 6 s after the loop end, so the file reports 71.45 s |
| `render-info.json` | GM programs, drum keys, stem RMS and peak levels from the last render |
| `build.sh` | Renders `music-voyage`, plus the layered SFX from `tools/sfx/layer_sfx.py`, then encodes to Ogg Vorbis (same `-q:a` as `tools/music/build.sh`) and runs `tools/music/verify.py static/audio-v2` |

## Instruments (GM program numbers, 1-based)

| Old synth part | New GM program |
| --- | --- |
| tin whistle | 75 Recorder (GM has no tin whistle) |
| fiddle | 41 Violin |
| accordion (lead harmony and chord stabs) | 22 Accordion, two channels |
| celesta | 9 Celesta |
| warm pad | 90 Pad 2 (warm) |
| plucked bass | 33 Acoustic Bass |
| bodhrán low / taps | drum keys 41 Low Floor Tom / 62 Mute Hi Conga |
| shaker, tambourine | drum keys 70 Maracas, 54 Tambourine |
| sea-wind bed | unchanged: `synth.sea_wind`, about 22 dB under the lead, as before |

The notes, harmony, passes, patterns and levels follow `render_voyage()` in
`../render.py`. The shared circular reverb and the dotted-eighth echo on the lead
are the same. FluidSynth's own reverb and chorus are switched off.

## Soundfont

The soundfont is **not** stored in the repository (it is 141 MiB). `build.sh` gets it
from nixpkgs (`soundfont-fluid`, file `share/soundfonts/FluidR3_GM2-2.sf2`).

* Name: Fluid (R3) General MIDI SoundFont, version GM2-2 (MuseScore build)
* Author: Frank Wen, 2000-2002. Relicensed in 2008 with Toby Smithe for Debian
* Source: <https://ftp.osuosl.org/pub/musescore/soundfont/fluid-soundfont.tar.gz>
  (nixpkgs `soundfont-fluid` 3, `meta.license = mit`). Debian copyright:
  <https://metadata.ftp-master.debian.org/changelogs/main/f/fluid-soundfont/unstable_copyright>
* Licence: MIT. The text of the Debian copyright file:

```
Copyright: 2000-2002, 2008 Frank Wen <getfrank@gmail.com>
           2008 Toby Smithe
License: MIT
 Permission is hereby granted, free of charge, to any person
 obtaining a copy of this software and associated documentation
 files (the "Software"), to deal in the Software without
 restriction, including without limitation the rights to use,
 copy, modify, merge, publish, distribute, sublicense, and/or sell
 copies of the Software, and to permit persons to whom the
 Software is furnished to do so, subject to the following
 conditions:

 The above copyright notice and this permission notice shall be
 included in all copies or substantial portions of the Software.

 THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
 EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES
 OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
 NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT
 HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
 WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
 FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR
 OTHER DEALINGS IN THE SOFTWARE.
```

Caveat: the 2002 `Fluid R3- Readme.doc` inside the tarball is older than the MIT
relicensing. It says both "Released to Public Domain" and "the samples are
copyrighted, you may not redistribute any part of my work ... without my
written consent". It also allows commercial music made with the font if Frank
Wen is credited. We ship only rendered audio, never the `.sf2` or any part of
it, so even that stricter reading is met. Credit line: *Rendered with the Fluid
R3 GM SoundFont by Frank Wen (MIT).*
