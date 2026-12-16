這份是擴充 compact 的主線：當擴充的四件事，與壓一次的五步（停、換掉哪一段、寫摘要、換、接著做）、失敗、事件、自動壓、用量。

# compact：主線

← [compact](readme.md)

`ext`、原始碼夾的 meta 見 aos規範/base/ext；時間的寫法見 aos規範/proc 的 log「格式」；timer 見 aos規範/agent/timer。ctl pause、ctl resume、ctl stop 時的回覆、history summarize、llm、沒問成、擱著、`"round"`、`before_llm`、`llm_failed`、`parked`、`llm` 事件、emit、用量、「接著本體裡的東西」、llm 的上限見 aos規範/agent；`"media"` 見 aos規範/agent/image。下面的 X 是一隻 agent 的根基。

## 當擴充

### 誰能帶 compact

一隻 agent 的 agent 這一級能帶 compact（`X agent ext`），沒有別的前提。

### compact 的帶上與拿掉

- 一開始帶：原始碼夾 agent 那一級的 meta（預設 `S/agent/meta.json`）的 `"ext"` 列了 `compact`。
- 跑著時 `X agent ext add compact` 當場帶上。
- `X agent ext rm compact` 當場拿掉：只是不能再叫 `X agent compact`。別人掛來叫它的 hook、timer 不替他拿掉。正在壓的那一次照樣做完。

### compact 的東西在哪

收請求：`X agent compact …`，是對 agent 的請求。沒有要存的東西，不在本體裡放東西。

### X 停與再起時的 compact

沒有要存進本體的東西：停了再起時，沒做完的 compact 不接著做，history 照停時的樣子。做到一半碰到 `ctl stop` 見「compact 失敗」。

## 壓一次

### compact

`X agent compact [-k|--keep K] [指示]`：壓一次，等做完才回。

- 指示也可以走 stdin。是給寫摘要的模型看的，例如「檔案路徑與還沒做完的事都要留」。
- 指示寫在 argv 後面時，跟旗標怎麼分照 agent 的 say（指示就是那條說的話）。

### compact 先停

先 `ctl pause`，停在兩步之間：idle 就馬上停；正在一輪中間，等到下一個兩步之間。停著的期間新來的話照收，做完才收進來（就是 pause）。

- 叫的時候已經是 paused（別人 pause 住的）：不再 pause，做完也不 resume，照樣停著。
- 做的期間 `X agent status` 第一行是 paused，第二行之後多一行 `compacting`。
- 同時只做一次：已經有一次在做，返回碼非 0，stdout 用英文說明。

### 換掉哪一段

最後 K 則留著（預設 6），前面的換成一則摘要。

- 不拆開帶 calls 的 assistant 與它的 tool 結果（細項）。
- 還沒答到的話（正在做的這一輪的、停著的、擱著的）不換：要換的那段只到第一則還沒答到的話之前為止。
- 之前的摘要落在那段裡的，一起重寫成新的一則。
- 要換掉的不到 2 則：不做，返回碼 0，stdout 一行 `nothing to compact`，不發事件；照「compact 接著做」接著做。

### 寫摘要

問一次它自己的 llm（`X agent llm` 印的那個，帶著 `llm set` 記下的參數），照 agent 呼叫 llm 的樣子；stdin 見細項。

- 不帶 `"round"`（這不是一輪），也不另加記號：llm 看到的就是一次普通的呼叫。最後那則請求不進 history。
- 要換掉的那一段照原樣送，帶圖的則照樣帶 `"media"`。llm 不收圖，就是「compact 失敗」的沒問成，history 不改。
- 回覆帶了 `"media"`（寫摘要時模型回了圖）：同回覆帶了 calls，算「compact 失敗」；圖不收。
- 跟它平常問模型走同一條路：照樣發 `before_llm`（`-b` 擋得下）、`llm_failed`，事件 JSON 多帶 `"compact": true`。
- 用同一個 llm 的上限：逾時照 agent 的 llm 上限殺掉、寫 log、發 `llm_failed` 帶 `"timeout"`，算「compact 失敗」。

### 換成摘要

照 `history summarize` 把那一段換成一則（樣子見細項）。

- 摘要是純文字：換掉的那幾則帶的圖不留；留下來的最後 K 則，圖照舊。
- 換掉的原文不留。
- 換之前再讀一次那一段：跟問模型時不一樣（被 `history rm`、`set`，或 `ctl cancel` 拿掉了一輪…），不換，算「compact 失敗」。這是先比再換：比完到換之間又被改，照 agent 的 history「改到一半接不上，自己處理」。
- 成功時 stdout 一行，例如 `compacted 58 entries into 1, kept 7`。

### compact 接著做

`ctl resume`，從停住的地方接著做；叫的時候已經是 paused 的除外。

做的期間別人也叫了 `ctl pause`：分不出來（pause 不記是誰叫的），照樣 resume。要它停著的，等 compact 回了再 pause。

### compact 失敗

沒設 llm、沒問成（llm 回非 0 都算，3 也是）、被 `before_llm` 擋下、摘要是空的、回覆帶了 calls 或圖、history 被改了：history 一個字不改；返回碼 1，原因在 stdout（英文）；照「compact 接著做」接著做原本的事。邊角見細項。

## 事件與用量

### compact 的兩個事件

compact 用 emit 發兩個事件，名字不保留：

- `compacted`：`{"agent", "replaced": 換掉幾則, "kept": 留了幾則}`
- `compact_failed`：`{"agent", "reason": 原因}`

沒有 `before_compact`：要擋，掛 `-b` 在 `before_llm`，看 `"compact": true`。

### 不做自動壓

規範不做自動壓：要的人自己掛 hook（看用量的，例如 agent 的 `llm` 事件）或用 timer 去叫 `X agent compact`。出廠附一支這樣的 hook 當語法糖；放哪、門檻怎麼帶、怎麼防重複觸發是實作。那支 hook 遇到每輪都是新對話的 agent 不叫 compact。

看用量判斷對話多長時，usage 有 `ctx` 就看 `ctx`，沒有才看 `in`：`in` 可能是一次裡每一趟加起來的，比對話大好幾倍，會誤觸發。出廠那支照這樣看。

### compact 的用量

- last：compact 寫摘要那一次不算；compact 換過對話之後也變成不知道，下一次問模型才又有。
- total：compact 那幾次也算。
- 內建事件 `llm`：compact 寫摘要那一次也發，事件 JSON 多帶 `"compact": true`。
