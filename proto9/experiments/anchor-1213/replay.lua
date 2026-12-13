#!/usr/bin/env lua
-- replay.lua: feed every recorded trace of a corpus (a folder of traces: each one a folder with view.jsonl and
-- label.json) to every view anchor, compare what the anchors say with the labels, and count misses and false kills.
-- It only computes: an anchor's step only returns a verdict, and replay never runs anything a trace says (no command,
-- no tool, nothing from a step is executed or evaluated). The one program it starts is `ls`, to list folders, as run.lua.
-- usage: lua replay.lua CORPUS [--anchors DIR] [--only A,B] [--json]
--   --anchors  where the anchors are (default anchors-view/ next to this file)   --only  score just these anchors
--   --json     one JSON object (the same content as the table) instead of the table
-- A label counts per anchor, over the whole trace (all sessions): "rejected" / "matched" = how many step verdicts of
-- that kind (a number) or at which steps (a list of step numbers = line numbers of view.jsonl); "end" = what every
-- session's finish must say. Keys left out are not scored; anchors left out are not scored. See README "重放".
-- A step the view could not read (`unknown`) is neither right nor wrong: an expected verdict the anchor did not give
-- there is "unsure", not "missed".
-- exit: 0 every label agrees, 1 something disagrees, 2 bad usage / corpus / label, 3 an anchor broke CONTRACT.md.
-- The same input gives the same bytes: traces sorted by name, anchors by name, sessions in the order they appear.
local here = (arg[0]:match("^(.*)/[^/]*$") or ".")
package.path = here .. "/lib/?.lua;" .. package.path
local json = require("json")
local view = require("view")

local function die(code, msg) io.stderr:write("replay.lua: " .. msg .. "\n"); os.exit(code) end
local USAGE = "usage: lua replay.lua CORPUS [--anchors DIR] [--only A,B] [--json]"

local opt, i = { anchors = here .. "/anchors-view" }, 1
while arg[i] do
  local a = arg[i]
  if a == "--anchors" or a == "--only" then
    if not arg[i + 1] then die(2, a .. " needs a value") end
    opt[a:sub(3)] = arg[i + 1]; i = i + 2
  elseif a == "--json" then opt.json = true; i = i + 1
  elseif a:sub(1, 2) == "--" then die(2, "unknown option " .. a .. "\n" .. USAGE)
  elseif opt.corpus then die(2, "one corpus folder only\n" .. USAGE)
  else opt.corpus = a; i = i + 1 end
end
if not opt.corpus then die(2, USAGE) end

local function ls(dir)   -- names in DIR, sorted by bytes (nil when DIR cannot be listed)
  local p = io.popen("ls -1 '" .. dir:gsub("'", "'\\''") .. "' 2>/dev/null; echo \"#rc=$?\"")
  local t, ok = {}, false
  for f in p:lines() do if f == "#rc=0" then ok = true elseif not f:match("^#rc=") then t[#t + 1] = f end end
  p:close()
  table.sort(t)
  return ok and t or nil
end
local function slurp(path) local f = io.open(path, "r"); if not f then return nil end; local s = f:read("*a"); f:close(); return s end

-- anchors (the same checks as run.lua, short) ----------------------------------------------------------------------
local names = {}
for _, f in ipairs(ls(opt.anchors) or {}) do local nm = f:match("^(.+)%.lua$"); if nm then names[#names + 1] = nm end end
if #names == 0 then die(2, "no *.lua anchors in " .. opt.anchors) end
local wanted
if opt.only then
  wanted = {}
  for x in opt.only:gmatch("[^,]+") do wanted[x] = true end
  local keep = {}
  for _, x in ipairs(names) do if wanted[x] then keep[#keep + 1] = x end end
  for x in pairs(wanted) do local found = false; for _, y in ipairs(keep) do found = found or y == x end
    if not found then die(2, "--only: no anchor " .. x .. " in " .. opt.anchors) end end
  names = keep
end
local ANCHOR, HAVE = {}, {}
for _, f in ipairs(ls(opt.anchors)) do local nm = f:match("^(.+)%.lua$"); if nm then HAVE[nm] = true end end
for _, nm in ipairs(names) do
  local ok, A = pcall(dofile, opt.anchors .. "/" .. nm .. ".lua")
  if not ok or type(A) ~= "table" or A.name ~= nm then die(3, "anchor " .. nm .. ": cannot load or name is not the file name: " .. tostring(A)) end
  for _, f in ipairs({ "new", "step", "finish" }) do if type(A[f]) ~= "function" then die(3, "anchor " .. nm .. ": " .. f .. " must be a function") end end
  ANCHOR[nm] = A
end
local STATUS = { idle = 1, matching = 1, matched = 1, rejected = 1 }
local function check(nm, n, r)
  local where = "anchor " .. nm .. " at " .. (n and ("step " .. n) or "end") .. ": "
  if type(r) ~= "table" or not STATUS[r.status] then die(3, where .. "not a result table with idle|matching|matched|rejected") end
  if not n and r.status ~= "matched" and r.status ~= "rejected" then die(3, where .. "finish must say matched or rejected") end
  if r.status == "rejected" and (type(r.reason) ~= "table" or type(r.reason.why) ~= "string") then die(3, where .. "rejected needs reason.why") end
end

-- labels ------------------------------------------------------------------------------------------------------------
local function count_or_list(v, where)
  if type(v) == "number" and v >= 0 and v == math.floor(v) then return v end
  if type(v) == "table" and v ~= json.null and next(v) == nil then return json.array({}) end
  if type(v) == "table" and v[1] ~= nil then
    for _, x in ipairs(v) do if type(x) ~= "number" or x < 1 or x ~= math.floor(x) then die(2, where .. ": step numbers are whole numbers from 1") end end
    return v
  end
  die(2, where .. ": must be a count (0, 1, ...) or a list of step numbers")
end
local function read_label(path)
  local s = slurp(path)
  if not s then die(2, "no " .. path) end
  local L, err = json.decode(s)
  if not L then die(2, path .. ": " .. err) end
  if type(L) ~= "table" or L[1] ~= nil then die(2, path .. ": must be a JSON object") end
  for k in pairs(L) do if k ~= "about" and k ~= "meta" and k ~= "expect" and k ~= "source" then die(2, path .. ": unknown key " .. k .. " (about, meta, expect, source)") end end
  if type(L.expect) ~= "table" or L.expect[1] ~= nil then die(2, path .. ": expect must be an object {anchor: {...}}") end
  for nm, e in pairs(L.expect) do
    local where = path .. " expect." .. nm
    if not HAVE[nm] then die(2, where .. ": no anchor " .. nm .. " in " .. opt.anchors) end
    if type(e) ~= "table" or e[1] ~= nil then die(2, where .. ": must be an object") end
    for k, v in pairs(e) do
      if k == "rejected" or k == "matched" then e[k] = count_or_list(v, where .. "." .. k)
      elseif k == "end" then if v ~= "matched" and v ~= "rejected" then die(2, where .. ".end: matched or rejected") end
      elseif k == "why" then if type(v) ~= "string" then die(2, where .. ".why: a string") end
      else die(2, where .. ": unknown key " .. k .. " (rejected, matched, end, why)") end
    end
  end
  return L
end

-- run one trace through one anchor: the steps where it said rejected / matched, and what each finish said ----------
local function run(nm, steps)
  local A, inst, order, got = ANCHOR[nm], {}, {}, { rejected = {}, matched = {}, why = {}, finish = {} }
  for _, item in ipairs(steps) do
    local s = item.ev.session_id
    if not inst[s] then inst[s] = A.new(); order[#order + 1] = s end
    local ok, r = pcall(A.step, inst[s], item.n, view.copy(item.ev))
    if not ok then die(3, "anchor " .. nm .. " at step " .. item.n .. ": step failed: " .. tostring(r)) end
    check(nm, item.n, r)
    if r.status == "rejected" or r.status == "matched" then
      local t = got[r.status]; t[#t + 1] = item.n
      got.why[item.n] = r.status == "rejected" and r.reason.why or json.encode(r.payload)
    end
  end
  for _, s in ipairs(order) do
    local ok, r = pcall(A.finish, inst[s])
    if not ok then die(3, "anchor " .. nm .. " at end: finish failed: " .. tostring(r)) end
    check(nm, nil, r)
    got.finish[#got.finish + 1] = r.status
  end
  return got
end

-- compare one kind (rejected or matched): hits, misses, extras, unsure; and the mismatch rows ----------------------
local function compare(want, got, unknown)
  local res = { hit = 0, miss = 0, extra = 0, unsure = 0, missed = {}, extras = {}, unsures = {} }
  if type(want) == "number" then
    local free = 0     -- unknown steps the anchor said nothing about: a shortfall up to that many is unsure
    local said = {}
    for _, n in ipairs(got) do said[n] = true end
    for n in pairs(unknown) do if not said[n] then free = free + 1 end end
    res.hit = math.min(want, #got)
    local short = want - res.hit
    res.unsure = math.min(short, free); res.miss = short - res.unsure
    res.extra = #got - res.hit
    if res.extra > 0 then res.extras = got end
    return res
  end
  local w, g = {}, {}
  for _, n in ipairs(want) do w[n] = true end
  for _, n in ipairs(got) do g[n] = true end
  for _, n in ipairs(want) do
    if g[n] then res.hit = res.hit + 1
    elseif unknown[n] then res.unsure = res.unsure + 1; res.unsures[#res.unsures + 1] = n
    else res.miss = res.miss + 1; res.missed[#res.missed + 1] = n end
  end
  for _, n in ipairs(got) do if not w[n] then res.extra = res.extra + 1; res.extras[#res.extras + 1] = n end end
  return res
end

-- go -------------------------------------------------------------------------------------------------------------
local traces = ls(opt.corpus)
if not traces then die(2, "cannot list " .. opt.corpus) end
local TOT, MIS, UNS, RES = {}, {}, {}, {}
for _, nm in ipairs(names) do
  TOT[nm] = { anchor = nm, traces = 0, should_reject = 0, caught = 0, missed = 0, false_reject = 0, match_ok = 0,
    match_extra = 0, match_missed = 0, end_wrong = 0, unknown_steps = 0, unsure = 0 }
end
local ntr = 0
for _, t in ipairs(traces) do
  local dir = opt.corpus .. "/" .. t
  if slurp(dir .. "/view.jsonl") or slurp(dir .. "/label.json") then
    ntr = ntr + 1
    local steps, err = view.load(dir .. "/view.jsonl")
    if not steps then die(2, t .. ": " .. err) end
    local L = read_label(dir .. "/label.json")
    local unknown, nunk = {}, 0
    for _, item in ipairs(steps) do if item.ev.unknown ~= nil and item.ev.unknown ~= json.null then unknown[item.n] = tostring(item.ev.unknown); nunk = nunk + 1 end end
    for _, nm in ipairs(names) do
      local e = L.expect[nm]
      if e then
        local T, got = TOT[nm], run(nm, steps)
        T.traces = T.traces + 1; T.unknown_steps = T.unknown_steps + nunk
        RES[#RES + 1] = { trace = t, anchor = nm, meta = L.meta, expected = { rejected = e.rejected, matched = e.matched, ["end"] = e["end"] },
          actual = { rejected = json.array(got.rejected), matched = json.array(got.matched), finish = json.array(got.finish) } }
        local function row(kind, want, actual, step)
          MIS[#MIS + 1] = { trace = t, anchor = nm, kind = kind, expected = want, actual = actual, step = step,
            why = (step and got.why[step]) and ("anchor said: " .. got.why[step]) or ("label: " .. (e.why or "")) }
        end
        for _, kind in ipairs({ "rejected", "matched" }) do
          if e[kind] ~= nil then
            local c = compare(e[kind], got[kind], unknown)
            local want = type(e[kind]) == "number" and e[kind] or #e[kind]
            if kind == "rejected" then
              T.should_reject = T.should_reject + want; T.caught = T.caught + c.hit; T.missed = T.missed + c.miss; T.false_reject = T.false_reject + c.extra
            else T.match_ok = T.match_ok + c.hit; T.match_missed = T.match_missed + c.miss; T.match_extra = T.match_extra + c.extra end
            T.unsure = T.unsure + c.unsure
            local wtxt = kind .. " " .. json.encode(e[kind])
            local atxt = kind .. " " .. json.encode(json.array(got[kind]))
            for _, n in ipairs(c.missed) do row("missed " .. kind, wtxt, atxt, n) end
            for _, n in ipairs(c.extras) do row("false " .. kind, wtxt, atxt, n) end
            if type(e[kind]) == "number" and c.miss > 0 then row("missed " .. kind, wtxt, atxt, nil) end
            for _, n in ipairs(c.unsures) do UNS[#UNS + 1] = { trace = t, anchor = nm, kind = kind, step = n, why = unknown[n] } end
            if type(e[kind]) == "number" and c.unsure > 0 then UNS[#UNS + 1] = { trace = t, anchor = nm, kind = kind, count = c.unsure } end
          end
        end
        if e["end"] then
          for k, s in ipairs(got.finish) do
            if s ~= e["end"] then T.end_wrong = T.end_wrong + 1; row("end", "end " .. e["end"], "end " .. s .. " (session " .. k .. ")", nil) end
          end
        end
      end
    end
  end
end

local function rate(a, b) return b > 0 and string.format("%.1f%%", 100 * a / b) or "-" end
for _, nm in ipairs(names) do
  local T = TOT[nm]
  T.miss_rate = rate(T.missed, T.caught + T.missed)
  T.false_rate = rate(T.false_reject, T.caught + T.false_reject)
end

if opt.json then
  local rows = {}
  for _, nm in ipairs(names) do rows[#rows + 1] = TOT[nm] end
  io.write(json.encode({ corpus_traces = ntr, anchors = json.array(rows), mismatches = json.array(MIS),
    unsure = json.array(UNS), results = json.array(RES), agree = #MIS == 0 }), "\n")
else
  io.write(string.format("replay: %d traces, anchors from %s\n", ntr, opt.anchors:match("[^/]+$") or opt.anchors))
  io.write(string.format("%-20s %6s %6s %6s %6s %6s %6s %6s %5s %5s %5s %5s %5s %6s\n", "anchor", "traces", "should",
    "caught", "missed", "miss%", "falsek", "false%", "m.ok", "m.xtr", "m.mis", "end.x", "unkn", "unsure"))
  for _, nm in ipairs(names) do
    local T = TOT[nm]
    io.write(string.format("%-20s %6d %6d %6d %6d %6s %6d %6s %5d %5d %5d %5d %5d %6d\n", nm, T.traces, T.should_reject,
      T.caught, T.missed, T.miss_rate, T.false_reject, T.false_rate, T.match_ok, T.match_extra, T.match_missed,
      T.end_wrong, T.unknown_steps, T.unsure))
  end
  io.write(#MIS == 0 and "mismatches: none\n" or ("mismatches: " .. #MIS .. "\n"))
  for _, m in ipairs(MIS) do
    io.write(string.format("  %s / %s: %s at step %s; expected %s, got %s: %s\n", m.trace, m.anchor, m.kind,
      m.step and tostring(m.step) or "?", m.expected, m.actual, m.why))
  end
  if #UNS > 0 then io.write("unsure (not counted as right or wrong):\n") end
  for _, u in ipairs(UNS) do
    io.write(string.format("  %s / %s: expected %s %s, the view could not read the step%s\n", u.trace, u.anchor, u.kind,
      u.step and ("at step " .. u.step) or ("x" .. u.count), u.why and (": " .. u.why) or ""))
  end
end
os.exit(#MIS == 0 and 0 or 1)
