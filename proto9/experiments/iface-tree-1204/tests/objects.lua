-- tests/objects.lua: Lua-table objects (and two odd interfaces) for the tests and the README.
local proc = setmetatable({ ctl = "exit <code>" }, { proc = "/proc/1" })   -- a proc: escape area holds proc
local a, b = {}, {}                                                       -- two interfaces that need each other
setmetatable(a, { needs = { b = b } })
setmetatable(b, { needs = { a = a } })

return {
  kernel = { exec = "x", procs_ctl = "x", procs = { p1 = proc } },        -- fits kernel-a01 and kernel-a02
  ["bad-kernel"] = { exec = "x", procs_ctl = "x", procs = { p1 = proc, junk = "not a proc" } },
  proc = proc,
  ["dot-aos-key"] = { [".aos"] = { proc = "/proc/1" } },                  -- a key named .aos, no metatable
  ["dot-aos-iface"] = { [".aos"] = { proc = "x" } },                      -- the same, used as an interface
  list = { "first", "second" },                                           -- keys 1, 2 (numbers)
  loop = a,
}
