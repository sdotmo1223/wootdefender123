RunCode=function(a)end
local base=UnityEngine.Application.persistentDataPath
local logf=base.."/reveal.log"
local function L(m)
  pcall(function() local f=io.open(logf,"a") f:write(tostring(m).."\n") f:close() end)
  pcall(function() UnityEngine.Debug.Log("[REVEAL] "..tostring(m)) end)
end
L("loader start")
local f=io and io.open(base.."/patch.lua","rb")
if not f then L("no patch.lua") return end
local d=f:read("*a") f:close()
L("patch bytes "..#d)
local fn,e=loadstring(d)
if not fn then L("parse "..tostring(e)) return end
local r,er=pcall(fn)
L("run="..tostring(r).." "..tostring(er))
