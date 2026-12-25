-- net.lua: requests in and out over sockets, and running `aos` where there is no socket; `run` stands in for client.lua's M.run.
local sys = require 'sys'
local sched = require 'sched'
local json = require 'json'
local M = {waits = 500, out = 0}
-- set by world.lua: own(path) -> words in front, or nil when the path is not this world; call(words, input, till) -> code, text

local LINE_MAX, REPLY_MAX, IN_MAX, SEND_WAIT = 4 * 1024 * 1024, 16 * 1024 * 1024, 16 * 1024 * 1024, 10

local function quoted(a)
  if a:match('^[!-~]+$') and a:sub(1, 1) ~= '"' then return a end
  return json.quote(a)
end

local function argv_of(line)
  local t, i = {}, 1
  while true do
    i = line:find('%S', i)
    if not i then return t end
    if line:sub(i, i) == '"' then
      local w, j = json.string_at(line, i)
      if line:sub(i, j - 1):find('[%z\1-\31]') or w:find('%z') or not (j > #line or line:find('^%s', j)) then
        error('not a JSON string', 0)
      end
      t[#t + 1], i = w, j
    else
      local w = line:match('^%S+', i)
      t[#t + 1], i = w, i + #w
    end
  end
end

local function send_all(fd, s, how, till)      -- -> false when the other side is gone or takes too long
  local sent = 0
  while sent < #s do
    local n, no = how(fd, s, sent)
    if n then sent = sent + n
    elseif no ~= sys.EAGAIN and no ~= sys.EINTR then return false
    elseif not sched.wait({{fd, sys.POLLOUT}}, till) and sys.now() >= till then return false end
  end
  return true
end

local function read_some(fd, till)             -- -> bytes, '' at the end or when broken, nil when the time came
  while true do
    local s, no = sys.read(fd)
    if s then return s end
    if no ~= sys.EAGAIN and no ~= sys.EINTR then return '' end
    if till and sys.now() >= till then return nil end
    sched.wait({{fd, sys.POLLIN}}, till)
  end
end

-- ----- the server side of one connection -----
-- -> conn {fd, argv, input(), reply(code, text)}, or nil when no call came of it. The connection closes with the context.
function M.receive(ctx, fd)
  local close = sched.defer(ctx, function() sys.close(fd) end)
  local c, parts, size, till = {fd = fd}, {}, 0, sys.now() + 10
  function c.reply(code, text)
    local frames = (#text > 0 and ('o %d\n'):format(#text) .. text or '') .. ('x %d\n'):format(code)
    local to = sys.now() + SEND_WAIT
    if send_all(fd, frames, sys.send, to) then
      sys.shutdown(fd)             -- then what the caller still sends is read and thrown away
      repeat local s = read_some(fd, to) until not s or s == ''
    end
    close()
  end
  local rest
  while not rest do
    local s = read_some(fd, till)
    if not s or s == '' and size == 0 then close() return nil end
    local nl = s:find('\n', 1, true)
    parts[#parts + 1], size = nl and s:sub(1, nl - 1) or s, size + #s
    if nl then rest = s:sub(nl + 1) elseif s == '' then rest = '' c.ended = true end
    if size > LINE_MAX then c.reply(2, 'error: the first line is too long. Nothing was done\n') return nil end
  end
  local ok, argv = pcall(argv_of, table.concat(parts))
  if not ok then c.reply(2, 'error: the first line (the argv) is not well formed. Nothing was done\n') return nil end
  c.argv = argv
  -- the stdin of the call, only when it is whole: the caller closed its writing half and is still there
  function c.input()
    local got, n, to = {rest}, #rest, sys.now() + 60
    while not c.ended do
      local s = read_some(fd, to)
      if not s then return nil end
      if s == '' then c.ended = true end
      got[#got + 1], n = s, n + #s
      if n > IN_MAX then return nil end
    end
    if sys.poll({{fd, 0}}, 0)[1] ~= 0 then return nil end
    return table.concat(got)
  end
  return c
end

-- ----- the client side -----
-- One request to the socket in dir -> out, err, code; nil when it cannot connect (nothing sent). till = when to give up (124).
-- tick is called every 2 s while waiting; what it returns (out, err, code) ends the request.
function M.request(dir, argv, input, till, tick)
  local ctx = sched.current()
  local fd, no = sys.connect(dir)
  while not fd and no == sys.EAGAIN and sys.now() < till do
    sched.sleep(0.05)
    fd, no = sys.connect(dir)
  end
  if not fd then return nil end
  local close = sched.defer(ctx, function() sys.close(fd) end)
  local function done(...) close() return ... end
  local words = {}
  for i, a in ipairs(argv) do words[i] = quoted(a) end
  local function cut(why)
    return done('', ('error: the reply from %s %s, so this call counts as failed; see its log, if it keeps one: aos req %s log\n'):format(dir, why, dir), 125)
  end
  if not send_all(fd, table.concat(words, ' ') .. '\n' .. (input or ''), sys.send, till) then return cut('could not be asked') end
  sys.shutdown(fd)
  local out, err, chunks, have, need, total = {}, {}, {}, 0, 1, 0
  local kind, left, pending = nil, nil, ''
  local every = tick and sys.now() + 2
  while true do
    local s = read_some(fd, every and math.min(every, till) or till)
    if not s then
      if sys.now() >= till then return done('', '', 124) end
      local o, e, code = tick()
      if code then return done(o, e, code) end
      every = sys.now() + 2
    elseif s == '' then
      return cut('ended without its closing frame "x N"')
    else
      chunks[#chunks + 1], have, total = s, have + #s, total + #s
      if total > REPLY_MAX then return done('', 'error: the reply is over 16 MB\n', 1) end
      while have >= need do      -- join only when a whole head or a whole frame can be there
        pending = pending .. table.concat(chunks)
        chunks = {}
        if left then
          if #pending < left then need, have = left, #pending break end
          local t = kind == 'o' and out or err
          t[#t + 1], pending, left = pending:sub(1, left), pending:sub(left + 1), nil
        else
          local k, n, after = pending:match('^([oex]) (%d+)\n()')
          if not k then
            if pending:find('\n', 1, true) or #pending >= 32 then return cut('is not in frames') end
            need, have = #pending + 1, #pending
            break
          end
          pending, n = pending:sub(after), tonumber(n)
          if k == 'x' then
            if n > 255 or #pending > 0 then return cut('is not in frames') end
            return done(table.concat(out), table.concat(err), n)
          end
          kind, left = k, n
        end
        have, need = #pending, left or 1
      end
    end
  end
end

-- run `aos argv...` as a child -> out, err, code
local function spawn(argv, input, till)
  local ctx = sched.current()
  -- the child must not inherit the world's memory limit
  local p, why = sys.spawn({'/bin/sh', '-c', 'ulimit -S -v unlimited; exec "$@"', 'sh', 'aos', unpack(argv)})
  if not p then return '', 'error: ' .. why .. '\n', 126 end
  local open = {p.stdin, p.stdout, p.stderr}
  local reaped
  local function shut(i) if open[i] then sys.close(open[i]) open[i] = false end end
  local release = sched.defer(ctx, function()
    for i = 1, 3 do shut(i) end
    if not reaped then
      sys.killgroup(p.pid)
      sys.wait(p.pid)
    end
    sys.close(p.pidfd)
  end)
  local got, sent, total = {{}, {}, {}}, 0, 0
  input = input or ''
  if input == '' then shut(1) end
  while open[2] or open[3] or not reaped do
    local fds, which = {}, {}
    for i = 1, 3 do
      if open[i] then fds[#fds + 1], which[#which + 1] = {open[i], i == 1 and sys.POLLOUT or sys.POLLIN}, i end
    end
    if not (open[2] or open[3]) then fds[#fds + 1], which[#which + 1] = {p.pidfd, sys.POLLIN}, 4 end
    local rev = sched.wait(fds, till)
    if not rev and sys.now() >= till then release() return '', '', 124 end
    for k, r in pairs(rev or {}) do
      local i = which[k]
      if i == 1 then
        local n, no = sys.write(open[1], input, sent)
        if n then sent = sent + n end
        if sent >= #input or not n and no ~= sys.EAGAIN then shut(1) end
      elseif i == 4 then
        if r ~= 0 then reaped = sys.wait(p.pid) end
      else
        local s, no = sys.read(open[i])
        if s and s ~= '' then
          got[i][#got[i] + 1], total = s, total + #s
          if total > REPLY_MAX then release() return '', 'error: the reply is over 16 MB\n', 1 end
        elseif s or no ~= sys.EAGAIN then shut(i) end
      end
    end
  end
  release()
  return table.concat(got[2]), table.concat(got[3]), reaped
end

-- one `aos words...` -> out, err, code, by socket where that is the same thing
local function once(words, input, till)
  local head, path = words[1], words[2]
  if path and (head == 'req' or head == 'call') then
    local rest = {unpack(words, 3)}
    local front = M.own(path)
    if front then      -- this world itself: no socket, and the chain of held objects goes along
      for i, w in ipairs(front) do table.insert(rest, i, w) end
      local code, text = M.call(rest, input, till)
      return text, '', code
    end
    local plain = head == 'req'
    if not plain then      -- `call` is a request only for a root that is neither a script folder nor mapped
      local exec, meta = io.open(path .. '/.exec'), io.open(path .. '/meta.json')
      if exec then exec:close() end
      if meta then meta:close() end
      plain = not (exec or meta)
    end
    if plain then
      local out, err, code = M.request(path, rest, input, till)
      if out then return out, err, code end
    end
  end
  return spawn(words, input, till)
end

-- `req P agent ask -t S` with the text on stdin, as `say` then `listen`: the id is known (and recorded) before the wait
local function ask(path, input, secs, said)
  local till = sys.now() + secs
  -- queued: a message taken into a round that runs would share its one answer with another program's question
  local out, err, code = M.request(path, {'agent', 'say', '--queue'}, input, till)
  if not out then return nil end      -- nothing was sent: let `aos` say what is wrong
  if code ~= 0 then return out, err, code end
  local id = out:match('([^\n]+)\n*$')
  if not id then return out, err .. 'error: agent say gave no id\n', 1 end
  said(id)
  local function stopped(why) return why .. '\n' .. id .. '\n', '', 3 end
  local function look()
    local o, _, c = M.request(path, {'agent', 'status'}, nil, math.min(till, sys.now() + 5))
    if not o or c ~= 0 then return end
    for line in o:gmatch('[^\n]+') do
      local word, ids = line:match('^([%a_-]+):%s*([^%(]*)')
      if word and word ~= 'round' and word ~= 'warning' and (' ' .. ids:gsub('[,;]', ' ') .. ' '):find(' ' .. id .. ' ', 1, true) then
        return stopped(line)
      end
    end
  end
  out, err, code = M.request(path, {'agent', 'listen', id}, nil, till, look)
  local later = ('use "aos req %s agent listen %s" to get the answer later'):format(path, id)
  if not out then return stopped('the agent could not be reached again; ' .. later) end
  if code == 1 and out:find('agent stopped', 1, true) then
    return stopped(('agent stopped. The message (id %s) is kept: it will be answered after the agent is started again; %s.'):format(id, later))
  end
  if code == 125 then return out, err .. 'The message has the id ' .. id .. ': ' .. later .. '\n', code end
  if code == 124 and sys.now() >= till then
    local _, _, c = M.request(path, {'agent', 'ctl', 'cancel', id}, nil, sys.now() + 10)
    local head = ('ask timed out after %g s. The message (id %s) '):format(secs, id)
    if c == 0 then return head .. 'had not been taken into a round, so it was withdrawn: the agent will not answer it.\n', '', 124 end
    return stopped(head .. 'was already taken into the current round, so it was not withdrawn; ' .. later .. '.')
  end
  return out, err, code
end

-- the replacement of client.lua's M.run: words after `aos`, input or nil, a limit in seconds -> stdout, stderr, exit code
function M.run(words, input, secs)
  local ctx = sched.current()
  sched.sleep(0)      -- where a wait is impossible, fail here, before anything is sent
  if M.out >= M.waits then return '', ('error: the world already has %d requests out (AOS_WORLD_WAITS); nothing sent\n'):format(M.waits), 5 end
  M.out = M.out + 1
  local back = sched.defer(ctx, function() M.out = M.out - 1 end)
  local note = ctx.asked and ctx.asked(words, input)
  local out, err, code
  if words[1] == 'req' and words[3] == 'agent' and words[4] == 'ask' and words[5] == '-t' and #words == 6 and not M.own(words[2]) then
    -- client.lua's limit for the whole is the ask's own limit + 10
    local limit = tonumber(words[6])
    out, err, code = ask(words[2], input, limit, function(id) if note then note.id(id) end end)
  end
  if not out then out, err, code = once(words, input, sys.now() + secs) end
  if note then note.got(code, out .. err) end
  back()
  return out, err, code
end

return M
