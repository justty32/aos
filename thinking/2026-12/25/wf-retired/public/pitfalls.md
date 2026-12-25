# wf/public/pitfalls — 踩坑與解法：隊長的 shell、建置與乾淨複本

← [wf/public](../../../../../AGENTS/library.md)｜交 commit 與搬補丁的坑見 [patch-and-commit](../../../../../AGENTS/skills/commit/port-patch.md)；帶 sol 的坑見 [sol-crew](../../../../../AGENTS/notes/team/sol-crew.md)；其他主題看 [README 的主題表](README.md#主題)

## 分檔目錄

> 超過 8 KB，依 [拆檔做法](../STRUCTURE/02-結構整理原則.md#拆檔做法) 按 `##` 標題拆開；本檔留前言，各段逐字在下列分檔。

| 分檔 | 涵蓋的段 |
|---|---|
| [01-隊長的shellBash工具](../../../../../AGENTS/library/pitfalls/agent-shell.md) | 隊長的 shell（Bash 工具）、zsh 其他會吃字的寫法、Read／Glob／Edit 在工作區外被擋、`pgrep -af aos-daemon` 會多列幾行，不一定是多了 daemon、暫存樹編 cpp 的 C++：make 目標要用 `<名字>_main` |
| [02-乾淨複本要帶齊依賴wftools測試連proto8一起抄cpp測試連lib一起抄](../../../../../AGENTS/library/pitfalls/clean-copy.md) | 乾淨複本要帶齊依賴：wf/tools 測試連 proto8 一起抄，cpp 測試連 lib 一起抄、乾淨複本的標準跑法：git archive＋疊檔、執行檔自己編、PATH 不撿到活樹的、資料列多了新鍵：既有斷言連新鍵的值一起比，不要剝掉再比、暫存 git 的 commit 會吃進 `.orig`、`__pycache__`、試真東西別碰原件 |

<a id="隊長的-shellbash-工具"></a>
<a id="暫存樹編-cpp-的-cmake-目標要用-_main"></a>
<a id="pgrep--af-aos-daemon-會多列幾行不一定是多了-daemon"></a>
