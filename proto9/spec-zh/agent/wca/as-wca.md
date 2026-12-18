這份是 wca 規範的支線「as-wca」：agent 的 X 這一級怎樣算帶了 wca、wca 的東西在哪、被停時怎樣、帶哪些擴充與靠哪些擴充。

# wca：as-wca

← [wca](readme.md)

`ext`、清單、「原始碼夾裡怎麼寫」「當場拿掉：rm」「清單是登記」見 aos規範/base/ext；被停、「被停時還在等的」「停時沒答完的話」「X 這一級能帶上、拿掉的」見 aos規範/agent；compact 見 aos規範/agent/compact；llm-self 見 aos規範/agent/llm-self；goal、`goal_done` 見 aos規範/agent/goal；「預設的通知 hook 放哪」見 aos規範/agent/mail；webchat 的取消、`ls`、`rm`、`send --new` 見 aos規範/webchat。webchat 轉接、「轉接靠 AOS_AGENT_SELF」「一隻 wca 對著一段對話」「對不上就換一段」「舊的不留」「工具」「工具的說明什麼時候貼」「頁面回的字怎麼讀」見主線；「強制壓」「強制截斷前面的」見支線 [long.md](long.md)。下面的 X 是那隻 agent 的根基，S 是它的原始碼，W 是它用的 webchat proc 的根基。

## 哪一隻是 wca

一隻 agent 的 X 這一級帶 wca。算不算 wca 由它自己宣告：清單寫了 wca 就算，沒寫就不算。不檢查 llm 是不是 webchat 轉接、有沒有帶擴充 llm-self；沒有的話 wca 的功能可能用不了，風險自己承擔（見 aos規範/agent 的「X 這一級能帶上、拿掉的」）。

- 要它起來就是 wca，就把 wca 寫進原始碼夾的最上層清單（見 aos規範/base/ext 的「原始碼夾裡怎麼寫」），跟 agent 同一套。
- 跑著時也可以 `X ext add wca`、`X ext rm wca`。
- 跑著時換掉 llm 或拿掉 llm-self：還是 wca，`X/wca/` 留著，功能可能失效。
- 對沒宣告 wca 的 agent 叫 `X wca …`，返回碼非 0；llm 是 webchat 轉接也一樣。

## wca 的東西在哪

- 收請求：只在 X，字以 `wca` 開頭：`X wca session`、`X wca new`、`X wca ext`。
- `X/wca/`：它對著 W 上哪一段對話的記錄，見主線「一隻 wca 對著一段對話」。
- `X/wca` 是 X 的 wca 面向夾，`X/wca/.exec`、`X/wca/.sock` 都沒有：wca 用字對 X 叫（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。

## wca 被停

wca 被停（見 aos規範/agent 的「被停時還在等的」那幾種）時，正在問模型的那一次不等頁面答完：轉接被收掉，W 替它按頁面上的停止（webchat 的取消）。

- 那一輪照 aos規範/agent 的「停時沒答完的話」留著，再起後跟下一句一起送；那時照主線「對不上就換一段」換一段（頁面那一段多了半截）。
- 頁面上那一段不因為 wca 被停而刪；換了一段之後才照主線「舊的不留」刪。
- wca 被拿掉、不會再起了：它現用的那一段留在 W 上（`W webchat ls` 看得到是誰開的），要刪由人 `rm`。之後用同一個根基再起一隻，它第一次問模型開新的一段、答到之後，W 照 `send --new` 把那一段刪掉。

## 帶哪些 wca 的擴充

wca 那一級照 aos規範/base/ext 接上 ext：`X wca ext ls`、`X wca ext add <名字>`、`X wca ext rm <名字>`。wca 自己還沒有擴充：`ls` 不印東西；`add`、`rm` 什麼名字都不認得。

- 一開始帶哪些，寫在 wca 那一級自己的 meta：預設 `S/wca/meta.json`（見 aos規範/base/ext 的「原始碼夾裡怎麼寫」）。agent 的擴充寫在 agent 那一級的。
- wca 要靠 agent 的兩個擴充：llm-self（見主線「轉接靠 AOS_AGENT_SELF」與「哪一隻是 wca」）、compact（見「強制壓」）。沒帶 compact 的照「強制壓」不壓直接重跑、照「強制截斷前面的」截，起來時警告一行。
- 跑著時 llm-self 被拿掉（見 aos規範/base/ext 的「當場拿掉：rm」），還是 wca，轉接可能失效（見「哪一隻是 wca」）；compact 被拿掉，照沒帶的走。
- 擴充 goal 在 wca 上照舊，不必另外處理：`goal set`、`goal clear` 改的是工具清單，不換段（見主線「工具的說明什麼時候貼」）；提醒的那一句是一則新的話，照主線「一隻 wca 對著一段對話」只送新的；模型說做完了要叫 `goal_done`，走主線「頁面回的字怎麼讀」約定的格式。
- 信也照舊：原始碼夾掛了 `new_mail` 的通知 hook（見 aos規範/agent/mail 的「預設的通知 hook 放哪」）的，信進來就是對它 say 一句、帶 from，照主線「一隻 wca 對著一段對話」送進同一段；它要寄信，就帶上寄信的工具，走主線「工具」。
