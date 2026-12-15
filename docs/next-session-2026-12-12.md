# Next session plan (2026-12-12)

Written after the last phone round. The phone is off duty; this note says what to do
next, in order, and what never to repeat.

## 0. Phone state at close

Measured with `dumpsys` at close, no tap and no start:

| Item | Value |
|---|---|
| Build on the phone | Play 8.2.0 (129), `installerPackageName=com.android.vending` |
| Account | owner's Google save loaded (`loadFromStore succeed: 4`) |
| Game process | not running |
| Battery | 83%, 32.8 C |
| AP (CPU) | 36.2 C |
| Skin | 33.8 C |
| Thermal status | 0 (none) |

The phone was left clean. Do not start a run until the owner says the phone is cool.

**Heat rule, for every session:** ask before a run longer than 20 minutes; read
`dumpsys battery | grep -i temperature` before and after; stop at 40.0 C; never charge
while the game runs; force-stop the game and lock the screen at the end; if it feels
warm, stop.

## 1. Session order

1. **Offline: kill the save codec.** This is the one task that unlocks a live-account
   mod, and it needs no phone. `handoff/HANDOFF-2026-12-11-LIVE-ROUTE.md` §1 gives the
   route: extract the `lc.lua` record, load it in the host LuaJIT (`D:/cache/tmp/ljvenv`),
   call `decodeString` on `live_save_clean.bin`, then prove the round trip byte for byte.
   Acceptance is written in that file. Do this first.
2. **Offline: rebuild proof of the build chain.** Run the packet §3 recipe end to end
   with the new `--manifest extract/lua/manifest-820.json`. The pinned artifact holds
   **one** loader copy; a fresh inject must print **two**. Record both hashes. No phone.
3. **Phone, short (about 15 min): guest save-file proof.** Only after step 1 and the
   owner's yes. Install the clone (`ALLOW_UNINSTALL=1`), start it on a hidden display,
   push a marker `<guest_uid>.bin`, restart, and check `reveal.log`. Stop after the
   marker line, then `VDISPLAY=N bash mod/flip-all/restore_play.sh`.
4. **Owner decision, not an agent decision:** the live push. Leave it a documented
   proof if the owner does not say yes in clear words.
5. **Phone, long (only if asked): the cap test.** About 22 runs, about 4.5 hours. Split
   it into two sessions of at most 2 hours with a 30 minute cool-down, and stop at 40 C.
   The value is one number: cap 2 versus cap 3 or more.

## 2. Test commands, current form

```bash
# no phone
py -3 mod/flip-all/run_test.py            # 16 PASS
py -3 engine/test_score.py                # all assertions passed
py -3 engine/test_agentplay.py           # all assertions passed

# guest install, drops local app data, needs ALLOW_UNINSTALL=1
ALLOW_UNINSTALL=1 bash mod/flip-all/install_guest.sh
# after the first start, push only (a full rerun would uninstall again)
PUSH_ONLY=1 bash mod/flip-all/install_guest.sh

# restore, hidden display only; no display-0 start and no display-0 HOME
VDISPLAY=N bash mod/flip-all/restore_play.sh

# checks
unzip -p local-only/rebuild/signed/signed_split_UnityDataAssetPack.apk \
  assets/android/script/script.ab | grep -c "loader start"     # pinned: 1, fresh: 2
wc -c mod/flip-all/patch.lua                                   # 3,952
```

`restore_play.sh` and `install_guest.sh` now refuse the unsafe defaults: no uninstall
without `ALLOW_UNINSTALL=1`, no start or key on display 0, and a signature gate before
the owner's app is removed.

## 3. What changed in this review (scrub log)

**Code**

| File | Change |
|---|---|
| `recon/inject_loader.py` | `--manifest` is now required; refuses a manifest whose records fall outside the payload. The old default was the 8.1.1 table and would corrupt an 8.2.0 payload while printing `ok` |
| `mod/flip-all/install_guest.sh` | signature gate, `ALLOW_UNINSTALL` gate, `PUSH_ONLY=1` mode, restore hint when an install fails |
| `mod/flip-all/restore_play.sh` | never starts the game or sends HOME on display 0; with no `VDISPLAY` it only installs |
| `engine/handrun.py` | refuses display 0 (`A.check_display`) |
| `recon/make_review_pack.py` | repo root from the file, APK from `local-only/rebuild/apk`, child Python from `sys.executable`; no `D:\wootdefender123` or `D:\rogue-advisor` |
| `recon/fitcap.py` | cap spread now covers caps 2-5 only (1.08 points, not 24.9); the verdict text is computed |
| `recon/drawtiers.py` | removed the false "2 draws + 1 final card" model line |
| `.gitignore` | keys, `*.log`, `*.mp4` added |

**Docs:** loader count corrected to the measured 1; build recipe takes the 8.2.0
manifest; `PUSH_ONLY` / `VDISPLAY` / `ALLOW_UNINSTALL` in every run book; stats fixes
(11 early and 2 late hands, hand 8 is the 77.8% hand, card-level Fisher p, 33 runs for one
level, LV.10-11 not LV.9-11); README/REPORT repack wording now matches the owner's
decision; `HANDOFF.md` marked history only; the account gate marked superseded by the
save-file sink; owner name and UID replaced with `<owner>` / `<uid>`; missing screenshot
path fixed.

**Files moved out of the repo (not deleted):** 62 one-off `recon/_*.py` probes and
`engine/_check_pool.py` are in `D:/cache/tmp/quarantine-20261212/`. `__pycache__` is
removed. `captures/ocr3.log` is stale and from another project; it is still tracked, so
delete it in the next commit or keep it as history.

**New tracked data:** `extract/lua/manifest-820.json` (490 KB of text) so the rebuild
recipe works in a fresh clone. The old copy lived in `local-only/` and was gitignored.

## 4. Open items, in value order

1. **The save codec.** Blocks the live-account route. Offline.
2. **The per-card weight term.** Not in the 26 dumps. Options: dump more modules, read
   the native side, or accept the measured table.
3. **The stack cap (2 versus 3).** About 4.5 hours of play. Wants a cool phone.
4. **A tighter draw curve.** 129 hands for +-5 points. Do it only after the pool term,
   because hand count cannot name a rule.
5. **`kb/upgrades-8.2.0.json` versus `kb/upgrades.json`.** Both hold 264 cards but 62
   differ in `ops`; every script reads `upgrades.json`. Declare one canonical before the
   next KB change, or the two will drift.

## 5. Do not

- Do not tap any ad button, on any panel, on any display.
- Do not send `input` or `am start` to display 0.
- Do not edit the Play-signed build. A new-key clone is allowed.
- Do not run `install_guest.sh` without `ALLOW_UNINSTALL=1`; it removes local data.
- Do not leave the guest build on the phone.
- Do not start a long run on a warm phone or while it charges.
- Do not push to the live save folder without the owner's explicit yes.
- Do not commit `local-only/`, keys, logs or the quarantine folder.
