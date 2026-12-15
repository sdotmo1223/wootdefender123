"""How much sample does the 56-hand draw sample actually carry?

Standard library only.  Run:  py -3 recon/power.py

Reads kb/draw-sample-2026-12-11.json (56 hands, 3 cards each) and prints:
  * the weight-3 share with 95% Wilson intervals, for the whole sample and by phase
  * a hand-cluster bootstrap interval (a hand is the sampling unit, not a card)
  * the design effect and the effective number of independent cards
  * a power table: cards and hands needed for a given margin
  * per-hand-number counts and intervals
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "kb" / "draw-sample-2026-12-11.json"
SEED = 20261211
BOOT = 20000


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval. Better than the normal interval for small n."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def need(p: float, margin: float, z: float = 1.96) -> float:
    """Cards needed for a +-margin normal-approximation interval at share p."""
    return (z / margin) ** 2 * p * (1 - p)


def k3(cards: list[dict]) -> int:
    return sum(1 for c in cards if c.get("weight") == 3)


def usable(cards: list[dict]) -> list[dict]:
    return [c for c in cards if c.get("weight") is not None]


def line(label: str, k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    p = k / n if n else 0.0
    return (f"{label:<26} {k:>4}/{n:<4} = {p:6.1%}   95% Wilson "
            f"[{lo:5.1%}, {hi:5.1%}]  width {(hi - lo) * 100:4.1f} pp")


def main() -> int:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    hands = data["hands"]
    per_hand = [usable(h["cards"]) for h in hands]

    flat = [c for h in per_hand for c in h]
    print(f"hands {len(hands)}  cards {len(flat)}  weight-3 cards {k3(flat)}")
    print()
    print(line("all hands", k3(flat), len(flat)))
    print()

    def subset(lo: int, hi: int) -> list[dict]:
        return [c for h in hands if lo <= h["hand"] <= hi for c in usable(h["cards"])]

    early, late, verylate = subset(1, 5), subset(6, 99), subset(7, 10)
    print(line("hands 1-5", k3(early), len(early)))
    print(line("hands 6+", k3(late), len(late)))
    print(line("hands 7-10", k3(verylate), len(verylate)))
    print()

    # Cluster bootstrap: resample whole hands. Cards inside a hand share one pool,
    # so a card-level interval understates the uncertainty.
    rng = random.Random(SEED)
    shares = []
    for _ in range(BOOT):
        draw = [per_hand[rng.randrange(len(per_hand))] for _ in per_hand]
        cs = [c for h in draw for c in h]
        shares.append(k3(cs) / len(cs))
    shares.sort()
    lo = shares[int(0.025 * BOOT)]
    hi = shares[int(0.975 * BOOT) - 1]
    print(f"hand-cluster bootstrap ({BOOT} draws, seed {SEED}): "
          f"[{lo:.1%}, {hi:.1%}]")
    print()

    # Design effect: variance of the per-hand share against the binomial variance
    # for 3 independent cards. deff > 1 means the hands are correlated.
    p = k3(flat) / len(flat)
    hs = [k3(h) / len(h) for h in per_hand if len(h) == 3]
    mean = sum(hs) / len(hs)
    var = sum((x - mean) ** 2 for x in hs) / (len(hs) - 1)
    deff = 3 * var / (p * (1 - p))
    print(f"per-hand share: mean {mean:.1%}  sd {math.sqrt(var):.3f}")
    print(f"design effect {deff:.2f} -> effective independent cards "
          f"{len(flat) / deff:.0f} of {len(flat)}")
    print()

    print("power table (normal approximation, 95%):")
    print(f"  {'share':>6} {'margin':>7} {'cards':>7} {'hands':>7}")
    rows = [(0.5, 0.10), (0.5, 0.05), (0.5, 0.03), (0.5, 0.02),
            (k3(late) / len(late), 0.10), (k3(late) / len(late), 0.05)]
    for share, margin in rows:
        n = need(share, margin)
        print(f"  {share:6.1%} {margin * 100:6.0f}pp {math.ceil(n):7d} "
              f"{math.ceil(n / 3):7d}")
    print(f"  (hands = cards / 3, rounded up; runs are about 9.3 hands each)")
    print()

    print("per hand number:")
    for i in range(1, 11):
        cs = [c for h in hands if h["hand"] == i for c in usable(h["cards"])]
        if cs:
            print("  " + line(f"hand {i}", k3(cs), len(cs)))
        else:
            print(f"  hand {i:<20} no observations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
