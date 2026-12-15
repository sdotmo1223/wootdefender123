"""How many distinct cards does the game really offer at a given hand number?

The decoded model (engine/pool.py + README) says about 56 eligible cards at hand 1 and
about 89-105 by hands 4-10: every card of every owned weapon, plus every weapon's
acquisition card. This script asks how large the set the game actually draws from is.

Three estimators, all from the 168 offers in kb/draw-sample-2026-12-11.json:

1. **Chao1** (bias-corrected): S + f1(f1-1) / (2(f2+1)), from singletons f1 and
   doubletons f2. It estimates how many distinct cards exist, so it does not assume the
   pool is closed.
2. **Coverage**: C = 1 - f1/n, then N = S / C. It estimates the pool as seen / share
   seen. Same family as Good-Turing.
3. **Uniform-binomial expectation**: how many distinct cards 18 draws would show if the
   model's eligible set were drawn evenly. Used only as a yardstick, because the real
   draw is weighted and weighted draws repeat more, not less.

Pairwise mark-recapture (Chapman/Lincoln-Petersen) is deliberately not the headline:
each run shows 3 cards at a hand, so every run pair yields m = 0 or 1 and the estimator
can only return 15 or 7. The script prints that degeneracy so nobody quotes it.

Reads: kb/draw-sample-2026-12-11.json, kb/pool-check-2026-12-11.json. Writes: nothing.

  py -3 recon/poolexp.py
"""
from __future__ import annotations

import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
CHECK = ROOT / "kb" / "pool-check-2026-12-11.json"


def chao1(counts: Counter) -> tuple[int, int, int, float]:
    """Observed distinct, singletons, doubletons, bias-corrected Chao1."""
    s_obs = len(counts)
    f1 = sum(1 for v in counts.values() if v == 1)
    f2 = sum(1 for v in counts.values() if v == 2)
    return s_obs, f1, f2, s_obs + (f1 * (f1 - 1)) / (2 * (f2 + 1))


def coverage_n(counts: Counter, draws: int) -> float:
    """N = S / (1 - f1/draws); nan when every card was seen once."""
    f1 = sum(1 for v in counts.values() if v == 1)
    if draws == 0 or f1 >= draws:
        return float("nan")
    return len(counts) / (1 - f1 / draws)


def uniform_distinct(n: float, draws: int) -> float:
    """Expected distinct cards when drawing evenly from n with replacement."""
    if n <= 0:
        return float("nan")
    return n * (1 - (1 - 1 / n) ** draws)


def main() -> int:
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    check = json.loads(CHECK.read_text(encoding="utf-8"))["deduced"]
    runs = sorted(data["runs"]) if "runs" in data else sorted({h["run"] for h in data["hands"]})

    per_hand: dict[int, dict[str, list[str]]] = defaultdict(dict)
    for h in data["hands"]:
        per_hand[h["hand"]][h["run"]] = [c["id"] for c in h["cards"] if c.get("id")]

    # model eligible count per hand number, averaged over the runs that reached it
    acc: dict[int, list[int]] = defaultdict(list)
    for run in check["runs"].values():
        for h in run["hands"]:
            acc[h["hand"]].append(h["eligible_count"])
    model = {k: sum(v) / len(v) for k, v in acc.items()}

    print("pool-size estimates per hand number (18 offers, 6 runs; 15 offers, 5 runs at hand 9)")
    print(f"{'hand':>4} {'runs':>5} {'offers':>7} {'seen':>5} {'f1':>3} {'f2':>3} "
          f"{'Chao1':>7} {'coverN':>7} {'model':>6} {'unifExp':>8}")

    for hand in sorted(per_hand):
        ids = [cid for run in runs if run in per_hand[hand] for cid in per_hand[hand][run]]
        counts = Counter(ids)
        draws = len(ids)
        s_obs, f1, f2, chao = chao1(counts)
        cov = coverage_n(counts, draws)
        n_model = model.get(hand, float("nan"))
        print(f"{hand:>4} {len(per_hand[hand]):>5} {draws:>7} {s_obs:>5} {f1:>3} {f2:>3} "
              f"{chao:>7.1f} {cov:>7.1f} {n_model:>6.0f} {uniform_distinct(n_model, draws):>8.1f}")

    # Pooled over hands 1-8, the depth every run reached. The pool is not closed here:
    # it grows as weapons are acquired, so this is a rough comparison only.
    depth = min(max(h["hand"] for h in data["hands"] if h["run"] == r) for r in runs)
    ids = [c["id"] for h in data["hands"] if h["hand"] <= depth for c in h["cards"] if c.get("id")]
    counts = Counter(ids)
    s_obs, f1, f2, chao = chao1(counts)
    cov = coverage_n(counts, len(ids))
    print(f"\npooled hands 1-{depth}: {len(ids)} offers, {s_obs} distinct, f1 {f1}, f2 {f2}, "
          f"Chao1 {chao:.1f}, coverage N {cov:.1f}")

    print("\npairwise Chapman (reported only to show it is degenerate at 3 cards per run)")
    for hand in (1, 4, 8):
        sets = per_hand[hand]
        ms = Counter(len(set(sets[a]) & set(sets[b])) for a, b in
                     itertools.combinations(sorted(sets), 2))
        n1 = len(next(iter(sets.values())))
        vals = sorted({((n1 + 1) * (n1 + 1) / (m + 1)) - 1 for m in ms})
        print(f"  hand {hand}: recapture counts per run pair {dict(sorted(ms.items()))} "
              f"-> estimates {vals}")

    # The model's claim can be checked without any estimator, if the pool were even:
    # at hand 1 it says 56 cards, so 18 draws should show about 15-16 distinct.
    for hand in (1, 3, 8):
        sets = per_hand[hand]
        draws = sum(len(v) for v in sets.values())
        seen = len({cid for v in sets.values() for cid in v})
        n_model = model.get(hand, float("nan"))
        print(f"hand {hand}: model {n_model:.0f} eligible -> {uniform_distinct(n_model, draws):.1f} "
              f"distinct expected if even; observed {seen}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
