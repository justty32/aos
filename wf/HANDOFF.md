# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-08 下午 14:45（公司 WSL，eca-aos，Fable 5.2）——原型十二輪驗過（1103／31）、原型拆檔在背景跑；文件 tidy 三路做完；規範 tag 後改到第 221 段；17:00 push（main＋tag spec-1208）

**怎麼做事（照舊）**：我只調度。規範條文、原型都派 opus（Agent 工具、背景；走 `commit-request --line call-format-1207`，用 bash、檔名加引號、claim 一個檔一個檔給；同時只跑一個會改規範夾的、一個會改原型夾的）；機械活可派 sonnet；規劃派 fable。我親手只寫活狀態（HANDOFF、筆記、progress）、把使用者的話抄進規矩（原話檔）、`wf/org`。看時間跑 `date`。**今天還沒 push**：17:00 下班前 push，使用者已同意 tag `spec-1208`（本機，指 `f3b334d09`）一起推（`git push origin main`、`git push origin spec-1208`；push 前看 `git status`、`git log origin/main..`）。

**背景在跑（會收到完成通知；沒收到就看 `git log`）**
- **午**：原型拆檔（opus）——`proto9/experiments/agent-1207/` 的 `agent.py`、`run.sh`、`README.md` 照職責拆開，**只改結構、行為不變**；短報告寫 `proto8/thinking/2026-12/08/原型拆檔-1208.md`。任務書 `/tmp/claude-1000/s/312499143990/scratchpad/原型拆檔-任務書.md`。

**它回來我要做的（照順序）**
1. 自己重跑驗：`cd proto9/experiments/agent-1207 && ./run.sh > <暫存檔> 2>&1`（約八分鐘，**不能 `bash run.sh`**，放背景跑）、`./real.sh`。**項數要跟拆之前一樣：1103 PASS／0 FAIL、31 PASS／0 FAIL，沒留行程。** 記筆記、跟使用者報。
2. **派第十三輪**（llm kernel、使用者專區）：任務書已寫好 `/tmp/claude-1000/s/312499143990/scratchpad/原型第十三輪-任務書.md`（洞從 134 起、`run.sh` 上限要調高、先讀拆檔報告）；派之前對一眼拆檔報告有沒有要補進任務書的。scratchpad 重開機會不見，不見就照第十二輪的洞檔與這條重寫。
3. 第十三輪回來：重跑驗 → 洞整理成題目問他（推薦＋另一條路＋後果；只問真的要選的，其餘講打算）→ 他定了要改規範的派 opus（樣子照 `git show c1f688996`：條文、檔頭版號、map 加一節、README 版號、原話檔記一段）→ **派第十四輪**。
4. **第十四輪**（eca 第一版＋擴充 llm-self、安裝佈局與安裝程式），他已定的（第 219、221 段）：
   - eca 測試**只用真的 CLI**：Claude Code、codex、pi（三個這台都裝了，tmux 也在）；Claude Code 用預設帳號（`~/.claude`，不是我用的 `~/.claude-alt`）、模型用最便宜的（haiku；codex、pi 各挑最小的）；獨立成一支腳本、要跑才跑，不放進 `run.sh`。
   - 安裝程式（`proto9/install`）裝 `agent-1207` 那一套；檢查器（`schema-check`、`iface-check`、`iface-ls`、`iface-test`）沿用 `proto9/py/` 的；`proto9/py/` 舊的 kernel、agent 不裝也不刪，README 寫明已被取代。測試裝到暫存夾，不寫 `~/aos-home`。
   - `proto9/home` 的 `bin`、`iface` 兩條連結：安裝程式做好、測過之後**可以拿掉（已當場確認）**，README 留著改寫成「已退場，改用安裝程式」。
5. 四輪做完、洞都定了：打新 tag（用日期取名，同一天第二個加序號），原型 README 改成照新 tag。然後派人擬「裝一份真的給他實際用 eca 和使用者專區」的計劃給他看——**他說了才動手**；`agent-1207` 要不要搬出 `experiments/` 那時一起決定（四輪期間夾名不改）。
6. 17:00 前 push main＋tag `spec-1208`。

**今天下午做完的**
- 原型第十一輪 `b0f646164`（我驗 882／27）、第十二輪 `d1c1c8426`（timer、mail 用 put、用量＋`llm` 事件、擴充 compact；我驗 1103／31）。洞檔：`proto8/thinking/2026-12/08/洞100起-第十一輪.md`、`洞115起-第十二輪.md`。
- 規範 tag 後的改動（都照使用者「都按推薦」）：mail 0.2.1 `fcb6ba763`（第 216 段）；kernel 0.3.0、agent 0.2.1 `9f9cc83c5`（第 217 段）；timer 0.2.1、mail 0.2.2、agent 0.2.2、擴充 compact 0.1.1 `c1f688996`（第 221 段）。**原話記到第 221 段**（`proto9/spec/aos-原話.md`；第 218～220 段我親手記的）。
- 重構拆檔＋tidy（使用者 12-08 下午提的，第 220 段）：盤點報告 `wf/workflows/tidy/reports/2026-12-08-規範線盤點.md`（＋同名夾；位置是我指定錯的，規矩是寫進當天 thinking，他同意不搬）。動手三路都做完：12-07 thinking 夾刪 AI 中間稿 93 檔、補日索引（`68afaf5e6`、`66ff69973`；少刪 3 檔因為被凍結檔連著，留著）；舊 `proto9/spec/` 五檔加檔頭指路句（`9c9354e52`）；`wf/progress.json` 32 條收成 4 條＋留底（`6d20f3f4d`）。我的筆記照日期拆到 `wf/ws/eca-aos/notes/<日期>.md`（`7545eb1ba`）。舊原型 20 夾只盤點、不動。

**規範現在在哪**
- `proto9/spec/aos/`：`base.md` 0.1.0＋15 份主線（kernel 0.3.0、agent 0.2.2、mail 0.2.2、timer 0.2.1、iface 0.3.0、hook介面與 llm介面 0.1.0，其餘 0.2.0）＋`ext/`（compact 0.1.1，goal、tools-call、llm-self 0.1.0）＋`map/`＋`README.md`（版號表與「tag 之後改過的」）。
- 規矩：每個檔只放現在的全文；**改內容要連檔頭版號一起升**；條號不重排。UA 與 `agent介面-1207.md` 凍結在第 215 段。舊 `proto9/spec/` 五檔不算現行（第 26～43 條、concept、obey 沒搬，不算現行也不算作廢）。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作（四輪原型與這次 tidy 他已同意）；刪檔要當場確認；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不印環境變數；arknights 凍結到至少 2026-12-14。
