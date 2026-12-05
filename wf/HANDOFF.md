# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-05 午前（家機，main，Opus 5.5）——使用者講「介面該用什麼方式表示」規範（原話第 1～16 段）；三隻 fable 報告；那一頁重發；規範初稿 opus 在跑

**狀態**：10:4x 使用者在外面用手機遠端（`/remote-control`），說「好了，你整理一下，我要compact」。今天的 commit 都交在家機、**沒推**（`8e79c812b`、`7bad728da`、`31013cfa5` 與這個收尾的；加上 12-04 深夜沒推的 `fd469b0d9` 等），照常 12-05 晚 23:00 一起推。工作樹乾淨（昨晚留著的頁源檔已審、重發、交了）。家機 main 自己的細節在 [wf/ws/main/notes.md](ws/main/notes.md)。

**session 內授權**
- 使用者開場（逐字）：「早上好，新的一天。請先通讀wf/規矩，看看狀況。事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。agent做事前也要讀過wf/規矩，簡單工作與雜活除外。請用繁體中文跟我交流。」
- 他講想法→main 逐字續記（只記不評），「到一定程度後在麻煩你丟給fable幫我想想」。題目一次一題給。
- 他出門了、用手機：回覆走手機頁規矩（ELI5、短、只講結論）。
- push：照舊家機 23:00。

**今天定的（原話檔 [介面表示規範-1205](../proto8/thinking/2026-12/05/介面表示規範-1205.md)，第 1～16 段；「提到的題目」那節有逐條）**
- 介面＝檔案系統內一棵樹（資料夾或檔案），只取資料夾／檔案、drwx、擁有者、群組；看得到的預設必須有，JSON Schema 只作補充；權限等不符另在 `.aos` 說。
- 末端檔案：先 x 後 r（直接叫系統執行、不經 sh，系統拒絕才讀）；讀出 UTF-8，第一行一行 JSON（＝檔的 `.aos`），空＝普通文字；檢查時執行與否各自隨意，基礎實作順便執行；舊說明檔別管；`.aif` 退休。
- `.aos/` 裡：`.aos/.aos/X`、`decl`、`.meta/`、`name`（取代 `table`，短名一行）、`description`、`format`（值是介面名；JSON Schema 原本的 `format` 不收）、`mode`、`owner`、`group`；其餘名字直接照抄 JSON Schema。`X/.aos/kernel` 的表、`.aos/proc`（proc 應直接 `X/ctl`、`X/state`）、實現了哪些介面、宣稱與信任、介面的介面——先不管。
- JSON 寫介面一律 `.schema.json`（第四版 `<名>.json` 退休）；沒寫 `all_required`（名【擬】）＝可有可無；要有自己的擴展版 JSON Schema 規範與自描述的 meta-schema；`$ref`、`$override` 照 proto8 的指示詞體系（N-45、C-61）。
- 第 16 段：一直說要用 Lua，若有能跟 Lua VM 匹敵的超輕量 JS／TS VM 也可以用（只記，沒派）。

**產出**
- fable 報告三份（全【擬】，main 照回覆全文存檔）：[第一行-1205](../proto8/thinking/2026-12/05/第一行-1205.md)、[JSON-Schema對到aos-1205](../proto8/thinking/2026-12/05/JSON-Schema對到aos-1205.md)、[JSON-Schema介面-1205](../proto8/thinking/2026-12/05/JSON-Schema介面-1205.md)；實驗在家機 `~/.aos/scratch/{leaf-firstline,aos-jsonschema,jsonschema-iface}-1205/`。
- 給使用者看的那一頁重發（同網址 https://claude.ai/artifact/9QcQYUanNVMVnYrPFyds1f ，版本 `1796437969-2edc`，手機版 215 行，跟上第 1～15 段）；源檔 `31013cfa5`。

**還在跑的子 agent**
- **規範初稿（opus，背景，10:3x 派）**：寫在家機 `~/.aos/scratch/iface-spec-1205/`（`spec.md`、`meta.schema.json`＋例子與腳本、`open.md`），把指示詞體系對進來。不 commit。**它回來時若 compact 過、通知沒收到，直接去那個夾看**；main 讀過再轉述給使用者、決定放進 repo 哪裡（大概是 `proto9/` 的規範或當天 thinking，要問他）。
- 之後：照初稿派 opus 做原型第五版（使用者第 15 段「2.好」＝同意這個順序）。

**還開著（等使用者，不催）**
- 三份 fable 報告的小【擬】（頁上第 2 節第一批三條：`.aos/optional`、`$ref` 還是 `ref`、物件自己的 `.aos` 不算成員；其餘摺疊）；兩隻 fable 沒對齊的兩處（檔／夾用 `mode` 第一字還是 `type`；資料夾介面的葉子要不要求物件那邊是檔）。
- 昨晚的題 B（介面自己的檢查放不了程式）、main 讀法第 1、3、4 條、12-04 小【擬】第 3、7～11 條（頁上有列）。
- 12-04 那條的「請公司做的」五項、公司那條的第 1～4 項照舊（見 git 歷史 `17b5e67b9` 的 HANDOFF）。
