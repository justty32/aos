這份是 wca 規範的支線「轉接的返回碼」：webchat 轉接回的非 0 分成 1、2、5、6，不用 3。

# wca：轉接的返回碼

← [wca](readme.md)

llm 的「返回碼」見 aos規範/llm；`llm_failed` 見 aos規範/agent；send 的返回碼見 webchat 介面（`proto9/iface/webchat`）。webchat 轉接、「對不上就換一段」見主線；「強制壓」「強制截斷前面的」見支線 [long.md](long.md)。下面的 W 是 wca 用的 webchat proc 的根基。

## 轉接的返回碼

轉接照 aos規範/llm 的「返回碼」：0 表示回了；非 0 表示這次沒問成，原因在 stdout（英文）。非 0 再分，agent 的 `llm_failed` 事件帶得到這個數：

- 1：晚點再試可能會好。webchat 的返回碼 1（沒送進去），與 3（送進去了沒拿到回答；下一次照主線「對不上就換一段」換一段）；對 W 發請求連不上、沒收尾也算。
- 2：叫法不對：轉接的 argv、stdin 不對；webchat 的返回碼 2，例如模型的名字頁面上選不到。
- 5：再試也沒用，要人來：webchat 的返回碼 5；「強制截斷前面的」放不下。
- 6：要送的超過上限、或那一段放不下了，要先壓：「強制壓」；webchat 的返回碼 6 原樣往上。

不用 3：llm 的 3 有固定的意思。webchat 的 3 在這裡變成 1。
