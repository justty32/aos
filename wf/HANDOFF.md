# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 早 08:40（公司 WSL，頂層，Fable 5.2，沒配 aos 的 Claude Code session）——使用者要 compact；compact 完接著談「跑到一半多長出一個領域」

**這個 session 怎麼做事**
- 使用者開場（逐字）：「老規矩，事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。我沒給你配aos體系，所以咱們走回傳統wf/規矩，agent做事前都得讀過wf/規矩再開始。然後用繁體中文跟我對話。」
- 所以：不用 aos 工具（沒有信箱、沒有專區）；子 agent 用 Claude Code 自己的 Agent 工具（背景跑、完成會有通知），提示裡叫它先讀 `AGENTS.md`、規矩卡，碰程式再讀 conventions；回報寫在它最後的回覆。交件照舊 `wf/tools/commit-request`（bash、檔名加引號、claim 一個檔一個檔給）。接著同一隻講下一輪用 SendMessage（它記得前面的）。
- 我親手只做：跟他講話、原話檔（`proto9/spec/aos-原話.md`，**記到第 245 段**，第 240～245 段今早的）、HANDOFF、筆記（`wf/ws/eca-aos/notes.md`，現況與今天的流水帳都寫了）。我的交件線名 `eca-aos-1209`。
- 同時只放一隻改規範夾、一隻改原型夾。看時間跑 `date`。這台 17:00 關機：背景的活 16:00 前交完；17:00 前推一次 main（常設）。`/tmp` 的 scratchpad 關機就沒了。

**compact 完第一件事：談「跑到一半多長出一個領域」**（他說的，逐字：「來談跑到一半多長出一個領域吧。不過我希望你先整理一下，我compact，然後繼續」）
- 昨晚的材料：`proto8/thinking/2026-12/08/proto9日常使用情境-1208.md` 最後幾個小節（「兩面各走一遍」a～e 五種長法掛法、共同的三個洞；「例子：請跑著的 agent 成為 llm kernel」）。**開談前先讀這幾節**（57 KB 的檔，只讀最後那幾節）。原話檔第 239 段。
- 昨晚停在哪：他兩面都想探討（X 自己長、別的東西掛上來）；例子（逐字）「一個最常見的場景就是我跟一個正在跑的agent說，請你成爲llm kernel吧！」。我照條文走過（沒實測）：做得到「X 帶著一隻 llm kernel」（X 起一隻 L），做不到「X 自己就是」——`X llm …` 一定先進 X 自己的行程、不認得就回錯；放連結 `X/llm` → `L/llm` 不通（L 的 sock 在 L 頂層、找法不往上找）。**缺一條通則：不認得的領域轉給為它登記的根基。** 我問的兩題他沒回：位址要不要變成 X；agent 只負責架起來還是判斷也參與。
- 今早的改動讓這題變了三處，開談時先講：
  1. llm kernel 0.3.0 把 idle／busy 搬到 `L llm status`，昨晚說的「跟 agent 住同一個本體時搶 `state` 第一行」沒了；proc 0.3.0 第19條「ctl、state 歸 proc，其他領域不往裡面加東西」把這個方向變成通則。
  2. agent 第27條搬成擴充 `as-kernel`：「普通 agent 突然想成為 kernel」＝「跑著的 agent 能不能後來才帶上一個擴充」，跟長出領域同一題。**而且今早起沒帶 as-kernel 的 agent 自己起不了 L**（要走 `AOS_KERNEL` 請管它的 kernel 起、平放），昨晚「X 帶著一隻 L」那條路要重看：L 是 X 的鄰居、不在 X 底下。
  3. 基礎通用規範 0.2.0 第9條變成建議：頂層可以放別的東西（例如 `X/llm` 連結、`X/tooldef.json`），昨晚「頂層只放」這道牆沒了。
- 討論時照昨晚的做法：派一隻 opus 當記錄員（記原話、決定、結論、我提的邊緣狀況；檔放 `proto8/thinking/2026-12/09/`，日索引用 `--op`），我只管講。鐵律 5：大方向是他的，我挖邊緣狀況、擺選項與後果。他沒回的不追問。

**今早定的（都在原話檔第 240～245 段）與交了的**
- 基礎通用規範 **0.2.0**（`3dfb42128` → `41502b6c8`）：呼叫第9條整條改成建議；補「各領域可以規定得比這條嚴」「layout-check 只提醒、不算錯」。各領域那幾句「放在 X/<領域>/ 底下」與 kernel 第30條不改字。
- llm kernel **0.3.0**（`a5dffec9c`）：`L llm status`／`L/llm/status` 第一行 idle、busy、stopping；`L/state` 只有 running、stopping。
- proc **0.3.0**（`0621d9ce1`）：第19條 ctl、state 歸 proc。
- agent 第27條搬成擴充 **`as-kernel`** 0.1.0、eca 不列（`98a0d9795`、`5ef462f20`）：agent・執行中的本體 **0.3.0**（第27條只留一句指路：沒帶的不合 kernel 規範，要起別的 proc 用 `AOS_KERNEL` 請管它的 kernel 起、平放）；kernel **0.3.1**（第29、33條的引用改指擴充）。
- proc **0.4.0**、llm kernel **0.3.1**、使用者專區 **0.2.2**（`2a750e5db`，第 245 段照推薦）：proc 第2條定 state 第一行是 running、stopping 其中一個；第18條的警告改成在各領域自己的 status。
- **規範那隻留給他的（08:45 回報，還沒問他）**：(a) timer 第9條「要到點叫醒，把 timer 加在管它的那隻 agent 上」——推薦字不改；後果是沒帶 as-kernel 的 agent 起出來、平放在上層 kernel 底下的子 agent，沒有東西能定時叫醒。(b) 帶不帶擴充是起的時候定死、還是跑著的 agent 後來才帶上——跟「長出一個領域」同一題，談那題時一起講；原型現在一律帶、沒有地方表示帶不帶。(c) 請他確認：proc 升 0.4.0 而不是 0.3.1（這版起 state 只能寫這兩個字，算多一件要守的事；他要修正號就改）。(d) 請他確認：`ctl pause` 停住時 `X/state` 照字面還是 running，要看停住沒有看各領域自己的 status（只寫在 `map/proc.md`，沒進條文）。
- 原型下一輪要跟上的清單我抄在 `wf/ws/eca-aos/原型下一輪-待辦清單.md`（as-kernel 變成可選、`tests/fixtures.sh` 的 envproc 寫 idle 要改成 running 等）。
- 「v0.1.x 在各領域都是最嚴格簡單的那版、v0.0.x 是錯誤百出的初期概念構想」是**建議**（第 241、242 段），條文沒寫、版號沒動。
- 接手 proto8：**不交接、整個打掉重來**（第 242 段：舊對話、舊 eca 都不帶）；**`~/aos-home` 他自己動手刪、隨時會不見**（第 243 段），`~/aos-home` 以外 proto8 剩的（殼設定那段、`~/.aos/user`、`~/.aos/stack`、舊端點名單）也是他自己清；`~/.aos/scratch` 今天測試在用、跑完再清；`~/.cache/aos-commit-queue` 要留。計劃 `proto8/thinking/2026-12/09/proto9接手proto8計劃-1209.md`（`9c45b2f2a`）：11 項準備好、9 步；查過刪之前不用抄東西、`commit-request` 與 compact hook 都不靠 `~/aos-home`。
- 原型基準綠：`0553217f3`（2.1 改成等條件；`timerproc` 存檔加鎖），`run.sh` 連三次 1321／0（一輪約 172 秒，**要用絕對路徑叫、輸出不要接 `head`**）。沒處理的偶發：16.3「t1 skipped」（出現一次）。
- 評估報告改了（`f75d12641`：接他平常的 Chrome profile）。
- 筆記：12-08 流水帳搬到分日檔（`f966f9528`）；主檔現況與 12-09 流水帳（`259761c2f`）。

**08:45 還在跑的三條（第 2～4；完成會有通知；回來要做的寫在後面）**
1. **規範夾 opus（線 `base-art9-1209`）**：**08:45 六輪都交完、現在沒在跑**（規範夾空著）；原話檔第 244、245 段的指路已更新。它留的四樣見上面「規範那隻留給他的」。
2. **第十四輪原型 opus（線 `proto-r14-1209`）**：任務書先改、甲（layout-check 改提醒、`L llm status`）已交 `11fec1447`、乙 aos mcp（照抄 proto8 的 `aos-mcp`）、丙（eca 接真 CLI：Claude Code 預設帳號＋haiku、codex、pi，獨立腳本；`proto9/home` 兩條連結退場，`--rm` 我已放行；`proto9/py/README.md`；安裝程式接 eca 與 `AOS_USER`；洞 162）。洞從 164 起、洞檔 `proto8/thinking/2026-12/09/洞164起-第十四輪.md`。16:00 前交完。回來：我自己（派 sonnet）重跑驗一次 → 洞（153 起沒問的、160～163、164 起）整理成題目問他，連同昨天子二留的那題（`retry` 叫得到、接著 `U agent status` 叫不到時照舊標 gone，還是改成回 3）。
3. **最小工具包 opus（線 `p9-tools-1209`）**：7 支（`json_get`、`json_ls`、`index_view`、`now`、`mail_send`、`mail_ls`、`mail_show`）放新夾 `proto9/tool/`，在 `git archive` 的乾淨複本上測。15:30 前交。
4. **`compact_reload.sh` opus（線 `compact-reload-p9-1209`）**：只加 proto9 那條路（有 `AOS_AGENT_SELF`）；順便驗沒有 `~/aos-home`、`AOS_STACK` 指到不存在的夾時不會炸。

**接下來排著的（他點過頭的才派）**
- 計劃第 6 步（接起來：安裝程式、eca 出廠原始碼夾 `src/eca-claude`、短文件 3 KB 內、起停指令 `aos9-up`／`aos9-down`）要等第十四輪、工具包、aos mcp 交件；**第 7 步裝到 `~/aos9` 試用還沒問他**（他只點了第 3、5 步：「4也派吧」指工具包與 compact_reload）。
- 原型下一輪：照 as-kernel、proc 0.3.x 跟上（等規範那隻的清單）。
- 收尾：`proto9/spec/aos/base.md` 分隔線以下的 AI 說明今早已跟著改過幾次；今天規範穩了之後打新 tag（日期取名，例如 `spec-1209`；打 tag 與推 tag 先跟他講一聲）→ 原型 README 改成照新 tag。
- 網頁聊天（MaiGPT）：只評估、沒說要做。還沒問他要不要派人擬一頁最小版做法（第一候選：擴充功能／Tampermonkey 腳本＋本機轉接程式掛進 llm kernel，排隊上限 1；接他平常開著的 Chrome、不另開 profile；「選對話」跟 llm介面「每次整段送」怎麼對要先想清楚）。原話檔第 227～230 段。
- 家機：`run.sh` 3 項紅——14.8、17.1 推測是語系排序（`run.sh` 沒設 `LC_ALL`；家機先 `LC_ALL=C` 重跑就知道），13.3 多半就是今早修的 `timerproc`；沒證實。家機的 `~/aos-home`、`~/aos-home.old-1122/`、`~/.stack`、`~/.aos/scratch` 也是他自己清。
- 12-08 晚的記錄檔（57 KB）還沒照主題拆。
- 他沒回的（不追問）：要不要小試「agent 照一份 `.md` 條文去檢查」；最常指定成工具的是哪一種物件；`ls` 檢視要甲還是乙；今早我攤的平放之後的幾件（誰起的不負責停、樹狀檢視的上下級）。

**規範現在在哪**：`proto9/spec/aos/`（`README.md` 有版號表與「tag 之後改過的」，以它為準）；tag `spec-1208` 之後今天又改了 base、proc、llm kernel、agent、kernel 等。規矩：每個檔只放現在的全文；改內容要連檔頭版號一起升；條號不重排；出處寫原話檔段號。UA 與 `agent介面-1207.md` 凍結。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作；刪檔要當場確認；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；**不寫、不刪 `~/aos-home`（他自己刪），不動他的行程**；不印環境變數；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 2026-12-14。
