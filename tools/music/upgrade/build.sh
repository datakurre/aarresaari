#!/usr/bin/env bash
# Pilot build: sample-based music-voyage + layered SFX into static/audio-v2/.
# Needs only Nix. Does NOT touch static/audio/ or the themes.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
if [[ "${1:-}" != "--inside" ]]; then
  exec nix shell --impure --expr \
    'with import (builtins.getFlake "nixpkgs") {}; buildEnv { name = "aarrekartta-music-v2"; paths = [ (python3.withPackages (ps: [ ps.numpy ps.mido ])) ffmpeg-headless fluidsynth soundfont-fluid ]; }' \
    --command bash "$0" --inside
fi
sf2="$(dirname "$(command -v fluidsynth)")/../share/soundfonts/FluidR3_GM2-2.sf2"
[[ -f "$sf2" ]] || { echo "soundfont not found: $sf2" >&2; exit 1; }
out="$repo/static/audio-v2"
mkdir -p "$out"
wav="$(mktemp -d)"
trap 'rm -rf "$wav"' EXIT

python3 "$here/make_voyage.py" --sf2 "$sf2" --wav "$wav/music-voyage.wav"
python3 "$repo/tools/sfx/layer_sfx.py" --wav-dir "$wav"

for f in "$wav"/*.wav; do
  name="$(basename "$f" .wav)"
  case "$name" in
    music-*) q=2 ;;   # same as tools/music/build.sh
    *)       q=4 ;;
  esac
  ffmpeg -loglevel error -y -i "$f" -c:a libvorbis -q:a "$q" -ac 2 -ar 44100 \
    -map_metadata -1 "$out/$name.ogg"
done
python3 "$repo/tools/music/verify.py" "$out"
