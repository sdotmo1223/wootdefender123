"""Enumerate the LuaJIT bytecode archive inside script.payload.bin.

The payload is NOT a concatenation of `luac` 5.x chunks (the `\\x1bLua` strings in
it are ordinary Lua string constants — "LuaUnity", "LuaHelper", ...). It is an
archive of LuaJIT bytecode records:

    u32  name_len            (exact byte count, no NUL)
    u8   name[name_len]      e.g. b"BattleRougePool.lua"
    ...  zero padding to a 4-byte boundary (measured from the record start)
    u32  blob_len
    u8   blob[blob_len]      starts with b"\\x1bLJ\\x02"  (LuaJIT BCDUMP v2)

Record starts are 4-byte aligned. Verified: blob_off + blob_len lands on the next
record (modulo zero padding), and the embedded chunkname inside each blob repeats
the record's own path — two independent sources agreeing on identity.

Usage:  python recon/ljscan.py [--extract NAME ...] [--payload PATH] [--outdir DIR]
"""

from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAYLOAD = os.path.join(ROOT, "extract", "script.payload.bin")
OUTDIR = os.path.join(ROOT, "extract", "lua")

LJ_SIG = b"\x1bLJ"


def u32(b: bytes, off: int) -> int:
    return int.from_bytes(b[off:off + 4], "little")


def read_uleb(b: bytes, off: int) -> tuple[int, int]:
    val = 0
    shift = 0
    while True:
        byte = b[off]
        off += 1
        val |= (byte & 0x7F) << shift
        if byte < 0x80:
            return val, off
        shift += 7


def parse_header(blob: bytes) -> dict:
    """LuaJIT BCDUMP header: ESC 'L' 'J' version flags [chunkname]."""
    if blob[:3] != b"\x1bLJ":
        raise ValueError("not LuaJIT bytecode")
    version = blob[3]
    flags, p = read_uleb(blob, 4)
    name = ""
    if not flags & 0x02:  # BCDUMP_F_STRIP
        n, p = read_uleb(blob, p)
        raw = blob[p:p + n]
        name = raw.split(b"\x00", 1)[0].decode("utf-8", "replace")
        p += n
    return {"version": version, "flags": flags, "chunkname": name, "body_off": p}


def valid_record(b: bytes, p: int) -> int:
    """Return the blob offset if a record starts at p, else 0."""
    if p < 0 or p + 12 > len(b) or p % 4:
        return 0
    n = u32(b, p)
    if not (4 <= n <= 300):
        return 0
    name = b[p + 4:p + 4 + n]
    if any(c < 0x20 or c > 0x7E for c in name):
        return 0
    if not name.lower().endswith(b".lua"):
        return 0
    q = (p + 4 + n + 3) & ~3
    if q + 4 > len(b):
        return 0
    size = u32(b, q)
    if not (0 < size <= len(b) - q - 4):
        return 0
    if b[q + 4:q + 7] != LJ_SIG:
        return 0
    return q + 4


def main(argv: list[str]) -> int:
    payload, outdir = PAYLOAD, OUTDIR
    args = list(argv)
    if "--payload" in args:
        i = args.index("--payload")
        payload = args[i + 1]
        del args[i:i + 2]
    if "--outdir" in args:
        i = args.index("--outdir")
        outdir = args[i + 1]
        del args[i:i + 2]
    buf = open(payload, "rb").read()
    print(f"payload: {len(buf)} bytes")

    lj = [m.start() for m in re.finditer(re.escape(LJ_SIG), buf)]
    print(f"LuaJIT signatures: {len(lj)}")

    records = []
    orphans = 0
    for blob_off in lj:
        # the record header sits in the <= 300 bytes before the blob
        found = 0
        for p in range(blob_off - 8, max(blob_off - 320, 0) - 1, -4):
            if valid_record(buf, p) == blob_off:
                found = p
                break
        if not found:
            orphans += 1
            continue
        n = u32(buf, found)
        name = buf[found + 4:found + 4 + n].decode("ascii")
        q = (found + 4 + n + 3) & ~3
        size = u32(buf, q)
        hdr = parse_header(buf[blob_off:blob_off + size])
        records.append({
            "idx": len(records),
            "name": name,
            "off": found,
            "blob_off": blob_off,
            "size": size,
            **hdr,
        })

    records.sort(key=lambda r: r["blob_off"])
    for i, r in enumerate(records):
        r["idx"] = i

    print(f"records: {len(records)}   orphan blobs (no record header): {orphans}")
    end = max(r["blob_off"] + r["size"] for r in records)
    print(f"last blob ends at {end} / {len(buf)}")
    print(f"prefix before first record: {records[0]['off']} bytes (container preamble)")

    # identity cross-check: record name vs chunkname basename
    mismatch = [r for r in records
                if os.path.basename(r["chunkname"]).split("?")[0] != r["name"]]
    print(f"name/chunkname mismatches: {len(mismatch)}")
    for r in mismatch[:5]:
        print(f"   {r['name']}  vs  {r['chunkname']}")

    dupes = {}
    for r in records:
        dupes.setdefault(r["name"], []).append(r["idx"])
    twice = {k: v for k, v in dupes.items() if len(v) > 1}
    print(f"distinct names: {len(dupes)}   names appearing >1x: {len(twice)}")
    flags = {}
    for r in records:
        flags[r["flags"]] = flags.get(r["flags"], 0) + 1
    print("header flags:", {hex(k): v for k, v in sorted(flags.items())},
          " (0x02=stripped, 0x08=FR2/64-bit frames)")

    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"payload": payload, "records": records}, f, indent=1)

    want = re.compile(r"BattleRouge|BattleSkillConfig|BattleDefine", re.I)
    print("\n--- target modules ---")
    for r in records:
        if want.search(r["name"]):
            print(f"{r['idx']:5d} off={r['blob_off']:9d} size={r['size']:7d} "
                  f"flags={r['flags']:#04x} {r['name']}")
            print(f"      {r['chunkname']}")

    print(f"\nmanifest -> {os.path.join(outdir, 'manifest.json')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
