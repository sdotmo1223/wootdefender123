import sys
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load
d=load("BattleRougePool.lua"); p=d["protos"][9]
print("kgc len", len(p["kgc"]))
for j,k in enumerate(p["kgc"]):
    print(f"  kgc[{j}] = {k!r}")
for pc in (65,66,67,100,101,102):
    ins=p["bc"][pc-1]
    op,a,b,c,dd=L.ins_fields(ins)
    idx=L.kgc_index(p,dd) if op in ("TGETS","TSETS","GGET","KSTR") else None
    print(f"pc{pc:4d} word={ins:08x} {op} a={a} b={b} c={c} d={dd} -> kgc[{idx}]={p['kgc'][idx] if idx is not None and 0<=idx<len(p['kgc']) else None!r}")
