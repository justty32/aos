這份是 agent 的子領域 eca 的規範：一隻有畫面的 agent，把畫面裡的 CLI 當 llm 用。

# eca：eca 規範

← [agent](../readme.md)

eca（external coding agent）是一隻有畫面的 agent：畫面是一個一直開著、人可以接上去的終端機，裡面跑著 CLI（例如 Claude Code）。它的 llm 是一支 CLI 轉接，把每一次問模型交給這支 CLI 做完。eca 的領域名是 `eca`，只在 X 收請求（字以 `eca` 開頭）。

agent 規範每一條在 eca 上照舊，不換讀法；這份只加 eca 自己的。主線是 CLI 轉接與畫面（open、close、watch、peek）；支線有 as-eca、llm 的上限、用量的紀錄、每一輪一段新對話、hook 寫的事件檔。eca 自己的擴充 eca-a2a、claude 是子領域。

要把 CLI 接成 agent、要開畫面看它做事或接手的人要讀。

## 由來

會寫程式的 CLI 自己會叫工具、改檔，一次做完一整件事。eca 把這支 CLI 當 agent 的模型用，agent 的對話、信、timer、hook 照舊；人也能打開同一段對話的畫面，看它做事或自己接手。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | CLI 轉接、收圖、同一個對話、畫面開著時擋掉、不管的三樣、`AOS_AGENT_SELF` |
| 主線 | [main-screen.md](main-screen.md) | 畫面：`open`（`-a`、`--wait`）、`close`、`watch`、`peek` |
| 支線 | [as-eca.md](as-eca.md) | as-eca：哪一隻是 eca、東西在哪、被停時、eca 這一級的擴充 |
| 支線 | [timeout.md](timeout.md) | llm 的上限：CLI 轉接有自己比較長的預設 |
| 支線 | [ledger.md](ledger.md) | 用量的紀錄：`X/eca/usage.jsonl` |
| 支線 | [restart.md](restart.md) | 每一輪一段新對話 |
| 支線 | [events.md](events.md) | hook 寫的事件檔：只寫有人讀的、steps 的事件檔與上限 |
| 子領域 | [eca-a2a/](eca-a2a/readme.md) | 擴充 eca-a2a：畫面開著時，把話投進畫面裡的 CLI |
| 子領域 | [claude/](claude/readme.md) | 擴充 claude：CLI 是 Claude Code 時，哪些職責交給它自己的功能做、aos 怎麼作主 |
| 實作 | [impl.md](impl.md) | 規範不要求，標準的 eca 自己的選擇：畫面是 tmux（名字、按鍵、環境變數）、怎麼關與發現畫面不在了、peek 印的行、預設的時間上限、從 Claude Code 的回覆讀什麼、`--fresh` 旗標、`eca-usage`（還沒有規範） |

會跑的：沒有。實作在夾外，是 `proto9/experiments/agent-1207` 的 eca（eca-llm 等）。
