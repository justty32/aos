# proto8 討論紀錄：2026-12-25

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [lua-plan-1225](lua-plan-1225/README.md) | lua-plan-1225：把 aos 放到 Lua／Python 上的計畫；兩套可以共存，已經試跑過，不必換底層；建議先做兩小步（同一個東西三種做法、用 Lua 直接叫現在的 agent），等他選。 |
| [lua-steps-1225](lua-steps-1225/README.md) | lua-steps-1225：Lua 計畫的第 1、2 步做好了，可以自己試：同一個計數器三種做法，叫的人分不出來；用 Lua 直接叫 agent 與模型也能用，但一段簡單的程式只比 shell 好一點。 |
| [timer-lazy-1225](timer-lazy-1225/README.md) | timer-lazy-1225：沒有計時的 agent 不再起計時器行程；30 隻閒著的 agent 從 811 MB 降到 570 MB，用起來沒有別的不同。 |
