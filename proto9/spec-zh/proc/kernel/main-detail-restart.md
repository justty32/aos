這份是 kernel 規範的細項（停了再起）：主線 main-restart.md 幾條的邊角；每一節的標題就是主線那一條的標題。

# kernel：細項（停了再起）

← [kernel](readme.md)

X 是 kernel 的根基，P 是底下一隻 proc 的本體。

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
