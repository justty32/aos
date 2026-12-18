這份是 mail 規範的主線（事件與接上 agent）：事件 `new_mail` 與出廠的 `mail_notify`，誰能用、log、成敗，與 agent 這邊怎麼接上信箱。

# mail：主線（事件與接上 agent）

← [mail](../readme.md)

請求、根基、`.sock` 見 aos規範/base/req；log、「停之前先回完手上的呼叫」見 aos規範/proc；kernel 的 kill 見 aos規範/proc/kernel。emit、hook、`--from`、`started`、status、成敗、「接著本體裡的東西」、原始碼的 `S/agent/hooks/` 見 aos規範/agent；tools call 見 aos規範/agent/tools-call；timer 見 aos規範/agent/timer。信、投遞程式、`put` 見 [main.md](main.md)；號碼、send、ls 見 [send.md](send.md)。下面的 X 是信箱主人的根基。

## 事件、誰能用、log

### new_mail

信箱收進新信時用 emit 發事件 `new_mail`（不是內建事件）。內容 JSON：`"agent"`、`"letters": [{"n": 號碼, "from", "status", "title", "re", "topic"}, ...]`（`"re"`、`"topic"` 信裡有才帶）。

- 跑著時收一封發一次；停著、睡著時到的，起來時合成一次。讀不懂而被刪掉的不算。
- 起來時那一次另帶 `"unread"`，欄位同 `"letters"`：停之前就在信箱裡、收到而還沒看過的（`ls --new` 列得到、不是這次才收進來的）。這樣停之前沒看的信，起來時會再提醒一次。
- 這次沒有新收進來的而有 `"unread"` 的，也在同一個時候發一次（`"letters"` 是空的）；兩樣都沒有就不發。沒有 `"unread"` 的事件照舊。

### mail_notify

出廠的原始碼預設在 `new_mail` 掛一支 notify hook，名字 `mail_notify`：對 agent 自己 say 一句。印的那句見細項。

- 帶 `--from`：列的信（`"letters"` 與 `"unread"`）都是同一個寄件人、而且是絕對路徑的，帶那個寄件人，讓看的人一眼看得到是誰寄的；不只一個寄件人的，帶事件 JSON 的 `"agent"`。hook 沒有 `AOS_AGENT_SELF`，照 agent 的 `--from` 自己寫。回信照舊用 `mail send`。
- `"letters"`、`"unread"` 各最多列 5 封，多的寫還有幾封。
- 不想被吵就 `X agent hook new_mail rm mail_notify`；要挑信，換成自己寫的 hook。沒掛的 agent 要自己 `ls`。

### 誰能用信箱

誰能對它 say，誰就能用它的信箱，同 agent 的 emit、tools-call 的 tools call、timer。

所以用 X 的名義寄信的不一定是 X 的腦（例如它的子 agent、它的 timer、它的 hook、叫它 tools call 的），信箱分不出是誰按的 send。信不是授權：`"from"` 不驗。

### mail 的 log

不另開（照 aos規範/proc 的 log 的建議）。信與信箱的紀錄不是 log；出錯才往 agent 的 stderr 印一行，進 `X/log`，寫成 `<時間> mail: <一句話>`，只寫號碼與對方，不寫標題與內文（對話內容不放進 log）。

### mail 的成敗

看返回碼；失敗時 stdout 用英文說明原因，幾行都可以。mail 的指令一律不往 stderr 印東西（同 agent 的指令；「讀不懂的信直接刪」與「mail 的 log」的警告是常駐行程的 log），也不用返回碼 3、4。

## 接上 agent

### 信箱主人的請求

信箱主人用的子指令是對 agent 的請求，叫法是 `X agent mail <子指令>`（見 aos規範/base 的「字的順序」）。`X/agent` 收同樣的字、不帶開頭的 `agent`（`X/agent mail <子指令>`）：這是同一個呼叫，用 X 的 agent 面向夾的路徑來寫（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。規範與例子都寫 `X agent mail …`。

### 投遞程式一直在

投遞程式 `X/agent/mail/.exec`：agent 跑著、停著、睡著時都要在，別的 agent 才寄得進來。什麼時候擺、從哪來、它怎麼把信交給跑著的 X 或放好，是實作。

信箱怎麼存照 agent 的「接著本體裡的東西」是實作；只有投遞程式的位置寫死，由「投遞」定。

### 信箱算接著的設定

信箱（收進來的信、號碼、看過沒）算 agent 的「接著本體裡的東西」。停著、睡著時由投遞程式放好的信，等它起來再收。

### 起來時收信

起來時的順序：能收話之後，先把投遞程式放好的信收進來、編號；發 `started` 之後，照「new_mail」發 `new_mail`（收到的合成一次，另帶停之前沒看的）。

- 起來到合成的那次 `new_mail` 發完之前，mail 的子指令等著，發完才做。
- 之後每次有人叫 mail 的子指令也順便收一次：能收話之前寄來、由投遞程式放好的，可能晚一點才放好。

### 預設的通知 hook 放哪

預設的通知 hook 就是 `S/agent/hooks/new_mail/notify/mail_notify`，照 agent 原始碼的擺法。

### 停的時候先拿掉 sock

停的時候（照 aos規範/proc 的「停之前先回完手上的呼叫」，kernel 的 kill 最多 5 秒）：照 aos規範/base/req 的「收拾」要拿掉的 `X/.sock`、`X/agent/.sock` 這些，開始停時就先拿掉，不等回完手上的；之後寄來的信由投遞程式先放好。手上的 send、put 回完才停。
