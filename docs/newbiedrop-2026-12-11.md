# Does the game force named cards into the first hands? (2026-12-11)

Question: `_battle_rogue_config10001 = {2: 108, 3: 126, 4: 125, 5: 50}` and
`setNewbieDrop` — do they force named cards into the first hands?

Answer: **no.** It is a Turret-only order list for a newbie path. The keys are array
positions, not hand numbers. All three real ids are weight-1 Turret cards, none appears
in the 56-hand sample, and the installer has no call site in any dumped module. Paper
work only; files: `recon/newbiedrop.py`, this doc.

## 1. Array positions, not hands

The raw constant is `{1: nil, 2: 108, 3: 126, 4: 125, 5: 50}`. The only reader, proto
#50, never reads a key: it loops `for i = 1, #t - 1` and reads `t[i]` in order
(`extract/BattleRougePool.dump.txt` [0016]-[0020], [0036]). So position, not hand number,
selects the card. With `#t = 5` the loop reads positions 1..4: `nil, 108, 126, 125`.
The last value, **50, is never compared**.

| id | card | type | weight | stage |
|---|---|---|---|---|
| 108 | Cruise Turret | Turret (1) | 1 | 2 |
| 126 | Reflection Boost | Turret (1) | 1 | 2 |
| 125 | Penetration Boost | Turret (1) | 1 | 2 |
| 50 | no card with that game_id | - | - | - |

All three are stage-2 Turret cards, so the rule can only reorder Turret offers. It cannot
add a weight-3 card or remove another weapon's weight-1 card.

## 2. What the two functions do

* **proto #50, `_fixStageCardOrderFunc(card)`** — walk the list; skip entries whose
  `getRogueSelectNum` is 0 (not taken). The first entry already taken must equal `card`,
  else return false ([0021]-[0035]). The taken Turret card pins the order of the rest.
* **proto #51, `setNewbieDrop()`** — copy `t[#t]` (= 50) into a register, then install
  `_cardWeightFunc` (child #49) and `_fixStageCardOrderFunc` ([0001]-[0009]). Child #49
  multiplies the weight of every card whose `_belongWeapon ~= 1` (all but Turret) by the
  closure value (proto #49 [0005]-[0013]); the dump does not show that value, so `50` is
  a **hypothesis**, not a decode.

`setNewbieDrop` has **no call site** — only the class table entry at
`BattleRougePool.dump.txt` line 2667. The only installer that is called is `setCommonDrop`
(`BattleRouge.dump.txt` [0043], [0089]), and it sets `_fixStageCardOrderFunc` to **nil**
(proto #48 [0013]-[0014]). So a normal battle runs with no order function.

## 3. The sample

* Offers of card 108, 126, 125 or 50: **0 of 168**, in **0 of 6 runs**.
* Hands 1-5: 90 offers, 25 weight 3 = **27.8%**, and slot 1 holds 13 of the 30 weight-3
  cards against 7 and 5 for slots 2 and 3.
* The forced cards are weight 1, so the rule would *lower* the early share, not raise it.
  There is no room for it at 27.8%.

## 4. What this means

* **Fact:** a three-card Turret order list read as an array; the fourth value is a
  skipped sentinel with no card.
* **Hypothesis:** it belongs to mission 10001 (the first stage), because the name ends in
  `10001` and `BattleRouge.dump.txt` [0100] indexes mission config by `msId - 10000`.
* **Result:** not the missing per-card weight term, and no part of the 28% -> 89% curve.
* Next: `_battle_draw_weight = {2: 7500, 3: 2000, 4: 500}`, `_battle_draw_fix_group =
  {2: 1, 3: 2, 4: 1, 5: 3}` (sibling work), then `randomFinalCards` (proto #53). The slot
  split above says slot 1 is drawn differently from slots 2-3, which fits a fixed group
  per slot.

## 5. Reproduce

`py -3 recon/newbiedrop.py` prints the raw keys, the resolved cards, the skipped
sentinel, the sample hits, the early share and the slot split. Exit 0.
