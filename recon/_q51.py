import json
import sys

sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load

for name in ("BattleRandomLib.lua", "DropHelper.lua", "BattlePanel.lua"):
    d = load(name)
    print("=" * 74)
    print(f"{name}  protos={len(d['protos'])}")
    for i, p in enumerate(d["protos"]):
        strs = [k for k in p["kgc"] if isinstance(k, str)]
        hits = [s for s in strs if any(k in s.lower() for k in ("seed", "random", "weight"))]
        if hits:
            print(f"  proto {i}: bc={p['sizebc']} params={p['numparams']} hits={hits}")
            for line in L.disasm(p)[1:40]:
                print("   ", line)
