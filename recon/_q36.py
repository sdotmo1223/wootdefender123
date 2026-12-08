import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
from kbextract import walk, CARD_FIELDS, ROUGE_FIELDS, slot_view

cards, _ = walk("battle_rouge_card.lua")
rouge, _ = walk("battle_rouge.lua")

n = 0
for cid in sorted(rouge):
    r = slot_view(rouge[cid], ROUGE_FIELDS)
    ab = r.get("_attachBuffs")
    if not ab:
        continue
    c = slot_view(cards[cid], CARD_FIELDS)
    print(f"--- card {cid}  type={c.get('_type')} weapon={c.get('_belongWeapon')} sid={c.get('_nameSid')}")
    print("    addProps :", r.get("_addProps"))
    print("    attachBuffs:", json.dumps({str(k): v for k, v in ab.items()}, ensure_ascii=False))
    for f in ("_addEffect", "_addSkill", "_belongSkill", "_triggerOn", "_slot10", "_slot11"):
        if r.get(f) is not None:
            print(f"    {f}: {r.get(f)}")
    n += 1
    if n >= 8:
        break
print("cards with _attachBuffs:", sum(1 for x in rouge.values() if slot_view(x, ROUGE_FIELDS).get("_attachBuffs")))
