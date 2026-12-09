# tonight-rulings（11-10 深夜）：總整合後的八題與一個代定，使用者答了

← [11-10](../README.md)｜條文：[C-86](../../../../proto8/docs/CONCEPTS/01-設計理念/11-C-86.md)、[C-90](../../../../proto8/docs/CONCEPTS/05-agent/06-C-90～C-92-self一家與goal.md)、[C-92](../../../../proto8/docs/CONCEPTS/05-agent/06-C-90～C-92-self一家與goal.md)

[總整合](../tonight/README.md)跑完攤出八題＋一個代定，使用者回來一次答完。這份只留原話、決定、結論。

## 頂層攤的題（整理）

1. 範本預設 15 支工具說明約 7600 tokens，4096 context 的小模型裝不下（少登記或說明再瘦）。
2. `self_tools` 的 `ls` 一次吐約 12 KB（每支附整份說明），要不要預設只列名字加一句說明。
3. hook「改結果」預設要不要開（現在每個 hook 要自己設 `change`）。
4. 人的預設 stack 是不是 `~/.stack`（信箱用，現可用 `$AOS_MY_STACK` 換）。
5. `agent_def new` 會把範本的 `tests/` 一起抄（agent-fsm 200 KB 中 tests 佔 76 KB），要不要略過。
6. cli-sweep Q1 確認句。
7. `aos-clock register` 寫法與「aos-yyy-zzz 等於 aos-yyy zzz」通則衝突（aos-clock 後面直接接時鐘檔）。
8. 條文 C-42 續、C-52 例外 ⑧ 沒跟上舊 `agents` 拿掉。

另列代定：self_history 的摘要那則訊息身分預設是 user。

## 使用者原話（逐字）

「我回來了。1.小模型裝不下說明，那就是去把lm studio那邊調整一下。真的裝不下的，那就代表這個小模型不適合aos體系，或是只能作爲普通的aos函數。2.好，有需要的再自己去看細項。3.幫我改成預設是開，選項名稱這塊，可以參考c#或java的hook那樣。4.改$AOS_LINUX_USER_STACK。5.啊？範本不該有tests。有的話就跟着抄。6.細說。7.不衝突，要用的人要自己分辨，這很容易分辨的。程式實作上也就自然而然。8.改。self_history的摘要這塊，身份可以是user，只是內容這塊希望能符合特定格式，比如我們現有的error那樣，就aos:...。」

後來兩次補答：

- hook 選項名（看過 A／B 對照表後）：「hook這塊，主要走A, 但filter改condition。」
- memory_write（三句依序）：「等等，等等，我還在思考memory_write。我先說說問題：爲何我不能{op:add, path:notes/bob.md, description:introduce about bob}?，我希望可以。然後memory write先這樣就好。」→「bob.md還不在，默認不建空檔，除非加上flag」→（問檔不在又沒帶旗標怎麼辦）「報錯」

## 決定與結論

| 題 | 結論 | commit |
|---|---|---|
| 1 | 不改程式。口徑：說明裝不下＝先去 LM Studio 把 context 調大；真的裝不下，那個模型就不適合當 aos agent，只能當普通 aos 函數用 | — |
| 2 | `aos-tools ls -b/--brief`：一行一支「名 TAB 說明第一句」；`self_tools {"op":"ls"}` 預設走它，`long` 照舊、細項用 `get`。範本 15 支實量 38 143 → 1 311 字元 | `ff640132f` |
| 3 | hook 改結果預設開；不能改的事件或不等的 hook 自然不看回話、不報錯 | `60c4ad792` |
| 3 續 | 選項改名（A＋condition）：on→event、exec→handler、match→condition、change→intercept、wait→async（意思反過來）、on_fail→on_error；事件 before_queue／after_queue／before_tool／after_tool。不留舊名 | `e649ea2cb` |
| 4 | `AOS_MY_STACK` 改名 `AOS_LINUX_USER_STACK`，預設 `~/.stack` 照舊 | `284a401bb` |
| 5 | 範本的 tests 搬到 `templates/tests/<範本名>/`（agent-fsm、reviewer、judge-llm 三夾；eca-claude、daemon-root 本來就沒有），`cp -r` 與 `agent_def new` 照舊整夾抄；照抄段的 `rm -rf agents/*/tests` 拿掉 | 見 git log |
| 6 | 細說交給 cli-sweep 那隊（10d） | — |
| 7 | `aos-clock register …` 等同 `aos-clock-register …`；時鐘檔真叫 register 的寫 `./register` | `b7c8e8e10` |
| 8 | self_history 摘要：角色照舊預設 user，內容固定 `aos: summary (lines A-B, N messages): 摘要`（`set` 不套） | `b88d00129` |
| 8 | 條文跟上：C-42 續兩處、C-52 ⑤ 前言、⑧ 標已消（11-06 K-4 起就不轉印）、N-63、條號表；同類順手：agent-fsm `llm.json` 鍵 `endpoint`→`model`（C-42 binding 段、P-23～P-26、P-43 續）、`aos-agent llm show`→`ls`＋`rm`（P-43 續、P-15）。都是加 11-10 深夜註、原句原話全留 | `fff78736b` |
| memory_write | add 不給 value：檔在＝只補指示牌；檔不在＝NodeMissing；帶 `"create": true`＝建空檔再補。代定 D19～D22 在 [json-memory/05](../json-memory/05-步驟與代定.md) | `060605627` |

**代定**（隊長定的，可翻案）：

- 題 2：旗標叫 `-b/--brief`；第一句切在「句點＋空白＋大寫字母」，所以 `e.g.` 不會被切；沒說明印 `-`；`-b` 跟 `-l`／`--json` 擇一。
- 題 3：明寫 change:true 又不等的 hook 不報錯（改名後就是 intercept:true＋async:true）。
- 題 8：摘要的固定形狀 `aos: summary (lines A-B, N messages): TEXT`，比照錯誤行「名字: 種類: 內容」那種一眼分得出是系統寫的；只有一則時寫 `(lines 3-3, 1 message)`。

實際長相（試驗場跑 `aos-agent history -t ann summarize 2-4 "…"` 後 `ls`）：

```
2	user	aos: summary (lines 2-4, 3 messages): User asked the time again; it was 13:32Z.
```

## 第二批（11-10 深夜，頂層用選項框問）

使用者的答（選項＝選了哪一個；自填的逐字）：

1. 時鐘登記殘留（agent 走了、它登記的格寄不到每次 warning；選項：不清自行承擔／清道夫順手清／ctl rm 時一起清）——自填：「時鐘本身會每隔一定的cycle檢查自身。」
2. `aos-clock-register` 要不要也收 `-d D`（daemon 的 stack，當成 `D/clock`）——選「加 -d」。
3. `agents_children`／`agents_ctl` 的 `ls` 一列約 400 字元——選「改短版（推薦）」。
4. eca 第一次在新資料夾開畫面，claude 停在「信不信任這個資料夾」選單、aos 把題目打進去就把畫面關了——選「aos 偵測後報錯」。
5. 維持現況、不用做的四題：say／summarize／mailbox send／clock-register add 的話後不解析旗標；self_tools／self_hook 的 path_json 不加 `$` 以外的短寫法；工具失敗時附給腦的 stderr 尾巴不處理；after_queue hook 讓 agent 停下後那封信晾著不補。

| 題 | 結論 | commit |
|---|---|---|
| 1 | `aos-clock` 每 `check_every`（登記表頂層鍵，預設 100）個 cycle 檢查一次，箱子資料夾已不在的格拿掉、各一行 warning；詳見 [clock-letters 02](../clock-letters/02-自我檢查與-d.md) | `173deaf11` |
| 2 | `aos-clock-register` 收 `-d D`（＝`D/clock`），優先 `-c` > `-d` > `$AOS_CLOCK`，`-c` 和 `-d` 同給報錯；工具 clock_register 多 `daemon`；詳見 [clock-letters 02](../clock-letters/02-自我檢查與-d.md#2--d) | `90a778b5b` |
| 3 | `agents_ctl` ls 預設＝`ctl ls` 短文字表（NAME STATE WORKSPACE QUEUED REASON），`long`＝`-l`、新鍵 `json`＝`--json`（照「參數一對一」）；`agents_children` ls 預設一行一隻同欄位＋末行 `children N/MAX`，`long`＝舊的 JSON。實量（真 daemon 測試，mom＋kid）：ctl 539→112 字元、children 一隻 305→57。代定：children 排隊中那隻印 `NAME queued - - letter L`；ctl 的 `long`＋`json` 同給照下層（json 為準） | `4f9f8ffa5` |
| 4 | 畫面那條路（`cli_session.live`，aos-eca-turn 與 claude 工具共用）貼題目前先看畫面：claude 停在信任資料夾選單＝`TrustMissing`、不貼（信留著、不記冷卻），訊息叫人 attach 自己選或照抄 `cd <ws> && claude`；不替人按、不關畫面。認法見下 | `f160f5fb4` |
| 5 | 四題維持現況，不動 | — |

**題 4 細節**
- 實拍（haiku、scratch 全新資料夾，只開不打字）：claude 的選單是「Quick safety check: Is this a project you created or one you trust? …」，選項「❯ No, exit」「Yes, I trust this folder」、「Enter to confirm · Esc to cancel」——**預設是 No, exit**，所以以前貼題目＋Enter＝選了離開、畫面關掉。
- 認法（耐小改字）：畫面最後 30 行有 trust 這個字，而且有一行像選項（前面可有 ❯／›／>、「1.」）寫 `no … exit` 或 `yes … trust`；認不出＝照舊貼。舊版「Do you trust the files in this folder? 1. Yes, proceed 2. No, exit」也認得。
- 真驗：同一資料夾經 `cli_session.start`＋`live` 跑一次＝`cli_session: error: TrustMissing claude on the screen is waiting at its trust-this-folder prompt for <ws>; nothing was typed. …`，畫面還在、沒打字；收掉後 `~/.claude.json` 沒有這個資料夾（沒替人信任）。
- codex（v0.167.0）實拍：新資料夾直接到輸入框、沒有信任選單——只記錄、不做（檢查只對 kind＝claude）。
- 代定：代號 `TrustMissing`；不關畫面（人 attach 就能直接選）；非互動路（`claude -p`）不經選單、不檢查；人用 `aos-agent open` 開畫面時自己看得到選單，不另提醒。


## 第三批（11-10 深夜）

使用者（逐字）：「self_tools ls，應該默認是給出短板，然後用-l才是給長版。history summary那塊，或許可以稍微美化一下？我記得不是有人用[aos]啥的，後面還會追加，比如[aos] warning: ....，或是[aos] summary: ...，哪個的token消耗比較少，然後人類又比較好讀？」

頂層答：token 只差一兩個、方括號人比較好讀；列出 aos 自己塞進對話的文字四種各寫各的，建議統一成 `[aos] 種類: 內容`，問 1 摘要改 `[aos] summary: …` 可以嗎、2 要不要一起統一。使用者：「1.可以。2.好，統一。對了，其他我記得還有一些地方也是有短版長版之分的，也幫我改成默認都短板吧。然後lmstudio那邊幫我調整context長度。」（LM Studio 那句別隊做。）

### 項 A：aos 塞進對話的文字統一成 `[aos] 種類: 內容`

共用小函式 `py/aos_flags.py` 的 `aos_note(kind, text)`；種類登記在同檔 `NOTE_KINDS`，新種類加在那裡（不在表上＝ValueError）。

| 種類 | 位置 | 以前 | 現在 |
|---|---|---|---|
| summary | `cmd/aos-agent/aos_agent/history.py`（summarize） | `aos: summary (lines 2-4, 3 messages): 摘要` | `[aos] summary: lines 2-4, 3 messages. 摘要`；一則＝`line 3, 1 message.` |
| session | `cmd/aos-eca/bin/aos-eca-turn`（換新對話的開場，兩種） | `[aos: this conversation continues in a new session …]`（整段包在方括號裡） | `[aos] session: this conversation continues in a new session …`（不再有結尾 `]`） |
| clock | `py/aos_clock_register.py`（信的 content） | `TEXT (clock cycle 30)` | `[aos] clock: cycle 30. TEXT`（信的 `title`／`what` 等信箱欄位不動） |
| hook | `templates/agent-fsm/act.py`、`cmd/aos-mcp/bin/aos-mcp`（before_tool 攔下、hook 沒印東西時） | `(tool NAME blocked by hook HOOK)` | `[aos] hook: tool NAME blocked by hook HOOK.` |
| tool | `templates/agent-fsm/act.py`（工具逾時、退非 0 時附在結果後） | `(tool X timed out (5 s); its process group was killed)`、`(tool X exit code 3)`、`stderr (last 2048 bytes at most):` | `[aos] tool: X timed out after 5 s; its process group was killed.`、`[aos] tool: X exit code 3.`、`[aos] tool: X stderr (last 2048 bytes at most):` |
| tool | `cmd/aos-mcp/bin/aos-mcp`（失敗時的 stderr 尾巴） | `stderr (last N bytes at most):` | `[aos] tool: X stderr (last N bytes at most):` |
| warning | `templates/agent-fsm/brain.py`（system 裡，知識庫讀不到） | `Knowledge base is not available right now: 原因` | `[aos] warning: knowledge base is not available right now: 原因` |
| knowledge | `templates/agent-fsm/brain.py`、`cmd/aos-mcp/bin/aos-mcp`（system／instructions 裡的知識庫根開頭） | `Knowledge base root (from tool X; call it for more):` | `[aos] knowledge: root of the knowledge base (from tool X; call it for more):` |

**拿不準、先不動**：

- 錯誤行格式的（`act: error: ToolUnknown …`、`act: error: ArgumentsBad …`、aos-mcp 逾時與空輸出的 `aos-mcp: error: CommandFailed …`）：照交代不動。
- 工具自己的輸出：shell／run_python 最後一行 `[exit code N]`、shell 的 `[output too long; kept the last …]`：是工具結果的一部分。
- eca 開場後面附的紀錄本體：每則 `[user] …`／`[assistant] …`、省略行 `[... N earlier messages left out ...]`。那是紀錄的排版，不是 aos 對腦說的話。
- 時鐘信的 `title`（`clock cycle N: NAME`）：那是信箱欄位（aos-mailbox 讀），不進對話。
- 信箱壞信、hook 丟信寫的 `mailbox_warning.txt`：寫檔給人看，不進對話。

**代定**：種類名（summary、session、clock、hook、tool、warning、knowledge）；括號資訊改成句子開頭的短語、句點收尾；只有一則的摘要寫 `line 3, 1 message.`；知識庫根多一個種類 `knowledge`（頂層例子沒列，是 aos 放進 system 的話，所以一起改）。

### 項 B：有短版／長版之分的，預設都是短版

| 指令／工具 | 以前預設 | 現在預設 | 長版 | commit |
|---|---|---|---|---|
| `aos-tools ls`、`aos-agent tools ls` | 名 TAB 種類 TAB 路徑 | 名 TAB 說明第一句 | `-l`（名、種類、路徑、FROM、STORED、ENV；原本的預設三欄併進來）；`--json` 照舊完整；`-b/--brief` 拿掉 | `25f83f0d9` |
| `self_tools` ls | 叫 `ls -b` | 叫 `ls` | `"long": true` | `25f83f0d9` |
| `aos-agent history ls`、`self_history` ls | 每則全文 | 每則內容截 200 字、結尾 `…` | `-l/--long`、`"long": true`（`-l` 跟 `-j` 擇一） | 見 git log |
| `aos-agent ctl ls`、`hook ls`、`llm ls`、`ctl state`、self_state、self_hook／self_llm ls、`aos-mailbox peek`、memory_read | 本來就是短版 | — | 各自的 `-l`／`-j`／`long`／`max_bytes` | 不動 |
| `aos-clock-register ls`、`aos-daemon-ctl ls` | 一列一行，沒有短長之分 | — | `-j` | 不硬加 |
| `aos-tools get` | 一支工具的完整 JSON（就是看細項用的） | — | — | 不動 |

**代定**：`ctl state tools` 跟著改成印名字加一句說明，要路徑用 `tools ls -l`；history ls 截 200 字（跟 `ctl state history` 同），不預設只印最後幾則。

**拿不準、先不動**：`agents_children` 的 `"long": true` 是 JSON，`agents_ctl` 的 `"long": true` 是多幾欄文字（JSON 另用 `"json": true`），兩支口徑不一，是今晚另一隊照使用者裁定改的；`lib/base/ls` 預設回 JSON、每項帶大小時間，偏長（通用工具包那區）；`lib/aos/defs ls` 每個定義附整張工具表，但那是給程式吃的 JSON（review_round 在用）。

## 第四批（11-10 深夜，最後一輪）

使用者（逐字）：

- 「memory_read/write感覺應該改名爲knowledge_read/write」；頂層列範圍表（七項：工具、包、周邊 export／sync、環境變數、定義裡的 `_memory.json`、錯誤代號、fsm 啟動參數）問有沒有不想改的：「都改，照這個範圍排進最後一輪」。
- 頂層問列表長短四題（1 `agents_children` 的長版改成跟 `agents_ctl` 一樣；2 基礎工具 `ls` 預設只列名字與類型；3 `defs ls` 不動；4 `aos-agent history ls` 預設只印最後幾則）：「1.好。2.好。3.好。3.好。」（第二個 3 頂層讀成第 4 題，已向使用者說明這個讀法。）

決定：

- memory 整家改名 knowledge：`memory_read`／`memory_write`→`knowledge_read`／`knowledge_write`、包 `memory`→`knowledge`、`memory_export`／`memory_sync`→`knowledge_export`／`knowledge_sync`、`AOS_MEMORY`→`AOS_KNOWLEDGE`、`_memory.json`→`_knowledge.json`、`MemoryMissing`→`KnowledgeMissing`、`--memory`→`--knowledge`；共用模組、測試、假腦劇本、知識節點、文件、code map 一起改；條文只加「11-10 改名」註；不留舊名；repo 外的 `~/.cache/aos-mcp-aos/tools.json` 不動、給使用者照抄指令。
- 列表：`agents_children` 的 `long`＝多幾欄文字、`json` 才是 JSON；`lib/base/ls` 預設名字＋類型一行一項、細項 `long`、JSON `json`；`defs ls` 不動；`history ls` 預設最後 20 則（N＝20 頂層代定）、省略了幾則講一句、要全部另帶旗標。

施工結果：見本夾 knowledge 改名與列表長短四項兩份結果檔（施工中）。

## llm_http 金鑰變數沒設就照打（11-10 深夜）

背景：使用者試驗場的 llm kernel 走 LiteLLM 端點（`--key-env LITELLM_KEY`），他的 proxy 沒設金鑰，`llm_http` 卻因 `LITELLM_KEY` 沒設直接 `EndpointFailed`、agent BrainFailed 停下；照說明 export 時把中文佔位字原樣貼進去，又得到誤導的 `bad url … 'latin-1' codec can't encode`（網址沒壞，壞的是金鑰）。

使用者（逐字）：「改成變數沒設就不帶金鑰照打」

決定與改動（`lib/base/llm_http`）：

- `--key-env NAME`：`NAME` 沒設或空字串＝不帶 Authorization 照打，不報錯、不印 warning。
- 端點回 401／403 時錯誤行才提金鑰：沒帶金鑰＝`EndpointFailed HTTP 401 (the endpoint refused the request and may need a key: environment variable NAME (--key-env) is not set): …`；帶了被拒＝`(the endpoint refused the key from NAME)`；其他狀態碼不提。
- 金鑰值含標頭放不下的字（非 ASCII、空白、控制字；只收可見 ASCII 0x21～0x7e）＝送出前擋下 `KeyBad environment variable NAME (--key-env) has characters an HTTP header cannot carry (non-ASCII, space or control); value not shown`，不印值；「bad url」只剩網址真的壞時才出。
- `llm_forward`、`llm_fake` 不碰金鑰，不用改。新測試 `lib/base/llm_http/tests/test_llm_http.py`（本機假端點看收到的標頭）；tooldef、help、kernel／aos-llm-kernel 文件、root 範例 README、litellm 小定義描述跟著改（「LiteLLM 沒驗證也要 export 任意非空值」那句作廢）。
