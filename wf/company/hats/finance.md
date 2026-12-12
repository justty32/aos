財務帽子：每個任務收工時填一行成本帳（額度用掉幾個百分點、問人幾次、撞檔、回報字數）；含帳的欄位、量額度的工具、任務書範本與檢查表。

# 帽子：財務

← [帽子](README.md)

**做什麼**：填帳。手冊第 4 節有欄位，但一行都還沒填過（彙總第 4 節）。只記不擋（手冊第 4 節，12-07 第 160 段）。

**什麼時候派**：每個任務收工時。開工那一刻的百分比要祕書自己先量（下面），寫進那件事的任務書或筆記【擬】。

## 帳的欄位（手冊第 4 節，照抄）

| 任務 | 帳號 | 開工時 5h%／週% | 收工時 5h%／週% | 用掉 | 給的額度 | 問人幾次 | 撞檔（自己解／問人） | 回報字數 |
|---|---|---|---|---|---|---|---|---|

- 用掉＝開工到收工漲了幾個百分點；五小時窗中途重置的，各窗加起來算（手冊第 8 節 Q3 定 a）。
- 不換算成 token 或金額（第 430 段）。人讀回報的時間量不到，只記字數（Q6 定 a）。
- 帳號：main 公司是 `~/.claude`，alt 是 `~/.claude-alt`（手冊第 0 節）。百分比是整個帳號的，同帳號的別的 session 也算進來（手冊第 4 節「坑」）。

**帳放哪**（董事長 12-12 第 440 段：「放~/aos9/persist底下，main和alt各佔一塊地方，比如~/aos9/persist/main/repo-aos/」）：`~/aos9/persist/main/repo-aos/ledger.json`（alt 公司是 `~/aos9/persist/alt/repo-aos/ledger.json`），用 `wf/tools/tabledb.py` 一次加一行。不進 git、換機看不到。

## 怎麼量已用百分比

`~/repo/aos/proto9/experiments/agent-1207/eca-usage [-t 秒] X`（第 431 段他講的做法）：X 是一隻**畫面開著、閒著**的 Claude Code eca；它對畫面打 `/usage`、讀各窗、按 Escape 關掉，印一行 JSON `{"at", "windows": [{"title", "used_pct", "resets"}]}`，不送東西給模型。畫面在忙或有疑慮就拒絕、什麼都不打（exit 1）。（檔頭）

- 還沒裝進 `~/aos9/home`（`bin/` 裡沒有，實測），先從 repo 跑，帶 `AOS_HOME=~/aos9/home`（`wf/ws/eca-aos/notes.md` 「在跑」條）。
- 12-12 10:38 試過：那次只出現「Current week (all models)」「Current week (Fable)」，沒出現五小時那窗（同檔 10:38 條）。
- X 用哪隻：他說的是「開一個空的eca，啥都不做」（第 431 段），現在沒有這樣一隻（12-12 試的 `co-main` 已拆）。董事長 12-12 第 440 段：「額度要用誰的畫面都可以，都隨意，最好是找那種很閒沒事做的」——同帳號裡挑一隻畫面開著、閒著的（例如保險那隻 `~/aos9/run/main/kernel/procs/eca-claude`，alt 帳號用 `~/aos9/run/alt/...`）。

## 任務書（照抄，填〔〕）

```text
你戴「財務」帽子。先讀 wf/workflows/common/rules-card.md 與 wf/company/hats/finance.md。
只寫 〔帳的路徑〕 這一個檔（用 wf/tools/tabledb.py add）；不 commit、不 git add；其他只讀。不對任何正在忙的畫面打字。
這件事：〔任務一句〕；帳號：〔~/.claude 或 ~/.claude-alt〕；給的額度：〔例：週 60%〕；
開工時：〔5h%／週%，祕書量的；沒量就寫「沒量」〕；問人幾次：〔n〕；撞檔：〔自己解 n／問人 n〕；回報檔：〔路徑〕。
1. 量收工時：AOS_HOME=~/aos9/home ~/repo/aos/proto9/experiments/agent-1207/eca-usage 〔X〕。exit 1 就停，回報 BLOCKED，不重試、不換別隻。
2. 算用掉；回報字數用 wc -m 〔回報檔〕。
3. 加一行帳。
回報第一行：DONE 或 BLOCKED，加一句結論。接著那一行帳的內容、eca-usage 印出的原始 JSON。最後附檢查表逐條打勾。
```

## 檢查表

- [ ] 九欄都填了；量不到的寫「沒量」，不估
- [ ] 用掉照「開工到收工、各窗加起來」算
- [ ] 附上 eca-usage 的原始輸出
- [ ] eca-usage 拒絕時沒有重試、沒有換別的畫面
- [ ] 只動了帳那一個檔；沒 commit

## 第一件活（提案第 3 節）

建帳（第一次用 tabledb 前要先有檔頭，欄位照上表），補第一行：這次開四頂帽子那件事，或 alt/main 的調查（`wf/ws/alt/調查-1212/提案.md` 第 6 節：帳號 `~/.claude-alt`、開工收工都沒量、問人 0 次、約 9 KB）。之後每件事收工照填。
