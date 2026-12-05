#!/usr/bin/env bash
# Render the Blender art pilot (pirate theme) and convert to WebP.
#   tools/art/blender/build.sh [samples]
# Needs nix (Blender, libwebp and ImageMagick from nixpkgs).
# Output: static/art/blender/{island,port,party-walk}-blender.webp
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
samples="${1:-64}"
out="$root/static/art/blender"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$out"

run() {  # run <script> <out-arg>
  local t0=$SECONDS
  nix shell nixpkgs#blender -c blender -b --factory-startup \
    -P "$here/$1" -- --out "$2" --samples "$samples" >"$tmp/$1.log" 2>&1 \
    || { cat "$tmp/$1.log"; exit 1; }
  echo "$1: $((SECONDS - t0)) s"
}

webp() {  # webp <png> <name>
  # drop the faint (<3%) world-occlusion haze the shadow catcher leaves over
  # the whole frame, so no box edge shows on the map; keeps the contact shadow
  nix shell nixpkgs#imagemagick -c magick "$1" -channel A -level 3%,100% +channel "$1"
  nix shell nixpkgs#libwebp -c cwebp -quiet -q 85 -alpha_q 90 -m 6 "$1" -o "$out/$2.webp"
}

run island.py "$tmp/island.png"
run port.py "$tmp/port.png"
run party_walk.py "$tmp/party"
# 6 frames of 160x160 side by side -> 960x160 sheet
nix shell nixpkgs#imagemagick -c magick \
  "$tmp"/party-f1.png "$tmp"/party-f2.png "$tmp"/party-f3.png \
  "$tmp"/party-f4.png "$tmp"/party-f5.png "$tmp"/party-f6.png \
  +append +repage "$tmp/party-walk.png"

webp "$tmp/island.png" island-blender
webp "$tmp/port.png" port-blender
webp "$tmp/party-walk.png" party-walk-blender
ls -l "$out"/*.webp
