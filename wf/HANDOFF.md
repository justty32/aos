# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-05 深夜（家機，main，Opus 5.5）——小【擬】、拿不準、12-04 舊題都問完；obey 定成開關；fable 在想今天的決策

**狀態**：使用者在外用手機（`/remote-control`），說「繼續問，問完爲止」，問完後說「還有要問的嗎？沒有的話整理一下，我compact」。今天所有 commit 在家機、**沒推**，照常 23:00 一起推。compact 時**還有兩隻子 agent 在跑**：
- opus：照第 64 段「空的介面夾也要求物件是資料夾」改 iface-tree 的 aos-fits＋測試，會自己交一筆（工作樹那幾個 M 檔是它的）。
- fable：「派fable去想想我這些決策」——看第 32～64 段找矛盾／洞／該重想的，報告寫 `~/.aos/scratch/fable-review-1205/report.md`，回來後 main 把它建議的題做成選項給使用者。

**session 內授權**：同上一條（開場逐字「早上好，新的一天。請先通讀wf/規矩，看看狀況。事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。agent做事前也要讀過wf/規矩，簡單工作與雜活除外。請用繁體中文跟我交流。」）；跳選項給他做決策；手機 ELI5、短、只講結論；push 家機 23:00。

**原話檔** [介面表示規範-1205](../proto8/thinking/2026-12/05/介面表示規範-1205.md) 第 1～64 段。這輪（53～64）定的：
- 規範小擬 13～18 照擬；16 不加 true/false，**第一行空＝`{}`**，第 55 段「utf-8是aos體系的核心原則，說所有文字相關的東西，都必須是utf-8」（`1341768f9`；`all_required` 補成「那層是資料夾」）。
- 模組小擬 10、16、18 照擬（56）；py 拿不準 1、3、9：不經 kernel 拒絕、agent 三題定 a、alice `ctl` 只認 `stop`（kill 歸 kernel）（57、58，`a06f60a71`）。
- 檢查器 `--run=no`、選項名、`fits-a01` 位置定（59，`209193f55`）；iface-tree 拿不準：**夾子本身權限不算**（只看 `.aos/mode`）、介面裡斷連結回 2、兩實驗 proc-a01 對齊、訊息說出哪個成員，其餘照擬（60，`3c8ce75e4`，iface-tree 121 項）；空夾仍要求是資料夾（64，opus 在做）。
- 12-04 舊題：介面寫法那批算被取代關掉；依 cwd 三題先關；kernel/proc 舊擬只問衝突（61）。**obey**：第 62 段「add加進來的，看他當初加入時設定的obey」、第 63 段「obey的意思是，我願意多大程度配合kernel的管理。」→ 一組開關 `stop`／`kill`／`tree`，add 時設，沒寫＝只有 `kill`（只記、程式沒改；`proto9/docs/01-aos-proc介面草稿.md` 寫「obey 由 proc 自己宣告」，只加了「以 12-05 為準」）。
- 第 16 段 JS/TS VM：使用者叫查，報告 `~/.aos/scratch/jsvm-1205/report.md`（首選 QuickJS-ng，TS 建置時剝型別；沒實測）。

**手機頁**已照今晚更新發佈：https://claude.ai/artifact/9QcQYUanNVMVnYrPFyds1f 版本 `1796456223-4342`（源檔 `proto9/docs/pages/iface-writing-1204/iface-writing.html`）。

**還開著**：fable 報告回來後的新題；obey 要不要實作（新工作，要問）；kernel/proc 舊擬 25＋6 條等重寫；`kernel-a02/.aos/mode` 已用不到（沒刪，刪要問）；根節點訊息仍寫 `.`；請公司做的五項照舊（見 `17b5e67b9` 的 HANDOFF）。
