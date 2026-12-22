#!/usr/bin/env bash
# Rebuild build/ from data/textures.csv. Each line: "target,source image[,overlay]".
# target: a game .iff ("logo510.iff"), one texture of it ("f000.iff@1120"),
# or a logo in a pack ("logos_large.cdf:logo510"). "overlay" lays the image over the
# current texture instead of replacing it.
# Textures always go into the original file (backups/ if already replaced).
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
game="${SKETY_GAME:-$root/game}"
build="${SKETY_BUILD:-$root/build}"
backups="${SKETY_BACKUPS:-$root/backups}"
list="${SKETY_LIST:-$root/data/textures.csv}"

rm -rf "$build"
mkdir -p "$build"
while IFS=, read -r target image mode; do
  [[ -z "$target" || "$target" == \#* ]] && continue
  file="${target%%[:@]*}"
  [[ "$file" == */* || -z "$file" ]] && { echo "Bad game file name: $file" >&2; exit 1; }
  base="$game/$file"
  [[ -e "$backups/$file" ]] && base="$backups/$file"
  # Several textures of one file go into the same built file.
  [[ -e "$build/$file" ]] && base="$build/$file"
  case "$target:$mode" in
    *.cdf:*:) cmd=(pack-import "$base" "${target#*:}") ;;
    *:overlay) cmd=(overlay "$base${target#"$file"}") ;;
    *:) cmd=(import "$base${target#"$file"}") ;;
    *) echo "Bad line: $target,$image,$mode" >&2; exit 1 ;;
  esac
  python3 -I "$root/scripts/iff.py" "${cmd[@]}" "$root/$image" "$build/$file.tmp"
  mv "$build/$file.tmp" "$build/$file"
done < "$list"
