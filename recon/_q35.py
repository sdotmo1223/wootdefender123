import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
from cardextract import load

for mod in ("battle_buff.lua", "battle_buff_type_enum.lua", "battle_global_buff.lua"):
    d = load(mod)
    print("=" * 70)
    print(mod, "protos", len(d["protos"]))
    for pi, p in enumerate(d["protos"]):
        tabs = [k["__table__"] for k in p["kgc"] if isinstance(k, dict) and "__table__" in k]
        strs = [k for k in p["kgc"] if isinstance(k, str)]
        print(f"  proto {pi}: {len(tabs)} tables, strings {strs[:12]}")
        for t in tabs[:3]:
            keys = list(t.items())
            print(f"    size {len(t)}: {keys[:14]}")
