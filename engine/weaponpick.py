"""Compare weapon trees when the level-up panel offers weapons, not cards.

A weapon card grants the weapon; everything that weapon can later be offered comes
from its own card pool. The KB knows that pool exactly (every card's `_type` is the
weapon id and carries a draw weight), so the choice can be made on what each tree
actually contains rather than on the blurb.

  python engine/weaponpick.py "Focus Laser" "Beam" "Distortion Field"

Prints, per weapon: how many cards it can offer, how many the model can price, and
its strongest priced cards. A weapon whose whole tree is unpriced gets said out loud
instead of being given a made-up score.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402
import score as S  # noqa: E402


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    rows = C.build_rows()
    import json
    enums = json.loads((C.ROOT / "kb" / "enums.json").read_text(encoding="utf-8"))["enums"]
    internal = {v: k for k, v in enums["WeaponEnum"].items()}
    display = {r["game_id"]: r["name"] for r in rows if r.get("type") == r["game_id"] and r.get("name")}
    b = S.Build()

    for want in argv:
        key = want.strip().lower()
        tid = next((i for i, n in display.items() if (n or "").lower() == key), None)
        if tid is None:
            tid = next((i for i, n in internal.items() if n.lower() == key), None)
        if tid is None:
            print(f"{want!r}: unknown weapon")
            continue
        tree = [r for r in rows if r.get("type") == tid and r["game_id"] != tid]
        priced = [r for r in tree if r["ops"]]
        scored = sorted(((r["_score"], r) for r in priced), key=lambda t: -t[0])
        label = display.get(tid) or internal.get(tid) or str(tid)
        weight = sum(r.get("weight") or 1 for r in tree)
        print(f"\n=== {label}  (type {tid}, {internal.get(tid, '?')})")
        print(f"  pool {len(tree)} cards, draw weight total {weight}, "
              f"priced {len(priced)}/{len(tree)}")
        if scored:
            for sc, r in scored[:4]:
                props = ", ".join(C.prop_text(p) for p in r.get("props") or ())
                print(f"    {sc:+.3f}  {(r.get('name') or r['id'])[:24]:<26}{props}")
        else:
            print("    no card in this tree has a priced effect - the model cannot rank it")
        unpriced = [r for r in tree if not r["ops"]]
        if unpriced:
            names = ", ".join((r.get("name") or r["id"]) for r in unpriced[:6])
            print(f"    unpriced: {names}{' …' if len(unpriced) > 6 else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
