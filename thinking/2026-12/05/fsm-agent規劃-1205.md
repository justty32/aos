proto9 fsm agent 的重新規劃（fable，線 fsm-plan-1205）：一支約 170 行的普通 proc 照 `fsm.json` 走，每一格都是外面能 call 的小程式（對話進、對話出、結束碼選下一格），跑的時候不寫檔；有一題衝突要使用者裁。

# fsm agent 規劃（12-05 傍晚，家機）

← 原話：[介面表示規範-1205](介面表示規範-1205.md) 第 70、71 段｜第一版試玩組：[try-1205](../../../proto9/archive/experiments/try-1205/README.md)｜介面模組：[iface-modules-1205](../../../proto9/archive/experiments/iface-modules-1205/README.md)

我自己推的標【擬】。丟棄式原型在家機 `~/.aos/scratch/fsm-plan-1205/proto/`（不在 repo），下面的數字都是它用假模型實跑量的。

## 使用者原話（12-05 傍晚，逐字，依序）

1. 「幫我弄一套從root kernel，普通kernel，到fsm agent的吧。對了，順便弄一個llm kernel，讓fsm agent接上。」
2. 「有參照proto8的agent fsm做嗎，相關界面，dlc都有上」
3. 「1.好。2.老實說，proto8的fsm好是好，但就是要一直寫檔，我不太喜歡，我現在想要的是一個超輕量型的普通proc，各種外接的東西都能跟aos體系對上(界面)，所以應該說是甲。」
4. 「可以讓fable去重新規劃fsm。我的要求就是KISS，然後盡量從aos體系長出來，並且超級輕量。」

## 結論

- **是什麼**：fsm agent＝一支普通 proc，記憶只有兩樣——現在在哪一格、整段對話——照 `fsm.json` 這張表一格一格叫外面的小程式。
- **一格是什麼**：任何 `aos-call` 叫得動的東西（一支可執行檔，或帶 `.aos/.meta/call` 的資料夾）。對話從 stdin 進、新的對話從 stdout 出、結束碼選下一格。唯一的內建格是 `wait`（等人說話），因為只有主程式握著那條 socket。
- **表**：格式照 proto8 的 `fsm.json` 原樣（`start`、`states`、`exec`、`next`）。最小的那隻三格：`idle`（wait）→ `think` → `tool` → `think` → `idle`。
- **不寫檔**：跑起來之後主程式一個檔都不寫，格之間也不靠檔傳東西。看它在哪一格用 `P/ctl state` 問（`state` 起來時寫一次，**定・使用者 12-05「甲」**，見第 6 節）。
- **輕**：主程式 168 行（現在 241），兩個格 29＋15 行，只用 python 標準庫；閒著睡在 socket 上，3 秒內 0 次喚醒、0 CPU；起來 67 毫秒。
- **長**：加能力＝在原始碼夾多放一支格、表多一列，或 `tools/` 多放一樣；主程式不動。
- **要使用者裁的只有一題**（`state` 檔還要不要每換格重寫），沒有其他方向題。——**定・使用者 12-05：甲**（不重寫）。

上網看過現成的：PocketFlow（MIT，100 行，節點回一個字選下一個節點、大家共用一份資料）與 mini-swe-agent（MIT，約 100 行，一條線性對話、每個動作起一支子行程）是同一個形狀，印證「結束碼選下一格＋對話當唯一記憶」夠用；兩個都是行程裡的 Python 類別，接不上「格是外面的程式」，不引進。

## 1. 這隻到底是什麼

**定義【擬】**：使用者 11-06 把 agent 拆成「一個 loop 加一個 fsm，loop 類比 cpu」。這支主程式就是那個 cpu：`while 1: 叫現在這格；照結束碼換格`。表是指令，格是外面的程式，對話是唯一的資料。

**跟普通 proc 差在哪**：kernel 起它、kill 它、圈它，跟起一支 `sleep` 完全一樣（同一個 `K/exec`，同樣拿 `AOS_SELF`、`AOS_NAME`、`AOS_NAME_PID`）。多的只有它自己在那一格擺的幾樣：`say`、`ask`、`prompts`、`ctl`、`state`、`.aos/decl`——也就是 agent-release 介面要的那些。

**跟 `proto9/py/agent` 的關係【擬】：是同一個東西，終局取代，這一步先並存。**
- `py/agent` 那 195 行就是「表寫死在程式裡」的 fsm agent（等、想、做工具三段 if/elif）。新的這支配上三格的表，行為一樣（插話照樣在格與格之間收進對話，原型測過）。
- 兩支做同一件事留兩份不 KISS，所以終局是新的搬進 `py/` 取代 `agent`、alice 補一張表與兩支格。
- 但 `py/` 是今天剛過正式版驗收的那份、別條線還在改，所以這一步只換試玩組的 `fsm-agent`，`py/` 一行不動；使用者玩過點頭再搬。

## 2. 狀態表

**放哪**：原始碼夾的 `fsm.json`（起來時連進跑起來那格，外面看得到）。

**格式：proto8 的 `fsm.json` 照用，不瘦身、不換【擬】**（使用者說它「好是好」；照用一行程式都不多）：

```json
{ "start": "idle",
  "states": {
    "idle":  {"exec": "wait",        "next": "think"},
    "think": {"exec": "cells/think", "next": {"0": "idle", "11": "tool", "*": "idle"}},
    "tool":  {"exec": "cells/tool",  "next": "think"} } }
```

- `next` 是字串＝只接結束碼 0；是物件＝照碼查，`"*"` 接其他。
- `exec` 寫 `wait`＝內建的等待格；其他的字原樣交給 `aos-call`，在跑起來那格（`P`）裡跑。原始碼夾第一層的東西都連進 `P`，所以 `cells/think` 就是 `P/cells/think`。
- 起來時查一次：`start` 與每個 `next` 指的格都在、每格有 `exec`；不對就起不來、退 1、說哪裡壞。

**一格拿到什麼、交回什麼【擬】**：
- 拿到：stdin＝整段對話，一個 JSON 陣列，每則 `{"role", "text"}`（assistant 要工具時多 `calls`，tool 那則多 `id`）——跟 `llm` 拿到的是同一份。cwd＝`P`，環境＝agent 自己的。
- 交回：stdout 空的＝對話不變；有東西＝**整份新的對話**（所以一格可以加、可以改、也可以刪，對得上 11-06「prompts 可以在外部或內部增加或減少東西」）。印的不是 JSON 陣列＝這格壞了：對話不變，結束碼算 125。
- 結束碼選下一格。表裡接不住的碼：記一行 log、回 `start`。
- stderr 直接接到 agent 的 log，主程式不碰。

**`wait` 格做兩件事**：先把上一輪的最後一句（assistant 的話）交給在等的 `ask`（成不成功＝進來的那一步結束碼是不是 0），再睡到有人說話。

**狀態活在哪**：行程記憶體裡的兩樣——格名、對話。**格自己不留東西**：「還有哪些工具沒做」＝最後一則的 `calls`；「這題做了幾輪工具」＝從最後一句 user 話往後數。所以格是純函式，換掉、重跑都不怕。

**外面怎麼看**：`P/ctl state` 印 `stage: think`、`queue: 0`；`P/prompts` 印整段對話；log 每換一格一行（`think -(11)-> tool`）；`P/fsm.json` 是那張表。

## 3. 外接的每一樣對上哪個介面

| 外接的 | 它是哪種 aos 東西 | 合哪個現成模組 | agent 怎麼叫 | 靠什麼找到 |
|---|---|---|---|---|
| 腦（近的那層） | 原始碼夾的成員 `llm`，一個能 call 的東西 | agent-src-demo（`llm` 能執行） | `aos-call ./llm - ./tools`，對話從 stdin 進；約定照 `py/agent` 原樣不動 | 自己夾裡的名字 |
| 腦（遠的那層）llm kernel | root kernel 名冊上的一格 proc；`sock` 是投遞目標 | proc-demo＋DLC proc-state；`llm-kernel` 是試玩組的 mod（已有） | `llm-ask` 讀它的 `.aos/decl/aos/llm/` 六個檔，連 `sock` | 環境變數 `AOS_LLM_KERNEL`（現行【擬】，不動） |
| 工具 | `tools/` 裡的成員，各是一個能 call 的東西 | agent-src-demo（`tools` 是夾） | `aos-call ./tools/名 參數` | 模型給的名字，在自己的 `tools/` 找 |
| 外接的格 | 原始碼夾裡一個能 call 的東西 | 沒有模組管它（見下） | `aos-call <表裡的 exec>` | 表裡寫的路徑 |
| 對話 | 跑起來那格的 `say`、`ask`（工具）、`prompts`（工具） | agent-demo；`.aos/.meta/call` 連到 `ask`＝call 活著的夾就是問它 | 現成的 `py/agent-client` 原樣，走 `P/.agent.sock` | 那格的路徑 |
| 被 kernel 起 | `K/exec 原始碼夾` → `aos-call` → `.aos/.meta/call` | kernel-release、agent-src-demo | kernel 叫它，它不用做事 | — |
| 被 kill、obey | kernel 記憶裡的開關，殺整個 cgroup（手上的格、工具、llm 一起收） | [obey 條文](../../../proto9/archive/spec/obey.md) | **agent 這邊 0 行**；SIGTERM 退 143 | — |
| `ctl` | 工具，一個字 | proc-release（不認得的字退非 0） | `agent-client`；認 `stop`、`state` | 那格的路徑 |
| `state` | 給人看的檔 | proc-release＋DLC proc-state（`aos_name`、`aos_pid`） | 起來時寫一次 | 那格的路徑 |
| 宣告 | `.aos/decl`，一個 JSON 物件 | agent-release＋DLC agent-decl | 連到原始碼夾那份 | — |

**現成模組夠不夠**：夠。agent-release、proc-state、agent-decl、kernel-release 都原樣合，不用改任何一塊。

**真的缺的只有一塊，先不做成正式模組【擬】**：「這隻 agent 有一張表」（`fsm.json` 能讀）。從外面看 fsm agent 就是一隻 agent，表是它裡面怎麼做的事，所以照 12-05 的分法留在 **mod**：試玩組已有的 `iface/fsm-agent.schema.json`（agent-release＋`fsm.json`）留著用。等搬進 `py/` 那天再升成 DLC `agent-fsm`。格的約定（對話進出、結束碼）是內容，介面量不到，只寫在說明裡，跟 `llm` 的約定同一種處理。

**不用新造的還有一樣**：agent 叫另一隻 agent＝在 `tools/` 放一個連到那隻跑起來的夾的連結（call 活著的夾＝`ask`）。現成機制，0 行。

## 4. 怎麼算「從 aos 體系長出來」

**直接用現成的，主程式不重寫**：

| 事情 | 用誰 |
|---|---|
| 開格子、給名字、圈 cgroup、kill、obey | `py/aos-kernel` 原樣 |
| 叫格、叫工具、叫腦（檔或資料夾都行） | `py/aos-call` 原樣 |
| `say`、`ask`、`prompts`、`ctl` 那四支 | `py/agent-client` 原樣 |
| 問 llm kernel | 試玩組的 `llm-ask`、`llm-kernel` 原樣 |
| 量合不合介面 | `iface-modules-1205/fits` 與現成模組 |

主程式自己只寫三樣：照表走的迴圈（約 25 行）、socket 上收話（約 30 行）、起來時擺東西（約 35 行）。

**最小的那隻（demo 級）**：三格的表＋`cells/think`（29 行：叫 `./llm`、把回答接進對話，要工具退 11、答完退 0、失敗退 1；工具輪數上限 6 也在這支）＋`cells/tool`（15 行：照最後一則的 `calls` 一支一支叫、把輸出接進對話）。

**之後每加一樣，都不改主程式**：

| 要加的能力 | 怎麼加 |
|---|---|
| 答完記一筆帳 | 多一支格 `cells/mark`，表在 `think` 的 0 後面插一列 |
| 對話太長要壓 | 多一支格 `cells/compact`（吃對話、吐短的對話），插在 `think` 前 |
| 工具要先過審 | 多一支格插在 `think` 與 `tool` 之間，不准就退別的碼 |
| 換腦 | 換 `llm` 那個連結 |
| 多一樣工具、叫別的 agent | `tools/` 多放一支／一個連結 |
| 多一個 `ctl` 的字（例如 12-02 定的 `save`） | 主程式的字表多一行——唯一要動主程式的一種 |

## 5. 輕量的數字

| 項目 | 目標 | 原型量到 |
|---|---|---|
| 主程式行數 | 硬上限 180（含 15 行用法說明） | 168（去掉說明與空行 147） |
| 每支格 | 30 行內 | 29、15 |
| 相依 | 只用 python 標準庫 | 是 |
| 閒著 | 不輪詢、不寫檔 | 3 秒內 0 次喚醒、0 CPU tick；兩條執行緒都睡著 |
| 起來 | 0.1 秒內 `say` 出現 | 67 毫秒 |
| 跑的時候寫檔 | 0 | 0（唯一的檔 `state` 起來時寫一次） |
| 每格的額外時間 | — | 想一次約多 50 毫秒、做一次工具約多 45 毫秒（起 python 的時間）；模型一次要 1～5 秒，看不出來 |
| 記憶體 | — | 約 16 MB（python 本身） |

**現有 241 行裡去掉的**：五個內建格的函式（`think`、`tool`、`answer`、`fail` 搬去外面兩支格或併進 `wait`）；每步重寫 `state`、`trail`、`steps`；每 1 秒醒一次的等待（改成睡到有人說話）；`answer`、`fail` 兩格（交答案併進 `wait`）。

## 6. 要使用者裁的（一題衝突，沒有方向題）

**定・使用者 12-05：「甲」**（經頂層轉；原話在 [介面表示規範-1205](介面表示規範-1205.md) 第 72 段）。try-1205 照甲實作，沒留切換點。下面是當時擺的題目，留著。

**`state` 這個檔，還要不要每換一格就重寫？**

- 衝突的兩邊：12-02 定「預設什麼檔都不寫」（[fsm-agent寫檔量測與常駐化-1202](../../2026-12/02/fsm-agent寫檔量測與常駐化-1202.md)）加今天「就是要一直寫檔，我不太喜歡」；對上現行做法——`py/agent` 與第一版試玩組每換一步就重寫 `state`（12-04 [agent介面規劃-1204](../../2026-12/04/agent介面規劃-1204.md) 小【擬】12「每做一步寫一次」），試玩頁也教 `grep stage $B/state`。
- **甲：不重寫（推薦，這份規劃照這個寫）。** `state` 起來時寫一次（名字、PID），現在在哪一格用 `$B/ctl state` 問（12-02 也定過 `ctl` 收 `state` 這個字）。後果：跑起來真的 0 寫檔；`cat state` 看不到在哪一格，試玩頁那幾行要改成 `ctl state`；`watch -n0.2 $B/ctl state` 一樣能邊問邊看。
- **乙：照舊每換格重寫。** 後果：`cat state` 直接看得到；一輪多 4～6 次幾十個位元組的小寫入，閒著 0 次。
- 若選乙：只改第 2 節「外面怎麼看」、第 5 節那一列、施工單第 1 項多約 5 行；其餘不動。

## 7. proto8 的 agent-fsm：照了哪些、刻意不照哪些

- **照的**：表的格式原樣；「主程式只看結束碼，不管格裡面怎麼做」；「加狀態＝表加一格」；格是獨立的程式，用什麼語言寫都行。
- **不照的**：狀態落檔（`stage.txt`、`history.jsonl`、`request.json`…，12-02 量到處理一封信約 145 個檔案動作）——改成全在行程記憶體；外面的 loop 每 300 毫秒起一次程式推一格——改成一支常駐的、睡在 socket 上；格之間靠 stack 裡的檔傳東西——改成 stdin 進、stdout 出。
- **小地方不照**：接不住的結束碼 proto8 是停在原格等下一拍，這裡沒有拍、會原地空轉，所以改成回 `start`；`exec` 不用 argv 陣列加 `$env`，就是一個交給 `aos-call` 的路徑；沒有 `timeout_ms`。
- **因此沒有了的好處**：當掉後「從同一格、同一題接著做」。對話在記憶體，行程沒了就沒了（12-02 已定這個後果；要留就之後加 `ctl save`）。

## 8. 施工單（給 opus 實作者；全在 `proto9/experiments/try-1205/`，`proto9/py/` 與 `iface-modules-1205/` 不動）

原型可以直接拿：`~/.aos/scratch/fsm-plan-1205/proto/` 的 `fsm-agent`、`bob/cells/think`、`bob/cells/tool`、`bob/fsm.json`；`run.sh` 是量數字用的那支。原型把 `aos-call`、`agent-client` 抄在同一夾，搬進試玩組時 `PY` 要改回 `../../py`。

| 檔 | 做什麼 | 行數 |
|---|---|---|
| `fsm-agent` | **重寫**。照表走；`wait` 內建，其餘格一律 `aos-call`；`queue.Queue` 收話、一條執行緒顧 socket；起來時把原始碼夾第一層（`prompts`、`.aos` 除外）與 `.aos/decl` 連進 `P`、`state` 寫一次、把 `py/` 加到 `PATH` 最前面（格與工具才能直接打 `aos-call`）、`chdir` 到 `P`；`ctl` 認 `stop`、`state`；SIGTERM 先殺手上那支格再退 143 | ≤180 |
| `bob/cells/think` | **新**。見第 4 節 | ≤30 |
| `bob/cells/tool` | **新**。見第 4 節 | ≤20 |
| `bob/fsm.json` | 換成第 2 節那三格 | 7 |
| `bob/.aos/decl` | 說明那句改掉「stage line of state」 | 1 |
| `iface/fsm-agent.schema.json` | 只改說明：在哪一格問 `ctl state`、格的約定一句 | 1 |
| `try` | `ls` 那段：有 `fsm.json` 算 fsm agent，在哪格改用 `ctl state` 問，不印 `trail` | 改約 5 行 |
| `tests/run.sh`、`tests/out.txt` | 見下 | — |
| `README.md` | 「fsm agent 是什麼」「四樣東西各是哪支」「兩分鐘試法」照新的改；第一版的讀法與【擬】換成指到這份 | — |
| `../../docs/pages/try-1205/try.html` | 教學頁裡 `state`、`trail` 那 8 處照改（頁面重發照頂層的流程） | — |

`llm-ask`、`llm-kernel`、`fake-script.json`、`bob/tools/`、`bob/prompts/` 不動。原型已知要修的一處：`ctl stop` 叫醒等待後多印了一行 `idle -(0)-> think`，`take` 回來先看要不要停。

**測試要測的**（fake 全自動；現有 49 項裡跟格無關的照留）：
1. 量介面：bob 合 agent-release、proc-state、agent-decl、`fsm-agent`；原始碼夾合 agent-src-demo。
2. 走格：`ask` 要工具那句，log 依序出現 `idle→think→tool→think→idle`；`say` 之後 0.3 秒 `ctl state` 印 `stage: think`。
3. 不寫檔：一輪問答前後，`P` 裡沒有任何檔的修改時間變了（`state` 也沒變）。
4. 不輪詢：閒 2 秒，`/proc/PID/status` 的切換次數不變。
5. 生長三種，都只動原始碼夾：(a) 表插一格 `cells/mark`（不印東西，對話不變）；(b) 一格改對話（在最後一句答案後面加字），`ask` 拿到的是改過的；(c) `tools/` 放一個連到另一隻跑著的 agent 的連結，模型叫它＝問到那隻。
6. 壞的：表指到沒有的格起不來；格印的不是 JSON 走 125 那條、對話沒壞；接不住的碼回 `start`、在等的 `ask` 拿到失敗（退 1）；模型失敗 `ask` 退 1。
7. 插話：工具在跑時 `say` 一句，下一次問腦時那句已在對話裡。
8. 收：`ctl stop` 做完手上那格退 0；`ctl` 不認得的字退 2 並列出認得的；`procs_ctl kill bob` 那格與手上的格、工具都不見；格跑到一半 SIGTERM 不留子行程。
9. `--real` 那節照舊（兩題、最多 5 次請求）。

**兩分鐘試法要改的**：`grep -E 'stage|trail' $B/state` 換成 `$B/ctl state`；看走過哪些格改看 `grep -- '->' ~/.aos/scratch/try-1205/log/bob.log`；多一步給使用者摸「長」：`cat $B/fsm.json`、`ls $B/cells`，再照 README 給的三行在表裡插一格 `mark`、重起 bob、看 log 多走一格。其餘（up、兩層名冊、ask、say、kill、down）一字不改。

**施工量**：新寫與重寫約 230 行程式（168＋29＋15＋表），改 6 個現有檔（`try`、測試、README、兩個說明句、教學頁），不動 `py/` 與介面模組。

## 9. 沒把握的

1. **收的那幾條路只各跑過一次**：原型在工具跑到一半時送 SIGTERM、另一次 `procs_ctl kill bob`，兩次那格都當場不見、沒留行程（孫行程是 kernel 收 cgroup 時帶走的，不是 agent 自己殺的）。沒有可寫 cgroup 的殼裡會怎樣沒試。
2. **真模型沒接**：原型只用 `fake-llm`。`llm` 的約定沒變，`llm-ask` 理應原樣可用，沒跑過。
3. **對話很長時**：每格都把整段對話用管線傳一次。幾百 KB 沒感覺，到幾 MB 會慢；那時該長出來的是 `compact` 格，不是改主程式。
4. **格要記自己的東西時放哪**，沒定。現在兩支格都不用記；之後有格需要，可以放進對話或自己找地方，等長出來再看。
5. **交答案的規則偏簡單**：「進 `wait` 的那一步結束碼是 0 就算成功」。表裡如果在失敗那條路上再插一格、而那格退 0，`ask` 會被當成成功。最小的表沒這問題。
6. **`say` 的收據照舊查不到東西**（第一版就有的洞，這次沒管）。
