#!/usr/bin/env bash
# Put the owner's Play build back. Run this after every guest test.
# The game keeps cloud save; one Google sign-in may be needed in the game.
set -euo pipefail

SERIAL="${SERIAL:-adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp}"
# Optional: start the first boot on a private display, not the owner's screen.
VDISPLAY="${VDISPLAY:-}"
PKG=com.cyberjoy.x3
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
A="$ROOT/local-only/rebuild/apk"
APPS=(
  "$A/base.apk"
  "$A/split_config.arm64_v8a.apk"
  "$A/split_UnityDataAssetPack.apk"
  "$A/split_gpdeku.apk"
  "$A/split_gpdeku.config.arm64_v8a.apk"
)

for f in "${APPS[@]}"; do
  [ -f "$f" ] || { echo "missing: $f"; exit 1; }
done
adb -s "$SERIAL" get-state >/dev/null 2>&1 || { echo "no device: $SERIAL"; exit 1; }

echo "== remove the guest build"
adb -s "$SERIAL" shell am force-stop "$PKG" || true
adb -s "$SERIAL" uninstall "$PKG" 2>&1 | tail -1 || true

echo "== install the five Play-signed splits"
adb -s "$SERIAL" install-multiple -i com.android.vending "${APPS[@]}" | tail -1
adb -s "$SERIAL" shell dumpsys package "$PKG" | grep -m1 installerPackageName || true

echo "== start the game on a hidden display only"
adb -s "$SERIAL" logcat -c || true
if [ -n "$VDISPLAY" ]; then
  adb -s "$SERIAL" shell am start --display "$VDISPLAY" -n "$PKG/com.unity3d.player.UnityPlayerActivity" >/dev/null 2>&1 || true
  sleep 70
  adb -s "$SERIAL" logcat -d 2>&1 | grep -aE "AuthGoogle succeed|AuthGuest succeed|loadFromStore succeed" | tail -3 || true
  adb -s "$SERIAL" shell input -d "$VDISPLAY" keyevent 3 || true
  echo "== if the last line says AuthGuest, tell the owner; the owner taps Google sign-in."
else
  cat <<'MSG'
No VDISPLAY set. The game was NOT started and no key was sent.
Display 0 belongs to the owner. Open the game yourself, or run:
  VDISPLAY=N bash mod/flip-all/restore_play.sh
MSG
fi
