財務帽子：每個任務收工時填一行成本帳（額度用掉幾個百分點、問人幾次、撞檔、回報字數）；含帳的欄位、量額度的工具、任務書範本與檢查表。

# 帽子：財務

← [帽子](README.md)

**做什麼**：填帳。手冊第 4 節有欄位；12-12 兩間公司的帳都建了（見「第一件活」）。只記不擋（手冊第 4 節，12-07 第 160 段）。

**什麼時候派**：每個任務收工時。開工那一刻的百分比要祕書自己先量（下面），寫進那件事的任務書或筆記【擬】。

## 帳的欄位（手冊第 4 節的九欄，加一欄 note）

帳檔裡的欄名一律用下面的英文（12-12 建帳時定的，照現成的帳檔）；值可以寫中文：

| 欄名 | 手冊第 4 節的欄 | 填法 |
|---|---|---|
| `task` | 任務 | 一句 |
| `account` | 帳號 | `~/.claude` 或 `~/.claude-alt` |
| `start_pct` | 開工時 5h%／週% | 祕書開工時量的；沒量寫「沒量」 |
| `end_pct` | 收工時 5h%／週% | eca-usage 讀到的；量不到寫「沒量到：原因」 |
| `used` | 用掉 | 開工或收工有一頭沒量，寫「算不出」 |
| `quota_given` | 給的額度 | 例「週 60%」；沒給寫「沒給數字」 |
| `asks` | 問人幾次 | 數字 |
| `collisions` | 撞檔（自己解／問人） | 例「0／0」 |
| `report_chars` | 回報字數 | `wc -m` 的數字，只放數字或「約 N KB」 |
| `note` | （手冊沒有，12-12 加） | 其他備註：子 agent 用量、哪隻畫面量的、5h 窗沒出現等；沒有就空 |

- 用掉＝開工到收工漲了幾個百分點；五小時窗中途重置的，各窗加起來算（手冊第 8 節 Q3 定 a）。
- 不換算成 token 或金額（第 430 段）。人讀回報的時間量不到，只記字數（Q6 定 a）。
- 帳號：main 公司是 `~/.claude`，alt 是 `~/.claude-alt`（手冊第 0 節）。百分比是整個帳號的，同帳號的別的 session 也算進來（手冊第 4 節「坑」）。

**帳放哪**（董事長 12-12 第 440 段：「放~/aos9/persist底下，main和alt各佔一塊地方，比如~/aos9/persist/main/repo-aos/」）：`~/aos9/persist/main/repo-aos/ledger.json`（alt 公司是 `~/aos9/persist/alt/repo-aos/ledger.json`），用 `wf/tools/tabledb.py` 一次加一行。不進 git、換機看不到。

**建新帳檔**（tabledb 只加行、不建檔）：照 `~/aos9/persist/main/repo-aos/ledger.json` 現成的檔頭抄一份——`contract`、`source`、`extracted`、`description`、`link_columns`、`columns`（上表十欄，照順序）照抄，`rows` 留 `[]`；再用 `python3 ~/repo/aos/wf/tools/tabledb.py <帳檔>` 看列數與欄位對不對。兩份現有的帳 12-12 已補上 `note` 欄。

## 怎麼量已用百分比

`~/repo/aos/proto9/experiments/agent-1207/eca-usage [-t 秒] X`（第 431 段他講的做法）：X 是一隻**畫面開著、閒著**的 Claude Code eca；它對畫面打 `/usage`、讀各窗、按 Escape 關掉，印一行 JSON `{"at", "windows": [{"title", "used_pct", "resets"}]}`，不送東西給模型。畫面在忙或有疑慮就拒絕、什麼都不打（exit 1）。（檔頭）

- 還沒裝進 `~/aos9/home`（`bin/` 裡沒有，實測），先從 repo 跑，帶 `AOS_HOME=~/aos9/home`（`wf/ws/eca-aos/notes.md` 「在跑」條）。
- **有時只出現週的窗、沒有五小時那窗**（12-12 10:38 與收工時兩次都是：只有「Current week (all models)」「Current week (Fable)」）：照讀到的填週%，5h 那半寫「沒出現」，在 `note` 記一句。
- **X 用哪隻**：董事長 12-12 第 440 段「額度要用誰的畫面都可以，都隨意，最好是找那種很閒沒事做的」。用同帳號的保險那隻：
  - `~/.claude`（main 公司）：`~/aos9/run/main/kernel/procs/eca-claude`
  - `~/.claude-alt`（alt 公司）：`~/aos9/run/alt/kernel/procs/eca-claude`
- **畫面沒開就量不到**：eca-usage 只對開著的畫面打字，沒開就在 stderr 印 `error: … no screen open …`、退 1（12-12 alt 那次就是這樣；檔頭）。財務帽子不替它開畫面；量不到照任務書第 1 步記。

量額度會在那隻 eca 的畫面上打字，是「活樹不下令」的例外（規矩卡硬規則 1，董事長 12-12 第 440、441 段）：只准 `eca-usage` 對任務書點名的那一隻，別的不做。

## 任務書（照抄，填〔〕）

```text
你戴「財務」帽子。先讀 wf/workflows/common/rules-card.md 與 wf/company/hats/finance.md。
只寫 〔帳的路徑〕 這一個檔（用 wf/tools/tabledb.py add）；不 commit、不 git add；其他只讀。不對任何正在忙的畫面打字。
這件事：〔任務一句〕；帳號：〔~/.claude 或 ~/.claude-alt〕；給的額度：〔例：週 60%〕；
開工時：〔5h%／週%，祕書量的；沒量就寫「沒量」〕；問人幾次：〔n〕；撞檔：〔自己解 n／問人 n〕；回報檔：〔路徑〕。
1. 量收工時：AOS_HOME=~/aos9/home ~/repo/aos/proto9/experiments/agent-1207/eca-usage 〔X〕。exit 不是 0（1＝拒絕、什麼都沒打，例如畫面沒開或在忙；4＝打了 /usage 但讀不到；檔頭）就不重試、不換別隻：end_pct 記「沒量到：〈它印的原因〉」，其餘照填。
2. 算用掉：開工或收工有一頭沒量，used 記「算不出」；只出現週窗時 5h 那半寫「沒出現」。回報字數用 wc -m 〔回報檔〕。
3. 加一行帳（十欄：task account start_pct end_pct used quota_given asks collisions report_chars note），python3 ~/repo/aos/wf/tools/tabledb.py 〔帳的路徑〕 add task=… … note=…。
回報第一行：DONE（量不到也是 DONE，帳照記）或 BLOCKED（帳寫不進去才算），加一句結論。接著那一行帳的內容、eca-usage 印出的原始輸出。最後附檢查表逐條打勾。
```

## 檢查表

- [ ] 十欄都填了（`note` 沒有就空）；開工沒量寫「沒量」、收工量不到寫「沒量到：原因」、算不出的寫「算不出」，不估
- [ ] 用掉照「開工到收工、各窗加起來」算
- [ ] 附上 eca-usage 的原始輸出（含退 1 時印的那行）
- [ ] eca-usage 拒絕時沒有重試、沒有換別的畫面
- [ ] 只動了帳那一個檔；沒 commit

## 第一件活（提案第 3 節）：12-12 已做完

12-12 建好兩份帳、各補了第一行：`~/aos9/persist/main/repo-aos/ledger.json`（開公司第一天，main/main）、`~/aos9/persist/alt/repo-aos/ledger.json`（alt/main 的調查；收工時畫面沒開，end_pct 記「沒量到」）。同天補上 `note` 欄，alt 那行原本塞在 report_chars 的備註搬進 note。之後每件事收工照填。
