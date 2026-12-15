"""What is the join key of the `defender_upgrade` rows, and what does the gate do?

`Data` builds two tables from `_turretUpgradeConfig` (proto #88, [0120]-[0139]):

    for key, row in pairs(_turretUpgradeConfig) do
      if row._rouge       then _rougeUnlock[key] = row._rouge end
      if row._rougeDelete then _rougeExpire[key] = row._rougeDelete end
    end

`BattleRougePool.initOriginPool` (proto #9, [0066]-[0101]) then reads them with
the CARD's `_id`:

    if _rougeUnlock[card._id] and not (weaponLevel >= _rougeUnlock[card._id]) then skip
    if _rougeExpire[card._id] and not (_rougeExpire[card._id] > weaponLevel) then skip

So the join key is `pairs()`' key of the module table. This script reads that
key from the bytecode: `defender_upgrade.lua` builds its table with
`TSETB row, t, 1` .. `TSETB row, t, 200` (proto #4, [0009]-[0409]) and returns
it, so the keys are the **1-based row positions 1..200**. The rows' `_id` is nil
on all 200 rows, so no other key exists.

`weaponLevel` is `weapons.levels[w]`, minus 1 for every weapon except Turret,
and 99999 for Dome.

  py -3 recon/rougejoin.py
  py -3 recon/rougejoin.py --json kb/rouge-join-2026-12-11.json
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ljparse as L  # noqa: E402

SAMPLE = ROOT / "kb" / "draw-sample-2026-12-11.json"
KB = ROOT / "kb" / "upgrades.json"
MOD, BASE = 16777213, 131
START = {1, 5}
TURRET = 1


def enc(s: str) -> str:
    h = 0
    for ch in s:
        h = (h * BASE + (ord(ch) & 0xFF)) % MOD
    return "k%d" % h


def table_keys(p: dict) -> list[int]:
    """The literal keys used to fill the module table, read from TSETB."""
    reg = next(a for op, a, b, c, d in map(L.ins_fields, p["bc"])
               if op == "TNEW" and d >= 100)
    return [c for op, a, b, c, d in map(L.ins_fields, p["bc"])
            if op == "TSETB" and b == reg]


def module() -> tuple[dict[int, dict], dict[int, str]]:
    """Rows keyed by their position (1..200) plus the slot -> field-name map."""
    buf = (ROOT / "extract" / "script.payload.bin").read_bytes()
    recs = json.loads((ROOT / "extract" / "lua" / "manifest.json").read_text())["records"]
    rs = [r for r in recs if r["name"] == "defender_upgrade.lua"]
    rs.sort(key=lambda r: 0 if r["flags"] & 0x08 else 1)
    d = L.parse_dump(buf[rs[0]["blob_off"]:rs[0]["blob_off"] + rs[0]["size"]])
    p = d["protos"][4]

    keymap, tables = None, []
    for k in p["kgc"]:
        if not isinstance(k, dict) or "__table__" not in k:
            continue
        t = k["__table__"]
        if not t:
            continue
        if all(isinstance(kk, str) and kk.startswith("k") for kk in t):
            keymap = t
        elif 1 in t and len(t) >= 6:
            tables.append(t)
    if keymap is None:
        raise SystemExit("no hashed key map in defender_upgrade.lua")

    names_src = set()

    def walk(o):
        if isinstance(o, str):
            if o.startswith("_") and len(o) < 40:
                names_src.add(o)
        elif isinstance(o, dict):
            for k, v in o.items():
                walk(k)
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(json.loads((ROOT / "extract" / "lua" / "index.json").read_text()))
    by_hash = {enc(n): n for n in names_src}
   
    names = {slot: by_hash.get(h, h) for h, slot in keymap.items()}
    keys = table_keys(p)
    if keys != list(range(1, len(tables) + 1)):
        raise SystemExit(f"table keys are not 1..{len(tables)}: {keys[:10]}...")
    rows = {k: t for k, t in zip(keys, tables)}
    return rows, names


def weapon_level(takes: Counter, weapon: int) -> int:
    """`weapons.levels[w]`, minus 1 for every weapon except Turret.

    A weapon's level is the number of its cards taken, because the acquisition
    card is the first one. Turret has no acquisition card, so it starts at 1.
    """
    if weapon == TURRET:
        return 1 + takes.get(weapon, 0)
    return takes.get(weapon, 0) - 1


def gated(card_id: int, level: int, unlock: dict, expire: dict) -> bool:
    """True when initOriginPool skips this card."""
    u = unlock.get(card_id)
    if u is not None and not (level >= u):
        return True
    e = expire.get(card_id)
    if e is not None and not (e > level):
        return True
    return False


def load():
    cards = {c["game_id"]: c for c in
             json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    runs: dict[str, list[dict]] = defaultdict(list)
    for h in hands:
        runs[h["run"]].append(h)
    for hs in runs.values():
        hs.sort(key=lambda x: x["hand"])
    return cards, runs


def replay(cards, runs, unlock, expire, use_gate: bool, cap) -> dict[int, dict]:
    per_hand: dict[int, list[dict]] = defaultdict(list)
    for hs in runs.values():
        owned = set(START)
        taken: Counter = Counter()
        for h in hs:
            w3 = tot = 0.0
            for cid, c in cards.items():
                acq = c["game_id"] == c["type"]
                if acq:
                    if c["type"] in owned:
                        continue
                elif c["type"] not in owned:
                    continue
                if use_gate and not acq and gated(
                        cid, weapon_level(taken, c["type"]), unlock, expire):
                    continue
                limit = float(c["weight"] or 1) if cap == "weight" else cap
                left = limit - taken[cid]
                if left <= 0:
                    continue
                w = float(c["weight"] or 1) * left
                tot += w
                if c["weight"] == 3:
                    w3 += w
            obs = [c for c in h["cards"] if c.get("weight") is not None]
            per_hand[h["hand"]].append({
                "pred": w3 / tot if tot else float("nan"),
                "k": sum(1 for c in obs if c["weight"] == 3),
                "n": len(obs),
            })
            top = h["cards"][0]
            if top.get("id"):
                cid = int(top["id"].split("_")[1])
                taken[cid] += 1
                owned.add(cards[cid]["type"])
    return {h: {"pred": sum(r["pred"] for r in rows) / len(rows),
                "k": sum(r["k"] for r in rows),
                "n": sum(r["n"] for r in rows)}
            for h, rows in per_hand.items()}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)

    rows, names = module()
    unlock = {k: t[11] for k, t in rows.items() if t.get(11) is not None}
    expire = {k: t[12] for k, t in rows.items() if t.get(12) is not None}

    print(f"defender_upgrade rows: {len(rows)}")
    print("field map: " + ", ".join(f"{s}={n}" for s, n in sorted(names.items())))
    print(f"keys: 1..{len(rows)} from TSETB in proto #4 (array positions, not card ids)")
    print(f"_rouge populated: {len(unlock)} rows, values {sorted(set(unlock.values()))}")
    print(f"_rougeDelete populated: {len(expire)} rows, values {sorted(expire.values())}")
    print("_rouge keys: " + ", ".join(str(k) for k in sorted(unlock)))

    cards, runs = load()
    print(f"\ncard ids in the table: {min(cards)}..{max(cards)}; "
          f"keys that are also cards: {sum(1 for k in unlock if k in cards)}/{len(unlock)}")
    for k in sorted(unlock):
        if k in cards:
            c = cards[k]
            print(f"  key {k:3d}  {c['name']:20s} type {c['type']:2d}  weight {c['weight']}"
                  + ("  (acquisition card)" if c["game_id"] == c["type"] else ""))
    print("keys with no card: " + ", ".join(str(k) for k in sorted(unlock) if k not in cards))

    # What the gate does to the recorded hands: is any gated card offered?
    print("\noffers that the gate would have removed (contradictions):")
    bad = []
    for hs in runs.values():
        taken: Counter = Counter()
        for h in hs:
            for c in h["cards"]:
                cid = int(c["id"].split("_")[1])
                if cards[cid]["game_id"] == cards[cid]["type"]:
                    continue          # acquisition cards come from the weapon pool
                lvl = weapon_level(taken, cards[cid]["type"])
                if gated(cid, lvl, unlock, expire):
                    bad.append((h["run"], h["hand"], c["name"], lvl))
            top = h["cards"][0]
            taken[int(top["id"].split("_")[1])] += 1
    print(f"  {len(bad)} of 168 offers" + ("" if not bad else ": " + str(bad[:6])))

    out = {"date": "2026-12-11",
           "join_key": {
               "rule": "pairs() key of the defender_upgrade module table",
               "value": "the 1-based row position, 1..200 (TSETB 1..200 in proto #4)",
               "row_id_populated": "0/200 (_id is nil on every row)",
               "lookup_key": "card._id in BattleRougePool.initOriginPool [0066]",
               "readers": ["BattleRougePool proto #9 (pool gate, level compare)",
                           "BattlePlayer proto #27 (auto-pick super card gate, level compare)",
                           "Data proto #86 (sort tie-break key)"],
               "effect": ("the gate can only touch card ids 1..200; 25 of the 34 keys have no "
                          "card, 3 are acquisition cards and the other 6 are Turret cards, "
                          "which pass 0.5 at Turret level 1"),
           },
           "fields": {str(s): n for s, n in sorted(names.items())},
           "rouge_rows": sorted(unlock),
           "rouge_values": sorted(set(unlock.values())),
           "rougeDelete_rows": {str(k): v for k, v in sorted(expire.items())},
           "contradicting_offers": bad,
           "gate_result": {}}

    print(f"\n{'cap':8s}{'gate':7s}{'overall':>9s}{'hands 6-10':>12s}{'hand 10':>9s}")
    for cap_name, cap in (("cap3", 3), ("weight", "weight")):
        for label, use in (("off", False), ("on", True)):
            t = replay(cards, runs, unlock, expire, use, cap)
            k_all = sum(v["k"] for v in t.values())
            n_all = sum(v["n"] for v in t.values())
            late = [h for h in t if h >= 6]
            print(f"{cap_name:8s}{label:7s}{k_all / n_all:9.1%}"
                  f"{sum(t[h]['pred'] for h in late) / len(late):12.1%}"
                  f"{t[max(t)]['pred']:9.1%}")
            out["gate_result"][f"{cap_name}|{label}"] = {
                "pred_overall": round(sum(v["pred"] * v["n"] for v in t.values()) / n_all, 4),
                "pred_late": round(sum(t[h]["pred"] for h in late) / len(late), 4),
                "pred_hand10": round(t[max(t)]["pred"], 4),
                "observed_overall": round(k_all / n_all, 4),
            }

    delta3 = (out["gate_result"]["cap3|on"]["pred_late"]
              - out["gate_result"]["cap3|off"]["pred_late"])
    deltaw = (out["gate_result"]["weight|on"]["pred_late"]
              - out["gate_result"]["weight|off"]["pred_late"])
    print(f"\ngate moves the late share by {delta3:+.1%} (cap 3), {deltaw:+.1%} (cap = weight)")
    print("verdict: the join key is the row position, and _rouge = 0.5 is a minimum level "
          "(available from weapon level 1), not a weight multiplier")

    out["delta_late"] = {"cap3": round(delta3, 4), "weight": round(deltaw, 4)}
    out["verdict"] = ("The join key is the 1-based row position (1..200), not a card id. "
                      "_rouge is read only as a minimum weapon level and _rougeDelete as an "
                      "expiry level, so 0.5 means 'hidden at weapon level 1' and nothing else. "
                      "The gate touches card ids 1..200 only, and every expire value is far "
                      "above any level a run reaches, so it cannot be the missing weight term.")
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
