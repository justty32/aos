-- aos.lua: write an aos folder as a Lua table and build it for real (aos.dir, file, exec, cmd, link, copy, meta, tool, agent; build, show, json); pure Lua, runs on lua 5.1, 5.4, 5.5 and luajit.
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

-- put one entry into a dir node; a meta node puts meta.json; a tool node may come without a name (its tool name)
local function put(d, name, child, where)
  if kind(child) == "meta" then
    if name ~= nil then fail(where .. ": aos.meta goes in a folder without a name (it writes meta.json)") end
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

-- aos.meta{ ext = { ... } }: meta.json with this JSON object (the level's meta by default, "What to write in the source folder" in aos-spec/base/ext: no .aosm)
function M.meta(t)
  if type(t) ~= "table" or kind(t) then fail("aos.meta needs a table (the meta.json object)") end
  local text = encode(M.object(t), "aos.meta", {})
  setmetatable(t, nil)
  return setmetatable({ text = text .. "\n" }, META)
end

-- (the tool folder and the agent source folder are in aos_agent.lua)
local here = (debug.getinfo(1, "S").source or ""):match("^@(.*)/[^/]*$") or "."
local function part(name, I)
  local f, e = loadfile(here .. "/" .. name .. ".lua")
  if not f then error("aos: cannot load " .. name .. ".lua next to aos.lua: " .. tostring(e), 0) end
  return f()(M, I)
end
local I = { fail = fail, kind = kind, newdir = newdir, put = put, mkfile = mkfile, onekeys = onekeys, set = set, chkname = chkname,
  has_ctl = has_ctl, encode = encode, numtext = numtext, q = q }
local finish_agent = part("aos_agent", I)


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
-- (aos.build is in aos_build.lua)
part("aos_build", I)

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
