-- tinyjit.lua: one aos request from LuaJIT, FFI only. luajit tinyjit.lua X/.sock WORDS... ; env N=<n> repeats in one process
local ffi = require("ffi")
ffi.cdef[[
typedef struct { uint16_t family; char path[108]; } sun_t;
typedef struct { long sec; long nsec; } ts_t;
int socket(int, int, int); int connect(int, const sun_t *, uint32_t); long send(int, const char *, size_t, int);
long recv(int, void *, size_t, int); int shutdown(int, int); int close(int); int clock_gettime(int, ts_t *);
]]
local C, buf_c = ffi.C, ffi.new("char[65536]")
local esc = { ['"'] = '\\"', ['\\'] = '\\\\', ['\n'] = '\\n', ['\t'] = '\\t' }
local function quoted(a)
  if a ~= "" and a:sub(1, 1) ~= '"' and not a:find("%s") then return a end
  return '"' .. a:gsub('[%c"\\]', function(c) return esc[c] or string.format("\\u%04x", c:byte()) end) .. '"'
end
local function once(path, line)
  local sa = ffi.new("sun_t"); sa.family = 1; ffi.copy(sa.path, path)
  local fd = C.socket(1, 1, 0)
  if C.connect(fd, sa, ffi.sizeof(sa)) < 0 then C.close(fd) io.stderr:write("cannot connect\n") return 126 end
  C.send(fd, line, #line, 0x4000)
  C.shutdown(fd, 1)
  local buf = ""
  while true do
    local k, n, rest = buf:match("^([oex]) (%d+)\n()")
    if k == "x" then C.close(fd) return tonumber(n) end
    if k and #buf - rest + 1 >= tonumber(n) then
      local w = k == "o" and io.stdout or io.stderr
      w:write(buf:sub(rest, rest + n - 1)); w:flush()
      buf = buf:sub(rest + n)
    else
      local got = tonumber(C.recv(fd, buf_c, 65536, 0))
      if got <= 0 then break end
      buf = buf .. ffi.string(buf_c, got)
    end
  end
  C.close(fd) io.stderr:write("reply not whole\n") return 125
end
local function now() local t = ffi.new("ts_t"); C.clock_gettime(1, t); return tonumber(t.sec) * 1e3 + tonumber(t.nsec) / 1e6 end
local words = {}
for i = 2, #arg do words[#words + 1] = quoted(arg[i]) end
local line, N = table.concat(words, " ") .. "\n", tonumber(os.getenv("N"))
if not N then os.exit(once(arg[1], line)) end
local t0, rc = now()
for _ = 1, N do rc = once(arg[1], line) end
io.stderr:write(string.format("loop ms/call %.4f\n", (now() - t0) / N))
os.exit(rc)
