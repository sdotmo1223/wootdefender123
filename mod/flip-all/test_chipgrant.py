"""Headless test of the V6.30 chip grant / chip remove, direct to bag (no phone, no game files).

Run from the repo root with lupa:
    uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_chipgrant.py

Loads the real mod chunk in a mock game environment (ports of PlayerRole proto #9/#10
getGemNum/changeGemNum and PlayerAsset:increaseAssetNum) and checks:
  - CG READY logs the live gem config count and src=missing when no chipfilter.cfg exists
  - no cfg or chip=0: no grant, no save
  - chipfilter.cfg chip=<id> + openPanel: one grant via
    P._playerAsset:increaseAssetNum(id, 1, D.LogWay.chip_merge) -> changeGemNum -> bag
    table 0 -> 1, gem.new.dirty + gems.dirty events, _gemsDirty set, GET_CHIP task,
    P:saveGameData(true) (remote then local); one CHIP GRANT line ok=1 before=0 after=1
    delta=1 dirty=1 save=ok cleared=1; the phone cfg is rewritten to chip=0; lockGem is
    not called (logWay is not iap/package)
  - the grant runs once: more openPanel / SimpleEvent.emit calls do not grant again
  - the same chip can be sent again after the cfg went back to chip=0 (before=1 after=2)
  - SimpleEvent.emit triggers the grant too, and CG READY shows src=file live_chip=1
  - the q2 (Great) weight-0 chip 3230015 from kb/chips.json is granted the same way
  - chip id not in live D._gemConfig: ok=0, no change, no save, cfg cleared to 0
  - non-gem id: ok=0 not a gem id, cfg cleared to 0
  - count does not go up: ok=0, no save, cfg cleared to 0
  - save error: ok=0 save=err, the chip stays in the bag, cfg cleared (no second grant)
  - one order = one attempt: a failed order does not replay in a later session (fresh chunk)
  - game not ready (D._gemConfig nil): CG WAIT once, order kept, the next hook grants it
  - bad / missing cfg: no grant
  - boot markers V6.30 in reveal.log
  - del=<ids> + chip=<id> order: dels first (P._playerAsset:decreaseAssetNum ->
    increaseAssetNum(id, -1, chip_merge) -> changeGemNum(id, -1)), then the grant; one
    save, one CHIP DEL line per chip and one CHIP GRANT line, all with cleared=1; cfg
    cleared to chip=0 (no del= left); extra hooks do not replay the order
  - del of a chip with count 0: that CHIP DEL line ok=0 save=-, the grant still runs
  - any id not a live gem: the whole order is refused, no chip touched, bad op line ok=0
  - del-only order (chip=0): one chip removed, one save, no CHIP GRANT line
  - not ready (D._gemConfig nil) del+chip order: one CG WAIT with the del key, kept, runs later
  - save error on a del+chip order: both lines ok=0 save=err, bag changed, cleared=1, no replay
  - bad del value (del=abc): cfg bad, no op, no clear
  - the same order sent twice in a row (clear, then resend before any chip=0 hook) runs twice
"""
import json
import os
import sys
import tempfile
from pathlib import Path

from lupa import LuaRuntime

HERE = Path(__file__).resolve().parent
SRC = HERE / "patch_flipall_v5.lua"
CHIPS = HERE.parent.parent / "kb" / "chips.json"
TMP = os.environ.get("CG_TEST_DIR") or tempfile.mkdtemp(prefix="cg_test_")
os.makedirs(TMP, exist_ok=True)
LOG_FILES = ("reveal.log", "elite_monitor.log", "ad_skip.log", "speedup.log",
             "cardfilter.log", "chipgrant.log", "hotreload.log", "chipfilter.cfg",
             "reload.flag")
for f in LOG_FILES:
    p = os.path.join(TMP, f)
    if os.path.exists(p):
        os.remove(p)

Q2 = 3231001   # Lightning Bomb DMG +14% (Q2, Processor, weight 100)
Q2B = 3231002  # second Q2 Processor chip
Q2Z = 3230015  # Skill cooldown speed +2% (Q2, Processor, weight 0 in kb/chips.json)
Q7 = 3731001   # Lightning Bomb DMG +49% (Q7, Processor)

# the weight-0 test chip must really be weight 0 in the catalog
cat = json.loads(CHIPS.read_text(encoding="utf-8"))
z = [c for w in cat["weapons"] for e in w["effects"] for t in e["tiers"]
     for c in t["chips"] if c["id"] == Q2Z]
assert len(z) == 1 and z[0]["weight"] == 0 and z[0]["part"] == 3, z
q = [c for w in cat["weapons"] for e in w["effects"] for t in e["tiers"]
     for c in t["chips"] if c["id"] == Q2]
assert len(q) == 1 and q[0]["part"] == 3, q

src = SRC.read_text(encoding="utf-8")
CFG_PATH = os.path.join(TMP, "chipfilter.cfg")
LOG_PATH = os.path.join(TMP, "chipgrant.log")

SETUP = r"""
UnityEngine = { Application = { persistentDataPath = TMPDIR } }
G = { incCalls = 0, decCalls = 0, saveCalls = 0, remoteCalls = 0, localCalls = 0, opens = 0,
      emits = 0, dirtyEvents = 0, newGemEvents = 0, tasks = 0, failSave = false,
      failInc = false, locked = 0 }

D = {
  isGem = function(id) return type(id) == "number" and id >= 3000001 and id <= 3999999 end,
  LogWay = { chip_merge = "chip_merge", iap = "iap", package = "package", drop = "drop" },
  Quality = { White = 1, Green = 2, Blue = 3, Purple = 4, Orange = 5, Red = 6, COLORFUL = 7 },
  TaskType = { GET_CHIP = 5 },
  _gemConfig = {
    [3210001] = { _quality = 1, _part = 1 },
    [3230015] = { _quality = 2, _part = 3 },
    [3231001] = { _quality = 2, _part = 3 },
    [3231002] = { _quality = 2, _part = 3 },
    [3440025] = { _quality = 4, _part = 4 },
    [3710012] = { _quality = 7, _part = 1 },
    [3731001] = { _quality = 7, _part = 3 },
    [3740025] = { _quality = 7, _part = 4 },
  },
}

TaskHelper = {}
function TaskHelper:increaseTaskValue(tt, num, i)
  if tt == D.TaskType.GET_CHIP then G.tasks = G.tasks + 1 end
end

SimpleEvent = {}
function SimpleEvent.emit(name, ...)
  G.emits = G.emits + 1
  if name == "gem.new.dirty" then G.newGemEvents = G.newGemEvents + 1 end
  if name == "gems.dirty" then G.dirtyEvents = G.dirtyEvents + 1 end
end

RedDotManager = { update = function() end }

C = { _isAdReady = false }
function C:tryStartAd(adId, cb) end
function C:saveGameDataToRemote()
  G.remoteCalls = G.remoteCalls + 1
  if G.failRemote then error("remote boom") end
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

-- PlayerRole proto #9 (getGemNum) and #10 (changeGemNum)
local role = { _gems = {}, _gemsDirty = false }
function role:getGemNum(id) return self._gems[id] or 0 end
function role:lockGem() G.locked = G.locked + 1 end
function role:changeGemNum(id, num, silent)
  local cfg = D._gemConfig[id]
  if not cfg then error("no gem config for " .. tostring(id)) end
  if G.failInc then return end
  local cur = self._gems[id]
  if cur == nil then
    self._gems[id] = num
    SimpleEvent.emit("gem.new.dirty")
  else
    self._gems[id] = cur + num
    if self._gems[id] == 0 then self._gems[id] = nil end
  end
  if num > 0 then
    for i = 1, cfg._quality do
      TaskHelper:increaseTaskValue(D.TaskType.GET_CHIP, num, i)
    end
  end
  self._gemsDirty = true
  if not silent then
    SimpleEvent.emit("gems.dirty")
    RedDotManager.update("city.role")
  end
end

-- PlayerAsset:increaseAssetNum(itemId, num, logWay): gem branch + lockGem on iap/package
local asset = { _props = {} }
function asset:increaseAssetNum(itemId, num, logWay, ...)
  G.incCalls = G.incCalls + 1
  G.lastInc = { itemId, num, logWay }
  if D.isGem(itemId) then
    P._playerRole:changeGemNum(itemId, num)
    if logWay == D.LogWay.iap or logWay == D.LogWay.package then
      P._playerRole:lockGem(itemId)
    end
    return
  end
  error("unexpected asset " .. tostring(itemId))
end

-- PlayerAsset:decreaseAssetNum(itemId, num, logWay) = increaseAssetNum(itemId, -abs(num), logWay)
function asset:decreaseAssetNum(itemId, num, logWay, ...)
  G.decCalls = G.decCalls + 1
  G.lastDec = { itemId, num, logWay }
  return self:increaseAssetNum(itemId, -math.abs(num), logWay)
end

P = {
  _playerAsset = asset,
  _playerRole = role,
  -- Player proto #29: saveGameData(remote): remote save, then local save
  saveGameData = function(self, remote)
    G.saveCalls = G.saveCalls + 1
    G.lastSaveRemote = remote
    if G.failSave then error("save boom") end
    if remote then C:saveGameDataToRemote() end
    C:saveGameDataToLocal()
  end,
}
lc = { encodeString = function(s) return "ENC[" .. #s .. "]" end }
"""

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


def has(lines, needle):
    return any(needle in l for l in lines)


def read_log(name):
    p = os.path.join(TMP, name)
    if not os.path.exists(p):
        return []
    return Path(p).read_text(encoding="utf-8").splitlines()


def write_cfg(text):
    Path(CFG_PATH).write_text(text, encoding="utf-8", newline="\n")


def cfg_chip():
    p = Path(CFG_PATH)
    if not p.exists():
        return None
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("chip="):
            return int(line.split("=", 1)[1].strip())
    return None


def grant_lines():
    return [l for l in read_log("chipgrant.log") if l.startswith("CHIP GRANT | ")]


def field(line, key):
    i = line.find(" | " + key + "=")
    if i < 0:
        return None
    s = i + len(" | " + key + "=")
    j = line.find(" | ", s)
    return line[s:] if j < 0 else line[s:j]


def n(call):
    return int(lua.eval(call))


# ---- boot, no cfg: CG READY src=missing, no grant ----
lua.execute("UIManager.openPanel('Home')")
log0 = read_log("chipgrant.log")
ready = [l for l in log0 if l.startswith("CG READY | ")]
check("boot markers V6.30 in reveal.log",
      has(read_log("reveal.log"), "hook ready V6.30 src=")
      and has(read_log("reveal.log"), "hr armed V6.30 gen=1"), str(read_log("reveal.log")[:6]))
check("CG READY (no cfg): gem_cfg=8 src=missing chip=- live_chip=0 del=-",
      len(ready) == 1 and " | gem_cfg=8 | src=missing | chip=- | live_chip=0 | del=-" in ready[0],
      str(ready))
check("no cfg: no CHIP GRANT, no asset call, no save",
      len(grant_lines()) == 0 and n("G.incCalls") == 0 and n("G.saveCalls") == 0)

# ---- chip=0: no grant ----
write_cfg("# chipfilter.cfg\nchip=0\n")
lua.execute("UIManager.openPanel('Home')")
check("chip=0: no grant, no save, only one CG READY per chunk",
      len(grant_lines()) == 0 and n("G.incCalls") == 0 and n("G.saveCalls") == 0
      and len([l for l in read_log("chipgrant.log") if l.startswith("CG READY | ")]) == 1)

# ---- Q2 chip order via openPanel: one direct grant ----
write_cfg("# chipfilter.cfg - test order\nchip=%d\n" % Q2)
lua.execute("UIManager.openPanel('ChipBag')")
gl = grant_lines()
check("openPanel trigger: one CHIP GRANT line", len(gl) == 1, str(gl))
first = gl[0] if gl else ""
check("CHIP GRANT fields: where=panel chip=3231001 q=2 slot=3 eff=1001",
      " | where=panel | chip=3231001 | q=2 | slot=3 | eff=1001 | " in first, first)
check("CHIP GRANT result: before=0 after=1 delta=1 dirty=1 save=ok cleared=1 ok=1",
      " | before=0 | after=1 | delta=1 | dirty=1 | save=ok | cleared=1 | ok=1" in first, first)
check("bag table: getGemNum(3231001)=1, _gemsDirty=true, card cost: 1 increaseAssetNum call",
      n("P._playerRole:getGemNum(3231001)") == 1 and bool(lua.eval("P._playerRole._gemsDirty"))
      and n("G.incCalls") == 1, "calls=%r" % n("G.incCalls"))
check("increaseAssetNum args: chip id, 1, LogWay.chip_merge; lockGem not called",
      lua.eval("G.lastInc[1]") == Q2 and n("G.lastInc[2]") == 1
      and lua.eval("G.lastInc[3]") == "chip_merge" and n("G.locked") == 0)
check("gem events: gem.new.dirty once, gems.dirty once, GET_CHIP task 2 steps (quality 2)",
      n("G.newGemEvents") == 1 and n("G.dirtyEvents") == 1 and n("G.tasks") == 2,
      "new=%r dirty=%r tasks=%r" % (n("G.newGemEvents"), n("G.dirtyEvents"), n("G.tasks")))
check("save: P:saveGameData(true) once, remote then local, no unlock/purchase path",
      n("G.saveCalls") == 1 and bool(lua.eval("G.lastSaveRemote")) and n("G.remoteCalls") == 1
      and n("G.localCalls") == 1 and n("G.saveCalls") == n("G.incCalls"))
check("phone cfg rewritten to chip=0 after the grant", cfg_chip() == 0,
      repr(cfg_chip()))

# ---- runs once: more hooks do not grant again ----
lua.execute("UIManager.openPanel('Home'); UIManager.openPanel('Shop'); SimpleEvent.emit('tick')")
check("idempotent: extra openPanel/emit calls keep 1 chip, 1 save, 1 CHIP GRANT",
      n("P._playerRole:getGemNum(3231001)") == 1 and n("G.incCalls") == 1
      and n("G.saveCalls") == 1 and len(grant_lines()) == 1)

# ---- same chip again (new order): before=1 after=2 ----
write_cfg("chip=%d\n" % Q2)
lua.execute("SimpleEvent.emit('tick')")
gl = grant_lines()
check("SimpleEvent.emit trigger: same chip again -> before=1 after=2 delta=1 ok=1",
      len(gl) == 2 and " | where=emit | chip=3231001 | " in gl[-1]
      and " | before=1 | after=2 | delta=1 | dirty=1 | save=ok | cleared=1 | ok=1" in gl[-1]
      and n("P._playerRole:getGemNum(3231001)") == 2 and n("G.saveCalls") == 2, str(gl[-1:]))

# ---- a second chip via emit; CG READY for a fresh chunk logs src=file live_chip=1 ----
write_cfg("chip=%d\n" % Q2B)
lua.execute("SimpleEvent.emit('tick')")
gl = grant_lines()
check("second chip 3231002: before=0 after=1 ok=1, save 3, remote 3",
      len(gl) == 3 and " | chip=3231002 | " in gl[-1]
      and " | before=0 | after=1 | delta=1 | dirty=1 | save=ok | cleared=1 | ok=1" in gl[-1]
      and n("G.saveCalls") == 3 and n("G.remoteCalls") == 3, str(gl[-1:]))

# fresh runtime: cfg present at the first hook -> CG READY src=file chip=.. live_chip=1
TMP2 = TMP + "_2"
os.makedirs(TMP2, exist_ok=True)
for f in LOG_FILES:
    p = os.path.join(TMP2, f)
    if os.path.exists(p):
        os.remove(p)
Path(TMP2, "chipfilter.cfg").write_text("chip=%d\n" % Q2Z, encoding="utf-8", newline="\n")
lua2 = LuaRuntime(unpack_returned_tuples=True)
lua2.execute("TMPDIR = %r" % TMP2.replace("\\", "/"))
lua2.execute(SETUP)
lua2.execute(src)
lua2.execute("UIManager.openPanel('First')")
g2 = lua2.globals()
G2 = g2.G
cg2 = Path(TMP2, "chipgrant.log").read_text(encoding="utf-8").splitlines()
r2 = [l for l in cg2 if l.startswith("CG READY | ")]
g2l = [l for l in cg2 if l.startswith("CHIP GRANT | ")]
check("fresh chunk, order already on disk: CG READY where=panel gem_cfg=8 src=file chip=3230015 live_chip=1",
      len(r2) == 1 and " | where=panel | gem_cfg=8 | src=file | chip=3230015 | live_chip=1" in r2[0],
      str(r2))
check("weight-0 Q2 chip 3230015 granted directly: before=0 after=1 ok=1, bag=1, cfg=0",
      len(g2l) == 1 and " | chip=3230015 | q=2 | slot=3 | eff=15 | " in g2l[0]
      and " | before=0 | after=1 | delta=1 | dirty=1 | save=ok | cleared=1 | ok=1" in g2l[0]
      and int(lua2.eval("P._playerRole:getGemNum(3230015)")) == 1
      and "chip=0" in Path(TMP2, "chipfilter.cfg").read_text(encoding="utf-8"), str(g2l))

# ---- unknown id (not in live D._gemConfig): ok=0, no change, cfg cleared ----
write_cfg("chip=3239999\n")
lua.execute("UIManager.openPanel('Home')")
gl = grant_lines()
check("chip 3239999 not in D._gemConfig: ok=0 err=not in live D._gemConfig, no save, cfg cleared to 0",
      len(gl) == 4 and " | chip=3239999 | " in gl[-1] and " | ok=0 | err=" in gl[-1]
      and "not in live D._gemConfig" in gl[-1] and " | save=- | cleared=1 " in gl[-1]
      and n("G.incCalls") == 3 and n("G.saveCalls") == 3 and cfg_chip() == 0,
      str(gl[-1:]))
lua.execute("UIManager.openPanel('Home'); SimpleEvent.emit('tick'); UIManager.openPanel('Shop')")
check("unknown id: no retry in the same session (still 4 CHIP GRANT lines, 3 asset calls)",
      len(grant_lines()) == 4 and n("G.incCalls") == 3, str(len(grant_lines())))

# new order after the clear works
write_cfg("chip=%d\n" % Q2B)
lua.execute("SimpleEvent.emit('tick')")
gl = grant_lines()
check("after the cleared order a new order 3231002 works: before=1 after=2 ok=1",
      len(gl) == 5 and " | chip=3231002 | " in gl[-1]
      and " | before=1 | after=2 | delta=1 | dirty=1 | save=ok | cleared=1 | ok=1" in gl[-1]
      and n("P._playerRole:getGemNum(3231002)") == 2, str(gl[-1:]))

# ---- non-gem id ----
write_cfg("chip=123\n")
lua.execute("UIManager.openPanel('Home')")
gl = grant_lines()
check("id 123: ok=0 err=not a gem id, no asset call, cfg cleared to 0",
      len(gl) == 6 and " | chip=123 | q=? | slot=? | eff=? | " in gl[-1]
      and "ok=0 | err=not a gem id (3000001..3999999)" in gl[-1]
      and n("G.incCalls") == 4 and cfg_chip() == 0, str(gl[-1:]))
lua.execute("SimpleEvent.emit('tick')")

# ---- count does not go up -> ok=0, no save, cfg cleared ----
lua.execute("G.failInc = true")
write_cfg("chip=3210001\n")
lua.execute("UIManager.openPanel('Home')")
gl = grant_lines()
check("count did not go up: ok=0 err=gem count did not go up by 1, no save, cfg cleared to 0",
      len(gl) == 7 and " | chip=3210001 | q=2 | slot=1 | eff=1 | " in gl[-1]
      and " | before=0 | after=0 | delta=0 | dirty=1 | save=- | cleared=1 | ok=0 | err=gem count did not go up by 1" in gl[-1]
      and n("G.saveCalls") == 4 and cfg_chip() == 0, str(gl[-1:]))
lua.execute("G.failInc = false")
lua.execute("SimpleEvent.emit('tick')")

# ---- save error: chip stays in the bag, cfg cleared, no second grant ----
lua.execute("G.failSave = true")
write_cfg("chip=%d\n" % Q7)
lua.execute("UIManager.openPanel('Home')")
gl = grant_lines()
check("save error: ok=0 save=err, bag 0 -> 1, cleared=1, no retry",
      len(gl) == 8 and " | chip=3731001 | " in gl[-1]
      and " | before=0 | after=1 | delta=1 | dirty=1 | save=err | cleared=1 | ok=0 | err=saveGameData: " in gl[-1]
      and n("P._playerRole:getGemNum(3731001)") == 1 and cfg_chip() == 0
      and n("G.saveCalls") == 5, str(gl[-1:]))
lua.execute("G.failSave = false")
lua.execute("UIManager.openPanel('Home'); SimpleEvent.emit('tick')")
check("after save error: no second grant of 3731001 (bag still 1, 8 CHIP GRANT lines)",
      n("P._playerRole:getGemNum(3731001)") == 1 and n("G.incCalls") == 6
      and len(grant_lines()) == 8)

# ---- one order = one attempt: a failed order does not replay in a later session ----
TMP3 = TMP + "_3"
os.makedirs(TMP3, exist_ok=True)
for f in LOG_FILES:
    p = os.path.join(TMP3, f)
    if os.path.exists(p):
        os.remove(p)
Path(TMP3, "chipfilter.cfg").write_text("chip=3210001\n", encoding="utf-8", newline="\n")
lua3 = LuaRuntime(unpack_returned_tuples=True)
lua3.execute("TMPDIR = %r" % TMP3.replace("\\", "/"))
lua3.execute(SETUP)
lua3.execute("G.failInc = true")
lua3.execute(src)
lua3.execute("UIManager.openPanel('Home')")
log3 = lambda: Path(TMP3, "chipgrant.log").read_text(encoding="utf-8").splitlines()
g3l = [l for l in log3() if l.startswith("CHIP GRANT | ")]
check("session 1 count-fail: one ok=0 line with cleared=1, cfg back to chip=0",
      len(g3l) == 1 and " | cleared=1 | ok=0 | err=gem count did not go up by 1" in g3l[0]
      and "chip=0" in Path(TMP3, "chipfilter.cfg").read_text(encoding="utf-8"), str(g3l))
lua3b = LuaRuntime(unpack_returned_tuples=True)
lua3b.execute("TMPDIR = %r" % TMP3.replace("\\", "/"))
lua3b.execute(SETUP)
lua3b.execute(src)
lua3b.execute("UIManager.openPanel('Home'); SimpleEvent.emit('tick')")
g3b = lua3b.globals().G
check("session 2 (fresh chunk, same storage): the failed order does not fire again (1 line, 0 asset calls, 0 saves)",
      len([l for l in log3() if l.startswith("CHIP GRANT | ")]) == 1
      and int(g3b.incCalls) == 0 and int(g3b.saveCalls) == 0,
      "lines=%d inc=%s save=%s" % (len([l for l in log3() if l.startswith("CHIP GRANT | ")]), g3b.incCalls, g3b.saveCalls))

# ---- game not ready (D._gemConfig nil): CG WAIT once, order kept, next hook grants ----
TMP4 = TMP + "_4"
os.makedirs(TMP4, exist_ok=True)
for f in LOG_FILES:
    p = os.path.join(TMP4, f)
    if os.path.exists(p):
        os.remove(p)
Path(TMP4, "chipfilter.cfg").write_text("chip=%d\n" % Q2B, encoding="utf-8", newline="\n")
lua4 = LuaRuntime(unpack_returned_tuples=True)
lua4.execute("TMPDIR = %r" % TMP4.replace("\\", "/"))
lua4.execute(SETUP)
lua4.execute("G.cfgKeep = D._gemConfig; D._gemConfig = nil")
lua4.execute(src)
lua4.execute("UIManager.openPanel('Home'); SimpleEvent.emit('tick'); UIManager.openPanel('Shop')")
log4 = lambda: Path(TMP4, "chipgrant.log").read_text(encoding="utf-8").splitlines()
waits4 = [l for l in log4() if l.startswith("CG WAIT | ")]
check("not ready: no CHIP GRANT line, one CG WAIT (reason=D._gemConfig not ready), no asset call, order kept",
      len([l for l in log4() if l.startswith("CHIP GRANT | ")]) == 0 and len(waits4) == 1
      and " | chip=3231002 | reason=D._gemConfig not ready" in waits4[0]
      and int(lua4.eval("G.incCalls")) == 0
      and "chip=3231002" in Path(TMP4, "chipfilter.cfg").read_text(encoding="utf-8"), str(log4()))
lua4.execute("D._gemConfig = G.cfgKeep")
lua4.execute("SimpleEvent.emit('tick')")
gl4 = [l for l in log4() if l.startswith("CHIP GRANT | ")]
check("not ready -> ready: the next hook grants the kept order (before=0 after=1 ok=1, cfg cleared, 1 CG WAIT)",
      len(gl4) == 1 and " | where=emit | chip=3231002 | " in gl4[0]
      and " | before=0 | after=1 | delta=1 | dirty=1 | save=ok | cleared=1 | ok=1" in gl4[0]
      and int(lua4.eval("P._playerRole:getGemNum(3231002)")) == 1
      and "chip=0" in Path(TMP4, "chipfilter.cfg").read_text(encoding="utf-8")
      and len([l for l in log4() if l.startswith("CG WAIT | ")]) == 1, str(gl4))

# ---- bad cfg / missing cfg: no grant ----
n_before = len(grant_lines())
inc_before = n("G.incCalls")
write_cfg("chip=abc\n")
lua.execute("UIManager.openPanel('Home')")
write_cfg("# nothing here\n")
lua.execute("SimpleEvent.emit('tick')")
os.remove(CFG_PATH)
lua.execute("UIManager.openPanel('Home')")
check("bad cfg (chip=abc, no chip key, missing file): no grant, no log line",
      len(grant_lines()) == n_before and n("G.incCalls") == inc_before)

# ============ V6.30: del=<ids> + chip=<id> order ============
E7 = 3440025    # Restore shield HP by 2 for each enemy killed (Q4 Epic, Controller, weight 0)
U7C = 3740025   # Restore shield HP by 5 for each enemy killed (Q7 Ultimate, Controller)
U7E = 3710012   # Immune to the first 7 DMG ... (Q7 Ultimate, Emitter)


def del_lines():
    return [l for l in read_log("chipgrant.log") if l.startswith("CHIP DEL | ")]


def cfg_dels():
    p = Path(CFG_PATH)
    if not p.exists():
        return None
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("del="):
            out += [int(x) for x in line.split("=", 1)[1].split(",") if x.strip()]
    return out


# ---- del + chip in one order: dels first, then the grant, one save, cfg cleared ----
lua.execute("P._playerRole:changeGemNum(%d, 1); P._playerRole:changeGemNum(%d, 1)" % (U7E, U7C))
g0, d0 = len(grant_lines()), len(del_lines())
inc0, dec0, save0, remote0 = n("G.incCalls"), n("G.decCalls"), n("G.saveCalls"), n("G.remoteCalls")
ev0 = (n("G.newGemEvents"), n("G.dirtyEvents"), n("G.tasks"))
write_cfg("# chipfilter.cfg - test order\ndel=%d,%d\nchip=%d\n" % (U7E, U7C, E7))
lua.execute("SimpleEvent.emit('tick')")
dl = del_lines()
gl = grant_lines()
check("del+chip order: two CHIP DEL lines then one CHIP GRANT line, one save (remote+local)",
      len(dl) == d0 + 2 and len(gl) == g0 + 1 and n("G.saveCalls") == save0 + 1
      and n("G.remoteCalls") == remote0 + 1 and n("G.localCalls") == remote0 + 1,
      "del=%r grant=%r saves=%r" % (dl[d0:], gl[g0:], n("G.saveCalls")))
check("CHIP DEL 3710012: where=emit q=7 slot=1 eff=12 before=1 after=0 delta=-1 dirty=1 save=ok cleared=1 ok=1",
      len(dl) >= d0 + 2
      and " | where=emit | chip=3710012 | q=7 | slot=1 | eff=12 | " in dl[d0]
      and " | before=1 | after=0 | delta=-1 | dirty=1 | save=ok | cleared=1 | ok=1" in dl[d0], str(dl[d0:d0 + 1]))
check("CHIP DEL 3740025: where=emit q=7 slot=4 eff=25 before=1 after=0 delta=-1 dirty=1 save=ok cleared=1 ok=1",
      len(dl) >= d0 + 2
      and " | where=emit | chip=3740025 | q=7 | slot=4 | eff=25 | " in dl[d0 + 1]
      and " | before=1 | after=0 | delta=-1 | dirty=1 | save=ok | cleared=1 | ok=1" in dl[d0 + 1], str(dl[d0 + 1:d0 + 2]))
check("CHIP GRANT 3440025 (epic): where=emit q=4 slot=4 eff=25 before=0 after=1 delta=1 dirty=1 save=ok cleared=1 ok=1",
      len(gl) == g0 + 1
      and " | where=emit | chip=3440025 | q=4 | slot=4 | eff=25 | " in gl[-1]
      and " | before=0 | after=1 | delta=1 | dirty=1 | save=ok | cleared=1 | ok=1" in gl[-1], str(gl[-1:]))
check("bag after the order: 3710012=0, 3740025=0, 3440025=1",
      n("P._playerRole:getGemNum(3710012)") == 0 and n("P._playerRole:getGemNum(3740025)") == 0
      and n("P._playerRole:getGemNum(3440025)") == 1,
      "%r/%r/%r" % (n("P._playerRole:getGemNum(3710012)"), n("P._playerRole:getGemNum(3740025)"),
                     n("P._playerRole:getGemNum(3440025)")))
check("asset calls: 2 decreaseAssetNum (1, chip_merge), 3 increaseAssetNum in total, lockGem not called",
      n("G.decCalls") == dec0 + 2 and n("G.incCalls") == inc0 + 3
      and lua.eval("G.lastDec[1]") == U7C and n("G.lastDec[2]") == 1
      and lua.eval("G.lastDec[3]") == "chip_merge" and n("G.locked") == 0,
      "dec=%r inc=%r" % (n("G.decCalls"), n("G.incCalls")))
check("gem events: +1 gem.new.dirty (grant only), +3 gems.dirty, +4 GET_CHIP task steps (Q4 grant)",
      (n("G.newGemEvents"), n("G.dirtyEvents"), n("G.tasks")) == (ev0[0] + 1, ev0[1] + 3, ev0[2] + 4),
      "%r vs %r" % ((n("G.newGemEvents"), n("G.dirtyEvents"), n("G.tasks")), ev0))
check("phone cfg cleared to chip=0 with no del= lines", cfg_chip() == 0 and cfg_dels() == [],
      "%r %r" % (cfg_chip(), cfg_dels()))

# ---- runs once ----
lua.execute("UIManager.openPanel('Home'); SimpleEvent.emit('tick')")
check("del+chip idempotent: extra hooks keep 0/0/1, 1 save, 2 CHIP DEL + 1 CHIP GRANT lines",
      n("P._playerRole:getGemNum(3710012)") == 0 and n("P._playerRole:getGemNum(3440025)") == 1
      and n("G.saveCalls") == save0 + 1 and len(del_lines()) == d0 + 2 and len(grant_lines()) == g0 + 1)

# ---- del of a chip with count 0: that op fails, the grant still runs, one save ----
save1 = n("G.saveCalls")
write_cfg("del=%d\nchip=%d\n" % (U7C, E7))
lua.execute("SimpleEvent.emit('tick')")
dl = del_lines()
gl = grant_lines()
check("del count 0: CHIP DEL ok=0 err=gem count is 0 (nothing to remove), save=-, cleared=1",
      len(dl) == d0 + 3
      and " | chip=3740025 | q=7 | slot=4 | eff=25 | before=0 | after=- | delta=- | dirty=- | save=- | cleared=1 | ok=0 | err=gem count is 0 (nothing to remove)" in dl[-1],
      str(dl[-1:]))
check("del count 0 + grant: the grant still runs (3440025 1 -> 2 ok=1 save=ok), one save",
      len(gl) == g0 + 2
      and " | chip=3440025 | q=4 | slot=4 | eff=25 | before=1 | after=2 | delta=1 | dirty=1 | save=ok | cleared=1 | ok=1" in gl[-1]
      and n("G.saveCalls") == save1 + 1 and n("P._playerRole:getGemNum(3440025)") == 2, str(gl[-1:]))

# ---- a bad id anywhere refuses the whole order: nothing is touched ----
b0 = (n("G.decCalls"), n("G.incCalls"), n("G.saveCalls"))
d1, g1 = len(del_lines()), len(grant_lines())
write_cfg("del=%d\nchip=3449999\n" % E7)
lua.execute("SimpleEvent.emit('tick')")
check("bad grant id with a valid del: no chip touched (no dec/inc/save), only the bad CHIP GRANT ok=0, cfg cleared",
      (n("G.decCalls"), n("G.incCalls"), n("G.saveCalls")) == b0
      and n("P._playerRole:getGemNum(3440025)") == 2 and len(del_lines()) == d1 and len(grant_lines()) == g1 + 1
      and " | chip=3449999 | q=4 | slot=4 | eff=9999 | before=- | after=- | delta=- | dirty=- | save=- | cleared=1 | ok=0 | err=chip id not in live D._gemConfig" in grant_lines()[-1]
      and cfg_chip() == 0, str(grant_lines()[-1:]))
lua.execute("SimpleEvent.emit('tick')")

# ---- del only (chip=0): one chip removed, one save, cfg cleared ----
save2 = n("G.saveCalls")
write_cfg("del=%d\nchip=0\n" % E7)
lua.execute("SimpleEvent.emit('tick')")
check("del-only order: 3440025 2 -> 1 ok=1 save=ok cleared=1, one save, no new CHIP GRANT line",
      len(del_lines()) == d1 + 1
      and " | chip=3440025 | q=4 | slot=4 | eff=25 | before=2 | after=1 | delta=-1 | dirty=1 | save=ok | cleared=1 | ok=1" in del_lines()[-1]
      and n("P._playerRole:getGemNum(3440025)") == 1 and n("G.saveCalls") == save2 + 1
      and len(grant_lines()) == g1 + 1 and cfg_chip() == 0, str(del_lines()[-1:]))

# ---- not ready: del+chip order kept with one CG WAIT, the next hook runs it ----
lua.execute("P._playerRole:changeGemNum(%d, 1)" % U7C)
lua.execute("G.cfgKeep = D._gemConfig; D._gemConfig = nil")
write_cfg("del=%d\nchip=%d\n" % (U7C, E7))
lua.execute("SimpleEvent.emit('tick'); UIManager.openPanel('Home')")
waits = [l for l in read_log("chipgrant.log") if l.startswith("CG WAIT | ")]
check("not ready (del+chip): no CHIP lines, one CG WAIT with chip=del:3740025|chip:3440025, order kept",
      len(del_lines()) == d1 + 1 and len(grant_lines()) == g1 + 1 and len(waits) == 1
      and " | chip=del:3740025|chip:3440025 | reason=D._gemConfig not ready" in waits[0]
      and cfg_dels() == [U7C] and cfg_chip() == E7, str(waits) + repr(cfg_dels()))
lua.execute("D._gemConfig = G.cfgKeep")
lua.execute("SimpleEvent.emit('tick')")
check("not ready -> ready: the kept order removes 3740025 and adds 3440025 (1 -> 2), cfg cleared, still 1 CG WAIT",
      len(del_lines()) == d1 + 2 and len(grant_lines()) == g1 + 2
      and " | chip=3740025 | q=7 | slot=4 | eff=25 | before=1 | after=0 | delta=-1 | dirty=1 | save=ok | cleared=1 | ok=1" in del_lines()[-1]
      and " | chip=3440025 | q=4 | slot=4 | eff=25 | before=1 | after=2 | delta=1 | dirty=1 | save=ok | cleared=1 | ok=1" in grant_lines()[-1]
      and n("P._playerRole:getGemNum(3740025)") == 0 and n("P._playerRole:getGemNum(3440025)") == 2
      and cfg_chip() == 0 and len([l for l in read_log("chipgrant.log") if l.startswith("CG WAIT | ")]) == 1,
      str(del_lines()[-1:]) + str(grant_lines()[-1:]))

# ---- save error on a del+chip order: both lines ok=0 save=err, bag changed, cfg cleared, no replay ----
save3 = n("G.saveCalls")
lua.execute("P._playerRole:changeGemNum(%d, 1)" % U7C)
lua.execute("G.failSave = true")
write_cfg("del=%d\nchip=%d\n" % (U7C, E7))
lua.execute("SimpleEvent.emit('tick')")
check("save error on del+chip: CHIP DEL ok=0 save=err, CHIP GRANT ok=0 save=err, bag 3740025=0 and 3440025=3, cleared=1",
      len(del_lines()) == d1 + 3 and len(grant_lines()) == g1 + 3
      and " | chip=3740025 | q=7 | slot=4 | eff=25 | before=1 | after=0 | delta=-1 | dirty=1 | save=err | cleared=1 | ok=0 | err=saveGameData: " in del_lines()[-1]
      and " | chip=3440025 | q=4 | slot=4 | eff=25 | before=2 | after=3 | delta=1 | dirty=1 | save=err | cleared=1 | ok=0 | err=saveGameData: " in grant_lines()[-1]
      and "save boom" in del_lines()[-1] and "save boom" in grant_lines()[-1]
      and n("P._playerRole:getGemNum(3740025)") == 0 and n("P._playerRole:getGemNum(3440025)") == 3
      and n("G.saveCalls") == save3 + 1 and cfg_chip() == 0, str(del_lines()[-1:]) + str(grant_lines()[-1:]))
lua.execute("G.failSave = false")
lua.execute("SimpleEvent.emit('tick')")
check("after the save error the order is not replayed (no new lines, bag same)",
      len(del_lines()) == d1 + 3 and len(grant_lines()) == g1 + 3 and n("P._playerRole:getGemNum(3440025)") == 3)

# ---- bad del value: cfg is bad -> no op, no clear ----
write_cfg("del=abc\nchip=%d\n" % E7)
lua.execute("SimpleEvent.emit('tick')")
check("bad cfg del=abc: no op, no clear, no new line (same as chip=abc)",
      n("P._playerRole:getGemNum(3440025)") == 3 and len(del_lines()) == d1 + 3
      and len(grant_lines()) == g1 + 3 and cfg_chip() == E7)

# ---- the same order sent again right after the clear (no hook read chip=0 in between) ----
d2 = len(del_lines())
write_cfg("del=%d\nchip=0\n" % E7)
lua.execute("SimpleEvent.emit('tick')")
write_cfg("del=%d\nchip=0\n" % E7)
lua.execute("SimpleEvent.emit('tick')")
dl = del_lines()
check("same del-only order twice in a row (clear, then resend before any chip=0 hook): runs twice, not swallowed",
      len(dl) == d2 + 2
      and " | chip=3440025 | q=4 | slot=4 | eff=25 | before=3 | after=2 | delta=-1 | dirty=1 | save=ok | cleared=1 | ok=1" in dl[-2]
      and " | chip=3440025 | q=4 | slot=4 | eff=25 | before=2 | after=1 | delta=-1 | dirty=1 | save=ok | cleared=1 | ok=1" in dl[-1]
      and n("P._playerRole:getGemNum(3440025)") == 1, str(dl[-2:]))
os.remove(CFG_PATH)

print("--- chipgrant.log ---")
for l in read_log("chipgrant.log"):
    print(l)
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
