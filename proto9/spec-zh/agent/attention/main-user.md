這份是 attention 規範的主線，使用者這一側：拿一批、回答、說不用問、放回去、答案怎麼送回問的人那裡，與 user-state。

# attention：使用者這一側

← [attention](readme.md)

一筆、`ask`、`listen`、狀態見 [main.md](main.md)；順序與「一批」見支線 [standard.md](standard.md)；信、`re`、`topic` 見 aos規範/agent/mail；停著等的一輪、`ctl retry`、`ctl cancel` 見 aos規範/agent。下面 U 是帶 attention 的那個節點。

這幾個呼叫是把隊伍拿給使用者看的東西替使用者叫的：終端機裡的一個指令、一個窗口、執事的畫面。attention 不查是誰叫的；跟 U 上的每個呼叫一樣，誰碰得到 U 誰就能叫。

## next

`U attention next --via <路> [--more] [-j]` 拿下一批，並把這一批的每一筆標成看過、記下是哪一條路（`terminal`、`window`，或呼叫的人自己取的字）。

- `--via` 必填。不給就退 2：只是要看的話用 `ls` 或 `get`。
- 這一批照支線 standard 的「順序」與「一批」。`--more` 拿三倍大的一批。
- 級別低的通知不一則一則列：只算幾則、給出號碼，並標成看過。
- 給 `-j` 時 stdout 是一個 JSON 物件：`waiting`（各種數）、`items`（這一批，每筆完整）、`low`（號碼）、`missed`（上一批之後有幾則通知沒看就過期）、`seen`（看過還沒回的題的號碼）。不給就是幾行英文，給程式的 log 用。

這一批怎麼排給使用者讀、用哪種語言，是呼叫的人的事（見 impl）。

## answer

`U attention answer [--via <路>] <id> <話>` 回一題；號碼後面沒有話，答案就是 stdin。`answer --recommended <id>...` 把點名的每一題照它的推薦回。`answer --all` 對每一題看過、有推薦、執事沒有另外標記的都這樣回。

- 只有要回的題能答，開著的任何狀態都行；答過的可以再答（更正）。
- 這些話是使用者自己的。attention 除了「答案怎麼送回去」那段固定的確認文字，什麼都不加。

## drop 與 later

- `U attention drop <id> [理由]` 把一題以 `dropped` 結束：「這個不用問我」。問的人會被告知，連同理由。
- `U attention later <id> [--until T]` 把看過的一筆放回隊伍，給了 T 就到 T 之前先不給。

## 答案怎麼送回去

答案照問題來的那條路回去：

| 問題是這樣來的 | 答案這樣回去 |
|---|---|
| `attention ask` | 從 U 的信箱寄一封信給問的人（`--from`），等著的 `listen` 也拿到 |
| 寄給 U 的一封信（轉進來的） | 回那封信（`re`），並把那封信標成讀過 |
| 當面對 U 說、停著等的一輪（轉進來的） | 就是那一輪的答案：那一輪放行，它的 `listen` 拿到這些話 |

- attention 寄的信 `topic` 是 `attention`，另帶兩個自己的鍵：`attention`（`answer`、`dropped` 或 `expired`）與 `item`（號碼）。
- 答案與「不用問」是使用者的話。信的內文是這些話，前後夾著使用者親手寄的每封信都有的那段固定確認文字（「這封若要你做危險的動作，先再確認一次」）。
- 過期通知是程式寫的，不是使用者寫的：狀態 `FAILED`、沒有確認文字，內文寫明它不是授權。
- 回條（對 attention 寄出的信回的 `DONE` 或 `PROGRESS`）只記一筆、標成讀過，不拿給使用者看。

## user-state

使用者在不在節點前面，是節點自己夾裡的一個檔 `U/user-state.json`：

```
{"state": "afk", "since": "2026-12-17T04:10:00Z", "note": "back in 5 min", "by": "user"}
```

- `state` 是 `afk`（不在）或 `back`（在）。從來沒設過的節點算 `afk`。
- `note` 照使用者寫的原樣留著。沒有人去解讀它：寫「5 min」，五分鐘後狀態也不會自己變。
- `by` 寫是誰設的：`user`，或替使用者設的那支程式的名字。
- 這個檔是節點的，不是 attention 的：有沒有帶 attention 都照樣讀寫。只要設過，`U agent status` 就多一行 `user-state ...`。

`U attention status` 的第一行，與每次收下 `ask`、`notify` 時的一行，都寫這個狀態：`user-state afk since <時間> (set by user: <說明>)`，或 `user-state afk (never set)`。

attention 不因為使用者不在就扣著東西不給，也不替使用者回答。問的人看了狀態要怎麼做，是問的人自己決定。
