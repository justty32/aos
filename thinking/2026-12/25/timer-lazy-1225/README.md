timer-lazy-1225：沒有計時的 agent 不再起計時器行程；30 隻閒著的 agent 從 811 MB 降到 570 MB，用起來沒有別的不同。

# 沒有計時就不起計時器行程

他選的：[lua-plan-1225](../lua-plan-1225/README.md) 第 4 題「省」。規範在 `proto9/spec/agent/timer/impl.md` 的「No timers, no timer proc」。

- **什麼時候起**：agent 起來時，存著的清單裡有 timer，或來源夾有 `timers.json`（壞的也算，它的警告照說）；不然等第一次 `agent timer add`，起好了才回。`ls` 不會把它叫起來。
- **什麼時候收**：沒有 timer、沒有進行中的呼叫、清單都存好了、也沒人下指令，這樣滿 60 秒才收。
- **為了一個請求才起的那次不套 `timers.json`**：不然來源裡只跑一次的 timer 會被加第二次，改了檔也會提早生效。
- `src merge` 本來就不動 timer（來源的 timer 每次 agent 起來才套），改前改後一樣。

| 30 隻閒著的 agent | 改前 | 改後 |
|---|---|---|
| 記憶體（Pss，含 kernel） | 811 MB | 570 MB |
| 計時器行程 | 30 個，241 MB | 0 |
| 停了再起，全部答得出來 | 3.1 秒 | 3.1～3.6 秒 |
| 第一次 `timer add`（中位數） | 29 毫秒 | 48 毫秒 |
| 第二次 `timer add` | 18 毫秒 | 18 毫秒 |
| 10 隻有 timer 時的記憶體 | 836 MB | 676 MB |

看得到的差別只有兩個：`X/log` 少了沒有 timer 時的 `timer: started (0 timer(s))`，收掉時多一行；沒用過 timer 的 agent 沒有 `agent/timer/list.json`。
