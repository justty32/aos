-- What counter.lua needs, by hand in LuaJIT FFI: the wire, JSON, sockets, SIGTERM and the counter object.
local ffi = require 'ffi'
ffi.cdef[[
typedef struct { unsigned short family; char path[108]; } sun_t;
typedef struct { unsigned long v[16]; } sset_t;
typedef struct { int fd; short events; short revents; } pfd_t;
int socket(int,int,int); int bind(int,const void*,unsigned); int listen(int,int); int accept(int,void*,void*);
long read(int,void*,size_t); long write(int,const void*,size_t); int close(int); int unlink(const char*);
int poll(pfd_t*,unsigned long,int); int sigemptyset(sset_t*); int sigaddset(sset_t*,int);
int sigprocmask(int,const sset_t*,sset_t*); int signalfd(int,const sset_t*,int);
]]
local M = {}
local HELP = [[help: this list
get [key]: print one value, or all of them
set key value: set a value
inc [--by N] [key]: add to a number (default key: count)
state: print the proc state
status: same as state
log: the object keeps no log
ctl stop: stop
]]
M.HELP = HELP
-- JSON: just what a state file needs (object, string, number, true/false/null, array)
local ESC = {['"']='\\"', ['\\']='\\\\', ['\n']='\\n', ['\t']='\\t', ['\r']='\\r'}
local UNESC = {n='\n', t='\t', r='\r', b='\b', f='\f', ['"']='"', ['\\']='\\', ['/']='/'}
local function enc(v)
  if type(v) == 'string' then
    return '"' .. v:gsub('[%c"\\]', function(c) return ESC[c] or ('\\u%04x'):format(c:byte()) end) .. '"'
  elseif type(v) ~= 'table' then return tostring(v) end
  local t = {}
  if #v > 0 then for i = 1, #v do t[i] = enc(v[i]) end return '[' .. table.concat(t, ',') .. ']' end
  for k, x in pairs(v) do t[#t+1] = enc(tostring(k)) .. ':' .. enc(x) end
  return '{' .. table.concat(t, ',') .. '}'
end
local function str(s, i)          -- s:sub(i,i) == '"' -> the string, the index after it
  local t = {}
  i = i + 1
  while true do
    local c = s:sub(i, i)
    if c == '' then error('unterminated string') end
    if c == '"' then return table.concat(t), i + 1 end
    if c == '\\' then
      local e = s:sub(i+1, i+1)
      if e == 'u' then       -- BMP only, enough here
        local n = tonumber(s:sub(i+2, i+5), 16)
        if n < 128 then c = string.char(n)
        elseif n < 2048 then c = string.char(192 + math.floor(n/64), 128 + n%64)
        else c = string.char(224 + math.floor(n/4096), 128 + math.floor(n/64)%64, 128 + n%64) end
        i = i + 6
      else c = UNESC[e]; i = i + 2 end
    else i = i + 1 end
    t[#t+1] = c
  end
end
local function dec(s, i)
  i = s:find('%S', i) or #s + 1
  local c = s:sub(i, i)
  if c == '"' then return str(s, i) end
  if c == '{' or c == '[' then
    local t, close = {}, c == '{' and '}' or ']'
    i = s:find('%S', i + 1)
    while s:sub(i, i) ~= close do
      local k, v
      if c == '{' then k, i = dec(s, i); i = s:find(':', i) + 1 end
      v, i = dec(s, i)
      if k then t[k] = v else t[#t+1] = v end
      i = s:find('%S', i)
      if s:sub(i, i) == ',' then i = s:find('%S', i + 1) elseif s:sub(i, i) ~= close then error('bad JSON') end
    end
    return t, i + 1
  end
  local w = s:match('^[^%s,%]}]+', i)
  if w == 'true' then return true, i + 4 elseif w == 'false' then return false, i + 5 elseif w == 'null' then return nil, i + 4 end
  return assert(tonumber(w), 'bad JSON'), i + #w
end
local Obj = {}; Obj.__index = Obj
function M.new(root) return setmetatable({root=root, path=root..'/state.json', data={count=0, _v=0}}, Obj) end
function Obj:fresh()              -- re-read every time: plain Lua has no stat
  local f = io.open(self.path, 'rb')
  if not f then return end
  local raw = f:read('*a'); f:close()
  local ok, v = pcall(dec, raw, 1)
  if ok and type(v) == 'table' then self.data = v end
end
function Obj:change(key, fn)
  self:fresh()
  self.data[key] = fn(self.data[key]); self.data._v = (self.data._v or 0) + 1
  local tmp = self.path .. '.tmp'
  local f = assert(io.open(tmp, 'wb')); f:write(enc(self.data)); assert(f:close())
  assert(os.rename(tmp, self.path))
  return 0, ''
end
function Obj:call(a)
  local w = table.remove(a, 1)
  if w == 'help' then return 0, HELP end
  if w == 'get' then self:fresh(); local v = self.data; if a[1] then v = self.data[a[1]] end; return 0, enc(v) .. '\n' end
  if w == 'set' then
    if #a ~= 2 then return 2, 'error: set key value\n' end
    return self:change(a[1], function() return a[2] end)
  end
  if w == 'inc' then
    local by = 1
    if a[1] == '--by' then by = tonumber(a[2]); table.remove(a, 1); table.remove(a, 1) end
    return self:change(a[1] or 'count', function(v) return (tonumber(v) or 0) + by end)
  end
  if w == 'boom' then error('boom') end
  if w == 'spin' then local t = os.clock() + tonumber(a[1]); while os.clock() < t do end return 0, '' end
  if w == 'exit' then os.exit(3) end
  if w == 'state' or w == 'status' then return 0, 'running\n' end
  if w == 'log' then return 0, '' end
  return 2, 'error: unknown word; see help\n'
end
local function argv_of(line)
  local t, i = {}, 1
  while true do
    i = line:find('%S', i)
    if not i then return t end
    if line:sub(i, i) == '"' then t[#t+1], i = str(line, i)
    else local w = line:match('^%S+', i); t[#t+1] = w; i = i + #w end
  end
end
local buf = ffi.new('char[65536]')
function M.answer(c, obj)         -- one connection -> true when told to stop
  local parts = {}
  while true do
    local n = tonumber(ffi.C.read(c, buf, 65536))
    if n <= 0 then break end
    parts[#parts+1] = ffi.string(buf, n)
    if parts[#parts]:find('\n', 1, true) then break end   -- no verb here takes stdin
  end
  local all, stop = table.concat(parts), false
  if all == '' then ffi.C.close(c) return false end
  local ok, rc, out = pcall(function()
    local argv = argv_of(all:match('^[^\n]*'))
    if argv[1] == 'ctl' and argv[2] == 'stop' then stop = true; return 0, '' end
    return obj:call(argv)
  end)
  if not ok then rc, out = 1, 'error: internal error: ' .. tostring(rc) .. '\n' end
  local r = (#out > 0 and ('o %d\n'):format(#out) .. out or '') .. ('x %d\n'):format(rc)
  local sent = 0
  while sent < #r do
    local n = tonumber(ffi.C.write(c, ffi.cast('const char*', r) + sent, #r - sent))
    if n <= 0 then break end
    sent = sent + n
  end
  ffi.C.close(c)
  return stop
end
function M.listen(path)
  assert(#path < 108, 'socket path too long: ' .. #path)
  ffi.C.unlink(path)
  local fd = ffi.C.socket(1, 1 + 0x80000, 0)
  if fd < 0 then error('socket: errno ' .. ffi.errno()) end
  local a = ffi.new('sun_t'); a.family = 1; ffi.copy(a.path, path)
  if ffi.C.bind(fd, a, ffi.sizeof(a)) ~= 0 then error('bind: errno ' .. ffi.errno()) end
  ffi.C.listen(fd, 64)
  return fd
end
function M.sigfd()                -- SIGTERM as a readable fd (no Lua callback from a signal handler)
  local s = ffi.new('sset_t')
  ffi.C.sigemptyset(s); ffi.C.sigaddset(s, 15); ffi.C.sigprocmask(0, s, nil)
  return ffi.C.signalfd(-1, s, 0x80000)
end
function M.serve(list)            -- list of {fd, obj}: one poll loop over all of them
  local n = #list + 1
  local p = ffi.new('pfd_t[?]', n)
  for i, e in ipairs(list) do p[i-1].fd, p[i-1].events = e[1], 1 end
  p[n-1].fd, p[n-1].events = M.sigfd(), 1
  while true do
    if ffi.C.poll(p, n, -1) > 0 then
      if p[n-1].revents ~= 0 then return end
      for i = 0, n - 2 do
        if p[i].revents ~= 0 then
          local c = ffi.C.accept(p[i].fd, nil, nil)
          if c >= 0 and M.answer(c, list[i+1][2]) then return end
        end
      end
    end
  end
end
return M
