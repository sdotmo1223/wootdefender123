import sys, collections
sys.path.insert(0, r"D:\rogue-advisor\recon")
from kbextract import walk, CARD_FIELDS, ROUGE_FIELDS, slot_view
cards,cs = walk("battle_rouge_card.lua")
rouge,rs = walk("battle_rouge.lua")
both=sorted(set(cards)&set(rouge))
print("cards",len(cards),"rouge",len(rouge),"join",len(both))
for i in both[:2]+both[100:102]:
    print(f"\n--- card {i}")
    print("  card:", slot_view(cards[i], CARD_FIELDS))
    print("  rouge:", slot_view(rouge[i], ROUGE_FIELDS))
props=collections.Counter()
for i,e in rouge.items():
    p=e.get(8)
    if isinstance(p,dict):
        for k in p: props[k]+=1
print("\ndistinct prop ids:", len(props))
print("top:", props.most_common(20))
