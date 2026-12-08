import json
idx=json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))
k=list(idx)[0]
v=idx[k]
print("keys:", list(v) if isinstance(v,dict) else type(v))
print(json.dumps(v, ensure_ascii=False)[:600])
