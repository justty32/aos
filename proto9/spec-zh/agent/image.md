這份是 agent 規範的支線「給圖」：say、ask 附圖，圖記在哪、存與清，history 指令碰到圖，llm 不收圖時。

# agent：給圖

← [agent](readme.md)

一則見 aos規範/llm 的「stdin」；`"media"`、交不到圖時回非 0 見 aos規範/llm 的「一則附的圖」「不准偷偷丟掉圖」。say、ask、chat、history、沒問成、`ctl cancel`、`ctl retry`、「接著本體裡的東西」見主線；`received`、`before_received`、被擋下見支線 [hook.md](hook.md)；`"round"` 見支線 [park.md](park.md)。下面的 X 是一隻 agent 的根基。

## 附圖

say、ask 可加 `--image <絕對路徑>`，可重複，一句帶好幾張。例如 `X agent ask --image /home/u/shots/red.png 這張圖是什麼顏色`。

- 只收絕對路徑：相對路徑返回碼 2，stdout 用英文說明並提醒改用絕對路徑（例如 `$(realpath x)`）。網址不收，也是返回碼 2。
- 收下那一刻讀那個檔、抄一份；之後原檔改了、刪了，都不影響這句話。
- 是不是圖看檔頭，不看副檔名；認 png、jpeg、gif、webp 四種。每張多大、一句幾張的上限是實作。
- 不合的（相對路徑、網址、讀不到、不是這四種圖、超過上限）：整句不收，有一張不合就全部不收，也不留抄的檔。返回碼 2，stdout 用英文說明是哪一張、為什麼。
- 有圖時話可以是空的。
- chat 不收 `--image`：不認得的旗標，返回碼 2。

## 圖記在哪

圖記在 history 那一則的 `"media"`，格式照 aos規範/llm 的「一則附的圖」：每張一項，有 `type`、`mime`、`path`，可多帶 `name`、`bytes`。

- `history ls -j`、呼叫 llm 時 history 裡的那一則、`"round"` 的那一項、`received` 與 `before_received` 的事件 JSON 都帶。沒有圖就沒有這一欄。
- 只有 user 那則帶；assistant、tool 那則沒有。

## 抄的圖存在本體

抄的那一份放在本體 `X/agent/` 底下，放哪、檔名怎麼取是實作。算主線「接著本體裡的東西」：停了再起照樣在。

- `"media"` 裡的 `path` 是那一份的絕對路徑；llm、hook 只讀，不改不刪。
- 沒有本體的（原始碼的一次性 `agent ask`）：圖只留到這次問完。

## 那一則不在了圖就不留

那一則不在了，圖就不留：`history rm`、`set`、`summarize`，`ctl cancel`，ask 逾時自動退回，被 `before_received` 擋下，被別人換掉（例如 compact 換成摘要）。

別的則還指著同一份的，照留。

## history 碰到圖

- `ls`：在那一則的內容前面，每張圖印一個記號（種類、大小、原檔名），例如 `[image png 97B red.png]`。`-j` 照「圖記在哪」原樣印 `"media"`。
- `append`：可加 `--image`（同「附圖」），只在 `--role user`；別的角色帶 `--image`，返回碼 2。
- `set`、`summarize`：不收 `--image`。換上去的是純文字，原本的圖照「那一則不在了圖就不留」不留。
- 訊息裡寫到第幾則時（例如 llm 說哪一則帶的圖送不過去），用的是 `history ls` 的行號（從 1 算），拿去 `history rm` 就對得上。

## llm 不收圖時

llm 不收圖、回非 0 時，就是主線的沒問成，不另開機制：這一輪停下，話與圖留在 history 裡，下一句來時一起再送；ask 以返回碼 3 結束。

- 要拿掉那句話，用 `ctl cancel <id>` 或 `history rm`；換成收圖的 llm 之後，用 `ctl retry` 重跑。
- agent 不替 llm 把圖換成文字，也不自己把圖拿掉再送。
- llm 回覆裡帶 `"media"`（模型回圖）：不理（主線「llm 回覆多帶的鍵」）。
