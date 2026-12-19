這份是 mail 規範的主線（事件與接上 agent）：`new_mail`、預設的 `mail_notify`、誰能用、log、成敗，以及把信箱接上 agent。

# mail：主線（事件與接上 agent）

← [mail](../readme.md)

請求、根基、`.sock`：見 aos規範/base/req。log、「停之前先回完手上的呼叫」：見 aos規範/proc。kernel 的 kill：見 aos規範/proc/kernel。emit、hook、`--from`、`started`、狀態、成敗、「接著本體裡的東西」、來源的 `S/agent/hooks/`：見 aos規範/agent。tools call：見 aos規範/agent/tools-call。timer：見 aos規範/agent/timer。信、投遞程式、`put`：見 [main.md](main.md)。號碼、send、ls：見 [send.md](send.md)。以下 X 是信箱主人的根基。

## 事件、誰能用、log

### new_mail

信箱收進一封新信時，用 emit 送出 `new_mail`（不是內建事件）。JSON 內容：`"agent"`、`"letters": [{"n": number, "from", "status", "title", "re", "topic"}, ...]`（只有信裡有 `"re"` 和 `"topic"` 時才放）。

- 跑著的時候，每封信送一個事件。停著或睡著時來的信，在起來時合成一個事件。讀不懂、已直接刪掉的信不列入。
- 起來時的事件還會帶 `"unread"`，欄位和 `"letters"` 一樣：停之前就已在信箱、還沒看過的收到信（由 `ls --new` 列出，這次沒收進來）。這會在起來時再次通知先前未讀的信。
- 如果沒收進新信，但有 `"unread"`，還是要在起來的那時候送出事件，`"letters"` 留空。兩者都沒有就不送事件。沒有 `"unread"` 的事件照舊運作。

### mail_notify

出貨的原始碼預設在 `new_mail` 上登記一個名為 `mail_notify` 的通知 hook。它會對 agent 本身說一行話；文字見細項。

- 要帶 `--from`：如果列出的信（`"letters"` 和 `"unread"`）都來自同一個寄件者，而且那是絕對路徑，就用那個寄件者，讓讀的人一眼就看出是誰。寄件者有多個時，用事件 JSON 裡的 `"agent"`。這個 hook 沒有 `AOS_AGENT_SELF`；它依 agent 的 `--from` 自己寫入 `--from`。回信仍用 `mail send`。
- 從 `"letters"` 和 `"unread"` 各最多列 5 封信；其餘的只給數量。
- 要停止通知，用 `X agent hook new_mail rm mail_notify`。要自己挑信，就換成自己的 hook。沒有這個 hook 的 agent 要自己呼叫 `ls`。

### 誰能用信箱

能對 agent 說話的人都能用它的信箱，和 agent 的 emit、tools-call 裡的 tools call、以及 timer 一樣。

所以，以 X 的名字寄信的人，不一定是 X 本人的大腦（例如它的子 agent、timer、hook，或 tools call 的叫的人）。信箱無法分辨是誰按下送出。信不是授權：`"from"` 沒有驗證。

### mail 的 log

不另外留 log（依 aos規範/proc 的 log 建議）。信和信箱紀錄不是 log。只有出錯時，才在 agent 的 stderr 印一行，寫進 `X/log`，格式為 `<time> mail: <one sentence>`。只寫編號和對方，不寫標題或內文（對話內容不進 log）。

### mail 的成敗

返回碼表示成功或失敗。失敗時，在 stdout 用英文說明原因，行數不限。mail 指令從不印到 stderr，和 agent 指令一樣；「讀不懂的信直接刪」和「mail 的 log」裡的警告，是長時間跑著的程式的 log。不要用返回碼 3 或 4。

## 接上 agent

### 信箱主人的請求

信箱主人的子命令是給 agent 的請求，叫法是 `X agent mail <subcommand>`（見 aos規範/base 的「字的順序」）。`X/agent` 去掉開頭的 `agent` 後用同樣的字（`X/agent mail <subcommand>`）：這是同一個呼叫，只是用 X 的 agent 面向夾的路徑來寫（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。規範和範例寫的是 `X agent mail …`。

### 投遞程式一直在

不論 agent 是跑著、停了，還是睡著，都要讓 `X/agent/mail/.exec` 可用，好讓其他 agent 投遞信。它的裝的時間、原始碼，以及把信交給跑著的 X 或存起來的方法，由實作決定。

信箱的儲存依 agent 的「接著本體裡的東西」，由實作決定。只有投遞程式的位置是固定的，依「投遞」。

### 信箱算接著的設定

信箱（收到的信、號碼、看過的狀態）依 agent 的「接著本體裡的東西」。agent 起來時，收進停著或睡著時由投遞程式存下的信。

### 起來時收信

agent 能接收訊息後，先收進並編號投遞程式存下的信。送出 `started` 之後，依「new_mail」送出 `new_mail`（收到的信合成一個事件，再加上先前未讀的信）。

- 從起來到送出合成的 `new_mail` 為止，先擱著 mail 子命令；之後才執行。
- 之後，每次呼叫 mail 子命令時，也都要收進存下的信：agent 還不能接收訊息前送出的信，可能要晚一點才存好。

### 預設的通知 hook 放哪

預設的通知 hook 是 `S/agent/hooks/new_mail/notify/mail_notify`，依 agent 原始碼的夾結構。

### 停的時候先拿掉 sock

停的時候（依 aos規範/proc 的「停之前先回完手上的呼叫」；kernel 的 kill 最多只給 5 秒），立刻拿掉 `X/.sock`、`X/agent/.sock`，以及「收拾」在 aos規範/base/req 裡涵蓋的其他項目。不要等還沒回的回覆。之後送來的信，由投遞程式存下。停之前，要先回完正在進行的 send 和 put 呼叫。
