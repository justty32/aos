這份是 eca 規範夾裡有什麼。

# eca：夾裡有什麼

← [eca](readme.md)

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | CLI 轉接、收圖、同一個對話、畫面開著時擋掉、中途接進正在跑的一輪、不管的三樣、history rm、set、summarize 拒絕、`AOS_AGENT_SELF` |
| 主線 | [main-screen.md](main-screen.md) | 畫面：`open`（`-a`、`--wait`）、`close`、`watch`、`peek` |
| 支線 | [as-eca.md](as-eca.md) | as-eca：哪一隻是 eca、東西在哪、宣告一次呼叫的成本、被停時、eca 這一級的擴充 |
| 支線 | [timeout.md](timeout.md) | llm 的上限：CLI 轉接有自己比較長的預設 |
| 支線 | [ledger.md](ledger.md) | 用量的紀錄：`X/eca/usage.jsonl` |
| 支線 | [restart.md](restart.md) | 每一輪一段新對話 |
| 支線 | [events.md](events.md) | hook 寫的事件檔：只寫有人讀的、steps 的事件檔與上限 |
| 支線 | [guard.md](guard.md) | 護欄：CLI 的 Bash 步驟跑之前擋三種失手的 hook、它的 mode、CLI 的每一次起動、掛不上時 |
| 支線 | [eca-usage.md](eca-usage.md) | 指令 `eca-usage`：在閒著的畫面打 `/usage`，讀 Claude 帳號的已用額度；印什麼、返回碼 |
| 子領域 | [eca-a2a/](eca-a2a/readme.md) | 擴充 eca-a2a：畫面開著時，把話投進畫面裡的 CLI |
| 子領域 | [claude/](claude/readme.md) | 擴充 claude：CLI 是 Claude Code 時，哪些職責交給它自己的功能做、aos 怎麼作主 |
| 子領域 | [kernel/](kernel/readme.md) | eca kernel：一台電腦一隻，管同時跑幾個寫程式的 CLI 並量 cpu 與記憶體；起 CLI 前先 take 一個名額 |
| 實作 | [impl/](impl/readme.md) | 規範不要求，標準的 eca 自己的選擇：畫面是 tmux（名字、按鍵、環境變數）、怎麼關與發現畫面不在了、peek 印的行、話怎麼中途接進正在跑的一輪（`X/eca/interject/`）、每個 CLI 前面套 `aos-eca-run` 與畫面的名額怎麼交給它、預設的時間上限、從 Claude Code 的回覆讀什麼、`--fresh` 旗標、`eca-usage` 怎麼讀畫面、護欄怎麼掛 |

會跑的：沒有。實作在夾外，是 `proto9/lib/agent/eca` 的 eca（eca-llm 等）。
