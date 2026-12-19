這份是 eca 規範的實作檔，寫標準的 eca 自己的選擇：畫面是 tmux（名字、按鍵、環境變數）、怎麼關、怎麼發現畫面不在了、peek 印的行、話怎麼中途接進正在跑的一輪、預設的時間上限、從 Claude Code 的回覆讀什麼、`--fresh` 旗標、`eca-usage` 怎麼讀畫面、護欄怎麼掛；補某一條的那一節用那一條的標題。

# eca：實作

← [eca](readme.md)

這個檔裡的規範都不要求：別的 eca 可以用別的方式留住畫面、選別的數字。

## open

- 畫面是一個 tmux session，開在它自己的一台 tmux 伺服器，伺服器的名字就是畫面的名字，不是使用者平常那台。所以標準的 eca 只能跑在有 tmux 的地方：unix，Windows 上則是在 WSL 裡。
- 標準的 eca 跑的 CLI（Claude Code、Codex、pi，還有 Antigravity 的 CLI agy）裡，agy 沒有畫面：它的互動模式接不上 aos 的工具，所以 open 拒絕它。
- 自己動手接上：`tmux -L xxx attach -t xxx`，xxx 是 open 印的名字。`open -a` 在人已經在 tmux 裡時也照接。
- 名字是 `aos-eca-` 接 X 根基的 sha1 前 10 個十六進位字。
- 那台伺服器的前綴鍵是 Ctrl-]，不是 Ctrl-b；狀態列寫 `detach: Ctrl-] d`。
- tmux 給畫面的環境變數是伺服器的，不是 agent 的。所以 open 把 agent 自己的 `AOS_HOME`、`PATH`、`CLAUDE_CONFIG_DIR`、`CODEX_HOME`（agent 沒有的就拿掉）、`AOS_AGENT_SELF`、跟工具拿到的同一個 `AOS_KERNEL` 帶過去。兩個帳號的 kernel 開的畫面，才各自接得上自己帳號的對話。

## 畫面外正在跑時不開

`--wait` 不給秒數時最多等 600 秒。

## close

close 把那一台 tmux 伺服器整個收掉。被停時也一樣（見「eca 被停」）。之後 close 等 CLI 結束：先等 5 秒，再 SIGTERM 等 3 秒，再 SIGKILL。

## eca 被停

被停時也收掉伺服器，再等 CLI 結束：先等 1.5 秒，再 SIGTERM 等 1.5 秒，再 SIGKILL 等 0.5 秒；都在 kernel 殺掉 agent 之前的 5 秒內。

## 畫面不在了

那台 tmux 伺服器被別的東西關掉，也算畫面不在了。有被畫面擋下而停著的輪時，agent 每秒看一次畫面還在不在；沒有這種輪就不看。

## peek

`peek status` 在第一行之後印 `cli: <CLI 與它的旗標>`、`session: <對話 id，還沒有就 none yet>`、`screen: …`；Claude Code 再多一行 `a2a: on, wait T s` 或 `a2a: off (<原因>)`。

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

## 叫 eca-usage

- 程式是 `eca-usage` 與它的模組 `ecausage.py`，在 `proto9/lib/agent/eca/claude`；安裝放進 `bin/`，叫 `aos-eca-usage`。
- `-t` 預設 15 秒。

## 只在閒著的畫面上做

- eca-usage 問 `X eca peek status`（最多 20 秒）。問不到就是 X 沒在跑、或不是有畫面的 eca。Claude Code 是 `cli:` 那行第一個字是 `claude`；畫面開著是 `screen:` 那行以 `open` 開頭；eca-a2a 開著是 `a2a:` 那行以 `on` 開頭。
- 它用畫面自己那台 tmux 讀畫面（`capture-pane`，帶跳脫碼）。畫面上有 `esc to interrupt` 就是正在跑一輪。
- 輸入框是最後兩條整行 `─` 之間的行，第一行以 `❯` 開頭，下面那條線底下不空的行最多 3 行。那一行 `❯` 之後除了暗色的提示字沒有字，就是空的。超過一行算有字；其他算看不出來，拒絕。

## 送 /usage

- 用 `send-keys -l` 打 `/usage`，等 1 秒，有一行讀起來是 `❯ /usage`（暗色的字不算）才按 Enter；不是就按 6 個退格把自己打的拿回來。
- 按 Enter 之後每 0.5 秒讀一次畫面（`capture-pane -J`），直到連續兩次讀到的窗一樣。時間到了，有讀到窗就印最後讀到的。最後按 Escape。

## eca-usage 印的

- 有 `N% used` 的一行是一窗。標題是它上面最近一行不空的；那一行也有 `N% used` 時，這一行不算一窗。
- `resets` 是它下面最近一行不空的、以 `Resets` 開頭時，`Resets` 之後到 ` · ` 之前的字。
- 它認的記號（面板的行、`esc to interrupt`、`❯`、`─`）是 Claude Code 現在的樣子；改了的話，eca-usage 會拒絕或回 4，不會亂打字。

## CLI 的每一次起動

Claude Code 上的護欄（護欄）：`eca-guard-hook X`，`PreToolUse` 的 hook，matcher `Bash`，指令是 `test -e X/eca/guard/mode && exec eca-guard-hook X || :`（沒有 mode 檔時不起程式）。

- 畫面：settings 檔裡一律有，接在 steps 的 hook 後面。
- 不在畫面的一輪：只在那次起動時 mode 寫 `log` 或 `block` 才掛。帶 claude：掛進那次起動 claude 的 settings 檔，在 claude 的 hook 前面。不帶 claude：為那次起動做一個只有護欄的 settings 檔，用完就刪。mode `off` 或沒有 mode 檔又不帶 claude：完全沒有 `--settings`。
- 誰受護：在 Claude Code 上跑 CLI 轉接、有 `AOS_AGENT_SELF` 的 agent；mode 檔就是開關，不再問別的。

## 判到的步驟記一行

- 檔：`X/eca/guard/mode`、`X/eca/guard/conf.json`（`{"scratch": [...], "repos": [...]}`；讀不懂用預設，那行多 `conf_error`）、`X/eca/guard/log.jsonl`（過 8 MiB 改名 `log.1.jsonl`；指令只留前 512 字、先遮金鑰）。
- 預設暫存夾：`~/aos/scratch/`、`/tmp/`、`$TMPDIR/`；預設 repo：`~/repo/` 底下。`~` 是 `$HOME`，沒有就用 hook 的 `transcript_path` 裡的家目錄。
- hook 自己的上限 1.8 秒；stdin 過 8 MiB 放行。壞掉的那行 verdict 是 `error`。
- deny 印成 Claude Code 的 JSON（`permissionDecision: deny` 加給模型的一句），退 0。
