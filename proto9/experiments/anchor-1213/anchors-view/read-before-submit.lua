-- read-before-submit (view version): before `commit-request submit --files A B ...`, the same session must have looked
-- at each file since its last change. Reads only `read`, `wrote` and `ran` of each step: a read is an item by "Read" or
-- "git diff"/"git show" (as the original: cat and the like do not count) of a step that ran to its end; a change is
-- any `wrote` item of such a step (Edit, Write, and now also `>`, sed -i, cp ... from Bash); the submit is a `ran` item
-- commit-request with first argument submit, judged before the step's own reads count. Same four states and payloads
-- as anchors/read-before-submit.lua (see there); the path matching below is the same code.
local view = require("view")
local json = require("json")
local A = { name = "read-before-submit", layer = "exact", wants = { ctl = "deny", target = "tool_use_id" },
  about = "every file handed to commit-request submit was looked at (git diff / Read) in this session after its last edit (view)" }
A.REPO = nil
local READ_BY = { Read = true, ["git diff"] = true, ["git show"] = true }

local function strip_home(p) return (p:gsub("^~/", "")) end
local function abs(p) return p:sub(1, 1) == "/" end
local function same(a, b)
  if abs(a) and abs(b) then return a == b and "exact" or nil end
  a, b = strip_home(a), strip_home(b)
  if a == b then return "suffix" end
  local long, short = a, b
  if #b > #a then long, short = b, a end
  if long:sub(-(#short + 1)) == "/" .. short then return "suffix" end
end
local function under(d, f)
  d = d:gsub("/+$", "")
  if abs(d) and abs(f) then return f:sub(1, #d + 1) == d .. "/" and "exact" or nil end
  local dd, ff = strip_home(d), strip_home(f)
  if abs(ff) then return ff:find("/" .. dd .. "/", 1, true) and "suffix" or nil end
  local pre = ""
  for part in ff:gmatch("([^/]+)/") do
    pre = pre == "" and part or (pre .. "/" .. part)
    if dd == pre or dd:sub(-(#pre + 1)) == "/" .. pre then return "suffix" end
  end
end
local function covers(r, f)
  if r.kind == "tree" then return "whole-tree" end
  return same(r.path, f) or (r.kind ~= "file" and under(r.path, f)) or nil
end

local function submit_of(s)
  for _, r in ipairs(view.items(s, "ran")) do
    local a = r.args or {}
    if r.name == "commit-request" and a[1] == "submit" then
      local out, infiles, j = { files = {} }, false, 2
      while a[j] do
        local t = a[j]
        if t == "--files" then infiles = true
        elseif t:sub(1, 2) == "--" then
          infiles = false
          if t == "--dry-run" then out.dry = true
          elseif t == "--repo" and a[j + 1] then out.repo = a[j + 1]; j = j + 1
          elseif t:match("^%-%-repo=") then out.repo = t:match("=(.*)") end
        elseif infiles then out.files[#out.files + 1] = t end
        j = j + 1
      end
      return out
    end
  end
end

function A.new() return { reads = {}, edits = {}, cut = {}, submits = 0 } end

local function resting(st)
  for _, r in ipairs(st.reads) do if r.pending then return { status = "matching" } end end
  return { status = "idle" }
end

local function on_submit(st, n, sub)
  st.submits = st.submits + 1
  local repo, files = sub.repo or A.REPO, {}
  for _, f in ipairs(sub.files) do
    local key = (repo and not abs(f) and f:sub(1, 1) ~= "~") and view.norm(repo .. "/" .. f) or view.norm(f)
    local best, after
    for _, r in ipairs(st.reads) do
      local m = covers(r, key)
      if m and not r.used[key] then
        local e2
        for _, e in ipairs(st.edits) do if e.n > r.n and same(e.path, key) then e2 = e end end
        if e2 then after = { read = r, edit = e2 } else best = { read = r, match = m } end
      end
    end
    if not best then
      for _, r in ipairs(st.reads) do r.pending = false end
      local why = after and (f .. " was read at event " .. after.read.n .. " (" .. after.read.via .. ") but edited at event "
        .. after.edit.n .. " (" .. after.edit.via .. ") after that, and not read again before this submit")
        or (f .. " was not read in this session before this submit (no git diff showing it, no Read of it)")
      for _, x in ipairs(st.cut) do if covers(x, key) then why = why .. "; step " .. x.n .. " was interrupted"; break end end
      return { status = "rejected", reason = { event = n, why = why, word = f } }
    end
    files[#files + 1] = { file = f, read_at = best.read.n, via = best.read.via, match = best.match, sure = best.read.sure, r = best.read, key = key }
  end
  for _, x in ipairs(files) do x.r.used[x.key] = true; x.r = nil; x.key = nil end
  for _, r in ipairs(st.reads) do r.pending = false end
  return { status = "matched", payload = { submit = n, files = json.array(files), repo = repo or "unknown (matched by path tail)" } }
end

function A.step(st, n, s)
  local sub, res = submit_of(s), nil
  if sub and not sub.dry then res = on_submit(st, n, sub) end
  local through = view.ran_through(s)
  for _, r in ipairs(view.items(s, "read")) do
    if READ_BY[r.by] then
      local x = { kind = r.what == "tree" and "tree" or (r.by == "Read" and "file" or "path"), path = r.path, n = n,
        via = r.by .. (r.what == "tree" and " (whole tree)" or ""), sure = r.sure, used = {}, pending = true }
      if through then st.reads[#st.reads + 1] = x elseif s.status == "interrupted" then st.cut[#st.cut + 1] = x end
    end
  end
  if through then
    for _, w in ipairs(view.items(s, "wrote")) do st.edits[#st.edits + 1] = { path = w.path, n = n, via = w.by } end
  end
  return res or resting(st)
end

function A.finish(st)
  local left = {}
  for _, r in ipairs(st.reads) do if r.pending then left[#left + 1] = r.path .. " (event " .. r.n .. ", " .. r.via .. ")" end end
  return { status = "matched", payload = { submits = st.submits, unsubmitted = json.array(left) } }
end

return A
