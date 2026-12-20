這份是 mail 規範，mail 是 agent 的子領域：把一封信放進另一個 agent 的信箱。

# mail：mail 規範

← [agent](../readme.md)

每個 agent 都有一個信箱，信箱裡的東西全放在 `X/agent/mail/` 下。信不會進入對話。收信的人自己決定什麼時候讀、要不要照著做：信提供資訊或提出請求，不是命令。要寄信，就跑收信人的投遞程式 `R/agent/mail/.exec`；對方就算停了或睡著也收得到。信箱主人用 `send`、`ls`、`show`、`rm`。

寄信是另一類操作：不是請求，也不是 exec；這份規範定義怎麼投遞。say 和 ask 會立刻進入對話，對方得跑著才行。mail 會在信箱裡等，就算對方停了或睡著也一樣，還能標明回的是哪封信。兩種方式都能用。

如果你會寄信、讀信，或打造 agent，就讀這份規範。

## 由來

如果只有 say 和 ask，對方停了，agent 就不能跟對方聯絡，也不能回報工作做完了沒。mail 把信放進收信人的信箱，讓對方啟動時能讀，也會標明回的是哪封信。

## 夾裡有什麼

| 分組 | 名稱 | 內容 |
|---|---|---|
| 主線 | [main/main.md](main/main.md) | 寄信人、收信人和信（必填的鍵、任何其他鍵）；投遞和收信（投遞程式、`put`、停著時、錯誤的信） |
| 主線 | [main/send.md](main/send.md) | 編號、寄信（`send`）、讀信（`ls`、`show`、`rm`） |
| 主線 | [main/event.md](main/event.md) | `new_mail` 事件、誰能用、log；接上 agent（請求、投遞程式、啟動時收信、停） |
| 細項 | [main/detail.md](main/detail.md) | 主線幾條規則的特殊情況：`put` 的檢查、`send -j` 和 `--re`、`ls` 和 `show` 的格式、`mail_notify` 印出的那一行 |
| 實作 | [impl.md](impl.md) | 規範沒要求的部分：隨附的 `mail_notify` 放在哪裡，以及能代替它的 hook `mail_gate` |

可跑的檔：沒有。
