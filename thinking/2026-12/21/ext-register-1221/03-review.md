這份是提案的審查（沒參與的 opus）與逐條採納：結論「改了再施工」，要改的都在驗法與 4b 的檔單，4a 的改法本身確認不改行為。

# 03 審查與採納

← [README](README.md)｜提案 [02](02-plan.md)

審的人：沒參與的 opus（Argon 要經活樹的 `agent ask`，這次不碰活樹，改用 opus）。結論「改了再施工」。

| # | 審的意見 | 採納 | 怎麼改 |
|---|---|---|---|
| A1 | 起樹寫法沒說清楚，`--overlay-changed` 會疊進 agent-clear 沒交的檔 | 採 | 驗法寫明只用 `--overlay` 點名四支，另一套 `--commit HEAD` |
| A2 | check8、walk.sh 都不走 `agent-src` 的 `A.load_source`；一次性路徑沒驗到 | 採 | 加程序裡整份 dict 比、`S/.exec agent llm／tools ls -j／hook ls -a` 與假模型一次性 ask；`src diff` 靠 updatable 那支 |
| A3 | 4b 檔單漏 `agent.py`、`agentfollow`、`agent-src`（`A.agentsave.Unreadable` 還經 agent.py 轉手） | 採 | 補進 4b 那行；都不在 agent-clear 的檔裡，撞檔判斷不變 |
| — | 撞檔清單漏 `agentbase`、`agentbasecheck` | 採 | 補上 |
| B1 | 程序裡直接比 `load_source` 的結果 | 採 | 併進 A2 |
| B2 | attention、llm 不另開 `'top'`，用 `PLUG` 已有的 `'ext'` 鍵寫在 X 級 | 採 | 改 02 那列 |
| B3 | `read_ext` 真正的家是 `extdomsrc` | 不採 | 4a 只拿掉 agentext 的 `read_ext`；`agentsrc` 照 agentext 現在的慣例從 `extdom` import，不順手改慣例 |
| B4 | 4b 把 `ClaudeLineMixin` 移到 eca 後 MRO 位置會變，方法表也比 MRO | 採 | 記給 4b；4a 不受影響 |

確認過的：`load_source` 呼叫者只有 `agent.py`（58、133）、`agent-src`（102、106，經 `A.`）、`agentfollow`（118）；`read_levels` 只有 `agentsrc` 用；tool、test、src、install、wf/tools 都不 import 這兩支；只少一條邊、不多環；新掛點 `llm_selfless`、`clear`、`screen_open` 都在 12-17 的框架裡，不用新檔名、不用使用者再裁。
