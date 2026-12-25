lessons-1225：每隻 eca 的 CLI 有自己的暫存夾（TMPDIR）；aos-top 不再把沒人報的用量印成 0，並標出不排名額的 eca；手冊、help、mail show 的幾處補齊。

# 13 隻 eca 跑了一天之後的五件事（2026-12-25）

來源：一隻帶 13 隻 eca 工作一天的 agent 的回報（它讀的是 2f47aaf68，沒有重跑）。依據：他的原話「走正規調查流程找bug，找到一個就派一個去修」。

## 1. 暫存夾

- 起因：兩隻 eca 都寫 `/tmp/ed.py`，一隻跑到另一隻的程式。
- 做法：eca 起 CLI（畫面上、畫面外）時給 `TMPDIR=/tmp/aos-eca-<10 位>`，名字跟它的畫面同一個。規則寫在 `spec/agent/eca/impl/line.md`「The CLI's temp folder」。
- 放 `/tmp` 不放 eca 自己的夾：socket 的路徑最多 107 bytes，深的 agent 光自己的路徑就快用完。
- 人設的 `TMPDIR` 優先（llm 行的 `--env`、`kernel exec --env`）。例外：從某隻 eca 的 CLI 裡起的樹，會把那隻的夾傳給整棵樹，這種認得出來，換掉。
- 清：起 CLI 之前，把十天沒讀、沒寫、沒改的清掉（systemd-tmpfiles 對 `/tmp` 的年齡）。還有行程用著這夾就一樣都不刪。agent 停時只拿走空的夾：停了再起，對話還接著，裡面的檔名還會用到。
- 真的 Claude Code（haiku）看過：它自己的 `claude-<uid>/`（背景工作的輸出、scratchpad）跟著搬進來；收件口的 socket 在 `/run/user/<uid>/cc-socks/`，不受影響；.NET 的 MCP server 會在 `TMPDIR` 開 socket。codex、pi 只看文件與原始碼；agy 的文件沒寫。

## 2. 其他

- `aos-top`：有呼叫、但沒有一次報用量時，IN、OUT 印 `-`。`-q` 時 llm 行沒有 `--eca-kernel` 的 eca，AGENT 欄後面加 `(no slots)`；`-j` 是 `"eca_slots": false`。
- `timer add`、沒給字的 `compact`、`mail send` 會把 stdin 讀到底：手冊例子加 `< /dev/null`，help 也說。`say`、`ask`、`goal set` 有給字就不讀。
- `aos help X agent mail` 的 `send` 列出 `--topic`、`--keep`、`-j`。
- `mail show` 在 `at:` 後多一行 `at local:`，寫法同 `timer ls`；存的信與 `-j` 不變。`mail ls` 的時間仍是 UTC，沒改。

## 沒做：`mail send --to` 一次寄多位

要做的話：一位一封，各拿自己的號碼（`re` 才對得回去），stdout 一行一位。要先定的是寄到一半失敗怎麼答：已送到的收不回來，所以得逐位說成敗，有一位失敗就退非 0，呼叫的人只重寄失敗的那幾位。現在用 shell 迴圈就能做到同樣的事。

## 驗證

- 裝在 bf6fdb9e2 上，全過：eca-line 188、mail 54、ns-box 233、top 68；eca-guard、eca-screen-seam、eca-yield、eca-yield-more、eca-cap；misc 的 eca-*、a2a-*、agy-join、help-words、mail-*、timer*、watch、fork、self-fork、src-merge。裝在 eb9a1186f 上：fit 2500、eca-relay、eca-clear、agent-cli、compact-hold、agent-save。
- 新加的測試在 HEAD 上不過：eca-line 14、mail 3、top 3、ns-box 3。
- 沒驗到：eca-mem、eca-mem-notice、eca-total 要真的 cgroup 的那半，還有 eca-cap 的一項：這條線一律在記憶體上限底下跑，它們會自己跳過。
