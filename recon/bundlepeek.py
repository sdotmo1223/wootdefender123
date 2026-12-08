"""Peek inside a Unity AssetBundle without AssetStudio.

Answers three questions before you install anything heavy:
  1. is it a UnityFS bundle, and is it compressed?
  2. are the payload strings plaintext (readable now) or compressed (need a tool)?
  3. if it's a Lua/tolua bundle, is the Lua source or luac bytecode?

Usage:
  python bundlepeek.py <file.ab> [--lua] [--grep WORD ...]
"""

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

COMPRESSION = {0: "none", 1: "LZMA", 2: "LZ4", 3: "LZ4HC"}

LUA_MARKERS = {
    b"function ": "function",
    b"local ": "local",
    b"require": "require",
    b"return ": "return",
    b"\x1bLua": "luac bytecode header (0x1b Lua)",
    b"Upgrade": "Upgrade",
    b"upgrade": "upgrade",
    b"rarity": "rarity",
    b"weight": "weight",
    b"Rarity": "Rarity",
}


def header(path: Path) -> dict:
    data = path.read_bytes()
    info: dict = {"size_mb": round(len(data) / 1e6, 2)}
    if not data.startswith(b"UnityFS"):
        info["format"] = data[:8].decode("latin1", "replace")
        return info
    info["format"] = "UnityFS"
    off = 8
    (ver,) = struct.unpack_from(">I", data, off)
    off += 4
    # version >= 7 has two null-terminated strings
    def cstr(o: int) -> tuple[str, int]:
        end = data.index(b"\0", o)
        return data[o:end].decode("latin1", "replace"), end + 1

    unity_ver, off = cstr(off)
    revision, off = cstr(off)
    (size,) = struct.unpack_from(">q", data, off)
    off += 8
    (ci_size,) = struct.unpack_from(">I", data, off)
    off += 4
    (ui_size,) = struct.unpack_from(">I", data, off)
    off += 4
    (flags,) = struct.unpack_from(">I", data, off)
    off += 4
    info.update(
        bundle_version=ver,
        unity_version=unity_ver,
        unity_revision=revision,
        declared_size=size,
        blocks_info_compressed=ci_size,
        blocks_info_uncompressed=ui_size,
        compression=COMPRESSION.get(flags & 0x3F, f"unknown({flags & 0x3F})"),
        header_bytes=off,
    )
    # where the payload starts: after the block info blob
    info["payload_offset"] = off + ci_size
    return info


def scan(data: bytes, needles: dict[bytes, str]) -> list[tuple[str, int]]:
    out = []
    for needle, label in needles.items():
        n = data.count(needle)
        if n:
            out.append((label, n))
    return sorted(out, key=lambda t: -t[1])


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    path = Path(argv[1])
    if not path.exists():
        print(f"not found: {path}")
        return 1

    data = path.read_bytes()
    h = header(path)
    print(f"file      {path.name}  ({h['size_mb']} MB)")
    for k, v in h.items():
        if k != "size_mb":
            print(f"{k:<24} {v}")

    print("\n-- lua / upgrade markers in raw bytes --")
    hits = scan(data, LUA_MARKERS)
    if not hits:
        print("   none — payload is compressed, needs extraction")
    for label, n in hits:
        print(f"   {n:>7,}  {label}")

    # if uncompressed, show a sample of the payload as text
    if h.get("compression") == "none" and "payload_offset" in h:
        payload = data[h["payload_offset"]:]
        runs = re.findall(rb"[\x20-\x7e\n\r\t]{24,}", payload)
        print(f"\n-- payload text runs: {len(runs)} --")
        for r in runs[:25]:
            print("   " + r.decode("ascii", "replace")[:150].replace("\n", "\\n"))

    grep = [a for a in argv[2:] if a != "--lua"]
    if grep:
        print("\n-- context for requested words --")
        for word in grep:
            needle = word.encode()
            for m in list(re.finditer(re.escape(needle), data))[:6]:
                s = max(0, m.start() - 60)
                ctx = data[s:m.start() + 90].decode("latin1", "replace")
                print(f"   [{word}] ...{ctx}...")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
