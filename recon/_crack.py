"""Recover the plaintext field names behind battle_rouge_card's hashed keys.

The hasher is duplicate_define.lua proto #0:

    local cache = {}
    local function enc(s)
      if cache[s] then return cache[s] end
      local h = s
      if type(s) == 'string' then
        h = 0
        for i = 1, #s do h = (h * 131 + string.byte(s, i)) % 16777213 end
        h = 'k' .. h
        cache[s] = h
      end
      return h
    end
"""
import itertools
import string

MOD = 16777213
BASE = 131

TARGET = {
    "k1644150": 1, "k15255765": 2, "k8655535": 3, "k4458690": 4,
    "k16514175": 5, "k4312826": 6, "k7324583": 7, "k5023450": 8,
    "k5313270": 9, "k477281": 10, "k15506719": 11, "k6240919": 12,
    "k488890": 13, "k5260313": 14,
}


def enc(s: str) -> str:
    h = 0
    for ch in s:
        h = (h * BASE + (ord(ch) & 0xFF)) % MOD
    return "k%d" % h


# sanity: the three names __index special-cases must land on their positions
for probe in ("_nameSid", "_descSid", "_shortDescSid"):
    print(f"  sanity {probe:16s} -> {enc(probe)}")

cands = """
id _id type _type name _name nameSid _nameSid descSid _descSid shortDescSid _shortDescSid
icon _icon quality _quality weight _weight param _param params _params effect _effect
value _value values _values max _max min _min level _level levels _levels star _star
group _group groupId _groupId belongWeapon _belongWeapon superRogueIds _superRogueIds
num _num count _count select _select tag _tag rare _rare rank _rank order _order
sort _sort limit _limit cost _cost exp _exp weapon _weapon weaponId _weaponId
effectType _effectType cardType _cardType rougeType _rougeType subType _subType
isSuper _isSuper super _super drop _drop dropId _dropId sid _sid SID _SID
desc _desc shortDesc _shortDesc text _text title _title key _key index _index
arg _arg args _args cfg _cfg config _config data _data table _table attr _attr
condition _condition trigger _trigger buff _buff buffId _buffId skill _skill
skillId _skillId iconId _iconId color _color qualityId _qualityId
showType _showType cardId _cardId ids _ids list _list map _map
""".split()

hit = {}
for c in cands:
    h = enc(c)
    if h in TARGET:
        hit[h] = c
print("\n-- matches from candidate list --")
for k, v in sorted(hit.items(), key=lambda kv: TARGET[kv[0]]):
    print(f"  pos {TARGET[k]:2d}  {k:12s} <- {v}")

# brute force short lowercase/underscore names for anything still missing
missing = set(TARGET) - set(hit)
print(f"\n-- brute force for {len(missing)} missing --")
alpha = string.ascii_lowercase + "_"
found = 0
for n in (1, 2, 3, 4, 5):
    for tup in itertools.product(alpha, repeat=n):
        s = "".join(tup)
        h = enc(s)
        if h in missing:
            hit[h] = s
            missing.discard(h)
            found += 1
            print(f"  pos {TARGET[h]:2d}  {h:12s} <- {s}")
    if not missing:
        break
print(f"\nresolved {14 - len(missing)}/14")
for k in sorted(TARGET, key=lambda x: TARGET[x]):
    print(f"  {TARGET[k]:2d}  {k:12s}  {hit.get(k, '???')}")
