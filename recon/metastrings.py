"""Grep the game's own identifier table out of global-metadata.dat.

IL2CPP metadata stores every class, method, field, type and string literal as
a length-prefixed UTF-8 blob in one file. It is not a container you can walk
without the header offsets, but the names are contiguous ASCII, so a
"runs of printable bytes" scan recovers them exactly and cheaply.

That is enough to answer the first real question: does this game call its
upgrade system Upgrade / Perk / Card / Boon / Relic / Rune, and what are the
field names on it?

Usage:
  python metastrings.py <global-metadata.dat> [pattern ...]
  python metastrings.py <file>            # summary: top identifiers by frequency
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

# printable ASCII run, 3+ chars. Covers identifiers, namespaces, literals.
RUN = re.compile(rb"[\x20-\x7e]{3,}")

DEFAULT_PATTERNS = [
    "upgrade", "perk", "card", "boon", "relic", "rune", "talent", "skill",
    "offer", "reroll", "roll", "weight", "rarity", "buff", "modifier",
    "reward", "adreward", "admanager", "admob", "rewarded",
]


def strings(path: Path, minlen: int = 3) -> list[str]:
    data = path.read_bytes()
    out = []
    for m in RUN.finditer(data):
        s = m.group().decode("ascii", "ignore")
        if len(s) >= minlen:
            out.append(s)
    return out


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    path = Path(argv[1])
    if not path.exists():
        print(f"not found: {path}")
        return 1

    # verify the file really is IL2CPP metadata before trusting anything
    head = path.read_bytes()[:8]
    magic = int.from_bytes(head[0:4], "little")
    version = int.from_bytes(head[4:8], "little")
    print(f"magic 0x{magic:08X} (expect 0xFAB11BAF)  version {version}")
    if magic != 0xFAB11BAF:
        print("NOT plaintext IL2CPP metadata — encrypted, or wrong file.")
        return 1

    runs = strings(path)
    print(f"recovered {len(runs):,} printable runs, "
          f"{sum(len(r) for r in runs):,} chars\n")

    patterns = [p.lower() for p in argv[2:]] or DEFAULT_PATTERNS

    for pat in patterns:
        hits = [r for r in runs if pat in r.lower()]
        if not hits:
            print(f"[{pat}] 0")
            continue
        uniq = Counter(hits)
        print(f"[{pat}] {len(hits)} hits, {len(uniq)} unique")
        for s, n in uniq.most_common(14):
            print(f"    {n:>4}x  {s[:110]}")
        print()

    # identifier-shaped names, to see the naming convention
    ident = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{4,}$")
    names = Counter(r for r in runs if ident.match(r))
    print("--- most common identifier-shaped tokens ---")
    for s, n in names.most_common(40):
        print(f"    {n:>4}x  {s}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
