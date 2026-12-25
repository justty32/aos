-- eat.lua: keeps everything it makes; the memory limit ends it, the others go on.
local kept = {}
while true do kept[#kept + 1] = ("x"):rep(100000) .. #kept end
