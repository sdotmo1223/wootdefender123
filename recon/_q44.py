import sys, json
sys.path.insert(0, r"D:\rogue-advisor\recon")
from cardextract import load

d = load("StringEnums.lua")
tabs = [k["__table__"] for k in d["protos"][0]["kgc"] if isinstance(k, dict) and "__table__" in k]
print("tables:", [len(t) for t in tabs])
sid = tabs[0]
print("total keys:", len(sid))
ks = sorted(sid)
print("first 5:", [(k, sid[k]) for k in ks[:5]])

text = open(r"D:\rogue-advisor\extract\en_us.payload.bin", "rb").read()[2768:2768 + 121217].decode("utf-8")
lines = text.split("\n")
print("lines:", len(lines), "first:", lines[0][:40])

vals = sorted(sid.values())
print("value range:", vals[0], vals[-1], "distinct:", len(set(vals)))

for probe in ("SID_BATTLE_ROUGE_CARD_NAMESID_1", "SID_BATTLE_ROUGE_CARD_NAMESID_2",
              "SID_BATTLE_ROUGE_CARD_DESCSID_1", "SID_BATTLE_BUFF_TEXTSID_1"):
    if probe in sid:
        i = sid[probe]
        print(f"\n{probe} -> {i}")
        for off in (i, i - 1, i + 1):
            if 0 <= off < len(lines):
                print(f"   lines[{off}] = {lines[off][:90]!r}")
    else:
        print(f"\n{probe} NOT in StringEnums")
