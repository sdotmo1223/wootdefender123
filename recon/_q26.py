import json, sys
idx=json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))
vocab=set()
for n,v in idx.items():
    vocab.update(v["strings"])
    for k in v["chunkname"].split("/"): vocab.add(k)
print("vocab", len(vocab))
def h(s):
    x=0
    for ch in s.encode(): x=(x*131+ch)%16777213
    return "k%d"%x
byh={}
for s in vocab: byh.setdefault(h(s), s)
keys={1:"k1644150",2:"k6686290",3:"k16514175",4:"k977913",5:"k1213589",6:"k7595188",
      7:"k16522754",8:"k5969036",9:"k12477976",10:"k13016324",11:"k1645803"}
for pos,k in keys.items():
    print(f"  pos {pos:2d}  {k:12s} -> {byh.get(k,'??')}")
