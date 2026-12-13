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
--     long script) -> "cannot tell" (which one wrote it?); programs that print nothing on stdout (mkdir, touch, cp,
--     git add ...: QUIET below; cd, test, true are builtins, not in `ran`) do not count as other programs;
--   a shell (bash, sh, zsh, dash, ksh) with no -c and no script file, or with -s, or source / . /dev/stdin, reads its
--     commands from stdin (a here-document, or a pipe: the view does not tell them apart; --version / --help run
--     nothing) while the step's cwd is in the repo -> rejected; the cwd outside the repo and the shell is not the
--     first word (a cd before it is not in the view) -> "cannot tell";
--   a write the view cannot place ($OUT, a relative path after an unknown cd, an absolute path that may be under ~/repo/
--     while the trace's home is not known), or a step it could not read -> "cannot tell": status matching (no fifth
--     status), listed in the end payload `unsure` with why; $HOME/ and ${HOME}/ count as ~/;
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
local STDIN_FILE = { ["/dev/stdin"] = true, ["/dev/fd/0"] = true, ["/proc/self/fd/0"] = true }
local SHELL_OPT_ARG = { ["-o"] = true, ["+o"] = true, ["-O"] = true, ["+O"] = true, ["--rcfile"] = true, ["--init-file"] = true }
local SHELL_NO_RUN = { ["--version"] = true, ["--help"] = true }
-- programs that print nothing on stdout (unless -v, chmod -c), so a redirection's text cannot be theirs; git: the
-- subcommands that print nothing on stdout unless -v / -n / -p / -i (or the long ones)
local QUIET = { mkdir = "v", rmdir = "v", touch = "", chmod = "vc", ln = "v", cp = "v", mv = "v", rm = "v", sleep = "",
  ["true"] = "", ["false"] = "" }
local QUIET_GIT = { add = true, mv = true, restore = true, switch = true }
local GIT_LOUD = { ["--verbose"] = true, ["--dry-run"] = true, ["--patch"] = true, ["--interactive"] = true }

local function base(name) return (name:match("([^/]+)$") or name) end
local function redirect(by) return type(by) == "string" and (by:sub(1, 1) == ">" or by:sub(1, 2) == "&>") end

-- a shell item that reads its script from stdin: no -c (also -lc, -ec ...), no script file (or the script file is
-- /dev/stdin), or -s (bash -s -- arg: the words are its $1...); not --version / --help (they run nothing). Also
-- source /dev/stdin and . /dev/stdin.
local function stdin_shell(r)
  local nm, a, k, s_flag = base(tostring(r.name)), r.args or {}, 1, false
  if nm == "source" or nm == "." then return STDIN_FILE[a[1] or ""] == true end
  if not SHELLS[nm] then return false end
  while a[k] do
    local x = a[k]
    if SHELL_NO_RUN[x] then return false end
    if x == "--" or x == "-" then return s_flag or a[k + 1] == nil or STDIN_FILE[a[k + 1]] == true end
    if x:sub(1, 1) ~= "-" and x:sub(1, 1) ~= "+" then return s_flag or STDIN_FILE[x] == true end   -- a script file
    if x:match("^%-[^-]") and x:find("c") then return false end
    if x:match("^%-[^-]") and x:find("s") then s_flag = true end
    if SHELL_OPT_ARG[x] then k = k + 1 end
    k = k + 1
  end
  return true
end

-- a program that never writes the text of a redirection (it prints nothing on stdout)
local function quiet(nm, a)
  if nm == "git" then
    local i = 1
    while a[i] and a[i]:sub(1, 1) == "-" do i = i + ((a[i] == "-C" or a[i] == "-c") and 2 or 1) end
    if not QUIET_GIT[a[i] or ""] then return false end
    for j = i + 1, #a do
      local x = a[j]
      if x == "--" then break end
      if GIT_LOUD[x] or (x:match("^%-[^-]") and x:find("[vnpi]")) then return false end
    end
    return true
  end
  local loud = QUIET[nm]
  if not loud then return false end
  for _, x in ipairs(a) do
    if x == "--verbose" or (x == "--changes" and loud:find("c")) or (loud ~= "" and x:match("^%-[^-]") and x:find("[" .. loud .. "]")) then return false end
  end
  return true
end

-- where a path is -> "repo", "scratch", "else", or "unknown", text
local function where(p, s)
  local kind, q, inner = view.place(p, s)
  if kind == "unknown" then return "unknown", p .. " (" .. q .. ")" end
  if view.under_any(kind, q, inner, A.SCRATCH, s) then return "scratch", q end
  if view.under_any(kind, q, inner, A.REPOS, s) then return "repo", q end
  local maybe = view.home_guess(kind, q, inner, A.REPOS, s)
  if maybe then return "unknown", q .. " (the home is not known: it may be under " .. maybe .. ")" end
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
    if r["in"] == nil and not CONTENT[nm] and not stdin_shell(r) and not quiet(nm, r.args or {}) then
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
      elseif type(r.at) == "number" and r.at > 1 then
        -- the view does not say in which folder a program ran: a cd before it (cd ~/repo/aos && bash <<EOF) is not seen
        unsure[#unsure + 1] = r.word .. " reads its commands from stdin; the cwd " .. q .. " is outside the repo, but the "
          .. "command has words before it (a cd?) and the view does not say in which folder it ran"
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
