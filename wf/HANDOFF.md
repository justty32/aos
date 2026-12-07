# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-07 下午 14:53（公司 WSL，eca-aos，Opus 5.5）——第五次 compact 前：總題目頁 14 題、搬移 7 題、第八輪洞 4 題都問完；條文子 agent（第 99～115 段）還在跑

**狀態**：原話寫進兩份原話區到第 115 段（[agent介面-1207](../proto8/thinking/2026-12/07/agent介面-1207.md)、[UA](../proto9/user-advice/20261207-aos呼叫格式.md) 檔尾）；**第 116、117 段只在 [筆記](ws/eca-aos/notes.md)，條文子 agent 回來後補進兩份原話區**。最後交件 7af407969（原型第八輪，我重跑 609／17 全過）。本機領先 origin 約 94 個 commit，**16:50 照例 push**（16:45～17:00 不交件）。

**session 內授權**：照舊——他的話逐字記進 thinking 與 UA 原話區（續記第 118 段起）；大題一次一題、甲乙表＋推薦（他也會要「一次性全列出來」）；小細節 AI 定、標「AI 取的」；交件走 `wf/tools/commit-request submit --line call-format-1207`；只准 gpt／chatgpt 系模型；「允許直接動我的原文」（第 63 段，限規範條文）。

**下午後段定的（第 98～116 段，詳見筆記）**
- 99～102：開 kernel v0.1.3：exec 開 `X/log` 接 target 輸出、一起來就死附最後幾行（log 細節等 log 規範）；BODY 改叫 PROC；exec 起的本體直接住 `X/kernel/procs/<id>`（不另開、不連結），對它 rm 拒絕、要 `rm --kill`；位置是實作（以後 FUSE 可連 `/proc/<PID>`）。第 14 題甲乙都要：cancel 發 `cancelled` 事件＋`ctl cancel <id>`。
- 103、104：「包好」規則（呼叫格式 v0.0.10）：頂層只放呼叫格式的與 proc 的 state／log／src，其他進 `X/<領域>/`；檢查程式 `layout-check`；kernel 自己的 log 放 `K/kernel/log`。
- 搬移 7 題：1 甲（先 API 模型那條）；2 乙（停了留著、`kernel start <id>`、`ls -l`）；3 甲乙都要（env 名 `AOS_KERNEL`、不避 proto8；agent 也當 kernel 開新版）；109 三對各歸各層（pause／resume 歸 proc 可選、stop 歸 proc、start 與 sleep／wake 歸 kernel，kernel 停時記 sleeping、再起自動醒）；4 ws 退場→cwd 丙（kernel `exec --cwd`＋proc 可選 `cwd`／`cwd set`、原始碼預設 `S/agent/cwd`）；5 `$AOS_HOME` 照 apt（bin／lib／src／tool／iface／doc，執行中的放外面）；6 mail 另開領域；7 timer 甲；mail、timer 都是 agent 子領域（timer 是 agent 自己開、不登記 kernel 的 proc）；**使用者專區他回家想**（以後另一版：使用者如何喬裝混入 agent 群）。
- 116（第八輪洞 4 題）：1 甲 包裝要拆收尾（呼叫格式新版補）；2 甲 goal 第 N 次＝總共；3 甲 有 `.sock`／`.exec` 的 proc 自己也收 `state`、`log`；4 乙 `ctl stop` 時回完手上的呼叫、kernel kill 等 5 秒再 SIGKILL。AI 擬定：75 只扣最後一個 NUL 起（實作）、76 照現況英文寫是誰、78 chat 3 優先、80 根基是 sock 檔不硬寫路徑。

**下一步（compact 後）**
1. 等**條文子 agent**（第 99～115 段：kernel／proc／agent 新版、呼叫格式 v0.0.10、`$AOS_HOME` 佈局改 iface.md／py、iface-check 提醒改 stdout、搬移 README 記選擇；不 commit）通知 → 抽查、重跑 `proto9/py/tests/*.sh`（aos-home.sh 不單跑）→ 補第 116、117 段原話 → 交件。
2. 再派一條條文：第 116 段 4 題＋AI 擬定 4 條。
3. 派**原型第九輪**（`proto9/experiments/agent-1207/`）照第 99～116 段：PROC 改名、本體直放 `procs/<id>`、rm 拒絕、`X/log` 接 target 輸出、`K/kernel/log`、start、sleep／wake、`ls -l`、`--cwd`、`cwd`／`cwd set`、`AOS_KERNEL`、agent 當 kernel、cancelled＋cancel <id>、包裝拆收尾、goal 總次數、proc 收 state／log、stop 回完、kill 5 秒；`layout-check` 驗頂層。驗收 run.sh、real.sh 全過、pgrep 無殘留。
4. 16:50 push。

**以後另出一版的（先放著）**：before_shell 事件、llm kernel 規範、檢查時准做哪些呼叫、複合領域盟約、比佈局常用詞、依格式自動配檢查程式、log 規範、使用者專區（喬裝混入 agent 群）、mail 與 timer 條文（搬移第 6、7 步）；`quad-1206` 照新規範改；proto8 安裝與公司五項。

**還開著（承前）**：頂層規範五題等 v0.2；新 fsm agent 要不要取代 `py/agent`；`ctl_split` 測試偶爾失敗。
