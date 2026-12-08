import json
idx=json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))
for tok in ("_battleRougeConfig","_battleRougeCardConfig","_rougeSelectOrderList","_weaponSelectOrderList","_battle_rouge_config"):
    hits=sorted([(v["bytes"],n) for n,v in idx.items() if tok in v["strings"]],reverse=True)
    print(tok,"->",hits[:6])
