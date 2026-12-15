pcall(function() local f = io.open(UnityEngine.Application.persistentDataPath .. "/reveal.log", "a"); f:write("HOOK-REHEARSE-7f4a " .. tostring(os.time()) .. "\n"); f:close() end)
-- Flip-all patch: draw five when the Elite panel opens, apply only the tapped one.
-- Deployed at Android/data/com.cyberjoy.x3/files/patch.lua and run by the loader.
-- openPanel takes a panel class table, not a name string. Read the class id.
local function panelName(p, arg)
  local t = type(p) == "table" and p or arg
  if type(t) == "table" then
    for _, k in ipairs({ "id", "__cname", "name", "className" }) do
      local s = t[k]
      if type(s) == "string" or type(s) == "number" then return tostring(s) end
    end
  elseif type(t) == "string" then
    return t
  end
  return tostring(arg)
end

local function log(m)
  pcall(function()
    local f = io.open(UnityEngine.Application.persistentDataPath .. "/reveal.log", "a")
    f:write(tostring(m) .. "\n")
    f:close()
  end)
end

local function drawFive(self, cs)
  for i = 1, 5 do
    local w = self._rogueWidgets[i]
    if w and cs[i] then
      w:updateUI(cs[i], true)
      -- updateUI fills the face but leaves the back icon on top. The game's
      -- own showAllCards hides this child; do the same for all five.
      local back = w._imgIconBack
      if back and back.gameObject then back.gameObject:SetActive(false) end
    end
  end
end

local function reveal(self)
  local ok, err = pcall(function()
    local cs = BattleCore._playerSelf._battleRouge:randomCardsInPool(5, 1, true)
    self.rc = cs
    drawFive(self, cs)
  end)
  log("open five ok=" .. tostring(ok) .. " " .. tostring(err))
end

local function patchInstance(p, name)
  if type(p) ~= "table" or p.__rv then return end
  p.__rv = 1
  local R, S, A, I = p.randomCard, p.showCard, p.showAllCards, p.initUI

  -- A new hand: drop the old five, then draw a fresh five after initUI builds the widgets.
  p.initUI = function(self, ...)
    self.rc = nil
    self.rp = nil
    I(self, ...)
    reveal(self)
  end

  p.showCard = function(self, idx)
    self.rp = idx
    return S(self, idx)
  end

  p.randomCard = function(self)
    local cs, i = self.rc, self.rp
    if cs and i and cs[i] then
      local card = cs[i]
      self.rc = nil
      self.rp = nil
      BattleCore._playerSelf:selectRogueCard(card)
      if _G.P and _G.P._playerRecord then
        _G.P._playerRecord:recordEliteDrawCard(card)
      end
      table.insert(self._rougeIds, card)
      return card
    end
    return R(self)
  end

  -- The open animation can call showAllCards; keep the five faces after it.
  if A then
    p.showAllCards = function(self, ...)
      self.rp = nil
      local r = A(self, ...)
      if self.rc then drawFive(self, self.rc) end
      return r
    end
  end

  local n = type(p._rogueWidgets) == "table" and #p._rogueWidgets or -1
  log("panel patched " .. tostring(name) .. " widgets=" .. tostring(n))
  reveal(p)
end

local function wrapOpen()
  local U = _G.UIManager
  if type(U) ~= "table" or U.__rv then return end
  local OP = U.openPanel
  if type(OP) ~= "function" then return end
  U.__rv = true
  U.openPanel = function(name, ...)
    local ok, p = pcall(OP, name, ...)
    if not ok then
      log("panel error " .. tostring(name) .. " " .. tostring(p))
      error(p, 0)
    end
    -- One line for every panel, hit or miss: a miss can never be silent.
    local n = type(p) == "table" and type(p._rogueWidgets) == "table" and #p._rogueWidgets or -1
    local hit = type(p) == "table" and p._rogueWidgets ~= nil
    local state = "no"
    if hit then state = p.__rv and "already" or "yes" end
    log("panel seen " .. panelName(p, name) .. " widgets=" .. tostring(n) .. " patch=" .. state)
    if hit and not p.__rv then
      pcall(patchInstance, p, name)
    end
    return p
  end
  log("openPanel wrapped")
end

wrapOpen()

-- UIManager is assigned before its fields exist, so retry after every module load.
local R = _G.requireLua
if type(R) == "function" then
  _G.requireLua = function(name, ...)
    local m = R(name, ...)
    pcall(wrapOpen)
    return m
  end
end

log("hook ready")
