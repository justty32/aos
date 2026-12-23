這夾是 12-23 公司活樹兩次整理（peer、llms）實際照做的計畫與腳本，給家機的窗口重做、也給 tree-tidy-1223 當案例。

# 兩次整理的案例

← [tree-tidy-1223](../README.md)

| 檔 | 一句話 |
|---|---|
| [01-peer-plan](01-peer-plan.md) | peer-manjaro、peer-duet → peer/{manjaro,duet}；末段「家機」講家機怎麼改 |
| [02-llms-plan-a](02-llms-plan-a.md) | eca-kernel、llm-local、llm-proxy、webchat → llms/…：判斷、停多久、步驟 |
| [03-llms-plan-b](03-llms-plan-b.md) | 同一份的後半：誰寫著舊路徑、之後要改的檔、退回、要他決定 |
| [repoint.py](repoint.py) | 改每隻 agent 的 llm 行；不加 `--do` 只印，`--back` 改回去 |

兩份都在 2026-12-23 於公司活樹做完（peer 08:56、llms 08:58），照計畫走，只有三處不同：

1. 做的時候有 eca 畫面開著（計畫要求沒有）。結果無害：那些畫面只是不算進新的 eca-kernel，要 `eca close` 再 `eca open` 才算。
2. webchats-maigpt 底下的 test、test-2，連同這個 kernel，照他的話刪掉，沒有留著。
3. 先搬 duet 再搬 manjaro，避開 manjaro 正要開的那班 sync。

計畫裡的路徑與名字是公司的；`$D`、`repoint.py` 的位置與家機的根（`~/aos/run`）照做前要換。舊夾的 tar 在公司 `~/aos/scratch/peer-gather-1223/old.tgz` 與 `~/aos/scratch/llms-gather-1223/old.tgz`，只留本機（裡面有信與 token），不進 git。
