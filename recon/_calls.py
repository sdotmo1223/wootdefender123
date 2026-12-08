import json
import sys

sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L

BUF = open(r"D:\rogue-advisor\extract\script.payload.bin", "rb").read()
RECS = json.load(open(r"D:\rogue-advisor\extract\lua\manifest.json"))["records"]
name = sys.argv[1]
which = int(sys.argv[2])
r = [x for x in RECS if x["name"] == name][0]
d = L.parse_dump(BUF[r["blob_off"]:r["blob_off"] + r["size"]])
p = d["protos"][which]
lines = L.disasm(p)
ctx = int(sys.argv[3]) if len(sys.argv) > 3 else 3
for i, ln in enumerate(lines):
    if " CALL" in ln:
        for j in range(max(0, i - ctx), i + 1):
            print(lines[j])
        print("   ---")
