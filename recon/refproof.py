"""Prove that every renumbered `_NNN` reference still points at the same constant.

ljparse writes a reference as `('ref', '_324')`: the index is a slot in the
enclosing proto's constant pool (`kgc`), not a row id in `duplicate_define.lua`.
8.2.0 inserts constants, so those indices move. `versiondiff.py` masks `_NNN` to
`_N` so a renumber does not read as a data change, which hides the follow-up
question: is the constant it points at still the same one?

This module answers that question for every changed reference in the card and
rouge tables, by resolving both sides in their own constant pool.

    py -3 recon/refproof.py --new-payload P --new-manifest M
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import ljparse as L  # noqa: E402
import cardextract  # noqa: E402
import kbextract  # noqa: E402


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def load(payload, manifest):
    return open(payload, "rb").read(), json.load(open(manifest))["records"]


def rec_of(recs, name):
    rs = [r for r in recs if r["name"] == name]
    rs.sort(key=lambda r: 0 if r["flags"] & 0x08 else 1)
    return rs[0] if rs else None


def kgc_of(buf, recs, name):
    """The data proto: the one holding the most table constants."""
    r = rec_of(recs, name)
    d = L.parse_dump(buf[r["blob_off"]:r["blob_off"] + r["size"]])
    best = max(d["protos"], key=lambda p: sum(
        1 for k in p["kgc"] if isinstance(k, dict) and "__table__" in k))
    return best["kgc"]


def ref_index(v):
    if isinstance(v, tuple) and len(v) == 2 and v[0] == "ref":
        v = v[1]
    if isinstance(v, str) and len(v) > 1 and v[0] == "_" and v[1:].isdigit():
        return int(v[1:])
    return None


def refs_in(v, out):
    if ref_index(v) is not None:
        out.append(ref_index(v))
        return out
    if isinstance(v, dict):
        for x in v.values():
            refs_in(x, out)
    elif isinstance(v, (list, tuple)):
        for x in v:
            refs_in(x, out)
    return out


def freeze(v, depth=0):
    """Structure with every renumbered ref masked, so only real data counts."""
    if isinstance(v, tuple) and len(v) == 2 and v[0] == "ref":
        return ("ref",) if depth > 2 else ("ref",)
    if isinstance(v, dict):
        return tuple(sorted((str(k), freeze(x, depth + 1)) for k, x in v.items()))
    if isinstance(v, (list, tuple)):
        return tuple(freeze(x, depth + 1) for x in v)
    return v


def main():
    nbuf, nrecs = load(arg("--new-payload"), arg("--new-manifest"))
    obuf, orecs = load(arg("--old-payload", os.path.join(ROOT, "extract", "script.payload.bin")),
                       arg("--old-manifest", os.path.join(ROOT, "extract", "lua", "manifest.json")))

    checked = same = 0
    deltas = {}
    bad = []
    for mod in ("battle_rouge_card.lua", "battle_rouge.lua"):
        og, ng = kgc_of(obuf, orecs, mod), kgc_of(nbuf, nrecs, mod)
        cardextract.BUF, cardextract.RECS = obuf, orecs
        old_cfg, _ = kbextract.walk(mod)
        cardextract.BUF, cardextract.RECS = nbuf, nrecs
        new_cfg, _ = kbextract.walk(mod)
        print(f"{mod}: kgc {len(og)} -> {len(ng)}")
        for cid in sorted(set(old_cfg) & set(new_cfg)):
            for slot in set(old_cfg[cid]) | set(new_cfg[cid]):
                a, b = old_cfg[cid].get(slot), new_cfg[cid].get(slot)
                if a == b:
                    continue
                ra, rb = refs_in(a, []), refs_in(b, [])
                if len(ra) != len(rb):
                    bad.append((mod, cid, slot, "ref count", ra, rb))
                    continue
                for i, j in zip(ra, rb):
                    checked += 1
                    deltas[j - i] = deltas.get(j - i, 0) + 1
                    if not (0 <= i < len(og) and 0 <= j < len(ng)):
                        bad.append((mod, cid, slot, "out of range", i, j))
                    elif freeze(og[i]) == freeze(ng[j]):
                        same += 1
                    else:
                        bad.append((mod, cid, slot, "constant differs", i, j))

    # Where the card rows themselves sit in the pool. If those indices moved too,
    # the pool was rebuilt; if they did not, only the references were renumbered.
    og, ng = kgc_of(obuf, orecs, "battle_rouge_card.lua"), \
        kgc_of(nbuf, nrecs, "battle_rouge_card.lua")

    def id_index(pool):
        out = {}
        for i, k in enumerate(pool):
            if isinstance(k, dict) and "__table__" in k:
                cid = k["__table__"].get(2)
                if isinstance(cid, int):
                    out.setdefault(cid, i)
        return out

    oi, ni = id_index(og), id_index(ng)
    shared = [c for c in oi if c in ni]
    kept = sum(1 for c in shared if oi[c] == ni[c])
    print(f"card rows in the pool: {len(shared)} shared, {kept} still at the same index")

    print(f"refs compared: {checked}")
    print(f"  same constant at the new index: {same}")
    print(f"  different or unresolved:        {len(bad)}")
    print(f"  renumber delta histogram:       {dict(sorted(deltas.items()))}")
    for b in bad[:6]:
        print("  !", b)
    if checked and same == checked and not bad:
        print("VERDICT: every renumbered reference lands on the same constant.")
        return 0
    print("VERDICT: not proven.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
