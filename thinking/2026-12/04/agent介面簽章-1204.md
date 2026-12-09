# agent 介面：從 pseudo code 提出來的簽章

← [2026-12-04](README.md)｜原話：[aos底下與元表-1204](aos底下與元表-1204.md)（第 3、16 段）｜pseudo code：[agent介面pseudo-1204](agent介面pseudo-1204.md)｜簽章：[agent介面簽章-1204](agent介面簽章-1204.md)｜規劃與題：[agent介面規劃-1204](agent介面規劃-1204.md)｜kernel 與 proc：[kernel與proc第一版-1204](kernel與proc第一版-1204.md)

（暫存原檔在公司機 `~/.aos/scratch/ideas-1204/agent/`（含小試驗 `~/.aos/scratch/ideas-1204/agent/demo/`），fable 擬；eca-aos 12-04 抄進來，只改了檔名互指、標題位置與這行導覽。）

2026-12-04，fable 寫；依據使用者 12-04 第 16 段（與第 3 段）。三份裡的第二份：從 [agent介面pseudo-1204](agent介面pseudo-1204.md) 提取的函數簽章＝agent 介面。規劃與要定的題在 [agent介面規劃-1204](agent介面規劃-1204.md)。

**除了標「定」並附出處的，這份全部是【擬】。** 行號指 [agent介面pseudo-1204](agent介面pseudo-1204.md) 第 3 節那一段（粒度二）。

## 0. 結論先講

1. **agent 介面＝一個函數的簽章，加上它跑起來之後露出來的成員。** 函數就是你 11-06 寫的 `agent(llm, prompts, tools)`；call 一棵 agent 的原始碼＝叫這個函數＝起一隻。
2. **分兩個方向**：
   - **別人對 agent 用的（對外）12 個**：agent 自己的 8 個（起、`say`、`ask`、`listen`、活著的夾被 call、`prompts`、`tools`、`llm`），從 aos proc 來的 4 個（`state`、`ctl`、`.aos/proc`、`.aos/decl`）。
   - **agent 用到別人的（依賴）10 個**：模型、工具、工具的宣告、自己的記憶、收話的口、交回答的口、自己的夾在哪、工作區、頭上 kernel 的 `exec`、Linux。
3. **必須的很少**：
   - 對外：算是 agent＝`say`（12-03 定）。起得來＝原始碼夾有 `.aos/.meta/call`（12-04 第 13 段定）。要進主架構再加 `state`、`ctl stop`、`.aos/proc`、名字與說明（12-03 定）。
   - 依賴：模型、自己的記憶、一個收話的口、一個交回答的口。工具可以一支都沒有（你 11-06：「假如沒有tools，那這個agent函數只能針對[]string做增減」）；kernel 的 `exec` 用不到也行。
4. **三個參數同時是三個成員**：`llm`、`prompts`、`tools` 在原始碼樹裡是預設值，在活著的夾裡是現在用的那一份。名字照你 pseudo code 的字。
5. **宣告檔的格式沒有替你定**：同一組簽章寫成三種樣子在第 6 節，各十來行，後面附挑的時候看什麼。
6. **一個順帶的發現**：模型每次被問時都要拿到一份「有哪些工具、各收什麼」的清單，那份清單就是 `tools/` 這個夾的宣告檔。也就是宣告檔不只給人看，agent 自己每一圈都在用（第 7 節）。

## 1. 每個簽章是從 pseudo code 哪一行來的

| pseudo code | 那一行在做什麼 | 提出來的簽章 | 方向 |
|---|---|---|---|
| 第 1 行 `function agent(llm, prompts, tools)` | 整個函數 | `agent(llm?, prompts?, tools?)` | 對外：起一隻 |
| 第 2 行 `aos.self` | 知道自己的夾在哪 | `AOS_SELF` | 依賴：環境 |
| 第 6 行 `self.stop` | 看有沒有人要它停 | `ctl(stop)` | 對外（aos proc 的） |
| 第 7、15、16 行 `self.inbox` | 收別人放進來的話 | `say(text) -> id` | 對外；inbox 本身是依賴（收話的口） |
| 第 10、20、31 行 `self.state = …` | 記下現在在做什麼 | `state`（讀的） | 對外（aos proc 的） |
| 第 11 行 `tools[c.name](c.args)` | 叫一支工具 | `tools.NAME(args) -> text, code` | 依賴；`tools` 本身也對外 |
| 第 12、15、23 行 `prompts[#prompts+1] = …` | 往記憶後面加一則 | `prompts`（讀、寫） | 依賴；也對外 |
| 第 21 行 `llm(prompts, tools)` | 問模型 | `llm(prompts, tools) -> reply, code` | 依賴；`llm` 本身也對外 |
| 第 21 行的第二個參數 `tools` | 告訴模型有哪些工具 | `tools/.aos/decl`（讀的） | 依賴 |
| 第 27 行 `self.answers[i] = …` | 把最後的回答交出去 | `ask(text) -> text`、`listen(id) -> text` | 對外；answers 本身是依賴（交回答的口） |
| 第 32 行 `wait(self.inbox)` | 睡到有人說話 | （沒有簽章：漏給 Linux） | 依賴 |
| 第 11' 行 `kernel.exec(…)` | 換一個環境跑、或起同級的一隻 | `exec(目標, 參數…)` | 依賴：kernel 的（定：kernel 必須的只有它） |
| 10-27 `one_round(endpoint, prompt, tools) -> final_msg` | 丟一句話、拿最後的回答 | `ask(text) -> text`；活著的夾被 call 也是它 | 對外 |

## 2. 呼叫慣例（你說的 ABI）

裡面用什麼語言寫都行，只要對外守這幾條。全部是 unix 本來就有的：

| 東西 | 怎麼過 |
|---|---|
| call 的參數 | 字串，走命令列參數；長的、有結構的走 stdin |
| call 的回傳值 | stdout 的字 |
| call 的成敗 | 退出碼：0 成功；126 找到但不能 call、127 找不到（「kernel與proc待定-1204」小【擬】12）；其餘各簽章自己定 |
| 參數是一張 table | 傳它的路徑（等於傳參考）。不能循址的 table（只在記憶體裡的）攤成 JSON 走 stdin |
| get | 讀那個路徑；是資料夾就是列出底下的名字 |
| set | 寫那個路徑；`= nil` 是拿掉 |
| 被 call 的那支知道自己是誰 | 從 `argv[0]`（「kernel與proc重想-1204」2.2） |
| 被 call 的那支在哪個環境 | 呼叫者的 kernel、呼叫者的環境、呼叫者的 cwd（12-04 第 10 段） |

## 3. 表 A：別人對 agent 用的（對外）

`S`＝agent 的原始碼夾；`P`＝它活著時自己的夾（`$AOS_SELF`）。「12-03 的名字」指 `五層介面規劃-1203.md` 第 4 節。

| # | 成員 | 操作 | 參數 → 回傳 | 誰會用 | 必須／可選 | 12-03 的名字 |
|---|---|---|---|---|---|---|
| A1 | `S` 自己被 call | call | `(llm?, prompts?, tools?)`，三個都可以不給（用原始碼樹裡的預設）→ 跑到被停為止；退出碼 0＝被客氣地停 | 起它的人；kernel 的 `exec` | **起得來的必須**：`S/.aos/.meta/call` 要在（12-04 第 13 段定） | 新（12-03 是 `agentd --def 定義檔`） |
| A2 | `say` | call | `(text)`，沒給就讀 stdin → 印這一句的編號；0 收下了（不是做完了）、2 用法錯、3 沒在跑 | 外面任何人：使用者、別的 agent | **必須**（12-03 第 4 題定：「必須是工具 `say`」） | `say` |
| A3 | `ask` | call | `(text)` → 印這句話落進去的那一輪的最後回答；0 有回答、1 這一輪沒有回答、3 沒在跑、4 還沒回答 agent 就結束了 | 外面任何人 | 可選 | `ask` |
| A4 | `P` 自己被 call | call | 同 `ask` | 外面；尤其是把它當工具的另一隻 agent | 可選（`P/.aos/.meta/call` 連到 `ask`） | 新 |
| A5 | `listen` | call | `(id)` → 那一句的最後回答；還沒有就等 | 先 `say` 過、事後要答案的人 | 可選 | `listen` |
| A6 | `prompts` | get、set | get：列出有幾則、讀某一則。set：加一則、拿掉、換掉。一則＝誰說的＋內容 | 外面要看對話、要壓縮的人；agent 自己 | 可選（對外怎麼露是 [agent介面規劃-1204](agent介面規劃-1204.md) 題 2） | `history`、`history.out` |
| A7 | `tools` | get、call、set | get：列出有哪些、讀它們的宣告。call：`tools.NAME(args)`。set：放一支進去＝多一支工具 | agent 自己（替模型叫）；要給它加工具的人（包括它自己） | 可選 | `tools` |
| A8 | `llm` | get、set | get：現在用哪個模型入口。set：換一個 | 要換模型的人 | 可選 | `llm` |
| A9 | `state` | get | → 純文字一行一個「名稱: 值」。aos 標準的 `aos_name`、`aos_pid`；agent 加 `stage`（idle／thinking／tool）、`queue`（inbox 裡還有幾句） | 外面任何人；kernel | 進主架構的必須（12-03 第 3 題定；歸 aos proc，12-04 第 7 段定） | `ctl state`、`state.out` |
| A10 | `ctl` | call | `(字)`。`stop`：做完手上這一步就結束。agent 加的字：`cancel`（放掉手上這一輪） | 外面任何人；kernel | `stop` 是進主架構的必須（同上）；`cancel` 可選 | `ctl` |
| A11 | `.aos/proc` | get（走進去） | → `/proc/<PID>`；活著才走得進去 | 要知道它活著沒的人 | 進主架構的必須（12-03 定：動態只看它） | `proc` |
| A12 | `.aos/decl` | get | → 這隻的名字、一句說明、這張表裡它有的那幾列 | 第一次碰到它的人（多半是另一隻 agent） | 名字與說明是進主架構的必須（12-03 定）；格式待定（12-04 第 5、7 段） | `decl/aos/name`、`description` |

三點說明：

- **A2 與 A3 的差別**就是你兩段 pseudo code 的差別：`say` 只做 `add_prompt`；`ask` 是整個 `one_round`（`add_prompt` 之後等到 `final_msg`）。
- **A6～A8 就是三個參數**。它們列在對外，是因為你說 prompts「可以在外部或內部增加或減少東西」、tools 是「丟進去的外部函數」，以及「請你新增一個資料夾，裏面弄一個新工具，然後給你自己做擴充」。
- **12-03 有、這張表沒有的**（`chat`、`sock`、`say.in`、`ctl.in`、`.out` 工具、`goal`、`hook`、`compact`、`context`、`system`、存檔、暫停）：pseudo code 裡沒有任何一行需要它們。它們都還能當可選的成員加回來，見 [agent介面規劃-1204](agent介面規劃-1204.md) 第 5 節。

## 4. 表 B：agent 用到別人的（依賴）

| # | 用到的東西 | 操作 | 參數 → 回傳 | 誰給它 | 必須／可選 |
|---|---|---|---|---|---|
| B1 | `llm`：模型入口 | call | `(prompts, tools)` → 一份回覆：一段字，加上零到多個「要叫哪支工具、帶什麼參數」。退出碼非 0＝這次沒問成，stderr 是原因 | 原始碼樹的 `S/llm`（一支程式，或指到別處的連結）；起它的人可以換 | **必須** |
| B2 | `tools.NAME`：一支工具 | call | `(args)` → stdout 是要給模型看的字；退出碼非 0＝失敗 | `S/tools/` 底下一個可執行的東西：檔案，或有 `.aos/.meta/call` 的資料夾（另一隻 agent 也行） | 可選（可以一支都沒有） |
| B3 | `tools/.aos/decl`：工具的宣告 | get | → 每支工具的名字、說明、收什麼 | 放工具的人 | 有工具就要有（不然模型不知道有什麼可以叫） |
| B4 | `prompts`：自己的記憶 | get、set | 同 A6 | 自己開一份新的；或起它的人給一份舊的（接著聊） | **必須** |
| B5 | 收話的口（粒度二 `inbox`；粒度一 stdin） | get（會等的）、set（拿掉） | → 下一句話與它的編號 | 外面的人經 `say` 放進來 | **必須** |
| B6 | 交回答的口（粒度二 `answers`；粒度一 stdout） | set | `(id, 最後的回答)` | 自己擺；外面的人經 `ask`、`listen` 讀 | **必須** |
| B7 | `AOS_SELF`：自己的夾在哪 | 讀環境變數 | → 一個路徑 | 開格的那一方（12-03 定「誰起它誰設」）；沒人設就自己找地方 | 粒度一不需要；粒度二必須有一個夾，但不一定是別人給的 |
| B8 | 工作區：cwd | 繼承 | 工具在這裡做事 | 呼叫者（call 不動 cwd） | 有就用 |
| B9 | 頭上 kernel 的 `exec`（`/.aos/kernel/exec`） | call | `(目標, 參數…)` → 目標在那個 kernel 給的環境裡跑完的結果 | 頭上的 kernel，願意給才有（11-29 定：選配） | 可選：只有「工具要關起來跑」「要起一隻有自己一格的同級 agent」才用 |
| B10 | Linux | — | 等（睡到有人說話）、殺掉手上的小孩、時間 | — | 漏給 Linux |

讀法：**要拼出一隻 agent，你得準備的就是 B1～B6**；B7～B10 是環境給的。這張表也就是 `agent(llm, prompts, tools)` 三個參數的「型別」：B1 是第一個參數的型別、B4 是第二個的、B2＋B3 是第三個的。

## 5. 簽章裡用到的幾種值（白話）

| 名字 | 是什麼 |
|---|---|
| text | 一段字 |
| id | 一句話的編號；說話的人自己取（時間加自己的 PID），不用問 agent；先後照它排 |
| 一則（message） | 誰說的（user／assistant／tool）＋內容；assistant 的那種可以帶「要叫的工具」，tool 的那種要帶「這是回哪一次呼叫的」 |
| 回覆（reply） | 模型回的一則：一段字＋零到多個工具呼叫（各有名字、參數、編號） |
| 最後的回答（final_msg） | 一份沒有工具呼叫的回覆裡的那段字（你 10-27 的定義：「到agent不再呼叫任何工具並吐出回覆爲止」） |
| 一輪 | 從 `batch` 收進第一句，到模型給出最後的回答為止（中途插進來的幾句算同一輪——[agent介面規劃-1204](agent介面規劃-1204.md) 題 1） |

## 6. 同一組簽章，三種宣告檔的寫法

**格式你還沒定（12-04 第 5 段：「細節後續再設計」；第 7 段：「或許會換成普通的json或一些其他東西去描述」），這裡只是把同一組簽章寫成三種樣子讓你挑，不是提案。**

三種寫的都是同一隻 `alice` 的原始碼夾的 `S/.aos/decl`。一份宣告要講兩個時刻：**還沒跑時**（call 它＝起一隻）與**跑起來之後**（那個活著的夾有哪些成員；活著的夾的 `.aos/decl` 連回這一份就好）。兩個時刻怎麼分，三種寫法各用了一個最順手的寫法，也都還沒定。

### 寫法一：一份 JSON

```json
{"name": "alice", "description": "repo-aos 的 agent；交話用 say，要答案用 ask",
 "implements": ["aos/proc", "aos/agent"],
 "call": {"args": ["llm?", "prompts?", "tools?"], "returns": "跑到被停為止", "about": "起一隻"},
 "running": {
  "call":    {"args": ["text"], "returns": "text", "about": "同 ask"},
  "say":     {"op": "call", "args": ["text"], "returns": "id", "exit": {"0": "收下了", "2": "用法錯", "3": "沒在跑"}},
  "ask":     {"op": "call", "args": ["text"], "returns": "text", "exit": {"1": "這一輪沒有回答", "4": "先結束了"}},
  "prompts": {"op": ["get", "set"], "type": "message[]"},
  "tools":   {"op": ["get", "set"], "type": "{NAME: call(args) -> text}", "decl": "tools/.aos/decl"},
  "llm":     {"op": ["get", "set"], "type": "call(prompts, tools) -> reply"},
  "state":   {"op": "get", "type": "名稱: 值", "fields": ["aos_name", "aos_pid", "stage", "queue"]},
  "ctl":     {"op": "call", "args": ["stop | cancel"]}
 }}
```

### 寫法二：LuaLS `---@meta` 式的文字

```lua
---@meta aos/agent
---@class message { role: "user"|"assistant"|"tool", text: string }
---@class reply   { text: string, tool_calls: { name: string, args: string }[] }

---起一隻：跑到被停為止（call 這個原始碼夾）；跑起來的那個夾是一個 alice
---@param llm?     fun(prompts: message[], tools: table): reply
---@param prompts? message[]
---@param tools?   table<string, fun(args: string): string>
---@return alice
function agent(llm, prompts, tools) end

---@class alice : aos.proc                       state、ctl、.aos/proc 從 aos proc 來
---@field say     fun(text: string): id          交一句話；收下就回
---@field ask     fun(text: string): string      交一句話，等到這一輪最後的回答
---@field prompts message[]                      可讀可寫
---@field tools   table<string, function>        可讀可寫；每支的簽章在 tools/.aos/decl
---@field llm     function                       可讀可寫
---@overload fun(text: string): string           call 活著的那個夾＝ask
```

### 寫法三：一行一個簽章的純文字（像 C 的 .h；跟「名稱: 值」同一路）

```
aos/agent alice         repo-aos 的 agent；交話用 say，要答案用 ask
also aos/proc           state、ctl、.aos/proc 照 aos proc
call ()(llm?, prompts?, tools?)             起一隻；跑到被停為止。跑起來之後：
  call ()(text) -> text                     call 活著的那個夾＝ask
  call say(text) -> id                      0 收下了  2 用法錯  3 沒在跑
  call ask(text) -> text                    1 這一輪沒有回答  4 先結束了
  get  prompts[] : message
  set  prompts[] : message
  get  tools{}   : call(args) -> text       各支的簽章在 tools/.aos/decl
  set  tools{}
  get  llm       : call(prompts, tools) -> reply
  set  llm
  get  state     : 名稱: 值                  aos_name aos_pid stage queue
  call ctl(stop | cancel)
```

### 挑的時候看什麼

| 你在意的 | 寫法一 JSON | 寫法二 LuaLS 式 | 寫法三 一行一個 |
|---|---|---|---|
| `tools/` 的宣告要原樣交給模型（模型的端點收的是 JSON，參數要 JSON Schema） | 直接能用 | 要一支轉換 | 要一支轉換 |
| 人與模型一眼看完 | 最吃力 | 中間 | 最短 |
| 有現成工具可以檢查 | 有（12-03 定的 JSON Schema 工具） | 只檢查 Lua 程式，不檢查檔案樹 | 沒有，要自己寫 |
| 寫得出有層次的型別（回覆裡有一串工具呼叫） | 可以 | 可以 | 要另外約定 |
| 跟你點名的 Lua 對照最近 | — | 最近 | — |
| 跟 11-25 定的「狀態用純文字」同一個味道 | — | — | 最近 |
| 用 shell 就能拆 | 要 jq 之類 | 難 | `grep '^call'` 就行 |

三種也可以不互斥（例：agent 自己的用寫法三，`tools/` 的用寫法一，因為只有它要交給模型）。這一句是觀察，不是建議。

## 7. 宣告檔的第二個用途：給模型的工具清單

- 第 21 行 `llm(prompts, tools)` 的第二個參數，實際上要變成一份「有哪些工具、各叫什麼、各收什麼」的清單交給模型。
- 你第 4 段說 `.aos/decl`「會更像是這個物件底下的一個函數簽章集中營，方便別人統一看的」。`tools/` 這個夾的宣告檔正好就是那份清單：`tools/` 是一個物件，底下的成員是一支支工具，`tools/.aos/decl` 是它們的簽章集中在一處。
- 所以：**加一支工具＝往 `tools/` 放一個可執行的東西，並在 `tools/.aos/decl` 補一段。** 兩步都是普通的檔案操作，agent 自己做得到（你 11-06 要的「給你自己做擴充」）。
- 試過最小的樣子：`~/.aos/scratch/ideas-1204/agent/demo/src/agent/tools/.aos/decl`（JSON，四支工具），假模型被問「what tools」時讀的就是它。
- 邊緣：
  - **放了工具、沒補宣告**：模型不知道有它，等於沒有。照 12-03「宣告是做了才寫」是對的方向；反過來「宣告了、東西不在」模型會去叫，拿到 127。
  - **單支工具是資料夾時**它可以有自己的 `.aos/decl`；是普通檔案時沒有地方放（你第 4 段：「要說註解...好吧，沒地方放」），只能靠上一層的集中營。兩處都有時聽誰的，沒擬。
  - **另一隻 agent 當工具**：它的 `.aos/decl` 裡「這個夾被 call」那一條，就是它當工具時的簽章。
  - **模型看到的工具清單什麼時候更新**：每次問模型都重讀（改了馬上生效），還是起來時讀一次。沒擬。
