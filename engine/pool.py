"""Weighted candidate prior for a blind offer, from the decoded draw model.

What this is: the game's own draw weights, applied to the weapons you tell it you
are holding, printed as relative odds over the cards that are still eligible.

What this is NOT: identity. On an Elite Loot screen the five orbs are
indistinguishable, so this cannot say which card is behind which orb. It says how
likely each card is to be in the draw at all, which is what a blind pick is
actually gambling on.

The decoded model (README "How the three offers are drawn"):
    rogue card weight = ceil(_weight * (originMax - taken) * mult)
    mult = 0 if the card's weapon is not active; the god weapon gets the full
           getWeaponMultiply(w); otherwise getWeaponMultiply(w) / (weaponStage + 1)
So with a per-weapon multiplier of 1 (the default when `_weaponWeightMultiplier`
has no entry), relative weight inside a weapon is proportional to `_weight`, and
cards of a weapon you do not hold are weight 0.

Inputs it cannot know on its own, stated rather than assumed:
    --weapons   which weapons you hold this run (otherwise nothing is eligible)
    --taken     cards already taken (each copy taken reduces `originMax - taken`)
    --god       the weapon on god status (gets the undivided multiplier)
    --stage     weapon stage, which divides every non-god weapon's multiplier

  python engine/pool.py --weapons "Focus Laser,Mortar"
  python engine/pool.py --weapons "Focus Laser,Mortar" --taken "Laser Boost" --top 15
  python engine/pool.py --weapons "Beam" --mode global_defense
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402
import live as L  # noqa: E402


def weapon_index(rows: list[dict]) -> dict[str, int]:
    """Accept either the in-game display name ("Focus Laser") or the engine's
    internal enum name ("Plasma") for each weapon id."""
    import json
    enums = json.loads((L.ROOT / "kb" / "enums.json").read_text(encoding="utf-8"))["enums"]
    internal = {v: k for k, v in enums["WeaponEnum"].items()}
    out: dict[str, int] = {}
    for r in rows:
        t = r.get("type")
        if not t or not r.get("name"):
            continue
        if r["game_id"] == t:          # the weapon's own card names the weapon
            out[r["name"].lower()] = t
        if t in internal:
            out.setdefault(internal[t].lower(), t)
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weapons", default="", help='comma-separated, e.g. "Focus Laser,Mortar"')
    ap.add_argument("--taken", default="", help="comma-separated card names already taken")
    ap.add_argument("--god", default="", help="weapon on god status (undivided multiplier)")
    ap.add_argument("--stage", type=int, default=0)
    ap.add_argument("--mode", default="", help="'global_defense' excludes central-ban cards")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--base", default="Turret",
                    help="the weapon every run starts with (always eligible); '' to disable")
    a = ap.parse_args(argv)

    rows = C.build_rows()
    widx = weapon_index(rows)
    if not a.weapons:
        print("which weapons are you holding? pass --weapons \"Name,Name\"")
        print("  known:", ", ".join(sorted({v for v in widx})))
        return 2

    active: dict[int, str] = {}
    for part in a.weapons.split(","):
        key = part.strip().lower()
        if not key:
            continue
        if key not in widx:
            print(f"unknown weapon {part!r}; known: {', '.join(sorted(widx))}")
            return 2
        active[widx[key]] = part.strip()

    taken: set[int] = set()
    unknown_taken: list[str] = []
    for part in (a.taken.split(",") if a.taken else ()):
        r = L.resolve(part, rows)
        if r is None:
            unknown_taken.append(part)
        else:
            taken.add(r["game_id"])

    god = widx.get(a.god.strip().lower()) if a.god else None
    if a.base:
        base_id = widx.get(a.base.strip().lower())
        if base_id is not None:
            active.setdefault(base_id, a.base.strip())

    pool, excluded = [], {"other weapon": 0, "taken": 0, "central ban": 0}
    for r in rows:
        t = r.get("type")
        # A weapon's own card (game_id == type) is the acquisition card. Observed
        # live: "Thunder Core — New" was offered alongside rogue cards of weapons
        # already held, so acquisition cards are eligible even for weapons you do
        # not hold. Everything else is gated on holding that weapon.
        acquisition = r["game_id"] == t
        if t not in active and not acquisition:
            excluded["other weapon"] += 1
            continue
        if r["game_id"] in taken:
            excluded["taken"] += 1
            continue
        if a.mode == "global_defense" and (r.get("central_ban") or 0) > 0:
            excluded["central ban"] += 1
            continue
        mult = 1.0
        if god is not None and t != god:
            mult = 1.0 / (a.stage + 1)
        w = float(r.get("weight") or 1) * mult
        pool.append((w, r, "weapon-new" if acquisition else "card"))

    if not pool:
        print("no eligible cards - check --weapons")
        return 1
    total = sum(w for w, _, _ in pool)
    pool.sort(key=lambda t: (-t[0], t[1]["game_id"]))
    print(f"weapons: {', '.join(active.values())} | god {a.god or '-'} | stage {a.stage} "
          f"| mode {a.mode or 'normal'}")
    print(f"eligible {len(pool)} cards | excluded {excluded} | "
          f"taken {sorted(taken) if taken else 'none'}")
    if unknown_taken:
        print(f"  unresolved --taken entries (ignored, not guessed): {unknown_taken}")
    print(f"\n{'#':<4}{'card':<28}{'weapon':<26}{'kind':<11}{'w':>6}{'p':>9}  props")
    for i, (w, r, kind) in enumerate(pool[:a.top], 1):
        props = ", ".join(C.prop_text(p) for p in r.get("props") or ()) or "-"
        print(f"{i:<4}{(r.get('name') or r['id'])[:26]:<28}{r['_weapon'][:24]:<26}"
              f"{kind:<11}{w:>6.1f}{w / total:>8.1%}  {props[:40]}")
    print("\nthis is the draw prior, not identity: the orbs carry no information "
          "until one is touched.")
    L.log({"type": "pool", "ts": L.now(), "weapons": list(active.values()),
           "god": a.god or None, "stage": a.stage, "mode": a.mode or None,
           "eligible": len(pool), "taken": sorted(taken),
           "top": [r["game_id"] for _, r, _ in pool[:a.top]]})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
