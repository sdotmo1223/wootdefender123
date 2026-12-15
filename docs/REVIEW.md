# Review — what is proven, what was corrected, what is assumed

A self-audit of this repository's claims, graded by how each one can be re-checked.
If a claim here is wrong, the row tells you which command falsifies it.

Grades:
- **PROVEN** — a command in this repo reproduces it from the shipped payload or a
  hashed frame.
- **MEASURED** — observed on this device with recorded numbers, not re-runnable
  without the game.
- **ASSUMED** — a modelling or naming choice, stated so it can be attacked.

## 1. Corrections already made (the record is not clean, and that is logged)

| # | Earlier claim | What is true | How it was caught |
|---|---|---|---|
| 1 | "PairIP is active" (Phase 0) | False. `libpairipcore.so` is absent from all 23 libs; the `pairip` string is leftover. | library inventory + metadata magic |
| 2 | "The 53 property ids have no name mapping anywhere in the payload" | False. `_enums.lua` ships `BattlePropEnum`, 163 names → ids, covering **53/53**. | `python recon/enums.py` |
| 3 | "Tapping an Elite Loot orb shows a name label" | False. The reveal is **card art only**; no name is ever printed on that screen. Thumbnail-scale misread, corrected at full resolution. | `local-only/agent-play/20261211T114647Z_after-elite-loot.png` (gitignored) |
| 4 | "Save frames when the scene changes" | Wrong inversion. A 60 fps battle changes every frame: 184 frames / 222 MB in 7 minutes. Correct rule is a **low-delta streak** (panel 0.02–0.90 vs battle 5.4–34.0). | measured on 254 frames |
| 5 | "Reveal, then Confirm, so the prediction is pre-commit" | False. One tap commits; there is no confirm step. Predictions on an orb grid are necessarily made from the post-tap frame. | owner correction during live play |
| 6 | "The eligible pool is the cards of the weapons you hold" | Incomplete. A weapon's own card is an **acquisition** card and is offered even for weapons not held (`Thunder Core — New` beside rogue cards of held weapons), and every run holds the base weapon **Turret**. With both rules added, **9/9** distinct offers observed over 25 minutes are eligible. | `engine/pool.py` + live offers |

## 2. PROVEN claims

| Claim | Command |
|---|---|
| Payload is LuaJIT BCDUMP v2 and every record parses byte-exactly | `python recon/ljparse.py --check` → 1562/1562, 0 failed |
| All five enum tables exist and cover every id the cards use | `python recon/enums.py` → 53/53 props, 23/23 buffs, 0 unmapped |
| Card configs extract exactly (264 cards, 499 rouge entries) | `python recon/kbextract.py` |
| Localization resolves through a verified bijection | `python recon/l10n.py` → 3,480 strings, 3,480 SIDs, bijection verified |
| The KB is generated and schema-valid | `python recon/emit_kb.py` then `python engine/test_score.py` → 40 assertions, exit 0 |
| Every published `property` name exists in `BattlePropEnum` | `engine/kb.py:validate()` (runs inside the test) |
| The draw prior contains the cards a real hand offered | `python engine/pool.py --weapons "Focus Laser,Mortar"` → 39 eligible, incl. Laser Boost / Landmine / Multiple Blast |
| Decision panels are separable from battle frames by luma delta | `python engine/collect.py` log lines (mean/max per frame) |
| Orb detection isolates a revealed orb and rejects bullets/UI | `python engine/art.py scan FRAME` → 1 orb on the reveal frame, 0 on battle frames |

## 3. MEASURED claims (device-dependent, numbers recorded)

- `screencap` over wireless adb works on this game; no secure flag.
- Frame deltas: battle 5.4–34.0, panel 0.02–0.90 (mean, 64×36 grayscale).
- PNG size as a screen-class proxy: battle 1–2 MB, panel 300–800 KB, transition ~34 KB.
- 72 of 264 cards show a priced effect; the other 192 score exactly 0.
- A reviewed live panel: `Laser Boost` +0.547, `Landmine` unpriced, `Multiple Blast` +0.716 (its bullet is now priced).
- Weapon trees, weight-aware, all priced terms (`python engine/weaponrank.py`): Power Singularity +50% per draw, Mortar +48%, Flame Missile +46%, Turret +38%, Thunder Core +37%, Phantom Dart +29%, Traction Field +27%, Lightning Bomb +24%, Focus Laser +21%, Firewheel +20%, Distortion Field +17%, Beam +15%, Matrix Drone +7%.

## 4. ASSUMED — attack these first

1. **Elite Loot draws from the same rogue pool as level-up offers.**
   **Partly proven.** Under the corrected eligibility rule (held weapons + acquisition
   cards + the base Turret), all 9 distinct cards offered in 25 minutes of play are
   eligible, including both loot-grid and level-up panels. Still unproven: that the
   *loot grid* and the *level-up panel* sample identically. Falsifier: a loot card
   outside the eligible set.
2. **`_weaponWeightMultiplier` defaults to 1.**
   The prior treats all held weapons as multiplier 1. If the god weapon carries a
   large multiplier, the relative odds shift. Falsifier: observed loot frequency
   diverging from the printed percentages over ~50 taps.
3. **`DmgAddPer` behaves as a plain damage multiplier.**
   The engine has several damage buckets (`DmgAdd` 200, `DmgFinalAddPer` 210,
   `DmgAddMain` 221, `DmgAddAfterHit` 225). Treating `DmgAddPer` as multiplicative
   is right for one card and wrong where two buckets combine, which is not decoded.
4. **`_type` is the weapon id.**
   Consistent across all 264 cards and the weapon cards' own ids, but never
   confirmed against a runtime value.
5. **Orb position may encode draw order.**
   The draw group is sorted by card id before selection. Whether the *visual* orb
   slots preserve that order is untested — the experiment in §6 settles it.

## 5. Known gaps (not papered over)

- **192 of 264 cards are unpriced.** Names and values are published; the model has
  no term for cooldown, duration, proc chance, element damage or the per-weapon
  escape hatches. Salvo, penetration and radius are priced as of statmap v2.
- **13 cards have no localization entry** in the shipped data (ids 192, 371, 471,
  571, 671, 771, 823, 871, 971, 1071, 1171, 1271, 1371).
- **`max_stacks` is null everywhere** — `_selectMax` and `_id` are absent from every
  card table while `initOriginPool` reads them; the read appears to be dead code on
  this build. No cap is published.
- **`prev_rouge_card` / `unlock_weapon_cards` `{ref: _NNNN}`** still point into
  `duplicate_define.lua`'s dedup table, unresolved.
- **Elite Loot pre-selection reveal is out of reach with the access this phone has.**
  The 16-bit LCG in `BattleRandomLib` is seeded from the server's match-start `ms.seed`;
  the on-screen seed display is dead code (nothing writes `_tmpSeed`); and the state at
  loot time depends on an unbounded number of earlier draws. Reading the ids needs
  root/Frida (bootloader locked, no `su`), injecting needs a repack and a re-sign, and a
  MITM needs cert pinning patched.

## 6. The next experiment (one line, testable)

Tap the **top-left** orb every round for ~10 rounds and record what it reveals.
If the revealed ids are consistently the minimum of the five on offer, the draw
order survives into the visual slots and per-orb ranking becomes possible from the
prior alone. If not, the position model is dead and the prior stays a set-level
estimate.

## 7. How to reproduce the whole chain from a fresh clone

```powershell
# needs the 8.1.1 splits in apk/ and the extracted payload in extract/ (not committed)
python recon/ljparse.py --check          # 1562/1562
python recon/enums.py                    # 53/53 props, 23/23 buffs
python recon/l10n.py                     # 3,480 strings, bijection verified
python recon/emit_kb.py                  # regenerates kb/upgrades.json
python engine/test_score.py              # 40 assertions, exit 0
python engine/catalog.py                 # kb/cards.html
python engine/weaponrank.py              # weapon trees, every priced term
python engine/pool.py --weapons "Focus Laser,Mortar"
```
