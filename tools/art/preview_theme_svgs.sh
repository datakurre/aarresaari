#!/usr/bin/env bash
# Rasterise a theme's standalone SVGs with Inkscape and assemble a contact sheet.
# The PNGs stay in a temporary directory; only the chosen preview is written.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
if [[ "${1:-}" != "--inside" ]]; then
  exec nix shell nixpkgs#inkscape nixpkgs#imagemagick --command bash "$0" --inside "$@"
fi
shift
theme="${1:-christmas}"
out="${2:-/tmp/aarrekartta-${theme}-svg-preview.png}"
source="$root/static/themes/$theme"
if [[ ! -d "$source" ]]; then
  echo "unknown theme folder: $source" >&2
  exit 2
fi
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
count=0
for svg in "$source"/*.svg; do
  # The frame is a percentage-sized overlay, not an ordinary viewBox drawing.
  if ! grep -q 'viewBox=' "$svg"; then continue; fi
  name="$(basename "$svg" .svg)"
  inkscape "$svg" --export-type=png --export-width=360 --export-background-opacity=0 \
    --export-filename="$tmp/$name.png" >/dev/null
  count=$((count + 1))
done
if [[ "$count" -eq 0 ]]; then
  echo "no standalone SVGs found in $source" >&2
  exit 1
fi
magick montage -background '#10283b' -fill '#edf6f5' -font DejaVu-Sans \
  -pointsize 14 -label '%t' "$tmp"/*.png -tile 4x -geometry 180x130+10+18 "$out"
echo "WROTE $out ($count SVGs)"
