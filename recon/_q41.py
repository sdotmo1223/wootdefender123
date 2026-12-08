import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
from kbextract import walk
from cardextract import load

cfg, st = walk("battle_buff.lua")
print("battle_buff.lua entries:", len(cfg), st)
keys = sorted(cfg)
print("ids:", keys)

d = load("battle_buff.lua")
p = d["protos"][4]
# find the field map: a table whose values are 1..n and keys are k<hash>
fieldmap = None
for k in p["kgc"]:
    if isinstance(k, dict) and "__table__" in k:
        t = k["__table__"]
        vals = list(t.values())
        if t and all(isinstance(x, int) for x in vals) and sorted(vals) == list(range(1, len(vals) + 1)) and all(isinstance(kk, str) and kk.startswith("k") for kk in t):
            fieldmap = t
            break
print("fieldmap:", fieldmap)

if fieldmap:
    idx = json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))
    vocab = set()
    for m in idx.values():
        vocab.update(m.get("strings", []))
    MOD, BASE = 16777213, 131

    def enc(s):
        h = 0
        for ch in s:
            h = (h * BASE + (ord(ch) & 0xFF)) % MOD
        return "k%d" % h

    want = {enc(s): s for s in vocab}
    for key in sorted(fieldmap, key=lambda x: fieldmap[x]):
        print(f"  slot {fieldmap[key]:2d}  {key:12s} -> {want.get(key, '—')}")
