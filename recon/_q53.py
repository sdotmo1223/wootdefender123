import json
import sys

sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load

idx = json.load(open(r"D:\rogue-advisor\extract\lua\index.json", encoding="utf-8"))
users = [n for n, m in idx.items() if "strings" in m and "DropHelper" in m["strings"]]
print("modules that reference DropHelper:")
for n in users:
    print("   ", n)

d = load("DropHelper.lua")
print(f"\nDropHelper protos={len(d['protos'])}")
for i, p in enumerate(d["protos"]):
    strs = [k for k in p["kgc"] if isinstance(k, str)]
    if any("weight" in s or "Seed" in s for s in strs):
        print(f"  --- proto {i}: params={p['numparams']} bc={p['sizebc']} {strs[:8]}")
        for line in L.disasm(p)[1:34]:
            print("   ", line)

print("\nBattleRougePool protos using randomMN:")
d2 = load("BattleRougePool.lua")
for i, p in enumerate(d2["protos"]):
    strs = [k for k in p["kgc"] if isinstance(k, str)]
    if "randomMN" in strs:
        print(f"  --- proto {i}: params={p['numparams']} bc={p['sizebc']}")
        lines = L.disasm(p)
        for n, line in enumerate(lines):
            if "randomMN" in line:
                for j in range(max(0, n - 6), min(len(lines), n + 3)):
                    print("   ", lines[j])
