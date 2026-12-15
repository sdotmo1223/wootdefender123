#!/usr/bin/env bash
# Install the guest build that carries the patch loader, and push the current patch.
# The guest build cannot use Google sign-in: it runs on an empty guest account.
# Always run restore_play.sh when the test is done.
#
# Two safe modes:
#   PUSH_ONLY=1 bash mod/flip-all/install_guest.sh   # only push patch.lua, no install
#   ALLOW_UNINSTALL=1 bash mod/flip-all/install_guest.sh   # full install, drops local data
set -euo pipefail

SERIAL="${SERIAL:-adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp}"
PKG=com.cyberjoy.x3
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
R="$ROOT/local-only/rebuild"
SRC="$ROOT/mod/flip-all/patch.lua"
APPS=(
  "$R/signed/signed_base.apk"
  "$R/signed/signed_split_config.arm64_v8a.apk"
  "$R/signed/signed_split_UnityDataAssetPack.apk"
  "$R/signed/signed_split_gpdeku.apk"
  "$R/signed/signed_split_gpdeku.config.arm64_v8a.apk"
)
PUSH_ONLY="${PUSH_ONLY:-0}"
ALLOW_UNINSTALL="${ALLOW_UNINSTALL:-0}"
BT="${ANDROID_BUILD_TOOLS:-${LOCALAPPDATA:-$HOME/AppData/Local}/Android/Sdk/build-tools/34.0.0}"

push_patch() {
  local src="$SRC"
  local dest="/sdcard/Android/data/$PKG/files"
  echo "== push patch.lua (the loader reads this file at every start)"
  # Git Bash rewrites /sdcard to a Windows path unless conversion is off, and adb.exe
  # cannot read a /c/Users source path, so send the source as a Windows path.
  case "$(uname -s)" in MINGW*|MSYS*) src="$(cygpath -w "$src")" ;; esac
  MSYS2_ARG_CONV_EXCL='*' adb -s "$SERIAL" shell mkdir -p "$dest" || true
  if ! MSYS2_ARG_CONV_EXCL='*' adb -s "$SERIAL" push "$src" "$dest/patch.lua"; then
    echo "push failed: app storage is not there yet."
    echo "Start the game once, wait 20 s, then run:"
    echo "  PUSH_ONLY=1 bash mod/flip-all/install_guest.sh"
    exit 1
  fi
  MSYS2_ARG_CONV_EXCL='*' adb -s "$SERIAL" shell rm -f "/sdcard/Android/data/$PKG/files/reveal.log"
  echo "== pushed $(wc -c < "$SRC") bytes"
}

for f in "$SRC"; do
  [ -f "$f" ] || { echo "missing: $f"; exit 1; }
done
adb -s "$SERIAL" get-state >/dev/null 2>&1 || { echo "no device: $SERIAL"; exit 1; }

if [ "$PUSH_ONLY" = "1" ]; then
  push_patch
  echo "== ready. Start the game on a private display, then run autoplay.py."
  exit 0
fi

for f in "${APPS[@]}"; do
  [ -f "$f" ] || { echo "missing: $f"; exit 1; }
done

echo "== signature gate: all five must be CN=flipall"
for f in "${APPS[@]}"; do
  if ! "$BT/apksigner.bat" verify --print-certs "$f" 2>/dev/null | grep -q "CN=flipall"; then
    echo "not signed with CN=flipall: $f"
    echo "never mix a Play split with a signed split"
    exit 1
  fi
done

if [ "$ALLOW_UNINSTALL" != "1" ]; then
  cat <<'MSG'
This removes com.cyberjoy.x3 and its LOCAL app data. The owner must say yes.
Then run:  ALLOW_UNINSTALL=1 bash mod/flip-all/install_guest.sh
Or only push the patch to an installed guest build:
           PUSH_ONLY=1 bash mod/flip-all/install_guest.sh
MSG
  exit 1
fi

echo "== uninstall old build (drops local app data)"
adb -s "$SERIAL" uninstall "$PKG" >/dev/null 2>&1 || true

echo "== install: base + config + asset pack + gpdeku (all CN=flipall)"
if ! adb -s "$SERIAL" install-multiple -i com.android.vending "${APPS[@]}" | tail -1; then
  echo "install failed. Restore the owner's Play build now:"
  echo "  bash mod/flip-all/restore_play.sh"
  exit 1
fi
adb -s "$SERIAL" shell dumpsys package "$PKG" | grep -m1 installerPackageName || true

push_patch

echo "== ready. Start the game on a private display, then run autoplay.py."
echo "== when the test ends: bash mod/flip-all/restore_play.sh"
