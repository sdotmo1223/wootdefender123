-- Flip-all v2: reveal five + write card NAMES on the panel + log offer meta
-- (rogueDrawType per slot, ad-draw availability, select-all state).
-- Record/paint only: no state changes, no save content. Ends with a call
-- statement => implicit nil return. Deploy exactly like v1 (guest encode -> uid.bin).
local function log(m)
  pcall(function()
    local f = io.open(UnityEngine.Application.persistentDataPath .. "/reveal.log", "a")
    f:write(tostring(m) .. "\n")
    f:close()
  end)
end

local function nameOf(c)
  if type(c) ~= "table" then return "?" end
  local ok, n = pcall(function()
    if c._nameSid and type(SID) == "table" then return tostring(SID[c._nameSid]) end
    if type(c.getName) == "function" then return tostring(c:getName()) end
    return nil
  end)
  if ok and n and n ~= "nil" then return n end
  local ok2, i = pcall(function() return tostring(c._id or c.id or "?") end)
  if ok2 then return "id:" .. i end
  return "?"
end

local function drawFive(self, cs)
  if not cs then return end
  for i = 1, 5 do
    local w = self._rogueWidgets[i]
    if w and cs[i] then
      w:updateUI(cs[i], true)
      local back = w._imgIconBack
      if back and back.gameObject then back.gameObject:SetActive(false) end
    end
  end
end

local function tip(self, s)
  -- the panel's own spare tip node; put the name strip on screen
  pcall(function()
    local t = self._tmpTip
    if not t then return end
    if t.text ~= nil then t.text = s return end
    if t.SetString then t:SetString(s) return end
    local go = t.gameObject
    local comp = go and (go:GetComponent("UnityEngine.UI.Text, UnityEngine.UI") or go:GetComponent("Text"))
    if comp and comp.text ~= nil then comp.text = s end
  end)
end

local function reveal(self)
  local ok, err = pcall(function()
    local cs = BattleCore._playerSelf._battleRouge:randomCardsInPool(5, 1, true)
    self.rc = cs
    drawFive(self, cs)
    -- names on screen
    local names = {}
    for i = 1, 5 do names[i] = i .. ":" .. nameOf(cs and cs[i]) end
    tip(self, table.concat(names, "  "))
    -- offer meta log: slot types, extra-draw availability, select-all state
    pcall(function()
      local rdt = self._rogueDrawType
      local types = {}
      if type(rdt) == "table" then for i = 1, 6 do types[i] = tostring(rdt[i]) end end
      local adn = BattleCore._playerSelf._battleRouge:getLeftAdDrawNum()
      local sa = "no"
      if self._tfSelectAll then
        local go = self._tfSelectAll.gameObject or self._tfSelectAll
        sa = tostring(go and go.activeSelf)
      end
      log("offer meta slots=" .. table.concat(types, ",") .. " adDraw=" .. tostring(adn)
        .. " adNum=" .. tostring(self._adNum) .." drawIdx=" .. tostring(self._drawIdxType)
        .. " selectAll=" .. sa)
      log("offer names " .. table.concat(names, " | "))
    end)
  end)
  log("open five ok=" .. tostring(ok) .. " " .. tostring(err))
end

local function patchInstance(p, name)
  if type(p) ~= "table" or p.__rv then return end
  p.__rv = 1
  local R, S, A, I = p.randomCard, p.showCard, p.showAllCards, p.initUI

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
    if not ok then error(p, 0) end
    if type(p) == "table" and p._rogueWidgets ~= nil and not p.__rv then
      pcall(patchInstance, p, name)
    end
    return p
  end
  log("openPanel wrapped v2")
end

wrapOpen()

local RL = _G.requireLua
if type(RL) == "function" then
  _G.requireLua = function(name, ...)
    local m = RL(name, ...)
    pcall(wrapOpen)
    return m
  end
end

log("hook ready v2")
