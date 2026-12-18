# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-18 13:20（公司）——`alt`（窗口、派工）第三次 compact 前

寫的人：公司的 `alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。回覆用繁中，白話、短。

### 授權與分工

- **派工**：小修派 opus（effort high）；設計、大施工派 fable 指揮 opus（記憶 `small-tasks-opus`）。context 的百分比是他設定的 30% 上限裡的百分比，不必提早換手（記憶 `context-percent`）。
- **審查**：他說「派opus審」「都審」。審查同時派 opus（Agent）和 **astra**。
  - astra 是 repo-aos 底下的 fsm，原始碼夾在 `~/aos/scratch/fsm-astra`，現在經過 llm-proxy 的 preset `review`。他說「留著」。
  - astra 沒有殼，所以要先把 `git show <c>` 寫到 `~/aos/scratch/astra-review-1218/<c>.diff`，再寄信請它審。
  - argon（agy）早上額度用完，13:00 恢復，模型已經換成 neon。
- **push**：「push就等今天下班前」。17:00 推三處，只推 main，有衝突就停：
  - `~/repo/aos`：領先約 43 筆；
  - `~/repo/aos-comp-wsl`：`40fc4f5`、`8eabf01`、`83af163`，加上 comp-wsl 之後交的；
  - `~/repo/llm_proxy`：到 `d21aeed`。

### 今天做完的（13:20 前）

- **審查**：call-abi 與 llm-carry 的 6 筆審了四輪，全部通過。
  - 修正：`6d614834c`、`bd366fb5b`（call-abi）；`e4f38d587`、`3f304e196`、`7d29fa36e`（llm-carry）。
  - astra 的報告在 `~/aos/scratch/astra-review-1218/astra-report*.md`。
- **重裝**：`~/aos/home` 換成 `7d29fa36e`。
  - 備份在 `~/aos/scratch/home-backup-1218-1241`。做法是在暫存夾裝好、試過，再整個換上。
  - 相容連結補回了：`lib/agent-1207/*`、`lib/aos/aos`。alt、comp-wsl、smr、smr_ht 的實例還指著它們。
  - 重起了這些：argon、sol、sol2、astra、chores；guanyu 底下 6 隻；執事、翻譯員；llm-proxy。
  - 沒重起：alt、repo-aos kernel、root、comp-wsl、peer-manjaro、webchats。
- **執事**：多了工具 `leave_set`，timer `leave-ask` 每 30 分鐘一次，帳號仍是 `~/.claude-alt`。
  - 用真信驗過：執事寫了一張「[可疑]」條子，因為我在信裡指示它怎麼分類，反應是對的。
- **`.zshrc`**：備份在 `~/aos/scratch/zshrc-backup-1218-*`。
  - PATH 加了 `$AOS_HOME/bin`；
  - 拿掉了 aos、aos-shutdown、aos-mount、aos-unmount 的 alias；
  - `aos-boot` 改成函式，保留 `env -u CLAUDE_CONFIG_DIR`；
  - `me()` 改叫 `aos-me`。
- **p9ft**：重掛了。舊的行程卸載後沒有自己結束，我手動停掉。
- **llm-proxy 上線**（他說「讓llm-proxy上線吧」，選項框選了「可以打」「可以 commit」「設成它的系統提示」）：
  - 名單 `~/repo/llm_proxy/aos/conf.json`：模型 sol、astra、luna、smart-good、smart-and-can-see-image；preset chore、work、review、see。
  - 提示接在它的 `agent system` 後面，舊的備份在 `~/aos/scratch/llm-proxy-system-backup-1218.md`。
  - `llm-setup` 跑過了，窗口是 alt。
  - sol、sol2 改走 `work`，astra 改走 `review`，timeout 都是 600。舊的 llm 行在 `~/aos/scratch/fsm-llm-backup-1218.txt`。
  - 實測三隻都回 ok。
- **comp-wsl**：
  - Windows 的 `aos-shutdown` 做好了（`83af163`）。
  - 刪了 Windows 樹 `C:\code\aos\run\kernel`（pid 36076）。
  - `C:\code\aos\home\abin` 不是它建的，裡面沒有 `aos-shutdown.cmd`。已經告訴他，PATH 由他自己改。
  - 他裁了：Windows 的 mount 用 **ProjFS**（他已經用管理員開好了），並且跟著改名成 `aos-kernel`。

### 在跑的

- **comp-wsl 卡過一次**：它 12:02 起沒動。原因是畫面關著，那一輪背景派出的子 agent 隨那一輪結束就沒了，`win-kernel/projfs.py` 寫到一半、還沒 commit。
  - 13:18 寄了 #197，請它在前景做完：先改名 commit 並回 PROGRESS，再做 ProjFS 真機測試並回 DONE。
  - 盯著它。做完以後重起它。

### 下一步

1. 等 comp-wsl 交件，重起它。
2. 17:00 推三處。
3. 之後：
   - 改掉實例裡 `lib/agent-1207` 的路徑；alt 重開前拿不掉相容連結。
   - bin 的過渡舊名，照 `~/aos/scratch/bin-rename-live.txt` 收掉，例如 webchats 的 test 那隻還用 `bin/webchat-llm`。
4. 小尾巴：
   - `proto9/lib/base/req/layout-check:49` 還印舊名；
   - `base/cmd/main-detail.md`（英文）、`base/readme.md` 快滿 8 KB；
   - `proto9/tool/README.md` 已經超過 8 KB；
   - 補型別（progress `call-abi-rest`）；
   - preset 收陣列（llmkconf 還不收）。
