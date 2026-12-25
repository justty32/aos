-- sys.lua: the system calls the world needs (LuaJIT FFI, every fd CLOEXEC and non-blocking), and whole-file reads and writes.
local ffi = require 'ffi'
local bit = require 'bit'
ffi.cdef[[
typedef struct { unsigned short family; char path[108]; } sun_t;
typedef struct { unsigned long v[16]; } sset_t;
typedef struct { int fd; short events; short revents; } pfd_t;
typedef struct { long sec; long nsec; } time_pair_t;
typedef struct { time_pair_t every; time_pair_t first; } itimer_pair_t;
typedef struct { unsigned long cur; unsigned long max; } rlim_pair_t;
typedef struct { unsigned long ino; long off; unsigned short reclen; unsigned char type; char name[256]; } dirent_t;
int socket(int,int,int); int bind(int,const void*,unsigned); int listen(int,int); int accept4(int,void*,void*,int); int connect(int,const void*,unsigned);
int shutdown(int,int); long read(int,void*,size_t); long write(int,const void*,size_t); long send(int,const void*,size_t,int);
int close(int); int unlink(const char*); int rmdir(const char*); int open(const char*,int,...); int mkdir(const char*,unsigned); int fcntl(int,int,...);
int poll(pfd_t*,unsigned long,int); int sigemptyset(sset_t*); int sigaddset(sset_t*,int); int sigprocmask(int,const sset_t*,sset_t*);
int signalfd(int,const sset_t*,int); void *signal(int,void*); int clock_gettime(int,time_pair_t*);
int setitimer(int,const itimer_pair_t*,void*); int getrlimit(int,rlim_pair_t*); int setrlimit(int,const rlim_pair_t*);
void *opendir(const char*); dirent_t *readdir(void*); int closedir(void*); char *realpath(const char*,char*);
int pipe2(int*,int); int kill(int,int); int waitpid(int,int*,int); long syscall(long,...); extern char **environ;
int posix_spawn_file_actions_init(void*); int posix_spawn_file_actions_adddup2(void*,int,int); int posix_spawn_file_actions_destroy(void*);
int posix_spawnattr_init(void*); int posix_spawnattr_setflags(void*,short); int posix_spawnattr_setpgroup(void*,int);
int posix_spawnattr_setsigmask(void*,const sset_t*); int posix_spawnattr_setsigdefault(void*,const sset_t*); int posix_spawnattr_destroy(void*);
int posix_spawnp(int*,const char*,const void*,const void*,const void*,const void*);
]]
local C = ffi.C
local CLOEXEC, NONBLOCK = 0x80000, 0x800
local M = {POLLIN = 1, POLLOUT = 4, POLLERR = 8, POLLHUP = 16, EINTR = 4, EAGAIN = 11}

local ts = ffi.new('time_pair_t')
function M.now()
  C.clock_gettime(1, ts)
  return tonumber(ts.sec) + tonumber(ts.nsec) / 1e9
end

function M.errno() return ffi.errno() end
function M.close(fd) C.close(fd) end
function M.shutdown(fd) C.shutdown(fd, 1) end
function M.unlink(path) C.unlink(path) end
function M.mkdir(path) C.mkdir(path, 448) end
function M.rmdir(path) C.rmdir(path) end

local buf = ffi.new('char[65536]')
function M.read(fd)           -- -> the bytes ('' = end), or nil when there is nothing now or it is broken (second value: errno)
  local n = tonumber(C.read(fd, buf, 65536))
  if n < 0 then return nil, ffi.errno() end
  return ffi.string(buf, n)
end

local function put(call, fd, s, from, ...)      -- -> how many bytes went, nil and errno when none
  local n = tonumber(call(fd, ffi.cast('const char*', s) + from, #s - from, ...))
  if n < 0 then return nil, ffi.errno() end
  return n
end
function M.send(fd, s, from) return put(C.send, fd, s, from, 0x4000) end      -- MSG_NOSIGNAL
function M.write(fd, s, from) return put(C.write, fd, s, from) end

-- a socket address of dir/.sock; a path too long for one goes through an open fd of the folder
local function with_address(dir, fn)
  local path, dfd = dir .. '/.sock', nil
  if #path >= 108 then
    dfd = C.open(dir, bit.bor(0x200000, CLOEXEC))
    if dfd < 0 then return nil, ffi.errno() end
    path = '/proc/self/fd/' .. dfd .. '/.sock'
  end
  local a = ffi.new('sun_t'); a.family = 1; ffi.copy(a.path, path)
  local fd = C.socket(1, 1 + CLOEXEC + NONBLOCK, 0)
  local ok = fd >= 0 and fn(fd, a, ffi.sizeof(a))
  local no = ffi.errno()
  if dfd then C.close(dfd) end
  if ok then return fd end
  if fd >= 0 then C.close(fd) end
  return nil, no
end

function M.listen(dir)
  C.unlink(dir .. '/.sock')
  local fd, no = with_address(dir, function(fd, a, n) return C.bind(fd, a, n) == 0 and C.listen(fd, 64) == 0 end)
  if not fd then error('cannot listen in ' .. dir .. ': errno ' .. tostring(no), 0) end
  return fd
end
function M.connect(dir) return with_address(dir, function(fd, a, n) return C.connect(fd, a, n) == 0 end) end
function M.accept(lfd)
  local fd = C.accept4(lfd, nil, nil, CLOEXEC + NONBLOCK)
  if fd < 0 then return nil, ffi.errno() end
  return fd
end

-- list = {{fd, events}, ...} -> the revents by the same index; ms < 0: no limit
function M.poll(list, ms)
  local n = #list
  local p = ffi.new('pfd_t[?]', n + 1)
  for i = 1, n do p[i - 1].fd, p[i - 1].events = list[i][1], list[i][2] end
  local got = C.poll(p, n, ms)
  if got < 0 and ffi.errno() ~= M.EINTR then error('poll: errno ' .. ffi.errno(), 0) end
  local rev = {}
  for i = 1, n do rev[i] = got > 0 and p[i - 1].revents or 0 end
  return rev
end

local function sigset(...)
  local s = ffi.new('sset_t')
  C.sigemptyset(s)
  for i = 1, select('#', ...) do C.sigaddset(s, (select(i, ...))) end
  return s
end

function M.signals()          -- SIGINT and SIGTERM as a readable fd; SIGPIPE ignored
  C.signal(13, ffi.cast('void*', 1))
  local s = sigset(2, 15)
  C.sigprocmask(0, s, nil)
  return C.signalfd(-1, s, CLOEXEC + NONBLOCK)
end

-- after this many CPU seconds SIGPROF ends the whole process; 0 takes the timer off
local timer = ffi.new('itimer_pair_t')
function M.watchdog(seconds)
  timer.first.sec = seconds
  C.setitimer(2, timer, nil)
end

-- soft limit of the address space: what the process has now + more bytes
function M.limit_memory(more)
  local size = tonumber((M.read_file('/proc/self/status') or ''):match('VmSize:%s*(%d+)'))
  if not size then return end
  local r = ffi.new('rlim_pair_t')
  C.getrlimit(9, r)
  r.cur = size * 1024 + more
  C.setrlimit(9, r)
end

-- start argv with three pipes, in its own process group -> {pid, pidfd, stdin, stdout, stderr}
function M.spawn(argv)
  local ends = {}
  for i = 1, 3 do
    local p = ffi.new('int[2]')
    if C.pipe2(p, CLOEXEC) ~= 0 then
      for _, e in ipairs(ends) do C.close(e[1]); C.close(e[2]) end
      return nil, 'no pipe: errno ' .. ffi.errno()
    end
    local mine, theirs = p[1], p[0]
    if i > 1 then mine, theirs = p[0], p[1] end
    C.fcntl(mine, 4, ffi.new('int', NONBLOCK))
    ends[i] = {mine, theirs}
  end
  local actions, attr = ffi.new('long[32]'), ffi.new('long[64]')
  C.posix_spawn_file_actions_init(actions)
  C.posix_spawnattr_init(attr)
  for i = 1, 3 do C.posix_spawn_file_actions_adddup2(actions, ends[i][2], i - 1) end
  C.posix_spawnattr_setflags(attr, 2 + 4 + 8)          -- SETPGROUP, SETSIGDEF, SETSIGMASK
  C.posix_spawnattr_setpgroup(attr, 0)
  C.posix_spawnattr_setsigdefault(attr, sigset(13))
  C.posix_spawnattr_setsigmask(attr, sigset())
  local args = ffi.new('const char*[?]', #argv + 1)
  for i, a in ipairs(argv) do args[i - 1] = a end
  local pid = ffi.new('int[1]')
  local rc = C.posix_spawnp(pid, argv[1], actions, attr, args, C.environ)
  C.posix_spawn_file_actions_destroy(actions)
  C.posix_spawnattr_destroy(attr)
  for _, e in ipairs(ends) do C.close(e[2]) end
  local p = {pid = pid[0], stdin = ends[1][1], stdout = ends[2][1], stderr = ends[3][1]}
  if rc ~= 0 then
    for _, e in ipairs(ends) do C.close(e[1]) end
    return nil, 'cannot start ' .. argv[1] .. ': errno ' .. rc
  end
  p.pidfd = tonumber(C.syscall(434, ffi.new('int', p.pid), ffi.new('int', 0)))      -- pidfd_open
  return p
end

function M.killgroup(pid) C.kill(-pid, 9) end
function M.wait(pid)          -- reap it -> exit code
  local st = ffi.new('int[1]')
  while C.waitpid(pid, st, 0) < 0 do
    if ffi.errno() ~= M.EINTR then return 1 end
  end
  local s = st[0]
  return s % 128 == 0 and math.floor(s / 256) % 256 or 128 + s % 128
end

-- ----- files -----
function M.read_file(path)    -- the whole file, or nil when there is none
  local f, err, no = io.open(path, 'rb')
  if not f then
    if no == 2 then return nil end
    error('cannot read ' .. path:match('[^/]*$'), 0)
  end
  local s = f:read('*a'); f:close()
  return s
end

function M.write_file(path, text)     -- whole: a temp file, then rename
  local dir, name = path:match('^(.*)/([^/]*)$')
  local tmp = (dir or '.') .. '/.' .. (name or path) .. '.tmp'
  local f = io.open(tmp, 'wb')
  local ok = f and f:write(text)
  if f then ok = f:close() and ok end
  if not (ok and os.rename(tmp, path)) then
    os.remove(tmp)
    error('cannot write ' .. (name or path) .. ' (nothing changed)', 0)
  end
end

function M.append(path, text)
  local f = io.open(path, 'ab')
  local ok = f and f:write(text)
  if f then ok = f:close() and ok end
  if not ok then error('cannot write ' .. path:match('[^/]*$'), 0) end
end

function M.ls(dir)            -- the names in a folder, sorted, without the dot ones
  local names, d = {}, C.opendir(dir)
  if d == nil then return names end
  while true do
    local e = C.readdir(d)
    if e == nil then break end
    local name = ffi.string(e.name)
    if name:sub(1, 1) ~= '.' then names[#names + 1] = name end
  end
  C.closedir(d)
  table.sort(names)
  return names
end

function M.realpath(path)
  local out = ffi.new('char[4096]')
  if C.realpath(path, out) == nil then return nil end
  return ffi.string(out)
end

return M
