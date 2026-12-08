import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load

d = load("battle_rouge_card.lua")
p = d["protos"][4]
for i in range(7, 12):
    t = p["kgc"][i]
    print(f"kgc[{i}] type={type(t).__name__}")
    if isinstance(t, dict) and "__table__" in t:
        for k, v in list(t["__table__"].items()):
            print(f"    {k!r}: {v!r}")
    print()
print("sizekgc", len(p["kgc"]))
