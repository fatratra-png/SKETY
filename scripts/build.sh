#!/usr/bin/env bash
# Build build/<game file> for each line "game file,source image" of data/textures.csv.
# The texture is always put into the original file (backups/ if already replaced).
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
game="${SKETY_GAME:-$root/game}"
build="${SKETY_BUILD:-$root/build}"
backups="${SKETY_BACKUPS:-$root/backups}"
list="$root/data/textures.csv"

mkdir -p "$build"
while IFS=, read -r target image; do
  [[ -z "$target" || "$target" == \#* ]] && continue
  [[ "$target" == */* ]] && { echo "Bad game file name: $target" >&2; exit 1; }
  base="$game/$target"
  [[ -e "$backups/$target" ]] && base="$backups/$target"
  python3 -I "$root/scripts/iff.py" import "$base" "$root/$image" "$build/$target"
done < "$list"
