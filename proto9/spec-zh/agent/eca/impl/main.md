這份是 eca 規範實作檔的主線：每個 CLI 前面的 `aos-eca-run`、當成 tmux session 的畫面和它的名額、關畫面與發現它不在了、peek 的各行、訊息怎麼接進正在跑的一輪、預設的時間上限、從 Claude Code 的回覆讀什麼，還有 `--fresh` 旗標。

# eca：實作（CLI 與畫面）

← [implementation](readme.md)

這裡沒有一條是規範硬要的：別的 eca 可以用別的方式放畫面，也可以選別的數字。補上某一條的段落，標題就是那一條的標題。下面的 X 是一個 eca 的根基。

## CLI 轉接

- 標準轉接把 eca kernel 當成自己的旗標 `--eca-kernel <K>`（K 的根，絕對路徑），設在 llm 那行：`aos req X agent llm set "$AOS_HOME/bin/aos-eca-llm" claude --eca-kernel <K> --model sonnet`。有這個旗標時，eca-llm 把每個 CLI 都用 `aos-eca-run --eca-kernel <K> <cli> -- <argv>` 起，agy 的 `agy acp` 也一樣（見 aos規範/agent/eca/kernel/impl 的「eca-run」）。沒有這旗標，argv 照舊，也不會多起任何程式。
- eca-run 拒絕、CLI 根本沒起來，是指它返回 75 或 125，而且 stderr 是一行不空、以 `eca-run: ` 開頭的字。CLI 自己返回 75 或 125 時，絕不當成這種情況。這時 eca-llm 返回 1，印 `error: eca-llm: no eca slot: <that line without "eca-run: ">`，也不再試。
- 中途接訊息、或給出好幾個結果的一輪，只是一個程式，只佔一個名額。

## open

- 畫面是一個 tmux session，放在自己的 tmux server 上，用畫面的名字命名，不是使用者平常用的那個 server。所以標準 eca 只能在有 tmux 的地方跑：unix，還有 Windows 的 WSL 裡。
- 標準 eca 跑的 CLI 有 Claude Code、Codex、pi 和 agy（Antigravity CLI），其中 agy 沒有畫面：它的互動模式不能用 aos 的工具，所以 open 拒絕它。
- 要手動接上去：`tmux -L xxx attach -t xxx`，xxx 是 open 印出來的名字。人已經在 tmux 裡時，`open -a` 也照樣接上。
- 名字是 `aos-eca-` 加 X 的根基的 sha1 前 10 個十六進位字。
- 在那個 server 上，前綴鍵是 Ctrl-]，不是 Ctrl-b，狀態列寫 `detach: Ctrl-] d`。
- tmux 給畫面的是它自己 server 的 env，不是 agent 的。所以 open 會傳 agent 自己的 `AOS_HOME`、`PATH`、`CLAUDE_CONFIG_DIR` 和 `CODEX_HOME`（agent 沒有的就 unset）、`AOS_AGENT_SELF`，還有它的工具拿到的 `AOS_KERNEL`。兩個帳號的 kernel 各自開的畫面，各自連到自己帳號的對話。

## 畫面外正在跑時不開

`--wait` 不給秒數時，最多等 600 秒。

## 畫面的名額

- open 自己向 eca kernel 要 `take <cli> --how screen`，`--from X` 的條件跟 eca-run 一樣，沒給 `--wait` 就加 `--nowait`；連不上 eca kernel 就不再試。被拒時，引用 eca kernel 自己的那一行，並從 `eca-kernel queue` 列出最多三個佔著的。
- 之後 pane 的命令是 `aos-eca-run --eca-kernel <K> --adopt <number> <key> --how screen <cli> -- <the CLI>`，K 從 X 的 llm 那行讀（env 裡什麼都不傳）。agent 自己的 `take` 一直開著，直到 eca kernel 用 0（已接手）結束它，最多 10 秒；超過就把它關掉，名額就還回去，關掉畫面，返回 1。
- 名額拿了卻沒交出去（拿了之後被拒、tmux 起不來），馬上還回去。

## close

close 會殺掉畫面整個 tmux server。停也是一樣（見「eca 被停」）。close 接著等 CLI 結束：5 秒，然後 SIGTERM 再 3 秒，然後 SIGKILL。

## eca 被停

停也會殺掉 server，然後等 CLI：1.5 秒，然後 SIGTERM 再 1.5 秒，然後 SIGKILL 再 0.5 秒；全部要在 kernel 殺 agent 之前的那 5 秒內做完。

## 畫面不在了

別的東西把它的 tmux server 關掉時，畫面也算不在了。有一輪被畫面擋著在等的時候，agent 每秒看一次畫面還在不在；沒有這種輪就不看。
## peek

`peek status` 在第一行之後印 `cli: <the CLI and its flags>`、`session: <the conversation id, or none yet>`、`screen: …`，Claude Code 還有 `a2a: on, wait T s` 或 `a2a: off (<why>)`，最後，agent 的 llm 那行指了 eca kernel 時，印 `slot: …`。

`slot:` 那行讀 `X/eca/slot`（見 aos規範/agent/eca/kernel/impl 的「X/eca/slot」）；eca-run 已經不在的檔算 `none`。open 自己等畫面名額的那段不算在裡面。

## 畫面開著時擋掉

名叫 xxx 的 tmux server 裡有 xxx 時，畫面 xxx 就還在。

## 中途接進正在跑的一輪

- 只有帶 `AOS_AGENT_SELF` 的 Claude Code、而且 prompt 不是以 `/` 開頭的那一輪才這樣：`claude -p --input-format stream-json --output-format stream-json --verbose --replay-user-messages`，stdin 一直開著。其他的叫法照舊。
- stdin 上每則訊息是一則 user 訊息，有自己的 uuid，沒有 `priority`。收進去了：它的 replay，或它的 `command_lifecycle` `started`。回完了：在某個 result 的 `user_message_uuids` 裡，或 `command_lifecycle` `completed`。寫進去的訊息全都回完了，stdin 才關。
- 兩邊在 `X/eca/interject/` 碰面，這個夾由轉接在這一輪開始時建。agent 放出 `<id>.json`（`{"text", "from"}`）；轉接把它寫給 CLI，收進去時寫 `<id>.taken`；agent 再把它搬進這一輪。關 stdin 前，轉接先寫 `closed`，再看最後一次。檔都用改名放到位。agent 每 0.2 秒看一次，每次叫之前和之後都清空這個夾。
- 好幾個結果：回覆的文字就是它們的文字，照順序，中間隔一個空行。

## CLI 轉接的上限

叫一次 CLI 轉接的預設上限是 10800 秒（三小時）；agent 自己的預設是 300 秒（見 aos規範/agent 的 `impl.md`）。

## usage.jsonl

Claude Code 的話，含 usage 的回應是 `claude -p --output-format json` 返回的 JSON，或 stream-json 那一輪的每個 `result` 事件；它的答案文字是 `"result"`。一輪有好幾個 result 時，`usage` 算的是上一個 result 以來的，`total_cost_usd` 和 `modelUsage` 算的是從開始以來的。

## 轉接回的 usage

Claude Code 的 `usage.iterations` 只含最後一趟，所以數它的項目數，得不到來回幾趟。

好幾個 result 時，每個數字都加起來，`ctx` 取最後一個 result 的。

## 每一輪一段新對話

標準轉接 eca-llm 用自己的旗標 `--fresh` 來設定它。
