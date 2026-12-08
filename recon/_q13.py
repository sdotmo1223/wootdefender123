import sys, collections
sys.path.insert(0, r"D:\rogue-advisor\recon")
from cardextract import extract, FIELDS
d,p,cfg,used,tt=extract()
print("cards",len(cfg))
for pos in range(1,15):
    vals=[cfg[i].get(pos) for i in cfg]
    non=[v for v in vals if v is not None]
    cnt=collections.Counter(repr(v) for v in non)
    print(f"{pos:2d} {FIELDS[pos]:18s} non-nil={len(non):3d}  distinct={len(cnt):3d}  {list(cnt.items())[:8]}")
