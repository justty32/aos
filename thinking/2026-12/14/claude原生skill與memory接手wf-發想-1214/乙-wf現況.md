乙：`wf/` 現在承擔哪些功能、各佔多少檔與 KB（12-14 下午實量；另一條線 wf-tidy-1214 同時在動，數字是當下的）。

← [主檔](../claude原生skill與memory接手wf-發想-1214.md)

量法：`find … -printf %s` 加總（檔案內容大小；`du` 算磁碟佔用會到 4,836 KB）。**整個 `wf/` 是 529 檔、約 3,395 KB**；另有 repo 根的 `AGENTS.md`（16.7 KB）、`CLAUDE.md`（33 B）、`.claude/settings.json`（258 B）。

## 一、照性質分（先看這張）

| 性質 | 內容 | 檔數 | KB |
|---|---|---|---|
| 歷史、凍結 | `refactor/reports`、`tidy/reports`（134 檔 945 KB）；`session_logs`、`inbox/done`（127 檔 532 KB） | 261 | 1,477 |
| 工位 | `ws/`（今天說要清，量的時候是 48 檔） | 48 | 319 |
| 生成物、proto8 的 | code map（`knowledge/`，11 檔 251 KB）、`tools/index_gen_desc.json`（152 KB）、`tree/` | 16 | 410 |
| 程式 | `tools/`（48 檔 377 KB，含測試 15 檔 125 KB）、`public/tools/`（12 檔 66 KB） | 60 | 443 |
| **規矩與流程的字** | `workflows/`（扣掉 reports）57 檔 288 KB、`public/` 25 檔 125 KB、`org/` 與 `advices/` 21 檔 68 KB、`STRUCTURE` 與 `WORKFLOWS.md` 6 檔 20 KB | 109 | 501 |
| 活狀態 | `HANDOFF.md`、`progress.json`、`progress/`、`_index.json` | 4 | 26 |
| 人的地盤 | `user/` | 17 | 70 |
| 其他 | `temp/`、`tools/__pycache__`（都不進 git） | 13 | 148 |

**一半以上（1.8 MB）是歷史與工位，沒有人在日常讀；「能不能讓原生機制承擔」這題真正在談的是那 109 檔約 500 KB 的字，加上 4 檔活狀態。**

## 二、功能清單

| # | 功能 | 現在在哪 | 檔／KB | 誰、什麼時候讀 |
|---|---|---|---|---|
| 1 | 開場路由 | `CLAUDE.md`（一句「去讀 AGENTS.md」，是連結不是 `@` import）→ `AGENTS.md` | 2／17 | 每個 session；靠模型自己去讀 |
| 2 | 開場三軸（信、進度、使用者專屬區） | `AGENTS.md` 一段 | — | 每個 session |
| 3 | 鐵律 2～6 | `AGENTS.md`；規矩卡再濃縮一次 | — | 每個 session |
| 4 | 使用者偏好與確認邊界、原話 | `common/user.md` 加 `user/01～03` | 4／39 | 「每個 session 都要先讀」；壓縮後 hook 貼回 |
| 5 | 規矩卡 | `common/rules-card.md` | 1／9.6 | 被派出去的 agent |
| 6 | 依意圖派發 | `WORKFLOWS.md`、兩份 `_index.json` | 3／14 | 他要我動手做事時 |
| 7 | 各工作流步驟 | feature-dev、testing、refactor、tidy、dev-env、planning、decisions、inbox、resources、team-model、兩份範本 | 約 25／105 | 做那類事時 |
| 8 | 派線、任務書、隊形、配給包、模型分級 | `dispatch/`（aos-teams、CLAIMS、kits） | 22／109 | 當線隊長、派人時 |
| 9 | 程式碼慣例、資料檔契約 | `common/conventions`、`data-files` | 5／24 | 碰原始碼時 |
| 10 | 結構整理原則（超過 8 KB 就拆） | `STRUCTURE.md` 加四個分檔 | 5／12 | 整理時 |
| 11 | 踩過的坑與做法 | `public/`：`recipes` 總表加 22 個主題檔；另有小工具 12 檔 66 KB | 25／125 | 做事前查；各種 agent 都能讀、能投稿 |
| 12 | code map | `knowledge/` | 11／251 | 碰 proto8 原始碼前；proto9 沒有 |
| 13 | 交件排隊、生成器、資料表工具 | `tools/`：commit-request、index_gen、tabledb、quiet… | 48／377 | 每次交件 |
| 14 | 交接 | `HANDOFF.md`（只留一條）、`tools/compact_reload.sh`、`.claude/settings.json` | 1／7 | 壓縮後由 hook 貼 |
| 15 | 進度 | `progress.json`（13 條 open） | 2／17 | 每個 session |
| 16 | 信 | 樹外來信放 `inbox/`（現在 0 封）、用法 `inbox.json`；樹內走 aos 信箱 | — | 每個 session |
| 17 | 分工 | `org/`（proto8 那一代的位子）；現行公司手冊在 `~/aos9/persist`（這台沒有那個夾） | 8／44 | 決定派給誰時 |
| 18 | 對 aos 的意見 | `advices/` | 13／23 | 改 aos 時 |
| 19 | 使用者專屬區 | `user/` | 17／70 | 人的地盤，agent 只讀 |
| 20 | 每隻 agent 的筆記 | `ws/`、eca 範本的 `notes_path`（指到 `wf/ws/eca-aos/notes.md`） | — | 那隻開場與壓縮後 |
| 21 | 原話與授權紀錄 | 不在 wf：`proto9/spec/aos-原話/`；長期規矩抄進第 4 項 | — | 要查出處時 |

## 三、一個 session 開場實際讀多少

- `CLAUDE.md` 27 字元 → `AGENTS.md` 9,601 字元 → `user.md` 7,174 字元：**開場約 1.7 萬字元**。
- 要動手做事再加 `WORKFLOWS.md` 5,185 字元與那個工作流的入口（例：tidy 入口 5,060、aos-teams 9,861）。
- 被派出去的再加規矩卡 5,348 字元。
- 這些都是「規矩叫它讀」，沒有哪一樣是機制保證載入的；唯一的機制是壓縮後那個 hook。

## 四、順手看到的兩件事

1. **壓縮後那個 hook 印的字超過上限**。它印 `user.md` 加三個分檔（19,255 字元）再加交接第一條（3,031 字元），合計約 2.2 萬字元；官方文件寫 hook 的輸出上限是 10,000 字元，超過只給 2,000 字元預覽（甲第一節）。腳本自己也印了一句「This output is long and may be cut off after its first lines」。所以「壓縮後把 user.md 全文貼回去」現在多半沒有做到（推；沒有實測）。
2. **wf 自己已經長得像 skill**。`index_view` 一行一項「名 TAB 一句話」、要哪項再取全文；每個檔第一行一句話、由 `index_gen` 生成索引；入口檔 8 KB 內、細節進分檔。這跟 skill 的「開場只載名字與描述、叫到才載全文、附檔被提到才讀」是同一個做法，差別只在誰來做比對：wf 是模型照規矩自己去翻索引，skill 是 CLI 把描述塞進上下文。
