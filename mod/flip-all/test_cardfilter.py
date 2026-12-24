"""Headless test of the V6.30 card filter (no phone, no game files).

Run from the repo root with lupa:
    uv run --no-project --python 3.13 --with lupa python mod/flip-all/test_cardfilter.py

Loads the real mod chunk in a mock game environment and checks:
  - the control pool (no hook) does offer banned cards: the mock is sensitive
  - the BattleRougePool class returned by requireLua is wrapped before create
  - 300 level-up hands (n=3) hold no card of Beam, Thunder Core, Phantom Dart,
    Traction Field, Matrix Drone or Power Singularity, with no duplicate and no
    invalid id; n=1, n=4 and n=5 draws are filtered too; other weapons still appear
  - a forced randomFinalCards fallback (pool empty) is filtered too; the control fallback
    without the hook does return banned last cards
  - randomDeathDraw (the slot-type order, ids 1..3) still returns 1..3 with no nil
  - dropFromGroup called outside randomCardsInPool does NOT zero a banned weight
  - a draw error is re-raised and leaves the filter clean for the next draw
  - a pool instance made before the hook is wrapped on the next openPanel
  - cardfilter.log: CF READY (cfg=1, cards=264, ban_cards=118 from the repo 8.2.0 card
    table in kb/upgrades.json; the live count is the same ban_cards= field), one CF ROLL
    per draw, every ROLL has bad=0 and no banned id, first ROLL has pool=264 and cut=118
  - boot markers V6.30 in reveal.log
  - live-like layout (8.3.1): card _type is a 1..4 tier, _stage is a 1..3 unlock step and
    _belongWeapon is the weapon tree; the filter bans by _belongWeapon, CF READY shows
    ban_cards=118, by_belong=118, by_type=71, belong_hist with value 99, and 200 hands
    hold no banned-tree card while tier-4 cards of the other trees still appear
"""
import json
import os
import sys
import tempfile
from pathlib import Path

from lupa import LuaRuntime

HERE = Path(__file__).resolve().parent
SRC = HERE / "patch_flipall_v5.lua"
KB = HERE.parent.parent / "kb" / "upgrades.json"
TMP = os.environ.get("CF_TEST_DIR") or tempfile.mkdtemp(prefix="cf_test_")
os.makedirs(TMP, exist_ok=True)
for f in ("reveal.log", "elite_monitor.log", "ad_skip.log", "speedup.log", "cardfilter.log"):
    p = os.path.join(TMP, f)
    if os.path.exists(p):
        os.remove(p)

BAN_TYPES = (2, 4, 9, 11, 12, 13)
BAN_NAMES = ("Beam", "Thunder Core", "Phantom Dart", "Traction Field", "Matrix Drone", "Power Singularity")

up = json.loads(KB.read_text(encoding="utf-8"))["upgrades"]
cfg = {int(u["game_id"]): u for u in up}
banned_ids = sorted(i for i, u in cfg.items() if u["type"] in BAN_TYPES)
assert len(cfg) == 264 and len(banned_ids) == 118, (len(cfg), len(banned_ids))

cfg_lua = "{" + ",".join(
    "[%d]={_type=%d,_weight=%s}" % (i, u["type"], u["weight"] if u["weight"] is not None else 1)
    for i, u in sorted(cfg.items())) + "}"

src = SRC.read_text(encoding="utf-8")
lua = LuaRuntime(unpack_returned_tuples=True)

SETUP = r"""
UnityEngine = { Application = { persistentDataPath = TMPDIR } }
G = {}
D = {
  _battleRougeCardConfig = CFG_LUA,
  _battleGlobalConfig = { _battle_draw_weight = { [2] = 7500, [3] = 2000, [4] = 500 } },
  RougeType = { Level = 1, Elite = 2, Reborn = 3, FourSelect2 = 4, Level_Chip = 5 },
  RightCardType = { SVIP = 13011, SVIP11 = 13012 },
  SystemType = { MonthCard = 1 },
}
function D.isSystemUnlocked(_, v) return false end
P = { _playerRight = { isForever = function() return false end, isVIP = function() return false end } }

UIManager = { panels = {} }
function UIManager.openPanel(name, ...)
  local id = type(name) == "table" and name.id or tostring(name)
  local p = { id = id, __cname = id }
  UIManager.panels[id] = p
  return p
end
function UIManager.getPanel(name) return UIManager.panels[name] end

-- Mock BattleRougePool: a port of the decoded draw code (protos #41, #46, #53, #56, #58, #59).
local function newPoolClass()
  local cls = {}
  cls.__index = cls
  function cls:create(...)
    local o = setmetatable({}, cls)
    if o.ctor then o:ctor(...) end
    return o
  end
  function cls:ctor(player)
    self._battlePlayer = player
    self._stageStarNum = 4
    self._weaponSlotNum = 5
    -- Last card per weapon id 1..13 (the dump prints arrays with a leading None).
    self._weaponLastCard = { [1] = 102, [2] = 201, [3] = 303, [4] = 403, [5] = 501,
      [6] = 601, [7] = 701, [8] = 801, [9] = 901, [10] = 1001, [11] = 1101,
      [12] = 1201, [13] = 1301 }
    self._weaponSelectOrderList = { 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13 }
    self._weaponCardsPool = { 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13 }
    self._rogueCardsPool = {}
    self._rogueCardsOriginPool = {}
    self._selectedRougesMap = {}
    self._weaponRougeMap = {}
    for id in pairs(D._battleRougeCardConfig) do
      if id >= 100 then
        self._rogueCardsPool[#self._rogueCardsPool + 1] = id
        self._rogueCardsOriginPool[id] = 2
      end
    end
    table.sort(self._rogueCardsPool)
    for _, w in ipairs(self._weaponCardsPool) do self._weaponRougeMap[w] = 2 end
  end
  function cls:isWeaponCard(id) return type(id) == "number" and id <= 13 end
  function cls:isMaxStar(w) return false end
  function cls:getWeaponMultiply(w) return 1 end
  function cls:isGodWeapon(w) return false end
  function cls:isWeaponActive(w) return true end
  function cls:getWeaponStage(w)
    local s = self._weaponRougeMap[w]
    if not s then return 0, 0 end
    return math.ceil((s + 1) / self._stageStarNum), s % self._stageStarNum
  end
  function cls:getRogueSelectNum(id) return self._selectedRougesMap[id] or 0 end
  function cls:getWeaponIdByRogueId(id)
    local c = D._battleRougeCardConfig[id]
    return c and c._type or 0
  end
  function cls:createRougeDropGroup(level, wf)
    local ids, weights = {}, {}
    for _, w in ipairs(self._weaponCardsPool) do
      ids[#ids + 1] = w
      local base = D._battleRougeCardConfig[w]._weight
      if wf then base = wf(w, base) end
      weights[w] = base * self:getWeaponMultiply(w)
    end
    for _, id in ipairs(self._rogueCardsPool) do
      local bw = self:getWeaponIdByRogueId(id)
      local mult
      if not self:isWeaponActive(bw) then
        mult = 0
      elseif self:isGodWeapon(bw) then
        mult = self:getWeaponMultiply(bw)
      else
        local stage = self:getWeaponStage(bw)
        mult = self:getWeaponMultiply(bw) / (stage + 1)
      end
      local om = self._rogueCardsOriginPool[id] or 2
      local w = math.ceil(D._battleRougeCardConfig[id]._weight
        * (om - self:getRogueSelectNum(id)) * mult)
      ids[#ids + 1] = id
      weights[id] = w
    end
    return ids, weights
  end
  function cls:randomIndexByWeights(w)
    local total = 0
    local cum = {}
    for i = 1, #w do
      total = total + w[i]
      cum[#cum + 1] = total
    end
    if total <= 0 then return -1 end
    local r = math.random(1, total)
    for i = 1, #cum do
      if r <= cum[i] then return i end
    end
    return -1
  end
  function cls:dropFromGroup(ids, weights, filter)
    local arr = {}
    for i = 1, #ids do
      local id = ids[i]
      if (not filter) or filter(id) then
        arr[i] = weights[id] or 0
      else
        arr[i] = 0
      end
    end
    local idx = self:randomIndexByWeights(arr)
    if idx == -1 then return nil end
    return ids[idx]
  end
  function cls:randomFinalCards()
    local ids, weights = {}, {}
    for _, w in ipairs(self._weaponSelectOrderList) do
      if (not self:isMaxStar(w)) and self._weaponLastCard[w] then
        ids[#ids + 1] = w
        weights[w] = D._battleRougeCardConfig[w]._weight * self:getWeaponMultiply(w)
      end
    end
    local pick = self:dropFromGroup(ids, weights)
    if pick then return self._weaponLastCard[pick] end
    return self._weaponLastCard[1]
  end
  function cls:randomCardsInPool(n, choose, hasReplace, a4, a5)
    if G.raiseDraw then error("draw boom") end
    n = n or 3
    local ids, weights = self:createRougeDropGroup(a4, nil)
    for _, w in ipairs(self._weaponSelectOrderList) do
      if self:isMaxStar(w) then
        weights[w] = 0
      else
        local _, stars = self:getWeaponStage(w)
        weights[w] = self._stageStarNum - (stars or 0)
      end
    end
    local hand = {}
    for i = 1, n do
      local pick
      if not G.forceFallback then
        pick = self:dropFromGroup(ids, weights, function(id) return true end)
      end
      if pick == nil then
        hand[#hand + 1] = self:randomFinalCards()
      else
        hand[#hand + 1] = pick
        weights[pick] = 0
      end
    end
    if #hand >= 2 and BattleCore then
      for i = #hand, 2, -1 do
        local j = math.random(1, i)
        hand[i], hand[j] = hand[j], hand[i]
      end
    end
    self._rogueChoices = hand
    return hand
  end
  -- Slot-type order (proto #57): ids 1..3, weights 7500/2000/500, pick 3 and 2 zeroed.
  function cls:randomDeathDraw()
    local w = { [1] = 7500, [2] = 2000, [3] = 500 }
    local out = {}
    for i = 1, 5 do
      local pick = self:dropFromGroup({ 1, 2, 3 }, w)
      out[i] = pick
      if pick == 2 or pick == 3 then w[pick] = 0 end
    end
    G.deathW1 = w[1]
    return out
  end
  return cls
end

RawPoolClass = newPoolClass()   -- control: never passes through requireLua
PoolClass = newPoolClass()      -- game class returned by requireLua("BattleRougePool")
G.poolOrigDraw = PoolClass.randomCardsInPool
G.poolOrigDrop = PoolClass.dropFromGroup
G.rawClassDraw = RawPoolClass.randomCardsInPool
G.rawClassDrop = RawPoolClass.dropFromGroup

RougeClass = {}
RougeClass.__index = RougeClass
function RougeClass:create(...)
  local o = setmetatable({}, RougeClass)
  o:ctor(...)
  return o
end
function RougeClass:ctor(player)
  self._pool = _G.requireLua("BattleRougePool"):create(player)
  self._rogueChoices = nil
end
function RougeClass:randomCardsInPool(n, choose, hasReplace, a4, a5)
  local r = self._pool:randomCardsInPool(n, choose, hasReplace, a4, a5)
  self._rogueChoices = r
  return r
end
function RougeClass:randomDeathDraw()
  return self._pool:randomDeathDraw()
end

local function origRequireLua(name, ...)
  if name == "BattleRougePool" then return PoolClass end
  if name == "BattleRouge" then return RougeClass end
  return {}
end
requireLua = origRequireLua
"""

SIM = r"""
BAN_TYPES = { [2] = true, [4] = true, [9] = true, [11] = true, [12] = true, [13] = true }
math.randomseed(20261222)

-- 0. control: raw pool, no hook -> banned cards do appear
G.ctl = { hands = 200, badHands = 0, badCards = 0, types = {} }
local raw = RawPoolClass:create({})
for i = 1, G.ctl.hands do
  local h = raw:randomCardsInPool(3, 1, false, false, 0)
  local hit = false
  for j = 1, #h do
    local c = D._battleRougeCardConfig[h[j]]
    if c and BAN_TYPES[c._type] then
      G.ctl.badCards = G.ctl.badCards + 1
      G.ctl.types[c._type] = (G.ctl.types[c._type] or 0) + 1
      hit = true
    end
  end
  if hit then G.ctl.badHands = G.ctl.badHands + 1 end
end
G.ctlFb = 0
for i = 1, 100 do
  local c = D._battleRougeCardConfig[raw:randomFinalCards()]
  if c and BAN_TYPES[c._type] then G.ctlFb = G.ctlFb + 1 end
end

-- 1. battle start: BattleRouge is created through requireLua; its ctor requires
--    BattleRougePool through the wrapped requireLua and then calls :create
BattleCore = { _msId = 10001, _lastRougeSelectType = D.RougeType.Level,
  _lv = function(self) return 7 end }
local player = {}
local rouge = requireLua("BattleRouge"):create(player)
BattleCore._playerSelf = { _battleRouge = rouge }
G.hooked = (PoolClass.randomCardsInPool ~= G.poolOrigDraw)
  and (PoolClass.dropFromGroup ~= G.poolOrigDrop)

-- 2. 300 level-up hands, n=3
G.main = { hands = 300, badHands = 0, badCards = 0, dupHands = 0, wrongSize = 0,
  invalid = 0, seen = {}, weaponSeen = {}, firstNames = "" }
for i = 1, G.main.hands do
  local h = rouge:randomCardsInPool(3, 1, false, false, 0)
  if i == 1 then
    local nm = {}
    for j = 1, #h do nm[j] = tostring(h[j]) end
    G.main.firstHand = table.concat(nm, ",")
  end
  if #h ~= 3 then G.main.wrongSize = G.main.wrongSize + 1 end
  local seen, bad = {}, 0
  for j = 1, #h do
    local id = h[j]
    if seen[id] then G.main.dupHands = G.main.dupHands + 1 end
    seen[id] = true
    G.main.seen[id] = (G.main.seen[id] or 0) + 1
    local c = D._battleRougeCardConfig[id]
    if not c then
      G.main.invalid = G.main.invalid + 1
    elseif BAN_TYPES[c._type] then
      bad = bad + 1
    end
    if id <= 13 then G.main.weaponSeen[id] = (G.main.weaponSeen[id] or 0) + 1 end
  end
  if bad > 0 then
    G.main.badHands = G.main.badHands + 1
    G.main.badCards = G.main.badCards + bad
  end
end

-- 3. other hand sizes: n=1 (elite draw), n=4 (ad refresh), n=5 (preview)
G.sizes = {}
for _, n in ipairs({ 1, 4, 5 }) do
  local bad = 0
  for i = 1, 40 do
    local h = rouge:randomCardsInPool(n, 1, n == 1, false, 0)
    if #h ~= n then bad = bad + 1000 end
    for j = 1, #h do
      local c = D._battleRougeCardConfig[h[j]]
      if (not c) or BAN_TYPES[c._type] then bad = bad + 1 end
    end
  end
  G.sizes[n] = bad
end

-- 3b. forced randomFinalCards fallback: pool empty -> the fallback draw is filtered too
G.fallback = { hands = 200, bad = 0, nils = 0, wrongSize = 0 }
G.forceFallback = true
for i = 1, G.fallback.hands do
  local h = rouge:randomCardsInPool(3, 1, false, false, 0)
  if #h ~= 3 then G.fallback.wrongSize = G.fallback.wrongSize + 1 end
  for j = 1, 3 do
    local id = h[j]
    if id == nil then
      G.fallback.nils = G.fallback.nils + 1
    else
      local c = D._battleRougeCardConfig[id]
      if (not c) or BAN_TYPES[c._type] then G.fallback.bad = G.fallback.bad + 1 end
    end
  end
end
G.forceFallback = false

-- 4. death-draw slot order (ids 1..3, outside randomCardsInPool): still 1..3, no nil
G.death = { calls = 300, nils = 0, bad = 0, w1bad = 0, seen = {} }
for i = 1, G.death.calls do
  local out = rouge:randomDeathDraw()
  for j = 1, 5 do
    local v = out[j]
    if v == nil then
      G.death.nils = G.death.nils + 1
    elseif v < 1 or v > 3 then
      G.death.bad = G.death.bad + 1
    else
      G.death.seen[v] = (G.death.seen[v] or 0) + 1
    end
  end
  if G.deathW1 ~= 7500 then G.death.w1bad = G.death.w1bad + 1 end
end

-- 4b. a direct dropFromGroup call outside randomCardsInPool must NOT zero banned id 4
G.scope = { calls = 300, four = 0, changed = 0 }
for i = 1, G.scope.calls do
  local w = { [4] = 500, [601] = 500 }
  local pick = rouge._pool:dropFromGroup({ 4, 601 }, w)
  if pick == 4 then G.scope.four = G.scope.four + 1 end
  if w[4] ~= 500 then G.scope.changed = G.scope.changed + 1 end
end

-- 5. error path: re-raised, flag clean afterwards
G.raiseDraw = true
local ok1, e1 = pcall(function() return rouge:randomCardsInPool(3, 1, false, false, 0) end)
G.raiseDraw = false
G.err = { caught = (ok1 == false), msg = tostring(e1), afterOk = false, afterBad = 0 }
local okAfter, hAfter = pcall(function() return rouge:randomCardsInPool(3, 1, false, false, 0) end)
G.err.afterOk = okAfter
if okAfter then
  for j = 1, #hAfter do
    local c = D._battleRougeCardConfig[hAfter[j]]
    if c and BAN_TYPES[c._type] then G.err.afterBad = G.err.afterBad + 1 end
  end
end
local wAfter = { [4] = 500, [601] = 500 }
rouge._pool:dropFromGroup({ 4, 601 }, wAfter)
G.err.w4After = wAfter[4]

-- 6. instance fallback: pool from an unhooked class, attached to BattleCore,
--    then any openPanel triggers hookCardFilter
local raw2 = RawPoolClass:create({})
BattleCore = { _msId = 10002, _lastRougeSelectType = D.RougeType.Elite,
  _lv = function(self) return 9 end,
  _playerSelf = { _battleRouge = { _pool = raw2 } } }
UIManager.openPanel("BattlePanel")
G.inst = { wrapped = (raw2.randomCardsInPool ~= G.rawClassDraw)
  and (raw2.dropFromGroup ~= G.rawClassDrop)
  and (RawPoolClass.randomCardsInPool ~= G.rawClassDraw)
  and (RawPoolClass.dropFromGroup ~= G.rawClassDrop), bad = 0, wrongSize = 0 }
for i = 1, 100 do
  local h = raw2:randomCardsInPool(3, 1, false, false, 0)
  if #h ~= 3 then G.inst.wrongSize = G.inst.wrongSize + 1 end
  for j = 1, #h do
    local c = D._battleRougeCardConfig[h[j]]
    if (not c) or BAN_TYPES[c._type] then G.inst.bad = G.inst.bad + 1 end
  end
end
G.otherOk = type(requireLua("SomeOtherModule")) == "table"
"""

lua.execute("TMPDIR = %r" % TMP.replace("\\", "/"))
lua.execute("CFG_LUA = " + cfg_lua)
lua.execute(SETUP)
lua.execute(src)
lua.execute(SIM)
g = lua.globals()
G = g.G

rev = open(os.path.join(TMP, "reveal.log"), encoding="utf-8").read().splitlines()
cff = open(os.path.join(TMP, "cardfilter.log"), encoding="utf-8").read().splitlines()
ready = [l for l in cff if l.startswith("CF READY | ")]
rolls = [l for l in cff if l.startswith("CF ROLL | ")]
banned_set = set(banned_ids)

ok = True


def check(label, cond, detail=""):
    global ok
    print(("PASS" if cond else "FAIL"), label, detail if not cond else "")
    ok = ok and cond


def field(line, key, end=" | "):
    i = line.find(" | " + key + "=")
    if i < 0:
        return None
    s = i + len(" | " + key + "=")
    j = line.find(end, s)
    return line[s:] if j < 0 else line[s:j]


# ---- log checks ----
check("boot markers V6.30",
      any("cf wrapped V6.30" in l for l in rev)
      and any("openPanel wrapped V6.30" in l for l in rev)
      and any("ff wrapped V6.30" in l for l in rev)
      and any(l.startswith("hook ready V6.30 src=") for l in rev),
      str(rev[:8]))
check("READY lines: hook first, then module, then instance fallback",
      len(ready) >= 4 and " | where=hook | " in ready[0]
      and " | where=module | " in ready[1]
      and any(" | where=instance | " in l for l in ready),
      str(ready[:4]))
check("READY line: cfg=1 cards=264 ban_cards=118 (by_id=6, by_type=118), six names",
      " | cfg=1 | rcfg=0 | cards=264 | ban_cards=118 " in ready[0]
      and " | by_id=6 | by_belong=0 | by_eff=0 | by_type=118 | by_stage=0 | " in ready[0]
      and " | belong_hist=none | type_hist=1:" in ready[0]
      and "ban_types=2,4,9,11,12,13" in ready[0]
      and all(n in ready[0] for n in BAN_NAMES), ready[0] if ready else "none")

check("721 CF ROLL lines (300 main + 120 sizes + 200 fallback + 1 after error + 100 instance)",
      len(rolls) == 721, str(len(rolls)))
bad_lines = [l for l in rolls if " | bad=0" not in l or "badids=" in l]
check("every ROLL line has bad=0 and no badids", not bad_lines, str(bad_lines[:2]))
roll_banned = []
for l in rolls:
    ids = (field(l, "ids") or "").split(",")
    for v in ids:
        if v.isdigit() and int(v) in banned_set:
            roll_banned.append(l)
            break
check("every ROLL ids field holds no banned id", not roll_banned, str(roll_banned[:2]))
first = rolls[0] if rolls else ""
check("first ROLL: n=3 a2=1 rt=1 lv=7 ms=10001 pool=264 cut=118",
      " | n=3 | a2=1 | a3=false " in first and " | rt=1 | lv=7 | ms=10001 " in first
      and " | pool=264 | cut=118 " in first, first)
check("ROLL lines cover n=1, n=4, n=5",
      any(" | n=1 | " in l for l in rolls) and any(" | n=4 | " in l for l in rolls)
      and any(" | n=5 | " in l for l in rolls))
first_names = (field(first, "names") or "").split(";")
check("first ROLL names count equals ids count, no banned weapon name",
      len(first_names) == len((field(first, "ids") or "").split(","))
      and not any(n in BAN_NAMES for n in first_names), str(first_names))

# ---- Lua-side checks ----
ctl_bad = G.ctl.badHands
ctl_types = {int(k): int(v) for k, v in G.ctl.types.items()}
check("control (no hook): 200 hands offer banned cards, all 6 types; fallback offers them too",
      ctl_bad > 0 and all(ctl_types.get(t, 0) > 0 for t in BAN_TYPES) and G.ctlFb > 0,
      "badHands=%r types=%r ctlFb=%r" % (ctl_bad, ctl_types, G.ctlFb))
check("BattleRougePool class wrapped before create", G.hooked is True, str(G.hooked))

check("300 level-up hands: no banned card, no duplicate, size 3, valid ids",
      G.main.badHands == 0 and G.main.badCards == 0 and G.main.dupHands == 0
      and G.main.wrongSize == 0 and G.main.invalid == 0,
      "badHands=%r badCards=%r dup=%r size=%r invalid=%r" % (
          G.main.badHands, G.main.badCards, G.main.dupHands, G.main.wrongSize,
          G.main.invalid))
seen = {int(k): int(v) for k, v in G.main.seen.items()}
weap = {int(k): int(v) for k, v in G.main.weaponSeen.items()}
check("other weapons still appear: the 7 allowed weapon cards, no banned weapon card",
      all(weap.get(w, 0) > 0 for w in (1, 3, 5, 6, 7, 8, 10))
      and not any(weap.get(w, 0) > 0 for w in BAN_TYPES), str(weap))
check("variety kept: at least 120 distinct cards seen in 300 hands",
      len(seen) >= 120, str(len(seen)))

check("n=1, n=4, n=5 draws: 0 banned, right size",
      G.sizes[1] == 0 and G.sizes[4] == 0 and G.sizes[5] == 0,
      "1=%r 4=%r 5=%r" % (G.sizes[1], G.sizes[4], G.sizes[5]))

check("forced randomFinalCards fallback: 200 hands clean, no nil, size 3",
      G.fallback.bad == 0 and G.fallback.nils == 0 and G.fallback.wrongSize == 0,
      "bad=%r nils=%r size=%r" % (G.fallback.bad, G.fallback.nils, G.fallback.wrongSize))

death_seen = {int(k): int(v) for k, v in G.death.seen.items()}
check("randomDeathDraw: values 1..3 only, no nil, all 3 seen, weight 1 kept",
      G.death.nils == 0 and G.death.bad == 0 and G.death.w1bad == 0
      and all(death_seen.get(v, 0) > 0 for v in (1, 2, 3)),
      "nils=%r bad=%r w1bad=%r seen=%r" % (G.death.nils, G.death.bad, G.death.w1bad, death_seen))
check("dropFromGroup outside a draw: banned id 4 still picked, weight stays 500",
      G.scope.four > 0 and G.scope.changed == 0,
      "four=%r changed=%r" % (G.scope.four, G.scope.changed))

check("draw error re-raised, next draw clean, outside-draw weight kept after error",
      G.err.caught is True and "draw boom" in G.err.msg and G.err.afterOk is True
      and G.err.afterBad == 0 and G.err.w4After == 500,
      "caught=%r msg=%r afterOk=%r afterBad=%r w4=%r" % (
          G.err.caught, G.err.msg, G.err.afterOk, G.err.afterBad, G.err.w4After))

check("instance fallback: wrapped on openPanel, 100 hands clean",
      G.inst.wrapped is True and G.inst.bad == 0 and G.inst.wrongSize == 0,
      "wrapped=%r bad=%r size=%r" % (G.inst.wrapped, G.inst.bad, G.inst.wrongSize))
check("other requireLua modules still return their table", G.otherOk is True, str(G.otherOk))

# ---- live-like layout (8.3.1): card _type is a 1..4 tier, _stage is an unlock step,
# ---- _belongWeapon is the weapon tree, _addEffect is a card effect id ----
TMP_LIVE = os.path.join(TMP, "live")
os.makedirs(TMP_LIVE, exist_ok=True)
for f in ("reveal.log", "elite_monitor.log", "ad_skip.log", "speedup.log", "cardfilter.log"):
    p = os.path.join(TMP_LIVE, f)
    if os.path.exists(p):
        os.remove(p)
cfg_live = "{" + ",".join(
    "[%d]={_type=%d,_stage=1,_belongWeapon=%d,_weight=%s}" % (
        i, u["stage"], u["type"], u["weight"] if u["weight"] is not None else 1)
    for i, u in sorted(cfg.items())) + "}"
tree_hist = {}
for u in cfg.values():
    tree_hist[u["type"]] = tree_hist.get(u["type"], 0) + 1
tree_hist_str = ",".join("%s:%d" % (k, tree_hist[k]) for k in sorted(tree_hist, key=str))
SIM_LIVE = r"""
BAN_TYPES = { [2] = true, [4] = true, [9] = true, [11] = true, [12] = true, [13] = true }
BattleCore = { _msId = 10001, _lastRougeSelectType = 1, _lv = function() return 7 end }
local rouge = requireLua("BattleRouge"):create({})
BattleCore._playerSelf = { _battleRouge = rouge }
G.live = { hands = 200, bad = 0, wrongSize = 0, tier4seen = 0 }
for i = 1, G.live.hands do
  local h = rouge:randomCardsInPool(3, 1, false, false, 0)
  if #h ~= 3 then G.live.wrongSize = G.live.wrongSize + 1 end
  for j = 1, #h do
    local id = h[j]
    local c = D._battleRougeCardConfig[id]
    if (not c) or BAN_TYPES[c._belongWeapon] then G.live.bad = G.live.bad + 1 end
    if c and c._type == 4 then G.live.tier4seen = G.live.tier4seen + 1 end
  end
end
"""
lua2 = LuaRuntime(unpack_returned_tuples=True)
lua2.execute("TMPDIR = %r" % TMP_LIVE.replace("\\", "/"))
lua2.execute("CFG_LUA = " + cfg_live)
lua2.execute(SETUP)
lua2.execute(src)
lua2.execute(SIM_LIVE)
G2 = lua2.globals().G
rev2 = open(os.path.join(TMP_LIVE, "reveal.log"), encoding="utf-8").read().splitlines()
cff2 = open(os.path.join(TMP_LIVE, "cardfilter.log"), encoding="utf-8").read().splitlines()
ready2 = [l for l in cff2 if l.startswith("CF READY | ")]
rolls2 = [l for l in cff2 if l.startswith("CF ROLL | ")]
check("live-like layout: boot markers V6.30",
      any("cf wrapped V6.30" in l for l in rev2)
      and any(l.startswith("hook ready V6.30 src=") for l in rev2), str(rev2[:6]))
check("live-like layout: READY has ban_cards=118, by_id=6, by_belong=118 (the rule), by_type=71 (tier 2+4 cards, not the rule)",
      bool(ready2) and " | cfg=1 | rcfg=0 | cards=264 | ban_cards=118 " in ready2[0]
      and " | by_id=6 | by_belong=118 | by_eff=0 | by_type=71 | by_stage=0 | " in ready2[0],
      ready2[0] if ready2 else "none")
check("live-like layout: belong_hist is the weapon tree (incl. 99:3), type_hist is the 1..4 tier (1:139,2:59,3:54,4:12)",
      bool(ready2) and (" | belong_hist=%s | type_hist=1:139,2:59,3:54,4:12" % tree_hist_str) in ready2[0],
      ready2[0] if ready2 else "none")
check("live-like layout: 200 hands hold no banned-tree card (Beam included), size 3, tier-4 cards of other trees still appear",
      G2.live.bad == 0 and G2.live.wrongSize == 0 and len(rolls2) == 200
      and G2.live.tier4seen > 0,
      "bad=%r size=%r rolls=%r tier4=%r" % (G2.live.bad, G2.live.wrongSize, len(rolls2), G2.live.tier4seen))
bad2 = [l for l in rolls2 if " | bad=0" not in l or "badids=" in l]
check("live-like layout: every ROLL line has bad=0", not bad2, str(bad2[:2]))
roll2_banned = []
for l in rolls2:
    for v in (field(l, "ids") or "").split(","):
        if v.isdigit() and cfg[int(v)]["type"] in BAN_TYPES:
            roll2_banned.append(l)
            break
check("live-like layout: every ROLL ids field holds no banned-tree id", not roll2_banned, str(roll2_banned[:2]))

# ---- V6.30 cardfilter.cfg: ban set read from app storage, refresh without reload ----
TMP_CFG = os.path.join(TMP, "cfg")
os.makedirs(TMP_CFG, exist_ok=True)
for f in ("reveal.log", "elite_monitor.log", "ad_skip.log", "speedup.log", "cardfilter.log", "cardfilter.cfg"):
    p = os.path.join(TMP_CFG, f)
    if os.path.exists(p):
        os.remove(p)
cfg_path = os.path.join(TMP_CFG, "cardfilter.cfg")
with open(cfg_path, "w", encoding="utf-8", newline="\n") as f:
    f.write("# test cfg\ntrees=4,9,11,12,13\ncards=101\n")
SIM_CFG = r"""
BattleCore = { _msId = 10001, _lastRougeSelectType = 1, _lv = function() return 7 end }
local rouge = requireLua("BattleRouge"):create({})
BattleCore._playerSelf = { _battleRouge = rouge }
G.cfg = { hands = 150, bad = 0, beam = 0, card101 = 0, wrongSize = 0 }
for i = 1, G.cfg.hands do
  local h = rouge:randomCardsInPool(3, 1, false, false, 0)
  if #h ~= 3 then G.cfg.wrongSize = G.cfg.wrongSize + 1 end
  for j = 1, #h do
    local id = h[j]
    local c = D._battleRougeCardConfig[id]
    if id == 101 then G.cfg.card101 = G.cfg.card101 + 1 end
    if (not c) or c._type == 4 or c._type == 9 or c._type == 11 or c._type == 12 or c._type == 13 then
      G.cfg.bad = G.cfg.bad + 1
    end
    if c and c._type == 2 then G.cfg.beam = G.cfg.beam + 1 end
  end
end
UIManager.openPanel("BattlePanel")
"""
lua3 = LuaRuntime(unpack_returned_tuples=True)
lua3.execute("TMPDIR = %r" % TMP_CFG.replace("\\", "/"))
lua3.execute("CFG_LUA = " + cfg_lua)
lua3.execute(SETUP)
lua3.execute(src)
lua3.execute(SIM_CFG)
G3 = lua3.globals().G
rev3 = open(os.path.join(TMP_CFG, "reveal.log"), encoding="utf-8").read().splitlines()
cff3 = open(os.path.join(TMP_CFG, "cardfilter.log"), encoding="utf-8").read().splitlines()
ready3 = [l for l in cff3 if l.startswith("CF READY | ")]
rolls3 = [l for l in cff3 if l.startswith("CF ROLL | ")]
check("cfg file: boot READY shows trees 4,9,11,12,13 + card 101, ban_cards=99, by_type=98, cfg_src=file",
      any("cf wrapped V6.30" in l for l in rev3) and bool(ready3)
      and " | where=hook | cfg=1 | rcfg=0 | cards=264 | ban_cards=99 | by_id=6 | by_belong=0 | by_eff=0 | by_type=98 | by_stage=0 | " in ready3[0]
      and " | ban_types=4,9,11,12,13 | ban_names=Thunder Core;Phantom Dart;Traction Field;Matrix Drone;Power Singularity | " in ready3[0]
      and " | cfg_src=file | ban_ids=101" in ready3[0],
      ready3[0] if ready3 else "none")
check("cfg file: 150 hands hold no tree 4/9/11/12/13 card and no card 101, Beam cards appear, every ROLL bad=0",
      G3.cfg.bad == 0 and G3.cfg.card101 == 0 and G3.cfg.beam > 0 and G3.cfg.wrongSize == 0
      and len(rolls3) == 150 and all((" | bad=0" in l and "badids=" not in l) for l in rolls3),
      "bad=%r c101=%r beam=%r size=%r rolls=%r" % (G3.cfg.bad, G3.cfg.card101, G3.cfg.beam,
                                                     G3.cfg.wrongSize, len(rolls3)))

# empty config: every card allowed, picked up on the next panel open without a reload
with open(cfg_path, "w", encoding="utf-8", newline="\n") as f:
    f.write("trees=\ncards=\n")
SIM_CFG2 = r"""
UIManager.openPanel("Home")
BattleCore = { _msId = 10001, _lastRougeSelectType = 1, _lv = function() return 7 end }
local rouge = requireLua("BattleRouge"):create({})
BattleCore._playerSelf = { _battleRouge = rouge }
G.cfg2 = { hands = 100, beam = 0, oldban = 0, wrongSize = 0 }
for i = 1, G.cfg2.hands do
  local h = rouge:randomCardsInPool(3, 1, false, false, 0)
  if #h ~= 3 then G.cfg2.wrongSize = G.cfg2.wrongSize + 1 end
  for j = 1, #h do
    local c = D._battleRougeCardConfig[h[j]]
    if c and c._type == 2 then G.cfg2.beam = G.cfg2.beam + 1 end
    if c and (c._type == 4 or c._type == 9 or c._type == 11 or c._type == 12 or c._type == 13) then
      G.cfg2.oldban = G.cfg2.oldban + 1
    end
  end
end
"""
lua3.execute(SIM_CFG2)
G3 = lua3.globals().G
cff3 = open(os.path.join(TMP_CFG, "cardfilter.log"), encoding="utf-8").read().splitlines()
ready3 = [l for l in cff3 if l.startswith("CF READY | ")]
rolls3 = [l for l in cff3 if l.startswith("CF ROLL | ")]
cfg3 = [l for l in cff3 if l.startswith("CF CFG | ")]
check("cfg empty: no reload, CF CFG trees=none cards=none, READY where=cfg ban_cards=0 ban_types=none cfg_src=file",
      any(" | src=file | trees=none | cards=none" in l for l in cfg3)
      and " | where=cfg | cfg=1 | rcfg=0 | cards=264 | ban_cards=0 | by_id=0 | by_belong=0 | by_eff=0 | by_type=0 | by_stage=0 | " in ready3[-1]
      and " | ban_types=none | ban_names=none | " in ready3[-1]
      and " | cfg_src=file | ban_ids=none" in ready3[-1],
      (cfg3[-1:] + ready3[-1:]))
check("cfg empty: 100 hands draw Beam and the other five former trees again, every ROLL bad=0",
      G3.cfg2.beam > 0 and G3.cfg2.oldban > 0 and G3.cfg2.wrongSize == 0
      and all((" | bad=0" in l and "badids=" not in l) for l in rolls3[-100:]),
      "beam=%r oldban=%r size=%r rolls=%r" % (G3.cfg2.beam, G3.cfg2.oldban,
                                               G3.cfg2.wrongSize, len(rolls3[-100:])))

# unreadable config: fall back to the six-tree default and log src=bad
with open(cfg_path, "w", encoding="utf-8", newline="\n") as f:
    f.write("not a config\n")
SIM_CFG3 = r"""
BAN_TYPES = { [2] = true, [4] = true, [9] = true, [11] = true, [12] = true, [13] = true }
UIManager.openPanel("Shop")
BattleCore = { _msId = 10001, _lastRougeSelectType = 1, _lv = function() return 7 end }
local rouge = requireLua("BattleRouge"):create({})
BattleCore._playerSelf = { _battleRouge = rouge }
G.cfg3 = { hands = 120, bad = 0, wrongSize = 0 }
for i = 1, G.cfg3.hands do
  local h = rouge:randomCardsInPool(3, 1, false, false, 0)
  if #h ~= 3 then G.cfg3.wrongSize = G.cfg3.wrongSize + 1 end
  for j = 1, #h do
    local c = D._battleRougeCardConfig[h[j]]
    if (not c) or BAN_TYPES[c._type] then G.cfg3.bad = G.cfg3.bad + 1 end
  end
end
"""
lua3.execute(SIM_CFG3)
G3 = lua3.globals().G
cff3 = open(os.path.join(TMP_CFG, "cardfilter.log"), encoding="utf-8").read().splitlines()
ready3 = [l for l in cff3 if l.startswith("CF READY | ")]
rolls3 = [l for l in cff3 if l.startswith("CF ROLL | ")]
cfg3 = [l for l in cff3 if l.startswith("CF CFG | ")]
check("cfg bad: CF CFG src=bad trees=2,4,9,11,12,13, READY where=cfg ban_cards=118 cfg_src=bad",
      any(" | src=bad | trees=2,4,9,11,12,13 | cards=none" in l for l in cfg3)
      and " | where=cfg | cfg=1 | rcfg=0 | cards=264 | ban_cards=118 | by_id=6 | by_belong=0 | by_eff=0 | by_type=118 | by_stage=0 | " in ready3[-1]
      and " | ban_types=2,4,9,11,12,13 | ban_names=Beam;Thunder Core;Phantom Dart;Traction Field;Matrix Drone;Power Singularity | " in ready3[-1]
      and " | cfg_src=bad | ban_ids=none" in ready3[-1],
      (cfg3[-1:] + ready3[-1:]))
check("cfg bad: 120 hands hold no banned-tree card, every ROLL bad=0",
      G3.cfg3.bad == 0 and G3.cfg3.wrongSize == 0
      and all((" | bad=0" in l and "badids=" not in l) for l in rolls3[-120:]),
      "bad=%r size=%r rolls=%r" % (G3.cfg3.bad, G3.cfg3.wrongSize, len(rolls3[-120:])))

print("--- cardfilter.log (first 3 lines) ---")
for l in cff[:3]:
    print(l)
print("--- live-like cardfilter.log (first line) ---")
print(cff2[0] if cff2 else "none")
print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
