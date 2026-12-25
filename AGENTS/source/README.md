窗口自己用的 agent 定義：高風險的活（可能吃爆記憶體、卡死、亂寫檔）不用子任務，從這裡掛一隻關起來的 agent 去做。

← [AGENTS](../skills/index.md)

| 夾 | 做什麼 |
|---|---|
| `fix/` | 拿一個確認過的 bug，修到交件 |
| `hunt/` | 在一塊範圍裡找 bug、證明它，不改 repo |

兩個都是 eca claude（opus）。工具、hook 照 `proto9/src/eca-claude`；`agent/system.md` 前半抄自安裝裡同一個來源，那邊大改時這裡要跟著換。

- **關法**：名單不能放在 agent 寫得到的地方，所以在私庫 `aos-private/work-ns/work.json`：只寫得到 repo（`thinking/user`、`AGENTS/source` 除外）、`~/aos/scratch`、`~/.claude`；活樹整個藏起來，只留寄信給窗口的口；6G 記憶體、4 顆 CPU；看不到別的行程。名單擋的是失控，不是惡意：網路沒斷。
- **什麼時候用**：餵怪輸入、壓力測試、還沒修的洞。一般的活照舊用子任務。
- **裡面做不了**：要 `systemd-run` 的（測 `mem`、`cpu` 名單）、要看活樹的。

窗口先帶上 kernel（`aos req $AOS_AGENT_SELF ext add kernel`，做一次就好），再：

```sh
M=$AOS_AGENT_SELF
aos req $M kernel exec --name <線名> --log log --cwd ~/repo/aos --ns ~/repo/aos-private/work-ns/work.json ~/repo/aos/AGENTS/source/fix </dev/null
aos req $M/kernel/procs/<線名> agent say --from $M "<任務書>" </dev/null
aos req $M kernel rm --kill <線名> </dev/null      # 收到回報、收完件之後
```
