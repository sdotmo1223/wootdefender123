import json

idx = json.load(open(r"D:\rogue-advisor\extract\lua\index.json"))

keys = ["_nameSid", "_descSid", "_shortDescSid", "SID_BATTLE_ROUGE_CARD",
        "_battleRougeCardConfig", "RightCardType", "_cardWeightFunc",
        "_battle_draw_weight", "randomIndexByWeights", "_selectCardIdxs",
        "_encryptOffset", "dup", "mapKeyIndex"]

for k in keys:
    hits = [n for n, m in idx.items() if k in m.get("strings", [])]
    print(f"{k:26s} {len(hits):3d}  {hits[:14]}")
