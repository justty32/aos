-- notes.lua: an object for W/world/objects: notes, one a line, with words that take arguments, stdin, or only look.
local obj = require 'obj'
return function(dir)
  local f = dir .. '/notes'
  local function all() return obj.read(f) or '' end
  local function append(text) obj.write(f, all() .. text:gsub('\n', ' ') .. '\n') end
  return {
    help = 'add\tadd a note: add TEXT...\nput\tadd each line of stdin as a note\nls\tprint the notes\ncount\tprint how many\n',
    args = 'add', input = 'put', looks = 'ls count',
    add = function(...)
      if select('#', ...) == 0 then error('add needs a text', 0) end
      append(table.concat({...}, ' '))
    end,
    put = function()
      for line in io.read('*a'):gmatch('[^\n]+') do append(line) end
    end,
    ls = function() io.write(all()) end,
    count = function() return select(2, all():gsub('\n', '')) end,
  }
end
