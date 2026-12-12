-- aos.lua: write an aos folder as a Lua table and build it for real (aos.dir, file, exec, cmd, link, copy, meta, tool, agent with tracks; build, show, json); pure Lua, runs on lua 5.1, 5.4, 5.5 and luajit.
--
--   local aos = require "aos"
--   aos.build(aos.dir{ ["hello.txt"] = "hi\n", bin = { run = aos.cmd "echo hi" } }, "out")
--
-- No outside Lua modules: folders, links, modes and copies are made by mkdir, ln, chmod, cp and rm, run by sh from a
-- script this module writes; every string given to sh is single-quoted. File contents are written by io.open.
-- Errors: error() with one English line, "aos: <what>: <why>" (no Lua position in front).

local M = {}
M.version = "0.1.0"
M.MARKER = ".aos-lua-built"           -- the file aos.build puts at the root of what it builds (force only replaces these)
M.MARKER_TEXT = "built by aos.lua; aos.build with force = true may replace this folder\n"

local function fail(msg) error("aos: " .. msg, 0) end

-- ---------- nodes ----------

local FILE, LINK, COPY, DIR, META = {}, {}, {}, {}, {}
local KINDOF = { [FILE] = "file", [LINK] = "link", [COPY] = "copy", [DIR] = "dir", [META] = "meta" }
local ARRAY, OBJECT = {}, {}          -- JSON tags (aos.array, aos.object)
DIR.__index = DIR

local function kind(v)
  if type(v) ~= "table" then return nil end
  return KINDOF[getmetatable(v)]
end
M.kind = kind

local function has_ctl(s) return s:find("[%z\1-\31\127]") ~= nil end

-- check one file name: not empty, not . or .., no / or NUL or other control character, at most 255 bytes
local function chkname(name, where)
  if type(name) ~= "string" then fail(where .. ": a name must be a string, not a " .. type(name)) end
  if name == "" then fail(where .. ": empty name") end
  if name == "." or name == ".." then fail(where .. ": the name " .. name .. " is not allowed") end
  if name:find("/", 1, true) then fail(where .. ": the name " .. name .. " has a /") end
  if name:find("%z") then fail(where .. ": a name has a NUL byte") end
  if has_ctl(name) then fail(where .. ": the name " .. name:gsub("[%c]", "?") .. " has a control character (newline, tab...)") end
  if #name > 255 then fail(where .. ": the name is " .. #name .. " bytes long, at most 255") end
end

local function onekeys(t, allowed, who)
  for k in pairs(t) do
    if not allowed[k] then fail(who .. ": unknown key " .. tostring(k)) end
  end
end

local function set(list) local s = {} for _, k in ipairs(list) do s[k] = true end return s end

local function chkmode(mode, who)
  if type(mode) ~= "string" or not mode:match("^0?[0-7][0-7][0-7]$") then
    fail(who .. ": mode must be a string of octal digits like \"0644\" or \"755\" (at most 0777), not " .. tostring(mode))
  end
  return (#mode == 3) and ("0" .. mode) or mode
end

local function mkfile(text, mode) return setmetatable({ text = text, mode = mode }, FILE) end

-- aos.file("text") or aos.file{ text = ..., mode = "0600" }: a plain file (0644 unless mode says otherwise)
function M.file(a)
  if type(a) == "string" then return mkfile(a, "0644") end
  if type(a) ~= "table" or kind(a) then fail("aos.file needs a string or { text = ..., mode = ... }") end
  onekeys(a, set { "text", "mode" }, "aos.file")
  if type(a.text) ~= "string" then fail("aos.file: text must be a string") end
  return mkfile(a.text, a.mode and chkmode(a.mode, "aos.file") or "0644")
end

-- aos.exec("#!/bin/sh\n...") or aos.exec{ text = ..., mode = "0700" }: an executable file (0755 unless mode says)
function M.exec(a)
  if type(a) == "string" then return mkfile(a, "0755") end
  if type(a) ~= "table" or kind(a) then fail("aos.exec needs a string or { text = ..., mode = ... }") end
  onekeys(a, set { "text", "mode" }, "aos.exec")
  if type(a.text) ~= "string" then fail("aos.exec: text must be a string") end
  return mkfile(a.text, a.mode and chkmode(a.mode, "aos.exec") or "0755")
end

local function q(s) return "'" .. s:gsub("'", "'\\''") .. "'" end
M.quote = q

-- aos.cmd("python3 /x/run.py --fast") or aos.cmd{ "python3", "/x y/run.py" }: a one-line command as a small sh script
-- (#!/bin/sh, exec <command> "$@"), 0755. A string is sh as it is (you quote inside it); a list is an argv, each
-- word quoted here.
function M.cmd(a)
  local line
  if type(a) == "string" then
    if a:match("^%s*$") then fail("aos.cmd: empty command") end
    if a:find("[\r\n%z]") then fail("aos.cmd: the command must be one line") end
    line = a
  elseif type(a) == "table" and not kind(a) then
    if #a == 0 then fail("aos.cmd: empty argv") end
    local w = {}
    for i = 1, #a do
      if type(a[i]) ~= "string" then fail("aos.cmd: argv item " .. i .. " is not a string") end
      if a[i]:find("%z") then fail("aos.cmd: argv item " .. i .. " has a NUL byte") end
      w[i] = q(a[i])
    end
    for k in pairs(a) do
      if type(k) ~= "number" or k < 1 or k > #a or k % 1 ~= 0 then fail("aos.cmd: the argv list has a key " .. tostring(k)) end
    end
    line = table.concat(w, " ")
  else
    fail("aos.cmd needs a string (one sh line) or a list of words")
  end
  return mkfile("#!/bin/sh\nexec " .. line .. ' "$@"\n', "0755")
end

-- aos.link(target): a symbolic link; the target is written as given (not resolved, not checked)
function M.link(target)
  if type(target) ~= "string" or target == "" then fail("aos.link needs a non-empty string") end
  if has_ctl(target) then fail("aos.link: the target " .. target:gsub("%c", "?") .. " has a control character") end
  return setmetatable({ target = target }, LINK)
end

-- aos.copy(path): copy an existing file or folder (modes kept; a link given as the source is followed, links inside
-- a copied folder stay links with the same target). A relative path is from aos.here (aos-lua sets it to the folder
-- of the .lua file) or else the current folder; it is made absolute now.
function M.copy(src)
  if type(src) ~= "string" or src == "" then fail("aos.copy needs a non-empty path") end
  if src:find("%z") then fail("aos.copy: the path has a NUL byte") end
  if src:sub(1, 1) ~= "/" then src = (M.here or ".") .. "/" .. src end
  return setmetatable({ src = src }, COPY)
end

-- ---------- JSON ----------

M.null = setmetatable({}, { __tostring = function() return "null" end })
function M.array(t) return setmetatable(t or {}, ARRAY) end
function M.object(t) return setmetatable(t or {}, OBJECT) end

local ESC = { ['"'] = '\\"', ["\\"] = "\\\\", ["\b"] = "\\b", ["\f"] = "\\f", ["\n"] = "\\n", ["\r"] = "\\r", ["\t"] = "\\t" }
local function jstr(s)
  return '"' .. s:gsub('[%z\1-\31"\\]', function(c) return ESC[c] or string.format("\\u%04x", c:byte()) end) .. '"'
end

-- a number as text: integers without ".0", others the shortest form that reads back the same. Beyond -2^53..2^53
-- refused: lua 5.1 and luajit hold every number as a double, so such integers would not come out the same on every Lua
local function numtext(n, where)
  if n ~= n or n == math.huge or n == -math.huge then fail(where .. ": JSON has no NaN or infinity") end
  if n > 2 ^ 53 or n < -2 ^ 53 then
    fail(where .. ": " .. string.format("%.17g", n) .. " is beyond 2^53, which lua 5.1 and luajit cannot hold exactly; write it as a string")
  end
  if n % 1 == 0 then return string.format("%d", n) end
  for p = 14, 17 do
    local s = string.format("%." .. p .. "g", n)
    if tonumber(s) == n then return s end
  end
  return string.format("%.17g", n)
end
M.numtext = function(n) return numtext(n, "number") end

local function encode(v, where, seen)
  local t = type(v)
  if v == nil or v == M.null then return "null" end
  if t == "string" then return jstr(v) end
  if t == "number" then return numtext(v, where) end
  if t == "boolean" then return tostring(v) end
  if t ~= "table" then fail(where .. ": JSON cannot hold a " .. t) end
  local mt = getmetatable(v)
  if KINDOF[mt] then fail(where .. ": a folder or file node cannot go inside JSON") end
  if mt ~= nil and mt ~= ARRAY and mt ~= OBJECT then fail(where .. ": a table with a metatable cannot go inside JSON") end
  if seen[v] then fail(where .. ": the table contains itself") end
  seen[v] = true
  local n, nstr, nnum = #v, 0, 0
  for k in pairs(v) do
    if type(k) == "string" then nstr = nstr + 1
    elseif type(k) == "number" and k >= 1 and k <= n and k % 1 == 0 then nnum = nnum + 1
    else fail(where .. ": a JSON key must be a string (or 1..n for a list), not " .. tostring(k)) end
  end
  local out = {}
  local isarr = (mt == ARRAY) or (mt ~= OBJECT and nnum > 0)
  if isarr then
    if nstr > 0 then fail(where .. ": a table with both list items and string keys") end
    if nnum ~= n then fail(where .. ": a list with holes") end
    for i = 1, n do out[i] = encode(v[i], where .. "/" .. (i - 1), seen) end
    seen[v] = nil
    return "[" .. table.concat(out, ", ") .. "]"
  end
  if nnum > 0 then fail(where .. ": aos.object with list items") end
  local keys = {}
  for k in pairs(v) do keys[#keys + 1] = k end
  table.sort(keys)
  for i = 1, #keys do out[i] = jstr(keys[i]) .. ": " .. encode(v[keys[i]], where .. "/" .. keys[i], seen) end
  seen[v] = nil
  return "{" .. table.concat(out, ", ") .. "}"
end

-- aos.json(value): one line of JSON (keys sorted, ", " and ": " between, no newline at the end). An empty table is
-- {}; use aos.array{} for []. Other bytes than control characters, " and \ are written as they are (UTF-8 stays UTF-8).
function M.json(v) return encode(v, "#", {}) end

-- ---------- folders ----------

local conv

local function newdir() return setmetatable({ e = {} }, DIR) end

-- put one entry into a dir node; a meta node puts .aosm and meta.json; a tool node may come without a name (its tool name)
local function put(d, name, child, where)
  if kind(child) == "meta" then
    if name ~= nil then fail(where .. ": aos.meta goes in a folder without a name (it writes .aosm and meta.json)") end
    put(d, ".aosm", mkfile('{"meta": "meta.json"}\n', "0644"), where)
    put(d, "meta.json", mkfile(child.text, "0644"), where)
    return
  end
  if name == nil then
    if kind(child) == "dir" and child.toolname then name = child.toolname
    else fail(where .. ": an item without a name must be aos.meta{...} or aos.tool{...}") end
  end
  chkname(name, where)
  if d.e[name] ~= nil then fail(where .. ": " .. name .. " is there twice") end
  d.e[name] = child
end

conv = function(v, where)
  local t = type(v)
  if t == "string" then return mkfile(v, "0644") end
  if kind(v) then return v end
  if t == "table" and getmetatable(v) == nil then return M.dir(v, where) end
  fail(where .. ": cannot make a file or folder from a " .. (t == "table" and "table with a metatable" or t))
end

-- aos.dir{ name = content, ... }: a folder. Content: a string (a file, the bytes as given), aos.file/exec/cmd/link/copy,
-- aos.dir or a plain table (a sub-folder). Items without a name: aos.meta{...}, aos.tool{...}.
function M.dir(t, where)
  where = where or "aos.dir"
  if t == nil then t = {} end
  if type(t) ~= "table" or kind(t) then fail(where .. ": aos.dir needs a plain table") end
  local d = newdir()
  local keys = {}
  for k in pairs(t) do
    if type(k) == "string" then keys[#keys + 1] = k
    elseif not (type(k) == "number" and k >= 1 and k <= #t and k % 1 == 0) then fail(where .. ": a key must be a name, not " .. tostring(k)) end
  end
  table.sort(keys)
  for _, k in ipairs(keys) do
    chkname(k, where)
    put(d, k, conv(t[k], where .. "/" .. k), where)
  end
  for i = 1, #t do
    local v = t[i]
    if not (kind(v) == "meta" or (kind(v) == "dir" and v.toolname)) then
      fail(where .. ": item " .. i .. " has no name (only aos.meta{...} and aos.tool{...} go in without one)")
    end
    put(d, nil, v, where)
  end
  return d
end

-- d:add("a/b/name", content): add one entry at a path below d (missing folders are made); refuses a name already there
function DIR:add(path, content)
  if type(path) ~= "string" or path == "" then fail("add: the path must be a non-empty string") end
  local parts = {}
  for p in (path .. "/"):gmatch("([^/]*)/") do parts[#parts + 1] = p end
  local d = self
  for i = 1, #parts - 1 do
    chkname(parts[i], "add " .. path)
    local c = d.e[parts[i]]
    if c == nil then c = newdir(); d.e[parts[i]] = c
    elseif kind(c) ~= "dir" then fail("add " .. path .. ": " .. parts[i] .. " is there and is not a folder") end
    d = c
  end
  if kind(content) == "meta" then
    if parts[#parts] ~= "" then
      local c = d.e[parts[#parts]]
      chkname(parts[#parts], "add " .. path)
      if c == nil then c = newdir(); d.e[parts[#parts]] = c elseif kind(c) ~= "dir" then fail("add " .. path .. ": not a folder") end
      d = c
    end
    put(d, nil, content, "add " .. path)
    return self
  end
  local name = parts[#parts]
  chkname(name, "add " .. path)
  if d.e[name] ~= nil then fail("add " .. path .. ": " .. name .. " is already there") end
  d.e[name] = conv(content, "add " .. path)
  return self
end

-- d:get("a/b"): the node at a path below d, or nil
function DIR:get(path)
  local d = self
  for p in path:gmatch("[^/]+") do
    if kind(d) ~= "dir" then return nil end
    d = d.e[p]
    if d == nil then return nil end
  end
  return d
end

-- aos.meta{ ext = { ... } }: .aosm ({"meta": "meta.json"}, ext-common rule 5) and meta.json with this JSON object
function M.meta(t)
  if type(t) ~= "table" or kind(t) then fail("aos.meta needs a table (the meta.json object)") end
  local text = encode(M.object(t), "aos.meta", {})
  setmetatable(t, nil)
  return setmetatable({ text = text .. "\n" }, META)
end

-- the .exec slot (a tool's .exec, a track's .exec, a track's when program): a node, or a string = script text with #!
local function prog(v, who)
  if type(v) == "string" then
    if v:sub(1, 2) ~= "#!" then
      fail(who .. ": a program given as a string is the script itself and must start with #! " ..
        "(for a file use aos.copy(path) or aos.link(path); for one command aos.cmd \"...\")")
    end
    return mkfile(v, "0755")
  end
  local k = kind(v)
  if k == "file" or k == "link" or k == "copy" then return v end
  fail(who .. ": needs aos.exec, aos.cmd, aos.link, aos.copy or a #! script string, not a " .. (k or type(v)))
end

-- aos.tool{ name, description, input, exec }: a tool folder (tooldef rule 1): .exec + tooldef.json
function M.tool(t)
  if type(t) ~= "table" or kind(t) then fail("aos.tool needs a table") end
  onekeys(t, set { "name", "description", "input", "exec" }, "aos.tool")
  local n = t.name
  if type(n) ~= "string" or not n:match("^[A-Za-z0-9_-]+$") or #n > 64 then
    fail("aos.tool: name must be 1-64 English letters, digits, _ or - (tooldef rule 1), not " .. tostring(n))
  end
  local who = "aos.tool " .. n
  if t.description ~= nil and type(t.description) ~= "string" then fail(who .. ": description must be a string") end
  if t.exec == nil then fail(who .. ": exec is missing") end
  local input = t.input
  if input == nil then input = { type = "object", properties = {} } end
  if type(input) ~= "table" or kind(input) then fail(who .. ": input must be a table (the JSON Schema)") end
  local def = encode({ name = n, description = t.description or "", inputSchema = input }, who .. " tooldef.json", {})
  local d = newdir()
  d.toolname = n
  d.e[".exec"] = prog(t.exec, who .. ": exec")
  d.e["tooldef.json"] = mkfile(def .. "\n", "0644")
  return d
end

-- ---------- agent source folders ----------

-- aos.runtime{ runtime = ... }: the folder of the agent program (agent-src, fake-llm, tracks-llm...): runtime if given
-- (absolute), else $AOS_HOME/lib/agent-1207; else an error
function M.runtime(t)
  local r = t and t.runtime
  if r == nil then
    local h = os.getenv("AOS_HOME")
    if h == nil or h == "" then
      fail("aos.agent: no runtime: give runtime = \"<AOS_HOME>/lib/agent-1207\" (the folder holding agent-src) or set AOS_HOME")
    end
    r = h:gsub("/+$", "") .. "/lib/agent-1207"
  end
  if type(r) ~= "string" or r:sub(1, 1) ~= "/" then fail("aos.agent: runtime must be an absolute path, not " .. tostring(r)) end
  if has_ctl(r) then fail("aos.agent: runtime has a control character") end
  return (r:gsub("(.)/+$", "%1"))
end

local function strlist(v, who)
  if type(v) ~= "table" or kind(v) then fail(who .. " must be a list of names") end
  local out = {}
  for k in pairs(v) do
    if type(k) ~= "number" or k < 1 or k > #v or k % 1 ~= 0 then fail(who .. " must be a list of names") end
  end
  for i = 1, #v do
    if type(v[i]) ~= "string" or v[i] == "" then fail(who .. ": item " .. i .. " is not a name") end
    out[i] = v[i]
  end
  return M.array(out)
end

local function oneline(v, who)
  if type(v) ~= "string" or v:match("^%s*$") then fail(who .. " must be a non-empty one-line string") end
  if v:find("[\r\n%z]") then fail(who .. " must be one line") end
  return v
end

local function posnum(v, who, zero_ok)
  if type(v) ~= "number" or v ~= v or v == math.huge or v == -math.huge or v < 0 or (v == 0 and not zero_ok) then
    fail(who .. " must be a finite " .. (zero_ok and "non-negative" or "positive") .. " number, not " .. tostring(v))
  end
  return numtext(v, who)
end

-- a tool or hook given as a string is a link to that path (a tool or hook already somewhere), named by its last part
local function linkish(v, who)
  if type(v) == "string" then return M.link(v) end
  local k = kind(v)
  if k then return v end
  fail(who .. ": needs a path (a link to it), aos.tool, aos.exec, aos.cmd, aos.link or aos.copy")
end

local function basename(p) return (p:gsub("/+$", ""):match("([^/]+)$")) end

-- aos.agent{ name, system, llm, tools, hooks, llm_timeout, domains, ext, pick, runtime }: an agent source folder
-- (agent-src rules 4, 7). Returns a folder node; a:add(...) adds more, a:track{...} adds a track.
function M.agent(t)
  if type(t) ~= "table" or kind(t) then fail("aos.agent needs a table") end
  onekeys(t, set { "name", "system", "llm", "tools", "hooks", "llm_timeout", "domains", "ext", "pick", "runtime", "tracks_llm" }, "aos.agent")
  local who = "aos.agent" .. (type(t.name) == "string" and (" " .. t.name) or "")
  if t.name ~= nil and type(t.name) ~= "string" then fail("aos.agent: name must be a string") end
  local rt = M.runtime(t)
  local d = newdir()
  d.agent = { who = who, runtime = rt, tracks = {} }
  d.e[".exec"] = M.link(rt .. "/agent-src")
  put(d, nil, M.meta { ext = strlist(t.domains or { "agent" }, who .. ": domains") }, who)
  local ag = newdir()
  d.e.agent = ag
  if t.ext ~= nil then
    d.agent.ext = strlist(t.ext, who .. ": ext")
    for _, e in ipairs(d.agent.ext) do
      if e == "tracks" then fail(who .. ": ext: do not list tracks (the agent does not know it and warns; tracks-llm in agent/llm is what makes it)") end
    end
  end
  if t.tracks_llm ~= nil then
    local o = t.tracks_llm
    if type(o) ~= "table" or kind(o) then fail(who .. ": tracks_llm must be { seed = N, when_timeout = S, run_timeout = S }") end
    onekeys(o, set { "seed", "when_timeout", "run_timeout" }, who .. ": tracks_llm")
    local w = {}
    if o.seed ~= nil then
      if type(o.seed) ~= "number" or o.seed % 1 ~= 0 or o.seed < 0 or o.seed > 2 ^ 53 then fail(who .. ": tracks_llm.seed must be a whole number 0..2^53") end
      w[#w + 1] = "--seed " .. numtext(o.seed, who)
    end
    if o.when_timeout ~= nil then w[#w + 1] = "--when-timeout " .. posnum(o.when_timeout, who .. ": tracks_llm.when_timeout") end
    if o.run_timeout ~= nil then w[#w + 1] = "--run-timeout " .. posnum(o.run_timeout, who .. ": tracks_llm.run_timeout") end
    d.agent.tlopts = table.concat(w, " ")
  end
  if t.system ~= nil then
    if type(t.system) ~= "string" then fail(who .. ": system must be a string") end
    ag.e["system.md"] = mkfile(t.system, "0644")
  end
  if t.llm ~= nil then d.agent.llm = oneline(t.llm, who .. ": llm") end
  if t.llm_timeout ~= nil then ag.e["llm-timeout"] = mkfile(posnum(t.llm_timeout, who .. ": llm_timeout") .. "\n", "0644") end
  local pick = t.pick or "priority"
  if pick ~= "priority" and pick ~= "random" then fail(who .. ": pick must be \"priority\" or \"random\", not " .. tostring(pick)) end
  d.agent.pick = pick
  if t.tools ~= nil then
    if type(t.tools) ~= "table" or kind(t.tools) then fail(who .. ": tools must be a table") end
    local td = newdir()
    ag.e.tools = td
    local keys = {}
    for k in pairs(t.tools) do if type(k) == "string" then keys[#keys + 1] = k end end
    table.sort(keys)
    for _, k in ipairs(keys) do put(td, k, linkish(t.tools[k], who .. ": tools." .. k), who .. ": tools") end
    for i = 1, #t.tools do
      local v = t.tools[i]
      local name
      if type(v) == "string" then name = basename(v)
      elseif kind(v) == "dir" and v.toolname then name = v.toolname
      else fail(who .. ": tools item " .. i .. " needs a name: give a path or aos.tool, or put it as name = ...") end
      put(td, name, linkish(v, who .. ": tools item " .. i), who .. ": tools")
    end
  end
  if t.hooks ~= nil then
    if type(t.hooks) ~= "table" or kind(t.hooks) then fail(who .. ": hooks must be { event = { notify = {...}, blockable = {...} } }") end
    local hd = newdir()
    ag.e.hooks = hd
    for ev, kinds in pairs(t.hooks) do
      chkname(ev, who .. ": hooks")
      if type(kinds) ~= "table" or kind(kinds) then fail(who .. ": hooks." .. ev .. " must be { notify = {...}, blockable = {...} }") end
      local ed = newdir()
      hd.e[ev] = ed
      for kk, hs in pairs(kinds) do
        if kk ~= "notify" and kk ~= "blockable" then fail(who .. ": hooks." .. ev .. ": " .. tostring(kk) .. " is not notify or blockable") end
        if type(hs) ~= "table" or kind(hs) then fail(who .. ": hooks." .. ev .. "." .. kk .. " must be { name = program }") end
        local kd = newdir()
        ed.e[kk] = kd
        for hn, h in pairs(hs) do
          local w = who .. ": hooks." .. ev .. "." .. kk
          local name = hn
          if type(hn) == "number" then
            if type(h) ~= "string" then fail(w .. ": item " .. hn .. " needs a name") end
            name = basename(h)
          end
          if type(h) == "string" and type(hn) == "string" then h = M.link(h)
          elseif type(h) ~= "string" then h = prog(h, w .. "." .. tostring(name)) end
          put(kd, name, linkish(h, w), w)
        end
      end
    end
  end
  return d
end

local TRACK_KEYS = set { "name", "weight", "when", "when_exec", "step", "run", "llm", "extra" }

-- a:track{ name, weight, when | when_exec, step, run | llm, extra }: agent/tracks/<name>/ (the picker tracks-llm reads it)
function DIR:track(t)
  if not self.agent then fail("track: only an aos.agent folder has tracks") end
  if type(t) ~= "table" or kind(t) then fail("track needs a table") end
  onekeys(t, TRACK_KEYS, "track")
  chkname(t.name, "track")
  local who = "track " .. t.name
  if self.agent.tracks[t.name] then fail(who .. ": a track of that name is already there") end
  local td = newdir()
  td.e.weight = mkfile(posnum(t.weight, who .. ": weight", true) .. "\n", "0644")
  if t.when ~= nil and t.when_exec ~= nil then fail(who .. ": give when (a pattern) or when_exec (a program), not both") end
  if t.when ~= nil then
    if type(t.when) ~= "string" then fail(who .. ": when is a pattern string; a program goes in when_exec") end
    td.e.when = mkfile(oneline(t.when, who .. ": when") .. "\n", "0644")
  end
  if t.when_exec ~= nil then td.e.when = prog(t.when_exec, who .. ": when_exec") end
  if t.step ~= nil then
    if t.step ~= "first" and t.step ~= "any" then fail(who .. ": step must be \"first\" or \"any\", not " .. tostring(t.step)) end
    td.e["when-step"] = mkfile(t.step .. "\n", "0644")
  end
  if (t.run == nil) == (t.llm == nil) then fail(who .. ": give exactly one of run (a program) and llm (one line)") end
  if t.run ~= nil then td.e[".exec"] = prog(t.run, who .. ": run") end
  if t.llm ~= nil then td.e.llm = mkfile(oneline(t.llm, who .. ": llm") .. "\n", "0644") end
  if t.extra ~= nil then
    if type(t.extra) ~= "table" or kind(t.extra) then fail(who .. ": extra must be { name = one line }") end
    local keys = {}
    for k in pairs(t.extra) do
      if type(k) ~= "string" then fail(who .. ": extra: a key must be a name") end
      keys[#keys + 1] = k
    end
    table.sort(keys)
    for _, k in ipairs(keys) do
      chkname(k, who .. ": extra")
      if td.e[k] ~= nil then fail(who .. ": extra: " .. k .. " is already there") end
      local v = t.extra[k]
      if type(v) == "number" then v = numtext(v, who .. ": extra " .. k) end
      td.e[k] = mkfile(oneline(v, who .. ": extra " .. k) .. "\n", "0644")
    end
  end
  self:add("agent/tracks/" .. t.name, td)
  self.agent.tracks[t.name] = true
  return self
end

-- the agent's files that depend on everything added: agent/llm, agent/tracks-llm, agent/tracks/pick, agent/.aosm and
-- agent/meta.json (with tracks the ext list gets llm-self: tracks-llm finds the running agent by AOS_AGENT_SELF). Returns a view (the nodes on
-- the way copied), so the agent node itself does not change.
local function finish_agent(d)
  local A = d.agent
  local ag = d.e.agent
  if kind(ag) ~= "dir" then fail(A.who .. ": agent/ is not a folder") end
  local hastracks = next(A.tracks) ~= nil
  local v = newdir(); for k, c in pairs(d.e) do v.e[k] = c end
  local va = newdir(); for k, c in pairs(ag.e) do va.e[k] = c end
  v.e.agent = va
  local line
  if hastracks then
    if A.llm then
      fail(A.who .. ": llm = ... and tracks together: agent/llm is the track picker; put the model in a track, " ..
        "a:track{ name = \"llm\", weight = 1, llm = \"...\" }")
    end
    line = "tracks-llm" .. ((A.tlopts and A.tlopts ~= "") and (" " .. A.tlopts) or "")
    put(va, "tracks-llm", M.link(A.runtime .. "/tracks-llm"), A.who .. ": agent")
    local tr = va.e.tracks
    local vt = newdir(); for k, c in pairs(tr.e) do vt.e[k] = c end
    va.e.tracks = vt
    put(vt, "pick", mkfile(A.pick .. "\n", "0644"), A.who .. ": agent/tracks")
  else
    if not A.llm then fail(A.who .. ": llm is missing (one line: the llm program and its arguments)") end
    if A.tlopts then fail(A.who .. ": tracks_llm given but no track (a:track{...})") end
    line = A.llm
  end
  local ext = A.ext
  if hastracks then
    ext = M.array {}
    local has = false
    for i, e in ipairs(A.ext or {}) do ext[i] = e; if e == "llm-self" then has = true end end
    if not has then ext[#ext + 1] = "llm-self" end
  end
  if ext then put(va, nil, M.meta { ext = ext }, A.who .. ": agent") end
  put(va, "llm", mkfile(line .. "\n", "0644"), A.who .. ": agent")
  return v
end

-- ---------- flatten, show ----------

-- the list of what gets written, depth first, names sorted: { path, kind = dir|file|link|copy, text, mode, target, src }
local function flatten(root, where)
  local list = {}
  local function walk(n, path)
    if n.agent then n = finish_agent(n) end
    local names = {}
    for k in pairs(n.e) do names[#names + 1] = k end
    table.sort(names)
    for _, name in ipairs(names) do
      local c = n.e[name]
      local p = path == "" and name or (path .. "/" .. name)
      local k = kind(c)
      if k == "dir" then
        list[#list + 1] = { path = p, kind = "dir" }
        walk(c, p)
      elseif k == "file" then list[#list + 1] = { path = p, kind = "file", text = c.text, mode = c.mode }
      elseif k == "link" then list[#list + 1] = { path = p, kind = "link", target = c.target }
      elseif k == "copy" then list[#list + 1] = { path = p, kind = "copy", src = c.src }
      else fail(where .. ": " .. p .. ": not a node") end
    end
  end
  local r = root
  if kind(r) ~= "dir" then
    if type(r) == "table" and getmetatable(r) == nil then r = M.dir(r) else fail(where .. ": needs a folder (aos.dir{...} or a table)") end
  end
  if r.e[M.MARKER] ~= nil then fail(where .. ": " .. M.MARKER .. " at the top is aos.build's own marker file") end
  local top = newdir()
  for k, c in pairs(r.e) do top.e[k] = c end
  top.agent = r.agent
  if top.agent then top.e = finish_agent(r).e; top.agent = nil end
  top.e[M.MARKER] = mkfile(M.MARKER_TEXT, "0644")
  walk(top, "")
  return list
end
M.flatten = flatten

-- aos.show(t): the tree as text, one line an entry: path TAB kind TAB size or link target or copy source
-- (kind dir, file, exec, link, copy; a file mode other than 0644/0755 is a fourth column). Writes nothing.
function M.show(t)
  local out = {}
  for _, e in ipairs(flatten(t, "aos.show")) do
    if e.kind == "dir" then out[#out + 1] = e.path .. "\tdir"
    elseif e.kind == "file" then
      local x = tonumber(e.mode:sub(-3, -3)) % 2 == 1 or tonumber(e.mode:sub(-2, -2)) % 2 == 1 or tonumber(e.mode:sub(-1)) % 2 == 1
      local line = e.path .. "\t" .. (x and "exec" or "file") .. "\t" .. #e.text
      if e.mode ~= "0644" and e.mode ~= "0755" then line = line .. "\t" .. e.mode end
      out[#out + 1] = line
    elseif e.kind == "link" then out[#out + 1] = e.path .. "\tlink\t" .. e.target
    else out[#out + 1] = e.path .. "\tcopy\t" .. e.src end
  end
  return table.concat(out, "\n") .. "\n"
end

-- ---------- build ----------

-- run lines as one sh script (written to a temp file); returns true, or false and what it printed
local function sh(lines)
  local name = os.tmpname()
  local f = io.open(name, "wb")
  if not f then fail("cannot write a temp script " .. name) end
  f:write("set -u\n", table.concat(lines, "\n"), "\necho 'aos-lua: ok'\n")
  f:close()
  local p = io.popen("sh " .. q(name) .. " 2>&1 </dev/null")
  local out = p:read("*a") or ""
  p:close()
  os.remove(name)
  local body, last = out:match("^(.-)\n?([^\n]*)\n$")
  if last == "aos-lua: ok" then return true, body end
  return false, (out:gsub("\n+$", ""):gsub("\n", "; "))
end

local function step(cmd, why) return cmd .. " || { echo " .. q(why) .. "; exit 1; }" end

-- probe(p): "none", "link", "dir" or "other" (a link is "link" whatever it points at)
local function probe(p)
  local ok, out = sh { "if [ -L " .. q(p) .. " ]; then echo link; elif [ -d " .. q(p) .. " ]; then echo dir; " ..
    "elif [ -e " .. q(p) .. " ]; then echo other; else echo none; fi" }
  if not ok then fail("cannot look at " .. p .. ": " .. out) end
  return out
end

local function chunks(list, n)
  local out, cur = {}, {}
  for _, x in ipairs(list) do
    cur[#cur + 1] = x
    if #cur == n then out[#out + 1] = cur; cur = {} end
  end
  if #cur > 0 then out[#out + 1] = cur end
  return out
end

local seeded = false

-- aos.build(t, path[, { force = true }]): write the tree at path; returns path. The path must not be there, unless
-- force is set and it is a folder aos.build made before (it has the marker file .aos-lua-built at its top): then it is
-- replaced as a whole. Everything is written to a temp folder next to path first and renamed into place at the end;
-- on any failure the temp folder is removed and nothing is left.
function M.build(t, path, opts)
  if type(path) ~= "string" or path == "" then fail("aos.build: the path must be a non-empty string") end
  if path:find("%z") then fail("aos.build: the path has a NUL byte") end
  opts = opts or {}
  if type(opts) ~= "table" then fail("aos.build: the third argument must be { force = true|false }") end
  onekeys(opts, set { "force" }, "aos.build")
  local list = flatten(t, "aos.build " .. path)
  if M.dry then
    io.write("# aos.build " .. path .. " (--show: nothing written)\n", M.show(t))
    return path
  end
  local p = path:gsub("(.)/+$", "%1")
  if p:sub(1, 1) ~= "/" then p = "./" .. p end
  local parent, base = p:match("^(.*)/([^/]+)$")
  if parent == "" then parent = "/" end
  if not base or base == "." or base == ".." then fail("aos.build: " .. path .. ": the path must end in a name") end
  if probe(parent) ~= "dir" then fail("aos.build: " .. path .. ": the folder above (" .. parent .. ") is not there") end
  local was = probe(p)
  local replace = false
  if was ~= "none" then
    if not opts.force then fail("aos.build: " .. path .. ": already there (force = true replaces only a folder aos.build made)") end
    if was ~= "dir" then fail("aos.build: " .. path .. ": already there and not a folder (" .. (was == "link" and "a link" or "a file or other non-folder") .. "); force does not replace it") end
    if probe(p .. "/" .. M.MARKER) ~= "other" then
      fail("aos.build: " .. path .. ": already there and has no " .. M.MARKER .. " (not made by aos.build); not replaced")
    end
    replace = true
  end
  -- temp folders of this same target left by a build that was killed (kill -9, power cut): removed when older than an
  -- hour, a real folder (not a link), named exactly .<name>.aos-lua-tmp.NNNNNN (or that + .old), and holding the marker
  -- file or nothing at all; anything else is left alone
  local pre = "." .. base:sub(1, 180) .. ".aos-lua-tmp."
  sh { "for d in " .. q(parent .. "/" .. pre) .. "*; do",
    "  [ -d \"$d\" ] && [ ! -L \"$d\" ] || continue",
    "  case ${d##*/} in " .. q(pre) .. "[0-9][0-9][0-9][0-9][0-9][0-9]|" .. q(pre) .. "[0-9][0-9][0-9][0-9][0-9][0-9].old) ;; *) continue;; esac",
    "  [ -n \"$(find \"$d\" -maxdepth 0 -mmin +60 2>/dev/null)\" ] || continue",
    "  if { [ -f \"$d/" .. M.MARKER .. "\" ] && [ ! -L \"$d/" .. M.MARKER .. "\" ]; } || [ -z \"$(ls -A \"$d\" 2>/dev/null)\" ]; then rm -rf -- \"$d\"; fi",
    "done" }
  if not seeded then math.randomseed(os.time() + math.floor((os.clock() * 1000000) % 1000000)); seeded = true end
  local tmp
  for _ = 1, 20 do
    local c = parent .. "/." .. base:sub(1, 180) .. ".aos-lua-tmp." .. string.format("%06d", math.random(0, 999999))
    local ok = sh { "mkdir -- " .. q(c) .. " 2>/dev/null || exit 1" }
    if ok then tmp = c; break end
    if probe(parent) ~= "dir" then break end
  end
  if not tmp then fail("aos.build: " .. path .. ": cannot make a temp folder in " .. parent .. " (not writable?)") end
  do   -- the marker first, so a temp folder left by a kill is recognised as ours by the next build
    local f = io.open(tmp .. "/" .. M.MARKER, "wb")
    if f then f:write(M.MARKER_TEXT); f:close() end
  end
  local function undo(msg)
    sh { "rm -rf -- " .. q(tmp) }
    fail("aos.build: " .. path .. ": " .. msg)
  end
  -- 1. the folders
  local dirs, lines = {}, {}
  for _, e in ipairs(list) do if e.kind == "dir" then dirs[#dirs + 1] = q(tmp .. "/" .. e.path) end end
  for _, c in ipairs(chunks(dirs, 200)) do lines[#lines + 1] = step("mkdir -- " .. table.concat(c, " "), "cannot make the folders") end
  local ok, out = sh(lines)
  if not ok then undo(out) end
  -- 2. the files
  for _, e in ipairs(list) do
    if e.kind == "file" then
      local f, err = io.open(tmp .. "/" .. e.path, "wb")
      if not f then undo("cannot write " .. e.path .. ": " .. tostring(err)) end
      local w, werr = f:write(e.text)
      f:close()
      if not w then undo("cannot write " .. e.path .. ": " .. tostring(werr)) end
    end
  end
  -- 3. links, copies, modes
  lines = {}
  local bymode = {}
  for _, e in ipairs(list) do
    local dst = tmp .. "/" .. e.path
    if e.kind == "link" then
      lines[#lines + 1] = step("ln -s -- " .. q(e.target) .. " " .. q(dst), "cannot make the link " .. e.path)
    elseif e.kind == "copy" then
      lines[#lines + 1] = step("[ -e " .. q(e.src) .. " ]", "copy source not there: " .. e.src .. " (for " .. e.path .. ")")
      lines[#lines + 1] = step("cp -R -H -p -- " .. q(e.src) .. " " .. q(dst), "cannot copy " .. e.src .. " to " .. e.path)
    elseif e.kind == "file" then
      bymode[e.mode] = bymode[e.mode] or {}
      table.insert(bymode[e.mode], q(dst))
    end
  end
  local modes = {}
  for m in pairs(bymode) do modes[#modes + 1] = m end
  table.sort(modes)
  for _, m in ipairs(modes) do
    for _, c in ipairs(chunks(bymode[m], 200)) do lines[#lines + 1] = step("chmod " .. m .. " -- " .. table.concat(c, " "), "cannot set modes") end
  end
  dirs[#dirs + 1] = q(tmp)
  for _, c in ipairs(chunks(dirs, 200)) do lines[#lines + 1] = step("chmod 0755 -- " .. table.concat(c, " "), "cannot set modes") end
  ok, out = sh(lines)
  if not ok then undo(out) end
  -- 4. into place
  if replace then
    local old = tmp .. ".old"
    local r1, e1 = os.rename(p, old)
    if not r1 then undo("cannot move the old folder away: " .. tostring(e1)) end
    local r2, e2 = os.rename(tmp, p)
    if not r2 then os.rename(old, p); undo("cannot rename into place: " .. tostring(e2)) end
    sh { "rm -rf -- " .. q(old) }
  else
    local r, e = os.rename(tmp, p)
    if not r then undo("cannot rename into place: " .. tostring(e)) end
  end
  return path
end

-- run by aos-lua as a script: lua aos.lua --aos-lua-run HERE SHOW FILE ARGS...: FILE runs with require "aos" giving
-- this module; an error prints one line "aos-lua: <message>" (a traceback only for errors not raised by aos) and exits 1
if select("#", ...) >= 4 and (...) == "--aos-lua-run" then
  local all = { ... }
  package.loaded.aos = M
  M.here, M.dry = all[2], all[3] == "1"
  local file = all[4]
  arg = { [0] = file }
  for i = 5, #all do arg[i - 4] = all[i] end
  local chunk, err = loadfile(file)
  if not chunk then io.stderr:write("aos-lua: ", tostring(err), "\n"); os.exit(1) end
  local ok, e = xpcall(function() local unp = unpack or table.unpack; return chunk(unp(arg, 1, #arg)) end, function(m)
    if type(m) == "string" and m:sub(1, 5) == "aos: " then return m end
    return debug.traceback(tostring(m), 2)
  end)
  if not ok then io.stderr:write("aos-lua: ", tostring(e), "\n"); os.exit(1) end
  os.exit(0)
end

return M
