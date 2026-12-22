#!/usr/bin/env bash
# Copy every file of build/ into game/ (same name; the game folder is flat).
# The first time a game file is replaced, its original is kept in backups/.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
game="${SKETY_GAME:-$root/game}"
build="${SKETY_BUILD:-$root/build}"
backups="${SKETY_BACKUPS:-$root/backups}"

[[ -f "$game/nba2k14.exe" ]] || { echo "No game copy in $game" >&2; exit 1; }
[[ -d "$build" ]] || { echo "Nothing to install: $build does not exist" >&2; exit 1; }
if pgrep -f "$game/nba2k14.exe" >/dev/null; then echo "Close the game first" >&2; exit 1; fi
mkdir -p "$backups"

shopt -s nullglob
count=0
for src in "$build"/*; do
  [[ -f "$src" ]] || continue
  name="$(basename "$src")"
  dst="$game/$name"
  if [[ -e "$dst" ]]; then
    # Never overwrite a backup: it must stay the true original.
    [[ -e "$backups/$name" ]] || cp -a --reflink=auto "$dst" "$backups/$name"
  elif ! grep -qxF "$name" "$backups/.added" 2>/dev/null; then
    echo "$name" >> "$backups/.added"
  fi
  cp --reflink=auto "$src" "$dst"
  echo "installed $name"
  count=$((count + 1))
done
echo "$count file(s) installed"
