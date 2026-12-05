# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-05 傍晚（家機，main，Opus 5.5）——介面規範進 proto9、原型第五版、kernel／proc／agent 按遊戲階段切 9 塊、乾淨實作 `proto9/py/` 做到 demo

**狀態**：使用者整天在外用手機遠端（`/remote-control`），傍晚說「先整理一下，然後我要compact」。今天所有 commit 都在家機、**沒推**（早上 `8e79c812b`～`c4adbd0dc`，下午 `135facd1e`、`164ee5f64`、`fd55204bf`、`b6da38821`、`6772a74aa`、`a37ec316b`、`b47c8b90e`、`413d10e0d` 與這個收尾的；加上 12-04 深夜沒推的），照常今晚 23:00 一起推。工作樹乾淨，沒有在跑的子 agent，沒有 cron。家機 main 自己的細節在 [wf/ws/main/notes.md](ws/main/notes.md)。

**session 內授權**
- 開場（逐字）：「早上好，新的一天。請先通讀wf/規矩，看看狀況。事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。agent做事前也要讀過wf/規矩，簡單工作與雜活除外。請用繁體中文跟我交流。」
- 他講想法→main 逐字續記在原話檔（只記不評）；大題一次一題、小【擬】三條一批。手機：回覆 ELI5、短、只講結論。push 照舊家機 23:00。

**原話檔** [介面表示規範-1205](../proto8/thinking/2026-12/05/介面表示規範-1205.md) 第 1～31 段，「提到的題目」那節逐條列定了什麼。下午新定的：
- 第 17～22 段（規範初稿五道大題＋一題，都回 a）：`$ref` 聽 N-45（檔路徑、整個換掉、旁邊 key 丟）；`$override` 介面檔自己認、N-45 不動；`.schema.json` 不引用資料夾介面；葉子只要物件那邊「要在」；檔／夾只看 `mode` 第一字，`type` 不收；owner／group 寫 `?`＝不管。
- 第 23～29 段：照規範設計 kernel、proc、agent 介面，往上疊、拆模組；第 24 段「把他當遊戲設計來思考介面設計，先有基礎玩法demo，然後是測試版，正式版，再來是各種dlc，還有開放mod介面」；第 25 段 20 個小模組太多、照階段重做；同階段 kernel/proc/agent 各一塊；agent 原始碼夾與跑起來的分兩塊；demo 含 agent；proc 分階段（demo 只要 `.aos/proc`，測試版加 ctl、state）。
- 第 30、31 段：開始實作，選 b——新開乾淨的 python 實作，demo→測試版→正式版，每階段用 aos-fits 量。

**產出（都在 repo、都交了）**
- 規範條文 [proto9/spec/iface.md](../proto9/spec/iface.md)；meta-schema、檢查程式、例子、小【擬】18 條：[proto9/experiments/iface-spec-1205/](../proto9/experiments/iface-spec-1205/README.md)。
- 原型第五版（檢查程式 `aos-fits`，python）：[proto9/experiments/iface-tree-1205/](../proto9/experiments/iface-tree-1205/README.md)，88 項；「拿不準」15 條（第 1 條已定）。
- 9 塊介面（demo 4、測試版 2、正式版 3，全 `.schema.json`）：[proto9/experiments/iface-modules-1205/](../proto9/experiments/iface-modules-1205/README.md)，39 項。
- 乾淨實作 [proto9/py/](../proto9/py/README.md)（位置 main 挑的）：kernel＋agent（fake LLM），demo 4 塊全合，`tests/run.sh` 31 項。
- 手機頁 https://claude.ai/artifact/9QcQYUanNVMVnYrPFyds1f 同網址，最新版本 `1796450049-769a`（按階段切的模組放最前，含正式版）。

**下一步（main 問了「要繼續嗎」，他還沒答就說要 compact——沒答＝不先做）**
- `proto9/py/` 推到測試版、正式版：alice 補 `ctl`（不認得的字退 2），kernel 補 `ns`。
- `spec/iface.md` §8「`.aos/proc` 先不管」與第 29 段（proc-demo 看 `.aos/proc`）衝突，實作照第 29 段；規範那句要不要改，等他說。

**還開著（等使用者，不催）**
- iface-modules-1205 正式版四道大題 5～8（ctl 認哪些字——推薦不規定，推翻原規劃的 `stop`；state 至少 `aos_name`、`aos_pid`；ns 放 `K/ns`；decl 是 JSON 檔）＋小【擬】15 條。
- iface-spec-1205 `open.md` 小【擬】18 條（含 `all_required` 跨檔洩漏）；iface-tree-1205「拿不準」；`proto9/py` README「拿不準」6 條。
- 第 16 段輕量 JS／TS VM（只記，沒派）；12-04 舊題（題 B、main 讀法 1、3、4、小【擬】3、7～11）；請公司做的五項照舊（見 `17b5e67b9` 的 HANDOFF）。
