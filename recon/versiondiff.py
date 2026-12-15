"""Compare two Lua payload versions: modules, card config, ad slots, exchange rows.

    py -3 recon/versiondiff.py --new-payload P --new-manifest M

The old side defaults to the payload committed in `extract/`. The card walker is
`kbextract.walk`, re-pointed at the new buffer by swapping `cardextract.BUF/RECS`,
so there is one parser, not two.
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
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return default


def load(payload, manifest):
    return open(payload, "rb").read(), json.load(open(manifest))["records"]


def rec_of(recs, name):
    rs = [r for r in recs if r["name"] == name]
    rs.sort(key=lambda r: 0 if r["flags"] & 0x08 else 1)
    return rs[0] if rs else None


def parse(buf, rec):
    return L.parse_dump(buf[rec["blob_off"]:rec["blob_off"] + rec["size"]])


def tables_of(d):
    out = []
    for p in d["protos"]:
        for k in p["kgc"]:
            if isinstance(k, dict) and "__table__" in k:
                out.append(k["__table__"])
    return out


def modules_diff(old, new):
    o = {r["name"]: r["size"] for r in old}
    n = {r["name"]: r["size"] for r in new}
    added = sorted(set(n) - set(o))
    gone = sorted(set(o) - set(n))
    changed = sorted(k for k in set(o) & set(n) if o[k] != n[k])
    print("== modules ==")
    print(f"  old {len(o)} distinct, new {len(n)} distinct")
    print(f"  added ({len(added)}): {', '.join(added) if added else '-'}")
    print(f"  removed ({len(gone)}): {', '.join(gone) if gone else '-'}")
    print(f"  byte-changed ({len(changed)}): {', '.join(changed[:20])}"
          + (" …" if len(changed) > 20 else ""))
    return added, gone, changed


def card_cfg(buf, recs, label):
    cardextract.BUF = buf
    cardextract.RECS = recs
    cfg, st = kbextract.walk("battle_rouge_card.lua")
    print(f"== cards {label} ==  entries={len(cfg)} TDUP={st['TDUP']} slots={st['slots']}")
    return cfg


def slot_view(e):
    return {k: v for k, v in e.items() if v is not None}


def cards_diff(old_cfg, new_cfg):
    oi, ni = set(old_cfg), set(new_cfg)
    print(f"  ids added: {sorted(ni - oi)}")
    print(f"  ids removed: {sorted(oi - ni)}")
    diff = 0
    for i in sorted(oi & ni):
        a, b = slot_view(old_cfg[i]), slot_view(new_cfg[i])
        if a != b:
            diff += 1
            if diff <= 12:
                keys = sorted(set(a) | set(b), key=str)
                dd = {k: (a.get(k), b.get(k)) for k in keys if a.get(k) != b.get(k)}
                print(f"  card {i} changed: {dd}")
    print(f"  cards with any changed slot: {diff}")
    by_key = {}
    for label, cfg in (("old", old_cfg), ("new", new_cfg)):
        tot = {}
        for e in cfg.values():
            for k in slot_view(e):
                tot[k] = tot.get(k, 0) + 1
        by_key[label] = tot
    print("  slot population old -> new:")
    for k in sorted(set(by_key["old"]) | set(by_key["new"]), key=str):
        print(f"    {k}: {by_key['old'].get(k, 0)} -> {by_key['new'].get(k, 0)}")


def find_table(d, pred, what):
    hits = [t for t in tables_of(d) if pred(t)]
    print(f"  {what}: {len(hits)} candidate(s)"
          + "".join(f" size={len(t)}" for t in hits[:4]))
    return hits[0] if hits else None


def data_tables(buf, recs, label):
    d = parse(buf, rec_of(recs, "Data.lua"))
    print(f"== Data.lua {label} ==  protos={len(d['protos'])} tables={len(tables_of(d))}")
    adtype = find_table(
        d, lambda t: all(isinstance(k, str) for k in t) and 25 <= len(t) <= 31
        and all(isinstance(v, int) for v in t.values()), "AdType-ish")
    exch = find_table(
        d, lambda t: all(isinstance(k, str) for k in t) and 30 <= len(t) <= 40
        and all(isinstance(v, int) for v in t.values()), "ExchangeId-ish")
    if adtype:
        print("    AdType:", json.dumps(adtype, sort_keys=True))
    if exch:
        print("    ExchangeId:", json.dumps(exch, sort_keys=True))
    return adtype, exch


def exchange_rows(buf, recs, label):
    r = rec_of(recs, "exchange.lua")
    if not r:
        print(f"== exchange.lua {label}: MISSING")
        return None
    d = parse(buf, r)
    rows = []
    for t in tables_of(d):
        ks = list(t)
        if all(isinstance(k, int) for k in ks) and len(ks) >= 8:
            rows.append(tuple(t[k] for k in sorted(ks)))
    rows.sort(key=lambda x: tuple(-1 if v is None else v for v in x))
    print(f"== exchange.lua {label} ==  rows={len(rows)}")
    return rows


def dump_module(buf, recs, name):
    r = rec_of(recs, name)
    if not r:
        print(f"{name}: MISSING")
        return
    d = parse(buf, r)
    print(f"== {name} ==  bytes={r['size']} protos={len(d['protos'])}")
    strings = sorted({k for p in d['protos'] for k in p['kgc'] if isinstance(k, str)})
    print("strings:", ", ".join(strings))
    for t in tables_of(d):
        if len(t) >= 2:
            print("  table", len(t), json.dumps(t, sort_keys=True, default=str)[:600])


def _norm(v):
    if isinstance(v, str) and len(v) > 1 and v[0] == "_" and v[1:].isdigit():
        return "_N"
    return v


def _freeze(v):
    if isinstance(v, dict):
        return tuple(sorted((str(k), _freeze(x)) for k, x in v.items()))
    if isinstance(v, list):
        return tuple(_freeze(x) for x in v)
    return _norm(v)


def _tbl_key(t):
    return _freeze(t)


def cmp_module(obuf, orecs, nbuf, nrecs, name):
    ro, rn = rec_of(orecs, name), rec_of(nrecs, name)
    if not ro or not rn:
        print(f"== {name}: {'only in 8.2.0' if rn else 'only in 8.1.1'}")
        return
    do, dn = parse(obuf, ro), parse(nbuf, rn)
    so = {k for p in do["protos"] for k in p["kgc"] if isinstance(k, str)}
    sn = {k for p in dn["protos"] for k in p["kgc"] if isinstance(k, str)}
    to = sorted(map(_tbl_key, tables_of(do)), key=repr)
    tn = sorted(map(_tbl_key, tables_of(dn)), key=repr)
    added = [t for t in tn if t not in to]
    gone = [t for t in to if t not in tn]
    said = sorted(x for x in so - sn if not (x.startswith("_") and x[1:].isdigit()))
    snew = sorted(x for x in sn - so if not (x.startswith("_") and x[1:].isdigit()))
    print(f"== {name} ==  bytes {ro['size']} -> {rn['size']}  tables {len(to)} -> {len(tn)}"
          f"  added {len(added)}  removed {len(gone)}")
    if said:
        print("   strings gone:", said)
    if snew:
        print("   strings new :", snew)
    for t in added[:6]:
        print("   + table:", t)
    for t in gone[:6]:
        print("   - table:", t)


def main():
    if "--cmp" in sys.argv:
        name = arg("--cmp")
        nbuf, nrecs = load(arg("--new-payload"), arg("--new-manifest"))
        obuf, orecs = load(arg("--old-payload", os.path.join(ROOT, "extract", "script.payload.bin")),
                           arg("--old-manifest", os.path.join(ROOT, "extract", "lua", "manifest.json")))
        cmp_module(obuf, orecs, nbuf, nrecs, name)
        return 0

    if "--dump" in sys.argv:
        new_payload = arg("--new-payload")
        new_manifest = arg("--new-manifest")
        nbuf, nrecs = load(new_payload, new_manifest)
        dump_module(nbuf, nrecs, arg("--dump"))
        return 0

    old_payload = arg("--old-payload", os.path.join(ROOT, "extract", "script.payload.bin"))
    old_manifest = arg("--old-manifest", os.path.join(ROOT, "extract", "lua", "manifest.json"))
    new_payload = arg("--new-payload")
    new_manifest = arg("--new-manifest")
    if not new_payload or not new_manifest:
        print("need --new-payload and --new-manifest")
        return 2

    obuf, orecs = load(old_payload, old_manifest)
    nbuf, nrecs = load(new_payload, new_manifest)
    print(f"old payload {len(obuf):,}  new payload {len(nbuf):,}")
    modules_diff(orecs, nrecs)

    oc = card_cfg(obuf, orecs, "8.1.1")
    nc = card_cfg(nbuf, nrecs, "8.2.0")
    cards_diff(oc, nc)

    oa, oe = data_tables(obuf, orecs, "8.1.1")
    na, ne = data_tables(nbuf, nrecs, "8.2.0")
    if oa and na:
        print("== AdType diff ==")
        for k in sorted(set(oa) | set(na)):
            if oa.get(k) != na.get(k):
                print(f"  {k}: {oa.get(k)} -> {na.get(k)}")
        print(f"  same key set: {set(oa) == set(na)}")
    if oe and ne:
        print("== ExchangeId diff ==")
        for k in sorted(set(oe) | set(ne)):
            if oe.get(k) != ne.get(k):
                print(f"  {k}: {oe.get(k)} -> {ne.get(k)}")

    orows = exchange_rows(obuf, orecs, "8.1.1")
    nrows = exchange_rows(nbuf, nrecs, "8.2.0")
    if orows is not None and nrows is not None:
        so, sn = set(orows), set(nrows)
        print(f"  rows only in 8.1.1: {len(so - sn)}   only in 8.2.0: {len(sn - so)}")
        for r in sorted(so - sn)[:8]:
            print("   -", r)
        for r in sorted(sn - so)[:8]:
            print("   +", r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
