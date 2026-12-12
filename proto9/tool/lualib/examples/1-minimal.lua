-- 1-minimal.lua: the smallest example of aos.lua: a folder with a text file, an executable, a one-line command, a link and a sub-folder; usage: aos-lua examples/1-minimal.lua OUT
local aos = require "aos"

local t = aos.dir {
  ["README.txt"] = "A folder written as a Lua table.\n",   -- a string is a file, its bytes as given
  hello = aos.exec "#!/bin/sh\necho hello\n",              -- an executable file (0755)
  date = aos.cmd "date -u",                                -- a one-line command: #!/bin/sh + exec date -u "$@"
  latest = aos.link "README.txt",                          -- a symbolic link, the target as written
  notes = { ["todo.md"] = "- nothing yet\n" },             -- a plain table is a sub-folder
}

io.write(aos.show(t))
aos.build(t, arg[1] or "minimal-out")
