#!/usr/bin/env bash
# Render every coin face with Blender Cycles and convert to WebP.
#   tools/coins/build.sh [samples] [extra --only NAME ...]
# Needs nix (Blender, libwebp from nixpkgs). Output: static/coins/faces/*.webp
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
samples="${1:-96}"
shift || true
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
nix shell nixpkgs#blender -c blender -b --factory-startup \
  -P "$here/render_faces.py" -- --out "$tmp" --samples "$samples" --res 800 "$@"
mkdir -p "$root/static/coins/faces"
for png in "$tmp"/*.png; do
  name="$(basename "$png" .png)"
  nix shell nixpkgs#libwebp -c cwebp -quiet -q 85 -alpha_q 90 -m 6 \
    "$png" -o "$root/static/coins/faces/$name.webp"
done
ls -l "$root/static/coins/faces"
