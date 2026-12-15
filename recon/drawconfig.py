"""Decode the draw-config tables that decide which cards and weapons you are offered.

Both modules build plain tables in one straight-line proto:

    local cfg = {
        _battle_draw_weight = {...},
        _crisis_zone_lucky_weapon_list = {...},
        ...
    }

so every value is a table constant already sitting in the bytecode (`TDUP`) and
the field name arrives as a `TSETS` string key. No hashing is needed here: the
config keeps its field names in plaintext, unlike the card slots.

  battle_global.lua  `_battleGlobalConfig`: draw weights, fix groups, the
                     stage-card table, god-weapon tables
  global.lua         `_globalConfig`: the Crisis Zone lucky / unlucky lists

Usage:
  python recon/drawconfig.py          print the draw-relevant tables
  python recon/drawconfig.py --all    print every table in both modules
  python recon/drawconfig.py --emit   write kb/drawconfig.json

Array constants are stored 0-based with a nil slot at 0; they are printed 1-based
as the game sees them, and nil holes are dropped.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ljparse as L  # noqa: E402
from cardextract import load  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

MODULES = ("battle_global.lua", "global.lua")

DRAW_KEYS = (
    "_battle_draw_weight",
    "_battle_draw_fix_group",
    "_battle_rogue_config10001",
    "_battle_rogue_god_weapon_weight",
    "_normal_battle_god_weapon",
    "_battle_choice_to_god_weapon",
    "_battle_choice_to_god_fail",
    "_crisis_zone_lucky_weapon_list",
    "_crisis_zone_unlucky_weapon_list",
    "_crisis_zone_lucky_weapon_weight",
)

# Lists whose numbers are WeaponEnum ids, not counts.
WEAPON_LISTS = ("_crisis_zone_lucky_weapon_list", "_crisis_zone_unlucky_weapon_list")


def _copy(v):
    if isinstance(v, dict):
        return {k: _copy(x) for k, x in v.items()}
    return v


def tables(module: str) -> dict:
    """Every `name = <value>` assignment in the module's builder proto."""
    d = load(module)
    best: dict = {}
    for p in d["protos"]:
        regs: dict[int, object] = {}
        out: dict = {}
        for ins in p["bc"]:
            op, a, b, c, dd = L.ins_fields(ins)
            if op == "TDUP":
                v = p["kgc"][L.kgc_index(p, dd)]
                if isinstance(v, dict) and "__table__" in v:
                    regs[a] = _copy(v["__table__"])
            elif op == "TNEW":
                regs[a] = {}
            elif op == "KSHORT":
                regs[a] = (dd - 0x10000) if dd & 0x8000 else dd
            elif op == "KNUM":
                regs[a] = p["kn"][dd]
            elif op == "KSTR":
                regs[a] = L.const_str(p, dd).strip("'")
            elif op == "KPRI":
                regs[a] = {0: None, 1: False, 2: True}.get(dd)
            elif op == "KNIL":
                for r in range(a, c + 1):
                    regs[r] = None
            elif op == "MOV":
                regs[a] = regs.get(c)
            elif op == "TSETS":
                # TSETS A B K: rB[K] = rA. The key is a KGC operand in C.
                out[L.const_str(p, c).strip("'")] = regs.get(a)
            elif op == "TSETV":
                container, key = regs.get(b), regs.get(c)
                if isinstance(container, dict) and key is not None:
                    container[key] = regs.get(a)
            elif op == "TSETB":
                container = regs.get(b)
                if isinstance(container, dict):
                    container[c] = regs.get(a)
        if len(out) > len(best):
            best = out
    return best


def weapon_names() -> dict[int, str]:
    path = ROOT / "kb" / "enums.json"
    if not path.exists():
        return {}
    e = json.loads(path.read_text(encoding="utf-8")).get("enums", {})
    return {v: k for k, v in e.get("WeaponEnum", {}).items()}


def rows(v) -> list:
    """Array constants are 0-based with a nil slot at 0; drop it."""
    t = v.get("__table__", v) if isinstance(v, dict) else v
    if not isinstance(t, dict):
        return [v]
    keys = sorted(k for k in t if isinstance(k, int))
    return [t[k] for k in keys if t[k] is not None]


def shown(v, names: dict[int, str]):
    """A table constant as plain Python, ids of a weapon list named."""
    t = v.get("__table__", v) if isinstance(v, dict) else v
    if not isinstance(t, dict):
        return v
    if any(isinstance(t[k], dict) for k in t if t[k] is not None):
        return [shown(x, names) for x in rows(t)]
    return {k: t[k] for k in sorted(t, key=lambda k: (isinstance(k, str), k))
            if t[k] is not None}


def render(key: str, v, names: dict[int, str]) -> str:
    """One line per table: an array as [a, b, c], a map as {k = v}."""
    if key in WEAPON_LISTS:
        pairs = []
        for pair in rows(v):
            ids = rows(pair)
            pairs.append("[" + ", ".join(f"{i} {names.get(i, '?')}" for i in ids) + "]")
        return "[" + ", ".join(pairs) + "]"
    t = v.get("__table__", v) if isinstance(v, dict) else v
    if isinstance(t, dict) and all(isinstance(k, int) for k in t):
        return "[" + ", ".join(str(x) for x in rows(t)) + "]"
    flat = shown(v, names)
    if isinstance(flat, list):
        return "[" + ", ".join(str(x) for x in flat) + "]"
    return "{" + ", ".join(f"{k} = {x}" for k, x in flat.items()) + "}"


def main(argv: list[str]) -> int:
    names = weapon_names()
    every = {m: tables(m) for m in MODULES}
    wanted = None if "--all" in argv else DRAW_KEYS

    if "--emit" in argv:
        payload = {
            "source": {m: f"script.payload.bin:{m} builder proto" for m in MODULES},
            "note": "field names are plaintext in the config; values are table constants",
            "weapon_enum": {str(k): v for k, v in sorted(names.items())},
            "tables": {m: {k: shown(v, names) for k, v in t.items()
                           if k in DRAW_KEYS}
                       for m, t in every.items()},
        }
        path = ROOT / "kb" / "drawconfig.json"
        path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)} "
              f"({sum(len(v) for v in payload['tables'].values())} tables)")

    for mod, t in every.items():
        keys = [k for k in t if wanted is None or k in wanted]
        if not keys:
            continue
        print(f"\n## {mod}")
        for k in sorted(keys):
            print(f"  {k} = {render(k, t[k], names)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
