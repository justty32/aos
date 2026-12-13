# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-13 20:15（家機，main/main 寫）——交接在各窗口自己的筆記，這裡只留指標與公司那台 12-14 要接的兩件

- **每個窗口壓縮後先讀自己的筆記入口**（鉤子輸出的第 2 行會印它的路徑）：家機 `wf/ws/main/notes.md`、`wf/ws/alt/notes.md`；公司那台 12-14 起照 `wf/ws/cmain/README.md`（alt 12-13 準備的）。當場的授權、在跑的子 agent、還開著的事都寫在筆記裡，不在這裡重抄。
- 這一條原本是 12-11 公司 WSL 的收工版（約 40 KB，每次壓縮都整條讀回來，但畫面只留得住開頭）。12-13 換成這一條；原文在 `git show 42a92e43d:wf/HANDOFF.md`。下面兩條是從它逐字留下來、公司那台還沒做的：
- **12-14（一）在公司再談（第 418 段「下禮拜一再說」）**：他手動刪 12-11 13:17 留在頁面上的那段測試對話；重貼 Tampermonkey 0.3.4（含 `676f47a01`、`4afc01253` 兩個修正）；重貼後要重起 41319 的 W 看 log（起之前先跟他講）。
- **下一步等他**：重貼 Tampermonkey 0.3.4（`proto9/experiments/maigpt-1209/maigpt.user.js`）。重貼後要看 W/log 的 `up in this tab` 那行是不是 `timers by worker` 與 `ours: yes`（Tampermonkey 本身三點只能這樣驗）；要重起 41319 的 W（額度歸零、W 走新的 `aos`），**起之前先跟他講**。先別把 `newChatBy` 改成 `'address'`。沒走到的兩條退路：hidden 時不拿舊框、quiet() 之後的重查。再跑真頁面仍要他再放行。
