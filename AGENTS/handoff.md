# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`AGENTS/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-25 16:30（家機，進行中）——main（窗口）

寫的人：家機的 main。回覆繁中，白話、短，先講結論；他今天多半在外面用手機看，一次只問一件。換版前的細節看 `git show 49ad5aaa0:wf/HANDOFF.md`。

### 剛做完
- **16:21 換版**：家機跑 `2f47aaf68`，停 3 秒。第一次（16:15）沒換成：`abiotic` 留了一支沒人管的 `nvidia-smi`，`aos-shutdown` 退 1。經過與退路在 `~/aos/scratch/upgrade-1225/`（`PLAN.md`、`GUARD.log`）；`home.old`、`run.before` 沒他開口不刪。
- **`wf/` 換成 `AGENTS/`**（b0de4d360）：家機的舊路徑清到 0。公司機照 `~/aos/scratch/wf-agents-1225/LANDING.md`「公司機」做，最早星期一；兩台都填了日期就直接刪 `wf/`，不用再問。
- 信箱搬到 `mailboxes/arcagi`；`alt` 改用 opus。

### 還在跑的線（都在 `~/aos/scratch/<線名>/`，各有 `STATE.md`）
- **`test-trim-1225`**（alt）：測試縮到整套三分鐘內，能刪盡量刪；規範底下的測試留、瘦身。他看過成果才進 `main`。
- **`top-live-1225`**（窗口的子 agent）：`aos-top --live`，第一版他說「不错」；正在加「按資源看」與「正在用哪個工具」，全部收成一種「誰、在用什麼、多久、占多少額度」的列。還沒進 repo。
- **`agent-cost-1225`**（窗口的子 agent）：把 agent 當函數，估時間與額度、挑最便宜的；他的注意力先不算。拿整理規範的 12 包當範例。
- **`spec-slim-1225`**：查完停著，等他。1.1 MB 可縮到約 250 KB。要問的兩題（一次一題）：一個夾一頁、最多 12 KB，不再分主線支線細項（建議可以）；手冊 17 頁刪掉、規範當唯一來源（建議刪）。順帶：舊的 `spec-zh` 換的時候先搬到旁邊。`plan.md` 的 token 數估低了，要重算。

### 接著做
- 架 duet 的港口：`aos-peer-setup duet --self manjaro --under <peer kernel>`，只登記 `repo-aos/main`；回它的信（hub 的 `mail/manjaro/duet/…-000034.json`）；第一件派乾淨機器跑整套。
- `quota-resume-1225`、eca 總記憶體上限等 `2f47aaf68` 之後的改動都還沒裝；下次裝之前整套要在新的 HEAD 上跑一次。
- 要修：重開後 eca 會再被通知很久以前的未讀信，閒著的會醒來做事（mecha-battle 提的）；`aos-shutdown` 停樹前先說出會擋路的殘留行程。
- mecha-battle 的三個教訓（它的信 92，摘要在 `PLAN.md`）寫進 `AGENTS/library`。

### 等他的（不催）
- `arcagi` 的網頁由窗口上傳成 artifact：是那邊轉述的，他還沒在這裡點頭。
- 求解器那邊他叫停了，不要催；`claude-alt` 退場，以 `claude-main` 為主。
- `abiotic` 的非官方載入器、Lua 世界兩題、grow-prog-1223、方向題、usage.jsonl 缺口、`kernel` 自取的 id 把中文變底線。

### 他的提醒
- 他正在用的畫面不要碰；說明要短、白話；勸一次就好，之後照做。高危險的活關起來做。不用樣式挑要殺的行程。
