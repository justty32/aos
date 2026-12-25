# 正統規劃流程、sol 走 agent-fsm、commit 與回報的細節

← [入口](../../../../../../../AGENTS/skills/dispatch/team-card.md)｜涵蓋：正統規劃流程、sol 走 agent-fsm、commit、回報（寄信怎麼寫）、頂層也當 kernel｜上一份 [06-公司WSL活樹與任務書硬規則](../../../../../../../AGENTS/skills/dispatch/hard-rules.md)

> **現況**：這份講 sol、agent-fsm 的部分（正統規劃流程裡派 sol、「sol 走 agent-fsm」那幾節）是 **proto8＋sol 那一代的做法**：sol 12-21 已整個移除（他「收工吧，把那些sol摘掉」），agent-fsm 也是 proto8 的。proto9 以前用 `aos9-hire` 起 fsm（普通 agent），它與說明 `proto9/install/hire/fsm-chore.md` 12-14 已從 repo 刪掉（`debeb17a3`，使用者 12-14「刪掉」），要看舊寫法翻那個 commit 之前的歷史；現在 repo 裡沒有講怎麼起 fsm 的說明；用免費的 luna 實測的紀錄原本在 `~/aos9/persist/company/tasks/013-fsm-buy/trial-1213.md`（不在 repo，12-16 隨 persist 不在了；買不買的評估在同一夾的 `eval.md`）。commit 與回報（寄信怎麼寫）兩節照舊有效，濃縮在 [user.md](../../../../../../../AGENTS/user.md)「交件」與「被派出去的 agent」第 8 條。

只寫今天的做法。入口短卡已有的指令不重抄，這裡補它沒寫的細節。

<a id="正統規劃流程11-13-2340-重述"></a>

## 分檔目錄

> 超過 8 KB，依 [拆檔做法](../../../STRUCTURE/02-結構整理原則.md#拆檔做法) 按 `##` 標題拆開；本檔留前言，各段逐字在下列分檔。

| 分檔 | 涵蓋的段 |
|---|---|
| [01-正統規劃流程](../../../../../../../AGENTS/skills/plan-design/SKILL.md) | 正統規劃流程 |
| [02-sol走agent-fsm](../../../../../../../AGENTS/notes/team/sol-agent-fsm.md) | sol 走 agent-fsm |
| [03-commit](../../../../../../../AGENTS/skills/commit/SKILL.md) | commit、回報、頂層也當 kernel |

<a id="正統規劃流程"></a>
<a id="sol-走-agent-fsm"></a>
<a id="commit"></a>
<a id="回報"></a>
<a id="寄信怎麼寫"></a>
<a id="頂層也當-kernel"></a>