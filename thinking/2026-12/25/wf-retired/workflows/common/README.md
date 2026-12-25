# common — 跨工作流共享（入口）

← [WORKFLOWS](../../../../../../AGENTS/skills/index.md)｜[AGENTS.md](../../../../../../AGENTS.md)

不專屬任一工作流、各工作流共用的東西。這是本區的**入口**。

<!-- wf-nav -->
| 路徑 | 內容 | 來源 |
|------|------|------|
| [wf/public](../../public/README.md#主題) | 坑（跨工作流與各工作流的都在這裡）| kernel |
| [user.md](../../../../../../AGENTS/user.md) | 使用者偏好、確認邊界，加上被派出去的 agent 要守的規矩（原本的規矩卡與 `user/` 分檔 12-17 併進來） | kernel |
| [data-files.md](../../../../../../AGENTS/library/wf-table/contract.md) | 資料檔契約 `wf-table/1`：給 AI 消化的條列 >1 KB 抽 `.json`／`.csv`、`tabledb.py` 讀寫；給人導航的連結表留 md | kernel |
| [data-files-fmt.md](../../../../../../AGENTS/library/wf-table/fmt.md) | json 值裡跨層路徑用 `$fmt` 代號展開，省 `../../../` | kernel |
| [conventions.md](../../../../../../AGENTS/notes/dev/conventions.md) | **程式碼慣例**；碰原始碼的工作流共用 | dev 包 |

> 過時的共通文檔封存進 `common/archive/`。本入口檔若膨脹，照 [STRUCTURE](../../../../../../AGENTS/structure.md) 拆。
