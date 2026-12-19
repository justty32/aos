這份是 eca 規範實作檔的主線：每個 CLI 前面套的 `aos-eca-run`、畫面是 tmux 與它的名額、怎麼關、怎麼發現畫面不在了、peek 印的行、話怎麼中途接進正在跑的一輪、預設的時間上限、從 Claude Code 的回覆讀什麼、`--fresh` 旗標。

# eca：實作（CLI 與畫面）

← [實作](readme.md)

這個檔裡的規範都不要求：別的 eca 可以用別的方式留住畫面、選別的數字。補某一條的那一節用那一條的標題。下面的 X 是一隻 eca 的根基。

## CLI 轉接

- env 有 `AOS_ECA_KERNEL` 時，eca-llm 每個 CLI 都起成 `aos-eca-run <cli> -- <argv>`，agy 的 `agy acp` 也一樣（見 aos規範/agent/eca/kernel/impl 的「eca-run」）。沒有這個變數，argv 照舊，也不多起一個行程。
- eca-run 退 75 或 125、而且 stderr 只有一行不空的、以 `eca-run: ` 開頭，才算它自己拒絕、CLI 沒起來。CLI 自己退 75 或 125 不會被當成它。這時 eca-llm 退 1，印 `error: eca-llm: no eca slot: <那一行去掉 "eca-run: ">`，不再試。
- 一輪中途收進別的話、或出了好幾個 result，都是同一個行程，佔一個名額。

## open

- 畫面是一個 tmux session，開在它自己的一台 tmux 伺服器，伺服器的名字就是畫面的名字，不是使用者平常那台。所以標準的 eca 只能跑在有 tmux 的地方：unix，Windows 上則是在 WSL 裡。
- 標準的 eca 跑的 CLI（Claude Code、Codex、pi，還有 Antigravity 的 CLI agy）裡，agy 沒有畫面：它的互動模式接不上 aos 的工具，所以 open 拒絕它。
- 自己動手接上：`tmux -L xxx attach -t xxx`，xxx 是 open 印的名字。`open -a` 在人已經在 tmux 裡時也照接。
- 名字是 `aos-eca-` 接 X 根基的 sha1 前 10 個十六進位字。
- 那台伺服器的前綴鍵是 Ctrl-]，不是 Ctrl-b；狀態列寫 `detach: Ctrl-] d`。
- tmux 給畫面的環境變數是伺服器的，不是 agent 的。所以 open 把 agent 自己的 `AOS_HOME`、`PATH`、`CLAUDE_CONFIG_DIR`、`CODEX_HOME`（agent 沒有的就拿掉）、`AOS_AGENT_SELF`、跟工具拿到的同一個 `AOS_KERNEL` 帶過去。兩個帳號的 kernel 開的畫面，才各自接得上自己帳號的對話。
## 畫面外正在跑時不開

`--wait` 不給秒數時最多等 600 秒。

## 畫面的名額

- open 自己向 eca kernel 送 `take <cli> --how screen`，`--from X` 照 eca-run 同樣的條件帶，沒帶 `--wait` 就加 `--nowait`；eca kernel 連不上不再重試。拒絕的那句引 eca kernel 自己那行，並從 `eca-kernel queue` 列出最多三個佔著的。
- 拿到後，窗格的指令是 `aos-eca-run --adopt <號碼> <key> --how screen <cli> -- <CLI>`，`AOS_ECA_KERNEL` 一起交給窗格。agent 自己那條 `take` 一直開著，等 eca kernel 以 0 結束它（被接手了），最多 10 秒；等不到就關掉它（名額還回去）、關畫面、退 1。
- 拿到名額卻沒交出去（拿到之後才被拒、tmux 起不來）：名額當場還。

## close

close 把那一台 tmux 伺服器整個收掉。被停時也一樣（見「eca 被停」）。之後 close 等 CLI 結束：先等 5 秒，再 SIGTERM 等 3 秒，再 SIGKILL。

## eca 被停

被停時也收掉伺服器，再等 CLI 結束：先等 1.5 秒，再 SIGTERM 等 1.5 秒，再 SIGKILL 等 0.5 秒；都在 kernel 殺掉 agent 之前的 5 秒內。

## 畫面不在了

那台 tmux 伺服器被別的東西關掉，也算畫面不在了。有被畫面擋下而停著的輪時，agent 每秒看一次畫面還在不在；沒有這種輪就不看。
## peek

`peek status` 在第一行之後印 `cli: <CLI 與它的旗標>`、`session: <對話 id，還沒有就 none yet>`、`screen: …`，Claude Code 再多一行 `a2a: on, wait T s` 或 `a2a: off (<原因>)`；agent 的 env 有 `AOS_ECA_KERNEL` 時，最後一行是 `slot: …`。

`slot:` 那行讀 `X/eca/slot`（見 aos規範/agent/eca/kernel/impl 的「X/eca/slot」）；寫它的 eca-run 不在了算 `none`。open 自己在等畫面的名額時不在這行裡。

## 畫面開著時擋掉

畫面 xxx 還在，就是名字叫 xxx 的那台 tmux 伺服器裡有 xxx。

## 中途接進正在跑的一輪

- 只有帶 `AOS_AGENT_SELF` 的 Claude Code、只有提示不是 `/` 開頭的一輪：`claude -p --input-format stream-json --output-format stream-json --verbose --replay-user-messages`，stdin 一直開著。其他的照舊。
- stdin 上每一則是一則 user 訊息，帶自己的 uuid、不帶 `priority`。收進去了：它的 replay，或它的 `command_lifecycle` `started`。答了：在某個 result 的 `user_message_uuids` 裡，或 `command_lifecycle` `completed`。寫進去的每一則都答了才關 stdin。
- 兩邊在 `X/eca/interject/` 碰頭，轉接在這一輪開始時建這個夾。agent 寫 `<id>.json`（`{"text", "from"}`）交出一句；轉接寫進 CLI，收進去時寫 `<id>.taken`；agent 這時把它搬進這一輪。關 stdin 之前轉接先寫 `closed`，再看一次。檔案都先寫別的名字再改名。agent 每 0.2 秒看一次，每次問之前與之後清空這個夾。
- 有好幾個 result：回覆的 text 是它們照順序、用一行空行接起來。

## CLI 轉接的上限

CLI 轉接問一次的預設上限是 10800 秒（三小時）；agent 自己的預設是 300 秒（見 aos規範/agent 的 `impl.md`）。

## usage.jsonl

Claude Code 的那一包用量，是 `claude -p --output-format json` 回的 JSON，或 stream-json 那一輪的每個 `result` 事件；回答本文是它的 `"result"`。一輪有好幾個 result 時，`usage` 從上一個 result 算起，`total_cost_usd` 與 `modelUsage` 從頭算起。

## 轉接回的 usage

Claude Code 回的 `usage.iterations` 只有最後一趟，數它的筆數不是來回幾趟。

有好幾個 result 時，各個數都加起來，`ctx` 用最後一個 result 的。

## 每一輪一段新對話

標準的轉接 eca-llm 用它自己的旗標 `--fresh` 設成這樣。
