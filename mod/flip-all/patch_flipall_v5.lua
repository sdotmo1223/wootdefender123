-- Flip-all v6.32 - hot reload (hot_reload.sh: push src.lua + reload.flag, hotreload.log) + loadouts (loadout.cfg order, loadout.req refresh -> loadout_state.txt; loadout.log) + resource grant (resgrant.cfg: currencies and items directly into the bag, resgrant.log) + chip grant / chip remove (chipfilter.cfg: one chip directly to the bag, chipgrant.log) + card filter (cardfilter.cfg from card_ui, default 6 weapon types; cardfilter.log) + battle fast-forward bypass (no SVIP, speedup.log) + ad skip (normal reward, no video, ad_skip.log)
-- + elite reveal + name strip + true pick line + elite_monitor.log sample (all deals/picks)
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

-- ============ V6.32 HOT RELOAD ============
-- Swap the running patch for a new src.lua without a restart (hot_reload.sh). Each loaded
-- chunk takes a fresh generation number MY_GEN and sets _G.__RV_GEN (load counter, never
-- rolled back) and _G.__RV_ACTIVE (the generation that acts). Every wrapper starts with
-- `if rvActive() ~= MY_GEN then return <orig>(...) end`, so after a reload the old wrappers
-- are one-call pass-throughs and only the newest chunk's logic runs. The active chunk checks
-- for reload.flag in openPanel, requireLua, tryStartAd, SimpleEvent.emit, the save writer
-- and the card draw. When the flag exists it is removed first, then src.lua is parsed and
-- run with pcall. If the new chunk throws, the old generation is made active again
-- (rollback) and the old wrapper chain keeps working. After a good load the new craft goes
-- into the lever files (<owner>.bin and self_craft.bin), so the next cold boot also runs the
-- new version. Only a source that carries this core (__RV_GEN/__RV_ACTIVE) is run; an older
-- patch is refused with HR ERR where=policy. hotreload.log (and reveal.log) lines: HR START,
-- HR OK gen=a->b, HR ERR, HR ROLLBACK.
local OWNER_UID = "WdvH9kPI3chicIEScSYNIggWAGi2"
local SELF_BIN = nil
local HR = {}
local MY_GEN = 1
do
  local ge
  pcall(function() ge = _G end)
  if type(ge) == "table" then
    HR.G = ge
    local cur = rawget(ge, "__RV_GEN")
    if type(cur) ~= "number" then cur = 0 end
    MY_GEN = cur + 1
    rawset(ge, "__RV_GEN", MY_GEN)
    rawset(ge, "__RV_ACTIVE", MY_GEN)
  end
end

function HR.gen()
  if HR.G == nil then return MY_GEN end
  local v = rawget(HR.G, "__RV_ACTIVE")
  if type(v) == "number" then return v end
  return 0
end

local function rvActive() return HR.gen() end

function HR.stamp()
  local s = "?"
  pcall(function() s = os.date("%Y-%m-%d %H:%M:%S") end)
  return s
end

function HR.line(msg)
  local line = tostring(msg) .. " | t=" .. HR.stamp()
  pcall(function()
    local f = io.open(BASE .. "/hotreload.log", "a")
    if f then f:write(line .. "\n") f:close() end
  end)
  log(line)
end

function HR.run()
  local g0 = HR.gen()
  local ctr = 0
  if HR.G ~= nil then ctr = rawget(HR.G, "__RV_GEN") or 0 end
  local s = readfile("src.lua")
  if type(s) ~= "string" or #s == 0 then
    HR.line("HR ERR | where=src | active=" .. tostring(g0) .. " | err=src.lua missing or empty")
    return false
  end
  local loader = loadstring or load
  local fn, perr = nil, "no loadstring or load"
  if type(loader) == "function" then fn, perr = loader(s, "=hotpatch") end
  if type(fn) ~= "function" then
    local e = tostring(perr):gsub("[\r\n]", " ")
    HR.line("HR ERR | where=parse | active=" .. tostring(g0) .. " | src=" .. tostring(#s)
      .. "B | err=" .. string.sub(e, 1, 200))
    return false
  end
  if not (string.find(s, "__RV_GEN", 1, true) and string.find(s, "__RV_ACTIVE", 1, true)) then
    HR.line("HR ERR | where=policy | active=" .. tostring(g0) .. " | src=" .. tostring(#s)
      .. "B | err=source has no hot-reload core (__RV_GEN/__RV_ACTIVE)")
    return false
  end
  if setfenv and getfenv then pcall(setfenv, fn, getfenv(HR.run)) end
  HR.line("HR START | active=" .. tostring(g0) .. " | next_gen=" .. tostring(ctr + 1)
    .. " | src=" .. tostring(#s) .. "B")
  local ok, rerr = pcall(fn)
  local g1 = HR.gen()
  local ctr1 = 0
  if HR.G ~= nil then ctr1 = rawget(HR.G, "__RV_GEN") or 0 end
  if ok and g1 ~= g0 and ctr1 > ctr then
    HR.line("HR OK | gen=" .. tostring(g0) .. "->" .. tostring(g1) .. " | src=" .. tostring(#s) .. "B")
    return true
  end
  local e = ok and "new chunk did not take a new generation" or tostring(rerr):gsub("[\r\n]", " ")
  -- rollback: the old generation acts again; wrappers of the failed chunk stay gated off.
  -- The old craft goes back into the lever files in case the failed chunk planted its own.
  if HR.G ~= nil then pcall(rawset, HR.G, "__RV_ACTIVE", g0) end
  pcall(function()
    if SELF_BIN then
      writefile(OWNER_UID .. ".bin", SELF_BIN)
      writefile("self_craft.bin", SELF_BIN)
    end
  end)
  HR.line("HR ROLLBACK | active=" .. tostring(g0) .. " | failed_gen=" .. tostring(ctr1)
    .. " | err=" .. string.sub(e, 1, 160))
  return false
end

function HR.check()
  if HR.BUSY then return end
  local exists = false
  pcall(function()
    local f = io.open(BASE .. "/reload.flag", "rb")
    if f then exists = true f:close() end
  end)
  if not exists then return end
  local removed = nil
  pcall(function() removed = os.remove(BASE .. "/reload.flag") end)
  local still = false
  pcall(function()
    local f = io.open(BASE .. "/reload.flag", "rb")
    if f then still = true f:close() end
  end)
  if still or removed == nil then
    if not HR.FLAGERR then
      HR.FLAGERR = true
      HR.line("HR ERR | where=flag | err=cannot remove reload.flag")
    end
    return
  end
  HR.BUSY = true
  local ok, err = pcall(HR.run)
  HR.BUSY = false
  if not ok then
    local e = tostring(err):gsub("[\r\n]", " ")
    HR.line("HR ERR | where=check | err=" .. string.sub(e, 1, 200))
  end
end

local function hrCheck() HR.check() end
local cgCheck -- V6.32 chip + resource grant + loadout poll; assigned in the CHIP GRANT / RESOURCE GRANT sections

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
      if type(tip.SetLocalize) == "function" and tip.__rvStrip ~= MY_GEN then
        local orig = tip.SetLocalize
        tip.__rvStrip = MY_GEN
        tip.SetLocalize = function(self2, ...)
          local r = orig(self2, ...)
          if rvActive() == MY_GEN and TIP_STRIP ~= nil then
            pcall(function() self2.text = TIP_STRIP end)
          end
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
  if type(p) ~= "table" or p.__rv5 == MY_GEN then return end
  p.__rv5 = MY_GEN
  local R, S, A, I, AC = p.randomCard, p.showCard, p.showAllCards, p.initUI, p.dealAfterClickCard
  local DC = p.dealClickRogueCard    -- V6.22: every card tap attempt too
  local _wrapped = {}                 -- V5.3: per-panel guard so no function is double-wrapped
  if type(I) == "function" then
    _wrapped.initUI = true
    p.initUI = function(self, ...)
      if rvActive() ~= MY_GEN then return I(self, ...) end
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
      if rvActive() ~= MY_GEN then return S(self, idx) end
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
      if rvActive() ~= MY_GEN then return DC(self, idx, ...) end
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
      if rvActive() ~= MY_GEN then return R(self) end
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
      if rvActive() ~= MY_GEN then return A(self, ...) end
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
      if rvActive() ~= MY_GEN then return AC(self, ...) end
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
      if rvActive() ~= MY_GEN then return CP(self, ...) end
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
        if rvActive() ~= MY_GEN then return orig(self, ...) end
        local r1, r2, r3, r4 = orig(self, ...)
        pcall(assertTip, self, nil)
        return r1, r2, r3, r4
      end
    end
  end
  log("panel patched (v6.28)")
  pcall(boardAttempt, "elite", p)
  eliteReveal(p)
end

-- ============ SELF-HEALING LEVER + ENCODERS ============
-- OWNER_UID and SELF_BIN are declared near the top (V6.27) so the hot-reload rollback can
-- restore the old craft; PLANTED marks the one forced craft write after a hot load.
local NEXT_DONE = false
local PLANTED = false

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
  if rvActive() ~= MY_GEN then return end
  if not SELF_BIN and not try_self_encode() then return end
  pcall(function()
    local f = io.open(BASE .. "/" .. OWNER_UID .. ".bin", "rb")
    if not f then return end
    local sz = f:seek("end")
    f:close()
    if sz ~= #SELF_BIN then
      writefile(OWNER_UID .. ".bin", SELF_BIN)
      PLANTED = true
      log("lever re-planted (was " .. tostring(sz) .. ")")
    elseif not PLANTED and MY_GEN > 1 then
      -- hot load: the new craft can have the same size as the old one; plant it once anyway
      writefile(OWNER_UID .. ".bin", SELF_BIN)
      PLANTED = true
      log("hot craft planted len=" .. #SELF_BIN)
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
  if t.__rvw == MY_GEN then return true end
  local W = t.saveGameDataToLocal
  if type(W) ~= "function" then return false end
  t.__rvw = MY_GEN
  local function sw(self, ...)
    if rvActive() ~= MY_GEN then return W(self, ...) end
    pcall(hrCheck)
    if rvActive() ~= MY_GEN then
      local cur = t.saveGameDataToLocal
      if type(cur) == "function" and cur ~= sw then return cur(self, ...) end
    end
    local r = W(self, ...)
    pcall(lever_keep)
    return r
  end
  t.saveGameDataToLocal = sw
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
      log("save-writer wrapped V6.32")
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

-- ============ V6.24 AD SKIP (normal reward, no video) ============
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

local function logClock()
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
  local line = "SKIP | t=" .. logClock()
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
  if type(Cc) == "table" and Cc.__rvAdSkip ~= MY_GEN and type(Cc.tryStartAd) == "function" then
    local orig = Cc.tryStartAd
    Cc.__rvAdSkip = MY_GEN
    local function adWrap(...)
      if rvActive() ~= MY_GEN then return orig(...) end
      pcall(hrCheck)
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
        adLogLine("ERR | t=" .. logClock() .. " | ad=nil | via=" .. tostring(via)
          .. " | where=no_adid | err=no ad id")
        return
      end
      local ok, used = pcall(adSkipClaim, adId, cb, via)
      if ok and used then return end
      if not ok then
        local e = tostring(used):gsub("[\r\n]", " ")
        adLogLine("ERR | t=" .. logClock() .. " | ad=" .. tostring(adId)
          .. " | via=" .. tostring(via) .. " | where=claim | err=" .. string.sub(e, 1, 160))
        return
      end
      -- Never fall through to orig: the confirm panel and native ad must not open.
      adLogLine("FALLBACK | t=" .. logClock() .. " | ad=" .. tostring(adId)
        .. " | via=" .. tostring(via) .. " | why=no_playerAd | action=noop")
    end
    Cc.tryStartAd = adWrap
    if not AD_WRAP_LOGGED then
      AD_WRAP_LOGGED = true
      log("adskip wrapped V6.32")
    end
  end
  pcall(function()
    local P = g("P")
    local pa = type(P) == "table" and P._playerAd or nil
    if type(pa) ~= "table" or pa.__rvAdSkip == MY_GEN then return end
    local orig = pa.tryStartRewardAd
    if type(orig) ~= "function" then return end
    pa.__rvAdSkip = MY_GEN
    pa.tryStartRewardAd = function(self, adId, cb, ...)
      if rvActive() ~= MY_GEN then return orig(self, adId, cb, ...) end
      pcall(hrCheck)
      if adId == nil then
        adLogLine("ERR | t=" .. logClock() .. " | ad=nil | via=PA | where=no_adid | err=no ad id")
        return true
      end
      local ok, used = pcall(adSkipClaim, adId, cb, "PA")
      if ok and used then return true end
      if not ok then
        local e = tostring(used):gsub("[\r\n]", " ")
        adLogLine("ERR | t=" .. logClock() .. " | ad=" .. tostring(adId)
          .. " | via=PA | where=claim | err=" .. string.sub(e, 1, 160))
        return true
      end
      -- Never fall through to orig: no native ShowRewardedAd call.
      adLogLine("FALLBACK | t=" .. logClock() .. " | ad=" .. tostring(adId)
        .. " | via=PA | why=no_finish | action=noop")
      return true
    end
  end)
  pcall(function()
    local SE = g("SimpleEvent")
    if type(SE) ~= "table" or type(SE.emit) ~= "function" or SE.__rvAdSkip == MY_GEN then return end
    local E = SE.emit
    SE.__rvAdSkip = MY_GEN
    SE.emit = function(name, ...)
      if rvActive() ~= MY_GEN then return E(name, ...) end
      pcall(hrCheck)
      pcall(cgCheck, "emit")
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

-- ============ V6.24 FAST-FORWARD BYPASS (battle, no SVIP) ============
-- In battle the fast-forward button (_btnFaster) needs the lifetime SVIP card. A tap without
-- SVIP pauses the fight and calls UIManager.openPanel('RightCardPanel', 'Battle', cb);
-- cb is the game's resume callback (BattleCore:pauseBattle(false, true)). BattlePanel is the
-- only caller that passes channel 'Battle' plus a function callback. The wrapper catches that
-- call: the SVIP shop does not open. It calls BattleCore:pauseBattle(false, true) itself, then
-- toggles with BattleView:dealSpeedUp() / revertSpeedUp(), and sets the arrow with
-- BattlePanel:updateFaster(). Every toggle appends one FF line to speedup.log; every battle
-- open appends one FF READY line. Other RightCardPanel opens (Home, Music, Pop, ArkRebuild,
-- Shop, banner) have another channel or no callback, so they pass through unchanged.
local FF_WRAP_LOGGED = false
local FF_BATTLE_PANEL = nil

local function ffLogLine(line)
  pcall(function()
    local f = io.open(BASE .. "/speedup.log", "a")
    if f then
      f:write(tostring(line) .. "\n")
      f:close()
    end
  end)
end

local function ffField(t, k)
  local v
  pcall(function() v = t[k] end)
  return v
end

local function ffDiag()
  local svip, month = "?", "?"
  pcall(function()
    local D = g("D")
    local P = g("P")
    local pr = type(P) == "table" and P._playerRight or nil
    if pr ~= nil and type(D) == "table" and type(D.RightCardType) == "table" then
      svip = pr:isForever(D.RightCardType.SVIP) and "1" or "0"
    end
    if type(D) == "table" and type(D.isSystemUnlocked) == "function"
      and type(D.SystemType) == "table" then
      month = D.isSystemUnlocked(D.SystemType.MonthCard) and "1" or "0"
    end
  end)
  return svip, month
end

local function ffBattleReady(p)
  local svip, month = ffDiag()
  local b = ffField(p, "_btnFaster")
  local a = ffField(p, "_goFasterOpen")
  ffLogLine("FF READY | t=" .. logClock() .. " | svip=" .. svip .. " | month=" .. month
    .. " | btnFaster=" .. (b ~= nil and "1" or "0")
    .. " | arrowGo=" .. (a ~= nil and "1" or "0"))
end

-- true = handled (the tap is done; no panel opens). false = not ours; open the panel as stock.
local function ffIntercept(name, ...)
  local chan, cb = ...
  local isRC = name == "RightCardPanel" or (type(name) == "table" and name.id == "RightCardPanel")
  if not isRC or chan ~= "Battle" or type(cb) ~= "function" then return false end
  local BV = g("BattleView")
  if BV == nil then return false end
  local core = ffField(BV, "_battleCore")
  local pause = core ~= nil and ffField(core, "pauseBattle") or nil
  local isFn = ffField(BV, "isSpeedUp")
  local deal = ffField(BV, "dealSpeedUp")
  local revert = ffField(BV, "revertSpeedUp")
  if type(pause) ~= "function" or type(isFn) ~= "function"
    or type(deal) ~= "function" or type(revert) ~= "function" then
    return false
  end
  local errs = {}
  local function addErr(tag, ok, err)
    if not ok then
      local e = tostring(err):gsub("[\r\n]", " ")
      errs[#errs + 1] = tag .. ":" .. string.sub(e, 1, 80)
    end
  end
  -- 1) resume the fight: the tap paused it. If this fails, hand the call back to openPanel:
  --    the shop opens, and its close runs cb, which tries pauseBattle(false, true) again.
  local pOk, pErr = pcall(pause, core, false, true)
  if not pOk then
    local e = tostring(pErr):gsub("[\r\n]", " ")
    ffLogLine("FF ERR | t=" .. logClock() .. " | where=pause | err=" .. string.sub(e, 1, 160))
    return false
  end
  -- 2) toggle with the functions the SVIP branch of the button uses
  local okw, was = pcall(isFn, BV)
  if not okw then was = nil end
  local on = not (was == true)
  local tOk, tErr
  if on then tOk, tErr = pcall(deal, BV) else tOk, tErr = pcall(revert, BV) end
  addErr(on and "deal" or "revert", tOk, tErr)
  -- 3) arrow on the live BattlePanel: updateFaster(on) -> _goFasterOpen:SetActive(on)
  local bp
  pcall(function()
    local U = g("UIManager")
    if type(U) == "table" and type(U.getPanel) == "function" then bp = U.getPanel("BattlePanel") end
  end)
  if type(bp) ~= "table" then bp = FF_BATTLE_PANEL end
  local upOk, upErr = false, nil
  if type(bp) == "table" and type(bp.updateFaster) == "function" then
    upOk, upErr = pcall(bp.updateFaster, bp, on)
  end
  addErr("arrow", upOk, upErr)
  local svip, month = ffDiag()
  local line = "FF | t=" .. logClock()
    .. " | on=" .. (on and "1" or "0")
    .. " | was=" .. tostring(was)
    .. " | svip=" .. svip .. " | month=" .. month
    .. " | toggle=" .. (on and "dealSpeedUp" or "revertSpeedUp") .. ":" .. (tOk and "1" or "0")
    .. " | arrow=" .. (upOk and "1" or "0") .. " | bp=" .. (bp ~= nil and "1" or "0")
    .. " | target=" .. tostring(ffField(BV, "_targetTimeScale"))
    .. " | time=" .. tostring(ffField(BV, "_timeScale"))
    .. " | ok=" .. (tOk and "1" or "0")
  if #errs > 0 then line = line .. " | err=" .. table.concat(errs, "; ") end
  ffLogLine(line)
  return true
end

local function hookFastForward()
  if FF_WRAP_LOGGED then return end
  FF_WRAP_LOGGED = true
  log("ff wrapped V6.32")
end

-- ============ V6.25 CARD FILTER (V6.30: cardfilter.cfg from card_ui; default 6 weapon types) ============
-- Removes every card of six weapon types from the card roll: Beam (2), Thunder Core (4),
-- Phantom Dart (9), Traction Field (11), Matrix Drone (12), Power Singularity (13).
-- V6.27 adds Beam (20 cards: Weapon 2 and upgrades 201-271) to the V6.25 five.
-- Weapon tree rule: a card's tree is D._battleRougeCardConfig[id]._belongWeapon on the
-- live 8.3.1 build (2/4/9/11/12/13 for the weapon card and every upgrade card of that
-- weapon; live DIAG 2026-12-22: _belongWeapon histogram 1:24,2:20,3:21,...,99:3 and the
-- game's own BattleRouge:getWeaponIdByRogueId(id) returns it: 2 for 2/201/202/204/271,
-- 4 for 4/401/404, 13 for 13/1301). Live _type is a 1..4 tier (1:139,2:59,3:54,4:12),
-- _stage is a 1..3 unlock step (1:108,2:98,3:58) and D._battleRougeConfig._addEffect is
-- a card effect id, so none of those is a tree. In the repo 8.2.0 data / headless mock
-- the tree field is _type; it is used as a fallback when _belongWeapon is absent and the
-- _type values look like trees (a value above 4, none above 99). 118 of the 264 cards
-- are banned (6 trees x the weapon card and its upgrades; live count in CF READY
-- ban_cards=). Card id and tree share the same number for these six weapons, so
-- CF_BAN[id] still matches the weapon card if the configs are absent.
-- V6.30: the ban set is read from cardfilter.cfg in app storage (written by card_ui):
-- "trees=2,4,9,11,12,13" (tree ids) and "cards=" (individual card ids). A missing file
-- uses the six-tree default; an unreadable file does too (src=bad). cfRefreshConfig runs
-- on draws, panel hooks and READY, logs one CF CFG line when the set changes and clears
-- the tree cache.
-- Hook point: BattleRougePool:randomCardsInPool builds the weighted pool and draws the
-- hand. While that call runs, the dropFromGroup wrapper sets the weight of every banned
-- card to 0 first. That covers the weapon-card weight overwrite in proto #53 and the
-- randomFinalCards fallback. dropFromGroup calls outside randomCardsInPool (the
-- randomDeathDraw slot-type order) are not touched. The pool class is wrapped when
-- requireLua returns it (before create), and a live pool instance is wrapped on panel
-- opens as a backstop. Every draw appends one CF ROLL line to cardfilter.log with the
-- hand ids, names and bad=0; one CF READY line is written per wrapped pool table, with
-- the by_id / by_belong / by_eff / by_type / by_stage counts and the belong_hist /
-- type_hist histograms. hookCardFilter also writes one CF READY | where=hook line per
-- chunk load.
local CF_DEFAULT_TREES = { [2] = true, [4] = true, [9] = true, [11] = true, [12] = true, [13] = true }
local CF_TREE_NAMES = {
  [1] = "Turret", [2] = "Beam", [3] = "Flame Missile", [4] = "Thunder Core",
  [5] = "Distortion Field", [6] = "Mortar", [7] = "Focus Laser", [8] = "Firewheel",
  [9] = "Phantom Dart", [10] = "Lightning Bomb", [11] = "Traction Field",
  [12] = "Matrix Drone", [13] = "Power Singularity", [99] = "Special",
}
local CF_BAN = {}          -- active banned weapon trees (rebuilt from cardfilter.cfg)
local CF_BAN_CARDS = {}    -- active individually banned card ids (cardfilter.cfg cards=)
local CF_CFG_SRC = "default"
local CF_CFG_SIG = nil
local CF_ACTIVE = 0
local CF_NEED_STATS = false
local CF_POOL_N = nil
local CF_CUT = 0
local CF_WRAP_LOGGED = false
local CF_READY_LOGGED = false
local CF_BAN_CACHE = {}
local CF_TREE_FLAGS = {}
local CF_PATCHED = setmetatable({}, { __mode = "k" })
local CF_MARKED = setmetatable({}, { __mode = "k" })

local function cfLogLine(line)
  pcall(function()
    local f = io.open(BASE .. "/cardfilter.log", "a")
    if f then
      f:write(tostring(line) .. "\n")
      f:close()
    end
  end)
end

local function cfParseIds(s, isTree)
  local out = {}
  for tok in string.gmatch(tostring(s or ""), "([^,;%s]+)") do
    local n = tonumber(tok)
    if not n or n < 1 or n ~= math.floor(n) then return nil end
    if isTree and CF_TREE_NAMES[n] == nil then return nil end
    out[#out + 1] = n
  end
  return out
end

local function cfReadConfig()
  local trees, cards, src = {}, {}, "default"
  pcall(function()
    local f = io.open(BASE .. "/cardfilter.cfg", "r")
    if not f then return end
    local treesLine, cardsLine = nil, nil
    for line in f:lines() do
      local s = string.gsub(line, "\r", "")
      if string.sub(s, 1, 1) ~= "#" then
        local k, v = string.match(s, "^%s*([%w_]+)%s*=%s*(.-)%s*$")
        if k == "trees" then treesLine = v
        elseif k == "cards" then cardsLine = v end
      end
    end
    f:close()
    local tr = cfParseIds(treesLine, true)
    local cd = cfParseIds(cardsLine, false)
    if (treesLine == nil and cardsLine == nil) or tr == nil or cd == nil then
      src = "bad"
      return
    end
    for i = 1, #tr do trees[tr[i]] = true end
    for i = 1, #cd do cards[cd[i]] = true end
    src = "file"
  end)
  if src ~= "file" then
    trees, cards = {}, {}
    for id in pairs(CF_DEFAULT_TREES) do trees[id] = true end
  end
  return trees, cards, src
end

local function cfSortedKeys(t)
  local ks = {}
  for id in pairs(t) do ks[#ks + 1] = id end
  table.sort(ks)
  return ks
end

local function cfJoinIds(t)
  local ks = cfSortedKeys(t)
  if #ks == 0 then return "none" end
  local parts = {}
  for i = 1, #ks do parts[i] = tostring(ks[i]) end
  return table.concat(parts, ",")
end

local function cfBanNames()
  local ks = cfSortedKeys(CF_BAN)
  if #ks == 0 then return "none" end
  local parts = {}
  for i = 1, #ks do parts[i] = CF_TREE_NAMES[ks[i]] or tostring(ks[i]) end
  return table.concat(parts, ";")
end

local function cfRefreshConfig()
  local trees, cards, src = cfReadConfig()
  local sig = src .. "|" .. cfJoinIds(trees) .. "|" .. cfJoinIds(cards)
  if sig == CF_CFG_SIG then return false end
  CF_CFG_SIG = sig
  CF_BAN = trees
  CF_BAN_CARDS = cards
  CF_CFG_SRC = src
  CF_BAN_CACHE = {}
  cfLogLine("CF CFG | t=" .. logClock() .. " | src=" .. src
    .. " | trees=" .. cfJoinIds(trees) .. " | cards=" .. cfJoinIds(cards))
  return true
end

local function cfFieldIsTree(t, field)
  -- Weapon trees are 1..13 and 99 is a special tree, so a tree field has a value above
  -- 4 (the live _type tier tops out at 4) and no value above 99.
  local maxV, badV = 0, false
  for _, v in pairs(t) do
    if type(v) == "table" then
      local x = v[field]
      if type(x) == "number" then
        if x > maxV then maxV = x end
        if x > 99 then badV = true end
      end
    end
  end
  return maxV > 4 and not badV
end

local function cfTreeOf(id)
  local tree
  pcall(function()
    local D = g("D")
    local t = type(D) == "table" and D._battleRougeCardConfig or nil
    if type(t) ~= "table" or next(t) == nil then return end
    local c = t[id]
    if type(c) ~= "table" then return end
    for _, field in ipairs({ "_belongWeapon", "_type" }) do
      if CF_TREE_FLAGS[field] == nil then CF_TREE_FLAGS[field] = cfFieldIsTree(t, field) end
      if CF_TREE_FLAGS[field] and type(c[field]) == "number" then
        tree = c[field]
        return
      end
    end
  end)
  return tree
end

local function cfIsBanned(id)
  if type(id) ~= "number" then return false end
  if CF_BAN_CARDS[id] or CF_BAN[id] then return true end
  local hit = CF_BAN_CACHE[id]
  if hit ~= nil then return hit end
  local tree = cfTreeOf(id)
  hit = tree ~= nil and CF_BAN[tree] == true
  -- Only cache when the card config was there; a missing or empty config at chunk load
  -- must not turn the tree ban off for the rest of the chunk.
  if tree ~= nil then CF_BAN_CACHE[id] = hit end
  return hit
end

local function cfHist(t, field)
  local h, keys = {}, {}
  for _, c in pairs(t) do
    if type(c) == "table" and c[field] ~= nil then
      local k = tostring(c[field])
      if h[k] == nil then h[k] = 0 keys[#keys + 1] = k end
      h[k] = h[k] + 1
    end
  end
  if #keys == 0 then return "none" end
  table.sort(keys)
  local parts = {}
  for i = 1, #keys do parts[i] = keys[i] .. ":" .. h[keys[i]] end
  return table.concat(parts, ",")
end

local function cfLogReady(where)
  pcall(cfRefreshConfig)
  local cfg, rcfg, cards, banCards = 0, 0, 0, 0
  local byId, byBelong, byEff, byType, byStage = 0, 0, 0, 0, 0
  local belongHist, typeHist = "none", "none"
  pcall(function()
    local D = g("D")
    local t = type(D) == "table" and D._battleRougeCardConfig or nil
    local rc = type(D) == "table" and D._battleRougeConfig or nil
    if type(rc) == "table" then rcfg = 1 end
    if type(t) == "table" then
      cfg = 1
      belongHist = cfHist(t, "_belongWeapon")
      typeHist = cfHist(t, "_type")
      for id, c in pairs(t) do
        cards = cards + 1
        if CF_BAN[id] or CF_BAN_CARDS[id] then byId = byId + 1 end
        if type(c) == "table" and CF_BAN[c._belongWeapon] then byBelong = byBelong + 1 end
        if type(c) == "table" and CF_BAN[c._type] then byType = byType + 1 end
        if type(c) == "table" and CF_BAN[c._stage] then byStage = byStage + 1 end
        local r = type(rc) == "table" and rc[id] or nil
        if type(r) == "table" and CF_BAN[r._addEffect] then byEff = byEff + 1 end
        if cfIsBanned(id) then banCards = banCards + 1 end
      end
    end
  end)
  cfLogLine("CF READY | t=" .. logClock() .. " | where=" .. tostring(where)
    .. " | cfg=" .. cfg .. " | rcfg=" .. rcfg .. " | cards=" .. cards
    .. " | ban_cards=" .. banCards
    .. " | by_id=" .. byId .. " | by_belong=" .. byBelong .. " | by_eff=" .. byEff
    .. " | by_type=" .. byType .. " | by_stage=" .. byStage
    .. " | ban_types=" .. cfJoinIds(CF_BAN)
    .. " | ban_names=" .. cfBanNames()
    .. " | belong_hist=" .. belongHist .. " | type_hist=" .. typeHist
    .. " | cfg_src=" .. CF_CFG_SRC .. " | ban_ids=" .. cfJoinIds(CF_BAN_CARDS))
end

local function cfRefreshAndReport()
  if cfRefreshConfig() then pcall(cfLogReady, "cfg") end
end

local function cfLogRoll(n, res, a2, a3, a4, a5)
  local ids, names, badIds = {}, {}, {}
  local bad = 0
  if type(res) == "table" then
    for i = 1, #res do
      local id = res[i]
      ids[i] = tostring(id)
      names[i] = nm(id)
      if cfIsBanned(id) then
        bad = bad + 1
        badIds[#badIds + 1] = tostring(id)
      end
    end
  else
    ids[1] = "none"
    names[1] = tostring(res)
  end
  local BC = g("BattleCore")
  local lv, rt, ms = "?", "?", "?"
  pcall(function() if BC ~= nil then lv = tostring(BC:_lv()) end end)
  pcall(function() if BC ~= nil then rt = tostring(BC._lastRougeSelectType) end end)
  pcall(function() if BC ~= nil then ms = tostring(BC._msId) end end)
  local line = "CF ROLL | t=" .. logClock()
    .. " | n=" .. tostring(n)
    .. " | a2=" .. tostring(a2) .. " | a3=" .. tostring(a3)
    .. " | a4=" .. tostring(a4) .. " | a5=" .. tostring(a5)
    .. " | rt=" .. rt .. " | lv=" .. lv .. " | ms=" .. ms
    .. " | pool=" .. tostring(CF_POOL_N) .. " | cut=" .. tostring(CF_CUT)
    .. " | ids=" .. table.concat(ids, ",")
    .. " | names=" .. table.concat(names, ";")
    .. " | bad=" .. tostring(bad)
  if bad > 0 then line = line .. " | badids=" .. table.concat(badIds, ",") end
  cfLogLine(line)
end

local function cfWrapDrop(orig)
  if type(orig) ~= "function" or CF_MARKED[orig] == "drop" then return orig end
  local function wrapped(self, ids, weights, ...)
    if rvActive() ~= MY_GEN then return orig(self, ids, weights, ...) end
    if CF_ACTIVE > 0 and type(ids) == "table" and type(weights) == "table" then
      if CF_NEED_STATS then
        CF_NEED_STATS = false
        CF_POOL_N = #ids
      end
      for i = 1, #ids do
        local id = ids[i]
        if cfIsBanned(id) then
          local w = weights[id]
          if type(w) == "number" and w > 0 then
            CF_CUT = CF_CUT + 1
          end
          weights[id] = 0
        end
      end
    end
    return orig(self, ids, weights, ...)
  end
  CF_MARKED[wrapped] = "drop"
  return wrapped
end

local function cfWrapDraw(orig)
  if type(orig) ~= "function" or CF_MARKED[orig] == "draw" then return orig end
  local function wrapped(self, n, ...)
    if rvActive() ~= MY_GEN then return orig(self, n, ...) end
    pcall(hrCheck)
    if rvActive() ~= MY_GEN then
      local cur = self.randomCardsInPool
      if type(cur) == "function" and cur ~= wrapped then return cur(self, n, ...) end
    end
    local outer = (CF_ACTIVE == 0)
    if outer then
      pcall(cfRefreshAndReport)
      CF_NEED_STATS = true
      CF_POOL_N = nil
      CF_CUT = 0
    end
    CF_ACTIVE = CF_ACTIVE + 1
    local ok, res = pcall(orig, self, n, ...)
    CF_ACTIVE = CF_ACTIVE - 1
    if not ok then
      if outer then CF_NEED_STATS = false end
      error(res, 0)
    end
    if outer then pcall(cfLogRoll, n, res, ...) end
    return res
  end
  CF_MARKED[wrapped] = "draw"
  return wrapped
end

local function cfPatchTable(t, where)
  if type(t) ~= "table" or CF_PATCHED[t] == MY_GEN then return false end
  local draw = t.randomCardsInPool
  local drop = t.dropFromGroup
  if type(draw) ~= "function" or type(drop) ~= "function" then return false end
  CF_PATCHED[t] = MY_GEN
  if CF_MARKED[draw] == "draw" and CF_MARKED[drop] == "drop" then return true end
  local wd = cfWrapDraw(draw)
  local wp = cfWrapDrop(drop)
  if wd ~= draw then t.randomCardsInPool = wd end
  if wp ~= drop then t.dropFromGroup = wp end
  cfLogReady(where)
  return true
end

local function cfModuleLoaded(name, m)
  if type(m) ~= "table" then return end
  local cls = m
  if type(cls.randomCardsInPool) ~= "function" or type(cls.dropFromGroup) ~= "function" then
    local c = cls.class
    if type(c) == "table" then cls = c end
  end
  if type(cls.randomCardsInPool) == "function" and type(cls.dropFromGroup) == "function" then
    cfPatchTable(cls, "module")
  end
end

local function hookCardFilter()
  if not CF_WRAP_LOGGED then
    CF_WRAP_LOGGED = true
    log("cf wrapped V6.32")
  end
  if not CF_READY_LOGGED then
    CF_READY_LOGGED = true
    cfLogReady("hook")
  else
    pcall(cfRefreshAndReport)
  end
  pcall(function()
    local BC = g("BattleCore")
    local ps = type(BC) == "table" and BC._playerSelf or nil
    local br = type(ps) == "table" and ps._battleRouge or nil
    local pool = type(br) == "table" and br._pool or nil
    if type(pool) ~= "table" then return end
    cfPatchTable(pool, "instance")
    local mt = getmetatable(pool)
    local ix = type(mt) == "table" and mt.__index or nil
    if type(ix) == "table" then cfPatchTable(ix, "class") end
  end)
end

-- ============ V6.30 CHIP GRANT / CHIP REMOVE (direct to bag) ============
-- card_ui Chips tab writes chipfilter.cfg: chip=<id> = one exact chip item to add (0 =
-- none); del=<id>[,<id>...] = one chip to remove for each listed id, in that order. The
-- same file, pushed to app storage, is a one-shot order. cgCheck runs on SimpleEvent.emit
-- and openPanel: it reads the file, checks that every id is a live gem (3000001..3999999,
-- D.isGem, an entry in D._gemConfig), removes the del chips, then adds the chip, all
-- through the game's own calls (P._playerAsset:decreaseAssetNum / increaseAssetNum ->
-- PlayerRole:changeGemNum), saves the game data once (P:saveGameData(true) = remote +
-- local), writes one CHIP DEL line per removed chip and one CHIP GRANT line for the added
-- chip to chipgrant.log, then writes chip=0 back to the cfg so the order runs once. No
-- chest, key or diamond is touched, no draw counter moves and the chest panel does not
-- open. One order = one attempt: a terminal failure (bad id, not a live gem, count did not
-- change as asked, save error) logs ok=0 and also clears the cfg to chip=0, so a failed
-- order can never replay in a later session. If any id is not a live gem, no chip is
-- touched at all. Only a game that is not ready yet (D or P missing) keeps the order: it
-- logs CG WAIT once (no CHIP line) and the next hook call tries again.
-- One closure keeps every helper local to it (the chunk is at its 200-local limit).
cgCheck = (function()
-- ===== V6.30 CHIP GRANT / CHIP REMOVE (cgRun) =====
local cgRun = (function()
local CG = { busy = false, last = nil, ready = nil, waited = nil }
local CG_CFG_FILE = "chipfilter.cfg"
local CG_LOG_FILE = "chipgrant.log"
local CG_MAX_OPS = 16

local function cgLogLine(line)
  pcall(function()
    local f = io.open(BASE .. "/" .. CG_LOG_FILE, "a")
    if f then f:write(tostring(line) .. "\n") f:close() end
  end)
end

-- Parse the cfg text: return chip (0 = none), dels (array of ids), src ("file"|"bad").
local function cgParseCfg(text)
  local chip, dels, saw, bad = 0, {}, false, false
  for line in string.gmatch(tostring(text or "") .. "\n", "([^\n]*)\n") do
    local s = string.gsub(line, "\r", "")
    if string.sub(s, 1, 1) ~= "#" then
      local k, v = string.match(s, "^%s*([%w_]+)%s*=%s*(.-)%s*$")
      if k == "chip" then
        saw = true
        local n = tonumber(v)
        if not n or n < 0 or n ~= math.floor(n) then bad = true else chip = math.floor(n) end
      elseif k == "del" then
        saw = true
        for tok in string.gmatch(v .. ",", "([^,]*),") do
          local t = string.match(tok, "^%s*(.-)%s*$")
          if t ~= "" then
            local n = tonumber(t)
            if not n or n < 1 or n ~= math.floor(n) or #dels >= CG_MAX_OPS then
              bad = true
            else
              dels[#dels + 1] = math.floor(n)
            end
          end
        end
      end
    end
  end
  if bad or not saw then return nil, {}, "bad" end
  return chip, dels, "file"
end

local function cgReadCfg()
  local chip, dels, src = nil, {}, "missing"
  local ok = pcall(function()
    local f = io.open(BASE .. "/" .. CG_CFG_FILE, "r")
    if not f then return end
    local data = f:read("*a")
    f:close()
    local c, d, s = cgParseCfg(data)
    if s ~= "file" then src = s return end
    chip, dels, src = c, d, "file"
  end)
  if not ok then return nil, {}, "bad" end
  return chip, dels, src
end

local function cgLiveGems()
  local n = nil
  pcall(function()
    local D = g("D")
    local t = type(D) == "table" and D._gemConfig or nil
    if type(t) == "table" then
      n = 0
      for _ in pairs(t) do n = n + 1 end
    end
  end)
  return n
end

local function cgClear(tag)
  local t = string.gsub(tostring(tag or "cleared"), "[\r\n]", " ")
  writefile(CG_CFG_FILE, "# chipfilter.cfg - cleared by patch V6.32 (" .. t .. ")\nchip=0\n")
  local back = readfile(CG_CFG_FILE)
  if type(back) ~= "string" then return 0 end
  local c, d, s = cgParseCfg(back)
  return (s == "file" and c == 0 and #d == 0) and 1 or 0
end

local function cgOpBase(kind, where, id)
  local q, slot, eff = nil, nil, nil
  if type(id) == "number" and id >= 3000000 and id <= 3999999 then
    q = math.floor(id / 100000) % 10
    slot = math.floor(id / 10000) % 10
    eff = id % 10000
  end
  return tostring(kind) .. " | t=" .. logClock() .. " | where=" .. tostring(where)
    .. " | chip=" .. tostring(id) .. " | q=" .. tostring(q or "?")
    .. " | slot=" .. tostring(slot or "?") .. " | eff=" .. tostring(eff or "?")
end

local function cgOpLine(kind, where, id, before, after, dirty, save, cleared, okv, err)
  cgLogLine(cgOpBase(kind, where, id)
    .. " | before=" .. tostring(before or "-") .. " | after=" .. tostring(after or "-")
    .. " | delta=" .. tostring((type(before) == "number" and type(after) == "number") and (after - before) or "-")
    .. " | dirty=" .. tostring(dirty or "-") .. " | save=" .. tostring(save or "-")
    .. " | cleared=" .. tostring(cleared or 0) .. " | ok=" .. tostring(okv)
    .. (err and (" | err=" .. tostring(err)) or ""))
end

local function cgOrderKey(chip, dels)
  if #dels == 0 then return tostring(chip) end
  local parts = {}
  for i = 1, #dels do parts[i] = tostring(dels[i]) end
  return "del:" .. table.concat(parts, ",") .. "|chip:" .. tostring(chip)
end

-- One order: the del ids in that order, then chip (if chip > 0). Returns ok, err, "ok" or
-- "fail" for a used-up order, or false, reason, "defer" when the game is not ready yet.
local function cgOrder(chip, dels, where)
  local D = g("D")
  if type(D) ~= "table" then return false, "D not ready", "defer" end
  local gemTbl = D._gemConfig
  if type(gemTbl) ~= "table" then return false, "D._gemConfig not ready", "defer" end
  local P = g("P")
  local pa = type(P) == "table" and P._playerAsset or nil
  local pr = type(P) == "table" and P._playerRole or nil
  if type(pa) ~= "table" or type(pa.increaseAssetNum) ~= "function"
    or (#dels > 0 and type(pa.decreaseAssetNum) ~= "function")
    or type(pr) ~= "table" or type(pr.getGemNum) ~= "function" then
    return false, "P not ready", "defer"
  end

  local ops = {}
  for i = 1, #dels do ops[#ops + 1] = { kind = "CHIP DEL", id = dels[i] } end
  if chip > 0 then ops[#ops + 1] = { kind = "CHIP GRANT", id = chip } end

  -- Check every id first: if one is not a live gem, the whole order is refused and no
  -- chip is touched (a bad grant must not leave the dels half done, or the reverse).
  for i = 1, #ops do
    local op, id, err = ops[i], ops[i].id, nil
    if id < 3000001 or id > 3999999 then
      err = "not a gem id (3000001..3999999)"
    else
      local isGem = nil
      pcall(function() if type(D.isGem) == "function" then isGem = D.isGem(id) end end)
      if isGem == false then
        err = "D.isGem is false"
      elseif type(gemTbl[id]) ~= "table" then
        err = "chip id not in live D._gemConfig (gem_cfg=" .. tostring(cgLiveGems()) .. ")"
      end
    end
    if err then op.bad = err end
  end
  local bad = nil
  for i = 1, #ops do if ops[i].bad and not bad then bad = ops[i].bad end end
  if bad then
    local cleared = cgClear("order refused: " .. string.sub(tostring(bad), 1, 50))
    for i = 1, #ops do
      local op = ops[i]
      if op.bad then cgOpLine(op.kind, where, op.id, nil, nil, nil, nil, cleared, 0, op.bad) end
    end
    return false, bad, "fail", cleared
  end

  local logWay = nil
  pcall(function() if type(D.LogWay) == "table" then logWay = D.LogWay.chip_merge end end)
  -- The game's own paths: PlayerAsset:increaseAssetNum(id, 1) -> PlayerRole:changeGemNum(id, 1)
  -- (bag table, GET_CHIP task, gem.new.dirty / gems.dirty, red dot, _gemsDirty) and
  -- PlayerAsset:decreaseAssetNum(id, 1) -> increaseAssetNum(id, -1) -> changeGemNum(id, -1).
  for i = 1, #ops do
    local op = ops[i]
    local id = op.id
    local before, after, dirty = nil, nil, nil
    local okv, err = true, nil
    pcall(function() before = pr:getGemNum(id) end)
    if type(before) ~= "number" then before = nil end
    local delta = (op.kind == "CHIP DEL") and -1 or 1
    if op.kind == "CHIP DEL" and before == nil then
      okv, err = false, "getGemNum failed"
    elseif op.kind == "CHIP DEL" and before < 1 then
      okv, err = false, "gem count is 0 (nothing to remove)"
    else
      local call = (op.kind == "CHIP DEL") and "decreaseAssetNum" or "increaseAssetNum"
      local cok, cerr = pcall(function()
        if op.kind == "CHIP DEL" then pa:decreaseAssetNum(id, 1, logWay)
        else pa:increaseAssetNum(id, 1, logWay) end
      end)
      if not cok then
        local e = string.gsub(tostring(cerr), "[\r\n]", " ")
        okv, err = false, call .. ": " .. string.sub(e, 1, 130)
      end
    end
    if okv then
      pcall(function() after = pr:getGemNum(id) end)
      if type(after) ~= "number" then after = nil end
      pcall(function() dirty = (pr._gemsDirty and 1) or 0 end)
      if before == nil or after == nil or after - before ~= delta then
        okv = false
        if delta < 0 then err = "gem count did not go down by 1"
        else err = "gem count did not go up by 1" end
      else
        op.changed = true
      end
    end
    op.before, op.after, op.dirty, op.ok, op.err = before, after, dirty, okv, err
  end

  -- Save once for the whole order: true = C:saveGameDataToRemote() then ...ToLocal().
  local save, saveErr = "-", nil
  local anyChanged = false
  for i = 1, #ops do if ops[i].changed then anyChanged = true end end
  if anyChanged then
    local sok, serr = pcall(function() P:saveGameData(true) end)
    if sok then
      save = "ok"
    else
      save = "err"
      local e = string.gsub(tostring(serr), "[\r\n]", " ")
      saveErr = "saveGameData: " .. string.sub(e, 1, 130)
      -- The bag table already changed: the order is used up, never replayed.
      for i = 1, #ops do
        local op = ops[i]
        if op.changed then op.ok, op.err = false, saveErr end
      end
    end
  end

  local firstErr = saveErr
  for i = 1, #ops do
    local op = ops[i]
    if not op.ok and not firstErr then firstErr = op.err end
  end
  local tag = "order done"
  if firstErr then tag = "order failed: " .. string.sub(tostring(firstErr), 1, 50) end
  local cleared = cgClear(tag)
  for i = 1, #ops do
    local op = ops[i]
    cgOpLine(op.kind, where, op.id, op.before, op.after, op.dirty,
      (op.changed and save) or "-", cleared, op.ok and 1 or 0, op.err)
  end
  if firstErr then return false, firstErr, "fail", cleared end
  return true, nil, "ok", cleared
end

return function(where)
  if rvActive() ~= MY_GEN then return end
  if CG.busy then return end
  local chip, dels, src = cgReadCfg()
  if not CG.ready then
    CG.ready = true
    local live = 0
    pcall(function()
      local D = g("D")
      local t = type(D) == "table" and D._gemConfig or nil
      if type(t) == "table" and type(chip) == "number" and chip > 0 and t[chip] ~= nil then live = 1 end
    end)
    local dtext = "-"
    if #dels > 0 then
      local parts = {}
      for i = 1, #dels do parts[i] = tostring(dels[i]) end
      dtext = table.concat(parts, ",")
    end
    cgLogLine("CG READY | t=" .. logClock() .. " | where=" .. tostring(where)
      .. " | gem_cfg=" .. tostring(cgLiveGems() or "none") .. " | src=" .. tostring(src)
      .. " | chip=" .. tostring(chip or "-") .. " | live_chip=" .. tostring(live)
      .. " | del=" .. dtext)
  end
  if src ~= "file" then return end
  if chip == 0 and #dels == 0 then CG.last = nil CG.waited = nil return end
  local key = cgOrderKey(chip, dels)
  if CG.last == key then return end
  CG.busy = true
  local pok, ok, err, st, cleared = pcall(cgOrder, chip, dels, where)
  CG.busy = false
  if not pok then
    -- Unexpected throw: use the order up so it cannot replay in a later session.
    err = string.gsub(tostring(ok), "[\r\n]", " ")
    st = "fail"
    ok = false
    cleared = 0
    pcall(function()
      cleared = cgClear("order error")
      local e = "order error: " .. string.sub(tostring(err), 1, 110)
      for i = 1, #dels do
        cgOpLine("CHIP DEL", where, dels[i], nil, nil, nil, nil, cleared, 0, e)
      end
      if chip > 0 then cgOpLine("CHIP GRANT", where, chip, nil, nil, nil, nil, cleared, 0, e) end
    end)
  end
  if st == "defer" then
    -- Not ready: keep the order; the next hook call tries again (CG WAIT once per chunk).
    if CG.waited ~= key then
      CG.waited = key
      cgLogLine("CG WAIT | t=" .. logClock() .. " | where=" .. tostring(where)
        .. " | chip=" .. key .. " | reason=" .. tostring(err))
    end
    return
  end
  CG.waited = nil
  -- cgClear verified chip=0 on disk (cleared=1): forget the key, so a later identical
  -- order runs again even when no hook read chip=0 in between. Keep the key only when
  -- the cfg still holds this order (clear failed), so it cannot replay in this chunk.
  if cleared == 1 then CG.last = nil else CG.last = key end
  if not ok then log("cg err " .. tostring(err)) end
end
end)()

-- ===== V6.32 RESOURCE GRANT (currencies and items) =====
-- card_ui Resources tab writes resgrant.cfg: add=<id>:<qty>[,<id>:<qty>...] = the
-- items to add, in order (max 32 pairs, qty 1..9999999, no duplicate id). The same
-- file, pushed to app storage, is a one-shot order. rgRun (run from cgCheck on
-- SimpleEvent.emit and openPanel) reads the file, checks every id against the live
-- D._itemConfig (type 1 Currency, or 11001 Turret Amplifier type 12; exp 10004 is
-- refused: it goes to PlayerProfile:increaseExp, not a bag count) and checks that
-- before + qty stays below the item's _checkVal ceiling (the value the game's
-- checkCouldUploadData flags: a count at or above _checkVal is reported as e_cheat on
-- young accounts), then adds each item through the game's own call
-- (P._playerAsset:increaseAssetNum(id, qty, D.LogWay.claim_mail) -> plain _props
-- count, prop.dirty event, increaseAssetNumAfter side effects), checks the count with
-- getAssetNum, saves the game data once (P:saveGameData(true) = remote + local),
-- writes one RES ADD line per item to resgrant.log and writes add= back to the cfg
-- so the order runs once. One order = one attempt: a terminal failure (bad id, wrong
-- type, over the game limit, count did not change, save error) logs ok=0 and also
-- clears the cfg, so a failed order cannot replay. If any item fails the checks, no
-- item is added. Only a game that is not ready yet (D, D._itemConfig or P missing)
-- keeps the order: RG WAIT once (no RES ADD line) and the next hook call tries again.
local rgRun = (function()
local RG = { busy = false, last = nil, ready = nil, waited = nil }
local RG_CFG_FILE = "resgrant.cfg"
local RG_LOG_FILE = "resgrant.log"
local RG_MAX_OPS = 32
local RG_MAX_QTY = 9999999

local function rgLogLine(line)
  pcall(function()
    local f = io.open(BASE .. "/" .. RG_LOG_FILE, "a")
    if f then f:write(tostring(line) .. "\n") f:close() end
  end)
end

-- Parse the cfg text: return ops (array of {id, qty}), src ("file"|"bad").
local function rgParseCfg(text)
  local ops, seen, bad, saw = {}, {}, false, false
  for line in string.gmatch(tostring(text or "") .. "\n", "([^\n]*)\n") do
    local s = string.gsub(line, "\r", "")
    if string.sub(s, 1, 1) ~= "#" then
      local k, v = string.match(s, "^%s*([%w_]+)%s*=%s*(.-)%s*$")
      if k == "add" then
        saw = true
        for tok in string.gmatch(v .. ",", "([^,]*),") do
          local t = string.match(tok, "^%s*(.-)%s*$")
          if t ~= "" then
            local id, qty = string.match(t, "^(%d+)%s*:%s*(%d+)$")
            id = tonumber(id)
            qty = tonumber(qty)
            if not id or not qty or id < 1 or id > 99999999 or id ~= math.floor(id)
              or qty < 1 or qty ~= math.floor(qty) or qty > RG_MAX_QTY
              or seen[id] or #ops >= RG_MAX_OPS then
              bad = true
            else
              seen[id] = true
              ops[#ops + 1] = { id = id, qty = qty }
            end
          end
        end
      end
    end
  end
  if bad or not saw then return nil, "bad" end
  return ops, "file"
end

local function rgReadCfg()
  local ops, src = nil, "missing"
  local ok = pcall(function()
    local f = io.open(BASE .. "/" .. RG_CFG_FILE, "r")
    if not f then return end
    local data = f:read("*a")
    f:close()
    local o, s = rgParseCfg(data)
    if s ~= "file" then src = s return end
    ops, src = o, "file"
  end)
  if not ok then return nil, "bad" end
  return ops or {}, src
end

local function rgClear(tag)
  local t = string.gsub(tostring(tag or "cleared"), "[\r\n]", " ")
  writefile(RG_CFG_FILE, "# resgrant.cfg - cleared by patch V6.32 (" .. t .. ")\nadd=\n")
  local back = readfile(RG_CFG_FILE)
  if type(back) ~= "string" then return 0 end
  local ops, s = rgParseCfg(back)
  return (s == "file" and type(ops) == "table" and #ops == 0) and 1 or 0
end

local function rgLiveItems()
  local n = nil
  pcall(function()
    local D = g("D")
    local t = type(D) == "table" and D._itemConfig or nil
    if type(t) == "table" then
      n = 0
      for _ in pairs(t) do n = n + 1 end
    end
  end)
  return n
end

local function rgOrderKey(ops)
  local parts = {}
  for i = 1, #ops do parts[i] = tostring(ops[i].id) .. ":" .. tostring(ops[i].qty) end
  return table.concat(parts, ",")
end

local function rgOpLine(where, id, key, qty, before, after, save, cleared, okv, err)
  rgLogLine("RES ADD | t=" .. logClock() .. " | where=" .. tostring(where)
    .. " | id=" .. tostring(id) .. " | key=" .. tostring(key or "-")
    .. " | qty=" .. tostring(qty or "-")
    .. " | before=" .. tostring(before or "-") .. " | after=" .. tostring(after or "-")
    .. " | delta=" .. tostring((type(before) == "number" and type(after) == "number") and (after - before) or "-")
    .. " | save=" .. tostring(save or "-") .. " | cleared=" .. tostring(cleared or 0)
    .. " | ok=" .. tostring(okv) .. (err and (" | err=" .. tostring(err)) or ""))
end

-- One order: check every item first (live config, currency type, count below the
-- game's _checkVal ceiling), then add each item through the game's own call, check
-- the count, save once. Returns ok, err, "ok"|"fail", cleared; or false, reason,
-- "defer" when the game is not ready yet.
local function rgOrder(ops, where)
  local D = g("D")
  if type(D) ~= "table" then return false, "D not ready", "defer" end
  local P = g("P")
  local pa = type(P) == "table" and P._playerAsset or nil
  if type(pa) ~= "table" or type(pa.increaseAssetNum) ~= "function"
    or type(pa.getAssetNum) ~= "function" then
    return false, "P not ready", "defer"
  end
  local tbl = D._itemConfig
  if type(tbl) ~= "table" then return false, "D._itemConfig not ready", "defer" end

  local keyOf = {}
  pcall(function()
    local rt = D.ResType
    if type(rt) == "table" then
      for k, v in pairs(rt) do
        if type(v) == "number" and keyOf[v] == nil then keyOf[v] = tostring(k) end
      end
    end
  end)

  -- Check every item first: if one is unknown, not a currency item or would push the
  -- balance to the game's _checkVal ceiling, the whole order is refused and no item
  -- is added.
  for i = 1, #ops do
    local op = ops[i]
    local id, qty, it, err = op.id, op.qty, nil, nil
    if type(tbl[id]) == "table" then it = tbl[id] end
    if not it then
      err = "item id not in live D._itemConfig (items=" .. tostring(rgLiveItems()) .. ")"
    elseif type(it._type) ~= "number" then
      err = "item config has no _type (not a grantable item)"
    elseif id == 10004 then
      err = "exp is not a bag resource (PlayerProfile:increaseExp)"
    elseif not (it._type == 1 or (it._type == 12 and id == 11001)) then
      err = "not a currency item (type=" .. tostring(it._type) .. ")"
    elseif qty > RG_MAX_QTY then
      err = "count over max " .. tostring(RG_MAX_QTY)
    else
      local before = nil
      pcall(function() before = pa:getAssetNum(id) end)
      if type(before) ~= "number" then before = nil end
      if before == nil then
        err = "getAssetNum failed"
      else
        local cap = it._checkVal
        if type(cap) == "number" and cap > 0 and before + qty >= cap then
          err = "over game limit: has " .. tostring(before) .. ", add " .. tostring(qty)
            .. ", keep the total below " .. tostring(cap)
        end
      end
    end
    if err then op.bad = err end
  end
  local bad = nil
  for i = 1, #ops do if ops[i].bad and not bad then bad = ops[i].bad end end
  if bad then
    local cleared = rgClear("order refused: " .. string.sub(tostring(bad), 1, 60))
    for i = 1, #ops do
      local op = ops[i]
      if op.bad then rgOpLine(where, op.id, keyOf[op.id], op.qty, nil, nil, nil, cleared, 0, op.bad) end
    end
    return false, bad, "fail", cleared
  end

  local logWay = nil
  pcall(function()
    if type(D.LogWay) == "table" then logWay = D.LogWay.claim_mail or D.LogWay.chip_merge end
  end)
  -- The game's own path: PlayerAsset:increaseAssetNum(id, qty, logWay) ->
  -- increaseAssetNumInner (plain _props count + prop.dirty) -> increaseAssetNumAfter.
  for i = 1, #ops do
    local op = ops[i]
    local before, after = nil, nil
    local okv, err = true, nil
    pcall(function() before = pa:getAssetNum(op.id) end)
    if type(before) ~= "number" then before = nil end
    if before == nil then
      okv, err = false, "getAssetNum failed"
    else
      local cok, cerr = pcall(function() pa:increaseAssetNum(op.id, op.qty, logWay) end)
      if not cok then
        local e = string.gsub(tostring(cerr), "[\r\n]", " ")
        okv, err = false, "increaseAssetNum: " .. string.sub(e, 1, 130)
      end
    end
    if okv then
      pcall(function() after = pa:getAssetNum(op.id) end)
      if type(after) ~= "number" then after = nil end
      if before == nil or after == nil or after - before ~= op.qty then
        okv = false
        err = "count did not go up by " .. tostring(op.qty)
      else
        op.changed = true
      end
    end
    op.before, op.after, op.ok, op.err = before, after, okv, err
  end

  -- Save once for the whole order: true = remote save, then local save.
  local save, saveErr = "-", nil
  local anyChanged = false
  for i = 1, #ops do if ops[i].changed then anyChanged = true end end
  if anyChanged then
    local sok, serr = pcall(function() P:saveGameData(true) end)
    if sok then
      save = "ok"
    else
      save = "err"
      local e = string.gsub(tostring(serr), "[\r\n]", " ")
      saveErr = "saveGameData: " .. string.sub(e, 1, 130)
      -- The bag counts already changed: the order is used up, never replayed.
      for i = 1, #ops do
        local op = ops[i]
        if op.changed then op.ok, op.err = false, saveErr end
      end
    end
  end

  local firstErr = saveErr
  for i = 1, #ops do
    local op = ops[i]
    if not op.ok and not firstErr then firstErr = op.err end
  end
  local tag = "order done"
  if firstErr then tag = "order failed: " .. string.sub(tostring(firstErr), 1, 60) end
  local cleared = rgClear(tag)
  for i = 1, #ops do
    local op = ops[i]
    rgOpLine(where, op.id, keyOf[op.id], op.qty, op.before, op.after,
      (op.changed and save) or "-", cleared, op.ok and 1 or 0, op.err)
  end
  if firstErr then return false, firstErr, "fail", cleared end
  return true, nil, "ok", cleared
end

return function(where)
  if rvActive() ~= MY_GEN then return end
  if RG.busy then return end
  local ops, src = rgReadCfg()
  if not RG.ready then
    RG.ready = true
    local otext = "-"
    if type(ops) == "table" and #ops > 0 then otext = rgOrderKey(ops) end
    if #otext > 160 then otext = string.sub(otext, 1, 160) .. "..." end
    rgLogLine("RG READY | t=" .. logClock() .. " | where=" .. tostring(where)
      .. " | item_cfg=" .. tostring(rgLiveItems() or "none") .. " | src=" .. tostring(src)
      .. " | ops=" .. tostring(type(ops) == "table" and #ops or "-")
      .. " | add=" .. otext)
  end
  if src ~= "file" or type(ops) ~= "table" then return end
  if #ops == 0 then RG.last = nil RG.waited = nil return end
  local key = rgOrderKey(ops)
  if RG.last == key then return end
  RG.busy = true
  local pok, ok, err, st, cleared = pcall(rgOrder, ops, where)
  RG.busy = false
  if not pok then
    -- Unexpected throw: use the order up so it cannot replay in a later session.
    err = string.gsub(tostring(ok), "[\r\n]", " ")
    st = "fail"
    ok = false
    cleared = 0
    pcall(function()
      cleared = rgClear("order error")
      local e = "order error: " .. string.sub(tostring(err), 1, 110)
      for i = 1, #ops do
        rgOpLine(where, ops[i].id, nil, ops[i].qty, nil, nil, nil, cleared, 0, e)
      end
    end)
  end
  if st == "defer" then
    -- Not ready: keep the order; the next hook call tries again (RG WAIT once per chunk).
    if RG.waited ~= key then
      RG.waited = key
      rgLogLine("RG WAIT | t=" .. logClock() .. " | where=" .. tostring(where)
        .. " | add=" .. key .. " | reason=" .. tostring(err))
    end
    return
  end
  RG.waited = nil
  -- rgClear verified add= with no pairs on disk (cleared=1): forget the key, so a
  -- later identical order runs again even when no hook read the cleared cfg in between.
  if cleared == 1 then RG.last = nil else RG.last = key end
  if not ok then log("rg err " .. tostring(err)) end
end
end)()

-- ===== V6.32 LOADOUTS (chips, skills and rangers in each loadout) =====
-- card_ui Loadouts tab: Refresh = loadout.req (token=<t>); ldRun writes loadout_state.txt
-- (token=<t>, end=1) with the live loadouts + owned chips, skills and rangers.
-- Submit = loadout.cfg (token, g=<loadout>, name=<text>, ops=<n>,
-- chip=<part>|<slot>|<gid>, skill=<role|core|dome>|<slot>|<id>, ranger=<dock>|<id>),
-- one-shot. ldRun (from cgCheck on SimpleEvent.emit and openPanel) checks every line
-- against the live game tables first (loadout unlocked, chip in D._gemConfig of that
-- part, enough owned copies in _gems, slot valid, skill owned for that type, ranger
-- owned, name text and length), switches to the loadout (PlayerRole:setGemGroup +
-- PlayerSkin:setSkillsGroup, like a Loadout tab click), applies the changes
-- (PlayerRole:equipGem / unequipGem, the skill slot tables + skin.skill.dirty, the
-- ranger dock table + ranger.deploy), checks the readback, saves the game once
-- (P:saveGameData(true)), writes one LD SET line per change to loadout.log and clears
-- the cfg to ops=0. A failed check changes nothing (the loadout switch is put back)
-- and clears the cfg with ok=0, so a failed order cannot replay. Game not ready yet:
-- LD WAIT once and the next hook call tries again.
local ldRun = (function()
local LD = { busy = false, last = nil, waited = nil, reqDone = nil, reqWait = nil, ready = nil }
local LD_CFG_FILE = "loadout.cfg"
local LD_STATE_FILE = "loadout_state.txt"
local LD_REQ_FILE = "loadout.req"
local LD_LOG_FILE = "loadout.log"
local LD_MAX_CHANGES = 96
local LD_NAME_LIMIT = 16
local LD_TYPE_KEYS = { "role", "core", "dome" }

local function ldLogLine(line)
  pcall(function()
    local f = io.open(BASE .. "/" .. LD_LOG_FILE, "a")
    if f then f:write(tostring(line) .. "\n") f:close() end
  end)
end

local function ldClean(v, maxn)
  local t = tostring(v == nil and "" or v)
  t = string.gsub(t, "[%c|]", " ")
  t = string.gsub(t, "^%s+", "")
  t = string.gsub(t, "%s+$", "")
  if maxn and #t > maxn then t = string.sub(t, 1, maxn) end
  return t
end

local function ldInt(v)
  local n = tonumber(v)
  if not n or n ~= n or n == math.huge or n == -math.huge then return nil end
  if n ~= math.floor(n) then return nil end
  return math.floor(n)
end

local function ldContains(list, v)
  if type(list) ~= "table" then return false end
  for i = 1, #list do if list[i] == v then return true end end
  return false
end

local function ldLoc(sid)
  local out = ""
  if type(sid) == "string" and sid ~= "" then
    pcall(function()
      local S = g("STR")
      if type(S) == "table" then
        local v = S[sid]
        if type(v) == "string" then out = v end
      end
    end)
  end
  return ldClean(out, 60)
end

local function ldSkinType(D)
  local st = nil
  pcall(function()
    if type(D) == "table" and type(D.SkinType) == "table" then st = D.SkinType end
  end)
  if type(st) ~= "table" then pcall(function() st = g("SkinType") end) end
  if type(st) == "table" and st.Role ~= nil and st.Weapon ~= nil and st.Dome ~= nil then return st end
  return nil
end

local function ldTypeVal(st, tkey)
  if tkey == "role" then return st.Role end
  if tkey == "core" then return st.Weapon end
  return st.Dome
end

local function ldUtf8()
  local u8 = nil
  pcall(function() u8 = g("utf8") end)
  return u8
end

local function ldEmit(ev, a)
  pcall(function()
    local E = g("SimpleEvent")
    if type(E) == "table" and type(E.emit) == "function" then E.emit(ev, a) end
  end)
end

local function ldCurGroup(pr)
  local cur = 1
  pcall(function() cur = ldInt(pr:getGemGroup()) or 1 end)
  return cur
end

local function ldUnlocked(D, pr)
  local maxg = ldInt(D.MAX_LOADOUT) or 10
  local gn = 1
  pcall(function() gn = ldInt(pr:getGroupNum()) or 1 end)
  -- getGroupNum() = #pr._gemSlots: only those are real loadouts. The next tab is the
  -- game's unlock tab (LoadoutPanel: i > getGroupNum() -> tryUnlockGroup), not a loadout
  return math.min(math.max(gn, 1), maxg)
end

local function ldNameLimit(D)
  local n = LD_NAME_LIMIT
  pcall(function()
    local gc = D._globalConfig
    if type(gc) == "table" and ldInt(gc._loadout_name_len_limit) then
      n = ldInt(gc._loadout_name_len_limit)
    end
  end)
  return n
end

-- Read-only snapshot of the live loadouts for the card_ui Loadouts tab.
local function ldWriteState(where, token)
  local D = g("D")
  local P = g("P")
  if type(D) ~= "table" or type(P) ~= "table" then return false, "D or P not ready" end
  local pr, ps = P._playerRole, P._playerSkin
  if type(pr) ~= "table" or type(ps) ~= "table" then return false, "player role/skin not ready" end
  local st = ldSkinType(D)
  if not st then return false, "SkinType not ready" end
  if type(pr._gemSlots) ~= "table" or type(pr._gems) ~= "table" then return false, "loadout tables not ready" end
  if type(ps.getAvailableSkills) ~= "function" or type(ps.getCfg) ~= "function" then
    return false, "skill methods not ready"
  end
  local parts = ldInt(D.PART_NUM) or 6
  local slotn = ldInt(D.CHIP_SLOT_NUM) or 6
  local skillmax = ldInt(D.MAX_SKIN_SKILL) or 3
  local maxg = ldInt(D.MAX_LOADOUT) or 10
  local nameLen = ldNameLimit(D)
  local unlocked = ldUnlocked(D, pr)
  local cur = ldCurGroup(pr)
  local lines = {}
  local function add(s) lines[#lines + 1] = s end

  for gi = 1, unlocked do
    local nm = ""
    pcall(function() nm = ldClean(pr:getGroupName(gi) or "", nameLen) end)
    add("name=" .. gi .. "|" .. nm)
    local es = type(pr._equipSlotsNew) == "table" and pr._equipSlotsNew[gi] or nil
    for part = 1, parts do
      local eid = 0
      if type(es) == "table" then eid = ldInt(es[part]) or 0 end
      local eq = (eid > 0 and type(pr._equips) == "table") and pr._equips[eid] or nil
      if eid > 0 and type(eq) == "table" then
        local cid, q, grade, star, maxstar, lvl, ename = 0, 0, 0, 0, 0, 0, ""
        cid = ldInt(eq.cid) or ldInt(eq._cid) or 0
        pcall(function() q = ldInt(eq:quality()) or 0 end)
        pcall(function() grade = ldInt(eq:grade()) or 0 end)
        pcall(function() star = ldInt(eq:getRefineStar()) or 0 end)
        pcall(function() maxstar = ldInt(eq:getMaxStar()) or 0 end)
        lvl = ldInt(eq._partLevel) or 0
        if lvl == 0 then pcall(function() lvl = ldInt(pr:getEquipPartLevel(part)) or 0 end) end
        pcall(function()
          local ec = cid > 0 and type(D._equipConfig) == "table" and D._equipConfig[cid] or nil
          if type(ec) == "table" then ename = ldLoc(ec._nameSid) end
        end)
        add("gear=" .. gi .. "|" .. part .. "|" .. eid .. "|" .. cid .. "|" .. q .. "|" .. grade
          .. "|" .. star .. "|" .. maxstar .. "|" .. (lvl + 1) .. "|" .. ename)
      else
        add("gear=" .. gi .. "|" .. part .. "|0|0|0|0|0|0|0|")
      end
    end
  end

  for gi = 1, unlocked do
    local gslots = pr._gemSlots[gi]
    for part = 1, parts do
      local arr = type(gslots) == "table" and gslots[part] or nil
      local unlocks = type(pr._gemSlotUnlocks) == "table" and pr._gemSlotUnlocks or nil
      for slot = 1, slotn do
        local id = type(arr) == "table" and ldInt(arr[slot]) or 0
        if id < 0 then id = 0 end
        -- the game's own rule (PlayerRole:isGemSlotValid): slot 1..CHIP_SLOT_NUM-1 is valid
        -- when the slot table has the entry (not locked); the last slot needs the part in
        -- the flat _gemSlotUnlocks list ({ part, ... }, one entry per unlocked diamond slot)
        local valid = 0
        if slot < slotn then
          if type(arr) == "table" and arr[slot] ~= nil then valid = 1 end
        else
          if ldContains(unlocks, part) then valid = 1 end
        end
        add("chip=" .. gi .. "|" .. part .. "|" .. slot .. "|" .. id .. "|" .. valid)
      end
    end
  end

  local psMaps = type(ps._equippedTypeSkinSkillMaps) == "table" and ps._equippedTypeSkinSkillMaps or nil
  for gi = 1, unlocked do
    for _, tkey in ipairs(LD_TYPE_KEYS) do
      local stype = ldTypeVal(st, tkey)
      local slots = nil
      if psMaps then
        local maps = psMaps[stype]
        slots = type(maps) == "table" and maps[gi] or nil
      end
      if type(slots) ~= "table" then
        pcall(function()
          local r = ps:getEquippedSkinSkills(stype, gi)
          if type(r) == "table" then slots = r end
        end)
      end
      for slot = 1, skillmax do
        local ids = {}
        local arr = type(slots) == "table" and slots[slot] or nil
        if type(arr) == "table" then
          for k = 1, #arr do
            local id = ldInt(arr[k])
            if id and id > 0 then ids[#ids + 1] = tostring(id) end
          end
        end
        add("skill=" .. gi .. "|" .. tkey .. "|" .. slot .. "|" .. table.concat(ids, ","))
      end
    end
  end

  local rd = P._playerRanger
  local docksN = 2
  if type(rd) == "table" then
    pcall(function() docksN = ldInt(rd:getDockNum()) or 2 end)
  else
    docksN = 0
  end
  for gi = 1, unlocked do
    local dk = type(rd) == "table" and type(rd._docks) == "table" and rd._docks[gi] or nil
    for di = 1, docksN do
      local id = type(dk) == "table" and ldInt(dk[di]) or 0
      if id < 0 then id = 0 end
      local star, lvl, rname = 0, 0, ""
      if id > 0 then
        pcall(function() star = ldInt(rd:getRangerStar(id)) or 0 end)
        pcall(function() lvl = ldInt(rd:getRangerLevel(id)) or 0 end)
        pcall(function()
          local rc = type(D._rangerConfig) == "table" and D._rangerConfig[id] or nil
          if type(rc) == "table" then rname = ldLoc(rc._nameSid) end
        end)
      end
      add("ranger=" .. gi .. "|" .. di .. "|" .. id .. "|" .. star .. "|" .. lvl .. "|" .. rname)
    end
  end

  local bagIds = {}
  for id, num in pairs(pr._gems) do
    local key = tonumber(id) or 0
    if key > 0 and (tonumber(num) or 0) > 0 then bagIds[#bagIds + 1] = key end
  end
  table.sort(bagIds)
  local gp = {}
  for i = 1, #bagIds do
    local key = bagIds[i]
    gp[#gp + 1] = tostring(key) .. ":" .. tostring(math.floor(tonumber(pr._gems[key]) or 0))
  end
  add("bag=" .. table.concat(gp, ","))

  local askCount = 0
  for _, tkey in ipairs(LD_TYPE_KEYS) do
    local stype = ldTypeVal(st, tkey)
    local list = nil
    pcall(function()
      local r = ps:getAvailableSkills(stype)
      if type(r) == "table" then list = r end
    end)
    if type(list) == "table" then
      for i = 1, #list do
        local id = ldInt(list[i])
        if id and id > 0 then
          local cfg = nil
          pcall(function() cfg = ps:getCfg(id) end)
          if type(cfg) == "table" then
            local weapon = ldInt(cfg._weapon) or 0
            local q = ldInt(cfg._quality) or 0
            local eff = ldInt(cfg._effect) or 0
            add("askill=" .. tkey .. "|" .. id .. "|" .. weapon .. "|" .. q .. "|" .. ldLoc(cfg._nameSid) .. "|" .. eff)
            askCount = askCount + 1
          end
        end
      end
    end
  end

  local arCount = 0
  if type(rd) == "table" and type(rd._rangers) == "table" then
    local rids = {}
    for id in pairs(rd._rangers) do
      local key = tonumber(id) or 0
      if key > 0 then rids[#rids + 1] = key end
    end
    table.sort(rids)
    for i = 1, #rids do
      local id = rids[i]
      local star, lvl, rname = 0, 0, ""
      pcall(function() star = ldInt(rd:getRangerStar(id)) or 0 end)
      pcall(function() lvl = ldInt(rd:getRangerLevel(id)) or 0 end)
      pcall(function()
        local rc = type(D._rangerConfig) == "table" and D._rangerConfig[id] or nil
        if type(rc) == "table" then rname = ldLoc(rc._nameSid) end
      end)
      add("aranger=" .. id .. "|" .. star .. "|" .. lvl .. "|" .. rname)
      arCount = arCount + 1
    end
  end

  local hdr = "LD STATE | v=1 | t=" .. logClock() .. " | where=" .. ldClean(where, 40)
    .. " | token=" .. token .. " | cur=" .. cur .. " | unlocked=" .. unlocked
    .. " | max=" .. maxg .. " | parts=" .. parts .. " | slots=" .. slotn
    .. " | skillmax=" .. skillmax .. " | docks=" .. docksN .. " | name_len=" .. nameLen
    .. " | bag=" .. #bagIds .. " | askill=" .. askCount .. " | aranger=" .. arCount
  local out = { hdr }
  for i = 1, #lines do out[#out + 1] = lines[i] end
  out[#out + 1] = "end=1"
  writefile(LD_STATE_FILE, "# loadout_state.txt - written by patch V6.32 (snapshot, read only)\n"
    .. table.concat(out, "\n") .. "\n")
  local back = readfile(LD_STATE_FILE)
  local okv = type(back) == "string" and string.find(back, "end=1", 1, true) ~= nil
  ldLogLine(hdr .. " | ok=" .. (okv and "1" or "0"))
  if not okv then return false, "state file write failed" end
  return true
end

-- loadout.req: token=<t> asks for a fresh state snapshot. The req is cleared only when
-- the snapshot is on disk; while the game is not ready it stays and is tried again.
local function ldCheckReq(where)
  local text = readfile(LD_REQ_FILE)
  if type(text) ~= "string" then return end
  local tok = string.match(text, "token=([%w_%-]+)")
  if not tok or tok == "" or tok == LD.reqDone then return end
  local okv, err = ldWriteState(where, tok)
  if okv then
    LD.reqDone = tok
    LD.reqWait = nil
    writefile(LD_REQ_FILE, "# loadout.req - cleared by patch V6.32 (state written)\ntoken=\n")
  elseif LD.reqWait ~= tok then
    LD.reqWait = tok
    ldLogLine("LD WAIT | t=" .. logClock() .. " | where=" .. ldClean(where, 40)
      .. " | token=" .. tok .. " | reason=" .. ldClean(err, 90))
  end
end

local function ldClearCfg(tag)
  local t = ldClean(tag or "cleared", 80)
  writefile(LD_CFG_FILE, "# loadout.cfg - cleared by patch V6.32 (" .. t .. ")\nops=0\n")
  local back = readfile(LD_CFG_FILE)
  if type(back) ~= "string" then return 0 end
  if string.find(back, "ops=0", 1, true) and not string.find(back, "\ng=", 1, true) then return 1 end
  return 0
end

local function ldParseCfg(text)
  local o = { chips = {}, skills = {}, rangers = {}, nameGiven = false, name = "",
    g = nil, n = 0, bad = nil, token = "" }
  local s = string.gsub(tostring(text or ""), "\r", "")
  for line in string.gmatch(s .. "\n", "([^\n]*)\n") do
    if string.sub(line, 1, 1) ~= "#" then
      local k, v = string.match(line, "^%s*([%w_]+)%s*=%s*(.-)%s*$")
      local n = #o.chips + #o.skills + #o.rangers
      if k == "token" then
        local t = string.match(v, "^([%w_%-]+)$")
        if t then o.token = t else o.bad = o.bad or "bad token line" end
      elseif k == "g" then
        local gi = ldInt(v)
        if gi and gi >= 1 and gi <= 64 then o.g = gi else o.bad = o.bad or ("bad loadout number: " .. ldClean(v, 20)) end
      elseif k == "name" then
        if o.nameGiven then o.bad = o.bad or "name line twice" end
        o.nameGiven = true
        o.name = v
      elseif k == "ops" then
        -- count line, ignored by the patch
      elseif k == "chip" then
        local p, sl, id = string.match(v, "^(%d+)|(%d+)|(%d+)$")
        if not p or not sl or not id then
          o.bad = o.bad or ("bad chip line: " .. ldClean(v, 30))
        elseif n >= LD_MAX_CHANGES then
          o.bad = o.bad or ("too many changes (max " .. LD_MAX_CHANGES .. ")")
        else
          o.chips[#o.chips + 1] = { part = tonumber(p), slot = tonumber(sl), id = tonumber(id) }
        end
      elseif k == "skill" then
        local tk, sl, id = string.match(v, "^(%a+)|(%d+)|(%d+)$")
        if not tk or not sl or not id then
          o.bad = o.bad or ("bad skill line: " .. ldClean(v, 30))
        elseif n >= LD_MAX_CHANGES then
          o.bad = o.bad or ("too many changes (max " .. LD_MAX_CHANGES .. ")")
        else
          o.skills[#o.skills + 1] = { t = string.lower(tk), slot = tonumber(sl), id = tonumber(id) }
        end
      elseif k == "ranger" then
        local dk, id = string.match(v, "^(%d+)|(%d+)$")
        if not dk or not id then
          o.bad = o.bad or ("bad ranger line: " .. ldClean(v, 30))
        elseif n >= LD_MAX_CHANGES then
          o.bad = o.bad or ("too many changes (max " .. LD_MAX_CHANGES .. ")")
        else
          o.rangers[#o.rangers + 1] = { dock = tonumber(dk), id = tonumber(id) }
        end
      elseif k then
        o.bad = o.bad or ("unknown key: " .. ldClean(k, 20))
      elseif not string.match(line, "^%s*$") then
        o.bad = o.bad or ("bad line: " .. ldClean(line, 30))
      end
    end
  end
  o.n = #o.chips + #o.skills + #o.rangers + (o.nameGiven and 1 or 0)
  return o
end

local function ldSetLine(where, tk, g, kind, at, before, after, save, cleared, okv, err)
  ldLogLine("LD SET | t=" .. logClock() .. " | where=" .. ldClean(where, 40)
    .. " | tk=" .. tostring(tk ~= "" and tk or "-") .. " | g=" .. tostring(g or "-")
    .. " | kind=" .. tostring(kind) .. " | at=" .. tostring(at)
    .. " | before=" .. ldClean(before, 80) .. " | after=" .. ldClean(after, 80)
    .. " | save=" .. tostring(save or "-") .. " | cleared=" .. tostring(cleared or 0)
    .. " | ok=" .. tostring(okv) .. (err and (" | err=" .. ldClean(err, 130)) or ""))
end

local function ldRefuseLines(o, where, err, cleared)
  local e = ldClean(err, 120)
  local g = o.g
  local n = 0
  for i = 1, #o.chips do
    local c = o.chips[i]
    ldSetLine(where, o.token, g, "chip", c.part .. ":" .. c.slot, c.before or "-", c.id, "-", cleared, 0, e)
    n = n + 1
  end
  for i = 1, #o.skills do
    local c = o.skills[i]
    ldSetLine(where, o.token, g, "skill", c.t .. ":" .. c.slot, c.before or "-", c.id, "-", cleared, 0, e)
    n = n + 1
  end
  for i = 1, #o.rangers do
    local c = o.rangers[i]
    ldSetLine(where, o.token, g, "ranger", "dock " .. c.dock, c.before or "-", c.id, "-", cleared, 0, e)
    n = n + 1
  end
  if o.nameGiven then
    ldSetLine(where, o.token, g, "name", "name", "-", o.name, "-", cleared, 0, e)
    n = n + 1
  end
  if n == 0 then ldSetLine(where, o.token, g, "order", "-", "-", "-", "-", cleared, 0, e) end
  return false, e, "fail", cleared
end

local function ldReadyLine(where, src, o)
  local info = { groups = "-", cur = "-", bag = "-", askill = "-", aranger = "-", name_len = "-" }
  pcall(function()
    local D, P = g("D"), g("P")
    if type(D) ~= "table" or type(P) ~= "table" then return end
    local pr, ps = P._playerRole, P._playerSkin
    if type(pr) == "table" then
      info.cur = tostring(ldCurGroup(pr))
      info.groups = tostring(ldUnlocked(D, pr))
      if type(pr._gems) == "table" then
        local n = 0
        for _, v in pairs(pr._gems) do if (tonumber(v) or 0) > 0 then n = n + 1 end end
        info.bag = tostring(n)
      end
    end
    if type(ps) == "table" then
      local st = ldSkinType(D)
      if st then
        local n = 0
        for _, tkey in ipairs(LD_TYPE_KEYS) do
          pcall(function()
            local l = ps:getAvailableSkills(ldTypeVal(st, tkey))
            if type(l) == "table" then n = n + #l end
          end)
        end
        info.askill = tostring(n)
      end
    end
    local rd = P._playerRanger
    if type(rd) == "table" and type(rd._rangers) == "table" then
      local n = 0
      for _ in pairs(rd._rangers) do n = n + 1 end
      info.aranger = tostring(n)
    end
    info.name_len = tostring(ldNameLimit(D))
  end)
  ldLogLine("LD READY | t=" .. logClock() .. " | where=" .. ldClean(where, 40)
    .. " | src=" .. tostring(src) .. " | ops=" .. tostring(o and o.n or "-")
    .. " | groups=" .. info.groups .. " | cur=" .. info.cur .. " | bag=" .. info.bag
    .. " | askill=" .. info.askill .. " | aranger=" .. info.aranger .. " | name_len=" .. info.name_len)
end

-- One order. Returns ok, err, "ok"|"fail"|"defer", cleared.
local function ldOrder(o, where)
  local D = g("D")
  if type(D) ~= "table" then return false, "D not ready", "defer" end
  local P = g("P")
  if type(P) ~= "table" then return false, "P not ready", "defer" end
  local pr, ps = P._playerRole, P._playerSkin
  if type(pr) ~= "table" or type(ps) ~= "table" then return false, "player role/skin not ready", "defer" end
  local st = ldSkinType(D)
  if not st then return false, "SkinType not ready", "defer" end
  local gemCfg = D._gemConfig
  if type(gemCfg) ~= "table" then return false, "D._gemConfig not ready", "defer" end
  if type(pr._gemSlots) ~= "table" or type(pr._gems) ~= "table" then
    return false, "loadout tables not ready", "defer"
  end
  if type(pr.getGemGroup) ~= "function" or type(pr.setGemGroup) ~= "function"
    or type(pr.getGroupNum) ~= "function" or type(pr.equipGem) ~= "function"
    or type(pr.unequipGem) ~= "function" or type(pr.isGemSlotValid) ~= "function" then
    return false, "player role methods not ready", "defer"
  end
  if type(ps.setSkillsGroup) ~= "function" or type(ps.getEquippedSkinSkills) ~= "function"
    or type(ps.getAvailableSkills) ~= "function" or type(ps.getCfg) ~= "function" then
    return false, "player skin methods not ready", "defer"
  end

  local g = o.g
  local function refuse(e)
    local cleared = ldClearCfg("refused: " .. string.sub(ldClean(e, 60), 1, 60))
    return ldRefuseLines(o, where, e, cleared)
  end
  if o.bad then return refuse("bad cfg: " .. o.bad) end
  if not g then return refuse("no loadout number (g=) in the order") end

  local parts = ldInt(D.PART_NUM) or 6
  local slotn = ldInt(D.CHIP_SLOT_NUM) or 6
  local skillmax = ldInt(D.MAX_SKIN_SKILL) or 3
  local maxg = ldInt(D.MAX_LOADOUT) or 10
  local nameLimit = ldNameLimit(D)
  local unlocked = ldUnlocked(D, pr)
  if g < 1 or g > maxg then return refuse("loadout number out of range: " .. tostring(g)) end
  if g > unlocked then
    return refuse("loadout " .. g .. " is locked in the game (unlocked: " .. unlocked .. ")")
  end

  -- name
  local curName = ""
  pcall(function() curName = ldClean(pr:getGroupName(g) or "", 200) end)
  local newName, nameChange = nil, false
  if o.nameGiven then
    local tn = string.gsub(tostring(o.name), "%s+$", "")
    tn = string.gsub(tn, "^%s+", "")
    if string.find(tn, "[%c|]") then return refuse("loadout name has a control character or |") end
    local U8 = ldUtf8()
    local ul, ubad = nil, false
    if type(U8) == "table" and type(U8.len) == "function" then
      local uok, ures = pcall(U8.len, tn)
      if uok then ul = ures else ubad = true end
      if not ubad and ul == nil then ubad = true end
    end
    if ubad then return refuse("loadout name is not valid text") end
    local len = ul or #tn
    if len > nameLimit then
      return refuse("loadout name is too long (" .. len .. " > " .. nameLimit .. " characters)")
    end
    if tn ~= curName then
      newName = (tn ~= "") and tn or nil
      nameChange = true
    end
  end

  -- chips: final layout of the target loadout after this order
  local final = {}
  local gslots = pr._gemSlots[g]
  for part = 1, parts do
    final[part] = {}
    local arr = type(gslots) == "table" and gslots[part] or nil
    for slot = 1, slotn do
      local v = type(arr) == "table" and ldInt(arr[slot]) or 0
      if v < 0 then v = 0 end
      final[part][slot] = v
    end
  end
  local dupKey = {}
  for i = 1, #o.chips do
    local c = o.chips[i]
    if c.part < 1 or c.part > parts then return refuse("chip part out of range: " .. c.part) end
    if c.slot < 1 or c.slot > slotn then return refuse("chip slot out of range: " .. c.slot) end
    local key = c.part .. ":" .. c.slot
    if dupKey[key] then return refuse("chip " .. key .. " is in the order twice") end
    dupKey[key] = true
    c.before = final[c.part][c.slot]
    if c.id ~= c.before then
      if c.id > 0 then
        local cfg = gemCfg[c.id]
        if type(cfg) ~= "table" then return refuse("chip #" .. c.id .. " is not in the live chip config") end
        if ldInt(cfg._part) ~= c.part then
          return refuse("chip #" .. c.id .. " is a part " .. tostring(cfg._part) .. " chip, not part " .. c.part)
        end
      end
      final[c.part][c.slot] = c.id
      c.change = true
    end
  end
  local used = {}
  for part = 1, parts do for slot = 1, slotn do
    local id = final[part][slot]
    if id > 0 then used[id] = (used[id] or 0) + 1 end
  end end
  local checkIds = {}
  for i = 1, #o.chips do
    local c = o.chips[i]
    if c.change and c.id > 0 then checkIds[c.id] = true end
  end
  for id in pairs(checkIds) do
    local owned = math.floor(tonumber(pr._gems[id]) or 0)
    if owned < used[id] then
      return refuse("not enough copies of chip #" .. id .. ": own " .. owned .. ", loadout would use " .. used[id])
    end
  end

  -- skills: final slot layout (a slot holds a list of ids in the game; this tab sets one
  -- skill per slot and replaces the whole list of the slot)
  local psMaps = type(ps._equippedTypeSkinSkillMaps) == "table" and ps._equippedTypeSkinSkillMaps or nil
  local finalSkill = {}
  local availCache = {}
  local function availSet(tkey)
    if availCache[tkey] then return availCache[tkey] end
    local set = {}
    pcall(function()
      local list = ps:getAvailableSkills(ldTypeVal(st, tkey))
      if type(list) == "table" then
        for i = 1, #list do
          local v = ldInt(list[i])
          if v and v > 0 then set[v] = true end
        end
      end
    end)
    availCache[tkey] = set
    return set
  end
  for _, tkey in ipairs(LD_TYPE_KEYS) do
    finalSkill[tkey] = {}
    local slots = nil
    if psMaps then
      local maps = psMaps[ldTypeVal(st, tkey)]
      slots = type(maps) == "table" and maps[g] or nil
    end
    if type(slots) ~= "table" then
      pcall(function()
        local r = ps:getEquippedSkinSkills(ldTypeVal(st, tkey), g)
        if type(r) == "table" then slots = r end
      end)
    end
    for slot = 1, skillmax do
      local arr = type(slots) == "table" and slots[slot] or nil
      local ids = {}
      if type(arr) == "table" then
        for k = 1, #arr do
          local v = ldInt(arr[k])
          if v and v > 0 then ids[#ids + 1] = v end
        end
      end
      finalSkill[tkey][slot] = ids
    end
  end
  local dupSkill = {}
  for i = 1, #o.skills do
    local c = o.skills[i]
    local known = false
    for _, tkey in ipairs(LD_TYPE_KEYS) do if tkey == c.t then known = true end end
    if not known then return refuse("unknown skill type: " .. tostring(c.t)) end
    if c.slot < 1 or c.slot > skillmax then return refuse("skill slot out of range: " .. c.slot) end
    local key = c.t .. ":" .. c.slot
    if dupSkill[key] then return refuse("skill " .. key .. " is in the order twice") end
    dupSkill[key] = true
    c.before = finalSkill[c.t][c.slot][1] or 0
    if c.id ~= c.before then
      if c.id > 0 then
        local cfg = nil
        pcall(function() cfg = ps:getCfg(c.id) end)
        if type(cfg) ~= "table" then return refuse("skill #" .. c.id .. " has no live skin config") end
        if not availSet(c.t)[c.id] then
          return refuse("skill #" .. c.id .. " is not an owned " .. c.t .. " skill")
        end
      end
      finalSkill[c.t][c.slot] = (c.id > 0) and { c.id } or {}
      c.change = true
    end
  end
  for i = 1, #o.skills do
    local c = o.skills[i]
    if c.change and c.id > 0 then
      for sl = 1, skillmax do
        if sl ~= c.slot and ldContains(finalSkill[c.t][sl], c.id) then
          return refuse("skill #" .. c.id .. " is already in " .. c.t .. " slot " .. sl .. " of this loadout")
        end
      end
    end
  end

  -- rangers
  local rd = P._playerRanger
  local haveRD = type(rd) == "table" and type(rd._docks) == "table"
  local docksN = 2
  if haveRD then pcall(function() docksN = ldInt(rd:getDockNum()) or 2 end) end
  local finalDock = {}
  local dg = haveRD and rd._docks[g] or nil
  for d = 1, docksN do
    local v = type(dg) == "table" and ldInt(dg[d]) or 0
    if v < 0 then v = 0 end
    finalDock[d] = v
  end
  local dupDock = {}
  for i = 1, #o.rangers do
    local c = o.rangers[i]
    if c.dock < 1 or c.dock > docksN then return refuse("ranger dock out of range: " .. c.dock) end
    if dupDock[c.dock] then return refuse("ranger dock " .. c.dock .. " is in the order twice") end
    dupDock[c.dock] = true
    if not haveRD then return refuse("ranger tables not found (P._playerRanger._docks)") end
    c.before = finalDock[c.dock]
    if c.id ~= c.before then
      if c.id > 0 and (type(rd._rangers) ~= "table" or rd._rangers[c.id] == nil) then
        return refuse("ranger #" .. c.id .. " is not owned")
      end
      finalDock[c.dock] = c.id
      c.change = true
    end
  end
  for i = 1, #o.rangers do
    local c = o.rangers[i]
    if c.change and c.id > 0 then
      for d = 1, docksN do
        if d ~= c.dock and finalDock[d] == c.id then
          return refuse("ranger #" .. c.id .. " is already in dock " .. d .. " of this loadout")
        end
      end
    end
  end

  local todo = 0
  for i = 1, #o.chips do if o.chips[i].change then todo = todo + 1 end end
  for i = 1, #o.skills do if o.skills[i].change then todo = todo + 1 end end
  for i = 1, #o.rangers do if o.rangers[i].change then todo = todo + 1 end end
  if not nameChange and todo == 0 then
    return refuse("no changes to apply (the loadout already matches the order)")
  end

  -- switch to the loadout like the Loadout tab click (PlayerRole + PlayerSkin)
  local cur = ldCurGroup(pr)
  local switched, skillSwitched = false, false
  local oldSkill = {}
  local haveOld = false
  if type(ps.getSkinSkillGroup) == "function" then
    pcall(function()
      for _, tkey in ipairs(LD_TYPE_KEYS) do oldSkill[tkey] = ps:getSkinSkillGroup(ldTypeVal(st, tkey)) end
      haveOld = true
    end)
  end
  local needSkill = true
  if haveOld and oldSkill.role == g and oldSkill.core == g and oldSkill.dome == g then needSkill = false end
  local function revert()
    if switched then pcall(function() pr:setGemGroup(cur) end) end
    if skillSwitched then
      if haveOld and type(ps.setSkinSkillGroup) == "function" then
        for _, tkey in ipairs(LD_TYPE_KEYS) do
          local v = oldSkill[tkey]
          if v ~= nil then pcall(function() ps:setSkinSkillGroup(ldTypeVal(st, tkey), v) end) end
        end
      else
        pcall(function() ps:setSkillsGroup(cur) end)
      end
    end
  end
  if cur ~= g then
    local sok, serr = pcall(function() pr:setGemGroup(g) end)
    if not sok then return refuse("setGemGroup: " .. ldClean(serr, 90)) end
    switched = true
  end
  if needSkill then
    local sok2, serr2 = pcall(function() ps:setSkillsGroup(g) end)
    if not sok2 then
      revert()
      return refuse("setSkillsGroup: " .. ldClean(serr2, 90))
    end
    skillSwitched = true
  end

  -- slot validity is checked after the switch so it is the game's own check
  for i = 1, #o.chips do
    local c = o.chips[i]
    if c.change then
      local vok, valid = pcall(function() return pr:isGemSlotValid(c.part, c.slot) end)
      if not vok or not valid then
        revert()
        return refuse("chip slot " .. c.part .. ":" .. c.slot
          .. " is locked in this loadout (unlock it in the game first)")
      end
    end
  end

  -- apply: chips through PlayerRole:equipGem / unequipGem, with readback
  local anyChanged = false
  for i = 1, #o.chips do
    local c = o.chips[i]
    if c.change then
      local okv, err, after = true, nil, nil
      local aok, aerr = pcall(function()
        if c.id == 0 then pr:unequipGem(c.part, c.slot) else pr:equipGem(c.id, c.slot) end
      end)
      if not aok then
        okv, err = false, "game call: " .. ldClean(aerr, 90)
      else
        anyChanged = true
        pcall(function() after = ldInt(pr:getEquippedGems(c.part)[c.slot]) or 0 end)
        if after ~= c.id then okv, err = false, "readback " .. tostring(after) .. " ~= " .. tostring(c.id) end
      end
      c.ok, c.err, c.after = okv, err, after
    end
  end

  -- apply: skills (this tab sets one skill per slot: each old id leaves with the game's
  -- removeSkinSkill, then the skill goes in with tryEquipSkinSkill, which also emits
  -- skin.skill.dirty; direct table edit only when those methods are missing)
  for i = 1, #o.skills do
    local c = o.skills[i]
    if c.change then
      local stype = ldTypeVal(st, c.t)
      local okv, err, after = true, nil, nil
      local aok, aerr = pcall(function()
        local slots = ps:getEquippedSkinSkills(stype, g)
        local arr = slots[c.slot]
        local old = {}
        if type(arr) == "table" then for k = 1, #arr do old[#old + 1] = arr[k] end end
        if type(ps.removeSkinSkill) == "function" and type(ps.tryEquipSkinSkill) == "function" then
          for k = 1, #old do ps:removeSkinSkill(stype, c.slot, old[k]) end
          if c.id > 0 then
            local added = ps:tryEquipSkinSkill(stype, c.slot, c.id)
            if added == false then error("tryEquipSkinSkill refused #" .. tostring(c.id), 0) end
          end
        else
          if type(arr) ~= "table" then arr = {} slots[c.slot] = arr end
          for k = #arr, 1, -1 do arr[k] = nil end
          if c.id > 0 then arr[1] = c.id end
          ldEmit("skin.skill.dirty", stype)
        end
      end)
      if not aok then
        okv, err = false, "skill edit: " .. ldClean(aerr, 90)
      else
        anyChanged = true
        local cnt = 0
        pcall(function()
          local slots = ps:getEquippedSkinSkills(stype, g)
          local arr = slots[c.slot]
          if type(arr) == "table" then after = ldInt(arr[1]) or 0 cnt = #arr end
        end)
        after = after or 0
        if after ~= c.id or cnt ~= ((c.id > 0) and 1 or 0) then
          okv, err = false, "readback " .. tostring(after) .. " (" .. tostring(cnt) .. " ids) ~= " .. tostring(c.id)
        end
      end
      c.ok, c.err, c.after = okv, err, after
    end
  end

  -- apply: rangers (the loadout dock table) + ranger.deploy
  for i = 1, #o.rangers do
    local c = o.rangers[i]
    if c.change then
      local okv, err, after = true, nil, nil
      local aok, aerr = pcall(function()
        local dk = rd._docks[g]
        if type(dk) ~= "table" then dk = {} rd._docks[g] = dk end
        dk[c.dock] = (c.id > 0) and c.id or nil
        ldEmit("ranger.deploy", c.id > 0 and c.id or c.before)
      end)
      if not aok then
        okv, err = false, "ranger edit: " .. ldClean(aerr, 90)
      else
        anyChanged = true
        pcall(function()
          local dk = rd._docks[g]
          after = (type(dk) == "table" and ldInt(dk[c.dock])) or 0
        end)
        after = after or 0
        if after ~= c.id then okv, err = false, "readback " .. tostring(after) .. " ~= " .. tostring(c.id) end
      end
      c.ok, c.err, c.after = okv, err, after
    end
  end

  -- apply: name
  if nameChange then
    local nok, nerr = true, nil
    local aok, aerr = pcall(function() pr:setGroupName(g, newName) end)
    if not aok then
      nok, nerr = false, "setGroupName: " .. ldClean(aerr, 90)
    else
      anyChanged = true
      local back = ""
      pcall(function() back = ldClean(pr:getGroupName(g) or "", 200) end)
      if back ~= (newName or "") then nok, nerr = false, "name readback '" .. back .. "'" end
    end
    o.nameOk, o.nameErr = nok, nerr
  end

  -- one save for the whole order (true = remote save, then local save)
  local save, saveErr = "-", nil
  if anyChanged then
    local sok3, serr3 = pcall(function() P:saveGameData(true) end)
    if sok3 then
      save = "ok"
    else
      save = "err"
      saveErr = "saveGameData: " .. ldClean(serr3, 100)
      for i = 1, #o.chips do
        local c = o.chips[i]
        if c.change then c.ok, c.err, c.saveErr = false, saveErr, true end
      end
      for i = 1, #o.skills do
        local c = o.skills[i]
        if c.change then c.ok, c.err, c.saveErr = false, saveErr, true end
      end
      for i = 1, #o.rangers do
        local c = o.rangers[i]
        if c.change then c.ok, c.err, c.saveErr = false, saveErr, true end
      end
      if nameChange then o.nameOk, o.nameErr, o.nameSaveErr = false, saveErr, true end
    end
  end

  local firstErr = saveErr
  for i = 1, #o.chips do local c = o.chips[i]; if c.change and not c.ok and not firstErr then firstErr = c.err end end
  for i = 1, #o.skills do local c = o.skills[i]; if c.change and not c.ok and not firstErr then firstErr = c.err end end
  for i = 1, #o.rangers do local c = o.rangers[i]; if c.change and not c.ok and not firstErr then firstErr = c.err end end
  if nameChange and not o.nameOk and not firstErr then firstErr = o.nameErr end
  local cleared = ldClearCfg(firstErr and ("failed: " .. string.sub(ldClean(firstErr, 50), 1, 50)) or "done")
  for i = 1, #o.chips do
    local c = o.chips[i]
    ldSetLine(where, o.token, g, "chip", c.part .. ":" .. c.slot, c.before, (c.after or c.id),
      (c.change and (c.ok or c.saveErr) and save) or "-", cleared, (c.change and c.ok) and 1 or (c.change and 0 or 1), c.err)
  end
  for i = 1, #o.skills do
    local c = o.skills[i]
    ldSetLine(where, o.token, g, "skill", c.t .. ":" .. c.slot, c.before, (c.after or c.id),
      (c.change and (c.ok or c.saveErr) and save) or "-", cleared, (c.change and c.ok) and 1 or (c.change and 0 or 1), c.err)
  end
  for i = 1, #o.rangers do
    local c = o.rangers[i]
    ldSetLine(where, o.token, g, "ranger", "dock " .. c.dock, c.before, (c.after or c.id),
      (c.change and (c.ok or c.saveErr) and save) or "-", cleared, (c.change and c.ok) and 1 or (c.change and 0 or 1), c.err)
  end
  if nameChange then
    ldSetLine(where, o.token, g, "name", "name", curName, newName or "",
      ((o.nameOk or o.nameSaveErr) and save) or "-", cleared, o.nameOk and 1 or 0, o.nameErr)
  end
  if firstErr then return false, firstErr, "fail", cleared end
  return true, nil, "ok", cleared
end

local function ldOrderKey(o)
  return tostring(o.g) .. "|" .. tostring(o.token) .. "|" .. #o.chips .. "|" .. #o.skills
    .. "|" .. #o.rangers .. "|" .. (o.nameGiven and tostring(o.name) or "-") .. "|" .. tostring(o.bad or "")
end

return function(where)
  if rvActive() ~= MY_GEN then return end
  if LD.busy then return end
  LD.busy = true
  local pok, perr = pcall(function()
    ldCheckReq(where)
    local text = readfile(LD_CFG_FILE)
    local src = "missing"
    local o = nil
    if type(text) == "string" then src = "file" o = ldParseCfg(text) end
    if not LD.ready then
      LD.ready = true
      ldReadyLine(where, src, o)
    end
    if src ~= "file" or not o then
      LD.last, LD.waited = nil, nil
      return
    end
    -- cleared cfg (ops=0, no g=): nothing to do
    if not o.bad and not o.g and o.n == 0 then
      LD.last, LD.waited = nil, nil
      return
    end
    local key = ldOrderKey(o)
    if LD.last == key then return end
    local aok, okv, err, stt, cleared = pcall(ldOrder, o, where)
    if not aok then
      err = string.gsub(tostring(okv), "[\r\n]", " ")
      stt = "fail"
      okv = false
      cleared = 0
      pcall(function()
        cleared = ldClearCfg("order error")
        ldRefuseLines(o, where, "order error: " .. string.sub(ldClean(err, 110), 1, 110), cleared)
      end)
    end
    if stt == "defer" then
      if LD.waited ~= key then
        LD.waited = key
        ldLogLine("LD WAIT | t=" .. logClock() .. " | where=" .. ldClean(where, 40)
          .. " | token=" .. tostring(o.token ~= "" and o.token or "-")
          .. " | reason=" .. tostring(err))
      end
      return
    end
    LD.waited = nil
    if cleared == 1 then LD.last = nil else LD.last = key end
    if not okv then log("ld err " .. tostring(err)) end
  end)
  LD.busy = false
  if not pok then log("ld run err " .. tostring(perr)) end
end
end)()

-- All orders run from the same hook call: chips first, resources, then loadouts.
return function(where)
  if rvActive() ~= MY_GEN then return end
  cgRun(where)
  rgRun(where)
  ldRun(where)
end
end)()

-- ============ INIT ============
local function hookUI()
  if rvActive() ~= MY_GEN then return end
  pcall(hookAdSkip)
  pcall(hookFastForward)
  pcall(forceAdReady)
  pcall(wrapSaveWriter)
  pcall(hookCardFilter)
  local U = g("UIManager")
  if type(U) ~= "table" or U.__rv5 == MY_GEN then return end
  local OP = U.openPanel
  if type(OP) ~= "function" then return end
  U.__rv5 = MY_GEN
  local function opWrap(name, ...)
    if rvActive() ~= MY_GEN then return OP(name, ...) end
    pcall(hrCheck)
    pcall(cgCheck, "panel")
    if rvActive() ~= MY_GEN then
      local U2 = g("UIManager")
      local cur = type(U2) == "table" and U2.openPanel or nil
      if type(cur) == "function" and cur ~= opWrap then return cur(name, ...) end
    end
    pcall(hookAdSkip)
    pcall(forceAdReady)
    pcall(hookCardFilter)
    -- V6.24: battle fast-forward paywall -> skip the SVIP shop, toggle the game's own speed
    local ffOk, ffHit = pcall(ffIntercept, name, ...)
    if ffOk and ffHit then return nil end
    if not ffOk then
      local fe = tostring(ffHit):gsub("[\r\n]", " ")
      ffLogLine("FF ERR | t=" .. logClock() .. " | where=intercept | err=" .. string.sub(fe, 1, 160))
    end
    local ok, p = pcall(OP, name, ...)
    if ok then pcall(forceAdReady) end
    if not ok then error(p, 0) end
    -- V6.24: remember the live BattlePanel (it carries updateFaster for the fast-forward arrow)
    if type(p) == "table" and p.updateFaster ~= nil and p._btnFaster ~= nil then
      if FF_BATTLE_PANEL ~= p then
        FF_BATTLE_PANEL = p
        pcall(ffBattleReady, p)
      end
    end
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
  U.openPanel = opWrap
  log("openPanel wrapped V6.32")
end

hookUI()
pcall(function()
  local RL = g("requireLua")
  if type(RL) ~= "function" then return end
  local function rlWrap(name, ...)
    if rvActive() ~= MY_GEN then return RL(name, ...) end
    pcall(hrCheck)
    if rvActive() ~= MY_GEN then
      local cur
      pcall(function() cur = _G.requireLua end)
      if type(cur) == "function" and cur ~= rlWrap then return cur(name, ...) end
    end
    local m = RL(name, ...)
    pcall(hookAdSkip)
    pcall(forceAdReady)
    pcall(hookUI)
    pcall(cfModuleLoaded, name, m)
    pcall(lever_keep)
    pcall(wrapSaveWriter)
    pcall(encodeNext)
    return m
  end
  _G.requireLua = rlWrap
end)

pcall(lever_keep)
pcall(wrapSaveWriter)
pcall(encodeNext)
pcall(hookAdSkip)
pcall(forceAdReady)
pcall(hookCardFilter)
pcall(boardAttempt, "boot")
pcall(function()
  if MY_GEN > 1 then
    mon("EV=HOT | v=6.28 | gen=" .. tostring(MY_GEN) .. " | src="
      .. tostring(#(readfile("src.lua") or "")) .. " | t=" .. monClock())
  else
    mon("EV=BOOT | v=6.28 | src=" .. tostring(#(readfile("src.lua") or "")) .. " | t=" .. monClock())
  end
end)
log("hook ready V6.32 src=" .. #(readfile("src.lua") or "?") .. " gen=" .. tostring(MY_GEN))
log("hr armed V6.32 gen=" .. tostring(MY_GEN))
