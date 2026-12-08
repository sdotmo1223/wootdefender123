import sys

sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load

for name, want in (("BattleCore.lua", ("setSeed", "seed")),
                   ("BattlePanel.lua", ("Seed: ", "_tmpSeed", "updateSeed")),
                   ("BattleRougePool.lua", ("randomMN",))):
    d = load(name)
    print("=" * 74)
    print(f"{name}  protos={len(d['protos'])}")
    for i, p in enumerate(d["protos"]):
        strs = [k for k in p["kgc"] if isinstance(k, str)]
        if not any(w in strs for w in want):
            continue
        print(f"  --- proto {i}: bc={p['sizebc']} params={p['numparams']} "
              f"strs={[s for s in strs if any(w in s for w in want)][:10]}")
        lines = L.disasm(p)
        # print the window around each interesting constant
        keep = set()
        for n, line in enumerate(lines):
            if any(w in line for w in want):
                keep.update(range(max(0, n - 4), min(len(lines), n + 12)))
        for n in sorted(keep):
            print("   ", lines[n])
