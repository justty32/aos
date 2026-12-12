-- 2-tool.lua: a tool folder (tooldef: .exec + tooldef.json) made with aos.tool and put in a folder with its meta; usage: aos-lua examples/2-tool.lua OUT
local aos = require "aos"

local shout = aos.tool {
  name = "shout",
  description = "Say the text back in capitals.",
  input = { type = "object", properties = { text = { type = "string" } }, required = { "text" } },
  exec = aos.cmd { "tr", "a-z", "A-Z" },                   -- stdin is the JSON of the arguments
}

local t = aos.dir {
  shout,                                                   -- no key: named by the tool's name (shout/)
  aos.meta { about = "one tool" },                         -- .aosm ({"meta": "meta.json"}) + meta.json
}

io.write(aos.show(t))
aos.build(t, arg[1] or "tool-out")
