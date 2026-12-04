# agent 的 pseudo code（用 aoslua 的樣子寫）

← [2026-12-04](README.md)｜原話：[aos底下與元表-1204](aos底下與元表-1204.md)（第 3、16 段）｜pseudo code：[agent介面pseudo-1204](agent介面pseudo-1204.md)｜簽章：[agent介面簽章-1204](agent介面簽章-1204.md)｜規劃與題：[agent介面規劃-1204](agent介面規劃-1204.md)｜kernel 與 proc：[kernel與proc第一版-1204](kernel與proc第一版-1204.md)

（暫存原檔在公司機 `~/.aos/scratch/ideas-1204/agent/`（含小試驗 `~/.aos/scratch/ideas-1204/agent/demo/`），fable 擬；eca-aos 12-04 抄進來，只改了檔名互指、標題位置與這行導覽。）

2026-12-04，fable 寫；依據使用者 12-04 第 16 段（與第 3 段）。三份裡的第一份：pseudo code。簽章在 [agent介面簽章-1204](agent介面簽章-1204.md)，規劃與要定的題在 [agent介面規劃-1204](agent介面規劃-1204.md)。

**除了逐字引的原話與標「定」的，這份全部是【擬】。** 沒有改 repo；只寫了這個暫存夾。兩段 pseudo code 都有能跑的版本（`~/.aos/scratch/ideas-1204/agent/demo/`，第 5 節）。

## 0. 結論先講

1. **你寫過兩段，剛好是兩個函數**：10-27 的 `one_round(endpoint, prompt, tools)`（丟一句話、拿最後的回答）與 11-06 的 `func agent(llm, prompts, tools)`（一直跑的迴圈）。這份以 11-06 那段為主幹，不另起爐灶；10-27 那段變成對外的 `ask`。
2. **主迴圈一圈只做一件事，四選一**：有還沒做的工具呼叫→做一個；否則有新的話→加進 prompts；否則 prompts 裡有模型沒看過的→問模型；否則→睡。前兩個分支與先後順序是你 11-06 原文的；第三個（問模型）是你原文沒寫出來、我補的。
3. **整段只用到三種操作**：get（讀自己的成員）、set（寫自己的成員）、call（叫模型、叫工具）。**主迴圈一行都不必碰 kernel**——call 本來就是「用自己頭上的 kernel、自己所處的環境」起另一個 proc（12-04 第 10 段），kernel 是自動跟著來的。
4. **「等」不在三種操作裡**：迴圈沒事時要睡到有人說話。我把它寫成「會卡住的 get」（讀一根沒東西的管道就會等），不加第四種操作。
5. **八種邊緣狀況都只是「多一個分支」或「某一行的退出碼不是 0」**，沒有一種需要改迴圈的形狀（第 4 節）。唯一迴圈自己做不到的是「被打斷」：迴圈卡在等模型或等工具時，看不到別人放的記號，要有人從外面殺掉它正在等的那個小孩。
6. **插話落在哪，照你的順序推出來是**：手上的工具做完、下一次問模型之前。這跟 agent-sock-1202 現在的做法（排隊、一輪做完才收下一句）不一樣，列成 [agent介面規劃-1204](agent介面規劃-1204.md) 題 1。

## 1. 你寫過的（逐字）

### 1.1 `wf/user/advice/20261027.md`（10-27）

> LLM呼叫是一個函數，丟prompt，返回一串文字。
> 我們先定義agent的一輪動作爲"自輸入動作後，到agent不再呼叫任何工具並吐出回覆爲止"
> 那我們將一輪動作視爲一個函數，其實可以寫成如下pseudo code:
> ```
> def one_round(endpoint, prompt, tools):
>   result = llm_ask(endpoint, prompt, tools)
>   while result.has_tools_call:
>     deal_tools_call()
>   return result.final_msg
> ```
> 這樣一個函數，途中可能還會有使用者丟入新的prompt，所以又可以在其中進行擴充
> 又有可能，途中還會有被暫停掉，yield去做其他事的情況。
> 但總之就是圍繞這幾個變數去做，我懶的寫了。
> 值得一提的是副產物，也就是final_msg之外的msg，不管是prompt或reply。
>
> 好，這樣一個函數，他的參數各有不同說法
> endpoint：最容易出問題的地方，一個稍微複雜一些的結構，404啦等各類錯誤都需要處理
> prompt：可以拆成初始prompt，還有後續額外prompt的入口(模型自身reply也會在其中)(算是需要處理的串流)
> tools：外部可用函式庫。很簡單的形容，但也是靈活性最高的地方。
> ps.一些想法：prompt其實有點像stdin/out，但...好吧，我不確定

### 1.2 `wf/user/advice/20261106.md`（11-06 深夜）

> 然後是忘記誰說的(應該是andrew karpathy)，agent就是一個函數。我覺得他觸摸到了本質，而我要替他進一步闡述。agent作爲函數，其pseudo code應如下：
> ```
> func agent(llm, prompts, tools):
>     while 1:
>         if has_tool_call:
>             do_tool & break
>         elif has_prompt:
>             add_prompt & break
> ```
> 大約如此，其中的llm就是大語言模型的api呼叫，而prompts則是一個[]string，可以在外部或內部增加或減少東西，至於tools，那就是一些丟進去的外部函數。假如沒有tools，那這個agent函數只能針對[]string做增減，但有了tools，那根據丟給他的東西，這個函數就可以做到任何事。

同一份緊接著：

> ```
> func cpu(insts):
>     while 1:
>         exec insts[counter]
>         counter++
> ```
> 假設這個insts就是一個fsm機器，持續去跑先前那個agent的幾個狀態，比如呼叫llm中，執行工具中...等，那agent就可以拆成一個loop加上一個fsm。

### 1.3 之後講到它的三句

- 11-06 同一份：「相比跟agent說：這個list就是你，請你修改自己。不如直接把一個資料夾跟幾個python程式和json檔案交給agent，跟他說這就是你，請你新增一個資料夾，裏面弄一個新工具，然後給你自己做擴充。」
- 11-24（`wf/user/advice/20261124.md` 原話照錄）：「再來就是所謂的aos agent，這不必多說，就是fsm，一個簡單的東西，其核心可以想成是一個source code，也就是一坨定義好的資料夾，然後指定他要被實例化到哪(stack)，指定其第一個可訪問的外部記憶體位置(workspace)，然後讓他成爲aos proc，讓他去跑」
- 12-04 第 3 段：「一個agent他可以視作一段pseudo code，一個持續的迴圈，其中不斷做工具呼叫、收集使用者，這段pseudo code，過去應該有說過……然後aoslua……就可以來時做這段pseudo code的外表，對，這段pseudo code的內部實作其實哪種程式語言都行，python,lua,C++都可以，依據需要去做就好，重點在於它要有abi...呃，反正就是暴露給aoslua的介面」

（`proto8/thinking/2026-11/08/alt-fable/00-使用者原話.md` 沒有 pseudo code，只有一句提到它：「這其實不一定要符合LLM agent的那套pseudo code形式，任何一個函數都可以這樣」。）

### 1.4 我怎麼讀【擬】

| 原文 | 我的讀法 | 為什麼 |
|---|---|---|
| `func agent(llm, prompts, tools)` | 簽章照抄，三個參數的名字也照抄。在 aoslua 裡三個參數各是一個路徑（一個 table 或一個可以 call 的東西） | 12-04 第 3 段：重點是暴露給 aoslua 的介面 |
| `do_tool & break`、`add_prompt & break` 的 `& break` | 做完這一件就回到迴圈頂，一圈只做一件事 | 同一份接著說 agent 可以拆成「一個 loop 加上一個 fsm」；一圈一格 |
| 先 `has_tool_call`、才 `elif has_prompt` | 順序照抄：有工具要做就先做工具，新的話排後面 | 原文的順序。它直接決定插話落在哪（4.7） |
| 整段沒有出現「問模型」 | 補成第三個分支：沒有待做的工具、也沒有新的話，但 prompts 裡有模型沒看過的東西，就問一次 | 10-27 的 `llm_ask`；`has_tool_call` 要成立，前面一定問過模型 |
| `prompts則是一個[]string，可以在外部或內部增加或減少東西` | prompts 是一張表：迴圈自己往後加；外面的人也可以加（說話）、減（壓縮、刪）| 原文 |
| 10-27 `return result.final_msg` | 模型不再叫工具時的那一則＝最後的回答，交給這一輪裡說過話的人 | 原文 |
| 10-27「prompt其實有點像stdin/out」 | 最小的一隻就直接用 stdin 收話、stdout 交回答（第 2 節） | 你說不確定；試了行得通（第 5 節） |
| 10-27 `endpoint`、11-06 `llm` | 同一個東西：一個可以 call 的模型入口；失敗的處理在它裡面與它的退出碼 | 兩份各叫一個名字，我用後一份的 `llm` |

## 2. 粒度一：最小的一隻

沒有自己的夾、沒有成員；別人只能靠 stdin、stdout 跟它說話。就是把你 10-27 的 `one_round` 包在「讀下一句」的迴圈裡。

```lua
 1  function agent(llm, prompts, tools)
 2    for line in io.lines() do                           -- has_prompt
 3      prompts[#prompts + 1] = user_msg(line)            -- add_prompt
 4      repeat
 5        local reply = llm(prompts, tools)
 6        prompts[#prompts + 1] = reply
 7        for _, c in ipairs(reply.tool_calls) do         -- has_tool_call
 8          prompts[#prompts + 1] = tools[c.name](c.args) -- do_tool
 9        end
10        if #reply.tool_calls == 0 then print(reply.text) end   -- final_msg
11      until #reply.tool_calls == 0
12    end
13  end
```

| 行 | 操作 | 對象 | 說明 |
|---|---|---|---|
| 2 | get（會等的） | 外面：使用者 | 從 stdin 讀一行；沒有就等；stdin 關了迴圈就結束＝收尾 |
| 3 | get＋set | 自己：`prompts` | `#prompts` 是問「現在幾則」，賦值是在表尾建一則 |
| 5 | call | 外面：模型 | 兩個參數都是 table；傳 table＝傳它的路徑（小【擬】4） |
| 6 | set | 自己：`prompts` | 模型的回覆也進 prompts（10-27「模型自身reply也會在其中」） |
| 8 | get＋call＋set | 外面：工具；自己：`prompts` | `tools[c.name]` 是查找（get），後面的括號是 call，結果寫回 prompts |
| 10 | set | 外面：使用者 | 寫到 stdout |

它沒有的：別人不能同時跟它說話（只有拿著 stdin 的那個人能）、看不到它在做什麼、工具或模型失敗沒有處理、只能靠關 stdin 或 kill 停。

## 3. 粒度二：帶工具與歷史的一隻

多了一個自己的夾 `self`（＝`$AOS_SELF`，12-03 定：「就是一個放著針對自己的ctl/state的地方」），別人經由夾裡的成員跟它說話。迴圈就是你 11-06 那段加上「問模型」與「睡」。

```lua
 1  function agent(llm, prompts, tools)
 2    local self  = aos.self          -- 自己的夾
 3    local calls = {}                -- 模型上次說要叫、還沒做的工具
 4    local batch = {}                -- 這一輪收進來、還在等回答的那幾句的編號
 5    local fresh = false             -- prompts 裡有沒有模型還沒看過的
 6    while not self.stop do
 7      local id = next(self.inbox)
 8      if #calls > 0 then                                   -- has_tool_call
 9        local c = table.remove(calls, 1)
10        self.state = {stage = "tool", tool = c.name}
11        local out, code = tools[c.name](c.args)            -- do_tool
12        prompts[#prompts + 1] = tool_msg(c, out, code)
13        fresh = true
14      elseif id then                                       -- has_prompt
15        prompts[#prompts + 1] = user_msg(self.inbox[id])   -- add_prompt
16        self.inbox[id] = nil
17        batch[#batch + 1] = id
18        fresh = true
19      elseif fresh then                                    -- 我補的：問模型
20        self.state = {stage = "thinking"}
21        local reply, code = llm(prompts, tools)
22        local msg = reply_msg(reply, code)                 -- 沒問成時是一則「這一輪沒有回答」
23        prompts[#prompts + 1] = msg
24        calls = msg.tool_calls or {}
25        fresh = false
26        if #calls == 0 then                                -- final_msg
27          for _, i in ipairs(batch) do self.answers[i] = msg.text end
28          batch = {}
29        end
30      else                                                 -- 沒事
31        self.state = {stage = "idle"}
32        wait(self.inbox)
33      end
34    end
35  end
```

| 行 | 操作 | 對象 | 說明 |
|---|---|---|---|
| 2 | get | 環境 | `AOS_SELF` 是開格的那一方設的（12-03 定「誰起它誰設」）；沒人設就自己找地方（4.1） |
| 6 | get | 自己：`stop` | 別人用 `ctl stop` 放的記號；`ctl` 歸 aos proc（12-04 第 7 段定） |
| 7 | get（列） | 自己：`inbox` | 裡面的東西是外面的人經 `say` 放進來的 |
| 9 | — | — | 純記憶體裡的事，沒有碰樹 |
| 10、20、31 | set | 自己：`state` | `state` 歸 aos proc；agent 只是往裡填自己的兩欄（`stage`、`queue`） |
| 11 | get＋call | 外面：工具 | `tools[c.name]`＝查找；call＝在我頭上的 kernel、我的環境裡起一支，算我的一部分（12-04 第 10、12 段定） |
| 12、15、23 | get＋set | 自己：`prompts` | 在表尾建一則 |
| 15 | get | 自己：`inbox` | 讀那一句的內容 |
| 16 | set（刪） | 自己：`inbox` | `= nil` 就是拿掉 |
| 21 | call | 外面：模型 | 回兩樣：回覆、成敗（退出碼） |
| 27 | set | 自己：`answers` | 外面的人經 `ask`（或 `listen`）來讀 |
| 32 | get（會等的） | 自己：`inbox`；實際上漏給 Linux | 三種操作裡沒有「等」；寫成會卡住的讀 |

**kernel 在哪**：表裡沒有任何一行的對象是 kernel。只有兩種情況才會點名它，都是把第 11 行換一個寫法：

```lua
11' local out, code = kernel.exec(tools[c.name], c.args)   -- kernel＝/.aos/kernel（頭上那個的入口，kernel 願意給才有）
```

- 要讓這支工具跑在別的環境裡（關起來跑）：`K.exec(tool, args)`，`K` 是任何一個看得到的 kernel。
- 要起一隻名冊上有自己一格的同級 agent（不是算我的一部分）：`kernel.exec(另一棵原始碼)`。

兩種都是選配（12-04 第 15 段定：kernel 必須的只有 `exec`；11-29 定：頭上的入口是選配）。

## 4. 迴圈以外的事：各自怎麼進到這段 pseudo code

行號指第 3 節那一段。標「試」的在 `~/.aos/scratch/ideas-1204/agent/demo/` 跑過。

### 4.1 起動（在第 1 行之前）

```lua
-- S/.aos/.meta/call，也就是「call 這棵原始碼」時跑的東西
local S = 我自己這棵原始碼            -- 從 argv[0] 知道（今天定：資料夾被 call 只看 X/.aos/.meta/call）
擺好自己的夾：prompts/ inbox/ answers/ state；最後才擺 say、ask
agent(S.llm, self.prompts, S.tools)   -- 三個參數的預設在原始碼樹裡
```

- **三個參數誰給**：預設是原始碼樹裡的 `S/llm`、`S/tools/`，prompts 是自己夾裡新開的一份（初始 prompt 從 `S/prompts/` 抄進來）。要換（接著一份舊對話繼續、換模型）就在 call 的時候給。
- **自己的夾在哪**：經 kernel 的 `exec` 起的，kernel 開格、設 `AOS_SELF`。直接 call 起來的沒有格（12-04 第 12 段定：算呼叫者的一部分），繼承到的 `AOS_SELF` 是呼叫者的、不算數；它要嘛沒有夾（粒度一），要嘛自己找地方擺，並在工作區留 `W/.aos/agent/use -> 自己的夾`（12-02、12-03 定的名字）讓別人找得到（試：自己擺）。
- **call 是同步的**：agent 不結束，call 它的人就一直卡著（試：要放背景）。這是「起一隻」跟「叫一支工具」用同一個字的代價。
- **還沒準備好的那一小段**：夾在、`say` 還不在。`say` 最後擺，「準備好＝`say` 在」。
- **邊緣**：擺到一半死掉，留下半個夾；同一個工作區起第二隻，`use` 那個連結會被後來的蓋掉（12-02 定過第二隻放 `W/.aos/agents/<名>/`，試驗沒做）。

### 4.2 收尾（第 6 行）

- **客氣的**：有人 `ctl stop`，放下 `stop` 記號；迴圈**下一圈**才看到。手上那個工具或那次問模型要先做完（試：停得掉，退出碼 0，自己拿掉 `.aos/proc`）。
- **強制的**：kill。迴圈什麼都來不及做——夾留著、`.aos/proc` 變成斷的連結、`use` 連結還在、**手上那支工具還活著**（試：agent 死了 0.2 秒後工具還在跑）。沒有 kernel 開 cgroup 就沒有人收它（「kernel與proc重想-1204」試過同一件事）。
- **「kill 後就直接沒了」**（12-04 第 15 段；第 17 段定：名冊只有活著的，那一格當場沒了）：對名冊上的那一格成立，kernel 會整格拿掉，agent 放在裡面的東西一起沒了。直接 call 起來、自己擺夾的那種沒有人替它拿（試：夾還在）；照「kernel與proc第一版-1204」的寫法是以 `.aos/proc` 為準——走不進去就等於沒有，留下的夾只是等下一隻起來時清的垃圾。
- **還在等回答的人**：`batch` 裡的那幾句拿不到回答。`ask` 要自己發現 agent 沒了（試：退出碼 4）。
- **prompts 留不留**：12-02 定「預設什麼檔都不寫」，所以停了就沒了，除非先存。試驗裡是真的檔，所以留著（[agent介面規劃-1204](agent介面規劃-1204.md) 題 2）。

### 4.3 壓縮（多一個分支，插在第 19 行前）

```lua
elseif too_big(prompts) and #calls == 0 then
  local summary = llm(prompts, nil)          -- 不帶工具問一次
  prompts = {summary, 最後幾則}               -- prompts「在內部減少」
```

- 就是你說的 prompts「可以在外部或內部增加或減少東西」的「內部減少」。它自己要問一次模型，所以模型不回時（4.6）壓縮也會失敗。
- **只能在工具結果齊了的時候壓**（`#calls == 0`）：模型的一次回覆與它要的工具結果要成對，中間切開下一次問模型會被端點拒絕。
- **外部減少**（別人來刪、來換）：迴圈正卡在第 21 行時 prompts 被人改掉，回來接上去的東西就對不上。別人要改得排隊——當成一句話丟進 inbox、由迴圈自己做（proto8 agent-fsm 的 `/compact`、`/clear` 就是這樣）。
- 摺掉的原文放哪、要不要留：沒擬。

### 4.4 被打斷：取消手上這一輪（迴圈自己做不到）

- 迴圈卡在第 11 行或第 21 行時，看不到任何記號。**要打斷，只能從外面殺掉它正在等的那個小孩**（工具，或問模型的那支）。小孩是直接 call 出來的，算 agent 的一部分，所以找得到：`self/.aos/proc/task/<PID>/children`（Linux 那一半）。
- 小孩被殺，第 11／21 行就帶著非 0 的退出碼回來，走 4.5／4.6 的路。差別是取消之後**不該再問模型**：`calls` 清空、`fresh` 設回 false、`batch` 裡的人拿到「被取消了」。
- 模型一次要了三個工具、做到第二個被取消：第三個沒有結果。下一次問模型前要補一則「沒做」，不然對不上。
- 你 10-27 說的「被暫停掉，yield去做其他事」是另一件事（暫停再繼續）。12-04 第 14 段你說停或繼續是後續，這裡不擬。

### 4.5 工具失敗（第 11、12 行）

- **退出碼不是 0**：`tool_msg` 把它寫成 `error: 名字 exited 碼: 輸出`，照樣寫回 prompts，下一圈照樣問模型，由模型決定怎麼辦（試：模型看得到 `error: fail exited 3: boom`）。
- **沒有這支工具**：`tools[c.name]` 是 nil。當成退出碼 127 的失敗，同一條路（試）。
- **不回來**：迴圈就卡在第 11 行。要有期限：到了就殺、寫 `error: timeout`。期限寫在哪（那支工具的宣告裡？整隻一個數字？）沒擬；試驗沒做。
- **它在背景留了東西就回來**：那些不在任何名冊上（題 1 甲的代價，「kernel與proc重想-1204」寫過）。
- **輸出很大**：整份寫進 prompts 會把 context 塞滿，要截。
- **想在叫工具前攔一下**（hook、問人准不准）：第 11 行前多一個 `if`；不在第一版。

### 4.6 模型不回（第 21～24 行）

- **退出碼不是 0**（你 10-27 說的「404啦等各類錯誤」）：`reply_msg` 寫一則「這一輪沒有回答，原因是…」，`calls` 清空；`batch` 裡的人拿到這一則，`ask` 退出碼 1。agent 繼續活著，下一句照常（試）。
- **要不要自己重試、等多久**：兩個地方可以放。放在 `llm` 那支裡面（它自己等、自己重試，迴圈只看到成功或最後的失敗）——迴圈最簡單，推薦。或放在迴圈裡（失敗時 `fresh` 留著 true、睡一下再來）——proto8 agent-fsm 的冷卻是這種，好處是 `state` 看得到它在等什麼。
- **一直不回、也不報錯**：迴圈卡在第 21 行；期限要放在 `llm` 那支裡。卡著的期間別人照樣能 `say`（話進 inbox）、照樣讀得到 `state`（上一次寫的還在）——所以 11-25 定的「忙的時候也要答得出來」在這個寫法下不用另外開一條線。
- **回了一半斷掉**：整則丟掉，當成失敗。

### 4.7 使用者中途插話（第 8、14 行的先後）

- 照你的順序（先 `has_tool_call`、才 `has_prompt`）：插進來的話先待在 inbox；手上的工具呼叫全做完之後、**下一次問模型之前**加進 prompts。模型下一次回覆時就看得到它。
- 試過（`demo` 第 3 步，prompts 的實際順序）：`user: use slow 1` → `assistant: call slow 1` → `tool: slept 1` → `user: and one more thing` → `assistant: …`。
- 這也對得上你 10-27 那句「途中可能還會有使用者丟入新的prompt，所以又可以在其中進行擴充」。
- 另一種做法是一輪做完才收下一句（agent-sock-1202 現在這樣）。差在第 14 行多一個條件 `and #batch == 0`。選哪個是 [agent介面規劃-1204](agent介面規劃-1204.md) 題 1。

### 4.8 同時兩個人對它說話（第 7、17、27 行）

- **兩句同時到**：誰先誰後得有個定法，而且不能靠 agent 來排（它可能正卡著）。試驗的做法：說話的人自己取編號（時間加自己的 PID）、先寫暫存檔再改名，inbox 照名字排。
- **兩句進了同一輪**（第 17 行都進 `batch`）：模型只回一次，第 27 行把同一則回答交給兩個人（試：兩個 `ask` 拿到一模一樣的字）。回答裡混著兩個人的事；誰說的哪一句沒有記。
- 要一人一答，就是 4.7 的另一種做法。
- **兩隻迴圈跑在同一個夾上**：會互相搶 inbox。要一把鎖；試驗沒做（agent-sock-1202 有）。

### 4.9 順帶：另一隻 agent 當工具（第 11 行，不用改）

- 把那隻活著的 agent 的夾連進 `tools/`。第 11 行照舊：call 一個資料夾＝跑它的 `.aos/.meta/call`；那隻把自己的 `.meta/call` 擺成 `ask`，所以「call 它」就是「問它一句、等回答」（試：`demo` 第 6 步）。
- 對得上你 11-08 的話：「這個tool未必一定要是無LLM的程式，也可以是另一個agent」。
- 邊緣：兩隻互相當工具，A 等 B、B 等 A，兩邊都卡在第 11 行。要靠 4.5 的期限解。

## 5. 試過的

`~/.aos/scratch/ideas-1204/agent/demo/run.sh`（65 行 bash）跑一次約 4 秒，輸出留在 `~/.aos/scratch/ideas-1204/agent/demo/run-output.txt`。做法：

- `~/.aos/scratch/ideas-1204/agent/demo/aoslua.lua`（78 行）：一個很小的墊片，讓 Lua 5.4 把路徑當 table——讀＝get、賦值＝set、括號＝call（檔案就執行；資料夾就執行它的 `.aos/.meta/call`）。只做了直接形式的查找（`X/m`），沒做 `.aos/<介面>` 與 `.meta/index`。
- `~/.aos/scratch/ideas-1204/agent/demo/src/mini/.aos/.meta/call`（22 行）：第 2 節那段。`~/.aos/scratch/ideas-1204/agent/demo/src/agent/.aos/.meta/call`（56 行）：第 3 節那段，迴圈本身 31 行，跟上面只差三處——`next(self.inbox)` 寫成 `aos.first(inbox)`、`wait` 是每 0.05 秒看一次、`state` 寫成三行純文字。
- 假的模型 `src/agent/llm`（28 行 bash）、四支工具（其中 `upper` 是一個資料夾）、三個成員 `say`／`ask`／`ctl`（各 7～10 行 sh）。

看到的：

| 步 | 做了什麼 | 看到什麼 |
|---|---|---|
| 1 | `printf 'hello\nuse echo abc\nuse upper shout\n' \| call src/mini` | 三行回答印在 stdout；stdin 關了就結束，退出碼 0 |
| 2 | 在工作區裡 `call src/agent &` | 它自己在 `./.aos/agent/` 擺出夾與 `use` 連結，夾裡有 `say ask ctl state llm tools prompts`（`llm`、`tools` 是連回原始碼的連結）；`use/ask hello` 拿到回答；**`call use hello again` 也拿到回答**（`.meta/call` 連到 `ask`）；`cat use/state` 讀得到；問「what tools」時假模型讀的是 `tools/.aos/decl` |
| 3 | 一個人 `ask "use slow 1"`，0.4 秒後另一個人 `ask "and one more thing"` | 第二句排在工具結果之後、下一次問模型之前；兩個人拿到同一則回答 |
| 4 | 叫會失敗的工具、叫不存在的工具 | 模型拿到 `error: fail exited 3: boom`、`error: nosuch exited 127: no such tool`，那一輪照樣走完 |
| 5 | 讓假模型失敗（退出碼 7） | `ask` 印「(no answer: the model failed, exit 7: 404 endpoint not found)」、退出碼 1；下一句照常回答 |
| 6 | 第二隻 agent 的 `tools/peer` 連到第一隻的夾 | 第二隻的模型叫 `peer`，拿到第一隻的回答 |
| 7 | 工具跑到一半時 kill agent | agent 沒了、`.aos/proc` 走不進去、夾還在、工具還在跑；之後 `say` 退出碼 3 |
| 8 | `ctl stop` | 迴圈下一圈結束，退出碼 0，`.aos/proc` 拿掉了，prompts 還在 |

## 6. 沒做的、沒把握的

- 4.3 壓縮、4.4 取消、工具的期限、鎖：都沒有做進試驗，是推出來的。
- 墊片每做一次 get 都起一支 sh，慢得很；它只是讓 pseudo code 能原樣跑，不是做法的建議。沒有量任何數字。
- 「傳 table＝傳路徑」只對能循址的 table 成立。記憶體裡的 prompts 要怎麼交給 `llm`，試驗繞過去了（prompts 是真的夾）。
- `reply` 在 pseudo code 裡是一張表（`reply.text`、`reply.tool_calls`）；試驗裡是一段文字、`call 名字 參數` 開頭的行當成工具呼叫。真的模型回的是 JSON，一次可以要好幾個工具、各帶編號，`tool_msg` 要把編號帶回去——這層沒有試。
- 「`& break`＝回到迴圈頂」是我的讀法；字面上 `break` 是跳出 `while`。
- 第三個分支（問模型）是我補的，你的原文沒有。
