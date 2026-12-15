# How a level-up hand is built, and what it predicts (2026-12-11)

Question: the 56-hand sample rises from 28% weight-3 at hand 1 to 89% at hand 10. Does
the draw code itself contain the term that makes that rise?

Answer: **no.** A hand is a set of weighted picks from one pool, so its mix is the
pool's mix. The only new decoded term — an acquisition-card weight of
`4 - stars % 4` — lowers the early share and cannot lift the late one. The rise is still
in the pool, not in the draw code.

Files only; no phone, no commit.

## 1. What is decoded

`BattleRougePool.dump.txt` proto #53 `randomCardsInPool`:

1. Build the group with `createRougeDropGroup(level, _cardWeightFunc)` ([0021]-[0024]);
   its weight is `ceil(_weight * (cap - taken) * mult)` (proto #46 [0103]-[0118]).
2. Overwrite the weight of each **acquisition card** (card id == weapon id) with
   `_stageStarNum - (stars % _stageStarNum)`, and with 0 at max star
   ([0032]-[0048]). `_stageStarNum = 4` (`extract/lua/index.json` line 211384).
3. Draw `n` cards, and after each pick set `weights[picked] = 0` ([0093]-[0094]):
   no repeat inside one hand.
4. **If the pool cannot fill the hand**, append one card from `randomFinalCards()`
   ([0062], [0099]-[0108]). This is a fallback branch, not an extra card: with 55-110
   eligible cards it never runs (`docs/finalcard-2026-12-11.md`).

The rest of the config is not this code path:

* `_battle_draw_weight = {2: 7500, 3: 2000, 4: 500}` is read by proto #57
  `randomDeathDraw`, five draws that cannot repeat a group. That is the death drop.
* `_battle_draw_fix_group = {2: 1, 3: 2, 4: 1, 5: 3}` has **no reader** in any dumped
  module; its name appears only in `extract/lua/index.json` line 94549.

## 2. Test on the sample: the slot order

| hands | slot 1 weight 1 | slot 2 weight 1 | slot 3 weight 1 |
|---|---|---|---|
| 1-5 | 17/30 | 20/30 | 25/30 |
| 6-10 | 6/26 | 6/26 | 5/26 |

Early, slot 3 holds more weight-1 cards than slots 1-2 (25/30 against 37/60). A raw
permutation test gives p = 0.024 (`recon/finalcard.py`); the simpler Fisher test in
`recon/drawtiers.py` gives p = 0.0526. The result is **shuffled** before it is shown
([0111]-[0123]), so position should carry no information, the test is one of six, and
it ignores the six-run clustering. Treat this as a weak signal, not a rule
(`docs/finalcard-2026-12-11.md`).

No hand repeats a card: 0/56, as step 3 predicts.

## 3. What the model predicts

The model replays the six runs with the decoded weights; the hand share equals the pool
share. `acq` adds step 2. Observed = the sample.

| variant | hand 1 | hand 10 | MAE |
|---|---|---|---|
| cap 3 | 0.23 | 0.28 | 0.267 |
| cap 3 + acquisition weight | 0.22 | 0.28 | 0.270 |
| cap = card weight | 0.45 | 0.53 | 0.218 |
| cap = card weight + acquisition weight | 0.34 | 0.48 | 0.204 |
| observed | 0.28 | 0.89 | - |

The acquisition rule is real and moves the fit the right way at hand 1 (0.45 to 0.34),
but every variant is flat at hand 10, against 0.89 observed. No setting of `n`, and no
slot rule, can change a hand's expected mix away from the pool's mix.

## 4. What this means

* The draw code is not the missing term. It explains the early shape (new weapons
  dominate early) and the no-repeat rule, nothing more.
* Decoded and usable: the acquisition-card weight `4 - stars % 4` should be added to the
  pool model; it cuts the cap-weight MAE from 0.218 to 0.204.
* `randomFinalCards` and `n` are decoded in `docs/finalcard-2026-12-11.md`:
  `n = _lastRougeSelectCardNum` (3), and the final-card function is a fallback that
  returns weight-3 last cards.
* Still open: the reader of `_battle_draw_fix_group` (no reader in any dumped module).

## 5. Reproduce

```
py -3 recon/drawtiers.py
```

It prints the slot table, the Fisher test, the no-repeat count and the four model rows.
Exit 0.
