這份是注意事項規範裡使用者這一側的主檔：怎麼拿一批項目、回答、拒絕、延後，答案怎麼送回提問的人，以及使用者狀態。

# attention：使用者這一側

← [attention](readme.md)

項目、`ask`、`listen` 和各種狀態見 [main.md](main.md)。順序和「一批」見支線 [standard.md](standard.md)。信、`re`、`topic` 見 aos規範/agent/mail。擱著的輪、`ctl retry`、`ctl cancel` 見 aos規範/agent。接下來，U 是帶有 attention 的節點。

顯示佇列的介面會替使用者叫這些操作，可以是終端機指令、視窗或管家的畫面。attention 不檢查是誰叫的；跟 U 上的其他操作一樣，能連到 U 的人就能叫。

## next

`U attention next --via <way> [--more] [-j]` 拿出下一批，把這批的每個項目都標成已顯示，並記下顯示方式（`terminal`、`window`，或叫的人選的任何字）。

- 一定要給 `--via`。沒給就以返回碼 2 結束；只想看看就用 `ls` 或 `get`。
- 這一批照標準支線的「順序」和「一批」來取。`--more` 會拿平常 3 倍大的批次。
- 低優先的通知不逐筆列出，只算總數、列出 ID，並標成已顯示。
- 有 `-j` 時，stdout 會輸出一個 JSON 物件：`waiting`（各項計數）、`items`（這一批，每個項目都完整列出）、`low`（ID）、`missed`（從上一批到現在，還沒顯示就過期的通知有幾則）、`seen`（之前顯示過但還沒回答的提問 ID）。沒加這個旗標，就輸出幾行簡單的英文，供程式寫進 log。

這一批要怎麼排給使用者看、要用哪種語言，都由叫的人決定（見實作）。

## answer

`U attention answer [--via <way>] <id> <words>` 回答一個提問；如果 ID 後面沒有文字，就從 stdin 讀答案。`answer --recommended <id>...` 用各自的建議鍵回答每個指定的提問。`answer --all` 也這樣回答所有已顯示、有建議而且沒有管家標記的提問。

- 只有提問能回答，不管它在哪一種開放狀態都可以；答過的也能再答一次，改正先前的答案。
- 回答是使用者自己的話。除了「答案怎麼送回去」裡提到的固定確認文字，attention 不會加任何內容。

## drop 與 later

- `U attention drop <id> [reason]` 把提問設為 `dropped`，就此結束，意思是「別問我這個」。提問的人會收到通知，原因也會一起送過去。
- `U attention later <id> [--until T]` 把已顯示的項目放回佇列；如果有給 T，就先藏到 T 為止。

## 答案怎麼送回去

問題怎麼送來，答案就怎麼送回提問的人：

| 問題怎麼送來 | 答案怎麼送回去 |
|---|---|
| `attention ask` | 從 U 的信箱寄信給提問的人（`--from`），也把答案送給等著的 `listen` |
| 寄給 U 的信（轉進來的） | 回覆那封信（`re`），再把原信標成已讀 |
| 擱在 U 上的一輪口頭對話（轉進來的） | 當作那一輪的回答：解除擱置，讓那一輪的 `listen` 收到回答文字 |

- attention 寄出的信會把 `topic` 設成 `attention`，還會帶兩個自己的鍵：`attention`（`answer`、`dropped` 或 `expired`）和 `item`（項目的 ID）。
- 回答和拒絕都是使用者自己的話。每封使用者打的信，開頭和結尾都有固定的確認文字（「如果這封信要求做危險的事，請先再確認一次」），信的正文就是夾在中間的原話。
- 過期通知是程式寫的，不是使用者寫的：標題以 `FAILED: ` 開頭，不加確認文字，正文會說這不是授權。
- 回執（回覆 attention 寄出的信，且標題用字是 `DONE` 或 `PROGRESS`；見 [as-attention.md](as-attention.md) 的「信會轉進來」）會計入總數、標成已讀，不會顯示給使用者。

## user-state

使用者在不在節點上，記在節點自己夾裡的一個檔：`U/user-state.json`。

```
{"state": "afk", "since": "2026-12-17T04:10:00Z", "note": "back in 5 min", "by": "user"}
```

- `state` 是 `afk`（離開）或 `back`。從沒設過狀態的節點是 `afk`。
- `note` 照使用者寫的原樣保留。沒有人會解析它：「5 分鐘」不會讓狀態在 5 分鐘後改變。
- `by` 記的是誰設的：`user`，或替使用者設定的程式名稱。
- 這個檔屬於節點，不屬於 attention：不管節點有沒有帶 attention，都會讀寫這個檔。只要設過狀態，`U agent status` 就會顯示一行 `user-state ...`。

`U attention status` 的第一行會顯示狀態，每次接受 `ask` 或 `notify` 時也會顯示一行：`user-state afk since <time> (set by user: <note>)`，或 `user-state afk (never set)`。

attention 不會因為使用者不在就扣住項目，也不會替使用者回答。要怎麼看待這個狀態，由提問的人自己決定。
