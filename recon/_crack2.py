"""Match the 14 hashed card-field keys against the game's own identifier vocabulary."""
import json

MOD, BASE = 16777213, 131
TARGET = {
    "k1644150": 1, "k15255765": 2, "k8655535": 3, "k4458690": 4,
    "k16514175": 5, "k4312826": 6, "k7324583": 7, "k5023450": 8,
    "k5313270": 9, "k477281": 10, "k15506719": 11, "k6240919": 12,
    "k488890": 13, "k5260313": 14,
}


def enc(s: str) -> str:
    h = 0
    for ch in s:
        h = (h * BASE + (ord(ch) & 0xFF)) % MOD
    return "k%d" % h


idx = json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))
vocab = set()
for m in idx.values():
    vocab.update(m.get("strings", []))

print(f"vocabulary: {len(vocab)} distinct strings")
hits = {}
for s in vocab:
    h = enc(s)
    if h in TARGET:
        hits.setdefault(h, []).append(s)

for k in sorted(TARGET, key=lambda x: TARGET[x]):
    print(f"  pos {TARGET[k]:2d}  {k:12s}  {hits.get(k, '—')}")
