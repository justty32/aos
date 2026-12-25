-- world.lua: the words of the world, its sockets, start and stop; `.exec` of this folder calls main.
local sys = require 'sys'
local sched = require 'sched'
local net = require 'net'
local runs = require 'runs'
local objects = require 'objects'
jit.off()      -- compiled loops never call the hook the limits stand on

local M = {}
local HINT = 'this is a source folder: start it by "aos req <a kernel> kernel exec <this folder>", then call "<its root> world help"'
local root, real
local listeners, stopping, stop_at = {}, false, nil

local function log(msg) io.stderr:write(os.date('!%Y-%m-%dT%H:%M:%SZ'), ' world: ', msg, '\n') end

local WORDS = {
  {'ls', 'the programs, one line each'},
  {'start', '[-i] NAME [ARG...]: start it, print the run id, do not wait; -i: this stdin is its input'},
  {'run', '[-i] NAME [ARG...]: start it and wait; its output, its exit code'},
  {'wait', 'RUN: wait for the end of a run; its output, its exit code'},
  {'out', 'RUN: what it has printed so far'},
  {'log', 'RUN: what it asked whom and what came back'},
  {'stop', 'RUN: end it now'},
  {'status', 'what runs and what waits for whom; then the last ended runs'},
  {'get', '[-v] KEY: a value the world keeps; -v: its version on the first line'},
  {'set', '--if-version N KEY [VALUE...]: change it (0: there is none yet); without VALUE the stdin is the value'},
  {'load', 'OBJECT: read objects/OBJECT.lua again'},
}

-- ----- values -----
local function value_path(key)
  if type(key) ~= 'string' or not key:match('^[%w_-][%w_.-]*$') or #key > 100 then error('a key is made of letters, digits, _ . -', 0) end
  return root .. '/world/values/' .. key
end

local function get_value(key)      -- -> value, version; nil, 0 when there is none
  local s = sys.read_file(value_path(key))
  if not s then return nil, 0 end
  local n, v = s:match('^(%d+)\n(.*)$')
  if not n then error('the file of ' .. key .. ' is not as the world writes it', 0) end
  return v, tonumber(n)
end

local function set_value(key, value, version)      -- -> the new version
  if type(value) ~= 'string' then error('a value is a string', 0) end
  if type(version) ~= 'number' then error('set names the version it is based on (0: there is none yet)', 0) end
  local _, now = get_value(key)
  if now ~= version then error(('%s is at version %d, not %g: nothing changed'):format(key, now, version), 0) end
  sys.write_file(value_path(key), ('%d\n'):format(now + 1) .. value)
  return now + 1
end

local lua_world = {get = get_value, set = set_value}

-- ----- the words -----
local function line(s) return (s == '' or s:sub(-1) == '\n') and s or s .. '\n' end

local function status()
  local t, now = {('%d runs (at most %d), %d requests out'):format(runs.count, runs.max, net.out)}, sys.now()
  local function waits(pending)
    for _, q in pairs(pending) do t[#t + 1] = ('  waits %.1f s for: %s'):format(now - q.since, runs.short(q)) end
  end
  local order = {}
  for _, r in pairs(runs.active) do order[#order + 1] = r end
  table.sort(order, function(a, b) return a.n < b.n end)
  for _, r in ipairs(order) do
    t[#t + 1] = ('%s running %.1f s'):format(r.id, now - r.since)
    waits(r.pending)
  end
  for c in pairs(sched.live()) do
    if c.object then
      t[#t + 1] = ('word %s running %.1f s%s'):format(c.name, now - c.since, c.queued and ', waits for its turn at ' .. c.object or '')
      waits(c.pending)
    end
  end
  for name, o in pairs(objects.list) do
    t[#t + 1] = o.err and ('object %s: not loaded: %s'):format(name, o.err) or 'object ' .. name
  end
  local ended = runs.ended()
  if #ended > 0 then t[#t + 1] = 'last ended:' end
  for i = #ended, math.max(1, #ended - 9), -1 do
    local e = ended[i]
    t[#t + 1] = ('%s %s'):format(e.id, e.why or ('done (exit %d)'):format(e.code))
    for _, w in ipairs(e.waits) do t[#t + 1] = '  was waiting for: ' .. w end
  end
  return table.concat(t, '\n') .. '\n'
end

local stop      -- below
local listen    -- below

local function world_word(caller, a, input_fn, till)
  local w = a[1]
  local function usage(text) return 2, 'error: ' .. text .. ' (nothing done)\n' end
  local names = {}
  for i, r in ipairs(WORDS) do names[i] = r[1] end
  if w == 'help' or a[#a] == 'help' and #a == 2 then
    local of
    if w == 'help' then of = a[2] else of = w end
    local t = {}
    for _, r in ipairs(WORDS) do
      if not of or r[1] == of then t[#t + 1] = r[1] .. '\t' .. r[2] .. '\n' end
    end
    if #t == 0 or #a > 2 then return usage('not a word of world') end
    return 0, table.concat(t)
  end
  if w == 'ls' and #a == 1 then
    local t = {}
    for _, f in ipairs(sys.ls(root .. '/world/programs')) do
      local name = f:match('^([%w_-]+)%.lua$')
      if name then
        local h = io.open(root .. '/world/programs/' .. f, 'rb')
        local first = h and h:read('*l') or ''
        if h then h:close() end
        t[#t + 1] = name .. '\t' .. first:gsub('^%-%-%s*', '') .. '\n'
      end
    end
    return 0, table.concat(t)
  elseif w == 'start' or w == 'run' then
    local i, input = 2, nil
    if a[i] == '-i' then
      i = i + 1
      input = input_fn()
      if not input then return 1, 'error: the stdin did not come whole; nothing done\n' end
    end
    if not a[i] then return usage(w .. ' needs a program name') end
    -- only a waited-for run is part of the chain of the word that asks
    local run, why = runs.start(a[i], {unpack(a, i + 1)}, input, w == 'run' and caller.chain or nil, lua_world)
    if not run then return 1, 'error: ' .. why .. '; nothing started\n' end
    if w == 'start' then return 0, run.id .. '\n' end
    local code, text = runs.wait(run.id, till, caller.fd)
    return code or 124, text or ''
  elseif (w == 'wait' or w == 'out' or w == 'log' or w == 'stop') and #a == 2 then
    local id = a[2]
    if w == 'wait' then
      if caller.name == id then return 1, 'error: ' .. id .. ' would wait for itself\n' end
      local code, text = runs.wait(id, till, caller.fd)
      return code or 124, text or ''
    end
    if w == 'stop' then
      local run = runs.active[id]
      if not run then return 1, 'error: no running run ' .. id .. '\n' end
      if run.ctx == sched.current() then sched.quit(1, 'stopped') end
      local t = {'stopped ' .. id}
      for _, q in pairs(run.pending) do t[#t + 1] = 'a question already asked stays where it is: ' .. runs.wait_text(q) end
      sched.finish(run.ctx, 1, 'stopped')
      return 0, table.concat(t, '\n') .. '\n'
    end
    local text = runs.file(id, w)
    if not text then return 1, 'error: no run ' .. id .. '\n' end
    return 0, text
  elseif w == 'status' and #a == 1 then
    return 0, status()
  elseif w == 'get' and (#a == 2 or #a == 3 and a[2] == '-v') then
    local value, version = get_value(a[#a])
    if not value then return 1, 'error: no value ' .. a[#a] .. '\n' end
    return 0, (#a == 3 and version .. '\n' or '') .. line(value)
  elseif w == 'set' and a[2] == '--if-version' and a[3] and a[3]:match('^%d+$') and a[4] then
    local value = #a > 4 and table.concat(a, ' ', 5) or input_fn()
    if not value then return 1, 'error: the stdin did not come whole; nothing done\n' end
    return 0, set_value(a[4], value, tonumber(a[3])) .. '\n'
  elseif w == 'load' and #a == 2 then
    local name = a[2]
    local f = objects.name_ok(name) and io.open(objects.file(name), 'rb')
    if not f then return 1, 'error: no object file ' .. name .. '.lua with a name an object may have\n' end
    f:close()
    local o = objects.load(name)
    listen(name)
    while o.loading do
      o.loading[#o.loading + 1] = sched.task()
      sched.wait(nil, till)
      if till and sys.now() >= till then return 124, '' end
    end
    if o.err then return 1, 'error: ' .. name .. ' did not load: ' .. o.err .. '\n' end
    return 0, ''
  end
  return usage('not a call of world; it takes: ' .. table.concat(names, ' ') .. ' help')
end

-- ----- the proc's own words, and the way to everything -----
local TOP = {{'ctl stop', 'stop this proc'}, {'state', "this proc's state"}, {'status', 'the same as state'},
             {'log', 'the last lines of its log'}, {'world', 'programs, runs and values'}, {'help [WORD...]', 'what this level takes'}}

local function log_tail()      -- the last 20 lines, at most 1024 bytes, from a whole line
  local f = io.open(root .. '/log', 'rb')
  if not f then return nil end
  local size = f:seek('end')
  f:seek('set', math.max(0, size - 4096))
  local s = f:read('*a'); f:close()
  local starts = {1}
  for i in s:gmatch('\n()') do if i <= #s then starts[#starts + 1] = i end end
  for k = math.max(1, #starts - 19), #starts do
    if #s - starts[k] + 1 <= 1024 then return s:sub(starts[k]) end
  end
  return s:sub(-1024)
end

local function top_help(a)      -- words after help go down to that level
  local rows = {}
  for _, r in ipairs(TOP) do rows[#rows + 1] = r end
  for name in pairs(objects.list) do rows[#rows + 1] = {name, 'an object'} end
  local t = {}
  for _, r in ipairs(rows) do
    if #a == 1 or r[1]:match('^[^%[]*'):gsub(' $', '') == table.concat(a, ' ', 2) then t[#t + 1] = r[1] .. '\t' .. r[2] .. '\n' end
  end
  if #t == 0 then return 2, 'error: help: not a word this level takes (nothing done)\n' end
  return 0, table.concat(t)
end

local function dispatch(caller, a, input_fn, till)
  local w = a[1]
  if w == 'help' and (a[2] == 'world' or objects.list[a[2]]) then w, a = a[2], {a[2], 'help', unpack(a, 3)} end
  if w == 'world' or objects.list[w] then
    local rest = {unpack(a, 2)}
    if w ~= 'world' then return objects.call(caller, w, rest, input_fn, till) end
    local ok, code, text = pcall(world_word, caller, rest, input_fn, till)
    if not ok then return 1, 'error: ' .. tostring(code) .. '\n' end
    return code, text
  end
  if w == 'help' then return top_help(a) end
  if #a == 2 and a[2] == 'help' then return top_help({'help', w}) end
  if #a == 2 and w == 'ctl' and a[2] == 'stop' then stop() return 0, '' end
  if #a == 1 and (w == 'state' or w == 'status') then return 0, sys.read_file(root .. '/state') or 'running\n' end
  if #a == 1 and w == 'log' then
    local s = log_tail()
    if s then return 0, s end
    return 1, 'error: ' .. root .. ' keeps no log\n'
  end
  return 2, 'error: not a call here (nothing done). It takes: ctl, state, status, log, world, help and the objects\n'
end

-- ----- what net needs to know about this world -----
function net.own(path)
  local p = sys.realpath(path)
  if p == real then return {} end
  if not p or p:sub(1, #real + 1) ~= real .. '/' then return nil end
  local name = p:sub(#real + 2)
  if name == 'world' or objects.list[name] then return {name} end
end

function net.call(words, input, till)
  return dispatch(sched.current(), words, function() return input or '' end, till)
end

-- ----- sockets, start, stop -----
local function serve(prefix, lfd)
  while true do
    sched.wait({{lfd, sys.POLLIN}})
    local fd, no = sys.accept(lfd)
    if fd then
      local ctx = sched.ctx {system = true, conn = true, name = 'call', fd = fd}
      sched.spawn(ctx, function()
        local c = net.receive(ctx, fd)
        if not c then return end
        for i = #prefix, 1, -1 do table.insert(c.argv, 1, prefix[i]) end
        local ok, code, text = pcall(dispatch, ctx, c.argv, c.input)
        if not ok then code, text = 1, 'error: internal error: ' .. tostring(code) .. '\n' end
        c.reply(code, text)
      end)
    elseif no == 23 or no == 24 then sched.sleep(0.1) end      -- out of fds: wait, do not spin
  end
end

-- name: nil = the root, else 'world' or an object
function listen(name)
  local key = name or ''
  if listeners[key] or stopping then return end
  local dir = name and root .. '/' .. name or root
  sys.mkdir(dir)
  local lfd = sys.listen(dir)
  local ctx = sched.ctx {system = true, name = 'listen ' .. key}
  sched.defer(ctx, function() sys.unlink(dir .. '/.sock') sys.close(lfd) end)
  sched.spawn(ctx, function() serve({name}, lfd) end)
  listeners[key] = ctx
end

local function end_all(kind)      -- every context of one kind; the one that runs now is left
  local t = {}
  for c in pairs(sched.live()) do
    if kind(c) and c ~= sched.current() then t[#t + 1] = c end
  end
  for _, c in ipairs(t) do sched.finish(c, 1, 'stopped') end
end

function stop()
  if stopping then return end
  stopping, stop_at = true, sys.now() + 2
  log('stopping')
  pcall(sys.write_file, root .. '/state', 'stopping\n')
  for _, ctx in pairs(listeners) do sched.finish(ctx, 0) end
  sched.spawn(sched.ctx {system = true, name = 'stop timer'}, function() sched.sleep(2) end)
  end_all(function(c) return not c.system end)
  local me = sched.current()
  if me and not me.system then sched.quit(1, 'stopped') end
end

local function number(name, default)
  local v = os.getenv(name)
  local n = tonumber(v or default)
  if not n or not (n > 0 and n < math.huge) then
    log(name .. ' is not a number over 0: ' .. v .. '; using ' .. default)
    return default
  end
  return n
end

function M.main(argv)
  root = os.getenv('AOS_PROC_SELF') or ''
  if #argv == 1 and argv[1] == 'help' then print(HINT) return 0 end
  if #argv > 0 or root:sub(1, 1) ~= '/' then print('error: nothing done; ' .. HINT) return 2 end
  sched.cpu, sched.mem, sched.out_max = number('AOS_WORLD_CPU', 1), number('AOS_WORLD_MEM', 64), number('AOS_WORLD_OUT', 1)
  runs.max, net.waits = number('AOS_WORLD_RUNS', 200), number('AOS_WORLD_WAITS', 500)
  real = assert(sys.realpath(root), 'no such root')
  local sigfd = sys.signals()
  for _, d in ipairs {'world', 'world/values'} do sys.mkdir(root .. '/' .. d) end
  runs.init(root)
  objects.init(root, lua_world, log)
  for _, f in ipairs(sys.ls(root .. '/world/objects')) do
    local name = f:match('^(.*)%.lua$')
    if name and objects.name_ok(name) then
      objects.load(name)
      listen(name)
    elseif name then log('not an object name, left out: ' .. name) end
  end
  listen('world')
  listen(nil)
  sched.spawn(sched.ctx {system = true, name = 'signals'}, function()
    sched.wait({{sigfd, sys.POLLIN}})
    stop()
  end)
  sys.write_file(root .. '/state', 'running\n')
  sys.limit_memory(8 * sched.mem * 1048576)
  log('running')
  sched.loop(function()
    if not stopping then return false end
    if sys.now() >= stop_at then return true end
    for c in pairs(sched.live()) do
      if c.conn then return false end
    end
    return true
  end)
  end_all(function() return true end)
  os.remove(root .. '/state')
  log('stopped')
  return 0
end

return M
