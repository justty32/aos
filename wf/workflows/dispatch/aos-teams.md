# aos 的隊形：現在怎麼做（短卡）

← [dispatch](README.md)｜選人判準 [team-model](../team-model.md)

本專案實際怎麼開隊、五件最常做的事的實際指令，只寫**今天的做法**，細節在分檔。改制時直接改這裡。

## 分檔目錄

| 分檔 | 涵蓋 |
|---|---|
| [01-公司WSL](aos-teams/01-公司WSL.md) | 公司那台（WSL）特有的：帳號、監看門檻 |
| [02-指令沙箱與試玩](aos-teams/02-指令沙箱與試玩.md) | 每段做完派人試玩；Claude API 不穩時 |
| [03-使用者原話](aos-teams/03-使用者原話.md) | 隊形相關的使用者原話（11-06、11-07、11-13；11-14 的幾句引在 07），檔尾有一節「已被取代的原話（留底）」 |
| [05-同機session與Argon](aos-teams/05-同機session與Argon.md) | 同機 session 傳話、怎麼找 Argon、LM Studio |
| [06-公司WSL活樹與任務書硬規則](aos-teams/06-公司WSL活樹與任務書硬規則.md) | 活樹現況、任務書必貼的硬規則、停樹換檔 |
| [07-預設流程與agent-fsm](aos-teams/07-預設流程與agent-fsm.md) | 正統規劃流程、sol 走 agent-fsm、commit 與回報的細節 |
| [08-誰做什麼](aos-teams/08-誰做什麼.md) | 誰做什麼 |
| [09-五件常做的事](aos-teams/09-五件常做的事.md) | 五件常做的事、回報、經驗、意見 |
| [10-交件檔](aos-teams/10-交件檔.md) | 交件檔（`.files`、`.msg`）的寫法，用 `wf/tools/hand-in` 交（12-17） |
| [11-問他之前](aos-teams/11-問他之前.md) | 問他之前先分四類、派設計的任務書、題目怎麼寫、沒問的列哪裡 |

<a id="誰做什麼"></a>
<a id="五件常做的事"></a>
<a id="1-commit一律-commit-request不自己-git-addgit-commit跑-index_gen"></a>
<a id="2-問使用者窗口當場問他"></a>
<a id="3-掛-sol-隊員"></a>
<a id="4-等隊員不要卡在同一回合"></a>
<a id="5-活樹旁邊使用者正在用的樹"></a>
<a id="回報經驗意見"></a>

## 交接

- 派線流程、領地表、收線 → [dispatch](README.md)；任務書 checklist → [派線與任務書](../../public/派線與任務書.md)。
- 各層派哪級模型 → [team-model](../team-model.md)；隊伍會撞的資源 → [resources](../resources.md)；模型端點 → [dev-env](../dev-env.md)。
