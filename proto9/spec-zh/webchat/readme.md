這份是 aos webchat 介面：把一個網頁聊天頁面包成一隻可以叫的 proc，送一句等頁面答完、列出與刪掉對話、看排隊與上限。

# webchat：webchat 介面

← [spec-zh](../readme.md)

webchat proc 包著一個網頁聊天頁面：在瀏覽器裡登入好、人平常用手打字的那種。叫的人用 `send` 送一句，頁面答完了，回答從 stdout 拿。這一句接在這個名字現用的那一段對話、指定的那一段，或新開的一段。送話在 webchat proc 排隊。對話的前文留在頁面那邊。webchat proc 替程式開的對話，由它自己刪。

做 webchat proc 的人，與要叫它的人要讀。

## 由來

聊天頁面同時答不了幾句，對話留在它自己那邊，每個站又不一樣。這份把叫的人與 webchat proc 之間的話定成一套：接哪一個站由 webchat proc 自己轉換，送話由它排隊，它開的對話由它收，叫的程式每次只說要不要留。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 定位（webchat proc 是什麼、W 是一隻 proc、在哪收請求、什麼留在頁面那邊、誰收、log、成敗）與對話（id、`ls`、`rm`、`forget`） |
| 主線 | [main-send.md](main-send.md) | `send`：話、接哪一段、新開的一段怎麼收、`--keep`、`--model` 與 `--effort`、回答、`-t`、太長、放不下；返回碼與取消 |
| 主線 | [main-queue.md](main-queue.md) | 收 send（排隊、`queue`、`--from`、報了名字的人開的對話的上限、W 起來之後收的 send 的上限、停）與上限與狀態（`limit`、累計字數、`webchat status`） |
| 主線 | [main-stage.md](main-stage.md) | 去留：四個字、W 自己刪的、誰收、W 停了再起 |
| 細項 | [main-detail.md](main-detail.md) | 主線幾條的邊角：話寫在 argv、各個返回碼的原因、stdout 的例子、舊的 status 檔 |
| 支線 | [optional.md](optional.md) | 每隻 webchat proc 都有的與可有可無的；`features`、`models`、`reload-page`、自己加的子指令 |
| 支線 | [hook.md](hook.md) | hook：`before_send`、被擋下的返回碼 5、hook 叫不起來時 |

會跑的：沒有。實作在夾外：`proto9/experiments/agent-1207` 的 webchat proc（`webchat`）。
