-- test.lua: the cases for the world, from README.md; `test` starts what they talk to and runs this once per part (arg[1]).
local here = os.getenv 'T_HERE'
local trial = here .. '/../trial/'
local client = assert(loadfile(trial .. 'client.lua'))()
local json = assert(loadfile(trial .. 'json.lua'))()
local T, R, P, PROCS = os.getenv 'T_DIR', os.getenv 'T_ROOT', os.getenv 'T_PREFIX', os.getenv 'T_PROCS'
local K = PROCS .. '/' .. P .. '-k'
local function agent(n) return PROCS .. '/' .. P .. '-' .. n end
local part = arg[1]
io.stdout:setvbuf('line')

local total = 0
local function short(v) return (tostring(v):gsub('\n', '\\n'):sub(1, 300)) end
local function check(name, cond, got)
  total = total + 1
  if not cond then print('FAIL ' .. part .. ': ' .. name .. (got ~= nil and ': got ' .. short(got) or '')) end
  return cond
end
local function eq(name, got, want) return check(name .. ' (want ' .. short(want) .. ')', got == want, got) end
local function has(name, got, want) return check(name .. ' (want it to hold ' .. short(want) .. ')', tostring(got):find(want, 1, true), got) end
local function section(name, f)
  local ok, e = pcall(f)
  if not ok then check(name .. ' (section broke off)', false, e) end
end

local function read(path) local f = io.open(path, 'rb'); if not f then return nil end; local s = f:read('*a'); f:close(); return s end
local function write(path, s) local f = assert(io.open(path, 'wb')); f:write(s); f:close() end
local function q(s) return "'" .. s:gsub("'", "'\\''") .. "'" end
local function sh(cmd)
  local p = io.popen('{ ' .. cmd .. '\n}; printf "\\n#rc %d" $?')
  local all = p:read('*a'); p:close()
  local out, code = all:match('^(.*)\n#rc (%d+)$')
  return out, tonumber(code)
end
-- `aos words...` -> stdout, exit code, stderr; every call is under `timeout` (client.run does that)
local function aos(words, input, secs)
  local out, err, code = client.run(words, input, secs or 20)
  return out, code, err
end
local function now() return tonumber((sh('date +%s.%N'))) end
local function sleep(s) os.execute('sleep ' .. s) end
-- run a shell command line in the background, its stdout and exit code to files; returns a function that waits for them
local nbg = 0
local function bg(words, secs)
  nbg = nbg + 1
  local base = T .. '/bg-' .. part .. nbg
  local w = {}
  for i, s in ipairs(words) do w[i] = q(s) end
  os.execute('( timeout ' .. (secs or 30) .. ' aos ' .. table.concat(w, ' ') .. ' </dev/null >' .. base .. '.out 2>' .. base .. '.err; echo $? >' ..
    base .. '.rc.tmp; date +%s.%N >' .. base .. '.end; mv ' .. base .. '.rc.tmp ' .. base .. '.rc ) >/dev/null 2>&1 &')
  return function()
    for _ = 1, (secs or 30) * 10 + 50 do
      local rc = read(base .. '.rc')
      if rc then return read(base .. '.out'), tonumber(rc), read(base .. '.err'), tonumber(read(base .. '.end')) end
      sleep(0.1)
    end
    return '', -1, 'never ended', 0
  end
end

-- ----- agents -----
local function history_count(a, mark)
  local n = 0
  for line in aos({'req', a, 'agent', 'history', 'ls', '-a', '-l'}):gmatch('[^\n]+') do
    if line:find('\tuser\t', 1, true) and line:find(mark, 1, true) then n = n + 1 end
  end
  return n
end
local function idle(a)
  for _ = 1, 150 do
    local s = aos({'req', a, 'agent', 'status'})
    if s:match('^idle') then return true end
    if s:find('\nwaiting:') or s:find('\nparked:') or s:match('^stalled') then aos({'req', a, 'agent', 'ctl', 'cancel'}) end
    sleep(0.2)
  end
  return false
end

-- ----- worlds -----
local World = {}
World.__index = World
function World:req(...) return aos({'req', self.root, ...}) end
function World:world(...) return aos({'req', self.root, 'world', ...}) end
function World:run(secs, ...) return aos({'req', self.root, 'world', 'run', ...}, nil, secs) end
function World:start(...)
  local out, code, err = self:world('start', ...)
  local id = out:match('^([%w_.%-]+%.%d+)\n?$')
  check('world start ' .. table.concat({...}, ' ') .. ' prints a run id', code == 0 and id, out .. err .. ' exit ' .. tostring(code))
  return id or 'none.0'
end
function World:program(name, text) write(self.root .. '/world/programs/' .. name .. '.lua', text) end
function World:object(name, text, noload)
  write(self.root .. '/world/objects/' .. name .. '.lua', text)
  if not noload then return self:world('load', name) end
end
function World:pid()
  for line in aos({'req', R, 'kernel', 'ls', '-j'}):gmatch('[^\n]+') do
    local ok, o = pcall(json.decode, line)
    if ok and o.id == self.name then return o.pid, o.status end
  end
end
function World:answers(secs)
  local last = ''
  for _ = 1, (secs or 10) * 5 do
    local out, code, err = self:world('ls')
    if code == 0 then return true end
    last = out .. err
    sleep(0.2)
  end
  return false, last
end
local function new_world(suffix)
  local w = setmetatable({name = P .. '-' .. suffix}, World)
  w.root = PROCS .. '/' .. w.name
  local f = io.open(T .. '/names', 'a'); f:write(w.name .. '\n'); f:close()
  local out, code, err = aos({'req', R, 'kernel', 'exec', '--name', w.name, '--log', 'log', '--end-behavior', 'stay',
    '--env', 'PROCS=' .. T .. '/pp', '--env', 'AOS_LLM_KERNEL=' .. K, here}, nil, 30)
  assert(code == 0, 'kernel exec of the world failed: ' .. out .. err)
  local up, why = w:answers(10)
  assert(up, 'the world does not answer `world ls` within 10 s: ' .. tostring(why) .. ' | log: ' .. tostring(read(w.root .. '/log')):sub(-600))
  for _, d in ipairs {'programs', 'objects'} do
    check('the world has a folder world/' .. d .. ' (or lets one be made)', os.execute('mkdir -p ' .. q(w.root .. '/world/' .. d)) == 0)
  end
  return w
end

local function FIX(n) return assert(read(T .. '/fix/' .. n)) end
local COUNTER = assert(read(trial .. 'counter-lua/counter.lua'))

local function counter_cases(w, addr, label)
  local function c(...)
    local words = {'req', unpack(addr)}
    for _, v in ipairs {...} do words[#words + 1] = v end
    return aos(words)
  end
  local out, code = c('help')
  eq(label .. ' help', out, 'get\tprint the count\ninc\tadd one\n'); eq(label .. ' help exit', code, 0)
  out, code = c('get'); eq(label .. ' get', out, '0\n'); eq(label .. ' get exit', code, 0)
  out, code = c('inc'); eq(label .. ' inc prints nothing', out, ''); eq(label .. ' inc exit', code, 0)
  eq(label .. ' get after inc', (c('get')), '1\n')
  out, code = c('nosuch'); eq(label .. ' unknown word: exit', code, 2)
  out, code = c('inc', 'x'); eq(label .. ' extra argument: exit', code, 2)
  eq(label .. ' nothing done by the refused calls', (c('get')), '1\n')
  eq(label .. ' count file', read(w.root .. '/counter/count'), '1\n')
end



local parts = {}

function parts.objects()
  local w = new_world('objw')
  section('counter', function()
    local out, code = w:object('counter', COUNTER)
    eq('world load counter exit', code, 0)
    counter_cases(w, {w.root, 'counter'}, 'W counter')
    eq('W/counter as the address', (aos({'req', w.root .. '/counter', 'get'})), '1\n')
    local o2, c2 = aos({'req', w.root .. '/world', 'ls'})
    eq('W/world as the address: exit', c2, 0)
  end)
  section('arguments and stdin', function()
    w:object('echo', FIX 'echo.lua')
    local list = {'a b', '"quoted"', "it's", 'one\ntwo', '', '😀 中文', '-n', '$(x)'}
    local want = ''
    for _, a in ipairs(list) do want = want .. '[' .. a .. ']' end
    local out, code = w:req('echo', 'echo', unpack(list))
    eq('arguments arrive as they are', out, want); eq('arguments: exit', code, 0)
    out, code = aos({'req', w.root .. '/echo', 'echo', '', 'x y'})
    eq('arguments through W/NAME', out, '[][x y]')
    local big = ('0123456789"\n'):rep(17000) .. 'end'
    out, code = aos({'req', w.root, 'echo', 'put'}, big)
    check('200 KB of stdin to a word comes back whole', code == 0 and out == big, #out .. ' bytes, exit ' .. tostring(code))
    out, code = aos({'req', w.root, 'echo', 'echo'}, 'not for this word')
    eq('a word that takes no input ignores it', code, 0)
  end)
  section('looking while another waits', function()
    local a = agent('obj')
    local slow = bg({'req', w.root, 'echo', 'slow', a})
    sleep(0.8)
    local t = now()
    local out, code = aos({'req', w.root, 'echo', 'look'}, nil, 10)
    local took = now() - t
    eq('the looking word answers', out, 'looked\n')
    check('the looking word answers at once while another waits (< 1.5 s)', took < 1.5, took)
    t = now()
    w:world('ls')
    check('the world answers while a word waits', now() - t < 1.5, now() - t)
    local o, c = slow()
    check('the waiting word gets its answer', c == 0 and o:find('echo: slow 4 object', 1, true), o .. ' exit ' .. c)
    idle(a)
  end)
  section('changing words queue', function()
    local a = agent('obj')
    os.remove(w.root .. '/echo/trace')
    local t = now()
    local x, y = bg({'req', w.root, 'echo', 'mark', a}), bg({'req', w.root, 'echo', 'mark', a})
    local _, c1 = x(); local _, c2 = y()
    check('both changing words end well', c1 == 0 and c2 == 0, c1 .. ' ' .. c2)
    eq('changing words of one object run one after another', read(w.root .. '/echo/trace'), 'start\nend\nstart\nend\n')
    idle(a)
  end)
  section('waiting for itself', function()
    w:object('loop', FIX 'loop.lua')
    w:object('loop2', FIX 'loop.lua')
    for _, how in ipairs {'req', 'path', 'call'} do
      local t = now()
      local out, code, err = aos({'req', w.root, 'loop', 'me', how}, nil, 15)
      check('self call (' .. how .. ') fails, not hangs', code == 1 and now() - t < 5, 'exit ' .. tostring(code) .. ' after ' .. (now() - t) .. ' s: ' .. out .. err)
      check('self call (' .. how .. ') says why', (out .. err):find('itself', 1, true), out .. err)
    end
    local out, code, err = aos({'req', w.root, 'loop', 'to', 'path', 'counter', 'get'}, nil, 15)
    check('one object calls another', code == 0 and out:match('^1\n'), out .. err .. ' exit ' .. tostring(code))
    local t = now()
    out, code, err = aos({'req', w.root, 'loop', 'to', 'path', 'loop2', 'to', 'path', 'loop', 'to', 'path', 'counter', 'get'}, nil, 15)
    check('a chain of two objects back to the first fails, not hangs', code == 1 and now() - t < 5 and (out .. err):find('itself', 1, true),
      'exit ' .. tostring(code) .. ': ' .. out .. err)
    eq('the object answers after that', (aos({'req', w.root, 'loop', 'to', 'path', 'counter', 'get'})), '1\n\n')
  end)
  section('an object that does not load', function()
    w:object('broken', '-- broken: does not parse\nreturn function(dir) return {help = "x\\ty\\n", x = = 1} end\n')
    local out, code, err = w:req('broken', 'help')
    eq('call of a broken object: exit', code, 1)
    check('call of a broken object says why', (out .. err):find('broken', 1, true) and (out .. err):find(':%d'), out .. err)
    w:object('raises', '-- raises: fails while loading\nerror("zebra in the load", 0)\n')
    out, code, err = w:req('raises', 'help')
    check('an object that raises at load says why', code == 1 and (out .. err):find('zebra in the load', 1, true), out .. err .. ' exit ' .. tostring(code))
    eq('the others still answer', (w:req('counter', 'get')), '1\n')
  end)
  section('a silent caller', function()
    os.execute('cd ' .. q(w.root) .. ' && timeout 12 python3 -I -c ' ..
      q('import socket,time; s=socket.socket(socket.AF_UNIX); s.connect(".sock"); time.sleep(6)') .. ' >/dev/null 2>&1 &')
    sleep(0.5)
    local t = now()
    local out, code = aos({'req', w.root, 'counter', 'get'}, nil, 10)
    check('a caller that connects and says nothing blocks nobody', code == 0 and now() - t < 1.5, 'exit ' .. tostring(code) .. ' after ' .. (now() - t) .. ' s')
  end)
  section('very long root path', function()
    local l = new_world(('long-' .. ('y'):rep(64)):sub(1, 63 - #P))
    check('the socket path is over 107 bytes', #l.root + 6 > 107, #l.root + 6)
    l:object('counter', COUNTER)
    counter_cases(l, {l.root, 'counter'}, 'long root')
    eq('long root W/counter', (aos({'req', l.root .. '/counter', 'get'})), '1\n')
    l:program('far', FIX 'far.lua')
    local out, code, err = l:run(20, 'far', agent('obj'))
    check('a program in a long root', code == 0 and out == 'echo: far\n', out .. err)
  end)
end


function parts.programs()
  local w = new_world('prog')
  w:program('say', FIX 'say.lua')
  for _, n in ipairs {'three', 'boom', 'syntax', 'input', 'slow'} do w:program(n, FIX(n .. '.lua')) end
  section('ls', function()
    local out, code = w:world('ls')
    eq('ls exit', code, 0)
    for name, what in pairs {say = 'says its arguments, one in brackets each', three = 'ends with exit code 3'} do
      check('ls has a line with ' .. name .. ' and its first comment', out:match('[^\n]*' .. name .. '[^\n]*' .. what), out)
    end
  end)
  section('run and exit codes', function()
    local out, code = w:run(20, 'say', 'a b', '"q"', "it's", 'x\ny', '', '😀', '-i')
    eq('arguments arrive as they are', out, '[a b]["q"][it\'s][x\ny][][😀][-i]\n'); eq('run exit', code, 0)
    out, code = w:run(20, 'three')
    eq('os.exit(3): exit', code, 3); eq('os.exit(3): output', out, 'before\n')
    local err
    out, code, err = w:run(20, 'boom')
    eq('an error: exit', code, 1)
    check('an error: output, then a line "error: ..."', (out .. err):match('^before\n.*error: [^\n]*kaboom%-77'), out .. err)
    out, code, err = w:run(20, 'syntax')
    eq('a syntax error: exit', code, 1)
    check('a syntax error: says so', (out .. err):find('error:', 1, true), out .. err)
    out, code = w:run(20, 'no-such-program')
    check('an unknown program: not exit 0', code ~= 0, code)
  end)
  section('input', function()
    local text = 'line one\nline "two"\n中文\n' .. ('z'):rep(100000)
    local out, code = aos({'req', w.root, 'world', 'run', '-i', 'input'}, text)
    check('run -i gives stdin to the program', code == 0 and out == #text .. ':' .. text, out:sub(1, 80) .. ' exit ' .. tostring(code))
    out, code = aos({'req', w.root, 'world', 'run', 'input'}, text)
    eq('without -i the input is empty', out, '0:')
    out = aos({'req', w.root, 'world', 'start', '-i', 'input'}, 'kept')
    local id = out:match('^(%S+)')
    eq('start -i, then wait', (w:world('wait', id or 'none.0')), '4:kept')
  end)
  section('start, out, status, wait, log, stop', function()
    local t = now()
    local id = w:start('slow', '3')
    check('start does not wait', now() - t < 1.5, now() - t)
    check('the run id is NAME.N', id:match('^slow%.%d+$'), id)
    sleep(0.5)
    eq('out while running', (w:world('out', id)), 'first\n')
    has('status shows the running run', (w:world('status')), id)
    local out, code = w:world('wait', id)
    eq('wait: output', out, 'first\nsecond\n'); eq('wait: exit', code, 0)
    out, code = w:world('wait', id)
    eq('wait again for an ended run', out, 'first\nsecond\n')
    has('status lists the ended run', (w:world('status')), id)
    out, code = w:world('log', id)
    eq('log exit', code, 0)
    check('log has lines', out ~= '', out)
    for line in out:gmatch('[^\n]+') do
      if not pcall(json.decode, line) then check('every log line is JSON', false, line); break end
    end
    local id2 = w:start('slow', '30')
    local waiter = bg({'req', w.root, 'world', 'wait', id2}, 20)
    sleep(0.5)
    t = now()
    out, code = w:world('stop', id2)
    eq('stop exit', code, 0)
    local o, c, e = waiter()
    check('a waiter of a stopped run: output, "error:" line, exit 1', c == 1 and (o .. e):match('^first\n.*error: '), o .. e .. ' exit ' .. c)
    check('stop ends the run at once', now() - t < 3, now() - t)
    out = w:world('out', id2)
    check('a stopped run prints no more', not out:find('second', 1, true), out)
    local n1, n2 = tonumber(id:match('%d+$')), tonumber(id2:match('%d+$'))
    check('run numbers grow', n1 and n2 and n2 > n1, id .. ' ' .. id2)
  end)
  section('a caller that goes away', function()
    local out, code = aos({'req', w.root, 'world', 'run', 'slow', '3'}, nil, 1)
    eq('run cut off by its caller', code, 124)
    local st = w:world('status')
    local id = st:match('(slow%.%d+)')
    local ids = {}
    for x in st:gmatch('slow%.(%d+)') do ids[#ids + 1] = tonumber(x) end
    table.sort(ids)
    id = 'slow.' .. tostring(ids[#ids])
    eq('the run goes on', (w:world('wait', id)), 'first\nsecond\n')
  end)
  section('a program for client.lua: two.lua unchanged', function()
    write(w.root .. '/world/programs/two.lua', assert(read(trial .. 'examples/two.lua')))
    local plain, pc = sh('PROCS=' .. q(T .. '/pp') .. ' AOS_LLM_KERNEL=' .. q(K) .. ' timeout 60 luajit ' .. q(trial .. 'examples/two.lua') .. ' Q1 2>' .. q(T .. '/two.err'))
    check('two.lua runs with plain luajit (baseline of this test)', pc == 0 and plain:find('echo: Q1', 1, true), plain .. tostring(read(T .. '/two.err')))
    idle(agent('a1')); idle(agent('a2'))
    local out, code, err = w:run(60, 'two', 'Q1')
    eq('two.lua in the world: same output', out, plain); eq('two.lua in the world: same exit', code, pc)
    idle(agent('a1')); idle(agent('a2'))
  end)
  section('aos.all', function()
    w:program('all', FIX 'all.lua')
    local args, want = {}, ''
    for i = 1, 5 do args[i] = agent('a' .. i); want = want .. 'echo: slow 3 n' .. i .. '\n' end
    local t = now()
    local out, code, err = w:run(60, 'all', unpack(args))
    local took = now() - t
    check('five answers, in order', code == 0 and out == want, out .. err)
    check('five agents at once take well under 5 x 3 s (< 9 s)', took < 9, took)
    w:program('allfail', FIX 'allfail.lua')
    eq('aos.all waits for the others, then raises the first error', (w:run(20, 'allfail')), 'false\tfirst-bad\ttrue\n')
    for i = 1, 5 do idle(agent('a' .. i)) end
  end)
end



function parts.kinds()
  local w = new_world('kindsw')
  local A = agent('kinds')
  -- a script folder whose only job is to sleep, so that the said message is taken in before the next ask, plain or in the world
  local nap = T .. '/nap'
  os.execute('mkdir -p ' .. q(nap))
  write(nap .. '/meta.json', '{"mapping":{".exec":"' .. nap .. '/run"}}')
  write(nap .. '/run', '#!/bin/sh\nsleep 0.5\n')
  os.execute('chmod +x ' .. q(nap .. '/run'))
  write(T .. '/kinds.lua', 'package.path = ' .. ('%q'):format(trial .. '?.lua;') .. ' .. package.path\n' .. FIX 'kinds.lua')
  local args = {A, agent('off'), 'tagP', nap}
  local plain, pc = sh('AOS_LLM_KERNEL=' .. q(K) .. ' timeout 90 luajit ' .. q(T .. '/kinds.lua') .. ' ' .. q(args[1]) .. ' ' .. q(args[2]) .. ' tagP ' .. q(nap) .. ' 2>&1')
  eq('kinds with plain luajit (baseline of this test)', plain, FIX 'kinds.want')
  idle(A)
  w:program('kinds', FIX 'kinds.lua')
  local out, code, err = w:run(90, 'kinds', A, agent('off'), 'tagW', nap)
  eq('kinds in the world are those of client.lua', out, FIX 'kinds.want'); eq('kinds program exit', code, 0)
  if code ~= 0 then check('kinds program stderr', false, err) end
  idle(A)
  section('a failed ask is not asked twice', function()
    w:program('again', '-- asks with tries\nlocal aos = require "client"\n' ..
      'print(pcall(function() return aos.agent(arg[1]):ask(arg[2], {tries = 3, ok = function() return true end}) end))\n')
    w:run(30, 'again', A, 'llmfail once-' .. P)
    eq('the failing ask was sent once', history_count(A, 'llmfail once-' .. P), 1)
    aos({'req', A, 'agent', 'ctl', 'cancel'})
    idle(A)
  end)
  section('the log of an ask', function()
    w:program('one', FIX 'one.lua')
    local id = w:start('one', A, 'logged-question')
    w:world('wait', id)
    local log = w:world('log', id)
    has('log holds the question', log, 'logged-question')
    has('log holds the answer', log, 'echo: logged-question')
    check('log holds the id', log:find('"m%d+"'), log)
  end)
end


function parts.restart()
  local early = {}
  for _, how in ipairs {'kill', 'stop'} do
    section('restart by ' .. how, function()
      local w = new_world('re' .. how)
      local A, B = agent(how == 'kill' and 'a3' or 'a4'), agent('a5')
      idle(A); idle(B)
      w:object('counter', COUNTER)
      w:req('counter', 'inc'); w:req('counter', 'inc')
      w:world('set', '--if-version', '0', 'kept', 'value-before')
      local value = w:world('get', '-v', 'kept')
      w:program('one', FIX 'ask.lua')
      local mark = 'mark-' .. how .. '-' .. P
      early.id = w:start('one', B, 'early-' .. mark)
      eq(how .. ': the early run', (w:world('wait', early.id)), 'asking\necho: early-' .. mark .. '\n')
      local ra = w:start('one', A, 'slow 6 ' .. mark)
      local rl = w:start('one', 'llm', 'slow 6 llm')
      local waiter = bg({'req', w.root, 'world', 'run', 'one', B, 'slow 6 waited-' .. mark}, 30)
      sleep(2)
      eq(how .. ': the agent has the question before the stop', history_count(A, mark), 1)
      local pid = w:pid()
      if how == 'kill' then
        local cmd = tostring(read('/proc/' .. tostring(pid) .. '/cmdline')):gsub('%z', ' ')
        assert(pid and pid > 1 and cmd:find('luajit', 1, true) and cmd:find('world', 1, true), 'pid ' .. tostring(pid) .. ' is not the world: ' .. cmd)
        eq('kill -9 of the world', os.execute('kill -9 ' .. pid), 0)
      else
        local _, c = w:req('ctl', 'stop')
        eq('ctl stop: exit', c, 0)
      end
      local o, c, e = waiter()
      if how == 'stop' then
        check('ctl stop: a caller waiting in run gets a whole reply: output, "error:", exit 1', c == 1 and (o .. e):match('^asking\n.*error: '), o .. e .. ' exit ' .. c)
      else
        check('kill -9: a caller waiting in run does not get exit 0', c ~= 0, o .. e)
      end
      for _ = 1, 50 do
        local p, status = w:pid()
        if status ~= 'running' or p ~= pid then break end
        sleep(0.2)
      end
      local so, sc, se = aos({'req', R, 'kernel', 'start', w.name})
      eq(how .. ': kernel start', sc, 0)
      local up, why = w:answers(10)
      assert(up, 'no answer after the start: ' .. tostring(why) .. ' | log: ' .. tostring(read(w.root .. '/log')):sub(-600))
      check(how .. ': a new process', w:pid() ~= pid, w:pid())
      local st = w:world('status')
      has(how .. ': status names the run', st, ra)
      if how == 'kill' then has('kill: status says interrupted', st, 'interrupted')
      else check('stop: status says interrupted or stopped', st:find('interrupted') or st:find('stop'), st) end
      has(how .. ': status says for whom', st, A)
      local id = w:world('log', ra):match('"(m%d+)"')
      if check(how .. ': the log of the run holds the id', id, w:world('log', ra)) then
        check(how .. ': status says the id', st:find(id, 1, true), st)
      end
      local wo, wc, we = w:world('wait', ra)
      check(how .. ': wait for the old run: output, "error:", exit 1', wc == 1 and (wo .. we):match('^asking\n.*error: '), wo .. we .. ' exit ' .. tostring(wc))
      if how == 'kill' then has('kill: wait says interrupted', wo .. we, 'interrupted') end
      local lo, lc = w:world('wait', rl)
      check(how .. ': the run that waited for the model has ended with exit 1', lc == 1, lo)
      sleep(6)
      eq(how .. ': the agent was asked exactly once', history_count(A, mark), 1)
      eq(how .. ': nothing runs: the old run printed nothing more', (w:world('out', ra)), 'asking\n')
      eq(how .. ': nothing runs: the model run printed nothing more', (w:world('out', rl)), 'asking\n')
      if id then eq(how .. ': agent listen gives the answer', (aos({'req', A, 'agent', 'listen', id})), 'echo: slow 6 ' .. mark .. '\n') end
      has(how .. ': the answer got before is in world log', (w:world('log', early.id)), 'echo: early-' .. mark)
      eq(how .. ': the value is as last answered', (w:world('get', '-v', 'kept')), value)
      eq(how .. ': the object value', (w:req('counter', 'get')), '2\n')
      eq(how .. ': the object file', read(w.root .. '/counter/count'), '2\n')
      idle(A); idle(B)
    end)
  end
end

assert(parts[part], 'no such part: ' .. tostring(part))
section('part ' .. part, parts[part])
print('count ' .. part .. ' ' .. total)
