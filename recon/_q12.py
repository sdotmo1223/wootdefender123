import json
idx=json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))
for tok in ("_weaponCardSelectMax","_selectMax"):
    hits=[(v["bytes"],n) for n,v in idx.items() if tok in v["strings"]]
    print(tok,"->",sorted(hits,reverse=True)[:8])
