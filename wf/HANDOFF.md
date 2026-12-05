# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-05 傍晚（家機，main-alt，`.claude-alt` 帳號，Fable 5.2）——試玩組 try-1205 做完交給使用者玩；fsm agent 照 fable 規劃重寫；小尾巴全收

**狀態**：使用者在家機終端機前，直接找 main-alt（不經 main）。今天所有 commit 在家機、**沒推**（origin/main 之後約 50 個），照常 23:00 一起推。沒有子 agent 在跑，沒有殘留行程，工作樹乾淨。

**session 內授權**：開場逐字「請先通讀wf/規矩，看看狀況。事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。agent做事前也要讀過wf規矩，簡單工作與雜活除外。請用繁體中文跟我對話。」；要他判斷的跳選項或列甲乙附推薦，他多半答「都按照推薦」；push 只有 23:00 那次。

**這個 session 做的**（原話在 [介面表示規範-1205](../proto8/thinking/2026-12/05/介面表示規範-1205.md) 第 70～72 段；之前的第 1～69 段是上一棒）：
- 自動記憶兩條照使用者「自動記憶那兩條刪掉」刪了；「實作前先找現成的」抄進 [user.md](workflows/common/user.md)（`b0719d224`）。
- 進度檔盤點後移除 12 條（`462751cae`），剩 31 條 open。
- kernel/proc 舊擬與草稿的舊 obey 說法改完（`4c2918bce`）；檢查訊息改印完整路徑（`fd97f36a2`）；沒有可寫 cgroup 時 kill 只拒絕 kernel 自己起的（`1058380c7`，`aos-kernel` 拆成 `aos-kernel`＋`aos_kernel_lib.py`）；`K/exec` 的 obey 打錯回 125（`aa2867e88`）；`cpp/aos-procfs` demo 的 `--obey` 拿掉（`2cbc6c1cc`）。
- **試玩組** [`proto9/experiments/try-1205/`](../proto9/experiments/try-1205/README.md)：`./try up [--fake]` 起 root kernel → llm kernel（包本機 LiteLLM 的 gpt 系）＋普通 kernel → fsm agent bob。fsm agent 照 [fable 規劃](../proto8/thinking/2026-12/05/fsm-agent規劃-1205.md) 重寫（`d7d3db108`）：169 行普通 proc、表三格、每格是 `aos-call` 叫得動的外部程式、跑的時候不寫檔。使用者定的：「應該說是甲」（超輕量普通 proc、不要一直寫檔、外接的都對上介面）、DLC 三塊都上（「1.好。」）、`state` 只在起來時寫一次（「甲」）。測試 fake 81、`--real` 87、`proto9/py` 93，全過。
- **教學頁**：桌面 `~/Desktop/aos-試玩組教學-1205.html`；線上 https://claude.ai/artifact/QyzTyJeZwrcdkxRxdVj5P4 版本 `1796461891-70d7`（公司帳號發的，個人帳號打不開；源檔 `proto9/docs/pages/try-1205/try.html`）。使用者說「我之後來玩」，還沒玩。

**還開著**：
- 使用者玩完試玩組的回饋（還沒有）。
- 等他點頭、不急：新的 fsm agent 要不要取代 `proto9/py/agent`（fable 的定法，這輪只換試玩組）。
- 四個小【擬】頂層說了「沒意見就照這樣」、他沒回：kill 名冊上沒有的名字回 0；人設抄進第一句 user 話（對所有上游）；`say` 的收據 id 留著；llm kernel 的 `ctl` 一個字都不認。另 `--obey=tree=…` 算不認得的字回 125 也是【擬】。
- 已知的洞（試玩組 README）：`chatgpt-*` 路由會自帶 Codex 指示，人設只是緩解；「進 wait 的前一步退 0 就算成功」偏簡單；公司那台 LiteLLM 要金鑰沒試過。
- `ctl_split` 的 O_APPEND 那條測試偶爾失敗（原本就有）；12-03 說明頁源檔與 `experiments/schema-1203` 還是更舊的 obey 說法（傾向不回頭改）；`eca-main-obs-1124` 條目已移除但「回 eca_main 一封信」沒寄。
- 進度檔還缺 proto9 規範與介面這條主線的總條目；11-27～11-30 幾份 thinking 掛著的三十幾題沒逐題對；idle-polling 第 3 刀還做不做沒問過他；家機 `~/.aos/scratch` 26 GB（他 11-25 授權過清，量變大了，清之前再確認一次）。
- 請公司做的五項照舊（見 `17b5e67b9` 的 HANDOFF）。
