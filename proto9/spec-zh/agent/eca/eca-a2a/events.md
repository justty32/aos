這份是擴充 eca-a2a 的支線「事件檔」：`X/eca/a2a/events.jsonl` 寫哪幾種行、上限多少、誰截、何時截。

# eca-a2a：事件檔

← [eca-a2a](readme.md)

「少寫，也不要一直長」見 aos規範/proc；CLI 轉接、open、「hook 只寫有人讀的」見 aos規範/agent/eca。收件口、投、等回答見主線。下面的 X 是一隻 eca 的根基；CLI 是畫面裡跑的那個程式。

## a2a 的事件檔

`X/eca/a2a/events.jsonl` 只有四種行，有人讀才寫（見 eca 的「hook 只寫有人讀的」）：

| 行 | 什麼時候寫 | 誰讀 |
|---|---|---|
| `start` | CLI 每開始一段對話（剛起來、`/clear`、compact 之後） | CLI 轉接找收件口 |
| `prompt` | CLI 收進一則，而且那一則是 CLI 轉接投的 | 等收據的那一輪 |
| `stop` | CLI 答完一輪，而且有一輪 CLI 轉接在等 | 等答案的那一輪 |
| `interrupt` | CLI 那一輪被停下（一個 Escape：不會有結束），而且有一輪 CLI 轉接在等 | 等答案的那一輪：被停下的是收進這一輪的話的那一輪時，這一輪被丟掉（見支線 [interrupt.md](interrupt.md)） |

- CLI 轉接把話投進收件口之前放 `X/eca/a2a/waiting`，等完拿掉。它在，才算有一輪在等。
- CLI 有沒有在跑一輪，不從這個檔看，看 `X/eca/busy`。

## a2a 事件檔的上限

- 每寫一行 `start`，檔重新開始，只有這一行：更早的沒有人讀。
- 加這一行會超過 1 MiB，檔也重新開始：最後一行 `start` 加上 `"carried": true` 放第一行，後面接這一行。
- 重新開始的做法：在旁邊寫好整份，再改名換上。寫的那個 hook 做，鎖住 `X/eca/a2a/.lock` 才做。
- 跟著讀的那方要讀得過換檔：舊的那份讀到底，新的從頭讀；`carried` 的行已經看過，跳過。
- eca open 時把 `events.jsonl`、`waiting` 刪掉。
