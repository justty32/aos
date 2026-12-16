這份是 eca 規範的支線「hook 寫的事件檔」：eca 掛在 CLI 上的 hook 只寫有人讀的，與 steps 的事件檔寫什麼、上限多少、誰截、何時截。

# eca：hook 寫的事件檔

← [eca](readme.md)

「少寫，也不要一直長」見 aos規範/proc。畫面、CLI、open 見主線。下面的 X 是一隻 eca 的根基；CLI 是畫面裡跑的那個程式。

## hook 只寫有人讀的

eca 掛在 CLI 上的 hook 往 `X/eca/` 底下寫檔。只寫有人會讀的；同一件事只寫一次。

## steps 的事件檔

`X/eca/steps/events.jsonl`：CLI 每叫一次工具，叫之前一行、叫完一行。

- 叫之前那行記這一步的全部：哪個工具、輸入、在哪個夾。
- 叫完那行只記是哪一步、做完了沒、有沒有被打斷。它配不到叫之前那行時（沒有 `tool_use_id`），才把輸入也記上。
- 每行一個 `seq`，比檔裡最後一個多 1；不另外用檔存。
- `X/eca/steps/off` 在就不記。

## steps 事件檔的上限

- 加這一行會超過 4 MiB：先把 `events.jsonl` 改名成 `events.1.jsonl`（原來那份蓋掉），這一行寫進新的 `events.jsonl`。最多兩份，共 8 MiB。
- 寫的那個 hook 做，在寫每一行之前。鎖住 `X/eca/steps/.lock` 才看大小、改名、寫；一行一次寫完，不會有半行。
- 沒有別人截這兩個檔；人可以隨時刪。
- 讀的那方每次從這兩份重新算。叫之前那行已經不在的步，記 `unknown`。
