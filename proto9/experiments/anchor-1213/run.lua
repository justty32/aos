#!/usr/bin/env lua
-- run.lua: feed one event file to every anchor in anchors/ (no order among them), one instance per anchor per session,
-- print what each one says after each event, and keep a ledger of who turned into what when. Only watches; changes
-- nothing. Checks every result against CONTRACT.md and stops on the first break.
-- usage: lua run.lua [--anchors DIR] [--only A,B] [--order A,B,C | --reverse] [--json] [--ledger FILE] EVENTS.jsonl
--   --only     run just these anchors (by name)          --order/--reverse  the order they are called in (default: by name)
--   --json     one JSON object per result instead of the table
--   --ledger   write the ledger (JSONL: only changes, and every matched/rejected) to FILE
-- stdout is the same whatever the order (results are printed sorted by anchor name); the order used goes to stderr.
-- exit: 0 nothing rejected, 1 something rejected, 2 bad usage or bad events file, 3 an anchor broke the contract.
local here = (arg[0]:match("^(.*)/[^/]*$") or ".")
package.path = here .. "/lib/?.lua;" .. package.path
local json = require("json")
local events = require("events")

local function die(code, msg) io.stderr:write("run.lua: " .. msg .. "\n"); os.exit(code) end

local opt = { anchors = here .. "/anchors" }
local i = 1
while arg[i] do
  local a = arg[i]
  if a == "--anchors" or a == "--only" or a == "--order" or a == "--ledger" then
    if not arg[i + 1] then die(2, a .. " needs a value") end
    opt[a:sub(3)] = arg[i + 1]; i = i + 2
  elseif a == "--reverse" or a == "--json" then opt[a:sub(3)] = true; i = i + 1
  elseif a:sub(1, 2) == "--" then die(2, "unknown option " .. a)
  elseif opt.file then die(2, "one events file only")
  else opt.file = a; i = i + 1 end
end
if not opt.file then die(2, "usage: lua run.lua [--anchors DIR] [--only A,B] [--order A,B,C | --reverse] [--json] [--ledger FILE] EVENTS.jsonl") end

-- load the anchors ---------------------------------------------------------------------------------------------------
local function split(s) local t = {}; for x in s:gmatch("[^,]+") do t[#t + 1] = x end; return t end
local p = io.popen("ls -1 '" .. opt.anchors:gsub("'", "'\\''") .. "' 2>/dev/null")
local names = {}
for f in p:lines() do local nm = f:match("^(.+)%.lua$"); if nm then names[#names + 1] = nm end end
p:close()
table.sort(names)
if #names == 0 then die(2, "no anchors/*.lua in " .. opt.anchors) end
if opt.only then
  local want, keep = {}, {}
  for _, x in ipairs(split(opt.only)) do want[x] = true end
  for _, x in ipairs(names) do if want[x] then keep[#keep + 1] = x; want[x] = nil end end
  for x in pairs(want) do die(2, "--only: no anchor " .. x) end
  names = keep
end

local ANCHOR = {}
for _, nm in ipairs(names) do
  local ok, A = pcall(dofile, opt.anchors .. "/" .. nm .. ".lua")
  if not ok then die(3, "anchor " .. nm .. ": cannot load: " .. tostring(A)) end
  if type(A) ~= "table" then die(3, "anchor " .. nm .. ": the file must return a table") end
  if A.name ~= nm then die(3, "anchor " .. nm .. ": name is " .. tostring(A.name) .. ", must be the file name " .. nm) end
  for _, f in ipairs({ "new", "step", "finish" }) do
    if type(A[f]) ~= "function" then die(3, "anchor " .. nm .. ": " .. f .. " must be a function") end
  end
  local LAYERS = { veto = 1, exact = 1, scored = 1, fallback = 1, observe = 1 }
  if not LAYERS[A.layer] then die(3, "anchor " .. nm .. ": layer must be veto|exact|scored|fallback|observe, is " .. tostring(A.layer)) end
  if type(A.about) ~= "string" then die(3, "anchor " .. nm .. ": about must be a one-line string") end
  ANCHOR[nm] = A
end

local order = {}
for k, x in ipairs(names) do order[k] = x end
if opt.reverse then for k = 1, #names do order[k] = names[#names + 1 - k] end end
if opt.order then
  order = split(opt.order)
  local seen = {}
  for _, x in ipairs(order) do
    if not ANCHOR[x] then die(2, "--order: no anchor " .. x) end
    if seen[x] then die(2, "--order: " .. x .. " twice") end
    seen[x] = true
  end
  if #order ~= #names then die(2, "--order must name every anchor that runs: " .. table.concat(names, ",")) end
end
io.stderr:write("# order: " .. table.concat(order, " ") .. "\n")

-- contract checks -----------------------------------------------------------------------------------------------------
local STATUS = { idle = 1, matching = 1, matched = 1, rejected = 1 }
local function check(nm, n, r, final)
  local where = "anchor " .. nm .. " at " .. (final and "end" or ("event " .. n)) .. ": "
  if type(r) ~= "table" then die(3, where .. "returned " .. type(r) .. ", not a result table") end
  if not STATUS[r.status] then die(3, where .. "status " .. tostring(r.status) .. " is not idle|matching|matched|rejected") end
  if final and r.status ~= "matched" and r.status ~= "rejected" then die(3, where .. "finish must say matched or rejected, said " .. r.status) end
  if r.status == "matched" and type(r.payload) ~= "table" then die(3, where .. "matched needs a payload table") end
  if r.status == "rejected" then
    local why = r.reason
    if type(why) ~= "table" or type(why.why) ~= "string" or type(why.event) ~= "number" then
      die(3, where .. "rejected needs reason = {event = number, why = string, ...}")
    end
    if not final and why.event ~= n then die(3, where .. "a rejection while stepping must point at this event (" .. n .. "), points at " .. why.event) end
    if why.field ~= nil and (type(why.offset) ~= "number" or type(why.word) ~= "string") then
      die(3, where .. "a reason with field also needs offset (number) and word (string)")
    end
  end
  if (r.status ~= "matched" and r.payload ~= nil) or (r.status ~= "rejected" and r.reason ~= nil) then
    die(3, where .. "payload goes only with matched, reason only with rejected")
  end
end

-- run ----------------------------------------------------------------------------------------------------------------
local list, err = events.load(opt.file)
if not list then die(2, err) end

local inst, sessions = {}, {}      -- inst[session][name] = {st, seg, last}
local ledger, any_rejected = {}, false

local function record(nm, sess, n, ev, r)
  local x = inst[sess][nm]
  local A = ANCHOR[nm]
  local out = { anchor = nm, session = sess, event = n, status = r.status, segment = x.seg, layer = A.layer,
    payload = r.payload, reason = r.reason }
  local ts = ev and ev.ts
  if r.status == "rejected" then         -- what a guide would be asked to do, with the target filled in from the event
    any_rejected = true
    if A.wants then
      out.wants = { ctl = A.wants.ctl, target_field = A.wants.target, target = ev and ev[A.wants.target] or "end" }
    end
  end
  if r.status ~= x.last or r.status == "matched" or r.status == "rejected" then
    ledger[#ledger + 1] = { event = n, ts = ts, session = sess, anchor = nm, from = x.last, to = r.status,
      segment = x.seg, layer = A.layer, payload = r.payload, reason = r.reason, wants = out.wants }
  end
  x.last = r.status
  if r.status == "matched" or r.status == "rejected" then x.seg = x.seg + 1 end
  return out
end

local function show(rows, head)
  table.sort(rows, function(a, b) return a.anchor < b.anchor end)
  if opt.json then
    for _, o in ipairs(rows) do io.write(json.encode(o), "\n") end
    return
  end
  io.write(head, "\n")
  for _, o in ipairs(rows) do
    local line = string.format("   %-20s %-9s seg %d", o.anchor, o.status, o.segment)
    if o.reason then
      local r = o.reason
      line = line .. "  at event " .. r.event .. (r.field and (" " .. r.field .. " offset " .. r.offset .. " word " .. json.encode(r.word)) or "")
        .. ": " .. r.why
    elseif o.payload then line = line .. "  " .. json.encode(o.payload) end
    io.write(line, "\n")
  end
end

local function label(ev)
  local s = ev.hook_event_name .. (ev.tool_name and (" " .. ev.tool_name) or "")
  if ev.agent_id then s = s .. " [agent " .. tostring(ev.agent_id) .. "]" end
  local c = events.bash(ev) or (type(ev.tool_input) == "table" and ev.tool_input.file_path)
  if type(c) == "string" then
    c = c:gsub("\n", "\\n")
    if #c > 70 then c = c:sub(1, 67) .. "..." end
    s = s .. ": " .. c
  end
  return s
end

for _, item in ipairs(list) do
  local n, ev = item.n, item.ev
  local sess = ev.session_id
  if not inst[sess] then inst[sess] = {}; sessions[#sessions + 1] = sess end
  local rows = {}
  for _, nm in ipairs(order) do
    local A = ANCHOR[nm]
    local x = inst[sess][nm]
    if not x then x = { st = A.new(), seg = 1, last = "idle" }; inst[sess][nm] = x end
    local ok, r = pcall(A.step, x.st, n, events.copy(ev))   -- each anchor gets its own copy: none can change another's
    if not ok then die(3, "anchor " .. nm .. " at event " .. n .. ": step failed: " .. tostring(r)) end
    check(nm, n, r, false)
    rows[#rows + 1] = record(nm, sess, n, ev, r)
  end
  show(rows, "#" .. n .. " " .. sess .. " " .. label(ev))
end

for _, sess in ipairs(sessions) do
  local rows = {}
  for _, nm in ipairs(order) do
    local x = inst[sess][nm]
    local ok, r = pcall(ANCHOR[nm].finish, x.st)
    if not ok then die(3, "anchor " .. nm .. " at end: finish failed: " .. tostring(r)) end
    check(nm, nil, r, true)
    rows[#rows + 1] = record(nm, sess, "end", nil, r)
  end
  show(rows, "#end " .. sess)
end

if opt.ledger then
  table.sort(ledger, function(a, b)   -- the same bytes whatever the order: by event, then session, then anchor
    local ea, eb = a.event == "end" and math.huge or a.event, b.event == "end" and math.huge or b.event
    if ea ~= eb then return ea < eb end
    if a.session ~= b.session then return a.session < b.session end
    return a.anchor < b.anchor
  end)
  local f = io.open(opt.ledger, "w") or die(2, "cannot write " .. opt.ledger)
  for _, e in ipairs(ledger) do f:write(json.encode(e), "\n") end
  f:close()
end
os.exit(any_rejected and 1 or 0)
