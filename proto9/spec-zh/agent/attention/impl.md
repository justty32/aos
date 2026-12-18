這份是 attention 規範的實作檔：我們的 attention 東西放哪、出廠的標準與上限、使用者看到的樣子、定時掃，與 `me` 指令。

# attention：實作

← [attention](readme.md)

這個檔裡的規範都不要求：別的實作可以用別的方式放檔、寫那幾行、把一批拿給人看。

程式在 `$AOS_HOME/lib/agent/attention/`；執事那一側（抄信的 hook、確認文字、翻譯）在 `$AOS_HOME/lib/agent/butler/`。attention 跑在 agent 自己的行程裡，是 agent 的一個插件；兩支 hook 是很小的程式，用 `X attention forward mail|talk` 把收到的事件交回去。

## X/attention 裡的檔

| 檔 | 是什麼 |
|---|---|
| `items/<id>.json` | 一筆：給進來的 JSON、花多少、note、狀態、什麼時候從哪條路拿給人看、答案 |
| `state.json` | 下一個號碼、哪些信與哪幾輪處理過、替執事扣著的信、合計 |
| `ledger/<UTC 日期>.jsonl` | 一件事一行：in、bad、over、shown、answer、receipt、held、screened、proxied、state |
| `standard.json`、`limits.json` | 節點自己的，有的話 |
| `conf.json` | 可以沒有：`butler`（它的根；`null` 是沒有）、`butler_wait`、`copy_per_hour`、`copies`、`translations` |
| `line` | 給殼的提示用的一行：還有幾筆在等，用標準裡的字 |
| `.sock` | 帶著的時候，這個擴充自己的端點 |

號碼是 `u1`、`u2`……，不重複用。結束的各筆留 30 天，帳留 90 天（標準的 `keep_days`）。

## 出廠的標準與上限

程式夾裡的 `standard.json` 不分語言：`"lang": null`、標題 80 欄、圖 76 欄 40 行、內文 12 行、一批 3 題 5 則 500 字、通知留 3 天、字樣是英文。同一夾的 `limits.json` 是起點那幾列，每一列的 `then` 都是 `warn`：節點自己的表沒寫要擋之前，什麼都不擋。

同一夾的 `standard.zh-hant.json` 是給讀繁體中文的人準備好的一份：打開語言那一條（0.6），標記與每一句給使用者看的字都是中文。抄到 `X/attention/standard.json` 再改。

給使用者看的每一句字都在標準的 `words` 與 `marks` 裡，程式裡一句都沒有。agent 讀的（各呼叫的 stdout、log、程式寫的信）是英文。

## 簡體字

`lang-hant` 查的是 `hans-only.txt`：只有簡體中文才用的字的表。出廠這張是手打的一小份；完整的該從字元資料庫產生。

## 使用者看到的樣子

`attention next -j` 把一批當資料給；`attention_show.py` 用標準裡的字把它排出來：一行開頭寫數量，每一筆（號碼、標記、標題、誰送的、內文、圖、選項並標出推薦的、步驟、detail 檔的路徑與大小、原信的號碼），再來是級別低的通知的號碼、看過還沒回的題、怎麼回。別種語言來、沒翻過的一筆只顯示一行：誰、哪一封信或哪一輪。

## me

`$AOS_HOME/bin/aos-me`（下面寫 `me`）是使用者在自己節點上打的指令（`AOS_AGENT_SELF`，或 `me -x <根>`）：

| 打什麼 | 做什麼 |
|---|---|
| `me ls [--more]`、`me ls <id>` | `attention next --via terminal`，排好給人讀；或再看一次某一筆 |
| `me answer ...`、`me drop <id>`、`me later <id>` | attention 的同名呼叫，帶 `--via terminal` |
| `me afk [說明]`、`me back [說明]`（`bak`） | 設 user-state |
| `me leave [HH:MM \| clear]` | 設使用者今天何時會關機離開；`clear` 清空（`none` 同義），不給字是看。不是 attention 的：對 U 的執事（`conf.json` 的 `butler`，沒寫就是 U 底下叫 `butler` 的那一隻）跑執事的 `leave_set`（lib/agent/butler）；`butler` 是 `null` 就說一句、退 1 |
| `me mail send ...` | `agent mail send`，話的前後加上確認文字 |
| 其他 | 原樣交給 `aos req <節點> agent ...` |

節點沒帶 attention 時，`me ls` 改列信箱裡執事寫的、還沒讀的條子。`hu afk|back|bak` 也能設 user-state。

## 定時掃

agent 裡有一條執行緒每 15 秒看一次；每個呼叫如果離上次看超過 2 秒，也先看一次：過了 `--by` 的過期（要回的題會通知問的人）；替執事扣著、時間到了的信與題放進來；在桌上回掉的一輪，結束它那一筆；在信箱裡讀過的原信，把它那一筆標成看過；user-state 變了記一行帳；舊的各筆與帳一天清一次。

## 我們自己的選擇

- 上限表的 `then: wait` 當成 `refuse`：不會為了等人的一天把一個呼叫一直開著。
- `status` 的 `usual answer` 是最近 30 天各種類「拿給人看到回答」的中位數，滿五次才印。
- 抄給執事的那一份帶 `orig`，裡面有這一筆的號碼，執事的翻譯工具才找得到問的人；每小時的煞車是每個問的人 10 份。
- 執事的條子，經這條隊拿給人看過就在信箱裡標成讀過；原信要到回了才標。
- 工具 `user_ask`、`user_notify` 在「收下了」時退 0（[as-attention.md](as-attention.md) 的「工具」）：使用者 12-17 裁的，第一版施工先做成這樣、跟計畫不一樣。
- 沒收拾就被殺掉的節點，它的 `.sock` 會被起它的 kernel 拿掉，所以對它的呼叫退 127，跟停著的一樣。
