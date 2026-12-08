import sys
sys.path.insert(0, r"D:\rogue-advisor\recon")
from cardextract import extract
# reuse the same walker: same builder shape (TDUP r7 / TSETB r7 r6 <id>)
try:
    d,p,cfg,used,tt=extract("battle_rouge.lua",4)
    print("entries",len(cfg), "tdump",tt)
    ids=sorted(cfg)
    print("ids[:12]",ids[:12]); print("ids[-8:]",ids[-8:])
    k=ids[0]; print("first entry raw:", cfg[k])
except Exception as e:
    print("walker failed:", type(e).__name__, e)
