import json
import re

idx = json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))

hashes = ["k1644150", "k15255765", "k8655535", "k4458690", "k16514175",
          "k4312826", "k7324583", "k5023450", "k5313270", "k477281",
          "k6240919", "k15506719", "k488890", "k5260313"]

for h in hashes:
    hits = [n for n, m in idx.items() if h in m.get("strings", [])]
    print(f"{h:12s} {len(hits):3d} modules: {hits[:12]}")

print("\n--- modules containing mapKeyIndex / mapKeyDimension ---")
for key in ("mapKeyIndex", "mapKeyDimension"):
    hits = [n for n, m in idx.items() if key in m.get("strings", [])]
    print(f"{key}: {hits}")

print("\n--- who mentions battle_rouge_card / _battleRougeCardConfig ---")
for key in ("battle_rouge_card", "_battleRougeCardConfig"):
    hits = [n for n, m in idx.items() if key in m.get("strings", [])]
    print(f"{key}: {len(hits)} -> {hits[:20]}")
