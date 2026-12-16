這份是 kernel 規範的細項：主線 main.md 幾條的邊角，與各指令對各種 proc 的結果；每一節的標題就是主線那一條的標題。main-restart.md 的細項在 [main-detail-restart.md](main-detail-restart.md)。

# kernel：細項

← [kernel](readme.md)

X 是 kernel 的根基，P 是底下一隻 proc 的本體。

## 成敗

各指令對底下各種 proc 的結果。`running`、`stopped`、`sleeping` 三欄是 exec 起的，按 kernel 記的狀態分。

| 指令 | `running` | `stopped` | `sleeping` | add 進來的 | 沒有這個 proc id |
|---|---|---|---|---|---|
| `start` | 失敗 | 再起 | 再起 | 失敗 | 失敗 |
| `wake` | 失敗 | 失敗 | 再起 | 失敗 | 失敗 |
| `kill` | 收掉，記 `stopped` | 失敗 | 改記 `stopped` | 叫它停 | 失敗 |
| `sleep` | 收掉，記 `sleeping` | 失敗 | 失敗 | 失敗 | 失敗 |
| `rm` | 拒絕 | 拒絕 | 拒絕 | 拿掉連結 | 失敗 |
| `rm --kill` | 收掉，再刪本體 | 刪本體 | 刪本體 | 拿掉連結，再叫它停 | 失敗 |
| `procs` | 轉過去 | 轉過去，多一行提示 | 轉過去，多一行提示 | 轉過去 | 127 |

- 失敗、拒絕：返回碼非 0，stdout 用英文說明。`start`、`wake`、`kill`、`sleep`、`rm`、`rm --kill` 成功時返回碼 0，stdout 不輸出東西。
- `kill` 睡著的：它已經沒在跑，不用收，只改記 `stopped`。kernel 再起時不再叫醒它。
- `kill` 對 add 進來的：對它發請求 `ctl stop`，最多等 10 秒回覆；它回 0 就回 0。不等它停完，不強制收掉，kernel 也不記它的狀態。送不到或它沒回 0：返回碼非 0，stdout 用英文說明。
- `rm --kill` 收掉 `running` 的，照「kill 先讓它自己停」。
- `rm --kill` 對 add 進來的：先拿掉連結、移出名單，再對它發請求 `ctl stop`，最多等 10 秒回覆。它沒回 0（或沒回完）時返回碼非 0，stdout 用英文說明；它照樣已經移出名單。
- `procs` 照 aos規範/base/req 的「發請求的兩種方式」找那隻的入口，所以只有 `.in`／`.out` 的也轉得過去。
- `procs` 對停著、睡著的：它的入口已經拿掉（見「proc 結束時收拾」），請求送不到，返回碼是叫的那一邊給的 127。kernel 在 stdout 再多印一行英文，說它停著或睡著，要用 `start` 再起。

## exec

- stdout 可以多放內容，只規範最後一行。
- 回完的意思：最後一行是 proc id，接著是收尾（見 aos規範/base/req 的「返回碼與框」）。
- `<target>` 是資料夾時，照 aos規範/base 的「檔名與找法」找 exec 的 metatable，用 kernel 自己 env 裡的 `AOS_MTPP`。
- `AOS_PROC_SELF` 是絕對路徑，由 kernel 決定。它是 kernel 規範自己加的，不是基礎操作 exec 的預設。
- kernel 不給 target argv。target 是夾、被人帶著 `help` 這一個字跑時，不會變成 proc：它印出它怎麼被起，以返回碼 0 結束（見 aos規範/base 的「被跑的夾只收到 help 時只印」）。
- 返回碼 0 的意思是：行程起來了，`exec` 回的時候還活著。不保證 `P/.sock` 已經開好：要對它發請求的，自己等 `P/.sock` 出現，或連不上時再試。`start`、`wake` 也一樣。
- kernel 起 proc 時（`exec`，與 `start`、`wake`、再起時叫醒），env 不帶 `AOS_MT_BUSY`（見 aos規範/base 的「防遞迴」）。
- exec 多帶的旗標：`--cwd`、`--name`、`--env` 見支線 [exec.md](exec.md)，`--log` 見支線 [log.md](log.md)。

## target 一起來就結束

- 多久內結束算一起來就結束，由 kernel 自己定。
- `exec` 起的不算起來，它的本體（P，連同裡面的 log）不留。
- `start`、`wake` 時也一樣：返回碼非 0，stdout 照這條說明，有 `--log` 的照樣附 log 最後幾行（見支線 [log.md](log.md)）。不同的是它還在名單上，本體照留，記 `stopped`；`start` 的說明再加一句：它還留著，可以再 `start`，或用 `rm --kill` 刪。

## AOS_KERNEL

- `start`、`wake` 再起時也帶。
- 跟 `AOS_PROC_SELF` 一樣是 kernel 規範自己加的，不是基礎操作 exec 的預設。

## kill 先讓它自己停

- 怎麼通知它停是實作，例如送 SIGTERM。強制收掉，例如 SIGKILL。沒有訊號的系統（Windows），例如：對它發請求 `ctl stop`；強制收掉用系統結束行程的那個呼叫。
- `sleep`（收法同 `kill`）與「kernel 停時與再起時」收掉還在跑的，也照這條。
- 收的那隻本身也是 kernel 時，5 秒不夠：它停時要先照這條把自己底下的收完，才結束。給它多久是實作，至少要夠它收完底下的再結束；到了還沒結束，才強制收掉。本身也是 kernel 的有兩種：「kernel 底下的 kernel」，與帶了 kernel 領域的 agent（見支線 [as-kernel.md](as-kernel.md)）。
- 返回碼與輸出照「kill」。所以 `kill` 最多要等 5 秒多才回；收的那隻本身也是 kernel 時，照上一點多等。

## 指令不往 stderr 印

這條管的是指令的回覆。kernel 的常駐行程往自己的 stderr 記 log 不違反這條，見 aos規範/proc 的 log「內容從哪來」。

## add 與 rm

只有 `.exec` 的（只能跑、不收請求）不收：返回碼非 0，stdout 用英文說明它不收請求。這種要用 `exec` 起成 proc。

## ls

一次只要一部分，或要每隻的細節時，用 `-c`、`-p`、`-j`，見支線 [ls.md](ls.md)。

## procs

kernel 把 proc 的收尾換成自己的（見 aos規範/base/req 的「返回碼與框」）。

## exec 起的本體就在這裡

底下實際放在哪是實作，規範不綁死。例如直接住在這個資料夾；有 FUSE 時，也可以直接接到 `/proc/<PID>`。
