"""Is the last card of a hand a different draw? Decode `randomFinalCards` and `n`.

`BattleRougePool.randomCardsInPool` (proto #53) draws the hand:

    [0019]-[0024]  ids, weights = createRougeDropGroup(...)   ; the weighted pool
    [0025]-[0050]  weight[weapon] = _stageStarNum - stars % _stageStarNum  ; acquisition cards
    [0051]-[0055]  for i = 1, n do
    [0056]-[0063]    pick = dropFromGroup(ids, weights, filter)   ; nil when none left
    [0099]-[0108]    if pick == nil then assert; append randomFinalCards() end
    [0111]-[0123]  shuffle the result

So every card in a full hand is a weighted pick from the same pool, without
replacement. `randomFinalCards` is the **fallback when the pool cannot fill the
hand**, not an extra card.

`randomFinalCards` (proto #56) picks a weapon whose `_weaponLastCard` is set and
not at max star, weights it by its card weight x the weapon multiplier, and
returns that weapon's last card. All 13 entries of `_weaponLastCard` are
weight-3 cards (proto #0, 14-entry table, Turret nil).

`n` is `_battleCore._lastRougeSelectCardNum` (BattlePlayer [0029]-[0046]); it is
set to 4 when the ad refresh procs ([0024]-[0026]) and is 3 otherwise. The
sample has 3 cards in every hand.

  py -3 recon/finalcard.py
  py -3 recon/finalcard.py --json kb/finalcard-2026-12-11.json
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ljparse as L  # noqa: E402

SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"


def pool_module():
    buf = (ROOT / "extract" / "script.payload.bin").read_bytes()
    recs = json.loads((ROOT / "extract" / "lua" / "manifest.json").read_text())["records"]
    rs = [r for r in recs if r["name"] == "BattleRougePool.lua"]
    rs.sort(key=lambda r: 0 if r["flags"] & 0x08 else 1)
    return L.parse_dump(buf[rs[0]["blob_off"]:rs[0]["blob_off"] + rs[0]["size"]])


def last_cards(module) -> dict[int, int]:
    for k in module["protos"][0]["kgc"]:
        if isinstance(k, dict) and "__table__" in k:
            t = k["__table__"]
            if t.get(1) is None and len(t) == 14:
                return {w: c for w, c in t.items() if 2 <= w <= 14}
    raise SystemExit("no _weaponLastCard table")


def slot_table(hands) -> dict:
    out = {}
    for label, sel in (("all", lambda h: True),
                       ("hands 1-5", lambda h: h["hand"] <= 5),
                       ("hands 6-10", lambda h: h["hand"] >= 6)):
        hs = [h for h in hands if sel(h)]
        per = []
        for s in range(3):
            c = Counter(h["cards"][s]["weight"] for h in hs)
            per.append({str(k): v for k, v in sorted(c.items())})
        out[label] = {"hands": len(hs), "by_slot": per}
    return out


def perm_slot3(hands, pick, trials=20000, seed=0) -> float:
    """p-value: slot 3 weight-1 count is at least this high when slots are shuffled."""
    sel = [h for h in hands if pick(h)]
    obs = sum(1 for h in sel if h["cards"][2]["weight"] == 1)
    rng = random.Random(seed)
    hits = 0
    ws = [[c["weight"] for c in h["cards"]] for h in sel]
    for _ in range(trials):
        tot = 0
        for w in ws:
            rng.shuffle(w)
            tot += w[2] == 1
        hits += tot >= obs
    return hits / trials


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)

    module = pool_module()
    last = last_cards(module)
    cards = {c["game_id"]: c for c in
             json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]

    wname = {c["type"]: c["name"] for c in cards.values()
             if c["game_id"] == c["type"]}
    print(f"_weaponLastCard entries: {len(last)} (key 1 nil)")
    for w, cid in sorted(last.items()):
        c = cards[cid]
        print(f"  key {w:2d} -> card {cid:4d}  {c['name']:24s} weight {c['weight']}  "
              f"({wname[c['type']]})")
    print(f"weight-3 among them: {sum(1 for cid in last.values() if cards[cid]['weight'] == 3)}"
          f"/{len(last)}")
    print("randomFinalCards is called only when dropFromGroup returns nil "
          "(proto #53 [0062], [0099]-[0108])")
    print("n = _lastRougeSelectCardNum (BattlePlayer [0029]-[0046]); 4 after an ad refresh, "
          "3 otherwise")

    tabs = slot_table(hands)
    out = {"date": "2026-12-11", "last_cards": {str(w): cid for w, cid in sorted(last.items())},
           "slots": tabs}
    for label, v in tabs.items():
        print(f"\n{label}: {v['hands']} hands")
        for s, c in enumerate(v["by_slot"]):
            print(f"  slot {s + 1}: " + "  ".join(f"w{k}={n}" for k, n in c.items()))

    early = [h for h in hands if h["hand"] <= 5]
    late = [h for h in hands if h["hand"] >= 6]
    p_early = perm_slot3(hands, lambda h: h["hand"] <= 5)
    p_late = perm_slot3(hands, lambda h: h["hand"] >= 6)
    rep = sum(1 for h in hands
              if len({c["id"] for c in h["cards"]}) < len(h["cards"]))
    print(f"\nslot-3 weight-1 excess, hands 1-5: permutation p = {p_early:.3f} "
          f"({sum(1 for h in early if h['cards'][2]['weight'] == 1)}/{len(early)} vs "
          f"{sum(1 for h in early for c in h['cards'] if c['weight'] == 1)}/{3 * len(early)} in the hand)")
    print(f"slot-3 weight-1 excess, hands 6-10: permutation p = {p_late:.3f}")
    print(f"hands with a repeated card: {rep}/{len(hands)} (draw is without replacement)")
    offered_last = sum(1 for h in hands for c in h["cards"]
                       if int(c["id"].split("_")[1]) in set(last.values()))
    print(f"offers of the 13 last cards: {offered_last} of {3 * len(hands)}")

    out.update({"p_slot3_early": p_early, "p_slot3_late": p_late,
                "hands_with_repeat": rep, "offers_of_last_cards": offered_last,
                "verdict": ("The last card is not a separate draw in normal play. All three "
                            "cards come from one weighted draw without replacement; "
                            "randomFinalCards only fills a hand when the pool is too small, "
                            "and it returns weight-3 last cards, which is the opposite of the "
                            "early slot-3 excess of weight-1 cards.")})
    print("\nverdict: the last card is not a separate draw; randomFinalCards is a fallback "
          "that returns weight-3 last cards and never fires with 55-110 eligible cards")
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
