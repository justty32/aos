這份是標準 eca kernel 實作檔的「eca-run」支線：`aos-eca-run`，擺在每次 CLI 起動前面的程式；拿到並留著一個 slot、把 CLI 起在 systemd scope 裡、返回碼、訊號，還有 `X/eca/slot`；細項在最後。

# kernel：eca-run

← [implementation](readme.md)

這裡沒有一條是規範要求的：別的起動程式可以用自己的方式問 eca kernel。`take`、`adopt`、scope 那一行、「問哪一隻 eca kernel」、「eca kernel 再起時」、「eca kernel 連不上時」：見規範的主線。`aos-eca.slice`、「怎麼量」：見本夾的 [main.md](main.md)。下面的 K 是 `--eca-kernel` 給的根基，X 是 `AOS_AGENT_SELF` 裡 agent 的根基。

## eca-run

```
aos-eca-run [--eca-kernel <K>] [--nowait] [--how turn|screen] [--adopt <number> <key>] <cli> -- <argv...>
```

把 `<argv...>` 這個指令當成 `<cli>` 這一種 CLI 來跑，跑的時候抓著 K 的一個 slot。它的旗標都放在 `<cli>` 前面。

- 沒有 `--eca-kernel` 時，eca-run 就在同一個 process 裡變成那個指令本身：不問、也不算任何東西。
- 有的話，它先在 PATH 上找這個指令；找不到或不能跑的，就什麼都不問 K（127、126）。
- 它問 `take <cli> --how <how>`；X 有設、沒有空白、又不超過 256 個字元時加上 `--from X`（K 不收更長的名字），給了 `--nowait` 就也加上。有 `--adopt` 時，改問 `adopt <number> <key>`。
- slot 一給下來，它就把 CLI 起成自己的子 process，把 scope 那一行送給 K，然後等 CLI 結束。stdin、stdout、stderr 和終端機都原樣是 CLI 的：eca-run 從不讀、也不寫。
- 它自己的話寫在 stderr，開頭是 `eca-run: `。

## eca kernel 連不上時

CLI 起來之前，eca-run 每秒再試 K 一次。連續 30 秒沒有回應，就以 125 放棄，CLI 不起。

## eca kernel 再起時

CLI 跑起來之後，K 把連線斷了（K 停了或死了），不去動 CLI。eca-run 每 3 秒問一次 `take <cli> --how <how> --again`（帶 `--from`），直到給了 slot，再把 scope 那一行送一次。

K 以 0 結束連線時，表示另一條連線接手了這個 slot：eca-run 不再問，它的 CLI 繼續跑。

## eca-run 的返回碼

| 返回碼 | 意思 |
|---|---|
| CLI 的 | CLI 結束了；被訊號 N 結束時是 128+N |
| 75 | K 說現在不行：它對 `take` 回 1（用了 `--nowait` 而現在沒有 slot、正在停、表壞了） |
| 125 | 30 秒連不上 K；K 回 5（被擋、被丟掉）或 2；`adopt` 被任何拒絕；叫 eca-run 的方式不對；它自己的其他失敗 |
| 126 | 指令不能跑 |
| 127 | 找不到指令 |
| 128+N | eca-run 在等 slot 時被訊號 N 結束；什麼都沒起 |

## eca-run 與訊號

- SIGTERM 和 SIGHUP 會轉給 CLI。
- SIGINT 和 SIGQUIT 只在是別的 process 送來時才轉。從終端機來的那個，CLI 已經收到了，因為整個前景群組都會收到；Claude Code 會把第二次 Ctrl-C 當成要退出。
- CLI 結束時，eca-run 就結束。

## 把 CLI 起在 scope 裡

eca-run 把 CLI 起在它自己的 systemd scope 裡：

```
systemd-run --user --scope --quiet --collect --slice=aos-eca.slice --unit=aos-eca-<number>-<pid of eca-run> -- …
```

- systemd-run 和 CLI 之間有一個小 sh，它告訴 eca-run CLI 已經在 scope 裡，並把真正的 stderr 還給 CLI：systemd-run 自己的話哪裡都不去。
- env 裡沒有 `XDG_RUNTIME_DIR` 時，eca-run 給 systemd-run `/run/user/<uid>`；CLI 不會拿到它。
- 沒有 `systemd-run`、systemd-run 失敗或 10 秒內沒說話、或是 Windows 程式（檔頭是 `MZ`）時，就不開 scope。CLI 照樣起，但這個 slot 不量。

## X/eca/slot

X 是夾的時候，eca-run 寫 `X/eca/slot`，一行 JSON，先寫到暫存檔再改名。它結束時把這個檔刪掉，但只在檔還是它自己的時候才刪。

| 鍵 | 是什麼 |
|---|---|
| `"state"` | `waiting` 或 `held` |
| `"number"` | slot 的編號；等著的時候是 null |
| `"since"` | 這個狀態開始的 Unix 秒數；`take --again` 換了新編號也照舊 |
| `"cli"`, `"how"`, `"kernel"` | 照給的值，還有 K |
| `"pid"`, `"start"` | eca-run 的 pid 和起動時間，這樣才分得出是不是死掉的 eca-run 留下的檔 |

等了 10 秒之後，X 有 log 的話，eca-run 就在 X 的 log 裡寫一行。

## 細項

### eca-run

一個 turn 和一個 screen 的 CLI，例如：

```
aos-eca-run claude -- claude -p …
aos-eca-run --adopt 12 3f9a0c1d2e4b5a69 --how screen claude -- claude …
```

### X/eca/slot

例如：

```
{"state": "held", "number": 12, "since": 1766136600.123, "cli": "claude", "how": "turn", "kernel": "/home/u/aos/run/root/kernel/procs/eca-kernel", "pid": 4242, "start": "48211934"}
```
