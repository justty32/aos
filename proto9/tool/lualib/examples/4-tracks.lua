-- 4-tracks.lua: an agent that answers from three weighted tracks (greet, report, and the model as the last one), run by tracks-llm; usage: AOS_HOME=<home> aos-lua examples/4-tracks.lua OUT [random SEED]
local aos = require "aos"

local rt = aos.runtime()                                   -- $AOS_HOME/lib/agent-1207 (or give runtime = "...")
local pick, seed = arg[2] or "priority", tonumber(arg[3])

local a = aos.agent {
  name = "desk-clerk",
  runtime = rt,
  system = "You are a desk clerk.\n",
  pick = pick,                                             -- priority: the highest weight that fits; random: drawn by weight
  tracks_llm = seed and { seed = seed } or nil,            -- random with a seed: the same questions pick the same tracks
}

-- greet: a line that starts with hi or hello; plain text is wrapped as the answer
a:track {
  name = "greet", weight = 9, when = "^(hi|hello)",
  run = aos.cmd { "echo", "Hello from the greet track." },
}

-- report: when a program says the sentence asks for a report; the answer reads the request JSON on stdin
a:track {
  name = "report", weight = 5,
  when_exec = [[#!/usr/bin/env python3
import json, sys
req = json.load(sys.stdin)
said = " ".join(r.get("text", "") for r in req.get("round") or [])
sys.exit(0 if "report" in said.lower() else 1)
]],
  run = [[#!/usr/bin/env python3
import json, sys
req = json.load(sys.stdin)
said = " ".join(r.get("text", "") for r in req.get("round") or [])
print(json.dumps({"text": "Report track: you said %r." % said, "calls": []}))
]],
}

-- the chaotic one: the model (here the prototype's stand-in), the lowest weight; it fits always
a:track { name = "llm", weight = 1, llm = rt .. "/fake-llm --model clerk" }

io.write(aos.show(a))
aos.build(a, arg[1] or "tracks-out")
