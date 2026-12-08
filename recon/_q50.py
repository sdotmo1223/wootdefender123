import sys
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load

d = load("battle_rouge_card.lua")
for i in (0, 1, 2):
    p = d["protos"][i]
    strs = [k for k in p["kgc"] if isinstance(k, str)]
    print(f"--- child proto #{i}: params={p['numparams']} framesize={p['framesize']} bc={p['sizebc']}")
    print("    strings:", strs)
    for line in L.disasm(p)[1:27]:
        print(line)
