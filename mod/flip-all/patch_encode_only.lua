-- Live-craft encoder: encodeString(inject_src.lua) -> craft_live.bin, for the
-- marker-only live test. No decoding, no save content; runs the moment lc exists.
local base = UnityEngine.Application.persistentDataPath
local function log(m)
  pcall(function()
    local f = io.open(base .. "/reveal.log", "a")
    f:write(os.date("!%H:%M:%S ") .. tostring(m) .. "\n")
    f:close()
  end)
  pcall(function() UnityEngine.Debug.Log("[REVEAL] " .. tostring(m)) end)
end
log("encoder patch loaded")

local done = false
local function run()
  if done then return end
  local lc = rawget(_G, "lc")
  if type(lc) ~= "table" or type(lc.encodeString) ~= "function" then return end
  local f = io.open(base .. "/inject_src.lua", "rb")
  if not f then return end
  local src = f:read("*a")
  f:close()
  if type(src) ~= "string" or #src == 0 then log("inject empty") return end
  done = true
  local ok, bin = pcall(lc.encodeString, src)
  if ok and type(bin) == "string" and #bin > 0 then
    local w = io.open(base .. "/craft_live.bin", "wb")
    w:write(bin)
    w:close()
    log("encoded craft_live.bin len=" .. #bin .. " src=" .. #src)
  else
    log("encode FAIL " .. tostring(bin))
  end
end

local R = _G.requireLua
if type(R) == "function" then
  _G.requireLua = function(n, ...)
    local m = R(n, ...)
    pcall(run)
    return m
  end
end
pcall(function()
  local U = _G.UIManager
  if type(U) == "table" and type(U.openPanel) == "function" then
    local OP = U.openPanel
    U.openPanel = function(...) pcall(run) return OP(...) end
  end
end)
pcall(run)
log("encoder armed")
