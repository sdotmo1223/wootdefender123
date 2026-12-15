# The `defender_upgrade` join key: decoded, and the gate is inert (2026-12-11)

Question: `Data` copies `defender_upgrade._rouge` (0.5 on 34 rows) and `_rougeDelete`
(7 rows) into `_rougeUnlock` and `_rougeExpire`. The rows carry no `_id`. What is the
key, and do those 0.5 rows carry the missing per-card weight term?

Answer: **the key is the row's position, 1..200.** It is not a card id, not a hash.
`_rouge` is read as a **minimum weapon level**, not a weight, and `_rougeDelete` as an
**expiry level**. So 0.5 means "available from weapon level 1" — a no-op for an owned
weapon. The gate changes the 56-hand prediction by **0.0 points** and contradicts none of
the 168 offers.

Paper work only: no phone, no adb, nothing committed.

## 1. The key is the array position

`defender_upgrade.lua` proto #4 builds one table and returns it:

```
TNEW  r6                  ; the module table
TDUP  r7 <row>            ; row 1
TSETB r7 r6 1             ; t[1] = row
...
TDUP  r7 <row>            ; row 200
TSETB r7 r6 200           ; t[200] = row
RET1  r6
```

`TSETB r7 r6 N` is `t[N] = row`, with N a literal 1..200. The script reads those 200
literals from the bytecode and refuses to run if they are not exactly 1..200. Each row is
then given a metatable whose `__index` maps hashed field names to slots, so `row._rouge`
works but `pairs()` still yields 1..200. The rows' `_id` (slot 1) is nil on all 200 rows.

`Data` iterates `pairs(_turretUpgradeConfig)` and uses `pairs()`' key:

```
for key, row in pairs(_turretUpgradeConfig) do
  if row._rouge       then _rougeUnlock[key] = row._rouge end
  if row._rougeDelete then _rougeExpire[key] = row._rougeDelete end
end
```

(`extract/Data.dump.txt` proto #88, [0120]-[0139].) The loader returns the same array:
`MAX_EQUIP_LEVEL = #_equipUpgradeConfig` ([0166]-[0170]) only makes sense for an array.

So `_rougeUnlock` and `_rougeExpire` are keyed **1..200**.

## 2. The lookup key is the card id, and the fields are levels

`BattleRougePool.initOriginPool` (proto #9, [0066]-[0101]) reads both tables with the
card's `_id`:

```
if _rougeUnlock[card._id] and not (level >= _rougeUnlock[card._id]) then skip
if _rougeExpire[card._id] and not (_rougeExpire[card._id] > level)   then skip
```

`level` is `weapons.levels[weapon]`, minus 1 for every weapon except Turret, and 99999
for Dome. The field map, recovered from `extract/lua/index.json` by the hash
`h = (h*131 + byte) % 16777213`:

| slot | field | populated |
|---|---|---|
| 1 | `_id` | 0 / 200 |
| 2 | `_nameSid` | 200 / 200 |
| 11 | **`_rouge`** | 34 / 200, all `0.5` |
| 12 | **`_rougeDelete`** | 7 / 200, values 103-143 |
| 8 | `_critDmgAdd` | 40 / 200, value 0.5 (a damage stat, not a draw term) |

The 34 `_rouge` keys are
`1, 6, 11, 16, 21, 26, 31, 36, 41, 46, 51, 56, 61, 66, 71, 76, 81, 86, 91, 96, 101, 106,
111, 116, 121, 126, 131, 136, 146, 156, 166, 176, 186, 196`.
The 7 `_rougeDelete` keys are `140, 150, 160, 170, 180, 190, 200`.

## 3. Why 0.5 cannot be a weight

`_rougeUnlock` has three readers, and none multiplies:

* `BattleRougePool` proto #9, [0066]-[0101]: the pool gate, a level compare.
* `BattlePlayer` proto #27, [0081]-[0093]: lets the game auto-pick the super card while
  `_rougeUnlock[superCardId] <= weapon level`.
* `Data` proto #86, [0015]-[0045]: uses `_rougeUnlock[card._id]` (nil becomes 0) as a
  sort tie-break between two cards.

`_rougeExpire` is read only by `BattleRougePool`. A value of 0.5 can therefore not halve
a weight anywhere.

As a level, 0.5 means: skip the card while `level < 0.5`. For an owned weapon `level` is
0 or more, so the card is available at once. A weapon that was just acquired has
`level = 0` for one hand, so 0.5 would hide its cards for that hand only — the smallest
possible filter.

The expiry side is inert too: `_rougeDelete` values are 103-143, and no weapon reaches
level 100 in a 10-hand run.

## 4. What the key does to the sample

The join lands on almost nothing:

* 25 of the 34 keys have **no card** with that id (card ids are sparse: 264 cards over
  1..1371).
* 3 of the 9 that do exist are acquisition cards (`Turret` id 1, `Mortar` id 6,
  `Traction Field` id 11). `initOriginPool` does not iterate those; they come from the
  weapon pool.
* The other 6 are Turret upgrade cards (`Volley Shot` 101, `Quick Charge` 106,
  `Explosion Boost` 111, `Heavy Cruise` 121, `Reflection Boost` 126, `Erosion Ammo` 146).
  Turret is the one weapon with no level - 1, so its level is 1 at hand 1 and 0.5 never
  blocks them.

A non-Turret weapon sits at level 0 for the one hand after it is acquired, because the
model counts its acquisition card as a take. `_rouge = 0.5` would hide its cards for
that hand only. No mapped card belongs to a non-Turret weapon, so this case does not
occur in the sample.

Replaying the six runs with the gate on and off:

| cap | gate | hands 6-10 | hand 10 |
|---|---|---|---|
| 3 | off | 28.5% | 28.3% |
| 3 | on | 28.5% | 28.3% |
| card weight | off | 53.4% | 53.4% |
| card weight | on | 53.4% | 53.4% |

(The table is a mean over hands; the pooled observed share is 48.8%.)

The gate removes **0 of 168** recorded offers. The effect is **0.0 points**. So the
missing term is not here, and the 0.5 rows are not the per-card weight.

## 5. What this means

* `_rouge` and `_rougeDelete` are level gates for the **turret upgrade tree**, and in the
  shipped data they are keyed by row position. Whatever the designer meant, the key does
  not line up with card ids, so the gate does nothing in a normal run.
* Strike this lead. The term that removes weight-1 cards late is still open.
* The next leads, in order:
  1. `_battle_draw_weight = {2: 7500, 3: 2000, 4: 500}`: a 75/20/5 split that could be
     the draw's own tier odds, which the pool model does not use at all.
  2. `_battle_draw_fix_group = {2: 1, 3: 2, 4: 1, 5: 3}` and
     `_battle_rogue_config10001 = {2: 108, 3: 126, 4: 125, 5: 50}`, keyed by the first
     four hand numbers, which could force named cards early.
  3. `setNewbieDrop` / `setCommonDrop` / `randomFinalCards` (proto #48, #51, #56), the
     code paths that build the three cards of a hand.

## 6. Reproduce

```
py -3 recon/rougejoin.py
py -3 recon/rougejoin.py --json kb/rouge-join-2026-12-11.json
```

The script reads the keys from the bytecode, resolves the 14 field names from
`extract/lua/index.json`, replays the six runs with the gate on and off, and counts the
offers the gate would have removed. Exit 0; data in `kb/rouge-join-2026-12-11.json`.
