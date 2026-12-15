"""Replay the 168 real offers against the decoded pool model.

What this checks
----------------
`engine/pool.py` and README "How the three offers are drawn" say a card can be
offered only when:

  * it is not already taken (the model removes taken cards), and
  * its weapon is active, or the card is the weapon's own acquisition card
    (`game_id == type`), which is eligible even for a weapon you do not hold.

This script replays every run hand by hand and names every offer the model says
could not have happened. It also counts the reverse: eligible cards that never
appeared, which is the size of the unmeasured pool.

The one unknown in the replay is the run's start loadout
--------------------------------------------------------
Ownership grows when a `new` (acquisition) card is taken. But a weapon can also
be in the loadout from hand 1, and then it never shows a `new` card. So each
weapon is one of three things:

  * proven owned at the start: an upgrade card of it appears BEFORE its
    acquisition card is ever taken (the data forces this);
  * proven not owned until hand k: its acquisition card was taken at hand k;
  * unknown: neither appears, so the sample says nothing about it.

Two passes:

  strict   start weapons = only the non-new cards of hand 1. This under-counts
           the loadout whenever hand 1 does not happen to show an upgrade.
  deduced  start weapons = Turret plus every weapon proven owned at the start by
           the rule above. This is the pass the data supports.

Why the deduced pass matters: Distortion Field shows upgrades in all six runs
(run2 hand 1, run6 hand 1, run1 hand 6, ...) and its acquisition card is never
offered at all. Under the strict pass those 12 offers look illegal. They are not:
the weapon was in the loadout.

Stated assumptions
------------------
1. A `new` card proves the weapon was not owned before that hand; taking it
   proves ownership from that hand on.
2. A non-new card proves its weapon is owned.
3. The card table's `type` is the weapon id; the weapon's display name is the
   name of the card whose `game_id == type`.
4. "Taken" means the top card of that hand, because every hand used the rule
   "always take the top card". The strict reading removes it for the rest of the
   run; every case where that is false is reported.
5. Unlock-level and expire gates (`_rougeUnlock` / `_rougeExpire`) are NOT
   applied: those tables are not in `kb/upgrades.json`. This test covers the
   ownership gate and the taken-card gate only.

Run:  py -3 recon/poolcheck.py
Writes: kb/pool-check-2026-12-11.json
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KB = ROOT / "kb" / "upgrades.json"
SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
OUT = ROOT / "kb" / "pool-check-2026-12-11.json"

START_WEAPON = "Turret"


def load():
    rows = json.loads(KB.read_text(encoding="utf-8"))["upgrades"]
    by_id = {r["id"]: r for r in rows}
    wname = {r["game_id"]: r["name"] for r in rows if r["game_id"] == r["type"]}
    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
    return rows, by_id, wname, sample


def is_acquisition(row: dict) -> bool:
    return row["game_id"] == row["type"]


def eligible_ids(rows, taken: set[str], owned: set[int]) -> list[str]:
    """The model as written: not taken, and (weapon owned or acquisition card)."""
    return [r["id"] for r in rows
            if r["id"] not in taken and (r["type"] in owned or is_acquisition(r))]


def run_facts(rows, by_id, hs) -> dict:
    """First upgrade hand and acquisition hand per weapon, for one run."""
    first_up: dict[int, int] = {}
    acq: dict[int, int] = {}
    for h in hs:
        for i, c in enumerate(h["cards"]):
            r = by_id[c["id"]]
            t = r["type"]
            if is_acquisition(r):
                if i == 0:
                    acq[t] = h["hand"]
            else:
                first_up.setdefault(t, h["hand"])
    return {"first_up": first_up, "acq": acq}


def start_weapons(rows, by_id, hs, mode: str) -> tuple[set[int], list[dict]]:
    turret = {r["type"] for r in rows if r["name"] == START_WEAPON and is_acquisition(r)}
    facts = run_facts(rows, by_id, hs)
    if mode == "strict":
        start = set(turret)
        for c in hs[0]["cards"]:
            if not c.get("new"):
                start.add(by_id[c["id"]]["type"])
        return start, []
    start = set(turret)
    evidence = []
    for t, u in sorted(facts["first_up"].items()):
        a = facts["acq"].get(t)
        if a is None or u < a:
            start.add(t)
            evidence.append({"weapon": t, "first_upgrade_hand": u,
                             "acquisition_taken_hand": a})
    return start, evidence


def replay(rows, by_id, wname, runs, mode: str) -> dict:
    contradictions: list[dict] = []
    acq_while_owned: list[dict] = []
    below_three: list[dict] = []
    eligible_union: set[str] = set()
    seen: set[str] = set()
    per_hand: list[int] = []
    offers = 0
    detail: dict[str, dict] = {}

    for run in sorted(runs, key=lambda s: int(s.replace("run", ""))):
        hs = sorted(runs[run], key=lambda h: h["hand"])
        owned, evidence = start_weapons(rows, by_id, hs, mode)
        start = set(owned)
        taken: set[str] = set()
        hands_out = []
        for h in hs:
            cards = h["cards"]
            offers += len(cards)
            seen.update(c["id"] for c in cards)
            elig = eligible_ids(rows, taken, owned)
            eligible_union.update(elig)
            per_hand.append(len(elig))
            checks = []
            for i, c in enumerate(cards):
                r = by_id[c["id"]]
                ok = c["id"] in elig
                reason = kind = None
                if not ok:
                    if c["id"] in taken:
                        reason = "taken before, offered again"
                        kind = "taken_again"
                    elif r["type"] not in owned and not is_acquisition(r):
                        reason = f"weapon {wname.get(r['type'], r['type'])} not owned"
                        kind = "weapon_gate"
                    elif is_acquisition(r):
                        reason = "acquisition card for an owned weapon"
                        kind = "acq_owned"
                    else:
                        reason = "outside model"
                        kind = "other"
                    contradictions.append({"run": run, "hand": h["hand"], "slot": i + 1,
                                           "id": c["id"], "name": c["name"],
                                           "weight": c["weight"], "kind": kind,
                                           "reason": reason})
                if is_acquisition(r) and r["type"] in owned and not c.get("new"):
                    acq_while_owned.append({"run": run, "hand": h["hand"],
                                            "id": c["id"], "name": c["name"]})
                checks.append({"slot": i + 1, "id": c["id"], "name": c["name"],
                               "weight": c["weight"], "new": bool(c.get("new")),
                               "eligible": ok, "reason": reason})
            if len(elig) < 3:
                below_three.append({"run": run, "hand": h["hand"], "eligible": len(elig)})
            hands_out.append({"hand": h["hand"], "level": h["level"],
                              "owned_count": len(owned),
                              "eligible_count": len(elig), "offers": checks})
            top = by_id[cards[0]["id"]]
            taken.add(cards[0]["id"])
            if cards[0].get("new"):
                owned.add(top["type"])
        detail[run] = {"start_weapons": sorted(wname.get(w, str(w)) for w in start),
                       "start_evidence": [{"weapon": wname.get(e["weapon"], str(e["weapon"])),
                                           **{k: v for k, v in e.items() if k != "weapon"}}
                                          for e in evidence],
                       "hands": hands_out}

    never_seen = sorted(eligible_union - seen)
    by_kind: dict[str, int] = {}
    for c in contradictions:
        by_kind[c["kind"]] = by_kind.get(c["kind"], 0) + 1
    return {
        "pass": mode,
        "hands": sum(len(v) for v in runs.values()),
        "offers": offers,
        "contradictions": len(contradictions),
        "by_kind": by_kind,
        "contradictions_detail": contradictions,
        "contradiction_names": sorted({c["name"] for c in contradictions}),
        "acquisition_while_owned": len(acq_while_owned),
        "acquisition_while_owned_detail": acq_while_owned,
        "eligible_union": len(eligible_union),
        "eligible_never_seen": len(never_seen),
        "eligible_never_seen_ids": never_seen,
        "hands_with_fewer_than_three_eligible": len(below_three),
        "eligible_per_hand_mean": round(sum(per_hand) / len(per_hand), 1),
        "eligible_per_hand_min": min(per_hand),
        "eligible_per_hand_max": max(per_hand),
        "runs": detail,
    }


def main() -> int:
    rows, by_id, wname, sample = load()
    runs: dict[str, list[dict]] = {}
    for h in sample["hands"]:
        runs.setdefault(h["run"], []).append(h)

    strict = replay(rows, by_id, wname, runs, "strict")
    deduced = replay(rows, by_id, wname, runs, "deduced")
    report = {
        "generated_by": "recon/poolcheck.py",
        "source": "kb/draw-sample-2026-12-11.json",
        "model_source": "engine/pool.py + README 'How the three offers are drawn'",
        "stage": sample.get("stage"),
        "rule": sample.get("rule"),
        "assumptions": [
            "a new card proves its weapon was not owned before that hand",
            "a non-new card proves its weapon is owned",
            "ownership grows only when the taken (top) card is new",
            "card type is the weapon id; the weapon name is its acquisition card",
            "taken = top card of each hand; a taken card is removed for the run",
            "strict pass: start weapons = non-new cards of hand 1 only",
            "deduced pass: start weapons = Turret + weapons with an upgrade before acquisition",
            "unlock/expire gates not applied: those tables are not in the KB",
        ],
        "strict": {k: v for k, v in strict.items() if k != "runs"},
        "deduced": deduced,
    }
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    for p in (strict, deduced):
        tag = p["pass"]
        print(f"[{tag}] {p['hands']} hands, {p['offers']} offers, "
              f"eligible/hand mean {p['eligible_per_hand_mean']} "
              f"({p['eligible_per_hand_min']}-{p['eligible_per_hand_max']})")
        print(f"[{tag}] contradictions {p['contradictions']} {p['by_kind']}")
        for c in p["contradictions_detail"]:
            print(f"  {c['run']} hand {c['hand']} slot {c['slot']}: {c['name']} "
                  f"(w{c['weight']}) - {c['reason']}")
        print(f"[{tag}] acquisition card for an owned weapon: {p['acquisition_while_owned']}")
        print(f"[{tag}] eligible at some hand: {p['eligible_union']}; "
              f"never seen: {p['eligible_never_seen']}")
        print(f"[{tag}] hands with <3 eligible: {p['hands_with_fewer_than_three_eligible']}")
        if tag == "deduced":
            for run, v in p["runs"].items():
                if v["start_evidence"]:
                    print(f"  {run} start weapons forced by the data: "
                          f"{[(e['weapon'], e['first_upgrade_hand']) for e in v['start_evidence']]}")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
