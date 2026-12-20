這夾列出 eca 規範夾裡有什麼。

# eca：夾裡有什麼

← [eca](readme.md)

| 組 | 名稱 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | CLI adapter、圖片、同一個對話、螢幕開著時被擋、加入跑著的一輪、三樣不碰的東西、history rm、set 和 summarize 被拒、`AOS_AGENT_SELF` |
| 主線 | [main-screen.md](main-screen.md) | 螢幕：`open`（`-a`、`--wait`）、`close`、`watch`、`peek` |
| 支線 | [as-eca.md](as-eca.md) | as-eca：哪個 agent 是 eca、它的東西放哪、何時停、eca 這一級的擴充 |
| 支線 | [timeout.md](timeout.md) | llm 的時間上限：CLI adapter 自己有比較長的預設 |
| 支線 | [ledger.md](ledger.md) | 用量紀錄：`X/eca/usage.jsonl` |
| 支線 | [restart.md](restart.md) | 每一輪都是新對話 |
| 支線 | [events.md](events.md) | hook 寫的 event 檔：只寫會被讀的、steps event 檔和它的上限 |
| 支線 | [guard.md](guard.md) | guard：在 CLI 跑 Bash 步驟前擋下三種失誤的 hook、它的模式、CLI 每次啟動、不能掛上的時候 |
| 支線 | [eca-usage.md](eca-usage.md) | 指令 `eca-usage`：在閒置的螢幕裡，從 `/usage` 讀 Claude 帳號已用的額度；輸出和返回碼 |
| 子領域 | [eca-a2a/](eca-a2a/readme.md) | eca-a2a 擴充：螢幕開著時，把訊息放進螢幕裡的 CLI |
| 子領域 | [claude/](claude/readme.md) | claude 擴充：CLI 是 Claude Code 時，它自己的功能接手哪些事，aos 又怎麼繼續管 |
| 子領域 | [kernel/](kernel/readme.md) | eca kernel：每台電腦一個，管同時跑幾個 coding CLI 和它們的 cpu、記憶體；啟動 CLI 前要先拿一個位子 |
| 實作 | [impl/](impl/readme.md) | 規範不要求，標準 eca 的選擇：螢幕是一個 tmux session（名稱、按鍵、env）、關掉它和發現它不見了、peek 的行數、訊息怎麼加入跑著的一輪（`X/eca/interject/`）、每個 CLI 前面的 `aos-eca-run` 和交給它的螢幕位子、預設的時間上限、從 Claude Code 的回覆讀什麼、`--fresh` 旗標、`eca-usage` 怎麼讀螢幕、guard 怎麼掛上 |

可跑的檔：沒有。實作在這夾外面：`proto9/lib/agent/eca` 裡的 eca（eca-llm 和其他）。
