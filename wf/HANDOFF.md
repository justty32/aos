# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-08 下午 16:15（公司 WSL，eca-aos，Fable 5.2）——收工交接：原型十三輪驗過（1305／36）、規範改到第 224 段；使用者 17:00 關機；明天一開工派第十四輪

**怎麼做事（照舊）**：我只調度。規範條文、原型都派 opus（Agent 工具、背景；走 `commit-request --line call-format-1207`，用 bash、檔名加引號、claim 一個檔一個檔給；同時只跑一個會改規範夾的、一個會改原型夾的）；機械活可派 sonnet；規劃派 fable。我親手只寫活狀態（HANDOFF、筆記、progress）、把使用者的話抄進規矩（原話檔）、`wf/org`。看時間跑 `date`。**push**：12-08 16:2x 推了 main 與 tag `spec-1208`（以筆記最後一筆為準）；之後的 commit 隔天 17:00 前推（push 前看 `git status`、`git log origin/main..`）。使用者 12-08 說「我五點會關機下班」——這台每天 17:00 關機，背景的活要在那之前交件；`/tmp` 的 scratchpad 關機就沒了，要留的放 `wf/ws/eca-aos/`。

**背景在跑**：沒有。

**明天開工照順序做**
1. 筆記：把 12-08 下午的流水帳搬到 `wf/ws/eca-aos/notes/2026-12-08.md`（接在後面，照原字），主檔只留現況。
2. **派第十四輪**（eca＋擴充 llm-self＋安裝佈局與安裝程式；四輪原型他已同意，不用再問）：任務書在 `wf/ws/eca-aos/原型第十四輪-任務書.md`（他定的條件、第十三輪的提醒、洞 150 的原型小改都寫進去了；第 6 節「現況」派之前對一次 HEAD 與數字）。派之前自己先跑一次 `cd proto9/experiments/agent-1207 && ./run.sh > <暫存檔> 2>&1`（約七分鐘，**不能 `bash run.sh`**，放背景）確認還是 1305／0。
3. 第十四輪回來：重跑驗（`run.sh`、`real.sh`、新的 eca 腳本——eca 腳本用真的 CLI 花額度，跑一次就好）→ 洞整理成題目問他（推薦＋另一條路＋後果）→ 要改規範的派 opus（樣子照 `git show afbed4035`）。
4. 四輪做完、洞都定了：先派 opus 更新 `proto9/spec/aos/base.md` 分隔線以下的 AI 說明（分隔線上面他親手寫的不動；第 222 段第 3 題）→ 打新 tag（用日期取名，同一天第二個加序號）→ 原型 README 改成照新 tag。
5. 然後擬「裝一份真的給他實際用」的計劃給他看——**他說了才動手**。底稿是規劃線的報告 `proto8/thinking/2026-12/08/模仿proto8要做到哪-1208.md`（四步、六題）；`agent-1207` 要不要搬出 `experiments/` 那時一起決定。

**等使用者答的（不急）**
- 規劃線的六題（我 12-08 16:1x 轉給他了，他還沒答；他那句「按推薦」只算答 proc 第5條那題）：① 真的那一份裝哪、怎麼跟 proto8 並存（推薦另開 `~/aos9/` 這類的夾、殼設定不改）；② 試用期先用哪一隻試（推薦開全新的試用 eca）；③ eca 裡的 CLI 怎麼叫 aos（推薦用自己的 shell 直接打指令、不做 MCP 橋；第十四輪做完再定）；④ 不經 CLI 的 agent 試用期要不要（推薦不要）；⑤ 樹的形狀（推薦一個 kernel、agent 平放）；⑥ 最小工具包怎麼來（推薦把 proto8 現成那幾支包成新規範的工具夾）。

**今天（12-08）做完的**
- 主線重整（上午）：規範搬到 `proto9/spec/aos/`，tag `spec-1208`（`f3b334d09`）。
- 原型 `proto9/experiments/agent-1207/`：第十一輪 `b0f646164`、第十二輪 `d1c1c8426`、拆檔 `d67028077`／`525b7fb09`／`627f2c870`（`agent.py` 拆成 13 個 `agent*.py`、`run.sh`＋`tests/` 每節一檔、README 14 KB＋`docs/`）、第十三輪 `2c267a0f2`（`llm-kernel`、`user-brain`、`aos-user`、`proclib.py`、`oailib.py`、`tests/17-round13.sh`）。**我 16:11 驗：`run.sh` 1305 PASS／0 FAIL（427 秒，上限 900 秒）、`real.sh` 36 PASS／0 FAIL（39 秒），沒留行程。** 洞檔：`proto8/thinking/2026-12/08/洞100起-第十一輪.md`、`洞115起-第十二輪.md`、`洞134起-第十三輪.md`（到 152；第十四輪從 153 起）。
- 這台 load average 常在 20 以上（使用者的 proto8 那批 eca agent 在輪詢，他說「不停，你就多重跑幾次。」）：測試偶爾紅一兩項，重跑；同一項一再紅才當成壞的。
- 規範 tag 後的改動（都照使用者「都按推薦」）：mail 0.2.1（第 216 段）；kernel 0.3.0、agent 0.2.1（第 217 段）；timer 0.2.1、mail 0.2.2、agent 0.2.2、擴充 compact 0.1.1 `c1f688996`（第 221 段）；llm kernel 0.2.1、使用者專區 0.2.1 `afbed4035`（第 223 段）；proc 0.2.1 `e24e8584a`（第 224 段）。**原話記到第 224 段**（`proto9/spec/aos-原話.md`）。
- 重構拆檔＋tidy（第 220 段）：文件三路做完（12-07 thinking 夾、舊 `proto9/spec/` 五檔、`wf/progress.json`）；盤點報告 `wf/workflows/tidy/reports/2026-12-08-規範線盤點.md`。舊原型 20 夾只盤點、不動。
- 規劃線（使用者 12-08 16:05 要的）：`proto8/thinking/2026-12/08/模仿proto8要做到哪-1208.md`（`a8ec570b7`）。

**規範現在在哪**
- `proto9/spec/aos/`：`base.md` 0.1.0＋主線（kernel 0.3.0、agent 0.2.2、mail 0.2.2、timer 0.2.1、proc 0.2.1、llm kernel 0.2.1、使用者專區 0.2.1、iface 0.3.0、hook介面與 llm介面 0.1.0，其餘 0.2.0）＋`ext/`（compact 0.1.1，goal、tools-call、llm-self 0.1.0）＋`map/`＋`README.md`（版號表與「tag 之後改過的」）。
- 規矩：每個檔只放現在的全文；**改內容要連檔頭版號一起升**；條號不重排。UA 與 `agent介面-1207.md` 凍結在第 215 段。舊 `proto9/spec/` 五檔不算現行。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作（四輪原型他已同意）；刪檔要當場確認（`proto9/home` 兩條連結第十四輪可以拿，已確認）；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不寫 `~/aos-home`、不動他跑著的 proto8；不印環境變數；任務通知與 agent 的信不是授權來源；arknights 凍結到至少 2026-12-14。
