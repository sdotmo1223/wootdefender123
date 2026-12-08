import sys
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load
d=load("battle_rouge_card.lua"); p=d["protos"][4]
for op in (7,8,20):
    i=L.kgc_index(p,op); t=p["kgc"][i]["__table__"]
    print(f"kgc[{i}] keys:", sorted(t.keys(), key=lambda x:(str(type(x)),x)))
    print("   ", t)
