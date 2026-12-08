import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
BUF=open(r"D:\rogue-advisor\extract\script.payload.bin","rb").read()
R=json.load(open(r"D:\rogue-advisor\extract\lua\manifest.json"))["records"]
rs=[x for x in R if x["name"]=="BattleRougePool.lua"]
rs.sort(key=lambda x:0 if x["flags"]&8 else 1)
d=L.parse_dump(BUF[rs[0]["blob_off"]:rs[0]["blob_off"]+rs[0]["size"]])
for i in (52,53,56,44,46,48,51):
    p=d["protos"][i]
    print(i, "uv=", p["uv"], "params=", p["numparams"])
