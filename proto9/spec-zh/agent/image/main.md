這份是擴充 image 的主線：當擴充的幾件事（含拿掉時清掉圖、沒帶時），與 say、ask 附圖，圖記在哪、存與清，history 指令碰到圖，llm 不收圖時。

# image：主線

← [image](readme.md)

`ext`、原始碼夾的 meta 見 aos規範/base/ext；一則見 aos規範/llm 的「stdin」；`"media"`、交不到圖時回非 0 見 aos規範/llm 的「一則附的圖」「不准偷偷丟掉圖」「stdin 可以多帶別的鍵」。say、ask、chat、history、沒問成、`ctl cancel`、`ctl retry`、「接著本體裡的東西」、`received`、`before_received`、被擋下、`"round"`、一次性的 `agent ask` 見 aos規範/agent。下面的 X 是一隻 agent 的根基，S 是它的原始碼。

## 當擴充

### 誰能帶 image

一隻 agent 的 agent 這一級能帶 image（`X agent ext`），沒有別的前提。不檢查它的 llm 收不收圖：配到不收圖的，照「llm 不收圖時」。

### image 的帶上與拿掉

- 一開始帶：原始碼夾 agent 那一級的 meta（預設 `S/agent/meta.json`）的 `"ext"` 列了 `image`。
- 跑著時 `X agent ext add image` 當場帶上，下一個呼叫起就收圖。沒有要準備的東西。
- `X agent ext rm image` 當場拿掉：先照「拿掉 image 時清掉圖」把圖清掉，再拿掉。

### 拿掉 image 時清掉圖

`X agent ext rm image` 的意思是這隻不收圖了。history 裡與還沒收進去的話裡，每一則的圖都拿掉：

- 話照留。每張圖在那一則的話前面留一個記號（`history ls` 印的那種，例如 `[image png 97B red.png]`）。
- 抄的圖照「那一則不在了圖就不留」清掉。
- 不問，不用加旗標。stdout 用英文說拿掉了幾張、在幾則裡、其中幾張是模型畫的。
- 拿掉的圖不會回來：之後再 `ext add image`，只是從那時起又收圖。
- 正在做的那一輪照樣做完：它下一次問模型就沒有圖了。

只是某一張圖有問題（壞了、被 llm 拒收）不用這個：用 `history rm` 拿掉那一則。

### image 的東西在哪

- 不另收請求。它加的是 say、ask、`history append` 的 `--image`，與 history 一則裡的 `"media"`。
- 抄的圖在本體 `X/agent/` 底下（見「抄的圖存在本體」）。

### X 停與再起時的 image

history 連同 `"media"`、抄的圖，都算 aos規範/agent 的「接著本體裡的東西」：停了再起照樣在。

停著時有人手改清單拿掉了 image，而 history 裡還有圖：圖照留、照送。起來時警告一行（英文），說 `ext add image` 或 `ext rm image`。這時 `ext rm image` 照樣照「拿掉 image 時清掉圖」清掉圖，清單不動（不寫 `"ext-deleted"`）。

### 沒帶 image 時

沒帶 image 的 agent 不收圖：say、ask、`history append`、一次性的 `S agent ask`（看 S 的清單）帶了 `--image`，返回碼 2，什麼都不收。stdout 用英文說這隻沒帶擴充 image、怎麼帶上（`X agent ext add image`）。

所以沒帶 image 的 agent，history 裡不會有圖。

## 給圖

### 附圖

say、ask 可加 `--image <絕對路徑>`，可重複，一句帶好幾張。例如 `X agent ask --image /home/u/shots/red.png 這張圖是什麼顏色`。

- 只收絕對路徑：相對路徑返回碼 2，stdout 用英文說明並提醒改用絕對路徑（例如 `$(realpath x)`）。網址不收，也是返回碼 2。
- 收下那一刻讀那個檔、抄一份；之後原檔改了、刪了，都不影響這句話。
- 是不是圖看檔頭，不看副檔名；認 png、jpeg、gif、webp 四種。每張多大、一句幾張的上限是實作。
- 不合的（相對路徑、網址、讀不到、不是這四種圖、超過上限）：整句不收，有一張不合就全部不收，也不留抄的檔。返回碼 2，stdout 用英文說明是哪一張、為什麼。
- 有圖時話可以是空的。
- chat 不收 `--image`：不認得的旗標，返回碼 2。

### 圖記在哪

圖記在 history 那一則的 `"media"`，格式照 aos規範/llm 的「一則附的圖」：每張一項，有 `type`、`mime`、`path`，可多帶 `name`、`bytes`。

- `history ls -j`、呼叫 llm 時 history 裡的那一則、`"round"` 的那一項、`received` 與 `before_received` 的事件 JSON 都帶。沒有圖就沒有這一欄。
- user 那則帶的是說話的人給的圖。assistant 那則帶的是模型回的圖（見支線 [image-gen.md](image-gen.md)）。tool 那則沒有。

### 抄的圖存在本體

抄的那一份放在本體 `X/agent/` 底下，放哪、檔名怎麼取是實作。算 aos規範/agent 的「接著本體裡的東西」：停了再起照樣在。

- `"media"` 裡的 `path` 是那一份的絕對路徑；llm、hook 只讀，不改不刪。
- 沒有本體的（原始碼的一次性 `agent ask`）：圖只留到這次問完。

### 那一則不在了圖就不留

那一則不在了，圖就不留：`history rm`、`set`、`summarize`，`ctl cancel`，ask 逾時自動退回，被 `before_received` 擋下，被別人換掉（例如換成一則摘要）。

別的則還指著同一份的，照留。

### history 碰到圖

- `ls`：在那一則的內容前面，每張圖印一個記號（種類、大小、原檔名），例如 `[image png 97B red.png]`。`-j` 照「圖記在哪」原樣印 `"media"`。
- `append`：可加 `--image`（同「附圖」），`--role user` 與 `--role assistant` 可帶；`--role tool` 帶 `--image`，返回碼 2。
- `set`、`summarize`：不收 `--image`。換上去的是純文字，原本的圖照「那一則不在了圖就不留」不留。
- 訊息裡寫到第幾則時（例如 llm 說哪一則帶的圖送不過去），用的是 `history ls` 的行號（從 1 算），拿去 `history rm` 就對得上。

### llm 不收圖時

llm 不收圖、回非 0 時，就是 aos規範/agent 的沒問成，不另開機制：這一輪停下，話與圖留在 history 裡，下一句來時一起再送；ask 以返回碼 3 結束。

- 不收圖的 llm 看的是整份 history：只要還有一則帶圖，每一句都會被退回。
- 出路看原因。要拿掉那句話：`ctl cancel <id>` 或 `history rm`。llm 配錯了：換成收圖的 llm 之後，用 `ctl retry` 重跑。這隻不收圖了：`ext rm image`。
- agent 不替 llm 把圖換成文字，也不自己把圖拿掉再送。
