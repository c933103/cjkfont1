#!/bin/sh
# Run from the repository root, with paths to a build directory and a cache.
set -eu
here=$(dirname "$0")
out=${1:?pass an output directory}
cache=${2:?pass a mapping cache directory}
mkdir -p "$out"
python "$here/screen.py" "$cache" > "$out/mappings.txt"
for style in Sans Serif; do
  for region in HK TC SC; do
    python "$here/marks.py" . "$out" "$style" "$region"
  done
done
python "$here/verify.py" . "$out" > "$out/shaping.txt"
python "$here/raster.py" "$out" > "$out/raster.txt"
cp "$here/encoder.html" "$here/README.md" "$here/sources.json" "$out/"
cp Sans/LICENSE "$out/OFL.txt"
