"""Join the recorded hands with the card table and test the weight-3 share.

The panel badge is not the weight: every card in the sample shows the same
badge, while the table has weights 1, 2 and 3. So the weight comes from
`kb/upgrades.json`, matched by card name.

  python recon/handsample.py --hands local-only/agent-play/hands-2026-12-11.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def binom_two_sided(k: int, n: int, p: float) -> float:
    """Exact two-sided binomial test: sum of all outcomes no more likely than k."""
    def pmf(i: int) -> float:
        return math.comb(n, i) * p ** i * (1 - p) ** (n - i)
    obs = pmf(k)
    return min(1.0, sum(pmf(i) for i in range(n + 1) if pmf(i) <= obs * (1 + 1e-9)))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hands", required=True)
    ap.add_argument("--kb", default=str(ROOT / "kb" / "upgrades.json"))
    ap.add_argument("--out", default="")
    ap.add_argument("--md", default="", help="write a markdown table with panel links to this path")
    args = ap.parse_args(argv)

    kb = json.loads(Path(args.kb).read_text(encoding="utf-8"))["upgrades"]
    by_name: dict[str, list[dict]] = {}
    for c in kb:
        by_name.setdefault(c["name"], []).append(c)

    data = json.loads(Path(args.hands).read_text(encoding="utf-8"))
    rows = []
    missing: set[str] = set()
    for run, hands in data["runs"].items():
        for i, hand in enumerate(hands, start=1):
            cards = []
            for c in hand:
                hit = by_name.get(c["name"], [])
                if c.get("id"):  # a name shared by two cards (Field Amplification)
                    hit = [x for x in hit if x["id"] == c["id"]] or hit
                if len(hit) != 1:
                    missing.add(f"{c['name']} ({len(hit)} matches)")
                if len(hit) == 2 and not c.get("id"):
                    # Same name, two cards with different weights: take the one whose
                    # text matches what the panel showed, else drop it.
                    hit = []
                cards.append({"name": c["name"], "new": c.get("new", False),
                              "weight": hit[0]["weight"] if len(hit) == 1 else None,
                              "id": hit[0]["id"] if len(hit) == 1 else None})
            rows.append({"run": run, "hand": i, "level": i + 1, "cards": cards})

    flat = [c for r in rows for c in r["cards"]]
    known = [c for c in flat if c["weight"] is not None]
    w = Counter(c["weight"] for c in known)
    n = len(known)
    k3 = w[3]
    share = k3 / n if n else 0.0
    new_w = Counter(c["weight"] for c in known if c["new"])
    old_w = Counter(c["weight"] for c in known if not c["new"])

    print(f"hands {len(rows)}  cards {len(flat)}  resolved {n}")
    if missing:
        print("unresolved:", ", ".join(sorted(missing)))
    print(f"weights {dict(sorted(w.items()))}")
    print(f"weight-3 share {share:.3f} ({k3}/{n})")
    print(f"  new-weapon cards: {dict(sorted(new_w.items()))}")
    print(f"  upgrade cards:    {dict(sorted(old_w.items()))}")
    for p in (1 / 3, 0.78):
        print(f"  exact two-sided p vs {p:.3f}: {binom_two_sided(k3, n, p):.4g}")
    by_run = {run: sum(1 for r in rows if r["run"] == run and
                       any(c["weight"] == 3 for c in r["cards"])) for run in data["runs"]}
    print("hands with a weight-3 card, by run:", by_run)
    print("weight-3 share by hand number:")
    for i in range(1, max(len(h) for h in data["runs"].values()) + 1):
        cs = [c for r in rows if r["hand"] == i for c in r["cards"] if c["weight"] is not None]
        if cs:
            print(f"  hand {i:2d}: {sum(1 for c in cs if c['weight'] == 3)}/{len(cs)}")

    if args.md:
        lines = ["| run | hand | level | cards (weight) | frame |", "|---|---|---|---|---|"]
        for r in rows:
            names = ", ".join(f"{c['name']} ({c['weight']}{', new' if c['new'] else ''})"
                             for c in r["cards"])
            link = f"../local-only/agent-play/panels/{r['run']}/hand_{r['hand']:03d}.png"
            lines.append(f"| {r['run']} | {r['hand']} | LV.{r['level']} | {names} | [PNG]({link}) |")
        Path(args.md).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"wrote {args.md} ({len(rows)} rows)")

    if args.out:
        Path(args.out).write_text(json.dumps({
            "stage": data.get("stage"), "rule": data.get("rule"),
            "hands": rows, "cards": n, "weights": dict(sorted(w.items())),
            "weight3_share": share,
            "p_vs_third": binom_two_sided(k3, n, 1 / 3),
            "p_vs_078": binom_two_sided(k3, n, 0.78),
        }, indent=2), encoding="utf-8")
        print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
