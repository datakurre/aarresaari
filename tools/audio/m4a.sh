#!/usr/bin/env bash
# Make an AAC (.m4a) copy of every .ogg sound next to it, for browsers that
# cannot play Ogg (Safari before 17, so iOS before 17). Needs only Nix.
# Music ~96 kbps (under 1 MB a file), effects ~128 kbps. Ogg stays the first choice (src/audio.js).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
if [[ "${1:-}" != "--inside" ]]; then
  exec nix shell --impure --expr \
    'with import (builtins.getFlake "nixpkgs") {}; ffmpeg-headless' \
    --command bash "$0" --inside
fi
for dir in "$repo/static/audio" "$repo/static/themes/moon/audio" "$repo/static/themes/christmas/audio" "$repo/static/themes/jungle/audio" "$repo/static/themes/martian/audio" "$repo/static/themes/subnautical/audio"; do
  for f in "$dir"/*.ogg; do
    out="${f%.ogg}.m4a"
    case "$(basename "$f")" in
      music-*) rate=96k ;;
      *)       rate=128k ;;
    esac
    ffmpeg -loglevel error -y -i "$f" -c:a aac -b:a "$rate" -ac 2 -ar 44100 \
      -map_metadata -1 -movflags +faststart "$out"
    echo "$out $(stat -c %s "$out") bytes"
  done
done
