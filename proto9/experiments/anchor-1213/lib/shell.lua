-- shell.lua: read a bash command line well enough to tell "this word is run as a program" from "this word is data"
-- (an argument, a quoted string, a comment, a here-document fed to cat). Not a full bash parser; what it cannot tell
-- is listed in README.md ("shell 讀不準的地方").
--
-- commands(src) -> list of simple commands in the order bash would start them (a $(...) before the command it sits in;
--   the inside of `bash -c '...'`, `eval '...'` and a here-document fed to bash/sh right after that command). Each:
--   { words = { {text, raw, start, quoted, subst, redir}... },  -- text: quotes removed; start: byte offset (1-based) in src
--     scope = "0" | "0/3" | ...,  -- "0/3" runs in a child of "0" ($(...), ( ... ), bash -c ...)
--     sub = bool,                 -- runs in its own subshell (part of a pipeline, or ended by &): its unset does not
--                                 -- reach the next command
--     ctx = "top"|"subst"|"group"|"sh-c"|"eval"|"heredoc-sh", heredocs = { {body, start, delim}... }, index = k,
--     parent = the bash/sh/eval command whose text this came from (nil at the top) }
-- program(cmd) -> nil (not a program call: for/case header, `command -v x`, empty) or
--   { name = basename, path = word text, word = the word, args = {words after it}, env = {clear_all, unset = {NAME=true},
--     assign = {NAME=value}}, via = {"sudo", "env", ...}, dynamic = bool (the name comes from $(...) or $VAR) }
local M = {}

local META = "[ \t\n;&|()<>]"

local function parse(src, base, scope, ctx, st, out)
  local i, n = 1, #src
  local pending = {}       -- here-documents whose body starts after the next newline
  local parse_list

  local function child()
    st.nscope = st.nscope + 1
    return scope .. "/" .. st.nscope
  end

  local function skip_balanced(open, close)  -- i at the open char; leaves i after the matching close
    local depth = 0
    while i <= n do
      local c = src:sub(i, i)
      if c == "\\" then i = i + 2
      elseif c == "'" then i = (src:find("'", i + 1, true) or n) + 1
      else
        if c == open then depth = depth + 1 elseif c == close then depth = depth - 1 end
        i = i + 1
        if depth == 0 then return end
      end
    end
  end

  local function dollar_paren(sc)  -- i at "$" of "$(": parse the inside as commands; returns the raw text
    local s = i
    if src:sub(i + 2, i + 2) == "(" then i = i + 1; skip_balanced("(", ")"); return src:sub(s, i - 1) end -- $(( ))
    i = i + 2
    parse_list(")", sc or child(), "subst")
    return src:sub(s, i - 1)
  end

  local function backtick()  -- i at "`"
    local s = i
    local j = i + 1
    while j <= n and src:sub(j, j) ~= "`" do j = j + (src:sub(j, j) == "\\" and 2 or 1) end
    local inner = src:sub(i + 1, j - 1)
    local sc = child()
    parse(inner, base + i, sc, "subst", st, out)
    i = j + 1
    return src:sub(s, i - 1)
  end

  local function read_word()
    local start = i
    local buf, quoted, subst = {}, false, false
    while i <= n do
      local c = src:sub(i, i)
      if c:match(META) then break
      elseif c == "\\" then
        if src:sub(i + 1, i + 1) ~= "\n" then buf[#buf + 1] = src:sub(i + 1, i + 1); quoted = true end
        i = i + 2
      elseif c == "'" then
        local j = src:find("'", i + 1, true) or n + 1
        buf[#buf + 1] = src:sub(i + 1, j - 1); quoted = true; i = j + 1
      elseif c == '"' then
        i = i + 1; quoted = true
        while i <= n do
          local d = src:sub(i, i)
          if d == '"' then i = i + 1; break
          elseif d == "\\" then
            local e = src:sub(i + 1, i + 1)
            if e == "\n" then elseif e:match('[$`"\\]') then buf[#buf + 1] = e else buf[#buf + 1] = "\\" .. e end
            i = i + 2
          elseif d == "$" and src:sub(i + 1, i + 1) == "(" then buf[#buf + 1] = dollar_paren(); subst = true
          elseif d == "`" then buf[#buf + 1] = backtick(); subst = true
          else buf[#buf + 1] = d; i = i + 1 end
        end
      elseif c == "$" then
        local d = src:sub(i + 1, i + 1)
        if d == "(" then buf[#buf + 1] = dollar_paren(); subst = true
        elseif d == "{" then local s = i; i = i + 1; skip_balanced("{", "}"); buf[#buf + 1] = src:sub(s, i - 1); subst = true
        elseif d == "'" then  -- $'...' with backslash escapes
          local j = i + 2
          while j <= n and src:sub(j, j) ~= "'" do j = j + (src:sub(j, j) == "\\" and 2 or 1) end
          buf[#buf + 1] = src:sub(i + 2, j - 1); quoted = true; i = j + 1
        elseif d:match("[%a_]") then
          local s, e = src:find("^[%w_]+", i + 1)
          buf[#buf + 1] = src:sub(i, e); subst = true; i = e + 1
        else buf[#buf + 1] = c; i = i + 1 end
      elseif c == "`" then buf[#buf + 1] = backtick(); subst = true
      else
        local j = src:find("[ \t\n;&|()<>\\'\"$`]", i) or n + 1
        buf[#buf + 1] = src:sub(i, j - 1); i = j
      end
    end
    return { text = table.concat(buf), raw = src:sub(start, i - 1), start = base + start, quoted = quoted, subst = subst }
  end

  local function read_heredocs()  -- i just after a newline
    for _, h in ipairs(pending) do
      local bstart = i
      local body_end = n
      while i <= n do
        local e = src:find("\n", i, true) or n + 1
        local line = src:sub(i, e - 1)
        if h.strip then line = line:gsub("^\t+", "") end
        if line == h.delim then body_end = i - 1; i = e + 1; break end
        i = e + 1
        body_end = i - 1
      end
      local hd = h.cmd.heredocs
      hd[#hd + 1] = { body = src:sub(bstart, body_end), start = base + bstart, delim = h.delim }
    end
    pending = {}
  end

  function parse_list(term, sc, cctx)
    local function newcmd() return { words = {}, scope = sc, ctx = cctx, heredocs = {}, sub = false } end
    local cmd, prev_pipe, want = newcmd(), false, nil
    local function finish(sep)
      if #cmd.words > 0 or #cmd.heredocs > 0 then
        cmd.sub = prev_pipe or sep == "|" or sep == "&"
        out[#out + 1] = cmd
      end
      prev_pipe = (sep == "|")
      cmd = newcmd(); want = nil
    end
    while i <= n do
      local c, c2 = src:sub(i, i), src:sub(i + 1, i + 1)
      if c == " " or c == "\t" then i = i + 1
      elseif c == "\\" and c2 == "\n" then i = i + 2
      elseif c == "\n" then finish("\n"); i = i + 1; if #pending > 0 then read_heredocs() end
      elseif c == "#" then i = src:find("\n", i, true) or n + 1
      elseif c == ";" then finish(";"); i = i + (c2 == ";" and 2 or 1)
      elseif c == "&" and c2 == "&" then finish("&&"); i = i + 2
      elseif c == "&" and c2 == ">" then i = i + 2; if src:sub(i, i) == ">" then i = i + 1 end; want = "redir"
      elseif c == "&" then finish("&"); i = i + 1
      elseif c == "|" and c2 == "|" then finish("||"); i = i + 2
      elseif c == "|" then finish("|"); i = i + (c2 == "&" and 2 or 1)
      elseif c == "(" then
        i = i + 1
        if #cmd.words == 0 then parse_list(")", child(), "group") end   -- ( ... ) subshell; f() is skipped
      elseif c == ")" then
        i = i + 1
        if term == ")" then finish(")"); return end                     -- else a case pattern: ignored
      elseif c == "<" or c == ">" then
        local op = src:match("^[<>][<>&|]?[-<]?", i)
        if op:sub(1, 3) == "<<<" then op = "<<<" elseif op:sub(1, 2) == "<<" then op = op:sub(1, 2) .. (op:sub(3, 3) == "-" and "-" or "") end
        if op:sub(1, 2) == ">&" or op:sub(1, 2) == "<&" then op = op:sub(1, 2) end
        i = i + #op
        want = (op == "<<" or op == "<<-") and op or "redir"
      else
        local w = read_word()
        if w.raw:match("^%d+$") and not w.quoted and src:sub(i, i):match("[<>]") then
          -- an fd number in front of a redirection (2>&1): not a word
        elseif want == "<<" or want == "<<-" then
          w.redir = true; cmd.words[#cmd.words + 1] = w
          pending[#pending + 1] = { delim = w.text, strip = (want == "<<-"), cmd = cmd }
          want = nil
        else
          if want then w.redir = true; want = nil end
          cmd.words[#cmd.words + 1] = w
        end
      end
    end
    finish("eof")
  end

  parse_list(nil, scope, ctx)
  return out
end

-- program resolution -------------------------------------------------------------------------------------------------

local KEYWORD = { ["if"] = 1, ["then"] = 1, ["else"] = 1, ["elif"] = 1, ["do"] = 1, ["while"] = 1, ["until"] = 1,
  ["!"] = 1, ["{"] = 1, ["}"] = 1, ["fi"] = 1, ["done"] = 1, ["esac"] = 1 }
local NOCALL = { ["for"] = 1, ["case"] = 1, ["select"] = 1, ["function"] = 1 }

local function set(s) local t = {}; for w in s:gmatch("%S+") do t[w] = true end; return t end
-- wrapper programs: they run the rest of their words as a command. arg = options that take the next word as value.
local WRAP = {
  sudo = { arg = set("-u -g -p -C -h -U -r -t -D -R") }, doas = { arg = set("-u -C") },
  env = { arg = set("-u -C -S"), env = true }, timeout = { arg = set("-k -s"), extra = 1 },
  nohup = {}, exec = { arg = set("-a") }, builtin = {}, nice = { arg = set("-n") }, ionice = { arg = set("-c -n -p") },
  setsid = {}, stdbuf = { arg = set("-i -o -e") }, unbuffer = {}, chronic = {}, ["time"] = { arg = set("-f -o") },
  command = { stop = set("-v -V") }, xargs = { arg = set("-I -n -P -d -L -s -E -a") }, watch = { arg = set("-n -d") },
}

local function basename(p) return (p:match("([^/]*)$")) end
M.basename = basename

function M.program(cmd)
  local words = {}
  for _, w in ipairs(cmd.words) do if not w.redir then words[#words + 1] = w end end
  local env = { clear_all = false, unset = {}, assign = {} }
  local via = {}
  local k = 1
  while k <= #words do
    local w = words[k]
    local t = w.text
    if not w.quoted and KEYWORD[t] then k = k + 1
    elseif not w.quoted and NOCALL[t] then return nil
    elseif w.raw:match("^[%a_][%w_]*=") then env.assign[w.raw:match("^([%a_][%w_]*)=")] = w.text:match("=(.*)$"); k = k + 1
    else
      local b = basename(t)
      local wr = not w.subst and WRAP[b]
      if not wr then
        local args = {}
        for j = k + 1, #words do args[#args + 1] = words[j] end
        return { name = b, path = t, word = w, args = args, env = env, via = via, dynamic = w.subst or nil }
      end
      via[#via + 1] = b
      k = k + 1
      while k <= #words do                                   -- the wrapper's own options
        local o = words[k].text
        if wr.stop and wr.stop[o] then return nil end
        if wr.env and (o == "-i" or o == "-" or o == "--ignore-environment") then env.clear_all = true; k = k + 1
        elseif wr.env and o == "-u" and words[k + 1] then env.unset[words[k + 1].text] = true; k = k + 2
        elseif wr.env and o:match("^%-%-unset=") then env.unset[o:match("=(.*)")] = true; k = k + 1
        elseif wr.env and o:match("^%-u.") then env.unset[o:sub(3)] = true; k = k + 1
        elseif wr.env and o:match("^[%a_][%w_]*=") then env.assign[o:match("^([%a_][%w_]*)=")] = o:match("=(.*)$"); k = k + 1
        elseif o == "--" then k = k + 1; break
        elseif o:sub(1, 1) == "-" and #o > 1 then k = k + ((wr.arg and wr.arg[o]) and 2 or 1)
        else break end
      end
      k = k + (wr.extra or 0)                                 -- timeout's DURATION
      if k > #words then                                      -- `env` alone, `nohup` alone: the wrapper itself runs
        return { name = b, path = t, word = w, args = {}, env = env, via = via }
      end
    end
  end
  return nil
end

-- commands ------------------------------------------------------------------------------------------------------------

local SHELLS = set("bash sh zsh dash ksh")

local function expand(list, st, out)
  for _, cmd in ipairs(list) do
    out[#out + 1] = cmd
    local p = M.program(cmd)
    local inner, ibase, ictx
    if p and not p.dynamic and SHELLS[p.name] then
      local script_given = false
      for j, a in ipairs(p.args) do
        if a.text:match("^%-[%a]*c[%a]*$") then
          local s = p.args[j + 1]
          if s then inner = s.text; ibase = s.start + ((s.raw:match("^['\"]") and 1) or 0); ictx = "sh-c" end
          break
        elseif a.text:sub(1, 1) ~= "-" then script_given = true; break end
      end
      if not inner and not script_given and cmd.heredocs[1] then
        inner = cmd.heredocs[1].body; ibase = cmd.heredocs[1].start; ictx = "heredoc-sh"
      end
    elseif p and not p.dynamic and p.name == "eval" and p.args[1] then
      local parts = {}
      for _, a in ipairs(p.args) do parts[#parts + 1] = a.text end
      local s = p.args[1]
      inner = table.concat(parts, " "); ibase = s.start + ((s.raw:match("^['\"]") and 1) or 0); ictx = "eval"
    end
    if inner then
      st.nscope = st.nscope + 1
      local sub = parse(inner, ibase - 1, cmd.scope .. "/" .. st.nscope, ictx, st, {})
      for _, c in ipairs(sub) do c.parent = c.parent or cmd end
      expand(sub, st, out)
    end
  end
  return out
end

function M.commands(src)
  local st = { nscope = 0 }
  local list = parse(src, 0, "0", "top", st, {})
  local out = expand(list, st, {})
  for k, c in ipairs(out) do c.index = k end
  return out
end

-- scope rule: what an earlier command did to the environment reaches a later one only when the earlier one ran in
-- the same shell or a parent of it, and not in its own subshell.
function M.reaches(earlier, later)
  if earlier.sub or earlier.index >= later.index then return false end
  local a, b = earlier.scope, later.scope
  return a == b or b:sub(1, #a + 1) == a .. "/"
end

return M
