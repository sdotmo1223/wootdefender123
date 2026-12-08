import sys, struct
sys.path.insert(0, r"D:\rogue-advisor\recon")
import ljparse as L
from cardextract import load
d=load("battle_rouge_card.lua"); p=d["protos"][4]
# re-read raw ktab stream for the first card template to see narray/nhash
import json
BUF=open(r"D:\rogue-advisor\extract\script.payload.bin","rb").read()
RECS=json.load(open(r"D:\rogue-advisor\extract\lua\manifest.json"))["records"]
rs=[x for x in RECS if x["name"]=="battle_rouge_card.lua"]; rs.sort(key=lambda x:0 if x["flags"]&8 else 1)
r=rs[0]; blob=BUF[r["blob_off"]:r["blob_off"]+r["size"]]
rd=L.Reader(blob); rd.o=3; rd.u8(); flags=rd.uleb(); rd.be=bool(flags&1); rd.text(rd.uleb())
stack=[]
tabs=[]
for k in range(len(d["protos"])):
    plen=rd.uleb(); p0=rd.o
    # re-parse tracking ktab counts
    pr=L.read_proto(rd, bool(flags&2), stack)
    if k==4:
        pass
    stack.append(pr)
print("parsed", len(stack))
# now manually re-read proto #4's constants
rd.o=3; rd.u8(); flags=rd.uleb(); rd.be=bool(flags&1); rd.text(rd.uleb())
stack=[]
for k in range(4):
    plen=rd.uleb(); pr=L.read_proto(rd, bool(flags&2), stack); stack.append(pr)
plen=rd.uleb()
pr=L.read_proto(rd, bool(flags&2), stack)
print("proto4 ok, nbytes match:", len(pr["kgc"]))
