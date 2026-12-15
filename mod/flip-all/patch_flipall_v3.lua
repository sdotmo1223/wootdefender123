-- Flip-all v3 = v2 (elite five reveal + names + offer meta)
--                + ANNIVERSARY FLIPBOARD reveal ("All Assemble" grid):
--                  dumps every slot's reward + the big-reward (role skin) index
--                  + claimIdx, from the client-side model at panel open and after
--                  each selection. Record-only; nil return; pcall-guarded.
local function log(m)
  pcall(function()
    local f = io.open(UnityEngine.Application.persistentDataPath .. "/reveal.log", "a")
    f:write(tostring(m) .. "\n")
    f:close()
  end)
end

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

local function serItem(it)
  if type(it) ~= "table" then return tostring(it) end
  local parts = {}
  for k, v in pairs(it) do
    if type(v) ~= "table" then parts[#parts + 1] = tostring(k) .. "=" .. tostring(v) end
  end
  table.sort(parts)
  return "{" .. table.concat(parts, ",") .. "}"
end

-- ============ ELITE (from v2) ============
local NAME_MAP = {
  [507] = "Field Expansion", [601] = "Powerful Blast", [607] = "Shotgun Barrage",
  [1001] = "Electro Boost", [1202] = "Rapid Barrage",
}
local CARD_SHAPE_LOGGED = false
local function nameOf(c)
  if type(c) == "number" then
    local n = NAME_MAP[c]
    if n then return n end
    local okS, s = pcall(function()
      return type(SID) == "table" and SID["SID_BATTLE_ROUGE_CARD_NAMESID_" .. tostring(c)] or nil
    end)
    if okS and s then return tostring(s) end
    return "#" .. tostring(c)
  end
  if type(c) ~= "table" then return tostring(c) end
  local ok, n = pcall(function()
    if c._nameSid and type(SID) == "table" then return tostring(SID[c._nameSid]) end
    for _, k in ipairs({ "_name", "name", "_cardName" }) do
      if type(c[k]) == "string" then return c[k] end
    end
    local cid = c._id or c.id or c.cardId or c._cfgId or c.cfgId
    if cid and NAME_MAP[cid] then return NAME_MAP[cid] end
    if cid and type(SID) == "table" then
      local s = SID["SID_BATTLE_ROUGE_CARD_NAMESID_" .. tostring(cid)]
      if s then return tostring(s) end
    end
    if type(c.getName) == "function" then return tostring(c:getName()) end
    return nil
  end)
  if ok and n and n ~= "nil" then return n end
  if not CARD_SHAPE_LOGGED then
    CARD_SHAPE_LOGGED = true
    pcall(function()
      local ks = {}
      for k, v in pairs(c) do ks[#ks + 1] = tostring(k) .. ":" .. type(v) end
      table.sort(ks)
      log("card shape: " .. table.concat(ks, ", "))
    end)
  end
  local ok2, i = pcall(function() return tostring(c._id or c.id or c.cardId or "?") end)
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
  pcall(function()
    local t = self._tmpTip
    if not t then log("tip node: absent") return end
    if not TIP_PROBED then
      TIP_PROBED = true
      pcall(function()
        local ks = {}
        if type(t) == "table" or type(t) == "userdata" then
          for k, _ in pairs(getmetatable(t) and getmetatable(t).__index or t) do
            if type(k) == "string" then ks[#ks + 1] = k end
            if #ks > 25 then break end
          end
        end
        table.sort(ks)
        log("tip probe: " .. type(t) .. " [" .. table.concat(ks, ",") .. "]")
      end)
    end
    -- order: plain UI Text, TMP SetText, TMP .text, child component lookup
    local done = false
    pcall(function() if t.text ~= nil then t.text = s done = true end end)
    if not done then pcall(function() if t.SetText then t:SetText(s) done = true end end) end
    if not done then pcall(function()
      local go = t.gameObject or t
      for _, cn in ipairs({ "UnityEngine.UI.Text, UnityEngine.UI",
                            "TMPro.TextMeshProUGUI, Unity.TextMeshPro",
                            "Text", "TextMeshProUGUI" }) do
        local comp = go:GetComponent(cn)
        if comp then
          local okSet = false
          pcall(function() comp.text = s okSet = true end)
          if not okSet then pcall(function() comp:SetText(s) okSet = true end) end
          if okSet then done = true return end
        end
      end
    end) end
    log("tip paint done=" .. tostring(done))
    pcall(function()
      local go = t.gameObject or t
      if go.SetActive then go:SetActive(true) log("tip node shown") end
    end)
  end)
end

local function eliteReveal(self)
  local ok, err = pcall(function()
    local cs = BattleCore._playerSelf._battleRouge:randomCardsInPool(5, 1, true)
    self.rc = cs
    drawFive(self, cs)
    local names = {}
    for i = 1, 5 do names[i] = i .. ":" .. nameOf(cs and cs[i]) end
    tip(self, table.concat(names, "  "))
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
        .. " adNum=" .. tostring(self._adNum) .. " drawIdx=" .. serItem(self._drawIdxType)
        .. " maxDraw=" .. tostring(self._maxDrawNum)
        .. " selectAll=" .. sa)
      log("card0: " .. type(cs and cs[1]) .. " " .. tostring(cs and cs[1]))
      -- after-commit grants: what the game actually applied post-pick (double/all signatures)
      if type(self.dealAfterClickCard) == "function" and not self.__acw then
        self.__acw = true
        local AC = self.dealAfterClickCard
        self.dealAfterClickCard = function(self2, ...)
          local selBefore = self2._selectCardIdxs and #self2._selectCardIdxs or -1
          local r = AC(self2, ...)
          local selAfter = self2._selectCardIdxs and #self2._selectCardIdxs or -1
          log("grant after-click sel=" .. selBefore .. "->" .. selAfter
            .. " draw=" .. tostring(self2._currentDrawNum) .. "/" .. tostring(self2._maxDrawNum)
            .. " adNum=" .. tostring(self2._adNum) .. " idxType=" .. serItem(self2._drawIdxType))
          return r
        end
      end
      log("offer names " .. table.concat(names, " | "))
    end)
  end)
  log("open five ok=" .. tostring(ok) .. " " .. tostring(err))
end

local function elitePatch(p, name)
  if type(p) ~= "table" or p.__rv then return end
  p.__rv = 1
  local R, S, A, I = p.randomCard, p.showCard, p.showAllCards, p.initUI
  p.initUI = function(self, ...) self.rc = nil self.rp = nil I(self, ...) eliteReveal(self) end
  p.showCard = function(self, idx) self.rp = idx return S(self, idx) end
  p.randomCard = function(self)
    local cs, i = self.rc, self.rp
    if cs and i and cs[i] then
      local card = cs[i]
      self.rc = nil
      self.rp = nil
      BattleCore._playerSelf:selectRogueCard(card)
      if _G.P and _G.P._playerRecord then _G.P._playerRecord:recordEliteDrawCard(card) end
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
  log("panel patched " .. panelName(p, name) .. " widgets=" .. tostring(type(p._rogueWidgets) == "table" and #p._rogueWidgets or -1))
  eliteReveal(p)
end

-- ============ FLIPBOARD (All Assemble) ============
local MODEL_PROBED = nil
local function findModel()
  local tries = {
    function() return P._playerActivityFlipboard end,
    function() return P._playerAnniversaryTreasureHunting end,
    function() return P._playerTreasureHunting end,
    function() return P._activityFlipboard end,
    function() return _G.E and _G.E._playerActivityFlipboard end,
  }
  for _, g in ipairs(tries) do
    local ok, m = pcall(g)
    if ok and type(m) == "table" and m._slotRewardItems then return m, "named" end
  end
  if not MODEL_PROBED then
    MODEL_PROBED = true
    pcall(function()
      local hits = {}
      for k, v in pairs(P) do
        if type(k) == "string" and (string.find(k, "lipboard") or string.find(k, "reasure")
          or string.find(k, "ssembly") or string.find(k, "nniversary")) then
          hits[#hits + 1] = k .. ":" .. type(v)
        end
      end
      table.sort(hits)
      log("P model probe: " .. table.concat(hits, ", "))
    end)
  end
  return nil
end

local FLIP_WATCHED = nil
local PANEL_REF = nil
local function flipDump(tag)
  pcall(function()
    local m, src = findModel()
    if not m then log("flipboard model not found (" .. tag .. ")") return end
    local out = {}
    local items = m._slotRewardItems
    if type(items) == "table" then
      for i, it in ipairs(items) do out[i] = i .. ":" .. serItem(it) end
    end
    local bigs = {}
    if type(m._bigRewardIdxes) == "table" then
      for _, b in ipairs(m._bigRewardIdxes) do bigs[#bigs + 1] = tostring(b) end
    end
    local okF, bigNow = pcall(function() return m.findBigRewardIdx and m:findBigRewardIdx() or nil end)
    log("FLIP[" .. tag .. "] bigIdxes=" .. table.concat(bigs, ",")
      .. " bigNow=" .. tostring(okF and bigNow)
      .. " claimIdx=" .. tostring(m.claimIdx)
      .. " slots=" .. table.concat(out, " "))
    -- paint onto the panel's own slot-tip node if this panel has one
    pcall(function()
      if PANEL_REF and PANEL_REF._tfSlotTip then
        local t = PANEL_REF._tfSlotTip
        local s = "BIG@" .. tostring(okF and bigNow) .. " | "
        for i = 1, #items do
          local it = items[i]
          local tag2 = (type(it) == "table" and it.roleSkin ~= nil) and "SKIN" or "tile"
          s = s .. i .. ":" .. tag2 .. " "
        end
        local done = false
        pcall(function() if t.text ~= nil then t.text = s done = true end end)
        if not done then pcall(function() if t.SetText then t:SetText(s) done = true end end) end
        log("flip paint done=" .. tostring(done))
      end
    end)
    -- watch selections/resets once per model
    if FLIP_WATCHED ~= m and type(m.doSelectItem) == "function" then
      FLIP_WATCHED = m
      local D = m.doSelectItem
      m.doSelectItem =(function(self2, ...)
        local r = D(self2, ...)
        flipDump("after-select")
        return r
      end)
      log("flipboard watcher armed from " .. tostring(src))
    end
  end)
end

local function looksFlipboard(p, name)
  local n = panelName(p, name)
  if type(n) == "string" and (string.find(n, "Flipboard") or string.find(n, "RangerAssembly")
    or string.find(n, "TreasureHunting")) then return true end
  return type(p) == "table" and (p._tfSlots ~= nil or p._slotRewardItems ~= nil)
end

-- ============ WRAPPER ============
local function wrapOpen()
  local U = _G.UIManager
  if type(U) ~= "table" or U.__rv then return end
  local OP = U.openPanel
  if type(OP) ~= "function" then return end
  U.__rv = true
  U.openPanel = function(name, ...)
    local ok, p = pcall(OP, name, ...)
    if not ok then error(p, 0) end
    local hit = type(p) == "table" and p._rogueWidgets ~= nil
    if hit and not p.__rv then pcall(elitePatch, p, name) end
    if looksFlipboard(p, name) then
      PANEL_REF = p
      flipDump("open:" .. panelName(p, name))
    end
    return p
  end
  log("openPanel wrapped v3.1")
end

wrapOpen()

-- self-encoder: future versions ride without a guest reinstall.
-- host pushes files/next_src.lua -> this chunk encodes it to files/next_craft.bin
-- (lazily, once lc exists); host copies next_craft.bin -> uid.bin on next re-arm.
local NEXT_DONE = false
local function encodeNext()
  if NEXT_DONE then return end
  local lc = rawget(_G, "lc")
  if type(lc) ~= "table" or type(lc.encodeString) ~= "function" then return end
  pcall(function()
    local base = UnityEngine.Application.persistentDataPath
    local f = io.open(base .. "/next_src.lua", "rb")
    if not f then return end
    local s = f:read("*a")
    f:close()
    if type(s) ~= "string" or #s == 0 then return end
    local ok, bin = pcall(lc.encodeString, s)
    if ok and type(bin) == "string" and #bin > 0 then
      local w = io.open(base .. "/next_craft.bin", "wb")
      w:write(bin)
      w:close()
      NEXT_DONE = true
      log("self-encoded next_craft.bin len=" .. #bin .. " src=" .. #s)
    end
  end)
end

local RL = _G.requireLua
if type(RL) == "function" then
  _G.requireLua = function(name, ...)
    local m = RL(name, ...)
    pcall(wrapOpen)
    pcall(encodeNext)
    return m
  end
end
pcall(encodeNext)

log("hook ready v3.1")
