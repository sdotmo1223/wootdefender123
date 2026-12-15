#!/bin/bash
# pull_monitor.sh - copy elite_monitor.log (V6.22 sample) and reveal.log from the phone.
# Usage: bash pull_monitor.sh   -> files land in D:/cache/tmp/opencode/samples/ with a timestamp.
set -uo pipefail
export PATH="/c/Users/sdotm/AppData/Local/Android/Sdk/platform-tools:/usr/bin:/bin:$PATH"
export MSYS2_ARG_CONV_EXCL='*'
F='/storage/emulated/0/Android/data/com.cyberjoy.x3/files'
OUT='D:/cache/tmp/opencode/samples'
TS=$(date +%Y%m%d_%H%M%S)
mkdir -p "$OUT"
S=$(adb devices | awk 'NR>1 && $2=="device"{print $1; exit}')
if [ -z "$S" ]; then echo "NO_DEVICE"; exit 1; fi
adb -s "$S" pull "$F/elite_monitor.log" "$OUT/elite_monitor_$TS.log" 2>&1
adb -s "$S" pull "$F/reveal.log" "$OUT/reveal_$TS.log" 2>&1
echo "== monitor sample =="
if [ -f "$OUT/elite_monitor_$TS.log" ]; then
  wc -l -c "$OUT/elite_monitor_$TS.log"
  echo "OPEN=$(grep -c '^EV=OPEN' "$OUT/elite_monitor_$TS.log") PICK=$(grep -c '^EV=PICK' "$OUT/elite_monitor_$TS.log") EXTRA=$(grep -c '^EV=EXTRA' "$OUT/elite_monitor_$TS.log") GETALL=$(grep -c '^EV=GETALL' "$OUT/elite_monitor_$TS.log") AD=$(grep -c 'adgate=1' "$OUT/elite_monitor_$TS.log")"
fi
