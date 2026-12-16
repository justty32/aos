這份是 wca 規範的支線「不管的與沒有的」：人在頁面上自己動的、站上自己的工具、平台自己動的不管；用量、畫面、撈回答、aos-mcp 沒有。

# wca：不管的與沒有的

← [wca](readme.md)

status、history、事件、`before_tool`、`tool`、「tokens」見 aos規範/agent；「不做自動壓」見 aos規範/agent/compact；aos-mcp 見 aos規範/agent/aos-mcp；open、close、watch、peek 見 aos規範/agent/eca；`send --session` 見 webchat 介面（`proto9/iface/webchat`）。`wca new`、「對不上就換一段」「工具」見主線；「強制壓」見支線 [long.md](long.md)。下面的 W 是 wca 用的 webchat proc 的根基。

## wca 不管的

下面三樣不管：

- 人在那一段對話裡自己打的、按重新生成、編輯前面的句子：不算一輪，status、history、事件都不反映，wca 也不去查。要重來，用 `X wca new`。別人用 `send --session` 往這一段送的話也一樣：wca 不知道，不去查。
- 站上自己的工具（聯網、深度研究、畫布、記憶…）：不經 agent，不驗參數，不發 `before_tool`、`tool`。
- 平台自己動了那一段（截短、自己做摘要）：history 不跟著改。整段不見了的照主線「對不上就換一段」換一段。

## wca 沒有的

- 用量：頁面不給 token 數，轉接的回覆不帶 usage；`X agent tokens` 照 aos規範/agent 的「tokens」印不知道。所以看用量的自動壓（見 aos規範/agent/compact 的「不做自動壓」）不會觸發；什麼時候壓，看 W 算的字數（見「強制壓」）。
- 畫面：沒有 eca 的 open、close、watch、peek。要看，自己在瀏覽器打開那一段。
- 把送進去了卻沒拿到的回答撈回來：不撈，照主線「對不上就換一段」換一段。
- 擴充 aos-mcp：wca 用不到（見主線「工具」）。
