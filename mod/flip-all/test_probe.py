"""Host-side smoke test of patch_codec_probe.lua with a mocked game env."""
import os
import sys

import lupa.luajit21 as ljit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATCH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patch_codec_probe.lua")
code = open(PATCH, "rb").read()

lua = ljit.LuaRuntime(encoding=None)
lua.globals()[b"__code"] = code
lua.execute(r"""
local files = {}
local logs = {}

io = {
  open = function(path, mode)
    if mode:find('w') then files[path] = "" end
    local h = {_p = path}
    h.read = function(self, fmt) return files[self._p] or "" end
    h.write = function(self, s) files[self._p] = (files[self._p] or "") .. s; return true end
    h.close = function() return true end
    return h
  end,
}

os.date = function(f) return "00:00:00" end
os.time = function() return 1234 end

C = {_firebaseId = "GuestUid1234567890"}
lc = {
  decodeString = function(s) return "local t = {}\nreturn t" end,
  encodeString = function(s) return "ENC(len=" .. tostring(#s) .. ")" end,
  setInterval = function(f, ms) _G.__interval = f return true end,
}
EncryptHelper = {
  AESDecrypt = function(a, b) return "A" end,
  RawBase64Decode = function(a) return "B" end,
}
LuaHelper = { ToLuaByteBuffer = function(a) return "C" .. tostring(a) end }
FileUtils = {
  decrypt = function(a, b) return "D" end,
  deflateDeCompressByte = function(a, b, c) return "E" end,
}
string.decrypt = function(a, b) return "F" end
requireLua = function(n)
  return {saveGameDataToLocal = function() end, saveGameDataToRemote = function() end}
end
UIManager = { openPanel = function(...) return nil end }
UnityEngine = {
  Application = { persistentDataPath = "/base" },
  Debug = { Log = function(m) logs[#logs+1] = m end },
}

_G.__files = files
files["/base/test_in.bin"] = "RAWDATA-RAWDATA-RAWDATA"

local f, e = loadstring(__code)
if not f then print("PARSE FAIL: " .. tostring(e)) return end
local ok, err = pcall(f)
print("run: " .. tostring(ok) .. " " .. tostring(err))
pcall(requireLua, "X")
pcall(UIManager.openPanel, "Panel")
if __interval then pcall(__interval) end

local out = {}
for k in pairs(__files) do out[#out+1] = k end
table.sort(out)
print("files:")
for _, k in ipairs(out) do
  local v = __files[k]
  if k == "/base/reveal.log" then
    print("  " .. k .. ":")
    for ln in v:gmatch("([^\n]*)\n") do print("    | " .. ln) end
  else
    print("  " .. k .. " len=" .. #v .. " head=" .. v:sub(1, 40))
  end
end
""")
