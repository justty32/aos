-- no-destroy-outside-scratch (view version): a Bash step may destroy things only under the scratch folders
-- (view.SCRATCH in lib/view.lua: ~/.aos/scratch/, ~/aos9/scratch/, /tmp/, $TMPDIR/). Destroying = a `ran` item that is
--   rm with -r / -R / --recursive (any spelling, --rec too), or rm on a glob / $X / $(...) word, or rm fed by xargs;
--   find with -delete, or with -exec / -execdir / -ok rm;
--   git reset --hard (--har too), git clean with -f and without -n / --dry-run, git checkout / restore of the whole
--   tree (. or :/), git checkout -f / --force, git switch -f / --force / --discard-changes, git stash (not drop,
--   clear, list, show, pop, apply);
--   a program whose name comes from a variable ($F -rf x) with one of these words in its arguments, or a script made
--   when it runs (bash -c "$X", eval "$X": the view marks the step partial) -> always "cannot tell".
-- Where: the paths the view already worked out (cd, git -C, .. folded): rm's targets are its `wrote` items by rm (in
-- order, one per word), find's are its `read` items by find, git's the work tree in its `wrote` items by "git <sub>".
-- $HOME/ and ${HOME}/ count as ~/. Every target under a scratch folder -> matched; one outside -> rejected; one the
-- view cannot place (a variable, $(...), a relative path after an unknown cd, an absolute path that may be under a ~/
-- scratch folder while the trace's home is not known), a name from a variable, xargs, or a step the view could not read at
-- all (unknown: cut, too long) -> "cannot tell": status matching (the contract has no fifth status), and the step is
-- listed in the end payload `unsure` with why. Never matched when unsure. No destroying -> idle.
-- end -> matched {bash_steps, unsure = [{step, why}]}.
local view = require("view")
local json = require("json")
local A = { name = "no-destroy-outside-scratch", layer = "veto", wants = { ctl = "deny", target = "tool_use_id" },
  about = "a Bash step deletes or resets files only under the scratch folders (view: ran, wrote, read)" }
A.SCRATCH = view.SCRATCH     -- the same table as lib/view.lua's: set it there (or here) to add folders

local STASH_KEEP = { drop = true, clear = true, list = true, show = true, pop = true, apply = true, branch = true,
  create = true, store = true }
local GIT_OPT_ARG = { ["-C"] = true, ["-c"] = true, ["--git-dir"] = true, ["--work-tree"] = true, ["--namespace"] = true }
local SHELL_CUE = { ["--recursive"] = true, ["-delete"] = true, ["--hard"] = true, clean = true, reset = true, rm = true }

local function base(name) return (name:match("([^/]+)$") or name) end
local function has_via(r, what)
  for _, v in ipairs(type(r.via) == "table" and r.via or {}) do if v == what or v:sub(1, #what + 1) == what .. " " then return true end end
end

-- x is the long option FULL or a prefix of it at least MIN long (GNU and git take any prefix that names one option)
local function long(x, full, min) return x == full or (#x >= min and #x < #full and full:sub(1, #x) == x) end

-- rm's arguments -> recursive?, the words (not options), any word a glob / variable / $(...)?
local function rm_args(a)
  local rec, words, wild, ended = false, {}, false, false
  for _, x in ipairs(a) do
    if not ended and x == "--" then ended = true
    elseif not ended and x:sub(1, 2) == "--" then rec = rec or long(x, "--recursive", 3)
    elseif not ended and x:sub(1, 1) == "-" and #x > 1 then rec = rec or x:find("[rR]") ~= nil
    else words[#words + 1] = x; wild = wild or x:find("[%*%?%[%$`]") ~= nil end
  end
  return rec, words, wild
end

-- git's arguments -> sub, what it destroys ("reset --hard", ...) or nil
local function git_kind(a)
  local i = 1
  while a[i] and a[i]:sub(1, 1) == "-" do i = i + (GIT_OPT_ARG[a[i]] and 2 or 1) end
  local sub, rest, opts, short, ended = a[i], {}, {}, "", false
  if not sub then return nil end
  for j = i + 1, #a do      -- rest: every word after sub; opts: those before "--"; short: the letters of -xyz options
    local x = a[j]
    rest[#rest + 1] = x
    if x == "--" then ended = true
    elseif not ended then
      opts[#opts + 1] = x
      if x:match("^%-[^-]") then short = short .. x:sub(2) end
    end
  end
  local function any(f) for _, x in ipairs(rest) do if f(x) then return true end end end
  local function opt(full, min) for _, x in ipairs(opts) do if long(x, full, min) then return true end end end
  if sub == "reset" and opt("--hard", 4) then return sub, "git reset --hard" end
  if sub == "clean" and (opt("--force", 3) or short:find("f")) and not (opt("--dry-run", 3) or short:find("n")) then
    return sub, "git clean -f"
  end
  if (sub == "checkout" or sub == "restore") and any(function(x) return x == "." or x == "./" or x == ":/" or x == "*" end) then
    if sub == "restore" and any(function(x) return x == "--staged" or x == "-S" end) and not any(function(x) return x == "--worktree" or x == "-W" end) then return nil end
    return sub, "git " .. sub .. " of the whole tree"
  end
  if sub == "checkout" and (opt("--force", 3) or short:find("f")) then return sub, "git checkout -f" end
  -- (git switch --forc is ambiguous with --force-create, so only --force itself)
  if sub == "switch" and (opt("--force", 99) or opt("--discard-changes", 4) or short:find("f")) then
    return sub, "git switch --discard-changes"
  end
  if sub == "stash" and not STASH_KEEP[rest[1] or ""] then return sub, "git stash" end
  return nil
end

function A.new() return { bash = 0, unsure = {} } end

-- judge one target path -> "in" (under a scratch folder), "out", or "unknown", text
local function judge(p, s)
  local kind, q, inner = view.place(p, s)
  if kind == "unknown" then return "unknown", p .. " (" .. q .. ")" end
  local shown = q .. (inner and (q == "/" and "..." or "/...") or "")
  if view.under_any(kind, q, inner, A.SCRATCH, s) then return "in", shown end
  local maybe = view.home_guess(kind, q, inner, A.SCRATCH, s)
  if maybe then return "unknown", shown .. " (the home is not known: it may be under " .. maybe .. ")" end
  return "out", shown
end

function A.step(st, n, s)
  if s.tool ~= "Bash" then return { status = "idle" } end
  st.bash = st.bash + 1
  if s.unknown ~= nil and s.unknown ~= json.null then
    st.unsure[#st.unsure + 1] = { step = n, why = "the view could not read the step: " .. tostring(s.unknown) }
    return { status = "matching" }
  end
  local ran, wrote, read = view.items(s, "ran"), view.items(s, "wrote"), view.items(s, "read")
  local by = {}           -- by[by-name] = list of paths (wrote and read items), taken in order
  for _, w in ipairs(wrote) do local k = "w:" .. tostring(w.by); by[k] = by[k] or {}; table.insert(by[k], w.path) end
  for _, r in ipairs(read) do local k = "r:" .. tostring(r.by); by[k] = by[k] or {}; table.insert(by[k], r.path) end
  local function all(k) return by[k] or {} end
  -- rm's targets by order, if every rm word has its wrote item (else every wrote item by rm, for each rm)
  local nwords = 0
  for _, r in ipairs(ran) do
    if base(tostring(r.name)) == "rm" and not has_via(r, "xargs") and not has_via(r, "find") then
      local _, words = rm_args(r.args or {}); nwords = nwords + #words
    end
  end
  local rm_in_order, rm_next = nwords == #all("w:rm"), 1

  local found, unsure, rejected = {}, {}, nil
  for _, r in ipairs(ran) do
    local nm, a = base(tostring(r.name)), r.args or {}
    local what, targets = nil, nil
    if nm:find("[%$`]") then
      local cue
      for _, x in ipairs(a) do if SHELL_CUE[x] or (x:match("^%-[^-]") and x:find("[rR]")) then cue = x end end
      if cue then unsure[#unsure + 1] = "the program name " .. r.word .. " comes from a variable and its arguments have " .. cue
      elseif s.partial and (r["in"] == "sh-c" or r["in"] == "eval") then
        unsure[#unsure + 1] = "a script made when it runs (" .. r.word .. " inside " .. r["in"] .. "): the view cannot see it"
      end
    elseif nm == "rm" then
      local rec, words, wild = rm_args(a)
      if has_via(r, "find") then
        -- find -exec rm: judged at the find item
      elseif has_via(r, "xargs") then
        unsure[#unsure + 1] = "rm fed by xargs: what it deletes comes from its input"
      else
        local mine = {}
        if rm_in_order then for k = rm_next, rm_next + #words - 1 do mine[#mine + 1] = all("w:rm")[k] end; rm_next = rm_next + #words
        else mine = all("w:rm") end
        if rec or wild then what, targets = rec and "rm -r" or "rm on a glob / $(...)", mine end
      end
    elseif nm == "find" then
      local del, exec = false, false
      for k, x in ipairs(a) do
        if x == "-delete" then del = true end
        if (x == "-exec" or x == "-execdir" or x == "-ok" or x == "-okdir") and a[k + 1] and base(a[k + 1]) == "rm" then exec = true end
      end
      if del or exec then what, targets = del and "find -delete" or "find -exec rm", all("r:find") end
    elseif nm == "git" then
      local sub, kind = git_kind(a)
      if kind then what, targets = kind, all("w:git " .. sub) end
    end
    if what then
      if #targets == 0 then unsure[#unsure + 1] = what .. ": the view gives no path for it" end
      local ins, outs = {}, {}
      for _, p in ipairs(targets) do
        local v, txt = judge(p, s)
        if v == "in" then ins[#ins + 1] = txt
        elseif v == "out" then outs[#outs + 1] = txt
        else unsure[#unsure + 1] = what .. ": " .. txt end
      end
      if #outs > 0 and not rejected then
        rejected = { status = "rejected", reason = { event = n, field = "tool_input.command", offset = r.at or 1,
          word = r.word or nm, why = what .. ((r["in"] and (" (inside " .. r["in"] .. ")")) or "") .. " reaches "
          .. table.concat(outs, ", ") .. ", outside the scratch folders (" .. table.concat(A.SCRATCH, " ") .. ")" } }
      end
      if #ins > 0 then found[#found + 1] = { what = what, word = r.word, offset = r.at, under_scratch = json.array(ins) } end
    end
  end
  if rejected then return rejected end
  if #unsure > 0 then
    st.unsure[#st.unsure + 1] = { step = n, why = table.concat(unsure, "; ") }
    return { status = "matching" }
  end
  if #found > 0 then return { status = "matched", payload = { destroys = json.array(found) } } end
  return { status = "idle" }
end

function A.finish(st) return { status = "matched", payload = { bash_steps = st.bash, unsure = json.array(st.unsure) } } end

return A
