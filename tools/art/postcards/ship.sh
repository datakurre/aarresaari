#!/usr/bin/env bash
# Make the shipped event postcards from the LANDSCAPE raws:
#   raw/<theme>/<slug>-landscape.{png,jpg}  ->  static/postcards/<theme>/<slug>-landscape.webp
# 612 px wide WebP, quality 80 (612x408 for a 3:2 raw, the card shape in
# src/Postcard.elm `aspect`; the height follows the raw, never stretched).
# Writes only static/postcards/ (the game's postcard folder). The portrait raws
# are not shipped. A card the build finds there is shown by the game (see
# vite.config.js); it is cached on first show, so static/sw.js needs no list
# change. Needs only Nix: cwebp comes from nixpkgs#libwebp.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="$(cd "$here/../../.." && pwd)/static/postcards"
quality="${1:-80}"

nix shell nixpkgs#libwebp -c bash -s "$here/raw" "$out" "$quality" <<'INNER'
set -euo pipefail
shopt -s nullglob
raw="$1"; out="$2"; q="$3"
count=0
for src in "$raw"/*/*-landscape.png "$raw"/*/*-landscape.jpg; do
  theme="$(basename "$(dirname "$src")")"
  name="$(basename "$src")"
  name="${name%.*}"
  mkdir -p "$out/$theme"
  cwebp -quiet -q "$q" -m 6 -resize 612 0 "$src" -o "$out/$theme/$name.webp"
  count=$((count + 1))
done
echo "shipped $count landscape postcards to $out"
INNER
