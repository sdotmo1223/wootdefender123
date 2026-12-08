"""Print raw instruction words + every field interpretation for one proto.

    python recon/_raw2.py battle_rouge_card.lua 3
"""
import json
import sys

sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L

BUF = open(r"D:\rogue-advisor\extract\script.payload.bin", "rb").read()
RECS = json.load(open(r"D:\rogue-advisor\extract\lua\manifest.json"))["records"]

name, which = sys.argv[1], int(sys.argv[2])
r = [x for x in RECS if x["name"] == name][0]
d = L.parse_dump(BUF[r["blob_off"]:r["blob_off"] + r["size"]])
p = d["protos"][which]

print(f"== {name} proto#{which} flags={p['flags']:#x} bc={p['sizebc']} kgc={len(p['kgc'])}")
for i, k in enumerate(p["kgc"]):
    print(f"  kgc[{i:3d}] = {k!r}"[:160])
for i, k in enumerate(p["kn"]):
    print(f"  kn[{i}] = {k!r}")

print("\n  idx  word      op        A   b>>24 c>>16  D>>16   rev(D)  dir(D)")
for pc, ins in enumerate(p["bc"], start=1):
    op, a, b, c, dd = L.ins_fields(ins)
    rev = len(p["kgc"]) - 1 - dd
    print(f"  {pc:4d}  {ins:08x}  {op:8s} {a:3d} {b:5d} {c:5d} {dd:6d} {rev:7d} {dd:7d}")
