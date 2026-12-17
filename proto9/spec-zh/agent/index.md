這份是 agent 規範夾裡有什麼。

# agent：夾裡有什麼

← [agent](readme.md)

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main/main.md](main/main.md) | 對話（`say`、`ask`、`listen`、`chat`）與成敗（返回碼、返回碼 3） |
| 主線 | [main/ctl.md](main/ctl.md) | `agent ctl`（pause、resume、cancel、retry）、`status`、`history`、`system` |
| 主線 | [main/llm.md](main/llm.md) | `llm`（設、呼叫、沒問成、不自動重試）、`tools`、cwd 與 `AOS_AGENT_SELF` |
| 主線 | [main/restart.md](main/restart.md) | 停了再起（接著本體裡的東西、被切斷、起別的 proc）、被停時還在等的 |
| 細項 | [main/detail.md](main/detail.md) | 主線幾條的邊角：話跟旗標怎麼分、英文說明的例子、返回碼 3 的清單、`history ls` |
| 支線 | [hook.md](hook.md) | hook 與事件：內建事件、`before_`、被擋下時、`emit`、`started` |
| 支線 | [hook-tool.md](hook-tool.md) | hook 與事件切出來的：`before_tool` 改參數、會跑指令的工具、`before_tool` 與 `tool` 的事件 JSON；細項在檔尾 |
| 支線 | [park.md](park.md) | 擱著與重跑：`"round"`、llm 回 3 時擱著、擱著的輪 |
| 支線 | [from.md](from.md) | 發話者 `--from` |
| 支線 | [tokens.md](tokens.md) | 用量：usage、`agent tokens`、`llm` 事件；細項在檔尾 |
| 支線 | [timeout.md](timeout.md) | llm 的上限：問模型一次最多多久、逾時殺掉、再送時的提醒；細項在檔尾 |
| 支線 | [ext.md](ext.md) | 接上 ext：兩級 `ext`，哪些拿得掉 |
| 支線 | [source.md](source.md) | 原始碼：起成一隻、唯讀查預設、`S/agent/` 的擺法、一次性的 `agent ask`；細項在檔尾 |
| 子領域 | [image/](image/readme.md) | 擴充 image：帶了才收圖，`--image`、`"media"`、存與清、llm 不收圖、模型回的圖 |
| 子領域 | [goal/](goal/readme.md) | 擴充 goal：給它一個目標，它停下來時就提醒它 |
| 子領域 | [compact/](compact/readme.md) | 擴充 compact：對話太長時把前面一大段換成一則摘要 |
| 子領域 | [tools-call/](tools-call/readme.md) | 擴充 tools-call：外面的人經 agent 叫它的一支工具 |
| 子領域 | [llm-self/](llm-self/readme.md) | 擴充 llm-self：叫 llm 時 env 也給 `AOS_AGENT_SELF` 與 `AOS_KERNEL` |
| 子領域 | [aos-mcp/](aos-mcp/readme.md) | 擴充 aos-mcp：一支 MCP 伺服器，把 agent 的工具給外面的 CLI 叫 |
| 子領域 | [timer/](timer/readme.md) | timer：時間到了替 agent 跑一支程式 |
| 子領域 | [mail/](mail/readme.md) | mail：把一封信放進另一隻 agent 的信箱 |
| 子領域 | [eca/](eca/readme.md) | eca：一隻有畫面的 agent，把畫面裡的 CLI 當 llm 用 |
| 子領域 | [wca/](wca/readme.md) | wca：一隻腦在網頁聊天頁面上的 agent，把 webchat proc 上的一段對話當 llm 用 |
| 子領域 | [attention/](attention/readme.md) | attention：在使用者前面排一條隊，agent 要使用者看的、要回的都進這條隊；由使用者坐在後面的那個節點帶 |
| 實作 | [impl.md](impl.md) | 規範不要求：標準的 agent 預設的時間上限（問模型一次、`ask`）、status 第一行之後、叫工具（上限、stderr、認得的 schema 關鍵字）、為被切斷而存、丟掉繼承來的環境變數 |

會跑的：沒有。實作在夾外，是 `proto9/lib/agent` 的 agent。
