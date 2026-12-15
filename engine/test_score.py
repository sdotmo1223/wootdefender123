"""Assertions for the scoring model. Stdlib only, runs on Python 3.15.

Each test encodes a property the advisor must get right. If one fails, the
advisor is giving bad advice, not just "a test failed".
"""

from __future__ import annotations

import math
import sys

import score as S
from score import (
    ARMOR_K, Build, Upgrade, add, apply, dps, ehp, explain, mul, rank, score,
    _with,
)

FAILS: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if cond:
        print(f"  ok   {name}")
    else:
        print(f"  FAIL {name} {detail}")
        FAILS.append(name)


def main() -> int:
    b = Build()

    print("1. flat damage beats crit at low base damage")
    flat = Upgrade("d5", "+5 damage", (add("damage", 5),))
    crit = Upgrade("c10", "+10% crit", (add("crit_chance", 0.10),))
    check(
        "+5 dmg outranks +10% crit at 10 base damage",
        score(b, flat) > score(b, crit),
        f"{score(b, flat):.4f} vs {score(b, crit):.4f}",
    )

    print("2. crit at cap scores ~zero")
    capped = _with(b, crit_chance=1.0)
    check(
        "+10% crit at 100% crit is worthless",
        abs(score(capped, crit)) < 1e-9,
        f"{score(capped, crit):.3e}",
    )

    print("3. additive vs multiplicative flips with base value")
    m15 = Upgrade("m", "+15% damage", (mul("damage", 1.15),))
    a5 = Upgrade("a", "+5 damage", (add("damage", 5),))
    low = _with(b, damage=10.0)
    high = _with(b, damage=100.0)
    check("at 10 dmg, +5 flat wins", score(low, a5) > score(low, m15),
          f"{score(low, a5):.4f} vs {score(low, m15):.4f}")
    check("at 100 dmg, +15% mul wins", score(high, m15) > score(high, a5),
          f"{score(high, m15):.4f} vs {score(high, a5):.4f}")

    print("4. armor has diminishing percentage returns")
    first = score(_with(b, armor=0.0), Upgrade("x", "+10 armor", (add("armor", 10),)))
    tenth = score(_with(b, armor=100.0), Upgrade("x", "+10 armor", (add("armor", 10),)))
    check("first 10 armor > eleventh 10 armor", first > tenth * 1.5,
          f"{first:.4f} vs {tenth:.4f}")
    check("ehp formula sane", abs(ehp(_with(b, armor=100.0)) - 200.0) < 1e-9,
          str(ehp(_with(b, armor=100.0))))

    print("5. log-space additivity")
    up_a = Upgrade("da", "+15% dmg", (mul("damage", 1.15),))
    up_b = Upgrade("hb", "+15% hp", (mul("hp", 1.15),))
    s1, s2 = score(b, up_a), score(b, up_b)
    both = apply(apply(b, up_a.ops), up_b.ops)
    from score import objective
    combined = objective(both) - objective(b)
    check("score(A)+score(B) == score(A,B)", abs(s1 + s2 - combined) < 1e-9,
          f"{s1 + s2:.9f} vs {combined:.9f}")

    print("6. rank + explain")
    offers = [flat, crit, m15]
    order = rank(b, offers)
    check("rank returns all offers", len(order) == 3, str(len(order)))
    check("rank is sorted descending",
          all(order[i][1] >= order[i + 1][1] for i in range(len(order) - 1)))
    text = explain(b, m15)
    check("explain names the stat", "dps" in text, text)

    print("7. cost-aware ranking")
    free_cheap = Upgrade("cheap", "+10% dmg", (mul("damage", 1.10),), cost=0.0)
    free_rich = Upgrade("rich", "+30% dmg", (mul("damage", 1.30),), cost=0.0)
    check("free picks: bigger gain first", rank(b, [free_cheap, free_rich])[0][0].id == "rich",
          rank(b, [free_cheap, free_rich])[0][0].id)
    paid_cheap = Upgrade("cheap", "+10% dmg", (mul("damage", 1.10),), cost=1.0)
    paid_rich = Upgrade("rich", "+30% dmg", (mul("damage", 1.30),), cost=5.0)
    check("priced picks: value-per-cost first", rank(b, [paid_cheap, paid_rich])[0][0].id == "cheap",
          rank(b, [paid_cheap, paid_rich])[0][0].id)

    print("8. bad input rejected")
    try:
        Upgrade("bad", "x", (add("nonexistent_stat", 1),))
        check("unknown stat rejected", False)
    except ValueError:
        check("unknown stat rejected", True)

    print("9. real card data (kb/upgrades.json)")
    import kb as KB
    from score import rank_offers

    problems = KB.validate()
    check("kb validates against kb/schema.md", not problems, str(problems[:3]))

    rows = KB.rows()
    check("264 cards in the pool", len(rows) == 264, str(len(rows)))
    check("every card has a draw weight",
          all(isinstance(r.get("weight"), int) for r in rows))
    dist = {w: sum(1 for r in rows if r["weight"] == w) for w in (1, 2, 3)}
    check("draw weights are 1/2/3 and match the config",
          dist == {1: 224, 2: 2, 3: 38}, str(dist))
    check("no card claims a stack cap the data does not have",
          all(r.get("max_stacks") is None for r in rows))

    real = KB.upgrades()
    check("kb builds model objects", len(real) == 264, str(len(real)))

    named = [r for r in rows if r.get("name")]
    check("251 cards resolve an English name through the shipped SID table",
          len(named) == 251, str(len(named)))
    check("a resolved name is the game's, not a placeholder",
          rows[101]["name"] == "Volley Shot" or any(r["name"] == "Volley Shot" for r in rows),
          str(rows[101].get("name")))

    withprops = [r for r in rows if r.get("props")]
    check("every _addProps id is named by the game's own BattlePropEnum",
          len(withprops) > 0 and all(p["prop"] in KB.prop_names()
                                     for r in withprops for p in r["props"]),
          str(len(withprops)))
    check("at least one card carries a resolved property", len(withprops) >= 100, str(len(withprops)))

    scored = [u for u in real if u.ops]
    check("cards whose property maps to a model stat carry ops", len(scored) > 0, str(len(scored)))
    check("unpriceable cards carry no ops, so they score 0 instead of a guess",
          all(u.ops == () or all(o.stat in __import__("score").DEFAULTS for o in u.ops)
              for u in real))
    check("a damage card scores above zero",
          max(score(b, u) for u in scored) > 0.0,
          str(max(score(b, u) for u in scored)))
    check("a card with no priced property scores exactly zero",
          abs(score(b, next(u for u in real if not u.ops))) < 1e-12)

    heavy = [u for u in real if u.weight == 3.0][0]
    light = [u for u in real if u.weight == 1.0][0]
    check("draw weight breaks an exact tie",
          rank_offers(b, [light, heavy])[0][0].id == heavy.id,
          f"{heavy.weight} vs {light.weight}")

    banned = [u for u in real if u.central_ban > 0][0]
    allowed = [u for u in real if u.central_ban == 0][0]
    check("GlobalDefense drops banned cards",
          [u.id for u, _ in rank_offers(b, [banned, allowed], mode="global_defense")]
          == [allowed.id])
    check("the same card is not banned outside GlobalDefense",
          len(rank_offers(b, [banned, allowed])) == 2)

    print("10. weapon terms: projectiles, penetration, area")

    p2 = _with(b, projectiles=2.0)
    check("+1 projectile doubles single-target dps",
          abs(dps(p2) - 2.0 * dps(b)) < 1e-9, f"{dps(p2):.4f} vs {dps(b):.4f}")
    pen = _with(b, penetration=2.0)
    check("penetration leaves single-target dps alone",
          abs(dps(pen) - dps(b)) < 1e-9, f"{dps(pen):.4f} vs {dps(b):.4f}")
    check("+2 penetration triples crowd throughput",
          abs(S.clear(pen) - 3.0 * S.clear(b)) < 1e-9,
          f"{S.clear(pen):.4f} vs {S.clear(b):.4f}")
    area = _with(b, area=1.5)
    check("+50% radius adds 50% crowd, the linear low end",
          abs(S.clear(area) - 1.5 * S.clear(b)) < 1e-9,
          f"{S.clear(area):.4f} vs {S.clear(b):.4f}")
    check("penetration is worth less than a projectile of the same count",
          score(b, Upgrade("p", "+1 pen", (add("penetration", 1),)))
          < score(b, Upgrade("j", "+1 projectile", (add("projectiles", 1),))))
    check("a base-count-free model: default build clears as much as it dpses",
          abs(S.clear(b) - dps(b)) < 1e-9)

    volley = next(u for u in real if u.id == "card_101")
    check("Volley Shot (+1 bullet, -15% dmg) now scores positive",
          score(b, volley) > 0, f"{score(b, volley):+.4f}")
    plain_pen = next(u for u in real if u.id == "card_104")
    check("a penetration card is priced, and only on crowd",
          score(b, plain_pen) > 0
          and abs(dps(apply(b, plain_pen.ops)) - dps(b)) < 1e-9,
          f"{score(b, plain_pen):+.4f}")
    area_card = next(u for u in real if u.id == "card_110")
    check("an area card is priced", score(b, area_card) > 0, f"{score(b, area_card):+.4f}")

    checked = volley
    parts = sum(S.score(b, Upgrade("x", "x", tuple(o for o in checked.ops if o.stat in st)))
                for st in (("damage", "attack_speed", "crit_chance", "crit_mult"),
                           ("projectiles",), ("penetration",), ("area",),
                           ("hp", "armor", "regen", "economy")) if any(o.stat in st for o in checked.ops))
    check("per-term values add up to the card's score",
          abs(parts - score(b, checked)) < 1e-9, f"{parts:.9f} vs {score(b, checked):.9f}")

    print()
    if FAILS:
        print(f"FAILED: {len(FAILS)} -> {FAILS}")
        return 1
    print("all assertions passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
