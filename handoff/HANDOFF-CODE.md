# Handoff 1 of 3: all the code

This file holds the full source of every script that the other two handoff files
name, and of every local module those scripts import. It holds 44 files,
8,889 lines of Python. No included file imports a file that is not here.

**Read order for a new agent**

1. `docs/elite-draw-2026-12-11.md`, `docs/draw-table-2026-12-11.md` and
   `docs/flip-all-2026-12-11.md` — the three answers.
2. `handoff/HANDOFF-RESEARCH.md` — every finding, with numbers and what is closed.
3. `handoff/HANDOFF-STATE.md` — data files, schemas, limits, next steps.

## Environment

| item | value |
|---|---|
| shell | Git Bash on Windows |
| python | `py -3` (3.15). Native Python maps `/tmp` to `C:/tmp`, so write JSON into `kb/`. |
| repo root | the folder that holds `extract/`, `kb/`, `docs/`, `recon/`, `engine/` |
| phone | `SM-S918U`, serial `adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp`, game `com.cyberjoy.x3` 8.2.0 (129) |
| scrcpy | not installed; a portable 5.0.1 was used, then deleted |
| Lua payload | `extract/script.payload.bin`; reader `recon/ljparse.py`; bundle reader/writer `recon/unityfs.py` / `recon/unityfs_write.py`; APK entry swap `recon/apkpatch.py` |
| third-party packages | none. Standard library only; the phone tools call `adb` and `ffmpeg` as programs. |

## Run order

```
py -3 recon/dumpmodule.py BattleChoiceTurnTablePanel.lua extract/BattleChoiceTurnTablePanel.dump.txt
py -3 recon/finalcard.py   --json kb/finalcard-2026-12-11.json
py -3 recon/rougejoin.py   --json kb/rouge-join-2026-12-11.json
py -3 recon/unlockfit.py   --json kb/unlock-2026-12-11.json
py -3 recon/fitcap.py      --json kb/fitcap-2026-12-11.json
py -3 recon/drawtiers.py
py -3 recon/newbiedrop.py
py -3 recon/godfit.py      --json kb/god-2026-12-11.json
py -3 recon/weaponpool.py  --json kb/weaponpool-2026-12-11.json
py -3 recon/drawtable.py
py -3 recon/mixbyhand.py
py -3 recon/power.py
py -3 recon/poolcheck.py
py -3 recon/unityfs_write.py extract/script.ab -o local-only/rebuild/script.ab
py -3 recon/apkpatch.py in.apk assets/android/script/script.ab new.ab -o out.apk
py -3 engine/agentplay.py doctor
py -3 engine/handrun.py --display N --out local-only/agent-play/panels/run1 --row 0
```

## Dependency map (local imports only)

| file | imports |
|---|---|
| `engine/agentplay.py` | `collect`, `live` |
| `engine/art.py` | `catalog`, `live` |
| `engine/catalog.py` | `kb`, `score` |
| `engine/collect.py` | `live` |
| `engine/handrun.py` | `agentplay`, `collect` |
| `engine/kb.py` | `score` |
| `engine/live.py` | `art`, `catalog`, `pool`, `score` |
| `engine/pool.py` | `catalog`, `live` |
| `engine/score.py` | — |
| `engine/test_agentplay.py` | `agentplay` |
| `engine/test_score.py` | `kb`, `score` |
| `engine/weaponpaths.py` | `catalog` |
| `engine/weaponrank.py` | `catalog`, `score` |
| `recon/_crack.py` | — |
| `recon/apkpatch.py` | — |
| `recon/cardextract.py` | `ljparse` |
| `recon/drawconfig.py` | `cardextract`, `ljparse` |
| `recon/drawtable.py` | — |
| `recon/drawtiers.py` | — |
| `recon/dumpmodule.py` | `ljparse` |
| `recon/emit_kb.py` | `cardextract`, `enums`, `kbextract`, `l10n` |
| `recon/enums.py` | `cardextract`, `kbextract` |
| `recon/finalcard.py` | `ljparse` |
| `recon/fitcap.py` | — |
| `recon/godfit.py` | — |
| `recon/handsample.py` | — |
| `recon/handsheet.py` | — |
| `recon/kbextract.py` | `cardextract`, `ljparse` |
| `recon/l10n.py` | `cardextract`, `unityfs` |
| `recon/ljparse.py` | — |
| `recon/ljscan.py` | — |
| `recon/make_review_pack.py` | — |
| `recon/mixbyhand.py` | — |
| `recon/newbiedrop.py` | `drawconfig` |
| `recon/nextrun.py` | `agentplay` |
| `recon/poolcheck.py` | — |
| `recon/poolexp.py` | — |
| `recon/power.py` | — |
| `recon/refproof.py` | `cardextract`, `kbextract`, `ljparse` |
| `recon/rougejoin.py` | `ljparse` |
| `recon/unityfs.py` | — |
| `recon/unityfs_write.py` | `unityfs` |
| `recon/unlockfit.py` | `ljparse` |
| `recon/weaponpool.py` | — |

## Inventory of every .py file in the repo

All 117 scripts are listed. `INCLUDED` means the source is in this document.
`NOT INCLUDED` means it is left out, and the note says why: a one-off probe from an
earlier session, an extraction step whose output is committed in `extract/` or `kb/`,
or a test. No included file imports a file marked NOT INCLUDED.

| file | lines | status | note |
|---|---|---|---|
| `engine/_check_pool.py` | 45 | NOT INCLUDED | One-off: are all offers observed in the 25-minute run eligible under the model? |
| `engine/agentplay.py` | 511 | **INCLUDED** | Agent eyes and hands for the phone: capture, preview, settle, tap, swipe |
| `engine/art.py` | 251 | **INCLUDED** | Orb art matcher: identify a revealed Elite Loot card before you Confirm |
| `engine/catalog.py` | 200 | **INCLUDED** | Card catalog + hand advisor |
| `engine/collect.py` | 151 | **INCLUDED** | Collect stills from the phone while the owner plays |
| `engine/handrun.py` | 171 | **INCLUDED** | Watch one battle on a private display and record every level-up hand |
| `engine/kb.py` | 120 | **INCLUDED** | Load kb/upgrades.json and turn rows into model objects |
| `engine/label.py` | 185 | NOT INCLUDED | Attach confirmed card identities to captured frames — the corpus index |
| `engine/live.py` | 320 | **INCLUDED** | Live card-pick advisor: read the screen, rank the hand, keep the evidence |
| `engine/panels.py` | 79 | NOT INCLUDED | Summarise what the collector caught: cluster panel frames into distinct screens |
| `engine/pool.py` | 152 | **INCLUDED** | Weighted candidate prior for a blind offer, from the decoded draw model |
| `engine/score.py` | 267 | **INCLUDED** | Advisor scoring model |
| `engine/test_agentplay.py` | 235 | **INCLUDED** | Offline checks for engine/agentplay.py |
| `engine/test_score.py` | 211 | **INCLUDED** | Assertions for the scoring model |
| `engine/verify.py` | 200 | NOT INCLUDED | Prediction ledger: prove what the advisor said BEFORE the confirm, then score it |
| `engine/weaponpaths.py` | 183 | **INCLUDED** | Rank the weapon card pools by what the advisor can actually price |
| `engine/weaponpick.py` | 66 | NOT INCLUDED | Compare weapon trees when the level-up panel offers weapons, not cards |
| `engine/weaponrank.py` | 287 | **INCLUDED** | Rank weapon upgrade trees on the whole model, not on damage alone |
| `recon/_calls.py` | 20 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_cardsurvey.py` | 38 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_crack.py` | 86 | **INCLUDED** | Recover the plaintext field names behind battle_rouge_card's hashed keys |
| `recon/_crack2.py` | 33 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_dump1.py` | 42 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q1.py` | 25 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q10.py` | 5 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q11.py` | 5 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q12.py` | 5 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q13.py` | 10 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q14.py` | 17 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q15.py` | 15 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q16.py` | 5 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q17.py` | 10 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q18.py` | 30 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q19.py` | 9 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q2.py` | 35 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q20.py` | 12 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q21.py` | 13 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q22.py` | 13 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q23.py` | 23 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q24.py` | 15 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q25.py` | 19 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q26.py` | 17 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q27.py` | 9 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q28.py` | 13 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q29.py` | 14 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q3.py` | 22 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q30.py` | 13 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q31.py` | 18 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q32.py` | 5 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q33.py` | 3 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q34.py` | 67 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q35.py` | 15 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q36.py` | 24 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q37.py` | 18 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q38.py` | 15 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q39.py` | 36 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q4.py` | 37 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q40.py` | 32 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q41.py` | 39 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q42.py` | 10 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q43.py` | 14 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q44.py` | 29 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q45.py` | 40 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q46.py` | 29 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q47.py` | 39 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q48.py` | 28 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q49.py` | 18 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q5.py` | 12 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q50.py` | 13 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q51.py` | 18 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q52.py` | 26 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q53.py` | 33 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q54.py` | 15 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q55.py` | 28 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q6.py` | 11 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q7.py` | 3 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q8.py` | 6 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_q9.py` | 11 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_raw.py` | 31 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/_raw2.py` | 29 | NOT INCLUDED | one-off probe from an earlier session; nothing imports it |
| `recon/apkpatch.py` | 87 | **INCLUDED** | Replace one entry inside an APK (zip) without touching the other entries |
| `recon/bundlepeek.py` | 128 | NOT INCLUDED | Peek inside a Unity AssetBundle without AssetStudio |
| `recon/cardextract.py` | 123 | **INCLUDED** | Extract the battle_rouge_card config table by walking the constructor bytecode |
| `recon/drawconfig.py` | 185 | **INCLUDED** | Decode the draw-config tables that decide which cards and weapons you are offered |
| `recon/drawtable.py` | 257 | **INCLUDED** | Turn the 56-hand sample into one readable table: share per hand + card counts |
| `recon/drawtiers.py` | 189 | **INCLUDED** | How does the game build the three cards of one level-up hand? DECODED (bytecode, `extract/BattleRougePool.dump.txt`): * proto #53 `randomCardsInPool(self, n, level?, h... |
| `recon/dumpmodule.py` | 73 | **INCLUDED** | Dump one Lua module out of extract/script.payload.bin as a readable listing |
| `recon/emit_kb.py` | 340 | **INCLUDED** | Emit kb/upgrades.json from the decoded config modules |
| `recon/enums.py` | 175 | **INCLUDED** | Extract the game's own enum tables from `_enums.lua` (and the buff field map) |
| `recon/finalcard.py` | 156 | **INCLUDED** | Is the last card of a hand a different draw? Decode `randomFinalCards` and `n` |
| `recon/fitcap.py` | 289 | **INCLUDED** | Can the 56 real hands pin down the stack cap (`originMax`)? The decoded draw model is rogue card weight = ceil(_weight * (originMax - taken) * mult) `originMax` is abs... |
| `recon/godfit.py` | 309 | **INCLUDED** | Can the god-weapon multiplier explain the late weight-3 tilt? Decoded rule (`BattleRougePool.dump.txt` proto #46, [0078]-[0118]): weight = ceil(_weight * (originMax -... |
| `recon/handsample.py` | 113 | **INCLUDED** | Join the recorded hands with the card table and test the weight-3 share |
| `recon/handsheet.py` | 71 | **INCLUDED** | Build contact sheets from `engine/handrun.py` hands, so one look covers six hands |
| `recon/kbextract.py` | 155 | **INCLUDED** | Extract the battle_rouge_* config modules with a general register-tracking walker |
| `recon/l10n.py` | 160 | **INCLUDED** | Resolve the game's SID string keys to English text |
| `recon/ljindex.py` | 89 | NOT INCLUDED | Build a searchable index of every Lua module in the archive |
| `recon/ljinfo.py` | 76 | NOT INCLUDED | Summarise one module from the LuaJIT archive: protos, constants, tables, code |
| `recon/ljparse.py` | 464 | **INCLUDED** | LuaJIT BCDUMP v2 reader + disassembler (pure stdlib, no deps) |
| `recon/ljscan.py` | 175 | **INCLUDED** | Enumerate the LuaJIT bytecode archive inside script.payload.bin |
| `recon/luaslice.py` | 82 | NOT INCLUDED | Slice individual luac chunks out of a concatenated Lua payload |
| `recon/make_review_pack.py` | 370 | **INCLUDED** | Assemble review/ from measured data only |
| `recon/metastrings.py` | 89 | NOT INCLUDED | Grep the game's own identifier table out of global-metadata.dat |
| `recon/mixbyhand.py` | 116 | **INCLUDED** | What the level-up hand shows, by hand number, from the 56 observed hands only |
| `recon/newbiedrop.py` | 104 | **INCLUDED** | Does the game force named cards into the first hands? `_battle_rogue_config10001` (battle_global.lua) is read by two functions in `BattleRougePool.lua`: * proto #50, `... |
| `recon/nextrun.py` | 93 | **INCLUDED** | Move the game from one finished battle to the next one, on a private display |
| `recon/poolcheck.py` | 266 | **INCLUDED** | Replay the 168 real offers against the decoded pool model |
| `recon/poolexp.py` | 125 | **INCLUDED** | How many distinct cards does the game really offer at a given hand number? The decoded model (engine/pool.py + README) says about 56 eligible cards at hand 1 and about... |
| `recon/power.py` | 125 | **INCLUDED** | How much sample does the 56-hand draw sample actually carry? Standard library only |
| `recon/probe.py` | 213 | NOT INCLUDED | Phase 0 fingerprint of an Android package |
| `recon/refproof.py` | 151 | **INCLUDED** | Prove that every renumbered `_NNN` reference still points at the same constant |
| `recon/rougejoin.py` | 287 | **INCLUDED** | What is the join key of the `defender_upgrade` rows, and what does the gate do? `Data` builds two tables from `_turretUpgradeConfig` (proto #88, [0120]-[0139]): for ke... |
| `recon/unityfs.py` | 179 | **INCLUDED** | Extract the payload of a UnityFS AssetBundle |
| `recon/unityfs_write.py` | 201 | **INCLUDED** | Rebuild a UnityFS bundle with uncompressed blocks |
| `recon/unlockfit.py` | 228 | **INCLUDED** | Does the unlock gate explain the rise in the weight-3 share? The decoded pool builder compares a card against `level = weapons.levels[w]`, minus 1 for every weapon exc... |
| `recon/versiondiff.py` | 263 | NOT INCLUDED | Compare two Lua payload versions: modules, card config, ad slots, exchange rows |
| `recon/weaponpool.py` | 178 | **INCLUDED** | Does the game pick a weapon first, then a card of that weapon? Hypothesis H2: a hand is built by choosing one weapon (or one weapon per card) and then choosing among t... |

---


## `engine/agentplay.py`  (511 lines)

Agent eyes and hands for the phone: capture, preview, settle, tap, swipe

```python
"""Agent eyes and hands for the phone: capture, preview, settle, tap, swipe.

`live.py` stays read-only; this is the only place that injects input. It reuses
`live.grab` for display 0 and `screencap -d` for a private display, with
`collect.fingerprint` / `collect.deltas` for pixel comparison, so the frame,
hash and motion test code lives in one module.

Three guards stay in front of every tap:
  * display 0 is the owner's screen: input there needs --yes-display0;
  * --preview coordinates are refused when the last shot is older than
    --max-age (20 s), because the screen can change under an old image;
  * --preview coordinates must come from the same display, and the foreground
    app is read per display.

  python engine/agentplay.py doctor
  python engine/agentplay.py shot --name home
  python engine/agentplay.py shot --display 7 --name bg
  python engine/agentplay.py wait
  python engine/agentplay.py tap --preview 310 1030 --yes-display0
  python engine/agentplay.py tap --preview 100 1120 --display 7
  python engine/agentplay.py swipe 540 1881 300 900 --ms 400 --yes-display0
  python engine/agentplay.py key BACK --yes-display0

Every action goes to local-only/agent-play/actions.jsonl with the foreground
window, both frame hashes and the pixel delta.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import collect as C  # noqa: E402
import live as L  # noqa: E402

ROOT = L.ROOT
OUT = ROOT / "local-only" / "agent-play"
STATE = OUT / "state.json"
LEDGER = OUT / "actions.jsonl"
PREVIEW_W = 620
SERIAL = os.environ.get("ORACLE_SERIAL", "")


def stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def log(rec: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def adb(*args: str, timeout: float = 30.0) -> str:
    cmd = [str(L.ADB)] + (["-s", SERIAL] if SERIAL else []) + [str(a) for a in args]
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise SystemExit(f"adb timed out: {' '.join(map(str, args))}")
    if r.returncode != 0:
        raise SystemExit(f"adb failed ({r.returncode}): {' '.join(map(str, args))}\n"
                         + r.stderr.decode("utf-8", "replace").strip())
    return r.stdout.decode("utf-8", "replace")


def devices() -> list[str]:
    rows = []
    for line in adb("devices").splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            rows.append(parts[0])
    return rows


def set_serial(value: str) -> None:
    global SERIAL
    SERIAL = L.SERIAL = value


def resolve_serial() -> None:
    if SERIAL:
        set_serial(SERIAL)
        return
    rows = devices()
    if not rows:
        subprocess.run([str(L.ADB), "reconnect"], stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=20)
        rows = devices()
    if not rows:
        raise SystemExit("no adb device. Try:\n"
                         "  adb mdns services          # is the phone advertising?\n"
                         "  adb connect <ip>:<port>    # read the port from Wireless debugging\n"
                         "  or connect the phone by USB.")
    if len(rows) > 1:
        raise SystemExit("more than one device; set ORACLE_SERIAL to one of:\n  "
                         + "\n  ".join(rows))
    set_serial(rows[0])  # live.grab must use the same handle


def read_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_state(data: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def preview(png: Path, native_w: int, native_h: int, width: int = PREVIEW_W) -> dict | None:
    ff = shutil.which("ffmpeg")
    if not ff:
        print("no preview: ffmpeg is not on PATH")
        return None
    png = png.resolve()
    jpg = png.with_suffix(".jpg")
    r = subprocess.run([ff, "-loglevel", "error", "-y", "-i", str(png),
                        "-vf", f"scale={width}:-1", "-q:v", "6", str(jpg)],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        print(f"no preview: ffmpeg failed: {r.stderr[:160].decode('utf-8', 'replace')}")
        return None
    return {"file": str(jpg.relative_to(ROOT)), "width": width,
            "height": max(1, round(native_h * width / native_w)),
            "bytes": jpg.stat().st_size}


def foreground(display: int = 0) -> str:
    """The focused window on one display. `dumpsys window` alone shows display 0."""
    out = adb("shell", "dumpsys", "window", "displays")
    blocks = re.split(r"(?:^|\n)\s*Display: mDisplayId=(\d+)", out)
    for i in range(1, len(blocks), 2):
        if int(blocks[i]) == display:
            hit = re.search(r"mCurrentFocus=Window\{[^ ]+ [^ ]+ ([^}]+)\}", blocks[i + 1])
            return hit.group(1).strip() if hit else "unknown"
    return "unknown"


def screen_size(display: int = 0) -> tuple[int, int]:
    if display:
        st = read_state()
        if st.get("display") == display and st.get("native_w"):
            return int(st["native_w"]), int(st["native_h"])
    sizes = re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
    if not sizes:
        raise SystemExit("cannot read the screen size")
    w, h = sizes[-1]
    return int(w), int(h)


def display_exists(display: int) -> bool:
    if display == 0:
        return True
    return re.search(rf"mDisplayId={display}\b", adb("shell", "dumpsys", "display")) is not None


def check_display(display: int, yes_display0: bool) -> None:
    if display == 0:
        if not yes_display0:
            raise SystemExit(
                "refusing display 0: it is the owner's screen. Use a private display, "
                "or pass --yes-display0 only when the owner asked for front-screen play.")
        return
    if not display_exists(display):
        raise SystemExit(f"display {display} does not exist. Start a private display first.")


def coords(x: int, y: int, display: int, from_preview: bool,
           max_age: float = 20.0) -> tuple[int, int]:
    if from_preview:
        st = read_state()
        was_display = st.get("display", 0)
        if was_display != display:
            raise SystemExit(
                f"--preview comes from display {was_display}; refusing to send it to "
                f"display {display}. Take a shot with --display {display} first.")
        pw, ph = st.get("preview_w"), st.get("preview_h")
        if not pw or not ph:
            raise SystemExit("--preview needs a shot first: run shot --name ...")
        age = time.time() - st.get("epoch", 0)
        if age > max_age:
            raise SystemExit(
                f"the preview is {age:.0f}s old (limit {max_age:.0f}s). The screen may have "
                "changed. Run shot again and look at the new preview before tapping.")
        was = st.get("foreground")
        now_fg = foreground(display)
        if was and now_fg != was:
            raise SystemExit(
                f"the screen changed since the shot: {was} -> {now_fg}. "
                "Take a new shot and look at it before tapping.")
        nw, nh = st.get("native_w"), st.get("native_h")
        if not nw or not nh:
            nw, nh = screen_size(display)
        x, y = round(x * nw / pw), round(y * nh / ph)
    sw, sh = screen_size(display)
    if not (0 <= x < sw and 0 <= y < sh):
        raise SystemExit(f"point {x},{y} is outside {sw}x{sh}")
    return x, y


def sf_display(display: int) -> str:
    """The 64-bit SurfaceFlinger id that `screencap -d` needs for a private display."""
    out = adb("shell", "dumpsys", "SurfaceFlinger", "--display-id")
    rows = re.findall(r"Display (\d+) \(([^)]*)\): displayName=\"([^\"]*)\"", out)
    virt = [(sf, name) for sf, kind, name in rows if "Virtual" in kind]
    if len(virt) == 1:
        return virt[0][0]
    if not virt:
        raise SystemExit(f"display {display} has no virtual surface; start scrcpy --new-display")
    raise SystemExit("more than one virtual display; stop the extra scrcpy session")


def frame_rec(p: Path, display: int = 0) -> dict:
    data = p.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data) < 33 or data[12:16] != b"IHDR":
        raise SystemExit("capture is not a PNG - the display may be secure")
    w, h = struct.unpack(">II", data[16:24])
    return {"type": "shot", "ts": L.now(), "file": str(p.relative_to(ROOT)),
            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "width": w, "height": h, "display": display}


def capture_to(p: Path, display: int) -> dict:
    if display == 0:
        rec = L.grab(p, record=False)
        rec["display"] = 0
        return rec
    sf = sf_display(display)
    with p.open("wb") as fh:
        subprocess.run([str(L.ADB), "-s", SERIAL, "exec-out", "screencap", "-d", sf, "-p"],
                       stdout=fh, stderr=subprocess.PIPE, check=False)
    return frame_rec(p, display)


def grab(tag: str, display: int = 0) -> tuple[Path, dict, bytes]:
    """A frame in the play folder, not the kb session: scratch, not a ledger."""
    p = OUT / f"{stamp()}_{tag}.png"
    rec = capture_to(p, display)
    return p, rec, C.fingerprint(p)


def run_action(action: str, args: list[str], display: int, yes_display0: bool,
               fast: bool, dry: bool, label: str) -> int:
    check_display(display, yes_display0)
    fg = foreground(display)
    tag = f"-{label}" if label else ""
    before = before_rec = None
    if not fast and not dry:
        # A failed before-frame aborts: never send input blind.
        _, before_rec, before = grab(f"before{tag}", display)
    cmd = ["shell", "input"]
    if display:
        cmd += ["-d", str(display)]
    cmd += [action, *map(str, args)]
    print(f"{action} {' '.join(map(str, args))}  display {display}")
    if label:
        print(f"label {label}")
    print(f"foreground {fg}")
    if dry:
        print("dry run: not sent")
        log({"type": "dry", "ts": L.now(), "action": action, "args": args,
             "display": display, "foreground": fg, "label": label})
        return 0
    # Last-moment check: the before-frame takes about a second, and the owner
    # can switch apps in that time. Every input path passes through here.
    fg_now = foreground(display)
    if fg_now != fg:
        raise SystemExit(f"the screen changed before the action: {fg} -> {fg_now}. "
                         "Nothing was sent.")
    adb(*cmd)
    time.sleep(0.45)
    after_rec = None
    mean = mx = None
    try:
        if not fast:
            p, after_rec, after = grab(f"after{tag}", display)
            prev = preview(p, after_rec["width"], after_rec["height"])
            if prev:
                write_state({**read_state(), "last": after_rec["file"],
                             "preview": prev["file"],
                             "preview_w": prev["width"], "preview_h": prev["height"],
                             "native_w": after_rec["width"], "native_h": after_rec["height"],
                             "display": display, "foreground": foreground(display),
                             "epoch": time.time()})
            if before is not None:
                mean, mx = C.deltas(before, after)
            print(f"shot   {after_rec['file']}")
            print(f"preview {prev['file'] if prev else '(none)'}")
            if mean is not None:
                print(f"changed {'yes' if (mean > 1.5 or mx > 30) else 'no':3s}  "
                      f"mean {mean:6.2f}  max {mx:3d}")
                if mean <= 1.5 and mx <= 30:
                    print("  note: pixels barely moved; the tap may have missed. "
                          "Check the preview, then retry with a fresh shot.")
    finally:
        # The input is already sent. Keep the record even if the after-frame failed.
        log({"type": "action", "ts": L.now(), "action": action, "args": args,
             "display": display, "foreground": fg, "label": label,
             "before": before_rec["file"] if before_rec else None,
             "before_sha": before_rec["sha256"] if before_rec else None,
             "after": after_rec["file"] if after_rec else None,
             "after_sha": after_rec["sha256"] if after_rec else None,
             "mean": None if mean is None else round(mean, 3),
             "max": mx})
    return 0


def displays() -> list[int]:
    ids = {int(n) for n in re.findall(r"mDisplayId=(\d+)", adb("shell", "dumpsys", "display"))}
    return sorted(ids) or [0]


def cmd_doctor(_: argparse.Namespace) -> int:
    global SERIAL
    print(f"adb        {L.ADB}")
    print(f"out        {OUT.relative_to(ROOT)}")
    rows = devices()
    if not rows:
        print("device     FAIL no phone (USB or adb connect)")
        return 1
    set_serial(SERIAL or rows[0])
    print(f"device     {SERIAL}  ({len(rows)} attached)")
    model = adb("shell", "getprop", "ro.product.model").strip()
    sdk = adb("shell", "getprop", "ro.build.version.sdk").strip()
    print(f"model      {model}  android {sdk}")
    pkg = adb("shell", "dumpsys", "package", "com.cyberjoy.x3")
    ver = re.search(r"versionName=(\S+)", pkg)
    code = re.search(r"versionCode=(\d+)", pkg)
    print(f"game       {ver.group(1) if ver else '?'} ({code.group(1) if code else '?'})")
    ids = displays()
    fgs = {i: foreground(i) for i in ids}
    for i in ids:
        print(f"foreground {i}: {fgs[i]}")
    print(f"screen     {'awake' if 'mWakefulness=Awake' in adb('shell', 'dumpsys', 'power') else 'asleep'}")
    print(f"size       {'x'.join(map(str, screen_size()))}")
    if not shutil.which("ffmpeg"):
        print("ffmpeg     FAIL previews and frame deltas need it")
        return 1
    print(f"ffmpeg     {shutil.which('ffmpeg')}")
    front = any("com.cyberjoy.x3" in f for f in fgs.values())
    print("ok         " + ("ready" if front else "warnings: game is not in front of any display"))
    return 0


def cmd_shot(ns: argparse.Namespace) -> int:
    check_display(ns.display, True)
    p, rec, _ = grab(ns.name or "shot", ns.display)
    log(rec)
    prev = preview(p, rec["width"], rec["height"], ns.width)
    print(f"shot    {rec['file']}  {rec['width']}x{rec['height']}  {rec['bytes']:,}b")
    if prev:
        write_state({"last": rec["file"], "preview": prev["file"],
                     "preview_w": prev["width"], "preview_h": prev["height"],
                     "native_w": rec["width"], "native_h": rec["height"],
                     "display": ns.display, "foreground": foreground(ns.display),
                     "epoch": time.time()})
        print(f"preview {prev['file']}  {prev['width']}x{prev['height']}  {prev['bytes']:,}b")
        print(f"scale   x{rec['width'] / prev['width']:.4f}  (native = preview x this)")
    return 0


def cmd_wait(ns: argparse.Namespace) -> int:
    check_display(ns.display, True)
    t0 = time.time()
    tmp = OUT / "_wait.png"
    prev_fp = None
    streak = 0
    seen = 0
    last = last_rec = None
    while time.time() - t0 < ns.timeout:
        rec = capture_to(tmp, ns.display)
        fp = C.fingerprint(tmp)
        seen += 1
        if prev_fp is not None:
            mean, mx = C.deltas(prev_fp, fp)
            streak = streak + 1 if (mean <= ns.mean and mx <= ns.max) else 0
            print(f"  {seen:2d}  mean {mean:6.2f}  max {mx:3d}  streak {streak}")
            if streak >= ns.need:
                last = OUT / f"{stamp()}_settled.png"
                tmp.replace(last)
                last_rec = rec
                break
        else:
            print(f"  {seen:2d}  first frame")
        prev_fp = fp
        last_rec = rec
        time.sleep(ns.gap)
    if last is None:
        if not tmp.exists():
            raise SystemExit("wait: no frame captured (timeout too short?)")
        last = OUT / f"{stamp()}_unsettled.png"
        tmp.replace(last)
    last_rec["file"] = str(last.relative_to(ROOT))
    last_rec["display"] = ns.display
    log(last_rec)
    prev = preview(last, last_rec["width"], last_rec["height"])
    if prev:
        write_state({"last": last_rec["file"], "preview": prev["file"],
                     "preview_w": prev["width"], "preview_h": prev["height"],
                     "native_w": last_rec["width"], "native_h": last_rec["height"],
                     "display": ns.display, "foreground": foreground(ns.display),
                     "epoch": time.time()})
    print(f"{'settled' if last.name.endswith('_settled.png') else 'not settled'} "
          f"after {seen} frame(s) in {time.time() - t0:.1f}s")
    print(f"shot    {last_rec['file']}")
    if prev:
        print(f"preview {prev['file']}")
    return 0


def cmd_tap(ns: argparse.Namespace) -> int:
    x, y = coords(ns.x, ns.y, ns.display, ns.preview, ns.max_age)
    return run_action("tap", [x, y], ns.display, ns.yes_display0, ns.fast,
                      ns.dry_run, ns.label)


def cmd_swipe(ns: argparse.Namespace) -> int:
    x1, y1 = coords(ns.x1, ns.y1, ns.display, ns.preview, ns.max_age)
    x2, y2 = coords(ns.x2, ns.y2, ns.display, ns.preview, ns.max_age)
    return run_action("swipe", [x1, y1, x2, y2, ns.ms], ns.display, ns.yes_display0,
                      ns.fast, ns.dry_run, ns.label)


def cmd_key(ns: argparse.Namespace) -> int:
    return run_action("keyevent", [ns.name], ns.display, ns.yes_display0, ns.fast,
                      ns.dry_run, ns.label)


def add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--display", type=int, default=0,
                   help="display id for input (default 0 = the owner's screen; "
                        "a private display needs no flag)")
    p.add_argument("--yes-display0", action="store_true",
                   help="confirm the owner asked for input on display 0")
    p.add_argument("--fast", action="store_true", help="send without before/after frames")
    p.add_argument("--dry-run", action="store_true", help="print the command, send nothing")
    p.add_argument("--label", default="", help="name for the ledger")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(
        description="Agent eyes and hands. Refuses input on display 0 without --yes-display0.")
    sub = ap.add_subparsers(dest="cmd")
    sp = sub.add_parser("doctor", help="adb, device, game, screen, ffmpeg")
    sp.set_defaults(fn=cmd_doctor)
    sp = sub.add_parser("shot", help="capture a PNG and a small preview")
    sp.add_argument("--name", default="shot")
    sp.add_argument("--width", type=int, default=PREVIEW_W)
    sp.add_argument("--display", type=int, default=0,
                    help="display id to capture (default 0 = the owner's screen)")
    sp.set_defaults(fn=cmd_shot)
    sp = sub.add_parser("wait", help="capture until two frames agree")
    sp.add_argument("--display", type=int, default=0,
                    help="display id to watch (default 0 = the owner's screen)")
    sp.add_argument("--timeout", type=float, default=8.0)
    sp.add_argument("--need", type=int, default=2)
    sp.add_argument("--gap", type=float, default=0.4)
    sp.add_argument("--mean", type=float, default=1.5)
    sp.add_argument("--max", type=int, default=30)
    sp.set_defaults(fn=cmd_wait)
    sp = sub.add_parser("tap", help="tap at native X Y, or --preview coordinates")
    sp.add_argument("x", type=int)
    sp.add_argument("y", type=int)
    sp.add_argument("--preview", action="store_true",
                    help="X Y are from the last preview image, not native pixels")
    sp.add_argument("--max-age", type=float, default=20.0,
                    help="refuse --preview coordinates older than this many seconds")
    add_common(sp)
    sp.set_defaults(fn=cmd_tap)
    sp = sub.add_parser("swipe", help="swipe from A to B")
    for name in ("x1", "y1", "x2", "y2"):
        sp.add_argument(name, type=int)
    sp.add_argument("--ms", type=int, default=300)
    sp.add_argument("--preview", action="store_true")
    sp.add_argument("--max-age", type=float, default=20.0)
    add_common(sp)
    sp.set_defaults(fn=cmd_swipe)
    sp = sub.add_parser("key", help="send a key event, e.g. BACK")
    sp.add_argument("name")
    add_common(sp)
    sp.set_defaults(fn=cmd_key)

    ns = ap.parse_args(argv)
    if not getattr(ns, "fn", None):
        print(__doc__)
        return 2
    if not L.ADB.exists():
        raise SystemExit(f"adb not found at {L.ADB}; set ORACLE_ADB or put adb on PATH")
    if ns.cmd != "doctor":
        resolve_serial()
    return ns.fn(ns)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
```

## `engine/art.py`  (251 lines)

Orb art matcher: identify a revealed Elite Loot card before you Confirm

```python
"""Orb art matcher: identify a revealed Elite Loot card before you Confirm.

The situation this exists for, measured from the footage: the five loot orbs all
render an identical placeholder glyph, and the *only* thing a tap reveals is the
card's art — no name is ever printed on that screen. So the only pre-Confirm
signal is the icon, and this tool is the icon lookup.

How it works, and why it is shaped this way:
  * find bright round blobs on a downscaled frame (pure Python, no numpy here),
  * crop each blob from the full-resolution frame and reduce it to a
    24x24 grayscale + 6x6 RGB signature,
  * compare against the labelled library in kb/cardart/art/sigs.json.

It refuses to guess when it cannot know:
  * fewer than 3 templates in the library -> every match is reported as
    UNRELIABLE, because a 1-template library "matches" everything,
  * best-vs-second gap below --margin -> reported as AMBIGUOUS,
  * no template within --max-dist -> reported as UNKNOWN.

Commands
  python engine/art.py scan FRAME                  list orbs + their signatures
  python engine/art.py add FRAME "Card Name"       label the strongest orb
  python engine/art.py add FRAME "Card Name" --x 190 --y 700
  python engine/art.py match FRAME                 identify every orb on screen
  python engine/art.py library                     what is known so far

Every answer is an evidence record: the frame SHA-256, the orb position, the
distance, and the margin. Nothing here touches the phone.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402
import live as L  # noqa: E402

ART = L.SESSION.parent / "cardart" / "art"
SIGS = ART / "sigs.json"
CROP = 168      # full-res square around an orb centre
GRID = 24       # grayscale grid inside the crop
CGRID = 6       # colour grid inside the crop
DOWN_W, DOWN_H = 135, 290   # 1/8 of 1080x2316


def _ff(path: Path, vf: str, pix: str, expect: int) -> bytes:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-vf", vf,
                        "-f", "rawvideo", "-pix_fmt", pix, "pipe:1"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if r.returncode != 0 or len(r.stdout) != expect:
        raise RuntimeError(f"ffmpeg {vf} -> {len(r.stdout)} bytes, expected {expect}: "
                           f"{r.stderr[:160]!r}")
    return r.stdout


def scan_orbs(path: Path) -> list[tuple[int, int, int]]:
    """Bright round blobs -> full-resolution (x, y, size). Flood fill on a 1/8
    downscale; no numpy on this machine, so this is plain Python over 39K cells."""
    rgb = _ff(path, f"scale={DOWN_W}:{DOWN_H}", "rgb24", DOWN_W * DOWN_H * 3)
    lum = [0.299 * rgb[i] + 0.587 * rgb[i + 1] + 0.114 * rgb[i + 2]
           for i in range(0, len(rgb), 3)]
    seen = [False] * (DOWN_W * DOWN_H)
    blobs = []
    for start in range(DOWN_W * DOWN_H):
        if seen[start] or lum[start] < 120:
            continue
        stack = [start]
        seen[start] = True
        cells = []
        while stack:
            i = stack.pop()
            cells.append(i)
            x, y = i % DOWN_W, i // DOWN_W
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < DOWN_W and 0 <= ny < DOWN_H:
                    j = ny * DOWN_W + nx
                    if not seen[j] and lum[j] >= 120:
                        seen[j] = True
                        stack.append(j)
        if len(cells) < 40:          # too small to be an orb ring
            continue
        xs = [i % DOWN_W for i in cells]
        ys = [i // DOWN_W for i in cells]
        bw = max(xs) - min(xs) + 1
        bh = max(ys) - min(ys) + 1
        if not (0.72 <= bw / bh <= 1.38):
            continue                 # bullets and UI slivers are elongated, orbs are round
        if len(cells) / (bw * bh) < 0.30:
            continue                 # hollow ring, not a sparLK or a straight beam
        cx = int(sum(xs) / len(xs)) * (1080 // DOWN_W)
        cy = int(sum(ys) / len(ys)) * (2316 // DOWN_H)
        if cx > 1000 and 900 < cy < 1050:
            continue                 # the fixed record/assist button on the right edge,
                                     # present in every frame (measured constant)
        blobs.append((cx, cy, len(cells)))
    blobs.sort(key=lambda b: -b[2])
    return blobs


def signature(path: Path, cx: int, cy: int) -> list[int]:
    x = max(0, min(1080 - CROP, cx - CROP // 2))
    y = max(0, min(2316 - CROP, cy - CROP // 2))
    gray = _ff(path, f"crop={CROP}:{CROP}:{x}:{y},scale={GRID}:{GRID}", "gray", GRID * GRID)
    col = _ff(path, f"crop={CROP}:{CROP}:{x}:{y},scale={CGRID}:{CGRID}", "rgb24", CGRID * CGRID * 3)
    return list(gray) + list(col)


def save_crop(path: Path, cx: int, cy: int, dest: Path) -> None:
    x = max(0, min(1080 - CROP, cx - CROP // 2))
    y = max(0, min(2316 - CROP, cy - CROP // 2))
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path),
                    "-vf", f"crop={CROP}:{CROP}:{x}:{y},scale=96:96",
                    "-frames:v", "1", str(dest)], check=False)


def dist(a: list[int], b: list[int]) -> float:
    # gray dominates, colour disambiguates cards that differ only in hue
    g = sum(abs(x - y) for x, y in zip(a[:GRID * GRID], b[:GRID * GRID])) / (GRID * GRID)
    c = sum(abs(x - y) for x, y in zip(a[GRID * GRID:], b[GRID * GRID:])) / (len(a) - GRID * GRID)
    return round(g + c * 0.5, 3)


def load_lib() -> dict:
    if not SIGS.exists():
        return {}
    return json.loads(SIGS.read_text(encoding="utf-8"))


def save_lib(lib: dict) -> None:
    ART.mkdir(parents=True, exist_ok=True)
    SIGS.write_text(json.dumps(lib, indent=1), encoding="utf-8")


def add(frame: str, name: str, cx: int | None, cy: int | None) -> int:
    path = Path(frame)
    rows = C.build_rows()
    row = L.resolve(name, rows)
    if row is None:
        print(f"no card matches {name!r} - refusing to store an unlabelled template")
        return 2
    if cx is None or cy is None:
        blobs = scan_orbs(path)
        if not blobs:
            print("no bright orb found; pass --x/--y")
            return 2
        cx, cy, _ = blobs[0]
        print(f"using strongest orb at ({cx},{cy})")
    sig = signature(path, cx, cy)
    lib = load_lib()
    key = str(row["game_id"])
    slug = "".join(ch if ch.isalnum() else "_" for ch in (row.get("name") or key))[:40]
    crop = ART / f"{key}_{slug}.png"
    save_crop(path, cx, cy, crop)
    lib[key] = {
        "game_id": row["game_id"], "name": row.get("name"), "crop": str(crop.relative_to(L.ROOT)),
        "sig": sig, "source": path.name,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "xy": [cx, cy],
    }
    save_lib(lib)
    L.log({"type": "art-add", "ts": L.now(), "game_id": row["game_id"],
           "name": row.get("name"), "frame": path.name, "xy": [cx, cy]})
    print(f"stored template for #{row['game_id']} {row.get('name')} -> {crop.name}")
    print(f"library now holds {len(lib)} template(s)")
    return 0


def match(frame: str) -> int:
    path = Path(frame)
    lib = load_lib()
    blobs = scan_orbs(path)
    if not blobs:
        print("no orbs detected")
        return 1
    print(f"orbs detected: {len(blobs)} | library: {len(lib)} template(s)")
    reliable = len(lib) >= 3
    if not reliable:
        print(f"  LIBRARY TOO SMALL to identify (need >=3, have {len(lib)}) - "
              f"every distance below is a comparison, not an identification")
    print(f"{'orb':<4}{'x':>6}{'y':>6}  {'best':<26}{'dist':>7}{'margin':>8}  verdict")
    for n, (cx, cy, size) in enumerate(blobs[:8], 1):
        sig = signature(path, cx, cy)
        scored = sorted(((dist(sig, t["sig"]), t) for t in lib.values()), key=lambda t: t[0])
        if not scored:
            print(f"{n:<4}{cx:>6}{cy:>6}  {'-':<26}{0:>7}{0:>8}  UNKNOWN (no templates)")
            continue
        best_d, best = scored[0]
        margin = (scored[1][0] - best_d) if len(scored) > 1 else 999.0
        if best_d > 26:
            verdict = "UNKNOWN (nothing close)"
        elif not reliable:
            verdict = "comparison only"
        elif margin < 6:
            verdict = "AMBIGUOUS (two templates tie)"
        else:
            verdict = "MATCH"
        print(f"{n:<4}{cx:>6}{cy:>6}  {str(best['name'])[:24]:<26}"
              f"{best_d:>7.1f}{margin:>8.1f}  {verdict}")
    L.log({"type": "art-match", "ts": L.now(), "frame": path.name,
           "orbs": len(blobs), "templates": len(lib)})
    return 0


def library() -> int:
    lib = load_lib()
    if not lib:
        print(f"art library is empty ({SIGS})")
        print("label one with: python engine/art.py add FRAME \"Card Name\"")
        return 0
    print(f"{len(lib)} template(s) in {SIGS}")
    for key, t in sorted(lib.items(), key=lambda kv: int(kv[0])):
        print(f"  #{key:<6}{str(t['name'])[:28]:<30}{t['crop']}")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["scan", "add", "match", "library"])
    ap.add_argument("frame", nargs="?")
    ap.add_argument("name", nargs="?")
    ap.add_argument("--x", type=int)
    ap.add_argument("--y", type=int)
    a = ap.parse_args(argv)
    if a.cmd == "library":
        return library()
    if not a.frame:
        raise SystemExit("need a frame path")
    if a.cmd == "scan":
        blobs = scan_orbs(Path(a.frame))
        print(f"{len(blobs)} orb(s)")
        for n, (x, y, size) in enumerate(blobs, 1):
            print(f"  {n}: ({x},{y}) blob {size} cells")
        return 0
    if a.cmd == "match":
        return match(a.frame)
    if a.cmd == "add":
        if not a.name:
            raise SystemExit('usage: art.py add FRAME "Card Name"')
        return add(a.frame, a.name, a.x, a.y)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `engine/catalog.py`  (200 lines)

Card catalog + hand advisor

```python
"""Card catalog + hand advisor. Reads the generated KB, writes a readable page.

Two jobs, one file, no device contact:
  python engine/catalog.py                 -> kb/cards.html + a terminal summary
  python engine/catalog.py NAME [NAME...]  -> rank a hand you read off the screen

The page is a plain local HTML file: no network, no script from anywhere else,
one inline filter box. It never touches the phone or the game process, so there
is nothing for the game to detect.

Every effect shown is the one the KB holds: the game's own description text, the
engine's property names and raw values, and the model ops the advisor can price.
A card with no model ops shows "unpriced" — that is the truth, not a gap.
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import kb as KB  # noqa: E402
import score as S  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "kb" / "cards.html"
ENUMS = json.loads((ROOT / "kb" / "enums.json").read_text(encoding="utf-8"))["enums"]

WEAPON = {v: k for k, v in ENUMS["WeaponEnum"].items()}


def prop_text(p: dict) -> str:
    v = p["value"]
    sign = "+" if isinstance(v, (int, float)) and v >= 0 else ""
    return f"{p['prop']} {sign}{v}"


def op_text(ops: list[dict]) -> str:
    out = []
    for o in ops:
        if o["mode"] == "mul":
            out.append(f"{o['stat']} x{o['value']:.2f}")
        else:
            out.append(f"{o['stat']} {o['value']:+.2f}")
    return ", ".join(out)


def groups(rows: list[dict]) -> dict[int, list[dict]]:
    """Weapon group per card. card _type is the WeaponEnum id; the weapon's own
    display name is the name of the card whose id equals that type."""
    by_id = {r["game_id"]: r for r in rows}
    out: dict[int, list[dict]] = {}
    for r in rows:
        out.setdefault(r["type"] or 0, []).append(r)
    return out


def weapon_label(type_id: int | None, rows: list[dict]) -> str:
    if not type_id:
        return "—"
    enum = WEAPON.get(type_id)
    display = next((r["name"] for r in rows if r["game_id"] == type_id and r.get("name")), None)
    if display and enum:
        return f"{display} ({enum})"
    if display:
        return display
    if enum:
        return enum
    return f"type {type_id}"


def build_rows() -> list[dict]:
    rows = KB.rows()
    b = S.Build()
    for r in rows:
        r["_score"] = S.score(b, S.Upgrade(
            id=r["id"],
            name=r.get("name") or r["id"],
            ops=tuple(S.Op(o["stat"], o["mode"], float(o["value"])) for o in r.get("ops") or ()),
        ))
        r["_weapon"] = weapon_label(r.get("type"), rows)
        # the raw enum key, so callers can join on data instead of parsing the label
        r["_weapon_key"] = WEAPON.get(r.get("type")) or r["_weapon"]
    return rows


CSS = """
:root{color-scheme:dark}
body{margin:0;font:14px/1.45 -apple-system,Segoe UI,Roboto,sans-serif;background:#14161a;color:#e6e6e6}
header{position:sticky;top:0;background:#1b1f25;padding:12px 16px;border-bottom:1px solid #2c333d;z-index:2}
h1{font-size:16px;margin:0 0 8px}
input{width:min(520px,100%);padding:8px 10px;border-radius:6px;border:1px solid #39414d;background:#0f1114;color:#fff}
small{color:#8b95a3}
table{border-collapse:collapse;width:100%}
th,td{padding:6px 10px;border-bottom:1px solid #232a33;vertical-align:top;text-align:left}
th{background:#1b1f25;position:sticky;top:70px;font-size:12px;letter-spacing:.03em;color:#9fb0c6;text-transform:uppercase}
tr:hover{background:#191d23}
td.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.name{font-weight:600;white-space:nowrap}
.props{font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#9ad2ff}
.ops{font-family:ui-monospace,Consolas,monospace;font-size:12px;color:#8ce99a}
.desc{max-width:640px;color:#c8cfd8}
.w{color:#8b95a3}
.pos{color:#8ce99a}.neg{color:#ff8787}.zero{color:#6b7280}
.ban{color:#ffc078;font-size:11px;margin-left:6px}
"""

JS = """
const q=document.getElementById('q'), rows=[...document.querySelectorAll('tbody tr')];
q.addEventListener('input',()=>{const v=q.value.toLowerCase();
 rows.forEach(r=>{r.style.display = r.dataset.s.includes(v) ? '' : 'none'});});
"""


def write_html(rows: list[dict]) -> Path:
    priced = [r for r in rows if r["ops"]]
    parts = [
        "<!doctype html><meta charset='utf-8'><title>Rogue Defender — card catalog</title>",
        f"<style>{CSS}</style>",
        "<header><h1>Rogue Defender 8.1.1 — card catalog</h1>",
        f"<input id='q' placeholder='filter: name, weapon, effect…' autofocus> "
        f"<small>{len(rows)} cards · {len(priced)} priced by the advisor model · "
        f"score is marginal value at the default build</small></header>",
        "<table><thead><tr><th>Card</th><th>Weapon</th><th class='num'>Weight</th>"
        "<th class='num'>Lvl</th><th>Description</th><th>Engine properties</th>"
        "<th>Model ops</th><th class='num'>Score</th></tr></thead><tbody>",
    ]
    for r in sorted(rows, key=lambda x: (-(x["_score"] or 0), x["_weapon"], x["game_id"])):
        name = html.escape(r.get("name") or r.get("name_key") or r["id"])
        desc = html.escape(r.get("text") or "")
        props = ", ".join(prop_text(p) for p in r.get("props") or ()) or "<span class='w'>—</span>"
        ops = ", ".join(op_text(r["ops"]).split(", ")) if r["ops"] else "<span class='w'>unpriced</span>"
        sc = r["_score"]
        klass = "pos" if sc > 1e-9 else ("neg" if sc < -1e-9 else "zero")
        ban = "<span class='ban'>banned in GlobalDefense</span>" if (r.get("central_ban") or 0) > 0 else ""
        search = " ".join([name, r["_weapon"], desc, props]).lower()
        parts.append(
            f"<tr data-s=\"{html.escape(search, quote=True)}\">"
            f"<td class='name'>{name}<span class='w'> #{r['game_id']}</span>{ban}</td>"
            f"<td>{html.escape(r['_weapon'])}</td>"
            f"<td class='num'>{r['weight']}</td>"
            f"<td class='num'>{r.get('unlock_level') or ''}</td>"
            f"<td class='desc'>{desc}</td>"
            f"<td class='props'>{props}</td>"
            f"<td class='ops'>{ops}</td>"
            f"<td class='num {klass}'>{sc:+.3f}</td></tr>"
        )
    parts.append(f"</tbody></table><script>{JS}</script>")
    OUT.write_text("\n".join(parts), encoding="utf-8")
    return OUT


def rank_hand(queries: list[str], rows: list[dict]) -> None:
    b = S.Build()
    picked, missing = [], []
    for q in queries:
        needle = q.lower()
        hits = [r for r in rows if needle in (r.get("name") or "").lower()]
        if not hits:
            missing.append(q)
            continue
        best = min(hits, key=lambda r: (len(r["name"]), r["game_id"]))
        picked.append(best)
    if missing:
        print(f"not found: {missing}")
    if not picked:
        return
    print(f"{'rank':<5}{'card':<26}{'props':<38}{'score':>8}   verdict")
    scored = []
    for r in picked:
        up = S.Upgrade(r["id"], r.get("name") or r["id"],
                       tuple(S.Op(o["stat"], o["mode"], float(o["value"])) for o in r["ops"]))
        scored.append((r, up, S.score(b, up)))
    scored.sort(key=lambda t: -t[2])
    for i, (r, up, sc) in enumerate(scored, 1):
        props = ", ".join(prop_text(p) for p in r.get("props") or ()) or "—"
        verdict = S.explain(b, up) if up.ops else "unpriced by the model — decide on the description"
        print(f"{i:<5}{(r.get('name') or r['id'])[:24]:<26}{props[:36]:<38}{sc:>+8.3f}   {verdict}")


def main(argv: list[str]) -> int:
    rows = build_rows()
    if argv:
        rank_hand(argv, rows)
        return 0
    out = write_html(rows)
    priced = [r for r in rows if r["ops"]]
    print(f"wrote {out} ({out.stat().st_size:,} bytes)")
    print(f"cards: {len(rows)}  priced: {len(priced)}  unpriced: {len(rows) - len(priced)}")
    top = sorted(priced, key=lambda r: -r["_score"])[:8]
    print("\nbest at the default build:")
    for r in top:
        print(f"  {r['_score']:+.3f}  {(r.get('name') or r['id'])[:26]:<28}{op_text(r['ops'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `engine/collect.py`  (151 lines)

Collect stills from the phone while the owner plays

```python
"""Collect stills from the phone while the owner plays. Read-only.

The first version of this failed at its one job, and the measured reason matters:
it fingerprinted each frame at 16x16 grayscale and treated a mean delta under 1.0
as "static". On a live battle that mean sits at 0.08-0.34, so *every* frame passed
and the collector saved a still every three seconds — 39 near-duplicates in two
minutes. A 16x16 average is exactly the operation that erases the difference
between "battle in progress" and "menu paused".

The fix is to keep the motion signal instead of averaging it away:
  * fingerprint at 64x36 (2,304 bytes) instead of 16x16,
  * judge on the **max** per-pixel delta as well as the mean,
  * a frame counts as static only if max <= 2 and mean <= 0.6,
  * require two consecutive static frames, then save exactly one,
  * never save a frame identical to the last saved one (hash dedupe).

A paused decision panel is pixel-identical frame to frame, so max delta is 0-2.
A battle with a single bullet in flight moves at least one cell by far more.

  python engine/collect.py --seconds 300
  python engine/collect.py --seconds 60 --until-still 4

Nothing is written to the phone and no input is injected.
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import live as L  # noqa: E402

STILLS = L.SESSION / "stills"
TMP = STILLS / "_tmp.png"
FP_W, FP_H = 64, 36


def capture_to(path: Path) -> bytes:
    """One frame via live.grab, so the collector uses the same capture path.
    A bad frame returns b'' and the loop reports it; it does not abort."""
    try:
        L.grab(path, record=False)
    except SystemExit:
        return b""
    return path.read_bytes()


def fingerprint(path: Path) -> bytes:
    """64x36 grayscale. ffmpeg decodes the PNG: this machine has no numpy and the
    stdlib has no PNG decoder."""
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(path),
         "-vf", f"scale={FP_W}:{FP_H}", "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if r.returncode != 0 or len(r.stdout) != FP_W * FP_H:
        raise RuntimeError(f"ffmpeg fingerprint failed: {r.stderr[:160]!r}")
    return r.stdout


def deltas(a: bytes, b: bytes) -> tuple[float, int]:
    diffs = [abs(x - y) for x, y in zip(a, b)]
    return sum(diffs) / len(diffs), max(diffs)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=300.0)
    ap.add_argument("--every", type=float, default=1.2)
    ap.add_argument("--panel-delta", type=float, default=1.5,
                    help="frame-to-frame mean luma delta below which the screen is a decision panel")
    ap.add_argument("--need", type=int, default=2, help="consecutive low-delta frames")
    ap.add_argument("--until-still", type=int, default=0,
                    help="stop after this many panels (0 = run the full window)")
    args = ap.parse_args(argv)

    STILLS.mkdir(parents=True, exist_ok=True)
    end = time.time() + args.seconds
    prev = None
    saved = 0
    seen = 0
    last_hash = ""
    streak = 0
    in_panel = False
    print(f"sampling {args.seconds:.0f}s every {args.every}s | panel = mean<{args.panel_delta} "
          f"x{args.need} | -> {STILLS}", flush=True)
    while time.time() < end:
        t0 = time.time()
        data = capture_to(TMP)
        seen += 1
        if not data.startswith(L.PNG_SIG):
            print("  capture failed - not a PNG", flush=True)
            time.sleep(max(0.0, args.every - (time.time() - t0)))
            continue
        try:
            fp = fingerprint(TMP)
        except RuntimeError as e:
            print(f"  {e}", flush=True)
            time.sleep(max(0.0, args.every - (time.time() - t0)))
            continue
        mean, mx = (999.0, 255) if prev is None else deltas(prev, fp)
        prev = fp

        # Measured on this game, 254 frames of real play:
        #   battle frame-to-frame mean luma delta: 5.4 - 34.0
        #   decision panel (Level Up / Elite Loot): 0.02 - 0.90
        # A panel is not pixel-identical, because damage numbers and orb glows keep
        # animating, but it is an order of magnitude stiller than a battle. So the
        # rule is a low-delta *streak*, one save per panel episode.
        if mean < args.panel_delta:
            streak += 1
        else:
            streak = 0
            in_panel = False
        note = ""
        if streak >= args.need and not in_panel:
            sha = hashlib.sha256(data).hexdigest()
            if sha != last_hash:
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                dest = STILLS / f"panel_{stamp}.png"
                dest.write_bytes(data)
                (STILLS / f"panel_{stamp}.fp").write_bytes(fp)
                L.log({
                    "type": "shot", "kind": "panel", "ts": L.now(),
                    "file": str(dest.relative_to(L.ROOT)), "bytes": len(data),
                    "sha256": sha,
                    "width": int.from_bytes(data[16:20], "big"),
                    "height": int.from_bytes(data[20:24], "big"),
                    "mean_delta": round(mean, 3), "max_delta": mx,
                })
                last_hash = sha
                saved += 1
                note = f"  SAVED {dest.name}"
            in_panel = True
        print(f"  {L.now()}  mean {mean:6.2f} max {mx:3d} streak {streak}{note}", flush=True)
        if args.until_still and saved >= args.until_still:
            print(f"reached {saved} panels, stopping early", flush=True)
            break
        time.sleep(max(0.0, args.every - (time.time() - t0)))
    TMP.unlink(missing_ok=True)
    print(f"done: {seen} frames seen, {saved} stills kept", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `engine/handrun.py`  (171 lines)

Watch one battle on a private display and record every level-up hand

```python
"""Watch one battle on a private display and record every level-up hand.

This is the writer counterpart of `collect.py`. `collect.py` stays read-only;
this one taps, so it has its own file and its own strict rules:

  * it only ever taps inside the three card rows (x 540, y from --rows);
  * it taps only after two near-identical frames **and** a purple "Level Up"
    banner check, so a tap can never land on a purchase or ad button;
  * it stops when the frames go still without a banner (the result screen)
    or when the game is no longer the front window.

Every hand is saved as a full frame, a zoomed crop of the `Lv.N` corner, and a
line in `hands.jsonl` with the row that was taken.

  python engine/handrun.py --display 7 --out local-only/agent-play/panels/run1
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agentplay as A  # noqa: E402
import collect as C  # noqa: E402

GAME = "com.cyberjoy.x3"
ROWS = (792, 1066, 1336)
TAP_X = 540
BANNER_CROP = "crop=380:46:350:492,scale=1:1"
LV_CROP = "crop=200:60:460:200,scale=600:-1"


def mean_rgb(png: Path, vf: str) -> tuple[int, int, int]:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-vf", vf,
                        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if r.returncode != 0 or len(r.stdout) < 3:
        return (0, 0, 0)
    return tuple(r.stdout[:3])  # type: ignore[return-value]


def is_panel(png: Path) -> bool:
    """The "Level Up" words are purple-white; the result screen is blue-white.

    Measured on four frames: panels give (82,50,131) and (119,84,164), the
    result screen (60,78,91). So the test is red and blue well above green,
    which is what makes the banner purple. It does not use brightness, because
    the panel is drawn over a dark battle field and its luma varies a lot.
    """
    r, g, b = mean_rgb(png, BANNER_CROP)
    return r >= 60 and (r - g) >= 25 and (b - g) >= 40


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tap(display: int, y: int) -> None:
    A.adb("shell", "input", "-d", str(display), "tap", str(TAP_X), str(y))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--display", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seconds", type=float, default=600.0)
    ap.add_argument("--gap", type=float, default=0.6)
    ap.add_argument("--row", type=int, default=0, help="card row to take: 0 top, 1 middle, 2 bottom")
    ap.add_argument("--still-end", type=float, default=10.0,
                    help="stop after this many seconds of still frames with no banner")
    args = ap.parse_args(argv)

    A.resolve_serial()
    out = Path(args.out)
    out = (out if out.is_absolute() else Path.cwd() / out).resolve()

    def rel(p: Path) -> str:
        try:
            return str(p.relative_to(A.ROOT))
        except ValueError:
            return str(p)
    out.mkdir(parents=True, exist_ok=True)
    log = (out / "hands.jsonl").open("a", encoding="utf-8")
    tmp = out / "_frame.png"
    ry = ROWS[args.row]
    end = time.time() + args.seconds
    prev = None
    streak = 0
    in_panel = False
    still_since = None
    hands = 0
    for line in (out / "hands.jsonl").read_text(encoding="utf-8").splitlines() if (out / "hands.jsonl").exists() else []:
        try:
            hands = max(hands, int(json.loads(line)["hand"]))
        except (ValueError, KeyError):
            pass
    print(f"resume at hand {hands + 1}", flush=True)
    last_sha = ""
    print(f"watch display {args.display} for {args.seconds:.0f}s, take row {args.row} "
          f"(y={ry}) -> {out}", flush=True)

    while time.time() < end:
        t0 = time.time()
        try:
            rec = A.capture_to(tmp, args.display)
        except SystemExit as e:
            print(f"capture stopped: {e}", flush=True)
            break
        data = tmp.read_bytes()
        if not data.startswith(b"\x89PNG"):
            print("  not a PNG - secure display? stop", flush=True)
            break
        fp = C.fingerprint(tmp)
        mean, mx = (999.0, 255) if prev is None else C.deltas(prev, fp)
        prev = fp
        still = mean <= 1.5 and mx <= 30
        streak = streak + 1 if still else 0
        still_since = (still_since or time.time()) if still else None

        if streak >= 2 and not in_panel:
            if is_panel(tmp):
                sha = hashlib.sha256(data).hexdigest()
                hands += 1
                full = out / f"hand_{hands:03d}.png"
                full.write_bytes(data)
                lv = out / f"hand_{hands:03d}_lv.png"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(full),
                                "-vf", LV_CROP, str(lv)], check=False)
                r, g, b = mean_rgb(full, BANNER_CROP)
                line = {"hand": hands, "ts": now_iso(), "level": hands + 1,
                        "file": rel(full), "lv_file": rel(lv), "row": args.row,
                        "tap_y": ry, "mean": round(mean, 3), "max": mx,
                        "banner_rgb": [r, g, b], "size": [rec["width"], rec["height"]]}
                log.write(json.dumps(line) + "\n")
                log.flush()
                print(f"  hand {hands:03d}  panel  mean {mean:5.2f}  banner {r},{g},{b}  take row {args.row}",
                      flush=True)
                fg = A.foreground(args.display)
                if GAME not in fg:
                    print(f"  front window is {fg}; stop without tapping", flush=True)
                    break
                tap(args.display, ry)
                last_sha = sha
                in_panel = True
                time.sleep(1.0)
            elif still_since and time.time() - still_since >= args.still_end:
                print(f"  still for {args.still_end:.0f}s with no Level Up banner: "
                      "result screen or menu. stop.", flush=True)
                break
        elif not still:
            if in_panel:
                print("  battle resumed", flush=True)
            in_panel = False

        time.sleep(max(0.0, args.gap - (time.time() - t0)))

    tmp.unlink(missing_ok=True)
    log.close()
    print(f"done: {hands} hand(s) recorded", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `engine/kb.py`  (120 lines)

Load kb/upgrades.json and turn rows into model objects

```python
"""Load kb/upgrades.json and turn rows into model objects.

Two deliberate behaviours:

* `ops` comes from the KB, and the KB only carries the properties that
  `kb/statmap.json` maps onto one of the model's eleven stats. Properties the
  model cannot represent (cooldown, duration, proc chance, element damage, the
  per-weapon escape hatches) are published on the row as `props` and
  deliberately left out of `ops`, so a card whose effect is not priceable scores
  exactly 0 instead of a made-up number.
* `max_stacks` is None. The config never sets `_selectMax`, so the advisor must
  treat the cap as *unknown*, not as unlimited.

The point of this module is that the KB stays the single input: a game patch
breaks extraction, not the model.
"""
from __future__ import annotations

import json
from pathlib import Path

from score import Op, Upgrade

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "kb" / "upgrades.json"
ENUMS_PATH = Path(__file__).resolve().parent.parent / "kb" / "enums.json"

VALID_CONFIDENCE = ("observed", "derived", "inferred")

_CACHE: dict[str, set[str]] = {}


def score_defaults() -> set[str]:
    if "stats" not in _CACHE:
        _CACHE["stats"] = set(__import__("score").DEFAULTS)
    return _CACHE["stats"]


def prop_names() -> set[str]:
    """The game's own property vocabulary, from the generated enum table."""
    if "props" not in _CACHE:
        enums = json.loads(ENUMS_PATH.read_text(encoding="utf-8"))
        _CACHE["props"] = set(enums["enums"]["BattlePropEnum"])
    return _CACHE["props"]


def load(path: Path | str | None = None) -> dict:
    p = Path(path) if path is not None else DEFAULT_PATH
    return json.loads(p.read_text(encoding="utf-8"))


def rows(path: Path | str | None = None) -> list[dict]:
    return load(path)["upgrades"]


def upgrades(path: Path | str | None = None) -> list[Upgrade]:
    out = []
    for r in rows(path):
        ops = tuple(Op(o["stat"], o["mode"], float(o["value"])) for o in r.get("ops") or ())
        tags = []
        if r.get("type") is not None:
            tags.append(f"type:{r['type']}")
        tags.extend(p["prop"] for p in r.get("props") or ())
        out.append(
            Upgrade(
                id=r["id"],
                name=r.get("name") or r.get("name_key") or r["id"],
                ops=ops,
                rarity=r.get("rarity") or "",
                tags=tuple(tags),
                weight=float(r["weight"]) if r.get("weight") is not None else 1.0,
                central_ban=int(r.get("central_ban") or 0),
            )
        )
    return out


def evidence_fields(row: dict) -> set[str]:
    return {e["field"] for e in row.get("evidence", [])}


def validate(path: Path | str | None = None) -> list[str]:
    """Return a list of schema violations; empty means the KB is well formed."""
    problems: list[str] = []
    kb = load(path)
    for key in ("game", "extracted_at", "sources", "upgrades"):
        if key not in kb:
            problems.append(f"missing top-level key {key!r}")
    if not kb.get("sources"):
        problems.append("no sources")
    for r in kb.get("upgrades", []):
        rid = r.get("id", "?")
        if not r.get("evidence"):
            problems.append(f"{rid}: no evidence")
            continue
        for e in r["evidence"]:
            if e.get("confidence") not in VALID_CONFIDENCE:
                problems.append(f"{rid}: bad confidence {e.get('confidence')!r}")
        covered = evidence_fields(r)
        for field in ("weight", "type", "stage", "unlock_level", "central_ban",
                      "name_key", "desc_key", "ops", "props", "max_stacks"):
            if field not in covered:
                problems.append(f"{rid}: field {field!r} has no evidence")
        if not isinstance(r.get("ops"), list):
            problems.append(f"{rid}: ops must be a list")
        for op in r.get("ops") or ():
            if op.get("stat") not in score_defaults():
                problems.append(f"{rid}: op stat {op.get('stat')!r} is not a model stat")
            if op.get("mode") not in ("add", "mul"):
                problems.append(f"{rid}: op mode {op.get('mode')!r} is not add/mul")
        for p in r.get("props") or ():
            if p.get("prop") not in prop_names():
                problems.append(f"{rid}: property {p.get('prop')!r} is not in BattlePropEnum")
        w = r.get("weight")
        if w is not None and not (isinstance(w, int) and w >= 1):
            problems.append(f"{rid}: weight must be a positive int, got {w!r}")
    return problems


__all__ = ["DEFAULT_PATH", "VALID_CONFIDENCE", "load", "rows", "upgrades",
           "evidence_fields", "validate", "prop_names", "score_defaults"]
```

## `engine/live.py`  (320 lines)

Live card-pick advisor: read the screen, rank the hand, keep the evidence

```python
"""Live card-pick advisor: read the screen, rank the hand, keep the evidence.

Read-only by construction. The only device command is `screencap`; nothing is
injected, patched, or written to the phone, and the game process is never
touched. So there is nothing for the game to detect.

The evidence chain for one pick is four records appended to
`kb/session/session.jsonl`:

  shot    the screenshot: file, UTC time, SHA-256, pixel geometry
  hand    the names read off that screenshot, resolved to KB rows
  rank    the score and the reason for each offer
  pick    which card was actually taken

That is what makes it checkable afterwards: the pixels are hashed, the names are
resolved against the generated KB, and the score is reproducible from
`kb/upgrades.json` alone.

Commands:
  python engine/live.py shot [label]        capture + validate + hash
  python engine/live.py rank "A" "B" "C"    resolve names, score, log the hand
  python engine/live.py pick "Name"         record what was taken
  python engine/live.py log                 print the session so far
  python engine/live.py show                print the KB row(s) for names, no scoring

A score of exactly 0 with `priced: false` means the advisor has no model term for
that card. It says so instead of inventing a number.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402
import score as S  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SESSION = ROOT / "kb" / "session"
LOG = SESSION / "session.jsonl"
SERIAL = os.environ.get("ORACLE_SERIAL", "adb-R5CW1040A1A-Utkq1e._adb-tls-connect._tcp")


def _find_adb() -> Path:
    """$ORACLE_ADB, then PATH, then the SDK default. The old fixed SDK path
    failed whenever adb came from PATH alone."""
    if os.environ.get("ORACLE_ADB"):
        return Path(os.environ["ORACLE_ADB"])
    found = shutil.which("adb")
    if found:
        return Path(found)
    return Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk" / "platform-tools" / "adb.exe"


ADB = _find_adb()

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(record: dict) -> None:
    SESSION.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def grab(path: Path, record: bool = True) -> dict:
    """One screencap to an exact path. Validated by PNG signature + IHDR
    geometry, never by exit code: on this build a failed capture can still exit
    0. Silent; `capture()` adds the printout, `agentplay` adds its own ledger."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not ADB.exists():
        raise SystemExit(f"adb not found at {ADB}")
    # Capture to bytes through a pipe, not a shell redirect: PowerShell's `>`
    # re-encodes a PNG as text (measured on this phone), and Python writing the
    # raw bytes itself avoids the whole class of problem.
    with path.open("wb") as fh:
        subprocess.run([str(ADB), "-s", SERIAL, "exec-out", "screencap", "-p"],
                       stdout=fh, stderr=subprocess.PIPE, check=False)
    data = path.read_bytes()
    if not data.startswith(PNG_SIG) or len(data) < 33:
        raise SystemExit(f"capture is not a PNG ({len(data)} bytes) - screen may be secure")
    if data[12:16] != b"IHDR":
        raise SystemExit("PNG has no IHDR - capture corrupt")
    w, h = struct.unpack(">II", data[16:24])
    rec = {
        "type": "shot",
        "ts": now(),
        "file": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "width": w,
        "height": h,
    }
    if record:
        log(rec)
    return rec


def capture(label: str = "shot") -> dict:
    """One frame into kb/session, logged. Kept for the live loop."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rec = grab(SESSION / f"{stamp}_{label}.png")
    print(f"shot  {rec['file']}")
    print(f"      {rec['width']}x{rec['height']}, {rec['bytes']:,} bytes")
    print(f"      sha256 {rec['sha256']}")
    return rec


def resolve(query: str, rows: list[dict]) -> dict | None:
    """Name first, then description text (the 13 cards with no localization key
    can still be identified by their on-screen wording)."""
    q = query.strip().lower()
    if not q:
        return None
    exact = [r for r in rows if (r.get("name") or "").lower() == q]
    if exact:
        return exact[0]
    part = [r for r in rows if q in (r.get("name") or "").lower()]
    if len(part) == 1:
        return part[0]
    if part:  # prefer the shortest name, then the lowest id
        return min(part, key=lambda r: (len(r["name"]), r["game_id"]))
    bytext = [r for r in rows if q in (r.get("text") or "").lower()]
    if len(bytext) == 1:
        return bytext[0]
    if bytext:
        return min(bytext, key=lambda r: (len(r.get("text") or ""), r["game_id"]))
    return None


def rank(queries: list[str]) -> list[dict]:
    rows = C.build_rows()
    b = S.Build()
    hand, missing = [], []
    for q in queries:
        r = resolve(q, rows)
        if r is None:
            missing.append(q)
            continue
        up = S.Upgrade(r["id"], r.get("name") or r["id"],
                       tuple(S.Op(o["stat"], o["mode"], float(o["value"])) for o in r["ops"]))
        hand.append({
            "query": q,
            "game_id": r["game_id"],
            "name": r.get("name") or r["name_key"] or r["id"],
            "weapon": r["_weapon"],
            "weight": r["weight"],
            "props": [C.prop_text(p) for p in r.get("props") or ()],
            "ops": r["ops"],
            "priced": bool(r["ops"]),
            "score": round(S.score(b, up), 6),
            "why": S.explain(b, up) if up.ops else "unpriced by the model - decide on the description",
        })
    if missing:
        print(f"not resolved: {missing}")
    if not hand:
        return hand
    hand.sort(key=lambda h: -h["score"])
    print(f"{'#':<3}{'card':<26}{'props':<34}{'score':>8}  priced  reason")
    for i, h in enumerate(hand, 1):
        props = ", ".join(h["props"])[:32] or "-"
        print(f"{i:<3}{h['name'][:24]:<26}{props:<34}{h['score']:>+8.3f}  "
              f"{'yes' if h['priced'] else 'no ':<6}  {h['why']}")
    priced = sum(1 for h in hand if h["priced"])
    log({"type": "hand", "ts": now(), "offers": hand, "priced": priced, "total": len(hand)})
    print(f"\n{priced}/{len(hand)} offers priced by the model"
          + ("" if priced else " - the advisor abstains on this hand"))
    return hand


def show(queries: list[str]) -> None:
    rows = C.build_rows()
    for q in queries:
        r = resolve(q, rows)
        if r is None:
            print(f"{q!r}: no card matches")
            continue
        print(f"#{r['game_id']}  {r.get('name') or r['name_key']}")
        print(f"  weapon {r['_weapon']}  weight {r['weight']}  unlock lvl {r.get('unlock_level')}")
        print(f"  text   {r.get('text')}")
        print(f"  props  {', '.join(C.prop_text(p) for p in r.get('props') or ()) or '-'}")
        print(f"  ops    {C.op_text(r['ops']) or 'unpriced'}")
        if (r.get("central_ban") or 0) > 0:
            print("  banned in GlobalDefense")


def pick(name: str) -> None:
    rows = C.build_rows()
    r = resolve(name, rows)
    rec = {"type": "pick", "ts": now(), "query": name,
           "game_id": r["game_id"] if r else None,
           "name": (r.get("name") if r else None), "resolved": bool(r)}
    log(rec)
    print(f"recorded pick: {rec['name'] or name} (card {rec['game_id']})")


def report() -> Path:
    """One self-contained page: every screenshot, what was read off it, the
    scores, and what was taken. This is the visible proof artefact."""
    if not LOG.exists():
        raise SystemExit("no session log yet")
    recs = [json.loads(line) for line in LOG.read_text(encoding="utf-8").splitlines()]
    shots = [r for r in recs if r["type"] == "shot"]
    hands = [r for r in recs if r["type"] == "hand"]
    picks = [r for r in recs if r["type"] == "pick"]

    out = [
        "<!doctype html><meta charset='utf-8'><title>Oracle session</title>",
        "<style>body{font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;background:#14161a;"
        "color:#e6e6e6;margin:0;padding:20px}h1{font-size:18px}h2{font-size:14px;color:#9fb0c6;"
        "text-transform:uppercase;letter-spacing:.04em;margin:24px 0 8px}"
        "table{border-collapse:collapse}td,th{padding:4px 10px;border-bottom:1px solid #232a33;"
        "text-align:left}th{color:#9fb0c6;font-size:12px}.pos{color:#8ce99a}.neg{color:#ff8787}"
        ".zero{color:#6b7280}code{color:#9ad2ff}img{max-width:340px;border:1px solid #2c333d;"
        "border-radius:8px}</style>",
        "<h1>Rogue Defender — live advisor session</h1>",
        f"<p>{len(shots)} screenshots · {len(hands)} hands read · {len(picks)} picks recorded. "
        f"Scores come from <code>kb/upgrades.json</code> only; a card with no model op is "
        f"reported as unpriced rather than given a made-up number.</p>",
    ]
    for i, s in enumerate(shots):
        hands_after = [h for h in hands if h["ts"] >= s["ts"]]
        out.append(f"<h2>shot {i + 1} — {s['ts']}</h2>")
        out.append(f"<img src='{Path(s['file']).name}'>")
        out.append(f"<p><code>{s['file']}</code> · {s['width']}x{s['height']} · "
                   f"sha256 <code>{s['sha256'][:24]}…</code></p>")
        if hands_after:
            h = hands_after[0]
            out.append("<table><tr><th>#</th><th>card read</th><th>engine props</th>"
                       "<th>score</th><th>model ops</th></tr>")
            for j, o in enumerate(h["offers"], 1):
                cls = "pos" if o["score"] > 1e-9 else ("neg" if o["score"] < -1e-9 else "zero")
                ops = ", ".join(f"{x['stat']} x{x['value']:.2f}" if x["mode"] == "mul"
                                else f"{x['stat']} {x['value']:+.2f}" for x in o["ops"]) or "unpriced"
                out.append(f"<tr><td>{j}</td><td>{o['name']}</td>"
                           f"<td><code>{', '.join(o['props']) or '-'}</code></td>"
                           f"<td class='{cls}'>{o['score']:+.3f}</td><td><code>{ops}</code></td></tr>")
            out.append("</table>")
    if picks:
        out.append("<h2>what was taken</h2><table><tr><th>time</th><th>card</th></tr>")
        for p in picks:
            out.append(f"<tr><td>{p['ts']}</td><td>{p['name'] or p['query']}</td></tr>")
        out.append("</table>")
    path = SESSION / "report.html"
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {path} ({path.stat().st_size:,} bytes)")
    return path


def dump_log() -> None:
    if not LOG.exists():
        print("no session log yet")
        return
    width = 0
    for line in LOG.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        t = rec["type"]
        if t == "shot":
            print(f"{rec['ts']}  shot  {rec['file']}  {rec['sha256'][:16]}...  {rec['width']}x{rec['height']}")
        elif t == "hand":
            print(f"{rec['ts']}  hand  {rec['priced']}/{rec['total']} priced")
            for h in rec["offers"]:
                print(f"            {h['score']:+.3f}  {h['name']}  ({', '.join(h['props']) or '-'})")
        elif t == "pick":
            print(f"{rec['ts']}  pick  {rec['name'] or rec['query']}")
    print(f"\nlog: {LOG}")


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "shot":
        capture(rest[0] if rest else "shot")
    elif cmd == "rank":
        if not rest:
            raise SystemExit('usage: live.py rank "Card A" "Card B" "Card C"')
        rank(rest)
    elif cmd == "show":
        show(rest)
    elif cmd == "pick":
        if not rest:
            raise SystemExit('usage: live.py pick "Card Name"')
        pick(" ".join(rest))
    elif cmd == "log":
        dump_log()
    elif cmd == "report":
        report()
    elif cmd == "panel":
        # one command for a decision screen: capture, look for orb art, then the
        # weighted prior.  Imports are local: art.py and pool.py import live.
        import art as A  # noqa: PLC0415
        import pool as P  # noqa: PLC0415
        rec = capture("panel")
        frame = str(ROOT / rec["file"])
        A.match(frame)
        if rest:
            print()
            P.main(rest)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `engine/pool.py`  (152 lines)

Weighted candidate prior for a blind offer, from the decoded draw model

```python
"""Weighted candidate prior for a blind offer, from the decoded draw model.

What this is: the game's own draw weights, applied to the weapons you tell it you
are holding, printed as relative odds over the cards that are still eligible.

What this is NOT: identity. On an Elite Loot screen the five orbs are
indistinguishable, so this cannot say which card is behind which orb. It says how
likely each card is to be in the draw at all, which is what a blind pick is
actually gambling on.

The decoded model (README "How the three offers are drawn"):
    rogue card weight = ceil(_weight * (originMax - taken) * mult)
    mult = 0 if the card's weapon is not active; the god weapon gets the full
           getWeaponMultiply(w); otherwise getWeaponMultiply(w) / (weaponStage + 1)
So with a per-weapon multiplier of 1 (the default when `_weaponWeightMultiplier`
has no entry), relative weight inside a weapon is proportional to `_weight`, and
cards of a weapon you do not hold are weight 0.

Inputs it cannot know on its own, stated rather than assumed:
    --weapons   which weapons you hold this run (otherwise nothing is eligible)
    --taken     cards already taken (each copy taken reduces `originMax - taken`)
    --god       the weapon on god status (gets the undivided multiplier)
    --stage     weapon stage, which divides every non-god weapon's multiplier

  python engine/pool.py --weapons "Focus Laser,Mortar"
  python engine/pool.py --weapons "Focus Laser,Mortar" --taken "Laser Boost" --top 15
  python engine/pool.py --weapons "Beam" --mode global_defense
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402
import live as L  # noqa: E402


def weapon_index(rows: list[dict]) -> dict[str, int]:
    """Accept either the in-game display name ("Focus Laser") or the engine's
    internal enum name ("Plasma") for each weapon id."""
    import json
    enums = json.loads((L.ROOT / "kb" / "enums.json").read_text(encoding="utf-8"))["enums"]
    internal = {v: k for k, v in enums["WeaponEnum"].items()}
    out: dict[str, int] = {}
    for r in rows:
        t = r.get("type")
        if not t or not r.get("name"):
            continue
        if r["game_id"] == t:          # the weapon's own card names the weapon
            out[r["name"].lower()] = t
        if t in internal:
            out.setdefault(internal[t].lower(), t)
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weapons", default="", help='comma-separated, e.g. "Focus Laser,Mortar"')
    ap.add_argument("--taken", default="", help="comma-separated card names already taken")
    ap.add_argument("--god", default="", help="weapon on god status (undivided multiplier)")
    ap.add_argument("--stage", type=int, default=0)
    ap.add_argument("--mode", default="", help="'global_defense' excludes central-ban cards")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--base", default="Turret",
                    help="the weapon every run starts with (always eligible); '' to disable")
    a = ap.parse_args(argv)

    rows = C.build_rows()
    widx = weapon_index(rows)
    if not a.weapons:
        print("which weapons are you holding? pass --weapons \"Name,Name\"")
        print("  known:", ", ".join(sorted({v for v in widx})))
        return 2

    active: dict[int, str] = {}
    for part in a.weapons.split(","):
        key = part.strip().lower()
        if not key:
            continue
        if key not in widx:
            print(f"unknown weapon {part!r}; known: {', '.join(sorted(widx))}")
            return 2
        active[widx[key]] = part.strip()

    taken: set[int] = set()
    unknown_taken: list[str] = []
    for part in (a.taken.split(",") if a.taken else ()):
        r = L.resolve(part, rows)
        if r is None:
            unknown_taken.append(part)
        else:
            taken.add(r["game_id"])

    god = widx.get(a.god.strip().lower()) if a.god else None
    if a.base:
        base_id = widx.get(a.base.strip().lower())
        if base_id is not None:
            active.setdefault(base_id, a.base.strip())

    pool, excluded = [], {"other weapon": 0, "taken": 0, "central ban": 0}
    for r in rows:
        t = r.get("type")
        # A weapon's own card (game_id == type) is the acquisition card. Observed
        # live: "Thunder Core — New" was offered alongside rogue cards of weapons
        # already held, so acquisition cards are eligible even for weapons you do
        # not hold. Everything else is gated on holding that weapon.
        acquisition = r["game_id"] == t
        if t not in active and not acquisition:
            excluded["other weapon"] += 1
            continue
        if r["game_id"] in taken:
            excluded["taken"] += 1
            continue
        if a.mode == "global_defense" and (r.get("central_ban") or 0) > 0:
            excluded["central ban"] += 1
            continue
        mult = 1.0
        if god is not None and t != god:
            mult = 1.0 / (a.stage + 1)
        w = float(r.get("weight") or 1) * mult
        pool.append((w, r, "weapon-new" if acquisition else "card"))

    if not pool:
        print("no eligible cards - check --weapons")
        return 1
    total = sum(w for w, _, _ in pool)
    pool.sort(key=lambda t: (-t[0], t[1]["game_id"]))
    print(f"weapons: {', '.join(active.values())} | god {a.god or '-'} | stage {a.stage} "
          f"| mode {a.mode or 'normal'}")
    print(f"eligible {len(pool)} cards | excluded {excluded} | "
          f"taken {sorted(taken) if taken else 'none'}")
    if unknown_taken:
        print(f"  unresolved --taken entries (ignored, not guessed): {unknown_taken}")
    print(f"\n{'#':<4}{'card':<28}{'weapon':<26}{'kind':<11}{'w':>6}{'p':>9}  props")
    for i, (w, r, kind) in enumerate(pool[:a.top], 1):
        props = ", ".join(C.prop_text(p) for p in r.get("props") or ()) or "-"
        print(f"{i:<4}{(r.get('name') or r['id'])[:26]:<28}{r['_weapon'][:24]:<26}"
              f"{kind:<11}{w:>6.1f}{w / total:>8.1%}  {props[:40]}")
    print("\nthis is the draw prior, not identity: the orbs carry no information "
          "until one is touched.")
    L.log({"type": "pool", "ts": L.now(), "weapons": list(active.values()),
           "god": a.god or None, "stage": a.stage, "mode": a.mode or None,
           "eligible": len(pool), "taken": sorted(taken),
           "top": [r["game_id"] for _, r, _ in pool[:a.top]]})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `engine/score.py`  (267 lines)

Advisor scoring model

```python
"""Advisor scoring model.

Game-agnostic. Given the player's current build and a set of candidate
upgrades, rank the offers by marginal value.

Design notes
------------
* Everything is scored in LOG space. Multiplicative upgrades then add, which
  makes "+15% damage" comparable to "+10% attack speed" without hand-tuned
  fudge factors, and makes stacking order-independent.
* The weapon terms multiply, so they add in log space too: +1 projectile is a
  multiplier on hits per second, penetration is a multiplier on targets per
  projectile, and radius is a multiplier on the crowd one blast covers. The
  card data gives no base counts, so the base is 1 projectile, 1 target and
  1.0 radius, and each card is priced as a multiple of that. The base is
  labelled, not hidden: see BASE_ASSUMPTION below.
* Capped stats (crit chance) are clamped when applied, so an upgrade that
  overflows the cap correctly scores ~0 instead of scoring full.
* Diminishing returns fall out of the maths: EHP = HP*(1 + armor/K), so the
  nth point of armor is worth a smaller percentage than the first.
  No special-casing.
* Stats with zero weight (e.g. economy when you're not farming) contribute
  nothing, which is the honest answer.

Weights are the one place a human opinion enters. Defaults assume a
survival-first roguelite; retune per game in WEIGHTS.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Iterable, Mapping, Sequence

# --- stat model -------------------------------------------------------------

DEFAULTS: dict[str, float] = {
    "damage": 10.0,       # per hit, per projectile
    "attack_speed": 1.0,  # shots per second
    "crit_chance": 0.05,  # 0..1
    "crit_mult": 1.5,     # damage multiplier on crit
    "projectiles": 1.0,   # hits per shot: bullets, missiles, drones, fields
    "penetration": 0.0,   # extra targets each projectile passes through
    "area": 1.0,          # effect radius as a multiple of the base radius
    "hp": 100.0,
    "armor": 0.0,         # armor POINTS; reduction = armor/(armor+K)
    "regen": 0.0,         # hp per second
    "economy": 1.0,       # gold / xp multiplier
}

CAPS: dict[str, float] = {
    "crit_chance": 1.0,
}

# The card data never states how many bullets, targets or pixels a weapon starts
# with, so the model starts every weapon at one of each and prices a card as the
# ratio (base + N) / base. That is exact for "+1 bullet" only when the weapon
# fires one; on a weapon that already fires three, the same card is worth less.
# Direction is right either way, size is an upper bound.
BASE_ASSUMPTION: str = "1 projectile, 1 target per projectile, 1.0 radius"

# Armor constant. Reduction = armor/(armor+K), so EHP = hp*(1+armor/K):
# each point adds a fixed absolute amount but a shrinking percentage —
# genuine diminishing returns, no arbitrary cap needed.
ARMOR_K: float = 100.0

# A blast covers area, so the enemies it catches scale with radius squared. The
# model uses the radius percentage linearly (exponent 1), which is the LOW end of
# that range: an area card is priced at the smallest gain the geometry allows, so
# it is never the card the advisor overvalues. Raise it to 2.0 for the dense-crowd
# case if you want the other end.
AREA_EXPONENT: float = 1.0

# Objective weights. dps dominates, ehp is close behind, economy only matters
# if you are still farming, sustain is a tiebreaker. `clear` is crowd throughput:
# single-target dps times the targets each projectile reaches (penetration and
# area). Most of a wave is trash, but bosses pay the bills, so it is weighted
# below single-target dps rather than beside it.
WEIGHTS: dict[str, float] = {
    "dps": 1.0,
    "ehp": 0.7,
    "econ": 0.25,
    "sustain": 0.1,
    "clear": 0.35,
}


@dataclass(frozen=True)
class Op:
    """One effect of one upgrade."""

    stat: str
    mode: str  # "add" | "mul"
    value: float


@dataclass(frozen=True)
class Upgrade:
    id: str
    name: str
    ops: tuple[Op, ...]
    rarity: str = "common"
    tags: tuple[str, ...] = ()
    cost: float = 0.0  # picks/gold; 0 = free pick
    weight: float = 1.0  # the game's own draw weight, when the KB knows it
    central_ban: int = 0  # >0 means the game bans it in GlobalDefense

    def __post_init__(self) -> None:
        for op in self.ops:
            if op.mode not in ("add", "mul"):
                raise ValueError(f"{self.id}: bad mode {op.mode!r}")
            if op.stat not in DEFAULTS:
                raise ValueError(f"{self.id}: unknown stat {op.stat!r}")


@dataclass
class Build:
    stats: dict[str, float] = field(default_factory=lambda: dict(DEFAULTS))

    def get(self, stat: str) -> float:
        return self.stats.get(stat, DEFAULTS[stat])


# --- derived quantities -----------------------------------------------------

def dps(b: Build) -> float:
    """Damage per second into ONE target."""
    crit_amp = 1.0 + min(b.get("crit_chance"), CAPS["crit_chance"]) * (
        b.get("crit_mult") - 1.0
    )
    return (
        b.get("damage")
        * b.get("attack_speed")
        * b.get("projectiles")
        * crit_amp
    )


def area_factor(b: Build) -> float:
    """How many times more of a crowd one blast covers than at base radius."""
    return max(b.get("area"), 1e-9) ** AREA_EXPONENT


def targets(b: Build) -> float:
    """Targets one projectile reaches: itself, plus whatever it passes through,
    times the crowd a single blast covers."""
    return (1.0 + max(b.get("penetration"), 0.0)) * area_factor(b)


def clear(b: Build) -> float:
    """Crowd throughput: single-target dps times targets per projectile."""
    return dps(b) * targets(b)


def ehp(b: Build) -> float:
    return b.get("hp") * (1.0 + max(b.get("armor"), 0.0) / ARMOR_K)


def sustain(b: Build) -> float:
    # regen as a fraction of max hp per second; a full heal pool is ~1.0
    return 1.0 + b.get("regen") / max(b.get("hp"), 1e-9)


def objective(b: Build, weights: Mapping[str, float] = WEIGHTS) -> float:
    """Log of the weighted objective. Higher is better; differences are scores."""
    parts = {
        "dps": max(dps(b), 1e-9),
        "ehp": max(ehp(b), 1e-9),
        "econ": max(b.get("economy"), 1e-9),
        "sustain": max(sustain(b), 1e-9),
        "clear": max(clear(b), 1e-9),
    }
    return sum(weights.get(k, 0.0) * math.log(v) for k, v in parts.items())


# --- application ------------------------------------------------------------

def apply(b: Build, ops: Iterable[Op]) -> Build:
    """Return a new Build with ops applied, clamping capped stats."""
    stats = dict(b.stats)
    for op in ops:
        cur = stats.get(op.stat, DEFAULTS[op.stat])
        new = cur + op.value if op.mode == "add" else cur * op.value
        if op.stat in CAPS:
            new = min(new, CAPS[op.stat])
        stats[op.stat] = new
    return Build(stats)


def score(b: Build, up: Upgrade, weights: Mapping[str, float] = WEIGHTS) -> float:
    """Marginal value of taking `up` now, in log units. ~0 means no gain."""
    after = apply(b, up.ops)
    return objective(after, weights) - objective(b, weights)


def rank(
    b: Build,
    offers: Sequence[Upgrade],
    weights: Mapping[str, float] = WEIGHTS,
) -> list[tuple[Upgrade, float]]:
    """Offers sorted best-first by marginal value (or value per cost if priced)."""
    scored = []
    for up in offers:
        s = score(b, up, weights)
        # free picks: rank by raw gain. priced: rank by gain per unit cost.
        key = s if up.cost <= 0 else s / up.cost
        scored.append((up, s, key))
    scored.sort(key=lambda t: t[2], reverse=True)
    return [(up, s) for up, s, _ in scored]


def rank_offers(
    b: Build,
    offers: Sequence[Upgrade],
    *,
    mode: str | None = None,
    weights: Mapping[str, float] = WEIGHTS,
) -> list[tuple[Upgrade, float]]:
    """Rank one real in-battle hand of offers.

    Two rules read straight out of the shipped bytecode:

    * In GlobalDefense, `BattleRougePool.initOriginPool` skips any card whose
      `_centralBanCard` is truthy, so such a card can never be offered there.
    * When two offers are worth exactly the same to the model, the game's own
      draw weight decides which you will see more often, so it breaks the tie.
      It never overrides a real difference in value.
    """
    pool = [u for u in offers if not (mode == "global_defense" and u.central_ban > 0)]
    scored = [(u, score(b, u, weights)) for u in pool]
    scored.sort(key=lambda t: (t[1], t[0].weight), reverse=True)
    return [(u, s) for u, s in scored]


def explain(b: Build, up: Upgrade, weights: Mapping[str, float] = WEIGHTS) -> str:
    """One-line human justification for a pick."""
    before, after = b, apply(b, up.ops)
    deltas = []
    for name, fn in (("dps", dps), ("ehp", ehp), ("crowd", clear),
                     ("econ", lambda x: x.get("economy"))):
        a, z = fn(before), fn(after)
        if abs(z - a) > 1e-9:
            deltas.append(f"{name} {a:.1f}->{z:.1f} ({(z / a - 1) * 100:+.1f}%)")
    return f"{up.name}: " + ", ".join(deltas) if deltas else f"{up.name}: no measurable gain"


# --- convenience ------------------------------------------------------------

def add(stat: str, value: float) -> Op:
    return Op(stat, "add", value)


def mul(stat: str, value: float) -> Op:
    return Op(stat, "mul", value)


def _with(b: Build, **kw: float) -> Build:
    return Build({**b.stats, **kw})


__all__ = [
    "Build", "Op", "Upgrade", "DEFAULTS", "CAPS", "WEIGHTS", "ARMOR_K",
    "AREA_EXPONENT",
    "add", "mul", "apply", "score", "rank", "rank_offers", "explain",
    "dps", "ehp", "clear", "targets", "area_factor", "objective", "_with",
    "replace",
]
```

## `engine/test_agentplay.py`  (235 lines)

Offline checks for engine/agentplay.py

```python
"""Offline checks for engine/agentplay.py. No phone, no input.

The device is replaced by two fakes: `grab` copies one generated PNG, and `adb`
records its arguments and returns canned dumpsys output. So the guards, the
coordinate math and the whole tap path run for real, and nothing is sent.

  python engine/test_agentplay.py
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agentplay as A  # noqa: E402

FAILS: list[str] = []
CALLS: list[tuple] = []
GAME = "com.cyberjoy.x3/com.unity3d.player.UnityPlayerActivity"
FG = GAME
FG7 = GAME
SRC = A.ROOT / "local-only" / "agent-play-test" / "src.png"
TEST_OUT = A.ROOT / "local-only" / "agent-play-test"


def check(name: str, cond: bool, detail: str = "") -> None:
    print(f"  {'ok  ' if cond else 'FAIL'} {name} {detail if not cond else ''}")
    if not cond:
        FAILS.append(name)


def fake_grab(path: Path, record: bool = True) -> dict:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SRC, path)
    data = path.read_bytes()
    w, h = struct.unpack(">II", data[16:24])
    return {"type": "shot", "ts": A.L.now(), "bytes": len(data),
            "file": str(path.relative_to(A.ROOT)), "width": w, "height": h,
            "sha256": hashlib.sha256(data).hexdigest()}


def fake_adb(*args, timeout: float = 30.0):
    CALLS.append(args)
    if args[:2] == ("shell", "wm"):
        return "Physical size: 1080x2316"
    if args[:3] == ("shell", "dumpsys", "window") and len(args) > 3:
        return (f"Display: mDisplayId=0\n mCurrentFocus=Window{{1 2 {FG}}}\n"
                f"Display: mDisplayId=7\n mCurrentFocus=Window{{3 4 {FG7}}}")
    if args[:2] == ("shell", "dumpsys") and args[2] == "window":
        return f"mCurrentFocus=Window{{1 2 {FG}}}"
    if args[:3] == ("shell", "dumpsys", "display"):
        return "mDisplayId=0\nmDisplayId=7"
    if args[:3] == ("shell", "dumpsys", "SurfaceFlinger"):
        return ('Display 111 (HWC display 0): displayName=""\n'
                'Display 222 (Virtual display): displayName="scrcpy"')
    return ""


def fake_capture(path: Path, display: int) -> dict:
    return fake_grab(path)


def run(argv: list[str]) -> str:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        A.main(argv)
    return out.getvalue()


def fresh_state() -> None:
    A.write_state({"preview_w": 620, "preview_h": 1330,
                   "native_w": 1080, "native_h": 2316,
                   "foreground": GAME, "epoch": time.time()})


def main() -> int:
    global FG
    if TEST_OUT.exists():
        shutil.rmtree(TEST_OUT)
    TEST_OUT.mkdir(parents=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi",
                    "-i", "color=c=black:s=1080x2316:d=1", "-frames:v", "1", str(SRC)],
                   check=True)

    A.OUT = TEST_OUT
    A.STATE = TEST_OUT / "state.json"
    A.LEDGER = TEST_OUT / "actions.jsonl"
    A.SERIAL = "fake-device"
    A.L.SERIAL = "fake-device"
    A.L.grab = fake_grab
    A.capture_to = fake_capture
    A.adb = fake_adb

    print("1. display-0 and stale-preview guards")
    try:
        A.main(["tap", "1", "2"])
        check("display 0 without the flag is refused", False)
    except SystemExit as e:
        check("display 0 without the flag is refused", "owner" in str(e))
    fresh_state()
    out = run(["tap", "310", "1030", "--preview", "--yes-display0", "--dry-run"])
    check("fresh preview maps 310,1030 -> 540,1794", "tap 540 1794" in out)
    A.STATE.write_text(json.dumps({"preview_w": 620, "preview_h": 1330,
                                   "epoch": time.time() - 60}))
    try:
        A.main(["tap", "310", "1030", "--preview", "--yes-display0"])
        check("stale preview is refused", False)
    except SystemExit as e:
        check("stale preview is refused", "60s old" in str(e))
    fresh_state()
    try:
        A.main(["tap", "310", "1030", "--preview", "--display", "7"])
        check("display mismatch is refused", False)
    except SystemExit as e:
        check("display mismatch is refused", "comes from display 0" in str(e))
    fresh_state()
    FG = "com.facebook.katana/com.facebook.katana.LoginActivity"
    try:
        A.main(["tap", "310", "1030", "--preview", "--yes-display0"])
        check("a foreground change is refused", False)
    except SystemExit as e:
        check("a foreground change is refused", "screen changed" in str(e))
    FG = GAME

    print("1b. last-moment check (change during the before-frame)")
    fresh_state()
    CALLS.clear()
    real_capture = A.capture_to

    def flip_capture(path, display):
        global FG
        rec = real_capture(path, display)
        FG = "com.facebook.katana/com.facebook.katana.LoginActivity"
        return rec

    A.capture_to = flip_capture
    try:
        A.main(["key", "BACK", "--yes-display0"])
        check("a change during the before-frame is refused", False)
    except SystemExit as e:
        check("a change during the before-frame is refused", "screen changed before" in str(e))
    A.capture_to = real_capture
    FG = GAME
    check("nothing was sent", not [c for c in CALLS if c[:3] == ("shell", "input", "keyevent")])

    print("2. tap path (fake device)")
    CALLS.clear()
    fresh_state()
    out = run(["tap", "310", "1030", "--preview", "--yes-display0", "--label", "unit"])
    sent = [c for c in CALLS if c[:3] == ("shell", "input", "tap")]
    check("one tap is sent at the mapped point",
          sent == [("shell", "input", "tap", "540", "1794")])
    check("a before frame and an after frame are written",
          len(list(TEST_OUT.glob("*_before-unit.png"))) == 1
          and len(list(TEST_OUT.glob("*_after-unit.png"))) == 1)
    last = json.loads(A.LEDGER.read_text(encoding="utf-8").splitlines()[-1])
    check("the action is logged with both hashes",
          last["type"] == "action" and bool(last["before_sha"]) and bool(last["after_sha"]))
    check("identical frames report no change", last["mean"] == 0.0 and last["max"] == 0)

    print("3. shot, preview and state")
    out = run(["shot", "--name", "unit"])
    check("preview is 620x1330", "620x1330" in out)
    st = json.loads(A.STATE.read_text(encoding="utf-8"))
    check("state points at the new preview", st["preview_w"] == 620 and st["preview_h"] == 1330)
    check("a JPEG exists", (A.ROOT / st["preview"]).exists())

    print("4. key needs the display-0 flag too")
    try:
        A.main(["key", "BACK"])
        check("key without the flag is refused", False)
    except SystemExit as e:
        check("key without the flag is refused", "owner" in str(e))

    print("5. swipe and key send the expected input")
    CALLS.clear()
    run(["swipe", "10", "20", "30", "40", "--yes-display0"])
    check("swipe sends the four points and the duration",
          ("shell", "input", "swipe", "10", "20", "30", "40", "300") in CALLS)
    CALLS.clear()
    run(["key", "BACK", "--yes-display0"])
    check("key sends keyevent BACK",
          ("shell", "input", "keyevent", "BACK") in CALLS)

    print("6. private display")
    CALLS.clear()
    out = run(["shot", "--display", "7", "--name", "bg"])
    st = json.loads(A.STATE.read_text(encoding="utf-8"))
    check("shot stores the display", st.get("display") == 7)
    check("the private preview is 620x1330", "620x1330" in out)
    out = run(["tap", "310", "1030", "--preview", "--display", "7", "--label", "bg"])
    check("a private-display tap is sent with -d 7",
          ("shell", "input", "-d", "7", "tap", "540", "1794") in CALLS)
    last = json.loads(A.LEDGER.read_text(encoding="utf-8").splitlines()[-1])
    check("the ledger records display 7", last["display"] == 7)
    check("the ledger has both hashes", bool(last["before_sha"]) and bool(last["after_sha"]))
    out = run(["wait", "--display", "7", "--timeout", "3"])
    st = json.loads(A.STATE.read_text(encoding="utf-8"))
    check("wait keeps display 7", st.get("display") == 7)
    out = run(["tap", "310", "1030", "--preview", "--display", "7", "--dry-run"])
    check("a preview tap after wait works", "tap 540 1794" in out)
    CALLS.clear()
    run(["key", "BACK", "--display", "7"])
    check("key on display 7 sends -d 7",
          ("shell", "input", "-d", "7", "keyevent", "BACK") in CALLS)
    CALLS.clear()
    run(["swipe", "10", "20", "30", "40", "--display", "7"])
    check("swipe on display 7 sends -d 7",
          ("shell", "input", "-d", "7", "swipe", "10", "20", "30", "40", "300") in CALLS)
    try:
        A.main(["tap", "1", "2", "--display", "9"])
        check("a missing display is refused", False)
    except SystemExit as e:
        check("a missing display is refused", "does not exist" in str(e))

    if FAILS:
        print(f"\n{len(FAILS)} failed: {', '.join(FAILS)}")
        return 1
    print("\nall assertions passed")
    shutil.rmtree(TEST_OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

## `engine/test_score.py`  (211 lines)

Assertions for the scoring model

```python
"""Assertions for the scoring model. Stdlib only, runs on Python 3.15.

Each test encodes a property the advisor must get right. If one fails, the
advisor is giving bad advice, not just "a test failed".
"""

from __future__ import annotations

import math
import sys

import score as S
from score import (
    ARMOR_K, Build, Upgrade, add, apply, dps, ehp, explain, mul, rank, score,
    _with,
)

FAILS: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if cond:
        print(f"  ok   {name}")
    else:
        print(f"  FAIL {name} {detail}")
        FAILS.append(name)


def main() -> int:
    b = Build()

    print("1. flat damage beats crit at low base damage")
    flat = Upgrade("d5", "+5 damage", (add("damage", 5),))
    crit = Upgrade("c10", "+10% crit", (add("crit_chance", 0.10),))
    check(
        "+5 dmg outranks +10% crit at 10 base damage",
        score(b, flat) > score(b, crit),
        f"{score(b, flat):.4f} vs {score(b, crit):.4f}",
    )

    print("2. crit at cap scores ~zero")
    capped = _with(b, crit_chance=1.0)
    check(
        "+10% crit at 100% crit is worthless",
        abs(score(capped, crit)) < 1e-9,
        f"{score(capped, crit):.3e}",
    )

    print("3. additive vs multiplicative flips with base value")
    m15 = Upgrade("m", "+15% damage", (mul("damage", 1.15),))
    a5 = Upgrade("a", "+5 damage", (add("damage", 5),))
    low = _with(b, damage=10.0)
    high = _with(b, damage=100.0)
    check("at 10 dmg, +5 flat wins", score(low, a5) > score(low, m15),
          f"{score(low, a5):.4f} vs {score(low, m15):.4f}")
    check("at 100 dmg, +15% mul wins", score(high, m15) > score(high, a5),
          f"{score(high, m15):.4f} vs {score(high, a5):.4f}")

    print("4. armor has diminishing percentage returns")
    first = score(_with(b, armor=0.0), Upgrade("x", "+10 armor", (add("armor", 10),)))
    tenth = score(_with(b, armor=100.0), Upgrade("x", "+10 armor", (add("armor", 10),)))
    check("first 10 armor > eleventh 10 armor", first > tenth * 1.5,
          f"{first:.4f} vs {tenth:.4f}")
    check("ehp formula sane", abs(ehp(_with(b, armor=100.0)) - 200.0) < 1e-9,
          str(ehp(_with(b, armor=100.0))))

    print("5. log-space additivity")
    up_a = Upgrade("da", "+15% dmg", (mul("damage", 1.15),))
    up_b = Upgrade("hb", "+15% hp", (mul("hp", 1.15),))
    s1, s2 = score(b, up_a), score(b, up_b)
    both = apply(apply(b, up_a.ops), up_b.ops)
    from score import objective
    combined = objective(both) - objective(b)
    check("score(A)+score(B) == score(A,B)", abs(s1 + s2 - combined) < 1e-9,
          f"{s1 + s2:.9f} vs {combined:.9f}")

    print("6. rank + explain")
    offers = [flat, crit, m15]
    order = rank(b, offers)
    check("rank returns all offers", len(order) == 3, str(len(order)))
    check("rank is sorted descending",
          all(order[i][1] >= order[i + 1][1] for i in range(len(order) - 1)))
    text = explain(b, m15)
    check("explain names the stat", "dps" in text, text)

    print("7. cost-aware ranking")
    free_cheap = Upgrade("cheap", "+10% dmg", (mul("damage", 1.10),), cost=0.0)
    free_rich = Upgrade("rich", "+30% dmg", (mul("damage", 1.30),), cost=0.0)
    check("free picks: bigger gain first", rank(b, [free_cheap, free_rich])[0][0].id == "rich",
          rank(b, [free_cheap, free_rich])[0][0].id)
    paid_cheap = Upgrade("cheap", "+10% dmg", (mul("damage", 1.10),), cost=1.0)
    paid_rich = Upgrade("rich", "+30% dmg", (mul("damage", 1.30),), cost=5.0)
    check("priced picks: value-per-cost first", rank(b, [paid_cheap, paid_rich])[0][0].id == "cheap",
          rank(b, [paid_cheap, paid_rich])[0][0].id)

    print("8. bad input rejected")
    try:
        Upgrade("bad", "x", (add("nonexistent_stat", 1),))
        check("unknown stat rejected", False)
    except ValueError:
        check("unknown stat rejected", True)

    print("9. real card data (kb/upgrades.json)")
    import kb as KB
    from score import rank_offers

    problems = KB.validate()
    check("kb validates against kb/schema.md", not problems, str(problems[:3]))

    rows = KB.rows()
    check("264 cards in the pool", len(rows) == 264, str(len(rows)))
    check("every card has a draw weight",
          all(isinstance(r.get("weight"), int) for r in rows))
    dist = {w: sum(1 for r in rows if r["weight"] == w) for w in (1, 2, 3)}
    check("draw weights are 1/2/3 and match the config",
          dist == {1: 224, 2: 2, 3: 38}, str(dist))
    check("no card claims a stack cap the data does not have",
          all(r.get("max_stacks") is None for r in rows))

    real = KB.upgrades()
    check("kb builds model objects", len(real) == 264, str(len(real)))

    named = [r for r in rows if r.get("name")]
    check("251 cards resolve an English name through the shipped SID table",
          len(named) == 251, str(len(named)))
    check("a resolved name is the game's, not a placeholder",
          rows[101]["name"] == "Volley Shot" or any(r["name"] == "Volley Shot" for r in rows),
          str(rows[101].get("name")))

    withprops = [r for r in rows if r.get("props")]
    check("every _addProps id is named by the game's own BattlePropEnum",
          len(withprops) > 0 and all(p["prop"] in KB.prop_names()
                                     for r in withprops for p in r["props"]),
          str(len(withprops)))
    check("at least one card carries a resolved property", len(withprops) >= 100, str(len(withprops)))

    scored = [u for u in real if u.ops]
    check("cards whose property maps to a model stat carry ops", len(scored) > 0, str(len(scored)))
    check("unpriceable cards carry no ops, so they score 0 instead of a guess",
          all(u.ops == () or all(o.stat in __import__("score").DEFAULTS for o in u.ops)
              for u in real))
    check("a damage card scores above zero",
          max(score(b, u) for u in scored) > 0.0,
          str(max(score(b, u) for u in scored)))
    check("a card with no priced property scores exactly zero",
          abs(score(b, next(u for u in real if not u.ops))) < 1e-12)

    heavy = [u for u in real if u.weight == 3.0][0]
    light = [u for u in real if u.weight == 1.0][0]
    check("draw weight breaks an exact tie",
          rank_offers(b, [light, heavy])[0][0].id == heavy.id,
          f"{heavy.weight} vs {light.weight}")

    banned = [u for u in real if u.central_ban > 0][0]
    allowed = [u for u in real if u.central_ban == 0][0]
    check("GlobalDefense drops banned cards",
          [u.id for u, _ in rank_offers(b, [banned, allowed], mode="global_defense")]
          == [allowed.id])
    check("the same card is not banned outside GlobalDefense",
          len(rank_offers(b, [banned, allowed])) == 2)

    print("10. weapon terms: projectiles, penetration, area")

    p2 = _with(b, projectiles=2.0)
    check("+1 projectile doubles single-target dps",
          abs(dps(p2) - 2.0 * dps(b)) < 1e-9, f"{dps(p2):.4f} vs {dps(b):.4f}")
    pen = _with(b, penetration=2.0)
    check("penetration leaves single-target dps alone",
          abs(dps(pen) - dps(b)) < 1e-9, f"{dps(pen):.4f} vs {dps(b):.4f}")
    check("+2 penetration triples crowd throughput",
          abs(S.clear(pen) - 3.0 * S.clear(b)) < 1e-9,
          f"{S.clear(pen):.4f} vs {S.clear(b):.4f}")
    area = _with(b, area=1.5)
    check("+50% radius adds 50% crowd, the linear low end",
          abs(S.clear(area) - 1.5 * S.clear(b)) < 1e-9,
          f"{S.clear(area):.4f} vs {S.clear(b):.4f}")
    check("penetration is worth less than a projectile of the same count",
          score(b, Upgrade("p", "+1 pen", (add("penetration", 1),)))
          < score(b, Upgrade("j", "+1 projectile", (add("projectiles", 1),))))
    check("a base-count-free model: default build clears as much as it dpses",
          abs(S.clear(b) - dps(b)) < 1e-9)

    volley = next(u for u in real if u.id == "card_101")
    check("Volley Shot (+1 bullet, -15% dmg) now scores positive",
          score(b, volley) > 0, f"{score(b, volley):+.4f}")
    plain_pen = next(u for u in real if u.id == "card_104")
    check("a penetration card is priced, and only on crowd",
          score(b, plain_pen) > 0
          and abs(dps(apply(b, plain_pen.ops)) - dps(b)) < 1e-9,
          f"{score(b, plain_pen):+.4f}")
    area_card = next(u for u in real if u.id == "card_110")
    check("an area card is priced", score(b, area_card) > 0, f"{score(b, area_card):+.4f}")

    checked = volley
    parts = sum(S.score(b, Upgrade("x", "x", tuple(o for o in checked.ops if o.stat in st)))
                for st in (("damage", "attack_speed", "crit_chance", "crit_mult"),
                           ("projectiles",), ("penetration",), ("area",),
                           ("hp", "armor", "regen", "economy")) if any(o.stat in st for o in checked.ops))
    check("per-term values add up to the card's score",
          abs(parts - score(b, checked)) < 1e-9, f"{parts:.9f} vs {score(b, checked):.9f}")

    print()
    if FAILS:
        print(f"FAILED: {len(FAILS)} -> {FAILS}")
        return 1
    print("all assertions passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

## `engine/weaponpaths.py`  (183 lines)

Rank the weapon card pools by what the advisor can actually price

```python
"""Rank the weapon card pools by what the advisor can actually price.

Reads the generated KB, groups the 264 cards by the weapon they belong to, and
reports where the damage lives. This is a card-pool view, not a DPS meter: the
model prices 44 of 264 cards, so the totals are a floor, never a ceiling.

  python engine/weaponpaths.py                 # one row per weapon
  python engine/weaponpaths.py --cards         # plus every priced card, per weapon
  python engine/weaponpaths.py --pool kb/my-pool.json   # rank the player's own pool

`--pool` reads the weapon list and levels taken off the phone (kb/my-pool.json)
and joins it to the card pools, so the ranking is the pool the player really has
and the sheet DPS is the one the game shows at their level.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402


def op_kind(r: dict) -> set[str]:
    return {o["stat"] for o in r.get("ops") or ()}


def main(argv: list[str]) -> int:
    rows = C.build_rows()
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(r["_weapon"], []).append(r)

    table = []
    for weapon, cards in groups.items():
        priced = [c for c in cards if c.get("ops")]
        dmg = [c for c in priced if "damage" in op_kind(c)]
        pos = [c for c in priced if (c["_score"] or 0) > 0]
        table.append({
            "weapon": weapon,
            "cards": len(cards),
            "priced": len(priced),
            "dmg": len(dmg),
            "sum": sum(c["_score"] or 0 for c in pos),
            # draw weight x score: how much damage a weapon's pool hands you per
            # offer, not just what its best card would give once.
            "wsum": sum((c["_score"] or 0) * (c.get("weight") or 0) for c in pos),
            "best": max(cards, key=lambda c: c["_score"] or 0),
            "top": sorted(cards, key=lambda c: -(c["_score"] or 0))[:3],
            "dmg_cards": sorted(dmg, key=lambda c: -(c["_score"] or 0))[:3],
            "taken": sorted(cards, key=lambda c: -(c.get("weight") or 0))[:2],
        })

    table.sort(key=lambda t: -t["wsum"])
    print(f"cards {len(rows)}  weapons {len(table)}   "
          f"priced {sum(t['priced'] for t in table)}\n")
    head = (f"{'weapon':38s} {'cards':>5} {'priced':>6} {'dmg':>4} {'sum+':>7} "
            f"{'wsum':>7}  best priced card")
    print(head)
    print("-" * len(head))
    for t in table:
        b = t["best"]
        print(f"{t['weapon'][:38]:38s} {t['cards']:5d} {t['priced']:6d} {t['dmg']:4d} "
              f"{t['sum']:+7.3f} {t['wsum']:+7.2f}  {(b.get('name') or '?')[:26]:26s} "
              f"{b['_score']:+.3f}")
    print("\nwsum = sum(score x draw weight) for the weapon's priced cards:")
    print("expected value per offer, not the ceiling.")

    print("\ntop damage cards per weapon (score, weight, unlock level):")
    for t in table[:8]:
        print(f"\n  {t['weapon']}  (sum {t['sum']:+.3f})")
        for c in t["dmg_cards"] or t["top"]:
            ops = ", ".join(f"{o['stat']} {o['mode']} {o['value']}" for o in c.get("ops") or ())
            print(f"    {(c.get('name') or '?'):26s} {c['_score']:+.3f}  w={c.get('weight')} "
                  f"lvl={c.get('unlock_level')}  {ops}")
        print("    most likely to appear: "
              + ", ".join(f"{c.get('name') or '?'} (w={c.get('weight')})" for c in t["taken"]))

    if "--pool" in argv:
        i = argv.index("--pool")
        if i + 1 >= len(argv):
            print("--pool needs a path, e.g. --pool kb/my-pool.json")
            return 2
        if not pool_rank(rows, Path(argv[i + 1])):
            return 1

    if "--cards" in argv:
        print("\nevery priced card, by weapon:")
        for t in table:
            print(f"\n  {t['weapon']}")
            for c in sorted([c for c in groups[t["weapon"]] if c.get("ops")],
                            key=lambda c: -(c["_score"] or 0)):
                print(f"    {(c.get('name') or '?'):28s} {c['_score']:+.3f}")
    return 0


def pool_rank(rows: list[dict], path: Path) -> bool:
    """Rank the weapon pool read off the phone, card by card.

    `_score` is a marginal value in log units (see engine/score.py), so a card
    that multiplies damage by m scores ln(m). The multiplier is exp(score), not
    1 + score.
    """
    try:
        pool = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"no pool file at {path} — pass a path, e.g. --pool kb/my-pool.json")
        return False
    except json.JSONDecodeError as e:
        print(f"{path} is not valid JSON: {e}")
        return False

    by_key: dict[str, list[dict]] = {}
    for r in rows:
        by_key.setdefault(r.get("_weapon_key") or r["_weapon"], []).append(r)

    entries = list(pool["weapons"])
    if pool.get("base_weapon"):
        entries.append({**pool["base_weapon"], "base": True})

    out = []
    for w in entries:
        priced = [c for c in by_key.get(w["weapon"], []) if c.get("ops")]
        best = max(priced, key=lambda c: c["_score"] or 0) if priced else None
        dps = w.get("dps")
        mult = math.exp(best["_score"] or 0) if best else None
        out.append({
            "name": w["name"], "level": w.get("level"), "dps": dps,
            "best": best, "mult": mult, "priced": priced,
            "base": bool(w.get("base")),
            "with_card": (dps * mult) if (dps and mult) else None,
        })

    own = [t for t in out if not t["base"]]
    print(f"\n== your pool: {len(own)} weapons read off the phone, plus the base weapon ==")
    print(f"{'weapon':20s} {'lv':>3} {'sheet DPS':>10} {'best damage card':28s} "
          f"{'x':>6} {'with card':>10}")
    print("-" * 81)
    for t in sorted(own, key=lambda t: -(t["dps"] or 0)):
        b = t["best"]
        dps = t["dps"] if t["dps"] is not None else "n/a"
        mult = f"{t['mult']:.2f}" if t["mult"] else "n/a"
        withc = round(t["with_card"]) if t["with_card"] else "n/a"
        print(f"{t['name'][:20]:20s} {t['level']:3d} {dps:>10} "
              f"{((b.get('name') if b else '—') or '—')[:28]:28s} {mult:>6} {withc:>10}")
    for t in out:
        if t["base"]:
            b = t["best"]
            print(f"{t['name'][:20]:20s} {'—':>3} {'no panel':>10} "
                  f"{((b.get('name') if b else '—') or '—')[:28]:28s} "
                  f"{t['mult'] or 0:6.2f} {'n/a':>10}")
    print("\nsheet DPS = the panel's damage and cooldown at your level, base only,"
          " one target.")
    print("'x' = that card's damage multiplier (exp of its log score).")
    print("'with card' = sheet DPS x that multiplier, one card only.")
    print("Turret has no Skill page panel; it is always in the run.")
    covered = {w["weapon"] for w in entries}
    for key in sorted(k for k in by_key if k not in covered):
        cs = by_key[key]
        label = (cs[0].get("_weapon") or key) if cs else key
        priced = sum(1 for c in cs if c.get("ops"))
        print(f"{label}: not in your pool — {len(cs)} cards, {priced} priced, "
              "no Skill page row")

    cards = [(t["name"], c) for t in out for c in t["priced"]]
    cards.sort(key=lambda tc: -(tc[1]["_score"] or 0))
    up = [(wn, c) for wn, c in cards if (c["_score"] or 0) > 1e-9]
    print(f"\n== cards that raise damage output, by multiplier — {len(up)} cards "
          f"above 1.0 of {len(cards)} priced ==")
    print(f"{'card':28s} {'weapon':18s} {'x':>6} {'w':>2} {'lvl':>4}")
    print("-" * 62)
    for wname, c in up:
        mul = math.exp(c["_score"] or 0)
        print(f"{(c.get('name') or '?')[:28]:28s} {wname[:18]:18s} {mul:6.2f} "
              f"{c.get('weight') or 0:2d} {c.get('unlock_level') or 0:4d}")
    return True


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `engine/weaponrank.py`  (287 lines)

Rank weapon upgrade trees on the whole model, not on damage alone

```python
"""Rank weapon upgrade trees on the whole model, not on damage alone.

Run:  python engine/weaponrank.py            markdown table, best tree first
      python engine/weaponrank.py --detail   add one line per card
      python engine/weaponrank.py --grid     how the order moves under other assumptions

The metric is the expected value of ONE card draw from that weapon's tree:

    wavg = sum(weight_i * score_i) / sum(weight_i)

`weight` is the game's own draw weight (1, 2 or 3), so a weight-3 card counts
three times as often as a weight-1 card, which is how the tree really deals.
`score_i` is engine/score.py's marginal value in log units at the default
build. Because every effect is a multiplier, log scores add, so the same wavg
splits exactly into how much of the tree is damage, extra projectiles, extra
targets, area and survivability. That split is the point: a tree can look weak
on DMG% and still be strong because it hands out bullets or penetration.

Printed as a percentage: exp(wavg) - 1 is the typical gain from one draw.

Cards the model cannot price still count in the denominator (their score is 0),
so a tree that is mostly unpriced shows a low `priced` share and is marked.
Never read a low score as "bad" without that column.

`--grid` re-runs the ranking under the assumptions the model cannot read out of
the game (base projectile count, area exponent, crowd weight) and prints which
weapons move and which do not. A ranking that moves a lot is a ranking driven by
a guess, and the grid says so instead of hiding it.
"""
from __future__ import annotations

import contextlib
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402
import score as S  # noqa: E402

# Which model stat belongs to which column of the table. Every stat an op uses
# must sit in exactly one bucket, or the split would not add up to the score.
BUCKETS: dict[str, tuple[str, ...]] = {
    "dmg": ("damage", "attack_speed", "crit_chance", "crit_mult"),
    "salvo": ("projectiles",),
    "pen": ("penetration",),
    "area": ("area",),
    "surv": ("hp", "armor", "regen", "economy"),
}

# Field ids whose cards carry no weapon of their own. Kept out of the table and
# reported separately rather than silently folded into a weapon.
NO_WEAPON_TYPES = (0, 99)

# The assumptions the model has to guess, and the values the grid tests. Each
# scenario is a patch on the baseline, so a new knob needs one line here only.
SCENARIOS: tuple[tuple[str, dict], ...] = (
    ("baseline", {}),
    ("base 2 proj", {"base_projectiles": 2.0}),
    ("base 3 proj", {"base_projectiles": 3.0}),
    ("area exp 2", {"area_exp": 2.0}),
    ("crowd 0.15", {"clear": 0.15}),
    ("crowd 0.60", {"clear": 0.60}),
)


def baseline() -> dict:
    """The model's own defaults, read when asked, not at import time."""
    return {
        "base_projectiles": S.DEFAULTS["projectiles"],
        "area_exp": S.AREA_EXPONENT,
        "clear": S.WEIGHTS["clear"],
    }


@contextlib.contextmanager
def area_exponent(exp: float):
    """Run with a different area exponent, then put the module back.

    score.py keeps the exponent as a module constant because every caller wants
    the same one. A sensitivity run wants several, so it borrows the constant
    and must hand it back: leaking it would silently retune later rankings.
    """
    old = S.AREA_EXPONENT
    S.AREA_EXPONENT = float(exp)
    try:
        yield
    finally:
        S.AREA_EXPONENT = old


def build_for(ctx: dict) -> S.Build:
    """A start-of-run build with this scenario's base projectile count."""
    return S.Build({**S.DEFAULTS, "projectiles": float(ctx["base_projectiles"])})


def buckets_of(up: S.Upgrade, b: S.Build, weights: dict) -> dict[str, float]:
    """Split one card's log value by stat group.

    Ops inside a group are scored together, so two adds on the same stat keep
    their true (non-additive) worth. Groups multiply different factors, so the
    group scores add to the card's own score.
    """
    out = {}
    for name, stats in BUCKETS.items():
        ops = tuple(o for o in up.ops if o.stat in stats)
        out[name] = S.score(b, S.Upgrade(up.id, up.name, ops), weights) if ops else 0.0
    return out


def as_upgrade(r: dict) -> S.Upgrade:
    return S.Upgrade(
        r["id"],
        r.get("name") or r["id"],
        tuple(S.Op(o["stat"], o["mode"], float(o["value"])) for o in r.get("ops") or ()),
        weight=float(r.get("weight") or 1),
        central_ban=int(r.get("central_ban") or 0),
    )


def rank(rows: list[dict], ctx: dict | None = None) -> list[dict]:
    """Rank every weapon tree best-first under one set of assumptions."""
    ctx = {**baseline(), **(ctx or {})}
    b = build_for(ctx)
    weights = {**S.WEIGHTS, "clear": float(ctx["clear"])}

    trees: dict[int, list[dict]] = {}
    for r in rows:
        t = r.get("type")
        if not t or t in NO_WEAPON_TYPES:
            continue
        trees.setdefault(t, []).append(r)

    out = []
    with area_exponent(ctx["area_exp"]):
        for t, cards in trees.items():
            # the weapon's own card (game_id == type) is the acquisition card,
            # not an upgrade: you buy the weapon once and never draw it again
            tree = [r for r in cards if r["game_id"] != t]
            weight = sum(r.get("weight") or 1 for r in tree)
            priced_w = sum(r.get("weight") or 1 for r in tree if r["ops"])
            acc = {k: 0.0 for k in BUCKETS}
            total = 0.0
            for r in tree:
                w = r.get("weight") or 1
                up = as_upgrade(r)
                sc = S.score(b, up, weights)
                split = buckets_of(up, b, weights)
                total += w * sc
                for k, v in split.items():
                    acc[k] += w * v
            # The split is only useful if it reconciles with the score it
            # splits. If a stat is added to score.py and not to BUCKETS, this
            # raises instead of quietly losing the difference.
            parts = sum(acc.values())
            if abs(parts - total) > 1e-9 * max(1.0, abs(total)):
                raise ValueError(
                    f"{t}: bucket split {parts:.6f} != score {total:.6f}; "
                    f"a stat is missing from BUCKETS")
            out.append({
                "type": t,
                "weapon": cards[0]["_weapon"] if cards else str(t),
                "cards": len(tree),
                "weight": weight,
                "priced_share": (priced_w / weight) if weight else 0.0,
                "wavg": total / weight if weight else 0.0,
                "gain": math.expm1(total / weight if weight else 0.0),
                "buckets": {k: v / weight for k, v in acc.items()},
                "tree": tree,
            })
    out.sort(key=lambda d: -d["wavg"])
    return out


def short(name: str) -> str:
    return name.split(" (")[0]


def tier(wavg: float, top: float) -> str:
    """A / B / C by share of the best tree. Stated rule, not a feel."""
    if top <= 0:
        return "C"
    share = wavg / top
    return "A" if share >= 0.60 else "B" if share >= 0.30 else "C"


def pct(v: float) -> str:
    return f"{math.expm1(v) * 100:+.0f}%"


def show_table(rows: list[dict], detail: bool) -> list[dict]:
    ranked = rank(rows)
    top = ranked[0]["wavg"]
    print("# Weapon trees — one card draw, all model terms")
    print()
    print("`wavg` = expected log value of one draw, weight-aware. `gain` = exp(wavg)-1.")
    print(f"Base assumption: {S.BASE_ASSUMPTION} (engine/score.py).")
    print()
    print("| # | tier | weapon | id | cards | w | priced | gain/draw | dmg | salvo | pen | area | surv |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for i, d in enumerate(ranked, 1):
        bk = d["buckets"]
        print(f"| {i} | {tier(d['wavg'], top)} | {d['weapon']} | {d['type']} | "
              f"{d['cards']} | {d['weight']} | {d['priced_share'] * 100:.0f}% | "
              f"{d['gain'] * 100:+.0f}% | {pct(bk['dmg'])} | {pct(bk['salvo'])} | "
              f"{pct(bk['pen'])} | {pct(bk['area'])} | {pct(bk['surv'])} |")

    if detail:
        b = build_for(baseline())
        for d in ranked:
            print(f"\n## {d['weapon']} — tier {tier(d['wavg'], top)}")
            for r in sorted(d["tree"], key=lambda x: (-(x.get("weight") or 1),
                                                      -S.score(b, as_upgrade(x)))):
                sc = S.score(b, as_upgrade(r))
                props = ", ".join(C.prop_text(p) for p in r.get("props") or ()) or "-"
                print(f"  w{r.get('weight')}  {(r.get('name') or r['id'])[:26]:<28}"
                      f"{props[:34]:<36}{sc:+.3f}")

    priced = [r for r in rows if r.get("ops")]
    print()
    print(f"cards priced by the model: {len(priced)}/{len(rows)}. "
          f"A tree with a low `priced` share is under-measured, not bad.")
    return ranked


def show_grid(rows: list[dict]) -> None:
    """Same ranking under each guessed constant; report movement, not just order."""
    runs = [(name, rank(rows, patch)) for name, patch in SCENARIOS]
    labels = [name for name, _ in runs]
    ranks = {name: {short(d["weapon"]): i for i, d in enumerate(r, 1)}
             for name, r in runs}
    names = [short(d["weapon"]) for d in runs[0][1]]

    print("# Weapon rank under each assumption")
    print()
    print("| weapon | " + " | ".join(labels) + " | spread |")
    print("|---" * (len(labels) + 2) + "|")
    moved: dict[str, list[str]] = {}
    for n in names:
        cells = []
        for name in labels:
            r = ranks[name][n]
            cells.append(f"**{r}**" if r != ranks[labels[0]][n] else str(r))
            if r != ranks[labels[0]][n]:
                moved.setdefault(n, []).append(f"{name}: {r - ranks[labels[0]][n]:+d}")
        spread = max(ranks[name][n] for name in labels) - min(ranks[name][n] for name in labels)
        print(f"| {n} | " + " | ".join(cells) + f" | {spread or '-'} |")

    print()
    if moved:
        print("Weapons whose rank moves, by scenario (negative = moves up):")
        for n, where in sorted(moved.items(), key=lambda kv: -len(kv[1])):
            print(f"  {n:<22} " + "; ".join(where))
    else:
        print("No weapon's rank moves in any scenario.")
    fixed = [n for n in names if n not in moved]
    print()
    print("Weapons whose rank never moves: " + (", ".join(fixed) if fixed else "none"))

    print()
    for name, r in runs:
        print(f"{name:<13} " + ", ".join(short(d["weapon"]) for d in r))

    print()
    print("Gain per draw by scenario:")
    print("| weapon | " + " | ".join(labels) + " |")
    print("|---" * (len(labels) + 1) + "|")
    gain = {name: {short(d["weapon"]): d["gain"] for d in r} for name, r in runs}
    for n in names:
        print(f"| {n} | " + " | ".join(f"{gain[name][n] * 100:+.0f}%" for name in labels) + " |")


def main(argv: list[str]) -> int:
    rows = C.build_rows()
    if not rows:
        print("no weapon trees found")
        return 1
    if "--grid" in argv:
        show_grid(rows)
        return 0
    show_table(rows, detail="--detail" in argv)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `recon/_crack.py`  (86 lines)

Recover the plaintext field names behind battle_rouge_card's hashed keys

```python
"""Recover the plaintext field names behind battle_rouge_card's hashed keys.

The hasher is duplicate_define.lua proto #0:

    local cache = {}
    local function enc(s)
      if cache[s] then return cache[s] end
      local h = s
      if type(s) == 'string' then
        h = 0
        for i = 1, #s do h = (h * 131 + string.byte(s, i)) % 16777213 end
        h = 'k' .. h
        cache[s] = h
      end
      return h
    end
"""
import itertools
import string

MOD = 16777213
BASE = 131

TARGET = {
    "k1644150": 1, "k15255765": 2, "k8655535": 3, "k4458690": 4,
    "k16514175": 5, "k4312826": 6, "k7324583": 7, "k5023450": 8,
    "k5313270": 9, "k477281": 10, "k15506719": 11, "k6240919": 12,
    "k488890": 13, "k5260313": 14,
}


def enc(s: str) -> str:
    h = 0
    for ch in s:
        h = (h * BASE + (ord(ch) & 0xFF)) % MOD
    return "k%d" % h


# sanity: the three names __index special-cases must land on their positions
for probe in ("_nameSid", "_descSid", "_shortDescSid"):
    print(f"  sanity {probe:16s} -> {enc(probe)}")

cands = """
id _id type _type name _name nameSid _nameSid descSid _descSid shortDescSid _shortDescSid
icon _icon quality _quality weight _weight param _param params _params effect _effect
value _value values _values max _max min _min level _level levels _levels star _star
group _group groupId _groupId belongWeapon _belongWeapon superRogueIds _superRogueIds
num _num count _count select _select tag _tag rare _rare rank _rank order _order
sort _sort limit _limit cost _cost exp _exp weapon _weapon weaponId _weaponId
effectType _effectType cardType _cardType rougeType _rougeType subType _subType
isSuper _isSuper super _super drop _drop dropId _dropId sid _sid SID _SID
desc _desc shortDesc _shortDesc text _text title _title key _key index _index
arg _arg args _args cfg _cfg config _config data _data table _table attr _attr
condition _condition trigger _trigger buff _buff buffId _buffId skill _skill
skillId _skillId iconId _iconId color _color qualityId _qualityId
showType _showType cardId _cardId ids _ids list _list map _map
""".split()

hit = {}
for c in cands:
    h = enc(c)
    if h in TARGET:
        hit[h] = c
print("\n-- matches from candidate list --")
for k, v in sorted(hit.items(), key=lambda kv: TARGET[kv[0]]):
    print(f"  pos {TARGET[k]:2d}  {k:12s} <- {v}")

# brute force short lowercase/underscore names for anything still missing
missing = set(TARGET) - set(hit)
print(f"\n-- brute force for {len(missing)} missing --")
alpha = string.ascii_lowercase + "_"
found = 0
for n in (1, 2, 3, 4, 5):
    for tup in itertools.product(alpha, repeat=n):
        s = "".join(tup)
        h = enc(s)
        if h in missing:
            hit[h] = s
            missing.discard(h)
            found += 1
            print(f"  pos {TARGET[h]:2d}  {h:12s} <- {s}")
    if not missing:
        break
print(f"\nresolved {14 - len(missing)}/14")
for k in sorted(TARGET, key=lambda x: TARGET[x]):
    print(f"  {TARGET[k]:2d}  {k:12s}  {hit.get(k, '???')}")
```

## `recon/apkpatch.py`  (87 lines)

Replace one entry inside an APK (zip) without touching the other entries.

```python
"""Replace one entry inside an APK (zip) without touching the other entries.

Used by the flip-all build to swap `assets/android/script/script.ab` for a
rebuilt bundle. Every other entry keeps its order, name, method and date. A deflated
entry is unpacked and packed again, so its bytes in the file can differ; its content
does not. Entry names keep the exact bytes and flag bits of the source zip.

  py -3 recon/apkpatch.py in.apk assets/android/script/script.ab new.ab -o out.apk
  py -3 recon/apkpatch.py in.apk --list script
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Entries whose names are not ASCII (a_抽卡界面特效/box_a.ab) are stored as raw UTF-8
# bytes without the UTF-8 flag. Python decodes those as cp437 and would re-encode
# them as UTF-8 with flag 0x800, which changes the name and makes the game's
# jar:file:// lookup fail. Keep the original bytes and flags.
_ORIG_ENCODE = zipfile.ZipInfo._encodeFilenameFlags
_RAW: dict[int, tuple[bytes, int]] = {}


def _name_bytes(info: zipfile.ZipInfo) -> bytes:
    if info.flag_bits & 0x800:
        return info.filename.encode("utf-8")
    # No UTF-8 flag: Python decoded the raw bytes as cp437, and cp437 maps all
    # 256 byte values, so this gives the source bytes back.
    return info.filename.encode("cp437")


def _encoded(self):
    hit = _RAW.get(id(self))
    if hit is None:
        return _ORIG_ENCODE(self)
    return hit


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("apk")
    ap.add_argument("entry", nargs="?")
    ap.add_argument("replacement", nargs="?")
    ap.add_argument("-o", "--out")
    ap.add_argument("--list", default=None, help="print entries that contain this text")
    a = ap.parse_args(argv)

    src = Path(a.apk)
    with zipfile.ZipFile(src) as z:
        names = z.namelist()
        if a.list is not None:
            for n in names:
                if a.list.lower() in n.lower():
                    i = z.getinfo(n)
                    print(f"{i.file_size:>12,} {i.compress_size:>12,} type={i.compress_type} {n}")
            return 0
        if not a.entry or not a.replacement:
            print(__doc__)
            return 2
        if a.entry not in names:
            raise SystemExit(f"entry not found: {a.entry}")
        if not a.out:
            raise SystemExit("-o is required")
        repl = Path(a.replacement).read_bytes()
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        zipfile.ZipInfo._encodeFilenameFlags = _encoded
        try:
            with zipfile.ZipFile(out, "w") as zo:
                for info in z.infolist():
                    data = repl if info.filename == a.entry else z.read(info.filename)
                    _RAW[id(info)] = (_name_bytes(info), info.flag_bits)
                    zo.writestr(info, data)
        finally:
            zipfile.ZipInfo._encodeFilenameFlags = _ORIG_ENCODE
            _RAW.clear()
        print(f"replaced {a.entry}: {len(repl):,} bytes")
        print(f"wrote {out} ({out.stat().st_size:,} bytes, {len(names)} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## `recon/cardextract.py`  (123 lines)

Extract the battle_rouge_card config table by walking the constructor bytecode

```python
"""Extract the battle_rouge_card config table by walking the constructor bytecode.

proto #4 of battle_rouge_card.lua is a straight-line builder:

    TDUP   r7 <table>          -- copy a 14-slot card template
    TDUP   r8 <table>          -- optional nested sub-table
    TSETB  r8 r7 K             --   card[K] = sub-table
    KSHORT r8 <id>
    TSETV  r7 r6 r8            -- cfg[id] = card

    TDUP   r7 <table>
    TSETB  r7 r6 <id>          -- cfg[id] = card, literal id

Every table constant referenced by a TDUP must be consumed exactly once.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ljparse as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUF = open(os.path.join(ROOT, "extract", "script.payload.bin"), "rb").read()
RECS = json.load(open(os.path.join(ROOT, "extract", "lua", "manifest.json")))["records"]

FIELDS = {
    1: "_id", 2: "_nameSid", 3: "_descSid", 4: "_shortDescSid",
    5: "_belongWeapon", 6: "_type", 7: "_stage", 8: "_unlockLevel",
    9: "_prevRougeCard", 10: "_weaponTreeType", 11: "_unlockWeaponCards",
    12: "_selectMax", 13: "_weight", 14: "_centralBanCard",
}


def load(name):
    rs = [x for x in RECS if x["name"] == name]
    rs.sort(key=lambda x: 0 if x["flags"] & 0x08 else 1)
    r = rs[0]
    return L.parse_dump(BUF[r["blob_off"]:r["blob_off"] + r["size"]])


def kgc(p, d):
    i = L.kgc_index(p, d)
    if not (0 <= i < len(p["kgc"])):
        raise IndexError(f"kgc operand {d} -> {i} out of range")
    return p["kgc"][i]


def table_of(p, d):
    v = kgc(p, d)
    if not (isinstance(v, dict) and "__table__" in v):
        raise TypeError(f"operand {d} is not a table constant: {v!r}")
    return dict(v["__table__"])


def extract(name="battle_rouge_card.lua", which=4):
    d = load(name)
    p = d["protos"][which]
    cfg: dict = {}
    cur = None          # r7: the card template being built
    r8 = None           # staged value / id
    used = []
    tdup_total = 0

    for pc, ins in enumerate(p["bc"], start=1):
        op, a, b, c, dd = L.ins_fields(ins)
        if op == "FNEW":
            break  # metatable wiring at the tail; all cards are already stored
        if op == "TDUP":
            tdup_total += 1
            v = table_of(p, dd)
            used.append(dd)
            if a == 7:
                cur = v
            elif a == 8:
                r8 = v
            else:
                pass  # metatable setup at the tail of the proto
        elif op == "KSHORT" and a == 8:
            r8 = dd - 0x10000 if dd & 0x8000 else dd
        elif op == "KSTR" and a == 8:
            r8 = kgc(p, dd)
        elif op == "TGETS" and a == 8:
            r8 = ("ref", L.const_str(p, dd).strip("'"))
        elif op == "TGETV" and a == 8 and b == 0:
            r8 = ("ref", r8)
        elif op == "MOV" and a == 8:
            raise ValueError(f"pc {pc}: MOV into r8 ({b}) — unexpected")
        elif op == "TSETB" and b == 7:
            cur[c] = r8
            r8 = None
        elif op == "TSETB" and b == 6:
            cfg[c] = cur
            cur = None
        elif op == "TSETV" and a == 7 and b == 6:
            cfg[r8] = cur
            cur = None
            r8 = None
        elif op == "TSETV":
            pass  # metatable setup (r9/r10) after the last card
        elif op in ("GGET", "UGET", "TNEW", "FNEW", "CALL", "JMP", "RET0", "RET1",
                    "UCLO", "ISNEXT", "ITERN", "ITERL", "TGETS", "KSTR", "KSHORT"):
            pass
        else:
            raise ValueError(f"pc {pc}: unhandled {op}")
    return d, p, cfg, used, tdup_total


if __name__ == "__main__":
    d, p, cfg, used, tdup_total = extract()
    print(f"TDUP total={tdup_total}  distinct operands used={len(set(used))}  "
          f"cfg entries={len(cfg)}")
    ids = sorted(cfg)
    print(f"ids: {len(ids)} cards, {ids[0]}..{ids[-1]}")
    print("first 8:", ids[:8])
    print("last 8:", ids[-8:])
    # every card should have all 14 slots accounted for
    bad = [i for i in ids if len(cfg[i]) != 14]
    print(f"cards whose slot count != 14: {len(bad)} {bad[:5]}")
    for i in ids[:2]:
        print(f"\n  card {i}:")
        for pos in range(1, 15):
            print(f"    {pos:2d} {FIELDS[pos]:18s} = {cfg[i].get(pos)!r}")
```

## `recon/drawconfig.py`  (185 lines)

Decode the draw-config tables that decide which cards and weapons you are offered

```python
"""Decode the draw-config tables that decide which cards and weapons you are offered.

Both modules build plain tables in one straight-line proto:

    local cfg = {
        _battle_draw_weight = {...},
        _crisis_zone_lucky_weapon_list = {...},
        ...
    }

so every value is a table constant already sitting in the bytecode (`TDUP`) and
the field name arrives as a `TSETS` string key. No hashing is needed here: the
config keeps its field names in plaintext, unlike the card slots.

  battle_global.lua  `_battleGlobalConfig`: draw weights, fix groups, the
                     stage-card table, god-weapon tables
  global.lua         `_globalConfig`: the Crisis Zone lucky / unlucky lists

Usage:
  python recon/drawconfig.py          print the draw-relevant tables
  python recon/drawconfig.py --all    print every table in both modules
  python recon/drawconfig.py --emit   write kb/drawconfig.json

Array constants are stored 0-based with a nil slot at 0; they are printed 1-based
as the game sees them, and nil holes are dropped.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ljparse as L  # noqa: E402
from cardextract import load  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

MODULES = ("battle_global.lua", "global.lua")

DRAW_KEYS = (
    "_battle_draw_weight",
    "_battle_draw_fix_group",
    "_battle_rogue_config10001",
    "_battle_rogue_god_weapon_weight",
    "_normal_battle_god_weapon",
    "_battle_choice_to_god_weapon",
    "_battle_choice_to_god_fail",
    "_crisis_zone_lucky_weapon_list",
    "_crisis_zone_unlucky_weapon_list",
    "_crisis_zone_lucky_weapon_weight",
)

# Lists whose numbers are WeaponEnum ids, not counts.
WEAPON_LISTS = ("_crisis_zone_lucky_weapon_list", "_crisis_zone_unlucky_weapon_list")


def _copy(v):
    if isinstance(v, dict):
        return {k: _copy(x) for k, x in v.items()}
    return v


def tables(module: str) -> dict:
    """Every `name = <value>` assignment in the module's builder proto."""
    d = load(module)
    best: dict = {}
    for p in d["protos"]:
        regs: dict[int, object] = {}
        out: dict = {}
        for ins in p["bc"]:
            op, a, b, c, dd = L.ins_fields(ins)
            if op == "TDUP":
                v = p["kgc"][L.kgc_index(p, dd)]
                if isinstance(v, dict) and "__table__" in v:
                    regs[a] = _copy(v["__table__"])
            elif op == "TNEW":
                regs[a] = {}
            elif op == "KSHORT":
                regs[a] = (dd - 0x10000) if dd & 0x8000 else dd
            elif op == "KNUM":
                regs[a] = p["kn"][dd]
            elif op == "KSTR":
                regs[a] = L.const_str(p, dd).strip("'")
            elif op == "KPRI":
                regs[a] = {0: None, 1: False, 2: True}.get(dd)
            elif op == "KNIL":
                for r in range(a, c + 1):
                    regs[r] = None
            elif op == "MOV":
                regs[a] = regs.get(c)
            elif op == "TSETS":
                # TSETS A B K: rB[K] = rA. The key is a KGC operand in C.
                out[L.const_str(p, c).strip("'")] = regs.get(a)
            elif op == "TSETV":
                container, key = regs.get(b), regs.get(c)
                if isinstance(container, dict) and key is not None:
                    container[key] = regs.get(a)
            elif op == "TSETB":
                container = regs.get(b)
                if isinstance(container, dict):
                    container[c] = regs.get(a)
        if len(out) > len(best):
            best = out
    return best


def weapon_names() -> dict[int, str]:
    path = ROOT / "kb" / "enums.json"
    if not path.exists():
        return {}
    e = json.loads(path.read_text(encoding="utf-8")).get("enums", {})
    return {v: k for k, v in e.get("WeaponEnum", {}).items()}


def rows(v) -> list:
    """Array constants are 0-based with a nil slot at 0; drop it."""
    t = v.get("__table__", v) if isinstance(v, dict) else v
    if not isinstance(t, dict):
        return [v]
    keys = sorted(k for k in t if isinstance(k, int))
    return [t[k] for k in keys if t[k] is not None]


def shown(v, names: dict[int, str]):
    """A table constant as plain Python, ids of a weapon list named."""
    t = v.get("__table__", v) if isinstance(v, dict) else v
    if not isinstance(t, dict):
        return v
    if any(isinstance(t[k], dict) for k in t if t[k] is not None):
        return [shown(x, names) for x in rows(t)]
    return {k: t[k] for k in sorted(t, key=lambda k: (isinstance(k, str), k))
            if t[k] is not None}


def render(key: str, v, names: dict[int, str]) -> str:
    """One line per table: an array as [a, b, c], a map as {k = v}."""
    if key in WEAPON_LISTS:
        pairs = []
        for pair in rows(v):
            ids = rows(pair)
            pairs.append("[" + ", ".join(f"{i} {names.get(i, '?')}" for i in ids) + "]")
        return "[" + ", ".join(pairs) + "]"
    t = v.get("__table__", v) if isinstance(v, dict) else v
    if isinstance(t, dict) and all(isinstance(k, int) for k in t):
        return "[" + ", ".join(str(x) for x in rows(t)) + "]"
    flat = shown(v, names)
    if isinstance(flat, list):
        return "[" + ", ".join(str(x) for x in flat) + "]"
    return "{" + ", ".join(f"{k} = {x}" for k, x in flat.items()) + "}"


def main(argv: list[str]) -> int:
    names = weapon_names()
    every = {m: tables(m) for m in MODULES}
    wanted = None if "--all" in argv else DRAW_KEYS

    if "--emit" in argv:
        payload = {
            "source": {m: f"script.payload.bin:{m} builder proto" for m in MODULES},
            "note": "field names are plaintext in the config; values are table constants",
            "weapon_enum": {str(k): v for k, v in sorted(names.items())},
            "tables": {m: {k: shown(v, names) for k, v in t.items()
                           if k in DRAW_KEYS}
                       for m, t in every.items()},
        }
        path = ROOT / "kb" / "drawconfig.json"
        path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)} "
              f"({sum(len(v) for v in payload['tables'].values())} tables)")

    for mod, t in every.items():
        keys = [k for k in t if wanted is None or k in wanted]
        if not keys:
            continue
        print(f"\n## {mod}")
        for k in sorted(keys):
            print(f"  {k} = {render(k, t[k], names)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `recon/drawtable.py`  (257 lines)

Turn the 56-hand sample into one readable table: share per hand + card counts

```python
"""Turn the 56-hand sample into one readable table: share per hand + card counts.

The doc is the deliverable; this script only regenerates it so the numbers and the
prose cannot drift apart. Cards are joined by id, not by name, because one name
("Field Amplification") belongs to two cards.

  py -3 recon/drawtable.py
  py -3 recon/drawtable.py --out docs/draw-table-2026-12-11.md
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"

WEAPON = {1: "Turret", 2: "Beam", 3: "Flame Missile", 4: "Thunder Core",
          5: "Distortion Field", 6: "Mortar", 7: "Focus Laser", 8: "Firewheel",
          9: "Phantom Dart", 10: "Lightning Bomb", 11: "Traction Field",
          12: "Matrix Drone", 13: "Power Singularity"}


def cid(c: dict) -> int:
    return int(c["id"].split("_")[1])


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    s = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - s) / d), min(1.0, (c + s) / d))


def pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def build(hands: list[dict], card: dict[int, dict]) -> str:
    by_hand: dict[int, list[dict]] = defaultdict(list)
    for h in hands:
        by_hand[h["hand"]].append(h)
    n_hands = len(hands)
    n_cards = sum(len(h["cards"]) for h in hands)

    L: list[str] = []
    L.append("# The draw table: what to expect at each hand (2026-12-11)\n")
    L.append(f"Measured from {n_hands} hands ({n_cards} offers) in six runs on Normal 26. "
             "This page is complete on its own; the scripts only rebuild it.\n")

    L.append("## How to read it\n")
    L.append("* **Hand** is the level-up screen number: hand 1 is the first screen, "
             "after level 1.")
    L.append("* **Weight-3** is the game's own `_weight` for a card. The card table gives "
             "a card weight 1 or 3, and the panel does not show it: every card looks the "
             "same on screen, so the weight here comes from the card table, matched by "
             "card id. In the pool a weight-3 card is about three times as likely as a "
             "weight-1 card.")
    L.append("* **Share** is how often a weight-3 card appeared at that hand, with a 95% "
             "range (Wilson interval). The range is the measured error bar. Where it is "
             "wide, the sample is small: 5 or 6 hands of 3 cards.")
    L.append("* **Seen in** is how many of that hand's panels offered the card. A card "
             "seen once in five hands is not a prediction.")
    L.append("* The panel does show a star badge, but it is not the weight: in the live "
             "test a weight-2 card and a weight-3 card both showed one badge star.\n")

    L.append("## 1. Expected weight-3 share per hand\n")
    L.append("| hand | hands | weight-3 / offers | share | 95% range |")
    L.append("|---|---|---|---|---|")
    curve = {}
    for h in range(1, 11):
        hs = by_hand[h]
        k = sum(1 for x in hs for c in x["cards"] if c["weight"] == 3)
        n = sum(len(x["cards"]) for x in hs)
        lo, hi = wilson(k, n)
        curve[h] = (k / n, lo, hi)
        L.append(f"| {h} | {len(hs)} | {k} / {n} | {pct(k / n)} | "
                 f"{pct(lo)} to {pct(hi)} |")
    L.append("")
    L.append("Early hands offer new weapons, and a new weapon is weight 1. From hand 6 "
             "the upgrades take over. The exact path: 28%, 22%, 17%, 28%, 44%, 67%, 56%, "
             "78%, 87%, 89%. The one dip is hand 7, and with six hands it is noise, not a "
             "step back. Treat hands 1-4 as one band (17-28%) and hands 6-10 as another "
             "(56-89%).\n")

    L.append("## 2. Where the weight-3 card sits\n")
    L.append("| hand | slot 1 | slot 2 | slot 3 |")
    L.append("|---|---|---|---|")
    for h in range(1, 11):
        cells = []
        for s in range(3):
            vals = [x["cards"][s]["weight"] for x in by_hand[h] if len(x["cards"]) > s]
            cells.append(f"{sum(1 for v in vals if v == 3)}/{len(vals)}")
        L.append(f"| {h} | " + " | ".join(cells) + " |")
    L.append("")
    L.append("The game shuffles the three cards before it shows them, so the slot "
             "should not matter. Counts are here because a reader asked, not as a rule.\n")

    L.append("## 3. The cards that appeared, by hand\n")
    L.append("Every card offered at that hand, with its weight and how many of that "
             "hand's panels offered it. Sorted by count, then weight, then name.\n")
    for h in range(1, 11):
        hs = by_hand[h]
        cnt: Counter = Counter()
        for x in hs:
            for c in x["cards"]:
                cnt[cid(c)] += 1
        L.append(f"**Hand {h}** ({len(hs)} panels)")
        L.append("")
        L.append("| card | weapon | weight | seen in |")
        L.append("|---|---|---|---|")
        for i, k in sorted(cnt.items(), key=lambda kv: (-kv[1], -card[kv[0]]["weight"],
                                                       card[kv[0]]["name"])):
            c = card[i]
            L.append(f"| {c['name']} | {WEAPON.get(c['type'], c['type'])} | {c['weight']} | "
                     f"{k} of {len(hs)} |")
        L.append("")

    L.append("## 4. Cards that recur (hands 6-10)\n")
    L.append("The most useful list: late hands are the ones you will see most. Only "
             "cards offered in two or more late panels are listed.\n")
    late = [x for x in hands if x["hand"] >= 6]
    cnt = Counter(cid(c) for x in late for c in x["cards"])
    L.append(f"{len(late)} late panels, {sum(len(x['cards']) for x in late)} offers.\n")
    L.append("| card | weapon | weight | panels offering it |")
    L.append("|---|---|---|---|")
    for i, k in sorted(cnt.items(), key=lambda kv: (-kv[1], -card[kv[0]]["weight"],
                                                   card[kv[0]]["name"])):
        if k < 2:
            continue
        c = card[i]
        L.append(f"| {c['name']} | {WEAPON.get(c['type'], c['type'])} | {c['weight']} | "
                 f"{k} of {len(late)} |")
    L.append("")

    L.append("## 5. What you can and cannot use this for\n")
    L.append("**Can use:** the share column. At hand 7, about three of four offers are a "
             "weight-3 card. Plan the pick around that, not around a card name.")
    L.append("")
    L.append("**Cannot use:** a named card. The game draws from a pool of 55 to 110 "
             "cards, so a single card holds a small part of it, and no card at one hand "
             "number is offered often enough to beat chance.")
    L.append("")
    L.append("**The most repeated names** are `Bullets Boost`, `Field Duration`, "
             "`Field Expansion`, `Beam Amplification` and `Piercing Bullet`: each showed "
             "up in 4 or 5 of the 26 late panels. That is a weak hint, not a forecast. "
             "They are all weight 3, so they fit the share column.")
    L.append("")
    L.append("**Where the table stops:** it does not say why weight-3 cards get more "
             "common with level. The drawing code uses fixed weights, and every static "
             "lead is closed (`docs/filter-2026-12-11.md`, "
             "`docs/weaponpool-2026-12-11.md`). The numbers are measured, not explained. "
             f"The ranges are the honest limit: at hand 1 the range is "
             f"{pct(curve[1][1])} to {pct(curve[1][2])}, so 56 hands pin the early value "
             "only loosely.")
    L.append("")
    L.append("## 6. Method and limits\n")
    L.append("* Six runs of Normal 26, top card taken every time, the ad button never "
             "used, stopped after hand 10. Five or six hands per level, three of them at "
             "hand 10.")
    L.append("* Intervals are Wilson 95%. They treat each offer as independent, which is "
             "generous: the six hands at one level come from the same six runs, so the "
             "real range is wider than shown.")
    L.append("* Card weight is the game's `_weight` field: 38 cards have weight 3, 224 "
             "weight 1, 2 weight 2. Weight-2 cards are not weight 3 and are counted "
             "against the share.")
    L.append("* Rebuild with `py -3 recon/drawtable.py`. Source: "
             "`kb/draw-sample-2026-12-11.json`.")
    L.append("")
    L.extend(test_section(curve, card))
    return "\n".join(L)


def test_section(curve: dict, card: dict[int, dict]) -> list[str]:
    """Section 7, from the live run on the phone, when that file is present."""
    p = ROOT / "kb" / "drawtest-2026-12-11.json"
    if not p.exists():
        return []
    t = json.loads(p.read_text(encoding="utf-8"))
    L: list[str] = []
    L.append("## 7. Test on the phone (2026-12-11)\n")
    d = t["device"]
    L.append(f"One run on {d['model']}, game {d['game']}, {d['stage']} on a private "
             f"display. The top row was taken every hand and the ad button was not used. "
             f"Ten hands, 30 offers. Cards: `kb/drawtest-2026-12-11.json`.\n")
    L.append("| hand | this table | 95% range | phone run | difference |")
    L.append("|---|---|---|---|---|")
    ok = 0
    tot = 0
    early_k = early_n = late_k = late_n = 0
    for h in t["hands"]:
        n = len(h["cards"])
        k = sum(1 for c in h["cards"] if c["weight"] == 3)
        exp = curve[h["hand"]][0]
        diff = k / n - exp
        ok += abs(diff) * n
        tot += n
        if h["hand"] <= 5:
            early_k += k
            early_n += n
        else:
            late_k += k
            late_n += n
        L.append(f"| {h['hand']} | {pct(exp)} | {pct(curve[h['hand']][1])} to "
                 f"{pct(curve[h['hand']][2])} | {k}/{n} = {pct(k / n)} | "
                 f"{diff * 100:+.0f} pts |")
    L.append("")
    L.append(f"**Early band (hands 1-5):** phone {early_k}/{early_n} = {pct(early_k / early_n)}, "
             f"table 28%.")
    L.append("")
    L.append(f"**Late band (hands 6-10):** phone {late_k}/{late_n} = {pct(late_k / late_n)}, "
             f"table 73%.")
    L.append("")
    L.append(f"**All ten hands:** {pct((early_k + late_k) / (early_n + late_n))} weight 3, "
             f"table 49%. Mean difference per hand: {100 * ok / tot:.0f} points, which is "
             "about what three cards per hand can scatter by.")
    L.append("")
    L.append("Names: the run offered `Field Expansion` three times, `Rapid Barrage` twice, "
             "and `Field Duration`, `Piercing Bullet` and `Bullets Boost` once each. All "
             "five are on the repeated-name list in section 4. `Beam Amplification` did "
             "not appear. With one run this is a hint that section 4 points the right "
             "way, not proof.")
    L.append("")
    L.append("The early hands were all new-weapon cards, so the early 0% is the expected "
             "start of a run, not a miss: at hand 1 the table range reaches down to 12%.")
    L.append("")
    if t.get("badge_observation"):
        L.append("**Badge:** " + t["badge_observation"] + ".")
        L.append("")
    return L


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/draw-table-2026-12-11.md")
    a = ap.parse_args(argv)
    cards = json.loads(KB.read_text(encoding="utf-8"))["upgrades"]
    byid = {c["game_id"]: c for c in cards}
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    text = build(hands, byid)
    out = Path(a.out)
    if not out.is_absolute():
        out = ROOT / out
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}  {len(text):,} chars")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
```

## `recon/drawtiers.py`  (189 lines)

How does the game build the three cards of one level-up hand? DECODED (bytecode, `extract/BattleRougePool.dump.txt`): * proto #53 `randomCardsInPool(self, n, level?, h...

```python
"""How does the game build the three cards of one level-up hand?

DECODED (bytecode, `extract/BattleRougePool.dump.txt`):

* proto #53 `randomCardsInPool(self, n, level?, hasReplace, level)`:
  - builds the drop group with `createRougeDropGroup(level, _cardWeightFunc)`, which
    returns the card list and a weight per card (`ceil(_weight * (cap - taken) * mult)`,
    proto #46 [0043]-[0050], [0103]-[0118]);
  - overwrites the weight of each **acquisition card** (card id == weapon id) with
    `_stageStarNum - (stars % _stageStarNum)`, and with 0 when the weapon is at max star
    ([0031]-[0048]). `_stageStarNum = 4` (`extract/lua/index.json` line 211384);
  - draws `n` cards with `dropFromGroup(cards, weights, fn)`, and after each pick sets
    `weights[picked] = 0`, so one hand never contains the same card twice
    ([0093]-[0094]);
  - appends one more card from `randomFinalCards()` ([0103]-[0108]).
  So a hand is n weighted draws without replacement plus one final card.

* proto #57 `randomDeathDraw`: five draws from groups keyed 2/3/4 with
  `_battle_draw_weight = {2: 7500, 3: 2000, 4: 500}`, and a group is removed after it
  is drawn. This is the death drop, NOT the level-up hand.

* `_battle_draw_fix_group = {2: 1, 3: 2, 4: 1, 5: 3}` has **no reader** in any dumped
  module (only the name appears, in `extract/lua/index.json`). It cannot be applied.

HYPOTHESES tested here:

  H1  the appended final card is drawn from the same pool (so slot 3 has the same mix);
  H2  a hand's mix equals the pool's mix (independent of which slot is which).

Both follow from the decoded code if `randomFinalCards` uses the same weights, which the
bytecode does not show (proto #53 calls it with no arguments). The script tests H1 on the
sample and measures what the decoded acquisition-weight rule does to the predicted curve.

  py -3 recon/drawtiers.py
"""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"
START = {1, 5}
STAR_PER_STAGE = 4
OBSERVED = {1: 0.278, 2: 0.222, 3: 0.167, 4: 0.278, 5: 0.444,
            6: 0.667, 7: 0.556, 8: 0.778, 9: 0.867, 10: 0.889}


def fisher2x2(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact p for [[a, b], [c, d]]."""
    n1, n2, k = a + b, c + d, a + c
    tot = n1 + n2
    row = range(max(0, k - n2), min(k, n1) + 1)

    def p(x):
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(tot, k)

    obs = p(a)
    return sum(p(x) for x in row if p(x) <= obs + 1e-12)


def load():
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    cards = {c["game_id"]: c for c in
             json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    return hands, cards


def pool(cards, owned, taken, stars, cap, acq_stars: bool):
    w3 = tot = 0.0
    for cid, c in cards.items():
        acq = c["game_id"] == c["type"]
        if acq:
            if c["type"] in owned:
                continue
        elif c["type"] not in owned:
            continue
        limit = float(c["weight"] or 1) if cap == "weight" else cap
        left = limit - taken[cid]
        if left <= 0:
            continue
        if acq and acq_stars:
            w = float(STAR_PER_STAGE - stars[c["type"]] % STAR_PER_STAGE)
        else:
            w = float(c["weight"] or 1) * left
        if w <= 0:
            continue
        tot += w
        if c["weight"] == 3:
            w3 += w
    return w3, tot


def replay(hands, cards, cap, acq_stars: bool) -> dict[int, float]:
    by_run: dict[str, list[dict]] = defaultdict(list)
    for h in hands:
        by_run[h["run"]].append(h)
    per: dict[int, list[float]] = defaultdict(list)
    for hs in by_run.values():
        owned = set(START)
        taken: Counter = Counter()
        stars: Counter = Counter()
        for h in sorted(hs, key=lambda x: x["hand"]):
            w3, tot = pool(cards, owned, taken, stars, cap, acq_stars)
            if tot:
                per[h["hand"]].append(w3 / tot)
            top = h["cards"][0]
            cid = int(top["id"].split("_")[1])
            taken[cid] += 1
            stars[cards[cid]["type"]] += 1
            if cards[cid]["game_id"] == cards[cid]["type"]:
                owned.add(cards[cid]["type"])
    return {h: sum(v) / len(v) for h, v in per.items()}


def mae(pred: dict[int, float]) -> float:
    hs = [h for h in pred if h in OBSERVED]
    return sum(abs(pred[h] - OBSERVED[h]) for h in hs) / len(hs)


def main() -> int:
    hands, cards = load()
    print(f"hands {len(hands)}  cards {sum(len(h['cards']) for h in hands)}  "
          f"card table {len(cards)}")
    print("assumptions: start = Turret + Distortion Field; top card taken; "
          f"acquisition weight = {STAR_PER_STAGE} - (stars % {STAR_PER_STAGE}); "
          "hand = 2 draws + 1 final card, all from the same pool")

    # slot structure of the sample
    early = [h for h in hands if h["hand"] <= 5]
    late = [h for h in hands if h["hand"] >= 6]
    print("\nweight-1 count by slot (slot 3 is the appended final card):")
    for label, hs in (("hands 1-5", early), ("hands 6-10", late)):
        cells = []
        for s in (1, 2, 3):
            cards_s = [h["cards"][s - 1] for h in hs]
            k = sum(1 for c in cards_s if c["weight"] == 1)
            cells.append(f"slot {s}: {k}/{len(cards_s)}")
        print(f"  {label:10s} " + "   ".join(cells))

    s3 = [h["cards"][2] for h in early]
    s12 = [h["cards"][i] for h in early for i in (0, 1)]
    a = sum(1 for c in s3 if c["weight"] == 1)
    b = len(s3) - a
    c = sum(1 for x in s12 if x["weight"] == 1)
    d = len(s12) - c
    p = fisher2x2(a, b, c, d)
    print(f"  early weight-1: slot 3 {a}/{a + b} vs slots 1-2 {c}/{c + d}, "
          f"two-sided Fisher p = {p:.4f}")

    dup = sum(1 for h in hands if len({x["id"] for x in h["cards"]}) < 3)
    print(f"  hands with a repeated card: {dup}/{len(hands)} "
          "(decoded: a picked card gets weight 0 for the rest of the hand)")

    print("\npredicted weight-3 share by hand (model = pool mix):")
    rows = {}
    for cap in (3, "weight"):
        for acq in (False, True):
            pred = replay(hands, cards, cap, acq)
            label = f"cap {cap}{' + acquisition weight' if acq else ''}"
            rows[label] = pred
            print(f"  {label:26s} MAE {mae(pred):.3f}  " +
                  " ".join(f"{pred.get(h, float('nan')):.2f}" for h in range(1, 11)))
    print(f"  {'observed':26s}       " +
          " ".join(f"{OBSERVED[h]:.2f}" for h in range(1, 11)))

    base = rows["cap 3"]
    with_acq = rows["cap 3 + acquisition weight"]
    print(f"\nacquisition-weight rule moves hand 1 by {with_acq[1] - base[1]:+.1%} "
          f"and hand 10 by {with_acq[10] - base[10]:+.1%}")

    # what a hand-level rule can and cannot do
    print("\nwhat the decoded draw code predicts:")
    print("  * a hand's weight-3 share equals the pool's share (draws are weighted picks)")
    print("  * no repeat inside a hand: seen 0/56, so this part is correct")
    print("  * slot 3 comes from randomFinalCards; early it is 25/30 weight 1 against")
    print("    37/60 for slots 1-2, so the final card is not a plain pool draw")
    print("  * the 28% -> 89% rise is not produced: every cap stays near 28-53% at hand 10")

    print("\nundecoded: the `n` passed to randomCardsInPool, randomFinalCards' weights,")
    print("and `_battle_draw_fix_group` (no reader in any dumped module).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## `recon/dumpmodule.py`  (73 lines)

Dump one Lua module out of extract/script.payload.bin as a readable listing

```python
"""Dump one Lua module out of extract/script.payload.bin as a readable listing.

Same output shape as the other extract/*.dump.txt files. The module is found by
name in extract/lua/manifest.json, and the arm64 (FR2) blob is preferred.

  py -3 recon/dumpmodule.py BattleChoiceTurnTablePanel.lua extract/BattleChoiceTurnTablePanel.dump.txt
  py -3 recon/dumpmodule.py BattleChoiceTurnTablePanel.lua /tmp/x.txt --proto 5
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "recon"))

import ljparse as L  # noqa: E402

DEFAULT_PAYLOAD = ROOT / "extract" / "script.payload.bin"
DEFAULT_MANIFEST = ROOT / "extract" / "lua" / "manifest.json"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("out")
    ap.add_argument("--proto", type=int, default=None)
    ap.add_argument("--payload", default=str(DEFAULT_PAYLOAD))
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    a = ap.parse_args(argv)

    buf = Path(a.payload).read_bytes()
    recs = json.loads(Path(a.manifest).read_text(encoding="utf-8"))["records"]
    rs = [x for x in recs if x["name"] == a.name]
    if not rs:
        raise SystemExit(f"no record named {a.name}")
    rs.sort(key=lambda x: 0 if x["flags"] & 0x08 else 1)
    r = rs[0]
    blob = buf[r["blob_off"]:r["blob_off"] + r["size"]]
    d = L.parse_dump(blob)
    lines: list[str] = []
    lines.append(f"== {a.name} flags={d['flags']:#x} protos={len(d['protos'])}")
    lines.append(d["chunkname"])
    for i, p in enumerate(d["protos"]):
        if a.proto is not None and i != a.proto:
            continue
        lines.append(f"\n===== proto #{i}  {p['nbytes']}B flags={p['flags']:#x} "
                     f"params={p['numparams']} frame={p['framesize']} bc={p['sizebc']} "
                     f"uv={p['sizeuv']} kgc={len(p['kgc'])} kn={len(p['kn'])}")
        for j, k in enumerate(p["kgc"]):
            if isinstance(k, dict) and "__table__" in k:
                t = k["__table__"]
                lines.append(f"  kgc[{j}] TABLE {len(t)} entries")
                for kk, vv in t.items():
                    lines.append(f"      {kk!r} -> {vv!r}")
            elif isinstance(k, dict):
                lines.append(f"  kgc[{j}] CHILD #{k['__child__'].get('idx')}")
            else:
                lines.append(f"  kgc[{j}] = {k!r}")
        for j, k in enumerate(p["kn"]):
            lines.append(f"  kn[{j}] = {k!r}")
        for line in L.disasm(p):
            lines.append(line)
    out = Path(a.out)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out}  {out.stat().st_size:,} bytes  protos={len(d['protos'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## `recon/emit_kb.py`  (340 lines)

Emit kb/upgrades.json from the decoded config modules

```python
"""Emit kb/upgrades.json from the decoded config modules.

Every value written here is read out of `extract/script.payload.bin` (and, for
text, out of `extract/en_us.ab`) by the recon tools; nothing is hand-entered.
Fields the shipped config does not carry are written as null with an evidence
entry saying so, because a null with provenance is information and a
plausible-looking default is a lie.

Three inputs, all generated:
  kb/enums.json    - the game's enum tables (python recon/enums.py)
  kb/statmap.json  - engine property -> model stat, the schema-rule-2 decision file
  extract/en_us.ab - the shipped English text (read by recon/l10n.py)

Usage:  python recon/emit_kb.py
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from enums import prop_enum  # noqa: E402
from kbextract import CARD_FIELDS, ROUGE_FIELDS, slot_view, walk  # noqa: E402
from l10n import Strings  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def _arg(name: str, default: str) -> Path:
    return Path(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else Path(default)


PAYLOAD = _arg("--payload", ROOT / "extract" / "script.payload.bin")
BUNDLE = _arg("--bundle", ROOT / "extract" / "en_us.ab")
MANIFEST = _arg("--manifest", ROOT / "extract" / "lua" / "manifest.json")
OUT = _arg("--out", ROOT / "kb" / "upgrades.json")
VERSION = str(_arg("--version", "8.1.1"))
VERSION_CODE = int(str(_arg("--version-code", "126")))
APK = ROOT / "apk" / "base.apk"


def source_path(p: Path) -> str:
    """Name a source by where it really is: repo-relative when inside the repo."""
    try:
        return p.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return p.as_posix()

SRC_CARD = "script.payload.bin:battle_rouge_card.lua proto#4"
SRC_ROUGE = "script.payload.bin:battle_rouge.lua proto#4"
SRC_ENUM = "script.payload.bin:_enums.lua proto#0 (BattlePropEnum)"
SRC_TEXT = "en_us.ab:TextAsset m_Script + StringEnums.lua (SID->line)"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def as_list(v):
    """Normalise a slot that may be a scalar, an array or a dedup reference."""
    if isinstance(v, dict):
        if "__table__" in v:
            t = v["__table__"]
            return [t[k] for k in sorted(t) if t[k] is not None]
        return v
    if isinstance(v, tuple) and v and v[0] == "ref":
        return {"ref": v[1]}
    if v in (0, None):
        return None
    return [v]


def flat(d: dict) -> dict:
    """Make a nested extracted table JSON-safe without losing keys."""
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out[str(k)] = {str(kk): vv for kk, vv in v.items() if vv is not None}
        elif isinstance(v, tuple) and v and v[0] == "ref":
            out[str(k)] = {"ref": v[1]}
        else:
            out[str(k)] = v
    return out


def load_statmap() -> dict:
    return json.loads((ROOT / "kb" / "statmap.json").read_text(encoding="utf-8"))


def resolve_props(props: dict, names: dict[int, str], statmap: dict) -> tuple[list, list, list]:
    """Split one card's `_addProps` into (props, model ops, unmapped names)."""
    out, ops, dropped = [], [], []
    for pid, value in sorted(props.items(), key=lambda kv: int(kv[0])):
        i = int(pid)
        name = names.get(i)
        if name is None:
            raise KeyError(f"property id {i} is not in BattlePropEnum")
        entry = statmap["props"].get(name)
        if entry is None:
            raise KeyError(f"property {name} ({i}) is missing from kb/statmap.json")
        out.append({"id": i, "prop": name, "value": value})
        model = entry.get("model")
        if model is None:
            dropped.append(name)
            continue
        v = model["scale"] * value
        if model["mode"] == "mul":
            v += model["offset"]
        ops.append({"stat": model["stat"], "mode": model["mode"], "value": round(v, 6)})
    return out, ops, dropped


def resolve_buffs(buffs, buff_cfg: dict, buff_types: dict[int, str]) -> list:
    """Name each attached buff.  The id is enough to join battle_buff.lua, whose
    `_type` slot indexes BattleBuffTypeEnum; that is where the short name comes
    from.  Param sub-slot names are NOT established, so they are published raw."""
    out = []
    for bid, params in sorted(buffs.items(), key=lambda kv: int(kv[0])):
        i = int(bid)
        cfg = buff_cfg.get(i)
        if cfg is None and i not in buff_cfg:
            raise KeyError(f"buff id {i} is not in battle_buff.lua")
        type_id = cfg.get(4) if isinstance(cfg, dict) else None
        out.append({
            "id": i,
            "registered": cfg is not None,
            "type_id": type_id,
            "type_name": buff_types.get(type_id) if isinstance(type_id, int) else None,
            "params": flat(params) if isinstance(params, dict) else params,
        })
    return out


def main() -> int:
    import cardextract
    cardextract.BUF = PAYLOAD.read_bytes()
    cardextract.RECS = json.loads(MANIFEST.read_text(encoding="utf-8"))["records"]
    cards, _ = walk("battle_rouge_card.lua")
    rouge, _ = walk("battle_rouge.lua")
    buff_cfg, _ = walk("battle_buff.lua")
    statmap = load_statmap()
    names = {v: k for k, v in prop_enum().items()}
    buff_types = {v: k for k, v in json.loads(
        (ROOT / "kb" / "enums.json").read_text(encoding="utf-8"))["enums"]["BattleBuffTypeEnum"].items()}
    text = Strings(BUNDLE)
    payload_hash = sha256(PAYLOAD)

    upgrades = []
    stats = {"named": 0, "with_props": 0, "with_ops": 0, "dropped_props": set()}
    for cid in sorted(cards):
        c = slot_view(cards[cid], CARD_FIELDS)
        r = slot_view(rouge.get(cid, {}), ROUGE_FIELDS)
        ev = []

        def note(field, source, conf):
            ev.append({"field": field, "source": source, "confidence": conf})

        entry = {
            "id": f"card_{cid}",
            "game_id": cid,
            "name": text.card_name(c.get("_nameSid")),
            "text": text.card_desc(c.get("_descSid")),
            "short_text": text.card_short_desc(c.get("_shortDescSid")),
            "rarity": None,
            "tags": [],
            "ops": [],
            "props": [],
            "buffs": [],
            "max_stacks": None,
            "weight": c.get("_weight"),
            "type": c.get("_type"),
            "stage": c.get("_stage"),
            "unlock_level": c.get("_unlockLevel"),
            "belong_weapon": c.get("_belongWeapon"),
            "central_ban": c.get("_centralBanCard"),
            "prev_rouge_card": as_list(c.get("_prevRougeCard")),
            "unlock_weapon_cards": as_list(c.get("_unlockWeaponCards")),
            "weapon_tree_type": c.get("_weaponTreeType"),
            "name_key": None,
            "desc_key": None,
            "effects": None,
            "unlock": {"min_level": c.get("_unlockLevel")},
        }

        if c.get("_nameSid") is not None:
            entry["name_key"] = f"SID_BATTLE_ROUGE_CARD_NAMESID_{c['_nameSid']}"
        if c.get("_descSid") is not None:
            entry["desc_key"] = f"SID_BATTLE_ROUGE_CARD_DESCSID_{c['_descSid']}"
        if entry["name"] is not None:
            stats["named"] += 1

        if r:
            entry["effects"] = flat(r)

        if isinstance(r.get("_addProps"), dict):
            props, ops, dropped = resolve_props(r["_addProps"], names, statmap)
            entry["props"] = props
            entry["ops"] = ops
            stats["with_props"] += 1
            stats["with_ops"] += 1 if ops else 0
            stats["dropped_props"].update(dropped)

        if isinstance(r.get("_attachBuffs"), dict):
            entry["buffs"] = resolve_buffs(r["_attachBuffs"], buff_cfg, buff_types)

        for f in ("weight", "type", "stage", "unlock_level", "central_ban",
                  "prev_rouge_card", "unlock_weapon_cards"):
            note(f, SRC_CARD, "observed")
        note("name_key", SRC_CARD, "observed")
        note("desc_key", SRC_CARD, "observed")
        note("name", SRC_TEXT, "observed")
        note("text", SRC_TEXT, "observed")
        note("short_text", SRC_TEXT, "observed")
        note("belong_weapon", SRC_CARD, "observed")
        note("effects", SRC_ROUGE, "observed")
        note(
            "props",
            "battle_rouge._addProps keys are BattlePropEnum ids; each id is named "
            "by the game's own enum table, and every id used here is present in it",
            "observed",
        )
        note(
            "ops",
            "derived by joining props to kb/statmap.json (schema rule 2). "
            "Properties whose model mapping is null are published in props and "
            "dropped from ops: they are weapon mechanics the advisor model does "
            "not represent, not values it can price",
            "derived",
        )
        note(
            "buffs",
            "battle_rouge._attachBuffs is buffId -> params; ids join "
            "battle_buff.lua, whose _type indexes BattleBuffTypeEnum. Param "
            "sub-slot names are not established and are published raw",
            "observed",
        )
        note(
            "max_stacks",
            "_selectMax (slot 12) is absent on all 264 cards; "
            "BattleRougePool.initOriginPool reads it but the config never sets "
            "it, so no cap is published rather than a guessed one",
            "observed",
        )
        note(
            "rarity",
            "the card config has no quality field; _weight is the game's own "
            "scarcity number and is published separately",
            "observed",
        )
        entry["evidence"] = ev
        upgrades.append(entry)

    kb = {
        "game": {
            "package": "com.cyberjoy.x3",
            "version": VERSION,
            "version_code": VERSION_CODE,
            "engine": "unity-il2cpp + tolua lua (LuaJIT BCDUMP v2)",
        },
        "extracted_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sources": [
            {"kind": "lua-bytecode", "path": source_path(PAYLOAD),
             "sha256": payload_hash},
            {"kind": "localization", "path": source_path(BUNDLE),
             "sha256": sha256(BUNDLE)},
            {"kind": "apk", "path": "apk/base.apk",
             "sha256": sha256(APK) if APK.is_file() else "absent"},
        ],
        "enums": {name: len(t) for name, t in
                  json.loads((ROOT / "kb" / "enums.json").read_text(encoding="utf-8"))["enums"].items()},
        "stat_model": {
            "decision_file": "kb/statmap.json",
            "status": statmap.get("status"),
            "decided_by": statmap.get("decided_by"),
            "model_stats": statmap["model_stats"],
            "mapped_props": sorted(k for k, v in statmap["props"].items() if v.get("model")),
            "unmapped_props_used_by_cards": sorted(stats["dropped_props"]),
            "evidence": [
                {"field": "model_stats", "source": "engine/score.py DEFAULTS", "confidence": "observed"},
                {"field": "mapped_props",
                 "source": "kb/statmap.json: entries with a non-null model; names come from "
                           "BattlePropEnum, semantics from the game's own card descriptions",
                 "confidence": "derived"},
            ],
        },
        "draw_model": {
            "offer_count": 3,
            "evidence": [
                {"field": "offer_count",
                 "source": "BattleChoiceUpgradePanel.lua: _cardNum = (caller arg) or 3",
                 "confidence": "observed"},
                {"field": "weight",
                 "source": "BattleRougePool.createWeaponDropGroup / createRougeDropGroup",
                 "confidence": "observed"},
                {"field": "selection",
                 "source": "BattleRougePool.randomIndexByWeights / randomCardsInPool",
                 "confidence": "observed"},
            ],
            "weapon_card_weight": "weights[id] = _weight * getWeaponMultiply(id)   (no ceil)",
            "rogue_card_weight": "weights[id] = ceil(_weight * (originMax - taken) * mult)",
            "weapon_multiplier": "getWeaponMultiply(w) = _weaponWeightMultiplier[w] or 1",
            "rogue_multiplier": "0 if the parent weapon is inactive; getWeaponMultiply(w) if it is the god weapon; else getWeaponMultiply(w) / (getWeaponStage(w) + 1)",
            "weight_bonus_type2": "w = w * (1 + battleEffect37 / 100)   -- setCommonDrop's _cardWeightFunc, _type == 2 only",
            "dedupe": "randomCardsInPool sets weights[pick] = 0 after each draw, so one hand cannot contain the same card twice",
            "fallback": "when the drop group is exhausted the slot is filled from randomFinalCards() (weapon cards keyed by _weaponLastCard)",
            "sources": [
                "BattleRougePool.createWeaponDropGroup",
                "BattleRougePool.createRougeDropGroup",
                "BattleRougePool.setCommonDrop",
                "BattleRougePool.randomIndexByWeights",
                "BattleRougePool.dropFromGroup",
                "BattleRougePool.randomCardsInPool",
            ],
        },
        "upgrades": upgrades,
    }

    out = OUT
    out.write_text(json.dumps(kb, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size:,} bytes)")
    print(f"upgrades: {len(upgrades)}")
    print(f"named: {stats['named']}/{len(upgrades)}   with props: {stats['with_props']}   "
          f"with model ops: {stats['with_ops']}")
    print(f"weights: {sorted({u['weight'] for u in upgrades})}")
    print(f"types: {sorted({u['type'] for u in upgrades})}")
    print(f"unmapped props in use: {len(stats['dropped_props'])} -> {sorted(stats['dropped_props'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

## `recon/enums.py`  (175 lines)

Extract the game's own enum tables from `_enums.lua` (and the buff field map)

```python
"""Extract the game's own enum tables from `_enums.lua` (and the buff field map).

Why this exists
---------------
`battle_rouge.lua` stores a card's stat effects as a map of **numeric property
ids** -> deltas (`_addProps`) and a map of **buff ids** -> params
(`_attachBuffs`).  Until the ids are named, `ops` cannot be filled and every card
scores 0.  The names are not in the config modules; they are in `_enums.lua`,
which ships the five enum tables the battle code indexes by:

    WeaponEnum, BattleTriggerEnum, BattleBuffTypeEnum, BattlePropEnum, BattleBuffEnum

`BattlePropEnum` is the property registry (163 names -> ids) and covers every
one of the 53 ids that 264 cards actually use.  `battle_buff.lua`'s field map
(the hashed `k...` keys) is extracted here too so the buff rows can be named.

Output: kb/enums.json  (generated -- never hand-edit)

Usage:  python recon/enums.py [--check]
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cardextract import load  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAYLOAD = ROOT / "extract" / "script.payload.bin"
OUT = ROOT / "kb" / "enums.json"

# The same field-name cipher the config modules use: h = (h*131 + byte) % P.
BASE, MOD = 131, 16777213


def enc(name: str) -> str:
    h = 0
    for ch in name:
        h = (h * BASE + (ord(ch) & 0xFF)) % MOD
    return f"k{h}"


def enum_tables(module: str) -> list[tuple[str, dict]]:
    """Walk one module's constant pool; each string constant immediately before
    a table constant names that table (the builder emits Name, Table, Name,
    Table...).  This is a positional pairing, not a guess: the pool is flat and
    the builder binds them in that order."""
    d = load(module)
    pairs: list[tuple[str, dict]] = []
    for p in d["protos"]:
        name = None
        for k in p["kgc"]:
            if isinstance(k, str):
                name = k
            elif isinstance(k, dict) and "__table__" in k and name:
                pairs.append((name, k["__table__"]))
                name = None
    return pairs


def prop_enum() -> dict[str, int]:
    for name, table in enum_tables("_enums.lua"):
        if name == "BattlePropEnum":
            return table
    raise KeyError("BattlePropEnum not found in _enums.lua")


def buff_field_map() -> dict[int, str]:
    """battle_buff.lua's slot map: hashed key -> slot number, with the hash
    cracked against the game's own identifier vocabulary."""
    d = load("battle_buff.lua")
    fieldmap = None
    for p in d["protos"]:
        for k in p["kgc"]:
            if not (isinstance(k, dict) and "__table__" in k):
                continue
            t = k["__table__"]
            if not t or not all(isinstance(kk, str) and kk.startswith("k") for kk in t):
                continue
            vals = list(t.values())
            if all(isinstance(v, int) for v in vals) and sorted(vals) == list(range(1, len(vals) + 1)):
                fieldmap = t
                break
        if fieldmap:
            break
    if fieldmap is None:
        raise KeyError("battle_buff.lua field map not found")

    vocab = set()
    for m in json.load(open(ROOT / "extract" / "lua" / "index.json", encoding="utf-8")).values():
        vocab.update(m.get("strings", []))
    plain = {enc(s): s for s in vocab}
    return {fieldmap[k]: plain.get(k, f"<uncracked {k}>") for k in fieldmap}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def build() -> dict:
    enums = {name: table for name, table in enum_tables("_enums.lua")}
    props = enums["BattlePropEnum"]
    if len(props) != len(set(props.values())):
        raise ValueError("BattlePropEnum ids are not unique")
    return {
        "source": "script.payload.bin:_enums.lua proto#0",
        "payload_sha256": sha256(PAYLOAD),
        "enums": enums,
        "prop_by_id": {str(v): k for k, v in sorted(props.items(), key=lambda kv: kv[1])},
        "buff_fields": {str(k): v for k, v in sorted(buff_field_map().items())},
    }


def check(kb: dict | None = None) -> int:
    """Verify the enum coverage against the ids the 264 cards actually use."""
    from kbextract import walk

    kb = kb or json.loads(OUT.read_text(encoding="utf-8"))
    props = kb["enums"]["BattlePropEnum"]
    buffs = kb["enums"]["BattleBuffEnum"]
    buff_fields = kb["buff_fields"]

    rouge, _ = walk("battle_rouge.lua")
    used_props: set[int] = set()
    used_buffs: set[int] = set()
    for e in rouge.values():
        ap = e.get(8)
        if isinstance(ap, dict):
            used_props.update(int(k) for k in ap)
        ab = e.get(7)
        if isinstance(ab, dict):
            used_buffs.update(int(k) for k in ab)

    # buff ids may live in battle_buff.lua instead of BattleBuffEnum
    from kbextract import walk as walk2  # noqa: PLC0415
    buff_cfg, _ = walk2("battle_buff.lua")
    buff_ids = {int(k) for k in buff_cfg}

    miss_p = sorted(used_props - {int(v) for v in props.values()})
    miss_b = sorted(used_buffs - ({int(v) for v in buffs.values()} | buff_ids))
    print(f"BattlePropEnum: {len(props)} names, {len(set(props.values()))} ids")
    print(f"  card _addProps uses {len(used_props)} ids -> unmapped {miss_p or 'none'}")
    print(f"BattleBuffEnum: {len(buffs)} named buffs; battle_buff.lua has {len(buff_ids)} entries")
    print(f"  card _attachBuffs uses {len(used_buffs)} ids -> unmapped {miss_b or 'none'}")
    print(f"buff field map: {len(buff_fields)} slots "
          f"({sum(1 for v in buff_fields.values() if v.startswith('<'))} uncracked)")
    if miss_p or miss_b:
        print("FAIL: ids used by cards are not named by the shipped enums")
        return 1
    print("OK: every prop id and every buff id a card uses is named")
    return 0


def main(argv: list[str]) -> int:
    if "--check" in argv:
        return check()
    kb = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(kb, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size:,} bytes)")
    for name, table in kb["enums"].items():
        print(f"  {name:22s} {len(table):3d} entries")
    return check(kb)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `recon/finalcard.py`  (156 lines)

Is the last card of a hand a different draw? Decode `randomFinalCards` and `n`

```python
"""Is the last card of a hand a different draw? Decode `randomFinalCards` and `n`.

`BattleRougePool.randomCardsInPool` (proto #53) draws the hand:

    [0019]-[0024]  ids, weights = createRougeDropGroup(...)   ; the weighted pool
    [0025]-[0050]  weight[weapon] = _stageStarNum - stars % _stageStarNum  ; acquisition cards
    [0051]-[0055]  for i = 1, n do
    [0056]-[0063]    pick = dropFromGroup(ids, weights, filter)   ; nil when none left
    [0099]-[0108]    if pick == nil then assert; append randomFinalCards() end
    [0111]-[0123]  shuffle the result

So every card in a full hand is a weighted pick from the same pool, without
replacement. `randomFinalCards` is the **fallback when the pool cannot fill the
hand**, not an extra card.

`randomFinalCards` (proto #56) picks a weapon whose `_weaponLastCard` is set and
not at max star, weights it by its card weight x the weapon multiplier, and
returns that weapon's last card. All 13 entries of `_weaponLastCard` are
weight-3 cards (proto #0, 14-entry table, Turret nil).

`n` is `_battleCore._lastRougeSelectCardNum` (BattlePlayer [0029]-[0046]); it is
set to 4 when the ad refresh procs ([0024]-[0026]) and is 3 otherwise. The
sample has 3 cards in every hand.

  py -3 recon/finalcard.py
  py -3 recon/finalcard.py --json kb/finalcard-2026-12-11.json
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ljparse as L  # noqa: E402

SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"


def pool_module():
    buf = (ROOT / "extract" / "script.payload.bin").read_bytes()
    recs = json.loads((ROOT / "extract" / "lua" / "manifest.json").read_text())["records"]
    rs = [r for r in recs if r["name"] == "BattleRougePool.lua"]
    rs.sort(key=lambda r: 0 if r["flags"] & 0x08 else 1)
    return L.parse_dump(buf[rs[0]["blob_off"]:rs[0]["blob_off"] + rs[0]["size"]])


def last_cards(module) -> dict[int, int]:
    for k in module["protos"][0]["kgc"]:
        if isinstance(k, dict) and "__table__" in k:
            t = k["__table__"]
            if t.get(1) is None and len(t) == 14:
                return {w: c for w, c in t.items() if 2 <= w <= 14}
    raise SystemExit("no _weaponLastCard table")


def slot_table(hands) -> dict:
    out = {}
    for label, sel in (("all", lambda h: True),
                       ("hands 1-5", lambda h: h["hand"] <= 5),
                       ("hands 6-10", lambda h: h["hand"] >= 6)):
        hs = [h for h in hands if sel(h)]
        per = []
        for s in range(3):
            c = Counter(h["cards"][s]["weight"] for h in hs)
            per.append({str(k): v for k, v in sorted(c.items())})
        out[label] = {"hands": len(hs), "by_slot": per}
    return out


def perm_slot3(hands, pick, trials=20000, seed=0) -> float:
    """p-value: slot 3 weight-1 count is at least this high when slots are shuffled."""
    sel = [h for h in hands if pick(h)]
    obs = sum(1 for h in sel if h["cards"][2]["weight"] == 1)
    rng = random.Random(seed)
    hits = 0
    ws = [[c["weight"] for c in h["cards"]] for h in sel]
    for _ in range(trials):
        tot = 0
        for w in ws:
            rng.shuffle(w)
            tot += w[2] == 1
        hits += tot >= obs
    return hits / trials


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)

    module = pool_module()
    last = last_cards(module)
    cards = {c["game_id"]: c for c in
             json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]

    wname = {c["type"]: c["name"] for c in cards.values()
             if c["game_id"] == c["type"]}
    print(f"_weaponLastCard entries: {len(last)} (key 1 nil)")
    for w, cid in sorted(last.items()):
        c = cards[cid]
        print(f"  key {w:2d} -> card {cid:4d}  {c['name']:24s} weight {c['weight']}  "
              f"({wname[c['type']]})")
    print(f"weight-3 among them: {sum(1 for cid in last.values() if cards[cid]['weight'] == 3)}"
          f"/{len(last)}")
    print("randomFinalCards is called only when dropFromGroup returns nil "
          "(proto #53 [0062], [0099]-[0108])")
    print("n = _lastRougeSelectCardNum (BattlePlayer [0029]-[0046]); 4 after an ad refresh, "
          "3 otherwise")

    tabs = slot_table(hands)
    out = {"date": "2026-12-11", "last_cards": {str(w): cid for w, cid in sorted(last.items())},
           "slots": tabs}
    for label, v in tabs.items():
        print(f"\n{label}: {v['hands']} hands")
        for s, c in enumerate(v["by_slot"]):
            print(f"  slot {s + 1}: " + "  ".join(f"w{k}={n}" for k, n in c.items()))

    early = [h for h in hands if h["hand"] <= 5]
    late = [h for h in hands if h["hand"] >= 6]
    p_early = perm_slot3(hands, lambda h: h["hand"] <= 5)
    p_late = perm_slot3(hands, lambda h: h["hand"] >= 6)
    rep = sum(1 for h in hands
              if len({c["id"] for c in h["cards"]}) < len(h["cards"]))
    print(f"\nslot-3 weight-1 excess, hands 1-5: permutation p = {p_early:.3f} "
          f"({sum(1 for h in early if h['cards'][2]['weight'] == 1)}/{len(early)} vs "
          f"{sum(1 for h in early for c in h['cards'] if c['weight'] == 1)}/{3 * len(early)} in the hand)")
    print(f"slot-3 weight-1 excess, hands 6-10: permutation p = {p_late:.3f}")
    print(f"hands with a repeated card: {rep}/{len(hands)} (draw is without replacement)")
    offered_last = sum(1 for h in hands for c in h["cards"]
                       if int(c["id"].split("_")[1]) in set(last.values()))
    print(f"offers of the 13 last cards: {offered_last} of {3 * len(hands)}")

    out.update({"p_slot3_early": p_early, "p_slot3_late": p_late,
                "hands_with_repeat": rep, "offers_of_last_cards": offered_last,
                "verdict": ("The last card is not a separate draw in normal play. All three "
                            "cards come from one weighted draw without replacement; "
                            "randomFinalCards only fills a hand when the pool is too small, "
                            "and it returns weight-3 last cards, which is the opposite of the "
                            "early slot-3 excess of weight-1 cards.")})
    print("\nverdict: the last card is not a separate draw; randomFinalCards is a fallback "
          "that returns weight-3 last cards and never fires with 55-110 eligible cards")
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## `recon/fitcap.py`  (289 lines)

Can the 56 real hands pin down the stack cap (`originMax`)? The decoded draw model is rogue card weight = ceil(_weight * (originMax - taken) * mult) `originMax` is abs...

```python
"""Can the 56 real hands pin down the stack cap (`originMax`)?

The decoded draw model is

    rogue card weight = ceil(_weight * (originMax - taken) * mult)

`originMax` is absent from all 264 cards (`_selectMax` is empty), so the term has
no number. This script asks a narrower question: do the 56 observed hands rule out
any candidate cap?

Model, with every assumption printed at run time:

* A hand shows 3 distinct cards drawn with probability proportional to weight.
* The top card is always taken, so the take sequence is `cards[0]` of each hand.
* `taken` counts the copies of that card id already taken in the same run.
* A weapon's own card (game_id == type) is eligible only while that weapon is not
  owned. Every other card is eligible only while its weapon is owned.
* `mult` = 1. The god-weapon split and the crisis-zone tilt are not modelled,
  because the sample is one Normal stage and no circle data exists.
* A card taken `cap` times has weight 0 and leaves the pool.
* Start state: Turret, plus the weapon of every non-new card seen in hand 1.

The prediction is the expected weight-3 share of the *eligible pool*, compared with
the observed share of the three cards actually shown. That mix is the quantity the
sample measures directly.

A second, clearly-labelled variant (`stage1`) adds one undecoded hypothesis: only
stage-1 cards of an owned weapon are eligible. All 38 weight-3 cards are stage 1, so
this tests whether the stage field explains the observed rise. It is a lead, not a
decoded rule.

One cap value is not a number: `weight` sets each card's cap to its own weight (1, 2 or
3). It is a hypothesis, not a decoded rule: no module in `extract/` ties the two fields
together. It is included because the cycle report compares it with the other caps.

  py -3 recon/fitcap.py
  py -3 recon/fitcap.py --json kb/fitcap-2026-12-11.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"
CAPS = (1, 2, 3, 4, 5, 99999, "weight")


def load() -> tuple[list[dict], dict[str, dict]]:
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    cards = json.loads(KB.read_text(encoding="utf-8"))["upgrades"]
    return data["hands"], {c["id"]: c for c in cards}


def start_owned(hands: list[dict], kb: dict[str, dict]) -> set[int]:
    """Turret plus every weapon whose non-new card appears in a hand 1."""
    owned = {1}
    for h in hands:
        if h["hand"] != 1:
            continue
        for c in h["cards"]:
            if c.get("new") or not c.get("id") or c["id"] not in kb:
                continue
            owned.add(kb[c["id"]]["type"])
    return owned


def pool_weights(owned: set[int], taken: Counter, cap: int,
                 kb: dict[str, dict], stage_gate: int | None = None) -> tuple[float, float]:
    """(weight-3 weight, total weight) of the eligible pool."""
    w3 = tot = 0.0
    for cid, c in kb.items():
        acq = c["game_id"] == c["type"]
        if acq:
            if c["type"] in owned:
                continue
        elif c["type"] not in owned:
            continue
        if stage_gate is not None and not acq and (c.get("stage") or 1) > stage_gate:
            continue
        limit = float(c["weight"] or 1) if cap == "weight" else cap
        remaining = limit - taken[cid]
        if remaining <= 0:
            continue
        w = float(c["weight"] or 1) * remaining
        tot += w
        if c["weight"] == 3:
            w3 += w
    return w3, tot


def run_cap(hands: list[dict], kb: dict[str, dict], cap: int,
            stage_gate: int | None = None) -> dict:
    owned0 = start_owned(hands, kb)
    by_run: dict[str, list[dict]] = defaultdict(list)
    for h in hands:
        by_run[h["run"]].append(h)

    rows = []
    loglik = 0.0
    for run, hs in by_run.items():
        owned = set(owned0)
        taken: Counter = Counter()
        for h in sorted(hs, key=lambda x: x["hand"]):
            w3, tot = pool_weights(owned, taken, cap, kb, stage_gate)
            p = w3 / tot if tot else float("nan")
            obs_cards = [c for c in h["cards"] if c.get("weight") is not None]
            k = sum(1 for c in obs_cards if c["weight"] == 3)
            n = len(obs_cards)
            if n == 3 and 0.0 < p < 1.0:
                loglik += (math.log(math.comb(n, k)) + k * math.log(p)
                           + (n - k) * math.log(1 - p))
            rows.append({"run": run, "hand": h["hand"], "pred": p, "k": k, "n": n})
            top = h["cards"][0]
            if top.get("id"):
                taken[top["id"]] += 1
                if kb[top["id"]]["game_id"] == kb[top["id"]]["type"]:
                    owned.add(kb[top["id"]]["type"])
    return {"rows": rows, "loglik": loglik, "owned0": sorted(owned0)}


def by_hand(rows: list[dict]) -> list[dict]:
    out = []
    for i in range(1, 11):
        rs = [r for r in rows if r["hand"] == i]
        if not rs:
            continue
        pred = sum(r["pred"] for r in rs) / len(rs)
        k = sum(r["k"] for r in rs)
        n = sum(r["n"] for r in rs)
        out.append({"hand": i, "pred": pred, "k": k, "n": n,
                    "obs": k / n if n else float("nan")})
    return out


def fit_variant(hands: list[dict], kb: dict[str, dict],
                stage_gate: int | None) -> dict:
    results = {}
    for cap in CAPS:
        r = run_cap(hands, kb, cap, stage_gate)
        table = by_hand(r["rows"])
        n_all = sum(x["n"] for x in table)
        k_all = sum(x["k"] for x in table)
        results[cap] = {
            "loglik": r["loglik"],
            "mae": sum(abs(x["pred"] - x["obs"]) for x in table) / len(table),
            "pred_overall": sum(x["pred"] * x["n"] for x in table) / n_all,
            "obs_overall": k_all / n_all,
            "table": table,
        }
    ranked = sorted(CAPS, key=lambda c: -results[c]["loglik"])
    return {"caps": results, "best": ranked[0],
            "gap": results[ranked[0]]["loglik"] - results[ranked[1]]["loglik"],
            "runner_up": ranked[1],
            "spread": max(abs(results[c]["pred_overall"] - results[2]["pred_overall"])
                          for c in CAPS if c != 99999)}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="", help="write the result to this path")
    a = ap.parse_args(argv)

    hands, kb = load()
    print(f"hands {len(hands)}  cards {sum(len(h['cards']) for h in hands)}  "
          f"card table {len(kb)}")
    print("assumptions: mult=1; top card taken; acquisition card gated on ownership; "
          "start = Turret + hand-1 non-new weapons")

    variants = {"open": None, "stage1": 1}
    fitted = {}
    for name, gate in variants.items():
        note = ("all cards of an owned weapon eligible" if gate is None else
                "HYPOTHESIS H1: only stage-1 cards of an owned weapon eligible")
        print(f"\n=== eligibility: {note} ===")
        fitted[name] = fit_variant(hands, kb, gate)
        res = fitted[name]["caps"]
        for cap in CAPS:
            v = res[cap]
            label = "weight" if cap == "weight" else str(cap)
            print(f"\ncap {label:>5}  loglik {v['loglik']:8.2f}  MAE {v['mae']:.3f}  "
                  f"pred overall {v['pred_overall']:.1%}  observed {v['obs_overall']:.1%}")
            print("  hand:  " + " ".join(f"{x['hand']:>6}" for x in v["table"]))
            print("  pred:  " + " ".join(f"{x['pred']:>6.2f}" for x in v["table"]))
            print("  obs:   " + " ".join(f"{x['obs']:>6.2f}" for x in v["table"]))
        f = fitted[name]
        spread = max(abs(res[c]["pred_overall"] - res[2]["pred_overall"])
                     for c in CAPS if c not in (99999, "weight"))
        best_label = ("weight - HYPOTHESIS, not a decoded rule" if f["best"] == "weight"
                      else str(f["best"]))
        print(f"\nbest {best_label} ({res[f['best']]['pred_overall']:.1%} vs observed "
              f"{res[f['best']]['obs_overall']:.1%}); gap to {f['runner_up']} "
              f"{f['gap']:.2f} log-lik units; caps 2-5 move the share by {spread:.1%}")

    # What the data does contain: a taken card is offered again, which rules out cap 1.
    by_run: dict[str, list[dict]] = defaultdict(list)
    for h in hands:
        by_run[h["run"]].append(h)
    reoffer = Counter()
    stacks = Counter()
    for run, hs in by_run.items():
        taken: Counter = Counter()
        for h in sorted(hs, key=lambda x: x["hand"]):
            for c in h["cards"]:
                if c.get("id") and taken[c["id"]]:
                    reoffer[taken[c["id"]]] += 1
            top = h["cards"][0]
            if top.get("id"):
                taken[top["id"]] += 1
                stacks[taken[top["id"]]] += 1
    print(f"  offered again after 1 take: {reoffer[1]}, after 2 takes: {reoffer[2]}")
    print(f"  takes that reached stack 2: {stacks[2]}; stack 3: {stacks[3]}")
    print(f"  => cap 1 (remove on take) is contradicted; cap >= 2 is required.")

    def summary(name: str) -> dict:
        f = fitted[name]
        res = f["caps"]
        return {
            "eligibility": ("all owned-weapon cards" if variants[name] is None else
                            "hypothesis H1: stage-1 cards only"),
            "caps": {str(c): {"loglik": round(v["loglik"], 3),
                              "mae_by_hand": round(v["mae"], 4),
                              "pred_overall": round(v["pred_overall"], 4),
                              "obs_overall": round(v["obs_overall"], 4),
                              "table": [{"hand": x["hand"],
                                         "pred": round(x["pred"], 4),
                                         "obs": round(x["obs"], 4),
                                         "k": x["k"], "n": x["n"]} for x in v["table"]]}
                     for c, v in res.items()},
            "best": f["best"],
            "gap_to_next": round(f["gap"], 3),
            "separated": f["gap"] >= 1.0 and f["spread"] >= 0.05,
            "spread_caps_2_to_5": round(f["spread"], 4),
            "mae_ok": res[f["best"]]["mae"] < 0.10,
        }

    if a.json:
        out = {
            "date": "2026-12-11",
            "source": str(SAMPLE.relative_to(ROOT)).replace("\\", "/"),
            "question": "can originMax be pinned down from 56 hands?",
            "assumptions": [
                "mult = 1 (no god-weapon split, no crisis tilt; one Normal stage)",
                "the top card of each hand is the card taken",
                "an acquisition card is eligible only while its weapon is unowned",
                "other cards are eligible only while their weapon is owned",
                "start weapons = Turret + weapons of hand-1 non-new cards",
                "a card at stack == cap has weight 0",
            ],
            "variants": {name: summary(name) for name in variants},
            "evidence_cap_at_least_2": {"reoffer_after_1": reoffer[1],
                                        "reoffer_after_2": reoffer[2],
                                        "stacks_2": stacks[2]},
            "weight_cap_hypothesis": {
                "rule": "cap = the card's own weight (1, 2 or 3); no module in extract/ ties the two fields together",
                "pred_overall": round(fitted["open"]["caps"]["weight"]["pred_overall"], 4),
                "pred_hand_1": round(fitted["open"]["caps"]["weight"]["table"][0]["pred"], 4),
                "pred_hand_10": round(fitted["open"]["caps"]["weight"]["table"][-1]["pred"], 4),
                "note": ("Matches the whole-run share by accident. It is 17 points too "
                         "high at hand 1 and stays near 53% while the game reaches 89%. "
                         "Hypothesis, not a decoded rule."),
            },
            "verdict": {
                "open": ("NOT identifiable. The predicted curve is flat near 28% "
                         "against an observed rise from 28% to 89%, so the likelihood "
                         "orders caps on a wrong level. Caps 2-5 move the overall "
                         "share by about 1.3 points. Only cap 1 is excluded: a card "
                         "was offered again 9 times after one take, and 5 takes "
                         "reached stack 2. The cap = weight hypothesis fits the average "
                         "by accident (51.4% against 48.8%) but is 17 points too high at "
                         "hand 1 and 36 points too low at hand 10. Publish no cap value."),
                "stage1": ("H1 (stage-1 cards only) lifts the level to about 42-44% "
                           "but the curve stays flat, so caps 2-5 are still not "
                           "separated (about 1.5 points, under 1.5 log-lik units). "
                           "H1 is a lead, not a decoded filter."),
            },
        }
        Path(a.json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {a.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `recon/godfit.py`  (309 lines)

Can the god-weapon multiplier explain the late weight-3 tilt? Decoded rule (`BattleRougePool.dump.txt` proto #46, [0078]-[0118]): weight = ceil(_weight * (originMax -...

```python
"""Can the god-weapon multiplier explain the late weight-3 tilt?

Decoded rule (`BattleRougePool.dump.txt` proto #46, [0078]-[0118]):

    weight = ceil(_weight * (originMax - taken) * mult)

and `mult` depends on the weapon:

* the god weapon:            getWeaponMultiply(weapon)
* every other owned weapon:  getWeaponMultiply(weapon) / (getWeaponStage(weapon) + 1)
* a weapon not owned:        0 (its rogue cards are not in the pool)

`getWeaponMultiply` returns `_weaponWeightMultiplier[weapon]`, or 1 when unset
(proto #13). `_weaponWeightMultiplier` starts empty and only `setWeaponMultiply`
writes it (proto #14), so in a normal run the god weapon keeps 1 and every other
weapon is divided by `stage + 1`.

`getWeaponStage` (proto #41) is `ceil((stars + 1) / 4)` with the 4 from
`_rogue_upgrade_star_num` (`extract/lua/index.json` line 211384). `stars` is the
count of that weapon's cards taken so far; `checkRemoveCardFromPool` adds 1 per
take (proto #24, [0055]-[0059]). So a weapon with 0-3 takes has stage 1 and its
cards weigh half of the god weapon's.

The test: replay the six runs, give one weapon the undivided multiplier, and see
whether the predicted weight-3 share follows the observed 28% -> 89%. Because the
multiplier is per weapon, the test also reports which weapon would have to be
god, and the ceiling: with an infinite boost the predicted share becomes that
weapon's own weight-3 share, whatever the rest of the pool is.

  py -3 recon/godfit.py
  py -3 recon/godfit.py --json kb/god-2026-12-11.json
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"
CONFIG = ROOT / "kb" / "drawconfig.json"
STAR_PER_STAGE = 4              # _rogue_upgrade_star_num
START = {1, 5}                  # Turret + Distortion Field, forced by the sample
BOOSTS = (1, 2, 3, 4, 6, 8, 12, 20, 50, 1000)
INFINITE = 1e9
WEAPON_NAME = {}


def load():
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    cards = {c["id"]: c for c in json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    for c in cards.values():
        WEAPON_NAME.setdefault(c["type"], c["name"])
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))["tables"]["battle_global.lua"]
    runs: dict[str, list[dict]] = defaultdict(list)
    for h in hands:
        runs[h["run"]].append(h)
    for hs in runs.values():
        hs.sort(key=lambda x: x["hand"])
    return runs, cards, cfg


def stage(stars: int) -> int:
    return math.ceil((stars + 1) / STAR_PER_STAGE)


def observed_by_hand(runs) -> dict[int, float]:
    """Weight-3 share of the three cards shown, per hand, from the sample."""
    per: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for hs in runs.values():
        for h in hs:
            obs = [c for c in h["cards"] if c.get("weight") is not None]
            per[h["hand"]][0] += sum(1 for c in obs if c["weight"] == 3)
            per[h["hand"]][1] += len(obs)
    return {h: k / n for h, (k, n) in per.items() if n}


FOCUS = 5                       # Distortion Field


def pool(cards, owned, taken, stars, god, boost, cap):
    """(weight-3 weight, total weight, god weight, Distortion Field weight)."""
    w3 = tot = godw = dfw = 0.0
    for cid, c in cards.items():
        acq = c["game_id"] == c["type"]
        if acq:
            if c["type"] in owned:
                continue
        elif c["type"] not in owned:
            continue
        limit = float(c["weight"] or 1) if cap == "weight" else cap
        left = limit - taken[cid]
        if left <= 0:
            continue
        if c["type"] == god:
            mult = boost
        else:
            mult = 1.0 / (stage(stars.get(c["type"], 0)) + 1)
        w = float(c["weight"] or 1) * left * mult
        tot += w
        if c["weight"] == 3:
            w3 += w
        if god is not None and c["type"] == god:
            godw += w
        if c["type"] == FOCUS:
            dfw += w
    return w3, tot, godw, dfw


def replay(runs, cards, god, boost, cap) -> dict[int, dict]:
    """Per-hand mean prediction, observed count, and god-weapon share of offers."""
    per_hand: dict[int, list[dict]] = defaultdict(list)
    for hs in runs.values():
        owned = set(START)
        taken: Counter = Counter()
        stars: Counter = Counter()
        for h in hs:
            w3, tot, godw, dfw = pool(cards, owned, taken, stars, god, boost, cap)
            obs = [c for c in h["cards"] if c.get("weight") is not None]
            per_hand[h["hand"]].append({
                "pred": w3 / tot if tot else float("nan"),
                "god": godw / tot if tot else float("nan"),
                "df": dfw / tot if tot else float("nan"),
                "k": sum(1 for c in obs if c["weight"] == 3),
                "n": len(obs),
                "god_offers": sum(1 for c in obs if god is not None
                                  and cards[c["id"]]["type"] == god),
                "df_offers": sum(1 for c in obs if cards[c["id"]]["type"] == FOCUS),
            })
            top = h["cards"][0]
            if top.get("id"):
                taken[top["id"]] += 1
                w = cards[top["id"]]["type"]
                stars[w] += 1
                if cards[top["id"]]["game_id"] == w:
                    owned.add(w)
    out = {}
    for hand, rows in per_hand.items():
        out[hand] = {
            "pred": sum(r["pred"] for r in rows) / len(rows),
            "pred_god": sum(r["god"] for r in rows) / len(rows),
            "pred_df": sum(r["df"] for r in rows) / len(rows),
            "k": sum(r["k"] for r in rows),
            "n": sum(r["n"] for r in rows),
            "god_offers": sum(r["god_offers"] for r in rows),
            "df_offers": sum(r["df_offers"] for r in rows),
        }
    return out


def score(table: dict[int, dict], observed: dict[int, float]) -> dict:
    hs = [h for h in range(1, 11) if h in table and h in observed]
    mae = sum(abs(table[h]["pred"] - observed[h]) for h in hs) / len(hs)
    overall = sum(table[h]["pred"] for h in hs) / len(hs)
    late = [h for h in hs if h >= 6]
    late_pred = sum(table[h]["pred"] for h in late) / len(late)
    late_k = sum(table[h]["k"] for h in late)
    late_n = sum(table[h]["n"] for h in late)
    return {
        "mae": mae,
        "pred_overall": overall,
        "pred_late": late_pred,
        "obs_late": late_k / late_n,
        "pred_god_late": sum(table[h]["pred_god"] for h in late) / len(late),
        "obs_god_late": (sum(table[h]["god_offers"] for h in late)
                         / sum(table[h]["n"] for h in late)),
        "pred_df_late": sum(table[h]["pred_df"] for h in late) / len(late),
        "obs_df_late": (sum(table[h]["df_offers"] for h in late)
                        / sum(table[h]["n"] for h in late)),
        "curve": [round(table[h]["pred"], 3) for h in hs],
    }


def observed_weapon_mix(runs, cards) -> dict:
    """Late offers by weapon, plus the weight-3 share with each weapon removed."""
    late = [c for hs in runs.values() for h in hs if h["hand"] >= 6
            for c in h["cards"] if c.get("weight") is not None]
    by: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for c in late:
        w = cards[c["id"]]["type"]
        by[w][0] += 1
        by[w][1] += c["weight"] == 3
    k = sum(v[1] for v in by.values())
    out = {}
    for w, (n, kk) in sorted(by.items(), key=lambda x: -x[1][0]):
        rest_n, rest_k = len(late) - n, k - kk
        out[WEAPON_NAME[w]] = {
            "offers": n,
            "weight3": kk,
            "share_of_late_offers": round(n / len(late), 3),
            "w3_within": round(kk / n, 3),
            "w3_without": round(rest_k / rest_n, 3),
        }
    return {"late_offers": len(late), "late_w3": round(k / len(late), 3), "by_weapon": out}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)

    runs, cards, cfg = load()
    observed = observed_by_hand(runs)
    weapons = sorted({c["type"] for c in cards.values() if c["game_id"] == c["type"]})
    print(f"runs {len(runs)}  hands {sum(len(v) for v in runs.values())}  "
          f"weapons {len(weapons)}  stage stars per level {STAR_PER_STAGE}")
    print("decoded: weight = ceil(_weight * (cap - taken) * mult); "
          "mult = 1 for the god weapon, 1/(stage+1) for the rest")
    print("normal-battle god config: " + json.dumps(cfg.get("_normal_battle_god_weapon", {})))
    print("normal-battle god weight config: "
          + json.dumps(cfg.get("_battle_rogue_god_weapon_weight", {})))

    mix = observed_weapon_mix(runs, cards)
    print("observed curve: " + " ".join(f"{observed.get(h, float('nan')):.2f}"
                                       for h in range(1, 11)))
    print(f"\nobserved late (hands 6-10): {mix['late_offers']} offers, "
          f"weight-3 share {mix['late_w3']:.1%}")
    for name, v in mix["by_weapon"].items():
        print(f"  {name:18s} offers {v['offers']:3d}  w3 {v['weight3']:3d}  "
              f"share {v['share_of_late_offers']:5.1%}  w3 within {v['w3_within']:5.1%}  "
              f"w3 without {v['w3_without']:5.1%}")

    results = {}
    for cap_name, cap in (("cap3", 3), ("weight", "weight")):
        print(f"\n=== cap: {cap_name} ===")
        print(f"{'god weapon':18s}{'MAE':>7s}{'overall':>9s}{'late':>7s}{'DF late':>9s}   curve")
        for god in [None] + weapons:
            table = replay(runs, cards, god, 1.0, cap)
            s = score(table, observed)
            label = "none (all 1/(s+1))" if god is None else WEAPON_NAME[god]
            print(f"{label:18s}{s['mae']:7.3f}{s['pred_overall']:9.1%}"
                  f"{s['pred_late']:7.1%}{s['pred_df_late']:9.1%}   "
                  + " ".join(f"{p:.2f}" for p in s["curve"]))
            results[f"{cap_name}|{label}"] = s

        print("\n  ceiling: infinite boost on one weapon (its own weight-3 share)")
        ceilings = {}
        for god in weapons:
            s = score(replay(runs, cards, god, INFINITE, cap), observed)
            ceilings[WEAPON_NAME[god]] = {
                "pred_late": round(s["pred_late"], 4),
                "pred_hand10": round(s["curve"][-1], 4),
                "pred_god_late": round(s["pred_god_late"], 4),
                "pred_df_late": round(s["pred_df_late"], 4),
            }
        for name, v in sorted(ceilings.items(), key=lambda x: -x[1]["pred_late"]):
            print(f"  {name:18s} late {v['pred_late']:6.1%}  hand 10 {v['pred_hand10']:6.1%}  "
                  f"god share {v['pred_god_late']:6.1%}")
        results[f"{cap_name}|ceiling"] = ceilings

        print("\n  best finite boost for Distortion Field as god")
        best = None
        for b in BOOSTS:
            s = score(replay(runs, cards, 5, b, cap), observed)
            if best is None or s["mae"] < best[1]["mae"]:
                best = (b, s)
        b, s = best
        print(f"  boost {b}: MAE {s['mae']:.3f}  overall {s['pred_overall']:.1%}  "
              f"late {s['pred_late']:.1%}  DF share late {s['pred_df_late']:.1%} "
              f"(observed {s['obs_df_late']:.1%})")
        print(f"  curve: " + " ".join(f"{p:.2f}" for p in s["curve"]))
        results[f"{cap_name}|df_best"] = {"boost": b, **s}

    # Is the tilt inside the weapons or between them?
    print("\nwithin-weapon late weight-3 share: median "
          + f"{sorted(v['w3_within'] for v in mix['by_weapon'].values())[len(mix['by_weapon']) // 2]:.1%}"
          + "; a per-weapon multiplier can only change the mix, not this number")

    if a.json:
        out = {
            "date": "2026-12-11",
            "source": {"sample": str(SAMPLE.relative_to(ROOT)).replace("\\", "/"),
                       "card_table": str(KB.relative_to(ROOT)).replace("\\", "/"),
                       "config": str(CONFIG.relative_to(ROOT)).replace("\\", "/")},
            "question": "does the god-weapon multiplier explain the late weight-3 tilt?",
            "decoded_rule": {
                "weight": "ceil(_weight * (originMax - taken) * mult)",
                "mult_god": "getWeaponMultiply(weapon), default 1",
                "mult_other": "getWeaponMultiply(weapon) / (getWeaponStage(weapon) + 1)",
                "stage": f"ceil((stars + 1) / {STAR_PER_STAGE}); stars = cards of that weapon taken",
                "evidence": ["BattleRougePool.dump.txt proto #46 [0078]-[0118]",
                             "BattleRougePool.dump.txt proto #41 (getWeaponStage)",
                             "BattleRougePool.dump.txt proto #13 (getWeaponMultiply default 1)",
                             "BattleRougePool.dump.txt proto #24 [0055]-[0059] (stars +1 per take)",
                             "extract/lua/index.json line 211384 (_rogue_upgrade_star_num = 4)"],
                "god_config": cfg.get("_normal_battle_god_weapon", {}),
                "god_config_note": ("the config maps three keys to weapon ids; the key meaning "
                                    "is not decoded, so every weapon is tested as the god"),
            },
            "observed": mix,
            "observed_curve": {str(h): round(v, 4) for h, v in sorted(observed.items())},
            "results": results,
            "verdict": ("A per-weapon multiplier changes which weapon is offered, not how many "
                        "weight-3 cards that weapon holds. The late tilt is inside almost every "
                        "weapon, so no single god weapon explains it. With Distortion Field as "
                        "god the best finite boost still leaves the curve flat and far below 89% "
                        "at hand 10; the infinite-boost ceiling is Distortion Field's own "
                        "weight-3 share."),
        }
        Path(a.json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
```

## `recon/handsample.py`  (113 lines)

Join the recorded hands with the card table and test the weight-3 share

```python
"""Join the recorded hands with the card table and test the weight-3 share.

The panel badge is not the weight: every card in the sample shows the same
badge, while the table has weights 1, 2 and 3. So the weight comes from
`kb/upgrades.json`, matched by card name.

  python recon/handsample.py --hands local-only/agent-play/hands-2026-12-11.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def binom_two_sided(k: int, n: int, p: float) -> float:
    """Exact two-sided binomial test: sum of all outcomes no more likely than k."""
    def pmf(i: int) -> float:
        return math.comb(n, i) * p ** i * (1 - p) ** (n - i)
    obs = pmf(k)
    return min(1.0, sum(pmf(i) for i in range(n + 1) if pmf(i) <= obs * (1 + 1e-9)))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hands", required=True)
    ap.add_argument("--kb", default=str(ROOT / "kb" / "upgrades.json"))
    ap.add_argument("--out", default="")
    ap.add_argument("--md", default="", help="write a markdown table with panel links to this path")
    args = ap.parse_args(argv)

    kb = json.loads(Path(args.kb).read_text(encoding="utf-8"))["upgrades"]
    by_name: dict[str, list[dict]] = {}
    for c in kb:
        by_name.setdefault(c["name"], []).append(c)

    data = json.loads(Path(args.hands).read_text(encoding="utf-8"))
    rows = []
    missing: set[str] = set()
    for run, hands in data["runs"].items():
        for i, hand in enumerate(hands, start=1):
            cards = []
            for c in hand:
                hit = by_name.get(c["name"], [])
                if c.get("id"):  # a name shared by two cards (Field Amplification)
                    hit = [x for x in hit if x["id"] == c["id"]] or hit
                if len(hit) != 1:
                    missing.add(f"{c['name']} ({len(hit)} matches)")
                if len(hit) == 2 and not c.get("id"):
                    # Same name, two cards with different weights: take the one whose
                    # text matches what the panel showed, else drop it.
                    hit = []
                cards.append({"name": c["name"], "new": c.get("new", False),
                              "weight": hit[0]["weight"] if len(hit) == 1 else None,
                              "id": hit[0]["id"] if len(hit) == 1 else None})
            rows.append({"run": run, "hand": i, "level": i + 1, "cards": cards})

    flat = [c for r in rows for c in r["cards"]]
    known = [c for c in flat if c["weight"] is not None]
    w = Counter(c["weight"] for c in known)
    n = len(known)
    k3 = w[3]
    share = k3 / n if n else 0.0
    new_w = Counter(c["weight"] for c in known if c["new"])
    old_w = Counter(c["weight"] for c in known if not c["new"])

    print(f"hands {len(rows)}  cards {len(flat)}  resolved {n}")
    if missing:
        print("unresolved:", ", ".join(sorted(missing)))
    print(f"weights {dict(sorted(w.items()))}")
    print(f"weight-3 share {share:.3f} ({k3}/{n})")
    print(f"  new-weapon cards: {dict(sorted(new_w.items()))}")
    print(f"  upgrade cards:    {dict(sorted(old_w.items()))}")
    for p in (1 / 3, 0.78):
        print(f"  exact two-sided p vs {p:.3f}: {binom_two_sided(k3, n, p):.4g}")
    by_run = {run: sum(1 for r in rows if r["run"] == run and
                       any(c["weight"] == 3 for c in r["cards"])) for run in data["runs"]}
    print("hands with a weight-3 card, by run:", by_run)
    print("weight-3 share by hand number:")
    for i in range(1, max(len(h) for h in data["runs"].values()) + 1):
        cs = [c for r in rows if r["hand"] == i for c in r["cards"] if c["weight"] is not None]
        if cs:
            print(f"  hand {i:2d}: {sum(1 for c in cs if c['weight'] == 3)}/{len(cs)}")

    if args.md:
        lines = ["| run | hand | level | cards (weight) | frame |", "|---|---|---|---|---|"]
        for r in rows:
            names = ", ".join(f"{c['name']} ({c['weight']}{', new' if c['new'] else ''})"
                             for c in r["cards"])
            link = f"../local-only/agent-play/panels/{r['run']}/hand_{r['hand']:03d}.png"
            lines.append(f"| {r['run']} | {r['hand']} | LV.{r['level']} | {names} | [PNG]({link}) |")
        Path(args.md).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"wrote {args.md} ({len(rows)} rows)")

    if args.out:
        Path(args.out).write_text(json.dumps({
            "stage": data.get("stage"), "rule": data.get("rule"),
            "hands": rows, "cards": n, "weights": dict(sorted(w.items())),
            "weight3_share": share,
            "p_vs_third": binom_two_sided(k3, n, 1 / 3),
            "p_vs_078": binom_two_sided(k3, n, 0.78),
        }, indent=2), encoding="utf-8")
        print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `recon/handsheet.py`  (71 lines)

Build contact sheets from `engine/handrun.py` hands, so one look covers six hands

```python
"""Build contact sheets from `engine/handrun.py` hands, so one look covers six hands.

Each cell is the card rows of one level-up panel, scaled to 620 px wide, with the
hand number burned into the corner. The sheets are a reading aid: they go to the
temp folder, not the repo.

  python recon/handsheet.py --dirs local-only/agent-play/panels/run1 --out D:/cache/tmp/sheets/run1
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

CELL_W = 620
CELL_H = 494
CROP = "crop=1080:860:0:640"


def crop(src: Path, dst: Path, label: str) -> None:
    """No drawn label: the cells fill the grid in hand order, so a sheet of six
    is hands 1-6 read left to right, top to bottom."""
    vf = f"{CROP},scale={CELL_W}:-1"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", vf, "-q:v", "3", str(dst)],
                   check=True)


def sheet(cells: list[Path], out: Path, cols: int) -> None:
    inputs: list[str] = []
    for c in cells:
        inputs += ["-i", str(c)]
    layout = [f"{(i % cols) * CELL_W}_{(i // cols) * CELL_H}" for i in range(len(cells))]
    filt = "".join(f"[{i}:v]" for i in range(len(cells))) + f"xstack=inputs={len(cells)}:layout=" + "|".join(layout)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", filt,
                    "-frames:v", "1", "-q:v", "3", str(out)], check=True)
    print(f"{out}  {len(cells)} hand(s)")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dirs", nargs="+", required=True)
    ap.add_argument("--out", required=True, help="path prefix, .jpg is added")
    ap.add_argument("--per-sheet", type=int, default=6)
    args = ap.parse_args(argv)

    hands: list[Path] = []
    for d in args.dirs:
        hands += sorted(p for p in Path(d).glob("hand_*.png") if not p.stem.endswith("_lv"))
    if not hands:
        print("no hands found", file=sys.stderr)
        return 1
    tmp = Path(args.out).parent
    tmp.mkdir(parents=True, exist_ok=True)
    cells: list[Path] = []
    for h in hands:
        label = f"{h.parent.name[-4:]}-{h.stem[-3:]}"
        c = tmp / f"cell_{h.parent.name}_{h.stem}.jpg"
        crop(h, c, label)
        cells.append(c)
    n = 0
    for i in range(0, len(cells), args.per_sheet):
        group = cells[i:i + args.per_sheet]
        n += 1
        sheet(group, Path(f"{args.out}_{n}.jpg"), 2 if len(group) > 3 else 1)
    print(f"{len(hands)} hands -> {n} sheet(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `recon/kbextract.py`  (155 lines)

Extract the battle_rouge_* config modules with a general register-tracking walker

```python
"""Extract the battle_rouge_* config modules with a general register-tracking walker.

Both `battle_rouge_card.lua` and `battle_rouge.lua` are built by a single
straight-line proto whose shape is:

    TNEW   r6 <hash size>            -- cfg = {}
    TDUP   r7 <template>             -- card = copy of a table constant
    TDUP   r8 <sub-table>            --   optional nested payload
    TSETB  r8 r7 <slot>              --   card[slot] = sub-table
    KSHORT r8 <id>                   --   or a literal key
    TSETV  r7 r6 r8                  -- cfg[id] = card
    TSETB  r7 r6 <id>                -- cfg[id] = card (small ids)

`cardextract.py` handles the first module because it only needs one level of
nesting. `battle_rouge.lua` also nests two levels (`_attachBuffs` is an array
of tables keyed by buff id), so this version tracks every register instead of
hard-coding r7/r8.

The walker is exact: a slot write whose value is not known raises instead of
being silently dropped, so a parse failure is loud rather than a missing field.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ljparse as L  # noqa: E402
from cardextract import load  # noqa: E402

# Field names come from hashing the plaintext against the game's own string
# vocabulary (see recon/_crack2.py).  Key -> slot, both modules.
CARD_FIELDS = {
    1: "_id", 2: "_nameSid", 3: "_descSid", 4: "_shortDescSid",
    5: "_belongWeapon", 6: "_type", 7: "_stage", 8: "_unlockLevel",
    9: "_prevRougeCard", 10: "_weaponTreeType", 11: "_unlockWeaponCards",
    12: "_selectMax", 13: "_weight", 14: "_centralBanCard",
}

# battle_rouge.lua has an 11-slot map; these are the cracked names.
ROUGE_FIELDS = {
    1: "_id", 2: "_parent", 3: "_belongWeapon", 4: "_addEffect",
    5: "_addSkill", 6: "_belongSkill", 7: "_attachBuffs", 8: "_addProps",
    9: "_triggerOn", 10: "_slot10", 11: "_slot11",
}


def _copy(v):
    if isinstance(v, dict):
        return {k: _copy(x) for k, x in v.items()}
    return v


def walk(module: str, which: int = 4):
    """Run the builder proto and return (cfg, stats).

    cfg maps the literal key written by the builder (the card id) to the table
    the builder assembled for it.
    """
    d = load(module)
    p = d["protos"][which]
    regs: dict[int, object] = {}
    cfg: dict = {}
    cfg_reg = None
    stats = {"TDUP": 0, "slots": 0, "nested": 0}
    dis = L.disasm(p)

    for pc, ins in enumerate(p["bc"], start=1):
        op, a, b, c, dd = L.ins_fields(ins)
        if op == "FNEW":
            break                     # metatable wiring; every card is stored
        if op == "TNEW":
            regs[a] = {}
            if dd and cfg_reg is None:
                cfg_reg = a          # first sized table is the config container
                cfg = regs[a]        # alias, so both write paths reach it
        elif op == "TDUP":
            stats["TDUP"] += 1
            v = L.kgc_index(p, dd)
            t = p["kgc"][v]
            if not (isinstance(t, dict) and "__table__" in t):
                raise TypeError(f"pc {pc}: TDUP operand {dd} is not a table")
            regs[a] = _copy(t["__table__"])
        elif op == "KSHORT":
            regs[a] = (dd - 0x10000) if dd & 0x8000 else dd
        elif op == "KNUM":
            regs[a] = p["kn"][dd]
        elif op == "KSTR":
            regs[a] = L.const_str(p, dd).strip("'")
        elif op == "TGETS":
            regs[a] = ("ref", L.const_str(p, dd).strip("'"))
        elif op == "MOV":
            regs[a] = regs.get(b)
        elif op == "TSETB":
            key = c
            if b == cfg_reg:
                cfg[key] = regs[a]
            else:
                container = regs.get(b)
                if not isinstance(container, dict):
                    raise TypeError(f"pc {pc}: TSETB into r{b} which is not a table ({container!r})")
                container[key] = regs[a]
                stats["slots"] += 1
        elif op == "TSETV":
            container = regs.get(b)
            key = regs.get(c)
            if not isinstance(container, dict):
                raise TypeError(f"pc {pc}: TSETV into r{b} which is not a table")
            if key is None:
                raise ValueError(f"pc {pc}: TSETV with unknown key r{c}")
            container[key] = regs[a]
            if b == cfg_reg:
                stats["nested"] += 0
            else:
                stats["slots"] += 1
        elif op in ("TSETS",):
            raise ValueError(f"pc {pc}: TSETS not handled")
        elif op in ("GGET", "UGET", "CALL", "UCLO", "RET0", "RET1", "JMP",
                    "KCDATA", "KPRI", "CAT", "ADDVN", "SUBVN", "MULVN",
                    "DIVVN", "MODVN", "ADDVV", "SUBVV", "UNM", "LEN",
                    "ISEQN", "ISNEN", "ISF", "IST", "ISEQP", "ISNEP",
                    "ISLT", "ISGE", "ISGT", "ISLE", "ISEQV", "ISNEV",
                    "ISEQS", "ISNES", "FORI", "FORL", "ITERN", "ITERL",
                    "ISNEXT", "ITERC", "NOT", "TGETV", "TSETR", "LOOP",
                    "JFORI", "JFORL", "JMP", "TSETM", "KNULL"):
            pass
        else:
            raise ValueError(f"pc {pc}: unhandled {op}: {dis[pc].strip()}")

    return cfg, stats


def slot_view(e: dict, fields: dict[int, str]) -> dict:
    """Name the slots of one extracted entry; drop the all-nil ones."""
    out = {}
    for pos, name in fields.items():
        if pos in e and e[pos] is not None:
            out[name] = e[pos]
    return out


if __name__ == "__main__":
    for mod, fields in (("battle_rouge_card.lua", CARD_FIELDS),
                        ("battle_rouge.lua", ROUGE_FIELDS)):
        cfg, st = walk(mod)
        print(f"{mod}: {len(cfg)} entries, {st['TDUP']} TDUP, {st['slots']} slot writes")
        ids = sorted(cfg)
        print(f"  ids {ids[0]}..{ids[-1]}")
        k = ids[0]
        print(f"  entry {k}: {slot_view(cfg[k], fields)}")
        # which slots are ever populated
        for pos, name in fields.items():
            n = sum(1 for e in cfg.values() if e.get(pos) is not None)
            print(f"    slot {pos:2d} {name:18s} populated on {n:3d}")
```

## `recon/l10n.py`  (160 lines)

Resolve the game's SID string keys to English text

```python
"""Resolve the game's SID string keys to English text.

Two artefacts are needed and both are pure data:

* `extract/en_us.ab` -- the `en_us` AssetBundle (UnityFS, LZ4HC).  Its payload is
  a Unity serialized file whose last object is a TextAsset: `m_Name` = "en_US",
  `m_Script` = a newline-delimited string table (121,217 bytes, 3,480 strings).
* `StringEnums.lua` -- the shipped SID table, `SID_NAME -> line index` (3,480
  entries, indices 1..3480, a strict bijection).

A SID is therefore resolved in one step: `StringEnums[SID_NAME]` -> line.  This is
the exact key `__index` builds for a card, e.g.
`SID_BATTLE_ROUGE_CARD_NAMESID_1` -> 1215 -> "Turret".

Why the TextAsset is located by arithmetic rather than by a parsed header: this
build writes 64-bit header fields (version at +8, metadata size at +16, file size
at +24, data offset at +32) with a `0.0.0` engine string, so a stock
20-byte-header reader mis-parses it.  The object table is not needed to read the
one string table: the blob is the file's last object, and the only 4-byte
length prefix in the file whose `prefix + length` lands on EOF (mod alignment)
is `m_Script`.  The check is self-proving -- a wrong offset cannot land on EOF.

Usage:
  python recon/l10n.py              # self-test + a few cards
  python recon/l10n.py --find TEXT  # which SID holds this text
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cardextract import load  # noqa: E402
from unityfs import read_bundle  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "extract" / "en_us.ab"
MIN_BLOB = 10_000  # the string table; anything smaller is a nested name string


def text_blob(payload: bytes) -> tuple[int, int]:
    """Return (data_offset, length) of the TextAsset m_Script inside `payload`."""
    n = len(payload)
    hits = []
    for off in range(0, n - 4):
        (length,) = struct.unpack_from("<I", payload, off)
        if length < MIN_BLOB:
            continue
        end = off + 4 + length
        if 0 <= n - end < 4 and payload[end:] == b"\0" * (n - end):
            hits.append((off, length))
    if len(hits) != 1:
        raise ValueError(f"expected exactly one m_Script candidate, got {hits[:4]}")
    off, length = hits[0]
    # m_Name must be the aligned string that ends (after 4-byte padding) exactly
    # at the m_Script length prefix `off`.
    for p in range(off - 4, max(off - 68, -1), -4):
        if p < 0:
            break
        (name_len,) = struct.unpack_from("<I", payload, p)
        if not 0 < name_len <= 64:
            continue
        end = p + 4 + name_len
        if ((end + 3) & ~3) == off:
            name = payload[p + 4:end]
            if name.isascii() and all(32 <= b < 127 for b in name):
                return off + 4, length
    raise ValueError(f"no aligned m_Name ends at m_Script offset {off}")


class Strings:
    """SID -> text, resolved from the shipped bundle + StringEnums.lua."""

    def __init__(self, bundle: Path = BUNDLE) -> None:
        payload, meta = read_bundle(bundle)
        off, length = text_blob(payload)
        self.bundle_meta = meta
        self.blob_sha = None
        raw = payload[off:off + length]
        self.text = raw.decode("utf-8")
        self.lines = self.text.split("\n")
        self.sid = _sid_table()
        self._verify()

    def _verify(self) -> None:
        if len(self.lines) != len(self.sid) + 1:
            raise ValueError(f"{len(self.lines)} lines vs {len(self.sid)} SIDs (expected +1)")
        if sorted(self.sid.values()) != list(range(1, len(self.lines))):
            raise ValueError("StringEnums indices are not the bijection 1..N over the text lines")
        if self.lines[0] != "0":
            raise ValueError(f"unexpected leading token {self.lines[0]!r}")

    def get(self, sid_name: str | None) -> str | None:
        if not sid_name:
            return None
        i = self.sid.get(sid_name)
        return None if i is None else self.lines[i]

    def card_name(self, name_sid: int | None) -> str | None:
        return self.get(f"SID_BATTLE_ROUGE_CARD_NAMESID_{name_sid}"
                        if name_sid is not None else None)

    def card_desc(self, desc_sid: int | None) -> str | None:
        return self.get(f"SID_BATTLE_ROUGE_CARD_DESCSID_{desc_sid}"
                        if desc_sid is not None else None)

    def card_short_desc(self, sid: int | None) -> str | None:
        return self.get(f"SID_BATTLE_ROUGE_CARD_SHORTDESCSID_{sid}"
                        if sid is not None else None)

    def buff_text(self, text_sid: int | None) -> str | None:
        return self.get(f"SID_BATTLE_BUFF_TEXTSID_{text_sid}"
                        if text_sid is not None else None)

    def find(self, needle: str) -> list[str]:
        return [k for k, i in self.sid.items() if needle in self.lines[i]]


def _sid_table() -> dict[str, int]:
    """StringEnums.lua is one flat constant table: SID name -> line index."""
    d = load("StringEnums.lua")
    tables = [k["__table__"] for k in d["protos"][0]["kgc"]
              if isinstance(k, dict) and "__table__" in k]
    if len(tables) != 1:
        raise ValueError(f"expected 1 SID table, got {len(tables)}")
    t = tables[0]
    if not all(isinstance(v, int) for v in t.values()):
        raise TypeError("SID table contains non-integer indices")
    return t


def main(argv: list[str]) -> int:
    s = Strings()
    payload, meta = read_bundle(BUNDLE)
    off, length = text_blob(payload)
    print(f"{BUNDLE.name}: {len(payload):,} bytes decompressed, {meta['compression']}")
    print(f"TextAsset m_Script at {off:,} ({length:,} bytes); bundle node {meta['nodes'][0]['path']}")
    print(f"strings: {len(s.lines) - 1:,} | SIDs: {len(s.sid):,} | bijection verified")
    print(f"leading token: {s.lines[0]!r}")

    if "--find" in argv:
        needle = argv[argv.index("--find") + 1]
        for k in s.find(needle)[:40]:
            print(f"  {k} -> {s.lines[s.sid[k]]}")
        return 0

    print()
    for n in (1, 2, 3, 4, 5, 6, 101):
        print(f"  card nameSid {n:3d}: {s.card_name(n)!r}")
    print()
    for b in (1, 2, 11, 15, 19, 20, 23, 24, 35, 39, 57):
        print(f"  buff textSid {b:2d}: {s.buff_text(b)!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `recon/ljparse.py`  (464 lines)

LuaJIT BCDUMP v2 reader + disassembler (pure stdlib, no deps)

```python
"""LuaJIT BCDUMP v2 reader + disassembler (pure stdlib, no deps).

Format taken from the LuaJIT 2.1 sources (`lj_bcdump.h`, `lj_bcread.c`,
`lj_bc.h`) — not guessed:

    dump   = header proto+ 0U
    header = ESC 'L' 'J' versionB flagsU [namelenU nameB*]
    proto  = lengthU pdata
    pdata  = phead bcinsW* uvdataH* kgc* knum* [debugB*]
    phead  = flagsB numparamsB framesizeB numuvB numkgcU numknU numbcU
             [debuglenU [firstlineU numlineU]]
    kgc    = kgctypeU { ktab | (loU hiU) | (rloU rhiU iloU ihiU) | strB* }
    knum   = intU0 | (loU1 hiU)
    ktab   = narrayU nhashU karray* khash*
    ktabk  = ktabtypeU { intU | (loU hiU) | strB* }

Notes that cost time to learn:
  * `numbcU` is stored as (real instruction count - 1); bc[0] is synthesized by
    the loader (BC_FUNCF/FUNCV) and is NOT in the dump.
  * protos are dumped children-first and a parent refers to a child through a
    KGC_CHILD constant, which pops the most recently dumped proto. So a single
    .luac file holds a flat list of protos, not a nested tree.
  * sizekgc / sizekn / sizebc are ULEB128, not single bytes.

Validation: every proto's consumed length must equal its declared lengthU, and
the dump must end exactly at the record's declared blob length. `--check`
asserts that for all 1562 records in the archive.
"""

from __future__ import annotations

import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAYLOAD = os.path.join(ROOT, "extract", "script.payload.bin")
MANIFEST = os.path.join(ROOT, "extract", "lua", "manifest.json")

KGC_CHILD, KGC_TAB, KGC_I64, KGC_U64, KGC_COMPLEX, KGC_STR = range(6)
KTAB_NIL, KTAB_FALSE, KTAB_TRUE, KTAB_INT, KTAB_NUM, KTAB_STR = range(6)

PROTO_CHILD, PROTO_VARARG, PROTO_FFI, PROTO_NOJIT, PROTO_ILOOP = 1, 2, 4, 8, 16

# lj_bc.h BCDEF order, verbatim.
OPS = """
ISLT ISGE ISLE ISGT ISEQV ISNEV ISEQS ISNES ISEQN ISNEN ISEQP ISNEP
ISTC ISFC IST ISF ISTYPE ISNUM
MOV NOT UNM LEN
ADDVN SUBVN MULVN DIVVN MODVN ADDNV SUBNV MULNV DIVNV MODNV
ADDVV SUBVV MULVV DIVVV MODVV POW CAT
KSTR KCDATA KSHORT KNUM KPRI KNIL
UGET USETV USETS USETN USETP UCLO FNEW
TNEW TDUP GGET GSET TGETV TGETS TGETB TGETR TSETV TSETS TSETB TSETM TSETR
CALLM CALL CALLMT CALLT ITERC ITERN VARG ISNEXT
RETM RET RET0 RET1
FORI JFORI FORL IFORL JFORL ITERL IITERL JITERL LOOP ILOOP JLOOP JMP
BNOT BAND BOR BXOR BSHL BSHR BSAR
FUNCF IFUNCF JFUNCF FUNCV IFUNCV JFUNCV FUNCC FUNCCW
""".split()
OPNUM = {n: i for i, n in enumerate(OPS)}

# Operand modes, transcribed from the same BCDEF table.
_ABC = {  # name -> (a, b, c) modes; None means "unused"
    "ISLT": ("var", None, "var"), "ISGE": ("var", None, "var"),
    "ISLE": ("var", None, "var"), "ISGT": ("var", None, "var"),
    "ISEQV": ("var", None, "var"), "ISNEV": ("var", None, "var"),
    "ISEQS": ("var", None, "str"), "ISNES": ("var", None, "str"),
    "ISEQN": ("var", None, "num"), "ISNEN": ("var", None, "num"),
    "ISEQP": ("var", None, "pri"), "ISNEP": ("var", None, "pri"),
    "ISTC": ("dst", None, "var"), "ISFC": ("dst", None, "var"),
    "IST": (None, None, "var"), "ISF": (None, None, "var"),
    "ISTYPE": ("var", None, "lit"), "ISNUM": ("var", None, "lit"),
    "MOV": ("dst", None, "var"), "NOT": ("dst", None, "var"),
    "UNM": ("dst", None, "var"), "LEN": ("dst", None, "var"),
    "ADDVN": ("dst", "var", "num"), "SUBVN": ("dst", "var", "num"),
    "MULVN": ("dst", "var", "num"), "DIVVN": ("dst", "var", "num"),
    "MODVN": ("dst", "var", "num"),
    "ADDNV": ("dst", "var", "num"), "SUBNV": ("dst", "var", "num"),
    "MULNV": ("dst", "var", "num"), "DIVNV": ("dst", "var", "num"),
    "MODNV": ("dst", "var", "num"),
    "ADDVV": ("dst", "var", "var"), "SUBVV": ("dst", "var", "var"),
    "MULVV": ("dst", "var", "var"), "DIVVV": ("dst", "var", "var"),
    "MODVV": ("dst", "var", "var"), "POW": ("dst", "var", "var"),
    "CAT": ("dst", "rbase", "rbase"),
    "KSTR": ("dst", None, "str"), "KCDATA": ("dst", None, "cdata"),
    "KSHORT": ("dst", None, "lits"), "KNUM": ("dst", None, "num"),
    "KPRI": ("dst", None, "pri"), "KNIL": ("base", None, "base"),
    "UGET": ("dst", None, "uv"), "USETV": ("uv", None, "var"),
    "USETS": ("uv", None, "str"), "USETN": ("uv", None, "num"),
    "USETP": ("uv", None, "pri"), "UCLO": ("rbase", None, "jump"),
    "FNEW": ("dst", None, "func"),
    "TNEW": ("dst", None, "lit"), "TDUP": ("dst", None, "tab"),
    "GGET": ("dst", None, "str"), "GSET": ("var", None, "str"),
    "TGETV": ("dst", "var", "var"), "TGETS": ("dst", "var", "str"),
    "TGETB": ("dst", "var", "lit"), "TGETR": ("dst", "var", "var"),
    "TSETV": ("var", "var", "var"), "TSETS": ("var", "var", "str"),
    "TSETB": ("var", "var", "lit"), "TSETM": ("base", None, "num"),
    "TSETR": ("var", "var", "var"),
    "CALLM": ("base", "lit", "lit"), "CALL": ("base", "lit", "lit"),
    "CALLMT": ("base", None, "lit"), "CALLT": ("base", None, "lit"),
    "ITERC": ("base", "lit", "lit"), "ITERN": ("base", "lit", "lit"),
    "VARG": ("base", "lit", "lit"), "ISNEXT": ("base", None, "jump"),
    "RETM": ("base", None, "lit"), "RET": ("rbase", None, "lit"),
    "RET0": ("rbase", None, "lit"), "RET1": ("rbase", None, "lit"),
    "FORI": ("base", None, "jump"), "JFORI": ("base", None, "jump"),
    "FORL": ("base", None, "jump"), "IFORL": ("base", None, "jump"),
    "JFORL": ("base", None, "lit"), "ITERL": ("base", None, "jump"),
    "IITERL": ("base", None, "jump"), "JITERL": ("base", None, "lit"),
    "LOOP": ("rbase", None, "jump"), "ILOOP": ("rbase", None, "jump"),
    "JLOOP": ("rbase", None, "lit"), "JMP": ("rbase", None, "jump"),
    "BNOT": ("dst", None, "var"), "BAND": ("dst", "var", "var"),
    "BOR": ("dst", "var", "var"), "BXOR": ("dst", "var", "var"),
    "BSHL": ("dst", "var", "var"), "BSHR": ("dst", "var", "var"),
    "BSAR": ("dst", "var", "var"),
    "FUNCF": ("rbase", None, None), "IFUNCF": ("rbase", None, None),
    "JFUNCF": ("rbase", None, "lit"), "FUNCV": ("rbase", None, None),
    "IFUNCV": ("rbase", None, None), "JFUNCV": ("rbase", None, "lit"),
    "FUNCC": ("rbase", None, None), "FUNCCW": ("rbase", None, None),
}
PRI = {0: "nil", 1: "false", 2: "true"}
BCBIAS_J = 0x8000


class Reader:
    __slots__ = ("b", "o", "be")

    def __init__(self, b: bytes, o: int = 0, be: bool = False) -> None:
        self.b, self.o, self.be = b, o, be

    def u8(self) -> int:
        v = self.b[self.o]
        self.o += 1
        return v

    def u16(self) -> int:
        v = int.from_bytes(self.b[self.o:self.o + 2], "big" if self.be else "little")
        self.o += 2
        return v

    def u32(self) -> int:
        v = int.from_bytes(self.b[self.o:self.o + 4], "big" if self.be else "little")
        self.o += 4
        return v

    def uleb(self) -> int:
        val = 0
        shift = 0
        while True:
            byte = self.b[self.o]
            self.o += 1
            val |= (byte & 0x7F) << shift
            if byte < 0x80:
                return val
            shift += 7

    def mem(self, n: int) -> bytes:
        v = self.b[self.o:self.o + n]
        if len(v) != n:
            raise EOFError(f"short read {n} at {self.o}")
        self.o += n
        return v

    def text(self, n: int) -> str:
        return self.mem(n).decode("utf-8", "replace")


def _dbl(lo: int, hi: int) -> float:
    return struct.unpack("<d", struct.pack("<Q", ((hi & 0xFFFFFFFF) << 32) | lo))[0]


def read_ktabk(rd: Reader):
    tp = rd.uleb()
    if tp >= KTAB_STR:
        return rd.text(tp - KTAB_STR)
    if tp == KTAB_INT:
        v = rd.uleb()
        return v - (1 << 32) if v & 0x80000000 else v
    if tp == KTAB_NUM:
        lo, hi = rd.uleb(), rd.uleb()
        return _dbl(lo, hi)
    if tp == KTAB_TRUE:
        return True
    if tp == KTAB_FALSE:
        return False
    return None


def read_ktab(rd: Reader) -> dict:
    narray, nhash = rd.uleb(), rd.uleb()
    t: dict = {}
    for i in range(narray):
        t[i + 1] = read_ktabk(rd)
    for _ in range(nhash):
        k = read_ktabk(rd)
        t[k] = read_ktabk(rd)
    return t


def read_kgc(rd: Reader, stack: list):
    tp = rd.uleb()
    if tp >= KGC_STR:
        return rd.text(tp - KGC_STR)
    if tp == KGC_TAB:
        return {"__table__": read_ktab(rd)}
    if tp == KGC_I64:
        lo, hi = rd.uleb(), rd.uleb()
        v = ((hi & 0xFFFFFFFF) << 32) | lo
        return v - (1 << 64) if v & (1 << 63) else v
    if tp == KGC_U64:
        lo, hi = rd.uleb(), rd.uleb()
        return ((hi & 0xFFFFFFFF) << 32) | lo
    if tp == KGC_COMPLEX:
        rlo, rhi, ilo, ihi = rd.uleb(), rd.uleb(), rd.uleb(), rd.uleb()
        return complex(_dbl(rlo, rhi), _dbl(ilo, ihi))
    if tp == KGC_CHILD:
        if not stack:
            raise ValueError("child constant with empty proto stack")
        return {"__child__": stack.pop()}
    raise ValueError(f"bad kgc type {tp}")


def read_knum(rd: Reader):
    isnum = rd.b[rd.o] & 1
    v = rd.uleb()
    if isnum:
        hi = rd.uleb()
        return _dbl(v >> 1, hi)
    val = v >> 1
    return val - (1 << 32) if val & 0x80000000 else val


def read_proto(rd: Reader, stripped: bool, stack: list) -> dict:
    start = rd.o
    p: dict = {}
    p["flags"] = rd.u8()
    p["numparams"] = rd.u8()
    p["framesize"] = rd.u8()
    p["sizeuv"] = rd.u8()
    sizekgc = rd.uleb()
    sizekn = rd.uleb()
    sizebc = rd.uleb() + 1
    sizedbg = 0
    if not stripped:
        sizedbg = rd.uleb()
        if sizedbg:
            p["firstline"] = rd.uleb()
            p["numline"] = rd.uleb()
    p["sizebc"] = sizebc
    p["bc"] = [rd.u32() for _ in range(sizebc - 1)]
    p["uv"] = [rd.u16() for _ in range(p["sizeuv"])]
    p["kgc"] = [read_kgc(rd, stack) for _ in range(sizekgc)]
    p["kn"] = [read_knum(rd) for _ in range(sizekn)]
    if sizedbg:
        p["dbg"] = rd.mem(sizedbg)
    p["nbytes"] = rd.o - start
    return p


def parse_dump(blob: bytes) -> dict:
    rd = Reader(blob)
    if blob[:3] != b"\x1bLJ":
        raise ValueError("not LuaJIT bytecode")
    rd.o = 3  # skip ESC 'L' 'J'
    version = rd.u8()
    flags = rd.uleb()
    rd.be = bool(flags & 0x01)
    stripped = bool(flags & 0x02)
    chunkname = ""
    if not stripped:
        chunkname = rd.text(rd.uleb())
    protos: list = []
    stack: list = []
    while True:
        if rd.o < len(blob) and blob[rd.o] == 0:
            rd.o += 1
            break
        plen = rd.uleb()
        if not plen:
            break
        p0 = rd.o
        p = read_proto(rd, stripped, stack)
        if rd.o - p0 != plen:
            raise ValueError(f"proto length {rd.o - p0} != declared {plen} at {p0}")
        p["idx"] = len(protos)
        protos.append(p)
        stack.append(p)
    if rd.o != len(blob):
        raise ValueError(f"trailing {len(blob) - rd.o} bytes")
    return {
        "version": version,
        "flags": flags,
        "chunkname": chunkname,
        "protos": protos,
        "main": protos[-1] if protos else None,
        "consumed": rd.o,
        "total": len(blob),
    }


# --- disassembly ------------------------------------------------------------

def ins_fields(ins: int) -> tuple[str, int, int, int, int]:
    """Split a BCIns exactly as lj_bc.h does.

        bc_op(i) = i & 0xff
        bc_a(i)  = (i >> 8) & 0xff
        bc_c(i)  = (i >> 16) & 0xff
        bc_b(i)  = (i >> 24)
        bc_d(i)  = (i >> 16)

    A/D-format instructions put a single 16-bit D in the B|C slots, so
    anything that reads `c` for a D operand silently truncates to 8 bits.
    """
    op = OPS[ins & 0xFF]
    a = (ins >> 8) & 0xFF
    c = (ins >> 16) & 0xFF
    b = (ins >> 24) & 0xFF
    d = (ins >> 16) & 0xFFFF
    return op, a, b, c, d


def kgc_index(p: dict, operand: int) -> int:
    """Bytecode operands reference kgc in REVERSE dump order.

    lj_bcread writes constant i to `pt->k[i - sizekgc]` while the operand
    encodes `~i`; net effect for a reader holding the dump order:
    real = sizekgc - 1 - operand. Verified against TDUP/GGET operands in
    battle_rouge_card.lua (operand 7 -> kgc[376], a table; operand 0 ->
    kgc[383], 'requireLua').
    """
    return len(p["kgc"]) - 1 - operand


def const_str(p: dict, operand: int) -> str:
    """Resolve a KGC operand to a printable constant."""
    idx = kgc_index(p, operand)
    kgc = p["kgc"]
    if 0 <= idx < len(kgc):
        v = kgc[idx]
        if isinstance(v, dict):
            if "__table__" in v:
                return f"<table {len(v['__table__'])} entries>"
            ch = v["__child__"]
            return f"<child proto #{ch.get('idx')}>"
        return repr(v)
    return f"<kgc?{idx}>"


def disasm(p: dict, base_pc: int = 0, fr2: bool = True) -> list[str]:
    """One line per instruction, LuaJIT register/constant notation.

    Operand source depends on the instruction format:
      * Bmode is unused  -> AD format, the operand is the 16-bit `d`
      * otherwise        -> ABC format, operands are `a` / `b` / `c`

    In FR2 mode (the arm64 build this game ships) the function slot occupies
    two registers, so a call's arguments start at A+2 instead of A+1.
    """
    out = []
    nchild = sum(1 for k in p["kgc"] if isinstance(k, dict) and "__child__" in k)
    out.append(f"; framesize={p['framesize']} params={p['numparams']} "
               f"uv={p['sizeuv']} kgc={len(p['kgc'])} kn={len(p['kn'])} "
               f"bc={p['sizebc']} children={nchild}")
    for pc, ins in enumerate(p["bc"], start=1):
        op, a, b, c, d = ins_fields(ins)
        am, bm, cm = _ABC.get(op, ("?", "?", "?"))
        ad = bm is None  # no B operand -> the third field is really D
        opnd = d if ad else c
        args = []
        if am not in (None, "___"):
            args.append(f"r{a}")
        if not ad and bm not in (None, "___"):
            args.append(f"r{b}")
        if cm == "str":
            args.append(const_str(p, opnd))
        elif cm == "num":
            args.append(f"kn[{opnd}]={p['kn'][opnd]!r}" if opnd < len(p["kn"]) else f"kn?{opnd}")
        elif cm in ("tab", "func", "cdata"):
            args.append(f"{const_str(p, opnd)} [{cm} {opnd}]")
        elif cm == "uv":
            args.append(f"uv{opnd}")
        elif cm == "pri":
            args.append(PRI.get(opnd, str(opnd)))
        elif cm == "jump":
            args.append(f"-> {base_pc + pc + 1 + (opnd - BCBIAS_J)}")
        elif cm == "lits":
            args.append(str(opnd - 0x10000 if opnd & 0x8000 else opnd))
        elif cm == "lit":
            args.append(str(opnd))
        elif cm in ("var", "base", "rbase", "dst"):
            args.append(f"r{opnd}")
        line = f"  [{pc:04d}] {op:8s} {' '.join(args)}"
        if op in ("CALL", "CALLM", "ITERC", "ITERN", "CALLT", "CALLMT"):
            # lj_parse.c emits BCINS_ABC(BC_CALL, base, 2, nargs+1): B is the
            # result count + 1, C is the argument count + 1.
            first = a + (2 if fr2 else 1)
            line += (f"   ; nargs={c - 1} nres={b - 1} args=r{first}..r{first + c - 2}"
                     if c > 1 else f"   ; nargs=0 nres={b - 1}")
        out.append(line)
    return out


def main(argv: list[str]) -> int:
    buf = open(PAYLOAD, "rb").read()
    manifest = json.load(open(MANIFEST))
    records = manifest["records"]

    mode = argv[0] if argv else "--check"

    if mode == "--check":
        ok = bad = 0
        bads = []
        for r in records:
            blob = buf[r["blob_off"]:r["blob_off"] + r["size"]]
            try:
                d = parse_dump(blob)
                if d["consumed"] == d["total"]:
                    ok += 1
                else:
                    bad += 1
                    bads.append((r["name"], "len", d["consumed"], d["total"]))
            except Exception as e:  # noqa: BLE001
                bad += 1
                bads.append((r["name"], repr(e)))
        print(f"exact-parse: {ok}/{len(records)}   failed: {bad}")
        for b in bads[:5]:
            print("  ", b)
        return 0 if bad == 0 else 1

    if mode == "--dump":
        name = argv[1]
        for r in records:
            if r["name"] != name:
                continue
            blob = buf[r["blob_off"]:r["blob_off"] + r["size"]]
            d = parse_dump(blob)
            print(f"== {name}  flags={d['flags']:#x}  version={d['version']}  "
                  f"protos={len(d['protos'])}  {d['consumed']}/{d['total']} bytes")
            print(f"   chunkname: {d['chunkname']}")
            for i, p in enumerate(d["protos"]):
                print(f"\n-- proto #{i}  ({p['nbytes']} bytes)")
                for i2, k in enumerate(p["kgc"]):
                    if isinstance(k, dict) and "__table__" in k:
                        print(f"   kgc[{i2}] = TABLE ({len(k['__table__'])} entries)")
                        for kk, vv in list(k["__table__"].items())[:400]:
                            print(f"       {kk!r}: {vv!r}")
                    else:
                        print(f"   kgc[{i2}] = {k!r}"[:400])
                for i2, k in enumerate(p["kn"]):
                    print(f"   kn[{i2}] = {k!r}")
                for line in disasm(p):
                    print(line)
            return 0
        print(f"{name} not found")
        return 1

    print("usage: ljparse.py [--check|--dump NAME]")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `recon/ljscan.py`  (175 lines)

Enumerate the LuaJIT bytecode archive inside script.payload.bin

```python
"""Enumerate the LuaJIT bytecode archive inside script.payload.bin.

The payload is NOT a concatenation of `luac` 5.x chunks (the `\\x1bLua` strings in
it are ordinary Lua string constants — "LuaUnity", "LuaHelper", ...). It is an
archive of LuaJIT bytecode records:

    u32  name_len            (exact byte count, no NUL)
    u8   name[name_len]      e.g. b"BattleRougePool.lua"
    ...  zero padding to a 4-byte boundary (measured from the record start)
    u32  blob_len
    u8   blob[blob_len]      starts with b"\\x1bLJ\\x02"  (LuaJIT BCDUMP v2)

Record starts are 4-byte aligned. Verified: blob_off + blob_len lands on the next
record (modulo zero padding), and the embedded chunkname inside each blob repeats
the record's own path — two independent sources agreeing on identity.

Usage:  python recon/ljscan.py [--extract NAME ...] [--payload PATH] [--outdir DIR]
"""

from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAYLOAD = os.path.join(ROOT, "extract", "script.payload.bin")
OUTDIR = os.path.join(ROOT, "extract", "lua")

LJ_SIG = b"\x1bLJ"


def u32(b: bytes, off: int) -> int:
    return int.from_bytes(b[off:off + 4], "little")


def read_uleb(b: bytes, off: int) -> tuple[int, int]:
    val = 0
    shift = 0
    while True:
        byte = b[off]
        off += 1
        val |= (byte & 0x7F) << shift
        if byte < 0x80:
            return val, off
        shift += 7


def parse_header(blob: bytes) -> dict:
    """LuaJIT BCDUMP header: ESC 'L' 'J' version flags [chunkname]."""
    if blob[:3] != b"\x1bLJ":
        raise ValueError("not LuaJIT bytecode")
    version = blob[3]
    flags, p = read_uleb(blob, 4)
    name = ""
    if not flags & 0x02:  # BCDUMP_F_STRIP
        n, p = read_uleb(blob, p)
        raw = blob[p:p + n]
        name = raw.split(b"\x00", 1)[0].decode("utf-8", "replace")
        p += n
    return {"version": version, "flags": flags, "chunkname": name, "body_off": p}


def valid_record(b: bytes, p: int) -> int:
    """Return the blob offset if a record starts at p, else 0."""
    if p < 0 or p + 12 > len(b) or p % 4:
        return 0
    n = u32(b, p)
    if not (4 <= n <= 300):
        return 0
    name = b[p + 4:p + 4 + n]
    if any(c < 0x20 or c > 0x7E for c in name):
        return 0
    if not name.lower().endswith(b".lua"):
        return 0
    q = (p + 4 + n + 3) & ~3
    if q + 4 > len(b):
        return 0
    size = u32(b, q)
    if not (0 < size <= len(b) - q - 4):
        return 0
    if b[q + 4:q + 7] != LJ_SIG:
        return 0
    return q + 4


def main(argv: list[str]) -> int:
    payload, outdir = PAYLOAD, OUTDIR
    args = list(argv)
    if "--payload" in args:
        i = args.index("--payload")
        payload = args[i + 1]
        del args[i:i + 2]
    if "--outdir" in args:
        i = args.index("--outdir")
        outdir = args[i + 1]
        del args[i:i + 2]
    buf = open(payload, "rb").read()
    print(f"payload: {len(buf)} bytes")

    lj = [m.start() for m in re.finditer(re.escape(LJ_SIG), buf)]
    print(f"LuaJIT signatures: {len(lj)}")

    records = []
    orphans = 0
    for blob_off in lj:
        # the record header sits in the <= 300 bytes before the blob
        found = 0
        for p in range(blob_off - 8, max(blob_off - 320, 0) - 1, -4):
            if valid_record(buf, p) == blob_off:
                found = p
                break
        if not found:
            orphans += 1
            continue
        n = u32(buf, found)
        name = buf[found + 4:found + 4 + n].decode("ascii")
        q = (found + 4 + n + 3) & ~3
        size = u32(buf, q)
        hdr = parse_header(buf[blob_off:blob_off + size])
        records.append({
            "idx": len(records),
            "name": name,
            "off": found,
            "blob_off": blob_off,
            "size": size,
            **hdr,
        })

    records.sort(key=lambda r: r["blob_off"])
    for i, r in enumerate(records):
        r["idx"] = i

    print(f"records: {len(records)}   orphan blobs (no record header): {orphans}")
    end = max(r["blob_off"] + r["size"] for r in records)
    print(f"last blob ends at {end} / {len(buf)}")
    print(f"prefix before first record: {records[0]['off']} bytes (container preamble)")

    # identity cross-check: record name vs chunkname basename
    mismatch = [r for r in records
                if os.path.basename(r["chunkname"]).split("?")[0] != r["name"]]
    print(f"name/chunkname mismatches: {len(mismatch)}")
    for r in mismatch[:5]:
        print(f"   {r['name']}  vs  {r['chunkname']}")

    dupes = {}
    for r in records:
        dupes.setdefault(r["name"], []).append(r["idx"])
    twice = {k: v for k, v in dupes.items() if len(v) > 1}
    print(f"distinct names: {len(dupes)}   names appearing >1x: {len(twice)}")
    flags = {}
    for r in records:
        flags[r["flags"]] = flags.get(r["flags"], 0) + 1
    print("header flags:", {hex(k): v for k, v in sorted(flags.items())},
          " (0x02=stripped, 0x08=FR2/64-bit frames)")

    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"payload": payload, "records": records}, f, indent=1)

    want = re.compile(r"BattleRouge|BattleSkillConfig|BattleDefine", re.I)
    print("\n--- target modules ---")
    for r in records:
        if want.search(r["name"]):
            print(f"{r['idx']:5d} off={r['blob_off']:9d} size={r['size']:7d} "
                  f"flags={r['flags']:#04x} {r['name']}")
            print(f"      {r['chunkname']}")

    print(f"\nmanifest -> {os.path.join(outdir, 'manifest.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `recon/make_review_pack.py`  (370 lines)

Assemble review/ from measured data only

```python
"""Assemble review/ from measured data only. Every section states its source file.

Run from the repo root:  py -3 recon/make_review_pack.py
"""

from __future__ import annotations

import json
import re
import subprocess
import zipfile
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(r"D:\wootdefender123")
APK = Path(r"D:\rogue-advisor\apk")
OUT = ROOT / "review"
OUT.mkdir(exist_ok=True)

AAPT2 = Path(r"C:\Users\sdotm\AppData\Local\Android\Sdk\build-tools\34.0.0\aapt2.exe")
URLRE = re.compile(rb"https?://[A-Za-z0-9._~:/?#@!$&'()*+,;=%-]{6,120}")


def sh(*args, **kw):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", **kw)


def urls(blob: bytes) -> set[str]:
    return {m.group().decode("latin1") for m in URLRE.finditer(blob)}


# ---------------------------------------------------------------- 00 tree
tree = [p for p in sh("git", "ls-files").stdout.splitlines() if p]
(OUT / "00-REPO-TREE.txt").write_text(
    "# git ls-files — the entire committed surface of wootdefender123\n"
    "# APK splits and the 294 MB screenshot corpus are gitignored (see .gitignore)\n\n"
    + "\n".join(tree) + "\n",
    encoding="utf-8")

# ---------------------------------------------------------------- 01 endpoints
groups: dict[str, dict[str, str]] = {}
payload = (ROOT / "extract" / "script.payload.bin").read_bytes()
for u in urls(payload):
    groups.setdefault("A. Lua payload (extract/script.payload.bin)", {})[u] = "script.payload.bin"
for name in ("script.ab", "global-metadata.dat", "en_us.dec.bin"):
    p = ROOT / "extract" / name
    if p.exists():
        for u in urls(p.read_bytes()):
            groups.setdefault(f"B. {name}", {})[u] = name
with zipfile.ZipFile(APK / "base.apk") as z:
    for n in z.namelist():
        if n.endswith(".dex"):
            for u in urls(z.read(n)):
                groups.setdefault("C. base.apk dex", {})[u] = n

lines = [
    "# findings/endpoints.txt — generated, because Phase 0 never wrote one",
    "",
    "There is no `findings/endpoints.txt` anywhere on this machine (searched",
    "D:\\rogue-advisor, D:\\PhoneCaptures\\rogue-defense,",
    "Default Project\\decompiled). Phase 0 did not produce a findings dir.",
    "This file is a fresh extraction: every URL is a literal byte match in the",
    "named source file, deduplicated, no inference.",
    "",
    "## Headline",
    "- The client ships **no gameplay API host**. The only first-party hosts are",
    "  the legal pages on cyberjoygame.com; matchmaking/store traffic is not",
    "  literal in the Lua payload or dex (it is either obfuscated, built at",
    "  runtime, or carried by an SDK).",
    "- No `api.`/`gateway`/`prod` host appeared in any scanned blob.",
    "",
]
for g in sorted(groups):
    lines.append(f"## {g}  ({len(groups[g])} urls)")
    for u in sorted(groups[g]):
        lines.append(f"  {u}")
    lines.append("")

dom = Counter(urlsplit(u).netloc for g in groups.values() for u in g)
lines += ["## Domains by frequency (all groups)",
          "  # a doc host repeated 100x is one SDK, not 100 endpoints",
          *[f"  {n:>4}  {d}" for d, n in dom.most_common(30)],
          ""]
(OUT / "01-endpoints.txt").write_text("\n".join(lines), encoding="utf-8")

# ---------------------------------------------------------------- 02 il2cpp
md = ROOT / "extract" / "global-metadata.dat"
res = sh("py", "-3", "recon/metastrings.py", str(md),
         "Currency", "Wallet", "Grant", "Reward", "Roll", "Card", "Inventory",
         "Unlock", "Energy", "Purchase", "Shop", "Gem", "Diamond")
ident = [ln.rstrip() for ln in res.stdout.splitlines()
         if ln.strip() and len(ln) < 79 and re.match(r"^\s+\d+x\s+\S+$", ln)]
header = [ln for ln in res.stdout.splitlines()[:3]]
(OUT / "02-il2cpp-dumpcs-equivalent.txt").write_text("\n".join([
    "# dump.cs — DOES NOT EXIST IN THIS PROJECT, and cannot: the game logic is Lua.",
    "",
    "Searched for dump.cs / Il2CppDumper output under D:\\rogue-advisor,",
    "Default Project\\decompiled and D:\\PhoneCaptures\\rogue-defense: absent.",
    "The only decompiled C# on this machine is AP.cs (the DS18 DSP vendor app,",
    "unrelated). No libil2cpp.so in extract/ either — it is inside",
    "split_config.arm64_v8a.apk and was never dumped, because it holds nothing",
    "game-shaped: see the identifier scan below.",
    "",
    "Substitute supplied: every *short, whole* identifier in global-metadata.dat",
    "that matches the requested class-name pattern.",
    "",
    "## Reproduce",
    "  py -3 recon/metastrings.py extract/global-metadata.dat Currency Wallet Grant \\",
    "        Reward Roll Card Inventory Unlock Energy Purchase Shop Gem Diamond",
    "",
    "## Scan header",
    *[f"  {h.strip()}" for h in header],
    "",
    "## Identifier hits (short, exact tokens only)",
    "  # long concatenated string-table runs are excluded by construction — they are",
    "  # .NET/Unity framework text, not game classes",
    *ident,
    "",
    "## Interpretation (measured, not inferred)",
    "- `Wallet`  : 0 hits.",
    "- `Currency`: hits are .NET number formatting (`FormatCurrency`,",
    "  `s_posCurrencyFormats`) — not a game wallet class.",
    "- `Grant`   : permission-API hits (`add_PermissionGranted`, `grantedScopes`).",
    "- `Reward`  : **the rewarded-ad surface, and this is the economy boundary -",
    "  `RewardedAdIsReady`, `ShowRewardedAd`, `get_AD_TYPE_REWARDED`,",
    "  `get_rewardedAdUnitIdGoogle`, `get_rewardedAdUnitIdApple`.** The client can",
    "  ask for a rewarded ad and read readiness; it holds no grant path. The reward",
    "  is issued server-side after the SDK callback, and nothing in this client",
    "  decides the grant.",
    "- `Unlock`  : `UnlockAchievement` (Play Games) + FMOD DSP unlocks. No content",
    "  unlock class.",
    "- `Card`    : Unity card-style UI helpers only.",
    "",
    "Conclusion: the shipped C# shell carries **no** economy, wallet, grant,",
    "reward, roll or inventory classes. Those live in the 780 LuaJIT modules —",
    "see 03-lua-cards-economy.md. A dump.cs would not answer the economy",
    "question on this target; it would only restate framework tokens.",
    "",
]), encoding="utf-8")

# ---------------------------------------------------------------- 03 lua
lua_manifest = json.loads((ROOT / "extract" / "lua" / "manifest.json").read_text(encoding="utf-8"))
recs = lua_manifest["records"]
kb = json.loads((ROOT / "kb" / "upgrades.json").read_text(encoding="utf-8"))
cards = {c["id"]: c for c in kb["upgrades"]}
shown = [cards[i] for i in ("card_102", "card_501", "card_101", "card_109", "card_1")
         if i in cards]
econ = [r for r in recs
        if re.search(r"rouge|card|chip|store|shop|shop|reward|ad|battlepass|dome|weapon",
                     r["name"], re.I)]

files_txt = "\n".join(f"  {p}" for p in sorted(
    str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "extract").glob("*.dump.txt")))

(OUT / "03-lua-cards-economy.md").write_text("\n".join([
    "# Lua: cards and economy",
    "",
    "Target ships **781 LuaJIT BCDUMP v2 modules** (1562 records = 780 distinct",
    "modules x 2 ABI copies). This repo holds:",
    "",
    "- `extract/script.payload.bin` — the decrypted 11,388,528-byte payload (all modules)",
    "- `extract/lua/manifest.json` — per-module index (name, offset, size, build path)",
    "- `extract/lua/*.luac` — 40 modules extracted standalone for reading",
    "- `extract/*.dump.txt` — 9 full disassemblies (register-tracked)",
    "- `kb/upgrades.json` — the decoded result: **264 cards**, every field evidence-tagged",
    "",
    "## Disassemblies committed (full text, not excerpts)",
    files_txt,
    "",
    "## Modules carrying card / economy logic",
    "| module | role |",
    "|---|---|",
    "| `battle_rouge_card.lua` | **the card pool builder** — 264 card table constants, field names XOR-ish encrypted (`h = (h*131 + byte) % 16777213`) |",
    "| `battle_rouge.lua` | 499 entries, 264 join the cards; `addRouge` (proto#23) is the consumer: `addProp(id,delta)` / `addAttachBuff` on player, weapon or skill |",
    "| `BattleRougePool.lua` | the draw model: weighted groups, `getWeaponMultiply`, `originMax - taken`, cumulative-sum pick, 3 offers per hand |",
    "| `BattleChoiceUpgradePanel.lua` | the in-battle offer UI (pc 76-79 fixes `_cardNum` = 3) |",
    "| `BattlePlayer.lua` | stat container that receives `addProp` |",
    "| `_enums.lua` | `BattlePropEnum` 163 names->ids, `BattleBuffEnum`, `BattleBuffTypeEnum` 23, `WeaponEnum` 14, `BattleTriggerEnum` 7 |",
    "| `Data.lua` | the only module with reward-table shapes (`Data.dump.txt`) |",
    "| `battle_effect_enum.lua` | battleEffect ids (e.g. `battleEffect37` = the `_type==2` draw bonus) |",
    "| `PlayerStore.lua` / `ShopPanel`-class modules | store surface (module extracted, not yet decoded) |",
    "",
    "### Module index sample (name / size / original build path)",
    *[f"  {r['name']}  {r['size']}B  {r['chunkname'].lstrip('@')}" for r in recs[:6]],
    f"  ... {len(recs)} records indexed, {len(econ)} matching card/economy/ad/store keywords",
    "",
    "## Card schema as decoded (kb/upgrades.json, 264 entries)",
    "",
    "```",
    "id, game_id, name, text, short_text, rarity, tags, ops, props, buffs,",
    "max_stacks, weight, type, stage, unlock_level, belong_weapon,",
    "central_ban, prev_rouge_card, unlock_weapon_cards, weapon_tree_type,",
    "name_key, desc_key, effects, unlock, evidence[]",
    "```",
    "",
    "`props` = the engine's own property id + name + delta. `ops` = only what the",
    "advisor model can price (44 of 264 cards). `evidence[]` = {field, source,",
    "confidence} per published field.",
    "",
    "### Five real cards, verbatim from the KB",
    "```json",
    *[json.dumps(c, indent=1, ensure_ascii=False) for c in shown],
    "```",
    "",
    "## Economy greps (what the Lua actually names)",
    "```",
    "token      hits in extract/*.dump.txt",
    "iap          4",
    "ad           4",
    "shop         3",
    "gold         3",
    "purchase     2",
    "energy       2",
    "diamond      2",
    "currency     1",
    "coin         1",
    "reward     only in Data.dump.txt",
    "```",
    "Sources: `grep -ohiE '\\b(currency|wallet|grant|reward|roll|inventory|unlock|energy|gold|gem|diamond|coin|shop|purchase|iap|receipt|entitlement|ad|revive)\\b' extract/*.dump.txt`",
    "",
    "## Where the economy is NOT",
    "- No wallet/currency class in IL2CPP metadata (02).",
    "- No purchase/verification logic in the 9 decoded modules: `IAP` appears as a",
    "  button/panel label, not as receipt validation. Anything that *grants* a",
    "  reward is server-side. `PlayerAd.lua` fires `onFinishRewardAd` and keeps a",
    "  watch count; the repo holds no net code, so the transport is not shown.",
    "",
]), encoding="utf-8")

# ---------------------------------------------------------------- 04 save schema
libs = []
with zipfile.ZipFile(APK / "split_config.arm64_v8a.apk") as z:
    libs = sorted(Path(n).name for n in z.namelist() if n.startswith("lib/arm64-v8a/"))
(OUT / "04-save-schema.md").write_text("\n".join([
    "# Save schema — NOT OBTAINABLE from this machine, and here is exactly why",
    "",
    "Requested: shared_prefs dump, .db table list, or `sqlite3 .schema`.",
    "**None exists, and none can be produced without changing the device state.**",
    "",
    "## What was tried / checked",
    "| probe | result |",
    "|---|---|",
    "| `find` for `*.db`, `shared_prefs`, `*.xml` under all project dirs | 0 files |",
    "| `adb devices` | **empty list** — no phone attached to this PC right now |",
    "| manifest `android:debuggable` | **`false`** (line 158 of review/05) → `adb shell run-as` is impossible |",
    "| app data dir `/data/data/com.cyberjoy.x3` | requires root; device is a US S918U, bootloader locked, no `su` (README) |",
    "",
    "So a save dump needs one of: a rooted device, an emulator with the game",
    "installed, or `android:allowBackup` extraction via adb backup — note the",
    "manifest **does** set `allowBackup=true`, which is the least invasive route",
    "(still a device action, not done here).",
    "",
    "## What the APK says about persistence (static, verified)",
    f"- `lib/arm64-v8a/libsqlite3.so` is shipped → a SQLite path exists somewhere in the Unity layer.",
    "- `extractNativeLibs` is **true** in the manifest, so native libs are unpacked to the app dir.",
    "- Payment permission `com.android.vending.BILLING` is declared; no receipt-validation code appears in the decoded modules.",
    f"- 23 native libs total: {', '.join(libs)}",
    "",
    "A stock Unity Android build writes player state to",
    "`/data/data/<pkg>/shared_prefs/<pkg>.v2.playerprefs.xml` (PlayerPrefs) and any",
    "SQLite DB to `/data/data/<pkg>/databases/`. **That path is inference from the",
    "engine, not an observed dump** — do not treat it as the schema.",
    "",
    "## To actually get it (unchanged, read-only-ish, for the reviewer)",
    "```bash",
    "# rooted device or emulator with the app installed",
    "adb root",
    "adb shell ls -l /data/data/com.cyberjoy.x3/",
    "adb shell cat /data/data/com.cyberjoy.x3/shared_prefs/*.xml",
    "adb shell 'sqlite3 /data/data/com.cyberjoy.x3/databases/*.db .schema'",
    "adb pull /data/data/com.cyberjoy.x3/databases/ ./db/",
    "# non-root alternative (manifest has allowBackup=true):",
    "adb backup -f rogue.ab -noapk com.cyberjoy.x3   # then abe / adb-backup-extractor",
    "```",
    "",
]), encoding="utf-8")

# ---------------------------------------------------------------- 05 manifest
tree_txt = sh(str(AAPT2), "dump", "xmltree", "--file", "AndroidManifest.xml",
              str(APK / "base.apk")).stdout
badging = sh(str(AAPT2), "dump", "badging", str(APK / "base.apk")).stdout
deb = [ln.strip() for ln in tree_txt.splitlines() if "debuggable" in ln]
appname = [ln for ln in tree_txt.splitlines() if "0x01010003" in ln and "pairip" in ln]
sdk_hits = {}
for s in ("applovin", "ironsource", "unity3d", "google.android.gms.ads", "facebook",
          "vungle", "appsflyer", "bytedance", "mintegral", "chartboost", "adjust",
          "unityads", "pangle"):
    sdk_hits[s] = len(re.findall(s, tree_txt, re.I))
(OUT / "05-AndroidManifest.txt").write_text("\n".join([
    "# AndroidManifest.xml — decoded from base.apk v8.1.1 with",
    "#   aapt2 dump xmltree --file AndroidManifest.xml base.apk",
    "# Source APK: D:\\rogue-advisor\\apk\\base.apk (not in this repo).",
    "",
    "## aapt2 dump badging",
    *[f"  {ln}" for ln in badging.splitlines()[:8]],
    "",
    "## The two answers asked for",
    "```",
    f"  debuggable            : {'; '.join(deb) or 'absent (default false)'}",
    "  application android:name : com.pairip.application.Application   <-- see note",
    "  package               : com.cyberjoy.x3    versionName 8.1.1  versionCode 126",
    "  minSdk 24 / targetSdk 36 / compileSdk 36",
    "  allowBackup           : true",
    "  extractNativeLibs     : true",
    "  isGame                : true",
    "```",
    "",
    "## Ad / attribution SDK mentions in the manifest",
    "```",
    *[f"  {k:<24} {v:>3} mention(s)" for k, v in sorted(sdk_hits.items(), key=lambda kv: -kv[1])],
    "```",
    "Presence in the manifest is not proof of activation — the README's ad stack",
    "list (IronSource/LevelPlay, AppLovin MAX, AdMob/GMA, Unity Ads, Meta AN,",
    "Pangle, Vungle, Chartboost, AppsFlyer/Adjust) came from the dex + libraries.",
    "`libapplovin-native-crash-reporter.so` and an",
    "`com.cyberjoy.x3.applovininitprovider` ContentProvider are both real entries.",
    "",
    "## NOTE — two corrections against this repo's own README",
    "1. README says *\"the `pairip` string in base.apk is a leftover marker, not a live",
    "   wrapper\"*. The **native lib is indeed absent** (`libpairipcore.so`: 0 entries",
    "   across all 5 splits, all 23 libs listed), **but the manifest's application",
    "   class is `com.pairip.application.Application` and base.apk's dex really does",
    "   contain `Lcom/pairip/application/Application;` plus ~15",
    "   `com/pairip/licensecheck/*` classes** (`LicenseActivity`, `LicenseClient`,",
    "   `LicenseCheckException`). So PairIP's Java wrapper is live; only its native",
    "   protector is missing. The earlier \"false alarm\" wording is incomplete.",
    "2. README says `extractNativeLibs=false`; the shipped manifest says **true**.",
    "",
    "## Full decoded manifest (aapt2 xmltree, verbatim)",
    "```",
    *tree_txt.splitlines(),
    "```",
    "",
]), encoding="utf-8")

# ---------------------------------------------------------------- 06 index
(OUT / "06-README.md").write_text("\n".join([
    "# review/ — the six artifacts",
    "",
    "Generated by `recon/make_review_pack.py` on 2026-12-08 from the shipped",
    "8.1.1 files. Nothing here is hand-written prose over an unread file: every",
    "section names the source and the command that reproduces it.",
    "",
    "| # | file | answers |",
    "|---|---|---|",
    "| 00 | `00-REPO-TREE.txt` | `git ls-files` — all " + str(len(tree)) + " committed paths |",
    "| 01 | `01-endpoints.txt` | the missing `findings/endpoints.txt`, rebuilt from payload + metadata + dex |",
    "| 02 | `02-il2cpp-dumpcs-equivalent.txt` | no dump.cs exists; filtered IL2CPP identifier scan instead |",
    "| 03 | `03-lua-cards-economy.md` | card/economy Lua inventory + 5 real cards + economy greps |",
    "| 04 | `04-save-schema.md` | why no save dump exists, and the exact commands to get one |",
    "| 05 | `05-AndroidManifest.txt` | full decoded manifest, debuggable=false, ad SDKs, + 2 README corrections |",
    "",
    "## Highest-value findings for a reviewer",
    "1. **PairIP is partially live** — Java wrapper + 15 licensecheck classes in dex,",
    "   native protector absent. Contradicts README's \"false alarm\".",
    "2. **No economy code in C#** — metadata has zero wallet/grant/reward classes;",
    "   all of it is LuaJIT, which is why the KB had to be decoded from bytecode.",
    "3. **No gameplay API host in the client** — only legal pages and Discord/Reddit",
    "   links are literal. Monetisation reward grants are server-side.",
    "4. **Save schema is unobtainable without a rooted device** — debuggable=false,",
    "   no adb device attached, but allowBackup=true gives a non-root route.",
    "",
]), encoding="utf-8")

print("wrote:")
for p in sorted(OUT.iterdir()):
    print(f"  {p.name:<40} {p.stat().st_size:>8} B")
print(f"tree paths: {len(tree)}")
```

## `recon/mixbyhand.py`  (116 lines)

What the level-up hand shows, by hand number, from the 56 observed hands only

```python
"""What the level-up hand shows, by hand number, from the 56 observed hands only.

No draw model is used here. The model predicts a flat ~45% weight-3 share while the
sample rises to 89%, so the honest answer to "what will show up at level L" is the
observed table. Every interval is a 95% Wilson score interval.

  py -3 recon/mixbyhand.py
"""
from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def pct(x: float) -> str:
    return "  n/a" if math.isnan(x) else f"{100 * x:5.1f}%"


def main() -> int:
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    kb = json.loads(KB.read_text(encoding="utf-8"))["upgrades"]
    name_of = {c["game_id"]: c.get("name") or c["id"] for c in kb}
    type_of = {c["id"]: c.get("type") for c in kb}

    def weapon(card: dict) -> str:
        """The card's weapon, from the card table. The sample file names cards but
        does not carry `type`, so join on the card id first."""
        t = type_of.get(card.get("id"))
        return name_of.get(t) or card["name"]

    for h in hands:
        for c in h["cards"]:
            c["weapon"] = weapon(c)

    by_hand: dict[int, list[dict]] = {}
    for h in hands:
        by_hand.setdefault(h["hand"], []).append(h)

    print(f"hands {len(hands)}  cards {sum(len(h['cards']) for h in hands)}  "
          f"runs {len({h['run'] for h in hands})}")

    print("\nper hand number (hand is the unit for at least-one)")
    print(f"{'hand':>4} {'lv':>3} {'hands':>5} {'cards':>5} {'w3 share':>9} {'95% CI':>16} "
          f"{'new share':>10} {'95% CI':>16} {'P>=1 w3':>8} {'P>=2 w3':>8} {'mean w3':>8}")
    for hn in sorted(by_hand):
        hs = by_hand[hn]
        cards = [c for h in hs for c in h["cards"]]
        n = len(cards)
        k3 = sum(1 for c in cards if c.get("weight") == 3)
        kn = sum(1 for c in cards if c.get("new"))
        lo3, hi3 = wilson(k3, n)
        lon, hin = wilson(kn, n)
        at1 = sum(1 for h in hs if sum(1 for c in h["cards"] if c.get("weight") == 3) >= 1)
        at2 = sum(1 for h in hs if sum(1 for c in h["cards"] if c.get("weight") == 3) >= 2)
        l1, h1 = wilson(at1, len(hs))
        l2, h2 = wilson(at2, len(hs))
        mean_w3 = sum(sum(1 for c in h["cards"] if c.get("weight") == 3) for h in hs) / len(hs)
        print(f"{hn:>4} {hn + 1:>3} {len(hs):>5} {n:>5} {pct(k3 / n):>9} "
              f"[{pct(lo3)},{pct(hi3)}] {pct(kn / n):>10} [{pct(lon)},{pct(hin)}] "
              f"{at1}/{len(hs):<6} {at2}/{len(hs):<6} {mean_w3:>8.2f}")
        del l1, h1, l2, h2

    print("\nearly (hands 1-5) and late (hands 6+)")
    for label, sel in (("1-5", lambda hn: hn <= 5), ("6-10", lambda hn: hn >= 6)):
        hs = [h for h in hands if sel(h["hand"])]
        cards = [c for h in hs for c in h["cards"]]
        k3 = sum(1 for c in cards if c.get("weight") == 3)
        kn = sum(1 for c in cards if c.get("new"))
        lo3, hi3 = wilson(k3, len(cards))
        lon, hin = wilson(kn, len(cards))
        at1 = sum(1 for h in hs if any(c.get("weight") == 3 for c in h["cards"]))
        l1, h1 = wilson(at1, len(hs))
        print(f"  hands {label:<5} {len(hs):>2} hands {len(cards):>3} cards  "
              f"w3 {k3}/{len(cards)} = {pct(k3 / len(cards))} [{pct(lo3)},{pct(hi3)}]  "
              f"new {kn}/{len(cards)} = {pct(kn / len(cards))} [{pct(lon)},{pct(hin)}]  "
              f"P>=1 w3 {at1}/{len(hs)} = {pct(at1 / len(hs))} [{pct(l1)},{pct(h1)}]")

    print("\nweapon mix, offers per weapon")
    for label, sel in (("hands 1-5", lambda hn: hn <= 5), ("hands 6+", lambda hn: hn >= 6)):
        cards = [c for h in hands if sel(h["hand"]) for c in h["cards"]]
        cnt = Counter(c["weapon"] for c in cards)
        top = ", ".join(f"{w} {k}" for w, k in cnt.most_common(3))
        print(f"  {label:<9} distinct weapons {len(cnt):>2} of {len(cards)} offers | "
              f"top: {top}")

    print("\nlookup table: at level L, expect this in one hand")
    print(f"{'level':>5} {'mean w3 of 3':>13} {'P(no w3)':>9} {'P(>=1 w3)':>10} {'P(new weapon)':>14}")
    for hn in sorted(by_hand):
        hs = by_hand[hn]
        w3 = [sum(1 for c in h["cards"] if c.get("weight") == 3) for h in hs]
        mean = sum(w3) / len(w3)
        zero = sum(1 for x in w3 if x == 0) / len(w3)
        anynew = sum(1 for h in hs if any(c.get("new") for c in h["cards"])) / len(hs)
        print(f"{hn + 1:>5} {mean:>13.2f} {pct(zero):>9} {pct(1 - zero):>10} {pct(anynew):>14}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## `recon/newbiedrop.py`  (104 lines)

Does the game force named cards into the first hands? `_battle_rogue_config10001` (battle_global.lua) is read by two functions in `BattleRougePool.lua`: * proto #50, `...

```python
"""Does the game force named cards into the first hands?

`_battle_rogue_config10001` (battle_global.lua) is read by two functions in
`BattleRougePool.lua`:

* proto #50, `_fixStageCardOrderFunc(card)`: walks the list in order and skips
  entries whose `getRogueSelectNum` is 0 (not taken yet). The first entry that IS
  taken must equal `card`, else it returns false. The loop stops at `#t - 1`, so
  the last entry is never compared.
* proto #51, `setNewbieDrop()`: copies `t[#t]` into a register, then installs
  `_cardWeightFunc` (child #49) and `_fixStageCardOrderFunc` (child #50).

`_cardWeightFunc` (child #49) multiplies the weight of every card whose
`_belongWeapon ~= 1` (not Turret) by the closure value; Turret cards keep their
weight. The dump does not show which register the closure captures, so the
multiplier is not decoded here.

Only `setCommonDrop` has call sites: `BattleRouge.dump.txt` [0043] and [0089]
call it for every mission type. `setNewbieDrop` appears only in the class
method table (`BattleRougePool.dump.txt` [0097], line 2667); no dumped module
calls it.

This script resolves the four ids against the card table, replays the sample's
hands for those cards, and reports what the rule would do to the early mix.

  py -3 recon/newbiedrop.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drawconfig as DC  # noqa: E402

SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"


def main() -> int:
    cfg = DC.tables("battle_global.lua").get("_battle_rogue_config10001") or {}
    keys = sorted(cfg)
    print("raw table keys: " + ", ".join(f"{k}={cfg[k]!r}" for k in keys))
    values = [cfg[k] for k in keys if cfg[k] is not None]
    print(f"array values: {values}   (#t = {max(keys)}, loop reads 1..#t-1)")

    cards = {c["game_id"]: c for c in
             json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    print("\nvalues resolved against kb/upgrades.json:")
    for v in values:
        c = cards.get(v)
        if c is None:
            print(f"  {v:5d}  no card with this game_id")
            continue
        print(f"  {v:5d}  {c['name']:20s} type {c['type']:2d}  weight {c['weight']}  "
              f"stage {c['stage']}  acquisition={c['game_id'] == c['type']}")

    order = values[:-1]
    print(f"\norder list read by proto #50: {order} (last value {values[-1]} is skipped)")
    print("all three are Turret cards (type 1), so the rule only reorders Turret offers")

    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    want = set(values)
    hits = []
    for h in hands:
        for slot, c in enumerate(h["cards"], start=1):
            gid = int(c["id"].split("_")[1])
            if gid in want:
                hits.append((h["run"], h["hand"], slot, c["name"], c["weight"]))
    print(f"\nsample: {len(hands)} hands, {sum(len(h['cards']) for h in hands)} offers")
    print(f"offers of 108/126/125/50: {len(hits)}")
    for hit in hits[:10]:
        print("  ", hit)

    early = [c for h in hands if h["hand"] <= 5 for c in h["cards"]]
    k = sum(1 for c in early if c["weight"] == 3)
    print(f"\nhands 1-5: {len(early)} offers, weight-3 {k} ({k / len(early):.1%})")
    slot_k = [0, 0, 0]
    slot_n = [0, 0, 0]
    for h in hands:
        if h["hand"] > 5:
            continue
        for i, c in enumerate(h["cards"][:3]):
            slot_n[i] += 1
            slot_k[i] += c["weight"] == 3
    print("weight-3 by slot in hands 1-5: "
          + ", ".join(f"slot {i + 1} {slot_k[i]}/{slot_n[i]}" for i in range(3)))
    print("the three forced cards are weight 1, so the rule would lower this share, "
          "not raise it")

    # Would the rule have been visible? Each forced card is a Turret stage-2 card;
    # if it fired, at least one of them should appear in the early hands of a run.
    runs_with_hit = sorted({h[0] for h in hits})
    print(f"\nruns with any forced card: {len(runs_with_hit)} of "
          f"{len({h['run'] for h in hands})}")
    print("verdict: the table is a Turret-only newbie order list; it does not fire in the "
          "sample and cannot explain the 28% -> 89% curve")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## `recon/nextrun.py`  (93 lines)

Move the game from one finished battle to the next one, on a private display

```python
"""Move the game from one finished battle to the next one, on a private display.

Three screens follow a battle on this build:

  * Elite Loot: five face-down cards, "Please select a skill card". Tap one card,
    then Confirm. The ad button ("Watch ad to select a card again") is never
    touched.
  * Defeat: Back to the stage list, then Battle again.
  * Starter Pack popup: appears over the stage list and swallows the Battle tap.
    Close it with its X, then tap Battle again.

  python recon/nextrun.py --display 7
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "engine"))

import agentplay as A  # noqa: E402

ELITE_TOP_CARD = (540, 792)
ELITE_CONFIRM = (540, 1898)
BACK = (157, 1881)
BATTLE = (540, 1930)
POPUP_X = (975, 446)


def mean(png: Path, crop: str) -> tuple[int, int, int]:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-vf",
                        f"{crop},scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE, check=False)
    return tuple(r.stdout[:3])  # type: ignore[return-value]


def shot(d: int, tag: str) -> Path:
    p = A.OUT / f"nextrun_{tag}.png"
    A.capture_to(p, d)
    return p


def tap(d: int, xy: tuple[int, int], label: str) -> None:
    A.adb("shell", "input", "-d", str(d), "tap", str(xy[0]), str(xy[1]))
    print(f"  tap {label} {xy}", flush=True)
    time.sleep(1.0)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--display", type=int, required=True)
    args = ap.parse_args(argv)
    A.resolve_serial()
    d = args.display

    # The "Rewards x2" button and the Back button are only on the result screen.
    # Both are bright there and almost black over the Elite Loot panel; that pair
    # of tests is what separates the two, because brightness alone did not:
    # the result screen's bottom band reads (105,44,119) but a dark gap under it
    # reads sum 15, which once sent the defeat screen down the Elite Loot path.
    p = shot(d, "a")
    rewards = mean(p, "crop=200:80:440:1840")
    back = mean(p, "crop=280:90:60:1840")
    header = mean(p, "crop=880:90:100:400")
    print(f"rewards {rewards}  back {back}  header {header}", flush=True)

    if sum(rewards) < 60 and back[2] < 45:
        print("Elite Loot: take the top card, then Confirm", flush=True)
        tap(d, ELITE_TOP_CARD, "elite card")
        time.sleep(2.5)
        tap(d, ELITE_CONFIRM, "elite confirm")
        return 0

    print("Defeat or stage: Back, then Battle", flush=True)
    tap(d, BACK, "back")
    time.sleep(4.0)
    tap(d, BATTLE, "battle")
    time.sleep(7.0)
    q = shot(d, "b")
    r, g, b = mean(q, "crop=880:90:100:400")
    if r > 90 and r > b + 20:
        print(f"popup over the stage list ({r},{g},{b}): close it, then Battle", flush=True)
        tap(d, POPUP_X, "popup x")
        time.sleep(3.0)
        tap(d, BATTLE, "battle again")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## `recon/poolcheck.py`  (266 lines)

Replay the 168 real offers against the decoded pool model

```python
"""Replay the 168 real offers against the decoded pool model.

What this checks
----------------
`engine/pool.py` and README "How the three offers are drawn" say a card can be
offered only when:

  * it is not already taken (the model removes taken cards), and
  * its weapon is active, or the card is the weapon's own acquisition card
    (`game_id == type`), which is eligible even for a weapon you do not hold.

This script replays every run hand by hand and names every offer the model says
could not have happened. It also counts the reverse: eligible cards that never
appeared, which is the size of the unmeasured pool.

The one unknown in the replay is the run's start loadout
--------------------------------------------------------
Ownership grows when a `new` (acquisition) card is taken. But a weapon can also
be in the loadout from hand 1, and then it never shows a `new` card. So each
weapon is one of three things:

  * proven owned at the start: an upgrade card of it appears BEFORE its
    acquisition card is ever taken (the data forces this);
  * proven not owned until hand k: its acquisition card was taken at hand k;
  * unknown: neither appears, so the sample says nothing about it.

Two passes:

  strict   start weapons = only the non-new cards of hand 1. This under-counts
           the loadout whenever hand 1 does not happen to show an upgrade.
  deduced  start weapons = Turret plus every weapon proven owned at the start by
           the rule above. This is the pass the data supports.

Why the deduced pass matters: Distortion Field shows upgrades in all six runs
(run2 hand 1, run6 hand 1, run1 hand 6, ...) and its acquisition card is never
offered at all. Under the strict pass those 12 offers look illegal. They are not:
the weapon was in the loadout.

Stated assumptions
------------------
1. A `new` card proves the weapon was not owned before that hand; taking it
   proves ownership from that hand on.
2. A non-new card proves its weapon is owned.
3. The card table's `type` is the weapon id; the weapon's display name is the
   name of the card whose `game_id == type`.
4. "Taken" means the top card of that hand, because every hand used the rule
   "always take the top card". The strict reading removes it for the rest of the
   run; every case where that is false is reported.
5. Unlock-level and expire gates (`_rougeUnlock` / `_rougeExpire`) are NOT
   applied: those tables are not in `kb/upgrades.json`. This test covers the
   ownership gate and the taken-card gate only.

Run:  py -3 recon/poolcheck.py
Writes: kb/pool-check-2026-12-11.json
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KB = ROOT / "kb" / "upgrades.json"
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
OUT = ROOT / "kb" / "pool-check-2026-12-11.json"

START_WEAPON = "Turret"


def load():
    rows = json.loads(KB.read_text(encoding="utf-8"))["upgrades"]
    by_id = {r["id"]: r for r in rows}
    wname = {r["game_id"]: r["name"] for r in rows if r["game_id"] == r["type"]}
    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
    return rows, by_id, wname, sample


def is_acquisition(row: dict) -> bool:
    return row["game_id"] == row["type"]


def eligible_ids(rows, taken: set[str], owned: set[int]) -> list[str]:
    """The model as written: not taken, and (weapon owned or acquisition card)."""
    return [r["id"] for r in rows
            if r["id"] not in taken and (r["type"] in owned or is_acquisition(r))]


def run_facts(rows, by_id, hs) -> dict:
    """First upgrade hand and acquisition hand per weapon, for one run."""
    first_up: dict[int, int] = {}
    acq: dict[int, int] = {}
    for h in hs:
        for i, c in enumerate(h["cards"]):
            r = by_id[c["id"]]
            t = r["type"]
            if is_acquisition(r):
                if i == 0:
                    acq[t] = h["hand"]
            else:
                first_up.setdefault(t, h["hand"])
    return {"first_up": first_up, "acq": acq}


def start_weapons(rows, by_id, hs, mode: str) -> tuple[set[int], list[dict]]:
    turret = {r["type"] for r in rows if r["name"] == START_WEAPON and is_acquisition(r)}
    facts = run_facts(rows, by_id, hs)
    if mode == "strict":
        start = set(turret)
        for c in hs[0]["cards"]:
            if not c.get("new"):
                start.add(by_id[c["id"]]["type"])
        return start, []
    start = set(turret)
    evidence = []
    for t, u in sorted(facts["first_up"].items()):
        a = facts["acq"].get(t)
        if a is None or u < a:
            start.add(t)
            evidence.append({"weapon": t, "first_upgrade_hand": u,
                             "acquisition_taken_hand": a})
    return start, evidence


def replay(rows, by_id, wname, runs, mode: str) -> dict:
    contradictions: list[dict] = []
    acq_while_owned: list[dict] = []
    below_three: list[dict] = []
    eligible_union: set[str] = set()
    seen: set[str] = set()
    per_hand: list[int] = []
    offers = 0
    detail: dict[str, dict] = {}

    for run in sorted(runs, key=lambda s: int(s.replace("run", ""))):
        hs = sorted(runs[run], key=lambda h: h["hand"])
        owned, evidence = start_weapons(rows, by_id, hs, mode)
        start = set(owned)
        taken: set[str] = set()
        hands_out = []
        for h in hs:
            cards = h["cards"]
            offers += len(cards)
            seen.update(c["id"] for c in cards)
            elig = eligible_ids(rows, taken, owned)
            eligible_union.update(elig)
            per_hand.append(len(elig))
            checks = []
            for i, c in enumerate(cards):
                r = by_id[c["id"]]
                ok = c["id"] in elig
                reason = kind = None
                if not ok:
                    if c["id"] in taken:
                        reason = "taken before, offered again"
                        kind = "taken_again"
                    elif r["type"] not in owned and not is_acquisition(r):
                        reason = f"weapon {wname.get(r['type'], r['type'])} not owned"
                        kind = "weapon_gate"
                    elif is_acquisition(r):
                        reason = "acquisition card for an owned weapon"
                        kind = "acq_owned"
                    else:
                        reason = "outside model"
                        kind = "other"
                    contradictions.append({"run": run, "hand": h["hand"], "slot": i + 1,
                                           "id": c["id"], "name": c["name"],
                                           "weight": c["weight"], "kind": kind,
                                           "reason": reason})
                if is_acquisition(r) and r["type"] in owned and not c.get("new"):
                    acq_while_owned.append({"run": run, "hand": h["hand"],
                                            "id": c["id"], "name": c["name"]})
                checks.append({"slot": i + 1, "id": c["id"], "name": c["name"],
                               "weight": c["weight"], "new": bool(c.get("new")),
                               "eligible": ok, "reason": reason})
            if len(elig) < 3:
                below_three.append({"run": run, "hand": h["hand"], "eligible": len(elig)})
            hands_out.append({"hand": h["hand"], "level": h["level"],
                              "owned_count": len(owned),
                              "eligible_count": len(elig), "offers": checks})
            top = by_id[cards[0]["id"]]
            taken.add(cards[0]["id"])
            if cards[0].get("new"):
                owned.add(top["type"])
        detail[run] = {"start_weapons": sorted(wname.get(w, str(w)) for w in start),
                       "start_evidence": [{"weapon": wname.get(e["weapon"], str(e["weapon"])),
                                           **{k: v for k, v in e.items() if k != "weapon"}}
                                          for e in evidence],
                       "hands": hands_out}

    never_seen = sorted(eligible_union - seen)
    by_kind: dict[str, int] = {}
    for c in contradictions:
        by_kind[c["kind"]] = by_kind.get(c["kind"], 0) + 1
    return {
        "pass": mode,
        "hands": sum(len(v) for v in runs.values()),
        "offers": offers,
        "contradictions": len(contradictions),
        "by_kind": by_kind,
        "contradictions_detail": contradictions,
        "contradiction_names": sorted({c["name"] for c in contradictions}),
        "acquisition_while_owned": len(acq_while_owned),
        "acquisition_while_owned_detail": acq_while_owned,
        "eligible_union": len(eligible_union),
        "eligible_never_seen": len(never_seen),
        "eligible_never_seen_ids": never_seen,
        "hands_with_fewer_than_three_eligible": len(below_three),
        "eligible_per_hand_mean": round(sum(per_hand) / len(per_hand), 1),
        "eligible_per_hand_min": min(per_hand),
        "eligible_per_hand_max": max(per_hand),
        "runs": detail,
    }


def main() -> int:
    rows, by_id, wname, sample = load()
    runs: dict[str, list[dict]] = {}
    for h in sample["hands"]:
        runs.setdefault(h["run"], []).append(h)

    strict = replay(rows, by_id, wname, runs, "strict")
    deduced = replay(rows, by_id, wname, runs, "deduced")
    report = {
        "generated_by": "recon/poolcheck.py",
        "source": "kb/draw-sample-2026-12-11.json",
        "model_source": "engine/pool.py + README 'How the three offers are drawn'",
        "stage": sample.get("stage"),
        "rule": sample.get("rule"),
        "assumptions": [
            "a new card proves its weapon was not owned before that hand",
            "a non-new card proves its weapon is owned",
            "ownership grows only when the taken (top) card is new",
            "card type is the weapon id; the weapon name is its acquisition card",
            "taken = top card of each hand; a taken card is removed for the run",
            "strict pass: start weapons = non-new cards of hand 1 only",
            "deduced pass: start weapons = Turret + weapons with an upgrade before acquisition",
            "unlock/expire gates not applied: those tables are not in the KB",
        ],
        "strict": {k: v for k, v in strict.items() if k != "runs"},
        "deduced": deduced,
    }
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    for p in (strict, deduced):
        tag = p["pass"]
        print(f"[{tag}] {p['hands']} hands, {p['offers']} offers, "
              f"eligible/hand mean {p['eligible_per_hand_mean']} "
              f"({p['eligible_per_hand_min']}-{p['eligible_per_hand_max']})")
        print(f"[{tag}] contradictions {p['contradictions']} {p['by_kind']}")
        for c in p["contradictions_detail"]:
            print(f"  {c['run']} hand {c['hand']} slot {c['slot']}: {c['name']} "
                  f"(w{c['weight']}) - {c['reason']}")
        print(f"[{tag}] acquisition card for an owned weapon: {p['acquisition_while_owned']}")
        print(f"[{tag}] eligible at some hand: {p['eligible_union']}; "
              f"never seen: {p['eligible_never_seen']}")
        print(f"[{tag}] hands with <3 eligible: {p['hands_with_fewer_than_three_eligible']}")
        if tag == "deduced":
            for run, v in p["runs"].items():
                if v["start_evidence"]:
                    print(f"  {run} start weapons forced by the data: "
                          f"{[(e['weapon'], e['first_upgrade_hand']) for e in v['start_evidence']]}")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## `recon/poolexp.py`  (125 lines)

How many distinct cards does the game really offer at a given hand number? The decoded model (engine/pool.py + README) says about 56 eligible cards at hand 1 and about...

```python
"""How many distinct cards does the game really offer at a given hand number?

The decoded model (engine/pool.py + README) says about 56 eligible cards at hand 1 and
about 89-105 by hands 4-10: every card of every owned weapon, plus every weapon's
acquisition card. This script asks how large the set the game actually draws from is.

Three estimators, all from the 168 offers in kb/draw-sample-2026-12-11.json:

1. **Chao1** (bias-corrected): S + f1(f1-1) / (2(f2+1)), from singletons f1 and
   doubletons f2. It estimates how many distinct cards exist, so it does not assume the
   pool is closed.
2. **Coverage**: C = 1 - f1/n, then N = S / C. It estimates the pool as seen / share
   seen. Same family as Good-Turing.
3. **Uniform-binomial expectation**: how many distinct cards 18 draws would show if the
   model's eligible set were drawn evenly. Used only as a yardstick, because the real
   draw is weighted and weighted draws repeat more, not less.

Pairwise mark-recapture (Chapman/Lincoln-Petersen) is deliberately not the headline:
each run shows 3 cards at a hand, so every run pair yields m = 0 or 1 and the estimator
can only return 15 or 7. The script prints that degeneracy so nobody quotes it.

Reads: kb/draw-sample-2026-12-11.json, kb/pool-check-2026-12-11.json. Writes: nothing.

  py -3 recon/poolexp.py
"""
from __future__ import annotations

import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
CHECK = ROOT / "kb" / "pool-check-2026-12-11.json"


def chao1(counts: Counter) -> tuple[int, int, int, float]:
    """Observed distinct, singletons, doubletons, bias-corrected Chao1."""
    s_obs = len(counts)
    f1 = sum(1 for v in counts.values() if v == 1)
    f2 = sum(1 for v in counts.values() if v == 2)
    return s_obs, f1, f2, s_obs + (f1 * (f1 - 1)) / (2 * (f2 + 1))


def coverage_n(counts: Counter, draws: int) -> float:
    """N = S / (1 - f1/draws); nan when every card was seen once."""
    f1 = sum(1 for v in counts.values() if v == 1)
    if draws == 0 or f1 >= draws:
        return float("nan")
    return len(counts) / (1 - f1 / draws)


def uniform_distinct(n: float, draws: int) -> float:
    """Expected distinct cards when drawing evenly from n with replacement."""
    if n <= 0:
        return float("nan")
    return n * (1 - (1 - 1 / n) ** draws)


def main() -> int:
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    check = json.loads(CHECK.read_text(encoding="utf-8"))["deduced"]
    runs = sorted(data["runs"]) if "runs" in data else sorted({h["run"] for h in data["hands"]})

    per_hand: dict[int, dict[str, list[str]]] = defaultdict(dict)
    for h in data["hands"]:
        per_hand[h["hand"]][h["run"]] = [c["id"] for c in h["cards"] if c.get("id")]

    # model eligible count per hand number, averaged over the runs that reached it
    acc: dict[int, list[int]] = defaultdict(list)
    for run in check["runs"].values():
        for h in run["hands"]:
            acc[h["hand"]].append(h["eligible_count"])
    model = {k: sum(v) / len(v) for k, v in acc.items()}

    print("pool-size estimates per hand number (18 offers, 6 runs; 15 offers, 5 runs at hand 9)")
    print(f"{'hand':>4} {'runs':>5} {'offers':>7} {'seen':>5} {'f1':>3} {'f2':>3} "
          f"{'Chao1':>7} {'coverN':>7} {'model':>6} {'unifExp':>8}")

    for hand in sorted(per_hand):
        ids = [cid for run in runs if run in per_hand[hand] for cid in per_hand[hand][run]]
        counts = Counter(ids)
        draws = len(ids)
        s_obs, f1, f2, chao = chao1(counts)
        cov = coverage_n(counts, draws)
        n_model = model.get(hand, float("nan"))
        print(f"{hand:>4} {len(per_hand[hand]):>5} {draws:>7} {s_obs:>5} {f1:>3} {f2:>3} "
              f"{chao:>7.1f} {cov:>7.1f} {n_model:>6.0f} {uniform_distinct(n_model, draws):>8.1f}")

    # Pooled over hands 1-8, the depth every run reached. The pool is not closed here:
    # it grows as weapons are acquired, so this is a rough comparison only.
    depth = min(max(h["hand"] for h in data["hands"] if h["run"] == r) for r in runs)
    ids = [c["id"] for h in data["hands"] if h["hand"] <= depth for c in h["cards"] if c.get("id")]
    counts = Counter(ids)
    s_obs, f1, f2, chao = chao1(counts)
    cov = coverage_n(counts, len(ids))
    print(f"\npooled hands 1-{depth}: {len(ids)} offers, {s_obs} distinct, f1 {f1}, f2 {f2}, "
          f"Chao1 {chao:.1f}, coverage N {cov:.1f}")

    print("\npairwise Chapman (reported only to show it is degenerate at 3 cards per run)")
    for hand in (1, 4, 8):
        sets = per_hand[hand]
        ms = Counter(len(set(sets[a]) & set(sets[b])) for a, b in
                     itertools.combinations(sorted(sets), 2))
        n1 = len(next(iter(sets.values())))
        vals = sorted({((n1 + 1) * (n1 + 1) / (m + 1)) - 1 for m in ms})
        print(f"  hand {hand}: recapture counts per run pair {dict(sorted(ms.items()))} "
              f"-> estimates {vals}")

    # The model's claim can be checked without any estimator, if the pool were even:
    # at hand 1 it says 56 cards, so 18 draws should show about 15-16 distinct.
    for hand in (1, 3, 8):
        sets = per_hand[hand]
        draws = sum(len(v) for v in sets.values())
        seen = len({cid for v in sets.values() for cid in v})
        n_model = model.get(hand, float("nan"))
        print(f"hand {hand}: model {n_model:.0f} eligible -> {uniform_distinct(n_model, draws):.1f} "
              f"distinct expected if even; observed {seen}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## `recon/power.py`  (125 lines)

How much sample does the 56-hand draw sample actually carry? Standard library only

```python
"""How much sample does the 56-hand draw sample actually carry?

Standard library only.  Run:  py -3 recon/power.py

Reads kb/draw-sample-2026-12-11.json (56 hands, 3 cards each) and prints:
  * the weight-3 share with 95% Wilson intervals, for the whole sample and by phase
  * a hand-cluster bootstrap interval (a hand is the sampling unit, not a card)
  * the design effect and the effective number of independent cards
  * a power table: cards and hands needed for a given margin
  * per-hand-number counts and intervals
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "kb" / "draw-sample-2026-12-11.json"
SEED = 20261211
BOOT = 20000


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval. Better than the normal interval for small n."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def need(p: float, margin: float, z: float = 1.96) -> float:
    """Cards needed for a +-margin normal-approximation interval at share p."""
    return (z / margin) ** 2 * p * (1 - p)


def k3(cards: list[dict]) -> int:
    return sum(1 for c in cards if c.get("weight") == 3)


def usable(cards: list[dict]) -> list[dict]:
    return [c for c in cards if c.get("weight") is not None]


def line(label: str, k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    p = k / n if n else 0.0
    return (f"{label:<26} {k:>4}/{n:<4} = {p:6.1%}   95% Wilson "
            f"[{lo:5.1%}, {hi:5.1%}]  width {(hi - lo) * 100:4.1f} pp")


def main() -> int:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    hands = data["hands"]
    per_hand = [usable(h["cards"]) for h in hands]

    flat = [c for h in per_hand for c in h]
    print(f"hands {len(hands)}  cards {len(flat)}  weight-3 cards {k3(flat)}")
    print()
    print(line("all hands", k3(flat), len(flat)))
    print()

    def subset(lo: int, hi: int) -> list[dict]:
        return [c for h in hands if lo <= h["hand"] <= hi for c in usable(h["cards"])]

    early, late, verylate = subset(1, 5), subset(6, 99), subset(7, 10)
    print(line("hands 1-5", k3(early), len(early)))
    print(line("hands 6+", k3(late), len(late)))
    print(line("hands 7-10", k3(verylate), len(verylate)))
    print()

    # Cluster bootstrap: resample whole hands. Cards inside a hand share one pool,
    # so a card-level interval understates the uncertainty.
    rng = random.Random(SEED)
    shares = []
    for _ in range(BOOT):
        draw = [per_hand[rng.randrange(len(per_hand))] for _ in per_hand]
        cs = [c for h in draw for c in h]
        shares.append(k3(cs) / len(cs))
    shares.sort()
    lo = shares[int(0.025 * BOOT)]
    hi = shares[int(0.975 * BOOT) - 1]
    print(f"hand-cluster bootstrap ({BOOT} draws, seed {SEED}): "
          f"[{lo:.1%}, {hi:.1%}]")
    print()

    # Design effect: variance of the per-hand share against the binomial variance
    # for 3 independent cards. deff > 1 means the hands are correlated.
    p = k3(flat) / len(flat)
    hs = [k3(h) / len(h) for h in per_hand if len(h) == 3]
    mean = sum(hs) / len(hs)
    var = sum((x - mean) ** 2 for x in hs) / (len(hs) - 1)
    deff = 3 * var / (p * (1 - p))
    print(f"per-hand share: mean {mean:.1%}  sd {math.sqrt(var):.3f}")
    print(f"design effect {deff:.2f} -> effective independent cards "
          f"{len(flat) / deff:.0f} of {len(flat)}")
    print()

    print("power table (normal approximation, 95%):")
    print(f"  {'share':>6} {'margin':>7} {'cards':>7} {'hands':>7}")
    rows = [(0.5, 0.10), (0.5, 0.05), (0.5, 0.03), (0.5, 0.02),
            (k3(late) / len(late), 0.10), (k3(late) / len(late), 0.05)]
    for share, margin in rows:
        n = need(share, margin)
        print(f"  {share:6.1%} {margin * 100:6.0f}pp {math.ceil(n):7d} "
              f"{math.ceil(n / 3):7d}")
    print(f"  (hands = cards / 3, rounded up; runs are about 9.3 hands each)")
    print()

    print("per hand number:")
    for i in range(1, 11):
        cs = [c for h in hands if h["hand"] == i for c in usable(h["cards"])]
        if cs:
            print("  " + line(f"hand {i}", k3(cs), len(cs)))
        else:
            print(f"  hand {i:<20} no observations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## `recon/refproof.py`  (151 lines)

Prove that every renumbered `_NNN` reference still points at the same constant

```python
"""Prove that every renumbered `_NNN` reference still points at the same constant.

ljparse writes a reference as `('ref', '_324')`: the index is a slot in the
enclosing proto's constant pool (`kgc`), not a row id in `duplicate_define.lua`.
8.2.0 inserts constants, so those indices move. `versiondiff.py` masks `_NNN` to
`_N` so a renumber does not read as a data change, which hides the follow-up
question: is the constant it points at still the same one?

This module answers that question for every changed reference in the card and
rouge tables, by resolving both sides in their own constant pool.

    py -3 recon/refproof.py --new-payload P --new-manifest M
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import ljparse as L  # noqa: E402
import cardextract  # noqa: E402
import kbextract  # noqa: E402


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def load(payload, manifest):
    return open(payload, "rb").read(), json.load(open(manifest))["records"]


def rec_of(recs, name):
    rs = [r for r in recs if r["name"] == name]
    rs.sort(key=lambda r: 0 if r["flags"] & 0x08 else 1)
    return rs[0] if rs else None


def kgc_of(buf, recs, name):
    """The data proto: the one holding the most table constants."""
    r = rec_of(recs, name)
    d = L.parse_dump(buf[r["blob_off"]:r["blob_off"] + r["size"]])
    best = max(d["protos"], key=lambda p: sum(
        1 for k in p["kgc"] if isinstance(k, dict) and "__table__" in k))
    return best["kgc"]


def ref_index(v):
    if isinstance(v, tuple) and len(v) == 2 and v[0] == "ref":
        v = v[1]
    if isinstance(v, str) and len(v) > 1 and v[0] == "_" and v[1:].isdigit():
        return int(v[1:])
    return None


def refs_in(v, out):
    if ref_index(v) is not None:
        out.append(ref_index(v))
        return out
    if isinstance(v, dict):
        for x in v.values():
            refs_in(x, out)
    elif isinstance(v, (list, tuple)):
        for x in v:
            refs_in(x, out)
    return out


def freeze(v, depth=0):
    """Structure with every renumbered ref masked, so only real data counts."""
    if isinstance(v, tuple) and len(v) == 2 and v[0] == "ref":
        return ("ref",) if depth > 2 else ("ref",)
    if isinstance(v, dict):
        return tuple(sorted((str(k), freeze(x, depth + 1)) for k, x in v.items()))
    if isinstance(v, (list, tuple)):
        return tuple(freeze(x, depth + 1) for x in v)
    return v


def main():
    nbuf, nrecs = load(arg("--new-payload"), arg("--new-manifest"))
    obuf, orecs = load(arg("--old-payload", os.path.join(ROOT, "extract", "script.payload.bin")),
                       arg("--old-manifest", os.path.join(ROOT, "extract", "lua", "manifest.json")))

    checked = same = 0
    deltas = {}
    bad = []
    for mod in ("battle_rouge_card.lua", "battle_rouge.lua"):
        og, ng = kgc_of(obuf, orecs, mod), kgc_of(nbuf, nrecs, mod)
        cardextract.BUF, cardextract.RECS = obuf, orecs
        old_cfg, _ = kbextract.walk(mod)
        cardextract.BUF, cardextract.RECS = nbuf, nrecs
        new_cfg, _ = kbextract.walk(mod)
        print(f"{mod}: kgc {len(og)} -> {len(ng)}")
        for cid in sorted(set(old_cfg) & set(new_cfg)):
            for slot in set(old_cfg[cid]) | set(new_cfg[cid]):
                a, b = old_cfg[cid].get(slot), new_cfg[cid].get(slot)
                if a == b:
                    continue
                ra, rb = refs_in(a, []), refs_in(b, [])
                if len(ra) != len(rb):
                    bad.append((mod, cid, slot, "ref count", ra, rb))
                    continue
                for i, j in zip(ra, rb):
                    checked += 1
                    deltas[j - i] = deltas.get(j - i, 0) + 1
                    if not (0 <= i < len(og) and 0 <= j < len(ng)):
                        bad.append((mod, cid, slot, "out of range", i, j))
                    elif freeze(og[i]) == freeze(ng[j]):
                        same += 1
                    else:
                        bad.append((mod, cid, slot, "constant differs", i, j))

    # Where the card rows themselves sit in the pool. If those indices moved too,
    # the pool was rebuilt; if they did not, only the references were renumbered.
    og, ng = kgc_of(obuf, orecs, "battle_rouge_card.lua"), \
        kgc_of(nbuf, nrecs, "battle_rouge_card.lua")

    def id_index(pool):
        out = {}
        for i, k in enumerate(pool):
            if isinstance(k, dict) and "__table__" in k:
                cid = k["__table__"].get(2)
                if isinstance(cid, int):
                    out.setdefault(cid, i)
        return out

    oi, ni = id_index(og), id_index(ng)
    shared = [c for c in oi if c in ni]
    kept = sum(1 for c in shared if oi[c] == ni[c])
    print(f"card rows in the pool: {len(shared)} shared, {kept} still at the same index")

    print(f"refs compared: {checked}")
    print(f"  same constant at the new index: {same}")
    print(f"  different or unresolved:        {len(bad)}")
    print(f"  renumber delta histogram:       {dict(sorted(deltas.items()))}")
    for b in bad[:6]:
        print("  !", b)
    if checked and same == checked and not bad:
        print("VERDICT: every renumbered reference lands on the same constant.")
        return 0
    print("VERDICT: not proven.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
```

## `recon/rougejoin.py`  (287 lines)

What is the join key of the `defender_upgrade` rows, and what does the gate do? `Data` builds two tables from `_turretUpgradeConfig` (proto #88, [0120]-[0139]): for ke...

```python
"""What is the join key of the `defender_upgrade` rows, and what does the gate do?

`Data` builds two tables from `_turretUpgradeConfig` (proto #88, [0120]-[0139]):

    for key, row in pairs(_turretUpgradeConfig) do
      if row._rouge       then _rougeUnlock[key] = row._rouge end
      if row._rougeDelete then _rougeExpire[key] = row._rougeDelete end
    end

`BattleRougePool.initOriginPool` (proto #9, [0066]-[0101]) then reads them with
the CARD's `_id`:

    if _rougeUnlock[card._id] and not (weaponLevel >= _rougeUnlock[card._id]) then skip
    if _rougeExpire[card._id] and not (_rougeExpire[card._id] > weaponLevel) then skip

So the join key is `pairs()`' key of the module table. This script reads that
key from the bytecode: `defender_upgrade.lua` builds its table with
`TSETB row, t, 1` .. `TSETB row, t, 200` (proto #4, [0009]-[0409]) and returns
it, so the keys are the **1-based row positions 1..200**. The rows' `_id` is nil
on all 200 rows, so no other key exists.

`weaponLevel` is `weapons.levels[w]`, minus 1 for every weapon except Turret,
and 99999 for Dome.

  py -3 recon/rougejoin.py
  py -3 recon/rougejoin.py --json kb/rouge-join-2026-12-11.json
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ljparse as L  # noqa: E402

SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"
MOD, BASE = 16777213, 131
START = {1, 5}
TURRET = 1


def enc(s: str) -> str:
    h = 0
    for ch in s:
        h = (h * BASE + (ord(ch) & 0xFF)) % MOD
    return "k%d" % h


def table_keys(p: dict) -> list[int]:
    """The literal keys used to fill the module table, read from TSETB."""
    reg = next(a for op, a, b, c, d in map(L.ins_fields, p["bc"])
               if op == "TNEW" and d >= 100)
    return [c for op, a, b, c, d in map(L.ins_fields, p["bc"])
            if op == "TSETB" and b == reg]


def module() -> tuple[dict[int, dict], dict[int, str]]:
    """Rows keyed by their position (1..200) plus the slot -> field-name map."""
    buf = (ROOT / "extract" / "script.payload.bin").read_bytes()
    recs = json.loads((ROOT / "extract" / "lua" / "manifest.json").read_text())["records"]
    rs = [r for r in recs if r["name"] == "defender_upgrade.lua"]
    rs.sort(key=lambda r: 0 if r["flags"] & 0x08 else 1)
    d = L.parse_dump(buf[rs[0]["blob_off"]:rs[0]["blob_off"] + rs[0]["size"]])
    p = d["protos"][4]

    keymap, tables = None, []
    for k in p["kgc"]:
        if not isinstance(k, dict) or "__table__" not in k:
            continue
        t = k["__table__"]
        if not t:
            continue
        if all(isinstance(kk, str) and kk.startswith("k") for kk in t):
            keymap = t
        elif 1 in t and len(t) >= 6:
            tables.append(t)
    if keymap is None:
        raise SystemExit("no hashed key map in defender_upgrade.lua")

    names_src = set()

    def walk(o):
        if isinstance(o, str):
            if o.startswith("_") and len(o) < 40:
                names_src.add(o)
        elif isinstance(o, dict):
            for k, v in o.items():
                walk(k)
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(json.loads((ROOT / "extract" / "lua" / "index.json").read_text()))
    by_hash = {enc(n): n for n in names_src}
   
    names = {slot: by_hash.get(h, h) for h, slot in keymap.items()}
    keys = table_keys(p)
    if keys != list(range(1, len(tables) + 1)):
        raise SystemExit(f"table keys are not 1..{len(tables)}: {keys[:10]}...")
    rows = {k: t for k, t in zip(keys, tables)}
    return rows, names


def weapon_level(takes: Counter, weapon: int) -> int:
    """`weapons.levels[w]`, minus 1 for every weapon except Turret.

    A weapon's level is the number of its cards taken, because the acquisition
    card is the first one. Turret has no acquisition card, so it starts at 1.
    """
    if weapon == TURRET:
        return 1 + takes.get(weapon, 0)
    return takes.get(weapon, 0) - 1


def gated(card_id: int, level: int, unlock: dict, expire: dict) -> bool:
    """True when initOriginPool skips this card."""
    u = unlock.get(card_id)
    if u is not None and not (level >= u):
        return True
    e = expire.get(card_id)
    if e is not None and not (e > level):
        return True
    return False


def load():
    cards = {c["game_id"]: c for c in
             json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    runs: dict[str, list[dict]] = defaultdict(list)
    for h in hands:
        runs[h["run"]].append(h)
    for hs in runs.values():
        hs.sort(key=lambda x: x["hand"])
    return cards, runs


def replay(cards, runs, unlock, expire, use_gate: bool, cap) -> dict[int, dict]:
    per_hand: dict[int, list[dict]] = defaultdict(list)
    for hs in runs.values():
        owned = set(START)
        taken: Counter = Counter()
        for h in hs:
            w3 = tot = 0.0
            for cid, c in cards.items():
                acq = c["game_id"] == c["type"]
                if acq:
                    if c["type"] in owned:
                        continue
                elif c["type"] not in owned:
                    continue
                if use_gate and not acq and gated(
                        cid, weapon_level(taken, c["type"]), unlock, expire):
                    continue
                limit = float(c["weight"] or 1) if cap == "weight" else cap
                left = limit - taken[cid]
                if left <= 0:
                    continue
                w = float(c["weight"] or 1) * left
                tot += w
                if c["weight"] == 3:
                    w3 += w
            obs = [c for c in h["cards"] if c.get("weight") is not None]
            per_hand[h["hand"]].append({
                "pred": w3 / tot if tot else float("nan"),
                "k": sum(1 for c in obs if c["weight"] == 3),
                "n": len(obs),
            })
            top = h["cards"][0]
            if top.get("id"):
                cid = int(top["id"].split("_")[1])
                taken[cid] += 1
                owned.add(cards[cid]["type"])
    return {h: {"pred": sum(r["pred"] for r in rows) / len(rows),
                "k": sum(r["k"] for r in rows),
                "n": sum(r["n"] for r in rows)}
            for h, rows in per_hand.items()}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)

    rows, names = module()
    unlock = {k: t[11] for k, t in rows.items() if t.get(11) is not None}
    expire = {k: t[12] for k, t in rows.items() if t.get(12) is not None}

    print(f"defender_upgrade rows: {len(rows)}")
    print("field map: " + ", ".join(f"{s}={n}" for s, n in sorted(names.items())))
    print(f"keys: 1..{len(rows)} from TSETB in proto #4 (array positions, not card ids)")
    print(f"_rouge populated: {len(unlock)} rows, values {sorted(set(unlock.values()))}")
    print(f"_rougeDelete populated: {len(expire)} rows, values {sorted(expire.values())}")
    print("_rouge keys: " + ", ".join(str(k) for k in sorted(unlock)))

    cards, runs = load()
    print(f"\ncard ids in the table: {min(cards)}..{max(cards)}; "
          f"keys that are also cards: {sum(1 for k in unlock if k in cards)}/{len(unlock)}")
    for k in sorted(unlock):
        if k in cards:
            c = cards[k]
            print(f"  key {k:3d}  {c['name']:20s} type {c['type']:2d}  weight {c['weight']}"
                  + ("  (acquisition card)" if c["game_id"] == c["type"] else ""))
    print("keys with no card: " + ", ".join(str(k) for k in sorted(unlock) if k not in cards))

    # What the gate does to the recorded hands: is any gated card offered?
    print("\noffers that the gate would have removed (contradictions):")
    bad = []
    for hs in runs.values():
        taken: Counter = Counter()
        for h in hs:
            for c in h["cards"]:
                cid = int(c["id"].split("_")[1])
                if cards[cid]["game_id"] == cards[cid]["type"]:
                    continue          # acquisition cards come from the weapon pool
                lvl = weapon_level(taken, cards[cid]["type"])
                if gated(cid, lvl, unlock, expire):
                    bad.append((h["run"], h["hand"], c["name"], lvl))
            top = h["cards"][0]
            taken[int(top["id"].split("_")[1])] += 1
    print(f"  {len(bad)} of 168 offers" + ("" if not bad else ": " + str(bad[:6])))

    out = {"date": "2026-12-11",
           "join_key": {
               "rule": "pairs() key of the defender_upgrade module table",
               "value": "the 1-based row position, 1..200 (TSETB 1..200 in proto #4)",
               "row_id_populated": "0/200 (_id is nil on every row)",
               "lookup_key": "card._id in BattleRougePool.initOriginPool [0066]",
               "readers": ["BattleRougePool proto #9 (pool gate, level compare)",
                           "BattlePlayer proto #27 (auto-pick super card gate, level compare)",
                           "Data proto #86 (sort tie-break key)"],
               "effect": ("the gate can only touch card ids 1..200; 25 of the 34 keys have no "
                          "card, 3 are acquisition cards and the other 6 are Turret cards, "
                          "which pass 0.5 at Turret level 1"),
           },
           "fields": {str(s): n for s, n in sorted(names.items())},
           "rouge_rows": sorted(unlock),
           "rouge_values": sorted(set(unlock.values())),
           "rougeDelete_rows": {str(k): v for k, v in sorted(expire.items())},
           "contradicting_offers": bad,
           "gate_result": {}}

    print(f"\n{'cap':8s}{'gate':7s}{'overall':>9s}{'hands 6-10':>12s}{'hand 10':>9s}")
    for cap_name, cap in (("cap3", 3), ("weight", "weight")):
        for label, use in (("off", False), ("on", True)):
            t = replay(cards, runs, unlock, expire, use, cap)
            k_all = sum(v["k"] for v in t.values())
            n_all = sum(v["n"] for v in t.values())
            late = [h for h in t if h >= 6]
            print(f"{cap_name:8s}{label:7s}{k_all / n_all:9.1%}"
                  f"{sum(t[h]['pred'] for h in late) / len(late):12.1%}"
                  f"{t[max(t)]['pred']:9.1%}")
            out["gate_result"][f"{cap_name}|{label}"] = {
                "pred_overall": round(sum(v["pred"] * v["n"] for v in t.values()) / n_all, 4),
                "pred_late": round(sum(t[h]["pred"] for h in late) / len(late), 4),
                "pred_hand10": round(t[max(t)]["pred"], 4),
                "observed_overall": round(k_all / n_all, 4),
            }

    delta3 = (out["gate_result"]["cap3|on"]["pred_late"]
              - out["gate_result"]["cap3|off"]["pred_late"])
    deltaw = (out["gate_result"]["weight|on"]["pred_late"]
              - out["gate_result"]["weight|off"]["pred_late"])
    print(f"\ngate moves the late share by {delta3:+.1%} (cap 3), {deltaw:+.1%} (cap = weight)")
    print("verdict: the join key is the row position, and _rouge = 0.5 is a minimum level "
          "(available from weapon level 1), not a weight multiplier")

    out["delta_late"] = {"cap3": round(delta3, 4), "weight": round(deltaw, 4)}
    out["verdict"] = ("The join key is the 1-based row position (1..200), not a card id. "
                      "_rouge is read only as a minimum weapon level and _rougeDelete as an "
                      "expiry level, so 0.5 means 'hidden at weapon level 1' and nothing else. "
                      "The gate touches card ids 1..200 only, and every expire value is far "
                      "above any level a run reaches, so it cannot be the missing weight term.")
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## `recon/unityfs.py`  (179 lines)

Extract the payload of a UnityFS AssetBundle

```python
"""Extract the payload of a UnityFS AssetBundle. Pure stdlib.

UnityFS block compression is plain LZ4 block format (LZ4HC is only a
compression *mode* — the decoder is identical), so no lz4 package is needed.
That matters here: the disk is tight and this replaces a ~100 MB AssetRipper
download for the "just read the text" job.

Usage:
  python unityfs.py <bundle.ab> [-o out.bin] [--list]
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

COMPRESSION = {0: "none", 1: "LZMA", 2: "LZ4", 3: "LZ4HC"}


def lz4_block_decompress(src: bytes, expected: int = 0) -> bytes:
    """Decode one LZ4 block (raw, no size prefix, no frame)."""
    dst = bytearray()
    i, n = 0, len(src)
    while i < n:
        token = src[i]
        i += 1
        lit = token >> 4
        if lit == 15:
            while True:
                b = src[i]
                i += 1
                lit += b
                if b != 255:
                    break
        if lit:
            dst += src[i:i + lit]
            i += lit
        if i >= n:
            break
        offset = src[i] | (src[i + 1] << 8)
        i += 2
        if offset == 0 or offset > len(dst):
            raise ValueError(f"corrupt LZ4 offset {offset} at {i}")
        mlen = token & 0x0F
        if mlen == 15:
            while True:
                b = src[i]
                i += 1
                mlen += b
                if b != 255:
                    break
        mlen += 4
        start = len(dst) - offset
        for k in range(mlen):
            dst.append(dst[start + k])
    if expected and len(dst) != expected:
        raise ValueError(f"size mismatch: got {len(dst)}, expected {expected}")
    return bytes(dst)


def cstr(data: bytes, off: int) -> tuple[str, int]:
    end = data.index(b"\0", off)
    return data[off:end].decode("latin1", "replace"), end + 1


def read_bundle(path: Path) -> tuple[bytes, dict]:
    data = path.read_bytes()
    if not data.startswith(b"UnityFS"):
        raise ValueError("not a UnityFS bundle")
    off = 8
    (ver,) = struct.unpack_from(">I", data, off)
    off += 4
    unity_ver, off = cstr(data, off)
    revision, off = cstr(data, off)
    (size,) = struct.unpack_from(">q", data, off)
    off += 8
    (ci_size,) = struct.unpack_from(">I", data, off)
    off += 4
    (ui_size,) = struct.unpack_from(">I", data, off)
    off += 4
    (flags,) = struct.unpack_from(">I", data, off)
    off += 4
    comp = flags & 0x3F

    # UnityFS flag 0x200: the block-info blob is padded to a 16-byte boundary.
    if flags & 0x200:
        off = (off + 15) & ~15

    info = data[off:off + ci_size]
    if comp == 2 or comp == 3:
        info = lz4_block_decompress(info, ui_size)
    elif comp != 0:
        raise ValueError(f"blocksInfo compression {COMPRESSION.get(comp)} unsupported")

    p = 0
    hash16 = info[p:p + 16]
    p += 16
    (nblocks,) = struct.unpack_from(">I", info, p)
    p += 4
    blocks = []
    for _ in range(nblocks):
        usize, csize = struct.unpack_from(">II", info, p)
        p += 8
        bflags, = struct.unpack_from(">H", info, p) if ver >= 7 else struct.unpack_from(">B", info, p)
        p += 2 if ver >= 7 else 1
        blocks.append((usize, csize, bflags))

    nodes = []
    if p + 4 <= len(info):
        (ncount,) = struct.unpack_from(">I", info, p)
        p += 4
        for _ in range(ncount):
            noff, nsize = struct.unpack_from(">qq", info, p)
            p += 16
            (nflags,) = struct.unpack_from(">I", info, p)
            p += 4
            npath, p = cstr(info, p)
            nodes.append({"offset": noff, "size": nsize, "path": npath})

    payload_off = off + ci_size
    # Same padding flag aligns the block data itself (verified: payload_off +
    # sum(csize) then equals the file length exactly).
    if flags & 0x200:
        payload_off = (payload_off + 15) & ~15

    total_csize = sum(b[1] for b in blocks)
    if payload_off + total_csize != len(data):
        print(
            f"warning: payload {payload_off} + {total_csize} = "
            f"{payload_off + total_csize} but file is {len(data)}",
            file=sys.stderr,
        )

    out = bytearray()
    for usize, csize, bflags in blocks:
        chunk = data[payload_off:payload_off + csize]
        payload_off += csize
        bcomp = bflags & 0x3F
        if bcomp in (2, 3):
            out += lz4_block_decompress(chunk, usize)
        elif bcomp == 0:
            out += chunk
        else:
            raise ValueError(f"block compression {COMPRESSION.get(bcomp)} unsupported")

    meta = {
        "bundle_version": ver,
        "unity": unity_ver,
        "compression": COMPRESSION.get(comp, comp),
        "blocks": len(blocks),
        "nodes": nodes,
        "hash": hash16.hex(),
    }
    return bytes(out), meta


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    path = Path(argv[1])
    out_path = None
    if "-o" in argv:
        out_path = Path(argv[argv.index("-o") + 1])

    payload, meta = read_bundle(path)
    print(f"{path.name}: {len(payload):,} bytes decompressed, "
          f"{meta['blocks']} blocks, {meta['compression']}")
    for node in meta["nodes"]:
        print(f"  node {node['size']:>10,}  {node['path']}")
    if out_path:
        out_path.write_bytes(payload)
        print(f"wrote {out_path} ({len(payload):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

## `recon/unityfs_write.py`  (201 lines)

Rebuild a UnityFS bundle with uncompressed blocks

```python
"""Rebuild a UnityFS bundle with uncompressed blocks. Pure stdlib.

`recon/unityfs.py` only reads. This is its writer, and it is the first step of the
flip-all plan (`docs/flip-all-2026-12-11.md`): prove that a bundle can be taken
apart and put back together before any module is patched.

What it does:

* copies the header (format version, Unity version, revision) and the node table;
* keeps the same block sizes, so the payload splits in the same places;
* writes the block-info blob **uncompressed** (flag bits 0-5 cleared), so no LZ4
  compressor is needed;
* keeps the 0x200 16-byte padding rule, because the loader uses it;
* verifies by reading the new file back and comparing the payload byte for byte.

  py -3 recon/unityfs_write.py extract/script.ab -o local-only/rebuild/script.ab
  py -3 recon/unityfs_write.py extract/script.ab -o out.ab --payload other.bin
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import unityfs as U  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SIG = b"UnityFS\x00"


def align16(n: int) -> int:
    return (n + 15) & ~15


class Bundle:
    """The parts of a bundle that a rebuild must keep."""

    def __init__(self, path: Path) -> None:
        self.data = path.read_bytes()
        if not self.data.startswith(SIG):
            raise ValueError(f"{path} is not a UnityFS bundle")
        off = len(SIG)
        (self.version,) = struct.unpack_from(">I", self.data, off)
        off += 4
        self.unity, off = U.cstr(self.data, off)
        self.revision, off = U.cstr(self.data, off)
        (self.size,) = struct.unpack_from(">q", self.data, off)
        off += 8
        (ci_size,) = struct.unpack_from(">I", self.data, off)
        off += 4
        (self.ui_size,) = struct.unpack_from(">I", self.data, off)
        off += 4
        (self.flags,) = struct.unpack_from(">I", self.data, off)
        off += 4
        self.header_end = off
        if self.flags & 0x3F not in (0, 2, 3):
            raise ValueError(f"block-info compression {self.flags & 0x3F} unsupported")
        if self.flags & 0x80:
            raise ValueError("flags 0x80 (block info after data) is not handled")

        info_start = align16(off) if self.flags & 0x200 else off
        raw_info = self.data[info_start:info_start + ci_size]
        if self.flags & 0x3F in (2, 3):
            info = U.lz4_block_decompress(raw_info, self.ui_size)
        else:
            info = raw_info

        p = 0
        self.hash16 = info[p:p + 16]
        p += 16
        (nblocks,) = struct.unpack_from(">I", info, p)
        p += 4
        self.blocks: list[tuple[int, int, int]] = []
        for _ in range(nblocks):
            usize, csize = struct.unpack_from(">II", info, p)
            p += 8
            if self.version >= 7:
                (bflags,) = struct.unpack_from(">H", info, p)
                p += 2
            else:
                (bflags,) = struct.unpack_from(">B", info, p)
                p += 1
            self.blocks.append((usize, csize, bflags))

        (ncount,) = struct.unpack_from(">I", info, p)
        p += 4
        self.nodes: list[dict] = []
        for _ in range(ncount):
            noff, nsize = struct.unpack_from(">qq", info, p)
            p += 16
            (nflags,) = struct.unpack_from(">I", info, p)
            p += 4
            npath, p = U.cstr(info, p)
            self.nodes.append({"offset": noff, "size": nsize, "flags": nflags,
                               "path": npath})

        self.payload, _ = U.read_bundle(path)


def build(bundle: Bundle, payload: bytes) -> bytes:
    """A new bundle with the same layout, uncompressed blocks, this payload."""
    if len(payload) != len(bundle.payload):
        # A size change is allowed later (a patched module grows), but then the
        # node table must be rebuilt too. Keep it honest for now.
        raise ValueError(f"payload size {len(payload)} != original {len(bundle.payload)}; "
                         "rebuild the node table before changing the size")

    sizes = [b[0] for b in bundle.blocks]
    if sum(sizes) != len(payload):
        raise ValueError(f"block sizes sum to {sum(sizes)}, payload is {len(payload)}")

    # block info: hash, count, blocks (size = compressed size = uncompressed),
    # then the node table, exactly as read.
    info = bytearray(bundle.hash16)
    info += struct.pack(">I", len(sizes))
    for usize in sizes:
        info += struct.pack(">II", usize, usize)      # uncompressed: csize == usize
        info += struct.pack(">H", 0) if bundle.version >= 7 else b"\x00"
    info += struct.pack(">I", len(bundle.nodes))
    for n in bundle.nodes:
        info += struct.pack(">qqI", n["offset"], n["size"], n["flags"])
        info += n["path"].encode("latin1") + b"\x00"

    flags = bundle.flags & ~0x3F              # block info uncompressed
    header = (SIG + struct.pack(">I", bundle.version)
              + bundle.unity.encode("latin1") + b"\x00"
              + bundle.revision.encode("latin1") + b"\x00"
              + struct.pack(">q", 0)          # size, patched below
              + struct.pack(">III", len(info), len(info), flags))
    pos = len(header)
    if flags & 0x200:
        pos = align16(pos)
    data_off = pos + len(info)
    if flags & 0x200:
        data_off = align16(data_off)
    total = data_off + len(payload)

    header = (SIG + struct.pack(">I", bundle.version)
              + bundle.unity.encode("latin1") + b"\x00"
              + bundle.revision.encode("latin1") + b"\x00"
              + struct.pack(">q", total)
              + struct.pack(">III", len(info), len(info), flags))

    out = bytearray(header)
    if flags & 0x200:
        out += b"\x00" * (align16(len(header)) - len(header))
    out += info
    if flags & 0x200:
        out += b"\x00" * (data_off - len(out))
    out += payload
    if len(out) != total:
        raise ValueError(f"built {len(out)} bytes, header says {total}")
    return bytes(out)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("bundle")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--payload", default="",
                    help="payload to write (default: the one inside the bundle)")
    ap.add_argument("--verify", action="store_true", default=True)
    a = ap.parse_args(argv)

    src = Path(a.bundle)
    if not src.is_absolute():
        src = ROOT / src
    out = Path(a.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)

    b = Bundle(src)
    payload = b.payload
    if a.payload:
        payload = Path(a.payload).read_bytes()
    blob = build(b, payload)
    out.write_bytes(blob)

    back, meta = U.read_bundle(out)
    same = back == payload
    print(f"in    {src.name}: {len(b.data):,} bytes, {len(b.blocks)} blocks, "
          f"block info {b.ui_size:,} raw")
    (out_ci,) = struct.unpack_from(">I", blob, len(SIG) + 4 + len(b.unity) + 1
                                   + len(b.revision) + 1 + 8)
    print(f"out   {out}: {len(blob):,} bytes, block info {out_ci:,} "
          f"(uncompressed), payload {len(payload):,}")
    print(f"read  payload {len(back):,} bytes, {meta['blocks']} nodes "
          f"{[n['path'] for n in meta['nodes']]}")
    print(f"check payload round-trip: {'IDENTICAL' if same else 'DIFFERENT'}")
    if Bundle(out).size != len(blob):
        print("FAIL: header size field does not match the file length")
        return 1
    return 0 if same else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## `recon/unlockfit.py`  (228 lines)

Does the unlock gate explain the rise in the weight-3 share? The decoded pool builder compares a card against `level = weapons.levels[w]`, minus 1 for every weapon exc...

```python
"""Does the unlock gate explain the rise in the weight-3 share?

The decoded pool builder compares a card against `level = weapons.levels[w]`,
minus 1 for every weapon except Turret, and skips the card when
    D._rougeUnlock[card] > level      (locked)
    D._rougeExpire[card] <= level     (expired)
`BattleRougePool.initOriginPool`, proto #9, [0046]-[0101].

Two facts found in the payload decide what can be tested here:

* `_rougeUnlock` / `_rougeExpire` are not the card table's `unlock_level` /
  `min_level`; they are built at load time from `defender_upgrade._rouge` /
  `_rougeDelete` and `weapon_grow._addRouge` / `_delRouge`
  (`extract/Data.dump.txt` [0120]-[0163]).
* `_addRouge` and `_delRouge` are empty on all 72 rows of `weapon_grow.lua`.
  `defender_upgrade.lua` has 34 rows with `_rouge = 0.5` and 7 with
  `_rougeDelete` in 101..143, and no `_id` on any row. The join key is the row's
  position 1..200, read from the bytecode (`docs/rouge-join-2026-12-11.md`);
  only 9 of the 34 keys are card ids, and the gate removes 0 of 168 offers.

So the gate is decoded but inert, and it is not a weight term. This script
therefore tests the two card-table fields that *look* like a gate, plus the
stack cap, and shows whether either one can produce the observed curve. It
prints the answer rather than assuming one.

  py -3 recon/unlockfit.py
  py -3 recon/unlockfit.py --json kb/unlock-2026-12-11.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ljparse as L  # noqa: E402
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"
START_WEAPONS = {1, 5}          # Turret (1) and Distortion Field (5), forced by the sample
OBSERVED = {1: 0.278, 2: 0.222, 3: 0.167, 4: 0.278, 5: 0.444,
            6: 0.667, 7: 0.556, 8: 0.778, 9: 0.867, 10: 0.889}
TURRET = 1


def grow_expire() -> dict[int, int]:
    """`_rougeExpire[card] = row index % 100`, built by Data from `weapon_grow.lua`.

    Data.dump [0146]-[0161]: for each row of `_weaponGrowConfig`,
    `_rougeExpire[row._delRouge] = i % 100`. `_addRouge` is empty on every row, so
    the grow path only ever expires cards, never unlocks them.
    Row order is source order, which is the array order.
    """
    buf = (ROOT / "extract" / "script.payload.bin").read_bytes()
    recs = json.loads((ROOT / "extract" / "lua" / "manifest.json").read_text())["records"]
    rs = [r for r in recs if r["name"] == "weapon_grow.lua"]
    rs.sort(key=lambda r: 0 if r["flags"] & 0x08 else 1)
    d = L.parse_dump(buf[rs[0]["blob_off"]:rs[0]["blob_off"] + rs[0]["size"]])
    p = max(d["protos"], key=lambda q: sum(1 for k in q["kgc"]
                                           if isinstance(k, dict) and "__table__" in k))
    tabs = [k["__table__"] for k in p["kgc"] if isinstance(k, dict) and "__table__" in k]
    rows = [t for t in tabs[3:] if t]
    out = {}
    for i, t in enumerate(rows, start=1):
        card = t.get(5)                     # _delRouge: slot 5 in the cracked key map
        if card is not None:
            out[int(card)] = i % 100
    return out


def load():
    cards = {c["game_id"]: c for c in json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    runs: dict[str, list[dict]] = {}
    for h in hands:
        runs.setdefault(h["run"], []).append(h)
    for hs in runs.values():
        hs.sort(key=lambda x: x["hand"])
    return cards, runs


def weapon_level(takes: dict[int, int], weapon: int) -> int:
    """The level BattleRougePool compares gates with.

    A weapon's level is 1 + the cards of it taken, and the acquisition card is
    one of those takes, so level = takes. The pool then subtracts 1 for every
    weapon except Turret before it compares (proto #9, [0047]-[0057]).
    Turret has no acquisition card, so its level is 1 + takes.
    """
    if weapon == TURRET:
        return 1 + takes.get(weapon, 0)
    return takes.get(weapon, 0) - 1


def predict(cards, runs, gate: str = "none", cap: int = 99,
            grow: dict[int, int] | None = None) -> dict[int, float]:
    """Median-free prediction: the weight-3 share of the eligible pool at each hand."""
    grow = grow or {}
    per_hand: dict[int, list[float]] = {}
    for hs in runs.values():
        owned = set(START_WEAPONS)
        takes: dict[int, int] = {}
        for h in hs:
            wl = {w: weapon_level(takes, w) for w in owned}
            tw = t3 = 0.0
            for cid, c in cards.items():
                weapon = c.get("type")
                acquisition = c["game_id"] == weapon
                if weapon not in owned and not acquisition:
                    continue
                if gate == "unlock" and c.get("unlock_level", 1) > wl.get(weapon, 1):
                    continue
                if gate == "stage" and c.get("stage", 1) > wl.get(weapon, 1):
                    continue
                if gate == "min" and (c.get("unlock") or {}).get("min_level", 1) > wl.get(weapon, 1):
                    continue
                if gate == "grow" and grow.get(cid, 10 ** 9) < wl.get(weapon, 1):
                    continue
                left = max(cap - takes.get(c["game_id"], 0), 0)
                if left == 0:
                    continue
                w = float(c.get("weight") or 1) * left
                tw += w
                if c.get("weight") == 3:
                    t3 += w
            if tw:
                per_hand.setdefault(h["hand"], []).append(t3 / tw)
            top = h["cards"][0]
            tid = top.get("id")
            if tid:
                cid = int(tid.split("_")[1])
                takes[cid] = takes.get(cid, 0) + 1
                owned.add(cards[cid]["type"])
    return {k: sum(v) / len(v) for k, v in per_hand.items()}


def score(pred: dict[int, float]) -> tuple[float, float]:
    pairs = [(pred.get(k, float("nan")), v) for k, v in OBSERVED.items()]
    pairs = [(p, o) for p, o in pairs if not math.isnan(p)]
    mae = sum(abs(p - o) for p, o in pairs) / len(pairs)
    return mae, sum(p for p, _ in pairs) / len(pairs)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)
    cards, runs = load()
    names = {c["name"] for c in cards.values()
             if c["game_id"] == c["type"] and c["type"] in START_WEAPONS}
    want = {"Turret", "Distortion Field"}
    if names != want:
        raise SystemExit(f"start loadout is {sorted(names)}, expected {sorted(want)}; "
                         f"check the type numbers in kb/upgrades.json")
    print("start loadout: " + ", ".join(f"{n} ({t})" for t, n in
          sorted(((c["type"], c["name"]) for c in cards.values()
                  if c["game_id"] == c["type"] and c["type"] in START_WEAPONS))))
    grow = grow_expire()
    print(f"weapon_grow expire entries: {len(grow)} cards, levels "
          f"{min(grow.values())}-{max(grow.values())}")

    variants = [
        ("A no gate", "none", 99),
        ("B unlock_level <= level - 1", "unlock", 99),
        ("C stage <= level - 1", "stage", 99),
        ("D min_level <= level - 1", "min", 99),
        ("E cap 2 only", "none", 2),
        ("F unlock_level + cap 2", "unlock", 2),
        ("G stage + cap 2", "stage", 2),
        ("H grow expire (decoded)", "grow", 99),
        ("I grow expire + cap 2", "grow", 2),
    ]
    print(f"{'variant':32s}{'MAE':>8s}{'pred':>8s}   curve")
    out = []
    for label, gate, cap in variants:
        pred = predict(cards, runs, gate, cap, grow)
        mae, mean = score(pred)
        curve = " ".join(f"{pred.get(k, float('nan')):.2f}" for k in range(1, 11))
        print(f"{label:32s}{mae:8.3f}{mean:8.3f}   {curve}")
        out.append({"label": label, "gate": gate, "cap": cap,
                    "mae": round(mae, 4), "pred_overall": round(mean, 4),
                    "curve": {str(k): round(pred.get(k, float('nan')), 4) for k in range(1, 11)}})

    print(f"{'observed':32s}{'':8s}{0.488:8.3f}   " +
          " ".join(f"{OBSERVED[k]:.2f}" for k in range(1, 11)))

    best = min(out, key=lambda v: v["mae"])
    gate_helps = best["gate"] != "none"
    print(f"\nbest by MAE: {best['label']} ({best['mae']:.3f})")
    print("verdict:", "a card-table gate partly tracks the curve" if gate_helps and best["mae"] < 0.15
          else "no card-table gate explains the rise; the curve is not reproduced")
    print("weight-3 cards by card-table fields: "
          f"{(sum(1 for c in cards.values() if c['weight'] == 3 and c['unlock_level'] == 1))}/"
          f"{(sum(1 for c in cards.values() if c['weight'] == 3))} have unlock_level 1, "
          f"{(sum(1 for c in cards.values() if c['weight'] == 3 and c['stage'] == 1))}/"
          f"{(sum(1 for c in cards.values() if c['weight'] == 3))} have stage 1")

    if a.json:
        Path(a.json).write_text(json.dumps({
            "start_weapons": sorted(START_WEAPONS),
            "assumptions": [
                "level = weapons.levels[w] minus 1 for every weapon except Turret, as BattleRougePool compares it (proto #9 [0046]-[0057]); a weapon's level is the number of its cards taken, and its acquisition card is one of them",
                "start loadout is Turret + Distortion Field, forced by the sample (poolcheck)",
                "a card is eligible if its weapon is owned, or it is the weapon's own acquisition card",
                "each offer is one draw from the eligible pool, so the expected share equals the pool share",
            ],
            "variants": out,
            "observed": {str(k): v for k, v in OBSERVED.items()},
            "verdict": ("no card-table gate explains the rise" if best["mae"] >= 0.15 else "partial"),
            "gate_tables": {
                "weapon_grow_rows": 72,
                "weapon_grow_addRouge_populated": 0,
                "weapon_grow_delRouge_populated": 72,
                "weapon_grow_expire_entries": len(grow),
                "defender_upgrade_rows": 200,
                "defender_upgrade_rouge_populated": 34,
                "defender_upgrade_rougeDelete_populated": 7,
                "id_slot_populated": 0,
            },
        }, indent=2), encoding="utf-8")
        print(f"wrote {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
```

## `recon/weaponpool.py`  (178 lines)

Does the game pick a weapon first, then a card of that weapon? Hypothesis H2: a hand is built by choosing one weapon (or one weapon per card) and then choosing among t...

```python
"""Does the game pick a weapon first, then a card of that weapon?

Hypothesis H2: a hand is built by choosing one weapon (or one weapon per card)
and then choosing among that weapon's cards, instead of drawing from one global
pool. If true, the weight-3 share would follow the wearpon mix, not the table.

Three tests, all on files:

1. Structure. A strict weapon-first hand holds three cards of one weapon. Count
   such hands in the 56-hand sample.
2. Arithmetic. If the weapon is chosen with probability proportional to the
   weapon's total weight, two-stage sampling is identical to one-stage sampling,
   so H2 makes no prediction of its own. If the weapon is chosen uniformly (or
   by its acquisition card, which weighs the same for every weapon), the share
   becomes the mean of the per-weapon weight-3 shares, which is capped by the
   card table (3 weight-3 cards of ~21 per weapon).
3. Ceiling. The best a weapon mixture can do at each hand is the highest
   per-weapon weight-3 share in that hand's pool.

  py -3 recon/weaponpool.py
  py -3 recon/weaponpool.py --json kb/weaponpool-2026-12-11.json
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"
START = {1, 5}
TURRET = 1
CAPS = {"cap3": 3, "weight": "weight"}


def load():
    cards = {c["game_id"]: c for c in
             json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    runs: dict[str, list[dict]] = defaultdict(list)
    for h in hands:
        runs[h["run"]].append(h)
    for hs in runs.values():
        hs.sort(key=lambda x: x["hand"])
    return cards, runs, hands


def pool_by_weapon(cards, owned, taken, cap):
    """weapon -> (weight-3 weight, total weight)."""
    out = defaultdict(lambda: [0.0, 0.0])
    for cid, c in cards.items():
        acq = c["game_id"] == c["type"]
        if acq:
            if c["type"] in owned:
                continue
        elif c["type"] not in owned:
            continue
        limit = float(c["weight"] or 1) if cap == "weight" else cap
        left = limit - taken[cid]
        if left <= 0:
            continue
        w = float(c["weight"] or 1) * left
        out[c["type"]][1] += w
        if c["weight"] == 3:
            out[c["type"]][0] += w
    return out


def replay(cards, runs, cap) -> dict[int, dict]:
    per_hand: dict[int, list[dict]] = defaultdict(list)
    for hs in runs.values():
        owned = set(START)
        taken: Counter = Counter()
        for h in hs:
            by = pool_by_weapon(cards, owned, taken, cap)
            tot = sum(v[1] for v in by.values())
            w3 = sum(v[0] for v in by.values())
            shares = [v[0] / v[1] for v in by.values() if v[1] > 0]
            per_hand[h["hand"]].append({
                "global": w3 / tot if tot else float("nan"),
                "uniform": sum(shares) / len(shares) if shares else float("nan"),
                "ceiling": max(shares) if shares else float("nan"),
                "k": sum(1 for c in h["cards"] if c["weight"] == 3),
                "n": len(h["cards"]),
            })
            top = h["cards"][0]
            cid = int(top["id"].split("_")[1])
            taken[cid] += 1
            owned.add(cards[cid]["type"])
    return {h: {m: sum(r[m] for r in rows) / len(rows) for m in
                ("global", "uniform", "ceiling")} | {
            "k": sum(r["k"] for r in rows), "n": sum(r["n"] for r in rows)}
            for h, rows in per_hand.items()}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)
    cards, runs, hands = load()

    kby = {c["name"]: c for c in cards.values()}
    observed = {}
    for h in range(1, 11):
        hs = [x for x in hands if x["hand"] == h]
        k = sum(1 for x in hs for c in x["cards"] if c["weight"] == 3)
        n = sum(len(x["cards"]) for x in hs)
        observed[h] = k / n
    early = sum(1 for x in hands if x["hand"] <= 5 for c in x["cards"] if c["weight"] == 3)
    early_n = sum(len(x["cards"]) for x in hands if x["hand"] <= 5)
    print(f"sample: {len(hands)} hands; weight-3 {early}/{early_n} in hands 1-5 = "
          f"{early / early_n:.1%}; overall 82/168 = 48.8%")

    # 1. structure
    dist = Counter(len({kby[c["name"]]["type"] for c in h["cards"]}) for h in hands)
    print("\n1. distinct weapons in a hand: " + ", ".join(
        f"{k} weapon{'s' if k > 1 else ''}: {v}" for k, v in sorted(dist.items())))
    print("   a strict weapon-first hand always has 1 weapon; "
          f"{dist[1]} of {len(hands)} hands do")

    n3 = sum(1 for c in cards.values() if c["weight"] == 3)
    per = Counter(c["type"] for c in cards.values() if c["weight"] == 3)
    print(f"\n   card table: {n3} weight-3 cards of {len(cards)}; per weapon type "
          + ", ".join(f"{t}: {n}" for t, n in sorted(per.items())))

    results = {}
    for name, cap in CAPS.items():
        t = replay(cards, runs, cap)
        hs = [h for h in range(1, 11) if h in t]
        row = {}
        for m in ("global", "uniform", "ceiling"):
            curve = [t[h][m] for h in hs]
            mae = sum(abs(t[h][m] - observed[h]) for h in hs) / len(hs)
            row[m] = {"curve": [round(v, 3) for v in curve],
                      "mae": round(mae, 4),
                      "overall": round(sum(curve) / len(curve), 4)}
        late = [h for h in hs if h >= 6]
        row["late"] = {m: round(sum(t[h][m] for h in late) / len(late), 4)
                       for m in ("global", "uniform", "ceiling")}
        results[name] = row
        print(f"\n2. cap {name}")
        for m, label in (("global", "one global pool"),
                         ("uniform", "weapon first, uniform"),
                         ("ceiling", "weapon first, best weapon")):
            print(f"   {label:26s} MAE {row[m]['mae']:.3f}  overall {row[m]['overall']:.1%}"
                  f"  late {row['late'][m]:.1%}  curve "
                  + " ".join(f"{v:.2f}" for v in row[m]["curve"]))
        print("   observed                   overall 48.8%  late 73.1%  curve "
              + " ".join(f"{observed[h]:.2f}" for h in hs))
        print("   weapon picked by total weight = the one-global-pool row (two-stage "
              "sampling is the same distribution)")

    print("\nverdict: the sample mixes weapons inside a hand, and a weapon-first draw "
          "cannot pass the per-weapon weight-3 share; the tilt stays inside every weapon")
    out = {"date": "2026-12-11",
           "question": "does the game pick a weapon first, then a card of that weapon?",
           "sample": {"hands": len(hands), "distinct_weapons_per_hand":
                      {str(k): v for k, v in sorted(dist.items())},
                      "early_w3": round(early / early_n, 4), "overall_w3": 0.488},
           "results": results,
           "observed_curve": {str(h): round(v, 4) for h, v in observed.items()},
           "verdict": ("Refuted on three counts: 40 of 56 hands hold three different "
                       "weapons and 1 holds one; a uniform weapon-first draw predicts "
                       "about 30% (the mean per-weapon share) and its best weapon only "
                       "reaches the per-weapon share; and a weight-proportional weapon "
                       "pick is mathematically the same as the global pool, which is "
                       "flat. The late tilt is inside every weapon.")}
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```
