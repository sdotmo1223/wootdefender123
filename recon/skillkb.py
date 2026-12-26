"""Decode every Role skin card and Shield (Dome) skin into kb/skills.json.

Desk decode from the 8.2.0 payload (no phone):

  skin_role.lua / skin_dome.lua   proto #4 builder, rows keyed by skin id. The
                                  decoded keymap (enc(name) = "k" + hash) maps a
                                  field name to slot s; the builder stores the
                                  value at array index s + 1:
                                    role:  _id _nameSid _skillDescSid _weapon _quality
                                           _index _stage _requireSkin _atk _effect
                                           _skillLevelParam _skillLevelParam2
                                           _skillLevelParamShow _skillLevelParamShow2
                                           _hidden _maxStar
                                    dome:  _id _nameSid _skillDescSid _quality _stage
                                           _weapon _index _domeHp _domeHpPercent
                                           _effect _skillLevelParam _skillLevelParam2
                                           _hidden _maxStar
  duplicate_define.lua            proto #2 top-level table: _NNN -> shared per-skin-
                                  level value table (field refs like ("ref", "_1229")).
                                  Emulated here (KSTR / TDUP / TSETV).
  item.lua                        not needed: quality is in the skin row (_quality).
  en_us strings                   SID_SKIN_ROLE_NAMESID_<id>, SID_SKIN_ROLE_SKILLDESCSID_<id>,
                                  SID_SKIN_DOME_NAMESID_<id>, SID_SKIN_DOME_SKILLDESCSID_<id>
  kb/chips.json                   weapon names 1..13 (Turret .. Power Singularity)
  Data.dump.txt                   DEFAULT_ROLE_SKIN 120101, DEFAULT_DOME_SKIN 140101

A skin is a skill card when _effect is set and not 0 (PlayerSkin:getAvailableSkills):
role _effect is the skill effect id (202..1304); dome _effect is the {0} value table
(0 for Energy Shield / Jubilee Aegis). 148101 X3 and 140101 Energy Shield have a lore
line in the desc SID but no skill; 120001 Party Vanguard and 120002 Child of
Celebration have no desc and no skill.

Skill text: the game fills {0} and {1} from the per-level value tables (index 2..6 =
the five skin levels); tags (<color=...>, <u>, <link=...>) are removed and the text
inside a link stays ([Bond Effect], [Paralyze]). A placeholder that has no value list
raises an error. For role cards {0} uses
_skillLevelParamShow when set, else _skillLevelParam, else _skillLevelParam2 (gen 1/2
cards keep their single table in _skillLevelParam2); {1} uses _skillLevelParamShow2
when set, else _skillLevelParam2. For shields {0} uses _effect and {1} uses
_skillLevelParam. vals = [[{0} values], [{1} values]] (each 5 numbers or absent).

Usage:
  python recon/skillkb.py          print a summary
  python recon/skillkb.py --emit   write kb/skills.json
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import kbextract as K  # noqa: E402
import ljparse as L  # noqa: E402
import l10n  # noqa: E402
from cardextract import load  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT_FILE = ROOT / "kb" / "skills.json"
CHIPS_FILE = ROOT / "kb" / "chips.json"

DEFAULT_IDS = {"role": 120101, "dome": 140101}

# row array index (slot + 1) per field
ROLE_FIELDS = {
    "_id": 2, "_nameSid": 3, "_skillDescSid": 4, "_weapon": 5, "_quality": 6,
    "_index": 7, "_stage": 8, "_requireSkin": 9, "_atk": 10, "_effect": 11,
    "_skillLevelParam": 13, "_skillLevelParam2": 14,
    "_skillLevelParamShow": 15, "_skillLevelParamShow2": 16,
    "_hidden": 19, "_maxStar": 20,
}
DOME_FIELDS = {
    "_id": 2, "_nameSid": 3, "_skillDescSid": 4, "_quality": 5, "_stage": 6,
    "_weapon": 7, "_index": 8, "_domeHp": 9, "_domeHpPercent": 10, "_effect": 11,
    "_skillLevelParam": 12, "_skillLevelParam2": 13, "_hidden": 14, "_maxStar": 15,
}

TYPES = [
    {"id": "role", "name": "Role Cards",
     "note": "Role skins with a skill card (the game's Skill Card list), plus the role "
             "skins without one. Generation 2 and 3 cards need the base card."},
    {"id": "dome", "name": "Shields",
     "note": "Shield (Dome) skins with their shield skill; HP shows the shield bonus."},
]


def dupdef() -> dict[str, list]:
    """duplicate_define.lua: _NNN -> value list (table index 2.. in order)."""
    d = load("duplicate_define.lua")
    p = d["protos"][2]
    regs: dict[int, object] = {}
    mod: dict = {}

    def copyv(v):
        return {k: copyv(x) for k, x in v.items()} if isinstance(v, dict) else v

    for ins in p["bc"]:
        op, a, b, c, dd = L.ins_fields(ins)
        if op == "KSTR":
            regs[a] = L.const_str(p, dd).strip("'")
        elif op == "TDUP":
            t = p["kgc"][L.kgc_index(p, dd)]
            if not (isinstance(t, dict) and "__table__" in t):
                raise TypeError("duplicate_define: TDUP is not a table")
            regs[a] = copyv(t["__table__"])
        elif op == "TNEW":
            regs[a] = {}
        elif op == "TSETV":
            container, key = regs.get(b), regs.get(c)
            if isinstance(container, dict) and isinstance(key, str):
                container[key] = copyv(regs.get(a))
                if container is regs.get(0):
                    mod = container
        elif op == "TSETS":
            container = regs.get(b)
            if isinstance(container, dict):
                container[L.const_str(p, dd).strip("'")] = copyv(regs.get(a))
        elif op == "KNUM":
            regs[a] = p["kn"][dd]
        elif op == "KSHORT":
            regs[a] = (dd - 0x10000) if dd & 0x8000 else dd
        elif op not in ("GGET", "TGETS", "SUBNV", "CALL", "MOV", "FNEW", "KPRI", "TSETB",
                        "UCLO", "RET1", "RET0", "JMP", "UGET"):
            raise ValueError("duplicate_define: unhandled op " + op)
    out = {}
    for k, v in mod.items():
        if not re.fullmatch(r"_\d+", k):
            continue
        if isinstance(v, dict):
            vals = [v.get(i) for i in sorted(x for x in v if isinstance(x, int))]
            out[k] = [x for x in vals if x is not None]
    return out


def level_values(v, dups):
    """Per-level value list (5 numbers) from a table or a ("ref", name) to duplicate_define."""
    if isinstance(v, tuple) and len(v) == 2 and v[0] == "ref":
        v = dups.get(v[1])
    elif isinstance(v, dict):
        t = v["__table__"] if "__table__" in v else v
        if not isinstance(t, dict):
            return None
        v = [t.get(i) for i in sorted(x for x in t if isinstance(x, int))]
        v = [x for x in v if x is not None]
    if isinstance(v, list) and len(v) == 5 and all(
            isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
        return v
    return None


def clean_text(s, strip_tags=True):
    if not isinstance(s, str):
        return ""
    if strip_tags:
        s = re.sub(r"</?(?:link|color|u|b|i)(?:=[^>]*)?>", "", s)   # keep the link text ([Bond Effect])
        s = re.sub(r"<[^>]*>", "", s)
    s = s.replace("。", ".")
    return re.sub(r"\s+", " ", s).strip()


def skill_params(kind, row, dups):
    """Return (p0, p1) per-level value lists for {0} and {1}."""
    def g(name):
        return row.get(name)

    if kind == "dome":
        p0 = level_values(g("_effect"), dups)
        p1 = level_values(g("_skillLevelParam"), dups)
        return p0, p1
    show0 = level_values(g("_skillLevelParamShow"), dups)
    show1 = level_values(g("_skillLevelParamShow2"), dups)
    p0 = show0 or level_values(g("_skillLevelParam"), dups) or level_values(
        g("_skillLevelParam2"), dups)
    p1 = show1 or level_values(g("_skillLevelParam2"), dups)
    if p0 is not None and p1 == p0:
        p1 = None
    return p0, p1


def build() -> dict:
    strings = l10n.Strings()
    dups = dupdef()
    chips = json.loads(CHIPS_FILE.read_text(encoding="utf-8"))
    weapon_names = {w["id"]: w["name"] for w in chips["weapons"]}
    items = []
    for kind, module, prefix, fields in (
            ("role", "skin_role.lua", "SID_SKIN_ROLE", ROLE_FIELDS),
            ("dome", "skin_dome.lua", "SID_SKIN_DOME", DOME_FIELDS)):
        cfg, _ = K.walk(module)
        names = {}
        raw = {}
        for sid, row in sorted(cfg.items()):
            f = {name: row.get(idx) for name, idx in fields.items()}
            if f["_id"] != sid:
                raise ValueError("%s %s: _id %r in row" % (module, sid, f["_id"]))
            name = clean_text(strings.get("%s_NAMESID_%s" % (prefix, sid)), False)
            if not name:
                raise ValueError("%s %s: no name for SID %s_NAMESID_%s" % (module, sid, prefix, sid))
            names[sid] = name
            raw[sid] = f
        for sid, f in sorted(raw.items()):
            desc = clean_text(strings.get("%s_SKILLDESCSID_%s" % (prefix, sid)))
            eff = f["_effect"]
            if kind == "dome":
                eff_vals = level_values(eff, dups)
                has_skill = bool(eff_vals) and any(x != 0 for x in eff_vals)
            else:
                has_skill = isinstance(eff, (int, float)) and not isinstance(eff, bool) \
                    and eff != 0
            p0, p1 = skill_params(kind, f, dups)
            vals = [v for v in (p0, p1) if v]
            ph = [int(n) for n in re.findall(r"\{(\d+)\}", desc)]
            if not has_skill:
                vals = []
            elif not vals:
                raise ValueError("%s %s: skill card with no level values" % (module, sid))
            elif ph and max(ph) >= len(vals):
                raise ValueError("%s %s: skill text needs {%d} but only %d value list(s)"
                                 % (module, sid, max(ph), len(vals)))
            req = f.get("_requireSkin") or 0
            weapon = int(f["_weapon"])
            q = f["_quality"]
            if isinstance(q, bool) or not isinstance(q, int) or not (1 <= q <= 7):
                raise ValueError("%s %s: bad quality %r" % (module, sid, q))
            gen = f["_stage"] if isinstance(f["_stage"], int) else 1
            item = {
                "id": sid, "type": kind, "name": names[sid], "q": q, "gen": gen,
                "order": int(f["_index"] or 0), "weapon": weapon,
                "weapon_name": weapon_names.get(weapon, "All weapons" if weapon == 1000 else ""),
                "req": int(req), "req_name": names.get(int(req), "") if req else "",
                "default": sid == DEFAULT_IDS[kind],
                "skill": has_skill, "desc": desc, "vals": vals,
            }
            if kind == "dome":
                item["hp"] = int(f["_domeHp"] or 0)
                item["hp_pct"] = int(f["_domeHpPercent"] or 0)
            items.append(item)
    ids = [it["id"] for it in items]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate skin id in skills")
    # gen 1/2/3 in game order, then the rest (game _index order)
    items.sort(key=lambda it: (it["type"] != "role", it["gen"], it["order"], it["id"]))
    for kind in ("role", "dome"):
        if not any(it["type"] == kind for it in items):
            raise ValueError("no %s entries" % kind)
    return {
        "source": "Rogue Defender 8.2.0 skin_role.lua, skin_dome.lua, duplicate_define.lua "
                  "+ en_us strings",
        "note": "vals = per-skin-level values for {0} and {1} (5 values each, first to "
                "last skin level); skill = has a skill card (PlayerSkin:getAvailableSkills)",
        "types": TYPES,
        "items": items,
    }


def main() -> int:
    data = build()
    items = data["items"]
    for kind, name in (("role", "role cards"), ("dome", "shields")):
        rows = [it for it in items if it["type"] == kind]
        sk = [it for it in rows if it["skill"]]
        print("%s: %d (%d with a skill, %d without)" % (name, len(rows), len(sk), len(rows) - len(sk)))
        for it in rows:
            v = " ".join("{%d}=%s" % (i, "/".join(str(x) for x in vals)) for i, vals in enumerate(it["vals"]))
            print("  %d %-28s q%d g%d ord%-3d wpn%-4s req%-6s %s | %s | %s" % (
                it["id"], it["name"], it["q"], it["gen"], it["order"], it["weapon"],
                it["req"] or "-", "SKILL" if it["skill"] else "-----",
                it["desc"][:70], v))
    if "--emit" in sys.argv:
        OUT_FILE.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n",
                            encoding="utf-8")
        print("wrote %s (%d bytes)" % (OUT_FILE, OUT_FILE.stat().st_size))
    return 0


if __name__ == "__main__":
    sys.exit(main())
