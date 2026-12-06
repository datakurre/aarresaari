#!/usr/bin/env bash
# Render the Vedenalainen kartta (subnautical) soundtrack, encode Ogg + AAC, then check levels and loops.
# Needs only Nix: numpy and ffmpeg are pulled in for the run.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
if [[ "${1:-}" != "--inside" ]]; then
  exec nix shell --impure --expr \
    'with import (builtins.getFlake "nixpkgs") {}; buildEnv { name = "aarrekartta-subnautical-audio"; paths = [ (python3.withPackages (ps: [ ps.numpy ])) ffmpeg-headless ]; }' \
    --command bash "$0" --inside
fi
wav="$(mktemp -d)"
trap 'rm -rf "$wav"' EXIT
python3 "$here/render.py" --wav-dir "$wav"
dest="$repo/static/themes/subnautical/audio"
mkdir -p "$dest"
for file in "$wav"/*.wav; do
  name="$(basename "$file" .wav)"
  if [[ "$name" == music-* ]]; then
    ffmpeg -loglevel error -y -i "$file" -c:a libvorbis -q:a 2 -ac 2 -ar 44100 \
      -map_metadata -1 "$dest/$name.ogg"
    ffmpeg -loglevel error -y -i "$file" -c:a aac -b:a 96k -ac 2 -ar 44100 \
      -map_metadata -1 -movflags +faststart "$dest/$name.m4a"
  else
    ffmpeg -loglevel error -y -i "$file" -c:a libvorbis -q:a 4 -ac 2 -ar 44100 \
      -map_metadata -1 "$dest/$name.ogg"
    ffmpeg -loglevel error -y -i "$file" -c:a aac -b:a 128k -ac 2 -ar 44100 \
      -map_metadata -1 -movflags +faststart "$dest/$name.m4a"
  fi
  # AAC can overshoot a sharp transient by 2-3 dB (sfx-coin-flip: -3.0 dBFS
  # in, -0.3 dBFS out). If the decoded AAC peaks above -1 dBFS, encode it
  # again 1.5 dB quieter. (verify.py below checks only the Ogg files.)
  peak="$(ffmpeg -hide_banner -i "$dest/$name.m4a" -af volumedetect -f null - 2>&1 |
    sed -n 's/.*max_volume: \(-\{0,1\}[0-9.]*\) dB.*/\1/p')"
  if awk -v p="$peak" 'BEGIN { exit !(p > -1.0) }'; then
    rate=128k
    [[ "$name" == music-* ]] && rate=96k
    ffmpeg -loglevel error -y -i "$file" -af volume=-1.5dB -c:a aac -b:a "$rate" -ac 2 \
      -ar 44100 -map_metadata -1 -movflags +faststart "$dest/$name.m4a"
    echo "$name.m4a: AAC peak $peak dBFS, encoded 1.5 dB quieter"
  fi
done
python3 "$here/../verify.py" "$dest"
