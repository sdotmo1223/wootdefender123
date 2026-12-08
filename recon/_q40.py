import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
from cardextract import load
from kbextract import walk, ROUGE_FIELDS, slot_view

d = load("_enums.lua")
pairs = []
for p in d["protos"]:
    name = None
    for k in p["kgc"]:
        if isinstance(k, str):
            name = k
        elif isinstance(k, dict) and "__table__" in k and name:
            pairs.append((name, k["__table__"]))
            name = None
enums = dict(pairs)
buff = enums["BattleBuffEnum"]
print("buff keys:", sorted(buff.values()))
print("1300 in values:", 1300 in buff.values(), " 1300.0 in values:", 1300.0 in buff.values())
inv = {v: k for k, v in buff.items()}
print("inv get 1300:", inv.get(1300), "get 1300.0:", inv.get(1300.0))

rouge, _ = walk("battle_rouge.lua")
shown = 0
for cid in sorted(rouge):
    r = slot_view(rouge[cid], ROUGE_FIELDS)
    ab = r.get("_attachBuffs")
    if isinstance(ab, dict) and shown < 5:
        print(f"\ncard {cid} _attachBuffs = {ab!r}")
        print("   keys:", [(k, type(k).__name__, inv.get(k, inv.get(int(k) if float(k).is_integer() else k, 'UNMAPPED'))) for k in ab])
        print("   _addProps =", r.get("_addProps"))
        shown += 1
