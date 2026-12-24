#!/bin/bash
# deploy_v68.sh - hardened V6.32 deploy for Rogue Defender (com.cyberjoy.x3).
# Canonical copy: wootdefender123/mod/flip-all/deploy_v68.sh
#
# V6.32 payload: V6.32 loadouts (loadout.cfg from the card_ui Loadouts tab: chips, skills,
# rangers and name of one loadout through the game's own calls; loadout.log) + V6.31 resource
# grant (resgrant.cfg from the card_ui Resources tab:
# add=<id>:<qty> pairs add currencies and items directly into the bag through the game's
# own calls, kept below the game's _checkVal ceiling; resgrant.log) + V6.32 chip grant /
# chip remove (chipfilter.cfg -> del= chips removed, chip= chip added directly to the bag;
# chipgrant.log) + in-game hot reload (hot_reload.sh: push src.lua + reload.flag,
# hotreload.log, markers "hr armed V6.32", "hook ready V6.32 src=N gen=1") + card filter
# with six weapon types: Beam (2), Thunder Core (4), Phantom Dart (9), Traction Field (11),
# Matrix Drone (12), Power Singularity (13) (cardfilter.log), V6.24 battle fast-forward
# bypass (speedup.log), V6.23 ad skip (ad_skip.log) and the V6.22 elite monitor
# (elite_monitor.log). This script never deletes
# cardfilter.log, hotreload.log, chipgrant.log, resgrant.log, loadout.log, speedup.log, ad_skip.log or elite_monitor.log; it pulls
# copies at teardown (and on abort). This is the last two-boot deploy for hot reload: after
# it, a new source goes in with hot_reload.sh (no restart).
# Boot 2 also waits for the "cf wrapped V6.32" and "hr armed V6.32" markers.
# This script also holds the phone awake during the hidden-display boots (a sleeping phone
# blocks the game load) and restores the stay-on value, battery state and sleep state at the
# end or on any abort.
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
# Run with Git Bash: bash wootdefender123/mod/flip-all/deploy_v68.sh
set -uo pipefail
export PATH="/c/Users/sdotm/AppData/Local/Android/Sdk/platform-tools:/usr/bin:/bin:$PATH"
export MSYS2_ARG_CONV_EXCL='*'

MOD='/c/Users/sdotm/.config/freebuff-desktop/local-projects/90d975c3-6b3e-46a2-9218-30b994945873/wootdefender123/mod/flip-all'
SRC="$MOD/patch_flipall_v5.lua"
EXPECT_BYTES=207569
EXPECT_SHA='af71fff7fe80386b1f0ab603465e4ba3096b9e53d4d1e5a7cb604f20e93fa4aa'

F='/storage/emulated/0/Android/data/com.cyberjoy.x3/files'
OWNER='WdvH9kPI3chicIEScSYNIggWAGi2'
UIDF="$F/$OWNER.bin"
SCRCPY='C:/Users/sdotm/AppData/Local/Microsoft/WinGet/Packages/Genymobile.scrcpy_Microsoft.Winget.Source_8wekyb3d8bbwe/scrcpy-win64-v5.0.1/scrcpy.exe'
SLOG='D:/cache/tmp/scrcpy_v68.log'
REC='D:/cache/tmp/vd_v68.mp4'
PRESERVE='D:/cache/tmp/opencode/preserve'
TS=$(date +%Y%m%d_%H%M%S)
HLOG="D:/cache/tmp/opencode/v68_deploy_$TS.log"

START_MAX=360          # 36.0 C: owner gate before any touch
RUN_MAX=395            # 39.5 C: mid-run abort margin under the 40.0 C hard stop
GATE_ONLY="${GATE_ONLY:-0}"   # 1 = check host/device/battery, then stop before any write
BOOT_WAIT=220          # seconds per boot poll (5 s steps)
S=''
N=''
VD_ALIVE=''
SCRCPY_PID=''
STAY0=''
WAKE0=''
HELD=0

say() { echo "$@" | tee -a "$HLOG"; }

preflight_die() {
  say "ABORT_PREFLIGHT: $*"
  say "ABORT_PREFLIGHT: phone untouched"
  exit 1
}

restore_phone() {
  [ "$HELD" = "1" ] || return 0
  HELD=0
  adb -s "$S" shell settings put global stay_on_while_plugged_in "${STAY0:-15}" >/dev/null 2>&1 || true
  adb -s "$S" shell dumpsys battery reset >/dev/null 2>&1 || true
  if [ "$WAKE0" != "Awake" ]; then
    adb -s "$S" shell input keyevent KEYCODE_SLEEP >/dev/null 2>&1 || true
  fi
  say "phone restored: stay_on=$(adb -s "$S" shell settings get global stay_on_while_plugged_in 2>/dev/null | tr -d '\r') wake=$(adb -s "$S" shell "dumpsys power | grep -m1 'mWakefulness='" 2>/dev/null | tr -d '\r' | sed 's/.*=//')"
}

hold_awake() {
  local w='' i
  WAKE0=$(adb -s "$S" shell "dumpsys power | grep -m1 'mWakefulness='" 2>/dev/null | tr -d '\r' | sed 's/.*=//')
  STAY0=$(adb -s "$S" shell settings get global stay_on_while_plugged_in 2>/dev/null | tr -d '\r')
  say "phone before hold: wake=$WAKE0 stay_on=$STAY0"
  adb -s "$S" shell dumpsys battery set ac 1 >/dev/null 2>&1
  adb -s "$S" shell settings put global stay_on_while_plugged_in 7 >/dev/null 2>&1
  adb -s "$S" shell input keyevent KEYCODE_WAKEUP >/dev/null 2>&1
  HELD=1
  for i in 1 2 3 4 5 6 7 8 9 10; do
    sleep 1
    w=$(adb -s "$S" shell "dumpsys power | grep -m1 'mWakefulness='" 2>/dev/null | tr -d '\r' | sed 's/.*=//')
    [ "$w" = "Awake" ] && break
  done
  say "wakefulness=$w after hold"
  if [ "$w" != "Awake" ]; then
    die "phone did not wake for the hidden-display boot (wakefulness=$w)"
  fi
}

die() {
  say "ABORT: $*"
  [ -n "$SCRCPY_PID" ] && kill "$SCRCPY_PID" 2>/dev/null
  if [ -n "${S:-}" ]; then
    adb -s "$S" shell am force-stop com.cyberjoy.x3 >/dev/null 2>&1 || true
    adb -s "$S" shell pkill -f scrcpy >/dev/null 2>&1 || true
    mkdir -p "$PRESERVE" 2>/dev/null || true
    adb -s "$S" pull "$F/reveal.log" "$PRESERVE/reveal_abort_$TS.log" >/dev/null 2>&1 || true
    adb -s "$S" pull "$F/elite_monitor.log" "$PRESERVE/elite_monitor_abort_$TS.log" >/dev/null 2>&1 || true
    adb -s "$S" pull "$F/ad_skip.log" "$PRESERVE/ad_skip_abort_$TS.log" >/dev/null 2>&1 || true
    adb -s "$S" pull "$F/speedup.log" "$PRESERVE/speedup_abort_$TS.log" >/dev/null 2>&1 || true
    adb -s "$S" pull "$F/cardfilter.log" "$PRESERVE/cardfilter_abort_$TS.log" >/dev/null 2>&1 || true
    adb -s "$S" pull "$F/hotreload.log" "$PRESERVE/hotreload_abort_$TS.log" >/dev/null 2>&1 || true
    adb -s "$S" pull "$F/chipgrant.log" "$PRESERVE/chipgrant_abort_$TS.log" >/dev/null 2>&1 || true
  fi
  rm -f "$REC" 2>/dev/null || true
  restore_phone
  say "ABORT_DONE: game stopped; reveal.log, elite_monitor.log, ad_skip.log, speedup.log, cardfilter.log, hotreload.log and chipgrant.log not deleted"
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
say "=== V6.32 deploy $TS ==="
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

# ---------------- hold awake (reversible) + push (first write) ----------------
hold_awake
adb -s "$S" shell am force-stop com.cyberjoy.x3 >/dev/null
sleep 3
PRE="$PRESERVE/reveal_predeploy_$TS.log"
adb -s "$S" pull "$F/reveal.log" "$PRE" >/dev/null 2>&1 || true
[ -f "$PRE" ] && say "preserved predeploy log: $(wc -c < "$PRE") bytes"
PRE_MON="$PRESERVE/elite_monitor_predeploy_$TS.log"
adb -s "$S" pull "$F/elite_monitor.log" "$PRE_MON" >/dev/null 2>&1 || true
[ -f "$PRE_MON" ] && say "preserved predeploy monitor: $(wc -l < "$PRE_MON") lines"
PRE_AD="$PRESERVE/ad_skip_predeploy_$TS.log"
adb -s "$S" pull "$F/ad_skip.log" "$PRE_AD" >/dev/null 2>&1 || true
[ -f "$PRE_AD" ] && say "preserved predeploy ad_skip: $(wc -l < "$PRE_AD") lines"
PRE_SP="$PRESERVE/speedup_predeploy_$TS.log"
adb -s "$S" pull "$F/speedup.log" "$PRE_SP" >/dev/null 2>&1 || true
[ -f "$PRE_SP" ] && say "preserved predeploy speedup: $(wc -l < "$PRE_SP") lines"
PRE_CF="$PRESERVE/cardfilter_predeploy_$TS.log"
adb -s "$S" pull "$F/cardfilter.log" "$PRE_CF" >/dev/null 2>&1 || true
[ -f "$PRE_CF" ] && say "preserved predeploy cardfilter: $(wc -l < "$PRE_CF") lines"
PRE_HR="$PRESERVE/hotreload_predeploy_$TS.log"
adb -s "$S" pull "$F/hotreload.log" "$PRE_HR" >/dev/null 2>&1 || true
[ -f "$PRE_HR" ] && say "preserved predeploy hotreload: $(wc -l < "$PRE_HR") lines"
PRE_CG="$PRESERVE/chipgrant_predeploy_$TS.log"
adb -s "$S" pull "$F/chipgrant.log" "$PRE_CG" >/dev/null 2>&1 || true
[ -f "$PRE_CG" ] && say "preserved predeploy chipgrant: $(wc -l < "$PRE_CG") lines"
adb -s "$S" shell rm -f "$F/reveal.log"

adb -s "$S" push "$(cygpath -w "$SRC")" "$F/src.lua" | tail -1
RSZ=$(size_remote "$F/src.lua")
RSH=$(sha_remote "$F/src.lua")
say "pushed src: $RSZ bytes sha=$RSH"
[ "$RSZ" = "$EXPECT_BYTES" ] || die "pushed size $RSZ != $EXPECT_BYTES"
[ "$RSH" = "$EXPECT_SHA" ] || die "pushed sha $RSH != $EXPECT_SHA"
if [ -f "$MOD/cardfilter.cfg" ]; then
  adb -s "$S" push "$(cygpath -w "$MOD/cardfilter.cfg")" "$F/cardfilter.cfg" | tail -1
  CFSZ=$(size_remote "$F/cardfilter.cfg"); CFSH=$(sha_remote "$F/cardfilter.cfg")
  say "pushed cardfilter.cfg: $CFSZ bytes sha=$CFSH"
fi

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

# ---------------- boot 2: V6.32 proof ----------------
say "== boot 2: V6.32 proof =="
launch_boot "boot2" "openPanel wrapped V6.32" || die "boot2 did not install the V6.32 hook"
wait_log "hook ready V6.32 src=${EXPECT_BYTES} gen=1" || die "boot2 has no V6.32 hook-ready attestation"
wait_log "adskip wrapped V6.32" || die "boot2 has no ad-skip hook attestation"
wait_log "ff wrapped V6.32" || die "boot2 has no fast-forward hook attestation"
wait_log "cf wrapped V6.32" || die "boot2 has no card-filter hook attestation"
wait_log "hr armed V6.32 gen=1" || die "boot2 has no hot-reload attestation"
sleep 2
P2="$PRESERVE/reveal_v68_proof_$TS.log"
adb -s "$S" pull "$F/reveal.log" "$P2" >/dev/null 2>&1 || true
if [ -f "$P2" ]; then
  say "preserved proof log: ${P2}"
else
  say "WARN: proof log pull failed: ${P2}"
fi
PMON="$PRESERVE/elite_monitor_v68_proof_$TS.log"
adb -s "$S" pull "$F/elite_monitor.log" "$PMON" >/dev/null 2>&1 || true
if [ -f "$PMON" ]; then
  say "preserved monitor proof: $(wc -l < "$PMON") lines ($(wc -c < "$PMON") bytes) boot_line=$(grep -c '^EV=BOOT' "$PMON")"
fi
PADS="$PRESERVE/ad_skip_v68_proof_$TS.log"
adb -s "$S" pull "$F/ad_skip.log" "$PADS" >/dev/null 2>&1 || true
if [ -f "$PADS" ]; then
  say "preserved ad_skip proof: $(wc -l < "$PADS") lines pulled to ${PADS}"
fi
PSP="$PRESERVE/speedup_v68_proof_$TS.log"
adb -s "$S" pull "$F/speedup.log" "$PSP" >/dev/null 2>&1 || true
if [ -f "$PSP" ]; then
  say "preserved speedup proof: $(wc -l < "$PSP") lines pulled to ${PSP}"
fi
PCF="$PRESERVE/cardfilter_v68_proof_$TS.log"
adb -s "$S" pull "$F/cardfilter.log" "$PCF" >/dev/null 2>&1 || true
if [ -f "$PCF" ]; then
  say "preserved cardfilter proof: $(wc -l < "$PCF") lines pulled to ${PCF}"
fi
PCG="$PRESERVE/chipgrant_v68_proof_$TS.log"
adb -s "$S" pull "$F/chipgrant.log" "$PCG" >/dev/null 2>&1 || true
if [ -f "$PCG" ]; then
  say "preserved chipgrant proof: $(wc -l < "$PCG") lines pulled to ${PCG}"
fi
PHR="$PRESERVE/hotreload_v68_proof_$TS.log"
adb -s "$S" pull "$F/hotreload.log" "$PHR" >/dev/null 2>&1 || true
if [ -f "$PHR" ]; then
  say "preserved hotreload proof: $(wc -l < "$PHR") lines pulled to ${PHR}"
fi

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

FINAL="$PRESERVE/reveal_v68_final_$TS.log"
adb -s "$S" pull "$F/reveal.log" "$FINAL" >/dev/null 2>&1 || true
[ -f "$FINAL" ] && say "preserved final log: $(wc -c < "$FINAL") bytes"
adb -s "$S" shell rm -f "$F/reveal.log"
say "reveal_removed=$(adb -s "$S" shell "ls $F/reveal.log 2>&1" | tr -d '\r')"
FMON="$PRESERVE/elite_monitor_v68_final_$TS.log"
adb -s "$S" pull "$F/elite_monitor.log" "$FMON" >/dev/null 2>&1 || true
if [ -f "$FMON" ]; then
  say "monitor kept on phone: $(wc -l < "$FMON") lines pulled to ${FMON}"
fi
FADS="$PRESERVE/ad_skip_v68_final_$TS.log"
adb -s "$S" pull "$F/ad_skip.log" "$FADS" >/dev/null 2>&1 || true
if [ -f "$FADS" ]; then
  say "ad_skip kept on phone: $(wc -l < "$FADS") lines pulled to ${FADS}"
fi
FSPD="$PRESERVE/speedup_v68_final_$TS.log"
adb -s "$S" pull "$F/speedup.log" "$FSPD" >/dev/null 2>&1 || true
if [ -f "$FSPD" ]; then
  say "speedup kept on phone: $(wc -l < "$FSPD") lines pulled to ${FSPD}"
fi
FCFD="$PRESERVE/cardfilter_v68_final_$TS.log"
adb -s "$S" pull "$F/cardfilter.log" "$FCFD" >/dev/null 2>&1 || true
if [ -f "$FCFD" ]; then
  say "cardfilter kept on phone: $(wc -l < "$FCFD") lines pulled to ${FCFD}"
fi
FCGD="$PRESERVE/chipgrant_v68_final_$TS.log"
adb -s "$S" pull "$F/chipgrant.log" "$FCGD" >/dev/null 2>&1 || true
if [ -f "$FCGD" ]; then
  say "chipgrant kept on phone: $(wc -l < "$FCGD") lines pulled to ${FCGD}"
fi
FHRD="$PRESERVE/hotreload_v68_final_$TS.log"
adb -s "$S" pull "$F/hotreload.log" "$FHRD" >/dev/null 2>&1 || true
if [ -f "$FHRD" ]; then
  say "hotreload kept on phone: $(wc -l < "$FHRD") lines pulled to ${FHRD}"
fi
restore_phone
say "V68_DEPLOY_DONE"
