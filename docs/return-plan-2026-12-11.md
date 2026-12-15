# Return plan — commit and test (2026-12-11)

Written while the owner was away. Nothing is committed. The phone has the Play build.

## 1. Where the work stands

| item | state | evidence |
|---|---|---|
| Loader in the `hotfix` slot | **proven** | `reveal.log`: `loader start`, `patch bytes N`, `run=true nil` |
| Patch hook installs | **proven** | `openPanel wrapped` in the log on a guest start |
| Panel instance patched | **proven live** | `panel seen BattleChoiceTurnTablePanel widgets=5 patch=yes` |
| Five cards **face up** | **seen** | `local-only/agent-play/20261211/elite_faceup.png`; log `open five ok=true nil` |
| Play build restored | **proven** | `installerPackageName=com.android.vending` |
| Owner's Google save | **loaded** | `AuthGoogle succeed: <owner>`, `loadFromStore succeed: 4` |
| Engine tests | **pass** | `py -3 engine/test_score.py`, `engine/test_agentplay.py` |

The live run before this plan used the old `requireLua` hook, which never saw the panel.
The code now hooks `UIManager.openPanel`; that path met the real panel on 2026-12-11 and
drew five faces.

## 0. Return sequence (done)

| step | state | what |
|---|---|---|
| R0 | **done** | The Play restore signed in with Google: `AuthGoogle succeed: <owner>`, `loadFromStore succeed: 4`. |
| R1 | **done** | All gates and T0 pass (16 checks). |
| R2 | **done** | T2 ran on private display 26. Five faces up in `local-only/agent-play/20261211/elite_faceup.png`; no tap sent. |
| R3 | **next** | Commit the four groups in §3. |
| R4 | **done** | The Play build is installed; `installerPackageName=com.android.vending`. The app is stopped, so the owner can open it. |

## 2. What changed since the last report

- `mod/flip-all/` is new: the patch, the loader, the headless test, the install/restore
  scripts and the play loop are now in tracked files, not in temp folders.
- `patch.lua` is 3,952 bytes (was 2,240). New: every panel logs a `panel seen` line with
  its id, the five back icons are hidden as the game's own `showAllCards` does, the five are
  re-drawn after `showAllCards`, the pick is cleared after it applies, and a missing `P`
  no longer breaks a tap. 16/16 headless checks pass. The live frame is
  `local-only/agent-play/20261211/elite_faceup.png`.
- **Fixed a build trap:** `local-only/rebuild/signed/signed_split_UnityDataAssetPack.apk`
  was the 08:49 build **without** the loader. It now holds the 09:44 loader build
  (sha256 `5581c26d...`). Without this, the next install would have booted with no loader.
  `signed/SHA256SUMS.txt` pins the five files; all five verify as `CN=flipall`.
- Docs updated: `docs/flip-all-2026-12-11.md` (Steps 3, 5, 6, 7) and
  `handoff/HANDOFF-STATE.md` (items 5 and 8).

## 3. Commit plan (when you say go)

Four commits, in this order. `local-only/` is gitignored, so no APK, screenshot or key
can enter the history, and `*.apk` is ignored too.

| # | add | message |
|---|---|---|
| 1 | `extract/ kb/ recon/ engine/ review/` | `Add the 8.2.0 dumps and refresh the extractors, KB and scoring` |
| 2 | `docs/ REVIEW.md REPORT.md README.md HANDOFF.md` | `Add the 8.2.0 research notes and review surfaces` |
| 3 | `mod/flip-all/` | `Add the flip-all mod, its headless test and run book` |
| 4 | `handoff/` | `Record the flip-all state and the return plan` |

Sizes to expect: 102 untracked entries and 20 modified files, 732 insertions and 243
deletions in tracked files. The 62 `recon/_*.py` probes moved to a quarantine folder outside
the repo on 2026-12-12, so the untracked count drops by 62 before commit. The largest new file is `kb/upgrades-8.2.0.json` at 1.3 MB;
the rest are text. Git prints CRLF warnings for `kb/cards.html` and `kb/upgrades.json`;
they are harmless.

Gates before commit 1:

```
py -3 engine/test_score.py        # all assertions passed
py -3 engine/test_agentplay.py    # all assertions passed
py -3 mod/flip-all/run_test.py    # ALL PASS
```

All three pass now. `git status` must show no `local-only/` and no `*.apk` after each add;
if one appears, stop: `.gitignore` was bypassed somewhere.

Check for stray files first: `git status --porcelain | grep -v '^??'` should show only
files you expect. `REVIEW.md` at the root is a different document from `docs/REVIEW.md`
(currency surfaces vs claim audit), so both stay.

## 4. Test plan, shortest first

### T0 — headless (about 2 seconds, no phone)

```
py -3 mod/flip-all/run_test.py
```

Pass: sixteen `PASS` lines and `ALL PASS`. If `lupa` is missing:
`py -3 -m pip install lupa` (or use the host venv `D:/cache/tmp/ljvenv/Scripts/python.exe`).

### T1 — device smoke (about 6 minutes, tells you the hook loads)

Display 0 belongs to the owner, so this tier never starts the game there.

```
ALLOW_UNINSTALL=1 bash mod/flip-all/install_guest.sh
# On a fresh install the push says "app storage is not there yet".
# Start the game once (T2 step 2), wait 20 s, then push only:
PUSH_ONLY=1 bash mod/flip-all/install_guest.sh
# make a private display (T2 step 2), start the game on it, wait 45 s, then:
adb shell cat /sdcard/Android/data/com.cyberjoy.x3/files/reveal.log
```

Pass: `openPanel wrapped` and `hook ready`. This proves the loader, the push and the wrap,
with no gameplay. It does **not** prove the cards. If you open the game yourself on the
owner's screen, the same two lines appear in the log; no start command is needed.

### T2 — the real proof (about 30 minutes, one Elite offer)

1. `ALLOW_UNINSTALL=1 bash mod/flip-all/install_guest.sh`. On a fresh install the push
   fails until the app has made its data folder: start the game once (step 3), wait 20 s,
   then `PUSH_ONLY=1 bash mod/flip-all/install_guest.sh` (the full script uninstalls first,
   so a second full run would delete the folder again).
2. Start a private display:

   ```
   D:/cache/tmp/scrcpy/scrcpy-win64-v5.0.1/scrcpy.exe -s <serial> \
     --new-display=1080x2316/420 --no-audio --no-control --no-window --record=D:/cache/tmp/vd3.mp4
   ```

   Read `New display ... (id=N)` from its output. Get the SF id with
   `adb shell dumpsys SurfaceFlinger --display-id | grep -i virtual | awk '{print $2}'`.
   If scrcpy is gone, download 5.0.1 to `D:/cache/tmp/scrcpy` again (do not add it to the repo).
3. `adb shell am start --display N -n com.cyberjoy.x3/com.unity3d.player.UnityPlayerActivity`
4. Get to the stage on that display (title, then the stage button). Battle taps only.
5. `py -3 mod/flip-all/autoplay.py --display N --sf <sf-id>`

   It taps card 1 (y=860, below a skill tooltip) on each level-up panel and **stops
   without a tap** at the first panel where `reveal.log` grows. The frame is
   `D:/cache/tmp/elite/panel_NN.png`.
6. Read the log: `panel seen BattleChoiceTurnTablePanel widgets=5 patch=yes`, then
   `panel patched ...` and `open five ok=true nil`. The id says whether the patch hit the
   Elite panel or something else.
7. Look at the frame: five faces up.
8. `VDISPLAY=N bash mod/flip-all/restore_play.sh`. With no `VDISPLAY` it only installs and
   never starts or keys display 0. If it says `AuthGuest`, tell the owner; the owner taps
   Google sign-in.

## 5. Kinks and the check that catches each one

| # | kink | early check | fix |
|---|---|---|---|
| 1 | Wrong asset pack (no loader) | `unzip -p local-only/rebuild/signed/signed_split_UnityDataAssetPack.apk assets/android/script/script.ab \| grep -c "loader start"` **must not print 0**. The pinned artifact prints **1**: record 134 at 916548 has the loader, record 903 at 6776268 is stock. `recon/inject_loader.py` writes both, so a fresh rebuild prints **2** | reinstall from `signed/`; hashes in `SHA256SUMS.txt` |
| 2 | Install fails `signatures are inconsistent` | all five must be `signed_*`; `apksigner verify --print-certs` shows `CN=flipall` | never mix a Play split with a signed split |
| 3 | `patch.lua` not on the phone | log line `patch bytes N`; N must equal `wc -c mod/flip-all/patch.lua` (3,952 now) | `adb push` with `MSYS2_ARG_CONV_EXCL='*'`; rerun `install_guest.sh` |
| 4 | Patch does not parse | log line `parse ...` | `run_test.py` first; it catches syntax errors in 2 s |
| 5 | `openPanel wrapped` missing | one line after start | UIManager loads late; the `requireLua` retry should catch it. If not, re-dump `UIManager.lua` (the game may have renamed it) |
| 6 | `panel patched` missing at an Elite panel | every panel now logs `panel seen <id> ... patch=no or patch=yes`; look for the Elite id | the guard is `p._rogueWidgets`; if the field is renamed, log the panel keys and widen the guard to the class name |
| 7 | Five drawn, still face down | `open five ok=true` but the frame shows backs | **fixed:** `updateUI` leaves `_imgIconBack` on top; hide it as `showAllCards` does. Proven by `elite_faceup.png` |
| 8 | Wrong card applied | tap slot 4, check `_rougeIds` | the pick may go straight through `selectRogueCard`; instrument it |
| 9 | Wireless ADB drops at level 13-18 | `adb devices` shows `offline` | **plug in USB** for T2; a drop kills the virtual display and the game |
| 10 | Display renders black, app frozen | `FreecessController: FZ ... reason: LEV` in logcat | keep the game in front on that display; never press HOME during the run; make a fresh display |
| 11 | Tap misses the card | screenshot first; slot 1 is (543,860) on 1080x2316, below the tooltip | pass `--tap x,y` |
| 12 | Play restore lands on a guest | `AuthGuest` vs `AuthGoogle` in logcat | one Google tap in the game's account screen; this restore signed in by itself |
| 13 | `adb install` without `-i` exits at 0.4 s | app dies right after start | always `install-multiple -i com.android.vending` |
| 14 | Screenshot command fails | `Display Id ... is not valid` | the SF id died with the display; make a new display and re-read the id |
| 15 | Panel log shows `table: 0x...` instead of a name | `panel seen table: ...` | the first arg is a class table; read `p.id` (fixed) |

## 6. Decision tree when T2 fails

- **No `panel patched`:** the wrap is alive (`openPanel wrapped`), so the guard is the
  suspect. Log `name` and the keys of the returned table, then widen the guard.
- **`panel patched` but backs only:** the draw works, the face flag does not. Compare the
  widget table fields in `extract/BattleChoiceTurnTablePanel.dump.txt` with what we call.
- **Faces up, pick wrong:** the tap path bypasses `randomCard`; hook `selectRogueCard`
  and log the argument. Do not change the pick order.
- **Panel opens twice:** `initUI` is called again; the `initUI` wrapper already handles it.
  If the five vanish, check that `showAllCards` runs after `reveal`.

## 7. Shortcut to weigh: the GM panel

The game ships `GMPanel` and `GMTools` (dumps in `extract/`), and `UIManager.openGM`
exists. A GM command may open the Elite panel without a full stage. It is **not**
used yet: a debug console may write to the server or trip a check on the guest account.
Read `extract/GMTools.lua-820.dump.txt` first and decide. If it works, one test drops from
30 minutes to about 3.

## 8. Do not

- Do not tap the ad button, on any panel.
- Do not install a mix of Play and signed splits.
- Do not leave the guest build on the phone; the owner's save is not on it.
- Do not commit `local-only/`, `*.apk`, the keystore password, or screenshots.
- Do not reuse the stale 08:49 asset pack; it has no loader.
