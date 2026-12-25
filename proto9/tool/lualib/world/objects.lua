-- objects.lua: tables of words behind `W NAME word`: loading W/world/objects/NAME.lua, one changing word at a time, and each word in a context.
local sys = require 'sys'
local sched = require 'sched'
local runs = require 'runs'
local M = {list = {}}
local RESERVED = {ctl = 1, state = 1, status = 1, log = 1, help = 1, src = 1, cwd = 1, world = 1, kernel = 1, agent = 1}
local root, world, say
function M.init(r, w, log) root, world, say = r, w, log sys.mkdir(r .. '/world/objects') end
function M.file(name) return root .. '/world/objects/' .. name .. '.lua' end
function M.name_ok(name) return name:match('^[%w_-]+$') and not RESERVED[name] end

local function set(s)
  local t = {}
  for w in tostring(s or ''):gmatch('%S+') do t[w] = true end
  return t
end

local function copy(t)
  local c = {}
  for k, v in pairs(t) do c[k] = v end
  return c
end

-- a context for code of the object: what it prints is kept; done is called with the code and the whole text
local function context(o, name, input, chain, done)
  local out, pending = {}, {}
  local ctx = sched.ctx {name = name, object = o.name, input = input, chain = chain, pending = pending, since = sys.now(),
    write = function(s) out[#out + 1] = s end, asked = runs.asked(pending)}
  function ctx.ended(code, why)
    local text = table.concat(out)
    if why then text = text .. ((text == '' or text:sub(-1) == '\n') and '' or '\n') .. 'error: ' .. why .. '\n' end
    done(code, text, why)
  end
  return ctx
end

-- read the file again (or for the first time) in a task of its own; calls that come meanwhile wait
function M.load(name)
  local o = M.list[name]
  if not o then
    o = {name = name, queue = {}}
    M.list[name] = o
  end
  if o.loading then return o end
  o.loading = {}
  local made, loaded
  local ctx = context(o, name .. ' (load)', nil, {}, function(_, text, why)
    if not why and not made then why = 'no result' end
    o.obj, o.loaded, o.err = not why and made or nil, loaded, why
    if why then say(name .. ': not loaded: ' .. why)
    elseif text ~= '' then say(name .. ' (load): ' .. text) end
    local waiters = o.loading
    o.loading = nil
    for _, t in ipairs(waiters) do sched.wake(t) end
  end)
  sched.spawn(ctx, function()
    local env
    env, loaded = runs.env(world)
    local chunk, bad = loadfile(M.file(name))
    if not chunk then error(bad, 0) end
    setfenv(chunk, env)
    local dir = root .. '/' .. name
    sys.mkdir(dir)
    local factory = chunk()
    if type(factory) ~= 'function' then error('the file must return function(dir)', 0) end
    local obj = factory(dir)
    if type(obj) ~= 'table' or type(obj.help) ~= 'string' then error('function(dir) must return a table with help', 0) end
    made = obj
  end)
  return o
end

-- would a wait for `name`, by somebody who holds `held`, close a circle: the holder of name waits (through any chain) for one of those
local function circle(name, held)
  local todo, seen = {name}, {}
  while #todo > 0 do
    local x = table.remove(todo)
    if held[x] then return true end
    if not seen[x] then
      seen[x] = true
      for y, o in pairs(M.list) do
        for _, q in ipairs(o.queue) do
          if q.held[x] then todo[#todo + 1] = y end
        end
      end
    end
  end
  return false
end

local function release(o, ctx)
  if o.holder == ctx then
    local nxt = table.remove(o.queue, 1)
    o.holder = nxt and nxt.ctx
    if nxt then sched.wake(nxt.task) end
    return
  end
  for i, q in ipairs(o.queue) do
    if q.ctx == ctx then table.remove(o.queue, i) return end
  end
end

-- argv = {word, ...}; input_fn gives the call's stdin or nil -> code, text
function M.call(caller, name, argv, input_fn, till)
  local o = M.list[name]
  while o.loading do
    o.loading[#o.loading + 1] = sched.task()
    sched.wait(nil, till)
    if till and sys.now() >= till then return 124, '' end
  end
  if o.err then return 1, 'error: ' .. name .. ' did not load: ' .. o.err .. '\n' end
  local obj = o.obj
  local lines, order = {}, {}
  for line in obj.help:gmatch('[^\n]+') do
    local w = line:match('^%S+')
    if w then lines[w], order[#order + 1] = line .. '\n', w end
  end
  local unknown = 'error: unknown word (nothing done); it takes: ' .. table.concat(order, ' ') .. ' help\n'
  local w = argv[1]
  if w == 'help' then
    if #argv == 1 then return 0, obj.help end
    if #argv == 2 and lines[argv[2]] then return 0, lines[argv[2]] end
    return 2, unknown
  end
  if not w or not lines[w] then return 2, unknown end
  if #argv == 2 and argv[2] == 'help' then return 0, lines[w] end
  if #argv > 1 and not set(obj.args)[w] then return 2, 'error: ' .. w .. ' takes no arguments (nothing done)\n' end
  local fn = obj[w]
  if type(fn) ~= 'function' then return 1, 'error: ' .. name .. ' has no function for ' .. w .. '\n' end
  local looks, input = set(obj.looks)[w], nil
  if set(obj.input)[w] then
    input = input_fn()
    if not input then return 1, 'error: the stdin did not come whole; nothing done\n' end
  end
  if not looks and circle(name, caller.chain) then
    return 1, ('error: %s %s would wait for itself: the word that asks is one that %s waits for (nothing done)\n'):format(name, w, name)
  end
  local chain = copy(caller.chain)
  if not looks then chain[name] = true end
  local parent, rc, text = sched.task(), nil, nil
  local ctx = context(o, name .. ' ' .. w, input, chain, function(code, out)
    rc, text = code, out
    sched.wake(parent)
  end)
  sched.spawn(ctx, function()
    if not looks then
      sched.defer(ctx, function() release(o, ctx) end)
      if o.holder or #o.queue > 0 then
        o.queue[#o.queue + 1] = {ctx = ctx, task = sched.task(), held = caller.chain}
        ctx.queued = true
        while o.holder ~= ctx do sched.wait() end
        ctx.queued = nil
      else o.holder = ctx end
    end
    for mod, v in pairs(o.loaded) do
      if mod == 'client' then v.calls = 0 end      -- max_calls counts for one call, as for one run
    end
    local v = fn(unpack(argv, 2))
    if v ~= nil then ctx.write(tostring(v) .. '\n') end
  end)
  while not rc do
    sched.wait(nil, till)
    if not rc and till and sys.now() >= till then return 124, '' end
  end
  return rc, text
end

return M
