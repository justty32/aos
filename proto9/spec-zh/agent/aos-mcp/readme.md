這份是 agent 的擴充 aos-mcp 的規範：一支 MCP 伺服器，把一隻 agent 的工具給外面的 CLI（例如 Claude Code）叫。

# aos-mcp：擴充 aos-mcp

← [agent](../readme.md)

aos-mcp 只當 agent 的擴充存在。它是一支 MCP 伺服器（stdio），一支只替一隻 agent 服務：列工具就問 agent 的 `tools ls -j`，叫工具就是 agent 的 `tools call`。MCP 的訊息怎麼收送照 MCP；這份只寫它替 agent 做的事。

要讓外面的 CLI 用 agent 工具的人要讀。

## 主線

`ext`、原始碼夾的 meta 見 aos規範/base/ext。`tools ls -j`、`AOS_AGENT_SELF` 見 aos規範/agent；`tools call`、斷線就是取消見 aos規範/agent/tools-call。下面的 X 是一隻 agent 的根基。

### 誰能帶 aos-mcp

一隻 agent 的 agent 這一級能帶 aos-mcp（`X agent ext`）；要叫工具，那隻也要帶 tools-call。

### aos-mcp 的帶上與拿掉

- 一開始帶：原始碼夾 agent 那一級的 meta（預設 `S/agent/meta.json`）的 `"ext"` 列了 `aos-mcp`。
- 跑著時 `X agent ext add aos-mcp`、`X agent ext rm aos-mcp` 當場帶上、拿掉。沒有要收的東西。

### aos-mcp 的東西在哪

沒有要存進本體的東西，不收 aos 的請求；它收的是 MCP 的訊息，由外面的 CLI 起。

### X 停與再起時的 aos-mcp

X 停著時問不到，照「列工具」「叫工具」回錯；X 再起後照樣問得到。

### 一支只替一隻 agent

`aos-mcp [X]`：X 是那隻 agent 的根基（絕對路徑）；沒給就用 env 的 `AOS_AGENT_SELF`；兩樣都沒有就不起來，返回碼非 0。所以每隻 agent 看到的是自己的工具。

### 列工具

MCP 的 `tools/list` 每次都重問 `X agent tools ls -j`，不快取；每支照 tooldef 的 `name`、`description`、`inputSchema` 給出去。問不到就回錯。

### 叫工具

MCP 的 `tools/call` 就是 `X agent tools call <名字>`，參數 JSON 走 stdin。返回碼 0 算成功，其他都算失敗（MCP 的 `isError`）；兩種的內容都是它的 stdout。

### 同時叫好幾個

同時可以叫好幾個，各跑各的，不互等。MCP 那邊取消某一次，就把那一次的連線斷掉（斷線就是取消）；被取消的那次不回。

### 清單變了要通知

工具可能加或拿掉工具，所以每次叫完重列一次，跟上次給出去的不一樣，就送 MCP 的 `notifications/tools/list_changed`。
