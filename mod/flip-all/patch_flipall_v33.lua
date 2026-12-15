-- Flip-all v3.2 = v3.1 + PERSISTENCE:
--  (a) self-rearm: every time the game flushes the local save cache (which clobbers our
--      login lever), the wrapped writer immediately re-overwrites uid.bin with our own
--      encoded chunk, so EVERY future login runs the hook until deliberately disarmed.
--  (b) self-bootstrap: on boot, if files/src.lua (plain text of THIS version) exists and
--      uid.bin currently holds a legit (large) save, re-write uid.bin from the encoded
--      bytes we already carry in memory (encoded at boot via lc.encodeString of src.lua).
--  (c) self-encoder for FUTURE versions: files/next_src.lua -> files/next_craft.bin.
-- Record/UI-only gameplay logic identical to v3.1. nil return: no save propagation.
local BASE = UnityEngine.Application.persistentDataPath

local function log(m)
  pcall(function()
    local f = io.open(BASE .. "/reveal.log", "a")
    f:write(tostring(m) .. "\n")
    f:close()
  end)
end

local function readfile(name)
  local ok, s = pcall(function()
    local f = io.open(BASE .. "/" .. name, "rb")
    if not f then return nil end
    local d = f:read("*a")
    f:close()
    return d
  end)
  if ok then return s end
  return nil
end

local function writefile(name, data)
  pcall(function()
    local f = io.open(BASE .. "/" .. name, "wb")
    if not f then return end
    f:write(data)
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

-- ============ SELF-REARM CORE ============
local OWNER_UID = "WdvH9kPI3chicIEScSYNIggWAGi2"
local SELF_BIN = nil

local function try_self_encode()
  local lc = rawget(_G, "lc")
  if type(lc) ~= "table" or type(lc.encodeString) ~= "function" then return false end
  if SELF_BIN then return true end
  local s = readfile("src.lua")
  if type(s) ~= "string" or #s == 0 then return false end
  local ok, bin = pcall(lc.encodeString, s)
  if ok and type(bin) == "string" and #bin > 0 then
    SELF_BIN = bin
    writefile("self_craft.bin", bin)
    log("v3.3 self-encoded " .. #bin .. "B from src.lua " .. #s .. "B")
    return true
  end
  return false
end

local function rearm_uid(reason)
  if not SELF_BIN then
    if not try_self_encode() then return end
  end
  writefile(OWNER_UID .. ".bin", SELF_BIN)
  log("v3.3 re-armed uid.bin (" .. tostring(reason) .. ")")
end

-- tick-rearm: checked on EVERY openPanel but size-check throttled to once per 5s wall clock
-- (io is cheap; the throttle just removes any per-open cost). Rewrite only on mismatch.
local LAST_TICK = 0
local function rearm_tick()
  if not SELF_BIN then if not try_self_encode() then return end end
  local now = os.time()
  if now - LAST_TICK < 5 then return end
  LAST_TICK = now
  pcall(function()
    local f = io.open(BASE .. "/" .. OWNER_UID .. ".bin", "rb")
    if not f then return end
    local sz = f:seek("end")
    f:close()
    if sz ~= #SELF_BIN then
      writefile(OWNER_UID .. ".bin", SELF_BIN)
      log("v3.3 re-armed uid.bin (tick, was " .. tostring(sz) .. ")")
    end
  end)
end

local WRAPPED_WRITER = false
local WRITER_PROBED = false
local function wrapSaveWriter()
  if WRAPPED_WRITER then return end
  local CESD = rawget(_G, "ClientExtSaveData")
  if type(CESD) ~= "table" then
    local okm, m = pcall(function() return requireLua("ClientExtSaveData") end)
    if okm and type(m) == "table" then CESD = m end
  end
  if type(CESD) ~= "table" then
    if not WRITER_PROBED then
      WRITER_PROBED = true
      local g = rawget(_G, "ClientExtSaveData")
      log("v3.3 save-module absent (global=" .. type(g) .. ")")
    end
    return
  end
  local W = CESD.saveGameDataToLocal
  if type(W) ~= "function" then
    if not WRITER_PROBED then
      WRITER_PROBED = true
      pcall(function()
        local fs = {}
        for k, v in pairs(CESD) do
          if type(v) == "function" then fs[#fs + 1] = tostring(k) end
        end
        table.sort(fs)
        log("v3.3 save-module fns: " .. table.concat(fs, ","))
      end)
    end
    return
  end
  if CESD.__rvw then return end
  CESD.__rvw = true
  WRAPPED_WRITER = true
  CESD.saveGameDataToLocal = function(self, ...)
    local r = W(self, ...)          -- game writes its legit cache first
    pcall(rearm_uid, "post-flush")  -- we re-plant the lever over it
    return r
  end
  log("v3.3 save-writer wrapped")
end

-- future-version encoder: probes for next_src.lua AT MOST ONCE per session boot —
-- if absent, mark done so we stop file-probing every requireLua call (v3.3b could
-- spam failed opens on module-heavy sessions; possible lag contributor).
local NEXT_DONE = false
local function encodeNext()
  if NEXT_DONE then return end
  local lc = rawget(_G, "lc")
  if type(lc) ~= "table" or type(lc.encodeString) ~= "function" then return end
  pcall(function()
    local s = readfile("next_src.lua")
    if type(s) ~= "string" or #s == 0 then
      NEXT_DONE = true   -- nothing queued: stop probing this session
      return
    end
    local ok, bin = pcall(lc.encodeString, s)
    if ok and type(bin) == "string" and #bin > 0 then
      writefile("next_craft.bin", bin)
      NEXT_DONE = true
      log("self-encoded next_craft.bin len=" .. #bin .. " src=" .. #s)
    end
  end)
end

-- ============ ELITE (identical to v3.1) ============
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

local TIP_PROBED = false
local function tip(self, s)
  pcall(function()
    local t = self._tmpTip
    if not t then return end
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
    pcall(function()
      local go = t.gameObject or t
      if go.SetActive then go:SetActive(true) end
    end)
    log("tip paint done=" .. tostring(done))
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
local MODEL_PROBED = false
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
    local m = findModel()
    if not m then return end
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
    if FLIP_WATCHED ~= m and type(m.doSelectItem) == "function" then
      FLIP_WATCHED = m
      local D = m.doSelectItem
      m.doSelectItem = (function(self2, ...)
        local r = D(self2, ...)
        flipDump("after-select")
        return r
      end)
    end
  end)
end

local function looksFlipboard(p, name)
  local n = panelName(p, name)
  if type(n) == "string" and (string.find(n, "Flipboard") or string.find(n, "RangerAssembly")
    or string.find(n, "TreasureHunting") or string.find(n, "Assemble")) then return true end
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
    pcall(rearm_tick)
    local hit = type(p) == "table" and p._rogueWidgets ~= nil
    if hit and not p.__rv then pcall(elitePatch, p, name) end
    if looksFlipboard(p, name) then
      PANEL_REF = p
      flipDump("open:" .. panelName(p, name))
    end
    return p
  end
  log("openPanel wrapped v3.3")
end

wrapOpen()

local RL = _G.requireLua
if type(RL) == "function" then
  _G.requireLua = function(name, ...)
    local m = RL(name, ...)
    pcall(wrapOpen)
    pcall(wrapSaveWriter)
    pcall(encodeNext)
    return m
  end
end
pcall(wrapSaveWriter)
pcall(try_self_encode)
pcall(function()
  -- bootstrap: if the lever was flushed away, plant it back at boot when src.lua is present
  if SELF_BIN and readfile("src.lua") then rearm_uid("boot") end
end)
pcall(encodeNext)

log("hook ready v3.3")
