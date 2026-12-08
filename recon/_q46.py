import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
from kbextract import walk
from l10n import Strings

fields = json.load(open(r"D:\rogue-advisor\kb\enums.json", encoding="utf-8"))["buff_fields"]
fields = {int(k): v for k, v in fields.items()}
cfg, _ = walk("battle_buff.lua")
s = Strings()
print("buff cfg entries:", len(cfg))
shown = 0
for bid in sorted(cfg):
    e = cfg[bid]
    row = {fields[p]: e[p] for p in fields if p in e and e[p] is not None}
    ts = row.get("_textSid")
    txt = s.buff_text(ts)
    print(f"  buff {bid:8d} textSid={ts!r:8} -> {txt!r}   type={row.get('_type')} val={row.get('_val')} params={row.get('_params')}")
    shown += 1
    if shown >= 12:
        break
missing = 0
for bid, e in cfg.items():
    ts = e.get(2)
    if s.buff_text(ts) is None:
        missing += 1
print(f"\ntextSid resolved for {len(cfg) - missing}/{len(cfg)} buffs; {missing} unresolved")
# which SIDs exist
hits = [k for k in s.sid if k.startswith("SID_BATTLE_BUFF")]
print("SID_BATTLE_BUFF* keys:", len(hits), sorted(hits)[:8])
