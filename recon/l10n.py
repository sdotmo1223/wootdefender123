"""Resolve the game's SID string keys to English text.

Two artefacts are needed and both are pure data:

* `extract/en_us.ab` -- the `en_us` AssetBundle (UnityFS, LZ4HC).  Its payload is
  a Unity serialized file whose last object is a TextAsset: `m_Name` = "en_US",
  `m_Script` = a newline-delimited string table (121,217 bytes, 3,480 strings).
* `StringEnums.lua` -- the shipped SID table, `SID_NAME -> line index` (3,480
  entries, indices 1..3480, a strict bijection).

A SID is therefore resolved in one step: `StringEnums[SID_NAME]` -> line.  This is
the exact key `__index` builds for a card, e.g.
`SID_BATTLE_ROUGE_CARD_NAMESID_1` -> 1215 -> "Turret".

Why the TextAsset is located by arithmetic rather than by a parsed header: this
build writes 64-bit header fields (version at +8, metadata size at +16, file size
at +24, data offset at +32) with a `0.0.0` engine string, so a stock
20-byte-header reader mis-parses it.  The object table is not needed to read the
one string table: the blob is the file's last object, and the only 4-byte
length prefix in the file whose `prefix + length` lands on EOF (mod alignment)
is `m_Script`.  The check is self-proving -- a wrong offset cannot land on EOF.

Usage:
  python recon/l10n.py              # self-test + a few cards
  python recon/l10n.py --find TEXT  # which SID holds this text
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cardextract import load  # noqa: E402
from unityfs import read_bundle  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "extract" / "en_us.ab"
MIN_BLOB = 10_000  # the string table; anything smaller is a nested name string


def text_blob(payload: bytes) -> tuple[int, int]:
    """Return (data_offset, length) of the TextAsset m_Script inside `payload`."""
    n = len(payload)
    hits = []
    for off in range(0, n - 4):
        (length,) = struct.unpack_from("<I", payload, off)
        if length < MIN_BLOB:
            continue
        end = off + 4 + length
        if 0 <= n - end < 4 and payload[end:] == b"\0" * (n - end):
            hits.append((off, length))
    if len(hits) != 1:
        raise ValueError(f"expected exactly one m_Script candidate, got {hits[:4]}")
    off, length = hits[0]
    # m_Name must be the aligned string that ends (after 4-byte padding) exactly
    # at the m_Script length prefix `off`.
    for p in range(off - 4, max(off - 68, -1), -4):
        if p < 0:
            break
        (name_len,) = struct.unpack_from("<I", payload, p)
        if not 0 < name_len <= 64:
            continue
        end = p + 4 + name_len
        if ((end + 3) & ~3) == off:
            name = payload[p + 4:end]
            if name.isascii() and all(32 <= b < 127 for b in name):
                return off + 4, length
    raise ValueError(f"no aligned m_Name ends at m_Script offset {off}")


class Strings:
    """SID -> text, resolved from the shipped bundle + StringEnums.lua."""

    def __init__(self, bundle: Path = BUNDLE) -> None:
        payload, meta = read_bundle(bundle)
        off, length = text_blob(payload)
        self.bundle_meta = meta
        self.blob_sha = None
        raw = payload[off:off + length]
        self.text = raw.decode("utf-8")
        self.lines = self.text.split("\n")
        self.sid = _sid_table()
        self._verify()

    def _verify(self) -> None:
        if len(self.lines) != len(self.sid) + 1:
            raise ValueError(f"{len(self.lines)} lines vs {len(self.sid)} SIDs (expected +1)")
        if sorted(self.sid.values()) != list(range(1, len(self.lines))):
            raise ValueError("StringEnums indices are not the bijection 1..N over the text lines")
        if self.lines[0] != "0":
            raise ValueError(f"unexpected leading token {self.lines[0]!r}")

    def get(self, sid_name: str | None) -> str | None:
        if not sid_name:
            return None
        i = self.sid.get(sid_name)
        return None if i is None else self.lines[i]

    def card_name(self, name_sid: int | None) -> str | None:
        return self.get(f"SID_BATTLE_ROUGE_CARD_NAMESID_{name_sid}"
                        if name_sid is not None else None)

    def card_desc(self, desc_sid: int | None) -> str | None:
        return self.get(f"SID_BATTLE_ROUGE_CARD_DESCSID_{desc_sid}"
                        if desc_sid is not None else None)

    def card_short_desc(self, sid: int | None) -> str | None:
        return self.get(f"SID_BATTLE_ROUGE_CARD_SHORTDESCSID_{sid}"
                        if sid is not None else None)

    def buff_text(self, text_sid: int | None) -> str | None:
        return self.get(f"SID_BATTLE_BUFF_TEXTSID_{text_sid}"
                        if text_sid is not None else None)

    def find(self, needle: str) -> list[str]:
        return [k for k, i in self.sid.items() if needle in self.lines[i]]


def _sid_table() -> dict[str, int]:
    """StringEnums.lua is one flat constant table: SID name -> line index."""
    d = load("StringEnums.lua")
    tables = [k["__table__"] for k in d["protos"][0]["kgc"]
              if isinstance(k, dict) and "__table__" in k]
    if len(tables) != 1:
        raise ValueError(f"expected 1 SID table, got {len(tables)}")
    t = tables[0]
    if not all(isinstance(v, int) for v in t.values()):
        raise TypeError("SID table contains non-integer indices")
    return t


def main(argv: list[str]) -> int:
    s = Strings()
    payload, meta = read_bundle(BUNDLE)
    off, length = text_blob(payload)
    print(f"{BUNDLE.name}: {len(payload):,} bytes decompressed, {meta['compression']}")
    print(f"TextAsset m_Script at {off:,} ({length:,} bytes); bundle node {meta['nodes'][0]['path']}")
    print(f"strings: {len(s.lines) - 1:,} | SIDs: {len(s.sid):,} | bijection verified")
    print(f"leading token: {s.lines[0]!r}")

    if "--find" in argv:
        needle = argv[argv.index("--find") + 1]
        for k in s.find(needle)[:40]:
            print(f"  {k} -> {s.lines[s.sid[k]]}")
        return 0

    print()
    for n in (1, 2, 3, 4, 5, 6, 101):
        print(f"  card nameSid {n:3d}: {s.card_name(n)!r}")
    print()
    for b in (1, 2, 11, 15, 19, 20, 23, 24, 35, 39, 57):
        print(f"  buff textSid {b:2d}: {s.buff_text(b)!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
