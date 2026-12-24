`aos-blueprint destroy` 拿掉什麼、留什麼，和 `--force`。

← [README](../README.md)

## destroy

只認藍圖列的，不動 `<root>`，不送目標與信。

- **kernel 有共用清單**：底下的 proc 跟別的一樣算藍圖的（12-24 之前 `destroy` 會留著它）。
- **是不是藍圖的**：同 id、`kind=exec`、同 target、cwd、`env` 名字、`log`、`args`、`ns` 清單（比法見 [02](02-how-it-works.md)）；`kernel add` 進來的、其他不同的，印 `differs <x>: …`、留著，底下不看。名單沒有、夾在：`differs … a folder the kernel does not list`；兩邊都沒有：`not there <rm 那行>`。
- **後序**：最後列的先拿，一層一層，holder 的子先於它自己；只往「在跑」的 holder 下去（停著或睡著的 kernel 答不了 `kernel ls -j`）。
- **空才拿**：拿 `<x>` 之前最後一刻 `os.listdir(<x>/kernel/procs)` 必須空（使用者另加的 proc、連結、別的殘留都算）；不空：在跑的印 `differs <x>: holds a, b`，停著的印 `differs <x>: stopped with procs under it`，`<x>` 與它上面的 holder 都留著（`--force` 不同，見下）。空的（含沒有 `kernel/procs`）才 `kernel rm --kill <id>`，印 `done <那行>`。
- **呼叫的人**：`AOS_PROC_SELF` 或 `AOS_AGENT_SELF` 在 `<x>` 底下（或就是它）：留著，`differs <x>: the caller runs under it`。
- **src() 夾**：只在沒有任何 proc 被留下時處理；跟藍圖會寫的一模一樣才 `rm -r`（`done rm -r <夾>`），不在是 `not there rm -r <夾>`，被改過是 `differs <夾>`（連同哪些路徑）、留著。有 proc 留著就印一行 `differs <--src>: not looked at, a proc was kept`。
- **退出碼**：0 列的都不在了；1 有東西留下、或某個請求失敗；2 用法、藍圖、檢查（`bin/aos`、根的 kernel 在跑、有 `src()` 就要 `--src`）不對，一個都沒做。再拿一次只印 `not there`、退 0。
- **限度**：同 id、target、cwd、`env` 名字、`log`、`args`、清單的手動 proc 分不出來，會被拿掉；`listdir` 到 `rm` 之間才起的 proc 會一起沒了。

## --force

只給 `destroy`。是藍圖的那隻，即使 kernel 裡還有藍圖沒列的，或停著／睡著而底下有 proc，也 `kernel rm --kill`。

- **一起走的**：holder 走，它底下的全部跟著走，名單沒有的夾、跟藍圖不一樣的也是；要留下，只有上面沒有任何被拿掉的 holder 的位置才行。它 `kernel/procs` 裡剩下的全部；那行尾巴列名字：`done aos req K kernel rm --kill team (with: mine)`。在跑的 holder，藍圖的子還是先一隻隻拿（最後列的先）；停著的不往下看、整個走。`kernel add` 進來的只拿掉連結，指到的那隻照跑。
- **子被留下、holder 走了**：子和藍圖不一樣時先印 `differs`，holder 拿掉時它仍一起走，也不再算「留下」。
- **照樣留著**（上面沒有被拿掉的 holder 時）：列在藍圖那個位置、但和藍圖不一樣的（`kernel add`、target、cwd、`env`、`log`、`args`、清單）、呼叫的人在底下的、kernel 名單沒有的夾。改過的 `src()` 夾不在 proc 樹裡，一律留著。
