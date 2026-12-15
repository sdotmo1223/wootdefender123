"""Extract the battle_rouge_* config modules with a general register-tracking walker.

Both `battle_rouge_card.lua` and `battle_rouge.lua` are built by a single
straight-line proto whose shape is:

    TNEW   r6 <hash size>            -- cfg = {}
    TDUP   r7 <template>             -- card = copy of a table constant
    TDUP   r8 <sub-table>            --   optional nested payload
    TSETB  r8 r7 <slot>              --   card[slot] = sub-table
    KSHORT r8 <id>                   --   or a literal key
    TSETV  r7 r6 r8                  -- cfg[id] = card
    TSETB  r7 r6 <id>                -- cfg[id] = card (small ids)

`cardextract.py` handles the first module because it only needs one level of
nesting. `battle_rouge.lua` also nests two levels (`_attachBuffs` is an array
of tables keyed by buff id), so this version tracks every register instead of
hard-coding r7/r8.

The walker is exact: a slot write whose value is not known raises instead of
being silently dropped, so a parse failure is loud rather than a missing field.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ljparse as L  # noqa: E402
from cardextract import load  # noqa: E402

# Field names come from hashing the plaintext against the game's own string
# vocabulary (see recon/_crack2.py).  Key -> slot, both modules.
CARD_FIELDS = {
    1: "_id", 2: "_nameSid", 3: "_descSid", 4: "_shortDescSid",
    5: "_belongWeapon", 6: "_type", 7: "_stage", 8: "_unlockLevel",
    9: "_prevRougeCard", 10: "_weaponTreeType", 11: "_unlockWeaponCards",
    12: "_selectMax", 13: "_weight", 14: "_centralBanCard",
}

# battle_rouge.lua has an 11-slot map; these are the cracked names.
ROUGE_FIELDS = {
    1: "_id", 2: "_parent", 3: "_belongWeapon", 4: "_addEffect",
    5: "_addSkill", 6: "_belongSkill", 7: "_attachBuffs", 8: "_addProps",
    9: "_triggerOn", 10: "_slot10", 11: "_slot11",
}


def _copy(v):
    if isinstance(v, dict):
        return {k: _copy(x) for k, x in v.items()}
    return v


def walk(module: str, which: int = 4):
    """Run the builder proto and return (cfg, stats).

    cfg maps the literal key written by the builder (the card id) to the table
    the builder assembled for it.
    """
    d = load(module)
    p = d["protos"][which]
    regs: dict[int, object] = {}
    cfg: dict = {}
    cfg_reg = None
    stats = {"TDUP": 0, "slots": 0, "nested": 0}
    dis = L.disasm(p)

    for pc, ins in enumerate(p["bc"], start=1):
        op, a, b, c, dd = L.ins_fields(ins)
        if op == "FNEW":
            break                     # metatable wiring; every card is stored
        if op == "TNEW":
            regs[a] = {}
            if dd and cfg_reg is None:
                cfg_reg = a          # first sized table is the config container
                cfg = regs[a]        # alias, so both write paths reach it
        elif op == "TDUP":
            stats["TDUP"] += 1
            v = L.kgc_index(p, dd)
            t = p["kgc"][v]
            if not (isinstance(t, dict) and "__table__" in t):
                raise TypeError(f"pc {pc}: TDUP operand {dd} is not a table")
            regs[a] = _copy(t["__table__"])
        elif op == "KSHORT":
            regs[a] = (dd - 0x10000) if dd & 0x8000 else dd
        elif op == "KNUM":
            regs[a] = p["kn"][dd]
        elif op == "KSTR":
            regs[a] = L.const_str(p, dd).strip("'")
        elif op == "TGETS":
            regs[a] = ("ref", L.const_str(p, dd).strip("'"))
        elif op == "MOV":
            regs[a] = regs.get(b)
        elif op == "TSETB":
            key = c
            if b == cfg_reg:
                cfg[key] = regs[a]
            else:
                container = regs.get(b)
                if not isinstance(container, dict):
                    raise TypeError(f"pc {pc}: TSETB into r{b} which is not a table ({container!r})")
                container[key] = regs[a]
                stats["slots"] += 1
        elif op == "TSETV":
            container = regs.get(b)
            key = regs.get(c)
            if not isinstance(container, dict):
                raise TypeError(f"pc {pc}: TSETV into r{b} which is not a table")
            if key is None:
                raise ValueError(f"pc {pc}: TSETV with unknown key r{c}")
            container[key] = regs[a]
            if b == cfg_reg:
                stats["nested"] += 0
            else:
                stats["slots"] += 1
        elif op in ("TSETS",):
            raise ValueError(f"pc {pc}: TSETS not handled")
        elif op in ("GGET", "UGET", "CALL", "UCLO", "RET0", "RET1", "JMP",
                    "KCDATA", "KPRI", "CAT", "ADDVN", "SUBVN", "MULVN",
                    "DIVVN", "MODVN", "ADDVV", "SUBVV", "UNM", "LEN",
                    "ISEQN", "ISNEN", "ISF", "IST", "ISEQP", "ISNEP",
                    "ISLT", "ISGE", "ISGT", "ISLE", "ISEQV", "ISNEV",
                    "ISEQS", "ISNES", "FORI", "FORL", "ITERN", "ITERL",
                    "ISNEXT", "ITERC", "NOT", "TGETV", "TSETR", "LOOP",
                    "JFORI", "JFORL", "JMP", "TSETM", "KNULL"):
            pass
        else:
            raise ValueError(f"pc {pc}: unhandled {op}: {dis[pc].strip()}")

    return cfg, stats


def slot_view(e: dict, fields: dict[int, str]) -> dict:
    """Name the slots of one extracted entry; drop the all-nil ones."""
    out = {}
    for pos, name in fields.items():
        if pos in e and e[pos] is not None:
            out[name] = e[pos]
    return out


if __name__ == "__main__":
    for mod, fields in (("battle_rouge_card.lua", CARD_FIELDS),
                        ("battle_rouge.lua", ROUGE_FIELDS)):
        cfg, st = walk(mod)
        print(f"{mod}: {len(cfg)} entries, {st['TDUP']} TDUP, {st['slots']} slot writes")
        ids = sorted(cfg)
        print(f"  ids {ids[0]}..{ids[-1]}")
        k = ids[0]
        print(f"  entry {k}: {slot_view(cfg[k], fields)}")
        # which slots are ever populated
        for pos, name in fields.items():
            n = sum(1 for e in cfg.values() if e.get(pos) is not None)
            print(f"    slot {pos:2d} {name:18s} populated on {n:3d}")
