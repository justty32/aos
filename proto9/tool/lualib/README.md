用 lua 表寫一個 aos 資料夾、再真的寫出來的小 lib：`aos.lua`（一個檔，純 lua，lua 5.1、5.4、5.5、luajit 都能跑）與命令列 `aos-lua`；能寫一般的夾、工具夾、agent 原始碼夾（含軌跡夾）。

# proto9/tool/lualib：lua 表 → aos 資料夾

← [proto9/tool](../README.md)｜規範：[基礎通用規範](../../spec/aos/base.md)（`.aosm`、`.exec`）、[擴充通用規範](../../spec/aos/ext-common.md) 第 5 條（`.aosm` 與 meta.json）、[tooldef](../../spec/aos/tooldef.md)、[agent・原始碼](../../spec/aos/agent-src.md)

12-12 線 alt-lua-1212 做的（使用者第 483、484 段：「資料夾可以用lua表述……我可以寫很多個程式，並給出各程式的權重，然後他可以幫我弄出相應的aos資料夾結構」「llm是混沌的，我就寫出多個確定性的軌跡」）。lib 寫出夾；agent 跑起來時照權重挑軌跡的是 `proto9/experiments/agent-1207/tracks-llm`（線 alt-tracks-1212，條文草稿「擴充 tracks 0.1.0」）。兩邊接起來：用 lua 寫的 agent，起來就照權重走軌跡（下面「用軌跡寫一隻 agent」）。參考了 10-24 的 proto8 原型 `proto8/archive/langs/lua/`（那份產的是 proto8 的格式）。**還沒進安裝**（`proto9/install` 不帶它）。

## 夾裡有什麼

```
proto9/tool/lualib/
├── aos.lua        the module: local aos = require "aos"
├── aos-lua        command line: runs a .lua file with require "aos" found; --show = dry run
├── examples/      1-minimal.lua, 2-tool.lua, 3-agent.lua, 4-tracks.lua (test.sh runs them)
└── test.sh        tests (four Luas, the prototype reads and starts what it builds)
```

產出的資料夾**執行時不需要 lua**：lua 只在寫夾的那一刻用。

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
  aos.meta { about = "one tool" },                         -- .aosm ({"meta": "meta.json"}) + meta.json
}

io.write(aos.show(t))
aos.build(t, arg[1] or "tool-out")
```

```
.aos-lua-built	file	70
.aosm	file	22
meta.json	file	22
shout	dir
shout/.exec	exec	37
shout/tooldef.json	file	168
```

### 例三：agent 原始碼夾，含兩條軌跡（`examples/3-agent.lua`）

```lua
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
```

`AOS_HOME=/opt/aos aos-lua examples/3-agent.lua out` 印出：

```
.aos-lua-built	file	70
.aosm	file	22
.exec	link	/opt/aos/lib/agent-1207/agent-src
agent	dir
agent/.aosm	file	22
agent/llm	file	11
agent/meta.json	file	22
agent/system.md	file	22
agent/tools	dir
agent/tools/now	dir
agent/tools/now/.exec	exec	48
agent/tools/now/tooldef.json	file	97
agent/tracks	dir
agent/tracks/greet	dir
agent/tracks/greet/.exec	exec	52
agent/tracks/greet/weight	file	2
agent/tracks/greet/when	file	12
agent/tracks/llm	dir
agent/tracks/llm/llm	file	47
agent/tracks/llm/weight	file	2
agent/tracks/pick	file	9
agent/tracks-llm	link	/opt/aos/lib/agent-1207/tracks-llm
meta.json	file	19
```

有軌跡時 `agent/llm` 是一行 `tracks-llm`，旁邊的 `agent/tracks-llm` 連到 `<runtime>/tracks-llm`（挑軌跡的程式）；`agent/meta.json` 是 `{"ext": ["llm-self"]}`；`agent/tracks/pick` 是 `priority`。

## 用軌跡寫一隻 agent（五分鐘上手）

您用 lua 寫幾條「軌跡」：每條是一支照規則回答的程式，給一個權重，再寫什麼時候輪得到它；模型也可以是其中一條。agent 每次本來要問模型時，先照權重挑一條合用的軌跡來答。模型也是一條軌跡，照權重排；通常給它最低的權重，確定性的都不合用時才輪到它。

**1. 寫 lua**（`examples/4-tracks.lua`，三條軌跡：greet、report、模型）：

```lua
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
```

**2. 產出夾**（`$AOS_HOME` 是裝好的那一份；不想靠環境變數就在 lua 裡寫 `runtime = "…/lib/agent-1207"`；沒裝、在 repo 裡試的時候寫 `runtime = "<repo>/proto9/experiments/agent-1207"`）。`examples/…` 是相對路徑，先 `cd ~/repo/aos/proto9/tool/lualib`；輸出夾的上層（下面的 `~/my`）要先在：aos-lua 不自動建，不在就報錯 `the folder above (…) is not there`：

```sh
AOS_HOME=~/aos9/home ~/repo/aos/proto9/tool/lualib/aos-lua examples/4-tracks.lua ~/my/clerk
```

```
.aos-lua-built	file	70
.aosm	file	22
.exec	link	/opt/aos/lib/agent-1207/agent-src
agent	dir
agent/.aosm	file	22
agent/llm	file	11
agent/meta.json	file	22
agent/system.md	file	22
agent/tracks	dir
agent/tracks/greet	dir
agent/tracks/greet/.exec	exec	57
agent/tracks/greet/weight	file	2
agent/tracks/greet/when	file	12
agent/tracks/llm	dir
agent/tracks/llm/llm	file	47
agent/tracks/llm/weight	file	2
agent/tracks/pick	file	9
agent/tracks/report	dir
agent/tracks/report/.exec	exec	212
agent/tracks/report/weight	file	2
agent/tracks/report/when	exec	181
agent/tracks-llm	link	/opt/aos/lib/agent-1207/tracks-llm
meta.json	file	19
```

**3. 起來、問話**（K 是一個在跑的 kernel；`aos` 是 `aos` 指令）：

```sh
# the kernel and the aos command -- in the repo (the prototype), or from an install ($AOS_HOME):
~/repo/aos/proto9/experiments/agent-1207/kernel ~/my/K > ~/my/K.log 2>&1 &   K=~/my/K; alias aos=~/repo/aos/proto9/aos/aos
"$AOS_HOME"/bin/kernel ~/my/K > ~/my/K.log 2>&1 &                             K=~/my/K; alias aos="$AOS_HOME"/bin/aos
aos req $K kernel exec ~/my/clerk            # prints the new agent's id; X=$K/kernel/procs/<id>
aos req $X agent ask 'hi there'              # Hello from the greet track.
aos req $X agent ask 'report please'         # Report track: you said 'report please'.
aos req $X agent ask 'what is up'            # (no deterministic track fits) the model answers
```

**4. 看它挑了誰**：`$X/agent/tracks.log` 一次一行（測試裡實際印出的，用替身模型 fake-llm）：

```
2026-12-12T11:44:28Z tracks: call=1 pick=priority step=first round="hi there" tracks=greet:9,llm:1,report:5 usable=greet,llm skipped=report(when: exit 1) -> greet (exit 0, 0.001 s)
2026-12-12T11:44:28Z tracks: call=2 pick=priority step=first round="report please" tracks=greet:9,llm:1,report:5 usable=llm,report skipped=greet(when: no match) -> report (exit 0, 0.012 s)
2026-12-12T11:44:29Z tracks: call=3 pick=priority step=first round="what is up" tracks=greet:9,llm:1,report:5 usable=llm skipped=greet(when: no match),report(when: exit 1) -> llm (exit 0, 0.013 s)
2026-12-12T11:44:29Z tracks: call=4 pick=priority step=first round="hi again" tracks=greet:0,llm:1,report:5 usable=llm skipped=greet(weight 0),report(when: exit 1) -> llm (exit 0, 0.013 s)
```

**5. 改權重**：改原始碼夾裡的檔，下一次問就照新的（不用重新產生、不用重起）：

```sh
echo 0 > ~/my/clerk/agent/tracks/greet/weight   # 0 = off: 'hi again' now goes to the model (line 4 above)
```

改的是原始碼夾，從同一個夾起的每一隻都跟著變。要回到 lua 裡寫的權重：lua 裡寫 `aos.build(a, path, { force = true })` 再跑一次 aos-lua，整夾換掉（例四沒寫 force，同一個目標第二次會被拒絕）。

**照機率挑**：`aos-lua examples/4-tracks.lua ~/my/clerk2 random 42` 寫出 `pick = random`、`agent/llm` 是 `tracks-llm --seed 42`：合用的軌跡照權重比例抽；給了種子，同樣的問話順序就抽出同樣的軌跡（測試裡兩隻各問六次，抽到的都是 `report report greet report llm greet`）。不給種子每次不同，種子記在 tracks.log。

### 軌跡怎麼被挑（照 tracks 條文草稿；程式是 tracks-llm）

- **when 比的是什麼**：「這一輪的話」——這一輪收到的每一句（一輪可以好幾句）；正規式用 Python 的 `re.search`（不必從頭合，要從頭就寫 `^`），有一句合就算合。`when_exec` 的程式拿到的 stdin 是 agent 問模型的那整包 JSON（`round` 就是這一輪的話），返回 0＝合用、1＝不合用、其他或逾時（預設 10 秒）＝出錯、當不合用。沒寫 when＝永遠合用。
- **合用**：weight > 0、when 合、`step` 合（`step = "first"` 只在一輪的第一步合用；叫過工具、結果回來再問的那幾次是之後的步）。
- **priority**：合用的裡面權重最大的；同分照名字排。**random**：照權重比例抽。
- **往下挑**：被挑到的那條出錯（返回非 0、逾時——預設 60 秒、印的東西不合格式），記 log、換下一條（priority 取下一個最高的；random 在剩下的裡重抽）。
- **都不行**：沒有任何一條能答，這一次問模型就算失敗：agent 停下這一輪、那句話留著（返回碼 1；設定壞了是 2），不會默默回一個空回答。所以通常留一條模型的軌跡兜底。
- **回答的格式**：軌跡程式印一句純文字，會被包成 `{"text": "…", "calls": []}`（最簡單的軌跡就是 `echo` 一句）；印 `{` 開頭的就要是一則 `{"text", "calls"}`（要叫工具就自己印 calls）；什麼都沒印算出錯。
- **軌跡程式拿到的**：stdin 是同一包 JSON；環境變數 `AOS_TRACK`（軌跡名）、`AOS_TRACK_DIR`（這條的夾）、`AOS_TRACK_STEP`（`first` 或 `later`：叫過工具之後再問是 later）；cwd 是 agent 的工作夾。
- **每次都重讀**：pick、weight、when、when-step、llm、.exec 每次問都重讀，寫檔立刻生效。
- **一條軌跡同一輪最多走 max-steps 步**：確定性的軌跡在一輪裡叫工具叫到 `--max-steps`（預設 20）步就不再合用，換別條（通常是模型那條）；免得一條每次都叫工具的軌跡讓 agent 停不下來。模型那條不受這個限。
- **壓縮對話（compact）一律交給 llm 那條**：壓縮那次問模型沒有「這一輪的話」，確定性的軌跡不合用；沒有 llm 軌跡的 agent 不能壓縮（compact 失敗、對話不動）。
- 一隻 agent 要帶擴充 `llm-self` 才有 tracks.log 與計數（lib 會自動列進 `agent/meta.json`）；一次性的 `S agent ask` 不寫 log。

## 每個函式

內容（放在 `aos.dir` 裡、`a:add` 的第二個參數）：

| 寫法 | 寫出來的 | 說明 |
|---|---|---|
| `"文字"` | 一般檔，0644 | 位元組照給的寫，**不自動補結尾換行**（要換行自己寫 `\n`）；可以有 NUL、任意位元組 |
| `aos.file "文字"`、`aos.file{ text=…, mode="0600" }` | 一般檔 | mode 是八進位字串（`"600"`、`"0644"`），最多 `0777`；給數字拒絕（lua 沒有八進位字面值，`0644` 會變成十進位 644） |
| `aos.exec "#!…"`、`aos.exec{ text=…, mode=… }` | 可執行檔，預設 0755 | |
| `aos.cmd "一行 sh"` | `#!/bin/sh` + `exec 一行 "$@"`，0755 | 字串照抄進 sh（裡面的引號自己負責）；不准換行 |
| `aos.cmd{ "prog", "參數", … }` | 同上 | 每個字各自加單引號，空白、引號、`$` 都原樣傳給 prog |
| `aos.link "目標"` | 符號連結 | 目標照寫，不解析、不檢查在不在 |
| `aos.copy "路徑"` | 抄一個現成的檔或夾 | `cp -R -H -p`：保留模式（含可執行位）與時間；**來源本身是連結就跟過去**抄它指的東西；**夾裡的連結原樣保留**（目標字串不改）。相對路徑從 `aos.here` 算（`aos-lua` 設成那支 .lua 所在的夾），沒有就從目前的夾；在 `aos.copy` 被叫的當下定。來源不在，build 時報錯 |
| `aos.dir{…}` 或普通表 | 子夾 | |
| `aos.meta{…}`（不給名字，放在表的陣列部分） | `.aosm`（`{"meta": "meta.json"}`）＋ `meta.json`（那個物件） | 照擴充通用規範第 5 條：`.aosm` 是一個檔、指出同層的 meta.json（不是一個夾） |
| `aos.tool{…}`（不給名字就用工具名當夾名） | 工具夾 | 見下 |

函式：

- **`aos.dir(t)`**：把一張表變成夾。鍵＝檔名，值＝上表的內容；陣列部分只收 `aos.meta`、`aos.tool`。回傳的夾有方法 `d:add(路徑, 內容)`（路徑用 `/` 分段，缺的夾自動建，撞名或穿過一個檔就報錯；回傳 d，可以接著串）、`d:get(路徑)`。
- **`aos.tool{ name, description, input, exec }`**：tooldef 第 1 條的工具夾：`.exec` ＋ `tooldef.json`（`{"name","description","inputSchema"}`）。name 只收英文字母、數字、`_`、`-`，1～64 字；description 省略＝空字串；input 省略＝`{"type": "object", "properties": {}}`；exec 見「.exec 的幾種寫法」。
- **`aos.meta(t)`**：見上表。t 是 meta.json 的物件（例如 `{ ext = { "agent" } }`）。
- **`aos.agent{ name, system, llm, tools, hooks, llm_timeout, domains, ext, pick, runtime, tracks_llm }`**：agent・原始碼規範第 4、7 條的原始碼夾：
  - `.exec` → `<runtime>/agent-src`（絕對路徑的連結）；`.aosm`＋`meta.json` `{"ext": domains}`（domains 預設 `{"agent"}`，要 kernel 就寫 `{"agent","kernel"}`）。
  - `ext` 給了才寫 `agent/.aosm`＋`agent/meta.json` `{"ext": ext}`（沒寫＝不帶任何 agent 擴充，規範「列了的才帶」）。**有軌跡時一定寫**，而且 ext 最後補上 `llm-self`（已列就不重複）：tracks-llm 靠它找到跑著的那隻、寫 tracks.log。ext 裡列 `tracks` 拒絕（現在的 agent 不認得、會警告；有沒有 tracks 看 agent/llm 那一行）。
  - `tracks_llm = { seed = N, when_timeout = 秒, run_timeout = 秒 }`：接在 `agent/llm` 那一行 `tracks-llm` 後面（`--seed N --when-timeout S --run-timeout S`，照這個順序）；seed 是 0～2^53 的整數，兩個逾時是正數。沒有軌跡卻給了，報錯。
  - `system` → `agent/system.md`（照給的位元組）；`llm` → `agent/llm` 一行；`llm_timeout`（正數）→ `agent/llm-timeout` 一行。
  - `tools`：陣列項是 `aos.tool{…}`（夾名＝工具名）或一個路徑字串（連到那個現成工具，名字取最後一段）；鍵值項 `名 = aos.tool/路徑/aos.link/aos.copy…`。這裡的字串是「連到那個路徑」，不是檔案內容。
  - `hooks = { 事件 = { notify = { 名 = 程式 }, blockable = { … } } }` → `agent/hooks/<事件>/<notify|blockable>/<名>`；程式是 `aos.exec`/`aos.cmd`/`aos.copy`/`aos.link`；值是字串＝連到那個路徑（現成的 hook，例如 builtin/mail_notify）；陣列項只收字串，名字取最後一段。
  - `runtime`：見「規則」。回傳的仍是一個夾，可以再 `a:add("agent/x", …)`、`a:track{…}`。
- **`a:track{ name, weight, when | when_exec, step, run | llm, extra }`**：寫一條軌跡，格式見「軌跡夾」。
- **`aos.runtime{ runtime = … }`**：照 agent 的規則算出 runtime 的路徑（給例子用來拼 `fake-llm` 之類的路徑）。
- **`aos.build(t, 路徑[, { force = true }])`**：真的寫出來，回傳路徑；見「規則」。
- **`aos.show(t)`**：不寫任何東西，回傳樹的文字（不自己印）：一行一項「路徑 TAB 種類 TAB 大小（位元組）或連結目標或抄的來源」，種類是 `dir`、`file`、`exec`（有任何 x 位）、`link`、`copy`；檔案模式不是 0644／0755 時多第四欄（`0600`）。順序固定：深度優先、同一夾裡照名字的位元組排。包含 build 會放的標記檔。`aos-lua --show` 下 `aos.build` 印 `# aos.build <路徑> (--show: nothing written)` 加這份樹。
- **`aos.json(v)`**：一行 JSON（見「規則」）；`aos.array(t)`、`aos.object(t)` 標明陣列／物件，`aos.null` 是 null。
- `aos.quote(s)`：給 sh 的單引號字串（lib 自己用的那支）。`aos.flatten(t)`：寫出來的清單（show 與 build 共用）。

## .exec 的幾種寫法

工具的 `exec`、軌跡的 `run`、軌跡的 `when_exec` 都收同一套（hook 也收這些節點，但 hook 的字串是路徑、做成連結）：

```lua
exec = aos.exec "#!/bin/sh\n...\n"           -- the script itself
exec = "#!/usr/bin/env python3\n..."          -- a string must start with #! (it is the script)
exec = aos.cmd "python3 /opt/x/run.py --fast" -- one sh line: exec ... "$@"
exec = aos.cmd { "python3", "/opt/x y/run.py" } -- argv, each word quoted
exec = aos.link "/opt/aos/lib/agent-1207/builtin/mail_notify" -- a link to a program already installed
exec = aos.copy "tracks/greet.sh"             -- copy a program (its x bit kept)
```

不是 `#!` 開頭的字串一律拒絕（多半是把路徑寫成字串了：錯誤行會提示用 `aos.copy`／`aos.link`／`aos.cmd`）。

## 軌跡夾（`a:track`；挑軌跡的程式 tracks-llm 讀這個格式）

```
S/agent/llm                 one line: tracks-llm [--seed N] [--when-timeout S] [--run-timeout S]   (when the agent has any track)
S/agent/tracks-llm          link -> <runtime>/tracks-llm (absolute); tracks-llm finds tracks/ next to the path it is called by,
                            and the agent reads a relative llm from S/agent/, so S can be moved anywhere
S/agent/.aosm, meta.json    {"ext": [..., "llm-self"]}
S/agent/tracks/pick         one line: priority (default) or random   (aos.agent{ pick = ... })
S/agent/tracks/<name>/weight  one line: a finite non-negative number (0 = off; integers without .0)
S/agent/tracks/<name>/when    optional (none = always fits):
                                when = "regex"      -> a plain file (0644), line 1 is the regex
                                when_exec = program -> an executable (exit 0 = fits, 1 = does not)
S/agent/tracks/<name>/when-step  step = "first" | "any" (optional; none = any)
S/agent/tracks/<name>/.exec   a deterministic track: run = program
S/agent/tracks/<name>/llm     the chaotic kind: llm = "one line" (like agent/llm); no .exec then
S/agent/tracks/<name>/<x>     extra = { ["when-step"] = "first", ... }: any one-line file
```

- 軌跡的 `llm` 那一行照空白切成程式與參數，沒有引號解析：路徑與參數都不能含空白。
- name 照檔名規則；同一隻 agent 裡重名拒絕。
- weight 必須是有限、非負的數（NaN、無限、負數、字串都拒絕）；整數印成整數，其他印成讀回來相同的最短寫法（`2.5`）。
- `when` 只收字串（正規式，一行）；程式放 `when_exec`；兩個都給拒絕。不靠猜「字串是不是路徑」。
- `run` 與 `llm` 剛好給一個，都給或都沒給拒絕。
- `step` 只收 `"first"`、`"any"`，寫成 `when-step`。
- `extra` 的每一項寫成一行的小檔（值是字串或數字），名字不能撞到 weight、when、when-step、.exec、llm；這是給 tracks-llm 之後多加的小檔用的出口，不用改 lib。
- 只寫確切的檔名（weight、when、when-step、.exec、llm、pick），不寫 `weight.txt` 這類（tracks-llm 只認確切的名字）。
- **有軌跡時 `aos.agent{ llm = … }` 報錯**：agent/llm 那一行要指挑軌跡的程式；模型請寫成一條軌跡 `a:track{ name = "llm", weight = 1, llm = "…" }`（我選報錯、不自動轉，免得權重被偷偷定下來）。沒有軌跡時 llm 必填。
- 測試（第 11 節）真的起一隻：照權重走、tracks.log 每一行都對、改 weight 立刻生效、random 加種子兩隻挑的一樣。

## 規則

- **換行**：使用者給的內容（字串、`aos.file`、`aos.exec`、`system`）照位元組寫，不補結尾換行。lib 自己產生的「一行」檔（`agent/llm`、`llm-timeout`、`weight`、`when` 正規式、`pick`、軌跡的 `llm`、`extra`、`.aosm`、`meta.json`、`tooldef.json`）一律以一個 `\n` 結尾。
- **檔名**：不准空、`.`、`..`、含 `/`、NUL 或其他控制字元（換行、TAB…；這樣 show 的一行一項才不會亂）、超過 255 位元組。空白、引號、`$`、反斜線、萬用字元、中文、開頭 `-` 都可以。同一夾重名拒絕（`a:add`、兩個 `aos.meta`、工具名撞到鍵）。根目錄不准有 `.aos-lua-built`（標記檔的名字）。
- **引號**：所有給 sh 的字串都包在單引號裡（`'` 寫成 `'\''`），指令一律在路徑前放 `--`；build 的路徑不是 `/` 開頭就前面加 `./`。所以空白、單引號、`$`、反引號、`;`、換行、開頭 `-` 都原樣、不被 sh 解讀。**拒絕的字**：任何地方的 NUL；檔名、連結目標、`aos.cmd` 字串、一行檔裡的控制字元（換行等）。build 的路徑與 copy 的來源只拒 NUL（換行可以）。
- **JSON**：鍵照位元組排序；一行，分隔用 `", "` 與 `": "`（跟 python `json.dumps(…, sort_keys=True, ensure_ascii=False)` 一樣）。字串跳脫 `"`、`\`、`\b \f \n \r \t`，其他控制字元 `\u00XX`（小寫），其餘位元組原樣（UTF-8 照舊）。整數印成整數（`3.0` → `3`）；其他用讀回來相同的最短寫法（`0.1`、`2.5`）。NaN、無限拒絕。**絕對值超過 2^53 的數一律拒絕**（包括 `1e300` 這種大浮點）：lua 5.1 與 luajit 的數都是浮點、存不下這麼大的整數，同一份 lua 在四種直譯器上會寫出不同的東西；真要這麼大的數請寫成字串。weight、extra 的數字照同一條。**空表是 `{}`**；要空陣列寫 `aos.array{}`、明寫物件 `aos.object{}`。表裡 1..n 都在且沒有字串鍵＝陣列；有洞、混著字串鍵、自己包含自己、函式、夾節點都拒絕。`aos.null` 是 null。
- **build 與 force**：目標已經在就拒絕。`force = true` 只換掉「上次由 aos.build 寫出來的夾」：根有 `.aos-lua-built` 這個一般檔（build 每次都放）。沒有這個標記的夾、一個檔、一個連結（就算連到建好的夾）都**絕不蓋、絕不刪**。換的時候整夾換掉（舊夾裡多的檔不會留下）。上層夾要已經在（不自動建）。
- **不留半套**：先在目標旁邊建 `.<名>.aos-lua-tmp.<亂數>` 寫完整份（夾、檔、連結、抄、模式），最後一次 `rename` 進位置；force 時先把舊夾 rename 開、新夾 rename 進來、再刪舊的。任何一步失敗就刪掉暫存夾、舊夾不動，然後 `error`。暫存夾一建好先放標記檔。被 `kill -9` 或斷電留下的暫存夾：下次對**同一個目標** build 時順手清掉，條件全部要合——超過一小時沒動、是夾不是連結、名字正好是 `.<名>.aos-lua-tmp.<六位數字>`（或後面再加 `.old`）、裡面有標記檔或是空的；不合的一律不碰（例如沒有標記、裡面有東西的）。
- **錯誤**：一律 `error("aos: <哪個函式或路徑>: <為什麼>")`，前面不加 lua 的位置。`aos-lua` 印成一行 `aos-lua: aos: …`、退 1；目標是檔或連結時說 `(a link)` 或 `(a file or other non-folder)`（不是 aos 丟的錯才附 traceback）；用法錯退 2。
- **runtime**（agent 程式所在的夾）：`aos.agent{ runtime = "/…/lib/agent-1207" }`（必須是絕對路徑），沒給就用 `$AOS_HOME/lib/agent-1207`，兩個都沒有就報錯說要給哪個。不檢查那裡有沒有東西（夾可能在別台機器上用）。
- **檔案模式**：一般檔 0644、可執行 0755、夾 0755，明寫設定（不看 umask）；copy 來的保留原本的。
- 外部指令：`sh`、`mkdir`、`ln`、`chmod`、`cp`、`rm`、`[`；lua 只用標準庫（`io`、`os`、`string`、`table`）。

## 還沒做的

- **`aos.read(路徑)`**（反向：從資料夾讀回表）：這一版不做，名字留給它；預定回傳 `aos.dir`，能 `aos.show` 出一樣的樹。
- 進安裝（`proto9/install` 還不帶 lualib）。
- 硬連結、FIFO、socket、擁有者這些不能表述。

## 怎麼測

```sh
P=$(mktemp -d ~/.aos/scratch/<線名>/p-XXXX); git archive HEAD proto9 | tar -x -C "$P"
"$P/proto9/tool/lualib/test.sh" "" ~/.aos/scratch/<線名> > out.txt 2>&1   # PROTO default: the agent-1207 next to it
```

它做的：把 lualib 抄到暫存夾、從那份跑；四種 lua（lua5.4、lua、luajit、lua5.1；沒裝的印 SKIP，至少要有一種）各跑一遍：每種內容、show 與 build 一致、模式、連結目標、位元組、怪檔名與怪路徑、每一種拒絕與訊息、force 與標記檔（沒有標記的夾不被蓋不被刪）、失敗不留半套（上層不可寫、上層不在、copy 來源不在或讀不了、force 時失敗舊夾不動）、JSON 邊角（用 python3 解析與比對）、四個例子、`--show`、清舊暫存夾；再比對四種 lua 寫出來的東西一模一樣；最後用原型的 kernel 起 lua 寫出來的 agent：一隻用替身模型問一句、叫它的工具；一隻是例四，問三句看各走哪條軌跡、改 weight 再問、random 加種子兩隻挑的一樣（只用預設那種 lua 的產出起來跑，其他三種比對位元組相同）。全部通過就刪掉暫存夾，有失敗留著給人看。PATH 上不能有模型 CLI 所在的夾（`nocli.sh` 的守門）；lua 跟 `/usr/bin/codex` 在同一夾的機器要另做一個連結夾（同 `wf/workflows/testing.md` 那個坑）。`proto9/tool/test.sh` 最後也會叫它（第 7 節）。12-12 在這台：869 PASS、0 FAIL（每種 lua 202 項）。
