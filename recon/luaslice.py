"""Slice individual luac chunks out of a concatenated Lua payload.

The Unity bundle `assets/android/script/script.ab` decodes to a flat payload that
is a concatenation of luac blobs, each preceded/followed by a small module
header. Every blob starts with the luac signature ESC 'Lua'.

This tool:
  * finds every signature,
  * reads the version byte (offset 4) so we know which bytecode dialect we face,
  * recovers the embedded source path (plaintext, length-prefixed in the Proto),
  * writes each chunk to extract/lua/<n>_<basename>.luac
  * prints a table of index / source path / byte range.

Stdlib only.
"""

from __future__ import annotations

import hashlib
import os
import re
import sys

SIG = b"\x1bLua"
PAYLOAD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "extract", "script.payload.bin")
OUTDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "extract", "lua")

PATH_RE = re.compile(rb"/[A-Za-z0-9_./+\-]{8,200}\.lua")
PRINTABLE = set(range(0x20, 0x7F))


def find_paths(buf: bytes, start: int, stop: int) -> list[bytes]:
    """Printable .lua paths inside [start, stop)."""
    out = []
    for m in PATH_RE.finditer(buf, start, stop):
        p = m.group(0)
        # trim anything after the .lua that is not part of a path
        out.append(p)
    return out


def main() -> int:
    buf = open(PAYLOAD, "rb").read()
    print(f"payload {PAYLOAD}: {len(buf)} bytes  sha256={hashlib.sha256(buf).hexdigest()[:16]}")

    starts = [m.start() for m in re.finditer(re.escape(SIG), buf)]
    print(f"signatures: {len(starts)}")

    os.makedirs(OUTDIR, exist_ok=True)
    rows = []
    for i, off in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(buf)
        ver = buf[off + 4]
        fmt = buf[off + 5]
        # Header layout differs by version; the source path lives in the main
        # Proto, within the first few hundred bytes of the chunk.
        paths = find_paths(buf, off, min(off + 4096, end))
        src = paths[0].decode("ascii", "replace") if paths else "<none>"
        rows.append((i, off, end, ver, fmt, src, paths))

    print(f"\n{'#':>3} {'start':>9} {'end':>9} {'len':>9} ver fmt  source")
    for i, off, end, ver, fmt, src, _ in rows:
        print(f"{i:3d} {off:9d} {end:9d} {end - off:9d} {ver:3d} {fmt:3d}  {src}")

    # write chunks, name by source basename
    written = []
    for i, off, end, ver, fmt, src, _ in rows:
        base = os.path.basename(src) if src != "<none>" else f"chunk{i:02d}.lua"
        name = f"{i:02d}_{base}.luac"
        path = os.path.join(OUTDIR, name)
        with open(path, "wb") as f:
            f.write(buf[off:end])
        written.append((name, end - off, src))

    print(f"\nwrote {len(written)} chunks to {OUTDIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
