-- sched.lua: tasks that give way while they wait, grouped into contexts (a run, an object word, a plain call), and the limits on each.
-- A context without `system` is a program's: its CPU time between two waits, its memory and its output are limited.
local sys = require 'sys'
local M = {}
local TOKEN = {}              -- what a waiting task yields; a program's own coroutines pass it upward
local tasks, live = {}, {}    -- all tasks; the contexts that have not ended
local running                 -- the task that runs now
M.cpu, M.mem, M.out_max = 1, 64, 1
local FROZEN = 20           -- CPU seconds over M.cpu: one call into C that no hook can end; a world that is gone says more than one that hangs

function M.ctx(c)             -- a new context from a table of its fields
  c.tasks, c.closers, c.mem, c.chain = {}, {}, 0, c.chain or {}
  live[c] = true
  return c
end

function M.live() return live end
function M.current() return running and running.ctx end

-- run fn when the context ends, or earlier when the returned function is called
function M.defer(ctx, fn)
  ctx.closers[#ctx.closers + 1] = fn
  return function()
    for i = #ctx.closers, 1, -1 do
      if ctx.closers[i] == fn then table.remove(ctx.closers, i) fn() return end
    end
  end
end

function M.spawn(ctx, fn)
  local t = {ctx = ctx, ready = true}
  -- the error text is made here: tostring of a program's own error table runs its code
  t.co = coroutine.create(function()
    local ok, why = xpcall(fn, function(e) return tostring(e) end)
    if not ok then return why end
  end)
  ctx.tasks[#ctx.tasks + 1], tasks[#tasks + 1] = t, t
  return t
end

-- fds = list of {fd, events} or nil, till = a time of sys.now() or nil -> revents by index, or nil when the time came or wake() was called
function M.wait(fds, till)
  local t = running
  assert(t, 'no task to wait in')
  t.fds, t.till, t.ready, t.rev = fds, till, false, nil
  coroutine.yield(TOKEN)
  return t.rev
end
function M.sleep(s) M.wait(nil, sys.now() + s) end
function M.task() return running end
function M.wake(t) t.ready, t.rev = true, nil end

function M.finish(ctx, code, why)
  if ctx.done then return end
  ctx.done, live[ctx] = true, nil
  for _, t in ipairs(ctx.tasks) do t.dead, t.co = true, nil end      -- its memory is free at once, not at the next turn
  ctx.tasks = {}
  for i = #ctx.closers, 1, -1 do
    local ok, e = pcall(ctx.closers[i])
    if not ok then io.stderr:write('world: cleanup: ', tostring(e), '\n') end
  end
  ctx.closers = {}
  if ctx.ended then
    local ok, e = pcall(ctx.ended, code, why)
    if not ok then io.stderr:write('world: end of ', tostring(ctx.name), ': ', tostring(e), '\n') end
  end
end

-- end the context of the running task from inside it; never comes back, and a pcall around it cannot stop that
function M.quit(code, why)
  local ctx = running.ctx
  ctx.quit = {code, why}
  coroutine.yield(TOKEN)
end

-- ----- limits -----
local function mem_text() return ('over the memory limit: %d MB of Lua memory for the whole world (AOS_WORLD_MEM)'):format(M.mem) end
local since, before

-- the context that holds most; cur counts as holding `held`
local function greatest(cur, held)
  local worst, most = cur, held
  for c in pairs(live) do
    if not c.system and c ~= cur and (not worst or c.mem > most) then worst, most = c, c.mem end
  end
  return worst
end

local function over_mem()
  if collectgarbage('count') <= M.mem * 1024 then return false end
  collectgarbage()
  return collectgarbage('count') > M.mem * 1024
end

local function hook()
  if not coroutine.running() or not running then return end
  local ctx = running.ctx
  if not ctx.why then
    if os.clock() - since > M.cpu then
      ctx.why = ('computed over %g s without a wait (AOS_WORLD_CPU)'):format(M.cpu)
    elseif over_mem() then
      local worst = greatest(ctx, ctx.mem + collectgarbage('count') - before)
      if worst == ctx then ctx.why = mem_text()
      else
        M.finish(worst, 1, mem_text())
        collectgarbage()
      end
    end
    if not ctx.why then return end
  end
  debug.sethook(hook, '', 1)      -- a program that catches errors in a loop dies at its next instruction
  error(ctx.why, 0)
end

local function resume(t)
  local ctx = t.ctx
  running, t.ready = t, false
  local limited = not ctx.system
  if limited then
    since, before = os.clock(), collectgarbage('count')
    sys.watchdog(math.ceil(M.cpu) + FROZEN)
    debug.sethook(hook, '', 1000)
  end
  local co = t.co
  local ok, why = coroutine.resume(co)
  if limited then
    debug.sethook()
    sys.watchdog(0)
    local used = collectgarbage('count')
    if math.abs(used - before) > 512 then
      collectgarbage()
      ctx.mem = math.max(0, ctx.mem + collectgarbage('count') - before)
    end
  end
  running = nil
  local dead = coroutine.status(co) == 'dead'
  if ctx.why then why = ctx.why
  elseif why == TOKEN then why = nil
  elseif why and tostring(why):find('not enough memory', 1, true) then why = mem_text() end
  if ctx.quit then M.finish(ctx, ctx.quit[1], ctx.quit[2])
  elseif ctx.why then M.finish(ctx, 1, why)
  elseif dead then
    t.dead = true
    if why or t == ctx.tasks[1] then
      if why and ctx.system then io.stderr:write('world: internal error: ', tostring(why), '\n') end
      M.finish(ctx, why and 1 or 0, why and tostring(why))
    end
  end
  if not ok or ctx.done and limited then collectgarbage() end
  -- the hook looks only every 1000 instructions: a few big strings can pass it
  if limited and over_mem() then
    local worst = greatest(nil, 0)
    if worst then
      M.finish(worst, 1, mem_text())
      collectgarbage()
    end
  end
end

-- until over() says so: run what is ready, then poll for everything that waits
function M.loop(over)
  while not over() do
    local n = #tasks
    for i = 1, n do
      local t = tasks[i]
      if not t.dead and t.ready then resume(t) end
    end
    local keep, fds, owner, ready, near = {}, {}, {}, false, nil
    for _, t in ipairs(tasks) do
      if not t.dead then
        keep[#keep + 1] = t
        if t.ready then ready = true
        else
          if t.till then near = math.min(near or t.till, t.till) end
          for i, f in ipairs(t.fds or {}) do
            fds[#fds + 1], owner[#owner + 1] = f, {t, i}
          end
        end
      end
    end
    tasks = keep
    if over() then break end
    local ms = ready and 0 or near and math.max(0, math.ceil((near - sys.now()) * 1000)) or -1
    local rev = sys.poll(fds, ms)
    local now = sys.now()
    for i, r in ipairs(rev) do
      if r ~= 0 then
        local t, k = owner[i][1], owner[i][2]
        if not t.ready then t.ready, t.rev = true, {} end
        if t.rev then t.rev[k] = r end
      end
    end
    for _, t in ipairs(tasks) do
      if not t.ready and t.till and t.till <= now then t.ready = true end
    end
  end
end

-- the functions at the same time -> their results in order; the first error (by order) is raised after all have ended
function M.all(fns)
  local me, res, errs, left = running, {}, {}, #fns
  for i, f in ipairs(fns) do
    M.spawn(me.ctx, function()
      local ok, v = pcall(f)
      if ok then res[i] = v else errs[i] = {v} end
      left = left - 1
      if left == 0 then M.wake(me) end
    end)
  end
  while left > 0 do M.wait() end
  for i = 1, #fns do
    if errs[i] then error(errs[i][1], 0) end
  end
  return res
end

-- the coroutine library of a program: a wait inside its own coroutine still reaches the loop
function M.coroutines()
  local co = {}
  for k, v in pairs(coroutine) do co[k] = v end
  local function pass(c, ok, ...)
    if ok and (...) == TOKEN then return pass(c, coroutine.resume(c, coroutine.yield(TOKEN))) end
    return ok, ...
  end
  function co.resume(c, ...) return pass(c, coroutine.resume(c, ...)) end
  local function unpacked(ok, ...)
    if not ok then error((...), 0) end
    return ...
  end
  function co.wrap(f)
    local c = coroutine.create(f)
    return function(...) return unpacked(co.resume(c, ...)) end
  end
  return co
end

return M
