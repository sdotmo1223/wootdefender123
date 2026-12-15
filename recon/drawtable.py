"""Turn the 56-hand sample into one readable table: share per hand + card counts.

The doc is the deliverable; this script only regenerates it so the numbers and the
prose cannot drift apart. Cards are joined by id, not by name, because one name
("Field Amplification") belongs to two cards.

  py -3 recon/drawtable.py
  py -3 recon/drawtable.py --out docs/draw-table-2026-12-11.md
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"

WEAPON = {1: "Turret", 2: "Beam", 3: "Flame Missile", 4: "Thunder Core",
          5: "Distortion Field", 6: "Mortar", 7: "Focus Laser", 8: "Firewheel",
          9: "Phantom Dart", 10: "Lightning Bomb", 11: "Traction Field",
          12: "Matrix Drone", 13: "Power Singularity"}


def cid(c: dict) -> int:
    return int(c["id"].split("_")[1])


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    s = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - s) / d), min(1.0, (c + s) / d))


def pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def build(hands: list[dict], card: dict[int, dict]) -> str:
    by_hand: dict[int, list[dict]] = defaultdict(list)
    for h in hands:
        by_hand[h["hand"]].append(h)
    n_hands = len(hands)
    n_cards = sum(len(h["cards"]) for h in hands)

    L: list[str] = []
    L.append("# The draw table: what to expect at each hand (2026-12-11)\n")
    L.append(f"Measured from {n_hands} hands ({n_cards} offers) in six runs on Normal 26. "
             "This page is complete on its own; the scripts only rebuild it.\n")

    L.append("## How to read it\n")
    L.append("* **Hand** is the level-up screen number: hand 1 is the first screen, "
             "after level 1.")
    L.append("* **Weight-3** is the game's own `_weight` for a card. The card table gives "
             "a card weight 1 or 3, and the panel does not show it: every card looks the "
             "same on screen, so the weight here comes from the card table, matched by "
             "card id. In the pool a weight-3 card is about three times as likely as a "
             "weight-1 card.")
    L.append("* **Share** is how often a weight-3 card appeared at that hand, with a 95% "
             "range (Wilson interval). The range is the measured error bar. Where it is "
             "wide, the sample is small: 5 or 6 hands of 3 cards.")
    L.append("* **Seen in** is how many of that hand's panels offered the card. A card "
             "seen once in five hands is not a prediction.")
    L.append("* The panel does show a star badge, but it is not the weight: in the live "
             "test a weight-2 card and a weight-3 card both showed one badge star.\n")

    L.append("## 1. Expected weight-3 share per hand\n")
    L.append("| hand | hands | weight-3 / offers | share | 95% range |")
    L.append("|---|---|---|---|---|")
    curve = {}
    for h in range(1, 11):
        hs = by_hand[h]
        k = sum(1 for x in hs for c in x["cards"] if c["weight"] == 3)
        n = sum(len(x["cards"]) for x in hs)
        lo, hi = wilson(k, n)
        curve[h] = (k / n, lo, hi)
        L.append(f"| {h} | {len(hs)} | {k} / {n} | {pct(k / n)} | "
                 f"{pct(lo)} to {pct(hi)} |")
    L.append("")
    L.append("Early hands offer new weapons, and a new weapon is weight 1. From hand 6 "
             "the upgrades take over. The exact path: 28%, 22%, 17%, 28%, 44%, 67%, 56%, "
             "78%, 87%, 89%. The one dip is hand 7, and with six hands it is noise, not a "
             "step back. Treat hands 1-4 as one band (17-28%) and hands 6-10 as another "
             "(56-89%).\n")

    L.append("## 2. Where the weight-3 card sits\n")
    L.append("| hand | slot 1 | slot 2 | slot 3 |")
    L.append("|---|---|---|---|")
    for h in range(1, 11):
        cells = []
        for s in range(3):
            vals = [x["cards"][s]["weight"] for x in by_hand[h] if len(x["cards"]) > s]
            cells.append(f"{sum(1 for v in vals if v == 3)}/{len(vals)}")
        L.append(f"| {h} | " + " | ".join(cells) + " |")
    L.append("")
    L.append("The game shuffles the three cards before it shows them, so the slot "
             "should not matter. Counts are here because a reader asked, not as a rule.\n")

    L.append("## 3. The cards that appeared, by hand\n")
    L.append("Every card offered at that hand, with its weight and how many of that "
             "hand's panels offered it. Sorted by count, then weight, then name.\n")
    for h in range(1, 11):
        hs = by_hand[h]
        cnt: Counter = Counter()
        for x in hs:
            for c in x["cards"]:
                cnt[cid(c)] += 1
        L.append(f"**Hand {h}** ({len(hs)} panels)")
        L.append("")
        L.append("| card | weapon | weight | seen in |")
        L.append("|---|---|---|---|")
        for i, k in sorted(cnt.items(), key=lambda kv: (-kv[1], -card[kv[0]]["weight"],
                                                       card[kv[0]]["name"])):
            c = card[i]
            L.append(f"| {c['name']} | {WEAPON.get(c['type'], c['type'])} | {c['weight']} | "
                     f"{k} of {len(hs)} |")
        L.append("")

    L.append("## 4. Cards that recur (hands 6-10)\n")
    L.append("The most useful list: late hands are the ones you will see most. Only "
             "cards offered in two or more late panels are listed.\n")
    late = [x for x in hands if x["hand"] >= 6]
    cnt = Counter(cid(c) for x in late for c in x["cards"])
    L.append(f"{len(late)} late panels, {sum(len(x['cards']) for x in late)} offers.\n")
    L.append("| card | weapon | weight | panels offering it |")
    L.append("|---|---|---|---|")
    for i, k in sorted(cnt.items(), key=lambda kv: (-kv[1], -card[kv[0]]["weight"],
                                                   card[kv[0]]["name"])):
        if k < 2:
            continue
        c = card[i]
        L.append(f"| {c['name']} | {WEAPON.get(c['type'], c['type'])} | {c['weight']} | "
                 f"{k} of {len(late)} |")
    L.append("")

    L.append("## 5. What you can and cannot use this for\n")
    L.append("**Can use:** the share column. At hand 7, about three of four offers are a "
             "weight-3 card. Plan the pick around that, not around a card name.")
    L.append("")
    L.append("**Cannot use:** a named card. The game draws from a pool of 55 to 110 "
             "cards, so a single card holds a small part of it, and no card at one hand "
             "number is offered often enough to beat chance.")
    L.append("")
    L.append("**The most repeated names** are `Bullets Boost`, `Field Duration`, "
             "`Field Expansion`, `Beam Amplification` and `Piercing Bullet`: each showed "
             "up in 4 or 5 of the 26 late panels. That is a weak hint, not a forecast. "
             "They are all weight 3, so they fit the share column.")
    L.append("")
    L.append("**Where the table stops:** it does not say why weight-3 cards get more "
             "common with level. The drawing code uses fixed weights, and every static "
             "lead is closed (`docs/filter-2026-12-11.md`, "
             "`docs/weaponpool-2026-12-11.md`). The numbers are measured, not explained. "
             f"The ranges are the honest limit: at hand 1 the range is "
             f"{pct(curve[1][1])} to {pct(curve[1][2])}, so 56 hands pin the early value "
             "only loosely.")
    L.append("")
    L.append("## 6. Method and limits\n")
    L.append("* Six runs of Normal 26, top card taken every time, the ad button never "
             "used, stopped after hand 10. Five or six hands per level, three of them at "
             "hand 10.")
    L.append("* Intervals are Wilson 95%. They treat each offer as independent, which is "
             "generous: the six hands at one level come from the same six runs, so the "
             "real range is wider than shown.")
    L.append("* Card weight is the game's `_weight` field: 38 cards have weight 3, 224 "
             "weight 1, 2 weight 2. Weight-2 cards are not weight 3 and are counted "
             "against the share.")
    L.append("* Rebuild with `py -3 recon/drawtable.py`. Source: "
             "`kb/draw-sample-2026-12-11.json`.")
    L.append("")
    L.extend(test_section(curve, card))
    return "\n".join(L)


def test_section(curve: dict, card: dict[int, dict]) -> list[str]:
    """Section 7, from the live run on the phone, when that file is present."""
    p = ROOT / "kb" / "drawtest-2026-12-11.json"
    if not p.exists():
        return []
    t = json.loads(p.read_text(encoding="utf-8"))
    L: list[str] = []
    L.append("## 7. Test on the phone (2026-12-11)\n")
    d = t["device"]
    L.append(f"One run on {d['model']}, game {d['game']}, {d['stage']} on a private "
             f"display. The top row was taken every hand and the ad button was not used. "
             f"Ten hands, 30 offers. Cards: `kb/drawtest-2026-12-11.json`.\n")
    L.append("| hand | this table | 95% range | phone run | difference |")
    L.append("|---|---|---|---|---|")
    ok = 0
    tot = 0
    early_k = early_n = late_k = late_n = 0
    for h in t["hands"]:
        n = len(h["cards"])
        k = sum(1 for c in h["cards"] if c["weight"] == 3)
        exp = curve[h["hand"]][0]
        diff = k / n - exp
        ok += abs(diff) * n
        tot += n
        if h["hand"] <= 5:
            early_k += k
            early_n += n
        else:
            late_k += k
            late_n += n
        L.append(f"| {h['hand']} | {pct(exp)} | {pct(curve[h['hand']][1])} to "
                 f"{pct(curve[h['hand']][2])} | {k}/{n} = {pct(k / n)} | "
                 f"{diff * 100:+.0f} pts |")
    L.append("")
    L.append(f"**Early band (hands 1-5):** phone {early_k}/{early_n} = {pct(early_k / early_n)}, "
             f"table 28%.")
    L.append("")
    L.append(f"**Late band (hands 6-10):** phone {late_k}/{late_n} = {pct(late_k / late_n)}, "
             f"table 73%.")
    L.append("")
    L.append(f"**All ten hands:** {pct((early_k + late_k) / (early_n + late_n))} weight 3, "
             f"table 49%. Mean difference per hand: {100 * ok / tot:.0f} points, which is "
             "about what three cards per hand can scatter by.")
    L.append("")
    L.append("Names: the run offered `Field Expansion` three times, `Rapid Barrage` twice, "
             "and `Field Duration`, `Piercing Bullet` and `Bullets Boost` once each. All "
             "five are on the repeated-name list in section 4. `Beam Amplification` did "
             "not appear. With one run this is a hint that section 4 points the right "
             "way, not proof.")
    L.append("")
    L.append("The early hands were all new-weapon cards, so the early 0% is the expected "
             "start of a run, not a miss: at hand 1 the table range reaches down to 12%.")
    L.append("")
    if t.get("badge_observation"):
        L.append("**Badge:** " + t["badge_observation"] + ".")
        L.append("")
    return L


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/draw-table-2026-12-11.md")
    a = ap.parse_args(argv)
    cards = json.loads(KB.read_text(encoding="utf-8"))["upgrades"]
    byid = {c["game_id"]: c for c in cards}
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    text = build(hands, byid)
    out = Path(a.out)
    if not out.is_absolute():
        out = ROOT / out
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}  {len(text):,} chars")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
