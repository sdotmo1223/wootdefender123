import json
import sys

sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L

BUF = open(r"D:\rogue-advisor\extract\script.payload.bin", "rb").read()
RECS = json.load(open(r"D:\rogue-advisor\extract\lua\manifest.json"))["records"]


def load(name):
    rs = [x for x in RECS if x["name"] == name]
    rs.sort(key=lambda x: 0 if x["flags"] == 8 else 1)
    r = rs[0]
    return L.parse_dump(BUF[r["blob_off"]:r["blob_off"] + r["size"]])


def strs(d):
    out = []
    for i, p in enumerate(d["protos"]):
        for k in p["kgc"]:
            if isinstance(k, str):
                out.append((i, k))
    return out


for name in sys.argv[1:]:
    d = load(name)
    print(f"== {name} flags={d['flags']:#x} protos={len(d['protos'])}")
    seen = set()
    for i, k in strs(d):
        if k in seen:
            continue
        seen.add(k)
    print("   distinct strings:", len(seen))
    hits = [k for k in seen if "Rouge" in k or "rouge" in k or k.startswith("k1") or k.startswith("k5")]
    print("   rouge/k-strings:", sorted(hits)[:40])
