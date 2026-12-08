import sys

sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load

d = load("BattlePanel.lua")
for i, p in enumerate(d["protos"]):
    strs = [k for k in p["kgc"] if isinstance(k, str)]
    if "_tmpSeed" in strs or "updateSeed" in strs:
        print(f"=== proto {i} params={p['numparams']} bc={p['sizebc']}")
        print("    strs:", strs[:14])
        for line in L.disasm(p)[1:44]:
            print("   ", line)
        print()
