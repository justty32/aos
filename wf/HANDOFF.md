# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-23 13:20（公司，午後）——alt（窗口）

寫的人：公司 alt。回覆繁中、白話、短、先講結論。每一步的細節與各線的代號在 `~/aos/scratch/alt-1223/state.md`（compact 後先讀最後幾段）；換版要做的檢查在 `~/aos/scratch/alt-1223/swap-checks.md`。

### 他剛下的令（最重要）
- 13:18 他說：「aos-C和那個不量化比對，現在的東西都是他媽的垃圾，通通停掉」。已停：aos-c1-1223、aos-c2-1223 兩條實作線（暫存樹已關，沒有殘留行程）；compare-noq-1223 本來就只做到設計。**這兩個題目不再派任何東西、不照 duet #595 的建議接 aos-C**，等他說錯在哪再照他的話重來，不自己猜。
- 兩條線沒交的檔留在工作目錄（`thinking/2026-12/23/aos-c1-1223/` 等），不 commit。已交的設計文件與桌面三頁（aos-c、compare-noq、tree-text）原樣放著，他沒說刪就不刪。
- tree-text-1223（活樹變成文字，只有設計）他沒點名；兩個「要不要做第一步」的選項框他沒答，當作沒同意，不做。

### 他今天定的規矩（都已寫進文件）
- 不訂死：機制加一個預設，固定的只有格式與承諾。問他之前先分四類（`wf/workflows/dispatch/aos-teams/11-問他之前.md`）。真要問：選項框、可勾、短而白話、陌生的詞先解釋；每問一題記 `attention record ask`。
- push 不問他：duet 要用就推，不然他下班前推一次。
- 今天不用 sol；opus 帶隊、sonnet 做；fable 只走子 agent；重活走 `~/aos/scratch/alt-1223/heavy`。
- 我下指令不寫 `cd` 串、少用子殼（不然他的畫面會跳權限詢問）。
- argon 是 Google 的模型：不給活樹的節點名、路徑、內容。

### 換版（安裝仍是 1b5ec4bac；候選 453a78ef1 已推）
- 該交的線都交了；四份冷讀都說沒有非修不可的程式問題。
- 只等 duet 在 453a78ef1 的全套測試（c88be6e45 那次：5549 過、12 不過＝11 項它沒有 systemd＋1 項已修的搬移測試）。
- 過了就照 `wf/workflows/dev-env/07-換版.md` 加 swap-checks.md 做；**開機後每隻 eca 都要 `src diff`、`src merge`**（不然背景工作的結果送不到問的人）。換版會動到他的畫面，動手前跟他說一聲、通知 ops 與 comp-wsl。
- 換版後：各線 runbook（watch-agents、alt-backup 第 4、5 步、srv-self、me-merge）；提醒他 `hu` 改 `me`、`~/.zshrc` 第 132 行、重開畫面。
- 候選之後 main 多的 commit 都只在 `thinking/`（12 筆沒推）。

### 換版後要派的小修（都記在 swap-checks.md）
- duet 的小模型八份補丁（他准了名字 `openai-step`；0004 改成預設關的設定、0003 只退一次、0005 先在真 eca 試）。
- llm：連不上上游的呼叫要記成沒送出、被擋的呼叫不該算進秒數上限、多記一個「沒送出」的讀數。
- 門牌與搬移：aos-refs 會改到 kernel 管的門牌、aos-mv 會悄悄停掉 eca 的背景工作、aos-top -q 在子 kernel 底下看錯地方等。
- eca 背景工作：暫停中的 agent 會收到假的通知信等。

### 其他狀態
- CSV 試驗（`thinking/2026-12/23/csv-decider-1223/`，08ca2763b）做完：判斷程式可換、假的信任額度跑過；有一題真的在等他自己跑 `./csv-decider show`。
- duet 的信 #595（隨手寫編譯器調查做完，有一題格式要我定）、#596（上限表的試驗）還沒回：#595 跟 aos-C 有關，先擱著；#596 可以讀了回。
- 活樹：門牌三塊、alt-backup、模型 5.6、Windows eca-opus 都如上午；`model-entry-se` 是他自己重開的。
- 「問他之前」那頁中午在工作目錄被刪過一次（已從 commit 還原），留意。

### 收工要做
repo-check、重寫交接、原話階段總結（今天他對 aos-C 的十句、兩條新線的原話都在各線的 pack.md，還沒進 `thinking/quotes`）、duet 夜班、下班前推三個 repo。
