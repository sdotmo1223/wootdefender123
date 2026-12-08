import sys
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load
d=load("battle_rouge.lua"); p=d["protos"][4]
print("kgc", len(p["kgc"]))
for i,k in enumerate(p["kgc"][:14]):
    print(i, (k if not isinstance(k,dict) else list(k.values())[0] if "__table__" not in k else f"<tab {len(k['__table__'])}>"))
maps=[(i,k["__table__"]) for i,k in enumerate(p["kgc"]) if isinstance(k,dict) and "__table__" in k and k["__table__"] and all(isinstance(x,str) and x.startswith("k") for x in k["__table__"])]
print("maps:", [(i,len(t)) for i,t in maps])
for i,t in maps:
    def h(s):
        x=0
        for ch in s.encode(): x=(x*131+ch)%16777213
        return "k%d"%x
    cands=["_rouge","_rougeDelete","_addRouge","_delRouge"]
    byh={h(c):c for c in cands}
    print(f"\nmap kgc[{i}]:")
    for kk,vv in sorted(t.items(), key=lambda kv: kv[1]): print(f"   {vv:2d} <- {kk} {byh.get(kk,'')}")
