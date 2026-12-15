# Panel check: 12 frames against the transcription (2026-12-11)

Purpose: find hand-transcription errors in `docs/draw-sample-2026-12-11.md`.
The owner is away and there is no phone access. Only repo files were used.

Method: each original PNG in `local-only/agent-play/panels/runN/` was copied to a
900 px wide image in `D:/cache/tmp/pancheck/` (outside the repo) so it could be
opened. The originals are unchanged. The reader read the three names, top to bottom,
and the `New` tag.

| panel | names in the doc | names on the frame | match | note |
|---|---|---|---|---|
| run1 hand 3 | Beam, Mortar, Focus Laser | Beam, Mortar, Focus Laser | yes | all three tagged New; HUD LV.4 |
| run1 hand 8 | Beam Amplification, Rapid Barrage, Explosion Spread | Beam Amplification, Rapid Barrage, Explosion Spread | yes | no New tag; HUD LV.9 |
| run2 hand 2 | Flame Missile, Traction Field, Lightning Bomb | Flame Missile, Traction Field, Lightning Bomb | yes | all three tagged New; HUD LV.3 |
| run2 hand 10 | Penetrator Upgrade, Field Duration, Field Expansion | Penetrator Upgrade, Field Duration, Field Expansion | yes | no New tag; HUD LV.11 |
| run3 hand 1 | Piercing Bullet, Firewheel, Bullets Boost | Piercing Bullet, Firewheel, Bullets Boost | yes | New on Firewheel only; HUD LV.2 |
| run3 hand 6 | Dart Boost, Dart Salvo, Volley Shot | Dart Boost, Dart Salvo, Volley Shot | yes | no New tag; HUD LV.7 |
| run4 hand 4 | Dense Matrix, Focus Laser, Traction Field | Dense Matrix, Focus Laser, Traction Field | yes | New on Focus Laser and Traction Field; HUD LV.5 |
| run4 hand 9 | Efficient Laser, Dense Matrix, Field Duration | Efficient Laser, Dense Matrix, Field Duration | yes | no New tag; HUD LV.10 |
| run5 hand 5 | Penetrator Upgrade, Dart Salvo, Additional Sweep | Penetrator Upgrade, Dart Salvo, Additional Sweep | yes | no New tag; Additional Sweep has a Chain tag; HUD LV.6 |
| run5 hand 9 | Volley Shot, Multiple Blast, Field Expansion | Volley Shot, Multiple Blast, Field Expansion | yes | no New tag; HUD LV.10 |
| run6 hand 3 | Wide Field, Focus Laser, Singularity Fission | Wide Field, Focus Laser, Singularity Fission | yes | New on Focus Laser only; HUD LV.4 |
| run6 hand 8 | Disruption Force, Extended Field, Merge DMG Boost | Disruption Force, Extended Field, Merge DMG Boost | yes | no New tag; Disruption Force has a Chain tag; HUD LV.9 |

Verdict: **12 of 12 panels match** on the three names, their order and the New flag.
No transcription error found in this sample.

Two side notes, not errors:

* Some cards carry a second tag, **Chain**, on the lower right. The doc does not record
  it. It does not change any name, order or weight in the table.
* The HUD level on every frame is the doc level: hand number plus one (hand 1 is LV.2).
