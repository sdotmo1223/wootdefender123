"""Does the unlock gate explain the rise in the weight-3 share?

The decoded pool builder compares a card against `level = weapons.levels[w]`,
minus 1 for every weapon except Turret, and skips the card when
    D._rougeUnlock[card] > level      (locked)
    D._rougeExpire[card] <= level     (expired)
`BattleRougePool.initOriginPool`, proto #9, [0046]-[0101].

Two facts found in the payload decide what can be tested here:

* `_rougeUnlock` / `_rougeExpire` are not the card table's `unlock_level` /
  `min_level`; they are built at load time from `defender_upgrade._rouge` /
  `_rougeDelete` and `weapon_grow._addRouge` / `_delRouge`
  (`extract/Data.dump.txt` [0120]-[0163]).
* `_addRouge` and `_delRouge` are empty on all 72 rows of `weapon_grow.lua`.
  `defender_upgrade.lua` has 34 rows with `_rouge = 0.5` and 7 with
  `_rougeDelete` in 101..143, and no `_id` on any row. The join key is the row's
  position 1..200, read from the bytecode (`docs/rouge-join-2026-12-11.md`);
  only 9 of the 34 keys are card ids, and the gate removes 0 of 168 offers.

So the gate is decoded but inert, and it is not a weight term. This script
therefore tests the two card-table fields that *look* like a gate, plus the
stack cap, and shows whether either one can produce the observed curve. It
prints the answer rather than assuming one.

  py -3 recon/unlockfit.py
  py -3 recon/unlockfit.py --json kb/unlock-2026-12-11.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ljparse as L  # noqa: E402
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"
START_WEAPONS = {1, 5}          # Turret (1) and Distortion Field (5), forced by the sample
OBSERVED = {1: 0.278, 2: 0.222, 3: 0.167, 4: 0.278, 5: 0.444,
            6: 0.667, 7: 0.556, 8: 0.778, 9: 0.867, 10: 0.889}
TURRET = 1


def grow_expire() -> dict[int, int]:
    """`_rougeExpire[card] = row index % 100`, built by Data from `weapon_grow.lua`.

    Data.dump [0146]-[0161]: for each row of `_weaponGrowConfig`,
    `_rougeExpire[row._delRouge] = i % 100`. `_addRouge` is empty on every row, so
    the grow path only ever expires cards, never unlocks them.
    Row order is source order, which is the array order.
    """
    buf = (ROOT / "extract" / "script.payload.bin").read_bytes()
    recs = json.loads((ROOT / "extract" / "lua" / "manifest.json").read_text())["records"]
    rs = [r for r in recs if r["name"] == "weapon_grow.lua"]
    rs.sort(key=lambda r: 0 if r["flags"] & 0x08 else 1)
    d = L.parse_dump(buf[rs[0]["blob_off"]:rs[0]["blob_off"] + rs[0]["size"]])
    p = max(d["protos"], key=lambda q: sum(1 for k in q["kgc"]
                                           if isinstance(k, dict) and "__table__" in k))
    tabs = [k["__table__"] for k in p["kgc"] if isinstance(k, dict) and "__table__" in k]
    rows = [t for t in tabs[3:] if t]
    out = {}
    for i, t in enumerate(rows, start=1):
        card = t.get(5)                     # _delRouge: slot 5 in the cracked key map
        if card is not None:
            out[int(card)] = i % 100
    return out


def load():
    cards = {c["game_id"]: c for c in json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    runs: dict[str, list[dict]] = {}
    for h in hands:
        runs.setdefault(h["run"], []).append(h)
    for hs in runs.values():
        hs.sort(key=lambda x: x["hand"])
    return cards, runs


def weapon_level(takes: dict[int, int], weapon: int) -> int:
    """The level BattleRougePool compares gates with.

    A weapon's level is 1 + the cards of it taken, and the acquisition card is
    one of those takes, so level = takes. The pool then subtracts 1 for every
    weapon except Turret before it compares (proto #9, [0047]-[0057]).
    Turret has no acquisition card, so its level is 1 + takes.
    """
    if weapon == TURRET:
        return 1 + takes.get(weapon, 0)
    return takes.get(weapon, 0) - 1


def predict(cards, runs, gate: str = "none", cap: int = 99,
            grow: dict[int, int] | None = None) -> dict[int, float]:
    """Median-free prediction: the weight-3 share of the eligible pool at each hand."""
    grow = grow or {}
    per_hand: dict[int, list[float]] = {}
    for hs in runs.values():
        owned = set(START_WEAPONS)
        takes: dict[int, int] = {}
        for h in hs:
            wl = {w: weapon_level(takes, w) for w in owned}
            tw = t3 = 0.0
            for cid, c in cards.items():
                weapon = c.get("type")
                acquisition = c["game_id"] == weapon
                if weapon not in owned and not acquisition:
                    continue
                if gate == "unlock" and c.get("unlock_level", 1) > wl.get(weapon, 1):
                    continue
                if gate == "stage" and c.get("stage", 1) > wl.get(weapon, 1):
                    continue
                if gate == "min" and (c.get("unlock") or {}).get("min_level", 1) > wl.get(weapon, 1):
                    continue
                if gate == "grow" and grow.get(cid, 10 ** 9) < wl.get(weapon, 1):
                    continue
                left = max(cap - takes.get(c["game_id"], 0), 0)
                if left == 0:
                    continue
                w = float(c.get("weight") or 1) * left
                tw += w
                if c.get("weight") == 3:
                    t3 += w
            if tw:
                per_hand.setdefault(h["hand"], []).append(t3 / tw)
            top = h["cards"][0]
            tid = top.get("id")
            if tid:
                cid = int(tid.split("_")[1])
                takes[cid] = takes.get(cid, 0) + 1
                owned.add(cards[cid]["type"])
    return {k: sum(v) / len(v) for k, v in per_hand.items()}


def score(pred: dict[int, float]) -> tuple[float, float]:
    pairs = [(pred.get(k, float("nan")), v) for k, v in OBSERVED.items()]
    pairs = [(p, o) for p, o in pairs if not math.isnan(p)]
    mae = sum(abs(p - o) for p, o in pairs) / len(pairs)
    return mae, sum(p for p, _ in pairs) / len(pairs)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)
    cards, runs = load()
    names = {c["name"] for c in cards.values()
             if c["game_id"] == c["type"] and c["type"] in START_WEAPONS}
    want = {"Turret", "Distortion Field"}
    if names != want:
        raise SystemExit(f"start loadout is {sorted(names)}, expected {sorted(want)}; "
                         f"check the type numbers in kb/upgrades.json")
    print("start loadout: " + ", ".join(f"{n} ({t})" for t, n in
          sorted(((c["type"], c["name"]) for c in cards.values()
                  if c["game_id"] == c["type"] and c["type"] in START_WEAPONS))))
    grow = grow_expire()
    print(f"weapon_grow expire entries: {len(grow)} cards, levels "
          f"{min(grow.values())}-{max(grow.values())}")

    variants = [
        ("A no gate", "none", 99),
        ("B unlock_level <= level - 1", "unlock", 99),
        ("C stage <= level - 1", "stage", 99),
        ("D min_level <= level - 1", "min", 99),
        ("E cap 2 only", "none", 2),
        ("F unlock_level + cap 2", "unlock", 2),
        ("G stage + cap 2", "stage", 2),
        ("H grow expire (decoded)", "grow", 99),
        ("I grow expire + cap 2", "grow", 2),
    ]
    print(f"{'variant':32s}{'MAE':>8s}{'pred':>8s}   curve")
    out = []
    for label, gate, cap in variants:
        pred = predict(cards, runs, gate, cap, grow)
        mae, mean = score(pred)
        curve = " ".join(f"{pred.get(k, float('nan')):.2f}" for k in range(1, 11))
        print(f"{label:32s}{mae:8.3f}{mean:8.3f}   {curve}")
        out.append({"label": label, "gate": gate, "cap": cap,
                    "mae": round(mae, 4), "pred_overall": round(mean, 4),
                    "curve": {str(k): round(pred.get(k, float('nan')), 4) for k in range(1, 11)}})

    print(f"{'observed':32s}{'':8s}{0.488:8.3f}   " +
          " ".join(f"{OBSERVED[k]:.2f}" for k in range(1, 11)))

    best = min(out, key=lambda v: v["mae"])
    gate_helps = best["gate"] != "none"
    print(f"\nbest by MAE: {best['label']} ({best['mae']:.3f})")
    print("verdict:", "a card-table gate partly tracks the curve" if gate_helps and best["mae"] < 0.15
          else "no card-table gate explains the rise; the curve is not reproduced")
    print("weight-3 cards by card-table fields: "
          f"{(sum(1 for c in cards.values() if c['weight'] == 3 and c['unlock_level'] == 1))}/"
          f"{(sum(1 for c in cards.values() if c['weight'] == 3))} have unlock_level 1, "
          f"{(sum(1 for c in cards.values() if c['weight'] == 3 and c['stage'] == 1))}/"
          f"{(sum(1 for c in cards.values() if c['weight'] == 3))} have stage 1")

    if a.json:
        Path(a.json).write_text(json.dumps({
            "start_weapons": sorted(START_WEAPONS),
            "assumptions": [
                "level = weapons.levels[w] minus 1 for every weapon except Turret, as BattleRougePool compares it (proto #9 [0046]-[0057]); a weapon's level is the number of its cards taken, and its acquisition card is one of them",
                "start loadout is Turret + Distortion Field, forced by the sample (poolcheck)",
                "a card is eligible if its weapon is owned, or it is the weapon's own acquisition card",
                "each offer is one draw from the eligible pool, so the expected share equals the pool share",
            ],
            "variants": out,
            "observed": {str(k): v for k, v in OBSERVED.items()},
            "verdict": ("no card-table gate explains the rise" if best["mae"] >= 0.15 else "partial"),
            "gate_tables": {
                "weapon_grow_rows": 72,
                "weapon_grow_addRouge_populated": 0,
                "weapon_grow_delRouge_populated": 72,
                "weapon_grow_expire_entries": len(grow),
                "defender_upgrade_rows": 200,
                "defender_upgrade_rouge_populated": 34,
                "defender_upgrade_rougeDelete_populated": 7,
                "id_slot_populated": 0,
            },
        }, indent=2), encoding="utf-8")
        print(f"wrote {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
