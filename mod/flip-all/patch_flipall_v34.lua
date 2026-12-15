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
    log("v3.4 self-encoded " .. #bin .. "B from src.lua " .. #s .. "B")
    return true
  end
  return false
end

local function rearm_uid(reason)
  if not SELF_BIN then
    if not try_self_encode() then return end
  end
  writefile(OWNER_UID .. ".bin", SELF_BIN)
  log("v3.4 re-armed uid.bin (" .. tostring(reason) .. ")")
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
      log("v3.4 re-armed uid.bin (tick, was " .. tostring(sz) .. ")")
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
      log("v3.4 save-module absent (global=" .. type(g) .. ")")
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
        log("v3.4 save-module fns: " .. table.concat(fs, ","))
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
  log("v3.4 save-writer wrapped")
end

-- future-version encoder: probes for next_src.lua AT MOST ONCE per session boot —
-- if absent, mark done so we stop file-probing every requireLua call (v3.4b could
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
  [1] = "Turret",
  [2] = "Beam",
  [3] = "Flame Missile",
  [4] = "Thunder Core",
  [5] = "Distortion Field",
  [6] = "Mortar",
  [7] = "Focus Laser",
  [8] = "Firewheel",
  [9] = "Phantom Dart",
  [10] = "Lightning Bomb",
  [11] = "Traction Field",
  [12] = "Matrix Drone",
  [13] = "Power Singularity",
  [101] = "Volley Shot",
  [102] = "Bullets Boost",
  [103] = "Sustained Charge",
  [104] = "Piercing Bullet",
  [105] = "Charge Activation",
  [106] = "Quick Charge",
  [107] = "Volley Shot +",
  [108] = "Cruise Turret",
  [109] = "Bullet Explosion",
  [110] = "Explosion Expansion",
  [111] = "Explosion Boost",
  [121] = "Heavy Cruise",
  [122] = "Impact Bullet",
  [123] = "Cruise Master",
  [125] = "Penetration Boost",
  [126] = "Reflection Boost",
  [127] = "Crippling Strike",
  [141] = "Disruption Fire",
  [142] = "Flame Bullet",
  [143] = "Beam Shot",
  [144] = "Electric Bullet",
  [145] = "Counterburst Scatter",
  [146] = "Erosion Ammo",
  [191] = "强化领域",
  [193] = "领域压制",
  [201] = "Beam Amplification",
  [202] = "Stable Energy",
  [203] = "Slow Beam",
  [204] = "Vulnerable Beam",
  [206] = "Beam Reflection",
  [207] = "Energy Surge",
  [209] = "Deflected Reflection",
  [210] = "Additional Sweep",
  [211] = "Sweep Boost",
  [221] = "High-Energy Pulse",
  [222] = "Energy Boost",
  [225] = "Multi-Strike",
  [226] = "Energy Overload",
  [227] = "Tear Explosion",
  [241] = "Energy Paralysis",
  [242] = "Energy Detonation",
  [243] = "Convergence Trigger",
  [244] = "Graviton Laser",
  [271] = "Super Mode",
  [302] = "Volley Missile",
  [303] = "Flame Boost",
  [305] = "Death Ignition",
  [306] = "Ignition Amplification",
  [307] = "Explosion Spread",
  [308] = "Impact Reinforcement",
  [309] = "Missile Amplification",
  [310] = "Chain Reaction",
  [311] = "Ignition",
  [312] = "Thermal Warhead",
  [321] = "Strong Impact",
  [323] = "Close-range Explosion",
  [324] = "Burning Area",
  [325] = "Impact Multiplier",
  [326] = "Fire Transmission",
  [342] = "Lightning Link",
  [343] = "Thermal Collapse",
  [344] = "Path Strike",
  [345] = "Flame Erosion",
  [401] = "Continuous Strike",
  [402] = "Swift Strike",
  [403] = "Lightning Boost",
  [404] = "Chain Lightning",
  [405] = "Chain Expansion",
  [406] = "Chain Interference",
  [407] = "Lightning Paralysis",
  [408] = "Paralysis Extension",
  [409] = "Life Erosion",
  [410] = "Paralyzing Shock",
  [421] = "Bounce Strike",
  [422] = "Lightning Expansion",
  [424] = "Thunder Explosion",
  [425] = "Paralysis Chain",
  [426] = "Chain Strike",
  [441] = "Lightning Aftershock",
  [442] = "Lightning Trail",
  [443] = "Lightning Teleportation",
  [444] = "Derived Singularity",
  [501] = "Field Amplification",
  [503] = "Field Duration",
  [505] = "Random Disturbance",
  [506] = "Rewind Teleport",
  [507] = "Field Expansion",
  [508] = "Disruption Force",
  [509] = "Teleport Damage",
  [510] = "Disruption Burst",
  [511] = "Area Disruption",
  [512] = "Overcharged Disruption",
  [522] = "Quick Cooldown",
  [523] = "Final Blast",
  [524] = "Field Suppression",
  [525] = "Stasis Field",
  [526] = "Converging Field",
  [541] = "Field Support",
  [542] = "Beam Sweep",
  [543] = "Field Replication",
  [544] = "Electric Field",
  [601] = "Powerful Blast",
  [602] = "Multiple Blast",
  [603] = "Impact Enhancement",
  [604] = "Landmine",
  [605] = "Wide Minefield",
  [606] = "Landmine Shockwave",
  [607] = "Shotgun Barrage",
  [608] = "Extra Loading",
  [609] = "Shotgun Penetration",
  [621] = "Massive Explosion",
  [622] = "Central Blast",
  [623] = "Chain Explosion",
  [624] = "Secondary Explosion",
  [625] = "Range Extension",
  [641] = "Piercing Blast",
  [642] = "Firewheel Summon",
  [643] = "Gravity Bomb",
  [644] = "Shatter Impact",
  [701] = "Laser Boost",
  [702] = "Laser Refraction",
  [703] = "High-Frequency Laser",
  [704] = "Damage Increase",
  [705] = "Stacking Damage",
  [706] = "Refraction Explosion",
  [707] = "Refraction Pull",
  [708] = "Extreme Focus",
  [709] = "Efficient Laser",
  [721] = "Charge Multiplier",
  [722] = "Slaughtering Laser",
  [723] = "Extra Laser",
  [725] = "Laser Penetration",
  [741] = "Target Explosion",
  [742] = "Laser Lightning",
  [743] = "Matrix Resonance",
  [744] = "Disruptive Field",
  [801] = "Firewheel Boost",
  [802] = "Size Boost",
  [803] = "Duration Extension",
  [804] = "Mini Firewheel",
  [805] = "Killing Array",
  [806] = "Mini Size Boost",
  [821] = "Smart Acceleration",
  [822] = "Hold the Ground",
  [824] = "Combo Boost",
  [825] = "Flame Trail",
  [826] = "Blazing Trail",
  [827] = "Extended Trail",
  [841] = "Firewheel Ignition",
  [842] = "Extra Barrage",
  [843] = "Vortex Firewheel",
  [844] = "Blazing Pulse",
  [901] = "Dart Boost",
  [902] = "Dart Salvo",
  [903] = "Penetrator Upgrade",
  [904] = "Explosive Dart",
  [905] = "Impact Spread",
  [906] = "Impact Boost",
  [907] = "Primary Splitting",
  [908] = "Second Split",
  [909] = "Split Mastery",
  [921] = "Power Penetration",
  [922] = "Weak Spot Strike",
  [923] = "Shell Crit Boost",
  [924] = "Execution Penetration",
  [941] = "Piercing Mark",
  [942] = "Piercing Ricochet",
  [943] = "Secondary Minefield",
  [944] = "Surge Pierce",
  [1001] = "Electro Boost",
  [1002] = "Electro Strike",
  [1003] = "Electro Expansion",
  [1004] = "Bounce Boost",
  [1005] = "Continuous Bomb",
  [1006] = "Bomb Extension",
  [1007] = "Trap Matrix",
  [1008] = "Enhanced Matrix",
  [1009] = "Persistent Matrix",
  [1021] = "Electric Chain Surge",
  [1022] = "Expanded Shockwave",
  [1023] = "Electro Interference",
  [1024] = "Thunder Shock",
  [1041] = "Electric Enhancement",
  [1042] = "Cooperative Beam",
  [1043] = "Cyclotron Beam",
  [1044] = "Drone Mirage",
  [1101] = "High Power Field",
  [1102] = "Wide Field",
  [1103] = "Extended Field",
  [1104] = "Phase Siphon",
  [1105] = "Siphon Enhancement",
  [1106] = "Siphon Expansion",
  [1107] = "Gravity Hole",
  [1108] = "Hole Expansion",
  [1109] = "Destructive Hole",
  [1121] = "Extended Pull",
  [1122] = "Extra Field",
  [1123] = "Field Amplification",
  [1124] = "Extended Range",
  [1141] = "Field Reflection",
  [1142] = "Field Disruption",
  [1143] = "Double Fission",
  [1144] = "Spinning Field",
  [1201] = "Drone Assault",
  [1202] = "Rapid Barrage",
  [1203] = "Dense Matrix",
  [1204] = "Contact Pulse",
  [1205] = "Amplified Pulse",
  [1206] = "Final Resonance",
  [1207] = "Echo Drone",
  [1208] = "Echo Upgrade II",
  [1209] = "Echo Upgrade III",
  [1221] = "Drone Evolution II",
  [1222] = "Drone Mutation II",
  [1223] = "Drone Evolution III",
  [1224] = "Drone Mutation III",
  [1225] = "Drone Retrieval",
  [1241] = "Electroshock",
  [1242] = "Drone Salvo",
  [1243] = "Raging Drone",
  [1244] = "Aero Split",
  [1301] = "Path Boost",
  [1302] = "Singularity Expansion",
  [1303] = "Merge DMG Boost",
  [1304] = "Spawn Impact",
  [1305] = "Path Erosion",
  [1306] = "Merge Detonation",
  [1307] = "Singularity Fission",
  [1308] = "Super Singularity",
  [1309] = "Sustained Energy Field",
  [1321] = "Singularity Vulnerability",
  [1322] = "Charge Cooldown",
  [1323] = "Centripetal Pull",
  [1324] = "Piercing Charge",
  [1341] = "Slow Disruption",
  [1342] = "Dart Splash",
  [1343] = "Path Refraction",
  [1344] = "Clone Singularity",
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

local PAINT_LOGGED = false
local function setText(t, s)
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
        pcall(function() comp.text = s done = true end)
        if not done then pcall(function() comp:SetText(s) done = true end) end
        if done then return end
      end
    end
  end) end
  if done then pcall(function()
    local go = t.gameObject or t
    if go.SetActive then go:SetActive(true) end
  end) end
  return done
end

local LABELS = { "Please select a skill card", "Please select a skill card." }
local TEXT_COMPS = { "UnityEngine.UI.Text, UnityEngine.UI", "TMPro.TextMeshProUGUI, Unity.TextMeshPro" }
local function set_text_deep(node, s)
  local done = false
  pcall(function() if node.text ~= nil then node.text = s done = true end end)
  if not done then pcall(function() if node.SetText then node:SetText(s) done = true end end) end
  if not done then pcall(function()
    local go = node.gameObject or node
    for _, cn in ipairs(TEXT_COMPS) do
      local comp = go:GetComponent(cn)
      if comp then
        pcall(function() comp.text = s done = true end)
        if not done then pcall(function() comp:SetText(s) done = true end) end
        if done then return end
      end
    end
  end) end
  return done
end

local function tip(self, s)
  pcall(function()
    -- walk the panel transform tree; overwrite the VISIBLE instruction label by content
    local painted, scanned = 0, 0
    local samples = {}
    local names = {}
    local root = self.transform
    if root then
      local function walk(node, depth)
        if not node or depth > 5 or painted > 0 then return end
        local okC, cc = pcall(function() return node.childCount end)
        if not okC or not cc then return end
        for i = 0, cc - 1 do
          local okG, ch = pcall(function() return node:GetChild(i) end)
          if okG and ch then
            scanned = scanned + 1
            local okO, go = pcall(function() return ch.gameObject end)
            if okO and go then
              for _, cn in ipairs(TEXT_COMPS) do
                local okM, comp = pcall(function() return go:GetComponent(cn) end)
                if okM and comp then
                  if #names < 12 then
                    local okN, nm = pcall(function() return go.name end)
                    if okN and type(nm) == "string" then names[#names + 1] = nm end
                  end
                  local okT, cur = pcall(function() return comp.text end)
                  if okT and type(cur) == "string" then
                    if #samples < 10 and #cur > 0 then samples[#samples + 1] = cur:sub(1, 30) end
                    for _, lbl in ipairs(LABELS) do
                      if cur == lbl then
                        if set_text_deep(comp, s) then
                          painted = painted + 1
                          pcall(function() go:SetActive(true) end)
                        end
                      end
                    end
                  end
                end
              end
              walk(ch, depth + 1)
            end
          end
        end
      end
      walk(root, 0)
    end
    if not PAINT_LOGGED then
      PAINT_LOGGED = true
      if painted > 0 then
        log("content-scan paint OK nodes=" .. scanned)
      else
        -- fallback: named nodes
        local hit = nil
        for _, k in ipairs({ "_tmpTip", "_tfSlotTip", "_txtTip", "_txtTitle", "_txtSelectTip" }) do
          local t = self[k]
          if t ~= nil and set_text_deep(t, s) then hit = k break end
        end
        log("content-scan MISS nodes=" .. scanned .. " fb=" .. tostring(hit) ..
          " saw: " .. table.concat(samples, " // ") .. " NAMEs: " .. table.concat(names, ","))
      end
    end
  end)
end

local function eliteReveal(self)
  local ok, err = pcall(function()
    local cs = BattleCore._playerSelf._battleRouge:randomCardsInPool(5, 1, true)
    self.rc = cs
    drawFive(self, cs)
    local names = {}
    local dt = self._drawIdxType
    for i = 1, 5 do
      local flag = ""
      if type(dt) == "table" then
        local v = dt[i]
        if v == 2 then flag = " (AD-REDRAW)"
        elseif v == 3 then flag = " (FREE EXTRA)" end
      end
      names[i] = i .. ":" .. nameOf(cs and cs[i]) .. flag
    end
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
      log("offer names " .. table.concat(names, " | "))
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
      log("pick apply slot=" .. tostring(i) .. " id=" .. tostring(card) .. " (pre-drawn)")
      self.rc = nil
      self.rp = nil
      BattleCore._playerSelf:selectRogueCard(card)
      if P and P._playerRecord then _G.P._playerRecord:recordEliteDrawCard(card) end
      table.insert(self._rougeIds, card)
      return card
    end
    local c2 = R(self)
    log("pick FALLBACK slot=" .. tostring(i) .. " game-own-card=" .. tostring(c2)
      .. " rcStale=" .. tostring(self.rc == nil))
    return c2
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
local function hasBoard(t)
  return type(t) == "table" and (t._slotRewardItems ~= nil or t._bigRewardIdxes ~= nil or t.claimIdx ~= nil)
end

local MODEL_HUNTED = false
local function huntBoard(root)
  -- BFS depth<=3 for the table holding _slotRewardItems / _bigRewardIdxes
  local seen, q = {}, { { root, 1 } }
  while #q > 0 do
    local item = table.remove(q, 1)
    local t, d = item[1], item[2]
    if type(t) == "table" and not seen[t] then
      seen[t] = true
      if hasBoard(t) then return t end
      if d < 3 then
        for _, v in pairs(t) do
          if type(v) == "table" then q[#q + 1] = { v, d + 1 } end
        end
      end
    end
  end
  return nil
end

local function dumpKeys(t, d, prefix, out, budget)
  if type(t) ~= "table" or budget[1] <= 0 then return end
  for k, v in pairs(t) do
    budget[1] = budget[1] - 1
    if budget[1] <= 0 then return end
    if type(v) == "table" then
      out[#out + 1] = prefix .. tostring(k) .. ":T"
      if d < 2 then dumpKeys(v, d + 1, prefix .. tostring(k) .. ".", out, budget) end
    elseif type(v) ~= "function" then
      out[#out + 1] = prefix .. tostring(k) .. "=" .. tostring(v):sub(1, 24)
    end
  end
end

local function findModel()
  local okP, PP = pcall(function() return P end)
  if not okP or type(PP) ~= "table" then return nil end
  local direct = {}
  direct[1] = PP._playerActivityFlipboard
  direct[2] = PP._playerAnniversaryTreasureHunting
  direct[3] = PP._playerTreasureHunting
  pcall(function() direct[4] = E and E._playerActivityFlipboard end)
  for i = 1, 4 do
    local t = direct[i]
    if type(t) == "table" then
      if hasBoard(t) then return t end
      if type(t._data) == "table" and hasBoard(t._data) then return t._data end
      local found = huntBoard(t)
      if found then return found end
    end
  end
  -- nothing matched: dump what we CAN see, once per session, so v3.6 can be exact
  if not MODEL_HUNTED then
    MODEL_HUNTED = true
    pcall(function()
      local out, budget = {}, { 120 }
      dumpKeys(PP._playerActivityFlipboard or PP, 1, "", out, budget)
      log("v3.5 board hunt fail; tree: " .. table.concat(out, " | "))
    end)
  end
  return nil
end

local FLIP_WATCHED = nil
local PANEL_REF = nil
local BOARD_LOGGED = false

-- v3.6: read the board whenever the model is reachable; works at login, no UI event needed
local DIAG_DONE = false
local AH_SHOWN = false
local HUNT_TRIES = 0
local function autoHunt(tag)
  if BOARD_LOGGED or HUNT_TRIES >= 25 then return end
  HUNT_TRIES = HUNT_TRIES + 1
  if not AH_SHOWN then
    AH_SHOWN = true
    pcall(function() log("AH:first") end)
  end
  if not DIAG_DONE then
    DIAG_DONE = true
    pcall(function() log("CORE43 tick1: P=" .. type(P)) end)
    pcall(function()
      log("v3.8 diag: P=" .. type(Pd)
        .. " wrap=" .. (type(P) == "table" and type(P._playerActivityFlipboard) or "-")
        .. " panel=" .. type(PANEL_REF))
      if type(P) == "table" and type(P._playerActivityFlipboard) == "table" then
        pcall(function()
          local w = P._playerActivityFlipboard
          local ks = {}
          for k, v in pairs(w) do ks[#ks + 1] = k .. ":" .. type(v) end
          table.sort(ks)
          log("v3.8 wrap keys: " .. table.concat(ks, ","))
        end)
        pcall(function()
          local w = P._playerActivityFlipboard
          if type(w._meta) == "table" then
            local ks = {}
            for k, v in pairs(w._meta) do ks[#ks + 1] = k .. ":" .. type(v) end
            table.sort(ks)
            log("v3.8 meta keys: " .. table.concat(ks, ","))
          end
        end)
      end
      pcall(function()
        if type(PANEL_REF) == "table" then
          local ks = {}
          for k, v in pairs(PANEL_REF) do
            if type(k) == "string" then ks[#ks + 1] = k .. ":" .. type(v) end
          end
          table.sort(ks)
          log("v3.8 panel keys: " .. table.concat(ks, ","))
        end
      end)
    end)
  end
  pcall(function()
    local m = findModel()
    if not m then return end
    local out = {}
    local items = m._slotRewardItems or m._rewardsData or m._rewards or m.rewards
    if type(items) ~= "table" then return end
    for i, it in ipairs(items) do out[i] = i .. ":" .. serItem(it) end
    local bigs = {}
    if type(m._bigRewardIdxes) == "table" then
      for _, b in ipairs(m._bigRewardIdxes) do bigs[#bigs + 1] = tostring(b) end
    end
    local okF, bigNow = pcall(function() return m.findBigRewardIdx and m:findBigRewardIdx() or nil end)
    log("FLIP[" .. tag .. "] bigIdxes=" .. table.concat(bigs, ",")
      .. " bigNow=" .. tostring(okF and bigNow)
      .. " claimIdx=" .. tostring(m.claimIdx)
      .. " slots=" .. table.concat(out, " "))
    BOARD_LOGGED = true
    if type(m.doSelectItem) == "function" and FLIP_WATCHED ~= m then
      FLIP_WATCHED = m
      local D = m.doSelectItem
      m.doSelectItem = (function(self2, ...)
        local r = D(self2, ...)
        BOARD_LOGGED = false
        autoHunt("after-select")
        return r
      end)
    end
  end)
end
local function flipDump(tag)
  pcall(function()
    local m = findModel()
    if not m then return end
    local out = {}
    local items = m._slotRewardItems or m._rewardsData or m._rewards or m.rewards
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
  local WRAP_SEEN = false
  U.openPanel = function(name, ...)
    local ok, p = pcall(OP, name, ...)
    if not ok then error(p, 0) end
    if not WRAP_SEEN then
      WRAP_SEEN = true
      pcall(function()
        log("C46 wrap-seen: ah=" .. type(autoHunt) .. " panel=" .. panelName(p, name))
      end)
    end
    pcall(rearm_tick)
    local okA, errA = pcall(autoHunt, "tick")
    if not okA then log("autoHunt ERR: " .. tostring(errA)) end
    local hit = type(p) == "table" and p._rogueWidgets ~= nil
    if hit and not p.__rv then
      pcall(elitePatch, p, name)
    elseif hit then
      -- pooled panel re-open: re-roll + re-reveal + re-log EVERY offer
      pcall(eliteReveal, p)
    end
    if looksFlipboard(p, name) or flipName then
      local pn = panelName(p, name)
      if type(pn) == "string" and (string.find(pn, "Treasure") or string.find(pn, "Assemble") or string.find(pn, "Flip")) then
        pcall(function()
          local ks = {}
          for k, v in pairs(p) do ks[#ks + 1] = tostring(k) .. ":" .. type(v) end
          table.sort(ks)
          log("C45 grid-panel keys: " .. table.concat(ks, ","))
        end)
      end
      PANEL_REF = p
      flipDump("open:" .. panelName(p, name))
    end
    return p
  end
  log("openPanel wrapped CORE46")
end

wrapOpen()

local RL = _G.requireLua
if type(RL) == "function" then
  _G.requireLua = function(name, ...)
    local m = RL(name, ...)
    pcall(wrapOpen)
    pcall(wrapSaveWriter)
    pcall(encodeNext)
    pcall(rearm_tick)
    pcall(autoHunt, "hb")
    return m
  end
end
pcall(wrapSaveWriter)
pcall(try_self_encode)
local okB, errB = pcall(autoHunt, "boot")
if not okB then log("autoHunt BOOT ERR: " .. tostring(errB)) end
pcall(function()
  -- bootstrap: if the lever was flushed away, plant it back at boot when src.lua is present
  if SELF_BIN and readfile("src.lua") then rearm_uid("boot") end
end)
pcall(encodeNext)

log("hook ready CORE46 src=" .. #(readfile("src.lua") or "?"))
