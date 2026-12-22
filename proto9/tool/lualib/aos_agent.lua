-- aos_agent.lua: the tool folder, the agent source folder and the install-path stubs of aos.lua (loaded by aos.lua; not required by name).
-- A module of aos.lua: aos.lua loads this file next to itself with loadfile and calls the function it returns with (aos table, helpers).
return function(M, I)
local fail, kind, newdir, put, mkfile, onekeys, set, chkname, has_ctl, encode, numtext =
  I.fail, I.kind, I.newdir, I.put, I.mkfile, I.onekeys, I.set, I.chkname, I.has_ctl, I.encode, I.numtext
-- the .exec slot (a tool's .exec, a hook): a node, or a string = script text with #!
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

-- aos.tool{ name, description, input, exec }: a tool folder ("What the description holds" in aos-spec/llm/tooldef): .exec + tooldef.json
function M.tool(t)
  if type(t) ~= "table" or kind(t) then fail("aos.tool needs a table") end
  onekeys(t, set { "name", "description", "input", "exec" }, "aos.tool")
  local n = t.name
  if type(n) ~= "string" or not n:match("^[A-Za-z0-9_-]+$") or #n > 64 then
    fail("aos.tool: name must be 1-64 English letters, digits, _ or - (see aos-spec/llm/tooldef), not " .. tostring(n))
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

-- aos.runtime{ runtime = ... }: the folder of the agent program (agent-src): runtime if given
-- (absolute), else $AOS_HOME/lib/agent; else an error
function M.runtime(t)
  local r = t and t.runtime
  if r == nil then
    local h = os.getenv("AOS_HOME")
    if h == nil or h == "" then
      fail("aos.agent: no runtime: give runtime = \"<AOS_HOME>/lib/agent\" (the folder holding agent-src) or set AOS_HOME")
    end
    r = h:gsub("/+$", "") .. "/lib/agent"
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

-- p (an absolute path, or one written $AOS_HOME/...) literally under $AOS_HOME once normal (no . or .. part, no doubled /;
-- links not followed) -> the rest after it, else nil. Only plain names pass (the stub holds the text inside "...").
local function home_rest(p)
  local rest = p:match("^%$AOS_HOME/(.+)$")
  local h = os.getenv("AOS_HOME")
  if not rest and h and h:sub(1, 1) == "/" then
    h = h:gsub("/+$", "")
    if p:sub(1, #h + 1) == h .. "/" then rest = p:sub(#h + 2) end
  end
  if not rest or not rest:match("^[A-Za-z0-9._/+@%%-]+$") or rest:find("//", 1, true) or rest:sub(-1) == "/" then return nil end
  for part in rest:gmatch("[^/]+") do if part == "." or part == ".." then return nil end end
  return rest
end

local GUARD = ': "${AOS_HOME:?is not set: export AOS_HOME=<the aos install> and run again}"\n'
local WHY = '(aos-spec/proc/portable, "Links into the install")'

-- is the install path `rest` a folder? (looked at when AOS_HOME is set; else, or if it is not there, a path under tool/ is)
local function install_dir(rest)
  local h = os.getenv("AOS_HOME")
  local f = h and h:sub(1, 1) == "/" and io.open(h:gsub("/+$", "") .. "/" .. rest, "r")
  if not f then return rest:sub(1, 5) == "tool/" end
  local _, e = f:read(1)
  f:close()
  return e ~= nil and e:find("directory") ~= nil
end

-- a tool or hook given as a string is a path: literally under $AOS_HOME it becomes a small program (the text of
-- aos_mt.file_stub_text; a tool that is a folder gets the folder form), any other path a link to it; named by its last part
local function linkish(v, who, istool)
  if type(v) == "string" then
    local rest = home_rest(v)
    if not rest then return M.link(v) end
    local head = "#!/bin/sh\n# Runs the program $AOS_HOME/" .. rest .. " of the aos install " .. WHY .. ".\n" .. GUARD
    if istool and install_dir(rest) then
      head = "#!/bin/sh\n# Runs the tool folder $AOS_HOME/" .. rest .. " of the aos install " .. WHY ..
        "; `tooldef` prints its tooldef.json.\n" .. GUARD
      return mkfile(head .. '[ "$1" = tooldef ] && exec cat "$AOS_HOME/' .. rest .. '/tooldef.json"\nexec "$AOS_HOME/' ..
        rest .. '/.exec" "$@"\n', "0755")
    end
    return mkfile(head .. 'exec "$AOS_HOME/' .. rest .. '" "$@"\n', "0755")
  end
  local k = kind(v)
  if k then return v end
  fail(who .. ": needs a path (a link to it), aos.tool, aos.exec, aos.cmd, aos.link or aos.copy")
end

local function basename(p) return (p:gsub("/+$", ""):match("([^/]+)$")) end

-- aos.agent{ name, system, llm, tools, hooks, llm_timeout, domains, ext, runtime }: an agent source folder
-- ("Folder layout" in aos-spec/agent). Returns a folder node; a:add(...) adds more.
function M.agent(t)
  if type(t) ~= "table" or kind(t) then fail("aos.agent needs a table") end
  onekeys(t, set { "name", "system", "llm", "tools", "hooks", "llm_timeout", "domains", "ext", "runtime" }, "aos.agent")
  local who = "aos.agent" .. (type(t.name) == "string" and (" " .. t.name) or "")
  if t.name ~= nil and type(t.name) ~= "string" then fail("aos.agent: name must be a string") end
  local rt = M.runtime(t)
  local d = newdir()
  d.agent = { who = who, runtime = rt }
  local top = { ext = strlist(t.domains or { "agent" }, who .. ": domains") }
  local rest = home_rest(rt)
  if rest then     -- the runtime is under $AOS_HOME: a small .exec program and a mapping (portable)
    local T = "$AOS_HOME/" .. rest .. "/agent-src"
    d.e[".exec"] = mkfile("#!/bin/sh\n# Runs " .. T .. " of the aos install for this folder " .. WHY .. ".\n" .. GUARD ..
      'd=$(cd "$(dirname "$0")" && pwd) || exit 126\nAOS_OBJ=$d AOS_OP=exec exec "' .. T .. '" "$@"\n', "0755")
    top.mapping = { [".exec"] = T }
  else d.e[".exec"] = M.link(rt .. "/agent-src") end
  put(d, nil, M.meta(top), who)
  local ag = newdir()
  d.e.agent = ag
  if t.ext ~= nil then d.agent.ext = strlist(t.ext, who .. ": ext") end
  if t.system ~= nil then
    if type(t.system) ~= "string" then fail(who .. ": system must be a string") end
    ag.e["system.md"] = mkfile(t.system, "0644")
  end
  if t.llm ~= nil then d.agent.llm = oneline(t.llm, who .. ": llm") end
  if t.llm_timeout ~= nil then ag.e["llm-timeout"] = mkfile(posnum(t.llm_timeout, who .. ": llm_timeout") .. "\n", "0644") end
  if t.tools ~= nil then
    if type(t.tools) ~= "table" or kind(t.tools) then fail(who .. ": tools must be a table") end
    local td = newdir()
    ag.e.tools = td
    local keys = {}
    for k in pairs(t.tools) do if type(k) == "string" then keys[#keys + 1] = k end end
    table.sort(keys)
    for _, k in ipairs(keys) do put(td, k, linkish(t.tools[k], who .. ": tools." .. k, true), who .. ": tools") end
    for i = 1, #t.tools do
      local v = t.tools[i]
      local name
      if type(v) == "string" then name = basename(v)
      elseif kind(v) == "dir" and v.toolname then name = v.toolname
      else fail(who .. ": tools item " .. i .. " needs a name: give a path or aos.tool, or put it as name = ...") end
      put(td, name, linkish(v, who .. ": tools item " .. i, true), who .. ": tools")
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
          if type(h) ~= "string" then h = prog(h, w .. "." .. tostring(name)) end
          put(kd, name, linkish(h, w), w)
        end
      end
    end
  end
  return d
end

-- the agent's files that depend on everything added: agent/llm and agent/meta.json. Returns a view (the nodes on
-- the way copied), so the agent node itself does not change.
local function finish_agent(d)
  local A = d.agent
  local ag = d.e.agent
  if kind(ag) ~= "dir" then fail(A.who .. ": agent/ is not a folder") end
  local v = newdir(); for k, c in pairs(d.e) do v.e[k] = c end
  local va = newdir(); for k, c in pairs(ag.e) do va.e[k] = c end
  v.e.agent = va
  if not A.llm then fail(A.who .. ": llm is missing (one line: the llm program and its arguments)") end
  local line = A.llm
  local ext = A.ext
  if ext then put(va, nil, M.meta { ext = ext }, A.who .. ": agent") end
  put(va, "llm", mkfile(line .. "\n", "0644"), A.who .. ": agent")
  return v
end
return finish_agent
end
