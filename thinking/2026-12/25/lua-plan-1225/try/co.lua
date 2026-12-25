-- One LuaJIT process serving a .sock, one coroutine per request; `ask` gives way while it waits. usage: luajit co.lua MY.sock SLOW.sock (co.py starts it)
local ffi, bit = require 'ffi', require 'bit'
ffi.cdef[[
typedef struct { unsigned short family; char path[108]; } sun_t;
typedef struct { int fd; short events; short revents; } pfd_t;
int socket(int,int,int); int bind(int,const void*,unsigned); int listen(int,int); int accept4(int,void*,void*,int);
int connect(int,const void*,unsigned); long read(int,void*,size_t); long write(int,const void*,size_t);
int close(int); int unlink(const char*); int poll(pfd_t*,unsigned long,int);
]]
local C = ffi.C
local NONBLOCK, CLOEXEC = 2048, 0x80000
local IN, OUT, EAGAIN = 1, 4, 11
local buf = ffi.new('char[65536]')
local waiting = {}                       -- fd -> {co, events}

local function addr(path)
  assert(#path < 108, 'socket path too long')
  local a = ffi.new('sun_t'); a.family = 1; ffi.copy(a.path, path); return a
end
local function wait(fd, ev) coroutine.yield(fd, ev) end
local function recv(fd)
  while true do
    local n = tonumber(C.read(fd, buf, 65536))
    if n >= 0 then return ffi.string(buf, n) end
    assert(ffi.errno() == EAGAIN, 'read'); wait(fd, IN)
  end
end
local function send(fd, s)
  local p, sent = ffi.cast('const char*', s), 0
  while sent < #s do
    local n = tonumber(C.write(fd, p + sent, #s - sent))
    if n > 0 then sent = sent + n else assert(ffi.errno() == EAGAIN, 'write'); wait(fd, OUT) end
  end
end
local function ask(path, line)           -- a request to another .sock: gives way while the reply is coming
  local fd = C.socket(1, 1 + NONBLOCK + CLOEXEC, 0)
  local a = addr(path)
  assert(C.connect(fd, a, ffi.sizeof(a)) == 0, 'connect')
  send(fd, line .. '\n')
  local all = {}
  while true do
    local s = recv(fd)
    if s == '' then break end
    all[#all+1] = s
  end
  C.close(fd)
  return table.concat(all)
end

local count, slow = 0, arg[2]
local function serve(c)
  local line = ''
  while not line:find('\n', 1, true) do
    local s = recv(c)
    if s == '' then C.close(c) return end
    line = line .. s
  end
  local w = line:match('^%S*')
  local rc, out = 0, ''
  if w == 'get' then out = count .. '\n'
  elseif w == 'ask' then
    local r = ask(slow, 'q'); count = count + 1; out = r
  else rc, out = 2, 'error: unknown word; see help\n' end
  send(c, (#out > 0 and ('o %d\n'):format(#out) .. out or '') .. ('x %d\n'):format(rc))
  C.close(c)
end

local ls = C.socket(1, 1 + NONBLOCK + CLOEXEC, 0)
C.unlink(arg[1])
local a = addr(arg[1])
assert(C.bind(ls, a, ffi.sizeof(a)) == 0, 'bind'); assert(C.listen(ls, 128) == 0)
local function step(co, ...)
  local ok, fd, ev = coroutine.resume(co, ...)
  if not ok then io.stderr:write('request failed: ', tostring(fd), '\n')
  elseif coroutine.status(co) == 'suspended' then waiting[fd] = {co, ev} end
end
local pfd = ffi.new('pfd_t[1024]')
while true do
  local n = 1
  pfd[0].fd, pfd[0].events = ls, IN
  for fd, w in pairs(waiting) do pfd[n].fd, pfd[n].events = fd, w[2]; n = n + 1 end
  if C.poll(pfd, n, -1) > 0 then
    for i = 1, n - 1 do
      if pfd[i].revents ~= 0 then
        local w = waiting[pfd[i].fd]; waiting[pfd[i].fd] = nil; step(w[1])
      end
    end
    if pfd[0].revents ~= 0 then
      local c = C.accept4(ls, nil, nil, NONBLOCK + CLOEXEC)
      if c >= 0 then step(coroutine.create(serve), c) end
    end
  end
end
