-- events.lua: read an event file (JSONL: one Claude Code hook input per line) and the few helpers anchors share.
-- load(path) -> list of {n = line number, ev = table} | nil, "events FILE line N: what"
--   Blank lines are skipped but still counted, so n is always the line number in the file.
--   Every event must be a JSON object with string hook_event_name and session_id; PreToolUse/PostToolUse also need
--   string tool_name and object tool_input. Other fields are passed through untouched.
local json = require("json")
local M = {}

local function check(ev)
  if type(ev) ~= "table" or ev[1] ~= nil then return "not a JSON object" end
  if type(ev.hook_event_name) ~= "string" then return "hook_event_name missing or not a string" end
  if type(ev.session_id) ~= "string" or ev.session_id == "" then return "session_id missing or empty" end
  if ev.hook_event_name == "PreToolUse" or ev.hook_event_name == "PostToolUse" then
    if type(ev.tool_name) ~= "string" then return "tool_name missing or not a string" end
    if type(ev.tool_input) ~= "table" then return "tool_input missing or not an object" end
  end
  if ev.cwd ~= nil and type(ev.cwd) ~= "string" then return "cwd is not a string" end
end

function M.load(path)
  local f, err = io.open(path, "r")
  if not f then return nil, "events: cannot open " .. tostring(err) end
  local list, n = {}, 0
  for line in f:lines() do
    n = n + 1
    if line:match("%S") then
      local ev, e = json.decode(line)
      if not ev then f:close(); return nil, "events " .. path .. " line " .. n .. ": " .. e end
      local bad = check(ev)
      if bad then f:close(); return nil, "events " .. path .. " line " .. n .. ": " .. bad end
      list[#list + 1] = { n = n, ev = ev }
    end
  end
  f:close()
  return list
end

-- the Bash command of a tool event, or nil
function M.bash(ev)
  if ev.tool_name == "Bash" and type(ev.tool_input) == "table" and type(ev.tool_input.command) == "string" then
    return ev.tool_input.command
  end
end

-- true when the event comes from a subagent (Task tool). Field agent_id: see README "事件格式" (not sure it is in
-- every Claude Code version; a recorder that does not get it must add it).
function M.subagent(ev)
  return type(ev.agent_id) == "string" and ev.agent_id ~= ""
end

-- path helpers: join a path onto a directory and fold . and .. (no file system access)
function M.norm(p)
  local abs = p:sub(1, 1) == "/"
  local out = {}
  for part in p:gmatch("[^/]+") do
    if part == ".." then
      if #out > 0 and out[#out] ~= ".." and out[#out] ~= "~" then out[#out] = nil elseif not abs then out[#out + 1] = ".." end
    elseif part ~= "." then out[#out + 1] = part end
  end
  local s = table.concat(out, "/")
  if abs then return "/" .. s end
  return s
end

function M.join(dir, p)
  if p:sub(1, 1) == "/" or p:sub(1, 1) == "~" or not dir or dir == "" then return M.norm(p) end
  return M.norm(dir .. "/" .. p)
end

function M.copy(v)
  if type(v) ~= "table" then return v end
  if v == json.null then return v end
  local t = {}
  for k, x in pairs(v) do t[k] = M.copy(x) end
  return t
end

return M
