-- Headless test of patch.lua through UIManager.openPanel.
-- Run from the mod folder with LuaJIT or Lua 5.1: it needs no game files.
local shows, faces, backs, selected, recorded = {}, {}, {}, {}, {}
local drawN = 0

local function widget(i)
  return {
    _imgIconBack = { gameObject = { SetActive = function(_, v) backs[i] = v end } },
    updateUI = function(_, card, face) shows[i] = card faces[i] = face end,
  }
end

local cls = { id = "BattleChoiceTurnTablePanel" }
cls.initUI = function(self, index)
  self._index = index
  self._maxDrawNum = 1
  self._rougeIds = {}
  self._rogueWidgets = { widget(1), widget(2), widget(3), widget(4), widget(5) }
end
cls.stockDraws = 0
cls.randomCard = function(self) cls.stockDraws = cls.stockDraws + 1 return "STOCK" end
cls.showCard = function(self, idx) return self:randomCard() end
cls.showAllCards = function(self) return "STOCKALL" end

BattleCore = { _playerSelf = {
  _battleRouge = { randomCardsInPool = function(self, n, a, b)
    drawN = drawN + 1
    return { "c1", "c2", "c3", "c4", "c5" }
  end },
  selectRogueCard = function(self, card) table.insert(selected, card) end,
} }
P = { _playerRecord = { recordEliteDrawCard = function(self, card) table.insert(recorded, card) end } }

-- Capture the patch log in memory so the test can read every line.
local logs = {}
local realOpen = io.open
io.open = function(path, mode)
  if type(path) == "string" and path:match("reveal%.log$") then
    return {
      write = function(_, s) table.insert(logs, tostring(s)) end,
      close = function() end,
    }
  end
  return realOpen(path, mode)
end
UnityEngine = { Application = { persistentDataPath = "/fake" } }

_G.UIManager = {
  openPanel = function(name, ...)
    if name == "PlainPanel" then return {} end
    local p = setmetatable({}, { __index = cls })
    cls.initUI(p, ...)
    return p
  end,
}

dofile("patch.lua")

local ok = true
local function check(name, cond)
  print((cond and "PASS " or "FAIL ") .. name)
  if not cond then ok = false end
end

local function allFive(t, want)
  for i = 1, 5 do
    local v = type(want) == "table" and want[i] or want
    if t[i] ~= v then return false end
  end
  return true
end

local function saw(prefix)
  for _, s in ipairs(logs) do
    if s:find(prefix, 1, true) then return true end
  end
  return false
end

check("hook logs its start", saw("hook ready"))
logs = {}
UIManager.openPanel("PlainPanel")
check("a panel miss is logged by name", saw("panel seen PlainPanel widgets=-1 patch=no"))

logs = {}
local p = UIManager.openPanel("BattleChoiceTurnTablePanel", 1)
check("instance patched", p.__rv == 1)
check("the hit is logged with the widget count", saw("panel seen BattleChoiceTurnTablePanel widgets=5 patch=yes"))
check("the patched line is logged", saw("panel patched BattleChoiceTurnTablePanel widgets=5"))
check("five widgets show c1..c5 after open", allFive(shows, { "c1", "c2", "c3", "c4", "c5" }))
check("all five faces requested", allFive(faces, true))
check("all five backs hidden", allFive(backs, false))
check("nothing selected at open", #selected == 0)

-- a re-open (ad refresh) must draw a new five
shows = {}
p:initUI(2)
check("re-open draws five again", drawN == 2 and allFive(shows, { "c1", "c2", "c3", "c4", "c5" }))
check("re-open clears the pick", p.rp == nil)

-- the open animation must not erase the five faces
shows = {}
p:showAllCards()
check("showAllCards keeps the five faces", allFive(shows, { "c1", "c2", "c3", "c4", "c5" }))

p:showCard(4)
check("only c4 selected", #selected == 1 and selected[1] == "c4")
check("only c4 recorded", #recorded == 1 and recorded[1] == "c4")
check("stock randomCard never used", cls.stockDraws == 0)

P = nil
p:showCard(1)
check("nil P falls back to stock", cls.stockDraws == 1)

print(ok and "ALL PASS" or "FAILURES")
os.exit(ok and 0 or 1)
