# Next agent packet — Rogue Defender, flip-all, and the phone route

Written 2026-12-11. Self-contained. Read it top to bottom before you touch the phone.

## 0. State in one screen

| Item | State |
|---|---|
| Phone | Play build of `com.cyberjoy.x3` 8.2.0 (129) installed and signed in (`AuthGoogle succeed`, `loadFromStore succeed: 4`) |
| Clone | Re-signed guest build, proven. Five face-up Elite cards, no tap. Frame: `local-only/agent-play/20261211/elite_faceup.png` |
| Mod | `mod/flip-all/` — loader, `patch.lua`, headless test, play loop. 16/16 checks pass |
| Repo | Nothing committed. `local-only/` and `*.apk` are gitignored |
| Open | A live account with a mod (no root, no Frida), per-card draw weight, stack cap |

Repo root:
`C:\Users\sdotm\.config\freebuff-desktop\local-projects\90d975c3-6b3e-46a2-9218-30b994945873\wootdefender123`

Read next: `handoff/HANDOFF-STATE.md` (data and findings),
`handoff/HANDOFF-CODE.md` (historical script snapshot, not source),
`docs/flip-all-2026-12-11.md` (the build chain and every result),
`docs/return-plan-2026-12-11.md` (test tiers and fixes),
`docs/hidden-display-poc.md`, `docs/account-gate-2026-12-11.md`,
`handoff/HANDOFF-2026-12-11-LIVE-ROUTE.md` (the save-file sink; supersedes the
account gate's "no fourth route"), `docs/next-session-2026-12-12.md` (the plan and
the heat budget).

## 1. The phone

| Item | Value |
|---|---|
| Device | SM-S918U, Galaxy S23 Ultra, Android 17 (SDK 37), 1080x2316 |
| Serial | `adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp` |
| adb | `C:\Users\sdotm\AppData\Local\Android\Sdk\platform-tools\adb.exe` |
| Game | `com.cyberjoy.x3`, `com.unity3d.player.UnityPlayerActivity` |
| Scrcpy | `D:\cache\tmp\scrcpy\scrcpy-win64-v5.0.1\scrcpy.exe` (5.0.1, present) |
| Python | `python` = 3.15.0. Pillow 13.0.0. `lupa` only in `D:\cache\tmp\ljvenv` |
| Build tools | `%LOCALAPPDATA%\Android\Sdk\build-tools\34.0.0` (`zipalign.exe`, `apksigner.bat`) |
| JDK | `C:\Program Files\Microsoft\jdk-17.0.20.101-hotspot` (`keytool.exe`) |

Every adb line needs `-s "$S"`. Wireless debugging drops on its own; the fix is in
`~/.config/opencode/skills/phone-adb/references/wireless-connect.md`. If it drops
during a run, plug in USB: a drop kills the virtual display and the game.

Git Bash rewrites device paths. Put `export MSYS2_ARG_CONV_EXCL='*'` before any adb
line that carries `/sdcard/...`.

## 2. The three ways to act on the phone

**A. Read-only adb — always allowed.** `dumpsys`, `screencap`, `logcat`,
`pm list packages`, `pull`. Nothing changes.

**B. A hidden virtual display — the background route. This is the one that works.**

```bash
SC="D:/cache/tmp/scrcpy/scrcpy-win64-v5.0.1/scrcpy.exe"
"$SC" -s "$S" --new-display=1080x2316/420 --no-audio --no-control \
      --no-window --record=D:/cache/tmp/vd.mp4
```

- The phone stays untouched because `--new-display` makes a virtual display with
  **no surface on display 0**. `--no-window` only hides the window on the PC; it is
  not what keeps the phone clean.
- The log prints `New display ... (id=N)`. That `N` is the logical id.
- 64-bit id for screenshots:
  `adb -s "$S" shell dumpsys SurfaceFlinger --display-id | grep -i virtual | awk '{print $2}'`
- Start the game there:
  `adb -s "$S" shell am start --display N -n com.cyberjoy.x3/com.unity3d.player.UnityPlayerActivity`
- Tap there: `adb -s "$S" shell input -d N tap X Y`
- Capture there, binary-safe from Python:
  `subprocess.run(["adb","-s",S,"exec-out","screencap","-d",SF,"-p"], stdout=open(path,"wb"))`
- Teardown: `adb -s "$S" shell input -d N keyevent 3` (HOME **on the hidden
  display**, never on display 0), then close scrcpy. Closing it destroys the
  display and the game process dies with it. Then
  `adb -s "$S" shell am force-stop com.cyberjoy.x3`.

Measured: the display id is not stable (8, 26, 34, 35 seen). A long idle can give a
black first frame; make a fresh display. The game must stay in front on that
display, so never press HOME during a run.

**C. `settings put global overlay_display_devices` — banned.** It is not silent.
Measured 2026-12-11: a floating window with a title bar sat over the owner's
wallpaper and taskbar. The owner saw it and rejected it. Do not use it.

**Never send `input` or `am start` to display 0.**

## 3. The clone

**Why it exists.** The OAuth client is bound to the Play signing key. A re-signed
APK cannot sign in with Google; the game falls back to a guest account. So the clone
runs on an empty guest profile. The owner's progress is never on it. Details:
`docs/account-gate-2026-12-11.md`.

**What it is.** Five splits, all signed with one throwaway key `CN=flipall`, with a
loader planted in the `hotfix.lua` record of `script.ab`.

| Artifact | Path |
|---|---|
| Play splits (pulled) | `local-only/rebuild/apk/` |
| Signed clone splits | `local-only/rebuild/signed/signed_*.apk` |
| Hashes | `local-only/rebuild/signed/SHA256SUMS.txt` |
| Old key | `local-only/rebuild/flip.jks` (password NOT recorded — make a new key) |
| 8.2.0 bundle / payload | `local-only/rebuild/script-8.2.0.ab` / `.payload.bin` |
| 8.2.0 record table | `extract/lua/manifest-820.json` (tracked; `inject_loader.py` needs it) |
| Patched split | `local-only/rebuild/patched/split_UnityDataAssetPack.apk` |

**Rebuild after a game update. Every step was run on 2026-12-11.**

```bash
S='adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp'
export MSYS2_ARG_CONV_EXCL='*'
cd wootdefender123
BT="/c/Users/sdotm/AppData/Local/Android/Sdk/build-tools/34.0.0"
R=local-only/rebuild

# 1. pull the five splits (paths from pm path)
adb -s "$S" shell pm path com.cyberjoy.x3 | sed 's/^package://' | tr -d '\r' | \
  while read -r p; do adb -s "$S" pull "$p" "$R/apk/$(basename "$p")"; done

# 2. take the script bundle out of the asset pack
python -c "import zipfile;z=zipfile.ZipFile('$R/apk/split_UnityDataAssetPack.apk');open('$R/script-8.2.0.ab','wb').write(z.read('assets/android/script/script.ab'))"

# 3. decode the payload
python recon/unityfs.py $R/script-8.2.0.ab -o $R/script-8.2.0.payload.bin

# 4. write the loader into both hotfix records (fixed size, space padded)
#    --manifest is REQUIRED: the 8.1.1 default points at the wrong offsets.
python recon/inject_loader.py $R/script-8.2.0.payload.bin \
  --manifest extract/lua/manifest-820.json -o $R/loader.payload.bin
#    expect: record 134 off=916548 size=1766 wrote=592 pad=1174
#            record 903 off=6776268 size=1766 wrote=592 pad=1174
#            ok: 2 record(s), all changes inside them

# 5. rebuild the bundle with the new payload (uncompressed blocks)
python recon/unityfs_write.py $R/script-8.2.0.ab -o $R/loader.ab --payload $R/loader.payload.bin
#    expect: check payload round-trip: IDENTICAL

# 6. put it back into the split
python recon/apkpatch.py $R/apk/split_UnityDataAssetPack.apk \
  assets/android/script/script.ab $R/loader.ab -o $R/patched/split_UnityDataAssetPack.apk

# 7. align, then sign all five with ONE new key
"$BT/zipalign.exe" -f -p 4 $R/patched/split_UnityDataAssetPack.apk $R/patched/aligned.apk
read -r -s -p "new key password: " KEYPASS; echo   # never write it in a doc
keytool -genkeypair -keystore $R/flip2.jks -alias flipall -keyalg RSA -keysize 2048 \
  -validity 3650 -storepass "$KEYPASS" -keypass "$KEYPASS" -dname "CN=flipall"
"$BT/apksigner.bat" sign --ks $R/flip2.jks --ks-key-alias flipall \
  --ks-pass env:KEYPASS --out $R/signed/signed_split_UnityDataAssetPack.apk $R/patched/aligned.apk
#    repeat sign for the other four splits, same key

# 8. verify
"$BT/apksigner.bat" verify --print-certs $R/signed/signed_split_UnityDataAssetPack.apk
unzip -p $R/signed/signed_split_UnityDataAssetPack.apk assets/android/script/script.ab | grep -c "loader start"
#    a fresh inject writes 2 (one per ABI copy). The pinned artifact that ran on the
#    phone holds 1: record 134 at 916548 has the loader, record 903 at 6776268 is
#    stock. One copy is enough because the phone runs arm64 only. If a fresh build
#    prints 1, name the record that is still stock before you install.
```

`apkpatch.py` must keep the original zip name bytes and flag bits. A non-ASCII
folder (`a_抽卡界面特效`) broke the login screen once; the fix is in the file.

**Install and restore.**

```bash
ALLOW_UNINSTALL=1 bash mod/flip-all/install_guest.sh   # install the clone, push patch.lua
# the script refuses to uninstall without ALLOW_UNINSTALL=1: it drops local app data
# fresh install: the push says "app storage is not there yet"
# start the game once on a hidden display, wait 20 s, then push only:
PUSH_ONLY=1 bash mod/flip-all/install_guest.sh
VDISPLAY=N bash mod/flip-all/restore_play.sh   # the Play build, first boot on a hidden display
# with no VDISPLAY the restore only installs; it never starts or keys display 0
```

Install always with `install-multiple -i com.android.vending`. Without `-i` the
client exits cleanly after 0.4 s: it checks the installer name, not the signature.

After a restore:

```bash
adb -s "$S" logcat -d | grep -aE "AuthGoogle succeed|AuthGuest succeed|loadFromStore succeed"
```

Good: `AuthGoogle succeed: <name>` and `loadFromStore succeed: 4`. If it says
`AuthGuest`, open the game and tap Google sign-in once.

## 4. The mod

`patch.lua` wraps `UIManager.openPanel`, takes the returned panel instance, and
wraps `initUI`, `showCard`, `randomCard`, `showAllCards`. On that panel it draws five
with `randomCardsInPool(5, 1, true)`, hides each `_imgIconBack` (the game's own
`showAllCards` does the same), and applies only the tapped card through
`selectRogueCard` + `recordEliteDrawCard`.

Log lines in `/sdcard/Android/data/com.cyberjoy.x3/files/reveal.log`:

```
loader start / patch bytes N / hook ready / run=true nil / openPanel wrapped
panel seen <panel id> widgets=N patch=no      (every panel, miss or hit)
panel seen BattleChoiceTurnTablePanel widgets=5 patch=yes
panel patched BattleChoiceTurnTablePanel widgets=5
open five ok=true nil
```

`N` in `patch bytes` must equal the local file size. Today it is 3,952.

**To change the patch:** edit `mod/flip-all/patch.lua`, run the test, then
`adb push` it to `/sdcard/Android/data/com.cyberjoy.x3/files/patch.lua` and restart
the game. No new APK.

**Test without a phone (about 2 seconds):**

```bash
py -3 mod/flip-all/run_test.py     # 16 PASS, ALL PASS
```

It uses `D:\cache\tmp\ljvenv\Scripts\python.exe` (host LuaJIT with `lupa`).
If that venv is gone: `py -3 -m pip install lupa`.

**Play loop:** `py -3 mod/flip-all/autoplay.py --display N --sf <sf-id>`.
It taps card slot 1 at `543,860` on each level-up panel, stops without a tap at the
first panel where the log grows, and saves the frame.

**From launch to a stage:** `autoplay.py` only acts on level-up panels. On the
hidden display, tap through the title screen and the stage button yourself, with
`screencap -d` to see where you are. Battle taps only. `engine/agentplay.py` and
`engine/handrun.py` are the guarded loops: they refuse display 0, refuse stale
previews, and stop when the foreground changes.

## 5. Tools in the chain

| Tool | Use |
|---|---|
| `adb` | read, capture, install, push, input on a hidden display |
| `scrcpy 5.0.1` | makes the hidden display (`--new-display ... --no-window`) |
| `recon/unityfs.py` | extracts the payload from a UnityFS bundle |
| `recon/unityfs_write.py` | rebuilds a bundle, optionally with a new payload |
| `recon/inject_loader.py` | writes `loader.lua` into both hotfix records, padded |
| `recon/apkpatch.py` | swaps one zip entry, keeps name bytes and flags |
| `recon/ljparse.py` | LuaJIT dump parser and disassembler |
| `recon/kbextract.py` | decrypts config field names, extracts the card tables |
| `recon/enums.py`, `l10n.py`, `emit_kb.py` | stat names, card text, the generated KB |
| `recon/dumpmodule.py`, `drawtable.py`, `finalcard.py`, `unlockfit.py` | module dumps and the draw analysis |
| `mod/flip-all/*` | loader, patch, test, install, restore, play loop |
| `engine/art.py` | identifies the revealed Elite card from its orb art |
| `engine/pool.py`, `score.py` | ranks a hand, draw-model prior |
| `engine/agentplay.py`, `handrun.py` | guarded play loops |
| AIMamba gateway | background command executor with approvals, `127.0.0.1:8787`; `adb` is NOT on its allowlist |
| `sqlite3.exe` | reads the gateway database (next to `adb.exe`) |
| `rea`, `ai-memory` MCP servers | reverse engineering; the notes store |
| Skills | `phone-adb` (phone rules), `rogue-defender` (see and advise) |

## 6. What is done, what is open

Done: the clone builds and runs; the loader loads; the hook patches the real Elite
panel; five faces are shown; the pick applies one card; the Play build and the
owner's save are back. The Elite question is closed: a face-down card has no
identity in the client before the tap.

Open, in value order:

1. **A live account with a mod (guest proof pending).** The Play signature and the
   patch cannot coexist in one APK without root, but the 2026-12-11 audit found a
   save-file Lua sink: `ClientExtSaveData.initSourceData` reads
   `<persistentDataPath>/<firebaseId>.bin`, decodes it and calls `loadstring`. The
   folder is adb-writable. The codec is unsolved and a live write needs the owner's
   explicit yes. Route and fences: `handoff/HANDOFF-2026-12-11-LIVE-ROUTE.md`.
   `docs/account-gate-2026-12-11.md` is superseded on this point.
2. **The per-card weight term.** Not in the eight module dumps. Options: dump more
   modules, read the native side, or accept the measured table.
3. **The stack cap (2 vs 3).** About 22 runs, about 4.5 hours of play.
4. **A tighter draw curve.** 129 hands give about +-5 points.

## 7. Traps that cost real time

1. `adb install` without `-i com.android.vending` exits at 0.4 s.
2. Never mix a Play split with a signed split: `signatures are inconsistent`.
3. Host-compiled LuaJIT bytecode is rejected at every size. Use plain source,
   padded to the record size.
4. The non-ASCII zip folder name must keep its original bytes, or the game sticks
   on `Updating`.
5. A dropped wireless link kills the hidden display and the game. Use USB for a
   long run.
6. A black frame after a long idle means a dead display. Make a fresh one.
7. `mResumedActivity` prints nothing on Android 17. Use `topResumedActivity`.
8. `screencap -d 0` is invalid and still exits 0. Validate the PNG.
9. Overlay display = visible floating window. Banned.
10. Two cards share the name `Field Amplification` (501 and 1123). Join by `id`.

More, in `handoff/HANDOFF-STATE.md` §7.

## 8. Fences (owner's rules, still in force)

- Do not tap any ad button. Not on any panel, not on any display.
- No root, no Frida, no Play Integrity spoof, no signature patch of the Play build.
- A repack with a new key is allowed. The clone is a guest build and says so.
- No commit, no push, unless the owner asks.
- Temp files outside the repo, deleted after use.
- Do not leave the guest build on the phone. Always run `restore_play.sh`.

## 9. Resume sequence

```bash
S='adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp'
export MSYS2_ARG_CONV_EXCL='*'
cd wootdefender123

adb -s "$S" get-state
py -3 mod/flip-all/run_test.py                 # 16 PASS
bash mod/flip-all/install_guest.sh             # clone + loader
# start a hidden display (section 2B), start the game there, rerun install_guest.sh
py -3 mod/flip-all/autoplay.py --display N --sf <sf-id>
adb -s "$S" shell cat /sdcard/Android/data/com.cyberjoy.x3/files/reveal.log
bash mod/flip-all/restore_play.sh
```

Then confirm the restore: `installerPackageName=com.android.vending`, `AuthGoogle
succeed`, `loadFromStore succeed: 4`.
