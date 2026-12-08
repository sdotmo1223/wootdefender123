import sys, collections
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load, extract
# battle_rouge keys: TSETB b=6 (small) and TSETV a=7 b=6 with KSHORT r8
d=load("battle_rouge.lua"); p=d["protos"][4]
keys=set(); r8=None
for ins in p["bc"]:
    op,a,b,c,dd=L.ins_fields(ins); ad=dd
    if op=="TSETB" and b==6: keys.add(c)
    elif op=="KSHORT" and a==8: r8 = dd-0x10000 if dd&0x8000 else dd
    elif op=="TSETV" and a==7 and b==6 and r8 is not None: keys.add(r8); r8=None
    elif op in ("TDUP",): r8=None
print("battle_rouge cfg keys:", len(keys))
# card ids + belongWeapon
d2,p2,cfg,used,tt=extract()
bw=[(i,cfg[i].get(5)) for i in sorted(cfg) if cfg[i].get(5) is not None]
print("cards with _belongWeapon:", len(bw))
print("their ids:", [i for i,_ in bw])
print("their weapon values:", sorted({w for _,w in bw}))
overlap=[i for i,_ in bw if i in keys]
print("overlap with battle_rouge keys:", len(overlap), overlap[:20])
print("weapon-ids that are also battle_rouge keys:", sorted({w for _,w in bw} & keys))
