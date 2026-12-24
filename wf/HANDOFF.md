# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-24 16:30（公司，收工）——alt（窗口）

寫的人：公司 WSL 的 alt。回覆繁中，白話、短，先講結論；待裁用選項框。機器 17:10 關機，12-25 放假，週一 12-28 才開。公司這台**不跑測試、不起 aos 程式**（硬碟兩次 ext4 錯誤，他選「先不修，照常用」），測試全交 Duet。

### 活樹與換版
- 活樹裝的是 `6368acd42`；之後 main 上八十幾個 commit 都沒裝、沒在這台跑過。**週一早上換版**，前提是 Duet 的全套測試綠（最後請它測的 head 是 `6501ec4d1`，之後只多了文件）。
- **Duet 16:43 回了 `6501ec4d1` 的總結**（信在 alt 的信箱，topic suite）：全套 8313 過、14 不過；12 個是 Duet 那台的老問題、1 個重跑就過、1 個是測試沒跟上（`spec/agent/test/llm.sh` 的 am-llm：`tools get` 多印了 argv，`tools ls -j` 沒有）。各線要它跑的都綠。它交了兩個補丁（離開鍵拒收 C-g、am-llm 測試對齊），放在 aos-hub 的 `duet/reports/2026-12-24/patches-on-6501ec4d1/`，**還沒收進 main**；週一先定 argv 該不該進 `tools get`，再照正規實作線收。六個沒測試的角落它還在補。
- 換版要做的事寫在各線的 README「For the window at the swap」：先寫 `kernel/links.json` 與每個港口的 `expose` 清單（港口現在只公布登記過的位址）、裝、`aos-link`、butler 與 eca `src merge`、看門狗改成 `--end-behavior` 加 `aos-ping` 再拆舊的六條 cron。細節在 `thinking/2026-12/24/watch-simple-build-1224/`、`hr10-llm-peer-1224/`、`hr4-proc-set-1224/`。

### 今天他定的
- 不要訂死、不要預設、不要限制使用者；風險自擔，只做必要的擋（原話見濃縮版 12-24）。`kernel set` 的名字改回 `set`；工作目錄的洞不擋也不警告。
- 調查「都走正規調查線」：fable、astra、argon 三方各自出稿、互看、收斂，opus 只主持；窗口今天一開始偷了步驟，被他問到才補。
- repo 是公開的：公司的東西不進 aos；活樹上公司 agent 的名字不寫進文件與 commit。

### 今天的調查（都只有文件，沒跑過任何東西）
- `thinking/2026-12/24/`：`lua-base-1224`（底層換 Lua／Python：路徑樹留著當底）、`resource-plan-1224`（成本資源：四欄分開、注意力是圍欄）、`pathlen-1224`（先修 aos 自己的 256 字上限）、`journeys-1224`（四種開發歷程、泥土先糊再雕、介面是形狀的限制、臨時發明的資源、使用者也是一棟樓；16:10 他要全部回爐：資源就是一個名字加底下的東西，其餘都是可換的預設）。每夾的 `three-way.md` 尾端有給他的勾選題，**都還沒問**。
- journeys-1224 沒做完的列在它的 README：通用形式只問了一輪、兩份稿沒互看、成本資源的三方文字是回爐前寫的。
- **他的工作方式模型第一版**只在公司本機 `~/aos/scratch/user-model-1224/`（不進 repo；含封存的預測 `predictions.md`，他作答前不要給他看）。週一：用他對那些勾選題的真實回答對分數；把帶前後文的紀錄完整讀一遍（今天只抽樣 30%）；問他模型放哪。

### 等他的
- 上面各調查的勾選題；新名字第二張表（`kernel set`、`--boot-behavior`、`--grace-wait`、`kernel rm --mv`、`llm reload`、`expose`、`ipc`、`shell.net`、`--end-behavior`、`aos-ping` 等）；成本與上限的現有程式他說要自己先看，那一塊不動。
- 家機那邊還開著的：`thinking/2026-12/23/grow-prog-1223/`（他的 try.txt 語法，沒跑過），照家機 12-23 晚的交接，沒有新進展。
