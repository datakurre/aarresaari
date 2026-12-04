#!/usr/bin/env bash
# Regenerate every file in static/themes/jyvaskyla/audio/ from scratch.
# Needs only Nix: numpy and ffmpeg are pulled from nixpkgs for this run.
# Reuses the pirate tool's engine (tools/music/synth.py, render.py helpers,
# verify.py) read-only; nothing of the pirate or moon theme is rewritten.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
if [[ "${1:-}" != "--inside" ]]; then
  exec nix shell --impure --expr \
    'with import (builtins.getFlake "nixpkgs") {}; buildEnv { name = "aarrekartta-music"; paths = [ (python3.withPackages (ps: [ ps.numpy ])) ffmpeg-headless ]; }' \
    --command bash "$0" --inside
fi
wav="$(mktemp -d)"
trap 'rm -rf "$wav"' EXIT
python3 "$here/render.py" --wav-dir "$wav"
dest="$repo/static/themes/jyvaskyla/audio"
mkdir -p "$dest"
for f in "$wav"/*.wav; do
  name="$(basename "$f" .wav)"
  case "$name" in
    music-*) q=2 ;;   # Vorbis VBR ~85 kbps
    *)       q=4 ;;   # SFX
  esac
  ffmpeg -loglevel error -y -i "$f" -c:a libvorbis -q:a "$q" -ac 2 -ar 44100 \
    -map_metadata -1 "$dest/$name.ogg"
done
cp "$wav/render-info.json" "$here/render-info.json"
python3 "$here/../verify.py" "$dest"
