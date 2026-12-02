# 怎麼寫一樣功能（parts/）

← [架構](../架構.md)｜[README](../README.md)

這份給要往 agent 加功能的人（例如 listen、chat、goal）。照這份和 [架構.md](../架構.md) 就能寫，不用讀 `core/`。名字、參數都是第八輪合完後實際的樣子（第八輪加的接口：子指令的 `default=`、`away=` 的表、`reg.drop_tool`、`store.mark_dirty()`、`dump()` 回 `None`、事件 `paused`／`resumed`、`exclusive(cancellable=)`、`agent.brain.extra`）。

## 三條規矩

1. 一個程式檔最多 300 行（測試檔也算）。快超過就開成 `parts/名字/` 一個夾（夾裡放 `__init__.py` 和 `attach`）。
2. 加一樣功能＝在 `parts/` 加一個檔，不改 `core/`。缺接點時回報，不自己繞路。
3. 程式印出來的字（訊息、usage、log、寫進檔的字）一律英文。

## 一個檔長什麼樣

`parts/NAME.py` 裡要有 `attach(agent)`。agent 起來時照檔名順序 import 每個 `parts/*.py`（`_` 開頭的不算），每個檔叫一次 `attach(agent)`。

- `attach` 回傳的東西放在 `agent.parts["NAME"]`（沒回傳就放模組本身）。測試用它拿到你的物件。
- 載入或 `attach` 出錯，agent 不起來，錯誤訊息寫出是哪個檔（例：`part /…/parts/goal.py: attach failed: ValueError: … (line 12)`）。
- 同一支程式裡可能有好幾隻 agent（測試就是這樣），所以**功能自己的資料放在 `attach` 裡建的物件**，不要放模組層的變數，也不要往 `agent` 上掛新欄位。

`attach` 裡能做的只有這五種：

```python
def attach(agent):
    agent.reg.command("goal", run, pipe=False, usage=USAGE, about=ABOUT)   # 一、指令（use/ 裡的工具、socket 上的 op）
    agent.reg.model_tool(DEFINITION, run_tool)                             # 二、模型能叫的工具
    agent.bus.on("turn_end", on_turn_end)                                  # 三、聽事件
    agent.reg.state("goal", lambda: {...})                                 # 四、ctl state 多一欄
    agent.reg.saved("goal", dump, load)                                    # 五、跟著存檔
```

## 一、指令

```python
agent.reg.command(name, run, pipe=False, usage="", about="", away=None, stopping=False, before=None, default=False)
```

| 參數 | 意思 |
|---|---|
| `name` | 一個字（`"goal"`）＝一支工具 `use/goal`；兩個字（`"ctl pause"`）＝`ctl` 底下的子指令。同一個字不能既是指令又是一組子指令。名字重複會出錯（agent 不起）。 |
| `run` | `async def run(agent, call) -> 退出碼`（回 `None` 當 0） |
| `pipe` | `True`：夾裡多一個具名管道 `NAME.in`，寫進去的每一行也叫這個指令（子指令：`ctl.in`） |
| `usage` | `-h`／`--help` 印的字。一般指令寫完整的（`"usage: goal set TEXT \| goal get\n…"`）；子指令只寫自己那段（`"pause"`、`"save [DIR]"`），core 會組成 `usage: ctl save [DIR] \| …` |
| `about` | 寫進夾裡 `.aos/decl/aos/description` 的那幾行（第一行開頭是指令本身，例 `"goal TEXT      set the goal"`） |
| `away` | agent 沒在跑時這個指令怎麼辦：`None`、`"spool"`、`"read"`（見架構.md）；或一張表，照第一個參數分：`{"ls": "read", "add": "spool", "*": "read"}`（`"*"`＝其他的字、或沒有參數；表裡沒有 `"*"` 時其他的是 `None`）。`cmd.away_for(args)` 回這次的值。**還只存起來，沒有作用。** |
| `stopping` | `True`：agent 收尾時也照跑（`ctl state`、`dump`、`stop` 是這樣）。預設收尾時回 `stopping`（退出碼 1） |
| `before` | 列在哪一個指令前面（影響 `-h`、description、「must be one of」的順序） |
| `default` | 只給子指令，一組最多一個：第一個參數不是這組登記過的子指令時（沒有參數、以 `-` 開頭的選項、打錯的字都算），整串參數交給它。例：`goal`＝`goal get`、`goal --json`＝`goal get --json`、`history -n 5`＝`history ls -n 5`。`-h`／`--help` 照樣印整組的說明 |

core 已經做好的：找指令、子指令的第一個字、`-h`／`--help`（印 `usage`，退 0）、子指令前面的選項（有預設子指令的組交給它；沒有的組 `--` 跳過、其他退 2）、收尾中擋下、參數不是 UTF-8（退 2）、送最後一行。指令裡的程式錯誤：回一行 `InternalError`（退 1），log 只寫指令名和錯誤的型別，不寫參數（參數裡可能有鑰匙）。`use/` 裡的工具（`client.py`）不認得任何指令，所以加指令不用改它。

### 大家一樣的地方（第八輪對齊過）

- 錯誤：`raise Exit(碼, 訊息)` 或 `call.result({"ok": False, ...})`，stderr 印 `NAME: error: …`。退出碼：1＝被拒絕或失敗，2＝用法錯（不認得的選項、少參數、值不對）。用法錯的訊息後面接 usage 或「`NAME -h` tells more」。
- `-h`：一般指令的 `usage` 第一行是 `usage: NAME …`；子指令的 `about` 第一行是「子指令＋選項」，說明從第 18 個字開始，太長的子指令自己佔一行、說明換到下一行（`ctl -h`、`goal -h` 是這樣）。
- `--json`：是指令自己的選項，`client.py` 原樣交給 agent（第八輪起；`client.py` 自己那個「原樣印每一行回覆」改叫 `--raw`，只認放在最前面的）。有 `--json` 的指令用 `call.out` 印 JSON：一個值的印一行 JSON（`context`、`llm`、`system`、`goal`、`hook ls`、`tools ls`），一筆一筆的每筆一行（`history ls`、`listen`）。不要把要印的字放在最後一行的 `"out"` 靠工具印。

### 三種來路

| | 怎麼來 | `call.args` | `call.stdin` | `out`／`err` 給誰 |
|---|---|---|---|---|
| 一般（`call.generic`） | 工具、或程式送 `{"op","args","stdin","cwd"}` | 參數（子指令不含自己的名字） | 要的時候用 `await call.read_stdin()` 拿 | 叫的人的 stdout／stderr |
| 舊寫法（`call.legacy`） | socket 上 `{"op","text"}`、`{"op","cmd"}` | `cmd` 的第一個字是子指令，剩下（去掉前後空白）是**一個**參數 | `text` | 不送（舊的程式只看欄位） |
| 管道（`call.piped`） | `NAME.in` 的一行 | 同舊寫法（子指令）；一般指令是 `[]` | 一般指令：那一行 | 沒人看。退出碼不是 0 時，記進 `ctl state` 的 `pipes`（`bad`、`last_problem`） |

### `call` 有什麼

| | |
|---|---|
| `call.name` | 工具名（子指令時是 `"ctl"`） |
| `call.cmd` | 登記的那筆（`.name`、`.sub`、`.usage`…） |
| `call.args` | 參數（字串的 list） |
| `call.stdin` | 已經拿到的 stdin，或 `None` |
| `await call.read_stdin()` | 叫的人的 stdin 全部（字串）。工具這時才讀（所以不需要 stdin 的指令不會卡在 stdin 上）；終端機上是 `None`；不是 UTF-8 → 自動退 2 |
| `call.cwd` | 叫的人所在的資料夾（舊寫法、管道：agent 的 cwd；不知道時 `None`） |
| `call.path(p)` | 相對路徑照 `call.cwd` 換成絕對路徑（`cwd` 不知道就退 5） |
| `call.out(字)`、`call.err(字)` | 印到叫的人的 stdout、stderr（自己加 `\n`） |
| `call.send(物件, out=None, err=None)` | 送一行 JSON（給直接走 socket 的程式）；`out`／`err` 可以一起帶 |
| `await call.flush()` | 送出去還沒被讀的超過 1 MiB 就等一下（大量輸出時每段叫一次） |
| `await call.line(提示)` | 跟叫的人要一行（工具在終端機上可以用方向鍵編輯）。對方結束、或不是一般來路 → `None` |
| `call.gone` | 叫的人斷線就完成的 future（`await call.gone`） |
| `call.away` | 現在恆為 `False`（`away` 還沒有作用） |
| `call.options(allowed=())` | 拆最前面的選項：回 `(選項的 set, 其他參數)`；`-h` 印 usage 退 0、`--` 結束、不認得的退 2 |
| `return call.result(欄位)` | 最後一行的欄位（舊寫法照原樣送）。`ok` 不是真時 stderr 自動印 `NAME: error: STATUS: MSG`，回 1 |
| `raise Exit(碼, 訊息)` | `from core.call import Exit`：stderr 印 `NAME: error: 訊息`，退出碼就是 `碼` |
| `raise bad(訊息)` | `from core.call import bad`：agent 的 BadRequest（退 1） |

最後一行由 core 送：一般來路是 `欄位 + "exit": 碼`（沒給 `ok` 就是 `碼 == 0`）。

## 二、模型的工具

```python
agent.reg.model_tool(definition, run, before=None)
agent.reg.drop_tool(name)          # 拿掉一個（內建的也可以）；回 (definition, run)，沒有這個名字回 None
```

- `definition`：OpenAI 的工具定義 `{"type": "function", "function": {"name", "description", "parameters"}}`。
- `run`：`async def run(agent, args) -> 字串`。`args` 是解好的 JSON 物件。回字串以外的會被轉成 JSON。
- 出錯不用自己包：`KeyError` → `error: NAME needs the argument …`、`TypeError` → `error: bad arguments for NAME: …`、`OSError` → `error: 檔名: 原因`、其他 → `error: NAME failed: 型別: 訊息`。模型拿到這句，這一輪照走。
- 工作夾：`agent.cwd`。輸出上限、shell 時限：`agent.opts["output_cap"]`、`agent.opts["shell_timeout"]`。
- 工具表改了（加、`drop_tool`）從下一次問腦起算，同一輪裡的下一次也算。要放回拿掉的，用原本的 `definition, run` 再 `model_tool(..., before=…)`。

## 三、事件

```python
agent.bus.on(名字, fn)      # fn(data)，一般函數或 async 都可以；名字打錯會出錯
agent.bus.off(名字, fn)
await agent.bus.emit(名字, data)   # 自己的事件不要用；這張表以外的名字不收
```

| 名字 | 什麼時候 | `data` | 能不能擋 |
|---|---|---|---|
| `start` | 開始服務（擺好夾、socket 開了、worker 起了） | `{}` | 否 |
| `queued` | 一句話排進佇列 | `id`、`text`、`who`（哪個指令送的） | 否 |
| `turn_start` | 一輪開始 | `id`、`text` | 否 |
| `brain_before` | 每次問腦前 | `id`、`round`（1、2…） | 否 |
| `brain_after` | 每次腦回了（回錯不發） | `id`、`round`、`message`、`usage` | 否 |
| `tool_before` | 每次叫工具前（參數解得開才發） | `id`、`name`、`args` | **能**：回 `{"block": "理由"}`，工具不跑，模型拿到的結果就是那句理由；聽的函數出錯也算擋下（第十輪） |
| `tool_after` | 每次工具回來（含被擋、參數錯） | `id`、`name`、`result` | 否 |
| `turn_end` | 一輪結束（叫 `ask` 的人拿到回答之前） | `id`、`status`（`done`、`brain_error`、`internal_error`、`cancelled`、`stopped`）、`answer` | 否 |
| `idle` | 一輪結束而且佇列是空的 | `id`、`status` | 否 |
| `conv_changed` | 對話被換掉（`ctl load`、`conv.replace`） | `who` | 否 |
| `paused` | `ctl pause` 關上閘（`loop.pause()`，本來就關著不發） | `{}` | 否 |
| `resumed` | `ctl resume` 打開閘（`loop.resume()`，本來就開著不發） | `{}` | 否 |
| `stop` | 收尾中、手上那輪已經停下之後 | `reason`、`reply`（`ctl stop` 的回覆；可以往裡加欄位，例 ctl_save 加 `saved`） | 否 |

聽的函數出錯只記一行 log（`event NAME: listener … failed: …`），不影響那一輪；只有 `tool_before` 例外：出錯就當成擋下，那次工具不跑（第十輪：檢查壞了要當成「不行」）。聽的函數在 agent 那條執行緒裡跑，要很快；要做久的事就 `asyncio.ensure_future(...)` 另外跑。

## 四、五：`ctl state` 的欄位、跟著存檔

```python
agent.reg.state(欄位, fn)        # ctl state 多 "欄位": fn()；fn 出錯那欄是 null
agent.reg.saved(名字, dump, load) # 存檔時 dump() 的值放進第一行的 "parts": {名字: 值}
                                  # dump() 回 None＝這次沒東西要存，存檔裡不寫這個名字
                                  # 讀存檔（起來時、ctl load）時叫 load(值)；存檔裡沒有就 load(None)
```

預設值就回 `None`（`goal`、`hook`、`llm`、`compact`、`tools` 都這樣），什麼都沒改的 agent 存出來的檔和以前一樣。改了要存的東西（不是對話）時叫 `agent.store.mark_dirty()`，autosave 和收尾的存檔才看得到（`ctl state` 的 `dirty` 變 `true`）；autosave 開著時它也排好計時器，閒著時改的也會存（第十輪）。`agent.settings` 裡的五樣（name、system、model、llm_url、autosave）改了，core 自己會叫，不用再叫。
存檔裡有、但現在沒有登記的名字：略過，起來時 log 一行、`ctl load` 的字裡說一聲。

## 碰得到的 core

### `agent.loop`（排隊、一次做一件）

| | |
|---|---|
| `enqueue(text, who, watch=None)` | 排一句話；回 `(job, position)`（`position` 0＝下一個或正在做）。`watch(event)` 收這輪的進度 `{"event": "started"\|"tool", "id", ...}` |
| `job.id`、`job.text`、`job.who`、`await job.done` | `job.done` 的值是結果：`{"ok": True, "status": "done", "id", "answer"}`，或 `{"ok": False, "status", "error", "id", "msg"}` |
| `job(id)` | 還在排或正在做的那個 job，不然 `None` |
| `jobs()` | 正在做的＋排著的（不含內部工作） |
| `busy()` | 有在做的輪、內部工作、或排著的 |
| `result(id)` | 結束了的那輪：最近 200 輪是上面那種結果；更早的（或讀檔進來的）從對話找，`{"ok": True, "status": "ended", "id", "answer"}`；找不到 `None` |
| `await exclusive(fn, stage, cancellable=False)` | `fn` 是不帶參數的 async 函數。排進佇列，輪到時在沒有別的輪在跑的時候做，`ctl state` 的 `stage` 是 `stage`；回 `fn()` 的值。agent 收尾時還沒輪到 → `asyncio.CancelledError`。`cancellable=True`：做的時候 `ctl cancel` 停得掉它（`fn` 和等的人都拿到 `CancelledError`；`ctl cancel` 回 `"internal": stage`），worker 照常 |
| `pause()`、`resume()` | 關／開閘（回 `False`＝本來就是那樣；有變才發 `paused`／`resumed` 事件）。關著時：手上這一步做完，下一步在閘前等（`stage` 是 `paused`）；排著的不開始 |
| `paused`、`stage`、`tool`、`current`、`rounds`、`next_id` | 只讀 |
| `usage` | 腦上次回報的用量（回覆的 `usage` 欄位），沒有是 `None`。是回答的那個腦的（問到一半 `llm set model=…` 換了腦也不會讀到新腦的） |
| `await cancel()` | 同 `ctl cancel`，回那個字典 |

### `agent.conv`（記憶體裡的對話）

| | |
|---|---|
| `records` | 結束了的輪的每一則：`{"turn", "at", "msg"}`（`msg` 是 OpenAI 形狀）。只讀 |
| `count` | 輪數 |
| `turns()` | `[{"turn": id, "records": [...]}]` |
| `messages(system=None)` | 給腦的表：系統提示（有給時）＋全部＋正在做的這輪 |
| `replace(start, end, new, who)` | 用 `new` 換掉 `records[start:end]`；`new` 每項是 `{"turn","at","msg"}` 或只是 `msg`。只能在兩輪之間（放在 `loop.exclusive` 裡做）。會發 `conv_changed`、標成沒存 |
| `size()` | `{"turns", "messages", "bytes"}`（bytes＝存檔會寫的大小） |
| `answer_of(id)` | 那輪最後一則 assistant 的字 |

### `agent.settings`

設定：`name`、`system`、`model`、`llm_url`、`autosave`（秒；`0` 或 `"off"`＝關），另外 `api_key`。

| | |
|---|---|
| `get(名字)` | 現在的值（`api_key` 不能讀：`KeyError`） |
| `set(名字, 值)` | 改（放進最上面那層 `runtime`）；值不對 → `ValueError`，什麼都沒變 |
| `set_many([(名字, 值), ...])` | 一次改好幾個，全改或全不改，`watch` 只叫一次。不管給的順序，`api_key` 最後設，所以同時給的鑰匙綁在新的 `llm_url` 上（第九輪） |
| `unset(名字)`、`reset()` | 拿掉一個／全部跑起來後改的（`reset` 含鑰匙） |
| `key_state()` | 鑰匙這次送不送：`"not set"`、`"sent"`、`"not sent"`（位址不是給鑰匙時的那個）。不回鑰匙本身（第九輪） |
| `secret()` | 鑰匙，只給 core 做腦用；位址不對時是 `None`。功能不要用它 |
| `layers()` | `{名字: {"value", "from", "layers": {層: 值}}}`；層是 `runtime`、`option`、`--def`、`save`、`environment`、`built-in`。沒有鑰匙 |
| `came(名字)` | 從哪一層來 |
| `watch(fn)` | 改了之後叫 `fn(名字的 list)`；`fn` 丟 `ValueError` 就整個改回去 |

`model`、`llm_url`、`api_key` 改了，core 照新設定重做腦（做不出來就 `ValueError`、改回去）。HTTP 的腦有 `agent.brain.extra`（字典）：放進去的欄位每次一起送給端點（`temperature` 這類；`model`、`messages`、`stream`、`tools` 蓋過它）；腦重做後是空的，`parts/llm.py` 每次 `brain_before` 重放。`context_window`、`llm_timeout` 和這些額外欄位不是 core 的設定，是 `parts/llm.py` 管的：別的功能要讀 `context_window` 用 `agent.parts["llm"].value("context_window")`（`compact`、`context` 這樣讀）。`name` 改了不會改夾裡的 `.aos/decl/aos/name`（夾是唯讀的）。鑰匙不出現在 `layers()`、`ctl state`、存檔。

鑰匙送到哪（第三次審查 中 2，第九輪合進來）：鑰匙只送到「給鑰匙那時候的位址」。起來時的鑰匙（`OPENAI_API_KEY`）綁在 `--llm-url`，沒給就綁在 `OPENAI_BASE_URL`；位址來自存檔或 `--def`、又跟它不同時不送。跑起來後 `set("llm_url", …)` 沒再給鑰匙，原來的就不送（改回原來的位址又送）；`set("api_key", …)` 綁在當時的位址。要同時改位址和鑰匙，用 `set_many`。

讀使用者給的檔（`system set FILE`、`--keep FILE`、定義檔）用 `parts/files.py` 的 `open_regular(path, flags)`：它用 `O_NONBLOCK` 開、不是一般檔就丟 `OSError`。直接 `open()` 一個具名管道，agent 唯一的那條執行緒會卡住（第九輪掃到、修了）。

### `agent.bus`、`agent.reg`

`bus`：`on`、`off`、`emit`、`emit_soon`（不能 await 的地方用）。`reg`：上面的五種登記，加上 `find(name)`、`tops()`（工具名）、`subs(top)`、`commands()`、`pipes()`、`model_tools()`、`tool(name)`、`state_fields()`、`saved_items()`。

### 其他可以讀的

`agent.cwd`（工作區）、`agent.name`、`agent.opts`、`agent.parts`、`agent.life.stopping`（收尾中）、`agent.store.dirty`（有沒存的；`agent.store.mark_dirty()` 標成有）、`agent.snapshot()`（`ctl state` 那個字典）。

## 怎麼寫測試

放 `tests/test_NAME.py`（一樣最多 300 行），`run.py` 會自動找來跑。`tests/helper.py` 給：

```python
import helper                                   # 同一個夾；它會把程式的夾放進 sys.path
with helper.Running(brain, parts=[my_part], **Agent的參數) as r:   # 同一支程式裡起一隻（假腦 FakeBrain）
    r.tool("goal", "set", "x")                  # 跑 use/goal（client.py，自己一支行程）→ CompletedProcess
    r.call("goal", "get")                       # 一般請求 → 回覆的每一行（list）
    r.request({"op": "ctl", "cmd": "state"})    # 任意請求
    r.state()                                   # ctl state
    r.wait(lambda: r.state()["turns"] == 2)     # 等到成立（預設 5 秒）
    r.on_loop(lambda: r.agent.loop.pause())     # 在 agent 那條執行緒裡做（可以回 awaitable）
    r.agent, r.tmp                              # agent 本身、它的工作區（結束時刪掉）
helper.part("名字", attach)                     # 把一個 attach 函數包成 part
helper.Running(parts_dir=夾).make_only()        # 只建 agent（載 parts），不起
```

假腦：`FakeBrain([訊息, …], delay=秒)`，每次問腦拿一個（訊息、Exception、或 `fn(messages, tools)`）；拿完了就回 `echo: 最後一句`。訊息可以帶 `"usage"`。要看 log 就設 `core.text.sink = list.append`。

測試結尾照其他檔寫 `helper.cleanup_scratch()`。跑：`PYTHONDONTWRITEBYTECODE=1 python3 tests/test_NAME.py`。

要把 agent 當成自己一支行程起（假的 HTTP 端點 `fakellm.py`、`--dir`、訊號）的測試用 `tests/helper_base.py` 的 `Base`（第七輪以前那 68 項就是這樣，第八輪從 `test_agentd.py` 搬進 `tests/`，對照表在 [TESTS-MAP.md](../TESTS-MAP.md)）；`tests/helper_sock.py` 給對著夾送請求、`InProc`、`Watch`、`old_tools`。不要寫死「夾裡只有這些工具」「parts 只有這些」：別人加功能就壞。寫「至少有這些」（`assertLessEqual(集合, ...)`）。

暫存夾的路徑要短：socket 路徑（`…/xdg/aos/proc/PID/sock`）超過 107 個位元組，agent 不起（stderr 說路徑多長、怎麼辦）。測試預設放 `/tmp/agentd-tests-UID`，夠短；要換用 `AGENTD_TEST_TMP`。

## 例子：note（`tests/part_note.py`，`tests/test_example.py` 跑它）

```python
"""note: remember one line of text; it shows in ctl state and goes into the save."""


class Note:
    def __init__(self):
        self.text, self.turns = None, 0

    async def run(self, agent, call):
        _, args = call.options()                     # -h is done by core; -- and unknown options here
        text = " ".join(args) if args else await call.read_stdin()
        if text and text.strip():
            self.text = text.strip()
        call.out("%s\n" % self.text)
        return call.result({"ok": True, "status": "ok", "note": self.text})

    def counted(self, data):
        if data["status"] == "done":
            self.turns += 1


def attach(agent):
    n = Note()
    agent.reg.command("note", n.run, pipe=True, usage="usage: note [TEXT]\nRemember TEXT; print the note.",
                      about="note [TEXT]    remember TEXT (or a line of note.in); prints the note", away="read")
    agent.reg.state("note", lambda: {"text": n.text, "turns_seen": n.turns})
    agent.reg.saved("note", lambda: {"text": n.text}, lambda v: setattr(n, "text", (v or {}).get("text")))
    agent.bus.on("turn_end", n.counted)
    return n
```

用起來：`./.aos/agent/use/note buy milk`、`./.aos/agent/use/note`、`echo x > ./.aos/agent/use/note.in`；`ctl state` 多 `"note": {"text", "turns_seen"}`；存檔第一行多 `"parts": {"note": {"text": …}}`。真的放進 agent 就是把這個檔放到 `parts/note.py`。
