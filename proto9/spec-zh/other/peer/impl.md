這份是 peer 規範的實作檔：拿 git 當 hub、多久一班、程式與它的檔放哪、設定與數字。

# peer：實作

← [peer](readme.md)

這個檔裡的規範都不要求：別的實作可以用別種放檔案的地方、別的班表、別的數字。程式是 `proto9/tool/peer`；從 repo 直接跑，不裝進 `$AOS_HOME`。

## hub

hub 是一個私人的 git repo，叫 `aos-hub`，分支 `main`。港口推的時候用使用者自己 git 平常推的那把鑰匙。抓是 `git fetch`；hub 變了、推被拒時，`git fetch`、`git rebase`、再推，總共三次。

`N/peer/repo/` 是港口的工作副本。它只是快取：每次 `sync` 先把它弄成跟 hub 的分支一樣，沒推上去的都丟掉。不能掉的東西在 `N/peer/state.json` 與門牌裡。

## 港口

港口那隻 agent 在樹裡叫 `peer-<M>`。哪一種 agent 都可以：程式只用到它的 say、`mail send` 與 timer。`N` 是位址 `<放港口的夾>/<M>`，一條連到那隻 agent 根基的連結；放港口的夾在樹的旁邊，在 `$AOS_HOME` 外面。

`N/peer/` 裡有：

| 檔 | 是什麼 |
|---|---|
| `.exec` | 連到 `proto9/tool/peer/peer` 的連結 |
| `conf.json` | 下面的設定；架港口的人寫 |
| `state.json` | 一次 `sync` 留給下一次的：貨櫃的號碼、還在 hub 的貨櫃裡哪幾封有著落了、連續失敗幾次、留著要給港口那隻 agent 的 |
| `hold.json` | 擋，與這一串擋的第一次是什麼時候下的 |
| `lock`、`phase` | `sync` 的鎖（flock），與它現在在等還是在裝 |
| `log` | 值得知道的事一件一行；到 1 MiB 改名成 `log.1` |
| `repo/` | 工作副本 |

## 設定

`conf.json` 是一個 JSON 物件。

| 鍵 | 是什麼 | 預設 |
|---|---|---|
| `self` | 這台的名字 | 必填 |
| `addr` | 港口的位址，絕對路徑；最後一段是 M 的名字 | 必填 |
| `root` | 這台的根，絕對路徑 | 必填 |
| `repo` | hub：git 的網址或路徑 | 必填 |
| `branch` | hub 的分支 | `main` |
| `window` | 回報寄到哪個根基 | 沒有 |
| `wait` | timer 跑的 `sync`，說完那一句到開始裝之間等幾秒 | 120 |
| `hold_max` | 擋的上限，秒 | 86400 |
| `tell_after` | 連續失敗幾次才跟港口那隻 agent 說 | 3 |
| `stuck_after` | 一封信沒著落幾秒之後跟港口那隻 agent 說 | 21600 |

## sync

班表是港口那隻 agent 的一個 timer，叫 `peer-clock`，半小時一次：

```
N agent timer add --name peer-clock --every 30m -t 600 -- $AOS_HOME/bin/aos exec N/peer sync
```

要改間隔就把 timer 拿掉再加一次。一個貨櫃最多 500 封或 16 MiB；超過 64 MiB 的貨櫃不讀。

## 位址

程式照細項那條規則自己算位址（名字之間插 `kernel/procs`）。它不讀掛載，所以從根外面收進來的 proc 沒有位址。

## 門牌

門牌裡的投遞程式是連到安裝裡那一支（`mail-exec`）的連結。要把信放進信箱、又要知道它是不是確定進去了，程式叫安裝裡的 `mailput.put_to`，用 `mailspool.check_letter` 檢查信，兩個都經 `$AOS_HOME/lib/base/aospath.py` 找。這些是安裝的東西，不是哪份規範寫的：aos 換版時這裡可能要跟著改。
