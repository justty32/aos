這份是實作規範 Python 部分的支線「在 unix 與 Windows 上」：兩個系統哪裡不一樣，Python 程式在各自上面怎麼做。

# py：在 unix 與 Windows 上

← [py](readme.md)

別的規範寫每個系統都要做到什麼。這條支線寫 Python 程式在 unix 與 Windows 上各怎麼做到。寫開 sock、起程式、判斷檔能不能跑的程式之前先讀。

sock、指標檔、「連不上」見 aos規範/base/req；可執行檔見 aos規範/base 的「可執行檔是什麼」；入口、模組見主線。Windows 這邊寫的是 repo `aos-comp-wsl` 裡的試作 `win-proc` 的做法。

## 不一樣的收在一個模組

各系統不一樣的程式碼，收在這一族的一個模組裡：聽與連、起行程與結束行程、檔是不是可執行檔、連結。只有這個模組問自己跑在哪個系統（`os.name == 'nt'`），其餘的叫它。

## 開 sock 與連 sock

| 做什麼 | 在 unix 上 | 在 Windows 上 |
|---|---|---|
| 聽 | `socket.AF_UNIX` 的 socket，綁在那個檔上 | TCP socket 綁 `('127.0.0.1', 0)`，設 `SO_EXCLUSIVEADDRUSE`；再寫指標檔。那裡的 Python 沒有 `AF_UNIX` |
| 連 | 對那個檔 `connect` | `socket.create_connection(addr, timeout=1)`，連上送密碼那一行 |

unix 上的人連指標檔，做法跟 Windows 上一樣。連上之後把 timeout 設回沒有：那 1 秒只管連線。

## 檔案

- 寫文字檔帶 `newline='\n'`：Windows 預設會把 `\n` 換成 `\r\n`，而 `state` 那種一行只能以 `\n` 結尾。
- Windows 不讓人換掉或刪掉有人開著的檔。`os.replace`、`os.remove` 遇到 `PermissionError` 就再試，最多試 2 秒。
- Windows 沒有 `os.mkfifo`：那裡不開 `.in`、`.out`。

## 跑程式

| 做什麼 | 在 unix 上 | 在 Windows 上 |
|---|---|---|
| 檔是不是可執行檔 | `os.access(path, os.X_OK)` | 讀開頭兩個 byte 看是不是 `#!`，或副檔名在不在 `PATHEXT` 裡（系統自己起得來的檔）：`os.access(path, os.X_OK)` 對每個檔都是真 |
| 跑 `#!` 的檔 | 系統自己讀 `#!` | 自己讀 `#!` 那一行，用 `subprocess` 起它指的程式；系統不肯直接跑這個檔（WinError 193） |
| 交給一支程式 | `os.execv` | `subprocess.run`，再回它的返回碼 |
| `bin/` 裡的指令 | 連到入口的連結，或入口本身 | `<名字>.cmd`，一行，用 python 跑入口 |

Windows 沒有 `os.fork`、`os.setsid`、`os.killpg`，也沒有 `fcntl`。那裡也沒有行程接得到的 SIGTERM：要 proc 停，對它發請求 `ctl stop`。
