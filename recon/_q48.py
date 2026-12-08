import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
from kbextract import walk, CARD_FIELDS, ROUGE_FIELDS, slot_view
from l10n import Strings
from enums import prop_enum

byid = {v: k for k, v in prop_enum().items()}
cards, _ = walk("battle_rouge_card.lua")
rouge, _ = walk("battle_rouge.lua")
s = Strings()

want = {104, 105, 1, 2, 200, 210, 221, 3, 4, 220, 55, 108, 109, 260, 261}
for cid in sorted(cards):
    c = slot_view(cards[cid], CARD_FIELDS)
    r = slot_view(rouge.get(cid, {}), ROUGE_FIELDS)
    props = r.get("_addProps")
    if not isinstance(props, dict):
        continue
    hit = {int(k) for k in props} & want
    if not hit:
        continue
    desc = s.card_desc(c.get("_descSid")) or ""
    named = [(byid[int(k)], v) for k, v in props.items()]
    print(f"card {cid:4d}  props={named}")
    ab = r.get("_attachBuffs")
    if isinstance(ab, dict):
        print(f"          buffs={ {int(k): v for k, v in ab.items()} }")
    print(f"          desc={desc[:160]}")
