-- runs.lua: programs: the environment their Lua sees, start and stop, the record of each run on disk, and what a restart says.
-- What must last is a file, written before anybody is told: runs/NAME.N/out and runs/NAME.N/log (one JSON object a line).
local sys = require 'sys'
local sched = require 'sched'
local net = require 'net'
local json = require 'json'
local M = {max = 200, active = {}, count = 0}
local ended, last_n = {}, 0      -- ended runs, oldest first
local KEEP, CUT = 100, 65536
local dir, programs             -- W/world/runs, W/world/programs
local here = debug.getinfo(1, 'S').source:match('^@(.*/)') or './'
local client = assert(loadfile(here .. '../trial/client.lua'))
local default_path = package.path:gsub('^[^;]*;[^;]*;', '')      -- without the two folders .exec put in front

-- ----- the environment of a program or an object file -----
-- Its functions work on the context that runs now, so that an object's words print into their own call.
local function write(s)
  local c = sched.current()
  c.printed = (c.printed or 0) + #s
  if c.printed > sched.out_max * 1048576 then
    c.why = ('printed over %g MB (AOS_WORLD_OUT)'):format(sched.out_max)
    sched.quit(1, c.why)
  end
  c.write(s)
end

local function read(fmt)
  local c = sched.current()
  local s, i = c.input or '', c.pos or 1
  if type(fmt) == 'number' then
    if i > #s then return nil end
    c.pos = i + fmt
    return s:sub(i, i + fmt - 1)
  end
  local f = (fmt or 'l'):gsub('^%*', ''):sub(1, 1)
  if f == 'a' then c.pos = #s + 1 return s:sub(i) end
  if i > #s then return nil end
  if f == 'n' then
    local w, j = s:match('^%s*([%w.+-]+)()', i)
    c.pos = j or i
    return tonumber(w)
  end
  local nl = s:find('\n', i, true)
  c.pos = (nl or #s) + 1
  return s:sub(i, nl and (f == 'L' and nl or nl - 1) or #s)
end

local function refused(what, instead)
  return function() error(what .. ' is not here: it would stop everybody in the world' .. (instead or ''), 2) end
end

local function copy(t)
  local c = {}
  for k, v in pairs(t) do c[k] = v end
  return c
end

local function clients_own(aos)
  aos.run, aos.sleep, aos.all = net.run, nil, sched.all
  function aos.sleep(s)
    if type(s) ~= 'number' or not (s >= 0 and s < math.huge) then error('sleep takes a number of seconds', 2) end
    sched.sleep(s)
  end
  return aos
end

-- -> env, the modules it loaded. world = the table `require "world"` gives.
function M.env(world)
  local e = setmetatable({}, {__index = _G})
  local loaded = {}
  local function bound(f, ...)
    if f then setfenv(f, e) end
    return f, ...
  end
  e._G = e
  for _, name in ipairs {'string', 'table', 'math'} do e[name] = setmetatable({}, {__index = _G[name]}) end
  local out = {}
  function out.write(_, ...)
    for i = 1, select('#', ...) do
      local v = select(i, ...)
      if type(v) ~= 'string' and type(v) ~= 'number' then error('write takes strings and numbers', 2) end
      write(tostring(v))
    end
    return out
  end
  function out.flush() return true end
  out.close, out.setvbuf = out.flush, out.flush
  e.io = {open = io.open, type = io.type, stdout = out, stderr = out, popen = refused('io.popen', '; use aos.open(path):call(...)')}
  function e.io.write(...) return out:write(...) end
  function e.io.read(...) return read(...) end
  function e.io.flush() return true end
  function e.io.lines(path, ...)
    if path then return io.lines(path, ...) end
    return function() return read('l') end
  end
  e.os = copy(os)
  e.os.execute = refused('os.execute', '; use aos.open(path):call(...)')
  function e.os.exit(n) sched.quit(n == nil or n == true and 0 or n == false and 1 or math.floor(tonumber(n) or 1) % 256) end
  e.debug = copy(debug)
  e.debug.sethook = nil
  e.coroutine = sched.coroutines()
  function e.print(...)
    local t = {}
    for i = 1, select('#', ...) do t[i] = tostring((select(i, ...))) end
    write(table.concat(t, '\t') .. '\n')
  end
  function e.load(src, ...)
    if type(src) == 'string' then return bound(loadstring(src, ...)) end
    return bound(load(src, ...))
  end
  function e.loadstring(...) return bound(loadstring(...)) end
  function e.loadfile(...) return bound(loadfile(...)) end
  function e.dofile(path) return assert(e.loadfile(path))() end
  e.package = {path = default_path, loaded = loaded}
  function e.require(name)
    if loaded[name] ~= nil then return loaded[name] end
    local v
    if name == 'client' then v = clients_own(client())
    elseif name == 'json' then v = json
    elseif name == 'world' then v = world
    elseif name == 'obj' then v = {read = sys.read_file, write = sys.write_file}
    elseif name == 'string' or name == 'table' or name == 'math' or name == 'io' or name == 'os' or name == 'coroutine' then v = e[name]
    elseif name == 'bit' then v = require 'bit'
    elseif name == 'ffi' or name:match('^jit') then error('require "' .. name .. '" is not here: it would stop or break everybody in the world', 2)
    else
      local path, why = package.searchpath(name, e.package.path)
      if not path then error('module "' .. name .. '" not found:' .. why, 2) end
      local f = assert(e.loadfile(path))
      v = f(name)
      if v == nil then v = true end
    end
    loaded[name] = v
    return v
  end
  return e, loaded
end

-- ----- what a context asked and waits for (status, and the log of a run) -----
local function cut(s) return #s > CUT and s:sub(1, CUT) .. '...' or s end

-- -> the function net.run calls before each request; record (or nil) writes a line to the log
function M.asked(pending, record)
  local k = 0
  return function(words, input)
    k = k + 1
    local n, agent = k, words[1] == 'req' and words[3] == 'agent'
    local q = {since = sys.now(), to = cut(table.concat(words, ' ')), agent = agent and (words[4] == 'ask' or words[4] == 'listen') and words[2] or nil}
    if agent and words[4] == 'listen' then q.id = words[5] end
    if record then record {t = 'ask', k = n, to = q.to, agent = q.agent, id = q.id, text = cut(input or '')} end
    pending[n] = q
    return {
      id = function(id) q.id = id if record then record {t = 'id', k = n, id = id} end end,
      got = function(code, text) pending[n] = nil if record then record {t = 'got', k = n, code = code, text = cut(text)} end end,
    }
  end
end

-- the question in few words: status and the texts about a run that ended (the log keeps the full words)
function M.short(q)
  if q.agent then return 'agent ' .. q.agent .. (q.id and ' (id ' .. q.id .. ')' or '') end
  local model = q.to:match('^req .- llm call %-%-model (%S+)')
  return model and 'model ' .. model or q.to
end

-- what an open question means for whoever reads it after the run is gone
function M.wait_text(q)
  local s = M.short(q)
  if q.agent and q.id then return ('%s; its answer: aos req %s agent listen %s'):format(s, q.agent, q.id) end
  if q.agent then
    return ('%s; whether the message arrived is not known: look with "aos req %s agent history ls -n 5" before asking again'):format(s, q.agent)
  end
  if s:match('^model ') then return s .. '; a question to a model has no id: its answer is lost' end
  return s
end

-- ----- records -----
local function record(id, t)
  t.at = os.date('!%Y-%m-%dT%H:%M:%SZ')
  sys.append(dir .. '/' .. id .. '/log', json.encode(t) .. '\n')
end

local function lines_of(id)
  local t = {}
  for line in (sys.read_file(dir .. '/' .. id .. '/log') or ''):gmatch('[^\n]+') do
    local ok, v = pcall(json.decode, line)
    if ok and type(v) == 'table' then t[#t + 1] = v end
  end
  return t
end

local function remove(id)
  for _, f in ipairs {'out', 'log'} do sys.unlink(dir .. '/' .. id .. '/' .. f) end
  sys.rmdir(dir .. '/' .. id)
end

local function keep(entry)
  ended[#ended + 1] = entry
  while #ended > KEEP do remove(table.remove(ended, 1).id) end
end

local function summary(id, n, e) return {id = id, n = n, at = e.at, code = e.code, why = e.why, waits = e.waits or {}} end

-- every run without an end line was cut off by the end of the world: say so, with what it waited for
function M.init(root)
  dir, programs = root .. '/world/runs', root .. '/world/programs'
  sys.mkdir(dir); sys.mkdir(programs)
  local found = {}
  for _, id in ipairs(sys.ls(dir)) do
    local n = tonumber(id:match('^[%w_-]+%.(%d+)$'))
    if n then
      last_n = math.max(last_n, n)
      local lines = lines_of(id)
      local e = lines[#lines]
      if not e or e.t ~= 'end' then
        local open, waits = {}, json.array()
        for _, l in ipairs(lines) do
          if l.t == 'ask' then open[l.k] = {to = l.to, agent = l.agent, id = l.id}
          elseif l.t == 'id' and open[l.k] then open[l.k].id = l.id
          elseif l.t == 'got' then open[l.k] = nil end
        end
        for _, l in ipairs(lines) do
          if l.t == 'ask' and open[l.k] then waits[#waits + 1] = M.wait_text(open[l.k]) end
        end
        e = {t = 'end', code = 1, why = 'interrupted: the world ended while it ran', waits = waits}
        sys.append(dir .. '/' .. id .. '/log', '\n')      -- a last line cut off in the middle stays apart
        record(id, e)
      end
      found[#found + 1] = summary(id, n, e)
    end
  end
  table.sort(found, function(a, b)
    if a.at ~= b.at then return a.at < b.at end
    return a.n < b.n
  end)
  for _, e in ipairs(found) do keep(e) end
end

function M.ended() return ended end

-- -> the run, or nil and why not. input: a string or nil; chain: the objects whose words wait for this run.
function M.start(name, args, input, chain, world)
  local path = programs .. '/' .. name .. '.lua'
  local f = name:match('^[%w_-]+$') and io.open(path, 'rb')
  if not f then return nil, 'no program ' .. name .. ' (a program is a file ' .. programs .. '/NAME.lua)' end
  f:close()
  if M.count >= M.max then return nil, ('already %d runs at the same time (AOS_WORLD_RUNS)'):format(M.count) end
  last_n = last_n + 1
  local id = name .. '.' .. last_n
  sys.mkdir(dir .. '/' .. id)
  local out = assert(io.open(dir .. '/' .. id .. '/out', 'ab'))
  out:setvbuf('no')
  local run = {id = id, n = last_n, since = sys.now(), pending = {}, waiters = {}}
  local begun, why = pcall(record, id, {t = 'start', start = name, args = json.array(copy(args))})
  if not begun then out:close() return nil, why end
  run.ctx = sched.ctx {
    name = id, chain = copy(chain or {}), input = input,
    write = function(s) if not out:write(s) then error('cannot write the output of ' .. id, 0) end end,
    asked = M.asked(run.pending, function(t) record(id, t) end),
  }
  M.active[id], M.count = run, M.count + 1
  function run.ctx.ended(code, reason)
    out:close()
    M.active[id], M.count = nil, M.count - 1
    local waits, order = json.array(), {}
    for k in pairs(run.pending) do order[#order + 1] = k end
    table.sort(order)
    if reason then
      for _, k in ipairs(order) do waits[#waits + 1] = M.wait_text(run.pending[k]) end
    end
    local e = {t = 'end', code = code, why = reason, waits = waits}
    local ok, bad = pcall(record, id, e)
    if not ok then io.stderr:write('world: ', bad, '\n') end
    keep(summary(id, run.n, e))
    for _, t in ipairs(run.waiters) do sched.wake(t) end
  end
  local env = M.env(world)
  env.arg = {[0] = path, unpack(args)}
  sched.spawn(run.ctx, function()
    local chunk, bad = loadfile(path)
    if not chunk then error(bad, 0) end
    setfenv(chunk, env)
    chunk(unpack(args))
  end)
  return run
end

local function exists(id) return id:match('^[%w_-]+%.%d+$') and io.open(dir .. '/' .. id .. '/log', 'rb') end

function M.file(id, which)      -- the text of runs/ID/which, or nil when there is no such run
  local f = exists(id)
  if not f then return nil end
  f:close()
  return sys.read_file(dir .. '/' .. id .. '/' .. which) or ''
end

-- wait for the end of a run -> code, text; nil when the caller (fd) left or the time came
function M.wait(id, till, fd)
  local run = M.active[id]
  if run then
    run.waiters[#run.waiters + 1] = sched.task()
    while M.active[id] do
      local rev = sched.wait(fd and {{fd, 0}}, till)
      if M.active[id] and (rev and rev[1] or till and sys.now() >= till) then return nil end
    end
  end
  local out = M.file(id, 'out')
  if not out then return 1, 'error: no run ' .. id .. '\n' end
  local lines = lines_of(id)
  local e = lines[#lines]
  if not e or e.t ~= 'end' then return 1, out .. 'error: ' .. id .. ' has no end on record\n' end
  if not e.why then return e.code, out end
  if out ~= '' and out:sub(-1) ~= '\n' then out = out .. '\n' end
  local text = out .. 'error: ' .. e.why .. '\n'
  for _, w in ipairs(e.waits or {}) do text = text .. 'was waiting for: ' .. w .. '\n' end
  return e.code, text
end

return M
