這份是 llm kernel 規範實作檔的「通知」支線，標準的 llm kernel 的通知：通知誰、看哪些狀況與門檻、給員工的通知、免打擾、寄窗口的信、`notify.json` 與 `window.json`；細項在檔尾。

# kernel：實作（通知）

← [實作](readme.md)

這個檔裡的規範都不要求：別的 llm kernel 可以誰都不告訴。排隊、`--from`、hook、流水帳、停線見 aos規範/llm/kernel；說一句、信見 aos規範/agent 與 aos規範/agent/mail。下面的 L 是標準的 llm kernel，X 是帶著它的物件；單獨一隻的 L，X 就是 L。

## 通知誰

每一次呼叫都經過 L，所以 L 自己看著這條線。它告訴兩方，都用 X 的名義。

- 員工是 X 的 agent。X 也具備 agent 時，L 用 X 的名義對 X 說一句（`agent say`，`--from <X>/llm`），排在後面：不插進正在跑的那一輪，閒著的 agent 會為它起一輪；否則通知只寫進 L 的 log。
- 通知跟別的話一樣進 agent 的對話。每一輪是不是新對話，是 X 自己的 llm 的性質（例如 `aos-eca-llm claude --fresh`），不歸 L 管。
- 窗口是 `window.json` 寫的那個根。L 從 X 的信箱寄信給它；沒有窗口或沒有信箱時，信只寫進 log。

## 狀況

每一種狀況是正常或壞。到門檻變壞，要低於門檻一截才算好，數字在門檻邊上來回時不會一直變。括號裡是預設。

| 狀況 | 什麼時候壞 | 什麼時候算好 |
|---|---|---|
| 積壓 | 等著的有 `backlog_count`（5）顆，或最前面那顆等了 `backlog_wait`（180 秒） | 等著的最多 `backlog_ok_count`（3）顆，且最前面最多等了 `backlog_ok_wait`（120 秒） |
| 連不上，分模型 | 第一次連不上上游 | 那個模型有一次連到上游 |
| 一直失敗，分模型 | `failed_window`（600 秒）內 `failed_count`（5）次 | 窗內最多 `failed_ok`（2）次 |
| 逾時，分模型 | `timeout_window`（600 秒）內 `timeout_count`（3）次 | 窗內最多 `timeout_ok`（1）次 |
| hook 當掉或逾時，分 hook | 第一次 | 那支自己跑完，或被拿掉 |
| hook 跑不起來，分 hook | 第一次 | 那支跑起來，或被拿掉 |
| hook 擋得多，分 hook | `blocks_window`（600 秒）內擋 `blocks_count`（10）顆 | 窗內最多 `blocks_ok`（5）顆 |
| 上限表壞了 | 讀不了 | 讀得了 |
| 停太久 | 線停了 `hold_first` | 停放開 |
| 起來時名單有跳過的 | 起來時 | 說一次就忘 |
| 帳寫不進去 | 寫不進一行 | 寫進一行 |
| 設定壞了 | `notify.json` 或 `window.json` 壞了 | 改好或拿掉 |

線停著的時候不算積壓：停有自己的信。

## 通知

L 只在某一種狀況變壞的那一刻告訴員工；還是壞的期間不再說。沒有最少間隔，也沒有一天的上限。

- 同時變壞的併成一則。
- X 的 agent 不閒（在跑一輪、暫停、在停），或它的 eca 畫面裡正在跑一輪時，通知先排著、併成一則，空下來再說。
- 變好了只記一行 log，下一則通知裡帶一句。
- 一則通知只列說的當下還壞著的。
- agent 沒收下的通知，一秒後再試。

### 通知裡有什麼

第一行是 `[llm line] <n> new since <時間>`。接著每種狀況一行、之前說過還壞著的、這段期間好了的、每個按鈕一行用法，最後一句：「You may ignore this; the line keeps running. If this is not better in 30 min, the window gets a letter.」

只寫信封上的事：哪一種、幾點起、幾次、幾顆、幾秒、模型名、hook 名、編號。不寫呼叫的內容、上游回的錯誤原文、hook 印的理由。失敗只給分類：unreachable、timeout、too fast、`HTTP <狀態碼>`、other。

自己報的名字（`--from`）只留 ASCII 英文字母、數字與 `. _ / -`，最多 40 個字元；其他字元換成 `?`。

## quiet

```
L llm quiet <多久> [理由] [--from <名字>]
L llm quiet [理由] [--from <名字>]
L llm quiet off [--from <名字>]
```

免打擾期間通知先排著。結束時，期間變壞的還有沒好的才說一則；都好了就不說。

- 多久寫 `90`、`90s`、`10m`、`2h` 或 `1d`，要大於 0、在 9999 年（UTC）之內到點；不然是叫法不對（2），什麼都不變。不寫就一直到 `quiet off`。
- 只記在記憶體：重起就結束。每開關一次記一行 log（誰、到幾點、理由），不寄信。
- 免打擾期間，`llm queue` 第一行多一段 `quiet until <時間>` 或 `quiet`：在 `running … waiting …` 之後、停線那一段之前（沒停線時就在最後；見 [queue.md](../queue.md) 的「llm queue 的每一行」）。

## 寄窗口的信

每封信第一行以 `[llm line]` 開頭，狀態 `PROGRESS`。免打擾不擋這些信。

| 什麼時候 | 寫什麼 |
|---|---|
| 有人按停 | 誰、到幾點或沒寫、理由、等著幾顆、送出中幾顆 |
| 按停後滿 `hold_first`（600 秒）還停著，之後每 `hold_every`（21600 秒） | 同上，加從幾點起 |
| L 起來時線還停著 | 同上 |
| 某種狀況壞滿 `bad_first`（1800 秒），之後每 `bad_every`（7200 秒） | 跟通知同樣的那幾行，以及員工有沒有收到 |
| 掛了一支要內容的 hook | 名字、事件、程式、誰掛的 |

放開停線（`go`，或時間到）不寄信，只記一行 log。

寄不出去的信留在 `L/llm/outbox.json`，最多 50 封（最舊的先丟），每 60 秒再試，重起後也接著試。收件那邊拒收的丟掉，記一行 log。

## notify.json

`L/llm/notify.json` 放「狀況」裡那些門檻，員工可以改。

- 沒有檔或少寫的鍵用預設。
- 改了之後下一次判斷重讀，每改一次記一行 log。
- 讀不了、有不認得的鍵、值不是大於 0 的數（「算好」的值可以是 0）、「算好」的值不低於「變壞」的值：整份用預設，「設定壞了」變壞。

## window.json

```
{"window": "<根>", "hold_first": 600, "hold_every": 21600, "bad_first": 1800, "bad_every": 7200}
```

窗口與寄信的四個數字。員工不改這個檔；架的程式與窗口改。

- 沒有檔或少寫的鍵用上面的預設。沒有 `"window"` 時信只寫進 log。
- 壞了跟 `notify.json` 一樣：整份用預設、不知道窗口是誰，「設定壞了」變壞。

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

- 起來時那封頂替當時該寄的「還停著」；下一封在 `hold_every` 之後。
- 有時間的停，時間在 L 沒跑的期間過了：起來時就放開，記一行 log，不寄信。
- X 自己整個掛了就沒有人說：根 kernel 與窗口看得到它的狀態。
