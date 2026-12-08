def h(s):
    x=0
    for ch in s.encode(): x=(x*131+ch)%16777213
    return "k%d"%x
cands=["_rouge","_rougeDelete","_addRouge","_delRouge","_delete","_expire","_unlock","_delEffect",
       "_removeEffect","_rougeUnlock","_rougeExpire","_delSkill","_addBuff","_weight","_sort","_type",
       "_stage","_quality","_canRepeat","_maxLevel","_level","_props","_prop","_effect","_skill"]
for c in cands: print(f"  {h(c):12s} {c}")
print("targets: k13016324 k1645803")
