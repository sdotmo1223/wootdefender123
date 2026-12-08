import sys
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load
for mod in ("battle_rouge_card.lua","battle_rouge.lua"):
    d=load(mod); p=d["protos"][4]
    n_setb=n_setv=0; first_fnew=None
    for pc,ins in enumerate(p["bc"],1):
        op,a,b,c,dd=L.ins_fields(ins)
        if op=="FNEW" and first_fnew is None: first_fnew=pc
        if op=="TSETB" and b==6: n_setb+=1
        if op=="TSETV" and b==6: n_setv+=1
    print(mod, "TSETB b=6:", n_setb, "TSETV b=6:", n_setv, "first FNEW pc:", first_fnew, "bc:", len(p["bc"]))
