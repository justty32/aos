-- iface.lua: the same four interfaces as iface/, written as Lua tables (escape area = metatable).
local kernel01 = {
  exec = "Executable. K/exec <target> [args...]: start target inside K and wait; its exit code, 126/127, 125.",
}
local proc01 = setmetatable({}, { [".aos"] = {
  proc = "Link to /proc/<PID> of the running process; counts if it resolves and is not a zombie.",
} })
local kernel02 = setmetatable({
  procs = setmetatable({}, {
    doc = "The roster: one member per live proc the kernel knows (a folder it started, or a link it added).",
    each = proc01,
  }),
  procs_ctl = "Executable. K/procs_ctl kill <name> | add <name> <abs path>; 0 done, 1 refused, 2 usage, 125.",
}, { needs = { ["kernel-a01"] = kernel01 } })
local agent01 = setmetatable({}, { [".aos"] = { [".meta"] = {
  call = "The agent's entry: aos-call <folder> runs <folder>/.aos/.meta/call.",
} } })

return { ["kernel-a01"] = kernel01, ["kernel-a02"] = kernel02, ["proc-a01"] = proc01, ["agent-a01"] = agent01 }
