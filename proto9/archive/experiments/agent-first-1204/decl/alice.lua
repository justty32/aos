---@meta aos/agent
-- alice: the same signatures as alice.json, written LuaLS style (candidate 2 of signatures section 6).
---@class message { role: "system"|"user"|"assistant"|"tool", text: string, calls?: { name: string, args: string }[] }
---@alias id string

---Start one (call the source folder); runs until killed.
---With q3=b and text: one round only, returns the final answer and exits.
---@param switches? "--q1=a"|"--q1=b"|"--q2=a"|"--q2=b"|"--q3=a"|"--q3=b"|"--q3=c"
---@param text? string
---@return alice
function agent(switches, text) end

---@class alice : aos.proc                       state, .aos/proc, .aos/decl come from aos proc
---@field say     fun(text: string): id          0 received, 2 usage, 3 not running
---@field ask     fun(text: string): string      0 answer, 1 no answer this round, 3 not running, 4 ended first
---@field state   string                         "name: value" lines: aos_name aos_pid stage queue switches
---@field prompts message[]                      q2=a: call it to print; q2=b: a folder, one file each
---@field llm     fun(prompts: message[], tools: table): message
---@field tools   table<string, fun(args: string): string>   each one's signature in tools/.aos/decl
---@overload fun(text: string): string           calling the live folder = ask (q3=a, b; not with q3=c)
