"""Write a Lua source file into a fixed-size module record of the script payload.

The game accepts plain Lua source in the `hotfix.lua` record, but not bytecode
compiled on the host. The record length is fixed, so the source is padded with
spaces to `size`. Both ABI copies of the record are written.

    py -3 recon/inject_loader.py local-only/rebuild/script-8.2.0.payload.bin \
        --manifest extract/lua/manifest-820.json \
        -o local-only/rebuild/script-8.2.0-loader.payload.bin

`--manifest` is required: a manifest from another version points at the wrong
offsets and would still print `ok`. Use the manifest for the same payload.
Defaults: `--module hotfix.lua`, `--source mod/flip-all/loader.lua`.

It refuses to run if the source is larger than the record, and it proves that no
byte outside the record spans changed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("payload")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--manifest", required=True,
                    help="record table for THIS payload (8.2.0: extract/lua/manifest-820.json)")
    ap.add_argument("--module", default="hotfix.lua")
    ap.add_argument("--source", default="mod/flip-all/loader.lua")
    a = ap.parse_args(argv)

    man = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    recs = [r for r in man["records"] if r.get("name") == a.module]
    if not recs:
        print(f"no record named {a.module} in {a.manifest}")
        return 1

    src = Path(a.source).read_bytes()
    orig = Path(a.payload).read_bytes()
    outside = [r for r in man["records"]
               if int(r["blob_off"]) + int(r["size"]) > len(orig)]
    end = max((int(r["blob_off"]) + int(r["size"]) for r in man["records"]), default=0)
    if outside or len(orig) - end > 1024:
        print(f"manifest does not match the payload: records end at {end} of "
              f"{len(orig)} bytes. Use the manifest for this payload "
              f"(8.2.0: extract/lua/manifest-820.json).")
        return 1
    data = bytearray(orig)
    spans: list[tuple[int, int]] = []

    for r in recs:
        off, size = int(r["blob_off"]), int(r["size"])
        if len(src) > size:
            print(f"record {r['idx']} at {off}: source {len(src)} > record {size}")
            return 1
        data[off : off + size] = src + b" " * (size - len(src))
        spans.append((off, size))
        print(
            f"record {r['idx']} off={off} size={size} "
            f"wrote={len(src)} pad={size - len(src)}"
        )

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(bytes(data))

    changed = 0
    for i, (b1, b2) in enumerate(zip(orig, data)):
        if b1 != b2:
            changed += 1
            if not any(off <= i < off + size for off, size in spans):
                print(f"UNEXPECTED change at byte {i}")
                return 2

    check = out.read_bytes()
    for off, size in spans:
        if not check[off : off + size].startswith(src):
            print(f"verify failed at {off}")
            return 2

    print(f"ok: {len(spans)} record(s), {changed} bytes changed, all inside them")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
