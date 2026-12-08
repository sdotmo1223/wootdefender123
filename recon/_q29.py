import sys
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load
d=load("battle_effect_enum.lua")
for i,p in enumerate(d["protos"]):
    print(f"proto #{i}: params={p['numparams']} bc={p['sizebc']} kgc={len(p['kgc'])} kn={len(p['kn'])}")
p=d["protos"][4]
strs=[k for k in p["kgc"] if isinstance(k,str)]
print("string constants:", len(strs), strs[:12])
tabs=[k["__table__"] for k in p["kgc"] if isinstance(k,dict) and "__table__" in k]
print("tables:", len(tabs))
for t in tabs[:6]:
    print("  ", list(t.items())[:10])
