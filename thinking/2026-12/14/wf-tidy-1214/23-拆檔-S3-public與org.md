S3 拆檔完成：pitfalls、patch-and-commit、org/README 各拆成 2 份，驗收通過（IndexStale 待隊長 --apply）。

# 拆檔 S3 報告

## 拆法與大小（bytes）

| 檔 | 入口 | 分檔 |
|---|---|---|
| wf/public/pitfalls.md | 1552 | pitfalls/01-隊長的shellBash工具.md 5558（前 5 段）；pitfalls/02-乾淨複本要帶齊依賴…一起抄.md 3895（後 5 段） |
| wf/public/patch-and-commit.md | 1331 | patch-and-commit/01-暫存樹的改動搬到已經往前走的main.md 5758（前 3 段）；patch-and-commit/02-工作樹有未交的改動又要先交一個小修.md 3558（後 5 段） |
| wf/org/README.md | 1745 | wf/org/01-哪些是使用者說的.md 5114（哪些是使用者說的、工作室的樣子、成員表）；wf/org/02-標準流程.md 3607（其餘 6 段） |

最大一份 5758 bytes，全部 ≤ 8192。org 分檔直接放 `wf/org/`（不開資料夾），導航「入口」連 `README.md`，相對連結不用重算。

## 程式讀取
三檔都沒被 py/sh/json（除 _index.json）讀取，可拆。

## 留的 `<a id>`
- pitfalls.md：`隊長的-shellbash-工具`、`暫存樹編-cpp-的-cmake-目標要用-_main`（舊錨點，標題早已改，原本就對不上，照留）、`pgrep--af-aos-daemon-會多列幾行不一定是多了-daemon`
- patch-and-commit.md：`commit-request-的坑`
- org/README.md：`哪些是使用者說的`、`成員表`、`標準流程`

## 外部連結可改指分檔（我沒改）
- wf/public/recipes.md:36、行程與環境.md:3、aos-teams/07-…/02-sol走agent-fsm.md:14 的 `pitfalls.md#隊長的-shellbash-工具` → `pitfalls/01-隊長的shellBash工具.md#…`
- wf/public/行程與環境.md:3 的 pgrep 錨點 → `pitfalls/01-…`（pgrep 段在 01）
- wf/public/活樹旁邊.md:15 的 cmake 舊錨點 → 在 `pitfalls/01-…`（該段在 01，錨點本來就壞）
- wf/public/Windows與WSL.md:17 `patch-and-commit.md#commit-request-的坑` → `patch-and-commit/01-…#commit-request-的坑`
- wf/public/patch-and-commit.md:55、69（現在在分檔 01/02 內）與 活樹旁邊.md:26 的 `org/README.md#標準流程` → `org/02-標準流程.md#標準流程`
- wf/org 六張角色卡的 `../README.md#哪些是使用者說的`、`#成員表` → `../01-哪些是使用者說的.md#…`

## 驗收
- check_anchors.py wf AGENTS.md：0 行。
- index_gen.py（不帶 --apply）：`0 without a description`，無 DescMissing；有 `IndexStale wf/public/_index.json differs`（新增分檔所致，隊長 --apply 即可；wf/org 的 _index 同理應會要）。
- wc -c：如上表，皆 ≤ 8192。
- 「」引文比對：pitfalls、patch-and-commit 0 LOST；org 只有「負責人是 main」LOST，是因為我拿 HEAD 比，工作樹上別人未提交的編輯已刪那句（org/README.md 現況行），不是我弄丟的。
- 逐字驗：拆的是工作樹當下版本（含別人未提交的編輯，這三檔在拆之前已有 diff）；拆後接起來與拆前工作樹版本一致（腳本由原檔切出，沒手改）；與 HEAD 的差異只有那些別人的編輯。

## 新增的檔
- wf/public/pitfalls/01-隊長的shellBash工具.md
- wf/public/pitfalls/02-乾淨複本要帶齊依賴wftools測試連proto8一起抄cpp測試連lib一起抄.md
- wf/public/patch-and-commit/01-暫存樹的改動搬到已經往前走的main.md
- wf/public/patch-and-commit/02-工作樹有未交的改動又要先交一個小修.md
- wf/org/01-哪些是使用者說的.md
- wf/org/02-標準流程.md
