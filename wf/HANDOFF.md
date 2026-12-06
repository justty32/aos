# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-06 早（家機，main-alt，`.claude-alt` 帳號，Fable 5.2）——使用者寫了「aos 核心規範 v0.1」，fable 照它重想 proto9，三題已裁，施工還沒派

**狀態**：使用者在家機終端機前。本地比 origin 多幾個 commit（12-06 凌晨四個＋今早的），照常 23:00 一起推。沒有子 agent 在跑。活樹（`~/aos-home`）沒起。

**session 內授權**：開場「早安，請先通讀wf/規矩看看狀況。」；接著「先這樣，派fable去幫我按照這份最新規範重新思考。舊的這些如果有必要，那就都可以打掉重來」。push 只有 23:00 那次。施工（照新規範改 proto9）**還沒問過他要不要開工**。

**正在討論的設計**：全在 [照v0.1重想-1206](../proto8/thinking/2026-12/06/照v0.1重想-1206.md)（原話、fable 報告全文、裁定）。
- 最高依據是他親手寫的 `proto9/user-advice/20261206-aos核心規範.md`（**他說先不交**，還沒進 git；引用時抄原文）。
- 已定：規則 3 的 `<result>` 是回覆路徑；有入口的資料夾只跑入口，`.aos/.iface`、`.aos/.exec` 都必須是可執行檔；資料夾入口整個從 `.aos/.meta/call` 換成 `.aos/.exec`。
- 他預告、還沒說細節：`.meta` 要重新規劃，從 `.aos/.meta` 改成直接放 `.aos/` 底下，名詞也會改，「脫離lua的影子」——等他說，不替他排。
- fable 的五刀：規範（`proto9/spec/iface.md` §1、§7 重寫）→ 新寫 `iface-check`（約 200 行）→ 入口改名 → 資料夾寫法示範組 → 規則 3。每刀第一步先上網查現成工具。
- 另一件：`proto9/spec/README.md` 講 `.aos/decl/` 的幾條早過期，要另開清理，刪之前問他。

**12-05 晚做完、上一條 HANDOFF 沒寫到的**：介面改成可執行的介面檔（`proto9/py/schema-check`、12 塊介面、測試、規範，12-05 第 73～75 段）；舊實驗夾 `iface-tree-1205` 刪了；試玩教學頁更新重傳。

**還開著（承上一條）**：試玩組 try-1205 等他玩完回饋；新 fsm agent 要不要取代 `proto9/py/agent`；12-05 的五個小【擬】他沒回；`ctl_split` 的 O_APPEND 測試偶爾失敗；進度檔缺 proto9 規範與介面這條主線的總條目；家機 `~/.aos/scratch` 26 GB（清之前再確認）；請公司做的五項照舊（見 `17b5e67b9` 的 HANDOFF）。
