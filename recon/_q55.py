import sys

sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load

d = load("BattlePanel.lua")
print("protos that WRITE _tmpSeed (TSETS '_tmpSeed'):")
for i, p in enumerate(d["protos"]):
    lines = L.disasm(p)
    for n, line in enumerate(lines):
        if "'_tmpSeed'" in line:
            print(f"--- proto {i} (bc={p['sizebc']}) line {n}")
            for j in range(max(0, n - 12), min(len(lines), n + 3)):
                print("   ", lines[j])
            print()

print("\nprotos referencing BattleCore '_seed' or InputBattleData 'seed':")
for i, p in enumerate(d["protos"]):
    strs = [k for k in p["kgc"] if isinstance(k, str)]
    if any(s in strs for s in ("_seed", "seed")):
        print(f"--- proto {i} bc={p['sizebc']} strs={strs[:12]}")
        lines = L.disasm(p)
        for n, line in enumerate(lines):
            if "'_seed'" in line or "'seed'" in line:
                for j in range(max(0, n - 8), min(len(lines), n + 4)):
                    print("   ", lines[j])
                print()
