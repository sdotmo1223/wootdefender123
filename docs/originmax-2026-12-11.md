# `originMax`: what the card table really says (2026-12-11)

Question: `BattleRougePool.initOriginPool` writes
`_rogueCardsOriginPool[card._id] = card._selectMax` (proto #9, [0100]-[0102],
`extract/BattleRougePool.dump.txt:541-543`). Our card table has no `_id` and no
`_selectMax` on any card. A nil key raises in LuaJIT. Yet the game runs.

## Answer

The field names are **not** misread. Both fields are in the card record and both are
**nil on all 264 cards**. So the write cannot run as written. The evidence points to
one reading: **the two values are filled at run time from outside these two modules.**
The other readings fail on the call order. The live sample adds a lower bound that does
not depend on the dump: the cap is **at least 2**.

## 1. The record has 14 named slots, and slot 1 and slot 12 are nil on all 264 cards

The card table is a list of 14-slot records plus a key map. The key is the hashed field
name, the value is the slot number (`extract/battle_rouge_card.dump.txt:186-201`):

| key | slot |
|---|---|
| `k1644150` | 1 |
| `k15255765` | 2 |
| `k6240919` | 12 |

The hasher is `h = (h*131 + byte) % 16777213` (`recon/_crack.py`). I recomputed it:

* `_id` -> `k1644150` -> **slot 1**
* `_selectMax` -> `k6240919` -> **slot 12**

So the names are exact, not guessed. `kb/upgrades.json` calls the fields "absent"; that
wording is wrong. The slots exist and hold `nil`.

I parsed all 264 records in `extract/battle_rouge_card.dump.txt`:

| slot | field | non-nil |
|---|---|---|
| 1 | `_id` | **0 / 264** |
| 2 | `_nameSid` | 264 / 264 |
| 11 | `_unlockWeaponCards` | 85 / 264 |
| 12 | `_selectMax` | **0 / 264** |
| 13 | `_weight` | 264 / 264 |

The two keys appear in the payload **only** inside that map
(`extract/battle_rouge_card.dump.txt:192,200`). No instruction writes either slot
anywhere in the module. The last loop only attaches the metatable
(`extract/battle_rouge_card.dump.txt:0995-1000`).

## 2. The metatable cannot supply them

The `__index` closure (`extract/battle_rouge_card.dump.txt:36-155`) has two paths:

* the three SID names, hard-coded to slots 2, 3, 4;
* a general path: hash the key, look the slot up in the map, read `card[slot]`, and
  return `nil` when that value is nil ([0052]-[0057]).

For `_id` and `_selectMax` the general path reads slot 1 and slot 12, which are nil, and
returns nil. So the metatable is not a source. The module also marks the table read-only
(`__newindex` asserts, `extract/battle_rouge_card.dump.txt:156-168`), so no Lua code can
fill the slots later.

## 3. Which reading the evidence supports

**(c) mislabelled slots: ruled out.** The hash map and the hasher agree on both names.

**(b) the branch never executes: fails on the call order.** `initOriginPool` then
`initPool` run back to back in the same function (`BattleRougePool.dump.txt` proto #1,
[0005] and [0009]). If `initOriginPool` raised at [0102], `initPool` would never run,
the card pool would stay empty, and no level-up hand could ever appear. Hands do appear.

Would the body even be reached? Yes:
`_weaponCardConfig` is filled from `_battleRougeCardConfig` for every card with
`_type ~= 4` and a truthy `_stage` (`extract/Data.dump.txt:3816-3853`), and all 264
cards have a `_stage` value. The three loops in proto #9 walk weapon, stage and card,
and the card reaches [0102] unless the GlobalDefense ban skips it.

**(a) filled at run time from outside these modules: supported.** It is the only reading
left. The value is not a default: it is a non-nil number for every card, because
`createRougeDropGroup` later does `originMax - getRogueSelectNum(id)` with no nil guard
(`BattleRougePool.dump.txt:1645-1660`), and `nil - number` raises as well.

**What is missing to prove (a):** the writer. No Lua module in `extract/` writes either
slot, so the writer is native (a loader, a patch, or a `rawset` from C#). The repo holds
no native code, so this memo cannot name it.

One hint that the cap is a runtime per-weapon value and not a card constant:
`Data` creates an empty `_weaponCardSelectMax` table and never fills it
(`extract/Data.dump.txt:3785-3803`). The game has a name for "the cap of a weapon card",
and that table is also empty at rest.

## 4. `getRogueSelectNum` is the taken count, not the cap

Proto #42 is seven instructions:

```
r2 = self._selectedRougesMap[id]
if r2 is false/nil then r2 = 0
return r2
```

(`extract/BattleRougePool.dump.txt:1418-1426`.) It counts how many copies of that card
were already selected. It never reads `_selectMax`. So `originMax - taken` is
"cap minus copies picked", and the cap is the only unknown.

## 5. The live bound: cap is at least 2

From the 56-hand sample (`kb/draw-sample-2026-12-11.json`, 6 runs, always taking the top
card):

* 9 offers were of a card already taken **once** in the same run;
* 5 takes reached stack 2 (across the six runs), and none of those cards was offered
  again afterwards;
* 51 takes stayed at stack 1.

A cap of 1 would make a taken card weight `ceil(weight x 0)` = 0, so it could never come
back. It came back 9 times. **Cap >= 2.**

## 6. The one measurement that settles 2 versus 3 or more

Count **offers of a card already taken twice in the same run**.

* Under cap 2: exactly zero, always.
* Under cap 3 or more: non-zero, and the rate is measurable.

The sample has 5 second-takes and 0 such offers. That is consistent with cap 2 but too
small to prove it. About 20 second-takes with no third offer would make cap 2 the strong
reading. This needs hands, not files.

The file-side equivalent would be a runtime dump of `_rogueCardsOriginPool` after the
first level-up, which needs code execution inside the game. It is not available and is
out of scope for this repo.

## 7. What this means for the model

`engine/pool.py` should keep treating the cap as unknown. Two things change:

1. The cap exists and is small (2, or 3 and up). It is per card.
2. The value does not come from `kb/upgrades.json`. It is set at run time, so the card
   table cannot supply it and no amount of config reading will.

So the honest formula is `ceil(weight x max(cap - taken, 0) x mult)` with `cap` measured
from play, and the measurement in section 6 is the cheapest way to get it.
