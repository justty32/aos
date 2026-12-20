這份是 mail 規範的主線（事件與接上 agent）：`new_mail`、預設的 `mail_notify`、誰能用信箱、log、成敗，以及怎麼把信箱接上 agent。

# mail：主線（事件與接上 agent）

← [mail](../readme.md)

請求、根基、`.sock`：見 aos規範/base/req。log、「停之前先回完手上的呼叫」：見 aos規範/proc。kernel 的 kill：見 aos規範/proc/kernel。emit、hook、`--from`、`started`、成敗、「接著本體裡的東西」、原始碼的 `S/agent/hooks/`：見 aos規範/agent。tools call：見 aos規範/agent/tools-call。timer：見 aos規範/agent/timer。信、投遞程式、`put`：見 [main.md](main.md)。編號、send、ls：見 [send.md](send.md)。以下的 X 是信箱主人的根基。

## 事件、誰能用、log

### new_mail

信箱收到新信時，用 emit 送出 `new_mail`（不是內建事件）。JSON 內容：`"agent"`、`"letters": [{"n": number, "from", "title", "re", "topic"}, ...]`（只有信裡有 `"re"` 或 `"topic"` 時，才放入對應的欄位）。

- 跑著時，每封信各送一個事件。停著或睡著時送來的信，等起來時合成一個事件送出。因為讀不了而刪掉的信不算。
- 起來時送的事件也包含 `"unread"`，欄位跟 `"letters"` 一樣：這些是停之前就已在信箱裡、還沒看過的收件（`ls --new` 會列出，不是這次才收進來的）。這樣起來時會再通知一次先前沒讀的信。
- 如果沒收進新信，但有 `"unread"`，起來時還是要送出事件，讓 `"letters"` 留空。如果兩種都沒有，就不送事件。沒有 `"unread"` 的事件照舊。

### mail_notify

隨附的原始碼預設會在 `new_mail` 上登記一個叫 `mail_notify` 的通知 hook。它會對 agent 自己說一行話；文字見細項。

- 加上 `--from`：如果列出的信（`"letters"` 和 `"unread"`）都來自同一個寄件人，而且寄件人是絕對路徑，就用這個寄件人，讓讀的人一眼就認得出來。有多個寄件人時，用事件 JSON 裡的 `"agent"`。hook 沒有 `AOS_AGENT_SELF`；它照 agent 的 `--from` 規則自己寫 `--from`。回信還是用 `mail send`。
- `"letters"` 和 `"unread"` 各列最多 5 封信，再說還有幾封。
- 要停掉通知，用 `X agent hook new_mail rm mail_notify`。要挑哪些信才通知，就換成自己的 hook。沒有這個 hook 的 agent 得自己叫 `ls`。

### 誰能用信箱

只要能對 agent 說話，就能用它的信箱，跟 agent 的 emit、tools-call 裡的 tools call、timer 一樣。

所以用 X 的名義寄信的，不一定是 X 的大腦（例如可能是它的子 agent、timer、hook，或是叫 tools call 的人）。信箱分不出是誰按下寄送。不能拿信當授權依據：`"from"` 沒有經過驗證。

### mail 的 log

不要另外留 log（照 aos規範/proc 對 log 的建議）。信和信箱的紀錄都不是 log。只有出錯時，才往 agent 的 stderr 印一行，讓它進到 `X/log`，格式是 `<time> mail: <one sentence>`。只寫編號和對方，不寫信的標題或內文（對話內容不進 log）。

### mail 的成敗

返回碼表示成功或失敗。失敗時，在 stdout 用英文說明原因，幾行都可以。mail 指令跟 agent 指令一樣，絕不往 stderr 印東西；「讀不了的信會刪掉」和「mail 的 log」提到的警告是長時間跑著的程式寫的 log。不要用返回碼 3 或 4。

## 接上 agent

### 信箱主人的請求

信箱主人的子指令是給 agent 的請求，用 `X agent mail <subcommand>` 來叫（見 aos規範/base 的「字的順序」）。`X/agent` 接同樣的字，只是不用開頭的 `agent`（`X/agent mail <subcommand>`）：這是同一個呼叫，只是用 X 的 agent 面向夾路徑來寫（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。規範和例子都寫成 `X agent mail …`。

### 投遞程式一直在

不管 agent 是跑著、停著還是睡著，都要讓 `X/agent/mail/.exec` 可用，其他 agent 才能投遞信件。什麼時候裝、原始碼從哪來、怎麼把信交給跑著的 X 或先存起來，都由實作決定。

信箱怎麼存，照 agent 的「接著本體裡的東西」，由實作決定。只有投遞程式的位置是固定的，照「投遞」的規定。

### 信箱算接著的設定

信箱（收到的信、編號、有沒有看過）照 agent 的「接著本體裡的東西」。agent 起來時，要收進投遞程式在它停著或睡著時存下的信。

### 起來時收信

agent 能收訊息後，先把投遞程式存下的信收進來並編號。送出 `started` 後，照「new_mail」送出 `new_mail`（把這次收到的信和先前沒讀的信合在一個事件裡）。

- 從起來到送出合併的 `new_mail` 為止，先擱著 mail 子指令，等送出後再跑。
- 之後每次叫 mail 子指令，也要把存下的信收進來：在 agent 還不能收訊息時寄出的信，可能晚一點才存好。

### 預設的通知 hook 放哪

預設的通知 hook 是 `S/agent/hooks/new_mail/notify/mail_notify`，照 agent 原始碼的夾配置。

### 停的時候先拿掉 sock

停的時候（照 aos規範/proc 的「停之前先回完手上的呼叫」；kernel 的 kill 最多給 5 秒），立刻拿掉 `X/.sock`、`X/agent/.sock`，還有 aos規範/base/req 的「收拾」涵蓋的其他項目。不要等還沒送出的回覆。之後寄來的信由投遞程式存起來。正在處理的 send 和 put 呼叫要先回完再停。
