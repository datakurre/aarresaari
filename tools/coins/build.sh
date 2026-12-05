#!/usr/bin/env bash
# Render every selected coin face with Blender Cycles and convert full + slot sizes.
#   tools/coins/build.sh [samples] [extra --only NAME ...]
# Needs nix (Blender, libwebp from nixpkgs). Output: static/coins/faces/*.webp
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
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
  nix shell nixpkgs#libwebp -c cwebp -quiet -q 85 -alpha_q 90 -m 6 -resize 256 256 \
    "$png" -o "$root/static/coins/faces/$name-256.webp"
done
ls -l "$root/static/coins/faces"
