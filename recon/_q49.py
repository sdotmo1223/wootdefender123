import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
from kbextract import walk, CARD_FIELDS, ROUGE_FIELDS, slot_view
from l10n import Strings

cards, _ = walk("battle_rouge_card.lua")
rouge, _ = walk("battle_rouge.lua")
s = Strings()
for pid in (104, 105, 1, 2, 210, 200, 55, 108, 109):
    ids = [cid for cid in rouge if isinstance(rouge[cid].get(8), dict)
           and any(int(k) == pid for k in rouge[cid][8])]
    print(f"prop {pid}: {len(ids)} rouge entries, {sum(1 for i in ids if i in cards)} are cards -> ids {ids[:6]}")
    for cid in ids[:3]:
        r = slot_view(rouge[cid], ROUGE_FIELDS)
        c = slot_view(cards.get(cid, {}), CARD_FIELDS)
        print(f"   {cid}: props={ {int(k): v for k, v in r['_addProps'].items()} } "
              f"name={s.card_name(c.get('_nameSid'))!r} type={c.get('_type')}")
        print(f"        desc={ (s.card_desc(c.get('_descSid')) or '')[:150] }")
