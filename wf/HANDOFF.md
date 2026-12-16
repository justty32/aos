# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-16 晚 22:50（家機）——`main` 睡前重裝前交接

寫的人：家機的 `main`（`~/aos/run/kernel/procs/repo-aos/kernel/procs/main`）。只調度、跟使用者交流，內容派子 agent；子 agent 不交件，我用 `commit-request` 交（共用索引檔 `thinking/2026-12/README.md` 只走 op）。

**授權**：在家 23:00 push（今晚 22:55 前推，因為重裝會先斷掉 main），其他時間推先問；只 main、不 force。往 `$AOS_HOME` 加東西要他確認。刪檔要他說。fable 用量不用省。

**今晚 compact 後交的**：2d94aa732 llm 第一步程式（aoslater 換字、`$AOS_LLM_KERNEL` 相對路徑算叫不起來、切不成字留原因、`llm set` 只查 target、src/fsm-text、`llm models` 四欄）；11689536f 規範 agent/hook.md 的 done 四鍵、structure.md 寫明頂層 readme 可有「怎麼讀」；fd355c5a8 二乙（litellm 拆成 openai-text／openai-image、oaicli／oaimedia、金鑰旗標與遮蔽、2 與 5 原樣轉回、compact 認新名）＋空的 agent/llm 算叫不起來＋defs/fsm 系統提示連 system-noshell＋doc/agent.md 拆成 agent.md／agent-tree.md；最後一筆是 doc-drift 五題照推薦（code map 整條拿掉、規矩卡 12 KB、審查只留一句、不在時記 progress、LICENSE-docs 與「量額度時」）。

**睡前重裝**：他在另一個終端機分頁跑 `bash /tmp/claude-1000/s/791820443842/scratchpad/reinstall-1216.sh`（停樹→搬開舊 home 到 scratchpad→裝 HEAD→起→驗→換 main 與 argon 的系統提示成新出廠版，argon 原始碼夾 `~/repo/aos-private/argon` 那份一起換）。停樹時 main 的 Claude Code 會被關掉；接回用 `aos exec ~/aos/run/kernel/procs/repo-aos/kernel/procs/main/eca open -a`，再在畫面裡打一次 `/compact` 讓新系統提示生效（Claude Code 續接時沿用舊提示；argon 的 agy 對話腳本會搬開 session.json 讓它開新的），最後 `aos-mount`。session id 在 run 的 `eca/session.json`，重裝不碰。舊 home 備份在 scratchpad（tmpfs，重開機就沒；真要退回從 git 重裝 4207ebb）。計畫全文 scratchpad `reinstall-plan.md`。接回後先驗：MCP（叫一次 `now`）、系統提示是不是新的。

**他今晚定的**：環境變數和相對路徑哪個方便用哪個、沒有先後；空的 agent/llm 算叫不起來；done 事件四鍵寫進規範；文件類照推薦；wca 不換 system-noshell（它沒有讀檔工具），明天 wca 一起看；main、argon 系統提示換新。

**明天**：later.md 的 12 處程式落差（thinking/2026-12/16/later-1216）；experiments 轉正；wca（含它的系統提示與工具）；llm 第三步（擴充 image）→ 四、五（生圖），清單 thinking/2026-12/16/llm-iface-1216/02。

**記著沒做的**：`agent hook llm add '$AOS_HOME/…'` 被當相對路徑拒（later-1216 那批）；程式有、規範沒寫的：事件帶 `"event"`、llm_failed 的 reason／sec／timeout、單次 ask 也發 done（沒實測）；install 拒非空目的夾時訊息尾多印「 2」；AGENTS.md、user.md 括號歷史瘦身另開一輪；extdom 停著手加又 rm 少記 ext-added；`aos stat` 不給路徑跟 which 不一致；argon 寄信與多輪沒測；llm_proxy 12-16 加了 gpt-6.3-astra（未實打，astra／sol 別名先指 6.2，實打步驟在 llm_proxy 的 wf/WAIT_USER.md），他說先記著——以後給 aos 的 llm kernel 登記真模型時用。

**學到的**：這個殼裡 `aos`、`aos-boot` 是 alias 到活樹，子 agent 測試用完整路徑；zsh 裡 `$VAR` 裝的檔名清單不會分字，交件用 `$(…)` 直接展開；eca 停時會 kill 自己的 tmux，重裝不能在 main 裡跑。
