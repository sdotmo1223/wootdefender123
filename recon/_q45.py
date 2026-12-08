import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
from cardextract import load
from kbextract import walk, CARD_FIELDS, slot_view

d = load("StringEnums.lua")
sid = [k["__table__"] for k in d["protos"][0]["kgc"] if isinstance(k, dict) and "__table__" in k][0]
text = open(r"D:\rogue-advisor\extract\en_us.payload.bin", "rb").read()[2768:2768 + 121217].decode("utf-8")
lines = text.split("\n")
print("lines", len(lines), "| distinct sids", len(set(sid.values())), "| max", max(sid.values()))

# spot checks
for k in ("ACTIVITY_JACKPOT", "AD_WATCH", "ALL_ACTIVE_RANGER"):
    print(f"  {k} -> {sid.get(k)} = {lines[sid[k]][:60]!r}")

cards, _ = walk("battle_rouge_card.lua")
miss_n = miss_d = miss_s = 0
noname = []
for cid, c in cards.items():
    v = slot_view(c, CARD_FIELDS)
    n = v.get("_nameSid")
    key = f"SID_BATTLE_ROUGE_CARD_NAMESID_{n}"
    if key not in sid:
        miss_n += 1
        noname.append(cid)
    dk = f"SID_BATTLE_ROUGE_CARD_DESCSID_{v.get('_descSid')}"
    if v.get("_descSid") is not None and dk not in sid:
        miss_d += 1
    sk = f"SID_BATTLE_ROUGE_CARD_SHORTDESCSID_{v.get('_shortDescSid')}"
    if v.get("_shortDescSid") is not None and sk not in sid:
        miss_s += 1
print(f"name keys missing: {miss_n} / {len(cards)}   desc missing: {miss_d}   shortdesc missing: {miss_s}")
print("cards without a name key:", noname[:20])

# buff texts
db = load("battle_buff.lua")
bt = [k["__table__"] for k in db["protos"][4]["kgc"] if isinstance(k, dict) and "__table__" in k]
print("\ncard 1..6 names:", [lines[sid[f'SID_BATTLE_ROUGE_CARD_NAMESID_{slot_view(cards[i], CARD_FIELDS)["_nameSid"]}']]
                              if f'SID_BATTLE_ROUGE_CARD_NAMESID_{slot_view(cards[i], CARD_FIELDS)["_nameSid"]}' in sid else None
                              for i in range(1, 7)])
