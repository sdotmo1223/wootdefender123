import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
from kbextract import walk, CARD_FIELDS, ROUGE_FIELDS, slot_view

cards, _ = walk("battle_rouge_card.lua")
rouge, _ = walk("battle_rouge.lua")
print("card 1 card:", slot_view(cards[1], CARD_FIELDS))
print("card 1 rouge:", slot_view(rouge[1], ROUGE_FIELDS))
print()
for cid in (2, 3, 10, 50):
    print(cid, "card:", slot_view(cards[cid], CARD_FIELDS))
    print(cid, "rouge:", slot_view(rouge[cid], ROUGE_FIELDS))
    print()
# type census of slots 7 and 8
from collections import Counter
c7 = Counter(type(e.get(7)).__name__ for e in rouge.values())
c8 = Counter(type(e.get(8)).__name__ for e in rouge.values())
print("slot7 types:", c7, "slot8 types:", c8)
