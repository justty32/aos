# 筆記

比 [memory](memory.md) 長、分類放的整理與本機現況，memory 沒有或不夠細時來這裡。這份只放必要的事和導航。要查的坑與格式在 [library.md](library.md)。

## 必要的事

- 現在的開發在 `proto9/`；`proto8/` 12-04 後沒再改。
- 家機（Manjaro）與公司 WSL（Ubuntu）輪流開發，repo 都在 `~/repo/aos`，只有一個 `main`。
- 安裝在 `~/aos/home`，活樹在 `~/aos/run`（公司那台的根是 `~/aos/run/root`）；跑起來的東西各台各有，不跟 git 走。
- 被派出去的 agent 不碰活樹與安裝；要跑 aos 就用 `tools/scratch up`。
- 使用者的偏好與確認邊界在 [user.md](user.md)，不在筆記裡。

## 導航

別處提到筆記時，用 `notes/<類別>/<檔名>` 稱呼。

### dev：開發

| 檔案 | 內容 |
| --- | --- |
| [conventions.md](notes/dev/conventions.md) | 程式碼慣例與結束碼（寫的是 proto8 的程式）。 |
| [git-layout.md](notes/dev/git-layout.md) | 只有一個 `main`、不開 worktree 分支，以及跨機與交接。 |
| [planning.md](notes/dev/planning.md) | 想法從討論到規格的落點。 |
| [recipes.md](notes/dev/recipes.md) | 任務類型對應的一行做法。 |
| [design-and-verify.md](notes/dev/design-and-verify.md) | 動手前先查、先量、先問；設計線與施工線怎麼分。 |
| [review-and-live-check.md](notes/dev/review-and-live-check.md) | 獨立審稿員怎麼問，哪些東西要拿真的來跑。 |
| [editing-docs.md](notes/dev/editing-docs.md) | 改規矩檔、改文件與知識庫時的坑。 |
| [spec-zh.md](notes/dev/spec-zh.md) | 改規範只改英文；中文頁怎麼產生與同步。 |
| [splitting-files.md](notes/dev/splitting-files.md) | 檔案太大或資料夾太雜時怎麼拆，封存怎麼做。 |

### team：派工與隊伍

舊入口頁 [team/index.md](notes/team/index.md) 講誰來做。

| 檔案 | 內容 |
| --- | --- |
| [index.md](notes/team/index.md) | 角色分層、模型分級、選人判準的入口。 |
| [layers.md](notes/team/layers.md) | 一、角色三層。 |
| [choosing.md](notes/team/choosing.md) | 分級、token 消耗、選人判準、方案、context、信箱。 |
| [grades.md](notes/team/grades.md) | 使用者定的聰明度分級總分。 |
| [speed.md](notes/team/speed.md) | 執行速度、時程與逐模型的指揮心得。 |
| [plans.md](notes/team/plans.md) | 訂閱方案與時間軸的現況。 |
| [context.md](notes/team/context.md) | 每層管自己下級的 context。 |
| [roles.md](notes/team/roles.md) | 誰做什麼。 |
| [patterns.md](notes/team/patterns.md) | 隊形與流程心得。 |
| [claims.md](notes/team/claims.md) | 領地登記。 |
| [resources.md](notes/team/resources.md) | 螢幕、鍵鼠、主工作樹這類獨佔資源的鎖。 |
| [waiting-and-mail.md](notes/team/waiting-and-mail.md) | 等隊員要帶逾時，以及讀信的時機。 |
| [claude-subagents.md](notes/team/claude-subagents.md) | 派 Claude 子 agent 的坑。 |
| [model-notes.md](notes/team/model-notes.md) | 模型使用心得。 |
| [sessions-and-argon.md](notes/team/sessions-and-argon.md) | 同機 session 傳話，以及與 Argon 共同設計。 |
| [codex-sandbox.md](notes/team/codex-sandbox.md) | codex 隊員的沙箱、派工時的幾條、每段試玩。 |
| [sol-crew.md](notes/team/sol-crew.md) | 帶 sol（agent-fsm）隊員的做法。 |
| [sol-agent-fsm.md](notes/team/sol-agent-fsm.md) | sol 走 agent-fsm 的做法。 |

sol 兩頁裡有「已移除」的舊現況；現在用不用 sol 以 [user.md](user.md) 為準。

### deploy：機器與環境

舊入口頁 [deploy/index.md](notes/deploy/index.md) 講開發環境與指令。

| 檔案 | 內容 |
| --- | --- |
| [index.md](notes/deploy/index.md) | 開發環境、指令、外部工具的入口。 |
| [machines.md](notes/deploy/machines.md) | 兩台機器的差異、外部工具與環境變數。 |
| [company-wsl.md](notes/deploy/company-wsl.md) | 公司 WSL 特有的帳號與監看門檻。 |
| [model-endpoints.md](notes/deploy/model-endpoints.md) | 模型端點與 LiteLLM。 |
| [watchdog.md](notes/deploy/watchdog.md) | 公司 WSL 的看門狗看什麼、怎麼停與加。 |
| [alt-backup.md](notes/deploy/alt-backup.md) | alt 的備援 agent。 |
| [proto8-commands.md](notes/deploy/proto8-commands.md) | proto8 的建置流程與指令表。 |

### aos：本專案跑著的系統

| 檔案 | 內容 |
| --- | --- |
| [install.md](notes/aos/install.md) | proto9 的安裝、起停、換版與完成條件。 |
| [live-tree.md](notes/aos/live-tree.md) | 活樹與 `~/aos` 底下各夾的現況。 |
| [agent-definitions.md](notes/aos/agent-definitions.md) | 自己寫 agent 定義時要注意的事。 |

### history：歷史，查來源時才看

| 檔案 | 內容 |
| --- | --- |
| [agents-md.md](notes/history/agents-md.md) | AGENTS.md 各條是誰哪天定的。 |
| [readme.md](notes/history/readme.md) | 從根 README 搬出來的開發史。 |
