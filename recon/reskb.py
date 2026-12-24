"""Decode every grantable currency / resource item into kb/resources.json.

Desk decode from the 8.2.0 payload (no phone):

  item.lua           proto #4, rows keyed by item id. Printed slot -> field:
                      2 _id, 3 _checkVal (game balance cap), 5 _nameSid,
                      6 _bagtype (nil = not in the bag), 7 _descSid, 9 _type
                      (D.ItemType; 1 = Currency, 12 = WeaponShard), 10 _quality
  Data.ResType       keys ("coin", "diamond", ...) -> item id. Read from the ResType
                     constant table in extract/Data.dump.txt.
  en_us strings      item name SID_ITEM_NAMESID_<nameSid>, text SID_ITEM_DESCSID_<descSid>
                     (recon/l10n.py). Several items share one name (the four shaper
                     qualities per family: Turret Shaper Q4..Q7), so the quality is kept.

Included: every ResType item whose live item row has _type 1 (Currency), plus
research_item 11001 (Turret Amplifier, _type 12 WeaponShard: PlayerAsset routes it
to the plain _props table like a currency). Excluded: exp 10004 (no _props entry:
PlayerAsset:increaseAssetNumInner sends it to PlayerProfile:increaseExp, so it is
not a bag count this UI can check) and weekly_lottery_ticket 10040 (no _type; its
increase path is a no-op).

Groups follow the game's bag tabs (BagPanel: Basic = _bagtype 1xx, Event = 2xx,
Skin = 3xx; the shapers 320..323 sit in the Skin bag). Items with no bag tab:
coin/diamond/energy are the "currencies" group; the other points and tickets are
"points". The icon field names the PNG in mod/flip-all/card_ui/game_art/ extracted
from the 8.2.0 tpatlas item bundle (sprite item_<id>), or null when it is absent.

Usage:
  python recon/reskb.py          print a summary
  python recon/reskb.py --emit   write kb/resources.json
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import kbextract as K  # noqa: E402
import l10n  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA_DUMP = ROOT / "extract" / "Data.dump.txt"
OUT_FILE = ROOT / "kb" / "resources.json"
ART_DIR = ROOT / "mod" / "flip-all" / "card_ui" / "game_art"

# item.lua row slots (proto #4)
F_ID, F_CHECK, F_NAME, F_BAG, F_DESC, F_TYPE, F_QUALITY = 2, 3, 5, 6, 7, 9, 10
ITEM_TYPE_CURRENCY = 1
EXTRA_IDS = {11001}          # research_item (Turret Amplifier): plain _props item
EXCLUDED_IDS = {10004}       # exp: PlayerProfile:increaseExp, not a _props count
MAX_QTY = 9999999            # UI/order ceiling for items without a game cap

GROUPS = [
    {"id": "currencies", "name": "Currencies",
     "note": "The main currencies: Gold, Diamond and Stamina."},
    {"id": "points", "name": "Points & extras",
     "note": "Points, wafers, dice and tickets that are not in the bag."},
    {"id": "basic", "name": "Basic bag",
     "note": "Keys, materials and tickets from the Basic bag tab."},
    {"id": "event", "name": "Event bag",
     "note": "Event tokens, keys and badges from the Event bag tab."},
    {"id": "shapers", "name": "Shapers (Skin bag)",
     "note": "Star-up shapers for Turrets, Guardians, Cores and Shields."},
]
CORE_CURRENCIES = {10001, 10002, 10003}


def read_retype() -> dict[str, int]:
    """Return ResType key -> item id from the Data.dump.txt constant tables."""
    lines = DATA_DUMP.read_text(encoding="utf-8", errors="ignore").splitlines()
    blocks = []
    i = 0
    while i < len(lines):
        m = re.match(r"^\s+kgc\[\d+\] TABLE (\d+) entries\s*$", lines[i])
        if not m:
            i += 1
            continue
        n = int(m.group(1))
        out: dict[str, int] = {}
        j = i + 1
        while j < len(lines):
            mm = re.match(r"^\s+'([A-Za-z0-9_]+)' -> (\d+)\s*$", lines[j])
            if not mm:
                break
            out[mm.group(1)] = int(mm.group(2))
            j += 1
        if len(out) == n and n >= 20:
            blocks.append(out)
        i = j + 1 if j > i + 1 else i + 1
    hits = [b for b in blocks if b.get("coin") == 10001 and b.get("diamond") == 10002]
    if len(hits) != 1:
        raise ValueError(f"expected one ResType table in {DATA_DUMP}, got {len(hits)}")
    return hits[0]


def clean_text(s: str | None) -> str:
    if not isinstance(s, str):
        return ""
    return re.sub(r"\s+", " ", s).strip()


def group_of(rid: int, bag) -> str:
    if rid in CORE_CURRENCIES:
        return "currencies"
    if bag is None:
        return "points"
    tab = int(bag) // 100
    if tab == 1:
        return "basic"
    if tab == 2:
        return "event"
    if tab == 3:
        return "shapers"
    raise ValueError(f"item {rid}: unexpected _bagtype {bag!r}")


def build() -> dict:
    item_cfg, _ = K.walk("item.lua")
    retype = read_retype()
    strings = l10n.Strings()
    items = []
    for key, rid in sorted(retype.items(), key=lambda kv: (kv[1], kv[0])):
        if rid in EXCLUDED_IDS:
            continue
        row = item_cfg.get(rid)
        if not isinstance(row, dict):
            continue
        typ = row.get(F_TYPE)
        if typ != ITEM_TYPE_CURRENCY and rid not in EXTRA_IDS:
            continue
        name_sid, desc_sid = row.get(F_NAME), row.get(F_DESC)
        name = clean_text(strings.get(f"SID_ITEM_NAMESID_{name_sid}")) if name_sid else ""
        desc = clean_text(strings.get(f"SID_ITEM_DESCSID_{desc_sid}")) if desc_sid else ""
        if not name:
            raise ValueError(f"item {rid} ({key}): no name for SID {name_sid}")
        bag = row.get(F_BAG)
        if bag is not None and (not isinstance(bag, int) or isinstance(bag, bool)):
            raise ValueError(f"item {rid} ({key}): bad _bagtype {bag!r}")
        cap = row.get(F_CHECK)
        if isinstance(cap, bool) or not isinstance(cap, int) or cap <= 0:
            cap = None
        q = row.get(F_QUALITY)
        if isinstance(q, bool) or not isinstance(q, int) or not (1 <= q <= 7):
            q = 1
        icon = f"res_{rid}.png"
        if not (ART_DIR / icon).is_file():
            icon = None
        items.append({
            "id": rid, "key": key, "name": name, "desc": desc, "q": q,
            "group": group_of(rid, bag), "bag": bag, "cap": cap, "type": typ,
            "icon": icon,
        })
    # every item has a unique id; every group is used by at least one item
    ids = [it["id"] for it in items]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate item id in resources")
    used = {it["group"] for it in items}
    groups = [g for g in GROUPS if g["id"] in used]
    if used != {g["id"] for g in groups}:
        raise ValueError(f"items use unknown groups: {used - {g['id'] for g in groups}}")
    return {"source": "Rogue Defender 8.2.0 item.lua + Data.ResType + en_us strings",
            "max_qty": MAX_QTY, "groups": groups, "items": items}


def main() -> int:
    data = build()
    items = data["items"]
    print(f"resources: {len(items)} items in {len(data['groups'])} groups")
    for grp in data["groups"]:
        rows = [it for it in items if it["group"] == grp["id"]]
        print(f"  {grp['id']:10s} {len(rows):2d}  {grp['name']}")
    icons = sum(1 for it in items if it["icon"])
    capped = sum(1 for it in items if it["cap"])
    print(f"  icons: {icons}/{len(items)}  caps: {capped}  no cap: {len(items) - capped}")
    if "--emit" in sys.argv:
        OUT_FILE.write_text(
            json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n",
            encoding="utf-8")
        print("wrote %s (%d bytes)" % (OUT_FILE, OUT_FILE.stat().st_size))
    return 0


if __name__ == "__main__":
    sys.exit(main())
