這夾是 12-17 的提案：讓 proto9/lib/agent 的本體不再往上、往旁邊 import 各擴充，改成各擴充自己登記；只是計畫，程式、規範、安裝、活樹都沒動。

# ext-register-1217：擴充自己登記

← [12-17](../README.md)

依據：使用者 12-17（公司）選項框選「先派 opus 寫提案」，題目是轉正 10b 留下的往上指的 import（[wf/progress.json](../../../../AGENTS/progress.json) 的 after-promote-fixes 第 6 條；[promote-1217 第 04 份](../promote-1217/04-批次與驗法.md)「第 10 批要理的：往上指的 import」）。

## 結論

1. **現在有八處 import 方向錯**：`agent.py` 拼 9 個擴充；`agentcalls`→`ecaclaude`、`agentext`→`ecalib`、`agenthelp`→`mailspool`、`agenthist` 與 `agenttalk`→`agentmedia`、`agentcompact`→eca 三支、`mailgatefree`→`ecalib`。promote-1217 列的另外兩處已經不在了。
2. **不只 import**：本體還直接 `self.` 叫了約 40 個擴充的方法（`self.wca_over()`、`self.screen_watch()`…），這也是「認得」。逐處列在 [01](01-現在的import.md)。
3. **做法（推薦，已裁照做）**：三件事一起做。
   - `agent.py` 留在最上面拼 `Agent`、管 `run()`。
   - 每個擴充在自己的模組寫一個常數 `PLUG`（一塊叫一個 plug；內容是名字、mixin、接哪些呼叫、help 的列、存的鍵、掛在哪些點）。
   - 本體只在十五個掛點照表叫，不寫死任何擴充的名字；`agent_plug.py` 讀表、照點叫。
4. **三處用簡單的辦法**：
   - 圖（`agentmedia`）認定是本體的下層。
   - mail 的 help 列由 mail 自己登記。
   - `mail_gate` 由入口拿 `screen_open` 傳下去。
5. **不採用**：依 `meta.json` 動態載入（mail、timer 每隻都有；ext add eca 是跑著才加的）；pluggy 之類的外掛套件（我們只要一張表加一個迴圈）。
6. **規範不用改就能做**，現在是沒照「Dependencies point one way」。「Importing a module does nothing」限制了做法：登記只能是常數，不能 import 時自己塞進表。規範補一句（第 8 題已裁）。
7. **驗法**：沿用 65 個呼叫與 check 系列，每批跟 HEAD 一行不差。加兩支只放暫存的腳本：
   - `static.py`：import 圖、self 呼叫、本體碰的擴充欄位三項清零，方法表只准搬家；
   - `checkplugs.sh`：每個 ext 的開關、全帶時的各級 help 與不認得的字、compact、image、wca、save.json（照位元組比）、mail_gate（含 `ecalib` 載不進來）、ctl stop 的三方、名字對不到。
   真 Claude Code 畫面與真 webchat 驗不到，留給窗口換版後做。
8. **七批**：備尺 → 頂與本體分開 → 呼叫與 help → 一輪、停、存 → ext 開關 → compact 與 claude、mail_gate → 文件。新模組四支（`agent_state.py`、`agent_plug.py`、`eca_ext.py`、`eca_claude_compact.py`），淨多約 100 行。

## 已裁

使用者 12-17（公司）裁了十四題，紀錄在 [07](07-待裁.md)。原話：「1,2,3,4,5,6,7,8,9都按照推薦。10~14.這塊的取名，建議用xxx_yyy隔開，然後都可以按照推薦。登記上去的一塊...還是用plug好了。然後11.這塊用agent_plug」

- 第 1～9 題照推薦：上面的結論就是裁定的做法；規範補一句（第 8 題）；現在就排（第 9 題）。
- 新模組：`agent_state.py`、`agent_plug.py`、`eca_ext.py`、`eca_claude_compact.py`。
- 登記上去的一塊叫 plug，常數 `PLUG`，註解與 README 都用 plug。
- 底線只套這次新開的模組，現有的檔名（`ecalib`、`agentext`…）不改名（窗口理解，未問）。
- 第 1 批的開工條件（名字定了）已滿足。

## 各檔

| 檔 | 一句話 |
|---|---|
| [01-現在的import](01-現在的import.md) | 八處 import 各用到哪些函式、為什麼；本體直接叫的擴充方法表；量過的事實 |
| [02-幾種改法](02-幾種改法.md) | 組裝上移、登記表、掛點、動態載入、往下搬五種，各解哪幾處與取捨；外面現成的 |
| [03-推薦的做法](03-推薦的做法.md) | 改完的分層、`PLUG` 的樣子、順序怎麼寫、`DOMS` 與 `read_levels`、十五個掛點（含 ctl stop 的兩段）、三處用往下搬 |
| [04-規範要不要改](04-規範要不要改.md) | 跟 impl／impl-py 哪幾條有關、不用改的、可補的一句、要跟著改的小 README |
| [05-驗法](05-驗法.md) | 沿用的腳本、新加的兩支、驗不到的、完工判準 |
| [06-施工分批](06-施工分批.md) | 七批各做什麼、解哪些、動哪些檔、比什麼；量、時間、風險 |
| [07-待裁](07-待裁.md) | 十四題的已裁紀錄（檔名照舊） |
| [08-新檔計畫](08-新檔計畫.md) | 四支新模組的一句話、依賴、行數；現有檔放不放得下；名字對不到時怎麼失敗 |

## 照審查改的（argon 額度用完，opus 代審）

- 必改 1：`agentsrc` 往上 import `agentext.read_levels`、靠常數 `DOMS`，原本漏看。改成 `read_levels` 搬進 `agentsrc`，頂層拼 `DOMS` 並給綁好它的 `load_source`（03、04、06 第 4 批）。
- 必改 2：ctl stop 有 compact、eca、timer 三方且有先後，拆成 `stopping_locked`（鎖內）與 `stopping`（關 sock 後）兩個掛點，先後照頂層 tuple（01、03、06）。
- 必改 3：本體還直接碰 `compacting`、`compact_ev`、`timer` 欄位；加 `status_lines`、`cwd_set` 兩個掛點，`static.py` 加欄位項（01、03、05）。
- 必改 4：順序一律用「排在誰後面」，`SAVED` 也是，save.json 照位元組比（03、05）。
- 必改 5：mail_gate 的 `screen_open` 原樣（延後 import、包 try）搬進入口，經 `mailgatetell` 傳兩層；第 5 批補 `mailgatetell`；`checkplugs` 補 `ecalib` 載不進來（03、05、06、07 第 6 題）。
- 必改 6：`checkplugs` 第 2 項補全帶時兩個父層的 help 與不認得的字（05）。
- 建議全收：01 補 compact→eca 的 self 呼叫、`row_here`／`word_here` 的 image、tools-call；07 第 2 題只講 `agent-src`；第 3 批補 compact 做到一半與 timer 跑著時的 ctl stop；名字對不到的訊息、返回碼、驗法寫進 08 與 05。03 超過 8 KB，新檔計畫拆成 08。

## 沒做的

- 沒動程式、規範、安裝、活樹；第一版由窗口交成 73808b678，這次照審查改的也沒 commit。日索引那一列沒加（給窗口加）。
- 沒寫 `static.py`、`checkplugs.sh`，也沒試假 `claude` 能不能開畫面；都排在第 0 批。
- 01 的數字是 12-17 HEAD（3748e492c）用 AST 掃的，掃法是暫時的一段 python，沒留檔。
