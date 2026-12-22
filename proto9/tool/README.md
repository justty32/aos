proto9 的工具：最小工具包十支（時間、讀 JSON／md、看 index、寄信收信、讀文字檔、列夾、寫檔）加讀宣告、照宣告呼叫兩支（每支照 tooldef 0.2.0 包成一個工具夾，安裝程式會裝），另有給人與腳本用的原話工具 quotes、掛樹 p9ft、lua lib、藍圖工具 blueprint、架 llm-proxy 的 llm-setup；只用 Python 標準庫（lua lib 除外）。

# proto9/tool：最小工具包

← [proto9](../README.md)｜規格：[proto9接手proto8計劃-1209](../../thinking/2026-12/09/proto9接手proto8計劃-1209.md) 的 R2｜規範：[tooldef](../spec/llm/tooldef/readme.md)、[mail](../spec/agent/mail/readme.md)、[agent](../spec/agent/readme.md) 的「tools」、[安裝佈局](../spec/base/home/readme.md)

12-09 線 p9-tools-1209 做的（使用者第 225、238、245 段：用 proto8 現成那幾支包成新規範的工具夾，給 agent 讀的越短越好）。

## 其餘各段

> 超過 8 KB，按 `##` 標題拆開；本檔只留前言與分檔表，其餘各段逐字在 `docs/` 的分檔（不裝進 `$AOS_HOME`）。

| 分檔 | 涵蓋的段 |
|---|---|
| [docs/01-tools](docs/01-tools.md) | 有哪幾支（一支一列）、參數與錯誤的共同規矩 |
| [docs/02-fs-tools](docs/02-fs-tools.md) | 讀檔、列夾、寫檔三支：寫的範圍、防卡住、錯誤代號 |
| [docs/03-add-to-agent](docs/03-add-to-agent.md) | 怎麼加進一隻 agent；怎麼加；裝進 `$AOS_HOME` 在哪 |
| [docs/04-aos-shell](docs/04-aos-shell.md) | 給人用的：`aos` 特殊模式 |
| [docs/05-p9ft-and-1209](docs/05-p9ft-and-1209.md) | 給人用的：`p9ft/` 掛樹；12-09 第十五輪改的 |
| [docs/06-folder-tree](docs/06-folder-tree.md) | 夾裡有什麼：子夾與 `lib/aos_tool/` 各檔、跟 proto8 不一樣的地方 |
