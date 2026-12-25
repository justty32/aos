原話的查詢與記錄工具：一支命令列程式 `quotes`（取段、找詞、列分件、檢查、接一段），同一份邏輯另包成 `quotes_get`、`quotes_find`、`quotes_append` 三個工具夾給沒有殼的 agent 用；只用 Python 標準庫。原話檔只收深聊（判準在[原話入口](../../../thinking/quotes/aos-原話/README.md)「收什麼」）；決策與指令不走這支工具，窗口收工時手寫進 `thinking/quotes/aos-濃縮版原話/` 的本階段總結（使用者 12-14 晚「只記錄那種類似深聊的」）。

# proto9/tool/quotes：原話工具

← [proto9/tool](../README.md)｜原話檔：[aos-原話/](../../../thinking/quotes/aos-原話/README.md)｜工具夾規範：[tooldef](../../spec/llm/tooldef/readme.md)

12-12 線 alt-quotes-1212 做的（使用者第 453 段「麻煩你們先做」；alt/main 12-12 的提案第 15 節第 1 步（提案是窗口的筆記，不在 repo 裡））。

**`append` 會改原話檔（分件、必要時連入口與上一份分件一起改）。改完照常要走 `AGENTS/tools/commit-request` 交件，這支不替你交。**

## 夾裡有什麼

```
proto9/tool/quotes/
├── quotes                 命令列程式（給人與有殼的 agent）
├── quotes-put             窗口記一段用的：stdin 一行一欄（when、where 必填，context、reading 選填，expect），原話另放檔 → append → 讀回逐字比對；用法在檔頭
├── quotes-same、quotes-committed   事後查：那段與原話逐字一樣、已進 git
├── quotes_get/            工具夾：.exec＋tooldef.json
├── quotes_find/
├── quotes_append/
└── lib/aos_quotes/         共用邏輯：store.py（找檔、讀段）、check.py、append.py、tool.py（三個工具夾的本體）
```

原話放在哪：`--root <夾>`，不給就看環境變數 `QUOTES_ROOT`，再不給就是這支程式所在 repo 的 `thinking/quotes/`（夾裡要有 `aos-原話/`，入口是裡面的 `README.md`）。工具夾沒有 `--root`，只認 `QUOTES_ROOT` 與 repo 預設。

## 其餘各段

> 超過 4 KB，按 `##` 標題拆開；本檔留前言與「夾裡有什麼」，其餘各段逐字在 `docs/` 的分檔。

| 分檔 | 涵蓋的段 |
|---|---|
| [docs/01-for-humans](docs/01-for-humans.md) | 給人（與有殼的 agent）：get、find、ls、check、append 與 append 的規矩 |
| [docs/02-for-agents](docs/02-for-agents.md) | 給 agent（工具夾）：加進 agent、參數表、錯誤代號 |
