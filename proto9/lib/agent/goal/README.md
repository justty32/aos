擴充 goal：agent 的目標，與 `goal set` 掛上的 hook 和工具。

# lib/agent/goal

← [lib](../../README.md)｜規範：[spec/agent/goal](../../../spec/agent/goal/readme.md)、實作在 [impl.md](../../../spec/agent/goal/impl.md)

## 入口

- `goal_remind`：`goal set` 掛在 `done` 上的通知 hook（sh），名字 `goal_remind`：從事件 JSON 取出 agent 與這輪叫過的工具，叫 `X agent goal remind --tools K`。
- `goal_done`：`goal set` 加上的工具，名字 `goal_done`；模型叫它表示目標完成，它叫 `$AOS_AGENT_SELF agent goal done`。`goal_done tooldef` 印它的 tooldef；送給模型的說明由 `goal set` 換成帶著目標全文的一句（`--desc` 那一欄）。

這兩支都不用人去掛：`goal set` 掛、`goal clear` 拿掉（比對時看真的路徑，經過連結指到的也算同一支）。

## 模組

- `agentgoal.py`：`agent goal set|clear|done|remind` 與 `agent goal` 的各呼叫（agent.Agent 的 mixin）；提醒次數預設 3（`agentbase.GOAL_NUDGES`）。`goal set --check` 的檢查也在這裡跑（`goal_check`，不持 agent 的鎖，最多 20 秒）。
