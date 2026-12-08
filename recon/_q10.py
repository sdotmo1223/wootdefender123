import json
idx=json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))
cs=[(v["bytes"],n,v["chunkname"]) for n,v in idx.items() if "/_config/" in v["chunkname"]]
print("config modules:", len(cs))
for b,n,c in sorted(cs, reverse=True): print(f"{b:7d}  {n}")
