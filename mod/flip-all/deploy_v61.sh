#!/bin/bash
# deploy_v61.sh - hardened V6.19 deploy for Rogue Defender (com.cyberjoy.x3).
# Canonical copy: wootdefender123/mod/flip-all/deploy_v61.sh
# Run copy:       D:/cache/tmp/opencode/v61_deploy.sh (identical; keep in sync)
#
# Safety rules enforced here:
#   * start only when the battery is <= 36.0 C (360); abort without touching the game otherwise
#   * poll the battery during each boot; hard stop above 40.0 C
#   * hidden scrcpy display only; verify the virtual display is alive before every launch
#   * no input, no ad tap, no display-0 launch
#   * poll for the real log markers instead of fixed sleeps
#   * two encode boots at most; on a failed proof: stop, preserve the log, report
#   * attest uid.bin against the NEW self_craft.bin, never an old craft
#
# Run with Git Bash: "C:\Program Files\Git\bin\bash.exe" /d/cache/tmp/opencode/v5_deploy.sh
set -uo pipefail
export PATH="/c/Users/sdotm/AppData/Local/Android/Sdk/platform-tools:/usr/bin:/bin:$PATH"
export MSYS2_ARG_CONV_EXCL='*'

MOD='/c/Users/sdotm/.config/freebuff-desktop/local-projects/90d975c3-6b3e-46a2-9218-30b994945873/wootdefender123/mod/flip-all'
SRC="$MOD/patch_flipall_v5.lua"
EXPECT_BYTES=89872
EXPECT_SHA='2f50ae1101318fb7efbbfe40d1e0d6e611d8b36165b8c3a5b9b8de74ca345658'

F='/storage/emulated/0/Android/data/com.cyberjoy.x3/files'
OWNER='WdvH9kPI3chicIEScSYNIggWAGi2'
UIDF="$F/$OWNER.bin"
SCRCPY='D:/cache/tmp/scrcpy/scrcpy-win64-v5.0.1/scrcpy.exe'
SLOG='D:/cache/tmp/scrcpy_v61.log'
REC='D:/cache/tmp/vd_v61.mp4'
PRESERVE='D:/cache/tmp/opencode/preserve'
TS=$(date +%Y%m%d_%H%M%S)
HLOG="D:/cache/tmp/opencode/v61_deploy_$TS.log"

START_MAX=360          # 36.0 C: owner gate before any touch
RUN_MAX=395            # 39.5 C: mid-run abort margin under the 40.0 C hard stop
GATE_ONLY="${GATE_ONLY:-0}"   # 1 = check host/device/battery, then stop before any write
BOOT_WAIT=220          # seconds per boot poll (5 s steps)
S=''
N=''
VD_ALIVE=''
SCRCPY_PID=''

say() { echo "$@" | tee -a "$HLOG"; }

preflight_die() {
  say "ABORT_PREFLIGHT: $*"
  say "ABORT_PREFLIGHT: phone untouched"
  exit 1
}

die() {
  say "ABORT: $*"
  [ -n "$SCRCPY_PID" ] && kill "$SCRCPY_PID" 2>/dev/null
  if [ -n "${S:-}" ]; then
    adb -s "$S" shell am force-stop com.cyberjoy.x3 >/dev/null 2>&1 || true
    adb -s "$S" shell pkill -f scrcpy >/dev/null 2>&1 || true
    mkdir -p "$PRESERVE" 2>/dev/null || true
    adb -s "$S" pull "$F/reveal.log" "$PRESERVE/reveal_abort_$TS.log" >/dev/null 2>&1 || true
  fi
  rm -f "$REC" 2>/dev/null || true
  say "ABORT_DONE: game stopped; reveal.log not deleted"
  exit 1
}

temp() {
  adb -s "$S" shell dumpsys battery 2>/dev/null | tr -d '\r' \
    | awk -F': *' '/temperature:/{print $2; exit}'
}

vd_count() {
  adb -s "$S" shell "dumpsys SurfaceFlinger --display-id" 2>/dev/null \
    | grep -c 'Virtual display' | tr -d '\r' || true
}

size_remote() { adb -s "$S" shell "wc -c $1" 2>/dev/null | awk '{print $1}' | tr -d '\r'; }
sha_remote()  { adb -s "$S" shell "sha256sum $1" 2>/dev/null | awk '{print $1}' | tr -d '\r'; }

wait_log() {
  local marker="$1" deadline vc out n=0 t
  deadline=$((SECONDS + BOOT_WAIT))
  while [ "$SECONDS" -lt "$deadline" ]; do
    sleep 5
    vc=$(vd_count)
    if [ "$vc" != "$VD_ALIVE" ]; then
      say "DISPLAY_LOST during poll (vd=$vc expected=$VD_ALIVE)"
      return 2
    fi
    n=$((n + 1))
    if [ $((n % 4)) -eq 0 ]; then
      t=$(temp)
      say "battery=$t during poll (hard stop 400)"
      if [ -n "$t" ] && [ "$t" -gt 400 ]; then
        say "HARD_STOP_TEMP: $t > 400"
        return 3
      fi
    fi
    out=$(adb -s "$S" shell "cat $F/reveal.log" 2>/dev/null | tr -d '\r')
    if printf '%s' "$out" | grep -qF "$marker"; then
      say "MARKER_HIT: $marker"
      return 0
    fi
  done
  say "MARKER_TIMEOUT: $marker"
  return 1
}

cool_before() {
  local why="$1" t
  t=$(temp)
  say "battery=$t before $why (limit $RUN_MAX)"
  if [ -z "$t" ]; then die "cannot read battery temperature before $why"; fi
  if [ "$t" -gt "$RUN_MAX" ]; then
    say "cooling 120 s before $why"
    sleep 120
    t=$(temp)
    say "battery=$t after cooldown"
    [ -n "$t" ] && [ "$t" -le "$RUN_MAX" ] || die "phone too warm for $why ($t > $RUN_MAX)"
  fi
}

launch_boot() {
  local tag="$1" marker="$2"
  cool_before "$tag"
  adb -s "$S" shell am start --display "$N" \
    -n com.cyberjoy.x3/com.unity3d.player.UnityPlayerActivity >/dev/null
  wait_log "$marker"
}

start_display() {
  local vd0 vd1 i
  vd0=$(vd_count)
  say "virtual_displays_before=$vd0"
  [ "$vd0" = "0" ] || die "stale virtual display ($vd0): close other scrcpy sessions first"
  : > "$SLOG"
  nohup "$SCRCPY" -s "$S" \
    --new-display=1080x2316/420 --no-audio --no-control --no-window \
    --record="$REC" > "$SLOG" 2>&1 &
  SCRCPY_PID=$!
  for i in $(seq 1 30); do
    sleep 1
    kill -0 "$SCRCPY_PID" 2>/dev/null || die "scrcpy exited early; see $SLOG"
    N=$(grep -oE '\(id=[0-9]+\)' "$SLOG" 2>/dev/null | tail -1 | tr -dc '0-9')
    [ -n "$N" ] && break
  done
  [ -n "$N" ] || die "scrcpy did not report a new display id"
  vd1=$(vd_count)
  say "logical=$N virtual_displays_after=$vd1"
  [ "$vd1" = "$((vd0 + 1))" ] || die "virtual display count $vd1 != $((vd0 + 1))"
  VD_ALIVE="$vd1"
}

# ---------------- preflight (reads only) ----------------
say "=== V6.19 deploy $TS ==="
[ -f "$SRC" ] || preflight_die "host payload missing: $SRC"
[ -x "$SCRCPY" ] || preflight_die "scrcpy missing: $SCRCPY"
HSZ=$(wc -c < "$SRC" | tr -d '[:space:]')
HSH=$(sha256sum "$SRC" | awk '{print $1}')
say "host payload: $HSZ bytes sha=$HSH"
[ "$HSZ" = "$EXPECT_BYTES" ] || preflight_die "host size $HSZ != $EXPECT_BYTES"
[ "$HSH" = "$EXPECT_SHA" ] || preflight_die "host sha $HSH != $EXPECT_SHA"

S=$(adb devices | awk 'NR>1 && $2=="device"{print $1; exit}')
[ -n "$S" ] || preflight_die "no adb device (start adb and reconnect the phone)"
[ "$(adb -s "$S" get-state 2>/dev/null | tr -d '\r')" = "device" ] || preflight_die "device $S is not ready"
say "device=$S"
mkdir -p "$PRESERVE"

T=$(temp)
say "battery_start=$T (need <= $START_MAX = 36.0 C)"
[ -n "$T" ] || preflight_die "cannot read battery temperature"
if [ "$T" -gt "$START_MAX" ]; then
  say "PHONE_TOO_WARM: $T > $START_MAX; phone untouched, run again when cool"
  exit 3
fi
if [ "$GATE_ONLY" = "1" ]; then
  say "GATE_ONLY: battery OK; stopping before any write"
  exit 0
fi

say "src   $(size_remote "$F/src.lua") $(sha_remote "$F/src.lua")"
say "uid   $(size_remote "$UIDF") $(sha_remote "$UIDF")"
say "craft $(size_remote "$F/self_craft.bin") $(sha_remote "$F/self_craft.bin")"

# ---------------- push (first write) ----------------
adb -s "$S" shell am force-stop com.cyberjoy.x3 >/dev/null
sleep 3
PRE="$PRESERVE/reveal_predeploy_$TS.log"
adb -s "$S" pull "$F/reveal.log" "$PRE" >/dev/null 2>&1 || true
[ -f "$PRE" ] && say "preserved predeploy log: $(wc -c < "$PRE") bytes"
adb -s "$S" shell rm -f "$F/reveal.log"

adb -s "$S" push "$(cygpath -w "$SRC")" "$F/src.lua" | tail -1
RSZ=$(size_remote "$F/src.lua")
RSH=$(sha_remote "$F/src.lua")
say "pushed src: $RSZ bytes sha=$RSH"
[ "$RSZ" = "$EXPECT_BYTES" ] || die "pushed size $RSZ != $EXPECT_BYTES"
[ "$RSH" = "$EXPECT_SHA" ] || die "pushed sha $RSH != $EXPECT_SHA"

# The game rewrites uid.bin to its own ~26.5 KB container when it closes. Boot 1 needs the
# OLD payload in uid to compile the new src. If uid is not the current craft, plant it now,
# while the game is force-stopped (the lever's own rule).
USZ=$(size_remote "$UIDF")
USH=$(sha_remote "$UIDF")
CSZ0=$(size_remote "$F/self_craft.bin")
CSH0=$(sha_remote "$F/self_craft.bin")
say "pre-boot uid: $USZ/$USH craft: $CSZ0/$CSH0"
[ -n "$CSH0" ] || die "self_craft.bin missing; cannot restore the old payload"
if [ "$USZ" != "$CSZ0" ] || [ "$USH" != "$CSH0" ]; then
  say "uid is not the craft; planting self_craft before boot1"
  adb -s "$S" shell "cp $F/self_craft.bin $UIDF"
  USZ=$(size_remote "$UIDF")
  USH=$(sha_remote "$UIDF")
  say "planted uid: $USZ/$USH"
  [ "$USZ" = "$CSZ0" ] && [ "$USH" = "$CSH0" ] || die "pre-boot plant failed"
fi
OLD_CRAFT="$CSH0"
start_display

# ---------------- boot 1: old build encodes the new src ----------------
say "== boot 1: encode =="
launch_boot "boot1" "from src ${EXPECT_BYTES}B"
RC=$?
if [ "$RC" -eq 2 ]; then die "display lost during boot1"; fi
if [ "$RC" -eq 3 ]; then die "battery hard stop during boot1"; fi
if [ "$RC" -ne 0 ]; then
  adb -s "$S" shell am force-stop com.cyberjoy.x3 >/dev/null
  sleep 8
  say "== boot 1 retry =="
  launch_boot "boot1-retry" "from src ${EXPECT_BYTES}B" || die "boot1 did not encode the new src"
fi
sleep 2
adb -s "$S" shell am force-stop com.cyberjoy.x3 >/dev/null
sleep 3
NEW_SZ=$(size_remote "$F/self_craft.bin")
NEW_SHA=$(sha_remote "$F/self_craft.bin")
say "craft after boot1: $NEW_SZ bytes sha=$NEW_SHA"
[ -n "$NEW_SHA" ] || die "self_craft.bin missing after boot1"
[ "$NEW_SHA" != "$OLD_CRAFT" ] || die "self_craft.bin did not change (stale craft)"
adb -s "$S" shell "cp $F/self_craft.bin $UIDF"
USZ=$(size_remote "$UIDF")
USH=$(sha_remote "$UIDF")
say "planted uid: $USZ bytes sha=$USH"
[ "$USZ" = "$NEW_SZ" ] && [ "$USH" = "$NEW_SHA" ] || die "uid plant mismatch"
P1="$PRESERVE/reveal_boot1_$TS.log"
adb -s "$S" pull "$F/reveal.log" "$P1" >/dev/null 2>&1 || true
say "preserved boot1 log: ${P1}"
adb -s "$S" shell rm -f "$F/reveal.log"

# ---------------- boot 2: V6.19 proof ----------------
say "== boot 2: V6.19 proof =="
launch_boot "boot2" "openPanel wrapped V6.19" || die "boot2 did not install the V6.19 hook"
wait_log "hook ready V6.19 src=${EXPECT_BYTES}" || die "boot2 has no V6.19 hook-ready attestation"
sleep 2
P2="$PRESERVE/reveal_v61_proof_$TS.log"
adb -s "$S" pull "$F/reveal.log" "$P2" >/dev/null 2>&1 || true
say "preserved proof log: ${P2}"

# ---------------- attest + teardown ----------------
adb -s "$S" shell am force-stop com.cyberjoy.x3 >/dev/null
sleep 3
CSZ=$(size_remote "$F/self_craft.bin")
CSH=$(sha_remote "$F/self_craft.bin")
USZ=$(size_remote "$UIDF")
USH=$(sha_remote "$UIDF")
say "craft final: $CSZ bytes sha=$CSH"
say "uid final:   $USZ bytes sha=$USH"
if [ "$CSZ" != "$USZ" ] || [ "$CSH" != "$USH" ]; then
  say "uid differs from the new craft; one cp while force-stopped"
  adb -s "$S" shell "cp $F/self_craft.bin $UIDF"
  USZ=$(size_remote "$UIDF")
  USH=$(sha_remote "$UIDF")
  say "uid after cp: $USZ bytes sha=$USH"
fi
[ "$CSZ" = "$USZ" ] && [ "$CSH" = "$USH" ] || die "uid/craft attestation failed"

[ -n "$SCRCPY_PID" ] && kill "$SCRCPY_PID" 2>/dev/null
adb -s "$S" shell pkill -f scrcpy >/dev/null 2>&1 || true
sleep 3
say "virtual_displays_end=$(vd_count)"
rm -f "$REC" 2>/dev/null || true
[ -f "$REC" ] && say "mp4 STILL PRESENT" || say "recording removed"
say "battery_end=$(temp)"
adb -s "$S" shell "dumpsys activity activities | grep -iE 'ResumedActivity' | head -2" 2>/dev/null || true

FINAL="$PRESERVE/reveal_v61_final_$TS.log"
adb -s "$S" pull "$F/reveal.log" "$FINAL" >/dev/null 2>&1 || true
[ -f "$FINAL" ] && say "preserved final log: $(wc -c < "$FINAL") bytes"
adb -s "$S" shell rm -f "$F/reveal.log"
say "reveal_removed=$(adb -s "$S" shell "ls $F/reveal.log 2>&1" | tr -d '\r')"
say "V61_DEPLOY_DONE"
