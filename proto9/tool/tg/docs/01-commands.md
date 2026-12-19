指令、env 檔、state 夾：tg 的命令列與它讀寫的檔。

# tg：指令、env 檔、state 夾

← [tg](../README.md)

## 指令

前面都可以帶 `--env 檔`（預設 `~/.config/aos/tg.env`）與 `--state 夾`（預設 `<AOS_TG_FROM>/kernel/procs/tg/tg`，就是 proc 的 state 夾；proc 還沒起而舊的 `<AOS_TG_FROM>/tg` 在，就用舊的）。

| 指令 | 做什麼 |
|---|---|
| `tg serve [--every S] [--once]` | 在這個行程裡跑橋：每 S 秒（預設 5）看信箱轉到 Telegram，中間長輪詢收字（測試與手動用；平常是 proc，見 [README](../README.md)） |
| `tg inbox [--every S] [--once]`／`tg poll [--once]` | 只做上面的一半（線路的公告由 inbox 那半做） |
| `tg send [--title T] [--long]` | stdin 的字（T 當第一行）發出；超過一千字要 `--long`（4096 照守） |
| `tg setup [--wait S]` | 等（預設 300 秒）有人按 Start，把聊天號碼寫進 env 檔 `AOS_TG_CHAT=`；已有就拒絕 |
| `tg me` | 問機器人是誰（驗權杖），不印權杖 |
| `tg line [--state D] [--user ROOT]` | 印現在的線：`butler`，或 `短名<TAB>根<TAB>since …<TAB>by …` |
| `tg line names [--state D] [--user ROOT]` | 可以接的 agent，一行一個 `短名<TAB>根` |
| `tg line connect NAME [--by user\|butler] [--state D] [--user ROOT]` | 接通；退 0 `connected: 短名 (根)`；退 1 `no agent named …`、`several agents match …`、`not running: …`；退 2 用法錯 |
| `tg line over [--state D]` | 回到管家：`back to the butler` 或 `already on the default line` |

`tg line` 不要 env 檔、權杖、網路，只讀樹裡的檔（管家的工具 `line_connect` 叫它，只給 `--user`）。沒給 `--state` 就用 `--user`（再沒有就 env 檔的 `AOS_TG_FROM`）的預設 state 夾；`--user` 不給時從 state 夾推（`<使用者>/kernel/procs/tg/tg` 或 `<使用者>/tg`）。旗標放在 `connect NAME` 前後都行。

## env 檔

| 鍵 | 意思 |
|---|---|
| `AOS_TG_TOKEN` | 權杖：不印、不進 log、錯誤訊息、子行程、state 檔 |
| `AOS_TG_CHAT` | 唯一聽的聊天（`tg setup` 寫）；別的聊天來的只記一行「ignored」，不記內容 |
| `AOS_TG_FROM` | 使用者節點的根：看它的信箱，信從它寄出 |
| `AOS_TG_TO` | 管家的根（預設線）。沒設或它沒在跑＝沒有管家 |
| `AOS_TG_MNT` | `/list` 看的夾，預設 `~/aos/mnt` |
| `AOS_TG_WAIT` | 別人的信等管家看幾秒，過了才直接轉（預設 300） |
| `AOS_TG_HELD` | `notice`（預設）或 `quiet`：接通時擋下的信，每封給一行〔待看〕，或什麼都不給 |
| `TG_API_BASE` | 只給測試：換掉 `https://api.telegram.org` |

## state 夾

`line.json`（現在的線）、`announced.json`（公告過的線、說過它停了沒）、`offset`、`seen.json`（處理過的信號碼）、`held.json`（擋下的信，重起還在）、`sent.jsonl`（發出的每一則：message_id、信號、種類、寄件人、原信）、`log`、`serve.pid`。proc 的 state 夾是 `<使用者>/kernel/procs/tg/tg`（proc 自己領域的夾）；第一次起、夾裡還沒有這些檔、舊的 `<使用者>/tg` 有 `seen.json`，就把舊夾的這幾個檔抄過來一次（不抄 `serve.pid`，舊夾留著，人確認沒事再手動刪）。先寫暫名再 rename、0600；`log`（proc 跑時每行也印到 stderr，進 `X/log`）過 256 KB、`sent.jsonl` 過 512 KB 砍掉舊的一半。哪個檔壞了、形狀不對都當沒有；serve 自己出錯只記 log、同一種錯在 Telegram 說一次，不會停。同一個 state 夾已有 tg 在跑，serve 不起第二支。`tg-words.json` 與 `letter-head.txt` 開跑時讀一次。

接通時另寫 `<使用者>/agent/mail_copy/skip.json`（`{"from": ["接通那隻的根"]}`，那個夾在才寫），`/over` 刪掉：mail_copy 不再把那隻的信抄給管家。
