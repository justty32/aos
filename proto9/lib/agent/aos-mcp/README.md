把一隻跑著的 agent 的工具當成 MCP server 給外面的 CLI 用。

# lib/agent/aos-mcp

← [lib](../../README.md)｜規範：[spec/agent/aos-mcp](../../../spec/agent/aos-mcp/readme.md)

## 入口

- `aos-mcp [X]`：stdio 上的 MCP server（一行一個 JSON-RPC）。X 是那隻 agent 的根（絕對路徑），沒給用 `$AOS_AGENT_SELF`。`tools/list` 每次都重問 `X agent tools ls -j`；`tools/call` 走 `X agent tools call <名>`（參數從 stdin 給），0 是結果、4 是跑了但失敗（isError）、其他是沒跑成（isError，帶 agent 的英文理由）；每個呼叫一條執行緒，`notifications/cancelled` 關掉那個呼叫的連線。裝好在 `bin/aos-mcp`；eca 起 CLI 時寫進給它的 MCP 設定。

## 這夾自己的做法

- 名字不合 `[A-Za-z0-9_-]{1,64}` 的工具不列給 CLI。
- client 沒說協定版本時答 `2025-06-18`。
- 不經這個 server 改的工具清單（別處下 `X agent tools add` 等）怎麼知道：一條 daemon 執行緒每 2 秒 `stat` 一次 `X/agent/save.json`（跑著的 agent 改完就寫）；mtime、inode、大小變了才讀，裡面的 `tools`、`descs` 也變了才重問清單並送 `list_changed`。歷史一直在寫這個檔，但不會因此去問 agent。第一次 `tools/list` 之前不看；檔不在、讀不到（關起來的 agent 的箱子、別的使用者）或格式不對就不出聲，改由下一次呼叫後那次檢查。
