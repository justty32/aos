# dispatch／CLAIMS — 領地登記（現役、保留、歷史）

← [dispatch](../../skills/dispatch/SKILL.md)｜規矩在 [README § 流程](../../skills/dispatch/SKILL.md#流程)：線只能追加自己那一格；收線移除與歷史整理歸調度者；沒有完成證據就不算收線。

### 現役

| 線 | 可寫目錄 | 唯讀 / 禁區 | 上線時間 |
|----|---------|------------|---------|
| 併入線（workflows 模板併入 aos 的第 3、4 塊；備料 `01959ce`，模板 repo 已 push、家機或公司機都能做，下次開工由調度者開線落檔） | 開線時再定；計畫在 [workflows-into-aos](../../../thinking/2026-11/13/workflows-into-aos.md#第-34-塊落檔計畫先不落檔等調度者通知) | 只併 kernel 薄流程與 dev 包（W21＝B）；模板 repo 唯讀 | 還沒上線 |

### 保留給調度者，任何線都不得寫

| 目錄 | 理由 |
|------|------|
| `AGENTS.md`、`AGENTS/` 的 hub 檔（`WORKFLOWS`／`progress.json`）| 多條線同時動會互相打架，收線時由調度者統一更新 |
| 主工作樹的 commit 權 | 同一時間只有一隊在主工作樹 commit；其他隊用 worktree（見 [resources](resources.md)）|
| 本表既有內容、交接書目錄 | 線只能追加自己那一格 |

### 歷史（收線後移來，附完成證據）

| 線 | 完成證據 | 收線時間 |
|----|---------|---------|
