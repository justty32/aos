-- client.lua: ask today's aos agents and models from plain Lua (5.1, 5.4, 5.5, LuaJIT) by running the `aos` command; every failure is an error table.
local here = debug.getinfo(1, 'S').source:match('^@(.*/)') or './'
local json = assert(loadfile(here .. 'json.lua'))()

-- model has no default: set it, or give opts.model. calls counts what was sent to a model or agent, against max_calls.
local M = {model = nil, llm_kernel = os.getenv 'AOS_LLM_KERNEL', timeout = 600, max_calls = 50, calls = 0}

local KINDS = {[2] = 'bad call', [3] = 'taken', [5] = 'blocked', [124] = 'timeout', [125] = 'cut', [126] = 'not running', [127] = 'not running'}

local ERR = {}
ERR.__index = ERR
function ERR.__tostring(e)
  local t = e.text:gsub('[%c ]+', ' '):gsub('^ ', ''):gsub(' $', '')
  if #t > 400 then t = t:sub(1, 400):gsub('[\192-\255][\128-\191]*$', '') .. '...' end
  return e.what:gsub('%c', ' ') .. ': ' .. e.kind .. (e.code and ' (exit ' .. e.code .. ')' or '') .. ': ' .. t .. (e.id and ' [id ' .. e.id .. ']' or '')
end
function M.is_error(e) return getmetatable(e) == ERR end

local function fail(kind, what, text, code, more)
  local e = more or {}
  e.kind, e.what, e.text, e.code = kind, what, text, code
  error(setmetatable(e, ERR), 0)
end

local function want(v, typ, what, name)
  if type(v) ~= typ then fail('bad call', what, name .. ' must be a ' .. typ .. ', got ' .. type(v)) end
  return v
end

local function options(opts, what)
  if opts == nil then return {} end
  return want(opts, 'table', what, 'opts')
end

local function seconds(opts, what)
  local s = opts.timeout or M.timeout
  if type(s) ~= 'number' or not (s > 0 and s < math.huge) then fail('bad call', what, 'timeout must be a number of seconds over 0') end
  return s
end

local function quote(s) return "'" .. s:gsub("'", "'\\''") .. "'" end

local function slurp(path)
  local f = io.open(path, 'rb')
  local s = f and f:read('*a') or ''
  if f then f:close() end
  return s
end

-- run `aos words...` with input (a string or nil) on stdin, at most secs seconds -> stdout, stderr, exit code. Replaceable: a host that serves
-- others while it waits puts its own function here; everything else in this file only goes through it.
function M.run(words, input, secs)
  local q = {}
  for i, w in ipairs(words) do q[i] = quote(w) end
  local inpath, errpath = input and os.tmpname(), os.tmpname()
  local ran, all, err = pcall(function()
    if inpath then
      local f = assert(io.open(inpath, 'wb'))
      assert(f:write(input))
      assert(f:close())
    end
    local cmd = 'timeout --foreground -k 5 ' .. secs .. ' aos ' .. table.concat(q, ' ') .. ' <' .. quote(inpath or '/dev/null') .. ' 2>' .. quote(errpath)
    local p = assert(io.popen(cmd .. "; printf '\\n#rc %d\\n' \"$?\""))
    local out = p:read('*a')
    p:close()
    return out, slurp(errpath)
  end)
  if inpath then os.remove(inpath) end
  os.remove(errpath)
  if not ran then error('could not run aos: ' .. tostring(all), 0) end
  local out, code = all:match('^(.*)\n#rc (%d+)\n$')
  if not code then error('no exit code came back from the shell: ' .. all .. err, 0) end
  return out, err, tonumber(code)
end

-- M.run, with a code other than 0 (or an error from M.run itself) turned into our error -> stdout
local function aos(what, words, input, secs, has_id)
  for _, w in ipairs(words) do
    if w:find('%z') then fail('bad call', what, 'a word cannot hold a NUL byte') end
  end
  local ran, out, err, code = pcall(M.run, words, input, secs)
  if not ran then fail('failed', what, tostring(out)) end
  if code == 0 then return out end
  local text = out .. err
  if code == 124 and text == '' then text = 'no answer within ' .. secs .. ' s' end
  fail(KINDS[code] or 'failed', what, text, code, {id = code == 3 and has_id and out:match('([^\n]+)\n*$') or nil})
end

local function count(what)
  if M.calls >= M.max_calls then fail('limit', what, 'already ' .. M.calls .. ' calls in this run (aos.max_calls = ' .. M.max_calls .. '); nothing sent') end
  M.calls = M.calls + 1
end

-- send(text) until opts.ok says the answer is good, at most opts.tries times; an error from send or from ok goes straight out
local function checked(what, text, opts, send)
  local ok = opts.ok
  if ok ~= nil then want(ok, 'function', what, 'opts.ok') end
  local tries = opts.tries or (ok and 3 or 1)
  if type(tries) ~= 'number' or tries < 1 or tries % 1 ~= 0 then fail('bad call', what, 'opts.tries must be a whole number, 1 or more') end
  local say, answer, why = text, nil, nil
  for _ = 1, tries do
    count(what)
    answer = send(say)
    if not ok then return answer end
    local good
    good, why = ok(answer)
    if good == true then return answer end
    if good ~= false and good ~= nil then fail('bad call', what, 'opts.ok must return true, false or nil, returned a ' .. type(good)) end
    say = why and (text .. '\n\n(The last answer was not accepted: ' .. tostring(why) .. ')') or text
  end
  fail('not ok', what, 'no answer accepted in ' .. tries .. ' tries' .. (why and ': ' .. tostring(why) or ''), nil, {answer = answer})
end

function M.llm(text, opts)
  opts = options(opts, 'llm')
  local model = opts.model or M.model
  local what = 'llm ' .. tostring(model)
  want(text, 'string', what, 'the text')
  if type(model) ~= 'string' then fail('bad call', what, 'no model: set aos.model or give opts.model (there is no default)') end
  if type(M.llm_kernel) ~= 'string' then fail('bad call', what, 'no llm kernel: set aos.llm_kernel or AOS_LLM_KERNEL') end
  if opts.system ~= nil then want(opts.system, 'string', what, 'opts.system') end
  local secs = seconds(opts, what)
  return checked(what, text, opts, function(say)
    local body = json.encode {system = opts.system, history = json.array {{role = 'user', text = say}}}
    local out = aos(what, {'req', M.llm_kernel, 'llm', 'call', '--model', model, '--from', 'lua'}, body, secs)
    local read, reply = pcall(json.decode, out)
    if not read or type(reply) ~= 'table' or type(reply.text) ~= 'string' then fail('failed', what, 'unreadable reply: ' .. out, 0) end
    return reply.text
  end)
end

local function chomp(s) return (s:gsub('\n$', '')) end

local Agent = {}
Agent.__index = Agent

local function path_of(self, meta, name)
  if getmetatable(self) ~= meta then fail('bad call', name, 'call it with a colon, as x:' .. name .. '(...)') end
  return self.path
end

function Agent:ask(text, opts)
  local path = path_of(self, Agent, 'ask')
  local what = 'ask ' .. path
  opts = options(opts, what)
  want(text, 'string', what, 'the text')
  local secs = seconds(opts, what)
  -- ask's own limit is secs; the outer one is later, so that the agent gets to say how far the message got
  return checked(what, text, opts, function(say) return chomp(aos(what, {'req', path, 'agent', 'ask', '-t', tostring(secs)}, say, secs + 10, true)) end)
end

function Agent:listen(id, opts)
  local path = path_of(self, Agent, 'listen')
  local what = 'listen ' .. path .. ' ' .. tostring(id)
  want(id, 'string', what, 'the id')
  return chomp(aos(what, {'req', path, 'agent', 'listen', id}, nil, seconds(options(opts, what), what), true))
end

function M.agent(path) return setmetatable({path = want(path, 'string', 'agent', 'the path')}, Agent) end

local Object = {}
Object.__index = Object

function Object:call(...)
  local words = {'call', path_of(self, Object, 'call'), ...}
  for i = 3, select('#', ...) + 2 do
    if type(words[i]) == 'number' then words[i] = tostring(words[i]) end
    want(words[i], 'string', 'call ' .. self.path, 'word ' .. (i - 2))
  end
  local what = table.concat(words, ' ')
  return aos(what, words, nil, seconds({}, what))
end

function M.open(path) return setmetatable({path = want(path, 'string', 'open', 'the path')}, Object) end

return M
