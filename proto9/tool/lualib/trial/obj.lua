-- obj.lua: a Lua table of words served as a live aos proc (LuaJIT FFI): unix socket server, the proc's own words, read/write of value files.
local ffi = require 'ffi'
local bit = require 'bit'
local json = require 'json'
ffi.cdef[[
typedef struct { unsigned short family; char path[108]; } sun_t;
typedef struct { unsigned long v[16]; } sset_t;
typedef struct { int fd; short events; short revents; } pfd_t;
typedef struct { long sec; long nsec; } time_pair_t;
int socket(int,int,int); int bind(int,const void*,unsigned); int listen(int,int); int accept4(int,void*,void*,int);
int setsockopt(int,int,int,const void*,unsigned); int shutdown(int,int);
long read(int,void*,size_t); long send(int,const void*,size_t,int); int close(int); int unlink(const char*);
int open(const char*,int,...); int mkdir(const char*,unsigned);
int poll(pfd_t*,unsigned long,int); int sigemptyset(sset_t*); int sigaddset(sset_t*,int);
int sigprocmask(int,const sset_t*,sset_t*); int signalfd(int,const sset_t*,int);
int clock_gettime(int,time_pair_t*);
]]
local C = ffi.C
local CLOEXEC, EINTR, POLLIN, NOSIGNAL = 0x80000, 4, 1, 0x4000
local LINE_MAX, WAIT, STOP_WAIT = 4 * 1024 * 1024, 10, 2
local M = {}

-- ----- value files -----
function M.read(path)          -- the whole file, or nil when there is none
  local f, err, no = io.open(path, 'rb')
  if not f then
    if no == 2 then return nil end
    error('cannot read ' .. path:match('[^/]*$'), 0)
  end
  local s = f:read('*a'); f:close()
  return s
end

function M.write(path, text)   -- whole: a temp file, then rename
  local dir, name = path:match('^(.*)/([^/]*)$')
  local tmp = dir .. '/.' .. name .. '.tmp'
  local f = io.open(tmp, 'wb')
  local ok = f and f:write(text)
  if f then ok = f:close() and ok end
  if not (ok and os.rename(tmp, path)) then
    os.remove(tmp)
    error('cannot write ' .. name .. ' (nothing changed)', 0)
  end
end

-- ----- the words of a table -----
-- obj.help lists the words ("word<TAB>sentence" lines); obj[word]() takes no arguments, what it returns is the output, an error is exit 1.
local function words_of(obj)
  local lines, order = {}, {}
  for line in obj.help:gmatch('[^\n]+') do
    local w = line:match('^%S+')
    lines[w], order[#order + 1] = line .. '\n', w
  end
  local unknown = 'error: unknown word (nothing done); it takes: ' .. table.concat(order, ' ') .. ' help\n'
  return function(a)           -- argv -> exit code, text
    local w = a[1]
    if w == 'help' then
      if #a == 1 then return 0, obj.help end
      if #a == 2 and lines[a[2]] then return 0, lines[a[2]] end
      return 2, unknown
    end
    if not lines[w] then return 2, unknown end
    if #a == 2 and a[2] == 'help' then return 0, lines[w] end
    if #a > 1 then return 2, 'error: ' .. w .. ' takes no arguments (nothing done)\n' end
    local ok, v = pcall(obj[w])
    if not ok then return 1, 'error: ' .. tostring(v) .. '\n' end
    return 0, v == nil and '' or tostring(v) .. '\n'
  end
end

-- ----- the proc -----
local TOP = {{'ctl stop', 'stop this proc'}, {'state', "this proc's state"}, {'status', 'the same as state'},
             {'log', 'the last lines of its log'}}

local function log_tail(path)  -- the last 20 lines, at most 1024 bytes, from a whole line
  local f = io.open(path, 'rb')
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

local function proc_words(root, domain, sub, stop)
  local rows = {}
  for _, r in ipairs(TOP) do rows[#rows + 1] = r end
  rows[#rows + 1] = {domain, 'the ' .. domain .. ' domain'}
  rows[#rows + 1] = {'help [WORD...]', 'what this level takes; words after help go down to that level'}
  local list, by, names = {}, {}, {}
  for i, r in ipairs(rows) do
    list[i] = r[1] .. '\t' .. r[2] .. '\n'
    by[r[1]:gsub(' %[.*', '')] = list[i]
    names[i] = r[1]:match('^%S+')
  end
  list, names = table.concat(list), table.concat(names, ', ')
  local function unknown(what) return 2, 'error: ' .. what .. ' (nothing done). It takes: ' .. names .. '\n' end
  return function(a)           -- argv -> exit code, text
    local w = a[1]
    if not w then return unknown('a call needs a word') end
    if w == domain then return sub({unpack(a, 2)}) end
    if w == 'help' then
      if #a == 1 then return 0, list end
      if a[2] == domain then return sub({'help', unpack(a, 3)}) end
      local line = by[table.concat(a, ' ', 2)]
      if line then return 0, line end
      return unknown('help: not a word this level takes')
    end
    if #a > 1 and a[#a] == 'help' and by[table.concat(a, ' ', 1, #a - 1)] then return 0, by[table.concat(a, ' ', 1, #a - 1)] end
    local all = table.concat(a, ' ')
    if #a == 2 and all == 'ctl stop' then stop() return 0, '' end
    if #a == 1 and (w == 'state' or w == 'status') then return 0, M.read(root .. '/state') or 'running\n' end
    if #a == 1 and w == 'log' then
      local s = log_tail(root .. '/log')
      if s then return 0, s end
      return 1, 'error: ' .. root .. ' keeps no log\n'
    end
    return unknown('not a call here')
  end
end

-- ----- the first line -----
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

-- ----- sockets -----
local ts = ffi.new('time_pair_t')
local function now()
  C.clock_gettime(1, ts)
  return tonumber(ts.sec) + tonumber(ts.nsec) / 1e9
end

local function listen(dir)
  local path, dfd = dir .. '/.sock', nil
  C.unlink(path)
  if #path >= 108 then         -- too long for a socket address: go through an open fd of the folder
    dfd = C.open(dir, bit.bor(0x200000, CLOEXEC))
    path = '/proc/self/fd/' .. dfd .. '/.sock'
  end
  local fd = C.socket(1, 1 + CLOEXEC + 0x800, 0)
  local a = ffi.new('sun_t'); a.family = 1; ffi.copy(a.path, path)
  if fd < 0 or C.bind(fd, a, ffi.sizeof(a)) ~= 0 or C.listen(fd, 64) ~= 0 then error('cannot listen: errno ' .. ffi.errno(), 0) end
  if dfd then C.close(dfd) end
  return fd
end

local function send_all(fd, s)
  local p, sent = ffi.cast('const char*', s), 0
  while sent < #s do
    local n = tonumber(C.send(fd, p + sent, #s - sent, NOSIGNAL))
    if n > 0 then sent = sent + n
    elseif not (n < 0 and ffi.errno() == EINTR) then return end      -- gone, or SO_SNDTIMEO ran out
  end
end

local function reply(c, rc, text)
  send_all(c.fd, (#text > 0 and ('o %d\n'):format(#text) .. text or '') .. ('x %d\n'):format(rc))
  C.shutdown(c.fd, 1)          -- then what the caller still sends is read and thrown away
  c.drain, c.parts, c.till = true, nil, now() + WAIT
end

local function answer(c, handle, line)
  local ok, argv = pcall(argv_of, line)
  if not ok then return reply(c, 2, 'error: the first line (the argv) is not well formed. Nothing was done\n') end
  local fine, rc, text = pcall(handle, argv)
  if not fine then rc, text = 1, 'error: internal error: ' .. tostring(rc) .. '\n' end
  reply(c, rc, text)
end

local buf = ffi.new('char[65536]')
local function readable(c, handle)      -- -> true when the connection is finished with
  local n = tonumber(C.read(c.fd, buf, 65536))
  if n < 0 then return ffi.errno() ~= EINTR end
  if c.drain then return n == 0 end
  if n == 0 then
    if c.size == 0 then return true end
    answer(c, handle, table.concat(c.parts))
    return true
  end
  local s = ffi.string(buf, n)
  local nl = s:find('\n', 1, true)
  c.size = c.size + (nl or n)
  c.parts[#c.parts + 1] = nl and s:sub(1, nl - 1) or s
  if c.size > LINE_MAX then reply(c, 2, 'error: the first line is too long. Nothing was done\n')
  elseif nl then answer(c, handle, table.concat(c.parts)) end
  return false
end

local function accept(lfd, conns)
  local fd = C.accept4(lfd, nil, nil, CLOEXEC)
  if fd < 0 then
    local no = ffi.errno()
    if no == 23 or no == 24 then C.poll(nil, 0, 100) end      -- out of fds: wait, do not spin
    return
  end
  local tv = ffi.new('time_pair_t', 2, 0)
  C.setsockopt(fd, 1, 21, tv, ffi.sizeof(tv))                 -- SOL_SOCKET, SO_SNDTIMEO
  conns[#conns + 1] = {fd = fd, parts = {}, size = 0, till = now() + WAIT}
end

local function signals()       -- SIGINT and SIGTERM as a readable fd
  local s = ffi.new('sset_t')
  C.sigemptyset(s); C.sigaddset(s, 2); C.sigaddset(s, 15); C.sigprocmask(0, s, nil)
  return C.signalfd(-1, s, CLOEXEC)
end

local function serve(root, domain, obj)
  local function log(msg) io.stderr:write(os.date('!%Y-%m-%dT%H:%M:%SZ'), ' ', domain, ': ', msg, '\n') end
  local sigfd, lfd = signals(), nil
  local conns, stopping = {}, nil
  local function stop()
    if stopping then return end
    stopping = now() + STOP_WAIT
    log('stopping')
    pcall(M.write, root .. '/state', 'stopping\n')
    C.unlink(root .. '/.sock'); C.close(lfd); lfd = nil
  end
  local handle = proc_words(root, domain, words_of(obj), stop)
  lfd = listen(root)
  M.write(root .. '/state', 'running\n')
  while not stopping or (#conns > 0 and now() < stopping) do
    local n = #conns + 2
    local p = ffi.new('pfd_t[?]', n)
    p[0].fd, p[0].events = sigfd, POLLIN
    p[1].fd, p[1].events = lfd or -1, POLLIN
    for i, c in ipairs(conns) do p[i + 1].fd, p[i + 1].events = c.fd, POLLIN end
    local got = C.poll(p, n, (#conns > 0 or stopping) and 200 or -1)
    if got < 0 then
      if ffi.errno() ~= EINTR then error('poll: errno ' .. ffi.errno(), 0) end
    else
      local t, keep = now(), {}
      for i, c in ipairs(conns) do
        local done = false
        if p[i + 1].revents ~= 0 then done = readable(c, handle) end
        if done or t > c.till then C.close(c.fd) else keep[#keep + 1] = c end
      end
      conns = keep
      if p[0].revents ~= 0 then
        C.read(sigfd, buf, 128)
        stop()
      end
      if lfd and p[1].revents ~= 0 then accept(lfd, conns) end
    end
  end
  for _, c in ipairs(conns) do
    if not c.drain then reply(c, 1, 'error: stopping before the request came: nothing done\n') end
    C.close(c.fd)
  end
  os.remove(root .. '/state')
  log('stopped')
end

local HINT = 'this is a source folder: start it by "aos req <a kernel> kernel exec <this folder>", then call "<its root> %s ..."'

-- what a source folder's .exec calls: new(dir) -> the table of words, dir = X/<domain>
function M.main(domain, new, argv)
  local hint = HINT:format(domain)
  local root = os.getenv('AOS_PROC_SELF') or ''
  if #argv == 1 and argv[1] == 'help' then print(hint) return 0 end
  if #argv > 0 or root:sub(1, 1) ~= '/' then print('error: nothing done; ' .. hint) return 2 end
  local dir = root .. '/' .. domain
  C.mkdir(dir, 448)
  serve(root, domain, new(dir))
  return 0
end

return M
