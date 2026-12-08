"""Summarise one module from the LuaJIT archive: protos, constants, tables, code.

    python recon/ljinfo.py BattleRougePool.lua
    python recon/ljinfo.py BattleRouge.lua --asm 0
    python recon/ljinfo.py BattleRougePool.lua --tables
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ljparse as L  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUF = open(os.path.join(ROOT, "extract", "script.payload.bin"), "rb").read()
RECORDS = json.load(open(os.path.join(ROOT, "extract", "lua", "manifest.json")))["records"]


def load(name: str) -> dict:
    for r in RECORDS:
        if r["name"] == name:
            return L.parse_dump(BUF[r["blob_off"]:r["blob_off"] + r["size"]])
    raise SystemExit(f"{name} not in archive")


def summary(name: str) -> None:
    d = load(name)
    print(f"== {name}  flags={d['flags']:#x}  protos={len(d['protos'])}")
    print(f"   {d['chunkname']}")
    for i, p in enumerate(d["protos"]):
        tabs = [(j, len(k["__table__"])) for j, k in enumerate(p["kgc"])
                if isinstance(k, dict) and "__table__" in k]
        kids = sum(1 for k in p["kgc"] if isinstance(k, dict) and "__child__" in k)
        strs = [k for k in p["kgc"] if isinstance(k, str)]
        print(f"  #{i:<3d} {p['nbytes']:6d}B bc={p['sizebc']:4d} kgc={len(p['kgc']):3d} "
              f"kn={len(p['kn']):3d} child={kids} tables={tabs}")
        if strs:
            print(f"        strs: {strs[:12]}")


def tables(name: str) -> None:
    d = load(name)
    for i, p in enumerate(d["protos"]):
        for j, k in enumerate(p["kgc"]):
            if isinstance(k, dict) and "__table__" in k:
                t = k["__table__"]
                print(f"\n== proto #{i} kgc[{j}] table: {len(t)} entries")
                for kk, vv in t.items():
                    print(f"   {kk!r}: {vv!r}")


def asm(name: str, which: int) -> None:
    d = load(name)
    ps = d["protos"] if which < 0 else [d["protos"][which]]
    for p in ps:
        print(f"\n-- proto of {p['nbytes']}B")
        for i, k in enumerate(p["kgc"]):
            print(f"   kgc[{i}] = {k!r}"[:300])
        for i, k in enumerate(p["kn"]):
            print(f"   kn[{i}] = {k!r}")
        for line in L.disasm(p):
            print(line)


if __name__ == "__main__":
    name = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "--summary"
    if mode == "--tables":
        tables(name)
    elif mode == "--asm":
        asm(name, int(sys.argv[3]) if len(sys.argv) > 3 else -1)
    else:
        summary(name)
