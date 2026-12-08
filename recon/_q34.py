"""Coverage probe: does _enums.lua's BattlePropEnum / BattleBuffEnum name the
numeric ids that battle_rouge._addProps and _attachBuffs use?"""
import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load
from kbextract import walk

d = load("_enums.lua")
tabs = {}
for p in d["protos"]:
    for k in p["kgc"]:
        if isinstance(k, dict) and "__table__" in k:
            t = k["__table__"]
            if any(isinstance(kk, str) for kk in t):
                tabs.setdefault(len(t), []).append(t)

# match enum name -> table by walking kgc in order: str, table, str, table...
pairs = []
for p in d["protos"]:
    name = None
    for k in p["kgc"]:
        if isinstance(k, str):
            name = k
        elif isinstance(k, dict) and "__table__" in k and name:
            pairs.append((name, k["__table__"]))
            name = None
print("enum tables in _enums.lua:", [(n, len(t)) for n, t in pairs])

prop = dict(pairs)["BattlePropEnum"]
byid = {}
for nm, i in prop.items():
    if i in byid:
        print("DUPLICATE id", i, byid[i], nm)
    byid[i] = nm
print("BattlePropEnum entries:", len(prop), "distinct ids:", len(byid))

buff = dict(pairs)["BattleBuffEnum"]
bufftype = dict(pairs)["BattleBuffTypeEnum"]

cards, st = walk("battle_rouge_card.lua")
rouge, st2 = walk("battle_rouge.lua")

props_used, buffs_used = {}, {}
for cid, e in rouge.items():
    ap = e.get(8)
    if isinstance(ap, dict):
        for k, v in ap.items():
            props_used.setdefault(k, []).append(cid)
    ab = e.get(7)
    if isinstance(ab, dict):
        for k, v in ab.items():
            buffs_used.setdefault(k, []).append(cid)

print()
print("addProps ids across 264 cards:", len(props_used))
for k in sorted(props_used, key=lambda x: (not isinstance(x, int), x)):
    print(f"  {k!r:>8} -> {byid.get(k, '*** UNMAPPED ***'):45s} cards={len(props_used[k])}")

print()
print("attachBuffs ids across 264 cards:", len(buffs_used))
for k in sorted(buffs_used, key=lambda x: (not isinstance(x, int), x)):
    print(f"  {k!r:>10} -> {buff.get(k, bufftype.get(k, '*** UNMAPPED ***')):24s} cards={len(buffs_used[k])}")

unmapped_props = [k for k in props_used if k not in byid]
print()
print("UNMAPPED prop ids:", unmapped_props)
