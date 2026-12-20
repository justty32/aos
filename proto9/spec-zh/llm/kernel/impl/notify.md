這份是 llm kernel 實作檔的通知支線，說明標準 llm kernel 怎麼發通知：通知誰、看哪些狀況和門檻、通知、靜音、寄窗口的信，以及 `notify.json` 和 `window.json`；細項在最後。

# kernel：實作（通知）

← [implementation](readme.md)

規範沒有要求這些：別的 llm kernel 可以誰都不通知。排隊、`--from`、hook、帳本和暫停，見 aos規範/llm/kernel。說一行話和寄信，見 aos規範/agent 和 aos規範/agent/mail。以下 L 是標準 llm kernel，X 是裝著它的物件；如果 L 單獨運作，X 就是 L。

## 通知誰

每次呼叫都經過 L，所以 L 看著自己的隊伍。它會通知兩方，都用 X 自己的名義。

- 工作者是 X 的 agent。如果 X 也有 agent，L 就用 X 自己的名義對 X 說一行話（`agent say`、`--from <X>/llm`）。這行話會排隊，不會插進跑著的一輪；如果 agent 閒著，就會為這行話開始一輪。否則，通知只寫進 L 的 log。
- 通知和其他行一樣，會進到 agent 的對話。每一輪是不是新對話，由 X 自己的 llm 決定（例如 `aos-eca-llm claude --fresh`），不是由 L 決定。
- 窗口是 `window.json` 裡指定的根。L 從 X 的信箱寄信給窗口。沒有窗口或沒有信箱，信就只寫進 log。

## 狀況

每種狀況不是正常，就是出了問題。到了門檻就算出了問題，要降到比門檻再低一點才算恢復，這樣數值在門檻附近就不會讓狀態來回切換。括號裡是預設值。

| 狀況 | 什麼時候算出了問題 | 什麼時候算恢復 |
|---|---|---|
| 積壓 | 有 `backlog_count`（5）個呼叫在等，或排第一的已等了 `backlog_wait`（180 s） | 最多 `backlog_ok_count`（3）個在等，而且排第一的等了不超過 `backlog_ok_wait`（120 s） |
| 連不上，按模型分開算 | 第一次有呼叫連不上這個模型的上游 | 有一次對這個模型的呼叫連上了上游 |
| 失敗過多，按模型分開算 | `failed_window`（600 s）內失敗 `failed_count`（5）次 | 這段時間內最多 `failed_ok`（2）次 |
| 逾時，按模型分開算 | `timeout_window`（600 s）內逾時 `timeout_count`（3）次 | 這段時間內最多 `timeout_ok`（1）次 |
| hook 當掉或逾時，按 hook 分開算 | 第一次發生時 | hook 自己結束，或被移除 |
| hook 跑不起來，按 hook 分開算 | 第一次發生時 | hook 跑起來，或被移除 |
| hook 常擋下呼叫，按 hook 分開算 | `blocks_window`（600 s）內擋下 `blocks_count`（10）次 | 這段時間內最多 `blocks_ok`（5）次 |
| 上限表壞了 | 讀不到表時 | 讀得到表時 |
| 暫停太久 | 隊伍已暫停 `hold_first` 這麼久 | 暫停結束 |
| 啟動時跳過了項目 | 啟動時 | 通知一次就不再追蹤 |
| 帳本沒寫進去 | 有一行寫不進去時 | 有一行寫進去時 |
| 設定有錯 | `notify.json` 或 `window.json` 有錯 | 有錯的檔改對了或不在了 |

隊伍暫停時不算積壓：暫停有自己的信。

## 通知

L 只在狀況剛出問題時通知工作者。只要問題還在，就不再說。通知之間沒有最短間隔，每天也沒有上限。

- 同時出現的問題放在同一則通知裡。
- X 的 agent 沒有閒著（正在跑一輪、暫停中或正在停），或它的 eca 畫面裡有一回合正在跑時，通知會先等著並合成一則，等 agent 有空再說。
- 狀況恢復時，寫一行 log，並在下一則通知裡提一句。
- 通知只列出發話當下還沒恢復的狀況。
- agent 沒接下的通知，1 s 後再試。

### 通知裡有什麼

第一行是 `[llm line] <n> new since <time>`。接著每個狀況各一行，再列出之前通知過但還沒恢復的狀況、這段時間內已恢復的狀況，每個按鈕各有一行用法，最後是：「你可以不理這則通知；隊伍會繼續跑。如果 30 min 內沒有好轉，就會寄信給窗口。」

通知只放跟信封上一樣的基本資料：類別、從什麼時候開始、次數、秒數、模型名稱、hook 名稱和呼叫編號。絕不放呼叫內容、上游的錯誤文字，或 hook 印出的原因。失敗只列類別：連不上、逾時、太快、`HTTP <status>`、其他。

自己填的名稱（`--from`）只保留 ASCII 字母、數字和 `. _ / -`，最多 40 個字元；其他字元都換成 `?`。

## quiet

```
L llm quiet <duration> [reason] [--from <name>]
L llm quiet [reason] [--from <name>]
L llm quiet off [--from <name>]
```

靜音時，通知先等著。靜音結束時，如果這段時間內出現的問題還有沒恢復的，就發一則通知；不然就不發。

- 時長可寫成 `90`、`90s`、`10m`、`2h` 或 `1d`，要大於 0，而且結束時間不能晚於 9999 年（UTC）；不然就算叫錯（2），什麼都不變。沒給時長，會一直靜音到 `quiet off`。
- 靜音只存在記憶體裡：再起就會結束。每次切換都寫一行 log，記下是誰、到什麼時候和原因。不會寄信。
- 靜音時，`llm queue` 的第一行會多一段 `quiet until <time>` 或 `quiet`：放在 `running … waiting …` 後、暫停那段前面（沒暫停時放最後；見 [queue.md](../queue.md) 的「llm queue 的每一行」）。

## 寄窗口的信

每封信的第一行都以 `[llm line]` 開頭。靜音不會擋住這些信。

| 什麼時候寄 | 信裡寫什麼 |
|---|---|
| 有人按下暫停 | 誰按的、到什麼時候或沒有期限、原因、有多少個呼叫在等、有多少個已送出 |
| 按下暫停後過了 `hold_first`（600 s）還沒解除，之後每隔 `hold_every`（21600 s） | 一樣，再加上從什麼時候開始暫停 |
| L 啟動時，隊伍還在暫停 | 一樣 |
| 狀況出了問題，過了 `bad_first`（1800 s）還沒恢復，之後每隔 `bad_every`（7200 s） | 跟通知裡寫這個狀況的那幾行一樣，再加上有沒有通知工作者 |
| 加入會收到呼叫內容的 hook | hook 的名稱、事件、程式，以及是誰加的 |

解除暫停（`go` 或時間到了）不寄信，只寫一行 log。

寄不出去的信會留在 `L/llm/outbox.json`，最多 50 封（超過就丟掉最舊的），每 60 s 再試一次，再起後也一樣。收信方拒收的信會丟掉，並寫一行 log。

## notify.json

`L/llm/notify.json` 放的是「狀況」裡列出的門檻。工作者可以改這個檔。

- 沒有檔或少了某個鍵，就用預設值。
- 檔有變動後，下次判斷狀況時會再讀一次；每次變動都寫一行 log。
- 檔讀不到、有不認得的鍵、有值不是大於 0 的數字（「恢復」的值可以是 0），或「恢復」的值沒有低於「出問題」的值，就全部用預設值，並把「設定有錯」算成出了問題。

## window.json

```
{"window": "<root>", "hold_first": 600, "hold_every": 21600, "bad_first": 1800, "bad_every": 7200}
```

這裡放窗口和寄信會用到的四個數字。工作者不改這個檔；由設定端和窗口改。

- 沒有檔或少了某個鍵，就用上面的預設值。沒有 `"window"`，信就只寫進 log。
- 判定有錯的方式跟 `notify.json` 一樣：全部用預設值，當作沒有指定窗口，並把「設定有錯」算成出了問題。

## 細項

### 通知裡有什麼

```
[llm line] 2 new since 14:03Z
- upstream unreachable: model smart-good, 4 times since 14:03Z; calls 31, 32, 35, 36
- backlog: 7 waiting, the first for 212 s; sending 2/2 (since 14:05Z)
"llm queue" shows the line now. Buttons (aos req <X> ...):
  llm hold [<duration>] [reason]         stop sending; waiting calls stay; no duration = until "go"
  ...
You may ignore this; the line keeps running. If this is not better in 30 min, the window gets a letter.
```

### 寄窗口的信

- 啟動時寄的信，就算是當時該寄的那封「還在暫停」的信；下一封隔 `hold_every` 再寄。
- 如果暫停在 L 沒跑的時候到期，L 啟動時就解除暫停，只寫一行 log，不寄信。
- X 自己沒跑時，不通知任何人：根 kernel 和窗口看得到 X 的狀態。
