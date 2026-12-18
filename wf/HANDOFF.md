# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-18 晚（家機）——main（窗口）compact 前

寫的人：家機的 main。回覆繁中，白話、短。他在家（12-19、12-20 也在家）。

### 授權與額度
- Claude 這週額度剩約一成，12-19 16:00 重置；原本說 12-19 13:00 後才開工，但他說 compact 完**馬上拆 progress**（他自己決定的，照做，省著用、派 sonnet）。
- 美國高峰時段不做正事，改做理解／裁決／深聊。
- push 照每晚 23:00。老規矩：事情盡量交給 agent，窗口負責跟他說話。

### compact 後第一件：progress.json 拆檔（進度條 `progress-split`）
- 用 aos 的 `$ref` 指示詞：`wf/progress.json` 留骨架，各類一檔放 `wf/progress/`，骨架用 `{"$ref": …}` 指過去。
- 類別先照窗口擬的：進行中、等使用者、小事雜物、暫停、遠期、凍結；**進行中和等使用者他嫌多，要再往下拆**（進行中按題目：eca、llm、規範、程式尾巴…；等使用者按要他裁／要他做／要他談）。
- 要改：`wf/tools/commit_queue*.py` 的 progress_upsert／delete 順著 `$ref` 找條目、新條指定類；`wf/tools/compact_reload.sh` 展開；AGENTS.md 等指路；順便逐條對 git log 清掉做完的。分好先給他看再交。

### 今晚裁的（都已進 progress、commit 到 489caeb5f）
- **B 段**（`eca-override`）：走乙，eca 上 `history rm|set|summarize` 直接拒絕噴 error，match 整套拿掉；Esc 當失敗、Interrupt 發 eca_stop、/clear 作廢欠著的。開工前再跟他審一次。接手夾 `thinking/2026-12/18/eca-override-1218/STATUS.md` 末尾有初裁。
- **eca-kernel**（新條）：eca 不脫離 agent 規範、eca-llm 留；eca-kernel 限一台電腦同時開的 CLI 數與 cpu/mem 總和；細節讓 fable 規劃初版給他看。
- **插話**：opus 研究可行（`thinking/2026-12/18/eca-interject.md`，stream-json 輸入），要一次 haiku 實測；cost 要跟著改。
- **規範題**（`p9-talk-later`）：hook 清舊的拿掉；tooldef 規範寫 X tooldef 優先（規範還沒改）；timer 不進擴充；審核 kernel、公司成員模型結掉；擴充＝子領域已結（base/main.md 的 Godot 比喻）；誠信等 C 與 kernel 之後，他補了比喻：`.decl` 像 C 函數宣告，宣稱符合介面像 C++ 繼承 virtual class（後者規範還沒寫法）。

### 家機的樹（今晚掛的）
- repo-aos 底下：main、argon（agy，重建、模型 `gemini-pro-orchestrator-neon`）、astra（**fsm**，不是 codex；preset review＝ChatGPT astra）、fsm-claude（preset claude-chore＝haiku）。源夾都在 `~/repo/aos-private/`（本機 git，無遠端）。
- 頂層 kernel 底下 llm kernel `llm-proxy`；LiteLLM 背景跑（`setsid nohup ./start_litellm.sh`，log `~/aos/litellm.log`），Anthropic key 他放的、ChatGPT 登入已轉（到 12-28）。fsm 起時要 `--env AOS_LLM_KERNEL=$HOME/aos/run/kernel/procs/llm-proxy`。
- 港口已重跑 aos-peer-setup，`.exec` 指安裝那份。

### 之後（額度重置後）
修 A/D/C 必改 → astra 審 → 縮小版 B 段 → 插話 haiku 實測 → fable 規劃 eca-kernel → tooldef 規範那句。
