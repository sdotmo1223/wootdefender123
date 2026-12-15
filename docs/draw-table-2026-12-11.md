# The draw table: what to expect at each hand (2026-12-11)

Measured from 56 hands (168 offers) in six runs on Normal 26. This page is complete on its own; the scripts only rebuild it.

## How to read it

* **Hand** is the level-up screen number: hand 1 is the first screen, after level 1.
* **Weight-3** is the game's own `_weight` for a card. The card table gives a card weight 1 or 3, and the panel does not show it: every card looks the same on screen, so the weight here comes from the card table, matched by card id. In the pool a weight-3 card is about three times as likely as a weight-1 card.
* **Share** is how often a weight-3 card appeared at that hand, with a 95% range (Wilson interval). The range is the measured error bar. Where it is wide, the sample is small: 5 or 6 hands of 3 cards.
* **Seen in** is how many of that hand's panels offered the card. A card seen once in five hands is not a prediction.
* The panel does show a star badge, but it is not the weight: in the live test a weight-2 card and a weight-3 card both showed one badge star.

## 1. Expected weight-3 share per hand

| hand | hands | weight-3 / offers | share | 95% range |
|---|---|---|---|---|
| 1 | 6 | 5 / 18 | 28% | 12% to 51% |
| 2 | 6 | 4 / 18 | 22% | 9% to 45% |
| 3 | 6 | 3 / 18 | 17% | 6% to 39% |
| 4 | 6 | 5 / 18 | 28% | 12% to 51% |
| 5 | 6 | 8 / 18 | 44% | 25% to 66% |
| 6 | 6 | 12 / 18 | 67% | 44% to 84% |
| 7 | 6 | 10 / 18 | 56% | 34% to 75% |
| 8 | 6 | 14 / 18 | 78% | 55% to 91% |
| 9 | 5 | 13 / 15 | 87% | 62% to 96% |
| 10 | 3 | 8 / 9 | 89% | 56% to 98% |

Early hands offer new weapons, and a new weapon is weight 1. From hand 6 the upgrades take over. The exact path: 28%, 22%, 17%, 28%, 44%, 67%, 56%, 78%, 87%, 89%. The one dip is hand 7, and with six hands it is noise, not a step back. Treat hands 1-4 as one band (17-28%) and hands 6-10 as another (56-89%).

## 2. Where the weight-3 card sits

| hand | slot 1 | slot 2 | slot 3 |
|---|---|---|---|
| 1 | 3/6 | 1/6 | 1/6 |
| 2 | 1/6 | 2/6 | 1/6 |
| 3 | 2/6 | 0/6 | 1/6 |
| 4 | 3/6 | 1/6 | 1/6 |
| 5 | 4/6 | 3/6 | 1/6 |
| 6 | 5/6 | 5/6 | 2/6 |
| 7 | 2/6 | 3/6 | 5/6 |
| 8 | 4/6 | 5/6 | 5/6 |
| 9 | 3/5 | 5/5 | 5/5 |
| 10 | 3/3 | 2/3 | 3/3 |

The game shuffles the three cards before it shows them, so the slot should not matter. Counts are here because a reader asked, not as a rule.

## 3. The cards that appeared, by hand

Every card offered at that hand, with its weight and how many of that hand's panels offered it. Sorted by count, then weight, then name.

**Hand 1** (6 panels)

| card | weapon | weight | seen in |
|---|---|---|---|
| Piercing Bullet | Turret | 3 | 3 of 6 |
| Firewheel | Firewheel | 1 | 3 of 6 |
| Power Singularity | Power Singularity | 1 | 3 of 6 |
| Mortar | Mortar | 1 | 2 of 6 |
| Bullets Boost | Turret | 3 | 1 of 6 |
| Field Duration | Distortion Field | 3 | 1 of 6 |
| Volley Shot | Turret | 2 | 1 of 6 |
| Flame Missile | Flame Missile | 1 | 1 of 6 |
| Phantom Dart | Phantom Dart | 1 | 1 of 6 |
| Random Disturbance | Distortion Field | 1 | 1 of 6 |
| Traction Field | Traction Field | 1 | 1 of 6 |

**Hand 2** (6 panels)

| card | weapon | weight | seen in |
|---|---|---|---|
| Field Amplification | Distortion Field | 3 | 2 of 6 |
| Flame Missile | Flame Missile | 1 | 2 of 6 |
| Matrix Drone | Matrix Drone | 1 | 2 of 6 |
| Phantom Dart | Phantom Dart | 1 | 2 of 6 |
| Field Expansion | Distortion Field | 3 | 1 of 6 |
| Piercing Bullet | Turret | 3 | 1 of 6 |
| Volley Shot | Turret | 2 | 1 of 6 |
| Firewheel | Firewheel | 1 | 1 of 6 |
| Lightning Bomb | Lightning Bomb | 1 | 1 of 6 |
| Mortar | Mortar | 1 | 1 of 6 |
| Power Singularity | Power Singularity | 1 | 1 of 6 |
| Random Disturbance | Distortion Field | 1 | 1 of 6 |
| Thunder Core | Thunder Core | 1 | 1 of 6 |
| Traction Field | Traction Field | 1 | 1 of 6 |

**Hand 3** (6 panels)

| card | weapon | weight | seen in |
|---|---|---|---|
| Focus Laser | Focus Laser | 1 | 3 of 6 |
| Beam | Beam | 1 | 2 of 6 |
| Lightning Bomb | Lightning Bomb | 1 | 2 of 6 |
| Matrix Drone | Matrix Drone | 1 | 2 of 6 |
| Phantom Dart | Phantom Dart | 1 | 2 of 6 |
| Piercing Bullet | Turret | 3 | 1 of 6 |
| Volley Missile | Flame Missile | 3 | 1 of 6 |
| Wide Field | Traction Field | 3 | 1 of 6 |
| Flame Missile | Flame Missile | 1 | 1 of 6 |
| Mortar | Mortar | 1 | 1 of 6 |
| Singularity Fission | Power Singularity | 1 | 1 of 6 |
| Traction Field | Traction Field | 1 | 1 of 6 |

**Hand 4** (6 panels)

| card | weapon | weight | seen in |
|---|---|---|---|
| Lightning Bomb | Lightning Bomb | 1 | 2 of 6 |
| Traction Field | Traction Field | 1 | 2 of 6 |
| Dart Boost | Phantom Dart | 3 | 1 of 6 |
| Dense Matrix | Matrix Drone | 3 | 1 of 6 |
| Multiple Blast | Mortar | 3 | 1 of 6 |
| Path Boost | Power Singularity | 3 | 1 of 6 |
| Stable Energy | Beam | 3 | 1 of 6 |
| Volley Shot | Turret | 2 | 1 of 6 |
| Additional Sweep | Beam | 1 | 1 of 6 |
| Firewheel | Firewheel | 1 | 1 of 6 |
| Focus Laser | Focus Laser | 1 | 1 of 6 |
| Matrix Drone | Matrix Drone | 1 | 1 of 6 |
| Mortar | Mortar | 1 | 1 of 6 |
| Primary Splitting | Phantom Dart | 1 | 1 of 6 |
| Spawn Impact | Power Singularity | 1 | 1 of 6 |
| Thunder Core | Thunder Core | 1 | 1 of 6 |

**Hand 5** (6 panels)

| card | weapon | weight | seen in |
|---|---|---|---|
| Dart Salvo | Phantom Dart | 3 | 1 of 6 |
| Dense Matrix | Matrix Drone | 3 | 1 of 6 |
| Drone Assault | Matrix Drone | 3 | 1 of 6 |
| Field Amplification | Distortion Field | 3 | 1 of 6 |
| Merge DMG Boost | Power Singularity | 3 | 1 of 6 |
| Penetrator Upgrade | Phantom Dart | 3 | 1 of 6 |
| Piercing Bullet | Turret | 3 | 1 of 6 |
| Rapid Barrage | Matrix Drone | 3 | 1 of 6 |
| Additional Sweep | Beam | 1 | 1 of 6 |
| Beam | Beam | 1 | 1 of 6 |
| Energy Surge | Beam | 1 | 1 of 6 |
| Firewheel | Firewheel | 1 | 1 of 6 |
| Flame Missile | Flame Missile | 1 | 1 of 6 |
| Focus Laser | Focus Laser | 1 | 1 of 6 |
| Ignition | Flame Missile | 1 | 1 of 6 |
| Lightning Bomb | Lightning Bomb | 1 | 1 of 6 |
| Singularity Fission | Power Singularity | 1 | 1 of 6 |
| Traction Field | Traction Field | 1 | 1 of 6 |

**Hand 6** (6 panels)

| card | weapon | weight | seen in |
|---|---|---|---|
| Volley Shot | Turret | 2 | 2 of 6 |
| Beam Amplification | Beam | 3 | 1 of 6 |
| Beam Reflection | Beam | 3 | 1 of 6 |
| Bullets Boost | Turret | 3 | 1 of 6 |
| Dart Boost | Phantom Dart | 3 | 1 of 6 |
| Dart Salvo | Phantom Dart | 3 | 1 of 6 |
| Field Expansion | Distortion Field | 3 | 1 of 6 |
| Impact Enhancement | Mortar | 3 | 1 of 6 |
| Merge DMG Boost | Power Singularity | 3 | 1 of 6 |
| Multiple Blast | Mortar | 3 | 1 of 6 |
| Path Boost | Power Singularity | 3 | 1 of 6 |
| Piercing Bullet | Turret | 3 | 1 of 6 |
| Singularity Expansion | Power Singularity | 3 | 1 of 6 |
| Beam | Beam | 1 | 1 of 6 |
| Impact Reinforcement | Flame Missile | 1 | 1 of 6 |
| Lightning Bomb | Lightning Bomb | 1 | 1 of 6 |
| Singularity Fission | Power Singularity | 1 | 1 of 6 |

**Hand 7** (6 panels)

| card | weapon | weight | seen in |
|---|---|---|---|
| Bullets Boost | Turret | 3 | 2 of 6 |
| Random Disturbance | Distortion Field | 1 | 2 of 6 |
| Beam Amplification | Beam | 3 | 1 of 6 |
| Dart Boost | Phantom Dart | 3 | 1 of 6 |
| High Power Field | Traction Field | 3 | 1 of 6 |
| Merge DMG Boost | Power Singularity | 3 | 1 of 6 |
| Multiple Blast | Mortar | 3 | 1 of 6 |
| Piercing Bullet | Turret | 3 | 1 of 6 |
| Rapid Barrage | Matrix Drone | 3 | 1 of 6 |
| Singularity Expansion | Power Singularity | 3 | 1 of 6 |
| Beam | Beam | 1 | 1 of 6 |
| Bullet Explosion | Turret | 1 | 1 of 6 |
| Charge Activation | Turret | 1 | 1 of 6 |
| Mortar | Mortar | 1 | 1 of 6 |
| Singularity Fission | Power Singularity | 1 | 1 of 6 |
| Traction Field | Traction Field | 1 | 1 of 6 |

**Hand 8** (6 panels)

| card | weapon | weight | seen in |
|---|---|---|---|
| Beam Amplification | Beam | 3 | 2 of 6 |
| Field Expansion | Distortion Field | 3 | 2 of 6 |
| Rapid Barrage | Matrix Drone | 3 | 2 of 6 |
| Bullets Boost | Turret | 3 | 1 of 6 |
| Dart Salvo | Phantom Dart | 3 | 1 of 6 |
| Dense Matrix | Matrix Drone | 3 | 1 of 6 |
| Explosion Spread | Flame Missile | 3 | 1 of 6 |
| Extended Field | Traction Field | 3 | 1 of 6 |
| Field Duration | Distortion Field | 3 | 1 of 6 |
| Merge DMG Boost | Power Singularity | 3 | 1 of 6 |
| Piercing Bullet | Turret | 3 | 1 of 6 |
| Beam | Beam | 1 | 1 of 6 |
| Contact Pulse | Matrix Drone | 1 | 1 of 6 |
| Disruption Force | Distortion Field | 1 | 1 of 6 |
| Focus Laser | Focus Laser | 1 | 1 of 6 |

**Hand 9** (5 panels)

| card | weapon | weight | seen in |
|---|---|---|---|
| Field Duration | Distortion Field | 3 | 2 of 5 |
| Flame Boost | Flame Missile | 3 | 2 of 5 |
| Volley Shot | Turret | 2 | 2 of 5 |
| Bullets Boost | Turret | 3 | 1 of 5 |
| Dense Matrix | Matrix Drone | 3 | 1 of 5 |
| Drone Assault | Matrix Drone | 3 | 1 of 5 |
| Efficient Laser | Focus Laser | 3 | 1 of 5 |
| Explosion Spread | Flame Missile | 3 | 1 of 5 |
| Field Expansion | Distortion Field | 3 | 1 of 5 |
| Multiple Blast | Mortar | 3 | 1 of 5 |
| Penetrator Upgrade | Phantom Dart | 3 | 1 of 5 |
| Stable Energy | Beam | 3 | 1 of 5 |

**Hand 10** (3 panels)

| card | weapon | weight | seen in |
|---|---|---|---|
| Field Duration | Distortion Field | 3 | 2 of 3 |
| Dart Boost | Phantom Dart | 3 | 1 of 3 |
| Explosion Spread | Flame Missile | 3 | 1 of 3 |
| Field Expansion | Distortion Field | 3 | 1 of 3 |
| Penetrator Upgrade | Phantom Dart | 3 | 1 of 3 |
| Piercing Bullet | Turret | 3 | 1 of 3 |
| Wide Field | Traction Field | 3 | 1 of 3 |
| Echo Drone | Matrix Drone | 1 | 1 of 3 |

## 4. Cards that recur (hands 6-10)

The most useful list: late hands are the ones you will see most. Only cards offered in two or more late panels are listed.

26 late panels, 78 offers.

| card | weapon | weight | panels offering it |
|---|---|---|---|
| Bullets Boost | Turret | 3 | 5 of 26 |
| Field Duration | Distortion Field | 3 | 5 of 26 |
| Field Expansion | Distortion Field | 3 | 5 of 26 |
| Beam Amplification | Beam | 3 | 4 of 26 |
| Piercing Bullet | Turret | 3 | 4 of 26 |
| Volley Shot | Turret | 2 | 4 of 26 |
| Dart Boost | Phantom Dart | 3 | 3 of 26 |
| Explosion Spread | Flame Missile | 3 | 3 of 26 |
| Merge DMG Boost | Power Singularity | 3 | 3 of 26 |
| Multiple Blast | Mortar | 3 | 3 of 26 |
| Rapid Barrage | Matrix Drone | 3 | 3 of 26 |
| Beam | Beam | 1 | 3 of 26 |
| Dart Salvo | Phantom Dart | 3 | 2 of 26 |
| Dense Matrix | Matrix Drone | 3 | 2 of 26 |
| Flame Boost | Flame Missile | 3 | 2 of 26 |
| Penetrator Upgrade | Phantom Dart | 3 | 2 of 26 |
| Singularity Expansion | Power Singularity | 3 | 2 of 26 |
| Random Disturbance | Distortion Field | 1 | 2 of 26 |
| Singularity Fission | Power Singularity | 1 | 2 of 26 |

## 5. What you can and cannot use this for

**Can use:** the share column. At hand 8, about three of four offers are a weight-3 card (14/18, 77.8%). At hand 7 it is 10/18 (55.6%). Plan the pick around that, not around a card name.

**Cannot use:** a named card. The game draws from a pool of 55 to 110 cards, so a single card holds a small part of it, and no card at one hand number is offered often enough to beat chance.

**The most repeated names** are `Bullets Boost`, `Field Duration`, `Field Expansion`, `Beam Amplification` and `Piercing Bullet`: each showed up in 4 or 5 of the 26 late panels. That is a weak hint, not a forecast. They are all weight 3, so they fit the share column.

**Where the table stops:** it does not say why weight-3 cards get more common with level. The drawing code uses fixed weights, and every static lead is closed (`docs/filter-2026-12-11.md`, `docs/weaponpool-2026-12-11.md`). The numbers are measured, not explained. The ranges are the honest limit: at hand 1 the range is 12% to 51%, so 56 hands pin the early value only loosely.

## 6. Method and limits

* Six runs of Normal 26, top card taken every time, the ad button never used, stopped after hand 10. Five or six hands per level, three of them at hand 10.
* Intervals are Wilson 95%. They treat each offer as independent, which is generous: the six hands at one level come from the same six runs, so the real range is wider than shown.
* Card weight is the game's `_weight` field: 38 cards have weight 3, 224 weight 1, 2 weight 2. Weight-2 cards are not weight 3 and are counted against the share.
* Rebuild with `py -3 recon/drawtable.py`. Source: `kb/draw-sample-2026-12-11.json`.

## 7. Test on the phone (2026-12-11)

One run on SM-S918U, game com.cyberjoy.x3 8.2.0 (129), Normal Stage 26 on a private display. The top row was taken every hand and the ad button was not used. Ten hands, 30 offers. Cards: `kb/drawtest-2026-12-11.json`.

| hand | this table | 95% range | phone run | difference |
|---|---|---|---|---|
| 1 | 28% | 12% to 51% | 0/3 = 0% | -28 pts |
| 2 | 22% | 9% to 45% | 0/3 = 0% | -22 pts |
| 3 | 17% | 6% to 39% | 0/3 = 0% | -17 pts |
| 4 | 28% | 12% to 51% | 3/3 = 100% | +72 pts |
| 5 | 44% | 25% to 66% | 2/3 = 67% | +22 pts |
| 6 | 67% | 44% to 84% | 2/3 = 67% | +0 pts |
| 7 | 56% | 34% to 75% | 3/3 = 100% | +44 pts |
| 8 | 78% | 55% to 91% | 2/3 = 67% | -11 pts |
| 9 | 87% | 62% to 96% | 2/3 = 67% | -20 pts |
| 10 | 89% | 56% to 98% | 3/3 = 100% | +11 pts |

**Early band (hands 1-5):** phone 5/15 = 33%, table 28%.

**Late band (hands 6-10):** phone 12/15 = 80%, table 73%.

**All ten hands:** 57% weight 3, table 49%. Mean difference per hand: 25 points, which is about what three cards per hand can scatter by.

Names: the run offered `Field Expansion` three times, `Rapid Barrage` twice, and `Field Duration`, `Piercing Bullet` and `Bullets Boost` once each. All five are on the repeated-name list in section 4. `Beam Amplification` did not appear. With one run this is a hint that section 4 points the right way, not proof.

The early hands were all new-weapon cards, so the early 0% is the expected start of a run, not a miss: at hand 1 the table range reaches down to 12%.

**Badge:** the star badge on a card did not differ between weight-2 and weight-3 cards (Volley Shot weight 2 and Field Amplification weight 3 both showed one badge star), so the badge does not show the table weight.
