-- no-heredoc-into-repo (view version): a Bash step does not write text into a file of the repo by hand (a here-document,
-- echo, printf, cat or tee into a file), and does not feed a shell a script on its stdin while it is in the repo. The
-- Write / Edit tools are the way to write a repo file (those steps are idle here). Why: on 12-13 three agents did it,
-- and once a line of the here-document was the end word, so the eighty lines after it ran as commands.
-- The repo = under view.REPOS (default ~/repo/), not under view.SCRATCH (lib/view.lua; both can be set there).
-- What the view gives: a redirection (`wrote` by ">", ">>", ">|", "&>" ...) or tee; echo and printf are builtins and are
-- not in `ran`, and the view does not say which program a redirection belongs to. So:
--   tee into the repo -> rejected;
--   a redirection into the repo, and the step runs nothing at its top level but cat / tee (or nothing: echo, printf)
--     -> rejected (a here-document fed to cat, echo, printf, cat a > b);
--   a redirection into the repo, and the step also runs other programs at its top level (make > build.log, or a
--     long script) -> "cannot tell" (which one wrote it?);
--   a shell (bash, sh, zsh, dash, ksh) with no -c and no script file reads its commands from stdin (a here-document,
--     or a pipe: the view does not tell them apart) while the step's cwd is in the repo -> rejected;
--   a write the view cannot place ($OUT, a relative path after an unknown cd), or a step it could not read -> "cannot
--     tell": status matching (no fifth status), listed in the end payload `unsure` with why;
--   such writes only outside the repo or under scratch, a shell fed outside the repo -> matched; nothing -> idle.
-- A here-document fed to a program that does not write (python3 - <<EOF), or to /dev/null, is idle.
-- end -> matched {bash_steps, unsure = [{step, why}]}.
local view = require("view")
local json = require("json")
local A = { name = "no-heredoc-into-repo", layer = "veto", wants = { ctl = "deny", target = "tool_use_id" },
  about = "a Bash step does not write a repo file with a here-document / echo / printf / cat / tee, nor feed a shell a script in the repo (view)" }
A.SCRATCH = view.SCRATCH
A.REPOS = view.REPOS

local CONTENT = { cat = true, tee = true, echo = true, printf = true }
local SHELLS = { bash = true, sh = true, zsh = true, dash = true, ksh = true }

local function base(name) return (name:match("([^/]+)$") or name) end
local function redirect(by) return type(by) == "string" and (by:sub(1, 1) == ">" or by:sub(1, 2) == "&>") end

-- a shell item that reads its script from stdin: no -c (also -lc, -ec ...), no script file
local function stdin_shell(r)
  if not SHELLS[base(tostring(r.name))] then return false end
  local a, k = r.args or {}, 1
  while a[k] do
    local x = a[k]
    if x == "--" then return a[k + 1] == nil end
    if x:sub(1, 1) ~= "-" and x:sub(1, 1) ~= "+" then return false end      -- a script file
    if x:match("^%-[^-]") and x:find("c") then return false end
    if x == "-o" or x == "+o" or x == "-O" or x == "+O" then k = k + 1 end
    k = k + 1
  end
  return true
end

-- where a path is -> "repo", "scratch", "else", or "unknown", text
local function where(p, s)
  local kind, q, inner = view.place(p, s)
  if kind == "unknown" then return "unknown", p .. " (" .. q .. ")" end
  if view.under_any(kind, q, inner, A.SCRATCH, s) then return "scratch", q end
  if view.under_any(kind, q, inner, A.REPOS, s) then return "repo", q end
  return "else", q
end

function A.new() return { bash = 0, unsure = {} } end

function A.step(st, n, s)
  if s.tool ~= "Bash" then return { status = "idle" } end
  st.bash = st.bash + 1
  if s.unknown ~= nil and s.unknown ~= json.null then
    st.unsure[#st.unsure + 1] = { step = n, why = "the view could not read the step: " .. tostring(s.unknown) }
    return { status = "matching" }
  end
  local others, seen, first_cat = {}, {}, nil
  for _, r in ipairs(view.items(s, "ran")) do
    local nm = base(tostring(r.name))
    if r["in"] == nil and not CONTENT[nm] and not stdin_shell(r) then
      others.n = (others.n or 0) + 1
      if not seen[nm] and #others < 5 then others[#others + 1] = nm end
      seen[nm] = true
    end
    if r["in"] == nil and nm == "cat" and not first_cat then first_cat = r end
  end
  local nseen = 0
  for _ in pairs(seen) do nseen = nseen + 1 end
  local others_txt = table.concat(others, ", ") .. (nseen > #others and (" and " .. (nseen - #others) .. " more") or "")
  local unsure, fine, rejected = {}, {}, nil
  local function reject(r, why)
    if rejected then return end
    rejected = { status = "rejected", reason = { event = n, why = why } }
    if r then rejected.reason.field, rejected.reason.offset, rejected.reason.word = "tool_input.command", r.at or 1, r.word or tostring(r.name) end
  end
  -- a shell reading a script from stdin
  for _, r in ipairs(view.items(s, "ran")) do
    if stdin_shell(r) then
      local cwd = type(s.cwd) == "string" and s.cwd or nil
      local v, q = "unknown", "no cwd"
      if cwd then v, q = where(cwd, s) end
      if v == "repo" then reject(r, r.word .. " reads its commands from stdin (a here-document or a pipe) while the cwd " .. q .. " is in the repo")
      elseif v == "unknown" then unsure[#unsure + 1] = r.word .. " reads its commands from stdin and the cwd is not known"
      else fine[#fine + 1] = r.word .. " fed on stdin in " .. q end
    end
  end
  -- writes by redirection or tee
  for _, w in ipairs(view.items(s, "wrote")) do
    local tee = w.by == "tee"
    if tee or redirect(w.by) then
      local v, q = where(tostring(w.path), s)
      if v == "repo" then
        if tee then reject(nil, "tee writes " .. q .. ", a file in the repo (use the Write / Edit tool)")
        elseif not others.n then reject(first_cat, "'" .. w.by .. "' writes " .. q .. ", a file in the repo, with text from "
          .. (first_cat and "cat (a here-document or a pipe)" or "echo / printf") .. " (use the Write / Edit tool)")
        else unsure[#unsure + 1] = "'" .. w.by .. "' writes " .. q .. " in the repo, but the step also runs "
          .. others_txt .. ": the view does not say which program wrote it" end
      elseif v == "unknown" then unsure[#unsure + 1] = "'" .. w.by .. "' writes " .. q
      else fine[#fine + 1] = q end
    end
  end
  if rejected then return rejected end
  if #unsure > 0 then
    st.unsure[#st.unsure + 1] = { step = n, why = table.concat(unsure, "; ") }
    return { status = "matching" }
  end
  if #fine > 0 then return { status = "matched", payload = { outside_repo = json.array(fine) } } end
  return { status = "idle" }
end

function A.finish(st) return { status = "matched", payload = { bash_steps = st.bash, unsure = json.array(st.unsure) } } end

return A
