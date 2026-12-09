這份是 aos agent 的擴充 aos-mcp 的現在全文：一支 MCP 伺服器，把一隻 agent 的工具給外面的 CLI（例如 Claude Code）叫；照原型的做法寫，出處看 [../map/ext-aos-mcp.md](../map/ext-aos-mcp.md)。

aos agent 擴充 aos-mcp 0.1.0（需要 agent・執行中的本體 ≥ 0.2.0、擴充tools-call ≥ 0.1.0；不換主線的句子）：
    aos mcp：一支MCP伺服器（stdio），把一隻agent的工具當成MCP的工具給外面叫。MCP的訊息怎麼收送照MCP；這份只寫它替agent做的事。
    1.一支只替一隻agent服務：aos mcp [X]，X是那隻agent的根基（絕對路徑）；沒給就用env的 AOS_AGENT_SELF；兩樣都沒有就不起來，返回碼非0。
        所以每隻agent看到的是自己的工具。
    2.列工具：MCP的 tools/list 每次都重問 X agent tools ls -j（agent・執行中的本體第18條），不快取；每支照tooldef的 name、description、inputSchema 給出去。問不到就回錯。
    3.叫工具：MCP的 tools/call 就是 X agent tools call <名字>（擴充tools-call第1條），參數json走stdin。返回碼0算成功，其他都算失敗（MCP的 isError）；兩種的內容都是它的stdout。
    4.同時可以叫好幾個，各跑各的，不互等。MCP那邊取消某一次，就把那一次的連線斷掉（擴充tools-call第4條：斷線就是取消）；被取消的那次不回。
    5.清單變了要通知：工具可能加或拿掉工具，所以每次叫完重列一次，跟上次給出去的不一樣，就送MCP的 notifications/tools/list_changed。
