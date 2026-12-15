"""How does the game build the three cards of one level-up hand?

DECODED (bytecode, `extract/BattleRougePool.dump.txt`):

* proto #53 `randomCardsInPool(self, n, level?, hasReplace, level)`:
  - builds the drop group with `createRougeDropGroup(level, _cardWeightFunc)`, which
    returns the card list and a weight per card (`ceil(_weight * (cap - taken) * mult)`,
    proto #46 [0043]-[0050], [0103]-[0118]);
  - overwrites the weight of each **acquisition card** (card id == weapon id) with
    `_stageStarNum - (stars % _stageStarNum)`, and with 0 when the weapon is at max star
    ([0031]-[0048]). `_stageStarNum = 4` (`extract/lua/index.json` line 211384);
  - draws `n` cards with `dropFromGroup(cards, weights, fn)`, and after each pick sets
    `weights[picked] = 0`, so one hand never contains the same card twice
    ([0093]-[0094]);
  - calls `randomFinalCards()` only when the pool cannot fill the hand ([0062],
    [0099]-[0108]). It is a fallback, not an extra card: with 55-110 eligible cards it
    never runs (`docs/finalcard-2026-12-11.md`).
  So a hand is n (3) weighted draws without replacement from one pool.

* proto #57 `randomDeathDraw`: five draws from groups keyed 2/3/4 with
  `_battle_draw_weight = {2: 7500, 3: 2000, 4: 500}`, and a group is removed after it
  is drawn. This is the death drop, NOT the level-up hand.

* `_battle_draw_fix_group = {2: 1, 3: 2, 4: 1, 5: 3}` has **no reader** in any dumped
  module (only the name appears, in `extract/lua/index.json`). It cannot be applied.

HYPOTHESES tested here:

  H1  every slot has the same mix (the shown order is shuffled, so position carries no
      information);
  H2  a hand's mix equals the pool's mix (independent of which slot is which).

Both follow from the decoded code. The script tests H1 on the sample and measures what
the decoded acquisition-weight rule does to the predicted curve.

  py -3 recon/drawtiers.py
"""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"
START = {1, 5}
STAR_PER_STAGE = 4
OBSERVED = {1: 0.278, 2: 0.222, 3: 0.167, 4: 0.278, 5: 0.444,
            6: 0.667, 7: 0.556, 8: 0.778, 9: 0.867, 10: 0.889}


def fisher2x2(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact p for [[a, b], [c, d]]."""
    n1, n2, k = a + b, c + d, a + c
    tot = n1 + n2
    row = range(max(0, k - n2), min(k, n1) + 1)

    def p(x):
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(tot, k)

    obs = p(a)
    return sum(p(x) for x in row if p(x) <= obs + 1e-12)


def load():
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    cards = {c["game_id"]: c for c in
             json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    return hands, cards


def pool(cards, owned, taken, stars, cap, acq_stars: bool):
    w3 = tot = 0.0
    for cid, c in cards.items():
        acq = c["game_id"] == c["type"]
        if acq:
            if c["type"] in owned:
                continue
        elif c["type"] not in owned:
            continue
        limit = float(c["weight"] or 1) if cap == "weight" else cap
        left = limit - taken[cid]
        if left <= 0:
            continue
        if acq and acq_stars:
            w = float(STAR_PER_STAGE - stars[c["type"]] % STAR_PER_STAGE)
        else:
            w = float(c["weight"] or 1) * left
        if w <= 0:
            continue
        tot += w
        if c["weight"] == 3:
            w3 += w
    return w3, tot


def replay(hands, cards, cap, acq_stars: bool) -> dict[int, float]:
    by_run: dict[str, list[dict]] = defaultdict(list)
    for h in hands:
        by_run[h["run"]].append(h)
    per: dict[int, list[float]] = defaultdict(list)
    for hs in by_run.values():
        owned = set(START)
        taken: Counter = Counter()
        stars: Counter = Counter()
        for h in sorted(hs, key=lambda x: x["hand"]):
            w3, tot = pool(cards, owned, taken, stars, cap, acq_stars)
            if tot:
                per[h["hand"]].append(w3 / tot)
            top = h["cards"][0]
            cid = int(top["id"].split("_")[1])
            taken[cid] += 1
            stars[cards[cid]["type"]] += 1
            if cards[cid]["game_id"] == cards[cid]["type"]:
                owned.add(cards[cid]["type"])
    return {h: sum(v) / len(v) for h, v in per.items()}


def mae(pred: dict[int, float]) -> float:
    hs = [h for h in pred if h in OBSERVED]
    return sum(abs(pred[h] - OBSERVED[h]) for h in hs) / len(hs)


def main() -> int:
    hands, cards = load()
    print(f"hands {len(hands)}  cards {sum(len(h['cards']) for h in hands)}  "
          f"card table {len(cards)}")
    print("assumptions: start = Turret + Distortion Field; top card taken; "
          f"acquisition weight = {STAR_PER_STAGE} - (stars % {STAR_PER_STAGE}); "
          "hand = 3 pooled draws, no repeat")

    # slot structure of the sample
    early = [h for h in hands if h["hand"] <= 5]
    late = [h for h in hands if h["hand"] >= 6]
    print("\nweight-1 count by slot (order is shuffled before it is shown):")
    for label, hs in (("hands 1-5", early), ("hands 6-10", late)):
        cells = []
        for s in (1, 2, 3):
            cards_s = [h["cards"][s - 1] for h in hs]
            k = sum(1 for c in cards_s if c["weight"] == 1)
            cells.append(f"slot {s}: {k}/{len(cards_s)}")
        print(f"  {label:10s} " + "   ".join(cells))

    s3 = [h["cards"][2] for h in early]
    s12 = [h["cards"][i] for h in early for i in (0, 1)]
    a = sum(1 for c in s3 if c["weight"] == 1)
    b = len(s3) - a
    c = sum(1 for x in s12 if x["weight"] == 1)
    d = len(s12) - c
    p = fisher2x2(a, b, c, d)
    print(f"  early weight-1: slot 3 {a}/{a + b} vs slots 1-2 {c}/{c + d}, "
          f"two-sided Fisher p = {p:.4f}")

    dup = sum(1 for h in hands if len({x["id"] for x in h["cards"]}) < 3)
    print(f"  hands with a repeated card: {dup}/{len(hands)} "
          "(decoded: a picked card gets weight 0 for the rest of the hand)")

    print("\npredicted weight-3 share by hand (model = pool mix):")
    rows = {}
    for cap in (3, "weight"):
        for acq in (False, True):
            pred = replay(hands, cards, cap, acq)
            label = f"cap {cap}{' + acquisition weight' if acq else ''}"
            rows[label] = pred
            print(f"  {label:26s} MAE {mae(pred):.3f}  " +
                  " ".join(f"{pred.get(h, float('nan')):.2f}" for h in range(1, 11)))
    print(f"  {'observed':26s}       " +
          " ".join(f"{OBSERVED[h]:.2f}" for h in range(1, 11)))

    base = rows["cap 3"]
    with_acq = rows["cap 3 + acquisition weight"]
    print(f"\nacquisition-weight rule moves hand 1 by {with_acq[1] - base[1]:+.1%} "
          f"and hand 10 by {with_acq[10] - base[10]:+.1%}")

    # what a hand-level rule can and cannot do
    print("\nwhat the decoded draw code predicts:")
    print("  * a hand's weight-3 share equals the pool's share (draws are weighted picks)")
    print("  * no repeat inside a hand: seen 0/56, so this part is correct")
    print("  * early slot 3 holds 25/30 weight 1 against 37/60 for slots 1-2; the")
    print("    order is shuffled, so this is a weak positional signal, not a rule")
    print("  * randomFinalCards is a fallback that never fires (docs/finalcard)")
    print("  * the 28% -> 89% rise is not produced: every cap stays near 28-53% at hand 10")

    print("\nundecoded: the reader of `_battle_draw_fix_group` (none in any dumped")
    print("module). `n` = 3 and randomFinalCards = fallback (docs/finalcard).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
