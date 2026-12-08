"""Extract the payload of a UnityFS AssetBundle. Pure stdlib.

UnityFS block compression is plain LZ4 block format (LZ4HC is only a
compression *mode* — the decoder is identical), so no lz4 package is needed.
That matters here: the disk is tight and this replaces a ~100 MB AssetRipper
download for the "just read the text" job.

Usage:
  python unityfs.py <bundle.ab> [-o out.bin] [--list]
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

COMPRESSION = {0: "none", 1: "LZMA", 2: "LZ4", 3: "LZ4HC"}


def lz4_block_decompress(src: bytes, expected: int = 0) -> bytes:
    """Decode one LZ4 block (raw, no size prefix, no frame)."""
    dst = bytearray()
    i, n = 0, len(src)
    while i < n:
        token = src[i]
        i += 1
        lit = token >> 4
        if lit == 15:
            while True:
                b = src[i]
                i += 1
                lit += b
                if b != 255:
                    break
        if lit:
            dst += src[i:i + lit]
            i += lit
        if i >= n:
            break
        offset = src[i] | (src[i + 1] << 8)
        i += 2
        if offset == 0 or offset > len(dst):
            raise ValueError(f"corrupt LZ4 offset {offset} at {i}")
        mlen = token & 0x0F
        if mlen == 15:
            while True:
                b = src[i]
                i += 1
                mlen += b
                if b != 255:
                    break
        mlen += 4
        start = len(dst) - offset
        for k in range(mlen):
            dst.append(dst[start + k])
    if expected and len(dst) != expected:
        raise ValueError(f"size mismatch: got {len(dst)}, expected {expected}")
    return bytes(dst)


def cstr(data: bytes, off: int) -> tuple[str, int]:
    end = data.index(b"\0", off)
    return data[off:end].decode("latin1", "replace"), end + 1


def read_bundle(path: Path) -> tuple[bytes, dict]:
    data = path.read_bytes()
    if not data.startswith(b"UnityFS"):
        raise ValueError("not a UnityFS bundle")
    off = 8
    (ver,) = struct.unpack_from(">I", data, off)
    off += 4
    unity_ver, off = cstr(data, off)
    revision, off = cstr(data, off)
    (size,) = struct.unpack_from(">q", data, off)
    off += 8
    (ci_size,) = struct.unpack_from(">I", data, off)
    off += 4
    (ui_size,) = struct.unpack_from(">I", data, off)
    off += 4
    (flags,) = struct.unpack_from(">I", data, off)
    off += 4
    comp = flags & 0x3F

    # UnityFS flag 0x200: the block-info blob is padded to a 16-byte boundary.
    if flags & 0x200:
        off = (off + 15) & ~15

    info = data[off:off + ci_size]
    if comp == 2 or comp == 3:
        info = lz4_block_decompress(info, ui_size)
    elif comp != 0:
        raise ValueError(f"blocksInfo compression {COMPRESSION.get(comp)} unsupported")

    p = 0
    hash16 = info[p:p + 16]
    p += 16
    (nblocks,) = struct.unpack_from(">I", info, p)
    p += 4
    blocks = []
    for _ in range(nblocks):
        usize, csize = struct.unpack_from(">II", info, p)
        p += 8
        bflags, = struct.unpack_from(">H", info, p) if ver >= 7 else struct.unpack_from(">B", info, p)
        p += 2 if ver >= 7 else 1
        blocks.append((usize, csize, bflags))

    nodes = []
    if p + 4 <= len(info):
        (ncount,) = struct.unpack_from(">I", info, p)
        p += 4
        for _ in range(ncount):
            noff, nsize = struct.unpack_from(">qq", info, p)
            p += 16
            (nflags,) = struct.unpack_from(">I", info, p)
            p += 4
            npath, p = cstr(info, p)
            nodes.append({"offset": noff, "size": nsize, "path": npath})

    payload_off = off + ci_size
    # Same padding flag aligns the block data itself (verified: payload_off +
    # sum(csize) then equals the file length exactly).
    if flags & 0x200:
        payload_off = (payload_off + 15) & ~15

    total_csize = sum(b[1] for b in blocks)
    if payload_off + total_csize != len(data):
        print(
            f"warning: payload {payload_off} + {total_csize} = "
            f"{payload_off + total_csize} but file is {len(data)}",
            file=sys.stderr,
        )

    out = bytearray()
    for usize, csize, bflags in blocks:
        chunk = data[payload_off:payload_off + csize]
        payload_off += csize
        bcomp = bflags & 0x3F
        if bcomp in (2, 3):
            out += lz4_block_decompress(chunk, usize)
        elif bcomp == 0:
            out += chunk
        else:
            raise ValueError(f"block compression {COMPRESSION.get(bcomp)} unsupported")

    meta = {
        "bundle_version": ver,
        "unity": unity_ver,
        "compression": COMPRESSION.get(comp, comp),
        "blocks": len(blocks),
        "nodes": nodes,
        "hash": hash16.hex(),
    }
    return bytes(out), meta


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    path = Path(argv[1])
    out_path = None
    if "-o" in argv:
        out_path = Path(argv[argv.index("-o") + 1])

    payload, meta = read_bundle(path)
    print(f"{path.name}: {len(payload):,} bytes decompressed, "
          f"{meta['blocks']} blocks, {meta['compression']}")
    for node in meta["nodes"]:
        print(f"  node {node['size']:>10,}  {node['path']}")
    if out_path:
        out_path.write_bytes(payload)
        print(f"wrote {out_path} ({len(payload):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
