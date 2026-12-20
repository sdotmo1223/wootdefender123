-- Flip-all v6.23 - ad skip (normal reward, no video, ad_skip.log) + elite reveal + name strip + true pick line + elite_monitor.log sample (all deals/picks)
-- + All Assemble board read + self-healing lever + future-version encoder. Every global read is pcall-guarded
-- (the game's module env may throw on undefined globals). Chunk returns nil: no save propagation.
local okB, b = pcall(function() return UnityEngine.Application.persistentDataPath end)
local BASE = okB and b or nil

local function log(m)
  pcall(function()
    local f = io.open(BASE .. "/reveal.log", "a")
    f:write(tostring(m) .. "\n")
    f:close()
  end)
end

local function g(name)
  local ok, v = pcall(function() return _G[name] end)
  if ok then return v end
  return nil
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

local function serItem(it)
  if type(it) ~= "table" then return tostring(it) end
  local parts = {}
  for k, v in pairs(it) do
    if type(v) ~= "table" then parts[#parts + 1] = tostring(k) .. "=" .. tostring(v) end
  end
  table.sort(parts)
  return "{" .. table.concat(parts, ",") .. "}"
end

-- ============ CARD NAMES (full catalog) ============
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

local function nm(id)
  local n = NAME_MAP[id]
  if n then return n end
  local okS, s = pcall(function()
    return type(SID) == "table" and SID["SID_BATTLE_ROUGE_CARD_NAMESID_" .. tostring(id)] or nil
  end)
  if okS and s then return tostring(s) end
  return "#" .. tostring(id)
end

-- ============ ALL ASSEMBLE BOARD (V5.1: targeted dump, no BFS) ============
-- Statically proven chain (answersheet 1A / 2.2): P._playerActivityAnniversary ->
-- _maxMsNum, _bigRewardIdxes, readMsReward(i) -> (cid, num). _data IS _meta (34 L38-39).
-- The V5 candidate table names for other panels (CrisisZone reward panel / RewardsPanel) are
-- dropped entirely: confirmed wrong-class false positives, not present in this file.
local BOARD_DONE = false
local BOARD_TRIES = 0
local BOARD_CAP = 10                        -- V6.18: any panel may be the first one after login
local FAIL_LOGGED = false
local GRID_KEYS_DONE = false

-- V5.6 C2: the cap is applied AFTER the sort. Truncating during the pairs() walk made the
-- visible subset depend on hash order, so LOTTERY keys / LOT-data keys / LOT-class keys /
-- ITEMCFG keys changed between runs of the same build (3 of 285 lines differed). The scan is
-- bounded at 200 own keys so a huge config table cannot inflate the cost.
local function keylist(t, cap, withType)
  local all = {}
  pcall(function()
    if type(t) ~= "table" then return end
    for k in pairs(t) do
      if #all >= 200 then break end
      all[#all + 1] = tostring(k) .. (withType and (":" .. type(t[k])) or "")
    end
    table.sort(all)
  end)
  local out = {}
  for i = 1, math.min(#all, cap) do out[i] = all[i] end
  return table.concat(out, ",")
end

-- V5.6 C2: shared post-sort truncation. Any dump that caps a pairs() walk has to sort
-- BEFORE it cuts, otherwise the surviving subset depends on hash order and two captures
-- of the same state no longer diff clean (the gate saw LOT-data vary between runs).
local function sortedCapped(items, cap)
  pcall(function() table.sort(items) end)
  local out = {}
  for i = 1, math.min(#items, cap) do out[i] = items[i] end
  return out
end

local function annModel()
  local ok, M = pcall(function()
    local P2 = g("P")
    if type(P2) ~= "table" then return nil end
    return P2._playerActivityAnniversary
  end)
  if ok and type(M) == "table" then return M end
  return nil
end

-- V5.4: _data.claimIdx is a ConfusedNumber OBJECT (34 L40-62). LIVE V5.2 printed
-- "now=function: 0x7784a861d8": .value was a FUNCTION and old code stringified it.
-- New rule: numbers pass through; digit strings convert; a FUNCTION field is CALLED
-- and only a numeric result is accepted; a NUMBER field is accepted. Never a function
-- address. If nothing resolves, dump the object's own keys once and return "?".
local CLAIM_KEYS_DONE = false
local CLAIM_METHODS = { "getValue", "get", "toNumber", "value", "number", "val" }
local function readClaim(o)
  if o == nil then return "?" end
  local ot = type(o)
  if ot == "number" then return tostring(o) end
  if ot == "string" and string.match(o, "^%d+$") then return tostring(tonumber(o)) end
  if ot == "table" or ot == "userdata" then
    for _, m in ipairs(CLAIM_METHODS) do
      local ok, v = pcall(function()
        local f = o[m]
        local ft = type(f)
        if ft == "function" then return f(o) end
        if ft == "number" then return f end
        return nil
      end)
      if ok and type(v) == "number" then return tostring(v) end
    end
    if not CLAIM_KEYS_DONE then
      CLAIM_KEYS_DONE = true
      local ks = ""
      pcall(function() ks = keylist(o, 40, false) end)
      pcall(function() log("CLAIM keys: " .. ks) end)
    end
  end
  return "?"
end

-- Bounded diagnostic: at most ONE line per session, each part built under its own pcall.
local function failDump(kind, M)
  if FAIL_LOGGED then return end
  FAIL_LOGGED = true
  if kind == "nil" then
    local plist = ""
    pcall(function()
      local P2 = g("P")
      local out = {}
      if type(P2) == "table" then
        for k in pairs(P2) do
          if #out >= 200 then break end
          local ks = tostring(k)
          local low = string.lower(ks)
          if string.find(low, "activity", 1, true) or string.find(low, "anniversary", 1, true)
            or string.find(low, "flip", 1, true) or string.find(low, "treasure", 1, true)
            or string.find(low, "store", 1, true) or string.find(low, "exchange", 1, true) then
            out[#out + 1] = ks
          end
        end
      end
      out = sortedCapped(out, 40)
      plist = table.concat(out, ",")
    end)
    log("ann=nil | P:{" .. plist .. "}")
    return
  end
  local mlist, metalist, cfg0 = "", "", ""
  pcall(function() mlist = keylist(M, 60, true) end)
  pcall(function() metalist = keylist(M._meta, 60, true) end)
  pcall(function()
    local ok, cfg = pcall(M.readMsCfg, M)
    if ok and type(cfg) == "table" then cfg0 = keylist(cfg[1], 40, true) end
  end)
  local sublist = "nil"
  pcall(function()
    local sub = M._moduleTreasureHunting
    if type(sub) == "table" then sublist = "{" .. keylist(sub, 60, true) .. "}" end
  end)
  log("ann=partial | M:{" .. mlist .. "} | meta:{" .. metalist .. "} | cfg0:{" .. cfg0
    .. "} | sub:" .. sublist)
end

-- V5.4: the TreasureHunting ladder is NOT the flip grid. LIVE 12-13 10:40 proved
-- M0._moduleLottery keys = _costCid,_isAllClaimed,_isPackageBigRewardDirty,_meta,_packageNum,
-- _showPackageIds,class; _meta = packageId=1002,resetNum=4; the package config is
-- D._avDrawPackageCfg[packageId]. The whole lottery block keeps its once-flag ONLY when the
-- module table actually resolved (lazy module: retry inside the cap-4 budget).
local LOT_DONE = false
local ITEMCFG_DONE = false
local PKGCFG_DONE = false               -- own flag: package config is the P1 payload
-- V5.5: WIDGETS was per-page; V5.5 live proved the pool binds lazily within ONE page, so
-- V5.6 emits per TICK and hard-caps the total at 6 lines. WKEYS is the id-key fallback;
-- ITEMROW_* bound the nested item-config walks to 2/session.
local WIDGET_TICK = 0
local WIDGET_LINES = 0
local WIDGET_EMIT_TICK = -1
local WKEYS_DONE = false
local ITEMROW_SEEN = {}
local ITEMROW_N = 0
local DECODE_FN = nil                   -- V5.6: the game's own decoder name, if it has one
local DECODE_SRC = nil                  -- V5.6: the table that holds DECODE_FN
local GRID_WORDS = { "flip", "tile", "pool", "grid", "idx", "card", "reward",
  "trigger", "draw", "pick", "claim", "cell", "seat", "slot", "package", "show", "pack" }

local function gridish(k)
  if type(k) ~= "string" then return false end
  local low = string.lower(k)
  for _, w in ipairs(GRID_WORDS) do
    if string.find(low, w, 1, true) then return true end
  end
  return false
end

-- V5.5 helpers shared by PKGCFG and ITEMROW: own-scalar k=v pairs (sorted, capped, truncated)
-- and the first TABLE-valued own key (sorted by key string, so the line is deterministic).
-- Both are read-only, pcall-guarded, and touch no io site.
local function scalarsOf(t, cap, trunc)
  -- V5.6: collect, then sort, THEN truncate. Cutting during the pairs() walk made the visible
  -- subset depend on hash order, so the same panel logged a different csv on every run — an
  -- acceptance run could not be reproduced from the capture. Scan is bounded at 200 own keys.
  local all, seen = {}, 0
  pcall(function()
    for k, v in pairs(t) do
      if seen >= 200 then break end
      seen = seen + 1
      local vt = type(v)
      if vt == "number" or vt == "boolean" then
        all[#all + 1] = tostring(k) .. "=" .. string.sub(tostring(v), 1, trunc)
      elseif vt == "string" then
        all[#all + 1] = tostring(k) .. "=" .. string.sub(v, 1, trunc)
      end
    end
    table.sort(all)
  end)
  local out = {}
  for i = 1, math.min(#all, cap) do out[i] = all[i] end
  return out
end

-- V6.17: one-level structural read. Own scalars plus, for each table-valued key, its own
-- scalars in braces. Sorted before the cap so two captures of the same state match.
local function deepOf(t, cap, trunc)
  local out, ks = {}, {}
  pcall(function()
    for k in pairs(t) do ks[#ks + 1] = k end
    table.sort(ks, function(a, b) return tostring(a) < tostring(b) end)
  end)
  local used = 0
  for _, k in ipairs(ks) do
    if used >= cap then break end
    local v = t[k]
    local tv = type(v)
    if tv == "number" or tv == "boolean" then
      out[#out + 1] = tostring(k) .. "=" .. tostring(v)
      used = used + 1
    elseif tv == "string" then
      out[#out + 1] = tostring(k) .. "=" .. string.sub(v, 1, trunc)
      used = used + 1
    elseif tv == "table" then
      local inner, iks = {}, {}
      pcall(function()
        for ik in pairs(v) do iks[#iks + 1] = ik end
        table.sort(iks, function(a, b) return tostring(a) < tostring(b) end)
      end)
      local ic = 0
      for _, ik in ipairs(iks) do
        if ic >= 6 then break end
        local iv = v[ik]
        local it = type(iv)
        if it == "number" or it == "boolean" then
          inner[#inner + 1] = tostring(ik) .. "=" .. tostring(iv)
          ic = ic + 1
        elseif it == "string" then
          inner[#inner + 1] = tostring(ik) .. "=" .. string.sub(iv, 1, trunc)
          ic = ic + 1
        end
      end
      out[#out + 1] = tostring(k) .. "={" .. table.concat(inner, ",") .. "}"
      used = used + 1
    end
  end
  return out
end

local function firstTableKey(t)
  local res
  pcall(function()
    local ks = {}
    for k, v in pairs(t) do
      if type(v) == "table" then ks[#ks + 1] = k end
    end
    table.sort(ks, function(a, c) return tostring(a) < tostring(c) end)
    if ks[1] ~= nil then res = ks[1] end
  end)
  return res
end

-- V5.6 (edit 3): an obfuscated slot key. Live printed {-1,-10,-2,…,0,c}; whether the config
-- table stores those as NUMERIC negatives or as "-N" STRINGS is not yet proven, so both shapes
-- count. tonumber() normalises them, so the sort and the DEC call stay deterministic.
local function negidx(k)
  if type(k) == "number" then
    if k < 0 then return k end
    return nil
  end
  if type(k) == "string" then
    local n = tonumber(k)
    if n ~= nil and n < 0 then return n end
  end
  return nil
end

local function negkey(k) return negidx(k) ~= nil end

-- V5.6 (edit 2): READ-ONLY guard for the decode-call probe. Two layers, and the blacklist
-- ALWAYS wins over the include pattern:
--   HARD  = the word appears anywhere in the name  -> mutating / state-changing verb
--   HEAD  = the name STARTS with the word          -> imperative UI verb (showReward, openPanel)
-- "draw" is in the brief's include pattern but is a SPEND action in this game, so HARD drops
-- it. Pure getters/readers survive (getShowPackage, readMsCfg, decodeNumber).
-- V5.8: "try" joins the list on the AUDITOR advisory - the live class carries tryLottery,
-- tryChangeCurChosePackageId and tryResetPackageId. Until now they survived the word scan and
-- were only kept out by the 5-slot alphabet window; now no try* name can ever be queued.
local CALL_HARD = { "claim", "buy", "spin", "draw", "pick", "click", "use", "set", "send",
  "sync", "del", "add", "take", "req", "save", "new", "create", "init", "ctor", "reset", "try" }
local CALL_HEAD = { "show", "open", "close", "play", "deal", "flip", "do", "on", "go", "run",
  "start", "stop", "refresh", "update", "clear", "hide", "apply", "grant", "reward" }

-- V5.6 C1: a decoder name is only usable if it STARTS with decode|confus|getvalue AND carries
-- none of the CALL_HARD verbs. safeDecode() is the single authority: it gates selection here
-- and is re-checked at the call site, so a hostile class exposing aDecodeClaimReward can never
-- be reached by either route (the old mid-name find() would have called it).
local function safeDecode(name)
  if type(name) ~= "string" then return nil end
  local low = string.lower(name)
  for _, w in ipairs(CALL_HARD) do
    if string.find(low, w, 1, true) then return nil end
  end
  if string.find(low, "^decode") or string.find(low, "^confus")
    or string.find(low, "^getvalue") then return name end
  return nil
end

-- V5.7: two narrow, live-proven read shapes may carry one mid-name HARD verb:
--   is…Claimed        -> a state predicate (isCardIdxClaimed)
--   getPackage…(Draw) -> a config getter (getPackageDraw, getPackageDrawNum)
-- Both require the getter prefix and the tolerated verb must be the ONLY violation, so
-- isClaimedAndBuyItem, isBuyClaimed, tryDrawCard and drawCard all still die.
local function hardOk(low)
  local hits = 0
  for _, w in ipairs(CALL_HARD) do
    if string.find(low, w, 1, true) then
      hits = hits + 1
      local okClaim = (w == "claim" and string.sub(low, 1, 2) == "is"
          and string.sub(low, -7) == "claimed")
      local okDraw = (w == "draw" and string.find(low, "^getpackage") == 1)
      if not (okClaim or okDraw) then return false end
    end
  end
  return hits <= 1
end

local function callish(name)
  if type(name) ~= "string" then return false end
  local low = string.lower(name)
  if not hardOk(low) then return false end
  for _, w in ipairs(CALL_HEAD) do
    if string.sub(low, 1, #w) == w then return false end
  end
  if string.find(low, "get", 1, true) or string.find(low, "read", 1, true)
    or string.find(low, "decode", 1, true) or string.find(low, "confus", 1, true)
    or string.find(low, "cfg", 1, true) then return true end
  if string.sub(low, 1, 2) == "is" then return true end          -- V5.7 predicate getter
  for _, w in ipairs({ "reward", "card", "slot", "show", "pack" }) do
    if string.find(low, w, 1, true) then return true end
  end
  return false
end

local function fmtResult(vals)
  local out = {}
  for _, v in ipairs(vals) do
    if #out >= 12 then break end
    local tv = type(v)
    if tv == "table" then
      local inner = {}
      pcall(function()
        -- V5.6: a SEQUENCE result keeps its position (slot -> reward order IS the answer), a
        -- DICT result is dumped as sorted k=v so repeated captures stay byte-stable.
        local seq, n = {}, 0
        for _, e in ipairs(v) do
          if n >= 200 then break end
          local te = type(e)
          if te == "number" or te == "string" or te == "boolean" then
            seq[#seq + 1] = tostring(e); n = n + 1
          elseif te == "table" then
            seq[#seq + 1] = "{" .. keylist(e, 8, false) .. "}"; n = n + 1
          end
        end
        local total = 0
        for _ in pairs(v) do total = total + 1 end
        if n > 0 and n == total then
          for i = 1, math.min(#seq, 12) do inner[i] = seq[i] end
        else
          for k, e in pairs(v) do
            if #inner >= 200 then break end
            local te = type(e)
            if te == "number" or te == "string" or te == "boolean" then
              inner[#inner + 1] = tostring(k) .. "=" .. tostring(e)
            elseif te == "table" then
              inner[#inner + 1] = tostring(k) .. "={" .. keylist(e, 8, false) .. "}"
            end
          end
          inner = sortedCapped(inner, 12)
        end
      end)
      out[#out + 1] = "{" .. table.concat(inner, ",") .. "}"
    elseif tv == "number" or tv == "string" or tv == "boolean" then
      out[#out + 1] = string.sub(tostring(v), 1, 24)
    else
      out[#out + 1] = tv
    end
  end
  return table.concat(out, " ")
end

-- V5.7 (edit 1): the live LOT-class map proves the real read API exists, and the alphabetised
-- generic sweep burned all five slots on getCardShowRes/getCurChosePackageId/getDrops/
-- getPackageBigRewardNum/getPackageStatus before reaching getRewardByIdx. These five names are
-- hard-coded literals (never a pattern), resolved class-then-instance, and still pass the same
-- callish/HARD gate before a single pcall. Own budget: 4 lines per session; a missing name
-- prints NAME <k> err once, not once per index.
local PRIO_DONE = false
local PRIO_SEQ = 0                                  -- V5.8: r1, r2, r3 at most
local PRIO_TAG = ""
local LOT_L, LOT_CLS = nil, nil                     -- V5.8: cached handles for a re-run
local PRIO_NAMES = { "getRewardByIdx", "readSkinRewardIds", "isCardIdxClaimed",
  "getPackageDrawNum", "getPackageDraw" }
local function prioOk(name)
  for _, n in ipairs(PRIO_NAMES) do
    if n == name then return true end
  end
  return false
end

local function rowDesc(r)
  if type(r) ~= "table" then return tostring(r) end
  local sc, tv = {}, {}
  pcall(function()
    for k, v in pairs(r) do
      if type(v) == "table" then
        tv[#tv + 1] = tostring(k) .. "={" .. keylist(v, 8, false) .. "}"
      elseif type(v) == "number" or type(v) == "string" or type(v) == "boolean" then
        sc[#sc + 1] = tostring(k) .. "=" .. string.sub(tostring(v), 1, 24)
      end
    end
    table.sort(sc)
    table.sort(tv)
  end)
  local out = {}
  for i = 1, math.min(#sc, 6) do out[#out + 1] = sc[i] end
  for i = 1, math.min(#tv, 2) do out[#out + 1] = tv[i] end
  return "{" .. table.concat(out, ",") .. "}"
end

local function prioDump(L, cls)
  if PRIO_DONE then return end
  if type(L) ~= "table" then return end
  PRIO_DONE = true
  PRIO_SEQ = PRIO_SEQ + 1
  PRIO_TAG = "PRIO r" .. PRIO_SEQ .. " "            -- V5.8: tag every priority line with its run
  local budget = 4
  local function emit(line)
    if budget <= 0 then return end
    budget = budget - 1
    pcall(function() log(PRIO_TAG .. line) end)     -- V5.8: r<n> tagged
  end
  local function get(name)
    local f
    pcall(function()
      if type(cls) == "table" and type(cls[name]) == "function" then f = cls[name]
      elseif type(L[name]) == "function" then f = L[name] end
    end)
    if not (prioOk(name) and callish(name)) then return nil end   -- literal + gate, both ways
    return f
  end

  local f = get("getRewardByIdx")
  if f == nil then
    emit("NAME getRewardByIdx err")
  else
    local parts = {}
    for i = 1, 10 do
      local ok, r = pcall(function() return f(L, i) end)
      parts[i] = (ok and r ~= nil) and rowDesc(r) or "-"
    end
    local out = {}
    for i = 1, 10 do out[#out + 1] = i .. "=" .. parts[i] end
    emit("RIDXS: " .. table.concat(out, "|"))
  end

  local g = get("readSkinRewardIds")
  if g == nil then
    emit("NAME readSkinRewardIds err")
  else
    local ok, r = pcall(function()
      local a, x, y = g(L)
      return { a, x, y }
    end)
    emit("SKINIDS: " .. (ok and fmtResult(r) or "err"))
  end

  local h = get("isCardIdxClaimed")
  if h == nil then
    emit("NAME isCardIdxClaimed err")
  else
    local cs = {}
    for i = 1, 10 do
      local ok, v = pcall(function() return h(L, i) end)
      cs[#cs + 1] = i .. "=" .. ((not ok) and "-" or tostring(v))
    end
    emit("CLAIMED: {" .. table.concat(cs, ",") .. "}")
  end

  local d1, d2 = get("getPackageDrawNum"), get("getPackageDraw")
  if d1 == nil and d2 == nil then
    emit("NAME getPackageDrawNum err")
  else
    local s1, s2 = "-", "-"
    if d1 then
      local ok, v = pcall(function() return d1(L) end)
      s1 = ok and rowDesc(v) or "err"
    end
    if d2 then
      local ok, v = pcall(function() return d2(L) end)
      s2 = ok and rowDesc(v) or "err"
    end
    emit("DRAWNUM: num=" .. s1 .. " draw=" .. s2)
  end
end

-- V5.4 (P1 payload) / V5.5 (dict-walk): D._avDrawPackageCfg is keyed by packageId (Data.dump
-- L2502-2503: anniversary_draw_package). LIVE V5.4 proved the rows are DICT-shaped: keys
-- {1,2,3,4,5,6,7,8} holding NON-ARRAY tables, so #v == 0 and the array walk printed empty
-- sub-lines (R:3 n=0 | r1:{}). Walk own keys instead: a header line with the row's keys plus
-- its own scalars, then up to 3 per-entry lines (entry keys, entry scalars, and the entry's
-- FIRST table child's keys + scalars, one level only). Total <= 4 lines per session, still on
-- the PKGCFG_DONE flag, no new io site.
local function pkgcfgDump(pkgId)
  if PKGCFG_DONE then return end
  if pkgId == nil then return end          -- unknown id: retry on a later probe
  PKGCFG_DONE = true
  local row, cfg, cfgks
  pcall(function()
    local D2 = g("D")
    if type(D2) == "table" then cfg = D2._avDrawPackageCfg end
  end)
  pcall(function() if type(cfg) == "table" then row = cfg[pkgId] end end)
  if type(row) ~= "table" then
    pcall(function() if type(cfg) == "table" then cfgks = keylist(cfg, 40, false) end end)
    pcall(function()
      log("PKGCFG nil | cfgkeys:" .. (cfgks and ("{" .. cfgks .. "}") or "nil"))
    end)
    return
  end
  local rkeys = "nil"
  pcall(function() rkeys = keylist(row, 60, false) end)
  local rsc = scalarsOf(row, 10, 24)
  pcall(function()
    log("PKGCFG " .. tostring(pkgId) .. " keys:{" .. rkeys .. "} scalars:{"
      .. table.concat(rsc, ",") .. "}")
  end)
  local subs = {}
  pcall(function()
    for k, v in pairs(row) do
      if type(v) == "table" then
        subs[#subs + 1] = { k = tostring(k), v = v }
      end
    end
  end)
  pcall(function() table.sort(subs, function(a, b) return a.k < b.k end) end)
  local emitted = 0
  for _, e in ipairs(subs) do
    if emitted >= 3 then break end           -- <= 4 PKGCFG lines/session, header included
    emitted = emitted + 1
    local sub
    pcall(function()
      sub = "PKGCFG " .. tostring(pkgId) .. "." .. e.k .. " keys:{" .. keylist(e.v, 12, false) .. "}"
      local esc = scalarsOf(e.v, 10, 24)
      if #esc > 0 then sub = sub .. " | s:{" .. table.concat(esc, ",") .. "}" end
      local ck = firstTableKey(e.v)
      if ck ~= nil then
        local cv = e.v[ck]
        sub = sub .. " | c:" .. tostring(ck) .. ":{" .. keylist(cv, 12, false) .. "}"
        local csc = scalarsOf(cv, 10, 24)
        if #csc > 0 then sub = sub .. " | cv:{" .. table.concat(csc, ",") .. "}" end
      end
    end)
    pcall(function() log(sub) end)
  end

  -- V5.6 (edit 3): the ConfusedNumber row. Live V5.5 cut entry 3 at the cap-10 csv, so slot -6
  -- never printed. One extra line, scalars cap 14 for THIS line only, one segment per entry
  -- that carries negative keys, plus the count flags. If the game exposes a decoder
  -- (DECODE_FN) it is called once on the last negative key's value: read-only, pcall-guarded.
  local negName, negRow
  pcall(function()
    for _, e in ipairs(subs) do
      if negName == nil then
        for k in pairs(e.v) do
          if negkey(k) then negName, negRow = e.k, e.v break end
        end
      end
    end
  end)
  if negName == nil then return end
  local parts, flags = {}, {}
  pcall(function()
    for _, e in ipairs(subs) do
      if #parts >= 4 then break end
      local neg = false
      for k in pairs(e.v) do
        if negkey(k) then neg = true break end
      end
      if neg then
        local sc = scalarsOf(e.v, 14, 24)
        parts[#parts + 1] = "R" .. e.k .. " keys:{" .. keylist(e.v, 14, false) .. "}"
          .. (#sc > 0 and (" vals:{" .. table.concat(sc, ",") .. "}") or "")
      end
      if e.v.c ~= nil then flags[#flags + 1] = e.k .. "=" .. tostring(e.v.c) end
    end
  end)
  pcall(function()
    log("CNDEC " .. tostring(pkgId) .. " " .. table.concat(parts, " | R")
      .. (#flags > 0 and (" | c:{" .. table.concat(flags, ",") .. "}") or ""))
  end)
  if DECODE_FN == nil then return end
  local dn = safeDecode(DECODE_FN)      -- C1: re-checked here, not only at selection time
  if dn == nil then return end
  local fk, fv
  pcall(function()
    local ks = {}
    for k, v in pairs(negRow) do
      if negidx(k) ~= nil and (type(v) == "number" or type(v) == "string") then
        ks[#ks + 1] = k
      end
    end
    table.sort(ks, function(x, y) return negidx(x) > negidx(y) end)
    if #ks > 0 then fk = ks[1]; fv = negRow[fk] end
  end)
  if fv == nil then return end
  local ok, r = pcall(function()
    local a, x = DECODE_SRC[dn](DECODE_SRC, fv)
    return { a, x }
  end)
  pcall(function()
    log("DEC " .. tostring(dn) .. "(" .. tostring(fv) .. ",k" .. tostring(fk) .. ")"
      .. (ok and (" -> {" .. fmtResult(r) .. "}") or " err"))
  end)end

-- V5.4: one bounded lottery probe. Returns true only when the module table actually
-- resolved, so a lazy/unbuilt module never burns the once-flag (caller retries next attempt).
local function lotProbe(M0)
  if LOT_DONE then
    -- V5.8: a board-ish panel cleared PRIO_DONE to recalibrate flip -> index order.
    if not PRIO_DONE then pcall(prioDump, LOT_L, LOT_CLS) end
    -- module already dumped: retry ONLY the package-config payload if it never landed
    if not PKGCFG_DONE then
      local pid
      pcall(function()
        local L = type(M0) == "table" and M0._moduleLottery
        local D2 = type(L) == "table" and (L._data or L._meta)
        if type(D2) == "table" then pid = D2.packageId end
      end)
      pcall(pkgcfgDump, pid)
    end
    return true
  end
  local L
  pcall(function() if type(M0) == "table" then L = M0._moduleLottery end end)
  if type(L) ~= "table" then return false end     -- do NOT consume LOT_DONE
  LOT_DONE = true

  -- (a) own keys
  local lkeys = "nil"
  pcall(function() lkeys = keylist(L, 60, false) end)
  pcall(function() log("LOTTERY keys: " .. lkeys) end)

  -- V5.6 (edit 1): the methods live on the CLASS table (34-disasm pattern), not on the module
  -- instance. One line: class keys, plus the metatable __index chain only when it exists.
  local cls
  pcall(function() if type(L.class) == "table" then cls = L.class end end)
  local mms
  pcall(function()
    local mt = getmetatable(L)
    if type(mt) == "table" then
      local ix = mt.__index
      if type(ix) == "table" and ix ~= L then mms = keylist(ix, 50, false) end
    end
  end)
  local ckeys = "nil"
  pcall(function() ckeys = keylist(cls, 50, false) end)
  pcall(function()
    log("LOT-class keys:{" .. ckeys .. "}" .. (mms and (" | metamethods:{" .. mms .. "}") or ""))
  end)
  LOT_L, LOT_CLS = L, cls                          -- V5.8: keeps a re-arm possible later
  pcall(prioDump, L, cls)                          -- V5.7 edit 1: own 4-line budget

  -- V5.6 (edit 3, first half): is there a decode hook for the obfuscated ints? The values are
  -- plain numbers, so the only route is the game's own decoder name. Recorded for pkgcfgDump.
  pcall(function()
    for _, src in ipairs({ cls, L }) do
      if type(src) == "table" and DECODE_FN == nil then
        local ks = {}
        for k, v in pairs(src) do
          if type(k) == "string" and type(v) == "function" then ks[#ks + 1] = k end
        end
        table.sort(ks)
        for _, k in ipairs(ks) do
          if safeDecode(k) then DECODE_FN, DECODE_SRC = k, src break end
        end
      end
    end
  end)

  -- (b) LOT-live explicit reads: the axes that answered live, all under pcall
  local show, pnum, cost = "?", "?", "?"
  pcall(function()
    local sp = L._showPackageIds
    if type(sp) == "table" then
      local t = {}
      for i = 1, math.min(#sp, 12) do t[#t + 1] = tostring(sp[i]) end
      show = "{" .. table.concat(t, ",") .. "}"
    elseif sp ~= nil then show = tostring(sp) end
  end)
  pcall(function() if L._packageNum ~= nil then pnum = tostring(L._packageNum) end end)
  pcall(function() if L._costCid ~= nil then cost = tostring(L._costCid) end end)
  pcall(function() log("LOT-live: show=" .. show .. " pkgNum=" .. pnum .. " costCid=" .. cost) end)

  -- (c) _data/_meta: keys + typed scalars/tables
  local D2
  pcall(function() D2 = L._data or L._meta end)
  local dkeys, typed = "nil", {}
  local pkgId
  pcall(function()
    if type(D2) == "table" then
      dkeys = keylist(D2, 60, false)
      pkgId = D2.packageId
      for k, v in pairs(D2) do
        if #typed >= 200 then break end
        local vt = type(v)
        if vt == "number" then
          typed[#typed + 1] = tostring(k) .. "=T(" .. tostring(v) .. ")"
        elseif vt == "boolean" then
          typed[#typed + 1] = tostring(k) .. "=" .. tostring(v)
        elseif vt == "string" and #v <= 40 then
          typed[#typed + 1] = tostring(k) .. "=" .. tostring(v)
        elseif vt == "table" then
          local ks = "?"
          pcall(function() ks = keylist(v, 8, false) end)
          typed[#typed + 1] = tostring(k) .. "=tbl:{" .. ks .. "}"
        end
      end
      typed = sortedCapped(typed, 15)
    end
  end)
  pcall(function()
    log("LOT-data keys: " .. dkeys .. (#typed > 0 and (" | " .. table.concat(typed, ",")) or ""))
  end)

  -- (d) filter-based tables
  local cands = {}
  pcall(function()
    local seen = {}
    local function add(t)
      if type(t) ~= "table" or seen[t] then return end
      seen[t] = true
      for k, v in pairs(t) do
        if gridish(k) and type(v) == "table" and #v > 0 then
          cands[#cands + 1] = { k = tostring(k), v = v }
        end
      end
    end
    add(L)
    pcall(function() add(L._data) end)
    pcall(function() add(L._meta) end)
  end)
  pcall(function() table.sort(cands, function(a, b) return a.k < b.k end) end)
  local tabs = {}
  pcall(function()
    for _, c in ipairs(cands) do
      if #tabs >= 4 then break end
      local vals = {}
      pcall(function()
        for i = 1, math.min(#c.v, 12) do
          local e = c.v[i]
          local et = type(e)
          if et == "number" or et == "string" then vals[#vals + 1] = tostring(e) end
        end
      end)
      if #vals > 0 then tabs[#tabs + 1] = c.k .. "{" .. table.concat(vals, ",") .. "}" end
    end
  end)
  pcall(function() log("LOT-tables: " .. table.concat(tabs, " ")) end)

  -- V5.6 (edit 2): call the game's OWN read-only decoders as (module, packageId). Max 5
  -- lines/session; a thrown error still counts toward the cap. callish() has already removed
  -- every mutating/imperative name (claim, spin, draw, set, buy, show*, open*) before the
  -- first pcall, so the candidate list is getters, readers and decoders only.
  local cands = {}
  pcall(function()
    local byName, pairsOut = {}, {}
    for _, src in ipairs({ cls, L }) do
      if type(src) == "table" then
        for k, v in pairs(src) do
          if type(k) == "string" and type(v) == "function" and callish(k)
            and not byName[k] then
            byName[k] = true
            pairsOut[#pairsOut + 1] = { k = k, v = v }
          end
        end
      end
    end
    -- V5.6 C3: sort first, then drop a name whose FUNCTION was already queued. A method exposed
    -- on both the class and the instance used to burn two of the five CALL slots.
    table.sort(pairsOut, function(x, y) return x.k < y.k end)
    local byFn = {}
    for _, e in ipairs(pairsOut) do
      if not byFn[e.v] then
        byFn[e.v] = true
        cands[#cands + 1] = e.k
      end
    end
  end)
  local called = 0
  for _, name in ipairs(cands) do
    if called >= 5 then break end
    called = called + 1
    local fn
    pcall(function()
      if type(cls) == "table" and type(cls[name]) == "function" then fn = cls[name] end
      if fn == nil and type(L) == "table" and type(L[name]) == "function" then fn = L[name] end
    end)
    if fn ~= nil then
      local ok, r = pcall(function()
        local a, x, y, z = fn(L, pkgId or 1002)
        return { a, x, y, z }
      end)
      if ok then
        pcall(function() log("CALL " .. name .. "(pkg) -> {" .. fmtResult(r) .. "}") end)
      else
        pcall(function() log("CALL " .. name .. "(pkg) err") end)
      end
    end
  end

  pcall(pkgcfgDump, pkgId)
  return true
end

-- V5.5 (edits 3 + 4): the tile's own id key, then the nested item-config block.
-- Live V5.4: WIDGETS rows carry __pid/_cid/_num/_quality (id key = _cid) and
-- ITEMCFG vals showed the readable block is a TABLE at a numeric index (~9 of 1..14), so
-- nothing is guessed: the nested table's OWN scalars are dumped, and a scalar that looks
-- like a human name (alpha, >3 chars, not http/icon/sid prefixed) gets an ITEMNAME line.
local function idish_key(k)
  if type(k) ~= "string" or k == "__pid" then return false end
  local low = string.lower(k)
  return (string.find(low, "pkg", 1, true) or string.find(low, "package", 1, true)
      or string.find(low, "id", 1, true)) and true or false
end

local function cidOf(w)
  local best
  pcall(function()
    local ks = {}
    for k, v in pairs(w) do
      if #ks < 8 and type(k) == "string" and type(v) == "number" then
        local low = string.lower(k)
        if string.find(low, "cid", 1, true) or string.find(low, "cfgid", 1, true) then
          ks[#ks + 1] = k
        end
      end
    end
    table.sort(ks)
    if ks[1] ~= nil then best = w[ks[1]] end
  end)
  return best
end

local function nameish(v)
  if type(v) ~= "string" then return false end
  if #v <= 3 or #v > 48 then return false end
  local low = string.lower(v)
  if string.find(low, "http", 1, true) or string.find(low, "icon", 1, true)
    or string.find(low, "sid", 1, true) then return false end
  -- asset ids are path-ish (i_gold, ui/tex, 1.2.3): a display name is letters, spaces and a
  -- few marks. Without this the ITEMNAME pick depends on Lua's undefined pairs order.
  if string.find(v, "[_/\\:%.]") then return false end
  if not string.find(v, "^%a") then return false end
  return not string.find(v, "[^%a%d %-%']")
end

local function itemRowProbe(iw)
  local cid
  pcall(function()
    for i = 1, 12 do
      local w = iw[i]
      if type(w) == "table" then
        local c = cidOf(w)
        if type(c) == "number" and not ITEMROW_SEEN[c] then cid = c break end
      end
    end
  end)
  if cid == nil then return end
  ITEMROW_SEEN[cid] = true
  if ITEMROW_N >= 2 then return end
  ITEMROW_N = ITEMROW_N + 1
  local row
  pcall(function()
    local D2 = g("D")
    if type(D2) == "table" and type(D2._itemConfig) == "table" then row = D2._itemConfig[cid] end
  end)
  local nested
  pcall(function()
    if type(row) ~= "table" then return end
    for i = 1, 14 do
      if type(row[i]) == "table" then nested = row[i] break end
    end
    if nested == nil then
      local nk = firstTableKey(row)
      if nk ~= nil then nested = row[nk] end
    end
  end)
  if type(nested) ~= "table" then
    pcall(function() log("ITEMROW " .. tostring(cid) .. " nested:nil") end)
    return
  end
  local kv, cand = {}, nil
  pcall(function()
    for k, v in pairs(nested) do
      if #kv >= 200 then break end
      local vt = type(v)
      if vt == "number" or vt == "boolean" then
        kv[#kv + 1] = tostring(k) .. "=" .. tostring(v)
      elseif vt == "string" then
        kv[#kv + 1] = tostring(k) .. "=" .. string.sub(v, 1, 32)
        if nameish(v) and (cand == nil or tostring(k) == "name") then cand = v end
      end
    end
    kv = sortedCapped(kv, 12)
  end)
  pcall(function()
    log("ITEMROW " .. tostring(cid) .. " nested:{" .. table.concat(kv, ",") .. "}")
  end)
  if cand ~= nil then
    pcall(function() log("ITEMNAME " .. tostring(cid) .. "=" .. string.sub(cand, 1, 32)) end)
  end
end

-- V5.6 (edit 4): sibling position of a widget, read through whatever transform the widget
-- actually exposes. Order is deterministic (sorted own keys) because pairs() over a 19-key
-- widget landed on a different handle every tick in the live capture.
local function posOf(w)
  local res
  pcall(function()
    if type(w.GetSiblingIndex) == "function" then
      local ok, v = pcall(function() return w:GetSiblingIndex() end)
      if ok and v ~= nil then res = tostring(v) return end
    end
    local go = w.gameObject
    if go ~= nil then
      local tf = go.transform
      if tf ~= nil and type(tf.GetSiblingIndex) == "function" then
        local ok, v = pcall(function() return tf:GetSiblingIndex() end)
        if ok and v ~= nil then res = tostring(v) return end
      end
    end
    local ks = {}
    for k in pairs(w) do
      if type(k) == "string" and #ks < 200 then ks[#ks + 1] = k end
    end
    table.sort(ks)
    for _, k in ipairs(ks) do
      local low = string.lower(k)
      if string.find(low, "_tf", 1, true) or string.find(low, "_go", 1, true) then
        local v = w[k]
        if v ~= nil then
          if type(v.GetSiblingIndex) == "function" then
            local ok, n = pcall(function() return v:GetSiblingIndex() end)
            if ok and n ~= nil then res = tostring(n) .. "@" .. k return end
          end
          local t2 = v.transform
          if t2 ~= nil and type(t2.GetSiblingIndex) == "function" then
            local ok, n = pcall(function() return t2:GetSiblingIndex() end)
            if ok and n ~= nil then res = tostring(n) .. "@" .. k .. ".tf" return end
          end
        end
      end
    end
  end)
  return res or "?"
end

-- V5.7 (edit 2): the carousel panel keeps the OTHER five tiles in panel-bound handles
-- (_goIcon1..5, _imgIcon1..2) instead of the recycled 5-slot ItemWidget pool. Most are userdata,
-- so an empty {} segment is still the telemetry that names the shape - and if any of them does
-- expose _cid/_num, that is exactly the missing 5-of-10 binding. 3 lines, once per session.
local STAT_DONE = false
local STAT_KEYS = { "_goIcon1", "_goIcon2", "_goIcon3", "_goIcon4", "_goIcon5",
  "_imgIcon1", "_imgIcon2" }

local function statDump(panel)
  if STAT_DONE then return end
  STAT_DONE = true
  local segs = {}
  pcall(function()
    for _, k in ipairs(STAT_KEYS) do
      local v = panel[k]
      if v ~= nil then
        local seg = "n:" .. k .. " {" .. keylist(v, 10, false) .. "}"
        local sc = scalarsOf(v, 6, 24)
        if #sc > 0 then seg = seg .. " s:{" .. table.concat(sc, ",") .. "}" end
        local extra = {}
        pcall(function()
          if v._cid ~= nil then extra[#extra + 1] = "cid=" .. tostring(v._cid) end
          if v._num ~= nil then extra[#extra + 1] = "num=" .. tostring(v._num) end
        end)
        if #extra > 0 then seg = seg .. " " .. table.concat(extra, " ") end
        segs[#segs + 1] = seg
      end
    end
  end)
  local lines, i = 0, 1
  while i <= #segs and lines < 3 do
    local chunk = {}
    for j = i, math.min(i + 2, #segs) do chunk[#chunk + 1] = segs[j] end
    i = i + 3
    lines = lines + 1
    pcall(function() log("STAT " .. lines .. " " .. table.concat(chunk, " | ")) end)
  end
  if lines == 0 then
    pcall(function() log("STAT none (no _goIcon/_imgIcon handle on this panel)") end)
  end
end

-- V5.6: WIDGETS is now PER-TICK, capped at 6 LINES/session, labelled `WIDGETS t<n> page=<p>`.
-- Live V5.5 proved why: the ItemWidget pool binds lazily, so the first tick showed 5 of 10
-- tiles and the session-wide page flag froze the answer at 5. One tick can reach widgetsDump
-- twice (the grid tick calls it directly, boardAttempt calls it again), so WIDGET_EMIT_TICK
-- collapses the pair: one line per UI tick, and WIDGET_TICK is bumped by the openPanel wrapper.
-- Guards kept: _itemWidgets must be a table (elite panels skip silently) and an empty row set
-- does not spend a line.
-- V5.6 also widens the id-key scan from 8 to 24 own keys: the live 19-key widget put _cid
-- outside the first 8 pairs() hits, so hasId came back false, WKEYS fired, and ITEMROW never
-- ran — the exact P1 answer the build exists to fetch.
local function widgetsDump(panel)
  if type(panel) ~= "table" then return end
  if WIDGET_LINES >= 6 or WIDGET_EMIT_TICK == WIDGET_TICK then return end
  local iw
  pcall(function() iw = panel._itemWidgets end)
  if type(iw) ~= "table" then return end          -- elite panel: nothing to consume
  local page = "?"
  pcall(function() page = tostring(panel._page) end)
  if page == "nil" then page = "?" end
  local wout, hasId, first = {}, false, nil
  pcall(function()
    for i = 1, 12 do
      local w = iw[i]
      if type(w) == "table" then
        if first == nil then first = w end
        local rk = 0
        local names = {}
        for k in pairs(w) do
          if rk >= 200 then break end
          rk = rk + 1
          names[#names + 1] = k
          if idish_key(k) then hasId = true end
        end
        -- V5.6: every name is tested, so hasId no longer depends on pairs() order (the live
        -- V5.5 capture missed _cid in the first 8 hits and silently skipped the item walk).
        local all = {}
        for _, k in ipairs(names) do
          local v = w[k]
          local vt = type(v)
          if vt == "number" or vt == "boolean" then
            all[#all + 1] = tostring(k) .. "=" .. tostring(v)
          elseif vt == "string" then
            all[#all + 1] = tostring(k) .. "=" .. string.sub(v, 1, 24)
          end
        end
        table.sort(all)
        local kv = {}
        for i = 1, math.min(#all, 8) do kv[i] = all[i] end
        local btn = "?"
        pcall(function() btn = tostring(w._btnClick ~= nil) end)
        wout[#wout + 1] = i .. ":{" .. table.concat(kv, ",") .. "} pos:" .. posOf(w)
          .. " btn:" .. btn
      end
    end
  end)
  if #wout == 0 then return end                   -- nothing to say: the tick stays free
  WIDGET_LINES = WIDGET_LINES + 1
  WIDGET_EMIT_TICK = WIDGET_TICK
  pcall(function()
    log("PREVIEW t" .. WIDGET_TICK .. " page=" .. page .. " " .. table.concat(wout, " "))
  end)
  pcall(statDump, panel)                          -- V5.7 edit 2: static tiles, once
  if hasId then
    pcall(itemRowProbe, iw)                       -- edit 3: the id key exists, walk its config
  elseif not WKEYS_DONE then
    WKEYS_DONE = true                             -- edit 4: prove the 8-cap cut nothing (cap 20)
    local ks = "?"
    pcall(function() ks = keylist(first, 20, false) end)
    pcall(function() log("WKEYS: " .. ks) end)
  end
end

-- V5.4: once/session at the first successful board read. Live proved the rows are
-- NUMERIC-keyed ({1,12,14,2,3,4,6,8,9}) and the names/SIDs sit at those indices, so append
-- the actual values for 1..14. No guessing of a field name: item= still uses _name if any.
local function itemcfgDump(cid)
  if ITEMCFG_DONE then return end
  ITEMCFG_DONE = true
  local ks, vals = "nil", ""
  pcall(function()
    local D2 = g("D")
    if type(D2) == "table" and type(D2._itemConfig) == "table" then
      local it = D2._itemConfig[cid]
      if type(it) == "table" then
        ks = keylist(it, 40, false)
        local out = {}
        for i = 1, 14 do
          local v = it[i]
          if type(v) == "table" then
            out[#out + 1] = "tbl"                 -- V5.8: the address varied per run; shape is
          elseif v ~= nil and type(v) ~= "function" then   -- all a capture can honestly say
            out[#out + 1] = string.sub(tostring(v), 1, 24)
          end
        end
        if #out > 0 then vals = " | vals:{" .. table.concat(out, ",") .. "}" end
      end
    end
  end)
  pcall(function() log("ITEMCFG keys: " .. tostring(cid) .. ":{" .. ks .. "}" .. vals) end)
end

-- One dump attempt: one log write at most. Hard-capped at BOARD_CAP per session.
local BIGCFG_SEEN = {}                  -- V6.17: one config-shape line per unnamed id
local function boardAttempt(src, panel)
  if BOARD_DONE then
    -- board already read (possibly on a panel-less boot tick): still let a later panel tick
    -- emit WIDGETS (V5.5 per-page flags) and retry a lazy lottery module. No cap spent.
    pcall(widgetsDump, panel)
    pcall(lotProbe, annModel())
    return false
  end
  if BOARD_TRIES >= BOARD_CAP then return false end
  BOARD_TRIES = BOARD_TRIES + 1
  local M = annModel()
  local M0 = M                         -- V5.4: wrapper, kept for the lottery/grid probe
  if not M then
    -- a boot attempt can beat login; hold the one-shot admonition for a real event
    if src ~= "boot" or BOARD_TRIES >= BOARD_CAP then pcall(failDump, "nil", nil) end
    return false
  end
  -- WIDGETS tracks the PANEL, not the ladder: emit as soon as a model resolves with a panel
  -- in hand, so a wrong-module ladder read or a spent boot probe cannot suppress it.
  pcall(widgetsDump, panel)
  -- V5.4: lottery/PKGCFG probe. A lazy module returns false WITHOUT consuming its flag, so
  -- it retries on the next attempt inside the cap-4 budget.
  pcall(lotProbe, M0)
  -- LIVE 2026-12-13 (own fail-dump): P._playerActivityAnniversary is the activity WRAPPER
  -- (keys _moduleCheckin/_moduleLottery/_moduleRecharge/_moduleTreasureHunting/...). The board
  -- module PlayerAnniversaryTreasureHunting (disasm 34: readMsReward/_maxMsNum/_bigRewardIdxes,
  -- _data = _meta) is its sub-module. Hop once; the flat V5.1 shape still resolves untouched.
  local readFn
  pcall(function() readFn = M.readMsReward end)
  if type(readFn) ~= "function" then
    local sub
    pcall(function() sub = M._moduleTreasureHunting end)
    if type(sub) == "table" then M = sub end
    pcall(function() readFn = M.readMsReward end)
  end
  local n = 0
  pcall(function() n = M._maxMsNum end)
  if type(n) ~= "number" then n = 0 end
  if type(readFn) ~= "function" or n < 1 then
    pcall(failDump, "partial", M)
    return false
  end
  if n > 400 then n = 400 end          -- hang guard only; the live board is 10 x 25 = 250
  local bigset, bigs = {}, {}
  pcall(function()
    local b = M._bigRewardIdxes
    if type(b) ~= "table" then return end
    for _, ix in ipairs(b) do
      bigset[ix] = true
      bigs[#bigs + 1] = tostring(ix)
    end
  end)
  local itemCfg
  pcall(function()
    local D2 = g("D")
    if type(D2) == "table" then itemCfg = D2._itemConfig end
  end)
  local parts, broke, firstCid = {}, false, nil
  for i = 1, n do
    local okR, cid, num = pcall(readFn, M, i)
    if not okR then
      broke = true
      break
    end
    if i == 1 then firstCid = cid end
    local inm = ""
    pcall(function()
      if type(itemCfg) == "table" then
        local it = itemCfg[cid]
        if type(it) == "table" and type(it._name) == "string" then inm = it._name end
      end
    end)
    parts[#parts + 1] = i .. ":{cfgId=" .. tostring(cid) .. ",num=" .. tostring(num)
      .. ",item=" .. inm .. (bigset[i] and ",BIG=1" or "") .. "}"
  end
  -- V6.17: emit what was read even when row i+1 breaks, so a short board still gives data.
  local d, co, ms
  pcall(function() d = M._data end)
  pcall(function() if type(d) == "table" then co = d.claimIdx end end)
  pcall(function() if type(d) == "table" then ms = d.msId end end)
  local claim = "?"
  pcall(function() claim = readClaim(co) end)
  local step = "?"
  pcall(function() step = readClaim(ms) end)
  pcall(function()
    log("BOARD(live) big=" .. table.concat(bigs, ",") .. " now=" .. claim .. " step=" .. step
      .. " n=" .. tostring(n) .. (broke and " STOPPED" or ""))
  end)
  -- V6.17: 50 rows per line. 250 rows do not fit one log line, and a block is easier to diff.
  local bi = 1
  while bi <= #parts do
    local bj = math.min(bi + 49, #parts)
    pcall(function()
      log("BOARD rows " .. bi .. "-" .. bj .. " | " .. table.concat(parts, " ", bi, bj))
    end)
    bi = bj + 1
  end
  -- V6.17: the two ids with no name in this dump get their own config shape, once per id.
  pcall(function()
    for _, cid in ipairs({ 110001, 120001 }) do
      if not BIGCFG_SEEN[cid] then
        BIGCFG_SEEN[cid] = true
        local it
        pcall(function()
          local D2 = g("D")
          if type(D2) == "table" and type(D2._itemConfig) == "table" then it = D2._itemConfig[cid] end
        end)
        if type(it) == "table" then
          log("BIGCFG " .. cid .. " keys:{" .. keylist(it, 40, false) .. "} flat:{"
            .. table.concat(deepOf(it, 40, 24), ",") .. "}")
        else
          log("BIGCFG " .. cid .. " no _itemConfig entry")
        end
      end
    end
  end)
  if broke then
    pcall(failDump, "partial", M)
    return false
  end
  BOARD_DONE = true
  pcall(itemcfgDump, firstCid)
  return true
end

-- ============ ELITE ============
local PAINT_OK_LOGGED = false
local PAINT_FAIL_LOGGED = false
local TIP_STRIP = nil
local STRIP_POS_LOGGED = false
local STRIP_TEXT_LOGGED = false
local STRIP_FONT_LOGGED = false
local STRIP_FONT_CAP = 54   -- chars that fit on one strip line at the prompt font (live V6.18: 58 = 917 px)

-- V6.21: the strip carries the five names AND the true pick line, so both must fit the two lines
-- between the prompt and the Confirm button. Shrink the cloned label font when a line is longer.
-- If the text component has no numeric fontSize, the fact is logged once and the text still shows.
local function fitStripFont(panel, comp, s, tipClass)
  if comp == nil then return false end
  local maxLine = 0
  for line in string.gmatch(s, "[^\n]+") do
    if #line > maxLine then maxLine = #line end
  end
  local base
  pcall(function() base = comp.fontSize end)
  if type(base) ~= "number" or base < 8 then
    if not STRIP_FONT_LOGGED then
      STRIP_FONT_LOGGED = true
      log("strip font unsupported cls=" .. tostring(tipClass) .. " maxline=" .. maxLine)
    end
    return false
  end
  if type(panel.__stripBase) ~= "number" then panel.__stripBase = base end
  local factor = 1
  if maxLine > STRIP_FONT_CAP then factor = STRIP_FONT_CAP / maxLine end
  local target = panel.__stripBase * factor
  local ok = false
  pcall(function()
    comp.fontSize = target
    local got = comp.fontSize
    ok = type(got) == "number" and math.abs(got - target) <= 0.75
  end)
  if not STRIP_FONT_LOGGED then
    STRIP_FONT_LOGGED = true
    log("strip font base=" .. tostring(panel.__stripBase) .. " new=" .. string.format("%.1f", target)
      .. " maxline=" .. maxLine .. " ok=" .. tostring(ok) .. " cls=" .. tostring(tipClass))
  end
  return ok
end

-- V6.5: the owner wants the regular card faces and symbols, plus the five names and their tags on
-- the bottom tip line. Do not write a card title, do not open _goDetail, and do not move or scale a
-- card. The game re-localizes its own _tmpTip after our write, so the strip goes on a clone of that
-- node; the game's own prompt stays visible, and the clone sits below it.
local function faceText(node, s)
  if node == nil then return false end
  local ok = false
  pcall(function()
    if node.text ~= nil then
      node.text = s
      ok = tostring(node.text) == s          -- read back: a LocalizeText setter may ignore it
    end
  end)
  if not ok then
    pcall(function()
      if type(node.SetText) == "function" then
        node:SetText(s)
        ok = (node.text == nil) or tostring(node.text) == s
      end
    end)
  end
  return ok
end

local function vec2(x, y)
  local v2 = g("Vector2")
  if v2 == nil then return nil end
  local out
  pcall(function()
    if type(v2.static) == "function" then
      out = v2.static(x, y)
    else
      out = v2(x, y)
    end
  end)
  return out
end

-- V6.5: clone the game's tip node once. The game's SetLocalize cannot touch this clone.
-- Keep the original visible; the clone sits below it. All calls are pcall-guarded; if the clone
-- cannot be made, the caller still writes the game's own tip node.
local function tipStripClone(self, s)
  local tip
  pcall(function() tip = self._tmpTip end)
  if tip == nil then return false end
  local go
  pcall(function() go = tip.gameObject end)
  if go == nil then return false end
  local clone = self.__tipClone
  local valid = false
  pcall(function() valid = clone ~= nil and clone.activeSelf ~= nil end)
  if not valid then
    self.__tipClone = nil
    clone = nil
  end
  if clone == nil then
    pcall(function()
      local parent = go.transform.parent
      clone = UnityEngine.Object.Instantiate(go, parent)
    end)
    if clone == nil then return false end
    self.__tipClone = clone
    self.__stripBase = nil          -- V6.21: read the fresh clone's own font size once
    pcall(function() clone.name = "EliteNameStrip" end)
    pcall(function() clone.transform:SetAsLastSibling() end)
    for _, cn in ipairs({ "LocalizeText", "UILocalizeText", "LocalizationText" }) do
      pcall(function()
        local loc = clone:GetComponent(cn)
        if loc then loc.enabled = false end
      end)
    end
  end
  -- V6.9: the prompt node's Text can be a child, so look through the clone. Set the first
  -- visible Text, then leave the game's own prompt text untouched (the caller skips it).
  -- V6.13: live V6.12 said 'strip clone text FAIL'. The tip's own .text works, so set the
  -- clone through the SAME component class as the tip first, then the known UI classes.
  local tipClass
  pcall(function() tipClass = tip:GetType().FullName end)
  local function setTextDeep(node)
    local done = false
    local hit = nil
    pcall(function()
      local t
      if tipClass then t = node:GetComponent(tipClass) end
      if t == nil then t = node:GetComponent("UnityEngine.UI.Text, UnityEngine.UI") end
      if t == nil then t = node:GetComponent("Text") end
      if t == nil then t = node:GetComponent("UILabel") end
      if t then
        done = faceText(t, s)
        if done then hit = t end
      end
    end)
    if done then return true, hit end
    pcall(function()
      local m = node:GetComponent("TMPro.TextMeshProUGUI, Unity.TextMeshPro")
      if m then
        done = faceText(m, s)
        if done then hit = m end
      end
    end)
    if done then return true, hit end
    local n = 0
    pcall(function() n = node.transform.childCount end)
    for i = 0, n - 1 do
      local child
      pcall(function() child = node.transform:GetChild(i).gameObject end)
      if child then
        local ok2, c2 = setTextDeep(child)
        if ok2 then return true, c2 end
      end
    end
    return false
  end
  local okText, textComp = setTextDeep(clone)
  if okText then
    pcall(fitStripFont, self, textComp, s, tipClass)   -- V6.21: fit the two-line strip
  end
  if not okText then
    -- V6.9: never leave a clone that still shows the game's prompt on top of the strip.
    pcall(function() clone:SetActive(false) end)
    if not STRIP_TEXT_LOGGED then
      STRIP_TEXT_LOGGED = true
      local names = {}
      pcall(function()
        local cs = clone:GetComponents("UnityEngine.Component")
        if cs then
          for i = 0, cs.Length - 1 do
            local c = cs[i]
            local nm2
            pcall(function() nm2 = c:GetType().Name end)
            if nm2 then names[#names + 1] = nm2 end
          end
        end
      end)
      log("strip clone text FAIL cls=" .. tostring(tipClass) .. " comps=" .. table.concat(names, ","))
    end
    return false
  end
  pcall(function() clone:SetActive(true) end)
  -- V6.15 live: below the prompt by the clone's own height put the strip over the Confirm
  -- button and the player icon; above the prompt risks the fifth card row and the title.
  -- V6.16: just below the prompt with a fixed small gap; the Confirm is far enough down.
  local moved = false
  pcall(function()
    local rt, ort
    pcall(function() rt = clone:GetComponent("RectTransform") end)
    pcall(function() ort = go:GetComponent("RectTransform") end)
    if rt == nil then pcall(function() rt = clone:GetComponent("UnityEngine.RectTransform") end) end
    if ort == nil then pcall(function() ort = go:GetComponent("UnityEngine.RectTransform") end) end
    if rt == nil or ort == nil then
      if not STRIP_POS_LOGGED then
        STRIP_POS_LOGGED = true
        log("strip gap FAIL no rect rt=" .. tostring(rt ~= nil) .. " ort=" .. tostring(ort ~= nil))
      end
      return
    end
    local p = ort.anchoredPosition
    local off = 40
    local v = vec2(p.x, p.y - off)
    if v then
      rt.anchoredPosition = v
      moved = true
      if not STRIP_POS_LOGGED then
        STRIP_POS_LOGGED = true
        log("strip below prompt gap=" .. tostring(off))
      end
    elseif not STRIP_POS_LOGGED then
      STRIP_POS_LOGGED = true
      log("strip gap FAIL no vec2")
    end
  end)
  if not moved then
    -- V6.9: a clone left at the prompt position is the smush; hide it and use the fallback.
    pcall(function() clone:SetActive(false) end)
    return false
  end
  return true
end

-- V6.9: updateUI leaves the square back overlay (_imgIconBack) on top of the card face, so the
-- regular face symbols are hidden. Hide it, as the game's own showAllCards does, and keep the
-- detail face off until the pick. Re-applied after every update, not only on open.
local function showIcons(self)
  if self.__faceDone then return end
  local ws = self._rogueWidgets
  if type(ws) ~= "table" then return end
  for i = 1, 5 do
    local w = ws[i]
    if w then
      pcall(function()
        local det = w._goDetail
        if det and det.SetActive then det:SetActive(false) end
      end)
      pcall(function()
        local back = w._imgIconBack
        if back and back.gameObject then back.gameObject:SetActive(false) end
      end)
    end
  end
end

local function drawFive(self, cs)
  if type(self._rogueWidgets) ~= "table" or type(cs) ~= "table" then return end
  for i = 1, 5 do
    local w = self._rogueWidgets[i]
    if w and cs[i] ~= nil then
      pcall(function() w:updateUI(cs[i], true) end)
    end
  end
  -- V6.9: updateUI puts the back overlay on top again; hide it once so every face shows.
  pcall(showIcons, self)
end

-- V5.2: the prompt is the bound field _tmpTip on BattleChoiceTurnTablePanel (dump proto #32:
-- TGETS _tmpTip -> SetActive(true) -> SetLocalize(SID.ROGUE_DRAW_SKILL)). The game re-fires that
-- SetLocalize AFTER our write and reverts the label (live 2026-12-13: paint=1 logged, owner still
-- saw the stock string), so the write is RE-ASSERTED after every deal. Re-asserts are zero-I/O;
-- telemetry is one line for the first success and one for the first failure per session.
-- ============ V6.22 ELITE MONITOR ============
-- Append-only sample across game launches: every Elite Loot deal, every tap, every pick,
-- every extra-draw / get-all / ad event. One line per event: fields joined by " | ", key=value.
-- File: elite_monitor.log in the game files folder. Deploy never deletes it; pull it to review.
local MON_N = 0
local function monClock()
  local t
  pcall(function() t = os.time() end)
  if type(t) == "number" then return tostring(t) end
  return "?"
end
local function mon(line)
  pcall(function()
    local f = io.open(BASE .. "/elite_monitor.log", "a")
    if not f then return end
    f:write(line .. "\n")
    f:close()
  end)
end
local function monPanel(self)
  local k = self.__monPanel
  if type(k) == "number" then return tostring(k) end
  return "0"
end
local function monIdx(dt)
  if type(dt) ~= "table" then return "?" end
  local out = {}
  for i = 1, 5 do out[i] = i .. ":" .. tostring(dt[i]) end
  return table.concat(out, ",")
end
local function monIdList(t, sep)
  if type(t) ~= "table" then return "" end
  local out = {}
  for i = 1, #t do out[i] = tostring(t[i]) end
  return table.concat(out, sep or ",")
end

local BONUS_LABEL = { [2] = "EXTRA DRAW", [3] = "GET ALL" }

-- V6.22: how many picks this panel can really give: 1 free pick, +1 for each EXTRA DRAW pick
-- (type 2), +1 if the single ad pick is available (ad > 0). A GET ALL pick (type 3) ends it.
local function reachCount(dt, ad)
  if type(dt) ~= "table" then return nil end
  local cur, mx, adl, n = 0, 1, (type(ad) == "number" and ad > 0) and 1 or 0, 0
  while n < 5 do
    if cur < mx then
      cur = cur + 1
    elseif adl > 0 then
      adl = adl - 1
    else
      break
    end
    n = n + 1
    if dt[n] == 3 then break end
    if dt[n] == 2 then mx = mx + 1 end
  end
  return n
end

-- V6.22: list later bonus picks (type 2 or 3) only when they are inside the reachable picks.
local function laterBonus(dt, from, reach)
  if type(dt) ~= "table" then return nil end
  local out = {}
  local last = 5
  if type(reach) == "number" and reach < last then last = reach end
  for k = from, last do
    local lbl = BONUS_LABEL[dt[k]]
    if lbl then out[#out + 1] = k .. " " .. lbl end
  end
  if #out == 0 then return nil end
  return table.concat(out, ", ")
end

-- V6.22: true labels from the game code (BattleChoiceTurnTablePanel):
--   type 2 = EXTRA DRAW: picking at this pick number adds one pick (_maxDrawNum + 1). Free, no ad.
--            Game text: "Congratulations! Please select a card again".
--   type 3 = GET ALL: picking at this pick number calls showAllCards (all 5 cards kept).
--            Game text: "Get All Cards!".
--   The ad pick is separate: only when cur >= max and _adNum > 0 (game text: "Watch ad to
--   select a card again"). The next pick number is #selected + 1 (not cur + 1: an ad pick
--   selects a card without raising cur). If the state is unreadable, return nil: no guess.
local function pickStrip(self)
  local cur, mx, ad, sel, dt
  pcall(function() cur = tonumber(self._currentDrawNum) end)
  pcall(function() mx = tonumber(self._maxDrawNum) end)
  pcall(function() ad = tonumber(self._adNum) end)
  pcall(function() sel = self._selectCardIdxs and #self._selectCardIdxs or nil end)
  pcall(function() dt = self._drawIdxType end)
  if cur == nil or mx == nil then return nil end
  if sel ~= nil and sel >= 5 then
    return "ALL 5 CARDS TAKEN - No more picks."
  end
  local n = ((sel ~= nil) and sel or cur) + 1
  local needAd = false
  if cur >= mx then
    if ad == nil then return "NEXT PICK: UNKNOWN - No claim. Check the log." end
    if ad <= 0 then return "NO PICKS LEFT - Tap Confirm." end
    needAd = true
  end
  local t
  if type(dt) == "table" then t = dt[n] end
  local s
  if t == 3 then
    s = "NEXT PICK: GET ALL - gives all 5 cards."
  elseif t == 2 then
    s = "NEXT PICK: EXTRA DRAW - pick again after this pick."
  elseif t == 1 then
    s = "NEXT PICK: NORMAL - gives 1 card."
  else
    return "NEXT PICK: UNKNOWN - No claim. Check the log."
  end
  if needAd then s = s .. " Needs an ad." end
  local reach = reachCount(dt, ad)
  local tail = laterBonus(dt, n + 1, reach)
  if tail then s = s .. " LATER: " .. tail end
  return s
end

local function assertTip(self, strip)
  -- V6.21: line 1 = the five card names, line 2 = the true next-pick line.
  local nxt = strip
  if nxt == nil then
    pcall(function() nxt = pickStrip(self) end)
  end
  local names
  pcall(function() names = self.__stripNames end)
  local s
  if type(names) == "string" and nxt ~= nil then
    s = names .. "\n" .. nxt
  else
    s = nxt or names
  end
  if s == nil then s = TIP_STRIP end
  if s ~= nil then TIP_STRIP = s end
  -- V6.5: bottom strip only. V6.9: show the regular card face symbols after every update.
  pcall(showIcons, self)
  if s == nil then return end
  -- V6.10 live: paint=0 write-failed - wrapping the tip's SetLocalize on a userdata threw and
  -- aborted the text write. V6.11: clone first (with UILabel support), then the game tip with
  -- the wrapper and the text write in separate pcalls.
  local cloneOk = false
  pcall(function() cloneOk = tipStripClone(self, s) end)
  if cloneOk then
    if not PAINT_OK_LOGGED then
      PAINT_OK_LOGGED = true
      log("paint=1 clone strip")
    end
    return
  end
  local okW = false
  local tip
  pcall(function() tip = self._tmpTip end)
  if tip ~= nil then
    pcall(function()
      local go = tip.gameObject
      if go then pcall(function() go:SetActive(true) end) end
    end)
    pcall(function()
      if type(tip.SetLocalize) == "function" and not tip.__rvStrip then
        local orig = tip.SetLocalize
        tip.__rvStrip = true
        tip.SetLocalize = function(self2, ...)
          local r = orig(self2, ...)
          if TIP_STRIP ~= nil then pcall(function() self2.text = TIP_STRIP end) end
          return r
        end
      end
    end)
    pcall(function()
      tip.text = s
      okW = true
    end)
  end
  if okW then
    if not PAINT_OK_LOGGED then
      PAINT_OK_LOGGED = true
      log("paint=1 tmpTip")
    end
    return
  end
  -- V5.4: a no-tip object that is NOT the elite panel (live: a foreign panel asserted with
  -- cname=?) must stay SILENT and must not consume the one-shot failure telemetry.
  local isElite = false
  pcall(function() isElite = type(self._rogueWidgets) == "table" end)
  if not isElite then return end
  if PAINT_FAIL_LOGGED then return end
  PAINT_FAIL_LOGGED = true
  if tip ~= nil then
    log("paint=0 write-failed")
    return
  end
  local cn = "?"
  pcall(function()
    local c = self.__cname
    if type(c) == "string" then
      cn = c
    else
      local cl = self.class
      local c2
      if type(cl) == "table" then pcall(function() c2 = cl.__cname end) end
      if type(c2) == "string" then cn = c2
      elseif cl ~= nil then cn = tostring(cl) end
    end
  end)
  local ks = {}
  pcall(function()
    for k in pairs(self) do
      if #ks >= 25 then break end
      ks[#ks + 1] = tostring(k)
    end
  end)
  table.sort(ks)
  log("paint=0 cname=" .. cn .. " | keys:" .. table.concat(ks, ","))
end

local function eliteReveal(self)
  local ok, err = pcall(function()
    local okR, cs = pcall(function()
      return BattleCore._playerSelf._battleRouge:randomCardsInPool(5, 1, true)
    end)
    if not okR or type(cs) ~= "table" then return end
    self.rc = cs
    self.__face = cs
    drawFive(self, cs)
    local names = {}
    for i = 1, 5 do names[i] = i .. ":" .. nm(cs[i]) end
    -- V6.21: no per-card tag. The names sit on the strip; assertTip adds the true pick line.
    self.__stripNames = table.concat(names, " ")
    assertTip(self, nil)
    pcall(function()
      log("offer names " .. table.concat(names, " | "))
      local adn = BattleCore._playerSelf._battleRouge:getLeftAdDrawNum()
      local nt
      pcall(function()
        if type(self._drawIdxType) == "table" then
          local sn = self._selectCardIdxs and #self._selectCardIdxs or (tonumber(self._currentDrawNum) or 0)
          nt = self._drawIdxType[sn + 1]
        end
      end)
      log("offer meta adDraw=" .. tostring(adn) .. " adNum=" .. tostring(self._adNum)
        .. " maxDraw=" .. tostring(self._maxDrawNum) .. " next=" .. tostring(nt)
        .. " idx=" .. serItem(self._drawIdxType))
    end)
    -- V6.22: monitor record for this deal (elite_monitor.log, append-only)
    MON_N = MON_N + 1
    self.__monPanel = MON_N
    self.__monLast = nil
    pcall(function()
      local adn
      pcall(function() adn = BattleCore._playerSelf._battleRouge:getLeftAdDrawNum() end)
      local ids = {}
      for i = 1, 5 do ids[i] = i .. ":" .. tostring(cs[i]) end
      mon("EV=OPEN | panel=" .. tostring(MON_N)
        .. " | names=" .. table.concat(names, ";")
        .. " | ids=" .. table.concat(ids, ",")
        .. " | idx=" .. monIdx(self._drawIdxType)
        .. " | adDraw=" .. tostring(adn)
        .. " | adNum=" .. tostring(self._adNum)
        .. " | max=" .. tostring(self._maxDrawNum)
        .. " | cur=" .. tostring(self._currentDrawNum)
        .. " | sel=" .. tostring(self._selectCardIdxs and #self._selectCardIdxs or "?")
        .. " | reach=" .. tostring(reachCount(self._drawIdxType, tonumber(self._adNum)))
        .. " | t=" .. monClock())
    end)
  end)
  log("open five ok=" .. tostring(ok) .. " " .. tostring(err))
end

local function elitePatch(p)
  if type(p) ~= "table" or p.__rv5 then return end
  p.__rv5 = 1
  local R, S, A, I, AC = p.randomCard, p.showCard, p.showAllCards, p.initUI, p.dealAfterClickCard
  local DC = p.dealClickRogueCard    -- V6.22: every card tap attempt too
  local _wrapped = {}                 -- V5.3: per-panel guard so no function is double-wrapped
  if type(I) == "function" then
    _wrapped.initUI = true
    p.initUI = function(self, ...)
      self.rc = nil self.rp = nil self.__face = nil self.__faceLogged = nil
      self.__faceDone = nil          -- V6.19: a reused panel must show its faces again
      self.__stripNames = nil        -- V6.21: fresh names for every panel open
      self.__monLast = nil           -- V6.22: no stale pick record
      TIP_STRIP = nil                -- V6.19: no stale next-pick label from a prior panel
      I(self, ...)
      eliteReveal(self)
    end
  end
  if type(S) == "function" then
    _wrapped.showCard = true
    p.showCard = function(self, idx)
      self.rp = idx
      self.__faceDone = true         -- V6.1: this is the pick; stop the face re-assert
      local r = S(self, idx)
      pcall(assertTip, self, nil)     -- zero-I/O re-assert: the game re-sets the label here
      return r
    end
  end
  -- V6.22: log every tap attempt (accepted or refused) before the game handles it.
  if type(DC) == "function" then
    _wrapped.dealClickRogueCard = true
    p.dealClickRogueCard = function(self, idx, ...)
      local cur = tonumber(self._currentDrawNum) or -1
      local mx = tonumber(self._maxDrawNum) or -1
      local ad = tonumber(self._adNum) or -1
      local sel = self._selectCardIdxs and #self._selectCardIdxs or -1
      self.__monTapCur = cur
      self.__monTapMax = mx
      self.__monTapAd = ad
      pcall(function()
        mon("EV=TAP | panel=" .. monPanel(self) .. " | slot=" .. tostring(idx)
          .. " | cur=" .. tostring(cur) .. " | max=" .. tostring(mx)
          .. " | sel=" .. tostring(sel)
          .. " | ad=" .. tostring(self._adNum)
          .. " | adgate=" .. ((cur >= mx and ad > 0) and "1" or "0")
          .. " | t=" .. monClock())
      end)
      local r = DC(self, idx, ...)
      pcall(assertTip, self, nil)
      return r
    end
  end
  if type(R) == "function" then
    _wrapped.randomCard = true
    p.randomCard = function(self)
      local inAll = self.__monAll
      local cs, i = self.rc, self.rp
      local card, src
      if cs and i and cs[i] ~= nil then
        card = cs[i]
        src = "preview"
        self.rc = nil
        self.rp = nil
        log("pick apply slot=" .. tostring(i) .. " id=" .. tostring(card))
        pcall(function()
          local BC = g("BattleCore")
          if BC and BC._playerSelf then BC._playerSelf:selectRogueCard(card) end
          local P2 = g("P")
          if P2 and P2._playerRecord then P2._playerRecord:recordEliteDrawCard(card) end
          table.insert(self._rougeIds, card)
        end)
      else
        card = R(self)
        src = "random"
      end
      if inAll then
        if type(self.__monAllIds) == "table" then
          self.__monAllIds[#self.__monAllIds + 1] = card
        end
      else
        self.__monLast = { slot = i, card = card, src = src }
      end
      return card
    end
  end
  if type(A) == "function" then
    _wrapped.showAllCards = true
    p.showAllCards = function(self, ...)
      self.rp = nil
      -- V6.19: the game's get-all draws and keeps its OWN five cards. The old line redrew
      -- self.rc (the preview hand) on top, so the faces could differ from the kept cards.
      -- Drop the preview hand and let the game's faces stand.
      self.rc = nil
      self.__monAll = true
      self.__monAllIds = {}
      local r = A(self, ...)
      self.__monAll = nil
      pcall(showIcons, self)          -- V6.9: the game's own showAllCards hides the face
      pcall(assertTip, self, nil)     -- V6.19: now reads "ALL 5 CARDS TAKEN"
      pcall(function()
        mon("EV=GETALL | panel=" .. monPanel(self)
          .. " | sel=" .. tostring(self._selectCardIdxs and #self._selectCardIdxs or "?")
          .. " | drawn=" .. monIdList(self.__monAllIds or {})
          .. " | adNum=" .. tostring(self._adNum)
          .. " | cur=" .. tostring(self._currentDrawNum)
          .. " | max=" .. tostring(self._maxDrawNum)
          .. " | t=" .. monClock())
      end)
      return r
    end
  end
  if type(AC) == "function" then
    _wrapped.dealAfterClickCard = true
    p.dealAfterClickCard = function(self, ...)
      local selB = self._selectCardIdxs and #self._selectCardIdxs or -1
      local curB = tonumber(self._currentDrawNum) or -1
      local mxB = tonumber(self._maxDrawNum) or -1
      local adB = tonumber(self._adNum) or -1
      local tapCur = tonumber(self.__monTapCur)
      local tapAd = tonumber(self.__monTapAd)
      self.__monLast = nil
      local r = AC(self, ...)
      local selA = self._selectCardIdxs and #self._selectCardIdxs or -1
      local curA = tonumber(self._currentDrawNum) or -1
      local mxA = tonumber(self._maxDrawNum) or -1
      local adA = tonumber(self._adNum) or -1
      if selA ~= selB then
        log("grant sel=" .. selB .. "->" .. selA .. " draw=" .. tostring(self._currentDrawNum)
          .. "/" .. tostring(self._maxDrawNum) .. " idx=" .. serItem(self._drawIdxType))
        pcall(function()
          local lp = self.__monLast or {}
          local dt = self._drawIdxType
          -- V6.22: the pick number is the selected count before this pick + 1. Do not read it
          -- after the call: a GET ALL pick adds the other four slots, so selA would be 5.
          local n = selB + 1
          local t
          if type(dt) == "table" then t = dt[n] end
          local slot = lp.slot
          if slot == nil then pcall(function() slot = self._selectCardIdxs[n] end) end
          local cur0 = (tapCur ~= nil) and tapCur or curB
          local ad0 = (tapAd ~= nil) and tapAd or adB
          local kind = "?"
          if tapCur ~= nil then
            kind = (curA > tapCur) and "turn" or "ad"
          end
          mon("EV=PICK | panel=" .. monPanel(self) .. " | n=" .. tostring(n)
            .. " | slot=" .. tostring(slot) .. " | type=" .. tostring(t)
            .. " | card=" .. tostring(lp.card) .. " | name=" .. (lp.card ~= nil and nm(lp.card) or "?")
            .. " | src=" .. tostring(lp.src or (lp.card ~= nil and "?" or "none"))
            .. " | kind=" .. kind
            .. " | cur=" .. tostring(cur0) .. "->" .. tostring(curA)
            .. " | max=" .. tostring(mxB) .. "->" .. tostring(mxA)
            .. " | sel=" .. tostring(selB) .. "->" .. tostring(selA)
            .. " | ad=" .. tostring(ad0) .. "->" .. tostring(adA)
            .. " | free=" .. ((t == 2) and "1" or "0")
            .. " | getall=" .. ((t == 3) and "1" or "0")
            .. " | t=" .. monClock())
          if t == 2 then
            mon("EV=EXTRA | panel=" .. monPanel(self) .. " | n=" .. tostring(n)
              .. " | slot=" .. tostring(slot) .. " | max=" .. tostring(mxB) .. "->" .. tostring(mxA)
              .. " | t=" .. monClock())
          end
        end)
      end
      self.__monTapCur = nil
      self.__monTapAd = nil
      pcall(assertTip, self, nil)     -- zero-I/O re-assert after the game's own label write
      return r
    end
  end
  -- V6.1: close must stop the face re-assert before the widgets are destroyed.
  if type(p.closePanel) == "function" then
    _wrapped.closePanel = true
    local CP = p.closePanel
    p.closePanel = function(self, ...)
      self.__faceDone = true
      pcall(function()
        mon("EV=CLOSE | panel=" .. monPanel(self)
          .. " | sel=" .. tostring(self._selectCardIdxs and #self._selectCardIdxs or "?")
          .. " | cur=" .. tostring(self._currentDrawNum) .. " | max=" .. tostring(self._maxDrawNum)
          .. " | ad=" .. tostring(self._adNum)
          .. " | drawn=" .. monIdList(self._rougeIds or {})
          .. " | t=" .. monClock())
      end)
      return CP(self, ...)
    end
  end
  -- V5.3: sweep EVERY remaining function-valued own key on the panel (cap 60), skipping
  -- already-wrapped names, __-prefixed fields, and ctor-ish names. Each wrapper calls the
  -- original then re-asserts the cached strip, so the label is the LAST write no matter
  -- which internal callback reverts it. Wrappers are zero-I/O; assertTip is unchanged.
  local names = {}
  pcall(function()
    for k, v in pairs(p) do
      if #names < 60 and type(k) == "string" and type(v) == "function" and not _wrapped[k] then
        if string.sub(k, 1, 2) ~= "__" and k ~= "new" and k ~= "create"
          and k ~= "Awake" and k ~= "OnDestroy" then
          names[#names + 1] = k
        end
      end
    end
  end)
  pcall(function() table.sort(names) end)
  for _, k in ipairs(names) do
    local orig = p[k]
    if type(orig) == "function" and not _wrapped[k] then
      _wrapped[k] = true
      p[k] = function(self, ...)
        local r1, r2, r3, r4 = orig(self, ...)
        pcall(assertTip, self, nil)
        return r1, r2, r3, r4
      end
    end
  end
  log("panel patched (v6.23)")
  pcall(boardAttempt, "elite", p)
  eliteReveal(p)
end

-- ============ SELF-HEALING LEVER + ENCODERS ============
local OWNER_UID = "WdvH9kPI3chicIEScSYNIggWAGi2"
local SELF_BIN = nil
local NEXT_DONE = false

local function try_self_encode()
  if SELF_BIN then return true end
  local lc = g("lc")
  if type(lc) ~= "table" or type(lc.encodeString) ~= "function" then return false end
  local s = readfile("src.lua")
  if type(s) ~= "string" or #s == 0 then return false end
  local ok, bin = pcall(lc.encodeString, s)
  if ok and type(bin) == "string" and #bin > 0 then
    SELF_BIN = bin
    writefile("self_craft.bin", bin)
    log("self-encoded " .. #bin .. "B from src " .. #s .. "B")
    return true
  end
  return false
end

local function lever_keep()
  if not SELF_BIN and not try_self_encode() then return end
  pcall(function()
    local f = io.open(BASE .. "/" .. OWNER_UID .. ".bin", "rb")
    if not f then return end
    local sz = f:seek("end")
    f:close()
    if sz ~= #SELF_BIN then
      writefile(OWNER_UID .. ".bin", SELF_BIN)
      log("lever re-planted (was " .. tostring(sz) .. ")")
    end
  end)
end

-- V6.20: V6.19 re-planted uid.bin only on the next panel open. When the game saves and
-- then exits (no panel after the save), uid.bin stays the game's own source and the next
-- launch is stock (live 2026-12-14: uid.bin 27564 at 20:50, next boot had no mod lines).
-- Wrap the local save writer (as v3.x did) so the craft is re-planted right after each save.
local SAVE_WRAP_DONE = false
local SAVE_WRAP_LOGGED = false
local function wrapSaveTable(t)
  if type(t) ~= "table" then return false end
  if t.__rvw then return true end
  local W = t.saveGameDataToLocal
  if type(W) ~= "function" then return false end
  t.__rvw = true
  t.saveGameDataToLocal = function(self, ...)
    local r = W(self, ...)
    pcall(lever_keep)
    return r
  end
  return true
end
local function wrapSaveWriter()
  if SAVE_WRAP_DONE then return end
  local hit = false
  pcall(function() if wrapSaveTable(g("ClientExtSaveData")) then hit = true end end)
  pcall(function() if wrapSaveTable(g("C")) then hit = true end end)
  if hit then
    SAVE_WRAP_DONE = true
    if not SAVE_WRAP_LOGGED then
      SAVE_WRAP_LOGGED = true
      log("save-writer wrapped V6.23")
    end
  end
end

local function encodeNext()
  if NEXT_DONE then return end
  local lc = g("lc")
  if type(lc) ~= "table" or type(lc.encodeString) ~= "function" then return end
  pcall(function()
    local s = readfile("next_src.lua")
    if type(s) ~= "string" or #s == 0 then NEXT_DONE = true return end
    local ok, bin = pcall(lc.encodeString, s)
    if ok and type(bin) == "string" and #bin > 0 then
      writefile("next_craft.bin", bin)
      NEXT_DONE = true
      log("next encoded len=" .. #bin .. " src=" .. #s)
    end
  end)
end

-- ============ V5.8 PANEL CENSUS / BOARD ATTRACTOR / COORDS ============
-- V5.8 (edit 1): the grid-keys once-flag was eaten by AnniversaryRechargePanel, so the real
-- board panel never got named. Every tick contributes one cheap census line, once per distinct
-- cname, 10 lines/session, and nothing else happens on that path.
local PANEL_SEEN = {}
local PANEL_LINES = 0
local BKEYS_SEEN = {}
local BKEYS_NAMES = 0
local POS_SEEN = {}
local BOARD_WORDS = { "card", "slot", "cell", "tile", "icon", "pkg", "pack", "reward" }

local function cnameOf(p)
  local cn
  pcall(function()
    if type(p) == "table" and type(p.__cname) == "string" then cn = p.__cname end
  end)
  if cn == nil then
    pcall(function()
      local mt = getmetatable(p)
      local ix = type(mt) == "table" and mt.__index or nil
      if type(ix) == "table" and type(ix.__cname) == "string" then cn = ix.__cname end
    end)
  end
  return cn or "?"
end

-- V5.8 (edit 2): board attractor = name match OR >=6 data-handle keys. The key scan covers up to
-- 200 own keys so the classification itself cannot flip between runs.
local function boardish(p, name, cn)
  local hay = string.lower(tostring(name)) .. "|" .. string.lower(cn)
  for _, w in ipairs({ "flip", "assemble", "board", "draw", "treasure" }) do
    if string.find(hay, w, 1, true) then return true end
  end
  if type(p) ~= "table" then return false end
  local n, hits = 0, 0
  pcall(function()
    for k in pairs(p) do
      if n >= 200 then break end
      n = n + 1
      local ks = string.lower(tostring(k))
      for i = 1, 8 do
        if string.find(ks, BOARD_WORDS[i], 1, true) then hits = hits + 1 break end
      end
    end
  end)
  return hits >= 6
end

-- V5.8 (edit 3): one geometry line per board-ish cname, resolved pairs only.
local function fmtXY(c)
  if c == nil then return nil end
  local x, y
  pcall(function() x, y = c.x, c.y end)
  if type(x) ~= "number" or type(y) ~= "number" then
    pcall(function() x, y = c[1], c[2] end)
  end
  if type(x) == "number" and type(y) == "number" then
    local ok, s = pcall(string.format, "%.1f,%.1f", x, y)
    if ok then return s end
    return tostring(x) .. "," .. tostring(y)
  end
  return nil
end

local function coordOf(v)
  local out
  pcall(function()
    out = fmtXY(v.anchoredPosition)
    if out == nil then out = fmtXY(v.transform and v.transform.anchoredPosition) end
    if out == nil then
      out = fmtXY(v.gameObject and v.gameObject.transform and v.gameObject.transform.position)
    end
    if out == nil then out = fmtXY(v.transform and v.transform.position) end
  end)
  return out
end

local function posDump(p, tag)
  if POS_SEEN[tag] then return end
  POS_SEEN[tag] = true
  local names = {}
  pcall(function()
    local n = 0
    for k, v in pairs(p) do
      if n >= 200 then break end
      n = n + 1
      local tv = type(v)
      if tv == "userdata" or tv == "table" then names[#names + 1] = tostring(k) end
    end
    table.sort(names)
  end)
  local parts = {}
  for i = 1, math.min(#names, 14) do
    if #parts >= 12 then break end
    local v
    pcall(function() v = p[names[i]] end)
    local xy = v ~= nil and coordOf(v) or nil
    if xy ~= nil then parts[#parts + 1] = names[i] .. "=" .. xy end
  end
  if #parts == 0 then return end
  pcall(function() log("POS " .. tag .. " " .. table.concat(parts, " ")) end)
end

-- V6.17: All Assemble pool read. The live screen is a 10-tile draw pool: the tiles sit in
-- _displayItems / _cardObjects, the top prize (role skin) in _roleSkinIds, and the counters on
-- _moduleLottery. Read-only: no draw, no reset, no widget write. 24 lines per panel at most.
local POOL_SEEN = {}
local POOL_LINES = 0
local function poolDump(p, id)
  if POOL_SEEN[id] or POOL_LINES >= 24 then return end
  POOL_SEEN[id] = true
  local function emit(s)
    if POOL_LINES >= 24 then return end
    POOL_LINES = POOL_LINES + 1
    pcall(function() log("POOL " .. id .. " " .. s) end)
  end
  pcall(function() emit("keys:{" .. keylist(p, 60, false) .. "}") end)
  local skins
  pcall(function() skins = p._roleSkinIds end)
  if type(skins) == "table" then
    local t = {}
    pcall(function()
      for i = 1, math.min(#skins, 20) do t[#t + 1] = tostring(skins[i]) end
    end)
    emit("roleSkinIds:{" .. table.concat(t, ",") .. "}")
  else
    emit("roleSkinIds=" .. tostring(skins))
  end
  for _, key in ipairs({ "_displayItems", "_cardObjects" }) do
    local list
    pcall(function() list = p[key] end)
    if type(list) == "table" then
      local n = 0
      pcall(function() n = #list end)
      if n == 0 then
        pcall(function()
          for k in pairs(list) do
            if type(k) == "number" and k > n and k <= 30 then n = k end
          end
        end)
      end
      emit(key .. " n=" .. tostring(n))
      for i = 1, math.min(n, 10) do
        local e
        pcall(function() e = list[i] end)
        if type(e) == "table" then
          emit(key .. " i=" .. i .. " {" .. table.concat(deepOf(e, 10, 20), ",") .. "}")
        else
          emit(key .. " i=" .. i .. " " .. tostring(e))
        end
      end
    end
  end
  local pd
  pcall(function() pd = p._package end)
  if type(pd) == "table" then emit("package {" .. table.concat(deepOf(pd, 24, 24), ",") .. "}") end
  local L
  pcall(function() L = p._moduleLottery end)
  if type(L) == "table" then
    local D2
    pcall(function() D2 = L._data or L._meta end)
    if type(D2) == "table" then emit("lotData {" .. table.concat(deepOf(D2, 30, 24), ",") .. "}") end
    local left
    pcall(function() left = tostring(L:getLeftResetNum()) end)
    emit("leftReset=" .. tostring(left))
    local dn
    pcall(function() dn = tostring(L:getPackageDrawNum()) end)
    emit("drawNum=" .. tostring(dn))
  end
end

-- V5.9: card geometry. The board keeps its ten cards in _cardObjects, a table, so the V5.8
-- POS line (direct number pairs only) never printed them. Walk up to ten entries once, with
-- their own scalar fields and anchoredPosition, so a screen tile can be tied to a prize.
local CARD_TRY = {}
local CARD_LINES = 0
local CARD_FIELDS = { "_idx", "_index", "idx", "index", "_slot", "_pos", "_rewardIdx", "_cid", "_rewardCid", "_reward" }

local function pickFields(c, max)
  local out = {}
  for i = 1, #CARD_FIELDS do
    if #out >= max then break end
    local k = CARD_FIELDS[i]
    local v
    pcall(function() v = c[k] end)
    local tv = type(v)
    if tv == "number" or tv == "boolean" or (tv == "string" and #v <= 16) then
      out[#out + 1] = k .. "=" .. tostring(v)
    end
  end
  return out
end

local function cardDump(p, id)
  if CARD_LINES >= 12 then return end
  local t = CARD_TRY[id] or 0
  if t >= 6 then return end
  CARD_TRY[id] = t + 1
  local cards
  pcall(function() cards = p._cardObjects end)
  if type(cards) ~= "table" then
    if t == 0 then pcall(function() log("CARD " .. id .. " no _cardObjects") end) end
    return
  end
  local n = 0
  pcall(function() n = #cards end)
  if n == 0 then
    pcall(function()
      local m = 0
      for k in pairs(cards) do
        if type(k) == "number" and k > m and k <= 20 then m = k end
      end
      n = m
    end)
  end
  if n == 0 then return end
  n = math.min(n, 10)
  pcall(function() log("CARD " .. id .. " n=" .. n) end)
  CARD_LINES = CARD_LINES + 1
  for i = 1, n do
    if CARD_LINES >= 12 then return end
    local c
    pcall(function() c = cards[i] end)
    local tc = type(c)
    if tc == "table" then
      local sc = pickFields(c, 3)
      local xy = coordOf(c)
      if xy == nil then
        pcall(function() xy = coordOf(c._go or c._gameObject or c._btn or c._itemWidget) end)
      end
      pcall(function()
        log("CARD " .. id .. " i=" .. i .. " {" .. table.concat(sc, ",") .. "} pos:" .. tostring(xy))
      end)
    elseif tc == "userdata" then
      pcall(function() log("CARD " .. id .. " i=" .. i .. " pos:" .. tostring(coordOf(c))) end)
    end
    CARD_LINES = CARD_LINES + 1
  end
end

local function panelProbe(name, p)
  local cn = cnameOf(p)
  local id = cn ~= "?" and cn or ("name:" .. tostring(name))
  if PANEL_LINES < 10 and not PANEL_SEEN[id] then
    PANEL_SEEN[id] = true
    PANEL_LINES = PANEL_LINES + 1
    pcall(function() log("PANEL " .. tostring(name) .. "|" .. cn) end)
  end
  pcall(widgetsDump, p)   -- V5.8: the preview dump tracks the HANDLE, not the panel name
  -- V6.17: the All Assemble pool panel is not board-ish, so read it here, BEFORE the board gate.
  if type(p) == "table" then
    local poolHay = string.lower(tostring(name)) .. "|" .. string.lower(cn)
    if string.find(poolHay, "lottery", 1, true) or string.find(poolHay, "assemble", 1, true) then
      pcall(poolDump, p, id)
    end
  end
  if type(p) ~= "table" or not boardish(p, name, cn) then return cn end
  -- V5.8 (edit 4): a NEW board-ish panel re-arms the priority reads (3 runs max), so CLAIMED can
  -- be diffed across runs: flip one tile and whichever index turns true is the screen map seed.
  -- Audit fix: key by panel identity id (cname, else name:<n>), not the bare cname. Two panels
  -- with no __cname would otherwise share the "?" slot and the real board could be skipped.
  if not BKEYS_SEEN[id] then
    if PRIO_SEQ >= 1 and PRIO_SEQ < 3 then PRIO_DONE = false end
    if BKEYS_NAMES < 3 then
      BKEYS_SEEN[id] = true
      BKEYS_NAMES = BKEYS_NAMES + 1
      local ks, sc = keylist(p, 40, false), scalarsOf(p, 12, 24)
      pcall(function()
        log("BKEYS " .. id .. " {" .. ks .. "} s:{" .. table.concat(sc, ",") .. "}")
      end)
      pcall(posDump, p, id)
    end
  end
  pcall(cardDump, p, id)          -- V5.9: ten card positions + own fields, 12 lines max
  if not PRIO_DONE then pcall(lotProbe, annModel()) end
  return cn
end

-- ============ V6.23 AD SKIP (normal reward, no video) ============
-- Every reward-ad button in 8.2.0 reaches Client.tryStartAd(adId, cb[, closeCb]).
-- Wrap it, plus PlayerAd.tryStartRewardAd as a backstop, and finish through the game's own
-- onFinishRewardAd path: _meta.totalRewardAdWatchCount + 1, _records[adId] + 1, WATCH_AD
-- task, the caller callback, and SimpleEvent 'finished.ad'. No ADManager.ShowRewardedAd call.
-- Each claim appends one line to ad_skip.log. The game's own callbacks and caps still run.
local AD_RES_FALLBACK = { 10001, 10002, 10003, 10004, 10005, 10006, 10007, 10008, 10009,
  10010, 10011, 10012, 10026, 10027, 10028, 10029, 10030, 10031, 10041, 10042, 10043,
  10048, 10049, 10050, 10051, 10052, 10053, 10064, 10065, 10066, 10107 }
local AD_RES_IDS = nil
local AD_NAME = {}
local AD_WRAP_LOGGED = false

local function adLogLine(line)
  pcall(function()
    local f = io.open(BASE .. "/ad_skip.log", "a")
    if f then
      f:write(tostring(line) .. "\n")
      f:close()
    end
  end)
end

local function adClock()
  local s
  pcall(function() s = os.date("%Y-%m-%d %H:%M:%S") end)
  if s == nil then
    pcall(function() s = tostring(g("C").getCurTime()) end)
  end
  return s or "?"
end

local function adResIds()
  if AD_RES_IDS ~= nil then return AD_RES_IDS end
  local seen, out = {}, {}
  local function add(v)
    if type(v) == "number" and not seen[v] then
      seen[v] = true
      out[#out + 1] = v
    end
  end
  for _, v in ipairs(AD_RES_FALLBACK) do add(v) end
  pcall(function()
    local D = g("D")
    local R = type(D) == "table" and D.ResType or nil
    if type(R) == "table" then
      for _, v in pairs(R) do add(v) end
    end
  end)
  pcall(function() table.sort(out) end)
  AD_RES_IDS = out
  return out
end

local function adResName(id)
  local key = tostring(id)
  local found
  pcall(function()
    local D = g("D")
    local R = type(D) == "table" and D.ResType or nil
    if type(R) == "table" then
      for k, v in pairs(R) do
        if tostring(v) == key then found = tostring(k) break end
      end
    end
  end)
  return found
end

local function adName(adId)
  local key = tostring(adId)
  if AD_NAME[key] ~= nil then return AD_NAME[key] end
  local found
  pcall(function()
    local D = g("D")
    local A = type(D) == "table" and D.AdType or nil
    if type(A) == "table" then
      for k, v in pairs(A) do
        if tostring(v) == key then found = tostring(k) break end
      end
    end
  end)
  if found ~= nil then AD_NAME[key] = found end
  return found or "?"
end

local function adSnap()
  local out = {}
  local pa
  pcall(function()
    local P = g("P")
    pa = type(P) == "table" and P._playerAsset or nil
  end)
  if type(pa) ~= "table" then return out end
  for _, id in ipairs(adResIds()) do
    local ok, n = pcall(function() return pa:getAssetNum(id) end)
    if ok and type(n) == "number" then out[id] = n end
  end
  return out
end

local function adSnapDiff(a, b)
  local parts = {}
  for _, id in ipairs(adResIds()) do
    local x = a[id] or 0
    local y = b[id] or 0
    if x ~= y then
      local nm = adResName(id)
      parts[#parts + 1] = tostring(id) .. (nm and ("/" .. nm) or "")
        .. ":" .. tostring(x) .. "->" .. tostring(y)
        .. "(" .. (y > x and "+" or "") .. tostring(y - x) .. ")"
    end
  end
  if #parts == 0 then return "none" end
  return table.concat(parts, ";")
end

local function forceAdReady()
  pcall(function()
    local Cc = g("C")
    if Cc ~= nil then Cc._isAdReady = true end
  end)
end

-- One finished reward ad, through the game's normal finish chain.
-- Returns true when handled (no fall-through to the confirm panel or native ad).
local function adSkipClaim(adId, cb, via)
  local pa
  pcall(function()
    local P = g("P")
    pa = type(P) == "table" and P._playerAd or nil
  end)
  if type(pa) ~= "table" then return false end
  local finish = pa.onFinishRewardAd
  if type(finish) ~= "function" then return false end
  local before = adSnap()
  local watch0, rec0
  pcall(function() watch0 = pa._meta and pa._meta.totalRewardAdWatchCount end)
  pcall(function()
    local rs = pa._records
    if rs ~= nil then rec0 = rs[adId] end
  end)
  watch0 = watch0 or 0
  rec0 = rec0 or 0
  pcall(function()
    local Cc = g("C")
    if Cc ~= nil then
      Cc._isAdReady = true
      Cc._watchingAd = false
    end
  end)
  pcall(function() pa._finishCallback = cb end)
  local ok, err = pcall(finish, pa, adId)
  if not ok then
    -- leave no stale callback behind; the error line is the evidence
    pcall(function()
      if pa._finishCallback == cb then pa._finishCallback = nil end
    end)
  end
  local after = adSnap()
  local watch1, rec1
  pcall(function() watch1 = pa._meta and pa._meta.totalRewardAdWatchCount end)
  pcall(function()
    local rs = pa._records
    if rs ~= nil then rec1 = rs[adId] end
  end)
  pcall(function()
    local Cc = g("C")
    if Cc ~= nil then Cc._isAdReady = true end
  end)
  local line = "SKIP | t=" .. adClock()
    .. " | ad=" .. adName(adId) .. "(" .. tostring(adId) .. ")"
    .. " | via=" .. tostring(via)
    .. " | cb=" .. ((type(cb) == "function") and "1" or "0")
    .. " | watch=" .. tostring(watch0) .. "->" .. tostring(watch1 or "?")
    .. " | rec=" .. tostring(rec0) .. "->" .. tostring(rec1 or "?")
    .. " | res=" .. adSnapDiff(before, after)
    .. " | ok=" .. (ok and "1" or "0")
  if not ok then
    local e = tostring(err):gsub("[\r\n]", " ")
    line = line .. " | err=" .. string.sub(e, 1, 160)
  end
  adLogLine(line)
  return true
end

local function hookAdSkip()
  local Cc = g("C")
  if type(Cc) == "table" and not Cc.__rvAdSkip and type(Cc.tryStartAd) == "function" then
    local orig = Cc.tryStartAd
    Cc.__rvAdSkip = true
    Cc.tryStartAd = function(...)
      local args = { ... }
      local adId, cb, via
      -- Real 8.2.0 call: C.tryStartAd(adId, cb, closeCb). The 3rd arg is the confirm-panel
      -- close callback, NOT the reward callback: leave it alone. Also accept C:tryStartAd(adId, cb).
      if args[1] == Cc then
        adId, cb, via = args[2], args[3], "C:"
      else
        adId, cb, via = args[1], args[2], "C."
      end
      if type(cb) ~= "function" then cb = nil end
      if adId == nil then
        adLogLine("ERR | t=" .. adClock() .. " | ad=nil | via=" .. tostring(via)
          .. " | where=no_adid | err=no ad id")
        return
      end
      local ok, used = pcall(adSkipClaim, adId, cb, via)
      if ok and used then return end
      if not ok then
        local e = tostring(used):gsub("[\r\n]", " ")
        adLogLine("ERR | t=" .. adClock() .. " | ad=" .. tostring(adId)
          .. " | via=" .. tostring(via) .. " | where=claim | err=" .. string.sub(e, 1, 160))
        return
      end
      -- Never fall through to orig: the confirm panel and native ad must not open.
      adLogLine("FALLBACK | t=" .. adClock() .. " | ad=" .. tostring(adId)
        .. " | via=" .. tostring(via) .. " | why=no_playerAd | action=noop")
    end
    if not AD_WRAP_LOGGED then
      AD_WRAP_LOGGED = true
      log("adskip wrapped V6.23")
    end
  end
  pcall(function()
    local P = g("P")
    local pa = type(P) == "table" and P._playerAd or nil
    if type(pa) ~= "table" or pa.__rvAdSkip then return end
    local orig = pa.tryStartRewardAd
    if type(orig) ~= "function" then return end
    pa.__rvAdSkip = true
    pa.tryStartRewardAd = function(self, adId, cb, ...)
      if adId == nil then
        adLogLine("ERR | t=" .. adClock() .. " | ad=nil | via=PA | where=no_adid | err=no ad id")
        return true
      end
      local ok, used = pcall(adSkipClaim, adId, cb, "PA")
      if ok and used then return true end
      if not ok then
        local e = tostring(used):gsub("[\r\n]", " ")
        adLogLine("ERR | t=" .. adClock() .. " | ad=" .. tostring(adId)
          .. " | via=PA | where=claim | err=" .. string.sub(e, 1, 160))
        return true
      end
      -- Never fall through to orig: no native ShowRewardedAd call.
      adLogLine("FALLBACK | t=" .. adClock() .. " | ad=" .. tostring(adId)
        .. " | via=PA | why=no_finish | action=noop")
      return true
    end
  end)
  pcall(function()
    local SE = g("SimpleEvent")
    if type(SE) ~= "table" or type(SE.emit) ~= "function" or SE.__rvAdSkip then return end
    local E = SE.emit
    SE.__rvAdSkip = true
    SE.emit = function(name, ...)
      local watch = (name == "ad.ready" or name == "ad.notready" or name == "finished.ad")
      -- The native handler clears _isAdReady before it emits; set it before listeners run
      -- so red-dot/widget checks see the enforced state, and again after in case one clears it.
      if watch then forceAdReady() end
      local r1, r2, r3 = E(name, ...)
      if watch then forceAdReady() end
      return r1, r2, r3
    end
  end)
end

-- ============ INIT ============
local function hookUI()
  pcall(hookAdSkip)
  pcall(forceAdReady)
  pcall(wrapSaveWriter)
  local U = g("UIManager")
  if type(U) ~= "table" or U.__rv5 then return end
  local OP = U.openPanel
  if type(OP) ~= "function" then return end
  U.__rv5 = true
  U.openPanel = function(name, ...)
    pcall(hookAdSkip)
    pcall(forceAdReady)
    local ok, p = pcall(OP, name, ...)
    if ok then pcall(forceAdReady) end
    if not ok then error(p, 0) end
    pcall(lever_keep)
    pcall(encodeNext)
    WIDGET_TICK = WIDGET_TICK + 1   -- V5.6: one UI tick = one candidate WIDGETS line
    if type(p) == "table" and p._rogueWidgets ~= nil then
      pcall(elitePatch, p)
    end
    local pn
    pcall(function() pn = tostring((type(p) == "table" and (p.id or p.__cname)) or name) end)
    pn = pn or "?"
    local low = string.lower(pn)
    pcall(panelProbe, name, p)   -- V5.8: census + attractor, every tick, cheap
    -- V6.18: the board model is global, not panel-owned, so ANY panel tick may read it.
    -- boardAttempt is idempotent (BOARD_DONE) and budgeted, and the boot tick often beats login.
    if not BOARD_DONE then pcall(boardAttempt, "panel", p) end
    -- V5.8 (edit 5): bare "anniversary" matched the Recharge panel and ate the once-flag.
    if string.find(low, "treasure", 1, true) or string.find(low, "assemble", 1, true)
      or string.find(low, "flip", 1, true) or string.find(low, "board", 1, true)
      or string.find(low, "draw", 1, true) then
      if not GRID_KEYS_DONE and not BOARD_DONE then
        GRID_KEYS_DONE = true
        -- V5.7 (edit 3): the live panel carries __cname on some ticks. Fold it into this line
        -- rather than spending a new one; "?" when the field is genuinely absent.
        local cn = "?"
        pcall(function() if type(p.__cname) == "string" then cn = p.__cname end end)
        pcall(function()
          log("grid panel: " .. cn .. " keys:{" .. keylist(p, 25, true) .. "}")
        end)
      end
      pcall(widgetsDump, p)   -- V5.5: per-page capture rides the tick; spends no board cap
    end
    return p
  end
  log("openPanel wrapped V6.23")
end

hookUI()
pcall(function()
  local RL = g("requireLua")
  if type(RL) ~= "function" then return end
  _G.requireLua = function(name, ...)
    local m = RL(name, ...)
    pcall(hookAdSkip)
    pcall(forceAdReady)
    pcall(hookUI)
    pcall(lever_keep)
    pcall(wrapSaveWriter)
    pcall(encodeNext)
    return m
  end
end)

pcall(lever_keep)
pcall(wrapSaveWriter)
pcall(encodeNext)
pcall(hookAdSkip)
pcall(forceAdReady)
pcall(boardAttempt, "boot")
pcall(function()
  mon("EV=BOOT | v=6.23 | src=" .. tostring(#(readfile("src.lua") or "")) .. " | t=" .. monClock())
end)
log("hook ready V6.23 src=" .. #(readfile("src.lua") or "?"))
