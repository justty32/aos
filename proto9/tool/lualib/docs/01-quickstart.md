lualib 的五分鐘上手：命令列用法與三個例子（最小的夾、工具夾、agent 原始碼夾）。

← [README](../README.md)

## 五分鐘上手

```sh
L=~/repo/aos/proto9/tool/lualib/aos-lua
$L my.lua out            # run my.lua (arg[1] = out); every aos.build in it writes
$L --show my.lua out     # dry run: every aos.build prints the tree, writes nothing
$L --lua luajit my.lua   # pick the Lua (default: the first of lua5.4, lua, luajit, lua5.1)
```

自己的程式裡用：`package.path = "<…>/proto9/tool/lualib/?.lua;" .. package.path` 之後 `local aos = require "aos"`。

### 例一：一個最小的夾（`examples/1-minimal.lua`）

```lua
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
```

`aos.show` 印出（路徑 TAB 種類 TAB 大小或連結目標）：

```
.aos-lua-built	file	70
README.txt	file	33
date	exec	28
hello	exec	21
latest	link	README.txt
notes	dir
notes/todo.md	file	14
```

### 例二：一個工具夾（`examples/2-tool.lua`）

```lua
local aos = require "aos"

local shout = aos.tool {
  name = "shout",
  description = "Say the text back in capitals.",
  input = { type = "object", properties = { text = { type = "string" } }, required = { "text" } },
  exec = aos.cmd { "tr", "a-z", "A-Z" },                   -- stdin is the JSON of the arguments
}

local t = aos.dir {
  shout,                                                   -- no key: named by the tool's name (shout/)
  aos.meta { about = "one tool" },                         -- meta.json (the default meta, no .aosm)
}

io.write(aos.show(t))
aos.build(t, arg[1] or "tool-out")
```

```
.aos-lua-built	file	70
meta.json	file	22
shout	dir
shout/.exec	exec	37
shout/tooldef.json	file	168
```

### 例三：agent 原始碼夾（`examples/3-agent.lua`）

```lua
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
```

`AOS_HOME=/opt/aos aos-lua examples/3-agent.lua out` 印出：

```
.aos-lua-built	file	70
.exec	exec	321
agent	dir
agent/llm	file	40
agent/system.md	file	22
agent/tools	dir
agent/tools/clock	dir
agent/tools/clock/.exec	exec	48
agent/tools/clock/tooldef.json	file	99
agent/tools/now	exec	352
meta.json	file	74
```

`runtime` 在 `$AOS_HOME` 底下（預設），`.exec` 就是一支小 sh 程式（執行時讀 `AOS_HOME`），`meta.json` 帶 `"mapping": {".exec": "$AOS_HOME/lib/agent/agent-src"}`；`now` 也是小程式。這樣的夾可以 `cp -r` 到別處，安裝搬了也照跑。給 `runtime` 一個 `$AOS_HOME` 之外的絕對路徑，`.exec` 就是連到那裡的絕對連結（這種夾不可搬）。
