# Rogue Defender — Oracle Toolkit

> **This is the `wootdefender123` repository.** It is a consolidated copy of the Rogue
> Defender reverse-engineering work that lived loose in `D:\rogue-advisor`, plus the
> capture/OCR metadata from `D:\PhoneCaptures\rogue-defense`. Copied 2026-12-08; the
> toolchain, KB and docs below are unmodified originals.

## What is in here

| Path | Size | Contents |
|---|---|---|
| `README.md` | 16 KB | the evidence chain — target, protection, Lua payload, decoded upgrade system (this file, below) |
| `REPORT.md` | 13 KB | project status: what is proven, the knowledge base, known contradictions, next steps |
| `HANDOFF.md` | 7 KB | self-contained paste-in brief for resuming the work in a fresh session |
| `docs/REVIEW.md` | 7 KB | self-audit: every claim graded PROVEN / MEASURED / ASSUMED, with the falsifier |
| `recon/` | 269 KB | extraction toolchain — LuaJIT bytecode parser/disassembler, config decoder, enum + localization extractors, UnityFS/LZ4 reader, KB emitter |
| `engine/` | 108 KB | advisor — scoring model, KB loader, card catalog, draw-model prior, live loop, panel clustering, art matcher, prediction ledger |
| `kb/upgrades.json` | 1.3 MB | **the decoded knowledge base**: 264 cards, every field evidence-tagged |
| `kb/enums.json`, `kb/statmap.json`, `kb/schema.md` | 36 KB | property/buff enums, the property→model-stat decision file, the KB contract |
| `kb/cards.html` | 148 KB | generated, filterable browser of all 264 cards |
| `kb/session/`, `kb/cardart/` | 4.4 MB | session ledger `session.jsonl` (every step hashed), panel label index, `report.html`, card-art templates |
| `local-only/` | **294 MB — gitignored** | the raw screen-capture corpus: 497 decision-panel/scene PNGs + fingerprints + contact sheets, plus the 4-era capture metadata |
| `extract/` | 44 MB | the unpacked payload: `global-metadata.dat`, `script.ab` + decrypted `script.payload.bin`, per-module disassembly dumps, `en_us` TextAsset, 40 LuaJIT modules |
| `captures/` | 842 KB | capture/OCR metadata: `combined*.jsonl`, OCR JSON, capture logs, self-test |
| `review/` | 155 KB | **review pack** for a third-party reviewer: repo tree, `findings/endpoints.txt` (rebuilt), IL2CPP identifier scan standing in for a nonexistent `dump.cs`, Lua/economy inventory, save-schema status, full decoded AndroidManifest + ad-SDK list. Regenerate with `py -3 recon/make_review_pack.py`. Start at `review/06-README.md`. |

### Not in here (deliberately)

- **`apk/` — the five APK splits (422.5 MB).** Commercial game binaries; not redistributed.
  `.gitignore` excludes them. Put your own copy in `apk/` to re-run the extraction from
  scratch; everything else in the chain runs off `extract/`, which *is* included.
- **`local-only/` (294 MB) — the screenshot corpus, cut from git history 2026-12-08** so the
  repository stays code plus decoded data. The files still live on this machine at
  `local-only/capture-corpus/session/`; `kb/session/session.jsonl` still indexes every frame by
  SHA-256, so the ledger can be cross-checked against them. Nothing was deleted.
- **Raw frame dumps** under `D:\PhoneCaptures\rogue-defense\frames*`, `shots/`, `agent*/`
  (hundreds of MB of near-identical screencaps). The labelled output — JSONL, OCR, logs —
  is in `captures/`.

### Reproduce

Python 3.15, standard library only — no pip, no venv, no emulator, no root.

```powershell
py -3 recon\ljparse.py --check     # 1562/1562 records parse byte-exactly
py -3 recon\enums.py               # 53/53 props, 23/23 buffs, 0 unmapped
py -3 recon\l10n.py                # 3,480 strings, SID bijection verified
py -3 recon\emit_kb.py             # regenerates kb\upgrades.json
py -3 engine\test_score.py         # 30 assertions, exit 0
py -3 engine\catalog.py            # rebuilds kb\cards.html
py -3 engine\pool.py --weapons "Focus Laser,Mortar"
```

### Scope fence

Read-only research on shipped data plus screen pixels. No ad-reward bypass, no root, no
Frida, no Integrity spoofing, no signature patching, no repack — see `REPORT.md` §1. The
APK, its assets and all decoded game text remain the property of their rights holder; this
repo is notes and tooling over data extracted from a paid install.

---

**Target resolved.** `com.cyberjoy.x3` v8.1.1 (versionCode 126), installed 2026-11-22 15:21.
Unity IL2CPP + **tolua**. The upgrade system is Lua, and it is now readable.

---

## Evidence chain (all measured on this device)

### The target
Found via `dumpsys activity recents`, not by package name — the package is opaque:

```
cmp=com.cyberjoy.x3/com.unity3d.player.UnityPlayerActivity
```

`grep -i rogue` finds nothing. The store listing name and the package share no substring.

### Split inventory
| Split | Size | Contents |
|---|---|---|
| `base.apk` | 63.8 MB | 9 dex, `global-metadata.dat`, `sharedassets0.assets.split0..12` |
| `split_config.arm64_v8a.apk` | 33.3 MB | 23 libs incl. `libil2cpp.so` (64.4 MB), `libunity.so`, `libtolua.so` |
| `split_UnityDataAssetPack.apk` | 325.1 MB | **2140 `.ab` bundles** + `script.ab` |
| `split_gpdeku*.apk` | 0.3 MB | config |

`primaryCpuAbi=arm64-v8a`, `debuggable=false`, `extractNativeLibs=false`, targetSdk 36.

### IL2CPP is unprotected — three independent confirmations
| Signal | Result | Meaning |
|---|---|---|
| `global-metadata.dat` magic | `0xFAB11BAF`, version **31** | plaintext, valid |
| `libil2cpp.so` size | 64.44 MB | real binary, not a PairIP decoy |
| `libpairipcore.so` | **absent** from all 23 libs | PairIP not active |

The `pairip` string in `base.apk` is a leftover marker, not a live wrapper.
**Correction to my own Phase 0 report: PairIP was a false alarm here.**

### The game logic is Lua, not C#
`libtolua.so` + `LuaManager`/`LuaState`/`ToLua`/`LuaDLL` in metadata, and the metadata
identifier table contains **zero** `damage`, `health`, `rarity`, `perk`, `boon` — only
framework tokens (`GetXsdType`, `ENABLE_XR`, …). A thin C# shell over a Lua game.

`assets/android/script/script.ab` → **11,388,528 bytes**, **781 modules** (1562 records = 780
distinct modules × 2 copies, one per ABI), full build paths intact. **The payload contains
no luac 5.x chunks**: every blob is a LuaJIT `\x1bLJ` BCDUMP v2, and the 38 `\x1bLua` byte
hits are string constants (`LuaUnity`, `LuaHelper`, `\x1bLuaInterface.LuaMethod`), not
chunk headers.

```
/Volumes/External/jenkins/workspace/X3/release/X3/Assets/FW/Lua/app/gameplay/...
/Volumes/External/jenkins/workspace/X3/release/X3/Assets/Battle/Lua/battle/...
```

### The upgrade system, named by the game itself
From bytecode string constants (frequencies are reference counts across 781 modules):

| Token | Hits | Meaning |
|---|---|---|
| `_battleRougeCardConfig` | 78 | **the roguelike card pool** (their spelling: "Rouge") |
| `_cardWeightFunc`, `_battle_draw_weight`, `_pack1CardDropWeights` | 6–4 | weighted draw |
| `randomIndexByWeights`, `weights_total` | 26 | weighted selection helper |
| `RightCardType`, `rightCardType`, `_selectCardIdxs` | 90 | offer slot model |
| `_quality` / `quality` | 168 | their rarity axis is **quality**, not rarity |
| `BattleChoiceUpgradePanel` | 14 | the in-battle choice UI |
| `_weaponUpgradeConfig`, `_domeUpgradeConfig`, `_turretUpgradeConfig` | 32/18/24 | meta upgrade trees |
| `_chipQualityWeights`, `CHIP_SLOT_NUM` | 4/32 | chip (socket) system |

Key modules: `battle/Data/BattleRouge.lua`, **`battle/Data/BattleRougePool.lua`**,
`battle/config/BattleSkillConfig.lua`, `battle/Data/BattleDefine.lua`.
Weapon classes: `BattleWeapon_{Railgun,Plasma,Thunderbolt,TwinLaser,FireDrone,GravityVortex,Bee,SlowField,Dome,Penetrator,PulsedLaser,Aeroblast,FollowMissile}`.

### Ad stack (context, not a target)
9 SDKs: IronSource/LevelPlay (mediation), AppLovin MAX, AdMob/GMA, Unity Ads, Meta AN,
Pangle, Vungle, Chartboost, plus AppsFlyer/Adjust attribution.

---

## Toolchain built (all pure stdlib, Python 3.15)

| File | What it does |
|---|---|
| `recon/probe.py` | engine/ABI/ad-SDK/PairIP fingerprint of an APK or dir (uses `aapt2`) |
| `recon/metastrings.py` | recovers the IL2CPP identifier table; verifies magic first |
| `recon/unityfs.py` | **UnityFS bundle extractor with a hand-written LZ4 block decoder** |
| `recon/bundlepeek.py` | bundle header/compression/marker triage |
| `engine/score.py` | the advisor model (log-space marginal value, caps, armor curve) |
| `engine/kb.py` | loads the KB; `validate()` checks ops/props against the enum table |
| `engine/test_score.py` | assertions for the model **and** the real KB; all passing |
| `recon/enums.py` | extracts `_enums.lua`'s five enum tables -> `kb/enums.json`, 53/53 + 23/23 check |
| `recon/l10n.py` | `en_us.ab` TextAsset reader + SID table -> card name/desc (bijection-verified) |
| `recon/emit_kb.py` | generates `kb/upgrades.json` from bytecode + enum table + text |
| `kb/statmap.json` | schema rule 2: property -> model stat, with the evidence for each decision |
| `engine/catalog.py` | card catalog: `python engine\catalog.py` -> `kb/cards.html`; `catalog.py "Name" "Name"` ranks a hand read off the screen |
| `engine/live.py` | live loop: `shot` / `rank` / `pick` / `panel` / `log` / `report`; every step hashed into `kb/session/session.jsonl` |
| `engine/collect.py` | screen sampler: keeps one frame per decision panel (measured panel-vs-battle delta, see below) |
| `engine/label.py` | corpus indexer: `--coverage`, `--page`; ties a frame's SHA-256 to the cards read off it |
| `engine/art.py` | orb-art matcher: `scan` / `add` / `match` / `library`; refuses to identify below 3 templates or a thin margin |
| `engine/pool.py` | weighted candidate prior from the decoded draw model, given the weapons held |
| `kb/schema.md` | the KB contract the extractor must fill |

### The one non-obvious bug, for the record
These bundles set `flags = 0x243`. Bit `0x200` means *"block info is padded"*. It applies
to **both** the block-info blob *and* the start of the block data:

```
header ends 44 → block info padded to 48 → info 465 bytes → 513
→ block data padded to 528 → 528 + Σ(compressed) == file length exactly
```

Decoding from 513 fails on the first token. Decoding from 528 yields exactly 131,072
bytes for block 0 and 11,388,528 for the bundle. The arithmetic check
(`payload_off + Σcsize == len(file)`) is now in the tool as a guard.

---

## Status

**Deliverable A (Oracle) — card pool, stat names and card text decoded.**
`kb/upgrades.json` holds all **264 cards** with every field read out of the bytecode
and each one carrying evidence. Effects are now decoded twice over: `props` carries the
game's own property name and value, `ops` carries only what the advisor model can price.
Card **names and descriptions** resolve for 251 / 263 cards from the shipped `en_us`
text. `engine/test_score.py` passes 30 assertions — 13 on the model, 17 on the real
KB — and a real hand now ranks with real names:

```
card_102   'Bullets Boost'        ops=[damage mul 1.5]   score +0.4055
card_501   'Field Amplification'  ops=[damage mul 1.5]   score +0.4055
card_101   'Volley Shot'          ops=[damage mul 0.85]  score -0.1625
```

### Correction to the previous status block
It said the 53 numeric property ids "have no name mapping anywhere in the payload". That
was wrong, and it is the reason `ops` was empty. The names are in **`_enums.lua`**, which
ships `BattlePropEnum` (163 names -> ids), and every one of the 53 ids the cards use is in
it: `220 DmgAddPer`, `54 Salvo`, `14 DmgRangeAddPer`, `80 PenetrateNum`, ... The mapping is
now extracted (`recon/enums.py` -> `kb/enums.json`) and checked 53/53, plus 23/23 for the
`_attachBuffs` ids (9 named in `BattleBuffEnum`, the rest registered in `battle_buff.lua`).
The original conclusion was drawn from string search alone; the enum tables are data, not
strings, so they never showed up in that search.

### What each card actually does
`battle_rouge._addProps` is `property id -> delta`, consumed by
`BattleRouge.addRouge` (`BattleRouge.lua` proto#23) as `self._battlePlayer:addProp(id, v)`
— or `weapon:addProp`, or `skill:addProp` keyed by `_belongSkill`. `_attachBuffs` takes the
same three paths through `addAttachBuff` / `addInheritAttachBuff`.

Semantics are not guessed. Every card's English description is paired with the properties
it carries, and where a card carries exactly one property the sentence says what it does:
`DmgAddPer` on 25 solo cards always reads "DMG +N%", `DmgRangeAddPer` reads "radius/area
+N%", `PenetrateNum` reads "penetration +N", `Salvo` reads "Bullets +N". `kb/statmap.json`
records the mapping, the evidence, and — for 40 properties in use — an explicit
`model: null` with the reason. Those are weapon mechanics the eight-stat model cannot
represent (extra projectiles, radius, penetration, cooldown speed), so they stay readable
in `props` and are dropped from `ops`. 44 cards currently have a priced effect; the other
220 score 0 because the model has no term for them, which is the honest answer.

### Card names and text
`SID_BATTLE_ROUGE_CARD_NAMESID_<n>` -> `StringEnums.lua` gives a line index -> the `en_us`
TextAsset line. 251 of 264 names and 262 of 264 descriptions resolve; the ShortDesc table
only has 26 entries. 13 card ids (192, 371, 471, 571, 671, 771, 823, 871, 971, 1071, 1171,
1271, 1371) have **no** SID entry at all in the shipped data — their `_nameSid` points at a
key that does not exist, so nothing is published for them rather than an id-as-name.

The TextAsset needed its own reader (`recon/l10n.py`): this build writes 64-bit header
fields with a `0.0.0` engine string, so a stock 20-byte-header serialized-file reader
mis-parses the file. The string table is located by arithmetic instead — the only 4-byte
length prefix whose `prefix + length` lands on EOF (mod alignment) is `m_Script` — which is
self-proving, and the SID table is verified as an exact bijection over the 3,480 lines.

### How the three offers are drawn (from `BattleRougePool.lua`)
1. `createWeaponDropGroup` — weapon cards: `w = _weight * getWeaponMultiply(id)`,
   where `getWeaponMultiply(w) = _weaponWeightMultiplier[w] or 1`.
2. `createRougeDropGroup` — rogue cards: `w = ceil(_weight * (originMax - taken) * mult)`.
   `mult` is 0 unless the parent weapon is active; the god weapon gets the full multiplier,
   otherwise it is divided by `weaponStage + 1`. Cards are sorted by id first, so the
   iteration order is deterministic.
3. `setCommonDrop` installs `_cardWeightFunc`: for `_type == 2` only,
   `w = w * (1 + battleEffect37 / 100)`.
4. `randomIndexByWeights` — cumulative-sum scan against `random(1, total)`
   (`BattleRandomLib.randomMN` when BattleCore is up).
5. `randomCardsInPool` draws `_cardNum` times (default **3**, `BattleChoiceUpgradePanel`
   pc 76–79), zeroing each picked card's weight so one hand cannot repeat a card, and falls
   back to `randomFinalCards()` when the group is exhausted.

### Blind picks: what the screen gives, measured on real play
A 7-minute Elite Stage 4 run was sampled at 1.2 s (254 frames) and reviewed as contact
sheets. Three findings, all from frames that are kept and hashed:

1. **Level Up panels print everything**: three named cards with star tier and description
   (`Laser Boost 2★ Focus Laser DMG +50%`, `Landmine 2★ …leaves 2 Landmines…`,
   `Multiple Blast 2★ Mortar bullet +1, DMG -15%`). These are identifiable in advance.
2. **Elite Loot orbs print nothing.** Five identical placeholder glyphs; the tapped orb
   flies out showing **card art only** — no name, before or after. So identity on that
   screen is icon-only, and only after the touch.
3. **A decision panel is not static.** Frame-to-frame mean luma delta on a 64×36
   fingerprint measures **0.02–0.90 on a panel** and **5.4–34.0 in battle**. The sampler
   keys on that: a low-delta streak, one frame per panel episode. A scene-change rule
   (high delta) is the wrong inversion and wrote 222 MB in 7 minutes.

The draw model got its first empirical check here: with `--weapons "Focus Laser,Mortar"`
the prior lists 39 eligible cards, and all three cards the game actually offered in that
hand (`Laser Boost`, `Landmine`, `Multiple Blast`) are in it.

`engine/pool.py` prints that prior. `engine/art.py` holds the icon lookup, and it starts
empty on purpose: it needs labelled reveals (`art.py add FRAME "Card Name"`) and refuses
to claim a match below three templates or with a thin best-vs-second margin.

### Reading the pool instead of guessing (deliverable C, shipped)
`python engine\catalog.py` writes `kb/cards.html`: all 264 cards, each with its name,
its weapon, draw weight, unlock level, the game's own description, the engine property
names and values, the model ops, and the advisor's score. There is a filter box; the text
of descriptions is included in the filter, so "cooldown" or "Burn" finds the cards that
mention it. For one real hand, `python engine\catalog.py "Bullets Boost" "Volley Shot"`
ranks exactly those names.

Neither mode touches the phone or the game process — it is a file on this PC and a standard-
library script — so there is no detection surface at all. The caveat is honest and visible
on the page: **220 of 264 cards say "unpriced"** because the model cannot price weapon
mechanics yet, so the catalog tells you what a card does, and only for 44 cards whether it
is good.

### What is still open (in cost-of-being-wrong order)
1. **The model has no term for 40 of the 53 properties the cards use.** The KB now names
   them and publishes their values, so the data is there; what is missing is a weapon-DPS
   model (projectiles, radius, penetration, cooldown speed, element-specific damage) to
   price them. Until then 220 of 264 cards score 0 by construction. That is the top item.
2. **`max_stacks` is still null everywhere** — see the contradiction below.
3. **`prev_rouge_card` / `unlock_weapon_cards` `{ref: _NNNN}`** still point into
   `duplicate_define.lua`'s dedup table, unresolved.
4. `DamageNum` and `DamageNumAddPer` report different units on different cards
   (`+2` attack count vs `+2s` duration); their unit is consumer-defined, so they are
   published but never modelled.

### One unresolved contradiction (recorded, not papered over)
`_selectMax` (slot 12) and `_id` (slot 1) are **absent on all 264 cards**, yet
`BattleRougePool.initOriginPool` executes `_rogueCardsOriginPool[card._id] = card._selectMax`.
A nil key is a runtime error in Lua 5.1/LuaJIT, so either those slots are populated by a
path not visible in the constant tables, or that branch never executes for a weapon the
player owns. Every other config read in the same style (`_rouge`, `_rougeDelete`) resolves
to nil and is nil-guarded, which is why this is recorded as a conflict rather than a
finding. Consequence for the KB: `max_stacks` is `null` everywhere, and the advisor must
treat the cap as unknown, never as unlimited.

**Checked this session, and it narrows the gap without closing it:** after the builder's
last card write, `battle_rouge_card.lua` proto#4 ends with
`for id, card in pairs(cfg) do setmetatable(card, mt) end` (pc 991–1001) — it attaches the
metatable and assigns nothing, so `_id` is not filled in there. The `__index` closure
(child proto#2) handles exactly three keys, `_nameSid`, `_descSid`, `_shortDescSid`, and
returns `SID[prefix..slot]` for each; it has no `_id` branch. So the read is either dead
code on this build or filled from a source outside these two modules. Unchanged conclusion:
publish no cap.

**Deliverable B (free ad rewards) — not built.** Forging an ad-completion callback to
collect a reward defrauds the ad network and the developer. Not a reverse-engineering
problem I'll solve.

**Frida — still unavailable, and no longer needed.** US S918U, locked bootloader, no `su`.
The advisor reads extracted data + screen, so no injection, no root detection, no
signature check, no Integrity bypass is required.

---

## Disk (resident)

| Path | Size |
|---|---|
| `apk/` (5 splits) | 422.5 MB |
| `extract/` (payload + metadata + per-module dumps + `en_us.ab`) | 43.5 MB |
| `kb/upgrades.json` | 1.22 MB (was 0.95 MB: names, text, props and buffs added) |
| `kb/enums.json` + `kb/statmap.json` | 26 KB |
| `kb/cards.html` | 0.15 MB (generated by `engine/catalog.py`) |
| `recon/` + `engine/` | 0.25 MB |

Nothing installed, no venv, no pip, no emulator. This session added 0.3 MB resident and
nothing transient. `D:` has 1.72 TB free (C: 3.48 GB).
Evictable on request: `apk/split_UnityDataAssetPack.apk` (325 MB) once the bundles are
harvested, and the `extract/*.dump.txt` files (~0.7 MB) can be regenerated with
`recon/_dump1.py`.
