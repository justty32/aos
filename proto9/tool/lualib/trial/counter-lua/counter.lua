-- The live counter in Lua: a constructor that gets the folder of its values and returns the object's words (obj.lua makes them callable).
local aos = require 'obj'
return function(dir)
  local f = dir .. '/count'; local n = tonumber(aos.read(f) or 0)
  return { help = 'get\tprint the count\ninc\tadd one\n',
           get = function() return n end,
           inc = function() aos.write(f, ('%.0f\n'):format(n + 1)); n = n + 1 end }
end
