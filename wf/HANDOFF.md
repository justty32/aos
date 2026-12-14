# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-14 13:40（公司 WSL，窗口 root/repo-aos/main 寫）——交接在各窗口自己的筆記，這裡只留指標與公司那台今天的現況

- **每個窗口壓縮後先讀自己的筆記入口**（鉤子輸出的第 2 行會印它的路徑）：家機 `wf/ws/main/notes.md`、`wf/ws/alt/notes.md`；公司那台的實況在 [`wf/ws/cmain/03-1214實況.md`](ws/cmain/03-1214實況.md)。公司這個窗口（`~/aos9/run/root/kernel/procs/repo-aos/kernel/procs/main`）沒有筆記檔（`~/aos9/persist` 不存在），當場的事先寫在這一條。
- **12-13 那一條留下的兩件 wca 事項結束了**：重貼 Tampermonkey 0.3.4、W 從新的 `~/aos9` 起、log 有 `up in this tab`，12-14 早上都做完（進度條 `wca-real-page`）；他 12-14 13:2x 再說一次「tampermonkey重貼好了，那些應該都OK了。」。只剩 AxiosError 400 沒查，要查或送話前先問他。
- **push**：公司照例 17:00 前推一次（窗口排 16:50）；其他時間不推。
- **今天在這個窗口做的**：`kernel exec --env`（kernel 第36條）與改名呼叫（第37條；先做成 `kernel mv`，他 13:2x 說「可能還是要用kernel rename」，正在改名）。都還沒裝進 `~/aos9`；換版由他自己跑 `aos9-switch all --go`，跑之前要先卸掉 `~/aos9/mnt/agents` 的掛載（掛著時換版會拒絕、什麼都不停）。
- 上一條（12-13 20:15 家機 main/main 寫的）在 git 歷史。
