import sys
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load, kgc, FIELDS
d=load("battle_rouge_card.lua"); p=d["protos"][4]
print("sizekgc", len(p["kgc"]))
for op in (7,8,9,20,21):
    i=L.kgc_index(p,op)
    v=p["kgc"][i]
    print(f"operand {op} -> kgc[{i}]", {k:v["__table__"].get(k) for k in range(1,15)} if "__table__" in v else v)
