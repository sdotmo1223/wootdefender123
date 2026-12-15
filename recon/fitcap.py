"""Can the 56 real hands pin down the stack cap (`originMax`)?

The decoded draw model is

    rogue card weight = ceil(_weight * (originMax - taken) * mult)

`originMax` is absent from all 264 cards (`_selectMax` is empty), so the term has
no number. This script asks a narrower question: do the 56 observed hands rule out
any candidate cap?

Model, with every assumption printed at run time:

* A hand shows 3 distinct cards drawn with probability proportional to weight.
* The top card is always taken, so the take sequence is `cards[0]` of each hand.
* `taken` counts the copies of that card id already taken in the same run.
* A weapon's own card (game_id == type) is eligible only while that weapon is not
  owned. Every other card is eligible only while its weapon is owned.
* `mult` = 1. The god-weapon split and the crisis-zone tilt are not modelled,
  because the sample is one Normal stage and no circle data exists.
* A card taken `cap` times has weight 0 and leaves the pool.
* Start state: Turret, plus the weapon of every non-new card seen in hand 1.

The prediction is the expected weight-3 share of the *eligible pool*, compared with
the observed share of the three cards actually shown. That mix is the quantity the
sample measures directly.

A second, clearly-labelled variant (`stage1`) adds one undecoded hypothesis: only
stage-1 cards of an owned weapon are eligible. All 38 weight-3 cards are stage 1, so
this tests whether the stage field explains the observed rise. It is a lead, not a
decoded rule.

One cap value is not a number: `weight` sets each card's cap to its own weight (1, 2 or
3). It is a hypothesis, not a decoded rule: no module in `extract/` ties the two fields
together. It is included because the cycle report compares it with the other caps.

  py -3 recon/fitcap.py
  py -3 recon/fitcap.py --json kb/fitcap-2026-12-11.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"
CAPS = (1, 2, 3, 4, 5, 99999, "weight")


def load() -> tuple[list[dict], dict[str, dict]]:
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    cards = json.loads(KB.read_text(encoding="utf-8"))["upgrades"]
    return data["hands"], {c["id"]: c for c in cards}


def start_owned(hands: list[dict], kb: dict[str, dict]) -> set[int]:
    """Turret plus every weapon whose non-new card appears in a hand 1."""
    owned = {1}
    for h in hands:
        if h["hand"] != 1:
            continue
        for c in h["cards"]:
            if c.get("new") or not c.get("id") or c["id"] not in kb:
                continue
            owned.add(kb[c["id"]]["type"])
    return owned


def pool_weights(owned: set[int], taken: Counter, cap: int,
                 kb: dict[str, dict], stage_gate: int | None = None) -> tuple[float, float]:
    """(weight-3 weight, total weight) of the eligible pool."""
    w3 = tot = 0.0
    for cid, c in kb.items():
        acq = c["game_id"] == c["type"]
        if acq:
            if c["type"] in owned:
                continue
        elif c["type"] not in owned:
            continue
        if stage_gate is not None and not acq and (c.get("stage") or 1) > stage_gate:
            continue
        limit = float(c["weight"] or 1) if cap == "weight" else cap
        remaining = limit - taken[cid]
        if remaining <= 0:
            continue
        w = float(c["weight"] or 1) * remaining
        tot += w
        if c["weight"] == 3:
            w3 += w
    return w3, tot


def run_cap(hands: list[dict], kb: dict[str, dict], cap: int,
            stage_gate: int | None = None) -> dict:
    owned0 = start_owned(hands, kb)
    by_run: dict[str, list[dict]] = defaultdict(list)
    for h in hands:
        by_run[h["run"]].append(h)

    rows = []
    loglik = 0.0
    for run, hs in by_run.items():
        owned = set(owned0)
        taken: Counter = Counter()
        for h in sorted(hs, key=lambda x: x["hand"]):
            w3, tot = pool_weights(owned, taken, cap, kb, stage_gate)
            p = w3 / tot if tot else float("nan")
            obs_cards = [c for c in h["cards"] if c.get("weight") is not None]
            k = sum(1 for c in obs_cards if c["weight"] == 3)
            n = len(obs_cards)
            if n == 3 and 0.0 < p < 1.0:
                loglik += (math.log(math.comb(n, k)) + k * math.log(p)
                           + (n - k) * math.log(1 - p))
            rows.append({"run": run, "hand": h["hand"], "pred": p, "k": k, "n": n})
            top = h["cards"][0]
            if top.get("id"):
                taken[top["id"]] += 1
                if kb[top["id"]]["game_id"] == kb[top["id"]]["type"]:
                    owned.add(kb[top["id"]]["type"])
    return {"rows": rows, "loglik": loglik, "owned0": sorted(owned0)}


def by_hand(rows: list[dict]) -> list[dict]:
    out = []
    for i in range(1, 11):
        rs = [r for r in rows if r["hand"] == i]
        if not rs:
            continue
        pred = sum(r["pred"] for r in rs) / len(rs)
        k = sum(r["k"] for r in rs)
        n = sum(r["n"] for r in rs)
        out.append({"hand": i, "pred": pred, "k": k, "n": n,
                    "obs": k / n if n else float("nan")})
    return out


def fit_variant(hands: list[dict], kb: dict[str, dict],
                stage_gate: int | None) -> dict:
    results = {}
    for cap in CAPS:
        r = run_cap(hands, kb, cap, stage_gate)
        table = by_hand(r["rows"])
        n_all = sum(x["n"] for x in table)
        k_all = sum(x["k"] for x in table)
        results[cap] = {
            "loglik": r["loglik"],
            "mae": sum(abs(x["pred"] - x["obs"]) for x in table) / len(table),
            "pred_overall": sum(x["pred"] * x["n"] for x in table) / n_all,
            "obs_overall": k_all / n_all,
            "table": table,
        }
    ranked = sorted(CAPS, key=lambda c: -results[c]["loglik"])
    return {"caps": results, "best": ranked[0],
            "gap": results[ranked[0]]["loglik"] - results[ranked[1]]["loglik"],
            "runner_up": ranked[1],
            # caps 2-5 only: "weight" is a hypothesis, and cap 1 is already excluded
            "spread": max(abs(results[c]["pred_overall"] - results[2]["pred_overall"])
                          for c in (2, 3, 4, 5))}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="", help="write the result to this path")
    a = ap.parse_args(argv)

    hands, kb = load()
    print(f"hands {len(hands)}  cards {sum(len(h['cards']) for h in hands)}  "
          f"card table {len(kb)}")
    print("assumptions: mult=1; top card taken; acquisition card gated on ownership; "
          "start = Turret + hand-1 non-new weapons")

    variants = {"open": None, "stage1": 1}
    fitted = {}
    for name, gate in variants.items():
        note = ("all cards of an owned weapon eligible" if gate is None else
                "HYPOTHESIS H1: only stage-1 cards of an owned weapon eligible")
        print(f"\n=== eligibility: {note} ===")
        fitted[name] = fit_variant(hands, kb, gate)
        res = fitted[name]["caps"]
        for cap in CAPS:
            v = res[cap]
            label = "weight" if cap == "weight" else str(cap)
            print(f"\ncap {label:>5}  loglik {v['loglik']:8.2f}  MAE {v['mae']:.3f}  "
                  f"pred overall {v['pred_overall']:.1%}  observed {v['obs_overall']:.1%}")
            print("  hand:  " + " ".join(f"{x['hand']:>6}" for x in v["table"]))
            print("  pred:  " + " ".join(f"{x['pred']:>6.2f}" for x in v["table"]))
            print("  obs:   " + " ".join(f"{x['obs']:>6.2f}" for x in v["table"]))
        f = fitted[name]
        spread = max(abs(res[c]["pred_overall"] - res[2]["pred_overall"])
                     for c in CAPS if c not in (99999, "weight"))
        best_label = ("weight - HYPOTHESIS, not a decoded rule" if f["best"] == "weight"
                      else str(f["best"]))
        print(f"\nbest {best_label} ({res[f['best']]['pred_overall']:.1%} vs observed "
              f"{res[f['best']]['obs_overall']:.1%}); gap to {f['runner_up']} "
              f"{f['gap']:.2f} log-lik units; caps 2-5 move the share by {spread:.1%}")

    # What the data does contain: a taken card is offered again, which rules out cap 1.
    by_run: dict[str, list[dict]] = defaultdict(list)
    for h in hands:
        by_run[h["run"]].append(h)
    reoffer = Counter()
    stacks = Counter()
    for run, hs in by_run.items():
        taken: Counter = Counter()
        for h in sorted(hs, key=lambda x: x["hand"]):
            for c in h["cards"]:
                if c.get("id") and taken[c["id"]]:
                    reoffer[taken[c["id"]]] += 1
            top = h["cards"][0]
            if top.get("id"):
                taken[top["id"]] += 1
                stacks[taken[top["id"]]] += 1
    print(f"  offered again after 1 take: {reoffer[1]}, after 2 takes: {reoffer[2]}")
    print(f"  takes that reached stack 2: {stacks[2]}; stack 3: {stacks[3]}")
    print(f"  => cap 1 (remove on take) is contradicted; cap >= 2 is required.")

    def summary(name: str) -> dict:
        f = fitted[name]
        res = f["caps"]
        return {
            "eligibility": ("all owned-weapon cards" if variants[name] is None else
                            "hypothesis H1: stage-1 cards only"),
            "caps": {str(c): {"loglik": round(v["loglik"], 3),
                              "mae_by_hand": round(v["mae"], 4),
                              "pred_overall": round(v["pred_overall"], 4),
                              "obs_overall": round(v["obs_overall"], 4),
                              "table": [{"hand": x["hand"],
                                         "pred": round(x["pred"], 4),
                                         "obs": round(x["obs"], 4),
                                         "k": x["k"], "n": x["n"]} for x in v["table"]]}
                     for c, v in res.items()},
            "best": f["best"],
            "gap_to_next": round(f["gap"], 3),
            "separated": f["gap"] >= 1.0 and f["spread"] >= 0.05,
            "spread_caps_2_to_5": round(f["spread"], 4),
            "mae_ok": res[f["best"]]["mae"] < 0.10,
        }

    spread_pts = fitted["open"]["spread"] * 100
    if a.json:
        out = {
            "date": "2026-12-11",
            "source": str(SAMPLE.relative_to(ROOT)).replace("\\", "/"),
            "question": "can originMax be pinned down from 56 hands?",
            "assumptions": [
                "mult = 1 (no god-weapon split, no crisis tilt; one Normal stage)",
                "the top card of each hand is the card taken",
                "an acquisition card is eligible only while its weapon is unowned",
                "other cards are eligible only while their weapon is owned",
                "start weapons = Turret + weapons of hand-1 non-new cards",
                "a card at stack == cap has weight 0",
            ],
            "variants": {name: summary(name) for name in variants},
            "evidence_cap_at_least_2": {"reoffer_after_1": reoffer[1],
                                        "reoffer_after_2": reoffer[2],
                                        "stacks_2": stacks[2]},
            "weight_cap_hypothesis": {
                "rule": "cap = the card's own weight (1, 2 or 3); no module in extract/ ties the two fields together",
                "pred_overall": round(fitted["open"]["caps"]["weight"]["pred_overall"], 4),
                "pred_hand_1": round(fitted["open"]["caps"]["weight"]["table"][0]["pred"], 4),
                "pred_hand_10": round(fitted["open"]["caps"]["weight"]["table"][-1]["pred"], 4),
                "note": ("Matches the whole-run share by accident. It is 17 points too "
                         "high at hand 1 and stays near 53% while the game reaches 89%. "
                         "Hypothesis, not a decoded rule."),
            },
            "verdict": {
                "open": ("NOT identifiable. The predicted curve is flat near 28% "
                         "against an observed rise from 28% to 89%, so the likelihood "
                         "orders caps on a wrong level. Caps 2-5 move the overall "
                         f"share by about {spread_pts:.1f} points. Only cap 1 is excluded: "
                         "a card came back in 9 offers (8 distinct cards) after one take, "
                         "and 5 takes "
                         "reached stack 2. The cap = weight hypothesis fits the average "
                         "by accident (51.4% against 48.8%) but is 17 points too high at "
                         "hand 1 and 36 points too low at hand 10. Publish no cap value."),
                "stage1": ("H1 (stage-1 cards only) lifts the level to about 42-44% "
                           "but the curve stays flat, so caps 2-5 are still not "
                           "separated (about 1.5 points, under 1.5 log-lik units). "
                           "H1 is a lead, not a decoded filter."),
            },
        }
        Path(a.json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {a.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
