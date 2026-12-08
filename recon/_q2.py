import json
import sys

sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L

BUF = open(r"D:\rogue-advisor\extract\script.payload.bin", "rb").read()
RECS = json.load(open(r"D:\rogue-advisor\extract\lua\manifest.json"))["records"]
r = [x for x in RECS if x["name"] == "battle_rouge_card.lua"][0]
d = L.parse_dump(BUF[r["blob_off"]:r["blob_off"] + r["size"]])
p = d["protos"][4]
n = len(p["kgc"])
print("sizekgc", n)
for j in range(n - 1, n - 12, -1):
    k = p["kgc"][j]
    print(f"  kgc[{j}] = {k!r}"[:200])
print("\nfirst 12 in dump order:")
for j in range(12):
    k = p["kgc"][j]
    print(f"  kgc[{j}] = {k!r}"[:200])
print("\nstrings in this module:")
d2 = [x for x in RECS if x["name"] == "battle_rouge_card.lua"]
allstr = set()
for pp in d["protos"]:
    for k in pp["kgc"]:
        if isinstance(k, str):
            allstr.add(k)
        if isinstance(k, dict) and "__table__" in k:
            for kk, vv in k["__table__"].items():
                if isinstance(kk, str):
                    allstr.add(kk)
                if isinstance(vv, str):
                    allstr.add(vv)
print(sorted(allstr))
print(len(allstr), "distinct strings")
