import sys
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load
d=load("battle_rouge_card.lua"); p=d["protos"][4]
maps=[]
for i,k in enumerate(p["kgc"]):
    if isinstance(k,dict) and "__table__" in k:
        t=k["__table__"]
        ks=list(t.keys())
        if ks and all(isinstance(x,str) and x.startswith("k") for x in ks):
            maps.append((i,len(t),t))
print("hash-maps found:", [(i,n) for i,n,_ in maps])
for i,n,t in maps:
    print(f"\nkgc[{i}] ({n}):", t)
