"""Rebuild a UnityFS bundle with uncompressed blocks. Pure stdlib.

`recon/unityfs.py` only reads. This is its writer, and it is the first step of the
flip-all plan (`docs/flip-all-2026-12-11.md`): prove that a bundle can be taken
apart and put back together before any module is patched.

What it does:

* copies the header (format version, Unity version, revision) and the node table;
* keeps the same block sizes, so the payload splits in the same places;
* writes the block-info blob **uncompressed** (flag bits 0-5 cleared), so no LZ4
  compressor is needed;
* keeps the 0x200 16-byte padding rule, because the loader uses it;
* verifies by reading the new file back and comparing the payload byte for byte.

  py -3 recon/unityfs_write.py extract/script.ab -o local-only/rebuild/script.ab
  py -3 recon/unityfs_write.py extract/script.ab -o out.ab --payload other.bin
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import unityfs as U  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SIG = b"UnityFS\x00"


def align16(n: int) -> int:
    return (n + 15) & ~15


class Bundle:
    """The parts of a bundle that a rebuild must keep."""

    def __init__(self, path: Path) -> None:
        self.data = path.read_bytes()
        if not self.data.startswith(SIG):
            raise ValueError(f"{path} is not a UnityFS bundle")
        off = len(SIG)
        (self.version,) = struct.unpack_from(">I", self.data, off)
        off += 4
        self.unity, off = U.cstr(self.data, off)
        self.revision, off = U.cstr(self.data, off)
        (self.size,) = struct.unpack_from(">q", self.data, off)
        off += 8
        (ci_size,) = struct.unpack_from(">I", self.data, off)
        off += 4
        (self.ui_size,) = struct.unpack_from(">I", self.data, off)
        off += 4
        (self.flags,) = struct.unpack_from(">I", self.data, off)
        off += 4
        self.header_end = off
        if self.flags & 0x3F not in (0, 2, 3):
            raise ValueError(f"block-info compression {self.flags & 0x3F} unsupported")
        if self.flags & 0x80:
            raise ValueError("flags 0x80 (block info after data) is not handled")

        info_start = align16(off) if self.flags & 0x200 else off
        raw_info = self.data[info_start:info_start + ci_size]
        if self.flags & 0x3F in (2, 3):
            info = U.lz4_block_decompress(raw_info, self.ui_size)
        else:
            info = raw_info

        p = 0
        self.hash16 = info[p:p + 16]
        p += 16
        (nblocks,) = struct.unpack_from(">I", info, p)
        p += 4
        self.blocks: list[tuple[int, int, int]] = []
        for _ in range(nblocks):
            usize, csize = struct.unpack_from(">II", info, p)
            p += 8
            if self.version >= 7:
                (bflags,) = struct.unpack_from(">H", info, p)
                p += 2
            else:
                (bflags,) = struct.unpack_from(">B", info, p)
                p += 1
            self.blocks.append((usize, csize, bflags))

        (ncount,) = struct.unpack_from(">I", info, p)
        p += 4
        self.nodes: list[dict] = []
        for _ in range(ncount):
            noff, nsize = struct.unpack_from(">qq", info, p)
            p += 16
            (nflags,) = struct.unpack_from(">I", info, p)
            p += 4
            npath, p = U.cstr(info, p)
            self.nodes.append({"offset": noff, "size": nsize, "flags": nflags,
                               "path": npath})

        self.payload, _ = U.read_bundle(path)


def build(bundle: Bundle, payload: bytes) -> bytes:
    """A new bundle with the same layout, uncompressed blocks, this payload."""
    if len(payload) != len(bundle.payload):
        # A size change is allowed later (a patched module grows), but then the
        # node table must be rebuilt too. Keep it honest for now.
        raise ValueError(f"payload size {len(payload)} != original {len(bundle.payload)}; "
                         "rebuild the node table before changing the size")

    sizes = [b[0] for b in bundle.blocks]
    if sum(sizes) != len(payload):
        raise ValueError(f"block sizes sum to {sum(sizes)}, payload is {len(payload)}")

    # block info: hash, count, blocks (size = compressed size = uncompressed),
    # then the node table, exactly as read.
    info = bytearray(bundle.hash16)
    info += struct.pack(">I", len(sizes))
    for usize in sizes:
        info += struct.pack(">II", usize, usize)      # uncompressed: csize == usize
        info += struct.pack(">H", 0) if bundle.version >= 7 else b"\x00"
    info += struct.pack(">I", len(bundle.nodes))
    for n in bundle.nodes:
        info += struct.pack(">qqI", n["offset"], n["size"], n["flags"])
        info += n["path"].encode("latin1") + b"\x00"

    flags = bundle.flags & ~0x3F              # block info uncompressed
    header = (SIG + struct.pack(">I", bundle.version)
              + bundle.unity.encode("latin1") + b"\x00"
              + bundle.revision.encode("latin1") + b"\x00"
              + struct.pack(">q", 0)          # size, patched below
              + struct.pack(">III", len(info), len(info), flags))
    pos = len(header)
    if flags & 0x200:
        pos = align16(pos)
    data_off = pos + len(info)
    if flags & 0x200:
        data_off = align16(data_off)
    total = data_off + len(payload)

    header = (SIG + struct.pack(">I", bundle.version)
              + bundle.unity.encode("latin1") + b"\x00"
              + bundle.revision.encode("latin1") + b"\x00"
              + struct.pack(">q", total)
              + struct.pack(">III", len(info), len(info), flags))

    out = bytearray(header)
    if flags & 0x200:
        out += b"\x00" * (align16(len(header)) - len(header))
    out += info
    if flags & 0x200:
        out += b"\x00" * (data_off - len(out))
    out += payload
    if len(out) != total:
        raise ValueError(f"built {len(out)} bytes, header says {total}")
    return bytes(out)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("bundle")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--payload", default="",
                    help="payload to write (default: the one inside the bundle)")
    ap.add_argument("--verify", action="store_true", default=True)
    a = ap.parse_args(argv)

    src = Path(a.bundle)
    if not src.is_absolute():
        src = ROOT / src
    out = Path(a.out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)

    b = Bundle(src)
    payload = b.payload
    if a.payload:
        payload = Path(a.payload).read_bytes()
    blob = build(b, payload)
    out.write_bytes(blob)

    back, meta = U.read_bundle(out)
    same = back == payload
    print(f"in    {src.name}: {len(b.data):,} bytes, {len(b.blocks)} blocks, "
          f"block info {b.ui_size:,} raw")
    (out_ci,) = struct.unpack_from(">I", blob, len(SIG) + 4 + len(b.unity) + 1
                                   + len(b.revision) + 1 + 8)
    print(f"out   {out}: {len(blob):,} bytes, block info {out_ci:,} "
          f"(uncompressed), payload {len(payload):,}")
    print(f"read  payload {len(back):,} bytes, {meta['blocks']} nodes "
          f"{[n['path'] for n in meta['nodes']]}")
    print(f"check payload round-trip: {'IDENTICAL' if same else 'DIFFERENT'}")
    if Bundle(out).size != len(blob):
        print("FAIL: header size field does not match the file length")
        return 1
    return 0 if same else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
