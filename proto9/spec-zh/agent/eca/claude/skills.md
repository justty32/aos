這份是擴充 claude 的支線「skill」：agent 的工具照舊經 aos-mcp，skill 由原始碼帶、只給這隻 agent 的 CLI，什麼做成工具、什麼做成 skill，與怎麼叫；細項在檔尾。

# claude：skill

← [claude](readme.md)

tools、「叫工具」、`before_tool`、`tool`、system 見 aos規範/agent；`tools call` 見 aos規範/agent/tools-call；aos-mcp 見 aos規範/agent/aos-mcp。CLI 轉接、「不管的三樣」見 aos規範/agent/eca；「斜線開頭的句子不投」見 aos規範/agent/eca/eca-a2a。起 CLI、「不動使用者自己的設定」「做不到時要說」見主線。下面的 X 是一隻帶了 claude 的 eca 的根基，S 是它的原始碼。

skill：Claude Code 的一份做法說明，一個夾，入口是 `SKILL.md`。平常只有它的一句描述在對話裡，用到才讀全文。

## 工具照舊經 aos-mcp

agent 的工具（`X agent tools`）照 aos規範/agent/eca 的「CLI 轉接」經 aos-mcp 給 CLI 叫：驗參數、`before_tool`、`tool` 事件都照舊。CLI 看到的工具名字是實作。

## skill 由原始碼帶

`S/eca/claude/skills/<名字>/`：一個 skill 一個夾，格式照 Claude Code 的 skill。轉接每次起 CLI 時把這幾個交給它。

- 只給這隻 agent 的 CLI：不裝進使用者的設定夾，別的 agent 的 CLI 看不到。
- 改了、加了、拿掉 `S/eca/claude/skills/` 底下的：下一次起 CLI 起算。開著的畫面跟不跟得上是實作。
- 使用者自己的、專案的 skill 照樣在，這份不管。名字撞了誰贏，照 Claude Code 的規則。
- 沒有這個夾就是沒有，不算錯。交不進去時照主線「做不到時要說」。

## 做成工具還是 skill

- 要驗參數、要讓 `before_tool` 擋得下、要留 `tool` 事件、別種 llm 也要用的：做成 agent 的工具。
- 只是「這件事怎麼做」的說明（步驟、範本、該讀哪些檔）：做成 skill。它不像 system 每一輪都佔著對話。
- skill 裡叫 CLI 去跑的指令，是 CLI 自己的工具在跑：不經 agent（見 aos規範/agent/eca 的「不管的三樣」）。skill 要動 aos 的東西，就寫明叫 agent 的哪一支工具。

## 叫 skill

- 模型自己看描述決定要不要用。
- `X agent say /<名字>`：這句話原樣交給 CLI，CLI 當成叫那個 skill。
- 畫面開著、要經 eca-a2a 投進畫面的：斜線開頭的句子不投（見 aos規範/agent/eca/eca-a2a 的「斜線開頭的句子不投」）。要叫，人在畫面上自己打。

## skill 不是 agent 的工具

`X agent tools ls` 不列 skill，`X agent tools call` 叫不到。

換成別種 CLI 時 `S/eca/claude/skills/` 不會被讀。少不了的規矩寫進 system 或工具的說明，不只寫在 skill 裡。

## 細項

### skill 由原始碼帶

怎麼交是實作。例：轉接在 `X/eca/claude/` 底下編一個只給這一次用的 plugin 夾，用 `--plugin-dir` 交；這樣交的 skill，名字前面會帶 plugin 的名字。
