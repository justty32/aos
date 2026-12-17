# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-17 17:00（公司）——`alt` 收工交接（push 前）

寫的人：公司的 `alt`。只調度、跟他交流；什麼都可以派 agent。回覆繁中、白話、短。他 17:20 下班，17:00 說「可以推了」。

### 授權與規矩（本 session）

- 審查交 argon（寄信，標題「審 <commit>」）。交件 `--rm` 只給一次；`wf/progress.json` 用 `progress_upsert` op。
- 他同意：執事、翻譯員、港口都用 `~/.claude-alt`（「執事和翻譯員以後都用claude-alt」「港口也改用claude-alt」）；`~/.zshrc` 可以改（「zshrc也可以改」）。
- 他另開了一個 aos 體系外的 Claude session（名「AOS體系外身分」）幫忙裝活樹，用 SendMessage 聯繫；紀錄在 `~/.aos/scratch/live-1217.md`（每步與怎麼退）。

### 今天傍晚上了活樹的

- `~/aos/home` 換成 `82e4a10f4`（備份 `~/.aos/scratch/home-backup-1217-1653`）。舊名路徑斷了：alt、comp-wsl、smr、smr_ht 的實例檔還指 `lib/agent-1207/*`、跑著的 aos-mcp 找 `lib/aos/aos`，**窗口在新 home 補了相容連結** `lib/agent-1207/{aos-mcp,eca-a2a-hook,eca-guard-hook,eca-steps-hook,timerproc}`、`lib/aos/aos`。**明天**：改實例檔路徑後拿掉相容連結（重裝會把它們蓋掉，重裝後要再補或先改實例）。
- user 節點：`ext add kernel`、`attention`；底下 butler（opus）、translator（sonnet），都帶 `CLAUDE_CONFIG_DIR=~/.claude-alt`；`hook new_mail mail_copy`；執事真模型驗收第 1 條過。`~/.zshrc` 的 `me()` 換成呼叫 `$AOS_HOME/bin/me`（備份 `zshrc-backup-1217-1653`）。**沒做**：寄一封真信從頭驗執事；個人 standard.json／limits.json。
- 重啟過（kill＋start）：argon、chores、comp-wsl、sol、sol2、guanyu 底下 6 隻、webchats-maigpt；llm-proxy 等 18:40 額度。alt 與 repo-aos kernel、root 沒重啟（跑舊程式）。
- 港口：`peer-manjaro`（root 底下，`~/.claude-alt`，peer-clock 每 30 分）；舊的改名 `peer-manjaro-old-1217` 停著留底，刪要他說。`aos-hub` 私人 repo 已開，第一封測試信（alt → 家機 repo-aos/main）在 hub 上。家機清單在 link-sandbox-1217/15-上線.md。

### 17:00 之後（推完之後才發生，已 commit 未 push）

- **他：「~/.aos刪掉。相關的東西放入~/aos/scratch。以後不要再有~/.aos」**。已做：`~/.aos/scratch` 整個搬到 `~/aos/scratch`（377 項，內容沒動）、`~/.aos` 刪。**本檔與舊交接裡的 `~/.aos/scratch/…` 一律讀成 `~/aos/scratch/…`**。repo 裡約 100 檔還寫 `~/.aos`（guard 的 SCRATCH 預設、wf/tools/hand-in、scratch-sweep、wf 規矩 user.md／rules-card、規範 base/home 與 cost、tool README、.gitignore）：明天派 fable 全改，規矩文字先給他看；thinking/ 與 proto8 是歷史不動。
- 他 17:20 關機。換版沒全好：alt、repo-aos kernel、root 跑舊程式，llm-proxy 沒重啟——明早 aos-boot 後都是新的；開機後先確認全部起來。

### 明天

0. 開機後確認全部節點起來（新程式）；派 fable 改 `~/.aos` 的引用。
1. 重裝補 `e4efa81f2`（leave_set、下班前出港；執事照新原始碼夾重起、掛 leave-ask 的 timer），先改實例舊路徑。
2. argon 在審：24a8e48b2、8cbdbda22+82e4a10f4、79566fe26+530eda091（+3116a931d）、65ca9fbef+e4efa81f2；收到照審查派修。
3. comp-wsl 在做 Windows：先從 WSL 裝到 `C:\code\aos\home`（C:/code 當 ~/），再寫 Windows 上 git clone 後在 PowerShell 跑的 install。他要設 `AOS_HOME=C:\code\aos\home`、PATH 加 `...\home\bin`。舊 `C:\Users\WG-Guanyu\aos\` 刪要他說。
4. llm-proxy 新節點 18:40 後讀信 82–85、89（修 start_litellm.sh 的乾淨環境；那 repo 提交要他同意）。
5. 流水線員工（cost-llm 14–19）全裁；施工排在第二段之後，還沒派。

### 記著沒做的

ext-register 第 0、2 批起；規範 timer 補 cannot-be-called；fake-llm --help；tool/ 底下舊條號與大 README；eca-sleep（不急）；llm limit 沒程式；webchat s1 forget；ns 擋路；chores 警報。
