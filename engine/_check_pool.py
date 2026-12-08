"""One-off: are all offers observed in the 25-minute run eligible under the model?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import catalog as C  # noqa: E402
import live as L  # noqa: E402

WEAPONS = ["Turret", "Beam", "Flame Missile", "Distortion Field", "Mortar"]
OBSERVED = ["Thunder Core", "Piercing Bullet", "Mortar", "Distortion Field",
            "Multiple Blast", "Beam", "Impact Enhancement", "Bullets Boost",
            "Volley Missile"]

rows = C.build_rows()
idx = {}
for r in rows:
    idx[r["game_id"]] = r
enums = __import__("json").loads((C.ROOT / "kb" / "enums.json").read_text(encoding="utf-8"))["enums"]
internal = {v: k for k, v in enums["WeaponEnum"].items()}
display = {r["game_id"]: r["name"] for r in rows if r.get("type") == r["game_id"] and r.get("name")}
active = {display.get(t) or internal.get(t) for t in []}
active_ids = set()
for w in WEAPONS:
    for tid, nm in display.items():
        if (nm or "").lower() == w.lower():
            active_ids.add(tid)
    for tid, nm in internal.items():
        if nm.lower() == w.lower():
            active_ids.add(tid)
print("active weapon ids:", sorted(active_ids), "=",
      [display.get(t, internal.get(t)) for t in sorted(active_ids)])
print()
miss = 0
for name in OBSERVED:
    r = L.resolve(name, rows)
    t = r["type"]
    acq = r["game_id"] == t
    ok = (t in active_ids) or acq
    if not ok:
        miss += 1
    print(f"  {name:22s} type={t:>3}  id={r['game_id']:>4}  "
          f"{'weapon-card' if acq else 'rogue-card':<11} eligible={ok}")
print(f"\n{len(OBSERVED) - miss}/{len(OBSERVED)} observed offers are eligible under "
      f"(held weapon OR acquisition card)")
