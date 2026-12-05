# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-05 晚（家機，main，Opus 5.5）——介面規範與 9＋3 塊介面的大題、小【擬】大多拍板，py 到測試版／正式版

**狀態**：使用者整天在外用手機遠端（`/remote-control`），晚上說「先整理一下，我要compact」。今天所有 commit 都在家機、**沒推**（早上 `8e79c812b`～`c4adbd0dc`，下午～晚 `135facd1e`～`ac3156fc4`，晚上 `2ca144672`、規範小擬第一批那筆、iface-modules DLC 那筆、`e0f78d4aa` 與這個收尾的；加上 12-04 深夜沒推的），照常今晚 23:00 一起推。工作樹乾淨，沒有在跑的子 agent，沒有 cron。家機 main 細節在 [wf/ws/main/notes.md](ws/main/notes.md)。

**session 內授權**
- 開場（逐字）：「早上好，新的一天。請先通讀wf/規矩，看看狀況。事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。agent做事前也要讀過wf/規矩，簡單工作與雜活除外。請用繁體中文跟我交流。」
- 他講想法→main 逐字續記在原話檔；大題一次一題、小【擬】三條一批（他用 AskUserQuestion 選項回最快，compact 後他說「跳選項給我，我要做決策」）。手機：回覆 ELI5、短、只講結論。push 照舊家機 23:00。

**原話檔** [介面表示規範-1205](../proto8/thinking/2026-12/05/介面表示規範-1205.md) 第 1～52 段，「提到的題目」逐條列定了什麼。今晚（第 32～52 段）新定的：
- 第 32 段「都做」（py 推進、回正式版大題、解 §8 衝突、回小擬）。
- 正式版大題：`ctl` 不規定字（33）；`state` 一行都不規定（34）；namespace 正式版不要求（35）；decl 只要在（36）；第 37 段「這些都弄成dlc」→ DLC `proc-state`、`kernel-ns`、`agent-decl`；正式版三塊量起來跟前一階段一樣，留著當名字（43）；`kernel-ns` 單獨一塊（44）。
- 規範 §8 拿掉「`.aos/proc` 先不管」（38）。
- 規範小擬第一～四批（39、40、42、50）：照抄 `required`；`.aos/` 檔不套第一行；第 40 段「檢查這件事…本身也可以列成界面…提供選項，選擇是否要執行，等幾秒」→ `fits-a01` 介面＋`--run`、`--wait`（51 確認）；`mode` 的不管 `?` 改 `a`；owner/group 不寫＝不管（41）。
- 模組小擬（45～49）大多照擬；`ctl` 不認得的字只要非 0（48，alice 照舊回 2）；第 49 段「自己組的話就寫override:["a","b"]」→ `$override` 可寫陣列。
- 第 52 段問 `$ref` 能否指 `aaa.json#/bbb`：N-45 可以，已實跑。

**產出（都交了）**：[proto9/spec/iface.md](../proto9/spec/iface.md)（新 §9 檢查介面）；[iface-tree-1205](../proto9/experiments/iface-tree-1205/README.md) 106 項；[iface-modules-1205](../proto9/experiments/iface-modules-1205/README.md) 12 塊（＋3 DLC）48 項；[iface-spec-1205](../proto9/experiments/iface-spec-1205/README.md) 結束碼 0；[proto9/py](../proto9/py/README.md) alice 補 `ctl`（字表 `CTL` 只有 `stop`），合測試版與正式版，36 項。手機頁 https://claude.ai/artifact/9QcQYUanNVMVnYrPFyds1f 還是 `1796450049-769a`，**沒跟今晚的改動更新**。

**還開著（等使用者，不催）**
- 規範 `open.md` 小擬第五、六批（13～18）；模組小擬 10、16、18（小事）。
- agent 拿不準：`--run=no` 時靠執行才印第一行的葉子會被要求它自己的權限而不合；選項名／`fits-a01` 位置／`$defs/options` 寫法標【擬】。iface-tree「拿不準」、py README「拿不準」（alice `ctl` 只認 `stop` 要不要清空等）。
- 手機頁要不要照今晚的更新（沒問）。
- 第 16 段輕量 JS／TS VM（只記）；12-04 舊題；請公司做的五項照舊（見 `17b5e67b9` 的 HANDOFF）。
