"""Pair each card's English description with the props it carries.

For a card whose _addProps has exactly one entry, the description says what that
property does.  Grouping those by property id is how a human decides the stat
map -- and it is a direct check on the enum table: the desc's {0} substitutes
into the same sentence pattern the prop name implies.
"""
import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
from kbextract import walk, CARD_FIELDS, ROUGE_FIELDS, slot_view
from l10n import Strings
from enums import prop_enum

enum = prop_enum()
byid = {v: k for k, v in enum.items()}
cards, _ = walk("battle_rouge_card.lua")
rouge, _ = walk("battle_rouge.lua")
s = Strings()

solo = {}
withdesc = 0
for cid in sorted(cards):
    c = slot_view(cards[cid], CARD_FIELDS)
    r = slot_view(rouge.get(cid, {}), ROUGE_FIELDS)
    props = r.get("_addProps")
    desc = s.card_desc(c.get("_descSid"))
    if desc:
        withdesc += 1
    if isinstance(props, dict) and len(props) == 1 and desc:
        pid, val = next(iter(props.items()))
        solo.setdefault(int(pid), []).append((cid, val, desc))

print(f"cards: {len(cards)}  with desc text: {withdesc}")
print(f"props appearing alone on a described card: {len(solo)}\n")
for pid in sorted(solo):
    name = byid.get(pid, f"<{pid}>")
    print(f"=== {pid} {name}   ({len(solo[pid])} solo cards)")
    for cid, val, desc in solo[pid][:6]:
        print(f"    card {cid:4d} val={val!r:>8}  {desc[:100]}")
