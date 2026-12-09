# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 午 15:55（公司 WSL，頂層，Fable 5.2，**aos 體系裡的 `eca-claude` session**，跑在 `~/aos9` 的 `home-20261209d`）——他第二次 compact；**兩條線在跑**（`p9-human-src-1209` 改工作樹、`p9-ext-switch-1209` 在 scratch 複本等通知）；17:00 前要 push

**一句話**：他 13:44 在 aos 體系裡開這個 session（「事情盡量交給agent做(大部分時候你就直接用claude task subagent)，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。agent做事前也要讀過wf/規矩，簡單工作與雜活除外。」）。14:58 第一次 compact 之後，他答掉三小題、說「我們來看大題」，一題一題談完（第 298～315 段）。今天 13:40 之後的都沒 push。

**還在跑的（通知會回來；不輪詢）**
- `p9-human-src-1209`（opus，agentId `a9c951deaec6623a2`）：安裝程式多帶 `src/human`（人當一隻 agent：llm 那格是不叫模型的小腳本，預設被 ask 時回一句固定的話——**這個預設是頂層定的，他沒答**；擱著等人答的模式留著；不掛新信通知）、使用指南加一節「你自己當一隻 agent」、最後裝 **`~/aos9/home-20261209g`**（只新建這一夾；16:30 還沒到這步就不裝）。16:35 前交。
- `p9-ext-switch-1209`（opus，agentId `a64676ef220ed28fa`）：做 ext 定案的樣子（見下）。**它只在 scratch 複本 `~/.aos/scratch/p9ex2/` 裡做、存成 patch、做完停下回報等通知**（16:25 沒做完也會停下報進度）。
- **我要做的順序**：①`p9-human-src-1209` 交件 → 自己對「程式檔 ≤300 行」「有沒有叫真模型」「`readlink ~/aos9/home` 還是 d」→ 報給他。②然後才 SendMessage 叫 `p9-ext-switch-1209`「可以從新的 HEAD 套 patch、重跑三套、搬進工作樹交件了」（兩條線不能同時改工作樹；17:00 前來不及就明天）。③ext 原型交了之後叫規範線（opus，agentId `af0dec2e42892cff1`，線 `p9-shell-spec-1209`，已交八筆）寫：新開一份**通用規範**（跟介面通用規範同類，名字「擴充通用規範」是頂層舉的例）、`ext/as-kernel.md` 改寫成「X 這一級多帶一個 kernel 領域」、agent・原始碼第7條與 eca 第11條跟著改、洞 215～222 對一遍哪些已有答案；程式線替他定的事記成洞、不自己裁。④ext 交了之後要不要再裝一個版本夾（h）先跟他講。

**他今天下午裁的（原話檔第 298～315 段；尾檔 `proto9/spec/aos-原話/第300段起.md` 約 10 KB，寫前先 `wc -c`，超過 10240 就開 `第<段號>段起.md`，改入口表、上一份導航）**
- 298：洞 208 維持不起不殺、洞 203 維持照轉、公開規矩檔那一句留；**其餘洞先放著，他有空看或踩到再解，不追問**。
- 299、300：帶哪些擴充用清單寫，`.aosm` 只指路（`"agent": "agent/meta.json"` → `ext`）；裝好的 `eca-claude` 先不列 as-kernel（他某天可能叫它「成為 kernel」）。
- 300～302、308：namespace kernel 先擋檔案再全擋、先做「沒列的全都看不到」（最常用）；**不急、慢慢探索**。實測回報 `wf/ws/eca-aos/p9-ns-probe-1209/for-dispatcher.md`（bwrap 可行；看得到的 socket 是後門、bwrap 不轉 SIGTERM、漏清單錯誤難認；七件要他定的先不問）。
- 303～307：**人也是 agent**——走甲（合 agent 介面、沒有模型、他本人操控、用寄信）；不主動提醒新信；人不算 eca；「使用者信箱」不做；mail 留在 agent 子領域（第 306 段作廢，規範現況就是他要的）。iface／iface-check 重做**等明天（12-10），他說開始才開**。
- 309～315：**ext 定案（前面讀錯兩次才對上）**：ext 每一級各管自己底下的——`X ext ls／add kernel`（X 帶哪些平級領域；「成為 kernel」在這一級、不重起）、`X agent ext ls／add goal`（agent 裡面的；「goal算是agent子領域的東西」）、`X eca ext`；`ext rm` 先不做；清單分級（`.aosm` 的 `"meta"`〔鍵名頂層取的〕指到最上層 meta、只寫額外多帶的，有 `agent/` 就算有 agent 領域——他答「對的」）；ext 的規範自己一份通用規範（甲）。

**下午交的（都報過他）**
- 程式：`fb65fe219`、`43a472fe3`（拆 kernlib、`tests/nocli.sh` 擋真 CLI、三個坑、`src/kernel` 能掛在 kernel 底下）；`136d13810`（擴充開關第一版：`agentext.py`，清單只在第一次起來時讀；`eca-claude` 不再是 kernel、`doc/agent.md` 改成請管它的 kernel 起下屬——**這版的 as-kernel 還列在 agent 清單，ext 定案後會搬到最上層、改名 `kernel`**）。三套測試最後數字：`run.sh` 1734／0、`install/test.sh` 115／0、`tool/test.sh` 113／0（25.7、13.2 跟別的測試同時跑會偶發紅）。
- 規範（`p9-shell-spec-1209`）：`a9cf03b8d`（proc 0.5.0、agent 本體 0.5.0、kernel 0.5.0 新第34條「kernel 底下的 kernel」；洞 210～214）、`d7a4df3d9`（agent・原始碼 0.3.0 第7條、eca 0.10.0 第11條、`user.md` 改成「人類就是一隻普通的agent…」；洞 215～223）。
- 只寫回報的：`a3a029e5b`（ns 實測）、`7c8c59182`（人當 agent 走一遍，範例在 `wf/ws/eca-aos/p9-human-agent-1209/example/`）。
- 大題結果與下一步整理在 `wf/ws/eca-aos/原型下一輪-待辦清單.md` 最後兩節。

**`~/aos9` 現況（他正在用、我們跑在裡面；只准唯讀，起停換版裝東西先跟他講）**
- `home` → `home-20261209d`。`e`（`8d926b7fc`）、`f`（`43a472fe3`）已裝沒換；`g` 等 `p9-human-src-1209` 裝。
- 換版要打（報過他）：`aos9-down`（**一定先用舊版**）→ `ln -sfn home-20261209<版> ~/aos9/home` → `aos9-up` → `aoscall ~/aos9/run/main/kernel/procs/eca-claude eca open -a`（離開畫面 Ctrl-] d）。`aos9-down` 會關掉這個 session 的畫面，他要停之前先把 HANDOFF 寫好。
- 換到 `136d13810` 之後的版本他會碰到：沒寫清單的自製 agent 不帶任何擴充；清單只在第一次起來時讀；`eca-claude` 不是 kernel。**真的 Claude Code 在這些新行為下還沒跑過。**

**等他回的（不急、不追問）**：別人 ask 他那隻時預設回一句還是擱著（我照「回一句」做了）；namespace 的七件事；洞 204、205、209～223；舊小題（as-kernel 第1條末尾 pause 那句、`aoscall`→`aosexec`、MaiGPT 的 `__pycache__/` 與腳本安裝、Windows 收件匣的信、月索引 12-09 摘要、家機 `LC_ALL=C` 重跑、12-08 晚記錄檔還沒拆）；舊的超長程式檔（aoslib 974、agentmail 336、tests/15 351、tests/16 375）要不要拆；兩條線在 `/tmp/tmux-1000/` 留下自己開的 tmux socket 檔（p9ns-a／c／d、aos-eca-60c31a8edc）要不要清。

**這個 session 怎麼做事**
- 子 agent 用 Claude Code 的 Agent 工具（背景跑、通知回來再看）：普通 opus、簡單與雜活 sonnet；任務書開頭叫它讀 `wf/workflows/common/rules-card.md`、`proto9/README.md`、`proto9/spec/aos/README.md`。中途改任務用 SendMessage 續同一隻（已結束的也會被叫醒；SendMessage 要先 ToolSearch 載入）。**同一個工作樹不同時放兩條改程式的線**；要並行就叫第二條只在 scratch 複本做、存 patch、等通知。
- 任務書必寫：`~/aos9` 只准唯讀；清 `AOS_*` 才跑；`git archive` 的乾淨複本上測、暫存夾短名字（`~/.aos/scratch/<短名>/`）；不叫真模型；走 `commit-request`、不 push、不刪檔；程式檔 ≤300 行（`agent.py`、`agenteca.py` 剛好 300）；不准 pkill／killall、也不要 `pgrep -f` 加 kill；交件時限。
- `commit-request`：`claim --line <線> <路徑…>`（位置參數）→ `submit --line <線> --files <路徑…> --msg-file <檔>`。**zsh 不拆變數裡的空白：路徑一個個寫**（今天我與一條線各留過一筆串錯的 claim，要用原樣字串 release）。頂層線名 `eca-aos-1209`。
- 頂層親手只做：跟他講話、原話檔、HANDOFF、筆記、待辦清單。寫時間前跑 `date`。
- 他的習慣：題目少、白話、一題一個具體例子、選項最多三個、附推薦；一答就先記原話、再派。「等等」＝要插話。**他講「獨立出來」「子領域」這類結構的話時，先用實際指令的樣子跟他對，不要自己補完**（今天 ext 讀錯兩次、mail 白問一題）。他常在我還在派線時補一句短的（「這個是最常用的」「這算是甲」），每句都記成一段。講原理時分清「規範定的」還是「原型自己定的」。

**不變的規矩**：未經確認不 push（公司 17:00 前、家裡 23:00 各推一次是常設例外）、不開新工作；刪檔要他當場確認；`wf/user/` 只讀；`proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不寫、不刪 `~/aos-home`，不動他的行程；不寫他的 Claude Code 設定、codex 設定與殼設定；不印環境變數的值、金鑰不讀不印；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 2026-12-14；不寫 Claude Code 自動記憶；只有 `main` 一個分支；使用者的 email、姓名、公司、MaiGPT 的主機名與對話內容不寫進 repo、不送外部服務；`~/.aos/scratch` 不清、`~/.cache/aos-commit-queue` 要留；子 agent 不准用 pkill／killall；打與推 tag 先跟他講（tag `spec-1209` 只在本機、沒推）。

**push**：今天 13:40 上一個 session 推過；之後全沒推。**16:45～17:00 照常設例外推一次 `main`**：先確認沒有線在交件、`commit-request claims` 是空的（ext 那條在 scratch 等通知時不算）→ `git fetch` → 能 fast-forward 才 `git push origin main`，不 force；推了幾筆告訴他。
