# Six battles, 56 hands: is the weight-3 share really 78%?

Date: 2026-12-11. Stage: **Normal 26**. Display: a private display (scrcpy `--new-display`), never the owner's screen.
Account: `UserWdvH9k`, level 42. Start state: the same owned weapons for every battle.

## Answer

No. Across six battles the weight-3 share is **49% (82 of 168 cards)**, not 78%.
It is also not a constant 33%. It **changes during a run**:

| hands | weight-3 cards | share |
|---|---|---|
| 1-5 | 25 of 90 | **28%** |
| 6-10 | 57 of 78 | **73%** |

Early hands offer mostly new weapons. A new-weapon card has weight 1. Late hands offer mostly upgrades. An upgrade card usually has weight 3.
The earlier 7-of-9 result was not wrong. It measured the late part of a run. It is not the whole draw.

## Method

* Six battles, the same stage, the same start. One rule per hand: **take the top card**.
* One blind Elite Loot pick per battle when that panel showed. Its ad button was never touched. No purchase was made.
* `engine/handrun.py` watched the private display, saved every level-up panel, and tapped only inside the card rows, and only after a banner check.
* `recon/nextrun.py` moved the game from the Defeat screen or the Elite Loot panel to the next battle.
* `recon/handsheet.py` made contact sheets for reading. `recon/handsample.py` joined the names with `kb/upgrades.json`.

Reproduce:

```bash
python engine/handrun.py --display 7 --out local-only/agent-play/panels/run1
python recon/nextrun.py --display 7
python recon/handsample.py --hands local-only/agent-play/hands-2026-12-11.json \\
       --out kb/draw-sample-2026-12-11.json --md table.md
```

## Result

Weight counts: **79 weight 1, 7 weight 2, 82 weight 3**.

* Exact two-sided binomial test against 33%: **p = 3.7e-5**.
* Exact two-sided binomial test against 78%: **p = 1.5e-16**.
* New-weapon cards: 59, all weight 1.
* Upgrade cards: 109, of which 82 are weight 3 (75%).
* 13 of 56 hands held no weight-3 card: 11 early hands, and 2 late ones (run4 hand 7
  and run4 hand 8).

The **weight-3 share by hand number**:

| hand | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| share | 5/18 | 4/18 | 3/18 | 5/18 | 8/18 | 12/18 | 10/18 | 14/18 | 13/15 | 8/9 |

## Why the share moves

`battle_rouge_card.lua` gives 38 cards weight 3 and 224 cards weight 1 (2 cards have weight 2). The panel does not show the weight: every card in the sample shows the same badge, so the weight comes from the card table, matched by name.

A "New" card adds a weapon. Once you own that weapon, the card leaves the pool. In hands 1-4, 46 of 72 cards (64%) were new weapons, and every new-weapon card is weight 1. That is why those hands sit near 24%.

From hand 6 on, only 7 of 78 cards (9%) were new weapons. The upgrade cards take their place, and the share rises to about 73%.

## What is still open

* `originMax` (the stack cap) is empty in the card table on all 264 cards, so `ceil(weight x (originMax - taken) x mult)` cannot be computed yet. The rise in the table matches "the taken card leaves the pool", not a chosen multiplier.
* The pool filter is not decoded. This sample shows which cards came out, not which cards were refused.
* One rule, one stage, one session. Hands in a run are not independent: the run shares one build and one pool.

## Hands

Each row is one level-up panel. The first hand of a run is LV.2 (the run starts at LV.1). "new" marks a card that adds a weapon. The weight column is the card table value.

| run | hand | level | cards (weight) | frame |
|---|---|---|---|---|
| run1 | 1 | LV.2 | Piercing Bullet (3), Power Singularity (1, new), Firewheel (1, new) | [PNG](../local-only/agent-play/panels/run1/hand_001.png) |
| run1 | 2 | LV.3 | Piercing Bullet (3), Thunder Core (1, new), Mortar (1, new) | [PNG](../local-only/agent-play/panels/run1/hand_002.png) |
| run1 | 3 | LV.4 | Beam (1, new), Mortar (1, new), Focus Laser (1, new) | [PNG](../local-only/agent-play/panels/run1/hand_003.png) |
| run1 | 4 | LV.5 | Matrix Drone (1, new), Additional Sweep (1), Thunder Core (1, new) | [PNG](../local-only/agent-play/panels/run1/hand_004.png) |
| run1 | 5 | LV.6 | Flame Missile (1, new), Energy Surge (1), Firewheel (1, new) | [PNG](../local-only/agent-play/panels/run1/hand_005.png) |
| run1 | 6 | LV.7 | Beam Amplification (3), Field Expansion (3), Beam Reflection (3) | [PNG](../local-only/agent-play/panels/run1/hand_006.png) |
| run1 | 7 | LV.8 | Random Disturbance (1), Bullets Boost (3), Beam Amplification (3) | [PNG](../local-only/agent-play/panels/run1/hand_007.png) |
| run1 | 8 | LV.9 | Beam Amplification (3), Rapid Barrage (3), Explosion Spread (3) | [PNG](../local-only/agent-play/panels/run1/hand_008.png) |
| run1 | 9 | LV.10 | Volley Shot (2), Stable Energy (3), Flame Boost (3) | [PNG](../local-only/agent-play/panels/run1/hand_009.png) |
| run1 | 10 | LV.11 | Explosion Spread (3), Echo Drone (1), Field Duration (3) | [PNG](../local-only/agent-play/panels/run1/hand_010.png) |
| run2 | 1 | LV.2 | Power Singularity (1, new), Flame Missile (1, new), Random Disturbance (1) | [PNG](../local-only/agent-play/panels/run2/hand_001.png) |
| run2 | 2 | LV.3 | Flame Missile (1, new), Traction Field (1, new), Lightning Bomb (1, new) | [PNG](../local-only/agent-play/panels/run2/hand_002.png) |
| run2 | 3 | LV.4 | Phantom Dart (1, new), Focus Laser (1, new), Volley Missile (3) | [PNG](../local-only/agent-play/panels/run2/hand_003.png) |
| run2 | 4 | LV.5 | Spawn Impact (1), Volley Shot (2), Primary Splitting (1) | [PNG](../local-only/agent-play/panels/run2/hand_004.png) |
| run2 | 5 | LV.6 | Piercing Bullet (3), Singularity Fission (1), Ignition (1) | [PNG](../local-only/agent-play/panels/run2/hand_005.png) |
| run2 | 6 | LV.7 | Path Boost (3), Singularity Expansion (3), Impact Reinforcement (1) | [PNG](../local-only/agent-play/panels/run2/hand_006.png) |
| run2 | 7 | LV.8 | Singularity Fission (1), Random Disturbance (1), Merge DMG Boost (3) | [PNG](../local-only/agent-play/panels/run2/hand_007.png) |
| run2 | 8 | LV.9 | Bullets Boost (3), Piercing Bullet (3), Field Expansion (3) | [PNG](../local-only/agent-play/panels/run2/hand_008.png) |
| run2 | 9 | LV.10 | Flame Boost (3), Explosion Spread (3), Field Duration (3) | [PNG](../local-only/agent-play/panels/run2/hand_009.png) |
| run2 | 10 | LV.11 | Penetrator Upgrade (3), Field Duration (3), Field Expansion (3) | [PNG](../local-only/agent-play/panels/run2/hand_010.png) |
| run3 | 1 | LV.2 | Piercing Bullet (3), Firewheel (1, new), Bullets Boost (3) | [PNG](../local-only/agent-play/panels/run3/hand_001.png) |
| run3 | 2 | LV.3 | Phantom Dart (1, new), Field Expansion (3), Matrix Drone (1, new) | [PNG](../local-only/agent-play/panels/run3/hand_002.png) |
| run3 | 3 | LV.4 | Matrix Drone (1, new), Lightning Bomb (1, new), Flame Missile (1, new) | [PNG](../local-only/agent-play/panels/run3/hand_003.png) |
| run3 | 4 | LV.5 | Traction Field (1, new), Mortar (1, new), Lightning Bomb (1, new) | [PNG](../local-only/agent-play/panels/run3/hand_004.png) |
| run3 | 5 | LV.6 | Drone Assault (3), Rapid Barrage (3), Dense Matrix (3) | [PNG](../local-only/agent-play/panels/run3/hand_005.png) |
| run3 | 6 | LV.7 | Dart Boost (3), Dart Salvo (3), Volley Shot (2) | [PNG](../local-only/agent-play/panels/run3/hand_006.png) |
| run3 | 7 | LV.8 | High Power Field (3), Bullet Explosion (1), Rapid Barrage (3) | [PNG](../local-only/agent-play/panels/run3/hand_007.png) |
| run3 | 8 | LV.9 | Dense Matrix (3), Field Duration (3), Rapid Barrage (3) | [PNG](../local-only/agent-play/panels/run3/hand_008.png) |
| run3 | 9 | LV.10 | Drone Assault (3), Penetrator Upgrade (3), Bullets Boost (3) | [PNG](../local-only/agent-play/panels/run3/hand_009.png) |
| run3 | 10 | LV.11 | Dart Boost (3), Piercing Bullet (3), Wide Field (3) | [PNG](../local-only/agent-play/panels/run3/hand_010.png) |
| run4 | 1 | LV.2 | Piercing Bullet (3), Volley Shot (2), Phantom Dart (1, new) | [PNG](../local-only/agent-play/panels/run4/hand_001.png) |
| run4 | 2 | LV.3 | Matrix Drone (1, new), Field Amplification (3), Random Disturbance (1) | [PNG](../local-only/agent-play/panels/run4/hand_002.png) |
| run4 | 3 | LV.4 | Piercing Bullet (3), Phantom Dart (1, new), Traction Field (1, new) | [PNG](../local-only/agent-play/panels/run4/hand_003.png) |
| run4 | 4 | LV.5 | Dense Matrix (3), Focus Laser (1, new), Traction Field (1, new) | [PNG](../local-only/agent-play/panels/run4/hand_004.png) |
| run4 | 5 | LV.6 | Field Amplification (3), Focus Laser (1, new), Traction Field (1, new) | [PNG](../local-only/agent-play/panels/run4/hand_005.png) |
| run4 | 6 | LV.7 | Bullets Boost (3), Beam (1, new), Lightning Bomb (1, new) | [PNG](../local-only/agent-play/panels/run4/hand_006.png) |
| run4 | 7 | LV.8 | Traction Field (1, new), Beam (1, new), Mortar (1, new) | [PNG](../local-only/agent-play/panels/run4/hand_007.png) |
| run4 | 8 | LV.9 | Focus Laser (1, new), Beam (1, new), Contact Pulse (1) | [PNG](../local-only/agent-play/panels/run4/hand_008.png) |
| run4 | 9 | LV.10 | Efficient Laser (3), Dense Matrix (3), Field Duration (3) | [PNG](../local-only/agent-play/panels/run4/hand_009.png) |
| run5 | 1 | LV.2 | Mortar (1, new), Firewheel (1, new), Power Singularity (1, new) | [PNG](../local-only/agent-play/panels/run5/hand_001.png) |
| run5 | 2 | LV.3 | Phantom Dart (1, new), Volley Shot (2), Field Amplification (3) | [PNG](../local-only/agent-play/panels/run5/hand_002.png) |
| run5 | 3 | LV.4 | Beam (1, new), Lightning Bomb (1, new), Matrix Drone (1, new) | [PNG](../local-only/agent-play/panels/run5/hand_003.png) |
| run5 | 4 | LV.5 | Stable Energy (3), Multiple Blast (3), Dart Boost (3) | [PNG](../local-only/agent-play/panels/run5/hand_004.png) |
| run5 | 5 | LV.6 | Penetrator Upgrade (3), Dart Salvo (3), Additional Sweep (1) | [PNG](../local-only/agent-play/panels/run5/hand_005.png) |
| run5 | 6 | LV.7 | Impact Enhancement (3), Piercing Bullet (3), Multiple Blast (3) | [PNG](../local-only/agent-play/panels/run5/hand_006.png) |
| run5 | 7 | LV.8 | Charge Activation (1), Multiple Blast (3), Dart Boost (3) | [PNG](../local-only/agent-play/panels/run5/hand_007.png) |
| run5 | 8 | LV.9 | Beam Amplification (3), Dart Salvo (3), Field Expansion (3) | [PNG](../local-only/agent-play/panels/run5/hand_008.png) |
| run5 | 9 | LV.10 | Volley Shot (2), Multiple Blast (3), Field Expansion (3) | [PNG](../local-only/agent-play/panels/run5/hand_009.png) |
| run6 | 1 | LV.2 | Traction Field (1, new), Field Duration (3), Mortar (1, new) | [PNG](../local-only/agent-play/panels/run6/hand_001.png) |
| run6 | 2 | LV.3 | Power Singularity (1, new), Firewheel (1, new), Flame Missile (1, new) | [PNG](../local-only/agent-play/panels/run6/hand_002.png) |
| run6 | 3 | LV.4 | Wide Field (3), Focus Laser (1, new), Singularity Fission (1) | [PNG](../local-only/agent-play/panels/run6/hand_003.png) |
| run6 | 4 | LV.5 | Path Boost (3), Lightning Bomb (1, new), Firewheel (1, new) | [PNG](../local-only/agent-play/panels/run6/hand_004.png) |
| run6 | 5 | LV.6 | Beam (1, new), Merge DMG Boost (3), Lightning Bomb (1, new) | [PNG](../local-only/agent-play/panels/run6/hand_005.png) |
| run6 | 6 | LV.7 | Volley Shot (2), Merge DMG Boost (3), Singularity Fission (1) | [PNG](../local-only/agent-play/panels/run6/hand_006.png) |
| run6 | 7 | LV.8 | Singularity Expansion (3), Bullets Boost (3), Piercing Bullet (3) | [PNG](../local-only/agent-play/panels/run6/hand_007.png) |
| run6 | 8 | LV.9 | Disruption Force (1), Extended Field (3), Merge DMG Boost (3) | [PNG](../local-only/agent-play/panels/run6/hand_008.png) |

The full data, with each card's id and weight: `kb/draw-sample-2026-12-11.json`.
The transcription read from the panels: `local-only/agent-play/hands-2026-12-11.json`.
The panels: `local-only/agent-play/panels/run1` to `run6`, one folder per battle, `hand_001.png` upward.
