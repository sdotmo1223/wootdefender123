-- Codec probe + marker craft. Guest bench ONLY (flip-all clone, loader runs this).
-- 1) once uid + lc exist: decode test_in.bin (copy of the live save) through the
--    game's own lc.decodeString; dump each C# stage to st*.bin for host study.
-- 2) round-trip check with lc.encodeString (the game's own codec = zero risk).
-- 3) craft <uid>.bin = marker statement + original decoded source (marker runs
--    before the original return; the save table still returns).
-- 4) swallow the save writers so the crafted file survives until the next boot.
local base = UnityEngine.Application.persistentDataPath
local TOKEN = "MARKER-EXEC-a7f3"

local function log(m)
  pcall(function()
    local f = io.open(base .. "/reveal.log", "a")
    f:write(os.date("!%H:%M:%S ") .. tostring(m) .. "\n")
    f:close()
  end)
  pcall(function() UnityEngine.Debug.Log("[REVEAL] " .. tostring(m)) end)
end

local function writef(name, data)
  local ok, err = pcall(function()
    local f = io.open(base .. "/" .. name, "wb")
    f:write(data)
    f:close()
  end)
  if not ok then log("write " .. name .. " FAILED " .. tostring(err)) end
end

log("codec probe loaded base=" .. tostring(base))

local done = false

local function probe()
  if done then return end
  local C = rawget(_G, "C")
  local uid = C and C._firebaseId
  if type(uid) ~= "string" or #uid < 10 then return end
  local lc = rawget(_G, "lc")
  if type(lc) ~= "table" or type(lc.decodeString) ~= "function" then return end
  local f = io.open(base .. "/test_in.bin", "rb")
  if not f then return end
  local raw = f:read("*a")
  f:close()
  if type(raw) ~= "string" or #raw == 0 then log("test_in empty") return end
  done = true
  log("uid=" .. uid .. " raw=" .. #raw)

  -- stage contract (host reimplementation study)
  pcall(function()
    local a = EncryptHelper.AESDecrypt(raw, nil)
    log("st AESDecrypt type=" .. type(a) .. " len=" .. #tostring(a))
    writef("st1_aes.bin", tostring(a))
    local b = EncryptHelper.RawBase64Decode(a)
    log("st RawBase64Decode type=" .. type(b) .. " len=" .. #tostring(b))
    writef("st2_b64.bin", tostring(b))
    local c = LuaHelper.ToLuaByteBuffer(b)
    log("st ToLuaByteBuffer type=" .. type(c) .. " len=" .. #tostring(c))
    writef("st3_bb.bin", tostring(c))
    local d = string.decrypt(c, nil)
    log("st string.decrypt type=" .. type(d) .. " len=" .. #tostring(d))
    writef("st4_dec.bin", tostring(d))
    local e = FileUtils.deflateDeCompressByte(d, 0, string.len(d))
    log("st deflate type=" .. type(e) .. " len=" .. #tostring(e))
    writef("st5_defl.bin", tostring(e))
    local g = LuaHelper.ToLuaByteBuffer(e)
    log("st final bb type=" .. type(g) .. " len=" .. #tostring(g))
    writef("st6_final.bin", tostring(g))
  end)

  -- the real contract: decode + round-trip via the game's own codec
  local ok, dec = pcall(lc.decodeString, raw)
  if not ok then
    log("decode ERROR " .. tostring(dec))
    dec = nil
  end
  if dec and type(dec) == "string" then
    log("decoded len=" .. #dec)
    writef("decoded.lua", dec)
    local ok2, enc = pcall(lc.encodeString, dec)
    if ok2 then
      log("roundtrip exact=" .. tostring(enc == raw) .. " enc_len=" .. #tostring(enc))
      if enc ~= raw then writef("reenc.bin", enc) end
    else
      log("encode ERROR " .. tostring(enc))
    end

    -- craft marker-carrying save for the NEXT boot's initSourceData
    local inj = "pcall(function() local f=io.open('" .. base ..
      "/reveal.log','a') f:write('" .. TOKEN .. " ' .. tostring(os.time()) .. " ..
      "'\\n') f:close() end)\n" .. dec
    local ok3, bin = pcall(lc.encodeString, inj)
    if ok3 and type(bin) == "string" and #bin > 0 then
      writef("craft.bin", bin)
      log("crafted craft.bin len=" .. #bin)
    else
      log("craft encode ERROR " .. tostring(bin))
    end
  end

  -- (save-writer wrap lives at load time, see requireLua wrapper below)
end

-- triggers: every module load (also the save-writer wrap), every panel open, interval
local R = _G.requireLua
if type(R) == "function" then
  _G.requireLua = function(name, ...)
    local m = R(name, ...)
    pcall(function()
      if type(m) == "table" and type(m.saveGameDataToLocal) == "function" then
        m.saveGameDataToLocal = function(...) log("saveToLocal swallowed @require") end
        m.saveGameDataToRemote = function(...) log("saveToRemote swallowed @require") end
        log("save writer wrapped at " .. tostring(name))
      end
    end)
    pcall(probe)
    return m
  end
end
pcall(function()
  -- also wrap the class table if it's already required (reachable global)
  local M = rawget(_G, "ClientExtSaveData")
  if type(M) == "table" and type(M.saveGameDataToLocal) == "function" then
    M.saveGameDataToLocal = function(...) log("saveToLocal swallowed (direct)") end
    M.saveGameDataToRemote = function(...) log("saveToRemote swallowed (direct)") end
    log("save writer wrapped direct")
  end
end)
local U = _G.UIManager
if type(U) == "table" and type(U.openPanel) == "function" then
  local OP = U.openPanel
  U.openPanel = function(...)
    pcall(probe)
    return OP(...)
  end
end
pcall(function() lc.setInterval(probe, 1000) end)
pcall(probe)
log("probe armed")
