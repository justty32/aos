這份是 eca 規範的實作檔，寫標準的 eca 自己的選擇：畫面是 tmux（名字、按鍵、環境變數）、怎麼關、怎麼發現畫面不在了、peek 印的行、預設的時間上限、從 Claude Code 的回覆讀什麼、`--fresh` 旗標、`eca-usage`；補某一條的那一節用那一條的標題。

# eca：實作

← [eca](readme.md)

這個檔裡的規範都不要求：別的 eca 可以用別的方式留住畫面、選別的數字。

## open

- 畫面是一個 tmux session，開在它自己的一台 tmux 伺服器，伺服器的名字就是畫面的名字，不是使用者平常那台。所以標準的 eca 只能跑在有 tmux 的地方：unix，Windows 上則是在 WSL 裡。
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

## CLI 轉接的上限

CLI 轉接問一次的預設上限是 10800 秒（三小時）；agent 自己的預設是 300 秒（見 aos規範/agent 的 `impl.md`）。

## usage.jsonl

Claude Code 的那一包用量，是 `claude -p --output-format json` 回的 JSON；回答本文是它的 `"result"`。

## 轉接回的 usage

Claude Code 回的 `usage.iterations` 只有最後一趟，數它的筆數不是來回幾趟。

## 每一輪一段新對話

標準的轉接 eca-llm 用它自己的旗標 `--fresh` 設成這樣。

## eca-usage

這個還沒有規範。`eca-usage [-t S] X` 從 Claude Code 的 `/usage` 面板讀 Claude 帳號的額度用了多少，不叫模型。

- X 是一隻 Claude Code 的 eca，畫面開著、閒著；最好專門開一隻空的來量。下面任一不成立就拒絕（返回 1，一個鍵都不按）：`X eca peek status` 說是 claude、idle、畫面開著；帶 eca-a2a 時畫面裡沒有正在跑的一輪；畫面上沒有 `esc to interrupt`、輸入框是空的。
- 打 `/usage`，確認輸入框裡就是這幾個字才按 Enter；不是就把自己打的刪回去、返回 1。之後每 0.5 秒讀一次畫面，讀到兩次一樣或過了 `-t` 秒（預設 15）為止，再按 Escape。
- stdout 一行 JSON：`{"at": <unix 秒>, "windows": [{"title", "used_pct", "resets"}]}`。有 `N% used` 的一行是一窗；標題是它上面最近一行不空的；`resets` 取它下面的 `Resets …` 那行，沒有就 null。
- 返回碼：0 讀到；1 拒絕；2 叫法不對；4 已經送了 `/usage` 卻讀不到任何一窗。錯誤是 stderr 一行 `error: `。
- 數字是整個帳號的，別處用的也算進來。它認的記號（面板的行、`esc to interrupt`、輸入框）是 Claude Code 現在的樣子；改了的話，eca-usage 會拒絕或回 4，不會亂打字。
