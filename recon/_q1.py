import json
import re

idx = json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))

print("--- tables >= 20 entries ---")
rows = []
for n, m in idx.items():
    for t in m.get("tables", []):
        if t["size"] >= 20:
            rows.append((t["size"], n, t["proto"], t["narray"], t["keys"][:10]))
for r in sorted(rows, reverse=True)[:25]:
    print(r)

print("\n--- module names matching rouge/rogue/card/config ---")
for n in sorted(idx):
    if re.search(r"rouge|rogue|card|config", n, re.I):
        print("  ", n)

print("\n--- modules containing 'quality' with a table >= 10 ---")
for n, m in sorted(idx.items()):
    if "quality" in m.get("strings", []):
        big = [t for t in m.get("tables", []) if t["size"] >= 10]
        if big:
            print(f"  {n:45s} {[(t['size'], t['keys'][:8]) for t in big[:3]]}")
