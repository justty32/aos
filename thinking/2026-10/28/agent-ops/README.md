# 2026-10-28 agent 函數的常用操作：queue、endpoint、tools、時間點、阻塞，都要是 aos 函數

← [thinking](../../../README.md)｜月份表 [2026-10](../../README.md)｜前情：[10-28 hub-kernel](../hub-kernel/README.md)（決定 11：prompt＝stdin／stdout 當 queue；決定 13：插話時打斷或等做完由各 agent 自己設定）、[10-28 aos-tools](../aos-tools/README.md)、[10-28 hub-adapter](../hub-adapter/README.md)（say／listen 的信箱協議）｜**結論／代定（細節設計）：[10-28 agent-round](../agent-round/README.md)**｜相關條文：[CONVENTION P-11～P-26、P-41](../../../../proto8/docs/CONVENTION/02-題目stack停錯腦.md)

規矩見 [thinking/README](../../../README.md)：只留使用者原文、決定、結論。提案一、提案二是使用者說「記下來」的 AI 提案，未逐條點頭；決定在「決定」那一節；細節設計在 [agent-round](../agent-round/README.md)。

## 分檔目錄

| 分檔 | 涵蓋的段 |
|---|---|
| [01-使用者原文](01-使用者原文.md) | 使用者原文（10-28，逐字） |
| [02-決定](02-決定.md) | 決定（10-28） |
| [03-提案一-常用操作](03-提案一-常用操作.md) | 提案一：常用操作、提案二：照決定 1 重寫的 pseudo code（都是提案，未定）、未決 |

<a id="使用者原文10-28逐字"></a>
<a id="決定10-28"></a>
<a id="提案一常用操作提案未定"></a>
<a id="queue-對到既有信箱提案未定"></a>
<a id="endpoint-中途換提案未定"></a>
<a id="tools提案未定"></a>
<a id="阻塞提案未定"></a>
<a id="黑盒子claude-codecodex提案未定"></a>
<a id="提案二照決定-1-重寫的-pseudo-code提案未定"></a>
<a id="外面的人用的操作提案未定"></a>
<a id="附帶結論提案未定"></a>
<a id="跟原則對不上的提案未定"></a>
<a id="未決"></a>
