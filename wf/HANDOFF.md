# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-16 下午 15:45（公司）——`alt` 第五次 compact 前交接

**授權**：今天一律 16:57 push（cron `ef80113d`，session-only；compact 後先 CronList，不在就重排 `57 16 16 12 *`，只推已 commit 的）。程式「測過就裝」：alt 先 scratch 從 HEAD 裝測，再備份 live（`~/.aos/scratch/home-backup-*`）、rsync 換。刪檔要使用者親口說。comp-wsl 的 win-proc／win-ns 使用者自己跟它說，不用管（只有規範的事找我）。

**今天下午已交**：std-impl 併回規範（各領域 impl.md、impl/std/limit、llm/kernel/impl.md；spec/structure-impl.md）；proto9/iface、tool/speccheck 已刪；原話搬 thinking/quotes/；**spec-new 已改名 proto9/spec**（線名 spec-new-1216 照用；中文 proto9/spec-zh）；spec-fix（ns、eca/claude、webchat）；webchat 程式照規範；通用 help（base/cmd/help.md、base/call-help.md，多為建議；程式 aos help、各級 help 往下走、`<動作> help` 講動作）；X/.cost（base/cost.md、base/cmd/cost.md；程式 aos cost，aoscost.py、aosquick.py）；builtin/compact_idle。~/aos/home 已裝到 5ef37477a（help）；aos cost 與之後的還沒裝。跑著的 kernel／agent 仍是早上的舊碼，要重起才換，何時重起使用者定。

**下一步**：
1. **sol、sol2 潤英文**（信 #21、#25；材料 `~/.aos/scratch/spec-polish-1216/`）：sol 管 spec/、base/、impl/，sol2 管 agent/、proc/、llm/、webchat/。它們沒 shell：DONE 後 alt 跑 `python3 proto9/spec/spec/.exec proto9/spec` 與 `… proto9/spec-zh --same-as proto9/spec`，失敗回給它；然後交（線 spec-new-1216）。意思問題它們只列不改，拿來問使用者。
2. **sol 交件後**補 base/impl.md（使用者「都按照建議…規範裡提不提都可以」）：`.cost` 程式最多等 2 秒、程式回 1 時 stdout 丟掉、起不來回 126、表裡 NaN／無限大不擋、AOS_OBJ 是絕對路徑。
3. **潤完後**：sol、sol2 掛 compact_auto（`X agent hook llm add <lib>/builtin/compact_auto`；使用者「等它們潤完再掛」）。門檻已寫 X/agent/compact_at = 54400（使用者「看他的上下文上限，調整到20%」：LiteLLM 報 chatgpt-gpt-6.1-sol 輸入上限 272000）。compact_idle 已掛（1h）。
4. 裝 aos cost＋潤好的規範進 ~/aos/home（scratch 先測）。
5. 疑點待問：impl-split 只搬時間預設、四個 impl.md 只一兩行要不要併回；base/cmd 要不要也拆 impl；名叫 help 的工具／timer 會變成講動作（走 `--`）；agent 各級不列 help 自己那行而 kernel 有列。
6. 舊待辦：Esc 中斷 a2a、agent-1207 README 超大、progress.json、eca_stop 的 hook 鍵 ecaclaudehook 沒帶。

**跑著的**：無子 agent。aos agent：argon、comp-wsl、sol、sol2（後兩個在潤）。
