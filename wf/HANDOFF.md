# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 午 13:40（公司 WSL，頂層，Fable 5.2，沒配 aos 的 Claude Code session）——這個 session 照 wf 規矩收尾了；他接下來用 aos 體系（`~/aos9`）開工；沒有 agent 在跑

**一句話**：使用者 13:34 說「按照wf/規矩整理收尾吧，接下來我就是用aos體系來開了」（第 285 段）。今天排的事全交了，剩的都在待辦清單，等他在 aos 體系裡挑。**下一個接手的（不管是 aos 裡的 eca 還是傳統 session）不要自己開工，等他開口。**

**收尾時查過的**
- 工作樹乾淨、`commit-request claims` 是空的、沒有我起的行程。
- `main` 已推（見本條最後「push」那行）。tag `spec-1209`（規範夾整理前的樣子）只在本機，**沒推，要推先問他**。
- 中文版知識庫例行檢查：三頁過期（`wf/source.md`、`wf/source/block-3.md`、`block-4.md`，今天搬 thinking 帶來的路徑字樣），線 `kbzh-1209` 補了（見本條最後）。
- 日索引 `thinking/2026-12/09/README.md` 每份都有列。
- `wf/progress.json` 加了一條 `proto9-next` 指到待辦清單。

**`~/aos9` 現況（他正在用，別碰）**
- `~/aos9/home` → `home-20261209d`（第十七輪＋`aoscall` 介面；帶 `aos-directive`）。舊的 `home-20261209`、`b`、`c` 留著。
- **他 13:30 已經起了 aos9**（kernel 在跑、`aos-eca-…` 的 tmux 畫面他接著）。任何 agent 對 `~/aos9` 只准唯讀、不准起停、不准換版、不准碰不是自己起的 tmux；要換版先請他 `aos9-down`。
- 使用指南：Windows 桌面 `aos9-使用指南.html`＋repo `proto9/install/guide/aos9-使用指南.html`（兩份要一起改；**還沒寫 `aoscall` 介面那一段**）。

**今天交的（都報過他了）**
1. 原型第十七輪＋換版：`9e64e6655`、`ed87a4cbc`。
2. thinking 整夾搬到 repo 頂層：`38840c400`、`4d712d12e`。**新紀錄一律寫 `thinking/<年-月>/<日>/`。**
3. proto9 舊東西進 `proto9/archive/`：`9c92b3472`、`e943c19c9`、`def4317ed`、`4cf4d7142`、紀錄 `9788d5a6e`。現在 `proto9/` 頂層：`README.md`、`spec/`、`experiments/`（`agent-1207`、`maigpt-1209`）、`install/`、`tool/`、`py/`、`iface/`、`user-advice/`、`archive/`。
4. aos9 使用指南：`68895febe`。
5. 規範夾 tidy 收尾：`d9d446da5`、`e3787447f`（報告 `thinking/2026-12/09/規範夾tidy-報告.md`）。規範檔超過大小的已拆成入口＋分件，從入口找條號；`map/` 只記出處；規矩在 `proto9/spec/aos/README.md`。
6. 沒追蹤的建置產物刪了（他親口說的，第 282 段；146 檔，清單在 `~/.aos/scratch/p9-archive-untracked-1209/list-before.txt`）。
7. **`aoscall` 不帶參數進「還是 zsh」的介面**（第 282～284 段）：`60d3476ec`、`d0f155b1d`。程式在 `proto9/experiments/agent-1207/`（`aoscall` 有改，新增 `aoscallsh.py`、`aoscall-shell.zsh`、`tests/shell.sh` 27/0，沒掛進 `run.sh`）；說明在 `proto9/tool/README.md`；同名誰贏的變數 `AOS_CALL_PREFER`（`command` 預設／`target`，不要 export）；三套測試 1536/0、108/0、113/0。正式規範沒動，條文草稿 `thinking/2026-12/09/aoscall介面-條文草稿-1209.md`。回報 `wf/ws/eca-aos/p9-aoscall-shell/for-dispatcher.md`。

**方向（第 278、285 段）**：還沒排的都在 aos 體系裡做。清單在 `wf/ws/eca-aos/原型下一輪-待辦清單.md`（尾巴幾節最新）：洞 185、186、188、199～201；base 三則註裡還成立的三件；iface／iface-check 重做；namespace kernel；eca 當 kernel；「人怎麼當一隻 agent」；`aos9-down` 後 tmux 伺服器還留著；`aoscall` 介面的尾巴；搬 thinking 與整理 proto9 留下的過時字樣。

**等他回的（不急、不追問）**
- 進 `eca-claude` 畫面後：「信任這個資料夾」按掉後正不正常、artifact 在不在（畫面裡打 `/mcp`）。不在就派人查（我沒讀他的設定檔）。
- `aoscall` 介面：試用感想；條文草稿要不要收進規範（草稿推薦另開一份工具包短規範）；`AOS_CALL_PREFER` 要不要換掉 `AOS_` 前綴；沒在跑的 agent 補不出 `say`／`ask`（要補得改 agent 規範）；他用的 zsh 外掛（powerlevel10k、oh-my-zsh、zinit）沒專門測。
- as-kernel 第1條末尾加 pause 那句；MaiGPT 實驗夾的 `__pycache__/`；Windows 收件匣的信要不要搬 `done/`；`aoscall`→`aosexec` symlink；MaiGPT 腳本（`884912edc`）等他照 README 裝。
- 月索引 12-09 那列摘要有一句過時；家機 `LC_ALL=C` 重跑；12-08 晚記錄檔還沒拆。

**原話檔**：`proto9/spec/aos-原話.md` 是入口。**記到第 285 段**，尾檔 `proto9/spec/aos-原話/第274段起.md` 約 9.4 KB；**寫前先 `wc -c`，超過 10240 就新開 `第<段號>段起.md`** 並改三處（入口表加一列、上一列「還在寫」改成最後一段、上一份導航補「下一份」）——下一、兩段就要開新檔。

**傳統 session 再接手時怎麼做事**（他開場逐字：「老規矩，事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。…agent做事前都得讀過wf/規矩再開始。然後用繁體中文跟我對話。」）
- 派線流程（已抄進 `wf/workflows/dispatch/aos-teams.md` 與規矩卡）：大部分任務＝opus 帶 sonnet 蒐集→另一個 opus 彙總→fable 設計→opus 細化→opus 帶 sonnet 實作；低難度（含 tidy）＝opus 帶隊、sonnet 動手。點名 codex CLI 時：astra≈opus、sol≈sonnet、先 `/fast`、設 goal 並確認、少測試、用 `--approve-for-me`。
- 頂層親手只做：跟他講話、原話檔、HANDOFF、筆記、待辦清單、把他的話抄進規矩。線名用 `eca-aos-<月日>`。寫時間前先跑 `date`。
- 他的習慣：題目少、白話、一題一個具體例子、選項最多三個、附推薦（不推薦的理由也寫）；一答就先記原話、再派。
- 今天學到的：①放行大筆搬動前先跑 `commit-request claims`；②Bash 指令的字裡出現刪除指令的名字會被 Claude Code 安全檢查擋，這類字用 Edit／Write 寫；③整夾搬的任務書要寫「git 沒追蹤的跟著搬、不刪」；④`wf/progress.json` 只收 op，`_description` 改不到；⑤他中途放寬規矩時，用 SendMessage 把放寬的那一件與仍然不准的逐條寫給跑著的隊。

**不變的規矩**：未經確認不 push（公司 17:00 前、家裡 23:00 各推一次是常設例外）、不開新工作；刪檔要他當場確認；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不寫、不刪 `~/aos-home`，不動他的行程；`~/aos9` 起停與換版先跟他講；不寫他的 Claude Code 設定（`~/.claude*`、`~/.claude-alt*`）、codex 設定與殼設定（`~/.zshrc`、`~/.bashrc`）；不印環境變數的值、金鑰不讀不印；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 2026-12-14，不碰 `~/code/playground-ak5`；不寫 Claude Code 自動記憶；只有 `main` 一個分支；使用者的 email、姓名、公司、MaiGPT 的主機名與對話內容不寫進 repo、不送外部服務；`~/.aos/scratch` 不清、`~/.cache/aos-commit-queue` 要留；`.aosm` 的規定這幾版不動；子 agent 不准用 pkill／killall；打與推 tag 先跟他講。

**push 與知識庫（收尾最後補的）**
- 中文版知識庫：線 `kbzh-1209` 補了三頁（`c1812e355`；內文搬 thinking 時已經跟上，只換檔頭的正本 commit）；重跑查法什麼都沒印。
- push：13:40 照「公司 17:00 前推一次」的常設例外推了 `main`（到含這一條交接的那一筆）。**之後他在 aos 體系裡做的東西還沒推，17:00 關機前要再推一次得他開口或由他那邊的 session 照常設例外做。** tag 沒推。
