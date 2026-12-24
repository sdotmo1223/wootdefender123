"""Headless test of the V6.30 ad-skip hook (carried from V6.23/V6.24; no phone, no game files).

Run from the repo root with lupa:
    uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_adskip.py

Loads the real mod chunk in a mock game environment and checks:
  - Client.tryStartAd is wrapped; native tryStartRewardAd/ShowRewardedAd is never reached
  - reward callback fires, _finishCallback is cleared, WATCH_AD task and finished.ad fire
  - _meta.totalRewardAdWatchCount and _records[adId] move by 1
  - colon call (C:tryStartAd) and 3-arg battle call (closeCb stays out of _finishCallback)
  - PlayerAd.tryStartRewardAd backstop works
  - SimpleEvent 'ad.ready' false cannot hide the flag from listeners or leave it false
  - openPanel forces C._isAdReady before the original openPanel runs
  - missing/broken PlayerAd never falls through to the original or a real ad
  - ad_skip.log lines carry ad name/id, counters and resource deltas
"""
import os
import sys
import tempfile
from pathlib import Path

from lupa import LuaRuntime

HERE = Path(__file__).resolve().parent
SRC = HERE / "patch_flipall_v5.lua"
TMP = os.environ.get("ADSKIP_TEST_DIR") or tempfile.mkdtemp(prefix="adskip_test_")
os.makedirs(TMP, exist_ok=True)
for f in ("reveal.log", "elite_monitor.log", "ad_skip.log"):
    p = os.path.join(TMP, f)
    if os.path.exists(p):
        os.remove(p)

src = SRC.read_text(encoding="utf-8")
lua = LuaRuntime(unpack_returned_tuples=True)

SETUP = r"""
UnityEngine = { Application = { persistentDataPath = TMPDIR } }
SID = {}

D = {
  AdType = {
    Refresh_Rogue = 1, Rogue_Death_Draw = 2, Mission_Double = 3, Shop_Ad_Gold = 6,
    Shop_Ad_Draw_Purple = 7, Shop_Ad_Draw_Gold = 8, AdSweep = 9, AdStamina = 10,
    AdLottery = 15,
  },
  ResType = {
    coin = 10001, diamond = 10002, energy = 10003, exp = 10004, key_purple = 10005,
    key_gold = 10006, flipboard_coin = 10107, arena_ticket = 10012,
  },
  TaskType = { WATCH_AD = 12 },
}

SimpleEvent = { _h = {} }
function SimpleEvent.on(name, fn)
  local t = SimpleEvent._h[name]
  if not t then t = {}; SimpleEvent._h[name] = t end
  t[#t + 1] = fn
end
function SimpleEvent.emit(name, ...)
  local t = SimpleEvent._h[name]
  if t then for i = 1, #t do t[i](...) end end
end

taskWatches = 0
TaskHelper = {}
function TaskHelper:increaseTaskValue(tt)
  if tt == D.TaskType.WATCH_AD then taskWatches = taskWatches + 1 end
end

nativeAdShows = 0
ADManager = {}
function ADManager.ShowRewardedAd(adId) nativeAdShows = nativeAdShows + 1 end

assets = { [10001] = 1000, [10002] = 50, [10003] = 100 }

local PA = {}
PA.__index = PA
function PA:onFinishRewardAd(adId)
  self._meta.totalRewardAdWatchCount = (self._meta.totalRewardAdWatchCount or 0) + 1
  self:onFinishAd(adId)
end
function PA:onFinishAd(adId)
  self._records[adId] = (self._records[adId] or 0) + 1
  TaskHelper.increaseTaskValue(TaskHelper, D.TaskType.WATCH_AD)
  local cb = self._finishCallback
  if cb then cb() end
  self._finishCallback = nil
  SimpleEvent.emit("finished.ad", adId)
end
function PA:tryStartRewardAd(adId, cb)
  self._finishCallback = cb
  ADManager.ShowRewardedAd(adId)   -- must never run under the hook
  return true
end

P = {
  _playerAsset = { getAssetNum = function(self, id) return assets[id] or 0 end },
  _playerAd = setmetatable({
    _meta = { totalRewardAdWatchCount = 5 },
    _records = {},
    _finishCallback = nil,
  }, PA),
}

nativeAdCalls = 0
C = {
  _isAdReady = false,
  _isShowAdConfirmPanel = true,
  _watchingAd = false,
  tryStartAd = function(adId, cb, closeCb)
    nativeAdCalls = nativeAdCalls + 1
    return "orig"
  end,
}

panelChecks = {}
UIManager = {
  openPanel = function(name)
    panelChecks[#panelChecks + 1] = { name = tostring(name), ready = C._isAdReady }
    return { __cname = tostring(name), id = tostring(name) }
  end
}
"""

lua.execute("TMPDIR = %r" % TMP.replace("\\", "/"))
lua.execute(SETUP)
lua.execute(src)

SIM = r"""
G = { goldCb = 0, stamCb = 0, closeCb = 0, battleWatch = 0, capLeft = 1, capGiven = 0 }
function G.goldCbFn()
  G.goldCb = G.goldCb + 1
  assets[10001] = assets[10001] + 500
end
function G.stamCbFn()
  G.stamCb = G.stamCb + 1
  assets[10003] = assets[10003] + 5
end
function G.closeCbFn()
  G.closeCb = G.closeCb + 1
end
function G.capCbFn()
  if G.capLeft > 0 then
    G.capLeft = G.capLeft - 1
    G.capGiven = G.capGiven + 1
    assets[10001] = assets[10001] + 500
  end
end

-- battle panel reward is granted by the game's own finished.ad listener
SimpleEvent.on("finished.ad", function(adId)
  if adId == 2 then G.battleWatch = G.battleWatch + 1 end
end)

-- 1. normal dot call (2 args), like AdButtonWidget / PurchaseCoinsWidget
G.r1 = C.tryStartAd(6, G.goldCbFn)
G.after1 = { cb1 = G.goldCb, rec = P._playerAd._records[6], fc = P._playerAd._finishCallback }

-- 2. colon call form
G.r2 = C:tryStartAd(10, G.stamCbFn)
G.after2 = { cb2 = G.stamCb, rec = P._playerAd._records[10], fc = P._playerAd._finishCallback }

-- 3. battle panel 3-arg call: cb nil, closeCb is NOT the finish callback
G.r3 = C.tryStartAd(2, nil, G.closeCbFn)
G.after3 = { closeCb = G.closeCb, battleWatch = G.battleWatch, fc = P._playerAd._finishCallback,
             rec = P._playerAd._records[2] }

-- 4. backstop: direct PlayerAd.tryStartRewardAd
G.r4 = P._playerAd:tryStartRewardAd(10, G.stamCbFn)
G.after4 = { cb2 = G.stamCb, rec = P._playerAd._records[10] }

-- 5. no callback at all
G.r5 = C.tryStartAd(6)
G.after5 = { rec = P._playerAd._records[6], fc = P._playerAd._finishCallback }

-- 6. game-side cap: the callback grants only while capLeft > 0; wrapper must not add more
C.tryStartAd(6, G.capCbFn)
C.tryStartAd(6, G.capCbFn)
G.after6 = { capLeft = G.capLeft, capGiven = G.capGiven, rec = P._playerAd._records[6] }

-- 7. ad.ready(false): the native handler clears the flag BEFORE it emits; listeners must see true
C._isAdReady = false
G.readySeen = nil
SimpleEvent.on("ad.ready", function() G.readySeen = C._isAdReady end)
SimpleEvent.emit("ad.ready", "false")
G.readyAfterEvent = C._isAdReady

-- 8. openPanel forces the flag before OP runs
C._isAdReady = false
UIManager.openPanel("BattleChoiceUpgradePanel")
G.readyAfterOpen = C._isAdReady
G.panelReadyAtOP = panelChecks[#panelChecks].ready

-- 9. missing P._playerAd: no original call, no ad, no reward
G.pa = P._playerAd
local coinsBefore = assets[10001]
P._playerAd = nil
local beforeNative = nativeAdCalls
C.tryStartAd(10, G.stamCbFn)
G.fallbackNative = nativeAdCalls - beforeNative
G.fallbackCb = G.stamCb
G.fallbackCoins = assets[10001] - coinsBefore

-- 10. broken PlayerAd (no onFinishRewardAd): backstop returns true, no native ad
P._playerAd = G.pa
local savedFinish = G.pa.onFinishRewardAd
G.pa.onFinishRewardAd = false
G.r10 = G.pa:tryStartRewardAd(10, G.stamCbFn)
G.brokenNative = nativeAdCalls - beforeNative
G.brokenCb = G.stamCb
G.pa.onFinishRewardAd = savedFinish
"""

lua.execute(SIM)
g = lua.globals()
G = g.G
P = g.P

rev = open(os.path.join(TMP, "reveal.log"), encoding="utf-8").read().splitlines()
mon = open(os.path.join(TMP, "elite_monitor.log"), encoding="utf-8").read().splitlines()
log = open(os.path.join(TMP, "ad_skip.log"), encoding="utf-8").read().splitlines()
skips = [l for l in log if l.startswith("SKIP | ")]
fallbacks = [l for l in log if l.startswith("FALLBACK | ")]
errs = [l for l in log if l.startswith("ERR | ")]

ok = True


def check(label, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), label, detail if not cond else "")
    ok = ok and cond


check("boot markers V6.30",
      any("adskip wrapped V6.30" in l for l in rev)
      and any("openPanel wrapped V6.30" in l for l in rev)
      and any(l.startswith("hook ready V6.30 src=") for l in rev),
      str(rev[:8]))
check("boot monitor v6.27", any(l.startswith("EV=BOOT | v=6.28") for l in mon), str(mon[:3]))
check("no native ad show", g.nativeAdShows == 0, str(g.nativeAdShows))
check("original Client.tryStartAd never called", g.nativeAdCalls == 0, str(g.nativeAdCalls))
check("7 claims logged, 2 fallbacks, 0 errors",
      len(skips) == 7 and len(errs) == 0 and len(fallbacks) == 2,
      "skips=%d fallbacks=%d errs=%d" % (len(skips), len(fallbacks), len(errs)))

check("claim 1: gold cb fired, record=1, callback cleared",
      G.after1.cb1 == 1 and G.after1.rec == 1 and G.after1.fc is None, str(G.after1))
check("claim 1 log: Shop_Ad_Gold(6) watch 5->6 rec 0->1 +500 coin",
      "ad=Shop_Ad_Gold(6)" in skips[0] and "via=C." in skips[0] and "cb=1" in skips[0]
      and "watch=5->6" in skips[0] and "rec=0->1" in skips[0]
      and "10001/coin:1000->1500(+500)" in skips[0] and "ok=1" in skips[0], skips[0])

check("claim 2 colon call: stamina cb fired, record=1, callback cleared",
      G.after2.cb2 == 1 and G.after2.rec == 1 and G.after2.fc is None, str(G.after2))
check("claim 2 log: AdStamina(10) via=C: watch 6->7 +5 energy",
      "ad=AdStamina(10)" in skips[1] and "via=C:" in skips[1] and "cb=1" in skips[1]
      and "watch=6->7" in skips[1] and "rec=0->1" in skips[1]
      and "10003/energy:100->105(+5)" in skips[1], skips[1])

check("claim 3 battle 3-arg: closeCb not called, callback nil, finished.ad fired",
      G.after3.closeCb == 0 and G.after3.fc is None and G.after3.rec == 1
      and G.after3.battleWatch == 1, str(G.after3))
check("claim 3 log: Rogue_Death_Draw(2) cb=0 res=none",
      "ad=Rogue_Death_Draw(2)" in skips[2] and "cb=0" in skips[2]
      and "watch=7->8" in skips[2] and "rec=0->1" in skips[2]
      and "res=none" in skips[2], skips[2])

check("claim 4 backstop: PA callback fired, record=2",
      G.after4.cb2 == 2 and G.after4.rec == 2, str(G.after4))
check("claim 4 log: via=PA watch 8->9 rec 1->2 +5 energy",
      "via=PA" in skips[3] and "ad=AdStamina(10)" in skips[3]
      and "watch=8->9" in skips[3] and "rec=1->2" in skips[3]
      and "10003/energy:105->110(+5)" in skips[3], skips[3])

check("claim 5 no-cb: record=2, callback nil",
      G.after5.rec == 2 and G.after5.fc is None, str(G.after5))
check("claim 5 log: cb=0 watch 9->10 rec 1->2 res=none",
      "ad=Shop_Ad_Gold(6)" in skips[4] and "cb=0" in skips[4]
      and "watch=9->10" in skips[4] and "rec=1->2" in skips[4]
      and "res=none" in skips[4], skips[4])

check("claim 6 cap: callback granted once, wrapper added nothing",
      G.after6.capLeft == 0 and G.after6.capGiven == 1 and G.after6.rec == 4, str(G.after6))
check("claim 6 logs: first +500, second res=none, both counted",
      "10001/coin:1500->2000(+500)" in skips[5] and "res=none" in skips[6]
      and "watch=10->11" in skips[5] and "watch=11->12" in skips[6]
      and "rec=2->3" in skips[5] and "rec=3->4" in skips[6], skips[5] + " || " + skips[6])

check("ad.ready false: listener saw true, flag stays true",
      G.readySeen is True and G.readyAfterEvent is True,
      "%s %s" % (G.readySeen, G.readyAfterEvent))
check("openPanel forces ready before OP", G.panelReadyAtOP is True and G.readyAfterOpen is True,
      "%s %s" % (G.panelReadyAtOP, G.readyAfterOpen))
check("watch total 5 -> 12", P._playerAd._meta.totalRewardAdWatchCount == 12,
      str(P._playerAd._meta.totalRewardAdWatchCount))
check("task WATCH_AD count 7", g.taskWatches == 7, str(g.taskWatches))
check("missing PlayerAd fallback: orig not called, no ad, no reward",
      G.fallbackNative == 0 and G.fallbackCb == 2 and G.fallbackCoins == 0,
      "%s %s %s" % (G.fallbackNative, G.fallbackCb, G.fallbackCoins))
check("missing PlayerAd log: FALLBACK action=noop",
      len(fallbacks) == 2 and "ad=10" in fallbacks[0] and "why=no_playerAd" in fallbacks[0]
      and "action=noop" in fallbacks[0], str(fallbacks))
check("broken PlayerAd backstop: no orig call, returns true, no callback",
      G.brokenNative == 0 and G.brokenCb == 2 and G.r10 is True,
      "%s %s %s" % (G.brokenNative, G.brokenCb, G.r10))
check("broken PlayerAd log: FALLBACK why=no_finish action=noop",
      len(fallbacks) == 2 and "via=PA" in fallbacks[1] and "why=no_finish" in fallbacks[1]
      and "action=noop" in fallbacks[1], str(fallbacks))

print("--- ad_skip.log ---")
for l in log:
    print(l)
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
