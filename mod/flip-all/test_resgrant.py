"""Headless test of the V6.31 resource grant, currencies and items (no phone, no game files).

Run from the repo root with lupa:
    uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_resgrant.py

Loads the real mod chunk in a mock game environment (ports of PlayerAsset proto #4
getAssetNum and the plain _props path of increaseAssetNum) and checks:
  - RG READY logs the live item config count and src=missing when no resgrant.cfg exists
  - no cfg or add= (empty): no grant, no save
  - resgrant.cfg add=10001:50000,10002:500 via SimpleEvent.emit: one grant per item via
    P._playerAsset:increaseAssetNum(id, qty, D.LogWay.claim_mail), _props counts
    0 -> qty, prop.dirty events, one P:saveGameData(true) (remote + local), two RES ADD
    lines ok=1 before=0 after=qty delta=qty qty=qty save=ok cleared=1, the phone cfg is
    rewritten to add= (cleared)
  - the grant runs once: more openPanel / SimpleEvent.emit calls do not add again
  - openPanel trigger (where=panel), the same order again after the cfg went back to
    add= runs again (before=50000 after=75000)
  - every item in kb/resources.json (65) is accepted with qty 1 when there is room
    under its cap (chunks of 32 = RG_MAX_OPS); all 65 after=before+1, ok=1, key logged
  - over the game limit: diamond 501 + 49500 = 50001 >= 50000 -> whole order refused,
    ok=0 err=over game limit, no change, no save, cfg cleared; 501 + 49498 = 49999 is
    accepted; 49999 + 1 = 50000 is refused again (the total must stay below _checkVal)
  - shaper cap 5: add=10014:5 refused, add=10014:3 accepted
  - item without _checkVal: add=10007:1000000 accepted
  - qty over 9999999: cfg bad, no op, no clear
  - id not in live D._itemConfig: refused, bad line ok=0 err=not in live D._itemConfig
  - Drop item (type 3): refused, err=not a currency item (type=3)
  - item config without _type (10040): refused, err=no _type
  - exp 10004: refused, err=exp is not a bag resource
  - mixed valid + bad: the whole order is refused, the valid item is not added
  - duplicate id / other key but add= / 33 pairs / bad number: cfg bad, no op, no clear
  - count does not go up: ok=0 err=count did not go up by, no save, cfg cleared
  - increaseAssetNum throws on one item: that line ok=0 save=-, the other item is
    added ok=1 save=ok, one save for the order, both cleared=1
  - save error: both lines ok=0 save=err, the counts stay changed, cleared=1, no replay
  - game not ready (D nil, P without getAssetNum, D._itemConfig nil): RG WAIT once per
    order, the order is kept, and the next hook call after the game is ready grants it
  - boot markers V6.31 in reveal.log; CG READY still logged (the chip check still runs)
"""
import json
import os
import tempfile
from pathlib import Path

from lupa import LuaRuntime

HERE = Path(__file__).resolve().parent
SRC = HERE / "patch_flipall_v5.lua"
RES = HERE.parent.parent / "kb" / "resources.json"
TMP = os.environ.get("RG_TEST_DIR") or tempfile.mkdtemp(prefix="rg_test_")
os.makedirs(TMP, exist_ok=True)
for f in ("reveal.log", "elite_monitor.log", "ad_skip.log", "speedup.log", "cardfilter.log",
          "chipgrant.log", "hotreload.log", "resgrant.log", "resgrant.cfg", "chipfilter.cfg",
          "reload.flag"):
    p = os.path.join(TMP, f)
    if os.path.exists(p):
        os.remove(p)

cat = json.loads(RES.read_text(encoding="utf-8"))
items = cat["items"]
assert len(items) == 65, len(items)
assert len({it["id"] for it in items}) == 65
by_id = {it["id"]: it for it in items}
assert by_id[10001]["cap"] == 500000 and by_id[10002]["cap"] == 50000
assert by_id[10014]["cap"] == 5 and by_id[10007]["cap"] is None
assert by_id[11001]["type"] == 12 and by_id[11001]["cap"] == 10000

# Live D._itemConfig stand-in: every catalog item with its real type and _checkVal,
# plus three item rows the patch must refuse (exp 10004, 10040 without _type, drop 13003).
cfg_rows = {}
for it in items:
    cap = "" if it["cap"] is None else ", _checkVal = %d" % it["cap"]
    cfg_rows[str(it["id"])] = "{ _type = %d%s }" % (it["type"], cap)
cfg_rows["10004"] = "{ _type = 1 }"
cfg_rows["10040"] = "{}"
cfg_rows["13003"] = "{ _type = 3, _checkVal = 999 }"
ITEMCFG = "{ " + ", ".join("[%s] = %s" % (k, v) for k, v in cfg_rows.items()) + " }"
LIVE_ITEMS = len(cfg_rows)
RESTYPE = "{ " + ", ".join("%s = %d" % (it["key"], it["id"]) for it in items) \
    + ", exp = 10004, weekly_lottery_ticket = 10040 }"

src = SRC.read_text(encoding="utf-8")
CFG_PATH = os.path.join(TMP, "resgrant.cfg")
LOG_PATH = os.path.join(TMP, "resgrant.log")

SETUP = r"""
UnityEngine = { Application = { persistentDataPath = TMPDIR } }
G = { incCalls = 0, saveCalls = 0, remoteCalls = 0, localCalls = 0, opens = 0,
      emits = 0, propDirty = 0, failSave = false, failIncOn = nil, noIncOn = nil,
      incLog = {}, capHit = 0 }

D = {
  ItemType = { Currency = 1, Drop = 3, EquipShard = 11, WeaponShard = 12 },
  LogWay = { claim_mail = "claim_mail", chip_merge = "chip_merge", iap = "iap",
             package = "package", auto_recover = "auto_recover" },
  ResType = __RESTYPE__,
  _itemConfig = __ITEMCFG__,
}

TaskHelper = {}
function TaskHelper:increaseTaskValue() end
RedDotManager = { update = function() end }

SimpleEvent = {}
function SimpleEvent.emit(name, ...)
  G.emits = G.emits + 1
  if name == "prop.dirty" then G.propDirty = G.propDirty + 1 end
end

C = { _isAdReady = false }
function C:tryStartAd(adId, cb) end
function C:saveGameDataToRemote()
  G.remoteCalls = G.remoteCalls + 1
  if G.failRemote then error("remote boom", 0) end
end
function C:saveGameDataToLocal(...)
  G.localCalls = G.localCalls + 1
  return "saved"
end

UIManager = { panels = {} }
function UIManager.openPanel(name, ...)
  local id = type(name) == "table" and name.id or tostring(name)
  G.opens = G.opens + 1
  G.lastOpen = id
  return { id = id, __cname = id }
end

-- PlayerAsset proto #4 getAssetNum and the plain _props path of increaseAssetNum
-- (proto #8 -> #10 -> #11): count + prop.dirty. Also flags any call that reaches the
-- game's _checkVal ceiling (the check the live game reports as e_cheat).
local asset = { _props = {} }
function asset:getAssetNum(id) return self._props[id] or 0 end
function asset:increaseAssetNum(id, num, logWay)
  G.incCalls = G.incCalls + 1
  G.incLog[#G.incLog + 1] = tostring(id) .. ":" .. tostring(num) .. ":" .. tostring(logWay)
  local cfg = D._itemConfig[id]
  local okType = type(cfg) == "table" and (cfg._type == 1 or (cfg._type == 12 and id == 11001))
  if not okType then error("unexpected asset " .. tostring(id), 0) end
  if G.failIncOn == id then error("inc boom " .. tostring(id), 0) end
  if G.noIncOn == id then return end
  local before = self._props[id] or 0
  self._props[id] = before + num
  if type(cfg._checkVal) == "number" and cfg._checkVal > 0 and self._props[id] >= cfg._checkVal then
    G.capHit = G.capHit + 1
  end
  if num > 0 then SimpleEvent.emit("prop.dirty", id, num, logWay) end
end

P = {
  _playerAsset = asset,
  saveGameData = function(self, remote)
    G.saveCalls = G.saveCalls + 1
    if G.failSave then error("save boom", 0) end
    if remote then C:saveGameDataToRemote() end
    C:saveGameDataToLocal()
  end,
}
lc = { encodeString = function(s) return "ENC[" .. #s .. "]" end }
""".replace("__ITEMCFG__", ITEMCFG).replace("__RESTYPE__", RESTYPE)

lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute("TMPDIR = %r" % TMP.replace("\\", "/"))
lua.execute(SETUP)
lua.execute(src)
g = lua.globals()
G = g.G
ok = True


def check(label, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), label, detail if not cond else "")
    ok = ok and cond


def read_log():
    if not os.path.exists(LOG_PATH):
        return []
    return Path(LOG_PATH).read_text(encoding="utf-8").splitlines()


def res_lines():
    return [l for l in read_log() if l.startswith("RES ADD | ")]


def write_cfg(text):
    Path(CFG_PATH).write_text(text, encoding="utf-8", newline="\n")


def read_cfg():
    p = Path(CFG_PATH)
    return p.read_text(encoding="utf-8") if p.exists() else None


def n(call):
    return int(lua.eval(call))


def prop(item_id):
    return n("P._playerAsset._props[%d] or 0" % item_id)


def hook_panel():
    lua.execute("UIManager.openPanel('Home')")


def hook_emit():
    lua.execute("SimpleEvent.emit('probe')")


# ---- boot, no cfg ----
hook_panel()
ready = [l for l in read_log() if l.startswith("RG READY | ")]
rev = Path(os.path.join(TMP, "reveal.log")).read_text(encoding="utf-8").splitlines()
check("boot markers V6.31 in reveal.log",
      any("hook ready V6.31 src=" in l for l in rev)
      and any("hr armed V6.31 gen=1" in l for l in rev), str(rev[:8]))
cglog = Path(os.path.join(TMP, "chipgrant.log")).read_text(encoding="utf-8").splitlines()
check("chip check still runs from the shared hook (CG READY logged)",
      any(l.startswith("CG READY | ") and " | gem_cfg=none | src=missing " in l for l in cglog),
      str(cglog[:2]))
check("RG READY (no cfg): item_cfg=%d src=missing ops=0 add=-" % LIVE_ITEMS,
      len(ready) == 1
      and (" | where=panel | item_cfg=%d | src=missing | ops=0 | add=-" % LIVE_ITEMS) in ready[0],
      str(ready))
check("no cfg: no RES ADD, no asset call, no save",
      len(res_lines()) == 0 and n("G.incCalls") == 0 and n("G.saveCalls") == 0)

# ---- add= (empty, cleared cfg): no grant ----
write_cfg("# resgrant.cfg - cleared\nadd=\n")
hook_panel()
check("add= empty: no grant, no save, one RG READY per chunk",
      len(res_lines()) == 0 and n("G.incCalls") == 0 and n("G.saveCalls") == 0
      and len([l for l in read_log() if l.startswith("RG READY | ")]) == 1)

# ---- order via SimpleEvent.emit: gold 50000 + diamond 500 ----
write_cfg("# resgrant.cfg - test order\nadd=10001:50000,10002:500\n")
hook_emit()
rl = res_lines()
check("emit trigger: two RES ADD lines", len(rl) == 2, str(rl))
first, second = (rl[0] if len(rl) > 0 else ""), (rl[1] if len(rl) > 1 else "")
check("gold line fields: where=emit id=10001 key=coin qty=50000 before=0 after=50000 delta=50000",
      " | where=emit | id=10001 | key=coin | qty=50000 | before=0 | after=50000 | delta=50000 | " in first, first)
check("gold line result: save=ok cleared=1 ok=1", " | save=ok | cleared=1 | ok=1" in first and "err=" not in first, first)
check("diamond line: id=10002 key=diamond qty=500 before=0 after=500 delta=500 save=ok cleared=1 ok=1",
      " | where=emit | id=10002 | key=diamond | qty=500 | before=0 | after=500 | delta=500 | save=ok | cleared=1 | ok=1" in second, second)
check("props: gold 50000, diamond 500; prop.dirty twice",
      prop(10001) == 50000 and prop(10002) == 500 and n("G.propDirty") >= 2)
check("increaseAssetNum args: (10001,50000,claim_mail) then (10002,500,claim_mail)",
      lua.eval("G.incLog[1]") == "10001:50000:claim_mail"
      and lua.eval("G.incLog[2]") == "10002:500:claim_mail" and n("G.incCalls") == 2,
      "%s | %s" % (lua.eval("G.incLog[1]"), lua.eval("G.incLog[2]")))
check("save: P:saveGameData(true) once for the whole order (remote + local)",
      n("G.saveCalls") == 1 and n("G.remoteCalls") == 1 and n("G.localCalls") == 1)
cfg_after = read_cfg() or ""
check("phone cfg rewritten to add= with no pairs (patch V6.31 order done)",
      "cleared by patch V6.31 (order done)" in cfg_after and "add=\n" in cfg_after
      and "10001" not in cfg_after, cfg_after)
check("no call reached the game _checkVal ceiling", n("G.capHit") == 0)

# ---- the grant runs once ----
hook_panel()
hook_emit()
check("extra hooks do not add again (still 2 RES ADD, 2 asset calls, 1 save)",
      len(res_lines()) == 2 and n("G.incCalls") == 2 and n("G.saveCalls") == 1)

# ---- openPanel trigger, then the identical order again after the cfg went back ----
write_cfg("# resgrant.cfg\nadd=10001:25000\n")
hook_panel()
rl = res_lines()
check("openPanel trigger: third RES ADD where=panel gold before=50000 after=75000 delta=25000 qty=25000",
      len(rl) == 3
      and " | where=panel | id=10001 | key=coin | qty=25000 | before=50000 | after=75000 | delta=25000 | save=ok | cleared=1 | ok=1" in rl[2],
      rl[-1] if rl else "")
check("openPanel trigger: gold 75000, save once more", prop(10001) == 75000 and n("G.saveCalls") == 2)
write_cfg("# resgrant.cfg\nadd=10001:25000\n")
hook_emit()
rl = res_lines()
check("same order sent again after the clear runs again: before=75000 after=100000",
      len(rl) == 4
      and " | where=emit | id=10001 | key=coin | qty=25000 | before=75000 | after=100000 | delta=25000 | save=ok | cleared=1 | ok=1" in rl[3]
      and prop(10001) == 100000,
      rl[-1] if rl else "")

# ---- every catalog item is accepted (chunks of 32 = RG_MAX_OPS) ----
base_lines = len(res_lines())
base_saves = n("G.saveCalls")
base_inc = n("G.incCalls")
chunks = [items[i:i + 32] for i in range(0, len(items), 32)]
for ch in chunks:
    write_cfg("# resgrant.cfg - catalog sweep\nadd=" + ",".join("%d:1" % it["id"] for it in ch) + "\n")
    before_props = {it["id"]: prop(it["id"]) for it in ch}
    hook_emit()
    rl = res_lines()[base_lines:]
    base_lines = len(res_lines())
    good = [l for l in rl if " | ok=1" in l]
    check("catalog chunk of %d: one RES ADD line per item, all ok=1 save=ok cleared=1" % len(ch),
          len(rl) == len(ch) and len(good) == len(ch)
          and all(" | save=ok | cleared=1 | ok=1" in l and " | qty=1 | before=" in l and " | delta=1 | save=ok" in l for l in good),
          "lines=%d good=%d last=%r" % (len(rl), len(good), rl[-1] if rl else ""))
    check("catalog chunk of %d: every count went up by 1" % len(ch),
          all(prop(it["id"]) == before_props[it["id"]] + 1 for it in ch))
check("catalog sweep: one save per chunk (%d), one asset call per item (%d)" % (len(chunks), len(items)),
      n("G.saveCalls") == base_saves + len(chunks) and n("G.incCalls") == base_inc + len(items))
all_log = "\n".join(res_lines())
missing = [it["id"] for it in items if (" | id=%d | key=%s | " % (it["id"], it["key"])) not in all_log]
check("catalog sweep: ids and keys logged for all 65 items (coin, diamond, energy, research_item)",
      not missing and prop(11001) == 1 and prop(10014) == 1 and prop(10007) == 1, str(missing))
check("catalog sweep: no call reached the game _checkVal ceiling", n("G.capHit") == 0)

# ---- over the game limit: diamond 501, cap 50000 (total must stay below) ----
dia = prop(10002)
assert dia == 501, dia
inc0, save0 = n("G.incCalls"), n("G.saveCalls")
write_cfg("# resgrant.cfg\nadd=10002:49500\n")
hook_panel()
rl = res_lines()
bad = rl[-1] if rl else ""
check("over game limit: diamond 501 + 49500 refused, ok=0 err=over game limit",
      " | id=10002 | key=diamond | qty=49500 | before=- | after=- | delta=- | save=- | cleared=1 | ok=0 | err=over game limit: has 501, add 49500, keep the total below 50000" in bad,
      bad)
check("over game limit: no change, no asset call, no save, cfg cleared",
      prop(10002) == 501 and n("G.incCalls") == inc0 and n("G.saveCalls") == save0
      and "add=\n" in (read_cfg() or ""))
write_cfg("# resgrant.cfg\nadd=10002:49498\n")
hook_panel()
rl = res_lines()
check("at the limit edge: 501 + 49498 = 49999 accepted (after=49999)",
      " | id=10002 | key=diamond | qty=49498 | before=501 | after=49999 | delta=49498 | save=ok | cleared=1 | ok=1" in (rl[-1] if rl else "")
      and prop(10002) == 49999, rl[-1] if rl else "")
write_cfg("# resgrant.cfg\nadd=10002:1\n")
hook_panel()
rl = res_lines()
check("at the limit: 49999 + 1 = 50000 refused (total must stay below _checkVal)",
      " | id=10002 | key=diamond | qty=1 | before=- | after=- | delta=- | save=- | cleared=1 | ok=0 | err=over game limit: has 49999, add 1, keep the total below 50000" in (rl[-1] if rl else "")
      and prop(10002) == 49999, rl[-1] if rl else "")

# ---- shaper cap 5 and an item without _checkVal ----
write_cfg("# resgrant.cfg\nadd=10014:5\n")
hook_emit()
rl = res_lines()
check("shaper cap 5: add=10014:5 refused (1 + 5 >= 5)",
      " | id=10014 | key=turret_skin_token_purple | qty=5 | before=- | after=- | delta=- | save=- | cleared=1 | ok=0 | err=over game limit: has 1, add 5, keep the total below 5" in (rl[-1] if rl else "")
      and prop(10014) == 1, rl[-1] if rl else "")
write_cfg("# resgrant.cfg\nadd=10014:3\n")
hook_emit()
rl = res_lines()
check("shaper cap 5: add=10014:3 accepted (1 + 3 = 4 < 5, after=4)",
      " | id=10014 | key=turret_skin_token_purple | qty=3 | before=1 | after=4 | delta=3 | save=ok | cleared=1 | ok=1" in (rl[-1] if rl else "")
      and prop(10014) == 4, rl[-1] if rl else "")
write_cfg("# resgrant.cfg\nadd=10007:1000000\n")
hook_emit()
rl = res_lines()
check("item without _checkVal: add=10007:1000000 accepted (before=1 after=1000001)",
      " | id=10007 | key=equip_refine_mat | qty=1000000 | before=1 | after=1000001 | delta=1000000 | save=ok | cleared=1 | ok=1" in (rl[-1] if rl else "")
      and prop(10007) == 1000001, rl[-1] if rl else "")
check("still no call reached the game _checkVal ceiling", n("G.capHit") == 0)

# ---- refused orders (whole order refused, nothing added) ----
gold = prop(10001)
save0, inc0 = n("G.saveCalls"), n("G.incCalls")
write_cfg("# resgrant.cfg\nadd=10001:100,9999999:5\n")
base = len(res_lines())
hook_emit()
new = res_lines()[base:]
check("unknown id: whole order refused, only the bad item logged ok=0",
      len(new) == 1
      and " | id=9999999 | key=- | qty=5 | before=- | after=- | delta=- | save=- | cleared=1 | ok=0 | err=item id not in live D._itemConfig (items=%d)" % LIVE_ITEMS in new[0]
      and prop(10001) == gold and n("G.incCalls") == inc0 and n("G.saveCalls") == save0,
      str(new))
write_cfg("# resgrant.cfg\nadd=13003:5\n")
hook_emit()
rl = res_lines()
check("Drop item (type 3): refused, err=not a currency item (type=3)",
      " | id=13003 | key=- | qty=5 | before=- | after=- | delta=- | save=- | cleared=1 | ok=0 | err=not a currency item (type=3)" in (rl[-1] if rl else ""),
      rl[-1] if rl else "")
write_cfg("# resgrant.cfg\nadd=10040:5\n")
hook_emit()
rl = res_lines()
check("item without _type (10040): refused, err=no _type",
      " | id=10040 | key=weekly_lottery_ticket | qty=5 | before=- | after=- | delta=- | save=- | cleared=1 | ok=0 | err=item config has no _type (not a grantable item)" in (rl[-1] if rl else ""),
      rl[-1] if rl else "")
write_cfg("# resgrant.cfg\nadd=10004:1000\n")
hook_emit()
rl = res_lines()
check("exp 10004: refused, err=exp is not a bag resource (no asset call)",
      " | id=10004 | key=exp | qty=1000 | before=- | after=- | delta=- | save=- | cleared=1 | ok=0 | err=exp is not a bag resource (PlayerProfile:increaseExp)" in (rl[-1] if rl else "")
      and n("G.incCalls") == inc0, rl[-1] if rl else "")
p41 = prop(10041)
write_cfg("# resgrant.cfg\nadd=10001:10,13003:5,10041:1\n")
base = len(res_lines())
hook_emit()
new = res_lines()[base:]
check("mixed valid + bad: whole order refused, valid items untouched, one bad line",
      prop(10001) == gold and prop(10041) == p41 and len(new) == 1
      and " | id=13003 | " in new[0] and " | ok=0 | " in new[0] and "save=-" in new[0]
      and n("G.incCalls") == inc0 and n("G.saveCalls") == save0, str(new))

# ---- bad cfg: no op, no clear ----
for label, text in (
    ("duplicate id", "add=10001:10,10001:5\n"),
    ("other key but no add=", "chip=5\n"),
    ("33 pairs over RG_MAX_OPS", "add=" + ",".join("%d:1" % i for i in range(1, 34)) + "\n"),
    ("bad pair", "add=10001:abc\n"),
    ("qty over 9999999", "add=10007:10000000\n"),
    ("zero qty", "add=10001:0\n"),
    ("negative qty", "add=10001:-5\n"),
):
    write_cfg("# resgrant.cfg - bad\n" + text)
    count0 = len(res_lines())
    inc0b, save0b = n("G.incCalls"), n("G.saveCalls")
    hook_emit()
    check("bad cfg (%s): no RES ADD, no asset call, no save, cfg not cleared" % label,
          len(res_lines()) == count0 and n("G.incCalls") == inc0b and n("G.saveCalls") == save0b
          and (read_cfg() or "") == "# resgrant.cfg - bad\n" + text, read_cfg())
write_cfg("# resgrant.cfg\nadd=10001:0\n")
hook_panel()
check("bad cfg is not logged again after the one RG READY per chunk",
      len([l for l in read_log() if l.startswith("RG READY | ")]) == 1)

# ---- count does not go up ----
write_cfg("# resgrant.cfg\nadd=10003:100\n")
lua.execute("G.noIncOn = 10003")
save0 = n("G.saveCalls")
hook_emit()
rl = res_lines()
check("count does not go up: ok=0 err=count did not go up by 100, save=-, cleared=1, no save",
      " | id=10003 | key=energy | qty=100 | before=1 | after=1 | delta=0 | save=- | cleared=1 | ok=0 | err=count did not go up by 100" in (rl[-1] if rl else "")
      and n("G.saveCalls") == save0 and "add=\n" in (read_cfg() or ""), rl[-1] if rl else "")
lua.execute("G.noIncOn = nil")

# ---- increaseAssetNum throws on one item ----
write_cfg("# resgrant.cfg\nadd=10003:100,10006:2\n")
lua.execute("G.failIncOn = 10003")
save0 = n("G.saveCalls")
hook_emit()
rl = res_lines()
two = rl[-2:]
check("throw on one item: that line ok=0 save=- err=increaseAssetNum: inc boom 10003",
      len(two) == 2
      and " | id=10003 | key=energy | qty=100 | before=1 | after=- | delta=- | save=- | cleared=1 | ok=0 | err=increaseAssetNum: inc boom 10003" in two[0]
      and " | id=10006 | key=key_gold | qty=2 | before=1 | after=3 | delta=2 | save=ok | cleared=1 | ok=1" in two[1],
      str(two))
check("throw on one item: other item added, one save, props energy 1 / key_gold 3",
      prop(10003) == 1 and prop(10006) == 3 and n("G.saveCalls") == save0 + 1)
lua.execute("G.failIncOn = nil")

# ---- save error: both lines ok=0 save=err, counts stay changed, cleared, no replay ----
write_cfg("# resgrant.cfg\nadd=10007:10,10041:10\n")
gold41 = prop(10041)
lua.execute("G.failSave = true")
save0, inc0 = n("G.saveCalls"), n("G.incCalls")
hook_emit()
rl = res_lines()
two = rl[-2:]
check("save error: both lines ok=0 save=err err=saveGameData: save boom cleared=1",
      len(two) == 2
      and all(" | save=err | cleared=1 | ok=0 | err=saveGameData: save boom" in l for l in two)
      and " | id=10007 | " in two[0] and " | id=10041 | " in two[1], str(two))
check("save error: counts stay changed, one save call, cfg cleared",
      prop(10007) == 1000011 and prop(10041) == gold41 + 10 and n("G.saveCalls") == save0 + 1
      and (read_cfg() or "").count("add=\n") == 1 and "order failed" in (read_cfg() or ""))
check("save error: phone cfg is cleared, two asset calls only", n("G.incCalls") == inc0 + 2)
lua.execute("G.failSave = false")
hook_emit()
check("save error: later hooks do not replay (asset calls unchanged)", n("G.incCalls") == inc0 + 2)

# ---- not ready: D nil, P without getAssetNum, D._itemConfig nil ----
lua.execute("D_SAVE = D; D = nil")
write_cfg("# resgrant.cfg\nadd=10001:7\n")
save0 = n("G.saveCalls")
hook_panel()
hook_emit()
waits = [l for l in read_log() if l.startswith("RG WAIT | ")]
check("D nil: RG WAIT once (add=10001:7, reason=D not ready), order kept, no RES ADD, no save",
      len(waits) == 1 and " | where=panel | add=10001:7 | reason=D not ready" in waits[0]
      and (read_cfg() or "").endswith("add=10001:7\n") and n("G.saveCalls") == save0,
      str(waits))
lua.execute("D = D_SAVE")
hook_panel()
rl = res_lines()
check("D ready again: kept order runs (before=100001 after=100008 ok=1)",
      " | where=panel | id=10001 | key=coin | qty=7 | before=100001 | after=100008 | delta=7 | save=ok | cleared=1 | ok=1" in (rl[-1] if rl else "")
      and prop(10001) == 100008, rl[-1] if rl else "")

lua.execute("P_SAVE = P; P = { _playerAsset = { increaseAssetNum = P_SAVE._playerAsset.increaseAssetNum } }")
write_cfg("# resgrant.cfg\nadd=10006:1\n")
wait_n = len([l for l in read_log() if l.startswith("RG WAIT | ")])
hook_panel()
waits = [l for l in read_log() if l.startswith("RG WAIT | ")]
check("P without getAssetNum: RG WAIT once (reason=P not ready), order kept",
      len(waits) == wait_n + 1 and waits[-1].endswith(" | add=10006:1 | reason=P not ready")
      and (read_cfg() or "").endswith("add=10006:1\n"), str(waits[-1:]))
lua.execute("P = P_SAVE")
hook_emit()
rl = res_lines()
check("P ready again: kept order runs (key_gold before=3 after=4 where=emit)",
      " | where=emit | id=10006 | key=key_gold | qty=1 | before=3 | after=4 | delta=1 | save=ok | cleared=1 | ok=1" in (rl[-1] if rl else "")
      and prop(10006) == 4, rl[-1] if rl else "")

lua.execute("ICM_SAVE = D._itemConfig; D._itemConfig = nil")
write_cfg("# resgrant.cfg\nadd=10041:1\n")
wait_n = len([l for l in read_log() if l.startswith("RG WAIT | ")])
hook_panel()
waits = [l for l in read_log() if l.startswith("RG WAIT | ")]
check("D._itemConfig nil: RG WAIT once (reason=D._itemConfig not ready), order kept",
      len(waits) == wait_n + 1 and waits[-1].endswith(" | add=10041:1 | reason=D._itemConfig not ready")
      and (read_cfg() or "").endswith("add=10041:1\n"), str(waits[-1:]))
lua.execute("D._itemConfig = ICM_SAVE")
hook_panel()
rl = res_lines()
check("_itemConfig ready again: kept order runs (weekly_lottery_ticket_1 before=%d after=%d)"
      % (gold41 + 10, gold41 + 11),
      (" | id=10041 | key=weekly_lottery_ticket_1 | qty=1 | before=%d | after=%d | delta=1 | save=ok | cleared=1 | ok=1"
       % (gold41 + 10, gold41 + 11)) in (rl[-1] if rl else "")
      and prop(10041) == gold41 + 11, rl[-1] if rl else "")

check("final: no call reached the game _checkVal ceiling", n("G.capHit") == 0)
print("RESULT", "PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
