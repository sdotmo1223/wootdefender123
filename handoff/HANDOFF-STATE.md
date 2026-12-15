# Handoff 3 of 3: state, data, and next steps

## 1. Repo map

| path | content |
|---|---|
| `extract/` | 26 Lua module dumps (19 of them 8.2.0), `script.payload.bin`, `lua/manifest*.json`, `lua/index.json`, `en_us.*` |
| `kb/` | every JSON result of this cycle |
| `docs/` | every finding, one file per topic (see `HANDOFF-RESEARCH.md` §7) |
| `recon/` | the scripts (source of record; `HANDOFF-CODE.md` is a historical snapshot), plus `ljparse.py` (Lua parser) |
| `engine/` | phone harness: `agentplay.py`, `handrun.py`, `collect.py`, `live.py` |
| `mod/flip-all/` | the flip-all mod: `patch.lua`, `loader.lua`, headless test, install/restore scripts, play loop, README |
| `local-only/agent-play/` | phone frames, the private-display ledger, `panels/` |
| `handoff/` | the packet, the live-route note, and the three older handoff files |

`extract/` is 8.1.1-era except `BattleChoiceTurnTablePanel.dump.txt` (new, from the
installed 8.2.0 payload); the card table and economy are unchanged between 8.1.1 and 8.2.0
(`docs/VERSION-8.2.0.md`).

## 2. Data files and schemas

### `kb/draw-sample-2026-12-11.json` — the 56 hands

```
{"hands": [{"run": "run1", "hand": 1, "level": 2,
            "cards": [{"name": "Piercing Bullet", "new": false, "weight": 3,
                       "id": "card_104"}, ...]}, ...]}
```

* `hand` 1..10 = panel number in the run; `level` is the game level shown on the panel.
* `cards` is in panel order, slot 1 first.
* `weight` is the table weight, joined by name/id; the panel does not show it.
* Sample totals: 56 hands, 168 offers, 82 weight-3.

### `kb/drawtest-2026-12-11.json` — the live run

Same shape, plus `device`, `interruption`, `badge_observation`. 10 hands from `test1`.

### Result files

| file | content |
|---|---|
| `kb/finalcard-2026-12-11.json` | `_weaponLastCard` map, fallback branch, `n`, slot tables, p-values |
| `kb/rouge-join-2026-12-11.json` | join key proof, 9 card keys of 34, gate delta |
| `kb/unlock-2026-12-11.json` | level rule, 24 gate variants, two caps, MAEs |
| `kb/fitcap-2026-12-11.json` | cap 2 / 3 / weight fits |
| `kb/god-2026-12-11.json` | multiplier fit, observed curve from the sample |
| `kb/weaponpool-2026-12-11.json` | per-weapon pool test |
| `kb/elite-draw-2026-12-11.json` | Elite timing result |

### Docs that are the deliverables

* `docs/draw-table-2026-12-11.md` — built for the owner to read without the scripts.
* `docs/elite-draw-2026-12-11.md` — the Elite question, answered.

## 3. Commands and expected output

```
py -3 recon/drawtable.py      # rewrites docs/draw-table-2026-12-11.md
py -3 recon/weaponpool.py     # prints the three weapon-first models, MAE, verdict
py -3 recon/finalcard.py      # prints the 13 last cards, n, slot table, 0/56 repeats
py -3 recon/unlockfit.py      # prints gate variants and caps
py -3 recon/dumpmodule.py BattleChoiceTurnTablePanel.lua extract/BattleChoiceTurnTablePanel.dump.txt
```

All exit 0 on this repo. The generators read only `kb/` and `extract/`.

## 4. Phone facts (only if device work is resumed)

| item | value |
|---|---|
| device | `SM-S918U`, Android 17 (SDK 37), 1080x2316 |
| serial | `adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp` (wireless; `adb connect` state may drop) |
| game | `com.cyberjoy.x3` 8.2.0 (versionCode 129), activity `com.unity3d.player.UnityPlayerActivity` |
| scrcpy | 5.0.1 portable at `D:\cache\tmp\scrcpy\scrcpy-win64-v5.0.1\scrcpy.exe` (present). `--new-display=1080x2316/420 --no-audio --no-control --no-window --record=...`; ids seen 8, 26, 34, 35 — not stable. |
| private display | `docs/hidden-display-poc.md` has the full procedure. Stopping scrcpy kills the game process; progress is server-side. |
| guards | `engine/agentplay.py` refuses display 0 without `--yes-display0`, refuses stale preview coordinates (>20 s), refuses if the foreground window changed; `engine/handrun.py` taps only inside the three card rows, only after two still frames **and** a purple Level-Up banner, and stops when the game leaves the front. |
| known popups | "Auto-Patrol Gain", "First Purchase", "Recharge Gift": close with the X, never the button. |
| interruptions | an Elite Loot panel between hands stops `handrun` (no banner). Take the shown card with Confirm, never the ad. |

## 5. What is open, in order of value

1. **The per-card weight term** (the only real gap). The draw code uses the pool weights as
   they are; the term is not in the 8 dumps. Options: dump more modules, look in
   `global-metadata.dat`/native code for a level-scaled weight, or accept the measured
   table. No static lead remains in the dumped set.
2. **The cap value** (2 vs 3 vs weight). Needs the cap test: ~22 runs, ~4.5 h of play. It
   settles the cap only, not the term.
3. **Tighter curve.** 129 hands give +-5 points; 56 give +-10. Does not name cards.
4. **`randomDeathDraw` output shape.** It supplies `_drawIdxType` in the Elite panel and
   carries the 7500/2000/500 weights; its return value is a table, not a card.

The Elite question is **closed**: a face-down card has no identity in the client before
the tap, so no test and no tool in the agreed scope can name it.

5. **Flip all five, then pick one.** **Done and seen on the phone (2026-12-11).** Route A:
   patch the Lua payload and repack. The re-signed build boots and plays as a **guest**
   account. Host-compiled bytecode is rejected (`cannot load malformed bytecode`) at every
   size; plain Lua source padded with spaces is accepted. The `hotfix.lua` slot holds a
   loader that reads `Android/data/com.cyberjoy.x3/files/patch.lua` and runs it.
   `patch.lua` wraps `UIManager.openPanel` (which creates the panel and calls `initUI`
   before returning) and patches the returned instance. The live log on a private display:
   `panel seen BattleChoiceTurnTablePanel widgets=5 patch=yes`, then `panel patched ...`
   and `open five ok=true nil`. The proof frame is
   `local-only/agent-play/20261211/elite_faceup.png`: five faces up, no tap. The first hit
   still showed backs because `updateUI` leaves `_imgIconBack` on top; the fix hides it as
   the game's own `showAllCards` does. Every panel now logs a `panel seen` line with its id;
   19 normal panels were named before the Elite hit, so a miss is never silent. The Play
   build is back (`installerPackageName` = `com.android.vending`) and signed in with Google
   (`AuthGoogle succeed: <owner>`, `loadFromStore succeed: 4`). The mod lives in
   `mod/flip-all/`; the patch is 3,952 bytes and passes 16/16 headless checks.
   `docs/return-plan-2026-12-11.md` has the commit plan. Details:
   `docs/flip-all-2026-12-11.md`.

## 6. Scope fences (owner's rules, still in force)

* No ad-reward bypass; the ad button is never tapped by the agent.
* Repack and a new signature are **allowed** for the flip-all mod (owner decision,
  2026-12-11). Root and Frida are not needed for it and are not in use.
* Do not spoof Play Integrity or hide a modified client from the server.
* Files only unless the owner asks for the phone.
* Temp files outside the repo (`D:/cache/tmp`, `/tmp`), deleted after use.
* No commit or push unless asked.

A runtime read of the live card is possible in principle (hook on `randomCard`), but it is
outside these fences and arrives after the choice, so it does not answer the Elite
question.

## 7. Traps that cost time — do not repeat

* **Two cards share the name `Field Amplification`** (501, Distortion Field, weight 3;
  1123, Traction Field, weight 1). Always join sample cards by `id`, not by `name`.
* **The panel shows no weight.** The star badge is not the table weight (a weight-2 and a
  weight-3 card both showed one badge star). Weight comes from `kb/upgrades.json` by id.
* **Native Python on this machine maps `/tmp` to `C:/tmp`.** Write JSON into `kb/`, not
  `/tmp`, or use `D:/cache/tmp`.
* **`where scrcpy` finds nothing.** Download a portable build to a temp folder, then delete
  it. Do not add it to the repo.
* **The slot order on a level-up panel is shuffled.** Slot tables are evidence, not rules.
* **`_weaponLastCard` keys are the card's `type` + 1** (key 1 nil); the caller's key is a
  different numbering and is not decoded.
* **`randomFinalCards` is a fallback**, not an extra card; the pool has 55-110 cards, so it
  never fires.
* **The repo's `extract/` is 8.1.1; the phone runs 8.2.0.** The installed `script.ab` is
  5,398,164 bytes / 11,529,524 payload / 88 blocks against 5,329,477 / 11,388,528 / 87.
  Patch against the installed bundle, pulled to `local-only/rebuild/script-8.2.0.*`.
  `recon/unityfs_write.py` was run on both, and the elite module dump has the same sha256.
* **`zipalign` in build-tools 34 has no `-P` flag.** Use `zipalign -f -p 4`.

## 8. Flip-all build artifacts (2026-12-11, installed and restored)

| path | content |
|---|---|
| `local-only/rebuild/apk/` | the five splits pulled from the phone (base, config, asset packs) |
| `local-only/rebuild/script-8.2.0.ab` | the installed bundle, extracted |
| `local-only/rebuild/script-8.2.0.payload.bin` | its payload, 11,529,524 bytes |
| `local-only/rebuild/script-8.2.0-plain.ab` | rebuilt with uncompressed blocks, payload identical |
| `local-only/rebuild/patched/split_UnityDataAssetPack.apk` | split with the new `script.ab` |
| `local-only/rebuild/signed/signed_*.apk` | five splits, re-signed with `CN=flipall` (v1+v2+v3) |
| `local-only/rebuild/flip.jks` | throwaway signing key (password not in the repo) |

Install works and the game boots. What was learned in that first install:

* `adb install` with no installer name makes the client exit after 0.4 s; use
  `install-multiple -i com.android.vending`.
* `recon/apkpatch.py` must keep the original zip name bytes. Python re-encoded the
  Chinese folder name (`a_抽卡界面特效`), and the game's jar lookup then failed on
  `box_a.ab`; the screen stayed on `Updating`. The fix is in the file and in
  `docs/flip-all-2026-12-11.md`.
* A re-signed build cannot use Google sign-in (OAuth SHA-1 mismatch). The game falls back
  to a guest account, so the owner's own progress does not load on it. The account and the
  mod cannot both exist on this phone without root. Details: `docs/account-gate-2026-12-11.md`.
* `signed/signed_split_UnityDataAssetPack.apk` was the 08:49 build **without** the loader.
  It was replaced by the 09:44 loader build (sha256 `5581c26d...`); `signed/SHA256SUMS.txt`
  pins the five install files, and all five verify as `CN=flipall`. Check with
  `unzip -p ... signed_split_UnityDataAssetPack.apk assets/android/script/script.ab | grep -c "loader start"` (must be 1;
  verified 2026-12-12: record 134 at byte 916548 holds the loader, record 903 at 6776268 is stock. `recon/inject_loader.py` writes both, so a fresh rebuild prints 2).
* The Play build is on the phone again, and the last restore signed in with Google:
  `AuthGoogle succeed: <owner> (<uid>)` (live values in the log file) and
  `loadFromStore succeed: 4`. The save is loaded. Evidence:
  `local-only/agent-play/20261211/play_restore_20261211.log`.
* `openPanel` takes a panel **class table**, not a name string. A log that prints the raw
  argument shows `table: 0x...`; read `p.id` for a name (the patch does this now).
