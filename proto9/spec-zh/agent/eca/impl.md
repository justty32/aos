這份是 eca 規範的實作檔，寫標準的 eca 自己的選擇：畫面是 tmux、預設的時間上限、從 Claude Code 的回覆讀什麼、`--fresh` 旗標；補某一條的那一節用那一條的標題。

# eca：實作

← [eca](readme.md)

這個檔裡的規範都不要求：別的 eca 可以用別的方式留住畫面、選別的數字。

## open

- 畫面是一個 tmux session，開在它自己的一台 tmux 伺服器，伺服器的名字就是畫面的名字，不是使用者平常那台。所以標準的 eca 只能跑在有 tmux 的地方：unix，Windows 上則是在 WSL 裡。
- 自己動手接上：`tmux -L xxx attach -t xxx`，xxx 是 open 印的名字。`open -a` 在人已經在 tmux 裡時也照接。

## 畫面外正在跑時不開

`--wait` 不給秒數時最多等 600 秒。

## close

close 把那一台 tmux 伺服器整個收掉。被停時也一樣（見「eca 被停」）。

## 畫面不在了

那台 tmux 伺服器被別的東西關掉，也算畫面不在了。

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
