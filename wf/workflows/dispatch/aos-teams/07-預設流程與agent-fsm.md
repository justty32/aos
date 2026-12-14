# 正統規劃流程、sol 走 agent-fsm、commit 與回報的細節

← [入口](../aos-teams.md)｜涵蓋：正統規劃流程、sol 走 agent-fsm、commit、回報（寄信怎麼寫）、頂層也當 kernel｜上一份 [06-公司WSL活樹與任務書硬規則](06-公司WSL活樹與任務書硬規則.md)

> **現況**：這份講 sol、agent-fsm 的部分（正統規劃流程裡派 sol、「sol 走 agent-fsm」那幾節）是 **proto8＋sol 那一代的做法**：sol 現在用不了，agent-fsm 也是 proto8 的。proto9 的 fsm（普通 agent）怎麼起、交活、看做完沒、看用量、收掉，看 [`proto9/install/hire/fsm-chore.md`](../../../../proto9/install/hire/fsm-chore.md)（`aos9-hire new --kind fsm --model chatgpt-gpt-luna --fresh-each --job …/job-chore.md`）；用免費的 luna 實測的紀錄在 `~/aos9/persist/company/tasks/013-fsm-buy/trial-1213.md`（不在 repo；買不買的評估在同一夾的 `eval.md`）。commit 與回報（寄信怎麼寫）兩節[規矩卡](../../common/rules-card.md)仍在引用，照舊有效。

只寫今天的做法（分工見 [wf/org](../../../org/README.md)）。入口短卡已有的指令不重抄，這裡補它沒寫的細節。

<a id="正統規劃流程11-13-2340-重述"></a>

## 分檔目錄

> 超過 8 KB，依 [拆檔做法](../../../STRUCTURE/02-結構整理原則.md#拆檔做法) 按 `##` 標題拆開；本檔留前言，各段逐字在下列分檔。

| 分檔 | 涵蓋的段 |
|---|---|
| [01-正統規劃流程](07-預設流程與agent-fsm/01-正統規劃流程.md) | 正統規劃流程 |
| [02-sol走agent-fsm](07-預設流程與agent-fsm/02-sol走agent-fsm.md) | sol 走 agent-fsm |
| [03-commit](07-預設流程與agent-fsm/03-commit.md) | commit、回報、頂層也當 kernel |

<a id="正統規劃流程"></a>
<a id="sol-走-agent-fsm"></a>
<a id="commit"></a>
<a id="回報"></a>
<a id="寄信怎麼寫"></a>
<a id="頂層也當-kernel"></a>