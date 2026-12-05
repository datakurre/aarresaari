#!/usr/bin/env bash
# Convert the FLUX raw postcards to WebP copies for the game.
# Writes only tools/art/postcards/web/<theme>/<slug>.webp (never static/).
# Needs only Nix: cwebp comes from nixpkgs#libwebp.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="$here/web"
quality="${1:-82}"

nix shell nixpkgs#libwebp -c bash -s "$here/raw" "$out" "$quality" <<'INNER'
set -euo pipefail
raw="$1"; out="$2"; q="$3"
count=0
for src in "$raw"/*/*.png; do
  theme="$(basename "$(dirname "$src")")"
  slug="$(basename "$src" .png)"
  mkdir -p "$out/$theme"
  cwebp -quiet -q "$q" -m 6 "$src" -o "$out/$theme/$slug.webp"
  count=$((count + 1))
done
echo "converted $count postcards to $out"
INNER
