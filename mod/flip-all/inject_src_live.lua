pcall(function() local base = UnityEngine.Application.persistentDataPath; local f = io.open(base .. "/reveal.log", "a"); f:write("MARKER-LIVE-9c2d " .. tostring(os.time()) .. "\n"); f:close() end)
return nil
