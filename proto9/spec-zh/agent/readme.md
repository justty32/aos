這份是 aos agent 規範：一隻跑著的 agent 怎麼對話、控制、問模型、用工具、掛 hook，停了怎麼再起；原始碼怎麼擺；底下的擴充與子領域。

# agent：agent 規範

← [spec](../readme.md)

agent 的領域名是 `agent`。一隻跑著的 agent 是一個 proc，收 `X agent …` 的請求：`say`、`ask`、`listen`、`chat` 交話與拿回答，`ctl`、`status` 控制與看狀態，`history`、`system` 看與改對話，`llm`、`tools` 設模型與工具。被 kernel 再起時接著本體裡的東西。

支線有 hook 與事件、擱著、發話者、用量、llm 的上限、ext、原始碼。agent 本身是純文字的：收圖是擴充 image，帶了才收。agent 自己的擴充與 timer、mail 是子領域，各是一份規範；eca（讓 CLI 畫面當 llm）、wca（讓網頁對話當 llm）、attention（在使用者前面排的一條隊）也是。

做 agent 的人，與要跟 agent 說話、改它設定的人要讀。

## 由來

模型本身只會一問一答。agent 把模型、對話紀錄、工具、hook 收在一個跑著的 proc 裡，讓人與別的程式用同一組請求跟它說話、控制它，停了再起也接得上。

夾裡有什麼見 [index.md](index.md)。
