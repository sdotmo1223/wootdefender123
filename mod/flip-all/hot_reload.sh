#!/bin/bash
# hot_reload.sh - push a new patch source to the phone and swap it into the running game.
# No two-boot deploy and no restart: the running V6.26+ patch checks for reload.flag on its
# next hook call (open a panel, enter a battle, roll a card, tap an ad, or let the game
# save), removes the flag, parses src.lua and runs it in place. A bad source is rolled back
# to the running generation; see hotreload.log for HR START / HR OK / HR ERR / HR ROLLBACK.
#
# Usage (Git Bash):
#   bash wootdefender123/mod/flip-all/hot_reload.sh                 # push patch_flipall_v5.lua
#   bash wootdefender123/mod/flip-all/hot_reload.sh <source.lua>   # push another source
#   WAIT=60 bash wootdefender123/mod/flip-all/hot_reload.sh        # poll up to 60 s (default 30)
#
# Steps: verify one adb device and the source file; count the HR lines already in
# hotreload.log; push the source to <app files>/src.lua and verify size + sha256; write
# <app files>/reload.flag; poll hotreload.log for a new HR OK / HR ERR / HR ROLLBACK line.
# Exit 0 on HR OK, 1 on HR ERR / HR ROLLBACK or timeout. The game is not stopped, no display
# is opened and no log is deleted. A timeout leaves reload.flag on the phone: the reload
# then runs at the next hook call (open any panel in the game).
set -uo pipefail
export PATH="/c/Users/sdotm/AppData/Local/Android/Sdk/platform-tools:/usr/bin:/bin:$PATH"
export MSYS2_ARG_CONV_EXCL='*'

MOD='/c/Users/sdotm/.config/freebuff-desktop/local-projects/90d975c3-6b3e-46a2-9218-30b994945873/wootdefender123/mod/flip-all'
SRC="${1:-$MOD/patch_flipall_v5.lua}"
F='/storage/emulated/0/Android/data/com.cyberjoy.x3/files'
WAIT="${WAIT:-30}"

if [ ! -f "$SRC" ]; then
  echo "HOT_RELOAD_FAIL: source missing: $SRC"
  exit 1
fi
S=$(adb devices | awk 'NR>1 && $2=="device"{print $1; exit}')
if [ -z "$S" ]; then
  echo "HOT_RELOAD_FAIL: no adb device (start adb and reconnect the phone)"
  exit 1
fi
if [ "$(adb -s "$S" get-state 2>/dev/null | tr -d '\r')" != "device" ]; then
  echo "HOT_RELOAD_FAIL: device $S is not ready"
  exit 1
fi

HSZ=$(wc -c < "$SRC" | tr -d '[:space:]')
HSH=$(sha256sum "$SRC" | awk '{print $1}')
echo "host source: $SRC ($HSZ bytes sha=$HSH)"
echo "device=$S"

hr_lines() {
  adb -s "$S" shell "cat $F/hotreload.log 2>/dev/null" 2>/dev/null | tr -d '\r' | grep '^HR ' || true
}
size_remote() { adb -s "$S" shell "wc -c $1" 2>/dev/null | awk '{print $1}' | tr -d '\r'; }
sha_remote()  { adb -s "$S" shell "sha256sum $1" 2>/dev/null | awk '{print $1}' | tr -d '\r'; }

before=$(hr_lines | wc -l | tr -d '[:space:]')
echo "hotreload.log HR lines before: ${before:-0}"

adb -s "$S" push "$(cygpath -w "$SRC")" "$F/src.lua" | tail -1
RSZ=$(size_remote "$F/src.lua")
RSH=$(sha_remote "$F/src.lua")
if [ "$RSZ" != "$HSZ" ] || [ "$RSH" != "$HSH" ]; then
  echo "HOT_RELOAD_FAIL: pushed src.lua does not match the host source (size $RSZ/$HSZ sha $RSH/$HSH); reload.flag not written"
  exit 1
fi
echo "pushed src.lua: $RSZ bytes sha=$RSH (verified)"

adb -s "$S" shell "echo go > $F/reload.flag" >/dev/null
if [ "$(adb -s "$S" shell "ls $F/reload.flag 2>/dev/null" | tr -d '\r')" = "" ]; then
  echo "HOT_RELOAD_FAIL: could not write reload.flag on the phone"
  exit 1
fi
echo "wrote reload.flag; waiting up to ${WAIT}s for the game to run the reload (open a panel in the game if it is idle)"

deadline=$((SECONDS + WAIT))
while [ "$SECONDS" -lt "$deadline" ]; do
  sleep 1
  lines=$(hr_lines)
  new=$(printf '%s\n' "$lines" | tail -n +"$((before + 1))" | grep '^HR ' || true)
  if [ -n "$new" ]; then
    if printf '%s\n' "$new" | grep -q '^HR OK | '; then
      echo "$new"
      echo "HOT_RELOAD_OK"
      exit 0
    fi
    if printf '%s\n' "$new" | grep -qE '^HR (ERR|ROLLBACK) '; then
      echo "$new"
      echo "HOT_RELOAD_FAIL: the game did not load the new source (see the HR line above)"
      exit 1
    fi
  fi
done

echo "HOT_RELOAD_TIMEOUT: no HR line after ${WAIT}s. reload.flag is still on the phone and runs at the next hook call."
echo "Open any panel in the game (shop, home, battle) and check: adb -s $S shell cat $F/hotreload.log"
exit 1
