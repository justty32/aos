這檔是「tools call 調查」的 fable 設計稿：整體形狀、Q1～Q16 逐題答案、條文擬稿、替代方案、拍板題初稿、原型改動估計。

依據：[02-匯總](02-匯總.md)、三份蒐集、UA＝`proto9/user-advice/20261207-aos呼叫格式.md`（行號照我讀的當下，跟 02 寫的已經差了約 18 行）、AG＝`proto9/experiments/agent-1207/agent.py`、[before_shell 擬稿](../before_shell調查-1207/README.md)。全部是推薦與【擬】，沒有一條已定；規範檔、原型都沒動。

## 一、先結論

1. `tools call` 就是把「模型叫工具的那一步」開給外面的人叫：同一條路、同樣的順序（找工具 → 驗 inputSchema → before_tool → before_shell → 執行 → tool 事件），一步不少也不多。
2. 它不在 agent 的一輪裡：不等 agent 閒、busy 與 paused 時照樣叫得到、可以同時好幾個、不進 history、不算 done 的 `"tools"`、status 不變。
3. 「不等閒」不是選項，是必須：eca 的一輪就是 CLI 在叫工具的時候，等閒就自己卡住自己；一般 agent 的工具回頭叫 `tools call` 也一樣會卡（第三節 Q7）。
4. 返回碼只多一個數：**0＝工具跑了且成功；4＝工具跑了但失敗；其他非 0＝工具沒跑**。這樣 v0.1.0 第 5 條「其他非0：沒收下或沒做，可以再送」（UA L174）不用改字就還是對的。
5. 被 hook 擋算「沒跑」＝非 0，理由在 stdout；跟 before_received 被擋的寫法一樣（UA L241）。proto8「擋下不算 isError」不沿用。
6. 事件 JSON 多一欄 `"via"`（`"llm"`／`"call"`），hook 分得出是誰叫的；外面叫的 `"id"` 由 agent 自己編，不是 null（同時好幾個時要能把 before_tool 跟 tool 對起來）。
7. 取消不加新指令：走 `.sock` 的呼叫端把連線整個關掉就是取消。這台機器上試過，分得出「只關寫的那一半」與「整個關」（第八節）。另加 `tools ls -j` 給 aos-mcp 列整份 tooldef。

## 二、整體形狀

| 方案 | 做法 | 評估 |
|---|---|---|
| **A 同一條路（選這個）** | 外面叫的跟模型叫的用同一段程式、同樣的檢查與事件；只是不在一輪裡 | 守得住「經 agent」（約束 3）；eca 能用（約束 4）；原型的 `.sock` 本來就一條連線一條執行緒、叫工具時不拿鎖（F12），改動小 |
| B 偽造一輪 | 把呼叫包成一則 assistant calls 放進 history，讓 agent 在自己的一輪裡跑 | 要等閒，eca 卡死；模型看到一次不是它叫的呼叫；eca 的對話在 CLI 手上，agent 根本放不進去。不行 |
| C 直接叫 | 不經 agent，照 tooldef 直接起那支工具 | 不驗、不過 hook、沒有 `AOS_AGENT_SELF`。這件事現在就做得到（照呼叫格式叫那個路徑就是），不需要條文；不是這題要的 |

## 三、逐題設計

| # | 答案 | 理由（一行） |
|---|---|---|
| Q1 | `X agent tools call <名字>`，沒有別的旗標；切法跟 tools 其他子指令一樣 | 照 v0.1.4（UA L216～220）。名字 `call` AI 取的 |
| Q2 | 參數 JSON 只走 stdin，原樣交給工具；stdin 空的當 `{}`（AI 取的） | tooldef 第 2 條（UA L307）；argv 帶空白會被拆（呼叫格式第 7 條，UA L23） |
| Q3 | 全部照模型那條：找工具 → 讀 tooldef → 驗 → before_tool → before_shell → 執行 → tool 事件 | 約束 3；順序跟 before_shell 擬稿一樣 |
| Q4 | before_tool、before_shell、tool 都照發；事件 JSON 多 `"via"`；`"id"` 外面叫的由 agent 編 | 見下面「Q4 細節」 |
| Q5 | agent 的 cwd、agent 的 env＋`AOS_AGENT_SELF`；呼叫的人的 env、cwd 不帶 | 呼叫格式第 7 條「誰執行用誰的」（UA L24～25）、v0.1.11（UA L283） |
| Q6 | 0／4／其他非 0；stdout 是工具的 stdout 原樣 | 見下面「Q6 細節」 |
| Q7 | 不等閒、各跑各的，同時可以好幾個 | 見下面「Q7 細節」 |
| Q8 | paused 照叫；stopping 不收（非 0）；正在跑的在 `ctl stop` 時收掉、回 4 | 見下面「Q8 細節」 |
| Q9 | 不記 history | 見下面「Q9 細節」 |
| Q10 | 不算 done 的 `"tools"`，不影響 goal 的進展 | done 是一輪的事（UA L229）；eca 怎麼數留給 eca 規範 |
| Q11 | 逾時跟模型叫的同一個；呼叫端整個斷線＝取消；`ctl cancel` 不碰；`ctl stop` 收掉 | 見下面「Q11 細節」 |
| Q12 | `tools ls -j`：一行一份 tooldef JSON（送給模型的那份）；讀不到的那支不列、警告進 status | history ls 已有 `-j`（UA L188）；原型 `tooldefs()` 已經這樣組（AG 627）。旗標 AI 取的 |
| Q13 | 誰能對它 say 誰就能 call；要細管在 before_tool 的 hook 裡看 `"via"` | emit 的前例（UA L243）；不另設一套權限（約束 3） |
| Q14 | 只能叫 `tools add` 進來的，名字照 `tools ls` 印的 | 給路徑就是方案 C |
| Q15 | 原始碼 S 上沒有 call；`ls -j` 有 | 原始碼 v0.1.2 只能看（UA L140） |
| Q16 | status 不變（只有外面叫的在跑時，第一行還是 idle） | status 第一行講它自己的一輪（UA L182）；細看正在叫哪支「後續再說」（UA L183） |

### Q6 細節：返回碼

約束：v0.1.0 第 5 條把非 0 分成「3＝收下了還沒做完，不要重送」與「其他＝沒收下或沒做，可以再送」（UA L173～174）。工具跑了才失敗，兩句都不合：它做了，可能已經改了東西，不能叫人放心再送。所以至少要有一個數專門說「跑了但失敗」。

| 方案 | 內容 | 評估 |
|---|---|---|
| 甲 照傳 | 跑了＝工具自己的碼；沒跑＝agent 的碼 | 有前例（kernel procs，UA L69；v0.0.11 也承認「分不出是它自己還是被轉的那邊」，UA L49）。但工具回 1、2、3 時跟「沒跑」「argv 寫錯」「收下了還沒做完」分不開，第 5 條那句就不成立 |
| 乙 分類碼 | 0、1＝跑了但失敗、2＝呼叫的人寫錯、另一個＝被擋 | 分得最細，但占用 1 與 2：現有指令的 1 都是「沒做」、原型的 2 是 argv 寫錯，意思會打架 |
| 丙 只分 0／非 0 | 不加新碼 | 最省；「跑了但失敗」落在「其他非0：可以再送」，那句變成錯的，要改第 5 條的字；aos-mcp 也分不出該不該重試 |
| **丁 只多一個碼（推薦，乙的縮小版）** | 0／**4**／其他非 0 | 第 5 條原句不動；`tools call` 以外的指令都不受影響；tooldef 本來就只分 0 與非 0（UA L307），工具原本的碼不必傳出來 |

丁的細節（碼與字都是 AI 取的）：

| 情況 | 返回碼 | stdout |
|---|---|---|
| 工具跑了、回 0 | 0 | 工具的 stdout 原樣，不加東西 |
| 工具跑了、回非 0 | 4 | 工具的 stdout 原樣（工具原本的碼在 tool 事件的 `"exit"`，不印） |
| 工具逾時、被取消、`ctl stop` 時被收掉、走 `.sock` 的工具沒送收尾 | 4 | 工具已經印的，後面另起一行英文，例如 `tool "sh" timed out after 300s and was killed.` |
| 沒有這支工具、tooldef 讀不到 | 1 | `no tool named "raed"` |
| 參數不是 JSON 物件、驗不過 | 1 | `invalid arguments: /path: required` |
| 被 before_tool／before_shell 擋 | 1 | `blocked by the before_tool hook "guard": no rm -rf here`（後半是 hook 的 stdout） |
| agent 正在停 | 1 | `agent is stopping` |
| argv 寫錯 | 2（原型現有） | 用法說明 |

- 為什麼選 4：呼叫格式不保留任何數；原型已用 1、2、3、124～127、130，4 沒人用。
- 工具跑了但失敗時不加前綴：模型那條路的 `error (exit N): ` 是原型為了沒有返回碼可看的模型加的，外面的人有返回碼。
- **對 aos-mcp**：`isError = 返回碼 != 0`，文字就是 stdout。4 與 1 都是 isError，模型都看得到原因；aos-mcp 要不要把「沒有這支工具」改回協定錯誤，是它自己的事（寫在 eca 規範）。
- **被擋算不算失敗**：算。proto9 的說法一致——擋收話時「say／ask返回碼非0、理由在stdout」（UA L241）；原型模型那條路被擋也記 `ok: false`（AG 712）。proto8 回 `isError: false`，原因在蒐集裡查不到；這裡不沿用，aos-mcp 會回 isError。
- 沒收到收尾的 125（agent 自己當掉）分不出工具跑了沒有，照呼叫格式第 6 條原樣，不另外處理。

### Q7 細節：等不等閒

確認 02 的判斷，而且理由有兩個：

1. eca：agent 的一輪＝CLI 正在答的那段時間。CLI 叫 aos 工具 → aos-mcp → `tools call`。若要等 idle：idle 要等 CLI 答完，CLI 在等這支工具回來，兩邊互等，直到逾時。
2. 一般 agent 也一樣：它的工具可以靠 `AOS_AGENT_SELF` 回頭叫 `tools call`（用一支工具組合另一支）。那一輪正在等這支工具，等閒同樣卡死。

所以只能各跑各的。原型本來就這樣：`.sock` 每條連線一條執行緒（aoslib `serve`），叫工具時不拿鎖。代價：兩支工具可能同時動同一個東西，由工具自己處理（proto8 的 `parallel:false` 不搬，tooldef v0.1.0 沒有這個鍵）。帶 `-b` 的 hook 在叫它的那條執行緒裡跑，所以同一個 hook 可能同時跑兩份（AI 取的：不排隊，免得一個慢的 hook 卡住別的呼叫）。

### Q8 細節：paused、stopping

- paused 照叫（推薦）。pause 的條文是「在兩步之間停住…改history前先pause就安全」（UA L177），講的是它自己的一輪；外面叫的不動 history（Q9），不破壞這句。say、emit、history 在 paused 時也都照收。
- 若改成「等到 resume」：只能在 status 真的是 paused 時才等。只看「有人要求了 pause」會卡死——一輪裡正在跑的工具回頭叫 `tools call`，它等 resume，pause 又在等它跑完。
- stopping：不收新的（proc v0.1.3 第 2 條「開始停之後不收新的呼叫」，UA L127），返回碼 1。正在跑的：收掉工具、回 4、送完收尾再停（同一條，UA L125～126）。

### Q9 細節：history

不記。理由：
- llm 的格式要求 tool 那則帶 `"id"`「說是回哪一次呼叫」（UA L205）；外面叫的沒有 assistant 那則可以對，單獨一則 tool 很多模型不收。
- agent 正在一輪裡時，外面叫的會插在 assistant calls 與它的 tool 結果之間。
- eca 的對話在 CLI 手上，agent 本來就沒在記。
- 想讓模型知道的人，自己再 `history append` 或 `say` 一句就好，不用另加旗標。

留下的紀錄只有 tool 事件；要記帳就掛一個 notify hook。

### Q4 細節：事件 JSON

- 規範目前只定 `"agent"`（UA L226），其他欄位是原型自己的；before_shell 擬稿第一次寫明欄位。這版順便把 before_tool、tool 的欄位寫進條文（就是原型現有的 `name`、`args`、`id`、`ok`、`exit`、`result`，AG 710、722）。
- 多一欄 `"via"`：`"llm"`＝模型叫的，`"call"`＝外面叫的（欄名與值 AI 取的）。Q13「要細管就看來源」靠它。
- `"id"`：模型叫的是模型給的；外面叫的由 agent 自己編（外面叫的之間不重複）。不用 null：同時有兩個外面叫的叫同一支工具時，hook 要靠 id 把 before_tool 與 tool 對起來。不讓呼叫的人自己給 id（沒人需要）。
- 分不出「外面的誰」：`.sock` 上看不到呼叫的人是誰，這版不做。

### Q11 細節：逾時、取消

- 逾時：跟模型叫的同一個數（原型 300 秒；規範還沒有，是 I3 那題）。`tools call` 不加 `-t`：呼叫的人不想等就斷線。
- 取消：走 `.sock` 的呼叫端在回覆收完之前把連線**整個關掉**＝取消，agent 收掉那支工具（整個行程群），照樣發 tool 事件（`ok` 為 false）。aos-mcp 收到 `notifications/cancelled` 就是關掉那條連線。只關寫的那一半（stdin 送完）不算。
- 走 `.in/.out` 的沒有連線可關，取消不了，等逾時。
- `ctl cancel` 只丟一輪（UA L180），不碰外面叫的。

## 四、條文擬稿（全部【擬】）

版號 v0.1.13 是 AI 取的，進 UA 時照當時順序重編（UA 現在已經有一個定下來的 v0.1.12，L285；before_shell 擬稿也叫 v0.1.12）。

```
aos agent規範v0.1.13・執行中的本體（依呼叫格式v0.0.10；tools call）【擬】：
    tools call <名字>：外面的人經它叫它的一支工具。參數json走stdin（空的當 {}），原樣交給工具。
        跟模型叫的走同一條路：找工具 → 驗inputSchema（v0.1.4）→ before_tool（v0.1.5）→ before_shell（v0.1.12）→ 執行 → tool事件。一步不少，也不多。
            env、cwd、逾時都跟模型叫的一樣（v0.1.4的AOS_AGENT_SELF、v0.1.11的cwd）；呼叫的人的env、cwd不帶。
            只能叫tools add進來的，名字照tools ls印的。
        返回碼與stdout：
            0：工具跑了，它回0。stdout就是工具的stdout，原樣，不加東西。
            4：工具跑了，但失敗（它回非0、逾時、跑到一半被收掉）。stdout是工具已經印的；是agent收掉的，後面另起一行用英文說明。
               它可能已經做了一部分，要不要再送看那支工具。
            其他非0：工具沒跑（沒有這支、參數不是json物件、驗不過、被hook擋、agent正在停）。stdout用英文說明原因；被擋的寫出是哪個hook，後面接它的理由。可以再送（v0.1.0第5條）。
        跟它自己的一輪各跑各的：不等它閒，busy、paused時照樣叫得到，同時可以有好幾個。
            不進history，不算進done的 "tools"，status不變。ctl cancel只丟一輪，不碰外面叫的。
            stopping時不收（返回碼非0）；正在跑的收掉，照上面回4。
        取消：走.sock的，呼叫的人在回覆收完之前把連線整個關掉，agent就收掉那支工具，照樣發tool事件。走.in/.out的取消不了。
        誰能對它say，誰就能call（同v0.1.6的emit）；要細管，在before_tool的hook裡看 "via"。
    before_tool、before_shell、tool的事件JSON，除了 "agent" 還帶：
        "name": 工具名、"args": 參數、"id": 這次呼叫的id、"via": "llm"（模型叫的）或 "call"（外面叫的）。
        tool再多帶 "ok": 成功與否、"exit": 工具的返回碼、"result": 結果文字。
        外面叫的，id由agent自己編，外面叫的之間不重複。
    tools ls -j：一行一份tooldef的json，就是送給模型的那份（name是登記的名字，description是 --desc 蓋過的）。讀不到的那支不列，警告寫進status。
    原始碼上沒有call（原始碼v0.1.2只能看）；S agent tools ls -j 有。
```

要跟著動的現有條文（各一行，都是【擬】）：

1. v0.1.0 第 5 條（UA L173 與 L174 之間）加一行：`返回碼4：只用在tools call（v0.1.13）：工具跑了但失敗，可能已經做了一部分。` L174「其他非0…」不動。
2. v0.1.5（UA L241）「擋工具時，理由當這次呼叫的結果回給模型（跟參數驗不過一樣）」後面加：`；外面叫的（v0.1.13）回給呼叫的人，返回碼非0`。v0.1.4（UA L221）驗不過那句同樣。
3. before_shell 擬稿：事件 JSON 加 `"via"`；「當這次呼叫的結果回給模型」同第 2 點加半句。順序、`"id"` 都相容，不用改。
4. v0.1.5 的事件清單（UA L229～230）不用改字：「tool（叫完一支工具）」「before_tool（叫工具之前）」對外面叫的照樣成立。
5. `proto9/spec/tool.md` 之後照這版補一段（不是條文）。

例子：

```
$ echo '{"command": "ls"}' | aoscall X agent tools call sh     → 印 ls 的結果，返回碼 0
$ echo '{"command": "false"}' | aoscall X agent tools call sh  → 印工具印的，返回碼 4
$ echo '{"cmd": "ls"}' | aoscall X agent tools call sh         → invalid arguments: …，返回碼 1
```

before_tool 的 hook 收到：`{"agent": "/…/procs/3", "name": "sh", "args": {"command": "ls"}, "id": "x1", "via": "call"}`

## 五、替代方案

| 選擇點 | 推薦 | 替代 | 替代的後果 |
|---|---|---|---|
| 返回碼 | 丁：0／4／其他 | 甲 照傳 | 工具的碼看得到；工具回 1、2、3 時跟「沒跑」分不開，第 5 條對 tools call 不成立，要寫明例外 |
| | | 丙 只分 0／非 0 | 不加新碼；第 5 條「其他非0：可以再送」要改字（加「tools call 除外」） |
| | | 丁＋被擋另給一個碼（例如 5） | aos-mcp 可以照 proto8 把擋下回成不是 isError；多一個碼 |
| | | 丁＋失敗時最後多印一行 `(exit N)` | 呼叫的人拿得到工具原本的碼；stdout 不再是原樣 |
| paused | 照叫 | status 是 paused 時等到 resume | pause 對外面叫的也有效（eca 上 pause 才擋得住 CLI 叫 aos 工具）；呼叫的人會一直等，要加 `-t` |
| | | 拒絕（返回碼 1） | 不會卡；eca 的模型會看到一串錯誤，可能一直重試 |
| history | 不記 | 記一則（標外面叫的） | 模型下次看得到；要新定一種「不是回某次呼叫」的 tool 則，llm 小殼都要跟著改；eca 上做不到 |
| | | `--record` 才記 | 同上，只是預設不記；多一個旗標 |
| 事件來源 | `"via"`＋agent 編的 id | 不分、id 為 null | 條文少兩行；hook 沒辦法只管外面叫的，同時幾個呼叫對不起來 |
| | | 讓呼叫的人給 `--id` | aos-mcp 可以把 JSON-RPC 的 id 傳進 hook；目前沒人用 |
| 取消 | 斷線＝取消 | 另加 `tools cancel <id>` | `.in/.out` 也能取消；`tools call` 要先印 id，stdout 就不是工具的原樣了 |
| | | 不做取消 | 最省；aos-mcp 收到 cancelled 只能放著等逾時（300 秒） |
| 帶 `-b` 的 hook 同時跑 | 不排隊 | 一次一個（proto8 的做法） | hook 不用管同時；一個慢的 hook 會卡住所有呼叫 |
| 列工具 | `tools ls -j` | aos-mcp 自己 `ls` 再逐支 `get` | 不加旗標；N 支工具要 N+1 次呼叫，中間清單變了會對不上 |

## 六、拍板題初稿（4 題）

**第 1 題　`tools call` 的返回碼怎麼分**
- 甲【推薦】0＝工具成功；4＝工具跑了但失敗；其他非 0＝工具沒跑（找不到、驗不過、被 hook 擋、正在停）。現有「其他非0＝可以再送」那句不用改。
- 乙　照傳工具自己的碼（跟 kernel procs 一樣）。工具回 1、2、3 時跟 agent 自己的碼分不開。
- 丙　只分 0 與非 0。「可以再送」那句要加例外。
- 三個方案下，被 hook 擋都是非 0（aos-mcp 回 isError）；proto8 是「擋下不算錯」。要維持 proto8 的做法請另外說。

**第 2 題　agent 在 paused 時，外面叫工具**
- 甲【推薦】照叫。pause 管的是它自己的一輪；外面叫的不動 history。
- 乙　等到 resume 才跑（只在 status 是 paused 時等）。pause 變成「連外面叫的也停」；呼叫的人會一直等。
- 丙　拒絕（返回碼非 0）。

**第 3 題　外面叫的要不要記進 history**
- 甲【推薦】不記；只發 tool 事件。要讓模型知道的人自己 `history append`。
- 乙　記一則標「外面叫的」。llm 的格式要多一種則；eca 上做不到。
- 丙　預設不記，`--record` 才記。

**第 4 題　hook 要不要分得出「模型叫的」與「外面叫的」**
- 甲【推薦】事件 JSON 多 `"via": "llm"`／`"call"`；順便把 before_tool、tool 的欄位（`name`、`args`、`id`、`ok`、`exit`、`result`）寫進條文。
- 乙　不分；欄位照舊不寫進條文。

**不問、但要讓你知道的**：`tools call` 不等 agent 閒，跟它自己的一輪同時跑。理由是 eca 的一輪就是 CLI 在叫工具的時候，等閒會自己卡住自己（第三節 Q7）。

**不問，AI 取的（做了會報）**：名字 `call`、stdin 空當 `{}`、數字 4、失敗說明的字句、`"via"` 的欄名與值、外面叫的 id 由 agent 編、斷線＝取消、`tools ls -j`、stopping 不收、不算 done 的 `"tools"`、status 不變、只能叫登記過的、原始碼上沒有 call、誰能 say 誰就能 call、版號 v0.1.13。

## 七、原型改動估計（只估，沒動）

| 檔 | 位置 | 改什麼 | 約幾行 |
|---|---|---|---|
| agent.py | `run_tool`（AG 697） | 簽名改成收 `cancel`、`via`、要不要記數；回傳多一個「跑了沒」；事件帶 `"via"`；模型那條的行為不變 | 20 |
| agent.py | `h_tools`（AG 1160） | 加 `call`：讀 stdin、解 JSON、編 id、stopping 就拒絕、叫 `run_tool`、把結果對成 0／4／1；加 `ls -j` | 40 |
| agent.py | `stop`（AG 759） | 把外面叫的 cancel 都設起來（工具的行程已經在 `self.children`，`kill_children` 收得到） | 8 |
| agent.py | `h_agent`、原始碼那邊的 tools | 原始碼上 `call` 拒絕、`ls -j` 放行 | 6 |
| aoslib.py | `serve` 的 `one`（L550） | 讓 handler 拿得到「對方整個關了」：一條小執行緒 poll 那條連線，見到 POLLHUP 就設一個 Event | 25 |

合計約 100 行。新測試（run.sh，約 25 個）：成功、工具回非 0→4、逾時→4、找不到、參數不是 JSON、驗不過、被 before_tool 擋、stopping 拒絕、busy 時叫得到、paused 時叫得到、工具裡回頭叫 `tools call` 不卡、同時兩個、斷線取消（工具被收掉、有 tool 事件）、`ctl stop` 時正在跑的回 4 且有收尾、`ctl cancel` 不影響、history 沒多、done 的 `"tools"` 沒多、事件的 `"via"` 與 `"id"`、`ls -j`、S 上 `call` 被拒。

## 八、證據不足

- **版號**：UA L285 已有定下來的 v0.1.12（goal 的 N、chat 的返回碼、ctl stop 時的 listen），before_shell 擬稿也叫 v0.1.12。兩份擬稿進 UA 時都要重編。
- **斷線＝取消**：我在這台機器（Linux 6.6，WSL2）用 Python 試了一次 AF_UNIX stream：對方只關寫的那一半，poll 得到 POLLIN＋POLLRDHUP、沒有 POLLHUP；對方整個關掉才有 POLLHUP。只試了這一台、直接連的情況。經 `kernel procs` 轉發時（kernel 在中間），斷線傳不傳得過去沒試；原型的 aoscall 被殺時連線會不會整個關也沒試。
- **proto8 為什麼把「被擋」當成不是 isError**：蒐集裡只有事實、沒有原因。可能跟 CLI 怎麼顯示錯誤有關，不知道。
- **Claude Code 收到 isError 會怎麼做**（重試幾次、怎麼顯示）：沒查。影響第 2 題的丙。
- **eca**：eca 的 pause 怎麼做、done 的 `"tools"` 怎麼數，eca 規範還沒寫；第 2 題乙「eca 上 pause 才擋得住」是推想。
- **業界那份全憑記憶**；MCP 驗不過該回協定錯誤還是 isError，各實作不一。
- **沒處理的**：工具逾時能不能改（I3）、proto8 的 `parallel:false`、工具輸出沒有上限、走 `.sock` 的工具拿不到 env 與 cwd（洞 43）——模型那條路也一樣，這版不比它多也不比它少。
- 原型沒改、沒跑；第七節的行數是照程式讀出來估的。
