def h(s):
    x=0
    for ch in s.encode():
        x=(x*131+ch)%16777213
    return "k%d"%x
keys={"k477281":10,"k5313270":9,"k7324583":7,"k6240919":12,"k15506719":11,"k5260313":14,
      "k488890":13,"k16514175":5,"k4312826":6,"k15255765":2,"k4458690":4,"k1644150":1,
      "k5023450":8,"k8655535":3}
byhash={h(c):c for c in ["_id","_nameSid","_descSid","_shortDescSid","_belongWeapon","_type","_stage",
  "_unlockLevel","_prevRougeCard","_weaponTreeType","_unlockWeaponCards","_selectMax","_weight",
  "_centralBanCard","_selectNum","_maxSelect","_maxNum","_selectCount","_limit","_maxStack","_stack",
  "_count","_selectMaxNum","_selectMaxCount","_weaponTree","_treeType","_quality","_qualitySid"]}
for k,pos in sorted(keys.items(), key=lambda kv: kv[1]):
    print(f"pos {pos:2d}  {k:12s} -> {byhash.get(k,'??')}")
print("unmatched:", [k for k in keys if k not in byhash])
