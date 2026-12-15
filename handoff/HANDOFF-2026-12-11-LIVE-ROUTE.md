# HANDOFF — Rogue Defender live-route (2026-12-11, compiled from both tracks)

Two sessions merged: the flip-all/guest-clone track (this repo) and the no-root audit track
(D:\rogue-advisor). The audit BROKE the account-gate's "no fourth route" conclusion. One task
stands between here and a live-account mod. Read all; then run RESUME.

## 0. WHAT CHANGED SINCE THE FLIP-ALL HANDOFF
- `docs/account-gate-2026-12-11.md` §3 listed four Lua sinks, all unreachable — it MISSED a fifth:
  **`ClientExtSaveData.initSourceData` reads `<persistentDataPath>/<C._firebaseId>.bin` at login,
  `decodeString`s it, then `loadstring` + CALL.** Verified at bytecode level on the LIVE 8.2.0(129)
  payload (identical module set; `libil2cpp.so`/metadata byte-identical 8.1.1==8.2.0, sha256
  c4c2a38a…/48ee7987…). The file EXISTS on the live install, game-written, and its directory
  `/storage/emulated/0/Android/data/com.cyberjoy.x3/files/` is **direct adb-writable** (no root,
  no backup dance — WRITE/RM proven).
- Evidence chain: D:\rogue-advisor\docs\noroot-verdict.md (Q5 + Overall),
  rea1-loader-channels.md (+ instruction-level closure), rea2-account-integrity.md §9.
- SINK SNAPSHOT (real input data): D:\rogue-advisor\extract\live_save_clean.bin — 25,344 B,
  pulled via `adb pull` (pure alphabet-char stream). The earlier 50,694-B copy was a **PowerShell
  `>` UTF-16 re-encode artifact** — not a C# blob; do not chase that ghost again.
- Other audit closures (dead ends, don't re-explore): csvStr is `""` at runtime (instruction-proven:
  .cctor `str x1,[x0,#0x38]!`, sole writer set_csvStr, zero callers); EnableLuaDirectoryLoad is
  compile-time false; LHBundleUpdater is dead as a local channel (CheckMD5 = always-true stub AND
  the download reader is never constructed — bundle-only loader); openGM/GMPanel/BInL unreachable
  (Win32 dialogs only); VIEW deep-link inert (no filter on the activity, no C# consumer);
  GetUDID = ANDROID_ID → identical across builds (uid-spoof never loads the live store — the
  store keys on the Firebase auth uid: SaveToStore(_firebaseId)).
- CORRECTION to this repo's §2: `overlay_display_devices` is BANNED (visible floating window,
  owner-rejected). scrcpy `--new-display` (hidden-display-poc) is the only sanctioned driving
  path. (One audit probe today used the banned method — its file-observation results stand,
  but never repeat it.)

## 1. THE ONE REMAINING TASK — kill the codec
The sink content is `encodeString(saveTableSource)` from lc.lua (proto #69 children, firstline
779=encode / 794=decode; nested children 783/788/795/799). It is an OBFUSCATED custom encoding:
- NOT naive base64 — five straight-line models failed on the real bytes.
- Known fragments (disassembled, in D:\rogue-advisor\docs\lc69-children.txt + recon\codec_dump_full.py
  + codec820*.py dumps): module constants include alphabet
  `0123456789+/AaBbCcDdEeFfGgHhIiJjKkLlMmNnOoPpQqRrSsTtUuVvWwXxYyZz` (kgc[5]) and a power table
  `{1,2,4,8,16,32,64,128,256}` (kgc[4]); encode pads input with SPACES to len%3 (table
  {2:'',3:'  ',4:' '}); per-char maps to a bit/digit string ('0'/'1' via the power table, both
  MSB-down 8-step and 6-step loops present); groups are re-looked-up via `find` + `char`/`sub`
  on the alphabet with a `+1`. Decode mirrors with find→position→bit-extract.
- ROUTE 1 (preferred — run the ORIGINAL, zero reimplementation risk): the payload record IS
  standard LuaJIT 2.1 BCDUMP. Extract the full `lc.lua` record from
  D:\rogue-advisor\extract\ab820\script.payload.bin (ljscan record walk, name=='lc.lua',
  blob_off/size) and load it in the existing host-LuaJIT venv:
  `D:\cache\tmp\ljvenv\Scripts\python.exe` + lupa → `loads(dump)()`.
  The module top needs stubs (string/bit are native; json/UnityEngine/C/lc self-refs may need
  a metatable-stub environment — try `_G` sandbox with permissive __index). If it loads, call
  `lc.decodeString(bytes)` directly.
- ROUTE 2 (fallback): byte-exact Python reimplementation. Resolve the children's upvalue chains
  (child dict `uv:[...]` slots → parent kgc) with ljparse; the acceptance test below is the judge.
- ACCEPTANCE (hard): decode(live_save_clean.bin) yields serialized Lua with dense `["key"]=` /
  `{` `}` / `main` / `props` markers; AND re-encoding the decoded text reproduces the 25,344-byte
  file byte-for-byte (or a documented exact difference, e.g. trailing padding).

## 2. PROOF CHAIN AFTER THE CODEC — clone first, then the owner's call
1. GUEST PROOF (safe, this repo's proven bench): reinstall the clone (`bash
   mod/flip-all/install_guest.sh`; splits at local-only/rebuild/signed/, install ALWAYS with
   `install-multiple -i com.android.vending`), start on a scrcpy hidden display, capture the
   GUEST uid from logcat (`AuthGuest succeed: <uid>`), then push crafted
   `<guest_uid>.bin` = encodeString( original-table-source + injected statements BEFORE the final
   return ) into /sdcard/Android/data/com.cyberjoy.x3/files/. The injected statements may be a
   MINIMAL marker (append to reveal.log via the game's own io) — do not burn the full patch yet.
   Restart the game on the hidden display; proof = marker appears (login chain runs
   io.open→decodeString→loadstring→execute). Note: today's live-build observation showed login
   does NOT rewrite the .bin — writes flush at in-game save points, and the READ-gate
   (init_source_data flag / SaveDataChoosePanel local-vs-remote) is not yet proven at login; if
   the marker doesn't fire, trace checkUseSaveData branch selection first (ClientExtSaveData.lua
   proto #7/#8 per REA-2 §9.9 labels).
2. LIVE DECISION (owner only, after 1 passes): same file for the LIVE uid (<uid>; the real
   value is in the pulled save file name and the logcat line).
   Residual risk: it is the live account's local save cache; bad-shape content degrades to
   create_save/remote (remote is authoritative, loadFromStore), but loadable-wrong content can
   propagate. Owner accepts explicitly or the route stays a documented proof.
3. THE PAYLOAD ITSELF: mod/flip-all/patch.lua (16/16 run_test.py) is done — its UIManager.openPanel
   wrap + randomCardsInPool(5,1,true) + selectRogueCard/recordEliteDrawCard apply can ride verbatim
   inside the crafted .bin once step 1 proves execution. No APK change needed for the live path.

## 3. BENCH FACTS (both tracks merged)
| Item | Value |
|---|---|
| Phone | SM-S918U, Android 17, 1080x2316, serial `adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp` |
| Live build | 8.2.0(129), installer com.android.vending, account <owner> (<uid>), restore-verified (AuthGoogle succeed, loadFromStore succeed: 4) |
| Clone | five splits signed with ONE key (flip.jks — password not recorded; a rebuild signs all five with a new flip2.jks), loader in hotfix records reads /sdcard/.../files/patch.lua (3,952 B today), log /sdcard/.../files/reveal.log |
| Hidden display | scrcpy 5.0.1 `--new-display=1080x2316/420 --no-audio --no-control --no-window --record=…`; id from log; SF64 from `dumpsys SurfaceFlinger --display-id`; screencap -d via Python stdout=open(f,'wb') (NEVER PS `>`); teardown keyevent 3 on the vdisplay then kill scrcpy then force-stop |
| Audit tree | D:\rogue-advisor (docs\noroot-verdict.md = the verdict; extract\ab820 = live payload; extract\live_save_clean.bin; recon\rz.py = rizin raw-mode helper; rizin 0.9.1 @ D:\tools\rizin; REA MCP healthy: ghidra(PE)+jadx+rizin; big ELF needs -n) |
| KB/engine | kb/upgrades.json 264 cards (generated), pool.py, art.py, live.py/collect.py/label.py, verify.py — read-only advisor unchanged |
| adb traps | `exec-out`+PS `>` = UTF-16 corruption (this one cost a session); install needs `-i com.android.vending` (0.4-s exit otherwise); never mix signed/Play splits; wireless drop kills vdisplay+game (USB for long runs); topResumedActivity not mResumedActivity; validate PNGs by content |

## 4. FENCES (unchanged, both owners' rules)
No ad-button taps, anywhere, ever. No root/Frida/Integrity-spoof/Play-build-signature edits. Repack
for GUEST is allowed. No commit/push unless asked. Never leave the guest build installed — restore_play.sh.
Never touch display 0 with input/am. Do not push to the LIVE files dir before the owner's explicit yes.
Disk: C: ~2.5 GB free — everything stays on D:/repo trees; apk820/ 439 MB + ab820/ 16 MB are resident,
evictable on request. Ask before any new >50 MB install.

## 5. RESUME SEQUENCE
```
cd C:\Users\sdotm\.config\freebuff-desktop\local-projects\90d975c3-6b3e-46a2-9218-30b994945873\wootdefender123
S='adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp'
adb -s "$S" get-state                    # if absent: skills/phone-adb references/wireless-connect.md
py -3 mod/flip-all/run_test.py           # expect 16 PASS (sanity: venv + patch intact)
# --- TASK 1 (no phone needed): codec ---
# extract lc.lua record from D:\rogue-advisor\extract\ab820\script.payload.bin
# (ljscan walk), loads() in D:\cache\tmp\ljvenv lupa, stub module deps, call decodeString
# on D:\rogue-advisor\extract\live_save_clean.bin -> expect serialized Lua; then round-trip check
# --- TASK 2 (guest bench): craft <guest-uid>.bin, install_guest.sh, hidden display, push, verify marker in reveal.log ---
# --- TASK 3: report + ask owner about the live push; either way restore_play.sh + verify AuthGoogle ---
```
Deliverable: codec proven (decode+round-trip of the real file), guest execution proven (marker),
live decision documented with risk — then noroot-verdict.md's "no tested route" line can finally
flip to a tested one, or the codec's failure becomes the definitive proof of closure.
