"""Headless test of the V6.30 battle fast-forward bypass (carried from V6.24; no phone, no game files).

Run from the repo root with lupa:
    uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_fastforward.py

Loads the real mod chunk in a mock game environment and checks:
  - the paywall call openPanel('RightCardPanel', 'Battle', cb) is intercepted: the shop
    openPanel is NOT called; the wrapper resumes with pauseBattle(false, true), then calls
    dealSpeedUp/revertSpeedUp and the BattlePanel updateFaster arrow
  - a second tap toggles back with revertSpeedUp
  - both name forms work: string and class table with id='RightCardPanel'
  - other opens (other channel, no callback, other panel, no BattleView, missing functions)
    pass through to the real openPanel and toggle nothing
  - pauseBattle error: logged as FF ERR, the call goes to the real openPanel (shop as stock)
  - dealSpeedUp error: the shop stays closed, the line says ok=0 with err=deal:...
  - getPanel empty: the arrow still updates through the cached BattlePanel
  - a name lookup that throws: FF ERR where=intercept, the real openPanel still runs
  - speedup.log gets one FF READY per battle open and one FF line per toggle
"""
import os
import sys
import tempfile
from pathlib import Path

from lupa import LuaRuntime

HERE = Path(__file__).resolve().parent
SRC = HERE / "patch_flipall_v5.lua"
TMP = os.environ.get("FF_TEST_DIR") or tempfile.mkdtemp(prefix="ff_test_")
os.makedirs(TMP, exist_ok=True)
for f in ("reveal.log", "elite_monitor.log", "ad_skip.log", "speedup.log"):
    p = os.path.join(TMP, f)
    if os.path.exists(p):
        os.remove(p)

src = SRC.read_text(encoding="utf-8")
lua = LuaRuntime(unpack_returned_tuples=True)

SETUP = r"""
UnityEngine = { Application = { persistentDataPath = TMPDIR } }
D = {
  RightCardType = { SVIP = 13011, SVIP11 = 13012 },
  SystemType = { MonthCard = 1 },
}
G = { svip = false, month = true, events = {}, openCalls = {}, dealCalls = 0,
      revertCalls = 0, arrowCalls = 0, getPanelCalls = 0, raiseDeal = false }
function D.isSystemUnlocked(_, v) return G.month end

P = {
  _playerRight = { isForever = function(self, t) return t == D.RightCardType.SVIP and G.svip or false end },
}

BattlePanelProto = {}
function BattlePanelProto:updateFaster(on)
  G.arrowCalls = G.arrowCalls + 1
  G.arrowOn = on
end

UIManager = { panels = {} }
function UIManager.openPanel(name, ...)
  local id = type(name) == "table" and name.id or tostring(name)
  G.openCalls[#G.openCalls + 1] = tostring(id)
  if id == "BattlePanel" then
    local p = setmetatable({ id = "BattlePanel", __cname = "BattlePanel",
      _btnFaster = {}, _goFasterOpen = {} }, { __index = BattlePanelProto })
    UIManager.panels["BattlePanel"] = p
    return p
  end
  return { id = id, __cname = id }
end
function UIManager.getPanel(name)
  G.getPanelCalls = G.getPanelCalls + 1
  return UIManager.panels[name]
end

RCClass = { id = "RightCardPanel" }

BattleView = {
  _battleCore = { pauseBattle = function(self, pause, flag) table.insert(G.events, "pause:" .. tostring(pause)) end },
  _targetTimeScale = 1,
  _timeScale = 1,
  _speedNormalTimeScale = 1,
  _speedUpTimeScale = 2,
}
function BattleView:isSpeedUp() return self._targetTimeScale ~= self._speedNormalTimeScale end
function BattleView:dealSpeedUp()
  if G.raiseDeal then error("deal boom") end
  G.dealCalls = G.dealCalls + 1
  table.insert(G.events, "deal")
  self._targetTimeScale = self._speedUpTimeScale
end
function BattleView:revertSpeedUp()
  G.revertCalls = G.revertCalls + 1
  table.insert(G.events, "revert")
  self._targetTimeScale = self._speedNormalTimeScale
end
"""

SIM = r"""
G.firstCb = function() table.insert(G.events, "cb") end

-- 0. boot markers, and a battle panel open fills the cache
UIManager.openPanel("BattlePanel")

-- 1. first tap: string name -> shop stays closed, fight resumes, speed on, arrow on
G.openBefore = #G.openCalls
G.r1 = UIManager.openPanel("RightCardPanel", "Battle", G.firstCb)
G.after1 = { openDelta = #G.openCalls - G.openBefore, r1 = G.r1,
  deal = G.dealCalls, revert = G.revertCalls, arrow = G.arrowOn, arrowN = G.arrowCalls,
  ev = table.concat(G.events, ",") }

-- 2. second tap: was speed on -> resume, revert, arrow off
G.events = {}
G.openBefore = #G.openCalls
G.r2 = UIManager.openPanel("RightCardPanel", "Battle", G.firstCb)
G.after2 = { openDelta = #G.openCalls - G.openBefore, r2 = G.r2,
  deal = G.dealCalls, revert = G.revertCalls, arrow = G.arrowOn, arrowN = G.arrowCalls,
  ev = table.concat(G.events, ",") }

-- 3. class-table name form (id='RightCardPanel') also intercepts
G.events = {}
G.openBefore = #G.openCalls
G.r3 = UIManager.openPanel(RCClass, "Battle", G.firstCb)
G.after3 = { openDelta = #G.openCalls - G.openBefore, deal = G.dealCalls, arrow = G.arrowOn }

-- 4. pass-throughs: other channel, battle channel without cb, nil cb, other panel name,
--    no BattleView, BattleView without dealSpeedUp
G.evPT0 = table.concat(G.events, ",")
G.dealPT0 = G.dealCalls
G.revertPT0 = G.revertCalls
G.arrowPT0 = G.arrowCalls
G.openBefore = #G.openCalls
UIManager.openPanel("RightCardPanel", "Main", G.firstCb)
UIManager.openPanel("RightCardPanel", "Battle")
UIManager.openPanel(RCClass, "Battle", nil)
UIManager.openPanel("OtherPanel", "Battle", G.firstCb)
G.savedBV = BattleView
BattleView = nil
UIManager.openPanel("RightCardPanel", "Battle", G.firstCb)
BattleView = G.savedBV
G.savedDeal = BattleView.dealSpeedUp
BattleView.dealSpeedUp = nil
UIManager.openPanel("RightCardPanel", "Battle", G.firstCb)
BattleView.dealSpeedUp = G.savedDeal
G.afterPT = { openDelta = #G.openCalls - G.openBefore, ev0 = G.evPT0,
  ev1 = table.concat(G.events, ","), deal = G.dealCalls - G.dealPT0,
  revert = G.revertCalls - G.revertPT0, arrow = G.arrowCalls - G.arrowPT0 }

-- 5. pauseBattle throws: FF ERR, the call goes to the real openPanel, no toggle, no arrow
G.savedPause = BattleView._battleCore.pauseBattle
BattleView._battleCore.pauseBattle = function() error("pause boom") end
G.deal0 = G.dealCalls
G.revert0 = G.revertCalls
G.arrow0 = G.arrowCalls
G.ev0 = table.concat(G.events, ",")
G.openBefore = #G.openCalls
UIManager.openPanel("RightCardPanel", "Battle", G.firstCb)
G.afterPause = { openDelta = #G.openCalls - G.openBefore, deal = G.dealCalls - G.deal0,
  revert = G.revertCalls - G.revert0, arrow = G.arrowCalls - G.arrow0,
  ev = table.concat(G.events, ",") == G.ev0 }
BattleView._battleCore.pauseBattle = G.savedPause

-- 6. dealSpeedUp throws (from speed off): shop still stays closed, ok=0 with err=deal:...
BattleView._targetTimeScale = BattleView._speedNormalTimeScale
BattleView._timeScale = 1
G.raiseDeal = true
G.events = {}
G.openBefore = #G.openCalls
G.r6 = UIManager.openPanel("RightCardPanel", "Battle", G.firstCb)
G.after6 = { openDelta = #G.openCalls - G.openBefore, r6 = G.r6, arrow = G.arrowOn,
  ev = table.concat(G.events, ",") }
G.raiseDeal = false

-- 7. the failed deal left speed off
G.finalUp = BattleView:isSpeedUp()

-- 8. getPanel empty: the arrow still updates through the cached BattlePanel
UIManager.panels["BattlePanel"] = nil
G.events = {}
G.openBefore = #G.openCalls
G.r7 = UIManager.openPanel("RightCardPanel", "Battle", G.firstCb)
G.after7 = { openDelta = #G.openCalls - G.openBefore, r7 = G.r7, arrow = G.arrowOn }

-- 9. a class-table name whose id throws: FF ERR where=intercept, the real openPanel
--    runs, no toggle, no arrow, no crash
G.idThrows = 1
G.badName = setmetatable({}, { __index = function()
  if G.idThrows > 0 then G.idThrows = G.idThrows - 1; error("id boom") end
  return nil
end })
G.arrow0 = G.arrowCalls
G.openBefore = #G.openCalls
G.r8 = UIManager.openPanel(G.badName, "Battle", G.firstCb)
G.after8 = { openDelta = #G.openCalls - G.openBefore, r8 = G.r8, arrow = G.arrowCalls - G.arrow0 }

-- 10. a non-battle panel open is untouched
G.openBefore = #G.openCalls
UIManager.openPanel("HomePage")
G.passHome = #G.openCalls - G.openBefore
"""

lua.execute("TMPDIR = %r" % TMP.replace("\\", "/"))
lua.execute(SETUP)
lua.execute(src)
lua.execute(SIM)
g = lua.globals()
G = g.G

rev = open(os.path.join(TMP, "reveal.log"), encoding="utf-8").read().splitlines()
fflog = open(os.path.join(TMP, "speedup.log"), encoding="utf-8").read().splitlines()
ready = [l for l in fflog if l.startswith("FF READY | ")]
toggles = [l for l in fflog if l.startswith("FF | ")]
errs = [l for l in fflog if l.startswith("FF ERR | ")]
adlog = os.path.join(TMP, "ad_skip.log")
ad_has = os.path.exists(adlog) and os.path.getsize(adlog) > 0

ok = True


def check(label, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), label, detail if not cond else "")
    ok = ok and cond


check("boot markers V6.30",
      any("ff wrapped V6.30" in l for l in rev)
      and any("openPanel wrapped V6.30" in l for l in rev)
      and any(l.startswith("hook ready V6.30 src=") for l in rev),
      str(rev[:8]))
check("one FF READY line for the BattlePanel open",
      len(ready) == 1 and "svip=0" in ready[0] and "month=1" in ready[0]
      and "btnFaster=1" in ready[0] and "arrowGo=1" in ready[0], str(ready))
check("no ad_skip.log lines written", not ad_has)

check("tap 1: returns nil, shop NOT opened, resume then deal, arrow on",
      G.r1 is None and G.after1.openDelta == 0
      and G.after1.deal == 1 and G.after1.revert == 0
      and G.after1.arrow is True and G.after1.arrowN == 1
      and G.after1.ev == "pause:false,deal", str(G.after1))
check("tap 1 line: on=1 was=false svip=0 month=1, dealSpeedUp:1, arrow=1 bp=1, ok=1, no cb field",
      len(toggles) >= 1 and " | on=1 | was=false | svip=0 | month=1 | toggle=" in toggles[0]
      and "toggle=dealSpeedUp:1" in toggles[0] and "arrow=1 | bp=1" in toggles[0]
      and " | ok=1" in toggles[0] and " cb=" not in toggles[0] and "err=" not in toggles[0],
      toggles[0] if toggles else "none")

check("tap 2: shop NOT opened, resume then revert, arrow off",
      G.r2 is None and G.after2.openDelta == 0
      and G.after2.deal == 1 and G.after2.revert == 1
      and G.after2.arrow is False and G.after2.arrowN == 2
      and G.after2.ev == "pause:false,revert", str(G.after2))
check("tap 2 line: on=0 was=true revertSpeedUp:1 ok=1",
      len(toggles) >= 2 and " | on=0 | was=true | " in toggles[1]
      and "toggle=revertSpeedUp:1" in toggles[1] and " | ok=1" in toggles[1],
      toggles[1] if len(toggles) > 1 else "none")

check("class-table name (id=RightCardPanel) intercepts: deal, arrow on",
      G.after3.openDelta == 0 and G.after3.deal == 2 and G.after3.arrow is True, str(G.after3))

check("6 other opens pass through to the real openPanel",
      G.afterPT.openDelta == 6, str(G.afterPT))
check("pass-through opens toggle nothing",
      G.afterPT.ev0 == G.afterPT.ev1 and G.afterPT.deal == 0
      and G.afterPT.revert == 0 and G.afterPT.arrow == 0, str(G.afterPT))

check("pauseBattle error: FF ERR where=pause, shop opens as stock, no toggle, no arrow",
      G.afterPause.openDelta == 1 and G.afterPause.deal == 0 and G.afterPause.revert == 0
      and G.afterPause.arrow == 0 and G.afterPause.ev is True
      and " | where=pause | err=" in errs[0] and "pause boom" in errs[0],
      " ".join("%s=%r" % (k, G.afterPause[k]) for k in
               ("openDelta", "deal", "revert", "arrow", "ev")) + " " + str(errs))

check("dealSpeedUp error: shop stays closed, ok=0 with err=deal:...deal boom, arrow=1",
      G.r6 is None and G.after6.openDelta == 0 and G.after6.arrow is True
      and G.after6.ev == "pause:false"
      and " | on=1 | " in toggles[3]
      and "toggle=dealSpeedUp:0" in toggles[3] and "arrow=1" in toggles[3]
      and " | ok=0 | err=deal:" in toggles[3] and "deal boom" in toggles[3],
      toggles[3] if len(toggles) > 3 else str(toggles))
check("failed deal left speed off", G.finalUp is False, str(G.finalUp))
check("getPanel empty: arrow still updates through the cached BattlePanel",
      G.r7 is None and G.after7.openDelta == 0 and G.after7.arrow is True
      and " | on=1 | " in toggles[4] and "arrow=1 | bp=1" in toggles[4]
      and " | ok=1" in toggles[4], toggles[4] if len(toggles) > 4 else str(toggles))
check("intercept error: FF ERR where=intercept, real openPanel runs, no toggle, no arrow",
      G.r8 is not None and G.after8.openDelta == 1 and G.after8.arrow == 0
      and G.r8 is not None
      and " | where=intercept | err=" in errs[1] and "id boom" in errs[1],
      "openDelta=%r arrow=%r r8=%r errs=%r" % (G.after8.openDelta, G.after8.arrow,
      G.r8 is not None, errs))
check("HomePage open passes through", G.passHome == 1, str(G.passHome))
check("5 toggle lines, 2 FF ERR lines, 1 FF READY line",
      len(toggles) == 5 and len(errs) == 2 and len(ready) == 1,
      "toggles=%d errs=%d ready=%d" % (len(toggles), len(errs), len(ready)))

print("--- speedup.log ---")
for l in fflog:
    print(l)
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
