"""Rank the weapon card pools by what the advisor can actually price.

Reads the generated KB, groups the 264 cards by the weapon they belong to, and
reports where the damage lives. This is a card-pool view, not a DPS meter: the
model prices 44 of 264 cards, so the totals are a floor, never a ceiling.

  python engine/weaponpaths.py                 # one row per weapon
  python engine/weaponpaths.py --cards         # plus every priced card, per weapon
  python engine/weaponpaths.py --pool kb/my-pool.json   # rank the player's own pool

`--pool` reads the weapon list and levels taken off the phone (kb/my-pool.json)
and joins it to the card pools, so the ranking is the pool the player really has
and the sheet DPS is the one the game shows at their level.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402


def op_kind(r: dict) -> set[str]:
    return {o["stat"] for o in r.get("ops") or ()}


def main(argv: list[str]) -> int:
    rows = C.build_rows()
    groups: dict[str, list[dict]] = {}
    for r in rows:
        groups.setdefault(r["_weapon"], []).append(r)

    table = []
    for weapon, cards in groups.items():
        priced = [c for c in cards if c.get("ops")]
        dmg = [c for c in priced if "damage" in op_kind(c)]
        pos = [c for c in priced if (c["_score"] or 0) > 0]
        table.append({
            "weapon": weapon,
            "cards": len(cards),
            "priced": len(priced),
            "dmg": len(dmg),
            "sum": sum(c["_score"] or 0 for c in pos),
            # draw weight x score: how much damage a weapon's pool hands you per
            # offer, not just what its best card would give once.
            "wsum": sum((c["_score"] or 0) * (c.get("weight") or 0) for c in pos),
            "best": max(cards, key=lambda c: c["_score"] or 0),
            "top": sorted(cards, key=lambda c: -(c["_score"] or 0))[:3],
            "dmg_cards": sorted(dmg, key=lambda c: -(c["_score"] or 0))[:3],
            "taken": sorted(cards, key=lambda c: -(c.get("weight") or 0))[:2],
        })

    table.sort(key=lambda t: -t["wsum"])
    print(f"cards {len(rows)}  weapons {len(table)}   "
          f"priced {sum(t['priced'] for t in table)}\n")
    head = (f"{'weapon':38s} {'cards':>5} {'priced':>6} {'dmg':>4} {'sum+':>7} "
            f"{'wsum':>7}  best priced card")
    print(head)
    print("-" * len(head))
    for t in table:
        b = t["best"]
        print(f"{t['weapon'][:38]:38s} {t['cards']:5d} {t['priced']:6d} {t['dmg']:4d} "
              f"{t['sum']:+7.3f} {t['wsum']:+7.2f}  {(b.get('name') or '?')[:26]:26s} "
              f"{b['_score']:+.3f}")
    print("\nwsum = sum(score x draw weight) for the weapon's priced cards:")
    print("expected value per offer, not the ceiling.")

    print("\ntop damage cards per weapon (score, weight, unlock level):")
    for t in table[:8]:
        print(f"\n  {t['weapon']}  (sum {t['sum']:+.3f})")
        for c in t["dmg_cards"] or t["top"]:
            ops = ", ".join(f"{o['stat']} {o['mode']} {o['value']}" for o in c.get("ops") or ())
            print(f"    {(c.get('name') or '?'):26s} {c['_score']:+.3f}  w={c.get('weight')} "
                  f"lvl={c.get('unlock_level')}  {ops}")
        print("    most likely to appear: "
              + ", ".join(f"{c.get('name') or '?'} (w={c.get('weight')})" for c in t["taken"]))

    if "--pool" in argv:
        i = argv.index("--pool")
        if i + 1 >= len(argv):
            print("--pool needs a path, e.g. --pool kb/my-pool.json")
            return 2
        if not pool_rank(rows, Path(argv[i + 1])):
            return 1

    if "--cards" in argv:
        print("\nevery priced card, by weapon:")
        for t in table:
            print(f"\n  {t['weapon']}")
            for c in sorted([c for c in groups[t["weapon"]] if c.get("ops")],
                            key=lambda c: -(c["_score"] or 0)):
                print(f"    {(c.get('name') or '?'):28s} {c['_score']:+.3f}")
    return 0


def pool_rank(rows: list[dict], path: Path) -> bool:
    """Rank the weapon pool read off the phone, card by card.

    `_score` is a marginal value in log units (see engine/score.py), so a card
    that multiplies damage by m scores ln(m). The multiplier is exp(score), not
    1 + score.
    """
    try:
        pool = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"no pool file at {path} — pass a path, e.g. --pool kb/my-pool.json")
        return False
    except json.JSONDecodeError as e:
        print(f"{path} is not valid JSON: {e}")
        return False

    by_key: dict[str, list[dict]] = {}
    for r in rows:
        by_key.setdefault(r.get("_weapon_key") or r["_weapon"], []).append(r)

    entries = list(pool["weapons"])
    if pool.get("base_weapon"):
        entries.append({**pool["base_weapon"], "base": True})

    out = []
    for w in entries:
        priced = [c for c in by_key.get(w["weapon"], []) if c.get("ops")]
        best = max(priced, key=lambda c: c["_score"] or 0) if priced else None
        dps = w.get("dps")
        mult = math.exp(best["_score"] or 0) if best else None
        out.append({
            "name": w["name"], "level": w.get("level"), "dps": dps,
            "best": best, "mult": mult, "priced": priced,
            "base": bool(w.get("base")),
            "with_card": (dps * mult) if (dps and mult) else None,
        })

    own = [t for t in out if not t["base"]]
    print(f"\n== your pool: {len(own)} weapons read off the phone, plus the base weapon ==")
    print(f"{'weapon':20s} {'lv':>3} {'sheet DPS':>10} {'best damage card':28s} "
          f"{'x':>6} {'with card':>10}")
    print("-" * 81)
    for t in sorted(own, key=lambda t: -(t["dps"] or 0)):
        b = t["best"]
        dps = t["dps"] if t["dps"] is not None else "n/a"
        mult = f"{t['mult']:.2f}" if t["mult"] else "n/a"
        withc = round(t["with_card"]) if t["with_card"] else "n/a"
        print(f"{t['name'][:20]:20s} {t['level']:3d} {dps:>10} "
              f"{((b.get('name') if b else '—') or '—')[:28]:28s} {mult:>6} {withc:>10}")
    for t in out:
        if t["base"]:
            b = t["best"]
            print(f"{t['name'][:20]:20s} {'—':>3} {'no panel':>10} "
                  f"{((b.get('name') if b else '—') or '—')[:28]:28s} "
                  f"{t['mult'] or 0:6.2f} {'n/a':>10}")
    print("\nsheet DPS = the panel's damage and cooldown at your level, base only,"
          " one target.")
    print("'x' = that card's damage multiplier (exp of its log score).")
    print("'with card' = sheet DPS x that multiplier, one card only.")
    print("Turret has no Skill page panel; it is always in the run.")
    covered = {w["weapon"] for w in entries}
    for key in sorted(k for k in by_key if k not in covered):
        cs = by_key[key]
        label = (cs[0].get("_weapon") or key) if cs else key
        priced = sum(1 for c in cs if c.get("ops"))
        print(f"{label}: not in your pool — {len(cs)} cards, {priced} priced, "
              "no Skill page row")

    cards = [(t["name"], c) for t in out for c in t["priced"]]
    cards.sort(key=lambda tc: -(tc[1]["_score"] or 0))
    up = [(wn, c) for wn, c in cards if (c["_score"] or 0) > 1e-9]
    print(f"\n== cards that raise damage output, by multiplier — {len(up)} cards "
          f"above 1.0 of {len(cards)} priced ==")
    print(f"{'card':28s} {'weapon':18s} {'x':>6} {'w':>2} {'lvl':>4}")
    print("-" * 62)
    for wname, c in up:
        mul = math.exp(c["_score"] or 0)
        print(f"{(c.get('name') or '?')[:28]:28s} {wname[:18]:18s} {mul:6.2f} "
              f"{c.get('weight') or 0:2d} {c.get('unlock_level') or 0:4d}")
    return True


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
