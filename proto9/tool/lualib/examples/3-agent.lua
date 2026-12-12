-- 3-agent.lua: an agent source folder with a tool and two tracks (a deterministic one and the model as the other); usage: AOS_HOME=<home> aos-lua examples/3-agent.lua OUT [RUNTIME]
local aos = require "aos"

local rt = aos.runtime { runtime = arg[2] }                -- arg[2], else $AOS_HOME/lib/agent-1207
local a = aos.agent {
  name = "desk-clerk",
  runtime = rt,
  system = "You are a desk clerk.\n",
  tools = { aos.tool { name = "now", description = "UTC time.", exec = aos.cmd "date -u +%Y-%m-%dT%H:%M:%SZ" } },
  pick = "priority",
}
-- a deterministic track: when the user line matches, its program answers instead of the model
a:track {
  name = "greet", weight = 9, when = "^(hi|hello)",
  run = aos.exec '#!/bin/sh\necho \'{"text": "Hello, how can I help?"}\'\n',
}
-- the chaotic one: the model, the lowest weight
a:track { name = "llm", weight = 1, llm = rt .. "/fake-llm --model clerk" }

io.write(aos.show(a))
aos.build(a, arg[1] or "agent-out")
