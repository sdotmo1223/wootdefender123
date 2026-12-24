"""Decode every chip (gem) type into kb/chips.json.

Desk decode from the 8.2.0 payload (no phone):

  chip.lua            proto #4, rows keyed by chip id. Printed slot -> field:
                      2 _id, 3 _quality (1..7), 4 _part (1..6), 5 _param,
                      7 _effect, 8 _weight, 9 _wash_weight
  gem_effect.lua      effect id -> weapon id (0 = general); the text is
                      SID_GEM_EFFECT_DESCSID_<effect id> (recon/l10n.py)
  duplicate_define.lua  proto #2: shared parameter tuples ("_1250" -> {1, -20})
  V.lua               getChipDescription (proto #15): how _param fills {0}/{1}:
                        effects 102, 103, 209, 407, 607, 1006: {0} plain,
                          {1} signed percent or "Unchanged" when it is 0
                        effect 108: {0} signed percent (or "Unchanged")
                        table param: values fill {0}, {1} plain; one number
                          fills {0} plain

One effect = one chip type. A type has one tier per quality it drops at; a
tier lists the chip items (id, slot part, drop weight, chance among chips of
that quality). Chips with weight 0 are listed too and marked as never-dropping.

Usage:
  python recon/chipkb.py          print a summary
  python recon/chipkb.py --emit   write kb/chips.json
"""
from __future__ import annotations

import copy
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import kbextract as K  # noqa: E402
import l10n  # noqa: E402
import ljparse as L  # noqa: E402
from cardextract import load  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
UPGRADES_FILE = ROOT / "kb" / "upgrades.json"
OUT_FILE = ROOT / "kb" / "chips.json"

# V.lua getChipDescription: these effect ids format param[2] as a signed percent.
PCT_PAIR_EFFECTS = {102, 103, 209, 407, 607, 1006}
# V.lua getChipDescription: this effect id formats its single param as a percent.
PCT_ONE_EFFECT = 108
# A tuple name that failed to resolve would stay in the text as "_1234".
UNRESOLVED_REF = re.compile(r"_[0-9]+")


def walk_duplicate_define() -> dict:
    """Run duplicate_define.lua proto #2 and return its key -> value table.

    The builder loads table constants (TDUP), sets "_NNN" keys (KSTR + TSETV)
    and copies shared tables. Encrypted-key arithmetic (SUBNV on _encryptOffset)
    only touches helper fields, so it is tracked as an opaque value.
    """
    d = load("duplicate_define.lua")
    p = d["protos"][2]
    regs: dict[int, object] = {}
    cfg: dict | None = None
    for pc, ins in enumerate(p["bc"], start=1):
        op, a, b, c, dd = L.ins_fields(ins)
        if op == "TNEW":
            regs[a] = {}
            if cfg is None:
                cfg = regs[a]
        elif op == "TDUP":
            t = p["kgc"][L.kgc_index(p, dd)]["__table__"]
            regs[a] = copy.deepcopy(t)
        elif op == "KSTR":
            # D operand: the 8-bit c field truncates string indices above 255.
            regs[a] = p["kgc"][L.kgc_index(p, dd)]
        elif op == "KSHORT":
            regs[a] = (dd - 0x10000) if dd & 0x8000 else dd
        elif op == "TGETS":
            regs[a] = ("ref", L.const_str(p, dd).strip("'"))
        elif op == "SUBNV":
            regs[a] = ("sub", p["kn"][c])
        elif op == "MOV":
            regs[a] = regs.get(b)
        elif op == "TSETV":
            container = regs.get(b)
            key = regs.get(c)
            if isinstance(container, dict) and isinstance(key, (str, int, float)):
                container[key] = regs.get(a)
        elif op == "TSETS":
            container = regs.get(b)
            key = p["kgc"][L.kgc_index(p, dd)]
            if isinstance(container, dict) and isinstance(key, str):
                container[key] = regs.get(a)
        elif op in ("GGET", "FNEW", "UCLO", "RET1"):
            pass
        else:
            raise ValueError("duplicate_define: unhandled %s at pc %d" % (op, pc))
    if cfg is None:
        raise ValueError("duplicate_define: no config table built")
    return cfg


def printed_array(tbl: dict) -> list:
    """Turn a printed config table into a 1-based Lua array.

    The dumper prints array constants with a leading None at slot 1 (the 0
    slot of the original 0-based payload); the values start at slot 2.
    Keys may be int (fresh walk) or str (after a JSON copy).
    """
    items = {}
    for k, v in tbl.items():
        try:
            ik = int(k)
        except (TypeError, ValueError):
            continue
        items[ik] = v
    if not items:
        return []
    if 1 in items and items[1] is None:
        return [items.get(i) for i in range(2, max(items) + 1)]
    return [items.get(i) for i in range(1, max(items) + 1)]


def resolve_param(param, dupdef: dict, depth: int = 0):
    """Resolve a chip _param: number, "_NNN" tuple name, or printed table."""
    if depth > 3:
        raise ValueError("parameter reference is nested too deep: %r" % (param,))
    if isinstance(param, tuple) and param and param[0] == "ref":
        param = param[1]
    if isinstance(param, str) and param.startswith("_") and param in dupdef:
        return resolve_param(dupdef[param], dupdef, depth + 1)
    if isinstance(param, dict):
        return [resolve_param(x, dupdef, depth + 1) for x in printed_array(param)]
    return param


def fmt_num(x) -> str:
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return str(x)


def fmt_pct(x, no_change: str) -> str:
    if x == 0:
        return no_change
    return ("+" if x > 0 else "") + fmt_num(x) + "%"


def describe(effect_id: int, template: str, param, dupdef: dict, no_change: str) -> str:
    """Build the chip text the game shows (V.lua getChipDescription)."""
    p = resolve_param(param, dupdef)
    if effect_id in PCT_PAIR_EFFECTS and isinstance(p, list) and len(p) >= 2:
        return template.replace("{0}", fmt_num(p[0])).replace("{1}", fmt_pct(p[1], no_change))
    if effect_id == PCT_ONE_EFFECT:
        return template.replace("{0}", fmt_pct(p, no_change))
    if isinstance(p, list):
        out = template
        for i, v in enumerate(p):
            if isinstance(v, (list, dict)):
                raise ValueError("effect %d: parameter value %r is not a number" % (effect_id, v))
            out = out.replace("{%d}" % i, fmt_num(v))
        return out
    if p is None:
        return template
    if isinstance(p, (list, dict)):
        raise ValueError("effect %d: bad parameter %r" % (effect_id, p))
    return template.replace("{0}", fmt_num(p))


def short_text(template: str, text: str) -> str:
    """Text without the static part before {0}: the value tags under a row."""
    if "{0}" in template:
        prefix = template[:template.index("{0}")]
        if prefix and text.startswith(prefix):
            return text[len(prefix):]
    return text


def weapon_names() -> dict[int, str]:
    data = json.loads(UPGRADES_FILE.read_text(encoding="utf-8"))
    names: dict[int, str] = {}
    for card in data["upgrades"]:
        if int(card["game_id"]) == int(card["type"]):
            name = card.get("name")
            if name and not str(name).startswith("SID_"):
                names[int(card["type"])] = str(name)
    names[0] = "General"
    return names


def build() -> dict:
    strings = l10n.Strings()
    no_change = strings.get("STR_NO_CHANGE") or "Unchanged"
    parts = {}
    for i in range(1, 7):
        name = strings.get("STR_PART_%d" % i)
        if not name:
            raise ValueError("missing l10n part name STR_PART_%d" % i)
        parts[str(i)] = name

    ge, _ = K.walk("gem_effect.lua")
    chip_rows, _ = K.walk("chip.lua")
    dupdef = walk_duplicate_define()

    effects = {int(k): v for k, v in ge.items() if isinstance(k, int)}
    chips = {int(k): v for k, v in chip_rows.items() if isinstance(k, int)}
    if len(chips) != 1375:
        raise ValueError("expected 1375 chip rows, got %d" % len(chips))

    by_effect: dict[int, list[tuple[int, dict]]] = {}
    quality_chips: dict[int, int] = {}
    quality_weight: dict[int, int] = {}
    for cid, row in chips.items():
        if row.get(2) != cid:
            raise ValueError("chip %r has _id %r" % (cid, row.get(2)))
        eff = row.get(7)
        if eff not in effects:
            raise ValueError("chip %d uses unknown effect %r" % (cid, eff))
        if effects[eff].get(2) != eff:
            raise ValueError("gem_effect %r has id %r" % (eff, effects[eff].get(2)))
        q = row.get(3)
        part = row.get(4)
        weight = row.get(8)
        if q not in range(1, 8):
            raise ValueError("chip %d: quality %r" % (cid, q))
        if part not in range(1, 7):
            raise ValueError("chip %d: part %r" % (cid, part))
        if not isinstance(weight, int) or isinstance(weight, bool) or weight < 0:
            raise ValueError("chip %d: weight %r" % (cid, weight))
        by_effect.setdefault(eff, []).append((cid, row))
        quality_chips[q] = quality_chips.get(q, 0) + 1
        quality_weight[q] = quality_weight.get(q, 0) + weight

    wn = weapon_names()
    used_weapons = sorted({int(effects[e].get(3)) for e in by_effect})
    missing = [w for w in used_weapons if w not in wn]
    if missing:
        raise ValueError("no weapon name for ids: %s" % missing)

    weapons: dict[int, list[dict]] = {}
    total_chips = 0
    total_tiers = 0
    never_drop = 0
    zero_weight_effects = []
    for eid in sorted(by_effect):
        wid = int(effects[eid].get(3))
        template = strings.get("SID_GEM_EFFECT_DESCSID_%d" % eid)
        if not template:
            raise ValueError("effect %d: no l10n text" % eid)
        tiers_map: dict[int, list[tuple[int, dict]]] = {}
        for cid, row in sorted(by_effect[eid]):
            tiers_map.setdefault(row.get(3), []).append((cid, row))
        tiers = []
        for q in sorted(tiers_map):
            entries = tiers_map[q]
            texts = set()
            for cid, row in entries:
                text = describe(eid, template, row.get(5), dupdef, no_change)
                if "{" in text or "}" in text:
                    raise ValueError("effect %d chip %d: placeholder left in %r" % (eid, cid, text))
                if UNRESOLVED_REF.search(text):
                    raise ValueError("effect %d chip %d: unresolved param %r in %r" % (
                        eid, cid, row.get(5), text))
                texts.add(text)
            if len(texts) != 1:
                raise ValueError("effect %d quality %d: different texts %r" % (eid, q, sorted(texts)))
            text = texts.pop()
            tier_chips = []
            for cid, row in entries:
                w = row.get(8)
                chance = round(w / quality_weight[q], 6) if quality_weight[q] else 0.0
                tier_chips.append({
                    "id": cid,
                    "part": row.get(4),
                    "weight": w,
                    "chance": chance,
                })
                total_chips += 1
                if w == 0:
                    never_drop += 1
            tiers.append({
                "q": q,
                "text": text,
                "short": short_text(template, text),
                "chips": tier_chips,
            })
            total_tiers += 1
        if all(c["weight"] == 0 for t in tiers for c in t["chips"]):
            zero_weight_effects.append(eid)
        weapons.setdefault(wid, []).append({
            "id": eid,
            "weapon": wid,
            "template": template,
            "tiers": tiers,
        })

    weapons_out = []
    for wid in sorted(weapons, key=lambda w: (w != 0, w)):
        weapons_out.append({"id": wid, "name": wn[wid], "effects": weapons[wid]})

    effects_without_chips = sorted(e for e in effects if e not in by_effect)

    return {
        "source": ("8.2.0 Lua payload: chip.lua proto#4, gem_effect.lua, "
                   "duplicate_define.lua proto#2, V.lua getChipDescription, en_us l10n"),
        "note": ("one effect = one chip type; tiers = quality 1..7; chance = weight / "
                 "total chip weight of that quality; weight 0 = never drops"),
        "parts": parts,
        "quality_totals": {
            str(q): {"chips": quality_chips.get(q, 0), "weight": quality_weight.get(q, 0)}
            for q in range(1, 8)
        },
        "weapons": weapons_out,
        "stats": {
            "effects": sum(len(w["effects"]) for w in weapons_out),
            "chips": total_chips,
            "tiers": total_tiers,
            "never_drop_chips": never_drop,
            "zero_weight_effects": zero_weight_effects,
            "effects_without_chips": effects_without_chips,
        },
    }


def main(argv: list[str]) -> int:
    data = build()
    st = data["stats"]
    if "--emit" in argv:
        OUT_FILE.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n",
                            encoding="utf-8", newline="\n")
        print("wrote %s (%d bytes)" % (OUT_FILE, OUT_FILE.stat().st_size))
    print("effects %d | chip items %d | tiers %d | never-drop chips %d | no-chip effects %s" % (
        st["effects"], st["chips"], st["tiers"], st["never_drop_chips"],
        st["effects_without_chips"]))
    for w in data["weapons"]:
        n_chips = sum(len(t["chips"]) for e in w["effects"] for t in e["tiers"])
        n_zero = sum(1 for e in w["effects"] for t in e["tiers"]
                     for c in t["chips"] if c["weight"] == 0)
        print("  %-18s #%-2d %2d types %4d chips%s" % (
            w["name"], w["id"], len(w["effects"]), n_chips,
            ("  (%d never drop)" % n_zero) if n_zero else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
