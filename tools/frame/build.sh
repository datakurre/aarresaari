#!/usr/bin/env bash
# Pre-render each theme's board frame (frame.svg, full of feTurbulence filters)
# into one WebP for a CSS border-image, so browsers never recompute the noise.
#   tools/frame/build.sh [pirate|moon|christmas|jungle|martian|subnautical ...]
# Needs nix (chromium, imagemagick, libwebp from nixpkgs).
# Output: static/art/frame.webp and one rendered frame for each theme folder.
#
# The SVG is drawn in a square box of CANVAS units at SCALE device pixels per
# unit. The border-image keeps the corners (128 units square, both themes) at their size
# and stretches only the middle of each edge; the inside is cleared (unused).
# The slice must match `frameSlice` in View.Map.viewFrame.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
canvas=956 # 700-unit edge middles: about 1:1 on a 1024x768 tablet
scale=2
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

render() { # render <svg> <slice> <out.webp>
  local svg="$1" slice="$2" out="$3"
  cp "$svg" "$tmp/frame.svg"
  cat >"$tmp/frame.html" <<EOF
<!doctype html><html><body style="margin:0;background:transparent">
<div style="width:${canvas}px;height:${canvas}px;background:url(frame.svg) 0 0/100% 100% no-repeat"></div>
</body></html>
EOF
  nix shell nixpkgs#chromium -c chromium --headless=new --no-sandbox --disable-gpu \
    --hide-scrollbars --default-background-color=00000000 \
    --force-device-scale-factor="$scale" --window-size="$canvas,$canvas" \
    --run-all-compositor-stages-before-draw --virtual-time-budget=8000 --screenshot="$tmp/frame.png" \
    "file://$tmp/frame.html" >/dev/null 2>&1
  local px=$((canvas * scale)) s=$((slice * scale))
  local far=$((px - s - 1))
  # clear the unused middle so it costs nothing in the file
  nix shell nixpkgs#imagemagick -c magick "$tmp/frame.png" -crop "${px}x${px}+0+0" +repage \
    \( +clone -alpha extract -fill black -draw "rectangle $s,$s $far,$far" \) \
    -alpha off -compose CopyOpacity -composite "$tmp/cut.png"
  nix shell nixpkgs#libwebp -c cwebp -quiet -q 75 -alpha_q 100 -alpha_filter best -m 6 -sharp_yuv \
    "$tmp/cut.png" -o "$out"
  echo "$out: $(stat -c %s "$out") bytes"
}

themes=(pirate moon christmas jungle martian subnautical)
if [[ $# -gt 0 ]]; then themes=("$@"); fi
for theme in "${themes[@]}"; do
  case "$theme" in
    pirate)
      render "$root/static/art/frame.svg" 128 "$root/static/art/frame.webp"
      ;;
    moon|christmas|jungle|martian|subnautical)
      render "$root/static/themes/$theme/frame.svg" 128 "$root/static/themes/$theme/frame.webp"
      ;;
    *) echo "unknown theme frame: $theme" >&2; exit 2 ;;
  esac
done
