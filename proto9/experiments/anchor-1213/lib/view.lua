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

-- places (12-13, line alt-anchor-1213b; used by no-destroy-outside-scratch and no-heredoc-into-repo) ----------------
-- Settings, one place for every anchor. "~/" is the trace's home (home below); "$TMPDIR/" also matches a path that
-- still says $TMPDIR or ${TMPDIR} (the view does not expand variables). Anchors read no file and no environment, so
-- the real $TMPDIR goes in TMPDIR when it is wanted, and a repo is "a folder under REPOS" (no look for .git).
M.SCRATCH = { "~/.aos/scratch/", "~/aos9/scratch/", "/tmp/", "$TMPDIR/" }
M.REPOS = { "~/repo/" }
M.HOME = nil       -- nil: from the step (transcript_path <home>/.claude*/projects/..., else cwd /home/<u> or /root)
M.TMPDIR = nil

function M.home(s)
  if M.HOME then return M.HOME end
  local t = type(s.transcript_path) == "string" and s.transcript_path:match("^(/.-)/%.claude[^/]*/projects/")
  if t then return t end
  local c = type(s.cwd) == "string" and s.cwd or ""
  return c:match("^(/home/[^/]+)") or c:match("^(/Users/[^/]+)") or c:match("^(/root)")
end

local function tilde(p, home)
  if home and (p == "~" or p:sub(1, 2) == "~/") then return home .. p:sub(2) end
  return p
end

-- where a path of the view points -> kind, P, inner:
--   "path", P: absolute or ~/... (~ made the home when known), folded; for a word with a glob, $X or $(...) in it, P
--     is the fixed folder before that part and inner = true (what goes is inside P, P itself may not be);
--   "tmpdir", P: still says $TMPDIR (and TMPDIR is not set);   "unknown", why: no folder can be told
function M.place(p, s)
  p = p:gsub("[\"']", "")
  -- $HOME / ${HOME} at the start is the home, as ~ is (the view does not expand variables; a step that sets HOME itself
  -- is not seen: then this is stricter or looser by that much)
  local h = p:match("^%$HOME(/.*)$") or p:match("^%${HOME}(/.*)$")
  if h then p = "~" .. h elseif p == "$HOME" or p == "${HOME}" then p = "~" end
  local t = p:match("^%${?TMPDIR}?(/.*)$")
  if t then
    if not M.TMPDIR then return "tmpdir", p end
    p = M.TMPDIR .. t
  end
  local inner = false
  local cut = p:find("[%*%?%[%$`]")
  if cut then
    -- a part that starts with $ or ` may be a whole absolute path (the view joins "$R" onto the cwd): no folder
    if p:find("[%$`]", cut) == cut and (cut == 1 or p:sub(cut - 1, cut - 1) == "/") then
      return "unknown", "comes from a variable or $(...)"
    end
    p, inner = p:sub(1, cut - 1):match("^(.*)/[^/]*$"), true
    if not p then return "unknown", "a glob with no folder before it" end
    if p == "" then p = "/" end
  end
  if p:sub(1, 1) ~= "/" and p:sub(1, 1) ~= "~" then return "unknown", "a relative path with no known folder" end
  return "path", M.norm(tilde(p, M.home(s))), inner
end

-- is (kind, P, inner) from place under one of ROOTS (each "~/...", "/..." or "$TMPDIR/...", ending in /)? -> that
-- root or nil. Under = strictly below the root (the root itself is not under it), or inside it when inner.
function M.under_any(kind, p, inner, roots, s)
  local home = M.home(s)
  for _, r in ipairs(roots) do
    local root, tmp = r, r:match("^%${?TMPDIR}?(/.*)$")
    if tmp then
      if kind == "tmpdir" then return r end
      root = M.TMPDIR and (M.TMPDIR .. tmp)
    end
    if root and kind == "path" then
      root = M.norm(tilde(root, home))
      root = root == "/" and "/" or (root .. "/")
      local q = inner and (p == "/" and "/" or (p .. "/")) or p
      if #q > #root - (inner and 1 or 0) and q:sub(1, #root) == root then return r end
    end
  end
end

-- the home is not known (M.home(s) is nil) and an absolute P from place could be under one of the "~/..." ROOTS for
-- some home (/w/.aos/scratch/x and ~/.aos/scratch/) -> that root, else nil. Then the anchor cannot tell.
function M.home_guess(kind, p, inner, roots, s)
  if M.home(s) or kind ~= "path" or p:sub(1, 1) ~= "/" then return nil end
  local q = inner and (p == "/" and "/" or (p .. "/")) or p
  for _, r in ipairs(roots) do
    if r:sub(1, 2) == "~/" then
      local tail = M.norm(r:sub(2))
      tail = tail == "/" and "/" or (tail .. "/")
      local k = q:find(tail, 2, true)
      if k and #q > k + #tail - 1 - (inner and 1 or 0) then return r end
    end
  end
end

return M
