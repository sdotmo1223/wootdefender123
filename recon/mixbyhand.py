"""What the level-up hand shows, by hand number, from the 56 observed hands only.

No draw model is used here. The model predicts a flat ~45% weight-3 share while the
sample rises to 89%, so the honest answer to "what will show up at level L" is the
observed table. Every interval is a 95% Wilson score interval.

  py -3 recon/mixbyhand.py
"""
from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def pct(x: float) -> str:
    return "  n/a" if math.isnan(x) else f"{100 * x:5.1f}%"


def main() -> int:
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    kb = json.loads(KB.read_text(encoding="utf-8"))["upgrades"]
    name_of = {c["game_id"]: c.get("name") or c["id"] for c in kb}
    type_of = {c["id"]: c.get("type") for c in kb}

    def weapon(card: dict) -> str:
        """The card's weapon, from the card table. The sample file names cards but
        does not carry `type`, so join on the card id first."""
        t = type_of.get(card.get("id"))
        return name_of.get(t) or card["name"]

    for h in hands:
        for c in h["cards"]:
            c["weapon"] = weapon(c)

    by_hand: dict[int, list[dict]] = {}
    for h in hands:
        by_hand.setdefault(h["hand"], []).append(h)

    print(f"hands {len(hands)}  cards {sum(len(h['cards']) for h in hands)}  "
          f"runs {len({h['run'] for h in hands})}")

    print("\nper hand number (hand is the unit for at least-one)")
    print(f"{'hand':>4} {'lv':>3} {'hands':>5} {'cards':>5} {'w3 share':>9} {'95% CI':>16} "
          f"{'new share':>10} {'95% CI':>16} {'P>=1 w3':>8} {'P>=2 w3':>8} {'mean w3':>8}")
    for hn in sorted(by_hand):
        hs = by_hand[hn]
        cards = [c for h in hs for c in h["cards"]]
        n = len(cards)
        k3 = sum(1 for c in cards if c.get("weight") == 3)
        kn = sum(1 for c in cards if c.get("new"))
        lo3, hi3 = wilson(k3, n)
        lon, hin = wilson(kn, n)
        at1 = sum(1 for h in hs if sum(1 for c in h["cards"] if c.get("weight") == 3) >= 1)
        at2 = sum(1 for h in hs if sum(1 for c in h["cards"] if c.get("weight") == 3) >= 2)
        l1, h1 = wilson(at1, len(hs))
        l2, h2 = wilson(at2, len(hs))
        mean_w3 = sum(sum(1 for c in h["cards"] if c.get("weight") == 3) for h in hs) / len(hs)
        print(f"{hn:>4} {hn + 1:>3} {len(hs):>5} {n:>5} {pct(k3 / n):>9} "
              f"[{pct(lo3)},{pct(hi3)}] {pct(kn / n):>10} [{pct(lon)},{pct(hin)}] "
              f"{at1}/{len(hs):<6} {at2}/{len(hs):<6} {mean_w3:>8.2f}")
        del l1, h1, l2, h2

    print("\nearly (hands 1-5) and late (hands 6+)")
    for label, sel in (("1-5", lambda hn: hn <= 5), ("6-10", lambda hn: hn >= 6)):
        hs = [h for h in hands if sel(h["hand"])]
        cards = [c for h in hs for c in h["cards"]]
        k3 = sum(1 for c in cards if c.get("weight") == 3)
        kn = sum(1 for c in cards if c.get("new"))
        lo3, hi3 = wilson(k3, len(cards))
        lon, hin = wilson(kn, len(cards))
        at1 = sum(1 for h in hs if any(c.get("weight") == 3 for c in h["cards"]))
        l1, h1 = wilson(at1, len(hs))
        print(f"  hands {label:<5} {len(hs):>2} hands {len(cards):>3} cards  "
              f"w3 {k3}/{len(cards)} = {pct(k3 / len(cards))} [{pct(lo3)},{pct(hi3)}]  "
              f"new {kn}/{len(cards)} = {pct(kn / len(cards))} [{pct(lon)},{pct(hin)}]  "
              f"P>=1 w3 {at1}/{len(hs)} = {pct(at1 / len(hs))} [{pct(l1)},{pct(h1)}]")

    print("\nweapon mix, offers per weapon")
    for label, sel in (("hands 1-5", lambda hn: hn <= 5), ("hands 6+", lambda hn: hn >= 6)):
        cards = [c for h in hands if sel(h["hand"]) for c in h["cards"]]
        cnt = Counter(c["weapon"] for c in cards)
        top = ", ".join(f"{w} {k}" for w, k in cnt.most_common(3))
        print(f"  {label:<9} distinct weapons {len(cnt):>2} of {len(cards)} offers | "
              f"top: {top}")

    print("\nlookup table: at level L, expect this in one hand")
    print(f"{'level':>5} {'mean w3 of 3':>13} {'P(no w3)':>9} {'P(>=1 w3)':>10} {'P(new weapon)':>14}")
    for hn in sorted(by_hand):
        hs = by_hand[hn]
        w3 = [sum(1 for c in h["cards"] if c.get("weight") == 3) for h in hs]
        mean = sum(w3) / len(w3)
        zero = sum(1 for x in w3 if x == 0) / len(w3)
        anynew = sum(1 for h in hs if any(c.get("new") for c in h["cards"])) / len(hs)
        print(f"{hn + 1:>5} {mean:>13.2f} {pct(zero):>9} {pct(1 - zero):>10} {pct(anynew):>14}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
