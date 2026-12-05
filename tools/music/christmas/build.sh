#!/usr/bin/env bash
# Render the Joulusaari soundtrack, encode Ogg + AAC, then check levels and loops.
# Needs only Nix: numpy and ffmpeg are pulled in for the run.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
if [[ "${1:-}" != "--inside" ]]; then
  exec nix shell --impure --expr \
    'with import (builtins.getFlake "nixpkgs") {}; buildEnv { name = "aarrekartta-christmas-audio"; paths = [ (python3.withPackages (ps: [ ps.numpy ])) ffmpeg-headless ]; }' \
    --command bash "$0" --inside
fi
wav="$(mktemp -d)"
trap 'rm -rf "$wav"' EXIT
python3 "$here/render.py" --wav-dir "$wav"
dest="$repo/static/themes/christmas/audio"
mkdir -p "$dest"
for file in "$wav"/*.wav; do
  name="$(basename "$file" .wav)"
  if [[ "$name" == music-* ]]; then
    ffmpeg -loglevel error -y -i "$file" -c:a libvorbis -q:a 2 -ac 2 -ar 44100 \
      -map_metadata -1 "$dest/$name.ogg"
    ffmpeg -loglevel error -y -i "$file" -c:a aac -b:a 96k -ac 2 -ar 44100 \
      -map_metadata -1 -movflags +faststart "$dest/$name.m4a"
  else
    ffmpeg -loglevel error -y -i "$file" -c:a libvorbis -q:a 4 -ac 2 -ar 44100 \
      -map_metadata -1 "$dest/$name.ogg"
    ffmpeg -loglevel error -y -i "$file" -c:a aac -b:a 128k -ac 2 -ar 44100 \
      -map_metadata -1 -movflags +faststart "$dest/$name.m4a"
  fi
done
python3 "$here/../verify.py" "$dest"
