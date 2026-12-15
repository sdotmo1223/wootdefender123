-- Fallback flip-all: patch the class table via requireLua instead of (or alongside)
-- the openPanel return. Used only if the primary craft runs but the panel stays 1/5
-- (openPanel wrap raced the panel class). Ends with a call statement => implicit nil
-- return (no save propagation). Encode on the guest clone exactly like the primary.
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
  log("fb open five ok=" .. tostring(ok) .. " " .. tostring(err))
end

local function patchClass(C, name)
  if type(C) ~= "table" or C.__rvfb then return end
  C.__rvfb = true
  local I, S, R, A = C.initUI, C.showCard, C.randomCard, C.showAllCards
  if type(I) == "function" then
    C.initUI = function(self, ...)
      self.rc = nil
      self.rp = nil
      I(self, ...)
      reveal(self)
    end
  end
  if type(S) == "function" then
    C.showCard = function(self, idx)
      self.rp = idx
      return S(self, idx)
    end
  end
  if type(R) == "function" then
    C.randomCard = function(self)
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
  end
  if type(A) == "function" then
    C.showAllCards = function(self, ...)
      self.rp = nil
      local r = A(self, ...)
      if self.rc then drawFive(self, self.rc) end
      return r
    end
  end
  log("fb class patched " .. tostring(name))
end

-- Hook the module loader: whenever the TurnTable class file is (re)required, patch the class table itself.
local FB_DONE = false
local R = _G.requireLua
if type(R) == "function" then
  _G.requireLua = function(name, ...)
    local m = R(name, ...)
    if not FB_DONE and type(name) == "string" and string.find(name, "BattleChoiceTurnTablePanel") then
      if type(m) == "table" then
        FB_DONE = true
        pcall(patchClass, m, name)
      end
    end
    return m
  end
end

-- Keep the instance-side net too (cheap, __rv-guarded): if openPanel still exists, wrap it.
local function wrapOpen()
  local U = _G.UIManager
  if type(U) ~= "table" or U.__rv then return end
  local OP = U.openPanel
  if type(OP) ~= "function" then return end
  U.__rv = true
  U.openPanel = function(name, ...)
    local ok, p = pcall(OP, name, ...)
    if not ok then error(p, 0) end
    if type(p) == "table" and p._rogueWidgets ~= nil and not p.__rv then
      pcall(patchClass, p, name)
    end
    return p
  end
  log("fb openPanel wrapped")
end
pcall(wrapOpen)

log("fb hook ready")
