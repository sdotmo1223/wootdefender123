"""Dump one Lua module out of extract/script.payload.bin as a readable listing.

Same output shape as the other extract/*.dump.txt files. The module is found by
name in extract/lua/manifest.json, and the arm64 (FR2) blob is preferred.

  py -3 recon/dumpmodule.py BattleChoiceTurnTablePanel.lua extract/BattleChoiceTurnTablePanel.dump.txt
  py -3 recon/dumpmodule.py BattleChoiceTurnTablePanel.lua /tmp/x.txt --proto 5
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "recon"))

import ljparse as L  # noqa: E402

DEFAULT_PAYLOAD = ROOT / "extract" / "script.payload.bin"
DEFAULT_MANIFEST = ROOT / "extract" / "lua" / "manifest.json"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("out")
    ap.add_argument("--proto", type=int, default=None)
    ap.add_argument("--payload", default=str(DEFAULT_PAYLOAD))
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    a = ap.parse_args(argv)

    buf = Path(a.payload).read_bytes()
    recs = json.loads(Path(a.manifest).read_text(encoding="utf-8"))["records"]
    rs = [x for x in recs if x["name"] == a.name]
    if not rs:
        raise SystemExit(f"no record named {a.name}")
    rs.sort(key=lambda x: 0 if x["flags"] & 0x08 else 1)
    r = rs[0]
    blob = buf[r["blob_off"]:r["blob_off"] + r["size"]]
    d = L.parse_dump(blob)
    lines: list[str] = []
    lines.append(f"== {a.name} flags={d['flags']:#x} protos={len(d['protos'])}")
    lines.append(d["chunkname"])
    for i, p in enumerate(d["protos"]):
        if a.proto is not None and i != a.proto:
            continue
        lines.append(f"\n===== proto #{i}  {p['nbytes']}B flags={p['flags']:#x} "
                     f"params={p['numparams']} frame={p['framesize']} bc={p['sizebc']} "
                     f"uv={p['sizeuv']} kgc={len(p['kgc'])} kn={len(p['kn'])}")
        for j, k in enumerate(p["kgc"]):
            if isinstance(k, dict) and "__table__" in k:
                t = k["__table__"]
                lines.append(f"  kgc[{j}] TABLE {len(t)} entries")
                for kk, vv in t.items():
                    lines.append(f"      {kk!r} -> {vv!r}")
            elif isinstance(k, dict):
                lines.append(f"  kgc[{j}] CHILD #{k['__child__'].get('idx')}")
            else:
                lines.append(f"  kgc[{j}] = {k!r}")
        for j, k in enumerate(p["kn"]):
            lines.append(f"  kn[{j}] = {k!r}")
        for line in L.disasm(p):
            lines.append(line)
    out = Path(a.out)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out}  {out.stat().st_size:,} bytes  protos={len(d['protos'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
