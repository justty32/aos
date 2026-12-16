# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-16 晚 21:45（家機）——`main` compact 前交接

寫的人：家機的 `main`（`~/aos/run/kernel/procs/repo-aos/kernel/procs/main`）。只調度、跟使用者交流，內容派子 agent；子 agent 不交件，我用 `commit-request` 交（共用索引檔 `thinking/2026-12/README.md` 只能走 `--ops-file` 的 month_bump／month_set）。

**授權**：在家 23:00 push（今晚還沒推，origin 之後已有 6 個以上 commit），其他時間推先問；只 main、不 force。往 `$AOS_HOME` 加東西要他確認。刪檔要他說——今晚他說「該刪的都刪」：`~/.aos` 已整個刪掉（以後暫存只放 session scratchpad）。fable 用量不用省（他有 reset 機會）。

**今晚交的（都已 commit）**：a4dd66b6d hook 搬到 proc/hook＋Argon 尾巴；8e6449a1a 文件對上現況；d13f46e2c install 帶 eca-usage、結三條 progress；0e13bd088 agent 入門指南（系統提示、doc/agent.md 地圖、規範「怎麼讀」、三份 impl.md）＋讀檔工具認 `$AOS_HOME`／`$AOS_AGENT_SELF`／`$AOS_KERNEL`；22f359ed0 七題照推薦（ext 四鍵、kill 對 add 的不記狀態、aosmt 物件 meta 與 `$AOS_HOME/`、aos misuse、which.md、iface .aosmi）；2d966d1c1 新條 `base/req/later.md`「之後要跑的程式」（原「登記的一行」，程式 12 處落差在 thinking/2026-12/16/later-1216）。家機活樹：補了 `bin/eca-usage`；argon 掛在 repo-aos 底下，原始碼夾 `~/repo/aos-private/argon`（新開的本機 git repo，沒有遠端）；`/clear` 寫回 session id 驗過、通過。活樹其餘仍是舊版，重裝等他說。

**還在跑（compact 後會收到通知）**
- fable 改 llm 規範（審過、必修一處＋七條建議＋他三題的答案：通用格式名 OK、not kept 那樣分 OK、`$AOS_LLM_KERNEL` 相對路徑算叫不起來）。改完 → 交件（兩棵樹 llm/、agent/image/ 新子領域、agent/image.md 刪掉等）。
- opus 審 llm 第一步的程式（aoslater.py、agentsrc／agentcalls／agentext／agentround／agentcompact／agenthelp、llm-kernel 四欄與 -j、install 的 mkfsm→src/fsm-text）。審過 → 修必修 → 交件；`$AOS_LLM_KERNEL` 相對路徑要擋（他裁的）；`llm set` 檢查範圍照規範只查 target 還是整行，看審查。
- llm 介面接著的步：二乙（直連改名 openai-text 拆開、後面回的 2 原樣轉回）→ 三（擴充 image）→ 四、五（生圖）；程式清單在 scratchpad `llm-spec-1216.md`、計畫在 `llm-iface-1216.md`（scratchpad 會清，要用先搬進 thinking）。

**他今晚定的**：裝和更新晚點談，版本以後走 git release；experiments 轉正、wca 等明天；公開／私有 repo 等之後；llm：看圖做成擴充 image、生圖檔名 image-gen.md、其餘照推薦；七題全照推薦、讀檔工具多認兩個變數、write_file 跟著換但只准寫 cwd。

**等他的**：doc-drift 五題（code-map 那條鏈、8 KB 門檻、persist 審查流程、「只記進度」那句、LICENSE-docs 與規矩卡 eca-usage 例外）；agent 指南兩題（structure.md 要不要寫明頂層 readme 可多一節「怎麼讀」、defs/fsm 與 wca 的 system 要不要換成 system-noshell）；`install/agent.md` 只剩 4 bytes。

**學到的**：這個殼裡 `aos`、`aos-boot` 是 alias 到活樹的 bin，子 agent 測試要用完整路徑；`aos-comp-wsl` 在 GitHub 上是空的；共用索引檔 commit-request 不收檔、只收 op。
