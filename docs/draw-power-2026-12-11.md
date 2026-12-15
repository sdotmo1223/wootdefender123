# How many hands do we need? (2026-12-11)

Question: the 56-hand sample says the weight-3 share is not 78%. How large must a
sample be to answer the questions we actually want?

Data: `kb/draw-sample-2026-12-11.json`, 56 hands, 3 cards each, 168 cards, 82 of them
weight 3. Reproduce with `py -3 recon/power.py`.

## Method

* A **Wilson score interval** gives the 95% range for a share. It behaves better than
  the simple normal interval when n is small.
* **A hand is the sampling unit, not a card.** The 3 cards in one hand come from one
  pool, and hands in one run share one build. So I also resample whole hands
  (20,000 draws, seed 20261211) for a cluster interval.
* The **design effect** compares the observed spread of per-hand shares with the spread
  expected if all cards were independent. Above 1 means the sample carries less
  information than its card count.
* The **power table** uses `n = 1.96^2 x p(1-p) / margin^2`, the cards needed for a
  margin at 95%. Hands = cards / 3.

## Result

| Set | weight-3 cards | share | 95% Wilson |
|---|---|---|---|
| all hands | 82/168 | 48.8% | 41.4% - 56.3% |
| hands 1-5 | 25/90 | 27.8% | 19.6% - 37.8% |
| hands 6+ | 57/78 | 73.1% | 62.3% - 81.7% |
| hands 7-10 | 45/60 | 75.0% | 62.8% - 84.2% |

Cluster bootstrap: **39.3% - 58.3%**. Design effect **1.65**, so the 168 cards carry
about **102 independent cards** of information.

The late numbers contain 78%: hands 6+ [62, 82] and hands 7-10 [63, 84]. The whole-run
number does not: 49% [41, 56]. This is the reconciliation. 78% is a late-hand number,
not a run number.

## How many hands for which claim

| Claim | Cards | Hands | Runs |
|---|---|---|---|
| whole-run share to +-10 pp | 97 | 33 | 4 |
| whole-run share to +-5 pp | 385 | 129 | 14 |
| whole-run share to +-3 pp | 1,068 | 356 | 38 |
| whole-run share to +-2 pp | 2,401 | 801 | 86 |
| late share to +-10 pp | 76 | 26 | 6 |
| late share to +-5 pp | 303 | 101 | 23 |

Runs assume the observed 9.3 hands per run for whole-run rows, and 4.3 late hands per
run for the late rows. Real runs end between hand 8 and hand 10, so treat the run
column as a rough guide.

**One clear answer:** 56 hands is enough to say the whole-run share is about half and
that it rises from about 28% at hand 1 to 73% by hand 6 and 89% at hand 10. To state the
whole-run share to +-5 points,
we need about **130 hands (14 runs)**. The late half alone needs 101 late hands, about
**23 runs**, because only 4.3 hands per run are late. To state a single level to
+-10 points, we need about **33 runs**, because each run gives one hand at that level.

## Where the sample is too thin

Per hand number, with 6 runs:

| hand | weight-3 | share | 95% Wilson | width |
|---|---|---|---|---|
| 1 | 5/18 | 27.8% | 12.5 - 50.9% | 38 pp |
| 2 | 4/18 | 22.2% | 9.0 - 45.2% | 36 pp |
| 3 | 3/18 | 16.7% | 5.8 - 39.2% | 33 pp |
| 4 | 5/18 | 27.8% | 12.5 - 50.9% | 38 pp |
| 5 | 8/18 | 44.4% | 24.6 - 66.3% | 42 pp |
| 6 | 12/18 | 66.7% | 43.7 - 83.7% | 40 pp |
| 7 | 10/18 | 55.6% | 33.7 - 75.4% | 42 pp |
| 8 | 14/18 | 77.8% | 54.8 - 91.0% | 36 pp |
| 9 | 13/15 | 86.7% | 62.1 - 96.3% | 34 pp |
| 10 | 8/9 | 88.9% | 56.5 - 98.0% | 42 pp |

Every per-level interval is 33 to 42 points wide. The curve we drew through these
points is a shape, not a measurement of any single level. Hand 10 rests on 9 cards
from 3 runs, so its 89% is the weakest number in the table.

## The limit that more hands do not fix

A larger sample measures the pool the game actually builds. It cannot name the term
that builds it. `originMax` and the stack cap are still empty in the card table, and
the pool filter is not decoded. So no hand count tells us the odds of one named card.
That question needs the model, checked against a sample. More hands only make the check
sharper.

This page makes no claim about which named card appears in a hand.
