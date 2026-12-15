# What a level-up hand shows, by level (2026-12-11)

The owner's question: as a run goes from level 2 to level 11, what will the hand show?
This page answers with the 56 observed hands only. It does not use the draw model,
because the model predicts a flat share and the game does not.

Data: `kb/draw-sample-2026-12-11.json`, 6 runs, 56 hands, 168 cards, always taking the
top card. Reproduce with `py -3 recon/mixbyhand.py`.

A **weight-3 card** is one of the 38 strong upgrade cards. A **new weapon** is a card
that adds a weapon to the build. Every interval is a 95% Wilson interval.

## The table

| level | hand | weight-3 cards | 95% CI | one or more weight-3 | mean weight-3 of 3 |
|---|---|---|---|---|---|
| LV.2 | 1 | 27.8% (5/18) | 12.5-50.9% | 4 of 6 hands | 0.83 |
| LV.3 | 2 | 22.2% (4/18) | 9.0-45.2% | 4 of 6 | 0.67 |
| LV.4 | 3 | 16.7% (3/18) | 5.8-39.2% | 3 of 6 | 0.50 |
| LV.5 | 4 | 27.8% (5/18) | 12.5-50.9% | 3 of 6 | 0.83 |
| LV.6 | 5 | 44.4% (8/18) | 24.6-66.3% | 5 of 6 | 1.33 |
| LV.7 | 6 | 66.7% (12/18) | 43.7-83.7% | 6 of 6 | 2.00 |
| LV.8 | 7 | 55.6% (10/18) | 33.7-75.4% | 5 of 6 | 1.67 |
| LV.9 | 8 | 77.8% (14/18) | 54.8-91.0% | 5 of 6 | 2.33 |
| LV.10 | 9 | 86.7% (13/15) | 62.1-96.3% | 5 of 5 | 2.60 |
| LV.11 | 10 | 88.9% (8/9) | 56.5-98.0% | 3 of 3 | 2.67 |

New weapons, by level:

| level | cards that are new weapons | a hand holds a new weapon |
|---|---|---|
| LV.2 | 61.1% | 6 of 6 |
| LV.3 | 66.7% | 6 of 6 |
| LV.4 | 77.8% | 6 of 6 |
| LV.5 | 50.0% | 4 of 6 |
| LV.6 | 33.3% | 3 of 6 |
| LV.7 | 11.1% | 1 of 6 |
| LV.8 | 16.7% | 1 of 6 |
| LV.9 | 11.1% | 1 of 6 |
| LV.10 | 0.0% | 0 of 5 |
| LV.11 | 0.0% | 0 of 3 |

## Early and late

| hands | weight-3 | new weapon | at least one weight-3 |
|---|---|---|---|
| 1-5 (30 hands) | 27.8% [19.6-37.8%] | 57.8% [47.5-67.5%] | 63.3% [45.5-78.1%] |
| 6-10 (26 hands) | 73.1% [62.3-81.7%] | 9.0% [4.4-17.4%] | 92.3% [75.9-97.9%] |

So the honest one-line description is: **the first five hands deal new weapons, and from
level 7 on the hand is nearly all upgrades, usually two or three strong ones.**

## Which weapons appear

Offers per weapon, top three:

* hands 1-5: Turret 10, Power Singularity 9, Matrix Drone 9. 13 weapons appear.
* hands 6+: Turret 15, Distortion Field 13, Beam 9. 11 weapons appear.

Turret is the most offered weapon in both halves. That fits the earlier finding that
Turret and Distortion Field are in the start loadout of every run: they are owned from
hand 1, so their cards are always eligible.

## The table to use at the table

| level | expect weight-3 of 3 | chance the hand holds a new weapon |
|---|---|---|
| LV.2 | about 1 | high (~100%) |
| LV.3 | about 1 | high (~100%) |
| LV.4 | 0 to 1 | high (~100%) |
| LV.5 | about 1 | about 2 in 3 |
| LV.6 | 1 to 2 | about 1 in 2 |
| LV.7 | 2 | about 1 in 6 |
| LV.8 | 2 | about 1 in 6 |
| LV.9 | 2 to 3 | about 1 in 6 |
| LV.10 | 2 to 3 | near 0 |
| LV.11 | 3 | near 0 |

## What this table cannot say

* It describes **the top-card rule**. Always taking the top card changes what comes
  later, so a different pick order can move these numbers a little.
* It has **6 runs**. Hands in one run are linked, so the 168 cards carry about 102
  independent cards of information.
* Levels 10 and 11 rest on **5 hands and 3 hands**. Their high numbers are the weakest
  cells in the table.
* It says nothing about **which named card** appears. For that, the pool model needs the
  stack cap and the filter, and the model still under-predicts the late rise.
* It is **one stage, one account, one mode**. Crisis Zone tilts weapon odds by circle
  and was never observed.
