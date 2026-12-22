#!/usr/bin/env bash
# Rebuild build/ from data/textures.csv. Each line: "target,source image", where target is
# a game .iff ("logo510.iff") or a logo in a pack ("logos_large.cdf:logo510").
# Textures always go into the original file (backups/ if already replaced).
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
game="${SKETY_GAME:-$root/game}"
build="${SKETY_BUILD:-$root/build}"
backups="${SKETY_BACKUPS:-$root/backups}"
list="$root/data/textures.csv"

rm -rf "$build"
mkdir -p "$build"
while IFS=, read -r target image; do
  [[ -z "$target" || "$target" == \#* ]] && continue
  file="${target%%:*}"
  [[ "$file" == */* || -z "$file" ]] && { echo "Bad game file name: $file" >&2; exit 1; }
  base="$game/$file"
  [[ -e "$backups/$file" ]] && base="$backups/$file"
  if [[ "$target" == *:* ]]; then
    # Several logos of one pack go into the same built file.
    [[ -e "$build/$file" ]] && base="$build/$file"
    python3 -I "$root/scripts/iff.py" pack-import "$base" "${target#*:}" "$root/$image" "$build/$file.tmp"
    mv "$build/$file.tmp" "$build/$file"
  else
    python3 -I "$root/scripts/iff.py" import "$base" "$root/$image" "$build/$file"
  fi
done < "$list"
