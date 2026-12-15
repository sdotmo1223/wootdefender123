# Is the last card of a hand a different draw? (2026-12-11)

Question: `randomCardsInPool` takes an argument `n`, and `randomFinalCards` builds one
card. Does the last card of a hand come from a different draw than the first two?

Answer: **no.** Every card of a hand is one weighted pick from the same pool, drawn
without replacement. `randomFinalCards` is the **fallback for a pool that cannot fill the
hand**, and its cards are the weight-3 top card of a weapon. It never fires here: the pool
holds 55-110 eligible cards and `n` is 3.

Paper work only: no phone, no adb, nothing committed.

## 1. `randomCardsInPool` (proto #53)

```
[0019]-[0024]  ids, weights = createRougeDropGroup(level, _cardWeightFunc)
[0025]-[0050]  weight[weapon] = 4 - stars % 4   (acquisition cards only)
[0051]-[0055]  for i = 1, n do
[0056]-[0063]    pick = dropFromGroup(ids, weights, filter); nil when none left
[0099]-[0108]    if pick == nil then assert("rogue pool not enough--");
                                     append randomFinalCards() end
[0111]-[0123]  if #hand >= 2 and BattleCore then shuffle(hand) end
```

So the loop draws `n` cards, zeroes each pick's weight ([0093]-[0094]), and the final-card
function sits on the branch that runs only when `dropFromGroup` returns nil ([0062]). With
55-110 eligible cards per hand (the eligibility replay in `kb/pool-check-2026-12-11.json`),
that branch is never reached.

The shown order is **shuffled** when the hand has at least two cards, so the slot a card
appears in carries no information about the draw.

## 2. `randomFinalCards` (proto #56)

```
for each weapon w in _weaponSelectOrderList do
  if not isMaxStar(w) and _weaponLastCard[w] then
    ids[] = w
    weights[w] = D._battleRougeCardConfig[w]._weight * getWeaponMultiply(w)
  end
end
pick = dropFromGroup(ids, weights)
if _weaponLastCard[pick] then return _weaponLastCard[pick] end
-- else build a weapon drop group and try again
```

`_weaponLastCard` is a 14-entry table in proto #0. Key 1 is nil, and keys 2-14 hold the
last card of the 13 weapons in weapon order, so the key is the card's `type` + 1:

| key | card | name | weapon | weight |
|---|---|---|---|---|
| 2 | 102 | Bullets Boost | Turret | 3 |
| 3 | 201 | Beam Amplification | Beam | 3 |
| 4 | 303 | Flame Boost | Flame Missile | 3 |
| 5 | 403 | Lightning Boost | Thunder Core | 3 |
| 6 | 501 | Field Amplification | Distortion Field | 3 |
| 7 | 601 | Powerful Blast | Mortar | 3 |
| 8 | 701 | Laser Boost | Focus Laser | 3 |
| 9 | 801 | Firewheel Boost | Firewheel | 3 |
| 10 | 901 | Dart Boost | Phantom Dart | 3 |
| 11 | 1001 | Electro Boost | Lightning Bomb | 3 |
| 12 | 1101 | High Power Field | Traction Field | 3 |
| 13 | 1201 | Drone Assault | Matrix Drone | 3 |
| 14 | 1301 | Path Boost | Power Singularity | 3 |

Names are the values in `kb/upgrades.json`. The `type` + 1 offset is a property of the
table; the caller passes its own weapon key, which is not decoded here.

**All 13 are weight 3.** So if the fallback ever fired, the extra card would be a weight-3
card, which pushes the share *up*, not down.

## 3. `n`

`randomCardsInPool` is called with `_battleCore._lastRougeSelectCardNum`
(`BattlePlayer.dump.txt` [0029]-[0046]) and `_lastRougeChooseNum`. The only writer sets
`_lastRougeSelectCardNum = 4` when the ad refresh procs ([0024]-[0026]); the sample has
three cards in all 56 hands, so `n = 3` and `_lastRougeChooseNum = 1`.

## 4. What the sample says about slot 3

| hands | slot 1 weight 1 | slot 2 weight 1 | slot 3 weight 1 |
|---|---|---|---|
| 1-5 | 17/30 | 20/30 | 25/30 |
| 6-10 | 6/26 | 6/26 | 5/26 |

* Early, slot 3 holds more weight-1 cards. The raw permutation p is **0.024**; late it is
  **0.798**.
* The result is shuffled before it is shown, so a positional rule is not expected. The
  test is one of six (three slots, two windows) and treats the 30 hands as independent,
  though they come from six runs. Treat the early value as a weak signal, not a rule.
* No hand repeats a card: 0/56, which fits a draw without replacement.
* 24 of 168 offers are one of the 13 last cards. They come from the normal pool, not the
  fallback.

## 5. What this changes

* The draw code is now fully mapped for a normal hand: weighted picks from one pool, no
  repeat, then a shuffle. It cannot produce the 28% -> 89% rise on its own.
* The last card is **not** a separate draw, so a phone session cannot test it. Do not
  spend the slot run planned in `docs/plan-next-2026-12-11.md`.
* The missing term stays in the pool: a per-card weight or filter that the draw code reads
  as-is. The per-weapon-pool idea in `docs/filter-2026-12-11.md` is the best remaining
  candidate.

## 6. Reproduce

```
py -3 recon/finalcard.py
py -3 recon/finalcard.py --json kb/finalcard-2026-12-11.json
```

The script reads `_weaponLastCard` from the bytecode, prints the slot table, runs a
20,000-draw permutation test for slot 3 in each half, and counts repeated cards. Exit 0;
data in `kb/finalcard-2026-12-11.json`.
