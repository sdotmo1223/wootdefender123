import json
idx=json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))
tok="_weaponCardConfig"
hit=[(n,v["protos"],v["bytes"],v["chunkname"].split("/")[-1]) for n,v in idx.items() if tok in v["strings"]]
print("modules containing", tok, ":", len(hit))
for h in sorted(hit,key=lambda x:-x[2]): print(h)
print()
for n,v in idx.items():
    base=n.lower()
    if "weapon_card" in base or "rougecard" in base or "rouge_card" in base:
        print("NAME", n, v["bytes"], v["chunkname"])
