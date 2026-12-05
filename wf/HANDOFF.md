# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-05 深夜（家機，main，Opus 5.5）——fable 兩輪重審的題全定；葉子只算 x；obey 已實作

**狀態**：使用者在外用手機（`/remote-control`）。今天所有 commit 在家機、**沒推**，照常 23:00 一起推。沒有子 agent 在跑。

**session 內授權**：開場逐字「早上好，新的一天。請先通讀wf/規矩，看看狀況。事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。agent做事前也要讀過wf/規矩，簡單工作與雜活除外。請用繁體中文跟我交流。」；跳選項給他做決策；手機 ELI5、短、只講結論；push 家機 23:00。

**原話檔** [介面表示規範-1205](../proto8/thinking/2026-12/05/介面表示規範-1205.md) 第 1～69 段。compact 後新定的：
- 第 65～68 段（fable 第一輪 10 題＋2 確認）：**葉子權限只算 x**（介面檔帶 x→物件要帶 x；不帶就不管，其他寫第一行）；obey 接在 add 後面、可不勾 kill（kill 回拒絕）、tree：是 kernel 先叫它清名冊／不是 kernel 要交 cgroup、stop 收字不做事、自己起的也能寫且沒寫＝三樣全開；`.aos/` 不認得的名字照舊不出聲；a01 標明只是例子；§4.5 合一句；JS VM 只記不選。commit `6a6984048` `d9bf8c963` `bebb9fd04` `dc2a4f0f2`。
- 第 69 段：使用者「讓fable去重審，審完後先按照推薦做規劃」→ fable 第二輪 12 題「全照推薦」，報告 `~/.aos/scratch/fable-review2-1205/report.md`；obey「等題定完再做」→ 已做；`kernel-a02/.aos/mode`「刪」→ 已刪。commit `757750b85`（記錄＋規範＋新開 `proto9/spec/obey.md`＋刪檔）、`d88390bc8`（`proto9/py/aos-kernel` 實作 obey，248→353 行）。
- 測試：iface-tree 137、iface-spec 39、iface-modules 48、py 69，全過。

**手機頁** https://claude.ai/artifact/9QcQYUanNVMVnYrPFyds1f 版本 `1796457739-6577`（源檔 `proto9/docs/pages/iface-writing-1204/iface-writing.html`）。

**還開著**：kernel/proc 舊擬 25＋6 條等重寫（草稿第 139、174、179、340、366 行與 `cpp/aos-procfs` 還是 11-26 舊 obey 說法，等那天一起改）；「沒有可寫 cgroup 時 `procs_ctl kill` 一律回 1」舊擬照留；根節點訊息仍寫 `.`；`proto8/thinking/2026-12/05/README.md` 日索引沒更新；請公司做的五項照舊（見 `17b5e67b9` 的 HANDOFF）。
