import json
import sys

sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L

BUF = open(r"D:\rogue-advisor\extract\script.payload.bin", "rb").read()
RECS = json.load(open(r"D:\rogue-advisor\extract\lua\manifest.json"))["records"]


def raw(name, proto_idx=None, limit=25):
    r = [x for x in RECS if x["name"] == name][0]
    d = L.parse_dump(BUF[r["blob_off"]:r["blob_off"] + r["size"]])
    print(f"== {name}: {len(d['protos'])} protos")
    for i, p in enumerate(d["protos"]):
        if proto_idx is not None and i != proto_idx:
            continue
        print(f"\n-- proto #{i} framesize={p['framesize']} params={p['numparams']} "
              f"kgc={len(p['kgc'])} kn={len(p['kn'])} bc={p['sizebc']}")
        print("   kgc:", [(j, (k if isinstance(k, str) else
                               ("<table %d>" % len(k["__table__"])) if isinstance(k, dict) and "__table__" in k
                               else "<child>")) for j, k in enumerate(p["kgc"])][:20])
        print("   kn :", p["kn"][:12])
        for pc, ins in enumerate(p["bc"][:limit], start=1):
            op, a, b, c, dd = L.ins_fields(ins)
            print(f"   [{pc:04d}] {ins:08x}  op={ins & 0xff:3d} {op:7s} "
                  f"A={a:3d} B={b:3d} C={c:3d} D={dd:5d}")


if __name__ == "__main__":
    raw(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None)
