import json
import sys
from collections import Counter

sys.path.insert(0, r"D:\rogue-advisor\recon")
from cardextract import extract, FIELDS

d, p, cfg, used, tdup_total = extract()
print(f"TDUPs={tdup_total} cfg={len(cfg)} nested={tdup_total - len(cfg)}")
print(f"distinct TDUP operands={len(set(used))}  (duplicates would mean aliasing)")
dup = [k for k, v in Counter(used).items() if v > 1]
print(f"operands referenced more than once: {len(dup)}")

ids = sorted(cfg)
print(f"\n{len(ids)} cards, ids {ids[0]}..{ids[-1]}")
# id ranges
ranges = []
start = prev = ids[0]
for i in ids[1:]:
    if i == prev + 1:
        prev = i
        continue
    ranges.append((start, prev))
    start = prev = i
ranges.append((start, prev))
print("contiguous id ranges:", ranges)

print("\nvalue distribution per slot:")
for pos in range(1, 15):
    vals = [cfg[i].get(pos) for i in ids]
    kinds = Counter(type(v).__name__ for v in vals)
    nums = sorted({v for v in vals if isinstance(v, (int, float))})
    refs = sorted({v[1] for v in vals if isinstance(v, tuple)})
    print(f"  {pos:2d} {FIELDS[pos]:18s} types={dict(kinds)}")
    if nums:
        print(f"       numeric values ({len(nums)} distinct): {nums[:14]}{' ...' if len(nums) > 14 else ''}")
    if refs:
        print(f"       refs: {refs}")
