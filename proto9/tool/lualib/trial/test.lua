#!/usr/bin/env lua
-- test.lua: the cases for client.lua; `test` starts what they talk to and runs this once per Lua (mode "main", and "cut" with a stand-in aos).
local here = arg[0]:match('^(.*/)') or './'
package.path = here .. '?.lua;' .. package.path
local aos = require 'client'
aos.model, aos.timeout = 'fake', 30

local tmp, real_tmpname = {}, os.tmpname
os.tmpname = function() local n = real_tmpname(); tmp[#tmp + 1] = n; return n end

local total, failed = 0, 0
local function check(name, cond, got)
  total = total + 1
  if not cond then
    failed = failed + 1
    print('FAIL ' .. name .. ': ' .. tostring(got):sub(1, 600))
  end
end
local function eq(name, got, want) check(name, got == want, ('got %q, want %q'):format(tostring(got), tostring(want):sub(1, 200))) end
-- f must raise one of our errors, of this kind and code, its one line holding `has`
local function err(name, kind, code, has, f)
  local ran, e = pcall(f)
  if ran or not aos.is_error(e) then check(name, false, 'no error table: ' .. tostring(e)); return {} end
  local line = tostring(e)
  check(name, e.kind == kind and e.code == code and line:find(has, 1, true) and not line:find('\n'),
    ('kind %s code %s line %s'):format(e.kind, tostring(e.code), line))
  return e
end
local function done()
  for _, n in ipairs(tmp) do
    local f = io.open(n)
    check('temporary file left', not f, n)
    if f then f:close() end
  end
  print(('passed %d/%d (%s)'):format(total - failed, total, arg[1]))
  os.exit(failed == 0 and 0 or 1)
end

if arg[1] == 'cut' then
  local e = err('cut llm', 'cut', 125, 'cut off', function() return aos.llm('hi') end)
  check('cut llm keeps both outputs', e.text and e.text:find('half an ans', 1, true) and e.text:find('aos: the reply', 1, true), e.text)
  err('cut ask', 'cut', 125, 'cut off', function() return aos.agent('/nowhere'):ask('hi') end)
  done()
end

local llm = aos.llm
local A = aos.agent(os.getenv 'T_AGENT')
local obj = aos.open(os.getenv 'T_AGENT')
local tag = tostring(os.time()) .. tostring({}):gsub('%W', '')

eq('llm answer', llm('hi'), 'echo: hi')
eq('agent answer', A:ask('hello'), 'echo: hello')
for i, s in ipairs {'say "a" and \'b\'', 'one\ntwo\tthree\\n', '-t 1 --queue', 'smile 😀 中文', '$(echo no) `echo no` ; | & > x'} do
  eq('llm text ' .. i, llm(s), 'echo: ' .. s)
  eq('ask text ' .. i, A:ask(s), 'echo: ' .. s)
end
local big = ('0123456789"\n'):rep(17000) .. 'end'
check('llm 200 KB', llm(big) == 'echo: ' .. big, 'differs')
check('ask 200 KB', A:ask(big) == 'echo: ' .. big, 'differs')
eq('llm empty text', llm(''), 'echo: ')
err('ask empty text', 'bad call', 2, 'empty message', function() return A:ask('') end)
eq('llm system', llm('show system', {system = 'be brief'}), 'system=be brief')

err('unknown model', 'bad call', 2, 'unknown model "nope"', function() return llm('hi', {model = 'nope'}) end)
err('llm fails', 'failed', 1, 'asked to fail', function() return llm('llmfail') end)
local e = err('llm has no answer', 'taken', 3, 'no answer yet', function() return llm('park') end)
eq('llm exit 3 has no id', e.id, nil)
err('unreadable reply', 'failed', 0, 'unreadable reply: this is not json', function() return llm('badjson') end)
err('llm over its limit', 'timeout', 124, 'no answer within 1 s', function() return llm('slow 3', {timeout = 1}) end)

local mark = 'llmfail-' .. tag
e = err('ask, model fails', 'taken', 3, 'llm failed', function() return A:ask(mark, {tries = 3, ok = function() return true end}) end)
check('ask exit 3 has the id', e.id and e.id:match('^m%d+$'), e.id)
local seen = 0
for _ in obj:call('agent', 'history', 'ls', '-a', '-l'):gmatch(mark:gsub('%-', '%%-')) do seen = seen + 1 end
eq('ask not asked twice', seen, 1)
obj:call('agent', 'ctl', 'cancel')

e = err('ask over its limit, taken', 'taken', 3, 'already taken into the current round', function() return A:ask('slow 3', {timeout = 1}) end)
if e.id then eq('listen later', A:listen(e.id), 'echo: slow 3') end
local id = obj:call('agent', 'say', 'slow 3'):match('(%S+)\n$')
os.execute('sleep 0.5')
err('ask over its limit, withdrawn', 'timeout', 124, 'was withdrawn', function() return A:ask('second', {timeout = 1}) end)
eq('listen to what was said', A:listen(id), 'echo: slow 3')
err('listen, unknown id', 'failed', 1, 'unknown id', function() return A:listen('m999999') end)

err('no such path', 'not running', 127, 'takes no requests now', function() return aos.agent('/no/such/agent'):ask('hi') end)
err('a stopped agent', 'not running', 127, 'takes no requests now', function() return aos.agent(os.getenv 'T_OFF'):ask('hi') end)
err('no llm kernel there', 'not running', 127, 'takes no requests now', function()
  local k = aos.llm_kernel
  aos.llm_kernel = '/no/such/kernel'
  local ran, x = pcall(llm, 'hi')
  aos.llm_kernel = k
  error(x, 0)
end)
local long = os.getenv 'T_LONG'
check('long path is long', #long + 6 > 107, #long)
eq('socket path over 107 bytes', aos.agent(long):ask('far'), 'echo: far')

local asked = {}
local function no(why) return function(a) asked[#asked + 1] = a; if #asked < 2 then return false, why end return true end end
eq('ok, second time, with reason', llm('x', {ok = no('too short')}), 'echo: x\n\n(The last answer was not accepted: too short)')
asked = {}
eq('ok, second time, no reason', llm('x', {ok = no()}), 'echo: x')
eq('ok asked twice', #asked, 2)
asked = {}
eq('ask with ok', A:ask('y', {ok = no('again')}), 'echo: y\n\n(The last answer was not accepted: again)')
local n = 0
e = err('none good', 'not ok', nil, 'no answer accepted in 3 tries: never', function() return llm('z', {ok = function() n = n + 1; return false, 'never' end}) end)
eq('three tries', n, 3)
eq('last answer kept', e.answer, 'echo: z\n\n(The last answer was not accepted: never)')
n = 0
err('tries = 2, nil', 'not ok', nil, '2 tries', function() return llm('z', {tries = 2, ok = function() n = n + 1 end}) end)
eq('two tries', n, 2)
local mine, calls = {}, aos.calls
local ran, got = pcall(llm, 'z', {ok = function() error(mine) end})
check('error inside ok', not ran and got == mine and aos.calls == calls + 1, got)
err('ok returns a string', 'bad call', nil, 'true, false or nil', function() return llm('z', {ok = function() return 'yes' end}) end)
n = 0
err('a failed call is not tried again', 'failed', 1, 'asked to fail', function() return llm('llmfail', {tries = 3, ok = function() n = n + 1 end}) end)
eq('ok not reached', n, 0)

calls = aos.calls
err('nil text', 'bad call', nil, 'the text must be a string, got nil', function() return llm(nil) end)
err('table text', 'bad call', nil, 'got table', function() return A:ask({}) end)
err('dot instead of colon', 'bad call', nil, 'colon', function() return A.ask('hi') end)
err('bad opts', 'bad call', nil, 'opts must be a table', function() return llm('hi', 'fake') end)
err('bad tries', 'bad call', nil, 'whole number', function() return llm('hi', {tries = 0}) end)
err('no model', 'bad call', nil, 'no model', function()
  aos.model = nil
  local _, x = pcall(llm, 'hi')
  aos.model = 'fake'
  error(x, 0)
end)
eq('nothing sent for wrong calls', aos.calls, calls)

local max = aos.max_calls
aos.max_calls = aos.calls + 2
err('the call limit', 'limit', nil, 'nothing sent', function() return llm('z', {tries = 9, ok = function() return false end}) end)
eq('stopped at the limit', aos.calls, aos.max_calls)
err('limit holds for ask', 'limit', nil, 'max_calls', function() return A:ask('hi') end)
aos.max_calls = max

check('open on an agent', obj:call('agent', 'history', 'ls', '-n', 1):find('echo', 1, true), 'no history line')
local S = aos.open(os.getenv 'T_SCRIPT')
eq('open on a script folder', S:call('a b', "it's", '$(x)', '-n', 3, ''), "[a b]\n[it's]\n[$(x)]\n[-n]\n[3]\n[]\n")
e = err('script fails', 'failed', 1, 'told to fail and on stderr', function() return S:call('fail') end)
eq('stdout then stderr', e.text, 'told to fail\nand on stderr\n')
err('open, no such path', 'not running', 127, 'no such file or folder', function() return aos.open('/no/such'):call('help') end)

local function program() return llm('q') end
local real = llm
llm = function() return 'canned' end
eq('llm replaced by a plain function', program(), 'canned')
llm = real
done()
