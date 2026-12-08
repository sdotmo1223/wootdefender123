import json
idx=json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))
print(sorted([(v["bytes"],n) for n,v in idx.items() if "_cardNum" in v["strings"]],reverse=True)[:8])
