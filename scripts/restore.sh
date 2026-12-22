#!/usr/bin/env bash
# Put back the original game files saved by install.sh.
# No argument: restore everything. With names: restore only those files.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
game="${SKETY_GAME:-$root/game}"
backups="${SKETY_BACKUPS:-$root/backups}"

[[ -f "$game/nba2k14.exe" ]] || { echo "No game copy in $game" >&2; exit 1; }
if pgrep -f "$game/nba2k14.exe" >/dev/null; then echo "Close the game first" >&2; exit 1; fi
[[ -d "$backups" ]] || { echo "Nothing to restore"; exit 0; }

if (($#)); then
  names=("$@")
else
  shopt -s nullglob
  names=()
  for f in "$backups"/*; do names+=("$(basename "$f")"); done
  [[ -f "$backups/.added" ]] && mapfile -t -O "${#names[@]}" names < "$backups/.added"
fi

for name in "${names[@]}"; do
  [[ "$name" == */* || -z "$name" ]] && { echo "Bad name: $name" >&2; exit 1; }
  if [[ -e "$backups/$name" ]]; then
    mv -f "$backups/$name" "$game/$name"
    echo "restored $name"
  elif grep -qxF "$name" "$backups/.added" 2>/dev/null; then
    rm -f "$game/$name"
    grep -vxF "$name" "$backups/.added" > "$backups/.added.tmp" || true
    mv "$backups/.added.tmp" "$backups/.added"
    echo "removed added file $name"
  else
    echo "No backup for $name" >&2
  fi
done
