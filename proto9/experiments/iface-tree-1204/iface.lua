-- iface.lua: the same interfaces as iface/, written as Lua tables (the escape area is the metatable).
local kernel01 = setmetatable({
  exec = "exec it: K/exec <target> [args...] starts the target inside K and waits; its exit code, 126/127, 125.",
}, { table = "kernel" })            -- its table: an object's .aos/kernel (its metatable's kernel, for a Lua object)
local proc01 = setmetatable({}, { [".aos"] = {
  proc = "read it: a link into /proc/<PID> of the running process; counts if it resolves and is not a zombie.",
} })
local procs01 = setmetatable({}, {
  description = "read it: a roster, one member per live proc. The names are not fixed. Every member fits proc-a01.",
})
local kernel02 = setmetatable({
  exec = kernel01.exec,              -- "first fit kernel-a01": the same leaf, referenced, not copied
  procs = procs01,
  procs_ctl = "exec it: K/procs_ctl kill <name> | add <name> <abs path>; 0 done, 1 refused, 2 usage, 125.",
}, { table = "kernel", description = "A kernel that keeps a roster of what it runs. First fit kernel-a01." })
local agent01 = setmetatable({}, { [".aos"] = { [".meta"] = {
  call = "exec it: calling the object runs its .aos/.meta/call. This is the agent's entry.",
} } })

return { ["kernel-a01"] = kernel01, ["kernel-a02"] = kernel02, ["procs-a01"] = procs01,
         ["proc-a01"] = proc01, ["agent-a01"] = agent01 }
