這份是 agent 規範的支線「用量」：agent 讀 llm 回覆的 usage，記最近一次與累計，`X agent tokens` 印出來，問完一次模型發 llm 事件；細項在檔尾。

# agent：用量

← [agent](readme.md)

llm 回覆的 `"usage"` 見 aos規範/llm 的「回覆可以多帶別的鍵」與 aos規範/llm/kernel 的「回覆帶的 usage」；log 的建議見 aos規範/proc 的 log「子領域的 log」。問模型、「接著本體裡的東西」見主線；內建事件、`tool`、`llm_failed` 見支線 [hook.md](hook.md)。下面的 X 是一隻 agent 的根基。

## agent 讀 usage

llm 回覆的 `"usage"`：agent 讀它。

- 不是物件，或 `in`、`out` 不是 0 以上的整數：當沒帶，不算錯，這則回覆照樣用。
- 別的鍵（例如 `"cached"`、`"calls"`）原樣留著、不看。
- `in` 含不含走快取的那部分不規定，各家自己處理；agent 照 llm 回的數用。
- 沒帶就是不知道：agent 不自己估，不補 0。
- 用量不放進 history 的那一則：`history ls -j`、送給 llm 的 history 都不帶。

## usage 多帶的五個鍵

llm 知道的話可以多帶下面五個鍵，都是 0 以上的整數。不是 0 以上整數的那個鍵當沒帶，這則 usage 照樣用。

- `cache_read`：讀快取的輸入；`cache_write`：寫進快取的輸入；`fresh`：沒走快取的輸入。
- `turns`：這一次裡跟模型來回了幾趟。例如 CLI 轉接的一次，裡面 CLI 自己叫工具，來回好幾趟；Claude Code 是它回的 JSON 頂層的 `num_turns`。
- `ctx`：最後那一趟送進去的整份有多大，就是對話現在多大。`in` 可能是每一趟加起來的（例如 CLI 轉接），比 `ctx` 大好幾倍。

## agent 記 last 與 total

agent 自己記兩樣：

- last：最近一次問模型的 usage，原樣；那一次沒帶就是不知道。
- total：從這隻 agent 第一次起來到現在，問成了幾次（返回碼 0、回覆讀得懂）、其中幾次帶了 usage、`in` 與 `out` 各加起來多少。`cache_read`、`cache_write`、`fresh` 帶了的也各加起來，沒帶的那次不加；一次都沒帶過的不列。別的鍵不加。

兩樣都算主線「接著本體裡的東西」：停了再起接著算。沒有歸零的指令。

## tokens

`X agent tokens`：印兩行。

```
last TAB in TAB out
total TAB 次數 TAB in TAB out
```

不知道的寫 `-`（last 不知道；total 裡一次 usage 都沒有）。有幾次沒帶 usage，多印第三行 `(N calls without usage)`。五個鍵怎麼印、`-j` 見細項。

last 的 `ctx`（沒有 `ctx` 才看 `in`）大約就是現在這份對話有多大；total 是總共花了多少。兩個不要混用。

只有最近一次與累計。跟 aos規範/llm/kernel 的「llm tokens」同一個字，不叫 usage。

## llm 事件

內建事件 `llm`：問完一次模型（返回碼 0、回覆讀得懂）就發。emit 不能發它。

- 事件 JSON：`{"agent", "sec": 花了幾秒（可以有小數）}`。
- 回覆有讀得懂的 usage 就多帶 `"usage"`：原樣；讀不懂的當沒帶，事件也不帶。

`tool`、`llm_failed` 的事件 JSON 也多帶 `"sec"`；`llm_failed` 的 `exit` 是 null（根本沒叫出去）的不帶。

## 每一次的帳不記

每一次的紀錄（帳）規範不定，agent 不自己記：要留的，掛 notify hook 在 `llm`、`tool` 上自己寫。照 aos規範/proc 的 log 的建議，不叫 log、不放 `X/log`。

用 llm kernel 的，那邊本來就有流水帳（見 aos規範/llm/kernel 的「流水帳」）。

## 細項

### tokens

兩行的 out 後面，五個鍵知道的再多印，一樣用 TAB 隔開，不知道的不印：

- `cache read R write W`（兩個都不知道就整欄不印）、`fresh F`。
- last 再多 `turns N`、`ctx N`。

例如：

```
last TAB 242877 TAB 1237 TAB cache read 240326 write 2541 TAB fresh 10 TAB turns 5 TAB ctx 48000
```

`-j`：印一行 JSON `{"last": usage原樣或null, "total": {"calls": N, "known": N, "in": N, "out": N}}`；total 加過 `cache_read`、`cache_write`、`fresh` 的，多帶那幾個鍵。
