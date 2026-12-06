#!/usr/bin/env bash
# Render the theme-chooser menu art with Blender Cycles and convert to WebP.
#   tools/menu/blender/build.sh [samples]
# Needs nix (Blender, libwebp from nixpkgs).
# Output: static/menu/{coin-pirate,coin-moon,coin-christmas,coin-jungle,coin-martian,coin-subnautical,backdrop}.webp
# Render one theme coin only with: build.sh [samples] --only christmas
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
samples="${1:-96}"
shift || true
selected=()
only_args=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --only)
      selected+=("$2")
      only_args+=(--only "$2")
      shift 2
      ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
out="$root/static/menu"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$out"

run() {  # run <script> <args...>
  local s="$1" t0=$SECONDS
  shift
  nix shell nixpkgs#blender -c blender -b --factory-startup \
    -P "$here/$s" -- --samples "$samples" "$@" >"$tmp/$s.log" 2>&1 \
    || { cat "$tmp/$s.log"; exit 1; }
  echo "$s: $((SECONDS - t0)) s"
}

run coins.py --out "$tmp" --res 512 "${only_args[@]}"
names=(coin-pirate coin-moon coin-christmas coin-jungle coin-martian coin-subnautical)
if [[ ${#selected[@]} -gt 0 ]]; then
  names=()
  for theme in "${selected[@]}"; do names+=("coin-$theme"); done
else
  run backdrop.py --out "$tmp/backdrop.png" --res 720
fi

for name in "${names[@]}"; do
  # fade the contact shadow out inside the inscribed circle, so no square
  # shadow edge shows at the image border (coin radius is 235.5 px of 256)
  nix shell nixpkgs#imagemagick -c magick "$tmp/$name.png" \
    \( +clone -alpha extract -fx "u*min(1,max(0,(254-hypot(i-255.5,j-255.5))/14))" \) \
    -alpha off -compose CopyOpacity -composite "$tmp/$name.png"
  nix shell nixpkgs#libwebp -c cwebp -quiet -q 82 -alpha_q 90 -m 6 \
    "$tmp/$name.png" -o "$out/$name.webp"
done
if [[ ${#selected[@]} -eq 0 ]]; then
  nix shell nixpkgs#libwebp -c cwebp -quiet -q 90 -m 6 -sharp_yuv \
    "$tmp/backdrop.png" -o "$out/backdrop.webp"
fi
ls -l "$out"/*.webp
