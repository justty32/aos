proto9 的乾淨實作（Python）：照 `experiments/iface-modules-1205/` 的 9 塊介面重寫，現在做到正式版（瘦身後的 proc-release、kernel-release、agent-release 都合）。

# proto9/py：照介面重寫的實作（demo → 測試版 → 正式版）

**12-09 起（原型第十四輪）：這裡的 kernel（`aos-kernel`、`aos-kclient`）與 agent（`agent`、`agent-client`、`alice/`、`tool-call`、`tool-ls`）已被 [`../experiments/agent-1207/`](../../experiments/agent-1207/README.md) 取代**——照 `proto9/spec/aos/` 規範的 kernel、agent、llm kernel、使用者專區、eca 都在那裡，裝成 `$AOS_HOME` 用 [`../install/install`](../../install/README.md)。這夾的舊 kernel、agent 不再改、也不裝；還在用的是檢查器（`schema-check`、`iface-check`、`iface-ls`、`iface-test` 與 `iface_lib.py`、`tool_lib.py`），安裝程式把它們複製到 `$AOS_HOME/lib/checkers/`、`bin/` 放連結。下面是當時的紀錄，照原樣留著。

**12-09 第十五輪**：舊的 `aos-call` 不照基礎通用規範 0.3.0・呼叫第4條（找法預設從深的開始），也不做 `.sock`、`.in/.out`；它已被原型的 [`aoscall`](../../experiments/agent-1207/aoscall) 取代，不再改。`iface-check` 的 `--wait` 預設從 5 秒改成 3 秒（介面檢查程式 0.2.0）。

**結論：demo 4 塊都合；跑起來的 alice 也合測試版 proc-test、agent-test，與瘦身後的正式版 proc-release、agent-release；kernel 合 kernel-release。** 使用者 12-05 把 `state` 該有哪幾行（題 6）、kernel 的 `ns`（題 7）、`.aos/decl` 的格式（題 8）都改成 DLC，正式版瘦身後程式不用動。一個 kernel（起、看名冊、kill）、一支 agent 程式、一個 agent 原始碼夾範例 `alice/`。`tests/run.sh` 107 項照預期（12-05 傍晚加 DLC 4 項；12-05 晚加正式版 3 項；深夜加 obey 33 項；傍晚加「沒有可寫 cgroup」17 項、`--obey=` 錯字回 125 加 3 項；12-06 入口改名加 `aos-call` 認 `.aos/.exec` 4 項；`.aos` 是檔退 126 加 1 項；12-07 照呼叫格式改成只認 `.exec`，`aos-call` 那段重寫成 10 項）（`tests/out.txt`）；kill 後那格當場不見；跑完沒有殘留行程、cgroup、暫存夾。模型是假的（`fake-llm`），不連網。

測試版只在 agent 加了一樣東西：**`P/ctl <字>`**。alice 只認一個字 `stop`（做完手上這一步就結束，退 0）；不認得的字退 2、stderr 印一行（題 5＝a）。認哪些字寫在 `agent` 的 `CTL` 表，要加減改那一行附近就好。kernel、`state`、`.aos/decl` 都沒改。

- 依據：使用者 12-05 第 30 段（逐字）「有了介面，實作也可以開始了吧」；第 31 段選 b＝新開一份乾淨的實作，照 9 塊介面重寫，用 python，demo → 測試版 → 正式版，舊實驗能用的程式碼直接拿，每過一階段用 aos-fits 量（12-05 晚起改成直接執行介面檔，見下面 schema-check 一節）。原話在 `../../thinking/2026-12/05/介面表示規範-1205.md`。
- 驗收標準：`../experiments/iface-modules-1205/`（介面在 `iface/`，每個都是可執行的介面檔：`iface/kernel-demo 物件`，0 合）。

## 現在到哪

| 階段 | 介面 | 狀態 |
|---|---|---|
| demo | proc-demo、kernel-demo、agent-src-demo、agent-demo | **做完，4 塊都合** |
| 測試版 | proc-test、agent-test | **alice 合**（加了 `ctl`；`state`、`.aos/decl` 本來就有） |
| 正式版 | proc-release、kernel-release、agent-release | **都合**（12-05 晚量：瘦身後跟前一階段量起來一樣，程式沒改） |
| DLC | proc-state、kernel-ns、agent-decl | **都合**（12-05 傍晚，使用者「1.好。」＝DLC 都上：kernel 多擺一個空的唯讀 `ns`；alice 的 `state`、`.aos/decl` 本來就合） |

普通程式 `sleep` 永遠只合 proc-demo（它不會自己擺 `ctl`、`state`），照預期。

## 怎麼起

```sh
cd proto9/py
K=$(mktemp -d)/K
./aos-kernel $K &                    # 起 kernel：K 裡擺 exec、procs/、procs_ctl、.aos/proc
$K/exec sleep 60 &                   # 起一支普通程式；K/procs/sleep 出現（合 proc-demo）
$K/exec $PWD/alice 2>/dev/null &     # call 原始碼夾＝在 K 裡起一隻 agent；K/procs/alice 出現
cat $K/procs/alice/state             # aos_name: alice / aos_pid / stage / queue
$K/procs/alice/say hello             # 收下就回（印編號）
$K/procs/alice/ask "use echo abc"    # 等回答：answer to: use echo abc ; tools said: abc
$K/procs/alice/prompts               # 印到目前為止的對話
$K/procs/alice/ctl frob              # 2，stderr：ctl: unknown word 'frob' (known: stop)
$K/procs/alice/ctl stop              # 做完手上這一步就結束；回的時候它已經結束（退 0）
$K/procs_ctl kill alice              # 0，回的時候那格已經不見
$K/exec --obey=none sleep 60 &       # obey：kill 它回 1（kill sleep: refused, it does not obey kill）
$K/procs_ctl add p /abs/P kill tree  # add 進來的 obey 接在後面；沒寫＝只有 kill
kill %1                              # 停 kernel：收掉它起的、刪掉自己擺的
```

一鍵驗收：`tests/run.sh > tests/out.txt 2>&1`（約 4 秒；暫存放 `~/.aos/scratch/py-release-1205/run-*`，跑完刪掉；開頭 unset 所有 `AOS_*`）。

## 夾裡有什麼

```
py/
├── aos-kernel     kernel：exec、procs/、procs_ctl（kill、add）、ns（空的）；每隻放進自己的 cgroup，kill 連它起的一起收；名冊每格記 obey
├── aos_kernel_lib.py  aos-kernel 不帶狀態的那半（.aos/proc、cgroup、obey 的字、請 add 進來的 kernel 清名冊）；為了單檔三百行內拆出來，不是程式
├── aos-kclient    K/exec 與 K/procs_ctl 背後的程式（kernel 抄兩份唯讀的擺進 K）
├── aos-call       call 的分派：普通執行檔直接跑；資料夾跑它的 .exec（必須是可執行檔，不是就退 126）；呼叫格式的 .sock、.in/.out、往下找、印內容沒做（見下面 12-07 一節）
├── agent          agent 程式（原始碼夾的 .exec 連到這）：11-06 的 agent(llm, prompts, tools) 迴圈
├── agent-client   跑起來那隻的 say、ask、prompts、ctl（同一支，看叫的名字）
├── fake-llm       假模型：「use 工具 參數」就叫工具，「LLMFAIL」就失敗，其餘回 answer to: …
├── schema-check   aos 介面檔背後的程式：介面檔第一行 #! 指向它，`介面檔 物件` 就是 `schema-check 介面檔 物件`；0 合（印 `ok`）、1 不合（一行一個「完整路徑: 原因」；物件不在是 `物件: missing`）、2 用錯或介面寫壞（stdout 第一行 `error: schema-check: …`）；提醒印在答案之後、同樣走 stdout
├── iface-check    通用介面檢查：`iface-check [--run=no] [--wait=秒] [--with=程式] A 物件`，照 v0.1 規則 1～5 判斷物件合不合 A（A 可以是可執行檔、可讀檔、可寫檔、帶入口的資料夾、拿佈局比的資料夾）；答案走 stdout：合印 `ok`（退 0）、不合一行一個「路徑: 原因」（退 1）、判不了或介面寫錯第一行 `error: …`（退 2）
├── iface-ls       列出一棵介面樹會被 iface-check 怎麼讀：`iface-ls [--with=程式] A`，一行一個節點（會被執行的檢查／只是描述／入口／跳過的保留名／寫錯的地方），印各層 .aosm 的 description；不執行任何東西
├── iface_lib.py   iface-check 與 iface-ls 共用的那半（讀 .aosm、找入口、佈局成員與 .aosmi、哪條規則接一個檔）；為了單檔三百行內、兩邊讀法一致拆出來，不是程式
├── tool-ls        列出一個工具夾裡合 tool 介面的工具（給模型看的清單）：`tool-ls [--iface=A] TOOLS`，印一個 JSON 陣列（各工具的 NAME.json 原樣），不合的在 stderr 說為什麼；0 全收、1 有藏起來的、2 用錯
├── tool-call      agent 叫工具都經它：`tool-call [--iface=A] TOOLS NAME ARGS`，工具不合介面退 127（no such tool）、ARGS 不是 JSON 物件或不合 inputSchema 退 2（不執行），都過了 exec `aos-call TOOLS/NAME ARGS`
├── tool_lib.py    tool 介面（../iface/tool）、tool-ls、tool-call 共用的那半：描述在哪（NAME.json）、好描述長怎樣、JSON Schema 驗證（有 jsonschema 用它，沒有用內建一小套）；不是程式
├── alice/         原始碼夾範例：.exec -> ../agent、llm -> ../fake-llm、prompts/、tools/（echo、upper、slow，各帶一份 NAME.json）、.aos/decl
└── tests/         tool.sh 與 tool.out.txt（tool 介面、tool-ls、tool-call 的測試，88 項，jsonschema 與內建驗證器各跑一次）；run.sh（一鍵驗收）、out.txt（上一次的結果）；schema-check.sh 與 schema-check.out.txt（schema-check 自己的測試）；iface-check.sh 與 iface-check.out.txt（iface-check 自己的測試，232 項）；iface-ls.sh 與 iface-ls.out.txt（iface-ls 的測試，31 項）；iface-test.sh 與 iface-test.out.txt（40 項）；aos-home.sh（測試用：在暫存夾做一個 AOS_HOME，`bin/` 底下逐支連到這個夾的程式）
```

### schema-check（12-05 晚，使用者第 73～75 段）

**結論：介面檔現在是可執行檔，執行它就是檢查；aos 自己的介面檔都靠這一支。** 介面檔第一行 `#!/usr/bin/env -S ${AOS_HOME}/bin/schema-check`（12-07 下午前是 `tool/`），下面是純 JSON（2020-12 的 JSON Schema 加 `".aos"`）。系統執行 `介面檔 物件` 時，實際跑的是 `schema-check 介面檔 物件`。

- 由 `experiments/iface-spec-1205/` 的 `check.py`（組裝、驗介面寫法）與 `fits.py`（量物件）合成一支；`$ref`、`$env` 照舊交給 proto8 的 `aos-directive`（先找 `$AOS_HOME/bin`，再找 `PATH`），`$override` 自己合。
- 只看物件：名字、是檔是夾、權限、擁有者、群組；**不開物件裡的檔、不執行任何東西**（測試放了一個 FIFO 與一支會留記號的腳本，都沒被碰）。
- 有 `jsonschema` 套件就用它，沒有就用內建的小驗證器（只認介面實際用到的那幾個關鍵字，不認得的就回 2、叫你裝 jsonschema）。測試每一項都兩種各跑一次（內建那次用 `python3 -s`，看不到家目錄裝的套件），兩邊印的要一字不差。
- `schema-check --schema 介面檔` 印組好的那份；`tail -n +2 介面檔` 就是原本的 JSON。
- 指令與檢查器的位置是 `$AOS_HOME/bin/<指令>`（使用者 12-06 原本說「比如$AOS_HOME/tool/schema-check之類」；12-07 agent 第 113 段 `$AOS_HOME` 照 apt 裝完的樣子，檢查器放 `bin/`、`tool/` 改放出廠工具包，條文「aos安裝佈局（$AOS_HOME）v0.1.0」在 [`../user-advice/20261207-aos呼叫格式.md`](../../user-advice/20261207-aos呼叫格式.md)）。`iface-test` 找 `$AOS_HOME/bin/iface-check`。要在自己的殼裡直接執行介面檔，用安裝程式裝一份 `$AOS_HOME`（[`../install/README.md`](../../install/README.md)；12-09 前是指到 proto9 的固定 home `proto9/home`，已退場，見 [`../home/README.md`](../home/README.md)）；測試則用 `. tests/aos-home.sh <暫存夾>` 另做一個暫存的。
- 測試：`tests/schema-check.sh > tests/schema-check.out.txt 2>&1`，39 項（12-07 下午加物件不在、合時印 `ok`、提醒排在答案後 6 項）。

跑起來那隻的夾 `P`＝kernel 開的格 `K/procs/<名>`：`.aos/proc`（kernel 擺的）、`llm`、`tools`、`.aos/decl`（連回原始碼夾）、`prompts`、`say`、`ask`、`ctl`、`.exec -> ask`、`state`、`.agent.sock`（say／ask／ctl 找它用的，實作不是介面）。`say` 最後擺：在＝準備好了。

**資料夾的入口 `.exec`（12-07 照 [aos 呼叫格式 v0.0.8](../../user-advice/20261207-aos呼叫格式.md) 第 2 條改，[spec/iface.md](../../spec/iface.md) §5）**：執行一個資料夾＝執行它的 `.exec`，必須是可執行檔；不在、不可執行或是資料夾都退 126，不往裡面再找一層。`.aos/` 那一層拿掉：`.aos/.exec` 不再是入口，`.aos` 是檔也只是普通名字（12-06 是先 `.aos/.exec` 再 `.exec`、`.aos` 必須是資料夾）。入口在哪，每支程式只寫在一處：`aos-call` 的 `ENTRIES`／`entry()`，`agent`、`agent-client`（與 `try-1205/fsm-agent`）的常數 `TAIL`／`TAILS`；`iface-check` 把資料夾當介面時找 `.iface`、再找 `.exec`（`iface_lib.ENTRIES`）；`.aosm` 是保留名、`aos-call` 不讀，那一處留了一行註解當以後的掛點（mapping 照呼叫格式第 8 條寫在 `.aosm` 指出的 meta 裡）。

### 12-07 照呼叫格式改（[spec/iface.md](../../spec/iface.md) §13）

依據：使用者 12-07 說 iface.md 過時、「幫我修掉」，iface.md 照 aos 呼叫格式 v0.0.8 改寫後，再說照 §13 改程式（agent介面-1207 第 79 段「甲」）。改了：

- **入口**：資料夾被執行只認 `N/.exec`（`aos-call`、`agent`、`agent-client`、`alice/.exec`、`try-1205` 的 `fsm-agent` 與 `bob/.exec`）；當介面依序找 `.iface`、`.exec`（`iface_lib.ENTRIES`）。`.aos` 只是普通名字。
- **答案走 stdout**（iface.md §3 第 2 條）：`iface-check` 讀檢查程式的 stdout——第一行 `ok` 合、`error: …` 判不了（回 2）、其他不合；stdout 空才看返回碼（0 合、2 判不了、其他非 0 不合；2 那半是 12-07 下午 agent 第 95 段加的）；stdout 跟返回碼對不上聽 stdout。`iface-check` 自己合時印 `ok`、判不了第一行印 `error: …`，返回碼照舊 0／1／2。不合時先印自己的一行（`路徑: does not fit 檢查程式 (exit N)`），檢查程式的 stdout 原樣接在後面。`iface-check` 自己的提醒（`iface-check: warning: …`：`.aosm` 壞了、`--run=no` 跳過、沒有規則用得上、有 x 卻不是程式）寫 stdout、排在答案之後（12-07 下午，跟 schema-check 一樣；第一行之後不影響答案）。檢查程式的 stderr 分開接，**等 stdout 印完才**印到 stderr，所以就算 stderr 被混進 stdout，第一行仍是答案。
- **規則 3** 的 `<result>` 照同一寫法讀（`ok`／`error: …`／原因），不再是一行 `0`。
- **規則 5 的例外**（iface.md §4.5 第 2 條）：介面那一格是檢查器（可執行檔，或帶 `.iface`／`.exec` 入口的子夾）時不比檔夾，物件那邊有這個名字就交給檢查器判；名字不在照舊算 `missing`（原本是 AI 定的；12-07 下午使用者照這樣定了，agent 第 94 段）。有 x 卻不是程式、退成描述的葉子，照舊要檔對檔。
- **`schema-check`** 回 2 時原因改印在 stdout 第一行 `error: schema-check: …`（iface.md §11 第 3 條）。12-07 下午（總題目頁第 7、8 題，agent 第 92、93 段）再改：物件不在回 1、stdout 一行 `物件: missing`（介面檔不在或寫壞照舊 2）；合時印 `ok`；`$ref` 旁邊有 key 的提醒改寫 stdout、排在答案之後（`--schema` 的 stdout 是 JSON，那時提醒照舊在 stderr）。
- **`iface-test`**：「檢查程式沒回答」只認 exit 0、1 以外的碼（stdout 印了原因、退 0 也算不合，stdout 說了算）。
- tool 舊路只小改：`tool_lib.callable_why`、`../iface/tool` 只認 `.exec`；`../iface/tool`、`../iface/tools` 判不了時 stdout 第一行 `error: …`。`NAME.json`、參數走 argv 那些跟 tooldef（[spec/tool.md](../spec/tool.md)）不一致的照舊，整條路見下一節，**算退場中**：新的做法在 `experiments/agent-1207`。

**沒做的**：`aos-call` 只會自己執行（保住同一個 PID，`aos-kernel` 靠它記名冊）；呼叫格式第 3～5 條的 `.sock`、`.in`／`.out`、第 4 條往下找、「叫不動的普通檔＝印出內容」都沒搬，要用看 [`experiments/agent-1207/aoscall`](../../experiments/agent-1207/aoscall)。`iface-check` 照 iface.md §4.3 第 6 條、§4.4 第 1 條，不拿 `.sock`、`.in`／`.out` 當介面。

### 工具基於介面（12-06 晚，線 tool-iface-1206）

依據使用者 12-06 晚（逐字）：「都先按照推薦，我人還在外面玩。對了，.aosm不要濫用，以及可以去做結構化參數了，善用json和json schema」（對 fable 的 [agent-tool基於介面-1206](../../../thinking/2026-12/06/agent-tool基於介面-1206.md)）。條文 [spec/tool.md](../spec/tool.md)。

- **一支工具＝叫得動的 `tools/NAME`＋旁邊一份 `tools/NAME.json`**（`name`、`description`、`inputSchema`，照 MCP 的形狀）；合 tool 介面 [`../iface/tool`](../../iface/tool) 的才算。描述放旁邊、單檔與資料夾一樣，是【擬】（spec/tool.md §2）。
- **給模型看**：`tool-ls TOOLS`（每支經 `iface-check` 量，合的描述原樣進清單）。try-1205 的 `llm-ask` 叫它；`fake-llm` 不看清單。
- **叫**：`agent` 的工具那一步改成 `tool-call TOOLS NAME ARGS`：不合介面＝127「no such tool」、參數不合 `inputSchema`＝2 而且不執行，模型看到 `error: NAME exited N: tool-call: error: …`。`calls[].args` 是模型寫的 JSON 文字，原樣傳。
- **參數交給工具：argv 一個 JSON 字串**（【擬】）：`alice/tools/upper '{"text": "hi"}'`。alice 的三支工具改成 python、各帶 `NAME.json`。
- `fake-llm` 的 `use NAME ARGS`：ARGS 原樣當參數，要寫 JSON（`use upper {"text": "abc"}`）；`tests/run.sh` 多三項看錯誤回到模型（不是 JSON、不合 schema、沒這支工具）。
- **相依**：沒有新加。有 python 的 `jsonschema`（MIT，家機家目錄有裝）就用它驗；沒有用 `tool_lib.py` 內建的一小套（跟 `schema-check` 同一招）。
- **已知的洞**（這刀不做，spec/tool.md §7）：工具卡住沒有上限、輸出沒有上限、工具拿到 agent 整份環境、殺工具收不乾淨它的子行程、每輪重量沒快取（每支約 0.1 秒）、參數超過 128 KiB 叫不起來。

### iface-check 與 iface-ls（12-06 下午，基礎實作第 2 刀，線 base-check-1206）

依據使用者 12-06 下午（逐字）：「都按照推薦。A.description。D.如果資料夾內有.aosme，那就代表他必須有.aosm，其餘一些特殊的設定就放.aosm中。E.我們這套是用來徹底替代proto8的，所以可以用AOS_HOME。開始做吧」。條文在 [spec/iface.md](../../spec/iface.md) §4.2、§4.6、§6.1。

- **葉子有沒有 x 說了算**：可執行＝檢查程式，照跑；能讀不能執行＝描述（markdown、json、txt），算過、不出聲、不執行，第一行是 `#!` 也一樣。要用規則 2 判描述，明講 `--with=程式`。單獨拿描述當 A、沒給 `--with`：回 2，說要給程式。所以拿掉 x 的 12-05 介面檔現在要寫 `--with=schema-check` 才量。
- **`.aosm`**：每個介面夾先讀它的 `.aosm`，當 JSON 物件解析；認得 `description`，其他鍵照留。不改變任何答案；壞了 `iface-check` 提醒一行（stdout、排在答案之後；12-07 下午前在 stderr）、`iface-ls` 標 `AOSM-BAD`。
- **`.aosmi`（12-06 晚，線 aosmi-impl-1206，取代下午的 `.aosme`）**：一個普通節點、照規則 1～5 判，對到物件的 `.aosm`（空檔＝要有、而且是檔；可執行就執行 `.aosmi 物件/.aosm`）；多一個 i 剝一個（`.aosmii`＝要有 `.aosmi`）。保留字只有 `.aosm`：`.aosme`、`.aosi` 只是普通名字，`.aos/.meta` 不再是保留名、不讀。依據使用者 12-06 晚（逐字）：「先第一段。大致上我覺得可以都先按照推薦，然後可以多一個.aosi，用於表述要有.aos」，稍後「對了我突然想到，保留字只需要一個aosm就好了吧，放棄.aos/.meta和.aosi。然後，關於後面加i這件事，或許可以在aosm中做更進一步的詳細設定，比如替換，忽略等」；條文 [spec/iface.md](../../spec/iface.md) §4.7。再來他對 fable「只留aosm」兩題答「都按照推薦」：**介面夾裡的 `.aos/` 是普通資料夾**（`A/.aos/x`＝物件要有 `.aos/x`，疊兩次退場，入口照舊先判；§4.5 第 3 條），`.ifacei`／`.execi` 不內建、以後用 `.aosm` 設定講。改動在 `iface_lib.py`（`members()`）、`iface-check`、`iface-ls`（印 `escape for T/.aosm`、帶入口的夾裡標 ignored）。
- **`iface-ls A`**：不執行任何東西，列出每個節點會被怎麼對待；一眼看得出「這個葉子沒 x，所以只是描述」（`text … no x bit … chmod +x to make it a checker`）。
- 拆檔：共用的讀法收在 `iface_lib.py`（找入口仍只有 `entry()` 一處，`.aosm` 從那裡傳進去當以後 mapping 的掛點）；`iface-check` 235 行、`iface-ls` 160 行、`iface_lib.py` 148 行（12-06 晚加 `.aosmi` 後）。
- `--run=no` 時 socket 不再算「跳過」：它本來就不用執行或寫入，改成「規則 3 用不上、算過」那一類（`experiments/iface-dir-1206` 量活 kernel 時跳過的節點從 5 個變 4 個）。

### iface-test（12-06 下午，基礎實作第 3 刀，線 base-fixture-1206）

夾具執行器：拿介面 A 去量一批「該合」與「該不合」的例子，一次看對不對。程式 [`py/iface-test`](../../py/iface-test)，測試 `py/tests/iface-test.sh`（40 項），示範夾具 `py/tests/iface-test-demo/`。條文在 [spec/iface.md](../../spec/iface.md) §6.2。

- **用法**：`iface-test [--one-sided] [--show] [--run=no] [--wait=秒] [--with=程式] 介面A 夾具`。每個案例交給 `iface-check` 量（`--run`、`--wait`、`--with` 原樣傳過去）。
- **夾具**：一個只放 `ok/`、`bad/`、`why/` 的資料夾（`ok/名字` 必須合、`bad/名字` 必須不合、`why/名字` 是選填的文字檔，每個非空行都要出現在 `bad/名字` 的檢查輸出裡）；或是一個可執行的腳本，被叫時帶一個空的暫存夾，由它造出這三夾（用在 git 存不了的東西：空資料夾、x 以外的權限、FIFO），跑完暫存夾即刪。
- **每個案例一行**：`PASS`（合乎期望）、`FAIL`（該合的不合、該不合的合、或 why 的行找不到）、`ERROR`（判不了：`iface-check` 回 2 或其他碼，或檢查程式跑不起來、逾時、被殺）。**判不了算 ERROR，不當成「反例通過」。** 最後有警告（A 看起來壞了：壞例全合或好例全不合；沒有好例或沒有壞例）與一行總計。
- **結束碼**：0＝全 PASS（且好例壞例都有，`--one-sided` 時免）；1＝有 FAIL 或 ERROR；2＝用法錯或夾具寫錯。`--show` 連 PASS 的檢查輸出也印。

## 從舊實驗搬了什麼

- **kernel-first-1204**：`aos-kernel`、`aos-kclient`、`aos-call` 三支原樣抄過來（12-05 深夜 `aos-kernel` 加了 obey、`aos-kclient` 只改用法說明；12-05 傍晚沒有可寫 cgroup 時的 kill 改了〔「拿不準」第 8 條〕，`aos-kernel` 拆成兩檔：`aos-kernel` 與 `aos_kernel_lib.py`；12-06 晚改兩行給四合一 agent〔線 quad-1-1206，`experiments/quad-1206/`〕：夾裡的活行程是起我的上一層也照起、收攤時不刪不是我擺的 `.aos/proc`）。cgroup 圈法、pidfd、`procs_ctl` 的退出碼（0／1／2／125）都照舊，細節看那邊的 README。
- **agent-first-1204**：`lib/agent.py`、`inbox.py`、`msgs.py`、`place.py` 併成一支 `agent`；`client.py` → `agent-client`；`fake_llm.py` → `fake-llm`；`alice/` 的 tools 與 prompts。
  - 精簡掉的：三道題的開關（`--q1`～`--q3`）只留各題的 a；`aos-here`（依 cwd 找）、`--use-link`；prompts 存檔那種（q2=b）；fake-llm 的 `what tools`、`how many`；不經 kernel、自己擺夾那條路（見「拿不準」第 1 條）。
- 沒有 import 實驗夾；`tests/run.sh` 直接執行 `../experiments/iface-modules-1205/iface/` 的介面檔來量（12-05 晚以前借那裡的 `fits`）。

## 測試版怎麼做的

- **依據**：介面 README 第 6 節，使用者 12-05 拍板、經 main 轉：題 5 選 a（`ctl` 不規定字，不認得退 2）；題 6、7、8 都選 c，又說「這些都弄成dlc」——`state` 的行、kernel 的 `ns`、`.aos/decl` 的格式都進 DLC，正式版不要求。所以這次只補 `ctl`。
- **`ctl`**：`P/ctl` 連到 `agent-client`，經 `.agent.sock` 把字交給 agent；字表在 `agent` 的 `CTL`。`stop` 不回話，agent 結束時連線自然斷掉，`ctl` 看到斷線就退 0——所以「退 0＝做完」是真的結束了（kernel 收格在那之後一瞬間）。手上在等答案的 `ask` 會拿到「它先結束了」（退 4）。
- **`state`、`.aos/decl`、kernel**：都沒改。alice 的 `state` 照舊寫 `aos_name`、`aos_pid`、`stage`、`queue`（`run.sh` 拿 `aos_pid` 找行程收尾，不算介面要求）；`.aos/decl` 照舊連到原始碼夾那份 JSON。
- **正式版**：介面瘦身後，`run.sh` 第 4 節補了量 proc-release、agent-release、kernel-release 的三行，都合；程式沒動。

## obey（12-05 深夜，使用者第 62～69 段；條文 [spec/obey.md](../spec/obey.md)）

`aos-kernel` 名冊每格多記一組 obey（`stop`、`kill`、`tree`），只在 kernel 記憶裡、不擺檔。

- **add**：`procs_ctl add 名 路徑 [字…]`。沒寫＝只有 `kill`；`none`＝一個都不勾；`tree` 含 `kill`；不認得的字回 2。
- **勾 `tree`**：路徑是 kernel（夾裡有 `procs/` 與能跑的 `procs_ctl`）→ kill 時另開一支小行程，請它對名冊每格 `procs_ctl kill`（總共最多 5 秒），再殺它本身；kernel 自己不停下來等。不是 kernel → 要寫 `tree=/sys/fs/cgroup/…`，add 時查三件（那隻在圈裡、kernel 殺得動、kernel 自己不在圈裡），kill 時寫那個圈的 `cgroup.kill`（圈是它的，kernel 不刪）。都不行 → add 回 1。
- **自己起的**：`K/exec --obey=字,字 目標…`；沒寫＝三樣全開。不勾 `tree` 沒差別（一結束本來就收掉它留下的）。不認得的字與 `tree=` 不收，回 **125**（kernel 這邊的錯；被起的程式自己也可能回 2，所以不回 2；使用者 12-05「都按照推薦」）；`add` 打錯照舊回 2。
- **kill 沒勾 `kill` 的**：回 1，`kill alice: refused, it does not obey kill`。`stop` 收下不做事。kernel 自己結束（SIGTERM）時不看 obey，照舊收掉自己起的。
- 測試：`tests/run.sh` 第 6 節（add 各字、`tree=圈` 三件檢查、add 進來的 kernel 用 `tree`／只用 `kill`、`--obey=none`／`kill`／錯字回 125、沒給目標回 2、目標自己的 2 照傳），第 7 節確認 `--obey=none` 那隻跟著 kernel 收掉、沒有殘留行程與 cgroup。`tree=圈` 那幾項要能在自己的 cgroup 底下開子圈，開不了就印一行跳過（家機可以，有實跑）。

## 拿不準（照最單純的做，介面與規範沒改）

1. **（定，12-05 第 57 段）不經 kernel 直接 call 原始碼夾，這版拒絕**（退 1，說要用 `K/exec`）。agent-src-demo 的說明是「call 這個夾就起一隻」，但沒說沒有 kernel 時跑起來的夾放哪；agent-first 的做法是放 `$XDG_RUNTIME_DIR/aos/proc/<PID>`，這次沒搬。
2. **（已解，12-05 第 38 段拿掉 §8 那條，不再是問題）規範 `spec/iface.md` §8 第 2 條說「`.aos/proc` 現在不管，proc 直接用 `X/ctl`、`X/state`」，但 proc-demo 只要 `.aos/proc`**（12-05 第 29 段定 a）。照介面做：kernel 擺 `.aos/proc`。
3. **（定 a，12-05 第 57 段）agent-first 的三道題（插話、prompts 怎麼露、call 活著的夾）照 a 做**，開關拿掉了。三題當時是「預設推薦 a、不替使用者定」，這裡等於先定了 a；要換再改。
4. ~~`procs_ctl add` 留著但沒量~~ **已量**（12-05 深夜 obey 那節：add 各種字、add 進來的 kernel）。
5. **alice 原始碼夾也擺了 `.aos/decl`**（一個 JSON 物件），demo 不要求；擺了是為了測試版直接合（agent-test 只要它在）；格式進 DLC 後，這份 JSON 留著無妨。
6. 名冊上的普通程式要不要由 kernel 替它擺 `ctl`、`state`，介面沒說（介面 README 題 1 的代價那句）；這版不擺。
7. schema-check（以前的 aos-fits 一樣）的 `x`、`r` 只看擁有者那一位，「叫的人能不能執行」量不到（介面 README 第 5 節第 2 條）；這版都是同一個帳號，沒差。
8. **（定，使用者 12-05「都按照推薦」）找不到能寫的 cgroup 時，`procs_ctl kill` 只拒絕 kernel 自己起的**（回 1，`kill 名: refused, no writable cgroup v2 here, …`；它起的東西圈不住）；add 進來的照 [obey](../spec/obey.md) 殺：`kill` 對那支行程送訊號，勾 `tree` 的是 kernel 就請它清名冊、不是 kernel 寫它交出來的圈。原本一律回 1（kernel-first 的【擬】照搬）。家機有可寫的 cgroup，所以測試用開關 **`AOS_KERNEL_NO_CGROUP`**（非空就算；kernel 讀完就從環境拿掉，不傳給它起的）逼 kernel 走這條路：`run.sh` 第 6 節最後一段（自己起的拒絕且沒另開圈、add 進來的 `kill`／`none`／kernel 用 `tree`／`tree=圈`、SIGTERM 時照樣收自己起的）。
9. **（定，12-05 第 57、58 段：維持只認 `stop`；硬殺是 kernel 的事〔`procs_ctl kill` 殺整個 cgroup〕，ctl 是請行程自己停）alice 的 `ctl` 只認 `stop`**：越少越好，挑它是因為 11-25 草稿的意思（做完手上這一步就結束）；12-04 第 14 段說停、繼續是後續，所以也可以一個字都不認（`ctl` 一律退 2），改 `CTL` 成空表就是。
10. **`ctl` 只看第一個字**，後面的參數收下不用（介面寫 `ctl <word> [args...]`）；沒給字退 2，並列出認得的字（12-05 傍晚，try-1205 回爐）。`say`／`ask` 不給話時，stdin 是終端機就印用法退 2，不再乾等。
11. **【擬】`K/ns` 擺一個空的唯讀檔**（DLC kernel-ns，12-05 傍晚）：模組說「空檔＝在這裡起的 proc 看到的世界跟 kernel 自己一樣」，這個 kernel 不開 namespace，所以空檔就是實話。另一種做法是真的列出掛載（照抄 `/proc/self/mountinfo` 一行一個）：資訊多，但跟 kernel 自己看到的一字不差，等於重抄一份，還要定格式、跟著掛載變動更新。
11. **正式版量起來跟前一階段一樣**（瘦身後只多內容的要求，schema-check 量不到內容）；`state` 的「名稱: 值」、`ctl` 不認得退 2 都只在 description，`run.sh` 另外實跑 `ctl`。
