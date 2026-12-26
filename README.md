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
| `HANDOFF.md` | 7 KB | old 8.1.1 brief, history only. The current brief is `handoff/NEXT-AGENT-PACKET.md` |
| `docs/REVIEW.md` | 7 KB | self-audit: every claim graded PROVEN / MEASURED / ASSUMED, with the falsifier |
| `docs/ad-rewards-8.2.0-audit-2026-12-19.md` | 19 KB | every 8.2.0 ad-reward path: reward, roll or fixed, limits, watch-count thresholds; desk decode, no live check |
| `docs/chests-keys-income-8.2.0-2026-12-19.md` | 10 KB | chip chest drop tables, first/10th-draw guarantees, chest costs, key sources, free daily income; desk decode |
| `recon/` | 269 KB | extraction toolchain — LuaJIT bytecode parser/disassembler, config decoder, enum + localization extractors, UnityFS/LZ4 reader, KB emitter |
| `engine/` | 108 KB | advisor — scoring model, KB loader, card catalog, draw-model prior, weapon-tree ranking, live loop, panel clustering, art matcher, prediction ledger |
| `mod/flip-all/` | 2800 KB | the flip-all mod — V6.32 loadouts (`loadout.cfg` + `card_ui` Loadouts tab: snapshot of every loadout, owned-chip/skill/ranger pickers, change list per loadout, one Submit = one push, the patch switches to that loadout and applies the changes through the game's own calls, one save, one clear; `loadout.req` / `loadout_state.txt` refresh; `loadout.log` `LD SET`; headless test `test_loadout.py` 78 checks, browser test 65 checks against a fake phone; `card_ui` Role & Shields tab (fifth tab, read-only: 29 Role skill cards + 13 Shield skins from `kb/skills.json`, owned marks from the `loadout_state.txt` snapshot, `GET /api/skills`, `test_server.py` 82 checks); live-tested on a hidden display 2026-12-24: Refresh + one chip order; `card_ui --lan` Wi-Fi mode with a pairing key lets the phone browser use the page, live 2026-12-24: phone Chrome sent a 1,000 Gold order `RES ADD … id=10001 … qty=1000 … ok=1`), V6.31 resource grant (`resgrant.cfg` `add=<id>:<qty>` pairs add currencies and items directly into the bag through the game's own calls, kept below the game's `_checkVal` ceiling (the game flags a balance at or above it); `card_ui` `/api/resources` + `/api/res_deploy`, Resources tab with a quantity box on each of 65 currencies, points, keys, materials and shapers with real 8.2.0 icons, derived order box, one Send = one push, one save, one clear; `resgrant.log` `RES ADD` / `RG READY` / `RG WAIT`; headless test `test_resgrant.py` 62 checks; live on 2026-12-24 on a hidden display: hot reload V6.30→V6.31 `HR OK | gen=1->2 | src=167109B`, `RES ADD | where=emit | id=10001 | key=coin | qty=1000 | before=16767 | after=17767 | delta=1000 | save=ok | cleared=1 | ok=1`, phone cfg cleared), V6.30 chip grant / chip remove (`chipfilter.cfg` `del=` removes chips, `chip=` adds one, both directly in the bag through the game's own calls; `card_ui` `/api/chip_deploy` with `del`, Chips tab **Remove** button + **Order** list (one Send pushes `del=` + `chip=`, then clears), game-look theme with the real 8.2.0 game sprites (chip cells, weapon emblems, shortcut icon), browser test 38 checks against a fake phone; `chipgrant.log` `CHIP DEL` / `CHIP GRANT`; live test removed Ultimate chips 3710012 and 3740025 and added Epic 3440025 "Restore shield HP by 2 for each enemy killed"), V6.29 chip grant (`card_ui` Chips tab `Send to bag` pushes `chipfilter.cfg`; one chip goes directly into the bag; live test Q2 Great chip 3231001 count 1 → 2, save ok), V6.28 card filter (ban set in `cardfilter.cfg`, written by the local `card_ui` HTML deck builder; `Deploy to phone` pushes it live, no restart; default is six weapon types including Beam; live tree field `_belongWeapon`), V6.26 hot reload (push a source, swap it in without a restart), V6.24 battle fast-forward bypass (no SVIP), V6.23 ad skip (no video, normal reward), Elite reveal and monitor, deploy scripts, headless tests and the play loop. Start at its `README.md`; the run book is `docs/return-plan-2026-12-11.md` |
| `kb/upgrades.json` | 1.3 MB | **the decoded knowledge base**: 264 cards, every field evidence-tagged |
| `kb/enums.json`, `kb/statmap.json`, `kb/schema.md` | 36 KB | property/buff enums, the property→model-stat decision file, the KB contract |
| `kb/cards.html` | 148 KB | generated, filterable browser of all 264 cards |
| `kb/chips.json`, `kb/resources.json` | 153 KB | `card_ui` catalogs: chip types / chip items / tiers (133 / 1375 / 552) and 65 currencies and items in 5 groups (from `recon/chipkb.py --emit`, `recon/reskb.py --emit`) |
| `kb/skills.json` | 13 KB | `card_ui` Role & Shields catalog: 29 Role skins + 13 Shield (Dome) skins with skill text, Lv 1–5 values, quality, generation, weapon, base card (from `recon/skillkb.py --emit`) |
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
py -3 engine\test_score.py         # 40 assertions, exit 0
py -3 engine\catalog.py            # rebuilds kb\cards.html
py -3 engine\weaponrank.py         # ranks weapon trees on every priced term
py -3 engine\weaponrank.py --grid  # the same ranking under the guessed constants
py -3 recon\drawconfig.py --emit   # decodes the draw config -> kb\drawconfig.json
py -3 engine\pool.py --weapons "Focus Laser,Mortar"
```

### Technical limits

Research on shipped data plus screen pixels. No root, no Frida, no Play Integrity
spoofing, and no edit to the Play-signed build — the phone is a US S918U with a locked
bootloader and no `su` (see `REPORT.md` §1). A repack with a new key is allowed for the
guest clone only (owner decision 2026-12-11); no live account runs on it. The APK, its assets and all decoded game text remain the
property of their rights holder; this repo is notes and tooling over data extracted from a
paid install.

---

**Target resolved.** `com.cyberjoy.x3` v8.1.1 (versionCode 126), installed 2026-11-22 15:21.
**Newer build checked:** 8.2.0 (versionCode 129) on 2026-12-08 — cards and economy
unchanged, one ad slot added. See `docs/VERSION-8.2.0.md` and `kb/upgrades-8.2.0.json`.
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

### Ad stack in the APK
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
| `engine/agentplay.py` | agent eyes and hands: `doctor` / `shot` (PNG + small preview + scale) / `wait` / `tap` / `swipe` / `key`; `--display N` for a private display (no `--yes-display0`); reuses `live.grab` (display 0) / `screencap -d` (private) and `collect.fingerprint`; refuses display 0 without `--yes-display0`, refuses a preview tap from another display or when the foreground app changed; actions logged, with before/after hashes unless `--fast`; 27 offline checks in `engine/test_agentplay.py` |
| `engine/collect.py` | screen sampler: keeps one frame per decision panel (measured panel-vs-battle delta, see below) |
| `engine/label.py` | corpus indexer: `--coverage`, `--page`; ties a frame's SHA-256 to the cards read off it |
| `engine/art.py` | orb-art matcher: `scan` / `add` / `match` / `library`; refuses to identify below 3 templates or a thin margin |
| `engine/pool.py` | weighted candidate prior from the decoded draw model, given the weapons held |
| `recon/drawconfig.py` | decodes the draw config tables (`_battle_draw_weight`, `_battle_draw_fix_group`, `_battle_rogue_config10001`, the Crisis Zone lucky / unlucky lists) -> `kb/drawconfig.json` |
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
text. `engine/test_score.py` passes 40 assertions — 19 on the model, 21 on the real
KB — and a real hand now ranks with real names:

```
card_121   'Heavy Cruise'       ops=[damage mul 3.0]                 score +1.4831
card_107   'Volley Shot +'     ops=[projectiles +1]                 score +0.9357
card_101   'Volley Shot'       ops=[projectiles +1, damage mul .85] score +0.7163
card_104   'Piercing Bullet'   ops=[penetration +1]                 score +0.2426
card_110   'Explosion Expansion' ops=[area mul 1.5]                score +0.1419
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
records the mapping, the evidence, and — for the 36 properties still in use — an explicit
`model: null` with the reason. Those are weapon mechanics the eleven-stat model cannot
represent (cooldown speed, duration, proc chance, element damage, the per-weapon escape
hatches), so they stay readable in `props` and are dropped from `ops`. 72 cards currently
have a priced effect; the other 192 score 0 because the model has no term for them, which
is the honest answer.

### Weapon terms: projectiles, penetration, area (model v2)
`kb/statmap.json` v2 maps three more of the game's own properties, so the model now has a
weapon-DPS shape instead of damage alone:

| Property | Model stat | Priced as |
|---|---|---|
| `Salvo` 54, `RunningFire` 53 | `projectiles` (add) | one more bullet, missile, drone or field per shot |
| `PenetrateNum` 80 | `penetration` (add) | one more target behind the first, per projectile |
| `DmgRangeAddPer` 14 | `area` (mul) | radius +N%, as crowd coverage |

Single-target dps is `damage × rate × projectiles × crit`. Crowd throughput (`clear()`) is
dps × targets, where targets = (1 + penetration) × radius. Both are log terms, so their
weighted sum splits a card's score exactly — which is what the tree ranking uses.

The card data states no base counts, so every weapon starts at **one projectile, one
target, radius 1.0** (`engine/score.py` `BASE_ASSUMPTION`) and a card is priced as
`(base + N) / base`. Direction is right on any weapon; the size is an upper bound on a
weapon that already fires more than one. Two more limits, both in the map file: a "small"
extra missile (card 309) is priced as a full one, and area is priced linearly in radius
when a real blast covers radius² — the low end, so area cards cannot be overpriced.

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
on the page: **192 of 264 cards say "unpriced"** because the model cannot price those
mechanics yet, so the catalog tells you what a card does, and for 72 cards whether it is
good.

### Ranking whole weapon trees (`engine/weaponrank.py`)
`python engine/weaponrank.py` scores every weapon's card pool as the expected value of
one draw, weighting each card by the game's own `_weight`, and splits that number into
damage, salvo, penetration, area and survivability. A tree is no longer judged on DMG%
alone: Mortar leads on salvo, Phantom Dart on penetration, and Matrix Drone stays last on
7% because only 16% of its draw weight is priceable.

`python engine/weaponrank.py --grid` re-runs it under the three assumptions the data does
not state — base projectile count 2 and 3, area exponent 2, crowd weight 0.15 and 0.60 —
and prints which ranks move. Result: the top three and the bottom three never move; the
middle seven swap by at most three places, so treat 4th to 10th as a band.

### What the game itself favours: the decoded draw config (`recon/drawconfig.py`)
`battle_global.lua` and `global.lua` keep their field names in plaintext, so their tables
decode straight out of the bytecode. `python recon/drawconfig.py --emit` writes
`kb/drawconfig.json`; without `--emit` it prints the draw-relevant tables.

Inside one weapon, chance comes from each card's own `_weight`: 224 cards are weight 1,
2 are weight 2, 38 are weight 3. A weight-3 card is dealt three times as often.

Across weapons, Crisis Zone is not neutral. `PlayerCrisisZone.refreshCircle` picks one
row of the lucky list and one of the unlucky list by circle number
(`index = ((circle - 1) % 7) + 1`), and `BattleRouge` multiplies each weapon's draw
weight by `_crisis_zone_lucky_weapon_weight` = `[3, 3, 0.3, 0.3]`: the lucky pair ×3,
the unlucky pair ×0.3. That is 10× between the two and 3× against a neutral weapon. The
unlucky list is the lucky list shifted one step, so a pair is suppressed for one circle
and then favoured on the next.

| circle | lucky (×3) | suppressed (×0.3) |
|---|---|---|
| 1 | Turret, PulsedLaser | Railgun, SlowField |
| 2 | FollowMissile, GravityVortex | Turret, PulsedLaser |
| 3 | Aeroblast, Thunderbolt | FollowMissile, GravityVortex |
| 4 | BeeColony, Plasma | Aeroblast, Thunderbolt |
| 5 | TwinLaser, Turret | BeeColony, Plasma |
| 6 | Penetrator, FireDrone | TwinLaser, Turret |
| 7 | Railgun, SlowField | Penetrator, FireDrone |

Two asymmetries come out of the table as shipped: **Turret sits in two rows**, so it is
favoured in 2 circles of 7 and suppressed in 2, and **Dome (100) sits in none**, so it is
never favoured and never suppressed. The multiplier also reaches a favoured weapon's own
upgrade cards, divided by its star stage + 1, so it moves whole trees, not only weapon
offers. Normal missions get no such tilt: `setCommonDrop` only raises `_type == 2` cards
by the player's own effect 37.

Still open, and stated as open: `_battle_draw_weight = [7500, 2000, 500]` is the bucket
odds of the `randomFinalCards` fallback, which runs only when a pool is empty;
`_battle_draw_fix_group = [1, 2, 1, 3]` has no reader anywhere in the Lua;
`_battle_rogue_config10001 = [108, 126, 125, 50]` is the stage-card table that can force
a named card into a hand, but its four slots are not decoded; and no offline read says
which circle is live now — that needs the server seed or the date.

The circle length comes from a `345600` s (4-day) constant in the same constructor as the
circle start time. I read that as 4 days, but it is not proven.

### Measured: 56 level-up hands in six battles (2026-12-11)
Six battles on Normal 26, always taking the top card, gave 56 hands and 168 cards. The
weight-3 share is **49%** overall, but it is not one number: hands 1-5 are **28%** and
hands 6-10 are **73%**. Early hands are mostly weight-1 new-weapon cards; once those
weapons are owned, the weight-3 upgrades take over. The earlier 7-of-9 result sampled
late hands only. Every hand, with its panel frame, is in
[`docs/draw-sample-2026-12-11.md`](docs/draw-sample-2026-12-11.md); the joined data is
`kb/draw-sample-2026-12-11.json`.

A later offline pass took the sample apart. Two hard findings: a taken **weight-1 card
never came back** (0 of 23 takes), while a taken **weight-3 card came back 9 times of
30**, so the stack cap is per card and at least 2. And the decoded model **does not
reproduce the curve**: every variant stays nearly flat while the sample runs from
28% to 89%. The cap is not the missing term; a filter or weight modifier we have not
decoded is. What the sample does support is a table of what a hand looks like at each
level, which is usable now; named-card odds are not. Report:
[`docs/cycle-report-2026-12-11.md`](docs/cycle-report-2026-12-11.md).

### What is still open (in cost-of-being-wrong order)
1. **The model has no term for 36 of the 53 properties the cards use.** Three of them are
   now priced (salvo, penetration, area); what remains is cooldown speed, duration, proc
   chance, element-specific damage and the per-weapon escape hatches. 192 of 264 cards
   still score 0 by construction. That is the top item.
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

**Deliverable B (free ad rewards) — client-side ad skip built in the mod (V6.23, 2026-12-20).**
`mod/flip-all/patch_flipall_v5.lua` wraps `Client.tryStartAd` and finishes through
`PlayerAd.onFinishRewardAd`, so a reward-ad tap grants the normal reward with no video
(one `ad_skip.log` line per claim). `PlayerAd.lua` fires `onFinishRewardAd` and keeps a
per-ad watch count. The repo holds no net code, so the grant transport is not shown here.
V6.24 (2026-12-20) adds the in-battle fast-forward bypass: the `openPanel` wrapper catches
the `RightCardPanel` / `Battle` / callback call that the paywalled button makes, keeps the
SVIP shop closed, and calls `BattleCore:pauseBattle(false, true)` (the call the game's
resume callback makes), `dealSpeedUp()` / `revertSpeedUp()` and `updateFaster(on)` instead
(one `speedup.log` line per toggle). A live test on 2026-12-20 (build 8.3.1, no SVIP)
toggled speed on and off with `ok=1`, turned the arrow on and off, and opened no shop.
V6.25 (2026-12-22) adds the card filter: while `BattleRougePool:randomCardsInPool` draws,
the weight of every card of Thunder Core, Phantom Dart, Traction Field, Matrix Drone and
Power Singularity is set to 0 before the pick (weapon card and upgrades; 98 of 264 cards in
the repo 8.2.0 data). Each roll writes one `CF ROLL` line with the hand and `bad=0` to
`cardfilter.log`. V6.27 (2026-12-22) adds Beam (type 2): six weapon trees, 118 of 264 cards.
On the live 8.3.1 build the tree of a card is `_battleRougeCardConfig[id]._belongWeapon`
(`getWeaponIdByRogueId` returns it; live `_type` is a 1..4 tier and `_stage` a 1..3 unlock
step), and the repo 8.2.0 data and the mock use `_type`, kept as a fallback. Live
`CF READY` on 2026-12-22 (hidden display, hot reload): `ban_cards=118 | by_belong=118`
with `belong_hist=1:24,10:19,11:19,12:20,13:19,2:20,3:21,4:21,5:21,6:20,7:19,8:19,9:19,99:3`.
V6.28 (2026-12-22) moves the ban set to `cardfilter.cfg` in app storage, written by the local
`card_ui` HTML deck builder (`mod/flip-all/card_ui/start.sh`, http://127.0.0.1:8765/; `--lan`
adds a pairing-key link for the phone browser on the same Wi-Fi). The
page toggles whole weapon trees or single cards; `Deploy to phone` pushes the file via adb
(size + sha256 checked) and the live patch reads it on the next draw or panel open (`CF CFG`,
`CF READY | where=cfg`) — no restart, no hot reload. Live proof on a hidden display: default
boot `ban_cards=118 | cfg_src=default`; override `trees=4,9,11,12,13 cards=101` gave
`ban_cards=99 | ban_ids=101 | cfg_src=file`; final file-backed default `ban_cards=118 |
by_belong=118 | cfg_src=file`. Details in `mod/flip-all/README.md` ("V6.28 live test").
Headless test: `test_cardfilter.py` (33 checks).
V6.32 (2026-12-24) adds the loadouts tab. A fourth `card_ui` tab (**Loadouts**) shows the
loadouts on the phone in the game's loadout layout: one tab per loadout (current in game
marked, the game's unlock tab shown as a disabled `+`), the 6 gear parts with their gear info and 6 chip slots
each (real chip art, locked slots marked), Role / Core / Dome skill slots (3 each), 2
ranger docks and the loadout name box. **Refresh** pushes `loadout.req` (`token=<hex>`);
the live V6.32 patch writes `loadout_state.txt` (`LD STATE | v=1 | t=.. | where=.. |
token=.. | cur= | unlocked= | max= | parts= | slots= | skillmax= | docks= | name_len= |
bag= | askill= | aranger=`, then `name=`, `gear=`, `chip=`, `skill=`, `ranger=`, `bag=`,
`askill=`, `aranger=` lines and `end=1`), clears `loadout.req` and logs `LD STATE`. Clicking
a chip slot, skill slot or ranger dock opens a picker limited to what the account owns
(chips already embedded with no free copy, skills in another slot of the same type, and
a ranger in the other dock are disabled). Edits are kept per loadout as a change list
(name, chips, skills, rangers); **Submit loadout** posts them to `POST /api/loadout_deploy`,
which validates the order (loadout 1..10, part 1..6 / slot 1..6, skill type role/core/dome
/ slot 1..3, ranger dock 1..2, max 96) and pushes `loadout.cfg` (`token=`, `g=`, optional
`name=`, `ops=`, `chip=part|slot|gid`, `skill=type|slot|id`, `ranger=dock|id`) after the
same `src.lua` sha256 check. On the next game event or panel open the live patch
(`ldRun`, `loadout.log`) checks the whole order against the live tables first (loadout
unlocked: g <= `pr:getGroupNum()` = `#pr._gemSlots`, the next tab is the game's unlock
tab; chip in `D._gemConfig` with the right part, enough owned copies in
`_playerRole._gems` for the final layout, slot valid after the loadout switch and put
back on failure, skill in `ps:getAvailableSkills(type)` with no duplicate id in one
type, ranger owned and not in both docks, name characters / UTF-8 length up to the
game's limit). If any check fails nothing changes and every line logs `ok=0`. Otherwise
it switches to the loadout like the game's loadout tab (`pr:setGemGroup(g)` +
`ps:setSkillsGroup(g)`), applies each change with the game's own calls
(`pr:equipGem(id, slot)`, `pr:unequipGem(part, slot)`, the skill slots through the
game's `ps:removeSkinSkill(stype, slot, id)` + `ps:tryEquipSkinSkill(stype, slot, id)`
(a slot holds a list of ids in the game; this tab sets one skill per slot and replaces
the whole list), the ranger dock table + `ranger.deploy`, `pr:setGroupName(g, name or
nil)`), reads each change back, saves once (`P:saveGameData(true)`), logs one `LD SET`
line per change (`tk=`, `g=`, `kind=`, `at=`, `before=`, `after=`, `save=`, `cleared=`,
`ok=`, `err=` on a fail) and clears `loadout.cfg` to `ops=0`. A game that is not ready
keeps the order (`LD WAIT`, next hook retries). The page polls `GET /api/loadouts` (24
polls, 2 s apart) until the phone cfg is cleared and every expected change has a `LD SET`
line with the order token; a failed line or a missing line gives a warning, not done.
Headless test: `test_loadout.py` (78 checks). Browser test against a fake phone: 65
checks (adds Loadouts tab snapshot, pickers with disabled rows, edits, change box,
Submit push + `loadout.cfg` content, poll done + refresh of the applied loadout, refusal
warning, 390 px width on the Loadouts tab, no console errors). **Live test on 2026-12-24
(hidden display 36, display 0 not touched, hot reload V6.31 → V6.32)**: pushed `src.lua`
+ `reload.flag`, tap Tap to Start on the hidden display → `HR OK | gen=1->2 |
src=207569B`, `hook ready V6.32 src=207569 gen=2`, `hr armed V6.32 gen=2`, `LD READY |
… | where=panel | groups=3 | cur=1 | bag=214 | askill=2 | aranger=0 | name_len=22`;
cold boot of V6.32 on the hidden display; **Refresh** (`POST /api/loadout_refresh
{}`) gave `ok=True token=c3325fae`, `LD STATE | v=1 | t=2026-12-24 16:03:04 |
where=emit | token=c3325fae | cur=1 | unlocked=3 | max=10 | parts=6 | slots=6 |
skillmax=3 | docks=2 | name_len=22 | bag=214 | askill=2 | aranger=0 | ok=1`, `loadout.req`
cleared to `token=`; **one Submit** (`{"g":1,"chips":[{"part":6,"slot":5,"id":3461101}]}`)
ran on the next emit: `LD SET | t=2026-12-24 16:06:20 | where=emit | tk=3325e072 | g=1 |
kind=chip | at=6:5 | before=3461001 | after=3461101 | save=ok | cleared=1 | ok=1`,
`loadout.cfg` cleared to `ops=0`, and a second Refresh showed the new chip in loadout 1
(part 6 slot 5 = 3461101 valid). That first Submit ran on the pre-fix server and got
`ok=False push check failed (size 52/261, …)` although the order had already applied;
the server now accepts a push that the patch already read and cleared during the push
check (only when the phone cfg is the patch's cleared text and `loadout.log` has a
`LD SET` line with the order token; the message says whether it ran ok or was refused),
checked with a fake adb (3 cases) and the 65-check browser test. **Live page test
(2026-12-24, hidden display 38, phone 37.5–37.9 °C: the owner said to go on and not
wait for cool-down)**: cold boot of V6.32 on the hidden display (`hook ready V6.32
src=207569 gen=1`, `LD READY … 17:05:24 where=emit src=file`), the real page
`http://127.0.0.1:8765/` driven in headless Chrome by CDP (clicks on the real buttons;
hidden-display taps only after the new `loadout.req` token was on the phone or the
deploy response had arrived). **Pass A**: Refresh → `ok=true token=8dd1d64c`, `LD STATE
| … | t=2026-12-24 17:20:35 | where=emit | token=8dd1d64c … ok=1`; picker row `#3461101`
enabled, change box `Battery slot 5: #3461001 … → #3461101 … | chip=6|5|3461101`,
Submit → deploy `{"status":200,"ok":true,"token":"d10dc043", … "phone_ops":0}` (the
fixed server's already-read path, message "The V6.32 patch already read the loadout 1
order (261 bytes: 1 chip) …"), page status `Loadout 1 done on the phone (1 chip): LD
SET | t=2026-12-24 17:21:19 | where=emit | tk=d10dc043 | g=1 | kind=chip | at=6:5 |
before=3461001 | after=3461101 | save=ok | cleared=1 | ok=1`, page then showed
`LD STATE … 17:21:47 | token=afd6cb02` and chip 3461101 in slot 6:5 (`GET
/api/loadouts` chip 3461101, `phone_ops=0`). **Pass B**: Refresh → `ok=true
token=a86d2f8d` (`17:26:38`), picker row `#3461001` (`owned 1 · also in Loadout 2`),
change box `chip=6|5|3461001`, Submit → deploy `{"status":200,"ok":true,"token":
"673bf3ea", … "phone_ops":0}`, page status `Loadout 1 done on the phone (1 chip): LD
SET | t=2026-12-24 17:27:32 | where=emit | tk=673bf3ea | g=1 | kind=chip | at=6:5 |
before=3461101 | after=3461001 | save=ok | cleared=1 | ok=1`, phone `loadout.cfg` =
`# loadout.cfg - cleared by patch V6.32 (done)` / `ops=0`, `loadout.req` = `token=`,
`LD STATE … 17:28:22 | token=77ebce39`, `GET /api/loadouts`: state 17:28:22 token
77ebce39, loadout 1 part 6 slot 5 = 3461001, `phone_ops=0`. Two earlier page attempts: the 17:07 one timed out at the Refresh stage (its Refresh
tap landed before `loadout.req` was pushed; an emit still answered `token=583b88b1 |
ok=1`), and the 17:12–17:13 one did apply a Submit (`LD SET … tk=010b2e41 …` at
17:13:20, cfg cleared, state 17:13:44 token=539d006f) but its 25 s deploy wait missed the
deploy JSON (wireless adb here: deploy answers took 49–63 s, `GET /api/loadouts` 9.3 s);
the run script waits 40–120 s now. After the run the game and scrcpy were stopped; the
phone read 42.6 °C after `dumpsys battery reset` (it was charging). Not done on the phone: skill / ranger / name orders
from the page (headless patch test + 65-check fake-phone browser test only); the page
ran in headless Chrome, not in a visible window. The rules
for unlocked loadouts, the diamond slot and skill slot lists come from the 8.2.0 decode
(`PlayerRole` proto #39/#65, `PlayerSkin` proto #11..#13, `LoadoutPanel` proto #15);
`deploy_v68.sh` pins are updated to 207,569 B, sha `af71fff7…`, but the script was not
run for V6.32. Details in `mod/flip-all/README.md` ("V6.32 loadouts").
The `card_ui` server also has a LAN mode (`--lan`): it binds `0.0.0.0:8765`, prints a
pairing link with a 32-hex key (`card_ui/lan_key.txt`, gitignored), and accepts other
devices only with that key (HttpOnly cookie, `SameSite=Lax`, or `X-Card-Key`), a private
client IP and a known Host header (checked for loopback too; the key is redacted in the
request log); 33/33 access checks pass. **Live phone-browser test
(2026-12-24, private scrcpy display 40, display 0 not touched)**: phone `curl` through
`http://192.168.1.83:8765/` (phone 192.168.1.33) got 302 from the pairing link and 200 for
the page; Chrome on the phone needed Android 17's `ACCESS_LOCAL_NETWORK` permission and the
cookie had to be `SameSite=Lax`; the page loaded and sent **1,000 Gold** from the Resources
tab (`POST /api/res_deploy` 200 from 192.168.1.33); the running V6.32 game applied it:
`RES ADD | t=2026-12-24 21:24:54 | where=emit | id=10001 | key=coin | qty=1000 |
before=40711 | after=41711 | delta=1000 | save=ok | cleared=1 | ok=1`, phone cfg cleared.
Details in `card_ui/README.md` ("Phone browser on Wi-Fi").
**2026-12-25 `card_ui` server fixes** (no payload change; V6.32 `src.lua` is still
207,569 B, sha `af71fff7…`): `cardfilter.cfg` and `chipfilter.cfg` are untracked local
state (gitignored; the files stay on disk); a resource, chip or loadout order is refused
(502) while the phone cfg holds a pending order, or when the cfg text is bad or the adb
read fails (a cleared cfg or a missing file passes); `write_cfg` is atomic; the handler
socket timeout is 30 s (idle socket closed after 30.0 s); GETs cache phone status for
1.5 s and run adb outside the global lock (one phone order or refresh at a time), with a
fresh phone read after every deploy; the page adds fetch timeouts (20 s / 60 s) and
refreshes the current tab's phone status (and wakes order polls) on `visibilitychange` /
`pageshow`. Checks: `test_server.py` 55/55 PASS (fake phone, committed), inline script
`node --check` ok, LAN gate 33/33 PASS; live read-only GETs on 8765: 4 parallel cold
GETs 2.17 s wall (was 8.5–10.5 s), repeat inside the TTL 0.59 s wall. **Live
phone-browser check (2026-12-25, hidden display 42, display 0 not touched)**: on the real
phone Chrome tab (DevTools socket, real touch events), the phone line refreshed by itself
when Chrome came back to the screen (`GET /api/resources` at +446 ms, no reload; with a
real change while hidden the line went `#10001 ×1 (order pending)` then `add= (no
pending order)`), **1,000 Gold** sent from the page (`POST /api/res_deploy` 200, 209 B
cfg) ran on the phone (`RES ADD | t=2026-12-25 14:16:36 | … qty=1000 | before=43517 |
after=44517 | save=ok | cleared=1 | ok=1`), and a **second Send at once** was refused
with 502 (`a resource order is already pending on the phone (1 item in
resgrant.cfg)…`) while the first was pending; cleanup put the phone back (cfg cleared,
Chrome/game/scrcpy stopped, display 0 not touched). Details in `card_ui/README.md`
("Server reliability fixes (2026-12-25)").
2026-12-26 adds the `card_ui` **Role & Shields** tab (fifth tab; read-only, no payload or
phone order): **Role Cards** (29 Role skins, 26 with a skill card) and **Shields** (13
Dome skins, 11 with a skill) from `kb/skills.json` (`recon/skillkb.py --emit`, 8.2.0
`skin_role.lua` / `skin_dome.lua` / `duplicate_define.lua` + en_us text), with quality,
generation, weapon, base card, shield bonus, skill text with the Lv 1–5 value range and
a `Skill values (Lv 1–5)` line. **Owned** marks come from the `askill=` lines of the
loadout snapshot (`GET /api/skills`, same snapshot as the Loadouts tab); **Refresh**
reuses `POST /api/loadout_refresh` and reloads. `test_server.py` 82/82 PASS (27 new
checks); `recon/skillkb.py --emit` rewrites the same `kb/skills.json` (13,376 B, no diff);
headless Chrome check against a fake phone: 25/25 PASS (42 sprites, owned
marks, link text kept, search, 390 px width, no console errors). No phone run and no live server run;
Refresh was not clicked in the browser test. Details in `card_ui/README.md`
("Role & Shields tab").
V6.31 (2026-12-24) adds the resource grant. A third `card_ui` tab (**Resources**) lists 65
currencies and items from `kb/resources.json` (made by `recon/reskb.py --emit`; 5 groups:
Currencies, Points & extras, Basic bag, Event bag, Shapers; 65 real 8.2.0 icons
`game_art/res_<id>.png`). Each row has a quantity box; the page builds the order from
the typed quantities and **Send order** posts `{"add":[{"id":10001,"qty":50000},…]}` to
`POST /api/res_deploy`, which checks the order (max 32 items, catalog ids, no duplicate,
quantity 1..largest add), pushes `resgrant.cfg` (`add=<id>:<qty>[,<id>:<qty>…]`) to app
storage with size + sha256 checks and returns the item summary. After a good Send the
page clears the order and polls `GET /api/resources` (24 polls, 2 s apart) until the
phone cfg is `add=` and a new `RES ADD` line for the order is in `resgrant.log`. The
live V6.31 patch (`RG READY` once per chunk: `item_cfg=`, `src=`, `ops=`, `add=`; hot
reload, or `deploy_v68.sh` pinned to 167,109 B, sha `9e1a7282…`, CRLF) checks every id
against the live `D._itemConfig` (real `_props` currency/resource item, `_type == 1` or
11001 Turret Amplifier; 10004 exp and 10040 lottery ticket refused) and refuses a total
at or above `_checkVal` (Gold 500,000; Diamond 50,000; Stamina 5,000; Chest Key 998;
shapers 5; the game flags a balance at or above that limit when it uploads), because
`Player:checkCouldUploadData` flags `val >= _checkVal`. All items are checked before any
add (all or nothing on the checks; an error in a game call mid-order keeps the items
added before it and the page shows a warning, not done). It then adds each item with
`P._playerAsset:increaseAssetNum(id, qty, D.LogWay.claim_mail)`, reads the count back
with `getAssetNum` (delta must equal qty), saves once with `P:saveGameData(true)`, logs
one `RES ADD` line per item (`where=`, `id=`, `key=`, `qty=`, `before=`, `after=`,
`delta=`, `save=`, `cleared=`, `ok=`, `err=` on a fail) and writes the phone cfg to
`# resgrant.cfg - cleared by patch V6.31 (…)` / `add=`. A game that is not ready keeps
the order (`RG WAIT`, next hook retries). No chest, key or draw is used. Headless test:
`test_resgrant.py` (62 checks). Browser test against a fake phone: 38 checks (adds
Resources tab rows, icons, limits, clamp, order box, search, one push with
`add=10001:50000,10002:500`, cleared page, poll done, poll warnings for a partial
failure and for a refused order, 390 px width on the Resources tab, no console errors). **Live on 2026-12-24 (hidden display)**: hot reload from V6.30 gave
`HR OK | gen=1->2 | src=167109B`; `POST /api/res_deploy {"add":[{"id":10001,"qty":1000}]}`
gave `RES ADD | where=emit | id=10001 | key=coin | qty=1000 | before=16767 | after=17767 |
delta=1000 | save=ok | cleared=1 | ok=1` and the phone cfg cleared to `add=`; details in
`mod/flip-all/README.md` ("V6.31 live test").
V6.30 (2026-12-23) adds chip removal to the direct-to-bag order. `chipfilter.cfg` takes an
optional one-shot `del=<id>[,<id>…]` key next to `chip=<id>`: the patch checks every id is a
live gem (any bad id refuses the whole order, no chip touched), removes one chip of each id
in order (`P._playerAsset:decreaseAssetNum(id, 1, D.LogWay.chip_merge)` →
`increaseAssetNum(id, -1)` → `PlayerRole:changeGemNum(id, -1)`), logs one `CHIP DEL` line per
chip, then adds the `chip=` chip (`CHIP GRANT` line); one `P:saveGameData(true)` and one cfg
clear (`chip=0`) cover the order. `CG READY` has a new `del=` field, and `card_ui`
`POST /api/chip_deploy` accepts `"del": [chip ids]`. Live on 2026-12-23 (hidden display,
cold boot with the V6.30 craft): `CG READY | where=emit | gem_cfg=1375 | src=file | chip=0 |
live_chip=0 | del=-`; `{"chip":3440025,"del":[3710012,3740025]}` → `CHIP DEL … chip=3710012 |
q=7 | slot=1 | eff=12 | before=1 | after=0 | delta=-1 | dirty=1 | save=ok | cleared=1 | ok=1`,
`CHIP DEL … chip=3740025 | q=7 | slot=4 | eff=25 | before=1 | after=0 | delta=-1 … ok=1`,
`CHIP GRANT … chip=3440025 | q=4 | slot=4 | eff=25 | before=0 | after=1 | delta=1 | dirty=1 |
save=ok | cleared=1 | ok=1`, phone cfg `chip=0`; the bag then shows Controller chip · Epic ·
Restore shield HP by 2 for each enemy killed (NEW) and no Ultimate (Q7) chip. The game's
guide tip "Congrats! You've got a Epic Chip!" also showed for the Epic chip (the guide does
not tell Ultimate from Epic). Payload 154,106 B, sha `b5f95f9d…`, craft 93,464 B sha
`971dbe87…` (the live order ran on the 153,751 B build, sha `b8fea6ea…`, craft 93,164 B sha
`349ace82…`; the audit fix only changes the resent-order check and the file header). Details
in `mod/flip-all/README.md` ("V6.30 live test"). Headless test: `test_chipgrant.py` (48 checks).
V6.30 UI (2026-12-24): the `card_ui` Chips tab adds a **Remove** button on every slot
option (puts one chip of that item in the order list, up to 16), an **Order** box (remove
rows in order, then the picked chip as the add row, each with a `×` button), one **Send
order** / **Send to bag** button for the whole order (`POST /api/chip_deploy` with `chip`
and `del`), the server clears the local pick to `chip=0` and the page clears the list after a good
Send, and a poll of `GET /api/chips` (24 polls, 2 s apart) that shows `Order done in the
bag (...)` only when the phone cfg is cleared and a new `CHIP GRANT` / `CHIP DEL` line
matches the order. A remove-only order is allowed. The page now
uses the game look: `card_ui/game_theme.css`, `game_card_art.css`, `game_chip_art.js`,
`game_card_art.js` and `game_fx.js`, served by `server.py` (loopback only unless `--lan` is used).
Game art (2026-12-24): the icons and colors are now the real game sprites from the
Rogue Defender 8.2.0 APK (`card_ui/game_art/`, 99 PNGs: `weapon_0..13` = `weapon_icon_*_s`
from `weapon.ab`, `chip_1..7` = `item_chip_*`, `chip_frame_1..7` = `item_bg_*`, `slot_1..6`
= `item_equip_icon_*`, and 65 `res_<id>` = `item_<id>` resource icons (Gold, Diamond,
shapers, keys, materials) from `item.ab`; served at `/game_art/<name>.png`), a chip cell is
the game `ItemWidget` build (quality frame + chip art + slot badge), a card is its
weapon emblem, and the page palette is from `ColorDefine.lua` (cyan `#5af0ff`, navy
`#0d1e2e`, green outline button `#96ffc8`, game quality colors). The shortcut icon
`card_ui.ico` is the real Q7 chip cell. Headless browser test: 38 checks (adds sprite
load, art API and `/game_art/` route checks:
order list, Remove button, one push with `del=` then `chip=`, clear after Send, poll done
for add and remove-only orders, 390 px width, no console errors); no live-phone run of the
new page was done.
V6.29 (2026-12-23) adds the direct-to-bag chip grant. The `card_ui` Chips tab picks one exact
chip item and `Send to bag` pushes `chipfilter.cfg` (`chip=<id>`) to the phone (size + sha256
checked; the phone `src.lua` must be the V6.29 payload). The live patch reads the file on the
next `SimpleEvent.emit` or `openPanel` hook (`CG READY` once per chunk: `gem_cfg=`, `src=`,
`chip=`, `live_chip=`), checks the id is a live gem (`3000001..3999999`, `D.isGem`, an entry in
`D._gemConfig`), grants exactly one chip through the game's own calls
(`P._playerAsset:increaseAssetNum(id, 1, D.LogWay.chip_merge)` → `PlayerRole:changeGemNum`),
saves with `P:saveGameData(true)`, writes one `CHIP GRANT` line to `chipgrant.log`, and
rewrites the phone cfg to `chip=0`. Every terminal failure logs `ok=0` and also clears the
cfg (one order = one attempt); a game that is not ready yet keeps the order and retries
(`CG WAIT`). No chest, key or diamond is used and the chest panel does not open. Live on
2026-12-23 (hidden display, hot reload from V6.28): `HR OK | gen=1->2 | src=148629B`; Send to
bag chip 3231001 (Q2 Great "Lightning Bomb DMG +14%", Processor) → `CHIP GRANT | where=emit |
chip=3231001 | q=2 | slot=3 | eff=1001 | before=1 | after=2 | delta=1 | dirty=1 | save=ok |
cleared=1 | ok=1`, phone cfg `chip=0`; after a cold restart the game's chip bag shows the chip
`Owned: 2`. The final payload (149,858 B, sha `8ed93593…`, after the audit fix) was hot
reloaded on the phone again (`HR OK | gen=1->2 | src=149858B`, `CG READY | gem_cfg=1375`,
`card_ui` `src_ok=true`). Payload 149,858 B, sha `8ed93593…`. Details in
`mod/flip-all/README.md` ("V6.29 live test"). Headless test: `test_chipgrant.py` (29 checks).
V6.26 (2026-12-22) adds the in-game hot reload: `hot_reload.sh` pushes a new source to
`src.lua`, verifies size and sha256, writes `reload.flag`, and the running patch swaps
itself for the new source at its next hook call (`hotreload.log`: `HR START`, `HR OK`
`gen=a->b`, `HR ERR`, `HR ROLLBACK`). Generation gates make old wrapper layers
pass-throughs; a bad source is rolled back and the old craft is restored. One
`deploy_v68.sh` installs V6.26 (V6.25 has no watcher); after that a source change needs no
two-boot deploy. Deployed on 2026-12-22 (craft 80,536 B, sha `e91f0c19…`). A live test on
a hidden display pushed a V6.27-marked source; one tap on "Tap to Start" gave
`HR OK | gen=1->2` and `hook ready V6.27 src=133420 gen=2`. Pushing the real V6.26 back
gave `HR OK | gen=2->3` and `hook ready V6.26 src=133420 gen=3` with no extra input.
Details in `mod/flip-all/README.md` ("V6.26 live test"). Headless test: `test_hotreload.py`
(34 checks).
See `mod/flip-all/README.md`.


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
