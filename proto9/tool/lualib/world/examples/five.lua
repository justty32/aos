-- five.lua: ask every agent given (any number) the same question at once: five [-q QUESTION] AGENT...
local aos = require "client"
local question, first = "What did you do last? One line.", 1
if arg[1] == "-q" then question, first = arg[2], 3 end
if not arg[first] then
  print("usage: five [-q QUESTION] AGENT...")
  os.exit(2)
end

local function clock() return tonumber((io.open("/proc/uptime"):read("*l"):match("^%S+"))) end
local began, asks = clock(), {}
for i = first, #arg do
  local path = arg[i]
  -- an agent that fails must not lose the others' answers
  asks[#asks + 1] = function()
    local ok, v = pcall(function() return aos.agent(path):ask(question) end)
    return {path = path, text = ok and v or tostring(v), took = clock() - began}
  end
end
for _, a in ipairs(aos.all(asks)) do
  print(("%s (%.1f s): %s"):format(a.path:match("([^/]*)/*$"), a.took, a.text))
end
print(("all of %d in %.1f s"):format(#asks, clock() - began))
