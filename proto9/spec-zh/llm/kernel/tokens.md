這份是 llm kernel 的支線「用量」：只記不擋；回覆多帶的 `"usage"`、流水帳 `L/llm/ledger/`、`llm tokens` 加總；細項在檔尾。

# kernel：用量

← [kernel](readme.md)

`llm call`、`--from`、返回碼見主線；log 見 aos規範/proc。下面的 L 是 llm kernel 的根基。

## 回覆帶的 usage

`llm call` 的回覆可以多帶 `"usage": {"in": N, "out": N}`：這次送進去與吐出來的 token 數。

- 上游沒給就不帶這個鍵。
- 可以再多帶別的鍵，例如 `"cached"`。

## 流水帳

每次 `llm call` 結束（回了、沒問成、呼叫的人斷線），往 `L/llm/ledger/<日期>` 加一行 JSON。L 自己判叫法不對（返回碼 2）的不記；送出去了、後面回 2 的照記。日期是 UTC 的 `YYYY-MM-DD`，一天一檔。

```
{"t": 時間, "from": 報的名字, "preset": preset名字或null, "model": 模型名字, "in": N, "out": N, "sec": 花了幾秒, "rc": 返回碼}
```

只加不改。不記對話內容、不記金鑰。

## llm tokens

```
llm tokens [--day <YYYY-MM-DD>]
```

印那一天（不給是今天，UTC）的加總，一行一組：

```
模型名字 TAB 報的名字 TAB 次數 TAB in TAB out
```

最後一行 `total TAB - TAB 次數 TAB in TAB out`。加總每次從流水帳算，不另外存。

## 用量只記不擋

用了多少都照送，規範不要求 L 因為用量拒絕誰；實作要拿用量來擋也可以（怎麼判斷是它自己的事）。

## 細項

### 流水帳

- `"t"` 是這次結束的時間，寫成 `2026-12-07T14:46:38Z`（同 aos規範/proc 的 log「格式」）。
- `"sec"` 從 L 收到這次呼叫算到結束，含 hook 與排隊。
- 沒有用量時 `in`、`out` 是 null。呼叫的人斷線、沒回出去的，`rc` 是 null。
- 流水帳不是 log（見 aos規範/proc 的「log 不當正本」）。
- 舊的檔誰清、留幾天不管，刪掉只是加總變少。

### llm tokens

- 次數是帳裡的行數，沒問成、被擋下的也算一次。
- 帳裡讀不懂的行跳過，在 total 之前多印一行 `(N bad lines skipped)`。
- 沒有用量的次數照算，`in`、`out` 當 0。
- 查用量的子指令叫 `tokens`，沒有 `llm usage`。
