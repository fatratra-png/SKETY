#!/usr/bin/env bash
# Self-check of install.sh / restore.sh on a fake game folder (never the real one).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
export SKETY_GAME="$tmp/game" SKETY_BUILD="$tmp/build" SKETY_BACKUPS="$tmp/backups"
mkdir -p "$SKETY_GAME" "$SKETY_BUILD"
echo exe > "$SKETY_GAME/nba2k14.exe"
echo original > "$SKETY_GAME/logo000a.iff"
echo mod1 > "$SKETY_BUILD/logo000a.iff"
echo new > "$SKETY_BUILD/extra.iff"

fail() { echo "FAIL: $*" >&2; exit 1; }

"$here/install.sh" >/dev/null
[[ "$(cat "$SKETY_GAME/logo000a.iff")" == mod1 ]] || fail "mod not installed"
[[ "$(cat "$SKETY_BACKUPS/logo000a.iff")" == original ]] || fail "original not backed up"
[[ -f "$SKETY_GAME/extra.iff" ]] || fail "new file not installed"

# A second install must keep the true original in backups/.
echo mod2 > "$SKETY_BUILD/logo000a.iff"
"$here/install.sh" >/dev/null
[[ "$(cat "$SKETY_BACKUPS/logo000a.iff")" == original ]] || fail "backup overwritten"
[[ "$(grep -c extra.iff "$SKETY_BACKUPS/.added")" == 1 ]] || fail "added file listed twice"

# Restore one file, then everything.
"$here/restore.sh" logo000a.iff >/dev/null
[[ "$(cat "$SKETY_GAME/logo000a.iff")" == original ]] || fail "single restore"
[[ -f "$SKETY_GAME/extra.iff" ]] || fail "single restore touched another file"
"$here/install.sh" >/dev/null
"$here/restore.sh" >/dev/null
[[ "$(cat "$SKETY_GAME/logo000a.iff")" == original ]] || fail "full restore"
[[ ! -e "$SKETY_GAME/extra.iff" ]] || fail "added file not removed"
[[ ! -s "$SKETY_BACKUPS/.added" ]] || fail ".added not emptied"

"$here/restore.sh" ../x >/dev/null 2>&1 && fail "path traversal accepted"
echo "OK"
