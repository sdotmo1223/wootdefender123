import sys
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load
d=load("battle_rouge.lua"); p=d["protos"][4]
keys=set(); ops={}
for ins in p["bc"]:
    op,a,b,c,dd=L.ins_fields(ins)
    ops[op]=ops.get(op,0)+1
    if op=="TSETB" and b==6: keys.add(c)
print("cfg-key writes (TSETB b=6):", len(keys))
print("sample:", sorted(keys)[:15], "...", sorted(keys)[-5:])
print("op histogram:", dict(sorted(ops.items(), key=lambda kv:-kv[1])[:12]))
