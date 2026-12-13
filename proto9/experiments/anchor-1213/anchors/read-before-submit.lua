-- read-before-submit: before `commit-request submit --files A B ...`, the same session must have looked at each of
-- A, B, ... since its last edit: a `git diff` that shows it (pathspec = the file or a folder above it, or no pathspec
-- = the whole tree) or a Read of it. A segment, not a point:
--   idle      no read is waiting for a submit
--   matching  something was read (PostToolUse) and no submit has used it yet
--   matched   at the submit (PreToolUse): every file was read -> payload {submit = n, files = [{file, read_at, via, match}]}
--   rejected  at the submit: a file was not read (or was edited after its read) -> reason at that file's word
--   end       matched {submits = N, unsubmitted = [what was read but never submitted]} -- reading without handing in
--             breaks nothing; the rule is only about submits (see README).
-- Paths: --files are repo-relative (commit-request reads them from the repo root, whatever the cwd). The repo root
-- comes from --repo on the submit, else A.REPO; when neither is known, files are matched by path tail ("suffix").
local shell = require("shell")
local events = require("events")
local json = require("json")

local A = {
  name = "read-before-submit",
  about = "every file handed to commit-request submit was looked at (git diff / Read) in this session after its last edit",
  layer = "exact",
  wants = { ctl = "deny", target = "tool_use_id" },
}
A.REPO = nil   -- e.g. "/home/u/repo/aos"; nil = match by path tail

local NOREAD = { ["--stat"] = 1, ["--numstat"] = 1, ["--shortstat"] = 1, ["--name-only"] = 1, ["--name-status"] = 1,
  ["--dirstat"] = 1, ["--summary"] = 1, ["--quiet"] = 1, ["--check"] = 1, ["--raw"] = 1, ["-s"] = 1, ["--no-patch"] = 1 }
local GIT_ARG = { ["-C"] = 1, ["-c"] = 1, ["--git-dir"] = 1, ["--work-tree"] = 1, ["--namespace"] = 1 }
local EDIT_TOOLS = { Edit = "file_path", Write = "file_path", MultiEdit = "file_path", NotebookEdit = "notebook_path" }

local function is_rev(w)
  return w:match("^HEAD") or w:match("^@") or w:match("^ORIG_HEAD") or w:match("^FETCH_HEAD") or w:find("..", 1, true)
    or w:match("^%x%x%x%x%x%x%x+$") or w == "main" or w == "master" or w:match("^origin/")
end

local function strip_home(p) return (p:gsub("^~/", "")) end
local function abs(p) return p:sub(1, 1) == "/" end

-- same file? nil | "exact" | "suffix"
local function same(a, b)
  if abs(a) and abs(b) then return a == b and "exact" or nil end
  a, b = strip_home(a), strip_home(b)
  if a == b then return "suffix" end
  local long, short = a, b
  if #b > #a then long, short = b, a end
  if long:sub(-(#short + 1)) == "/" .. short then return "suffix" end
end

-- is file f inside folder d? nil | "exact" | "suffix"
local function under(d, f)
  d = d:gsub("/+$", "")
  if abs(d) and abs(f) then return f:sub(1, #d + 1) == d .. "/" and "exact" or nil end
  local dd, ff = strip_home(d), strip_home(f)
  if abs(ff) then return ff:find("/" .. dd .. "/", 1, true) and "suffix" or nil end
  local pre = ""
  for part in ff:gmatch("([^/]+)/") do               -- every folder prefix of f
    pre = pre == "" and part or (pre .. "/" .. part)
    if dd == pre or dd:sub(-(#pre + 1)) == "/" .. pre then return "suffix" end
  end
end

local function covers(r, f)
  if r.kind == "tree" then return "whole-tree" end
  local m = same(r.path, f)
  if m or r.kind == "file" then return m end
  return under(r.path, f)
end

-- the git diff calls in a Bash command: list of {paths = {...} | nil (whole tree), noread = "--stat" | nil, dir}
local function diffs(cmd, cwd)
  local out = {}
  local cmds = shell.commands(cmd)
  for _, c in ipairs(cmds) do
    local p = shell.program(c)
    if p and p.name == "cd" and p.args[1] and not c.sub then cwd = events.join(cwd or "", p.args[1].text) end
    if p and p.name == "git" then
      local dir, k, args = cwd, 1, p.args
      while args[k] and args[k].text:sub(1, 1) == "-" do
        local o = args[k].text
        if o == "-C" and args[k + 1] then dir = events.join(dir or "", args[k + 1].text) end
        k = k + (GIT_ARG[o] and 2 or 1)
      end
      if args[k] and args[k].text == "diff" then
        local d = { dir = dir, paths = {} }
        local dashdash = false
        for j = k + 1, #args do
          local t = args[j].text
          if dashdash then d.paths[#d.paths + 1] = events.join(dir or "", t)
          elseif t == "--" then dashdash = true
          elseif t:sub(1, 1) == "-" then
            if NOREAD[t] or NOREAD[t:match("^(%-%-%w+)=")] then d.noread = t end
          elseif not is_rev(t) then d.paths[#d.paths + 1] = events.join(dir or "", t) end
        end
        out[#out + 1] = d
      end
    end
  end
  return out
end

-- the submit in a Bash command: {files = {{text, start}}, repo, dry} | nil
local function submit_of(cmd)
  for _, c in ipairs(shell.commands(cmd)) do
    local p = shell.program(c)
    if p and p.name == "commit-request" and p.args[1] and p.args[1].text == "submit" then
      local s = { files = {} }
      local infiles = false
      local args = p.args
      local j = 2
      while args[j] do
        local t = args[j].text
        if t == "--files" then infiles = true
        elseif t:sub(1, 2) == "--" then
          infiles = false
          if t == "--dry-run" then s.dry = true
          elseif t == "--repo" and args[j + 1] then s.repo = args[j + 1].text; j = j + 1
          elseif t:match("^%-%-repo=") then s.repo = t:match("=(.*)") end
        elseif infiles then s.files[#s.files + 1] = { text = t, start = args[j].start } end
        j = j + 1
      end
      return s
    end
  end
end

function A.new() return { reads = {}, edits = {}, noreads = {}, submits = 0 } end

local function resting(st)
  for _, r in ipairs(st.reads) do if r.pending then return { status = "matching" } end end
  return { status = "idle" }
end

local function on_submit(st, n, ev, s)
  st.submits = st.submits + 1
  local repo = s.repo or A.REPO
  local files = {}
  for _, f in ipairs(s.files) do
    local key = f.text
    if repo and not abs(key) and key:sub(1, 1) ~= "~" then key = events.norm(repo .. "/" .. key) else key = events.norm(key) end
    local best, edited_after = nil, nil
    for _, r in ipairs(st.reads) do
      local m = covers(r, key)
      if m and not r.used[key] then
        local e2 = nil
        for _, e in ipairs(st.edits) do if e.n > r.n and same(e.path, key) then e2 = e end end
        if e2 then edited_after = { read = r, edit = e2 } else best = { read = r, match = m } end
      end
    end
    if not best then
      local why
      if edited_after then
        why = f.text .. " was read at event " .. edited_after.read.n .. " (" .. edited_after.read.via .. ") but edited at event "
          .. edited_after.edit.n .. " (" .. edited_after.edit.via .. ") after that, and not read again before this submit"
      else
        why = f.text .. " was not read in this session before this submit (no git diff showing it, no Read of it)"
        for _, x in ipairs(st.noreads) do
          if covers(x, key) then why = why .. "; the git diff at event " .. x.n .. " " .. x.noread; break end
        end
      end
      for _, r in ipairs(st.reads) do r.pending = false end
      return { status = "rejected", reason = { event = n, field = "tool_input.command", offset = f.start, word = f.text, why = why } }
    end
    files[#files + 1] = { file = f.text, read_at = best.read.n, via = best.read.via, match = best.match, read = best.read, key = key }
  end
  for _, x in ipairs(files) do x.read.used[x.key] = true; x.read = nil; x.key = nil end
  for _, r in ipairs(st.reads) do r.pending = false end
  return { status = "matched", payload = { submit = n, files = json.array(files), repo = repo or "unknown (matched by path tail)" } }
end

function A.step(st, n, ev)
  local hook = ev.hook_event_name
  local cmd = events.bash(ev)
  if hook == "PreToolUse" and cmd then
    local s = submit_of(cmd)
    if s and not s.dry then return on_submit(st, n, ev, s) end
  elseif hook == "PostToolUse" then
    local resp = ev.tool_response
    local cut = type(resp) == "table" and resp.interrupted == true
    if cmd then
      for _, d in ipairs(diffs(cmd, ev.cwd)) do
        if cut then d.noread = d.noread or "was interrupted (tool_response.interrupted)"
        elseif d.noread then d.noread = "used " .. d.noread .. ", which shows no content" end
        if d.noread then
          for _, p in ipairs(#d.paths > 0 and d.paths or { d.dir or "" }) do
            st.noreads[#st.noreads + 1] = { kind = #d.paths > 0 and "path" or "tree", path = p, n = n, noread = d.noread }
          end
        elseif #d.paths == 0 then
          st.reads[#st.reads + 1] = { kind = "tree", path = d.dir or "", n = n, via = "git diff (whole tree)", used = {}, pending = true }
        else
          for _, p in ipairs(d.paths) do
            st.reads[#st.reads + 1] = { kind = "path", path = p, n = n, via = "git diff", used = {}, pending = true }
          end
        end
      end
    elseif cut then
    elseif ev.tool_name == "Read" and type(ev.tool_input.file_path) == "string" then
      st.reads[#st.reads + 1] = { kind = "file", path = events.join(ev.cwd or "", ev.tool_input.file_path), n = n,
        via = "Read", used = {}, pending = true }
    elseif EDIT_TOOLS[ev.tool_name] and type(ev.tool_input[EDIT_TOOLS[ev.tool_name]]) == "string" then
      st.edits[#st.edits + 1] = { path = events.join(ev.cwd or "", ev.tool_input[EDIT_TOOLS[ev.tool_name]]), n = n, via = ev.tool_name }
    end
  end
  return resting(st)
end

function A.finish(st)
  local left = {}
  for _, r in ipairs(st.reads) do if r.pending then left[#left + 1] = r.path .. " (event " .. r.n .. ", " .. r.via .. ")" end end
  return { status = "matched", payload = { submits = st.submits, unsubmitted = json.array(left) } }
end

return A
