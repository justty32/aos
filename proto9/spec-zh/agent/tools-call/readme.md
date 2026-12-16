這份是 agent 的擴充 tools-call 的規範：外面的人經 agent 叫它的一支工具。

# tools-call：擴充 tools-call

← [agent](../readme.md)

tools-call 只當 agent 的擴充存在。`X agent tools call <名字>` 跟模型叫工具走同一條路：驗參數、`before_tool`、執行、`tool` 事件。它跟 agent 自己的一輪各跑各的，不進 history。返回碼另加一個 4：工具跑了但失敗。

要從外面叫 agent 工具的人（例如 aos-mcp），與做 agent 的人要讀。

## 由來

agent 的工具平常只有模型叫得到。外面的程式要用同一支工具、同一套檢查與 hook，就經 agent 叫，不另外再登記一次。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 當擴充（誰能帶、帶上與拿掉、東西在哪、停與再起）、`tools call`、返回碼、跟一輪各跑各的、取消、誰能叫、事件與 id |

會跑的：沒有。
