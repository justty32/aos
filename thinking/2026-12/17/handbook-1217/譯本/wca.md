審閱用譯本，譯自 proto9/install/handbook/wca.md（未 commit 的工作樹，12-17），不是正本、不裝。

Wca：模型是網頁聊天上的一段對話的 agent，透過 webchat W 連過去。agent 那頁的東西它都能用；這一頁講網頁那一側。X 是這隻 wca 的根。

# what

## wca

一隻 agent，它的 llm 把每次呼叫當成一則訊息送到它在 W 上自己的那段對話，然後等網頁回答。它的對話、信、timer、hook、工具都留在 aos 這邊。
Spec: `iface/agent/wca/readme.md`

## conversation

一隻 wca 在網頁上只用一段對話，只送新的部分。對不上時，就開一段新的，把全部貼過去。
Spec: `iface/agent/wca/main-session.md#/One wca, one conversation`
Spec: `iface/agent/wca/main-session.md#/Switch when it does not match`

## tools

網頁叫不了 aos 的工具。轉接程式把工具的說明貼過去，再從網頁的字裡讀回呼叫。
Spec: `iface/agent/wca/main.md#/Tools`

## too long

字塞不下時，wca 壓縮一次、這一輪再跑一次；還是塞不下，就把最舊的訊息砍掉。
Spec: `iface/agent/wca/long.md#/Forced compacting`

## does not have

沒有 token 數、沒有畫面、沒有圖、沒有 aos-mcp。要看對話，用瀏覽器打開那個網頁。
Spec: `iface/agent/wca/scope.md#/What wca does not have`
Spec，沒有圖：`iface/agent/wca/main.md#/webchat adapter`

## left alone

人在網頁上打的字、網站自己的工具、網站自己縮短對話，agent 都看不到。
Spec: `iface/agent/wca/scope.md#/What wca leaves alone`

# req

## session

- See which W and conversation X talks in:（看 X 在哪個 W、哪段對話裡說話）
  `aos req X wca session`
- Get it as JSON:（用 JSON 拿）
  `aos req X wca session -j`

Mind: 第一次模型呼叫之前它什麼都不印。
Spec: `iface/agent/wca/main-session.md#/wca session`

## new

- Start a new conversation from the next model call:（下一次模型呼叫起開一段新對話）
  `aos req X wca new`

Spec: `iface/agent/wca/main-session.md#/wca new`

## ext add wca

- Make a running agent a wca:（讓一隻跑著的 agent 變成 wca）
  `aos req X ext add wca`
- Have it talk through webchat W, a full path:（讓它透過 webchat W 說話，W 寫完整路徑）
  `aos req X agent llm set "$AOS_HOME/bin/webchat-llm" W`
- Pick the model the page shows:（選網頁上顯示的模型）
  `aos req X agent llm set "$AOS_HOME/bin/webchat-llm" W --model <name>`

Mind: 它還要帶 llm-self 擴充，才找得到自己的對話。`iface/agent/wca/main.md#/The adapter uses AOS_AGENT_SELF`
Spec: `iface/agent/wca/as-wca.md#/Which agent is a wca`
Spec: `iface/agent/wca/main.md#/webchat adapter`

# works

## round

一輪怎麼經過網頁，照發生的順序：

1. agent 叫它的 llm，也就是 webchat 轉接程式，由它自己送給 W。`iface/agent/wca/main.md#/webchat adapter`
2. 轉接程式檢查之前送過的還跟歷史和系統提示對得上。`iface/agent/wca/main-session.md#/Switch when it does not match`
3. 對得上就只送新訊息；對不上就開一段新對話，全部貼過去。`iface/agent/wca/main-session.md#/Paste everything`
4. 轉接程式送的時候寫上這隻 wca 的名字，所以只有它會接著用那段對話。`iface/agent/wca/main.md#/Give a name when sending to W`
5. 從網頁的字裡讀工具呼叫；其他的就是回答。`iface/agent/wca/main.md#/How the page's text is read`
6. 換過對話後，W 刪掉舊的那段。`iface/agent/wca/main-session.md#/Old conversations are not kept`

我們自己的做法，不是規範的：`iface/agent/wca/impl.md`

## too long

字塞不下時會怎樣：

1. 轉接程式什麼都不送、退 6，這一輪停下。`iface/agent/wca/long.md#/Forced compacting`
2. wca 帶 compact 的話就壓縮，然後在新對話裡重試這一輪。`iface/agent/wca/long.md#/Forced compacting`
3. 還是塞不下，就把最舊的訊息從要送的東西裡砍掉。`iface/agent/wca/long.md#/Forced cutting from the front`
4. 兩種都會在 log 留一行、在 status 留一句警告。`iface/agent/wca/long.md#/Tell people about compacting and cutting`
