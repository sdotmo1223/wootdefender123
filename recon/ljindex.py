"""Build a searchable index of every Lua module in the archive.

    python recon/ljindex.py            # writes extract/lua/index.json
    python recon/ljindex.py --find _battleRougeCardConfig

index.json entries: name, chunkname, protos, kgc strings (unique, sorted),
table constants with their sizes and key sets, and the per-module totals.
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ljparse as L  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAYLOAD = os.path.join(ROOT, "extract", "script.payload.bin")
MANIFEST = os.path.join(ROOT, "extract", "lua", "manifest.json")
INDEX = os.path.join(ROOT, "extract", "lua", "index.json")


def build() -> dict:
    buf = open(PAYLOAD, "rb").read()
    records = json.load(open(MANIFEST))["records"]
    out = {}
    for r in records:
        if r["name"] in out:
            continue  # first copy is enough; the second is the same module
        try:
            d = L.parse_dump(buf[r["blob_off"]:r["blob_off"] + r["size"]])
        except Exception as e:  # noqa: BLE001
            out[r["name"]] = {"error": repr(e)}
            continue
        strings: set[str] = set()
        tables = []
        for i, p in enumerate(d["protos"]):
            for k in p["kgc"]:
                if isinstance(k, str):
                    strings.add(k)
                elif isinstance(k, dict) and "__table__" in k:
                    t = k["__table__"]
                    keys = [kk for kk in t if isinstance(kk, str)]
                    tables.append({
                        "proto": i,
                        "size": len(t),
                        "narray": sum(1 for kk in t if isinstance(kk, int)),
                        "keys": sorted(keys)[:40],
                        "sample": {str(kk): (vv if isinstance(vv, (int, float, str, bool)) else "…")
                                   for kk, vv in list(t.items())[:8]},
                    })
        out[r["name"]] = {
            "chunkname": d["chunkname"],
            "protos": len(d["protos"]),
            "bytes": r["size"],
            "strings": sorted(strings),
            "tables": tables,
        }
    return out


def main(argv: list[str]) -> int:
    if "--find" in argv:
        needle = argv[argv.index("--find") + 1]
        idx = json.load(open(INDEX))
        hits = 0
        for name, m in sorted(idx.items()):
            if "strings" not in m:
                continue
            if needle in m["strings"]:
                hits += 1
                tabs = [(t["proto"], t["size"], t["narray"]) for t in m["tables"]]
                print(f"{name:45s} protos={m['protos']:3d} tables={tabs[:6]}")
        print(f"\n{hits} modules contain {needle!r}")
        return 0

    idx = build()
    os.makedirs(os.path.dirname(INDEX), exist_ok=True)
    json.dump(idx, open(INDEX, "w", encoding="utf-8"), indent=0)
    total = sum(len(m.get("strings", [])) for m in idx.values())
    print(f"indexed {len(idx)} modules, {total} string constants -> {INDEX}")
    print(f"index size: {os.path.getsize(INDEX) / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
