# Knowledge-base schema

The extractor's only job is to fill this. The advisor's only input is this.
Keeping them separate means a game patch breaks extraction, not the advisor.

## `kb/upgrades.json`

```json
{
  "game": { "package": "com.example.game", "version": "1.2.3", "engine": "unity-il2cpp" },
  "extracted_at": "2026-11-22T00:00:00Z",
  "sources": [
    { "kind": "dump.cs", "path": "dump.cs", "sha256": "..." },
    { "kind": "asset",   "path": "sharedassets0.assets", "sha256": "..." }
  ],
  "upgrades": [
    {
      "id": "upg_crit_master",
      "name": "Critical Mastery",
      "rarity": "rare",
      "tags": ["crit", "offense"],
      "text": "Critical strikes deal 25% more damage.",
      "short_text": null,
      "props": [ { "id": 220, "prop": "DmgAddPer", "value": 50 } ],
      "buffs": [ { "id": 1300, "registered": true, "type_id": null,
                   "type_name": "TwinLaser_Damage", "params": {} } ],
      "ops": [ { "stat": "damage", "mode": "mul", "value": 1.5 } ],
      "max_stacks": 3,
      "weight": 12,
      "unlock": { "min_level": 5, "requires": ["upg_crit_1"] },
      "evidence": [
        { "field": "ops",  "source": "dump.cs:4123", "confidence": "observed" },
        { "field": "name", "source": "assets/sharedassets0.assets:path_id=88", "confidence": "observed" },
        { "field": "weight", "source": "inferred from 200 rolls", "confidence": "inferred" }
      ]
    }
  ]
}
```

## Rules

1. **Every field carries evidence.** `confidence` is `observed` (read from the
   file), `derived` (computed from observed values), or `inferred` (guessed,
   sampled, or OCR'd). An upgrade with an `inferred` `ops` entry is not
   trustworthy for advice and the advisor must flag it.

2. **`ops` uses the engine's stat names, mapped to the model's stat names.**
   The mapping lives in `kb/statmap.json` and is the one place a human decides
   "attack speed" means `attack_speed`. Unmapped stats are dropped, not
   guessed.

   Two fields carry the same information at different depths, on purpose:

   * `props` is what the engine says: the game's own property name and the raw
     delta (`{"id": 220, "prop": "DmgAddPer", "value": 50}`), named out of the
     shipped `BattlePropEnum` (`kb/enums.json`). Always published — it is
     observed, and it is what makes a card readable.
   * `ops` is only what the model can price. An entry with `"model": null` in
     `kb/statmap.json` is dropped here. A card whose whole effect is unpriced
     carries `"ops": []` and scores 0 — the advisor saying "I cannot price
     this", not inventing a number.

   `buffs` records `_attachBuffs` the same way: the id, whether it is registered
   in the engine's buff table, its `BattleBuffTypeEnum` name when the entry has a
   `_type`, and its params **raw** — param sub-slot names are not established.

3. **`weight` is either read from the game's weight table or measured.**
   Measured = count occurrences over N rerolls, with N recorded. Never a
   number someone "feels" is right.

4. **`max_stacks` matters.** The advisor must stop recommending a stat at cap;
   a KB without stack limits gives advice that becomes wrong mid-run.

5. **`unlock` is separate from `weight`.** Locked content is invisible in-game
   but present in the data — that is exactly what the Oracle is for.

## Where each field comes from, per engine

| Engine | Schema (`ops`, types) | Content (`name`, `text`, `weight`) |
|---|---|---|
| Unity IL2CPP | `Il2CppDumper` → `dump.cs` | `AssetRipper` on the asset bundles |
| Unity Mono | `Assembly-CSharp.dll` (ILSpy) | `AssetRipper` |
| Construct 2/3 | `.c3p` / `data.js` (plain JS) | same file — read directly |
| Cocos2d-x | `libcocos2d.so` + JS/Lua assets | same assets |
| Native | Ghidra/objdump on `.so` | strings + struct layouts |

The point of the table: **IL2CPP dumping alone never produces a usable KB.**
It supplies the left column. The right column — the actual upgrades — comes
from the assets. A plan that skips the asset step produces a schema with no rows.

## Heuristic false positives

`recon/probe.py` matches byte substrings, so a `frida` hit can come from an
unrelated library or a test fixture (observed on `io.heckel.ntfy`, a
non-obfuscated open-source app). Treat protection hits as *leads to verify*,
not verdicts.
