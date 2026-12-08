# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-08 下午 13:30（公司 WSL，eca-aos，Fable 5.2）——原型第十一輪驗過（882／27）、第十二輪在背景跑；規範 tag 後改了三份；17:00 push（main＋tag spec-1208）

**怎麼做事（照舊）**：我只調度。規範條文、原型都派 opus（Agent 工具、背景；走 `commit-request --line call-format-1207`，用 bash、檔名加引號、claim 一個檔一個檔給；同時只跑一個會改規範夾的、一個會改原型夾的）；規劃派 fable。看時間跑 `date`。**今天還沒 push**：公司下午五點下班前 push，使用者已同意 tag `spec-1208`（本機，指 `f3b334d09`）一起推（`git push origin main`、`git push origin spec-1208`；push 前看 `git status`、`git log origin/main..`）。

**背景在跑（會收到完成通知；沒收到就看 `git log`）**
- **子**：原型第十二輪——timer、mail 0.2.1（投遞用 put）、agent 的用量＋`llm` 事件、擴充 compact；只改 `proto9/experiments/agent-1207/`，洞從 115 起寫到 `proto8/thinking/2026-12/08/洞115起-第十二輪.md`。任務書在 `/tmp/claude-1000/s/312499143990/scratchpad/原型第十二輪-任務書.md`（重開機會不見；第十三輪的任務書照它的寫法改）。

**它回來我要做的**
1. 自己重跑驗：`cd proto9/experiments/agent-1207 && ./run.sh > <暫存檔> 2>&1`（約五分鐘以上，**不能 `bash run.sh`**）、`./real.sh`；第十一輪是 882／27、沒留行程。記筆記。
2. 把洞讀過、整理成題目問使用者（推薦＋另一條路＋後果；只問真的要選的，其餘說「照原型、規範不改」）。他定了要改規範的 → 派 opus 改規範夾（改內容要連檔頭版號一起升、map 加一節、README 版號、原話檔記一段；樣子照 `git show 9f9cc83c5`）。
3. **接著派第十三輪**（llm kernel、使用者專區），再第十四輪（eca 第一版＋擴充 llm-self、安裝佈局與安裝程式；`proto9/home` 退場拿掉連結算刪檔，動手前當場問他）。四輪他已同意連著派、不用每輪等他點頭（第 216 段）。
4. 17:00 前 push main＋tag `spec-1208`。

**今天下午到現在**
- 第十一輪（`b0f646164`）：底層補齊，我重跑驗過 882／27。洞 100～114 在 `proto8/thinking/2026-12/08/洞100起-第十一輪.md`。
- 使用者午休回來答五題「都按推薦。」（第 217 段）→ `9f9cc83c5`：kernel 0.2.0→**0.3.0**（第 27 條：多久算一起來由 kernel 定、不算起來的本體不留；第 29 條：最上層的 kernel 也是 proc，答 proc 第 1、2、4 條的必答呼叫）、agent 0.2.0→**0.2.1**（第 26 條停時沒答完的一律跟下一句一起送、第 32 條不給 id 的 ctl cancel 全丟、第 34 條答完沒拿的答案也存）。其餘 10 個洞照原型、規範不改。版號是我定的，已跟他講（他沒反對）。
- mail 0.2.1（`fcb6ba763`，第 216 段）。
- 可以之後順便問他的小事：有一輪正在跑時沒辦法「丟正在跑的、留某一輪擱著的」；`kernel start` 再起時一起來就結束照記 stopped、條文沒明講；`base.md` 分隔線以下 AI 的說明有 4 句過時；新原話檔「先放著的」有三項判成已結沒抄。

**規範現在在哪（12-08 起）**
- `proto9/spec/aos/`：`base.md`（基礎通用規範 0.1.0）＋15 份主線（kernel **0.3.0**、agent **0.2.1**、mail **0.2.1**、iface 0.3.0、hook介面與 llm介面 0.1.0，其餘 0.2.0）＋`ext/`（goal、compact、tools-call、llm-self，各 0.1.0）＋`map/`（對照表；`refs.md` 是跨檔引用總表）＋`README.md`。
- 規矩：每個檔只放現在的全文；**tag 已打，改內容就要連檔頭版號一起升**；條號不重排；版號規則在 `base.md`「三、通則：版本號」。tag 之後的改動不另打 tag（除非他說）。
- **原話記在 `proto9/spec/aos-原話.md`，已記到第 217 段**（每段後面一行「→」；檔尾有「先放著的」清單）。UA（`proto9/user-advice/20261207-aos呼叫格式.md`）與 `proto8/thinking/2026-12/07/agent介面-1207.md` 凍結在第 215 段，不再動。
- 今天的過程：`proto8/thinking/2026-12/08/`（主線重整-1208 夾、洞檔）；我的筆記 `wf/ws/eca-aos/notes.md`。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作（四輪原型他已同意連著派）；刪檔要當場確認；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；arknights 凍結到至少 2026-12-14。
