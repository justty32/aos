這份是 eca kernel 規範實作檔的支線「eca-run」：`aos-eca-run`，每次起 CLI 前面套的那支；拿名額與拿著、把 CLI 起在 systemd scope 裡、返回碼、訊號、`X/eca/slot`；細項在檔尾。

# kernel：eca-run

← [實作](readme.md)

這個檔裡的規範都不要求：別的起動者可以用自己的方式問 eca kernel。`take`、`adopt`、scope 那行、`AOS_ECA_KERNEL`、「eca kernel 再起時」「eca kernel 連不上時」見規範的主線；`aos-eca.slice`、「怎麼量」見這個夾的 [main.md](main.md)。下面的 K 是 `AOS_ECA_KERNEL` 裡的根基，X 是 `AOS_AGENT_SELF` 裡那隻 agent 的根基。

## eca-run

```
aos-eca-run [--nowait] [--how turn|screen] [--adopt <號碼> <key>] <cli> -- <argv...>
```

把指令 `<argv...>` 當成 `<cli>` 這一種 CLI 來跑，跑著的時候佔 K 的一個名額。它的旗標放在 `<cli>` 前面。

- 沒有 `AOS_ECA_KERNEL` 或是空的：eca-run 直接變成那個指令，同一個行程，不問、不算。
- 不然先在 PATH 找那個指令；找不到或不能跑的，什麼都不問 K（127、126）。
- 它問 `take <cli> --how <how>`；X 有設、不含空白且不超過 256 字（K 拒收更長的名字）時加 `--from X`，有給 `--nowait` 時加 `--nowait`。給了 `--adopt` 就改問 `adopt <號碼> <key>`。
- 拿到名額後把 CLI 起成自己的子行程，送 K scope 那行，等 CLI 結束。stdin、stdout、stderr 與終端機原樣給 CLI：eca-run 不讀也不寫。
- 它自己的字印在 stderr，以 `eca-run: ` 開頭。

## eca kernel 連不上時

CLI 起來之前，eca-run 每秒重試一次 K。連續 30 秒都沒回，就以 125 放棄，CLI 不起。

## eca kernel 再起時

CLI 跑起來之後，K 把連線斷了（K 停了或掛了），CLI 不動。eca-run 每 3 秒問一次 `take <cli> --how <how> --again`（帶 `--from`），直到給了名額，再送一次 scope 那行。

K 以 0 結束這條連線，就是名額被別的連線接走了：eca-run 不再問，它的 CLI 照跑。

## eca-run 的返回碼

| 返回碼 | 意思 |
|---|---|
| CLI 的 | CLI 結束了；被訊號 N 結束時是 128+N |
| 75 | K 說現在不行：它對 `take` 回 1（`--nowait` 而沒名額、stopping、表壞了） |
| 125 | 30 秒連不上 K；K 回 5（被擋、被 drop）或 2；`adopt` 被拒，不管哪一種；eca-run 被叫錯；它自己別的失敗 |
| 126 | 指令不能跑 |
| 127 | 找不到指令 |
| 128+N | 等名額時 eca-run 被訊號 N 結束；什麼都沒起 |

## eca-run 與訊號

- SIGTERM、SIGHUP 轉給 CLI。
- SIGINT、SIGQUIT 只轉別的行程送的。終端機送的已經到了 CLI，因為整個前景組都會收到；Claude Code 會把第二次 Ctrl-C 當成要退出。
- CLI 結束，eca-run 跟著結束。

## 把 CLI 起在 scope 裡

eca-run 把 CLI 起在它自己的一個 systemd scope 裡：

```
systemd-run --user --scope --quiet --collect --slice=aos-eca.slice --unit=aos-eca-<號碼>-<eca-run 的 pid> -- …
```

- systemd-run 與 CLI 之間夾一小段 sh：告訴 eca-run CLI 已經在 scope 裡，並把真的 stderr 還給 CLI；systemd-run 自己的字丟掉。
- 環境裡沒有 `XDG_RUNTIME_DIR` 時，eca-run 給 systemd-run `/run/user/<uid>`；CLI 拿不到。
- 這些時候沒有 scope：沒有 `systemd-run`、systemd-run 失敗或 10 秒內沒說話、Windows 的程式（檔頭是 `MZ`）。這時 CLI 不放 scope 直接起，這個名額不量。

## X/eca/slot

X 是一個夾時，eca-run 寫 `X/eca/slot`，一行 JSON，經暫存檔再改名。它結束時刪掉，只在那個檔還是它自己的時候刪。

| 鍵 | 是什麼 |
|---|---|
| `"state"` | `waiting` 或 `held` |
| `"number"` | 名額的號碼；在等時是 null |
| `"since"` | 這個狀態開始的 unix 秒；`take --again` 換了號碼也不變 |
| `"cli"`、`"how"`、`"kernel"` | 給的那些，與 K |
| `"pid"`、`"start"` | eca-run 的 pid 與開始時間，用來認出死掉的 eca-run 留下的檔 |

等了 10 秒，eca-run 在 X 的 log 記一行（X 有 log 時）。

## 細項

### eca-run

例如一輪與一個畫面的 CLI：

```
aos-eca-run claude -- claude -p …
aos-eca-run --adopt 12 3f9a0c1d2e4b5a69 --how screen claude -- claude …
```

### X/eca/slot

例如：

```
{"state": "held", "number": 12, "since": 1766136600.123, "cli": "claude", "how": "turn", "kernel": "/home/u/aos/run/root/kernel/procs/eca-kernel", "pid": 4242, "start": "48211934"}
```
