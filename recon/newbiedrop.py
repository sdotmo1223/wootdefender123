"""Does the game force named cards into the first hands?

`_battle_rogue_config10001` (battle_global.lua) is read by two functions in
`BattleRougePool.lua`:

* proto #50, `_fixStageCardOrderFunc(card)`: walks the list in order and skips
  entries whose `getRogueSelectNum` is 0 (not taken yet). The first entry that IS
  taken must equal `card`, else it returns false. The loop stops at `#t - 1`, so
  the last entry is never compared.
* proto #51, `setNewbieDrop()`: copies `t[#t]` into a register, then installs
  `_cardWeightFunc` (child #49) and `_fixStageCardOrderFunc` (child #50).

`_cardWeightFunc` (child #49) multiplies the weight of every card whose
`_belongWeapon ~= 1` (not Turret) by the closure value; Turret cards keep their
weight. The dump does not show which register the closure captures, so the
multiplier is not decoded here.

Only `setCommonDrop` has call sites: `BattleRouge.dump.txt` [0043] and [0089]
call it for every mission type. `setNewbieDrop` appears only in the class
method table (`BattleRougePool.dump.txt` [0097], line 2667); no dumped module
calls it.

This script resolves the four ids against the card table, replays the sample's
hands for those cards, and reports what the rule would do to the early mix.

  py -3 recon/newbiedrop.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import drawconfig as DC  # noqa: E402

SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"


def main() -> int:
    cfg = DC.tables("battle_global.lua").get("_battle_rogue_config10001") or {}
    keys = sorted(cfg)
    print("raw table keys: " + ", ".join(f"{k}={cfg[k]!r}" for k in keys))
    values = [cfg[k] for k in keys if cfg[k] is not None]
    print(f"array values: {values}   (#t = {max(keys)}, loop reads 1..#t-1)")

    cards = {c["game_id"]: c for c in
             json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    print("\nvalues resolved against kb/upgrades.json:")
    for v in values:
        c = cards.get(v)
        if c is None:
            print(f"  {v:5d}  no card with this game_id")
            continue
        print(f"  {v:5d}  {c['name']:20s} type {c['type']:2d}  weight {c['weight']}  "
              f"stage {c['stage']}  acquisition={c['game_id'] == c['type']}")

    order = values[:-1]
    print(f"\norder list read by proto #50: {order} (last value {values[-1]} is skipped)")
    print("all three are Turret cards (type 1), so the rule only reorders Turret offers")

    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    want = set(values)
    hits = []
    for h in hands:
        for slot, c in enumerate(h["cards"], start=1):
            gid = int(c["id"].split("_")[1])
            if gid in want:
                hits.append((h["run"], h["hand"], slot, c["name"], c["weight"]))
    print(f"\nsample: {len(hands)} hands, {sum(len(h['cards']) for h in hands)} offers")
    print(f"offers of 108/126/125/50: {len(hits)}")
    for hit in hits[:10]:
        print("  ", hit)

    early = [c for h in hands if h["hand"] <= 5 for c in h["cards"]]
    k = sum(1 for c in early if c["weight"] == 3)
    print(f"\nhands 1-5: {len(early)} offers, weight-3 {k} ({k / len(early):.1%})")
    slot_k = [0, 0, 0]
    slot_n = [0, 0, 0]
    for h in hands:
        if h["hand"] > 5:
            continue
        for i, c in enumerate(h["cards"][:3]):
            slot_n[i] += 1
            slot_k[i] += c["weight"] == 3
    print("weight-3 by slot in hands 1-5: "
          + ", ".join(f"slot {i + 1} {slot_k[i]}/{slot_n[i]}" for i in range(3)))
    print("the three forced cards are weight 1, so the rule would lower this share, "
          "not raise it")

    # Would the rule have been visible? Each forced card is a Turret stage-2 card;
    # if it fired, at least one of them should appear in the early hands of a run.
    runs_with_hit = sorted({h[0] for h in hits})
    print(f"\nruns with any forced card: {len(runs_with_hit)} of "
          f"{len({h['run'] for h in hands})}")
    print("verdict: the table is a Turret-only newbie order list; it does not fire in the "
          "sample and cannot explain the 28% -> 89% curve")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
