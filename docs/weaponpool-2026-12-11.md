# Is the pool per weapon, or global? (2026-12-11)

Question: does the game pick a weapon first and then a card of that weapon, instead of
drawing from one global pool? That was the best remaining candidate for the missing term
that lifts the weight-3 share from 28% at hand 1 to 89% at hand 10.

Answer: **no.** The sample mixes weapons inside one hand, and no fixed weapon rule can
pass the per-weapon weight-3 share.

Paper work only: no phone input, nothing committed.

## 1. Structure: hands mix weapons

| distinct weapons in a hand | hands |
|---|---|
| 1 | 1 |
| 2 | 15 |
| 3 | 40 |

A hand built by "choose a weapon, then take its cards" holds one weapon in every hand.
1 of 56 hands does. 40 hold three.

## 2. Arithmetic: what a weapon-first draw predicts

The card table has 3 weight-3 cards per weapon (2 for Turret) and about 21 cards per
weapon, so a weapon's own weight-3 share is about 1 in 7 at base weight. A weapon-first
draw can only reach the observed 48.8% if the weapon step is heavily tilted, and that tilt
must itself change with level.

Also: if the weapon is chosen with probability proportional to the weapon's total weight,
two-stage sampling gives exactly the same distribution as one-stage sampling. That form of
the hypothesis is not a separate model; it is the global pool.

Replay over the same six runs, same caps as `recon/fitcap.py`:

| model | cap 3 overall | cap 3 late | cap weight overall | cap weight late |
|---|---|---|---|---|
| one global pool | 27.3% | 28.5% | 51.6% | 53.4% |
| weapon first, uniform | 9.5% | 11.5% | 17.2% | 20.7% |
| weapon first, best weapon | 36.1% | 36.1% | 62.9% | 62.9% |
| **observed** | **48.8%** | **73.1%** | **48.8%** | **73.1%** |

The uniform variant is far too low at every hand: it takes the mean of the per-weapon
shares, and most weapons are mostly weight-1 cards. The best-weapon variant reaches the
late value only with the weight cap, but then it also predicts 61% at hand 1, against 28%
observed. A fixed weapon rule does not bend the curve; the observed curve rises from 28%
to 89%.

Mean absolute error over the ten hand points: 0.218 for the global pool with the weight
cap (best), 0.251 for best-weapon, 0.343 for uniform.

## 3. What is left

The tilt is inside every weapon: late hands still offer weight-1 cards from 11 different
weapons (21 of 78 late offers). So the pool is not narrowed to a few cards and not narrowed
to a few weapons. The missing term is a **weight modifier applied to single cards inside
the pool**, and the draw code reads the weights as they are
(`docs/drawtiers-2026-12-11.md`, `docs/finalcard-2026-12-11.md`).

That is the last open candidate. A phone session cannot settle it: more hands change the
precision of the curve, not the code that produces it.

## 4. Reproduce

```
py -3 recon/weaponpool.py
py -3 recon/weaponpool.py --json kb/weaponpool-2026-12-11.json
```

The script counts distinct weapons per hand, replays the six runs under both caps, and
scores three weapon-first rules against the observed per-hand curve. Exit 0; data in
`kb/weaponpool-2026-12-11.json`.
