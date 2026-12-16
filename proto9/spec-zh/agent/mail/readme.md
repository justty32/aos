這份是 agent 的子領域 mail 的規範：把一封信放進另一隻 agent 的信箱。

# mail：mail 規範

← [agent](../readme.md)

一隻 agent 一個信箱，東西都放 `X/agent/mail/` 底下。信不進對話；對方自己決定什麼時候看、要不要做：信是情報與請求，不是命令。寄信就是跑收件人的投遞程式 `R/agent/mail/.exec`；對方停著、睡著也收得到。信箱主人用 `send`、`ls`、`show`、`rm`。

寄信是獨立的一類：不是請求，也不是 exec；怎麼寄由這份自己定。say、ask 是現在說、進對話，對方要在跑；mail 是放著，對方停著、睡著也收得到，有 status、有回信。兩種都能用。

要寄信、讀信的人，與做 agent 的人要讀。

## 由來

agent 之間只靠 say、ask，對方停著就說不上話，也沒有「這件事做完了沒」的回報。mail 讓信先放進對方的信箱，等它起來再看，回信對得上是回哪一封。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main/main.md](main/main.md) | 寄件人、收件人與信（鍵、status）；投遞與收（投遞程式、`put`、停著時、壞的信） |
| 主線 | [main/send.md](main/send.md) | 號碼、寄（`send`）、讀（`ls`、`show`、`rm`） |
| 主線 | [main/event.md](main/event.md) | 事件 `new_mail`、誰能用、log；接上 agent（請求、投遞程式、起來時收信、停的時候） |
| 細項 | [main/detail.md](main/detail.md) | 主線幾條的邊角：`put` 的檢查、`send -j` 與 `--re`、`ls` 與 `show` 的格式、`mail_notify` 印的那句 |
| 實作 | [impl.md](impl.md) | 規範不要求：出廠的 `mail_notify` 放在哪，與可以頂替它的 `mail_gate` |

會跑的：沒有。
