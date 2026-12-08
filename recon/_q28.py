import sys
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load
d=load("battle_rouge.lua"); p=d["protos"][4]
for op in (20,21,22,23,24,25):
    i=L.kgc_index(p,op); v=p["kgc"][i]
    print(f"operand {op} -> kgc[{i}]:", v["__table__"] if isinstance(v,dict) and "__table__" in v else v)
print()
ins=p["bc"][190]
print("pc191:", L.ins_fields(ins), "word", hex(ins))
for pc in range(186,196):
    print(pc+1, L.disasm(p)[pc+1].strip() if pc+1 < len(L.disasm(p)) else "")
