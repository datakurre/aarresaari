#!/usr/bin/env bash
# Make the shipped event postcards from the LANDSCAPE raws:
#   raw/<theme>/<slug>-landscape.{png,jpg}  ->  static/postcards/<theme>/<slug>-landscape.webp
# and their alternatives, only where the alternative has its sidecar
# (raw/<theme>/<slug>-landscape-alt-<n>.generation.json; the PNG is used when
# both a PNG and a JPEG exist):
#   raw/<theme>/<slug>-landscape-alt-<n>.{png,jpg}  ->  static/postcards/<theme>/<slug>-landscape-alt-<n>.webp
# The game picks one of an event's pictures at random (src/Postcard.elm).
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
# Only the themes the game knows (the `postcards = "postcards/<theme>/"` fields
# of src/Theme.elm, read, never written): a raw folder for a theme still being
# drawn is left alone (tests/static-files.mjs rejects unknown theme folders).
themes="$(grep -o 'postcards = "postcards/[a-z-]*/"' "$here/../../../src/Theme.elm" | sed 's|.*postcards/\([a-z-]*\)/"|\1|' | tr '\n' ' ')"

nix shell nixpkgs#libwebp -c bash -s "$here/raw" "$out" "$quality" "$themes" <<'INNER'
set -euo pipefail
shopt -s nullglob
raw="$1"; out="$2"; q="$3"; themes=" $4 "
known() { [[ "$themes" == *" $1 "* ]]; }
count=0
for src in "$raw"/*/*-landscape.png "$raw"/*/*-landscape.jpg; do
  theme="$(basename "$(dirname "$src")")"
  known "$theme" || continue
  name="$(basename "$src")"
  name="${name%.*}"
  mkdir -p "$out/$theme"
  cwebp -quiet -q "$q" -m 6 -resize 612 0 "$src" -o "$out/$theme/$name.webp"
  count=$((count + 1))
done
echo "shipped $count landscape postcards to $out"
alts=0
skipped=0
for sidecar in "$raw"/*/*-landscape-alt-*.generation.json; do
  theme="$(basename "$(dirname "$sidecar")")"
  name="$(basename "$sidecar" .generation.json)"
  known "$theme" || continue
  [[ "$name" =~ -landscape-alt-[0-9]+$ ]] || continue
  src="$(dirname "$sidecar")/$name.png"
  [ -f "$src" ] || src="$(dirname "$sidecar")/$name.jpg"
  if [ ! -f "$src" ]; then
    echo "no image for $sidecar" >&2
    continue
  fi
  mkdir -p "$out/$theme"
  cwebp -quiet -q "$q" -m 6 -resize 612 0 "$src" -o "$out/$theme/$name.webp"
  alts=$((alts + 1))
done
for src in "$raw"/*/*-landscape-alt-*.png "$raw"/*/*-landscape-alt-*.jpg; do
  known "$(basename "$(dirname "$src")")" || continue
  if [ ! -f "${src%.*}.generation.json" ]; then
    echo "not shipped (no sidecar): ${src#"$raw"/}"
    skipped=$((skipped + 1))
  fi
done
echo "shipped $alts landscape alternatives (with a sidecar); $skipped alternative raw files have no sidecar and are not shipped"
INNER
