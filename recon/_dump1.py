import json
import os
import sys

sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L

BUF = open(r"D:\rogue-advisor\extract\script.payload.bin", "rb").read()
RECS = json.load(open(r"D:\rogue-advisor\extract\lua\manifest.json"))["records"]
name = sys.argv[1]
out = sys.argv[2]
which = int(sys.argv[3]) if len(sys.argv) > 3 else None

rs = [x for x in RECS if x["name"] == name]
rs.sort(key=lambda x: 0 if x["flags"] & 0x08 else 1)  # FR2 (arm64) copy first
r = rs[0]
print("using record blob_off", r["blob_off"], "flags", hex(r["flags"]))
d = L.parse_dump(BUF[r["blob_off"]:r["blob_off"] + r["size"]])
with open(out, "w", encoding="utf-8") as f:
    f.write(f"== {name} flags={d['flags']:#x} protos={len(d['protos'])}\n")
    f.write(f"{d['chunkname']}\n")
    for i, p in enumerate(d["protos"]):
        if which is not None and i != which:
            continue
        f.write(f"\n===== proto #{i}  {p['nbytes']}B flags={p['flags']:#x} "
                f"params={p['numparams']} frame={p['framesize']} bc={p['sizebc']} "
                f"uv={p['sizeuv']} kgc={len(p['kgc'])} kn={len(p['kn'])}\n")
        for j, k in enumerate(p["kgc"]):
            if isinstance(k, dict) and "__table__" in k:
                t = k["__table__"]
                f.write(f"  kgc[{j}] TABLE {len(t)} entries\n")
                for kk, vv in t.items():
                    f.write(f"      {kk!r} -> {vv!r}\n")
            elif isinstance(k, dict):
                f.write(f"  kgc[{j}] CHILD #{k['__child__'].get('idx')}\n")
            else:
                f.write(f"  kgc[{j}] = {k!r}\n")
        for j, k in enumerate(p["kn"]):
            f.write(f"  kn[{j}] = {k!r}\n")
        for line in L.disasm(p):
            f.write(line + "\n")
print("wrote", out, os.path.getsize(out), "bytes")
