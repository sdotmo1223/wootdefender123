# Cycle report, 2026-12-11: offline only

This window had **no phone access**. Everything below comes from files already in the
repo and the 56-hand sample. No adb command, no scrcpy session, no tap ran. Nothing is
committed or pushed.

Workstreams: statistics (`recon/power.py`), eligibility replay (`recon/poolcheck.py`),
`originMax` decode (`docs/originmax-2026-12-11.md`), cap fit (`recon/fitcap.py`), pool
filter decode (`recon/unlockfit.py`), pool-size estimate (`recon/poolexp.py`), empirical
mix table (`recon/mixbyhand.py`), and a 12-panel visual check
(`docs/panel-check-2026-12-11.md`).

## 1. Answer: how many hands

| Claim | Hands | Runs | Have |
|---|---|---|---|
| whole-run share to +-10 pp | 33 | 4 | yes, at +-7.5 pp |
| whole-run share to +-5 pp | 129 | 14 | no |
| whole-run share to +-3 pp | 356 | 38 | no |
| late share (hands 6+) to +-5 pp | 101 late hands | 23 | no |
| one level to +-10 pp | 32 hands at that level | 32 | no |

The 168 cards carry about **102 independent cards** of information (design effect 1.65,
hand-cluster bootstrap 39-58%). So the current answer is "about half", with a range of
+-7.5 points, not a precise number.

**No hand count fixes a missing model term.** The sample measures what the pool
produces; it cannot name the rule that builds it. That is the limit hit this window.

## 2. What holds up

* Whole run: **48.8%** weight 3 (82/168), 95% Wilson **41.4-56.3%**; cluster
  bootstrap **39.3-58.3%**.
* Hands 1-5: **27.8%** (19.6-37.8). Hands 6+: **73.1%** (62.3-81.7). Hands 7-10:
  **75.0%** (62.8-84.2).
* **78% is a late-hand number, not a run number.** Both late intervals contain it; the
  whole-run interval does not.
* **A taken weight-1 card never came back: 0 of 23. A taken weight-3 card came back
  9 times of 30 offers.** Those 9 offers are **8 distinct cards** (Beam Amplification
  returned twice). On the card table [[0, 23], [8, 22]] a two-sided Fisher exact test
  gives **p = 0.0072**. Counting offers instead of cards gives [[0, 23], [9, 21]] and
  p = 0.0034.
* **The stack cap is per card and at least 2.** No card was offered after two takes in
  the same run (0 of 5 second-takes), which is consistent with a cap of 2 but does not
  prove it.
* **Ownership gate holds**: 0 of 168 offers broke it. No "New" card appeared for a
  weapon already owned. Mean eligible pool 88.7 cards per hand (55-110).
* **The start loadout is Turret + Distortion Field**, forced by the data in all six runs.
* **The transcription is clean**: 12 of 12 checked panels match the table on names,
  order and the New flag, and the HUD level is hand number + 1 on every frame.

## 3. What broke

The decoded model does not reproduce the curve. Every variant is nearly flat and low:

| Model variant | hand 1 | hand 10 | overall |
|---|---|---|---|
| no stack cap | 0.23 | 0.31 | 28.3% |
| cap 2 | 0.23 | 0.27 | 26.6% |
| cap = card weight (1 / 2 / 3) | 0.45 | 0.53 | 51.4% |
| unlock gate | 0.22 | 0.25 | 24.0% |
| stage gate | 0.20 | 0.22 | 21.4% |
| **observed** | **0.28** | **0.89** | **48.8%** |

Each row comes from a repo script, not a scratch file: no cap, cap 2 and cap = weight
from `recon/fitcap.py`, the two gates from `recon/unlockfit.py`. The numbers are stored
in `kb/fitcap-2026-12-11.json` and `kb/unlock-2026-12-11.json`.

So the fit can match the average by accident (cap = weight gives 51.4% against 48.8%),
but it misses both ends: 17 points too high at hand 1, 36 points too low at hand 10.
The cap is not the missing term; caps 2-5 move the overall share by **1.08 points**
(26.57% at cap 2 to 27.65% at cap 5).
The weight cap is a hypothesis: no module in `extract/` ties the cap to the card weight.

Two decoded gates are real but too small:

* `weapon_grow.lua` expires **72 weight-1 cards** by weapon level. Applying it changes
  the prediction by **0.0 points**.
* All **38 weight-3 cards have `unlock_level` 1 and `stage` 1**, so no card-table gate
  can hold them back early or release them late.

The pool is also not small: late hands show **38 distinct cards in 78 offers**, and 154
of the 205 eligible cards were never seen. A tiny late pool would repeat cards far more
than 9 times in 168 offers. So the pool is broad, but its weights are heavily tilted to
weight 3 late. That tilt is not in any term we have decoded.

The honest reading: the real pool is narrower than "every card of every owned weapon",
and the missing rule is a **filter or weight modifier we have not found**, not the cap
and not the ownership gate.

## 4. Answer to "can we describe which cards show up?"

**Yes for the mix, no for the name.**

* Usable now: at LV.2-4 a hand almost always holds a new weapon (6 of 6 at each level);
  by LV.7-9 new weapons are 1 in 6 hands; at LV.10-11 none. By LV.10-11, 87-89% of
  offered cards are weight 3 (LV.9 is 77.8%), and a hand holds at least one weight-3 card in 92% of
  late hands (75.9-97.9%). Table: `docs/what-shows-up-2026-12-11.md`.
* Not usable now: the odds of one named card. The model's candidate set is about four
  times too broad, so its per-card odds are wrong by a factor we cannot yet estimate.

## 5. Next steps, cheapest first

1. **Decode the `defender_upgrade` join key.** `_rouge = 0.5` sits on 34 rows (a
   halving) and `_rougeDelete` on 7 rows, but the dump carries no key. **Done: the key is
   the row's position, 1..200, and `_rouge` is read only as a minimum level, never as a
   weight.** It moves the prediction by 0.0 points. Result:
   `docs/rouge-join-2026-12-11.md`, test: `recon/rougejoin.py`.
2. **Read `_battle_draw_fix_group = [1, 2, 1, 3]` and `_battle_rogue_config10001 =
   [108, 126, 125, 50]`.** Both can force named cards into a hand; neither has a reader
   yet. A forced card would look exactly like the late weight-3 tilt.
3. **Test the god-weapon multiplier.** `mult` is undivided for the god weapon and
   divided by `stage + 1` for every other weapon. **Done: it does not explain the tilt.**
   Distortion Field is 16.7% of late offers and 76.9% of its own offers there are weight 3,
   close to the 73.1% of the whole late pool; the tilt sits inside every weapon (median
   75%). With an infinite boost the model reaches only 34.8% (cap 3) or 61.8% (cap = weight)
   at hand 10, against 88.9% observed. Result: `docs/god-2026-12-11.md`, test:
   `recon/godfit.py`.
4. **Only then more hands.** About 129 hands gives the whole-run share to +-5 points;
   about 20 second-takes with no third offer would settle cap 2 versus 3 or more.

## 6. Files this cycle

New: `recon/power.py`, `recon/poolcheck.py`, `recon/fitcap.py`, `recon/unlockfit.py`,
`recon/poolexp.py`, `recon/mixbyhand.py`, `kb/pool-check-2026-12-11.json`,
`kb/fitcap-2026-12-11.json`, `kb/unlock-2026-12-11.json`,
`docs/draw-power-2026-12-11.md`, `docs/originmax-2026-12-11.md`,
`docs/filter-2026-12-11.md`, `docs/poolexp-2026-12-11.md`,
`docs/what-shows-up-2026-12-11.md`, `docs/panel-check-2026-12-11.md`, this report.

Everything ran with `py -3` and exited 0. No file outside the repo was left behind; the
panel check made copies in `D:/cache/tmp/pancheck/` and deleted them, and the planning
scripts in `D:/cache/tmp/` were deleted at the end of the window.
