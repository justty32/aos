# 怎麼寫一樣功能（parts/）

← [架構](../架構.md)｜[README](../README.md)

這份給要往 agent 加功能的人（例如 listen、chat、goal）。照這份和 [架構.md](../架構.md) 就能寫，不用讀 `core/`。名字、參數都是第七輪拆完後實際的樣子。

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
agent.reg.command(name, run, pipe=False, usage="", about="", away=None, stopping=False, before=None)
```

| 參數 | 意思 |
|---|---|
| `name` | 一個字（`"goal"`）＝一支工具 `use/goal`；兩個字（`"ctl pause"`）＝`ctl` 底下的子指令。同一個字不能既是指令又是一組子指令。名字重複會出錯（agent 不起）。 |
| `run` | `async def run(agent, call) -> 退出碼`（回 `None` 當 0） |
| `pipe` | `True`：夾裡多一個具名管道 `NAME.in`，寫進去的每一行也叫這個指令（子指令：`ctl.in`） |
| `usage` | `-h`／`--help` 印的字。一般指令寫完整的（`"usage: goal set TEXT \| goal get\n…"`）；子指令只寫自己那段（`"pause"`、`"save [DIR]"`），core 會組成 `usage: ctl save [DIR] \| …` |
| `about` | 寫進夾裡 `.aos/decl/aos/description` 的那幾行（第一行開頭是指令本身，例 `"goal TEXT      set the goal"`） |
| `away` | agent 沒在跑時這個指令怎麼辦：`None`、`"spool"`、`"read"`（見架構.md）。**這一輪只存起來，還沒有作用。** |
| `stopping` | `True`：agent 收尾時也照跑（`ctl state`、`dump`、`stop` 是這樣）。預設收尾時回 `stopping`（退出碼 1） |
| `before` | 列在哪一個指令前面（影響 `-h`、description、「must be one of」的順序） |

core 已經做好的：找指令、子指令的第一個字、`-h`／`--help`（印 `usage`，退 0）、子指令前面的選項（`--` 跳過，其他退 2）、收尾中擋下、參數不是 UTF-8（退 2）、送最後一行。`use/` 裡的工具（`client.py`）不認得任何指令，所以加指令不用改它。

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
| `call.away` | 這一輪恆為 `False` |
| `call.options(allowed=())` | 拆最前面的選項：回 `(選項的 set, 其他參數)`；`-h` 印 usage 退 0、`--` 結束、不認得的退 2 |
| `return call.result(欄位)` | 最後一行的欄位（舊寫法照原樣送）。`ok` 不是真時 stderr 自動印 `NAME: error: STATUS: MSG`，回 1 |
| `raise Exit(碼, 訊息)` | `from core.call import Exit`：stderr 印 `NAME: error: 訊息`，退出碼就是 `碼` |
| `raise bad(訊息)` | `from core.call import bad`：agent 的 BadRequest（退 1） |

最後一行由 core 送：一般來路是 `欄位 + "exit": 碼`（沒給 `ok` 就是 `碼 == 0`）。

## 二、模型的工具

```python
agent.reg.model_tool(definition, run, before=None)
```

- `definition`：OpenAI 的工具定義 `{"type": "function", "function": {"name", "description", "parameters"}}`。
- `run`：`async def run(agent, args) -> 字串`。`args` 是解好的 JSON 物件。回字串以外的會被轉成 JSON。
- 出錯不用自己包：`KeyError` → `error: NAME needs the argument …`、`TypeError` → `error: bad arguments for NAME: …`、`OSError` → `error: 檔名: 原因`、其他 → `error: NAME failed: 型別: 訊息`。模型拿到這句，這一輪照走。
- 工作夾：`agent.cwd`。輸出上限、shell 時限：`agent.opts["output_cap"]`、`agent.opts["shell_timeout"]`。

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
| `tool_before` | 每次叫工具前（參數解得開才發） | `id`、`name`、`args` | **能**：回 `{"block": "理由"}`，工具不跑，模型拿到的結果就是那句理由 |
| `tool_after` | 每次工具回來（含被擋、參數錯） | `id`、`name`、`result` | 否 |
| `turn_end` | 一輪結束（叫 `ask` 的人拿到回答之前） | `id`、`status`（`done`、`brain_error`、`internal_error`、`cancelled`、`stopped`）、`answer` | 否 |
| `idle` | 一輪結束而且佇列是空的 | `id`、`status` | 否 |
| `conv_changed` | 對話被換掉（`ctl load`、`conv.replace`） | `who` | 否 |
| `stop` | 收尾中、手上那輪已經停下之後 | `reason`、`reply`（`ctl stop` 的回覆；可以往裡加欄位，例 ctl_save 加 `saved`） | 否 |

聽的函數出錯只記一行 log（`event NAME: listener … failed: …`），不影響那一輪。聽的函數在 agent 那條執行緒裡跑，要很快；要做久的事就 `asyncio.ensure_future(...)` 另外跑。

## 四、五：`ctl state` 的欄位、跟著存檔

```python
agent.reg.state(欄位, fn)        # ctl state 多 "欄位": fn()；fn 出錯那欄是 null
agent.reg.saved(名字, dump, load) # 存檔時 dump() 的值放進第一行的 "parts": {名字: 值}
                                  # 讀存檔（起來時、ctl load）時叫 load(值)；存檔裡沒有就 load(None)
```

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
| `await exclusive(fn, stage)` | `fn` 是不帶參數的 async 函數。排進佇列，輪到時在沒有別的輪在跑的時候做，`ctl state` 的 `stage` 是 `stage`；回 `fn()` 的值。agent 收尾時還沒輪到 → `asyncio.CancelledError` |
| `pause()`、`resume()` | 關／開閘（回 `False`＝本來就是那樣）。關著時：手上這一步做完，下一步在閘前等（`stage` 是 `paused`）；排著的不開始 |
| `paused`、`stage`、`tool`、`current`、`rounds`、`next_id` | 只讀 |
| `usage` | 腦上次回報的用量（回覆的 `usage` 欄位），沒有是 `None` |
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
| `unset(名字)`、`reset()` | 拿掉一個／全部跑起來後改的（`reset` 含鑰匙） |
| `layers()` | `{名字: {"value", "from", "layers": {層: 值}}}`；層是 `runtime`、`option`、`--def`、`save`、`environment`、`built-in`。沒有鑰匙 |
| `came(名字)` | 從哪一層來 |
| `watch(fn)` | 改了之後叫 `fn(名字的 list)`；`fn` 丟 `ValueError` 就整個改回去 |

`model`、`llm_url`、`api_key` 改了，core 照新設定重做腦（做不出來就 `ValueError`、改回去）。`name` 改了不會改夾裡的 `.aos/decl/aos/name`（夾是唯讀的）。鑰匙不出現在 `layers()`、`ctl state`、存檔。

### `agent.bus`、`agent.reg`

`bus`：`on`、`off`、`emit`、`emit_soon`（不能 await 的地方用）。`reg`：上面的五種登記，加上 `find(name)`、`tops()`（工具名）、`subs(top)`、`commands()`、`pipes()`、`model_tools()`、`tool(name)`、`state_fields()`、`saved_items()`。

### 其他可以讀的

`agent.cwd`（工作區）、`agent.name`、`agent.opts`、`agent.parts`、`agent.life.stopping`（收尾中）、`agent.store.dirty`（有沒存的）、`agent.snapshot()`（`ctl state` 那個字典）。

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
