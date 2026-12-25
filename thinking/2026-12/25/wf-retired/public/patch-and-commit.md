# wf/public/patch-and-commit — 搬回 main、驗收全套、commit-request 的坑、放行與封存

← [wf/public](../../../../../AGENTS/library.md)｜commit-request 的正式用法在 [07「commit」](../../../../../AGENTS/skills/commit/SKILL.md#commit)（兩行指令在 [aos-teams 入口第 1 件](../../../../../AGENTS/skills/dispatch/team-card.md)），這裡只放踩過的坑

## 分檔目錄

> 超過 8 KB，依 [拆檔做法](../STRUCTURE/02-結構整理原則.md#拆檔做法) 按 `##` 標題拆開；本檔留前言，各段逐字在下列分檔。

| 分檔 | 涵蓋的段 |
|---|---|
| [01-暫存樹的改動搬到已經往前走的main](../../../../../AGENTS/skills/commit/port-patch.md) | 暫存樹的改動搬到已經往前走的 main、驗收跑全套，不能只跑你改的那幾夾、commit-request 的坑 |
| [02-工作樹有未交的改動又要先交一個小修](../../../../../AGENTS/skills/commit/edge-cases.md) | 工作樹有未交的改動，又要先交一個小修、把檔複製進 repo：暫存名再改名，交前確認底之後沒人動、放行 commit：看三樣；放行的是看過的那一版、兩線同時改同一份計數：後交的以交件當下的 HEAD 重算、封存或搬檔：預設留指標頁，不帶 `--rm` |

<a id="commit-request-的坑"></a>
