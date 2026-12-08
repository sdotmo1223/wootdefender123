import json
idx=json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))
print(type(idx), list(idx)[:6] if isinstance(idx,dict) else len(idx))
