def h(s):
    x=0
    for ch in s.encode():
        x=(x*131+ch)%16777213
    return "k%d"%x
keys={"k477281":10,"k5313270":9,"k7324583":7,"k6240919":12,"k15506719":11,"k5260313":14,
      "k488890":13,"k16514175":5,"k4312826":6,"k15255765":2,"k4458690":4,"k1644150":1,
      "k5023450":8,"k8655535":3}
cands=["_id","_nameSid","_descSid","_shortDescSid","_belongWeapon","_type","_stage","_unlockLevel",
       "_prevRougeCard","_weaponTreeType","_unlockWeaponCards","_selectMax","_weight","_centralBanCard",
       "_selectNum","_maxSelect","_maxNum","_selectCount","_limit","_maxStack","_stack","_count",
       "_selectMaxNum","_selectMaxCount","_weaponTree","_treeType","_quality"]
inv={v:k for k,v in keys.items()}
for c in cands:
    k=h(c)
    if k in inv: print(f"  pos {inv[k]:2d}  {c}  ({k})")
print("--- unmatched keys:", [k for k in keys if k not in {h(c) for c in cands}])
