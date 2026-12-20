-- 3-agent.lua: an agent source folder with two tools and the model; usage: AOS_HOME=<home> aos-lua examples/3-agent.lua OUT [RUNTIME]
local aos = require "aos"

local rt = aos.runtime { runtime = arg[2] }                -- arg[2], else $AOS_HOME/lib/agent
local a = aos.agent {
  name = "desk-clerk",
  runtime = rt,
  system = "You are a desk clerk.\n",
  tools = {
    aos.tool { name = "clock", description = "UTC time.", exec = aos.cmd "date -u +%Y-%m-%dT%H:%M:%SZ" },
    "$AOS_HOME/tool/base/now",                              -- a tool of the install: written as a small program, not a link
  },
  llm = arg[2] and (rt .. "/../llm/fake-llm --model fake") or "$AOS_HOME/lib/llm/fake-llm --model fake",
}
io.write(aos.show(a))
aos.build(a, arg[1] or "agent-out")
