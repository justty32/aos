這份是擴充 claude 的支線「hook」：CLI 自己的工具用 Claude Code 的 hook 擋、由原始碼帶，沒有人能批准的那一步，與 CLI 的三件事轉成 aos 事件；細項在檔尾。

# claude：hook

← [claude](readme.md)

hook、事件、emit、「emit 發的只通知」「emit 的名字不保留」、`before_tool`、`tool`、`done`、`AOS_AGENT_SELF` 見 aos規範/agent；log 見 aos規範/proc。CLI 轉接、畫面、「不管的三樣」「steps 的事件檔」見 aos規範/agent/eca。起 CLI、畫面外那一輪、「不動使用者自己的設定」見主線。下面的 X 是一隻帶了 claude 的 eca 的根基，S 是它的原始碼。

CLI 的 hook：Claude Code 在它自己的事件上（叫工具前後、一輪答完、對話開始、壓完…）跑的程式。agent 的 hook 是掛在 agent 的事件上的，兩種各管各的。

## eca 自己掛的照舊

eca 與它的擴充掛在 CLI 上的 hook（eca-a2a 的、steps 的）照舊，帶不帶 claude 都一樣。

## CLI 自己的工具用 CLI 的 hook 擋

CLI 自己的工具（例如 Bash、Write）不經 agent，agent 的 `before_tool`、`tool` 看不到；帶了 claude 也一樣。要擋、要看、要改它的參數，用 CLI 的 hook，由原始碼帶。

`S/eca/claude/hooks.json`：內容是 Claude Code 設定檔裡 `"hooks"` 那一塊的樣子。轉接每次起 CLI 時，把它跟 eca 自己掛的併在一起交給 CLI。

- 這些 hook 跑的時候 env 有 `AOS_AGENT_SELF`，找得回這隻 agent。
- 檔在、可是讀不成（不是 JSON、不是物件）：不起 CLI。畫面外那一輪算沒問成，open 返回碼非 0；stdout 用英文說明哪個檔、為什麼。要擋的東西掛不上，就不讓它跑。
- 沒有這個檔就是沒有，不算錯。
- 使用者自己的、專案的 hook 照樣跑，這份不管。

## 沒有人能批准的那一步

畫面外那一輪沒有人在。CLI 要人批准才做的那一步沒人答，CLI 自己當成不准。

哪些不用問，由 llm 那一行的旗標與使用者自己的設定定，這份不管。轉接只替 agent 的工具（經 aos-mcp 的）先放行。

## CLI 的三件事轉成 aos 事件

帶了 claude，轉接掛的 hook 把 CLI 的三件事用 emit 發成 agent 的事件：

| 事件 | 什麼時候 | 事件 JSON 多帶 |
|---|---|---|
| `eca_session` | CLI 開始一段對話：剛起來、接回一段、清掉重來、壓完 | `"session"`：那一段的識別；`"source"`：`startup`、`resume`、`clear`、`compact` 之一 |
| `eca_stop` | CLI 答完一輪；出錯結束的也算 | `"hook"`：它來自 CLI 的哪個 hook 事件，`Stop` 或 `StopFailure`；出錯結束時 `"error": true` |
| `eca_compacted` | CLI 壓完一次對話 | `"trigger"`：`manual` 或 `auto` |

- 都只通知（見 aos規範/agent 的「emit 發的只通知」），名字不保留。
- 人在畫面上自己打的那幾輪也發：這是 CLI 的事，不是 agent 的一輪。agent 的 `done` 照舊只管 agent 自己的輪。
- 發不出去（例如 agent 停了）就算了：不重試，不影響 CLI。
- 太密的不轉（每叫一次工具）。要看每一步，看 aos規範/agent/eca 的「steps 的事件檔」。

## 細項

### CLI 自己的工具用 CLI 的 hook 擋

- 交的做法：寫進轉接交的設定的 `"hooks"`。
- 擋與改參數怎麼回，照 Claude Code 的 hook：叫工具之前那個事件是 `PreToolUse`。
- `claude -p` 結束時不等還在跑的 hook：畫面外那一輪結束時，慢的 hook 可能被收掉。

### CLI 的三件事轉成 aos 事件

對到 Claude Code 的 hook 事件：`eca_session` 是 `SessionStart`；`eca_stop` 是 `Stop` 與 `StopFailure`；`eca_compacted` 是 `PostCompact`。
