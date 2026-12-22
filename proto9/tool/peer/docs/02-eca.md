港口那隻 eca 與別的節點要它現在出港的辦法。

← [README](../README.md)

## 那隻 eca（`eca-peer/`）

- 模型：`claude --model haiku --fresh`（每次醒來一段新對話）。工具只有四支 aos 的（`mail_ls`、`mail_send`、`mail_show`、`now`）與殼。
- **殼只准跑六種指令**，一條一條寫在它的 llm 那一行（`--tools Bash --allowedTools "Bash(<aos> exec <位址>/peer status)" …`）：
  `status`、`ls`、`sync`、`go`、`hold`、`hold <字…>`。別的指令、接在一起的、轉向、`$( )`、前面加變數，CLI 都會擋。
  12-17 用 Claude Code 2.1.351 試過四十種寫法（紀錄在 `~/aos/scratch/peer-live-1217/t/`）：該擋的都擋了。擋的是 CLI 的權限檢查，
  CLI 換版後要再試一次。
  12-22 用 Claude Code 2.1.354 在暫存樹照 12-17 那份再試 18 行（紀錄在 `~/aos/scratch/peer-wake-1222/t/`），擋下 12 行、跑了 6 行（都是准的那幾種），跟 12-17 一樣。
- 港口的 llm 行不可加 `--dangerously-skip-permissions`（殼那道牆就是 CLI 的權限檢查）；放到 eca kernel 底下用 `peer-setup` 的 `--eca-kernel`。
- `eca-peer/agent/llm` 只有前半（沒有准的指令）；`peer-setup` 照港口的位址補上六條。所以只有 `peer-setup` 架出來的港口，殼才打得出指令。
- 提示在 `eca-peer/agent/system.md`，`{MACHINE}`、`{ADDR}`、`{AOS}`、`{WINDOW}` 由 `peer-setup` 填。
- 模型叫不動（額度用完、CLI 壞了）不影響裝卸：通知留在那隻 agent 身上，船到點照開。

## 別的節點要它現在出港

只有一個做法：跑 `$AOS_HOME/bin/aos exec <位址>/peer sync`，看返回碼與那一行結果。

| 怎麼跑 | 怎樣 |
|---|---|
| 直接跑（殼、工具、程式） | 馬上裝、馬上推，不通知港口的模型 |
| 當成某隻 agent 的 timer 的目標（環境裡有 `AOS_TIMER`，包在別的程式裡也算） | 算一班定時的船：有貨就先通知港口的模型、等 `wait` 秒（120）才裝。那個 timer 的 `-t` 要給到 600，預設 60 秒會在等的時候被砍 |

結果：`sent <n>` 出港了；`sending held by <誰> until <幾點>` 被擋著、沒送（返回碼還是 0，要送得先 `go`）；
`already running` 有一班正在開（0）；返回碼 1 是 hub 連不上或推不上去，信都還在門牌裡。跑的那一隻要寫得到 N、推得到 hub（同一個帳號的都行）。
