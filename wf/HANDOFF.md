# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-16 下午 16:15（公司）——`alt` 第六次 compact 前交接

**授權**：今天一律 16:57 push（cron `ef80113d`，session-only；compact 後先 CronList，不在就重排 `57 16 16 12 *`，只推已 commit 的）。程式「測過就裝」：scratch 從 HEAD 裝測→備份 live→rsync。刪檔要使用者親口說。comp-wsl 的實作事使用者自己跟它說，規範的事找我。

**下午已交、已裝**：~/aos/home 已裝到 a9366ef1e（備份 ~/.aos/scratch/home-backup-1216-1604）：含 aos help、aos cost、compact_idle、潤好的英文規範。規範潤稿 6ec3c6ce5（sol／sol2 潤 61 檔，opus 對照改回 26 處意思跑掉的）；九條衝突照「全照建議改」b176acb3b（含 base/impl.md 標準 aos cost 的細節）；Windows ns 例外 a9366ef1e（comp-wsl 信 #38：瀏覽器的洞、沒寫 fs 照樣起；七處實作差異記進 proc/ns/impl.md，使用者還沒逐條定），已回 comp-wsl #39。筆記 thinking/2026-12/16/spec-polish-1216。

**重啟**：跑著的 kernel／agent 多是早上 08 點的舊碼（aos help／cost 這種每次叫的指令已是新的）。使用者要「能只針對特定 kernel 或 proc 重啟」（他說這是很好的功能）：做法是對管它的 kernel `kernel kill <id>` 再 `kernel start <id>`。sol2 16:10 已這樣重啟試過：hook、timer、對話紀錄都在，問它先前的事答得出，agent help 是新的。其他（argon、sol、eca 的 Claude 們、三層 kernel）還沒重啟，等使用者說；eca 重啟會打斷視窗裡的對話。

**sol／sol2**：潤完。都掛了 compact_auto（llm，門檻 X/agent/compact_at=54400＝272000 的 20%）與 compact_idle（done，閒 1h）。sol2 重啟後問了一次，用量 31.5 萬，compact_auto 應會壓一次——還沒確認壓成功（看 X/agent/save.json 的 history 長度，原 376）。

**待問／舊待辦**：base/cmd 要不要拆 impl；名叫 help 的工具／timer 會變成講動作；agent 各級不列 help 那行；comp-wsl 七處 Windows 實作差異要不要正式定；Esc 中斷 a2a；agent-1207 README 超大；progress.json；ecaclaudehook 的 eca_stop 沒帶 hook 鍵；cost-kernel-1216/02 12 KB。

**跑著的**：無子 agent。
