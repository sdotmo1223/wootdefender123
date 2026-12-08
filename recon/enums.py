"""Extract the game's own enum tables from `_enums.lua` (and the buff field map).

Why this exists
---------------
`battle_rouge.lua` stores a card's stat effects as a map of **numeric property
ids** -> deltas (`_addProps`) and a map of **buff ids** -> params
(`_attachBuffs`).  Until the ids are named, `ops` cannot be filled and every card
scores 0.  The names are not in the config modules; they are in `_enums.lua`,
which ships the five enum tables the battle code indexes by:

    WeaponEnum, BattleTriggerEnum, BattleBuffTypeEnum, BattlePropEnum, BattleBuffEnum

`BattlePropEnum` is the property registry (163 names -> ids) and covers every
one of the 53 ids that 264 cards actually use.  `battle_buff.lua`'s field map
(the hashed `k...` keys) is extracted here too so the buff rows can be named.

Output: kb/enums.json  (generated -- never hand-edit)

Usage:  python recon/enums.py [--check]
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cardextract import load  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAYLOAD = ROOT / "extract" / "script.payload.bin"
OUT = ROOT / "kb" / "enums.json"

# The same field-name cipher the config modules use: h = (h*131 + byte) % P.
BASE, MOD = 131, 16777213


def enc(name: str) -> str:
    h = 0
    for ch in name:
        h = (h * BASE + (ord(ch) & 0xFF)) % MOD
    return f"k{h}"


def enum_tables(module: str) -> list[tuple[str, dict]]:
    """Walk one module's constant pool; each string constant immediately before
    a table constant names that table (the builder emits Name, Table, Name,
    Table...).  This is a positional pairing, not a guess: the pool is flat and
    the builder binds them in that order."""
    d = load(module)
    pairs: list[tuple[str, dict]] = []
    for p in d["protos"]:
        name = None
        for k in p["kgc"]:
            if isinstance(k, str):
                name = k
            elif isinstance(k, dict) and "__table__" in k and name:
                pairs.append((name, k["__table__"]))
                name = None
    return pairs


def prop_enum() -> dict[str, int]:
    for name, table in enum_tables("_enums.lua"):
        if name == "BattlePropEnum":
            return table
    raise KeyError("BattlePropEnum not found in _enums.lua")


def buff_field_map() -> dict[int, str]:
    """battle_buff.lua's slot map: hashed key -> slot number, with the hash
    cracked against the game's own identifier vocabulary."""
    d = load("battle_buff.lua")
    fieldmap = None
    for p in d["protos"]:
        for k in p["kgc"]:
            if not (isinstance(k, dict) and "__table__" in k):
                continue
            t = k["__table__"]
            if not t or not all(isinstance(kk, str) and kk.startswith("k") for kk in t):
                continue
            vals = list(t.values())
            if all(isinstance(v, int) for v in vals) and sorted(vals) == list(range(1, len(vals) + 1)):
                fieldmap = t
                break
        if fieldmap:
            break
    if fieldmap is None:
        raise KeyError("battle_buff.lua field map not found")

    vocab = set()
    for m in json.load(open(ROOT / "extract" / "lua" / "index.json", encoding="utf-8")).values():
        vocab.update(m.get("strings", []))
    plain = {enc(s): s for s in vocab}
    return {fieldmap[k]: plain.get(k, f"<uncracked {k}>") for k in fieldmap}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def build() -> dict:
    enums = {name: table for name, table in enum_tables("_enums.lua")}
    props = enums["BattlePropEnum"]
    if len(props) != len(set(props.values())):
        raise ValueError("BattlePropEnum ids are not unique")
    return {
        "source": "script.payload.bin:_enums.lua proto#0",
        "payload_sha256": sha256(PAYLOAD),
        "enums": enums,
        "prop_by_id": {str(v): k for k, v in sorted(props.items(), key=lambda kv: kv[1])},
        "buff_fields": {str(k): v for k, v in sorted(buff_field_map().items())},
    }


def check(kb: dict | None = None) -> int:
    """Verify the enum coverage against the ids the 264 cards actually use."""
    from kbextract import walk

    kb = kb or json.loads(OUT.read_text(encoding="utf-8"))
    props = kb["enums"]["BattlePropEnum"]
    buffs = kb["enums"]["BattleBuffEnum"]
    buff_fields = kb["buff_fields"]

    rouge, _ = walk("battle_rouge.lua")
    used_props: set[int] = set()
    used_buffs: set[int] = set()
    for e in rouge.values():
        ap = e.get(8)
        if isinstance(ap, dict):
            used_props.update(int(k) for k in ap)
        ab = e.get(7)
        if isinstance(ab, dict):
            used_buffs.update(int(k) for k in ab)

    # buff ids may live in battle_buff.lua instead of BattleBuffEnum
    from kbextract import walk as walk2  # noqa: PLC0415
    buff_cfg, _ = walk2("battle_buff.lua")
    buff_ids = {int(k) for k in buff_cfg}

    miss_p = sorted(used_props - {int(v) for v in props.values()})
    miss_b = sorted(used_buffs - ({int(v) for v in buffs.values()} | buff_ids))
    print(f"BattlePropEnum: {len(props)} names, {len(set(props.values()))} ids")
    print(f"  card _addProps uses {len(used_props)} ids -> unmapped {miss_p or 'none'}")
    print(f"BattleBuffEnum: {len(buffs)} named buffs; battle_buff.lua has {len(buff_ids)} entries")
    print(f"  card _attachBuffs uses {len(used_buffs)} ids -> unmapped {miss_b or 'none'}")
    print(f"buff field map: {len(buff_fields)} slots "
          f"({sum(1 for v in buff_fields.values() if v.startswith('<'))} uncracked)")
    if miss_p or miss_b:
        print("FAIL: ids used by cards are not named by the shipped enums")
        return 1
    print("OK: every prop id and every buff id a card uses is named")
    return 0


def main(argv: list[str]) -> int:
    if "--check" in argv:
        return check()
    kb = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(kb, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size:,} bytes)")
    for name, table in kb["enums"].items():
        print(f"  {name:22s} {len(table):3d} entries")
    return check(kb)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
