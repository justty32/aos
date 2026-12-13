-- view.lua: read a view file (X/eca/steps/view.jsonl, written by agent-1207's eca-steps-view: one step a line, what it
-- read / wrote / ran / asked) as run.lua reads an events file, so the anchors in anchors-view/ can be fed by it.
-- load(path) -> list of {n = line number, ev = the step} | nil, "view FILE line N: what". Each step must have string
--   session_id and tool, number n and string status; hook_event_name = "Step(<status>)" and tool_name = tool are put
--   in for run.lua's labels. Everything else (events.lua's helpers) is the same module.
local json = require("json")
local events = require("events")
local M = {}
for k, v in pairs(events) do M[k] = v end

local function check(s)
  if type(s) ~= "table" or s[1] ~= nil then return "not a JSON object" end
  if type(s.session_id) ~= "string" or s.session_id == "" then return "session_id missing or empty" end
  if type(s.tool) ~= "string" then return "tool missing or not a string" end
  if type(s.status) ~= "string" then return "status missing or not a string" end
end

function M.load(path)
  local f, err = io.open(path, "r")
  if not f then return nil, "view: cannot open " .. tostring(err) end
  local list, n = {}, 0
  for line in f:lines() do
    n = n + 1
    if line:match("%S") then
      local s, e = json.decode(line)
      if not s then f:close(); return nil, "view " .. path .. " line " .. n .. ": " .. e end
      local bad = check(s)
      if bad then f:close(); return nil, "view " .. path .. " line " .. n .. ": " .. bad end
      s.hook_event_name = "Step(" .. s.status .. ")"
      s.tool_name = s.tool
      list[#list + 1] = { n = n, ev = s }
    end
  end
  f:close()
  return list
end

-- the items of one list of a step (read, wrote, ran, asked), {} when there are none
function M.items(s, key)
  local t = s[key]
  if type(t) ~= "table" or t == json.null then return {} end
  return t
end

-- did the step's tool run to its end (a PostToolUse was seen and it was not interrupted)?
function M.ran_through(s) return s.status == "done" end

return M
