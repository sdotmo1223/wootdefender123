import json
idx=json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))
for tok in ("_selectCardIdxs","RightCardType","_rogueChoices","selectCardIdxs"):
    hits=sorted([(v["bytes"],n) for n,v in idx.items() if tok in v["strings"]],reverse=True)
    print(tok,"->",hits[:6])
