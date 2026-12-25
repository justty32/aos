# AGENTS/ 索引

`AGENTS/` 直接底下每個檔案與資料夾的一句話描述。新增、改名、刪除時要同步更新這裡。

| 項目 | 描述 |
| --- | --- |
| [index.md](index.md) | 本檔。 |
| [structure.md](structure.md) | 這個資料夾的結構、索引怎麼維護、怎麼拆檔。 |
| [rules.md](rules.md) | 內容上的規則：大小上限、證據標記、私密資料。 |
| [handoff.md](handoff.md) | 交接：做到哪、還沒做完的事；窗口開場先看。 |
| [user.md](user.md) | 使用者的偏好與規矩，加上被派出去的 agent 要守的事；每個 session 都讀。 |
| [skills.md](skills.md) | skills 的用法：什麼時候查、怎麼新增。 |
| [skills/](skills/) | 每個 skill 一個資料夾；從 [skills/index.md](skills/index.md) 進去。 |
| [memory.md](memory.md) | memory 的用法：怎麼查、什麼時候記。 |
| [memory/](memory/) | 每則 memory 一個資料夾；從 [memory/index.md](memory/index.md) 進去。 |
| [notes.md](notes.md) | 筆記的基本事實與導航。 |
| [notes/](notes/) | 筆記細節，分 `dev/`、`team/`、`deploy/`、`aos/`、`history/`；從 `notes.md` 進去。 |
| [library.md](library.md) | 資料庫的用法，以及怎麼投稿。 |
| [library/](library/) | 資料庫：`pitfalls/`、`wf-table/`、`models/`。 |
| [tools.md](tools.md) | 常用工具的用法與測試指令。 |
| [tools/](tools/) | 工具本體；指令清單在 [tools/_index.json](tools/_index.json)。 |
| [ws/](ws/) | 三個工位：[impl](ws/impl/README.md)（proto9 的程式）、[keep](ws/keep/README.md)（規範與規矩）、[main](ws/main/README.md)（頂層）。 |
| [progress.json](progress.json) | 還沒完成的事；用 `tools/progress-view` 看，用 `tools/commit-request` 改。 |
| [progress/](progress/) | 進度的分類檔。 |
| [inbox/](inbox/) | 樹外的信；辦完的移進 `inbox/done/`。 |
| [source/](source/) | 窗口用的關起來的 agent 定義，見 [README](source/README.md)：`fix/`、`hunt/`。 |
