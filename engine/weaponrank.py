"""Rank weapon upgrade trees on the whole model, not on damage alone.

Run:  python engine/weaponrank.py            markdown table, best tree first
      python engine/weaponrank.py --detail   add one line per card
      python engine/weaponrank.py --grid     how the order moves under other assumptions

The metric is the expected value of ONE card draw from that weapon's tree:

    wavg = sum(weight_i * score_i) / sum(weight_i)

`weight` is the game's own draw weight (1, 2 or 3), so a weight-3 card counts
three times as often as a weight-1 card, which is how the tree really deals.
`score_i` is engine/score.py's marginal value in log units at the default
build. Because every effect is a multiplier, log scores add, so the same wavg
splits exactly into how much of the tree is damage, extra projectiles, extra
targets, area and survivability. That split is the point: a tree can look weak
on DMG% and still be strong because it hands out bullets or penetration.

Printed as a percentage: exp(wavg) - 1 is the typical gain from one draw.

Cards the model cannot price still count in the denominator (their score is 0),
so a tree that is mostly unpriced shows a low `priced` share and is marked.
Never read a low score as "bad" without that column.

`--grid` re-runs the ranking under the assumptions the model cannot read out of
the game (base projectile count, area exponent, crowd weight) and prints which
weapons move and which do not. A ranking that moves a lot is a ranking driven by
a guess, and the grid says so instead of hiding it.
"""
from __future__ import annotations

import contextlib
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402
import score as S  # noqa: E402

# Which model stat belongs to which column of the table. Every stat an op uses
# must sit in exactly one bucket, or the split would not add up to the score.
BUCKETS: dict[str, tuple[str, ...]] = {
    "dmg": ("damage", "attack_speed", "crit_chance", "crit_mult"),
    "salvo": ("projectiles",),
    "pen": ("penetration",),
    "area": ("area",),
    "surv": ("hp", "armor", "regen", "economy"),
}

# Field ids whose cards carry no weapon of their own. Kept out of the table and
# reported separately rather than silently folded into a weapon.
NO_WEAPON_TYPES = (0, 99)

# The assumptions the model has to guess, and the values the grid tests. Each
# scenario is a patch on the baseline, so a new knob needs one line here only.
SCENARIOS: tuple[tuple[str, dict], ...] = (
    ("baseline", {}),
    ("base 2 proj", {"base_projectiles": 2.0}),
    ("base 3 proj", {"base_projectiles": 3.0}),
    ("area exp 2", {"area_exp": 2.0}),
    ("crowd 0.15", {"clear": 0.15}),
    ("crowd 0.60", {"clear": 0.60}),
)


def baseline() -> dict:
    """The model's own defaults, read when asked, not at import time."""
    return {
        "base_projectiles": S.DEFAULTS["projectiles"],
        "area_exp": S.AREA_EXPONENT,
        "clear": S.WEIGHTS["clear"],
    }


@contextlib.contextmanager
def area_exponent(exp: float):
    """Run with a different area exponent, then put the module back.

    score.py keeps the exponent as a module constant because every caller wants
    the same one. A sensitivity run wants several, so it borrows the constant
    and must hand it back: leaking it would silently retune later rankings.
    """
    old = S.AREA_EXPONENT
    S.AREA_EXPONENT = float(exp)
    try:
        yield
    finally:
        S.AREA_EXPONENT = old


def build_for(ctx: dict) -> S.Build:
    """A start-of-run build with this scenario's base projectile count."""
    return S.Build({**S.DEFAULTS, "projectiles": float(ctx["base_projectiles"])})


def buckets_of(up: S.Upgrade, b: S.Build, weights: dict) -> dict[str, float]:
    """Split one card's log value by stat group.

    Ops inside a group are scored together, so two adds on the same stat keep
    their true (non-additive) worth. Groups multiply different factors, so the
    group scores add to the card's own score.
    """
    out = {}
    for name, stats in BUCKETS.items():
        ops = tuple(o for o in up.ops if o.stat in stats)
        out[name] = S.score(b, S.Upgrade(up.id, up.name, ops), weights) if ops else 0.0
    return out


def as_upgrade(r: dict) -> S.Upgrade:
    return S.Upgrade(
        r["id"],
        r.get("name") or r["id"],
        tuple(S.Op(o["stat"], o["mode"], float(o["value"])) for o in r.get("ops") or ()),
        weight=float(r.get("weight") or 1),
        central_ban=int(r.get("central_ban") or 0),
    )


def rank(rows: list[dict], ctx: dict | None = None) -> list[dict]:
    """Rank every weapon tree best-first under one set of assumptions."""
    ctx = {**baseline(), **(ctx or {})}
    b = build_for(ctx)
    weights = {**S.WEIGHTS, "clear": float(ctx["clear"])}

    trees: dict[int, list[dict]] = {}
    for r in rows:
        t = r.get("type")
        if not t or t in NO_WEAPON_TYPES:
            continue
        trees.setdefault(t, []).append(r)

    out = []
    with area_exponent(ctx["area_exp"]):
        for t, cards in trees.items():
            # the weapon's own card (game_id == type) is the acquisition card,
            # not an upgrade: you buy the weapon once and never draw it again
            tree = [r for r in cards if r["game_id"] != t]
            weight = sum(r.get("weight") or 1 for r in tree)
            priced_w = sum(r.get("weight") or 1 for r in tree if r["ops"])
            acc = {k: 0.0 for k in BUCKETS}
            total = 0.0
            for r in tree:
                w = r.get("weight") or 1
                up = as_upgrade(r)
                sc = S.score(b, up, weights)
                split = buckets_of(up, b, weights)
                total += w * sc
                for k, v in split.items():
                    acc[k] += w * v
            # The split is only useful if it reconciles with the score it
            # splits. If a stat is added to score.py and not to BUCKETS, this
            # raises instead of quietly losing the difference.
            parts = sum(acc.values())
            if abs(parts - total) > 1e-9 * max(1.0, abs(total)):
                raise ValueError(
                    f"{t}: bucket split {parts:.6f} != score {total:.6f}; "
                    f"a stat is missing from BUCKETS")
            out.append({
                "type": t,
                "weapon": cards[0]["_weapon"] if cards else str(t),
                "cards": len(tree),
                "weight": weight,
                "priced_share": (priced_w / weight) if weight else 0.0,
                "wavg": total / weight if weight else 0.0,
                "gain": math.expm1(total / weight if weight else 0.0),
                "buckets": {k: v / weight for k, v in acc.items()},
                "tree": tree,
            })
    out.sort(key=lambda d: -d["wavg"])
    return out


def short(name: str) -> str:
    return name.split(" (")[0]


def tier(wavg: float, top: float) -> str:
    """A / B / C by share of the best tree. Stated rule, not a feel."""
    if top <= 0:
        return "C"
    share = wavg / top
    return "A" if share >= 0.60 else "B" if share >= 0.30 else "C"


def pct(v: float) -> str:
    return f"{math.expm1(v) * 100:+.0f}%"


def show_table(rows: list[dict], detail: bool) -> list[dict]:
    ranked = rank(rows)
    top = ranked[0]["wavg"]
    print("# Weapon trees — one card draw, all model terms")
    print()
    print("`wavg` = expected log value of one draw, weight-aware. `gain` = exp(wavg)-1.")
    print(f"Base assumption: {S.BASE_ASSUMPTION} (engine/score.py).")
    print()
    print("| # | tier | weapon | id | cards | w | priced | gain/draw | dmg | salvo | pen | area | surv |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for i, d in enumerate(ranked, 1):
        bk = d["buckets"]
        print(f"| {i} | {tier(d['wavg'], top)} | {d['weapon']} | {d['type']} | "
              f"{d['cards']} | {d['weight']} | {d['priced_share'] * 100:.0f}% | "
              f"{d['gain'] * 100:+.0f}% | {pct(bk['dmg'])} | {pct(bk['salvo'])} | "
              f"{pct(bk['pen'])} | {pct(bk['area'])} | {pct(bk['surv'])} |")

    if detail:
        b = build_for(baseline())
        for d in ranked:
            print(f"\n## {d['weapon']} — tier {tier(d['wavg'], top)}")
            for r in sorted(d["tree"], key=lambda x: (-(x.get("weight") or 1),
                                                      -S.score(b, as_upgrade(x)))):
                sc = S.score(b, as_upgrade(r))
                props = ", ".join(C.prop_text(p) for p in r.get("props") or ()) or "-"
                print(f"  w{r.get('weight')}  {(r.get('name') or r['id'])[:26]:<28}"
                      f"{props[:34]:<36}{sc:+.3f}")

    priced = [r for r in rows if r.get("ops")]
    print()
    print(f"cards priced by the model: {len(priced)}/{len(rows)}. "
          f"A tree with a low `priced` share is under-measured, not bad.")
    return ranked


def show_grid(rows: list[dict]) -> None:
    """Same ranking under each guessed constant; report movement, not just order."""
    runs = [(name, rank(rows, patch)) for name, patch in SCENARIOS]
    labels = [name for name, _ in runs]
    ranks = {name: {short(d["weapon"]): i for i, d in enumerate(r, 1)}
             for name, r in runs}
    names = [short(d["weapon"]) for d in runs[0][1]]

    print("# Weapon rank under each assumption")
    print()
    print("| weapon | " + " | ".join(labels) + " | spread |")
    print("|---" * (len(labels) + 2) + "|")
    moved: dict[str, list[str]] = {}
    for n in names:
        cells = []
        for name in labels:
            r = ranks[name][n]
            cells.append(f"**{r}**" if r != ranks[labels[0]][n] else str(r))
            if r != ranks[labels[0]][n]:
                moved.setdefault(n, []).append(f"{name}: {r - ranks[labels[0]][n]:+d}")
        spread = max(ranks[name][n] for name in labels) - min(ranks[name][n] for name in labels)
        print(f"| {n} | " + " | ".join(cells) + f" | {spread or '-'} |")

    print()
    if moved:
        print("Weapons whose rank moves, by scenario (negative = moves up):")
        for n, where in sorted(moved.items(), key=lambda kv: -len(kv[1])):
            print(f"  {n:<22} " + "; ".join(where))
    else:
        print("No weapon's rank moves in any scenario.")
    fixed = [n for n in names if n not in moved]
    print()
    print("Weapons whose rank never moves: " + (", ".join(fixed) if fixed else "none"))

    print()
    for name, r in runs:
        print(f"{name:<13} " + ", ".join(short(d["weapon"]) for d in r))

    print()
    print("Gain per draw by scenario:")
    print("| weapon | " + " | ".join(labels) + " |")
    print("|---" * (len(labels) + 1) + "|")
    gain = {name: {short(d["weapon"]): d["gain"] for d in r} for name, r in runs}
    for n in names:
        print(f"| {n} | " + " | ".join(f"{gain[name][n] * 100:+.0f}%" for name in labels) + " |")


def main(argv: list[str]) -> int:
    rows = C.build_rows()
    if not rows:
        print("no weapon trees found")
        return 1
    if "--grid" in argv:
        show_grid(rows)
        return 0
    show_table(rows, detail="--detail" in argv)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
