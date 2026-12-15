"""Extract the battle_rouge_card config table by walking the constructor bytecode.

proto #4 of battle_rouge_card.lua is a straight-line builder:

    TDUP   r7 <table>          -- copy a 14-slot card template
    TDUP   r8 <table>          -- optional nested sub-table
    TSETB  r8 r7 K             --   card[K] = sub-table
    KSHORT r8 <id>
    TSETV  r7 r6 r8            -- cfg[id] = card

    TDUP   r7 <table>
    TSETB  r7 r6 <id>          -- cfg[id] = card, literal id

Every table constant referenced by a TDUP must be consumed exactly once.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ljparse as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUF = open(os.path.join(ROOT, "extract", "script.payload.bin"), "rb").read()
RECS = json.load(open(os.path.join(ROOT, "extract", "lua", "manifest.json")))["records"]

FIELDS = {
    1: "_id", 2: "_nameSid", 3: "_descSid", 4: "_shortDescSid",
    5: "_belongWeapon", 6: "_type", 7: "_stage", 8: "_unlockLevel",
    9: "_prevRougeCard", 10: "_weaponTreeType", 11: "_unlockWeaponCards",
    12: "_selectMax", 13: "_weight", 14: "_centralBanCard",
}


def load(name):
    rs = [x for x in RECS if x["name"] == name]
    rs.sort(key=lambda x: 0 if x["flags"] & 0x08 else 1)
    r = rs[0]
    return L.parse_dump(BUF[r["blob_off"]:r["blob_off"] + r["size"]])


def kgc(p, d):
    i = L.kgc_index(p, d)
    if not (0 <= i < len(p["kgc"])):
        raise IndexError(f"kgc operand {d} -> {i} out of range")
    return p["kgc"][i]


def table_of(p, d):
    v = kgc(p, d)
    if not (isinstance(v, dict) and "__table__" in v):
        raise TypeError(f"operand {d} is not a table constant: {v!r}")
    return dict(v["__table__"])


def extract(name="battle_rouge_card.lua", which=4):
    d = load(name)
    p = d["protos"][which]
    cfg: dict = {}
    cur = None          # r7: the card template being built
    r8 = None           # staged value / id
    used = []
    tdup_total = 0

    for pc, ins in enumerate(p["bc"], start=1):
        op, a, b, c, dd = L.ins_fields(ins)
        if op == "FNEW":
            break  # metatable wiring at the tail; all cards are already stored
        if op == "TDUP":
            tdup_total += 1
            v = table_of(p, dd)
            used.append(dd)
            if a == 7:
                cur = v
            elif a == 8:
                r8 = v
            else:
                pass  # metatable setup at the tail of the proto
        elif op == "KSHORT" and a == 8:
            r8 = dd - 0x10000 if dd & 0x8000 else dd
        elif op == "KSTR" and a == 8:
            r8 = kgc(p, dd)
        elif op == "TGETS" and a == 8:
            r8 = ("ref", L.const_str(p, dd).strip("'"))
        elif op == "TGETV" and a == 8 and b == 0:
            r8 = ("ref", r8)
        elif op == "MOV" and a == 8:
            raise ValueError(f"pc {pc}: MOV into r8 ({b}) — unexpected")
        elif op == "TSETB" and b == 7:
            cur[c] = r8
            r8 = None
        elif op == "TSETB" and b == 6:
            cfg[c] = cur
            cur = None
        elif op == "TSETV" and a == 7 and b == 6:
            cfg[r8] = cur
            cur = None
            r8 = None
        elif op == "TSETV":
            pass  # metatable setup (r9/r10) after the last card
        elif op in ("GGET", "UGET", "TNEW", "FNEW", "CALL", "JMP", "RET0", "RET1",
                    "UCLO", "ISNEXT", "ITERN", "ITERL", "TGETS", "KSTR", "KSHORT"):
            pass
        else:
            raise ValueError(f"pc {pc}: unhandled {op}")
    return d, p, cfg, used, tdup_total


if __name__ == "__main__":
    d, p, cfg, used, tdup_total = extract()
    print(f"TDUP total={tdup_total}  distinct operands used={len(set(used))}  "
          f"cfg entries={len(cfg)}")
    ids = sorted(cfg)
    print(f"ids: {len(ids)} cards, {ids[0]}..{ids[-1]}")
    print("first 8:", ids[:8])
    print("last 8:", ids[-8:])
    # every card should have all 14 slots accounted for
    bad = [i for i in ids if len(cfg[i]) != 14]
    print(f"cards whose slot count != 14: {len(bad)} {bad[:5]}")
    for i in ids[:2]:
        print(f"\n  card {i}:")
        for pos in range(1, 15):
            print(f"    {pos:2d} {FIELDS[pos]:18s} = {cfg[i].get(pos)!r}")
