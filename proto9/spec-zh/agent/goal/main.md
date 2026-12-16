這份是擴充 goal 的主線：當擴充的四件事，與 `goal`、`set`、`done`、`clear`、`remind`、提醒怎麼數、三個事件。

# goal：主線

← [goal](readme.md)

`ext`、原始碼夾的 meta 見 aos規範/base/ext。say、話跟旗標怎麼分、`done` 事件、hook、tools、emit、`AOS_AGENT_SELF`、「接著本體裡的東西」見 aos規範/agent。下面的 X 是一隻 agent 的根基。

## 當擴充

### 誰能帶 goal

一隻 agent 的 agent 這一級能帶 goal（`X agent ext`），沒有別的前提。別的領域、別級不帶它。

### goal 的帶上與拿掉

- 一開始帶：原始碼夾 agent 那一級的 meta（預設 `S/agent/meta.json`）的 `"ext"` 列了 `goal`。
- 跑著時 `X agent ext add goal` 當場帶上；帶上時沒有目標。
- `X agent ext rm goal` 當場拿掉：有目標就先照「goal clear」刪掉目標、拿掉它掛的 hook 與工具，再拿掉。再 add 回來沒有目標。

### goal 的東西在哪

- 收請求：`X agent goal …`，是對 agent 的請求。
- 目標與計數記在 agent 的本體 `X/agent/` 底下，怎麼存是實作；拿掉 goal 時跟著目標一起刪。
- 它掛的 hook 與工具，`X agent hook ls`、`X agent tools ls` 看得到。

### X 停與再起時的 goal

goal 算 aos規範/agent 的「接著本體裡的東西」：停了再起，目標、狀態、計數照接著。

## goal 指令

### goal

`X agent goal`：印出目前的 goal（狀態、內容、連續提醒了幾次、總共提醒了幾次）；沒有就不印。

### goal set

`goal set [-n|--nudges N] [-m|--max M]`：設一個新的，內容走 stdin，也可以直接寫在 argv 後面（跟旗標怎麼分照 agent 的 say，內容就是那條說的話）。提醒次數從 0 算。

- N：連續沒進展幾次就暫停，預設 3。
- M：從 set 起總共最多提醒幾次，到了就暫停；沒設就沒有上限。

同時掛上一支 notify hook 與一支工具：

- `done` 事件 → 呼叫 `X agent goal remind`，並把事件的 `"tools"` 交給它（催）。
- 工具 `goal_done` → 呼叫 `X agent goal done`，讓它自己說做完了。工具靠 env 的 `AOS_AGENT_SELF` 找回那隻 agent。

### goal done 與 goal clear

- `goal done`：標成完成，不再提醒。
- `goal clear`：刪掉，並拿掉那個 hook 與工具。hook 或工具在 clear 前已被別人拿掉，自己處理。

### goal remind

`goal remind [--tools K]`：給 hook 叫的，人也能叫（不帶 `--tools` 就當 0）。

- K > 0（這一輪用過工具）就算有進展，連續次數歸 0，但照樣催。
- 沒有排隊的話、goal 還在進行：對它 say 一句 `goal：內容（第N次提醒）`。
- 連續提醒 N 次都沒有進展，或總共提醒滿 M 次：暫停 goal，再說一句說暫停了。`goal set` 重新開始。

### 提醒怎麼數

催的那句 `goal：內容（第N次提醒）` 的 N 是從 `goal set` 起總共的第幾次提醒，不是連續的第幾次。用過工具、連續次數歸 0 照催的，N 照樣往上加。

跟 `goal set -m M` 的「總共提醒滿 M 次」數的是同一個數；說暫停了的那一句不是提醒，不算進去。

### goal 的三個事件

goal 用 emit 發三個事件：

- `goal_set`：設了新的。
- `goal_done`：標成完成。
- `goal_paused`：沒進展暫停。

內容是目前 goal 的 JSON：`"agent"`、狀態、內容、連續提醒了幾次、總共提醒了幾次。名字不保留，別人也能 emit。
