# Handoff 2 of 3: the research

Everything below is from files in this repo. No phone input was used for the decode work,
except the one live run marked as such. Nothing was committed.

## 0. The two questions, and where they stand

| question | state | where |
|---|---|---|
| On a level-up panel, what will be offered, and how often is it a weight-3 card? | **answered as a measured table.** The code that draws is fully decoded; the reason the mix changes with level is still not in the readable code. | `docs/draw-table-2026-12-11.md`, `docs/drawtiers-2026-12-11.md` |
| On the Elite Loot screen, can we know the card behind a face-down card before the flip? | **answered: no.** The card is drawn at the moment of the tap, on the client, and does not exist before that. | `docs/elite-draw-2026-12-11.md` |

The second answer is the important one for the owner: no file-side work and no amount of
play can name a face-down Elite card. Only a runtime read at the instant of the draw can,
and that is after the choice is made.

## 1. The level-up hand, decoded

From `BattleRougePool.lua` (proto #53) and `BattlePlayer.lua`:

1. `createRougeDropGroup(level, _cardWeightFunc)` builds one pool of every eligible card,
   with weight `_weight` (1 or 3; 2 cards have weight 2).
2. The loop draws `n = _lastRougeSelectCardNum` cards (3 normally, 4 after the ad
   refresh), each a weighted pick, and sets the picked card's weight to 0, so no card
   repeats inside a hand.
3. If the pool cannot fill the hand, `randomFinalCards` supplies the last card. That branch
   is never reached: the pool holds 55-110 cards.
4. If the hand has two or more cards, it is **shuffled** before display, so the slot means
   nothing.

Eligibility (the level rule), from `BattleRougePool` proto #9:

* a weapon is owned when its acquisition card was taken;
* the compared level is `takes - 1` for every weapon except Turret, `1 + takes` for Turret;
* a card is skipped when `_rougeUnlock > level` or `_rougeExpire <= level`.

`_rouge` and `_rougeDelete` are joined by **row position 1..200**, read from 200 `TSETB`
literals (`docs/rouge-join-2026-12-11.md`). The join removes 0 of 168 offers: the gate is
inert for this sample.

## 2. The measured table (the deliverable)

56 hands, 168 offers, six runs, Normal 26. 82 weight-3 offers = 48.8% (95% Wilson
41.4-56.3%).

| hand | hands | w3/offers | share | 95% range |
|---|---|---|---|---|
| 1 | 6 | 5/18 | 28% | 12-51% |
| 2 | 6 | 4/18 | 22% | 9-45% |
| 3 | 6 | 3/18 | 17% | 6-39% |
| 4 | 6 | 5/18 | 28% | 12-51% |
| 5 | 6 | 8/18 | 44% | 25-66% |
| 6 | 6 | 12/18 | 67% | 44-84% |
| 7 | 6 | 10/18 | 56% | 34-75% |
| 8 | 6 | 14/18 | 78% | 55-91% |
| 9 | 5 | 13/15 | 87% | 62-96% |
| 10 | 3 | 8/9 | 89% | 56-98% |

Bands: hands 1-5 are one band (17-44%, pooled 27.8%), hands 6-10 another (56-89%, pooled
73.1%). The card names behind the share are in the table doc; the only repeated names in
late panels are `Bullets Boost`, `Field Duration`, `Field Expansion`, `Beam Amplification`,
`Piercing Bullet`, `Volley Shot` (4-5 of 26).

Reason the rise exists, in words: early hands offer new weapons (weight 1). Late hands
offer upgrades (weight 3) of the weapons already owned. That is an effect of the card
table and the owned set, but the exact per-card weight term that produces 89% by hand 10
is not in the readable code.

## 3. Everything that was tested and closed

| lead | test | result |
|---|---|---|
| cap 2 | `recon/fitcap.py` | worse than cap 3; cap 2 cannot produce 89% |
| cap 3 | same | fine early, too low late (53% vs 73%) |
| cap = weight (take `_weight` copies) | same | best static fit (0.218 MAE) but flat (45-54%) |
| card-table gates (`unlock_level`, `stage`, `min_level`) | `recon/unlockfit.py`, 24 gate variants | best is no gate; gates make it worse |
| Turret gate join (`_rouge`, `_rougeDelete`) | `recon/rougejoin.py` | key is the row position 1..200; gate removes 0/168 offers |
| `_battle_rogue_config10001` | `recon/newbiedrop.py` | Turret newbie list, no call site; cards 108/126/125/50 never offered |
| `_battle_draw_weight` (7500/2000/500) | `docs/drawtiers` | belongs to `randomDeathDraw`, not the hand |
| god-weapon multiplier | `recon/godfit.py` | no fit; observed curve now read from the sample |
| `weapon_grow` expire | earlier cycle report | wrong magnitude |
| `defender_upgrade._rouge` join | `docs/filter-2026-12-11.md` | inert |
| `_battle_draw_fix_group` | string search in all 8 dumps | no reader anywhere |
| per-weapon pool (weapon first, then card) | `recon/weaponpool.py` | refuted: 40/56 hands hold three weapons; uniform weapon-first predicts 9.5-17.2%, best-weapon 36-63% (late 73% observed, early 28% observed); weight-proportional weapon pick is identical to one global pool |
| `randomFinalCards` as a separate last card | `recon/finalcard.py` | it is the "pool not enough" fallback, 13 weight-3 cards, never fires; `n=3` (4 with ad) |

No static lead remains. The gap is a **per-card weight term that grows with level**, applied
inside the pool. The draw code reads the weights as they are, so the term is either in a
module that is not dumped, or in native code.

Scale estimate: to lift 38 weight-3 cards (weight 3) against 224 weight-1 cards from 27%
to 73%, the weight-3 cards need about six times the effective weight of weight-1 cards,
against a base ratio of three.

## 4. Elite Loot: one card per tap

Module: `BattleChoiceTurnTablePanel.lua` (41 protos, 14,209 bytes). Dumped to
`extract/BattleChoiceTurnTablePanel.dump.txt` by `recon/dumpmodule.py`.

| moment | code | card drawn? |
|---|---|---|
| open | `initUI` (proto #4): `_rougeIds = {}`, `_drawIdxType = randomDeathDraw()`, `playShowCardsAnim()` | no. `playShowCardsAnim` (proto #33) only moves widgets |
| tap | `dealAfterClickCard` (proto #18) -> `showCard` (proto #26) -> `randomCard` (proto #20): `randomCardsInPool(1, 1, true)[1]`, `selectRogueCard`, `recordEliteDrawCard`, append to `_rougeIds` | yes, one card, at the tap |
| reveal all | `showAllCards` (proto #31): one `randomCard()` per widget | yes, one at each reveal |

Consequences:

* the five faces have no identity before the tap;
* the client draws the card, then tells the server (`recordEliteDrawCard`, after the fact);
* a memory read at `randomCard` would see the card a few frames before the animation ends,
  after the choice — it cannot help the choice;
* therefore the owner's goal ("tell me which card is behind the Elite card before the
  flip") is not reachable inside the agreed scope, and no phone session changes that.

## 5. The live phone run (the only device work)

10 hands, 30 offers, one run on `SM-S918U`, game 8.2.0 (129), Normal Stage 26, private
virtual display (scrcpy 5.0.1), top row taken, ad button never used.

| band | table | phone run |
|---|---|---|
| hands 1-5 | 27.8% | 5/15 = 33% |
| hands 6-10 | 73.1% | 12/15 = 80% |
| all | 48.8% | 17/30 = 57% |

Per-hand phone shares: 0, 0, 0, 100, 67, 67, 100, 67, 67, 100. Mean absolute miss 25
points per hand, which is the noise of three cards. Names: `Field Expansion` 3 times,
`Rapid Barrage` 2 times, `Field Duration`, `Piercing Bullet`, `Bullets Boost` once each —
all on the repeated-name list.

New fact: the star badge on a panel is **not** the table weight. A weight-2 card and a
weight-3 card both showed one badge star.

Interruption: an Elite Loot panel appeared between hand 6 and 7 (five face-down cards, one
shown, 1/1 refresh). The shown card was taken with Confirm; the ad button was not tapped.
That panel is the one decoded in section 4.

## 6. Numbers to keep

* Sample: 56 hands, 168 offers, 82 weight-3 (48.8%); early 25/90 (27.8%), late 57/78 (73.1%).
* Card table: 264 cards; 38 weight 3, 224 weight 1, 2 weight 2; 3 weight-3 cards per weapon
  (2 for Turret).
* Last cards (`_weaponLastCard`): 13 entries, all weight 3; the table key is the card's
  `type` + 1 (key 1 nil).
* No hand in the sample repeats a card (0/56).
* Slot-3 early weight-1 excess: 25/30 vs 62/90, raw permutation p = 0.024; late p = 0.798.
  One of six tests, ignores run clustering, and the shown order is shuffled: weak signal.
* Write path: `_lastRougeSelectCardNum` is 3, set to 4 by the ad refresh.

## 7. Document index (all in `docs/`)

| file | content |
|---|---|
| `draw-table-2026-12-11.md` | **the readable answer**: share per hand with ranges, card counts, phone test |
| `drawtiers-2026-12-11.md` | how a hand is built, pool size, fallback |
| `elite-draw-2026-12-11.md` | **the Elite answer**: one card per tap, not knowable before |
| `flip-all-2026-12-11.md` | flip-all-then-pick: **approved**, route A (patch and repack), build chain and risks; not started |
| `filter-2026-12-11.md` | why the rise is not a filter; closed candidates |
| `weaponpool-2026-12-11.md` | per-weapon pool refuted |
| `finalcard-2026-12-11.md` | `_weaponLastCard`, fallback, `n`, slot test |
| `rouge-join-2026-12-11.md` | the join key and the inert gate |
| `newbiedrop-2026-12-11.md` | `config10001` |
| `god-2026-12-11.md` | multiplier fit |
| `cycle-report-2026-12-11.md` | the full cycle: what was tried, in order |
| `plan-next-2026-12-11.md` | earlier phone plan (slot run is cancelled; cap test remains) |
| `draw-sample-2026-12-11.md` | how the 56 hands were read off the panels |
| `AGENT-PLAY-REVIEW.md`, `hidden-display-poc.md` | phone harness rules and the private-display procedure |
| `ad-rewards-8.2.0-audit-2026-12-19.md` | every ad-reward path in 8.2.0: all 29 AdTypes, exchange ad rows, rates, caps, `WATCH_AD` task thresholds (desk decode) |
| `chests-keys-income-8.2.0-2026-12-19.md` | Common/Advanced chip chest drop tables, guarantees, costs, key sources, free daily income (desk decode) |
