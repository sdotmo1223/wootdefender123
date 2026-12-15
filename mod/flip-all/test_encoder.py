import os

import lupa.luajit21 as ljit

D = os.path.dirname(os.path.abspath(__file__))
patch = open(os.path.join(D, "patch_encode_only.lua"), "rb").read()
src = open(os.path.join(D, "inject_src_live.lua"), "rb").read()

R = ljit.LuaRuntime(encoding=None)
R.globals()[b"__code"] = patch
R.globals()[b"__src"] = src

# 1) inject source must compile and return nil
r = R.execute(r"""
local f, e = loadstring(__src)
if not f then print("inject PARSE FAIL", e) return end
local v = f()
print("inject runs, returns:", v)
""")

# 2) encoder patch under mocks
R.execute(r"""
local files = {}
io = {
  open = function(path, mode)
    if mode:find('w') then files[path] = "" end
    local h = {_p = path}
    h.read = function(self) return files[self._p] or "" end
    h.write = function(self, s) files[self._p] = (files[self._p] or "") .. s return true end
    h.close = function() end
    return h
  end,
}
os.date = function() return "00:00:00" end
os.time = function() return 42 end
UnityEngine = { Application = { persistentDataPath = "/base" }, Debug = { Log = print } }
lc = { encodeString = function(s) return "ENC" .. #s end }
requireLua = function(n) return {} end
UIManager = { openPanel = function() end }
files["/base/inject_src.lua"] = __src

local f, e = loadstring(__code)
if not f then print("PATCH PARSE FAIL: " .. tostring(e)) return end
local ok, err = pcall(f)
print("run:", ok, err)
pcall(requireLua, "X")
local out = files["/base/craft_live.bin"]
print("craft:", out and ("len " .. #out .. " head " .. out:sub(1, 20)) or "MISSING")
local lg = files["/base/reveal.log"]
print(lg)
""")
