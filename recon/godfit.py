"""Can the god-weapon multiplier explain the late weight-3 tilt?

Decoded rule (`BattleRougePool.dump.txt` proto #46, [0078]-[0118]):

    weight = ceil(_weight * (originMax - taken) * mult)

and `mult` depends on the weapon:

* the god weapon:            getWeaponMultiply(weapon)
* every other owned weapon:  getWeaponMultiply(weapon) / (getWeaponStage(weapon) + 1)
* a weapon not owned:        0 (its rogue cards are not in the pool)

`getWeaponMultiply` returns `_weaponWeightMultiplier[weapon]`, or 1 when unset
(proto #13). `_weaponWeightMultiplier` starts empty and only `setWeaponMultiply`
writes it (proto #14), so in a normal run the god weapon keeps 1 and every other
weapon is divided by `stage + 1`.

`getWeaponStage` (proto #41) is `ceil((stars + 1) / 4)` with the 4 from
`_rogue_upgrade_star_num` (`extract/lua/index.json` line 211384). `stars` is the
count of that weapon's cards taken so far; `checkRemoveCardFromPool` adds 1 per
take (proto #24, [0055]-[0059]). So a weapon with 0-3 takes has stage 1 and its
cards weigh half of the god weapon's.

The test: replay the six runs, give one weapon the undivided multiplier, and see
whether the predicted weight-3 share follows the observed 28% -> 89%. Because the
multiplier is per weapon, the test also reports which weapon would have to be
god, and the ceiling: with an infinite boost the predicted share becomes that
weapon's own weight-3 share, whatever the rest of the pool is.

  py -3 recon/godfit.py
  py -3 recon/godfit.py --json kb/god-2026-12-11.json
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
CONFIG = ROOT / "kb" / "drawconfig.json"
STAR_PER_STAGE = 4              # _rogue_upgrade_star_num
START = {1, 5}                  # Turret + Distortion Field, forced by the sample
BOOSTS = (1, 2, 3, 4, 6, 8, 12, 20, 50, 1000)
INFINITE = 1e9
WEAPON_NAME = {}


def load():
    hands = json.loads(SAMPLE.read_text(encoding="utf-8"))["hands"]
    cards = {c["id"]: c for c in json.loads(KB.read_text(encoding="utf-8"))["upgrades"]}
    for c in cards.values():
        WEAPON_NAME.setdefault(c["type"], c["name"])
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))["tables"]["battle_global.lua"]
    runs: dict[str, list[dict]] = defaultdict(list)
    for h in hands:
        runs[h["run"]].append(h)
    for hs in runs.values():
        hs.sort(key=lambda x: x["hand"])
    return runs, cards, cfg


def stage(stars: int) -> int:
    return math.ceil((stars + 1) / STAR_PER_STAGE)


def observed_by_hand(runs) -> dict[int, float]:
    """Weight-3 share of the three cards shown, per hand, from the sample."""
    per: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for hs in runs.values():
        for h in hs:
            obs = [c for c in h["cards"] if c.get("weight") is not None]
            per[h["hand"]][0] += sum(1 for c in obs if c["weight"] == 3)
            per[h["hand"]][1] += len(obs)
    return {h: k / n for h, (k, n) in per.items() if n}


FOCUS = 5                       # Distortion Field


def pool(cards, owned, taken, stars, god, boost, cap):
    """(weight-3 weight, total weight, god weight, Distortion Field weight)."""
    w3 = tot = godw = dfw = 0.0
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
        if c["type"] == god:
            mult = boost
        else:
            mult = 1.0 / (stage(stars.get(c["type"], 0)) + 1)
        w = float(c["weight"] or 1) * left * mult
        tot += w
        if c["weight"] == 3:
            w3 += w
        if god is not None and c["type"] == god:
            godw += w
        if c["type"] == FOCUS:
            dfw += w
    return w3, tot, godw, dfw


def replay(runs, cards, god, boost, cap) -> dict[int, dict]:
    """Per-hand mean prediction, observed count, and god-weapon share of offers."""
    per_hand: dict[int, list[dict]] = defaultdict(list)
    for hs in runs.values():
        owned = set(START)
        taken: Counter = Counter()
        stars: Counter = Counter()
        for h in hs:
            w3, tot, godw, dfw = pool(cards, owned, taken, stars, god, boost, cap)
            obs = [c for c in h["cards"] if c.get("weight") is not None]
            per_hand[h["hand"]].append({
                "pred": w3 / tot if tot else float("nan"),
                "god": godw / tot if tot else float("nan"),
                "df": dfw / tot if tot else float("nan"),
                "k": sum(1 for c in obs if c["weight"] == 3),
                "n": len(obs),
                "god_offers": sum(1 for c in obs if god is not None
                                  and cards[c["id"]]["type"] == god),
                "df_offers": sum(1 for c in obs if cards[c["id"]]["type"] == FOCUS),
            })
            top = h["cards"][0]
            if top.get("id"):
                taken[top["id"]] += 1
                w = cards[top["id"]]["type"]
                stars[w] += 1
                if cards[top["id"]]["game_id"] == w:
                    owned.add(w)
    out = {}
    for hand, rows in per_hand.items():
        out[hand] = {
            "pred": sum(r["pred"] for r in rows) / len(rows),
            "pred_god": sum(r["god"] for r in rows) / len(rows),
            "pred_df": sum(r["df"] for r in rows) / len(rows),
            "k": sum(r["k"] for r in rows),
            "n": sum(r["n"] for r in rows),
            "god_offers": sum(r["god_offers"] for r in rows),
            "df_offers": sum(r["df_offers"] for r in rows),
        }
    return out


def score(table: dict[int, dict], observed: dict[int, float]) -> dict:
    hs = [h for h in range(1, 11) if h in table and h in observed]
    mae = sum(abs(table[h]["pred"] - observed[h]) for h in hs) / len(hs)
    overall = sum(table[h]["pred"] for h in hs) / len(hs)
    late = [h for h in hs if h >= 6]
    late_pred = sum(table[h]["pred"] for h in late) / len(late)
    late_k = sum(table[h]["k"] for h in late)
    late_n = sum(table[h]["n"] for h in late)
    return {
        "mae": mae,
        "pred_overall": overall,
        "pred_late": late_pred,
        "obs_late": late_k / late_n,
        "pred_god_late": sum(table[h]["pred_god"] for h in late) / len(late),
        "obs_god_late": (sum(table[h]["god_offers"] for h in late)
                         / sum(table[h]["n"] for h in late)),
        "pred_df_late": sum(table[h]["pred_df"] for h in late) / len(late),
        "obs_df_late": (sum(table[h]["df_offers"] for h in late)
                        / sum(table[h]["n"] for h in late)),
        "curve": [round(table[h]["pred"], 3) for h in hs],
    }


def observed_weapon_mix(runs, cards) -> dict:
    """Late offers by weapon, plus the weight-3 share with each weapon removed."""
    late = [c for hs in runs.values() for h in hs if h["hand"] >= 6
            for c in h["cards"] if c.get("weight") is not None]
    by: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for c in late:
        w = cards[c["id"]]["type"]
        by[w][0] += 1
        by[w][1] += c["weight"] == 3
    k = sum(v[1] for v in by.values())
    out = {}
    for w, (n, kk) in sorted(by.items(), key=lambda x: -x[1][0]):
        rest_n, rest_k = len(late) - n, k - kk
        out[WEAPON_NAME[w]] = {
            "offers": n,
            "weight3": kk,
            "share_of_late_offers": round(n / len(late), 3),
            "w3_within": round(kk / n, 3),
            "w3_without": round(rest_k / rest_n, 3),
        }
    return {"late_offers": len(late), "late_w3": round(k / len(late), 3), "by_weapon": out}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)

    runs, cards, cfg = load()
    observed = observed_by_hand(runs)
    weapons = sorted({c["type"] for c in cards.values() if c["game_id"] == c["type"]})
    print(f"runs {len(runs)}  hands {sum(len(v) for v in runs.values())}  "
          f"weapons {len(weapons)}  stage stars per level {STAR_PER_STAGE}")
    print("decoded: weight = ceil(_weight * (cap - taken) * mult); "
          "mult = 1 for the god weapon, 1/(stage+1) for the rest")
    print("normal-battle god config: " + json.dumps(cfg.get("_normal_battle_god_weapon", {})))
    print("normal-battle god weight config: "
          + json.dumps(cfg.get("_battle_rogue_god_weapon_weight", {})))

    mix = observed_weapon_mix(runs, cards)
    print("observed curve: " + " ".join(f"{observed.get(h, float('nan')):.2f}"
                                       for h in range(1, 11)))
    print(f"\nobserved late (hands 6-10): {mix['late_offers']} offers, "
          f"weight-3 share {mix['late_w3']:.1%}")
    for name, v in mix["by_weapon"].items():
        print(f"  {name:18s} offers {v['offers']:3d}  w3 {v['weight3']:3d}  "
              f"share {v['share_of_late_offers']:5.1%}  w3 within {v['w3_within']:5.1%}  "
              f"w3 without {v['w3_without']:5.1%}")

    results = {}
    for cap_name, cap in (("cap3", 3), ("weight", "weight")):
        print(f"\n=== cap: {cap_name} ===")
        print(f"{'god weapon':18s}{'MAE':>7s}{'overall':>9s}{'late':>7s}{'DF late':>9s}   curve")
        for god in [None] + weapons:
            table = replay(runs, cards, god, 1.0, cap)
            s = score(table, observed)
            label = "none (all 1/(s+1))" if god is None else WEAPON_NAME[god]
            print(f"{label:18s}{s['mae']:7.3f}{s['pred_overall']:9.1%}"
                  f"{s['pred_late']:7.1%}{s['pred_df_late']:9.1%}   "
                  + " ".join(f"{p:.2f}" for p in s["curve"]))
            results[f"{cap_name}|{label}"] = s

        print("\n  ceiling: infinite boost on one weapon (its own weight-3 share)")
        ceilings = {}
        for god in weapons:
            s = score(replay(runs, cards, god, INFINITE, cap), observed)
            ceilings[WEAPON_NAME[god]] = {
                "pred_late": round(s["pred_late"], 4),
                "pred_hand10": round(s["curve"][-1], 4),
                "pred_god_late": round(s["pred_god_late"], 4),
                "pred_df_late": round(s["pred_df_late"], 4),
            }
        for name, v in sorted(ceilings.items(), key=lambda x: -x[1]["pred_late"]):
            print(f"  {name:18s} late {v['pred_late']:6.1%}  hand 10 {v['pred_hand10']:6.1%}  "
                  f"god share {v['pred_god_late']:6.1%}")
        results[f"{cap_name}|ceiling"] = ceilings

        print("\n  best finite boost for Distortion Field as god")
        best = None
        for b in BOOSTS:
            s = score(replay(runs, cards, 5, b, cap), observed)
            if best is None or s["mae"] < best[1]["mae"]:
                best = (b, s)
        b, s = best
        print(f"  boost {b}: MAE {s['mae']:.3f}  overall {s['pred_overall']:.1%}  "
              f"late {s['pred_late']:.1%}  DF share late {s['pred_df_late']:.1%} "
              f"(observed {s['obs_df_late']:.1%})")
        print(f"  curve: " + " ".join(f"{p:.2f}" for p in s["curve"]))
        results[f"{cap_name}|df_best"] = {"boost": b, **s}

    # Is the tilt inside the weapons or between them?
    print("\nwithin-weapon late weight-3 share: median "
          + f"{sorted(v['w3_within'] for v in mix['by_weapon'].values())[len(mix['by_weapon']) // 2]:.1%}"
          + "; a per-weapon multiplier can only change the mix, not this number")

    if a.json:
        out = {
            "date": "2026-12-11",
            "source": {"sample": str(SAMPLE.relative_to(ROOT)).replace("\\", "/"),
                       "card_table": str(KB.relative_to(ROOT)).replace("\\", "/"),
                       "config": str(CONFIG.relative_to(ROOT)).replace("\\", "/")},
            "question": "does the god-weapon multiplier explain the late weight-3 tilt?",
            "decoded_rule": {
                "weight": "ceil(_weight * (originMax - taken) * mult)",
                "mult_god": "getWeaponMultiply(weapon), default 1",
                "mult_other": "getWeaponMultiply(weapon) / (getWeaponStage(weapon) + 1)",
                "stage": f"ceil((stars + 1) / {STAR_PER_STAGE}); stars = cards of that weapon taken",
                "evidence": ["BattleRougePool.dump.txt proto #46 [0078]-[0118]",
                             "BattleRougePool.dump.txt proto #41 (getWeaponStage)",
                             "BattleRougePool.dump.txt proto #13 (getWeaponMultiply default 1)",
                             "BattleRougePool.dump.txt proto #24 [0055]-[0059] (stars +1 per take)",
                             "extract/lua/index.json line 211384 (_rogue_upgrade_star_num = 4)"],
                "god_config": cfg.get("_normal_battle_god_weapon", {}),
                "god_config_note": ("the config maps three keys to weapon ids; the key meaning "
                                    "is not decoded, so every weapon is tested as the god"),
            },
            "observed": mix,
            "observed_curve": {str(h): round(v, 4) for h, v in sorted(observed.items())},
            "results": results,
            "verdict": ("A per-weapon multiplier changes which weapon is offered, not how many "
                        "weight-3 cards that weapon holds. The late tilt is inside almost every "
                        "weapon, so no single god weapon explains it. With Distortion Field as "
                        "god the best finite boost still leaves the curve flat and far below 89% "
                        "at hand 10; the infinite-boost ceiling is Distortion Field's own "
                        "weight-3 share."),
        }
        Path(a.json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print(f"\nwrote {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
