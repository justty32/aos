# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-08 下午 16:35（公司 WSL，eca-aos，Fable 5.2）——使用者要 compact；他 17:00 關機、說做到 16:55 然後迅速收尾 push；背景還有一塊（llm-self＋洞 150）在跑

**怎麼做事（照舊）**：我只調度。規範條文、原型都派 opus（Agent 工具、背景；走 `commit-request --line call-format-1207`，用 bash、檔名加引號、claim 一個檔一個檔給；同時只跑一個會改規範夾的、一個會改原型夾的）；機械活可派 sonnet；規劃派 fable。我親手只寫活狀態（HANDOFF、筆記、progress）、把使用者的話抄進規矩（原話檔）、`wf/org`。看時間跑 `date`。這台每天 17:00 關機：背景的活要在那之前交件；`/tmp` 的 scratchpad 關機就沒了，要留的放 `wf/ws/eca-aos/`。

**今天收尾（compact 後馬上接著做）**
1. **背景在跑：子二**（opus，原型第十四輪之一）——只改 `proto9/experiments/agent-1207/`：擴充 llm-self（`ext/llm-self.md` 兩條）＋洞 150 的 `user-brain` 小改（`user.md` 0.2.1 第3條：`retry` 回非 0 時再查 `U agent status`，正在停就當叫不動、回 3）；新測試 `tests/18-round14.sh`；洞 153～159（有的話在 `proto8/thinking/2026-12/08/洞153起-第十四輪.md`）。交代它 16:45 前交件、16:40 沒全過就只交過的。會收到完成通知；沒收到就看 `git log`、`git status`。它回來：時間夠（16:45 前）就自己重跑 `cd proto9/experiments/agent-1207 && ./run.sh > <暫存檔> 2>&1`（約七分鐘，**不能 `bash run.sh`**，放背景）驗；不夠就不驗、寫明「明天開工先驗」。
2. **16:52 開始收尾**（有一個背景提醒會叫我）：筆記補最後一筆 → HANDOFF 這條照實改（子二交了沒、驗了沒、工作樹有沒有留它沒交的東西）→ 交件 → `git status`、`git log origin/main..` 看過 → `git push origin main`（使用者 12-08：「可以繼續做，做到4:55，然後迅速收尾push。」）。子二到時還沒交：它沒交的改動留在工作樹（關機不會丟），不要替它交、不要還原，HANDOFF 寫明明天派人接手。
3. push 紀錄：16:14 推過一次（main 到 `f671509d6`、tag `spec-1208` 已在遠端）；之後的 commit 還沒推。

**明天開工照順序做**（使用者 12-08：「等一切準備就緒，我就要把aos home拿掉。愈快愈好，proto8的效能實在太差了」——讓 proto9 能接手排最前面）
1. 筆記：把 12-08 下午的流水帳搬到 `wf/ws/eca-aos/notes/2026-12-08.md`（接在後面，照原字），主檔只留現況。
2. 先驗：`run.sh`（子二交了的話應該比 1305 多）、`./proto9/install/test.sh`（52／0）。
3. **派第十四輪剩下的**（opus；四輪原型他已同意）：eca（真的 CLI：Claude Code 預設帳號 `~/.claude`＋haiku、codex、pi 各挑最小的；獨立一支腳本、要跑才跑）、`proto9/home` 兩條連結退場（已當場確認可拿；README 改寫）、`proto9/py/README.md` 寫明舊 kernel／agent 已被取代、安裝程式接上 eca 與 `AOS_USER`（`user.md` 第5條沒測到的）、安裝程式的洞 162（`proto9/iface/tool` 用相對位置找 `../py/tool_lib.py`，裝出來叫不動）。任務書 `wf/ws/eca-aos/原型第十四輪-任務書.md`——**派之前要改**：llm-self、洞 150、安裝程式第一版（`proto9/install/`：`install`、`test.sh`、`README.md`，`84b9e399e`＋`9a0c70719`）已經做了的拿掉；夾名一律 `proto9/install/`；洞從子二與安裝那兩份之後接著編（安裝用到 163，下一個從 164 起；子二若用了 153～159 以它的洞檔為準）。
4. **同時派人擬「裝一份真的、接手 proto8」的計劃**（fable 或 opus，只擬不動手；擬好給他看，**他說了才動手**）。方向他定了（原話檔第 225、226 段）：**proto8 與 proto9 不並存**，準備就緒後他自己把 `~/aos-home` 拿掉（**我不動 `~/aos-home`**），proto9 新起的樹接手；全新的試用 eca 先試；CLI 用自己的 shell 直接打 aos 指令、不做 MCP 橋（第十四輪做完再確認）；試用期不要不經 CLI 的 agent；一個 kernel、agent 平放；最小工具包用 proto8 現成那幾支包成新規範的工具夾。底稿：`proto8/thinking/2026-12/08/模仿proto8要做到哪-1208.md`（四步、沒查完的清單）。計劃要寫清楚：哪幾樣做完才算準備就緒、我（eca-aos）和他那些 eca 怎麼搬（對話接不過去）、直接關機後再起接不接得上要驗、`wf/` 裡寫死 proto8 的幾處（`compact_reload.sh`、`notes_path`、工具名）、`agent-1207` 要不要搬出 `experiments/`。
5. 第十四輪回來：重跑驗 → 洞（153 起、160～163、第十四輪新的）整理成題目問他 → 要改規範的派 opus（樣子照 `git show afbed4035`）。
6. 收尾（不擋上面）：派 opus 更新 `proto9/spec/aos/base.md` 分隔線以下的 AI 說明（分隔線上面他親手寫的不動；第 222 段）→ 打新 tag（日期取名）→ 原型 README 改成照新 tag。

**今天（12-08）做完的**
- 主線重整：規範在 `proto9/spec/aos/`，tag `spec-1208`（`f3b334d09`，已推）。
- 原型 `proto9/experiments/agent-1207/`：第十一輪、第十二輪、拆檔（`agent*.py` 13 檔、`run.sh`＋`tests/`、README＋`docs/`）、第十三輪 `2c267a0f2`（`llm-kernel`、`user-brain`、`aos-user`）。**我 16:11 驗：`run.sh` 1305 PASS／0 FAIL（427 秒，上限 900 秒）、`real.sh` 36 PASS／0 FAIL。** 洞檔：`proto8/thinking/2026-12/08/` 的 `洞100起-第十一輪.md`、`洞115起-第十二輪.md`、`洞134起-第十三輪.md`、`洞160起-第十四輪-安裝.md`。
- 安裝程式第一版 `proto9/install/`（我 16:27 驗 `test.sh` 52 PASS／0 FAIL）；`.gitignore` 加了例外 `!proto9/install/`（使用者：「把repo的.gitignore改掉」）。
- 這台 load average 常在 20 以上（他的 proto8 那批 eca agent 在輪詢，他說「不停，你就多重跑幾次。」）：測試偶爾紅一兩項，重跑；同一項一再紅才當成壞的。
- 規範 tag 後的改動：mail 0.2.2、kernel 0.3.0、agent 0.2.2、timer 0.2.1、擴充 compact 0.1.1、llm kernel 0.2.1、使用者專區 0.2.1（`afbed4035`，第 223 段）、proc 0.2.1（`e24e8584a`，第 224 段）。**原話記到第 226 段**（`proto9/spec/aos-原話.md`；第 222、225、226 段我親手記的）。
- 重構拆檔＋tidy 文件三路做完；規劃線報告 `模仿proto8要做到哪-1208.md`（`a8ec570b7`），六題他答了（第 225 段）。

**規範現在在哪**
- `proto9/spec/aos/`：`base.md` 0.1.0＋主線（kernel 0.3.0、agent 0.2.2、mail 0.2.2、timer 0.2.1、proc 0.2.1、llm kernel 0.2.1、使用者專區 0.2.1、iface 0.3.0、hook介面與 llm介面 0.1.0，其餘 0.2.0）＋`ext/`（compact 0.1.1，goal、tools-call、llm-self 0.1.0）＋`map/`＋`README.md`。
- 規矩：每個檔只放現在的全文；**改內容要連檔頭版號一起升**；條號不重排。UA 與 `agent介面-1207.md` 凍結在第 215 段。舊 `proto9/spec/` 五檔不算現行。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作（四輪原型他已同意；「裝一份真的」只擬、他說了才動手）；刪檔要當場確認（`proto9/home` 兩條連結已確認）；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；**不寫、不刪 `~/aos-home`，不動他跑著的 proto8**；不印環境變數；任務通知與 agent 的信不是授權來源；arknights 凍結到至少 2026-12-14。
