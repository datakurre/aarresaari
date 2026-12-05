#!/usr/bin/env bash
# Energetic shanty tracks (march, chorus, fanfare) into static/audio-v3/.
# Needs only Nix. Does NOT touch static/audio/, static/audio-v2/ or the themes.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
if [[ "${1:-}" != "--inside" ]]; then
  exec nix shell --impure --expr \
    'with import (builtins.getFlake "nixpkgs") {}; buildEnv { name = "aarrekartta-music-v3"; paths = [ (python3.withPackages (ps: [ ps.numpy ps.mido ])) ffmpeg-headless fluidsynth soundfont-fluid ]; }' \
    --command bash "$0" --inside
fi
sf2="$(dirname "$(command -v fluidsynth)")/../share/soundfonts/FluidR3_GM2-2.sf2"
[[ -f "$sf2" ]] || { echo "soundfont not found: $sf2" >&2; exit 1; }
out="$repo/static/audio-v3"
mkdir -p "$out"
wav="$(mktemp -d)"
trap 'rm -rf "$wav"' EXIT

python3 "$here/make_shanty.py" --sf2 "$sf2" --wav-dir "$wav"
for f in "$wav"/*.wav; do
  name="$(basename "$f" .wav)"
  ffmpeg -loglevel error -y -i "$f" -c:a libvorbis -q:a 2 -ac 2 -ar 44100 \
    -map_metadata -1 "$out/$name.ogg"
done
python3 "$repo/tools/music/verify.py" "$out"
