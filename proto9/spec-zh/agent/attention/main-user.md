這份是 attention 規範「使用者這一側」的主檔：取一批、回答、丟掉、往後擱、答案怎麼送回問的人，以及 user-state。

# attention：使用者這一側

← [attention](readme.md)

項目、`ask`、`listen`、各種狀態：見 [main.md](main.md)。「順序」和「一批」：見支線 [standard.md](standard.md)。信、`re`、`topic`：見 aos規範/agent/mail。擱著的輪、`ctl retry`、`ctl cancel`：見 aos規範/agent。下文中，U 是帶著 attention 的節點。

這些呼叫是替使用者做的，由顯示佇列的東西發出：終端指令、視窗、管家的畫面。attention 不查是誰呼叫；和 U 上的每個呼叫一樣，它們屬於能碰到 U 的人。

## next

`U attention next --via <way> [--more] [-j]` 取下一批，並把批裡每個項目標成已顯示，同時記下方式（`terminal`、`window`，或叫的人自選的任何字）。

- `--via` 必填。沒有它的呼叫返回碼為 2：只想看，用 `ls` 或 `get`。
- 這一批依照支線 standard 裡的「順序」和「一批」。`--more` 取三倍大的一批。
- 低優先的通知不一個個列出：只數數、給出它們的 id，並標成已顯示。
- 加 `-j` 時，stdout 是一個 JSON 物件：`waiting`（數量）、`items`（這一批，每個項目完整）、`low`（id）、`missed`（自上一批以來，有幾則通知沒被看到就過期）、`seen`（先前已顯示、仍未回答的 ask 的 id）。不加時，stdout 是給程式 log 用的英文純文字行。

這一批給使用者看時怎麼排、用什麼語言，是叫的人的事（見 impl）。

## answer

`U attention answer [--via <way>] <id> <words>` 回答一個 ask；id 後沒有字時，答案從 stdin 讀。`answer --recommended <id>...` 用推薦的選項鍵回答每個指名的 ask。`answer --all` 對每個已顯示、有推薦、且沒有管家留下標記的 ask 這樣做。

- 只有 ask 能被回答，任何開著的狀態都行；已回答的，可以再回答一次（更正）。
- 這些字是使用者自己的。attention 除了「答案怎麼送回去」裡固定的確認文字外，不額外加任何東西。

## drop 與 later

- `U attention drop <id> [reason]` 把一個 ask 結束為 `dropped`：「別再問我這件事」。問的人會收到通知，附上理由。
- `U attention later <id> [--until T]` 把一個已顯示的項目放回佇列，給了 T 就藏到 T 為止。

## 答案怎麼送回去

答案會依問題來的方式送回去：

| 問題是怎麼來的 | 答案怎麼送回 |
|---|---|
| `attention ask` | 從 U 的信箱寄一封信給問的人（`--from`），也交給正在等的 `listen` |
| 寄給 U 的信（已轉交） | 回覆那封信（`re`），然後標成已讀 |
| 擱在 U 上的口頭輪（已轉交） | 那一輪的答案：該輪被放開，它的 `listen` 拿到這些字 |

- attention 寄出的信帶 `topic` `attention`，還有它自己的兩個鍵：`attention`（`answer`、`dropped` 或 `expired`）和 `item`（id）。
- 答案和丟掉都是使用者的話。信的內文，是使用者寫的每封信都帶著的固定確認頭和尾之間的字（「如果這是要求危險動作，先再確認一次」）。
- 過期通知是程式寫的，不是使用者寫的：狀態 `FAILED`，沒有確認文字，內文說它不是授權。
- 回條（對 attention 寄出的信，回的 `DONE` 或 `PROGRESS`）會被計數、標成已讀，不顯示給使用者。

## user-state

使用者在不在節點上，是節點自己夾裡的一個檔 `U/user-state.json`：

```
{"state": "afk", "since": "2026-12-17T04:10:00Z", "note": "back in 5 min", "by": "user"}
```

- `state` 是 `afk`（離開）或 `back`（回來）。狀態從沒設過的節點，是 `afk`。
- `note` 照使用者寫的原樣保存。沒有人解析它：「5 分鐘」不會在五分鐘後改變狀態。
- `by` 記誰設的：`user`，或替使用者設的程式的名字。
- 這個檔屬於節點，不屬於 attention：不管有沒有帶著 attention，都會讀和寫。`U agent status` 一旦設過，就會把它顯示成一行 `user-state ...`。

`U attention status` 的第一行，以及每個被接受的 `ask` 和 `notify` 的一行，會給出狀態：`user-state afk since <time> (set by user: <note>)`，或 `user-state afk (never set)`。

使用者離開，attention 不會把項目扣住，也不替使用者回答。問的人怎麼用這個狀態，是問的人自己的選擇。
