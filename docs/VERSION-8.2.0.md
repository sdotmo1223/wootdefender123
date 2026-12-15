# 8.2.0 (versionCode 129) — rebuild and diff

Rebuilt from the build installed on the phone on 2026-12-08. The committed
`extract/` is still the 8.1.1 (126) payload; this page records what the newer
build changed, and what I could not resolve.

## How it was read

No full APK pull. The phone has `unzip`, so one entry was streamed out of the
installed split:

```bash
adb shell pm path com.cyberjoy.x3                     # split_UnityDataAssetPack.apk
adb exec-out unzip -p <apk> assets/android/script/script.ab > script820.ab
adb exec-out unzip -p <apk> assets/android/bundle/assets/lang/en_us.ab > en_us820.ab
py -3 recon/unityfs.py script820.ab -o payload820.bin
py -3 recon/ljscan.py --payload payload820.bin --outdir lua820
py -3 recon/emit_kb.py --payload payload820.bin --manifest lua820/manifest.json \
       --bundle en_us820.ab --out upgrades820.json --version 8.2.0 --version-code 129
py -3 recon/refproof.py --new-payload payload820.bin --new-manifest lua820/manifest.json
```

| | 8.1.1 (126) | 8.2.0 (129) |
|---|---|---|
| `script.ab` | 5,329,477 B | 5,398,164 B |
| payload | 11,388,528 B | 11,529,524 B |
| payload sha256 | `df2c114d…` | `337f0580…` |
| Lua records | 1,562 | 1,574 |
| distinct modules | 780 | 786 |
| KB cards | 264 | 264 |

`kb/upgrades-8.2.0.json` is the rebuilt KB: 264 cards, 251 named, 116 with props,
44 with model ops — the same four counts as 8.1.1. Its `sources` block names the
files it actually read and hashes them.

## Cards — no change to any card's numbers

264 ids in, 264 ids out, none added, none removed. Field by field against
`kb/upgrades.json`:

| slot | field | cards with a new value | what changed |
|---|---|---|---|
| 9 | `_prevRougeCard` | 29 | a reference key: +2 on 16 cards, +3 on 13 |
| 10 | `_slot10` (in `effects`) | 4 | same kind of key, +3 on all 4 |
| every other slot | id, name, desc, short desc, weapon, type, stage, unlock level, tree type, unlock cards, select max, weight, ban list | **0** | — |

So every card keeps its weapon, type, stage, unlock level, weight, select cap and
ban list, and every name and description string resolves as before.

`recon/refproof.py` reports what moved and what did not:

```
card rows in the pool: 264 shared, 264 still at the same index
refs compared: 33   same constant at the new index: 0
delta histogram (all 33 keys): {2: 16, 3: 17}
```

Two things follow. First, every one of the 264 card rows sits at the same index
in the constant pool in both builds, so the card table itself did not shift.
Second, the moved references do not resolve to the same constant at the new
index, so the number is a **dedup key assigned by the encoder**, not a game
value. `duplicate_define.lua` — the module that holds those deduplicated rows —
grew from 1,609 to 1,661 rows with 2 genuinely new ones, which is what moves the
keys.

So I report slot 9 as a renumbering, not as a content change, and I do not claim
the two keys name the same row. What the field is read as is clear from the code:
both readers (`Data.lua` and `BattleRougePool.getRogueSelectNum`) test it, then
walk it as an array of card ids (`LEN` + `FORI`, then `_rougePrevCards[id]`). On the
same 29 cards the field still points at a non-empty id list.

## Ad slots — one added

`AdType` went from 28 to 29 slots:

```
AdLottery = 15      <-- new
```

`ExchangeId` is untouched: the same 38 keys, the same values, the same four
`ExchangeId2AdId` mappings. Six modules are new:

| module | feature |
|---|---|
| `ad_lottery.lua`, `PlayerAdLottery.lua`, `AdLotteryPanel.lua` | the new ad lottery |
| `battlepass_global_defense.lua`, `PlayerGlobalDefenseBattlePass.lua`, `GlobalDefenseBattlePassPage.lua` | the new Global Defense battle pass |

`ad_lottery.lua` holds the prize tiers, e.g. `{2:6, 3:5000, 4:1, 5:10000, 6:12}`.
Its field names are still hashed, so the columns are not named here.

## Economy tables

| table | 8.1.1 | 8.2.0 | change |
|---|---|---|---|
| `exchange.lua` | 415 tables, 329 rows | 415 tables, 329 rows | same size, **0 tables added or removed**, all 329 rows equal |
| `iap.lua` | 130 tables | 132 tables | +2 products |
| `drop.lua` | 1,448 tables | 1,498 tables | +60 rows, −10 rows |
| `gift.lua` | 118 tables | 118 tables | same tables, 4 bytes of code differ |
| `global.lua` | 68 config keys | 69 config keys | +`_bp_global_defense_period_day = 14` |
| `item.lua` | 592 tables | 592 tables | +2, −2; new item `10065` |

The two new IAP products:

| key | product id | price field |
|---|---|---|
| `BP_Unite_1` (13111) | `com.cyberjoy.beattower.unitebp19.99` | 20 |
| `BP_Unite_2` (13112) | `com.cyberjoy.beattower.unitebp49.99` | 50 |

The `drop.lua` change is the new lottery's prize rows: 60 rows added with ids
**10401–10910** (for example `10005 ×1`, `10003 ×5`, `11103 ×50`, `12000 ×5`,
`10001 ×500`), and the 10 old rows `10401–10410` replaced.

Three other modules carry a real change:

| module | change |
|---|---|
| `Data.lua` | `AdType` gains `AdLottery = 15`; new `AdLotteryRewards` (24 entries); `RandomEquipQ1/Q7` = 14003/14009; new string `isHolidayExchangeEvent`, `isRandomQualityEquipItem` |
| `PlayerAsset.lua` | new `rollRandomEquipRewards`, `getRewardEquipGrade`, `isRandomQualityEquipItem`, `_playerGlobalDefenseBP` — a random-quality equipment reward path |
| `mail.lua`, `activity_monopoly.lua`, `SpecialOfferPanel.lua`, `LuaPath.lua`, `PrefabDefine.lua`, `StringEnums.lua` | one new row or one new entry each, for the Global Defense pass and the lottery |

## Weapons — data unchanged

`weapon.lua` (26 tables), `weapon_prop.lua` (16), `weapon_upgrade.lua` (48),
`weapon_grow.lua` (75) and `battle_rouge.lua` (867): no table added or removed
after reference masking, so the card ranking from the 8.1.1 decode still holds.

`engine/weaponpaths.py` prints it per weapon. `wsum` = Σ(score × draw weight) over
that weapon's priced cards: expected value per offer, not the ceiling.

| weapon | cards | priced | Σ score | wsum | best priced card |
|---|---|---|---|---|---|
| Power Singularity (TwinLaser) | 19 | 3 | +2.238 | **+5.90** | Path Boost +0.916 (×2.5, w3) |
| Turret (always held) | 24 | 5 | +2.667 | +3.48 | Heavy Cruise +1.099 (×3.0, w1) |
| Firewheel (FireDrone) | 19 | 5 | +1.933 | +3.11 | Smart Acceleration +0.470 |
| Mortar (Aeroblast) | 20 | 5 | +1.766 | +3.10 | Gravity Bomb +0.693 |
| Traction Field (GravityVortex) | 19 | 3 | +2.246 | +3.06 | **Destructive Hole +1.253 (×3.5, w1)** |
| Flame Missile (FollowMissile) | 21 | 4 | +2.197 | +3.01 | Impact Multiplier +1.099 (×3.0, w1) |
| Thunder Core (Thunderbolt) | 21 | 4 | +1.361 | +2.70 | Chain Interference +0.693 |
| Focus Laser (Plasma) | 19 | 3 | +0.770 | +2.31 | Laser Boost +0.405 |
| Distortion Field (SlowField) | 21 | 3 | +1.361 | +2.17 | Converging Field +0.693 |
| Phantom Dart (Penetrator) | 19 | 3 | +0.668 | +2.00 | Dart Boost +0.405 |
| Lightning Bomb (Railgun) | 19 | 3 | +1.099 | +1.91 | Enhanced Matrix +0.693 |
| Beam (PulsedLaser) | 20 | 2 | +0.875 | +1.69 | High-Energy Pulse +0.470 |
| Matrix Drone (BeeColony) | 20 | 1 | +0.405 | +1.22 | Drone Assault +0.405 |

**Power Singularity** hands you a ×2.5 damage card most often, because two of them
carry draw weight 3. **Traction Field** holds the single biggest card
(Destructive Hole, ×3.5) but at weight 1 it is rare. **Turret** is in every run, so
Heavy Cruise (×3.0) is a pick to take whenever it appears.

Limits: a weapon's cards only enter the pool if you hold that weapon — Turret is
the exception and is always held. 220 of the 264 cards are unpriced, so these
totals are a floor, not a DPS meter.

The 16 hashed field names in `weapon_upgrade.lua` now resolve against the game's
own vocabulary (`_damage`, `_range`, `_cd`, `_rangeDamage`, `_centerDamage`,
`_outerDamage`, `_damageInterval`, `_through`, `_reflectTimes`, `_coinNum`,
`_shardNum`, `_totalShardNum`, `_range1`, `_range2`, `_lastTime`, `_id`). The
names are proven by the hash; which array slot each one sits in is not confirmed,
so no number from that table is used above.

## What is open

- The reference keys in slot 9: the keys moved, and they are encoder keys, not
  resolved rows. `recon/refproof.py` prints that result and exits non-zero.
- `en_us.ab` grew by 62 bytes. The card names the KB resolves did not change, but
  a full text diff is not done.
