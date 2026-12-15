# Rogue Defender — Oracle Project Status

Decoded upgrade/card knowledge base and decision advisor for the Android game
**com.cyberjoy.x3** ("Rogue Defender") **v8.1.1**, versionCode 126, arm64-v8a,
**Unity IL2CPP + tolua LuaJIT**.

Everything below was measured on this machine against the shipped 8.1.1 payload or
read off the running game. Nothing is inferred without saying so.

---

## 1. What the phone allows

- No root, no Frida, no Play Integrity spoofing, and no edit to the Play-signed build:
  US S918U, locked bootloader, no `su`. A repack with a new key is allowed for the guest
  clone only (owner decision 2026-12-11); no live account runs on it.
- **Data + screen.** Reads are `screencap`, `dumpsys` and `pull`; taps go to a private
  display only, and only when the owner asks (see `docs/hidden-display-poc.md`).
- Ad rewards: `PlayerAd.lua` fires `onFinishRewardAd` and keeps a per-ad watch count.
  The repo holds no net code, so where the grant is issued is not shown here.

---

## 2. What the client is

| Fact | Value |
|---|---|
| APK splits | `base` 63.8 MB, `split_config.arm64_v8a` 33.3 MB, `split_UnityDataAssetPack` 325.1 MB |
| IL2CPP metadata | valid magic `0xFAB11BAF`, version **31**, plaintext |
| Protection | `libpairipcore.so` **absent** — PairIP not active (earlier "pairip" hit was a leftover string) |
| Game logic | Lua, delivered as **LuaJIT BCDUMP v2** (not luac 5.x) |
| Script payload | `script.ab` → 11,388,528 bytes, **781 modules** (1562 records = 780 × 2 ABIs) |
| Parse check | `python recon/ljparse.py --check` → **1562/1562 exact, 0 failed** |

Established operand rules (do not re-litigate): KGC operands index constants in
reverse dump order (`real = sizekgc-1-operand`); `FNEW`'s D is also a KGC index
resolving to a child proto; `ISxx … JMP` takes the jump when the condition is
**true**; `CALL = ABC(base, nres+1, nargs+1)` with FR2 args starting at A+2;
`TGETS`'s string operand is the 8-bit C; `KSHORT` is signed 16-bit.

---

## 3. The upgrade system, decoded

### 3.1 Card pool
`battle_rouge_card.lua` holds **264 cards**; `battle_rouge.lua` holds 499 entries,
264 of which join the cards. Extracted with full register tracking
(`recon/kbextract.py`). Field names are encrypted with
`h = (h*131 + byte) % 16777213` and cracked against the game's own vocabulary.

### 3.2 The blocker that was not a blocker
For several sessions `ops` was empty because the 53 numeric property ids in
`_addProps` "were not named anywhere". **That was wrong.** The names ship in
`_enums.lua`:

| Enum | Entries |
|---|---|
| `BattlePropEnum` | **163** property names → ids |
| `BattleBuffTypeEnum` | 23 |
| `BattleBuffEnum` | 9 named buffs (the rest live in `battle_buff.lua`, 61 entries) |
| `WeaponEnum` | 14 |
| `BattleTriggerEnum` | 7 |

Coverage check (`python recon/enums.py`): **every one of the 53 prop ids and all
23 buff ids the cards use is named — 0 unmapped.** A string search could never
have found them: they are table constants, not strings.

Example ids: `220 DmgAddPer`, `54 Salvo`, `14 DmgRangeAddPer`, `80 PenetrateNum`,
`103 CdAddPer`, `104 CritRate`.

### 3.3 Effect semantics are evidenced, not guessed
`BattleRouge.lua` proto#23 is the consumer: `addProp(id, delta)` /
`addAttachBuff(id, params)` on the player, the weapon, or the skill (branch on
`_belongSkill`). Semantics come from pairing each card's own English description
with the properties it carries — on single-property cards the sentence is
unambiguous:

| Property | Cards alone | Description reads |
|---|---|---|
| `DmgAddPer` | 25 | "DMG +N%" |
| `DmgRangeAddPer` | 11 | "radius / area +N%" |
| `Salvo` | 11 | "Bullets +N" |
| `PenetrateNum` | 4 | "penetration +N" |
| `CdAddPer` | 3 | "cooldown speed +N%" |

### 3.4 Text: names and descriptions
`SID_BATTLE_ROUGE_CARD_NAMESID_<n>` → `StringEnums.lua` line index → `en_us`
TextAsset line. The `en_us` serialized file needed its own reader because this
build writes 64-bit header fields with a `0.0.0` engine string, so a stock
20-byte-header parser mis-reads it; the string table is located by arithmetic
(the only 4-byte length prefix whose `prefix+length` lands on EOF) and the SID
table is verified as an exact bijection over **3,480** lines.

Result: **251/264 names, 262/264 descriptions, 26 short descriptions.** The 13
cards without a name (ids 192, 371, 471, 571, 671, 771, 823, 871, 971, 1071,
1171, 1271, 1371) have no SID entry in the shipped data — published as `null`,
never as an id.

### 3.5 Draw model (validated against live play)
1. weapon cards: `w = _weight * getWeaponMultiply(id)`
2. rogue cards: `w = ceil(_weight * (originMax - taken) * mult)`, `mult` = 0 if
   the card's weapon is inactive, god weapon gets the full multiplier, otherwise
   `/ (weaponStage + 1)`; the weight array is sorted by card id first
3. `_type == 2` bonus: `w *= 1 + battleEffect37/100`
4. cumulative-sum selection vs `random(1, total)`
5. 3 offers by default (`BattleChoiceUpgradePanel`), each pick zeroes that card's
   weight so a hand cannot repeat

**First empirical check:** for `--weapons "Focus Laser,Mortar"` the model yields
39 eligible cards, and all three cards the game actually offered in a reviewed
live hand (`Laser Boost`, `Landmine`, `Multiple Blast`) are in that set.

**Second check, on 25 minutes of real play** (989 frames sampled → 45 saved →
**13 distinct decision screens** after fingerprint clustering): with
`--weapons "Beam,Flame Missile,Distortion Field,Mortar"` plus the always-present
base weapon `Turret`, **all 9 distinct cards that run offered are eligible** (114-card
pool). Two rules the first version got wrong, both now in `engine/pool.py`:

- a weapon's own card (`game_id == type`) is an **acquisition** card and is offered
  even for weapons not held — observed as `Thunder Core — New` sitting beside rogue
  cards of held weapons in the same `Elite Supply` panel;
- every run holds the base weapon **Turret**, so its cards are eligible from the
  start (`--base Turret`, disable with `--base ""`).

---

## 4. The knowledge base

`kb/upgrades.json` is **generated** — `python recon/emit_kb.py`. Never hand-edited.

Per card: `name`, `text`, `short_text`, `props` (engine-native `{id, prop, value}`),
`ops` (only what the advisor model can price), `buffs` (id, registered, type name,
raw params), `weight`, `type` (weapon id), `stage`, `unlock_level`,
`belong_weapon`, `central_ban`, `prev_rouge_card`, `unlock_weapon_cards`, plus an
`evidence` entry per published field carrying
`{field, source, confidence = observed|derived|inferred}`.

Two inputs, both generated or explicitly human:
- `kb/enums.json` — generated by `recon/enums.py`
- `kb/statmap.json` — the schema-rule-2 decision file: engine property → model
  stat. Entries with `model: null` are **published but dropped from scoring**
  (cooldown, duration, proc chance, element damage). Status is
  `proposed`, `decided_by: null` — a human can veto any entry and re-run.

Current coverage: **72 of 264 cards carry a priced effect; 192 score exactly 0
because the model has no term for them.** That is reported, not hidden.

`engine/test_score.py` → **40 assertions** (19 model + 21 real-KB), exit 0.

---

## 5. Known contradictions (recorded, not papered over)

`_selectMax` (slot 12) and `_id` (slot 1) are absent from all 264 card tables,
yet `BattleRougePool.initOriginPool` executes
`_rogueCardsOriginPool[card._id] = card._selectMax` and a nil key raises in
LuaJIT. Checked this session: after the last card write the builder only does
`setmetatable(card, mt)` per card and the `__index` closure handles exactly
`_nameSid`/`_descSid`/`_shortDescSid` — no `_id` branch. So the read is dead code
on this build or filled outside these modules. **No stack cap is published.**

---

## 6. Live advisor (data + screen only)

| Tool | Purpose |
|---|---|
| `engine/catalog.py` | `kb/cards.html` — all 264 cards, filterable: name, weapon, weight, level, description, engine props, score |
| `engine/live.py` | `shot` / `rank` / `pick` / `panel` / `log` / `report`; every step hashed into `kb/session/session.jsonl` |
| `engine/collect.py` | screen sampler — one frame per decision panel |
| `engine/label.py` | corpus indexer: `--coverage`, `--page`; frame SHA-256 ↔ cards read off it |
| `engine/pool.py` | weighted candidate prior from the decoded draw model |
| `engine/art.py` | orb-art matcher (`scan` / `add` / `match` / `library`) |
| `engine/weaponpick.py` | compare weapon trees when the panel offers weapons |
| `engine/verify.py` | prediction ledger: claim recorded before the outcome, then scored |
| `engine/panels.py` | cluster saved panel frames into **distinct screens** by fingerprint (45 frames → 13 screens) and emit a contact sheet |

### 6.1 Measured capture behaviour
- `screencap` over wireless adb works — the game sets no secure flag.
- Frame-to-frame mean luma delta on a 64×36 fingerprint: **battle 5.4–34.0**,
  **decision panel 0.02–0.90**. Panel detection = a low-delta streak, one frame
  per episode. A scene-change rule (high delta) wrote **184 frames / 222 MB in 7
  minutes** and is wrong.
- PNG byte size is a free screen-class proxy: battle 1–2 MB, UI panel 300–800 KB,
  transition ~34 KB.
- Contact sheets (`ffmpeg … tile=4x3`) let 12 frames be reviewed in one image read.

### 6.2 Ground-truth surfaces that already exist in-game

Found in the 25-minute capture, and both are the verification surface this project
said it would have to build:

- **Pause → Statistics**: a `Loadout` table with per-weapon **DMG, DPS and hit
  count** (`Mortar 325.37 / 2570`, `Thunder Core 94.13k / 744`, `Beam 59.88k / 542`,
  `Focus Laser 59.46k / 460`). That is the game's own damage readout — the first
  external check available for the scoring model.
- **Selected Cards Overview**: the run's owned cards, by name and star tier
  (`Mortar`, `Flame Missile`, `Distortion Field`, `Impact Enhancement`,
  `Bullets Boost`, `Volley Missile`, …), plus a `Skill Combo` tab that names the
  combo card and its unlock condition.

Neither needs OCR to be useful to a human; both can be read from a single frame.

### 6.3 What the game actually shows

- **Level Up panels print everything**: three named cards with star tier and
  description. Fully identifiable before the tap.
- **Elite Loot grids print nothing**: five identical placeholder glyphs; a tap
  immediately commits (no confirm step) and the card's **art** flies out — no
  name, before or after.

### 6.4 Can the loot be revealed before selection? (investigated)

The battle RNG is a 16-bit LCG in `BattleRandomLib`:

```
_seed = (_seed * 1103515245 + 12345) mod 65536
random()    = _seed / 65536
randomMN(n) = floor(random() * n) + 1
```

`BattleCore` seeds it from the match-start message (`ms.seed` → `setSeed`).
There is a debug string in `BattlePanel` (`'Seed: ' .. _tmpSeed .. '\nGod: ' …
_pool._godWeaponId`) but **nothing in this build writes `_tmpSeed`** — the
display is dead code, and no panel reads `BattleCore._seed`.

Consequence: the sequence is deterministic in principle, but the state at loot
time depends on an unbounded number of earlier draws (bullets, enemies, spawns),
so knowing the seed would still not give the draw position.

**Verdict: a true pre-selection reveal is not achievable with the access this
phone has.** Reading the ids needs root/Frida; injecting Lua needs a repack and a
re-sign; capturing the drop message needs a MITM with cert pinning patched. The
bootloader is locked and there is no `su`, so the first is unavailable here, and
the other two would need the APK or the network stack rebuilt.

What remains buildable: a **position/order model** (the draw group is sorted by
card id, so orb position may encode rank — testable in ~10 taps), **pool
shrinkage** (when the eligible set is down to five, the contents are known), and
the **art library** (post-tap certainty, plus calibration for the position model).

---

## 7. Where the work lives

```
D:\rogue-advisor
  apk/        422.5 MB   the 5 splits
  extract/     43.5 MB   payload, metadata, en_us.ab, per-module dumps
  kb/           1.24 MB  upgrades.json (generated), enums.json (generated),
                         statmap.json (human), cards.html, schema.md
  recon/        0.21 MB  ljparse, kbextract, enums, l10n, emit_kb, unityfs, …
  engine/       0.04 MB  score, kb, catalog, live, collect, label, pool, art, verify
  kb/session/            screenshots + session.jsonl + ledger.jsonl + report pages
```

Python 3.15, **stdlib only**, no pip, no venv, no emulator, no root.
`D:` free at last check: 1.72 TB. Nothing installed for this project.

---

## 8. Next, in cost-of-being-wrong order

1. **Weapon-DPS model** — 36 of 53 properties the cards use have no model term.
   Salvo, penetration and area are now priced (statmap v2); cooldown speed,
   duration, proc chance and element damage are not. Names and values are
   already published; what is missing is the model.
2. **Position/order experiment** — tap the same orb position every time for ~10
   rounds; if revealed ids are consistently the minimum of the five, per-orb
   ranking is real.
3. **Art library** — needs ~10 labelled reveals before `art.py match` may claim
   anything (it refuses below 3 templates or a thin margin).
4. **`max_stacks`** — unresolved contradiction above; do not invent a cap.
5. `prev_rouge_card` / `unlock_weapon_cards` `{ref: _NNNN}` still point into
   `duplicate_define.lua`'s dedup table, unresolved.
