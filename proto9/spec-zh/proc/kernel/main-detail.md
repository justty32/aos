這份是 kernel 規範的細項：主線（main.md、main-restart.md）幾條的邊角；每一節的標題就是主線那一條的標題。

# kernel：細項

← [kernel](readme.md)

X 是 kernel 的根基，P 是底下一隻 proc 的本體。

## exec

- stdout 可以多放內容，只規範最後一行。
- 回完的意思：最後一行是 proc id，接著是收尾（見 aos規範/base/req 的「返回碼與框」）。
- `<target>` 是資料夾時，照 aos規範/base 的「檔名與找法」找 exec 的 metatable，用 kernel 自己 env 裡的 `AOS_MTPP`。
- `AOS_PROC_SELF` 是絕對路徑，由 kernel 決定。它是 kernel 規範自己加的，不是基礎操作 exec 的預設。
- kernel 不給 target argv。target 是夾、被人帶著 `help` 這一個字跑時，不會變成 proc：它印出它怎麼被起，以返回碼 0 結束（見 aos規範/base 的「被跑的夾只收到 help 時只印」）。
- kernel 起 proc 時（`exec`，與 `start`、`wake`、再起時叫醒），env 不帶 `AOS_MT_BUSY`（見 aos規範/base 的「防遞迴」）。
- exec 多帶的旗標：`--cwd`、`--name`、`--env` 見支線 [exec.md](exec.md)，`--log` 見支線 [log.md](log.md)。

## target 一起來就結束

- 多久內結束算一起來就結束，由 kernel 自己定。
- 不算起來的，它的本體（P，連同裡面的 log）不留。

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

## 停了之後留著

名單存檔關掉時（見支線 [registry.md](registry.md)）：名單只在 kernel 這次跑著時留著。kernel 再起後不認得它：`ls` 不列，`start`、`rm --kill` 都找不到它。本體夾照留在碟上，kernel 不碰。

## 名單與狀態存在哪

名單存檔關掉時（見支線 [registry.md](registry.md)）：名單與狀態只放在 kernel 的記憶體裡，不寫檔、不讀檔。

## kernel 停時與再起時

名單上還記 `running` 的（上次沒來得及收），kernel 再起時也跟記 `sleeping` 的一起照樣起。

照樣起之前，先確認那隻舊的不在了：

- 同一個根基上舊的還活著，就不起第二隻，也不收掉舊的。那一步算失敗：記 `sleeping`，kernel 的 log 記一句英文。
- 之後對它 `start`、`wake`，舊的還活著時一樣失敗：返回碼非 0，stdout 用英文說明。
- 怎麼確認舊的在不在是實作。

名單存檔關掉時（見支線 [registry.md](registry.md)）：

- kernel 再起時不認得以前的 proc，一隻也不叫醒；記 `sleeping` 的、還記 `running` 的都一樣。它們的本體夾照留著，kernel 不碰。
- kernel 被 `kill -9` 之類沒來得及收就死了，它起的 proc 還活著的，kernel 再起後也不認得、管不到：不收、不 kill，`ls` 不列。要人自己去停。

## proc 結束時收拾

哪些算結束：自己停的、被 `kill` 或 `sleep` 收掉的、kernel 停時收掉的、當掉的、被別人強制收掉的（例如 SIGKILL）。

拿掉的入口是這些，只看這兩層：

```
P/.sock          P/.in          P/.out
P/<名字>.sock    P/<名字>.in    P/<名字>.out
P/<名字>/.sock   P/<名字>/.in   P/<名字>/.out
```

- `P/kernel/procs` 底下的（它起的 proc 的）不碰。
- 領域自己的狀態檔（例如 `P/<領域>/status`）kernel 不拿：誰寫的誰收。正常停時它自己拿掉；被 SIGKILL 之類留下的不管。`P/state` 不在，就別信領域的狀態檔。
- 時機：proc 是 kernel 起的子行程，結束時 kernel 馬上知道。
- `kill`、`sleep` 照「kill 先讓它自己停」等它結束（最多 5 秒；本身也是 kernel 的多等）再收拾，收拾完才回。

## kernel 自己沒來得及收就死了

「kernel 停時與再起時」的細項說的照樣起還記 `running` 的那幾隻，是起，不是收拾。

## kernel 底下的 kernel

- 起它的也可以是帶了 kernel 領域的 agent（見支線 [as-kernel.md](as-kernel.md)）。
- 它的 log 由起它的那一方照 `--log` 開好、接好（見支線 [log.md](log.md)）；沒給就沒有，它自己不另開。
- 它自己的名單存檔關掉時（見支線 [registry.md](registry.md)）：被上一層 `start`、`wake` 時，它不認得以前的 proc，底下的一隻也不醒。一層層往下就斷在它這裡。
