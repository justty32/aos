這份是 aos kernel 規範：kernel 起 proc、收掉 proc、把現成的 proc 納進來管，記著底下每一隻，停了能再起。

# kernel：kernel 規範

← [proc](../readme.md)

kernel 的領域名是 `kernel`，它是 aos規範/proc 說的「起它的那一方」。`exec` 起一隻 proc，`kill` 收掉；`add`、`rm` 把現成的 proc 納入、移出管理；`ls` 列出；`procs` 把請求轉給底下的 proc。底下每一隻的本體在 `X/kernel/procs/<proc id>`。

exec 起的 proc 停了之後還留著，可以 `start` 再起。kernel 自己停時把還在跑的收掉，再起時叫醒。kernel 也可以起在另一個 kernel 底下。

做 kernel 的人，與要請 kernel 起、收、列 proc 的人要讀。

## 由來

aos規範/proc 把一隻 proc 怎麼起、怎麼收掉、停了怎麼再起，留給起它的那一方的規範寫。kernel 就是一種起它的那一方，這份寫它：用同一組請求起、收、列 proc，記著底下每一隻，停了能再起。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 收請求（含它自己的清單）、exec 與 kill（含 target 一起來就結束、`AOS_KERNEL`、只收絕對路徑）、共通的規矩、`add`、`rm`、`ls`、`procs`、本體放哪 |
| 主線 | [main-restart.md](main-restart.md) | 停了再起：名單與狀態（停了之後留著什麼、狀態、`ls -l`）、再起（`start`、`sleep`、`wake`、kernel 停時與再起時）、收拾（proc 結束時）、多層 kernel（kernel 底下的 kernel） |
| 細項 | [main-detail.md](main-detail.md) | main.md 幾條的邊角，與各指令對各種 proc 的結果（`start`、`wake`、`rm`、`procs`） |
| 細項 | [main-detail-restart.md](main-detail-restart.md) | main-restart.md 幾條的邊角：名單存檔關掉時、再起時舊的還活著、收拾哪些入口、多層 kernel |
| 支線 | [exec.md](exec.md) | exec 的旗標：`--cwd`、`--name`、`--env` |
| 支線 | [log.md](log.md) | log：預設不寫、`exec --log`、起之前開檔、kernel 自己的 log |
| 支線 | [rename.md](rename.md) | `rename`：替底下一隻 proc 改 proc id |
| 支線 | [registry.md](registry.md) | 名單存檔的開關：`X/kernel/conf.json` |
| 支線 | [ls.md](ls.md) | `ls` 分頁（`-c`、`-p`）與 `-j` |
| 支線 | [as-kernel.md](as-kernel.md) | as-kernel：X 這一級多帶一個 kernel 領域，帶了的 agent 也是 kernel |
| 實作 | [impl.md](impl.md) | 規範不要求：exec 等多久、它取的 proc id、標準的 kernel 怎麼收掉 proc、怎麼看舊的行程還活著、一個根基只有一個 kernel、讀不懂的名冊、丟掉繼承來的環境變數 |

六條支線的細項都在各自的檔尾。

會跑的：沒有。實作在夾外，是 `proto9/lib/proc/kernel` 的 kernel。
