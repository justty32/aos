這份是基礎規範「aos 指令」支線的子支線，管「拿規範夾檢查一個物件」：`aos decl --check X --spec Y [--test] [-v]` 對 X 跑 Y 的 decl 檔裡的 requires，並逐條回報；細項在最後。

# base：用 aos 指令檢查物件

← [cmd](readme.md)

decl 檔、四個位置、`test/`、「require 的結果」、「環」、「何時檢查」：見 [decl.md](../decl.md)。檔寫錯時會怎樣：見 [decl-detail.md](../decl-detail.md)。「自己印的字與返回碼」：見 [main.md](main.md)。下面 X 是被檢查的物件，Y 是規範夾。

## aos decl

`aos decl --check X --spec Y [--test] [-v]` 檢查 X 合不合 Y。這是 `aos decl` 唯一的用法；`aos decl` 後面接別的字，都是用法錯誤。

```
$ aos decl --check /r/agents/a --spec /r/spec/agent/timer
ok	decl.json#/requires/0	exit 0	52ms
ok	decl.json#/requires/1	exit 0	31ms
fail	decl.json#/requires/2	exit 1	29ms	(the last line of its stderr)
summary	does not fit	/r/agents/a	/r/spec/agent/timer	2 passed, 1 failed, 1 files, 0 bad	118ms
```

- 它照 decl 檔的位置，讀 Y 的 decl 檔，每個檔的每條 require 都跑。X 不會被問別的事：問 X 什麼，都寫在 requires 裡。
- `--test` 讀 `Y/test/*.json`，不讀那四個位置。
- `-v` 在每條 require 的結果前多印一行：送給 `use` 的那一行。
- 選項可以放在任何位置；`--spec` 取下一個字。X 是唯一不是選項的字。
- `bin/aos-decl-check` 是同一支程式：直接跑 `aos-decl-check X --spec Y [--test] [-v]`，印出的行和返回碼都一樣。requires 做子檢查時，透過 `AOS_DECL_CHECKER` 叫它。

## 報告

一條 require 一行，欄位用 TAB 隔開，順序照 requires 跑的順序。

| 行 | 欄位 |
|---|---|
| 跑了的 require | `ok` 或 `fail`；`<file>#/requires/<i>`；`exit N`、`timeout Nms`、`not run` 或 `no use: <use>`；時間 `Nms`；原因（只在 `fail` 且有原因時才有） |
| 已在檢查中的一對 | `pass`、`-`、`cycle: already being checked` |
| 壞檔 | `fail`、`<file>`、`bad file: <reason>` |
| Y 沒有 decl 檔 | `fail`、`-`、`bad file: no decl in <Y>` |
| `-v` 在 require 前 | `sent`、`<file>#/requires/<i>`、送出的那一行 |
| 最後一行 | `summary`、`fits` 或 `does not fit`、X、Y、`P passed, F failed, N files, B bad`、總時間 |

- `<file>` 是 decl 檔從 Y 算起的路徑。
- 原因是給人看的：取該 require 的 stderr 最後一行，沒有就取它的 stdout 最後一行。它從來不拿來判定。
- summary 裡的 X 和 Y 是絕對路徑。

## aos decl 的返回碼

| 返回碼 | 何時 |
|---|---|
| 0 | X 合 Y：每條 require 都過、沒有壞檔、至少有一個檔 |
| 1 | X 不合 Y：有 require 失敗、有壞檔，或 Y 沒有 decl 檔 |
| 2 | 用法錯：沒有 `--check`、沒有 X 或不只一個、沒有 `--spec`、有不認得的選項。stderr 印一行說明，再印用法 |

## 細項

### aos decl

- 用法行是 `aos decl --check X --spec Y [--test] [-v]`。`--spec` 沒給值、X 是空的或 Y 是空的，都是用法錯誤。以 `-` 開頭但不是選項的字，也是用法錯誤。
- Y 在叫的時候讀；require 可以改變 X 的行為，但改不了 Y。
- 檢查有跑時（返回碼 0 或 1），一定會印 summary 行；用法錯誤時，stdout 什麼都不印。

### aos decl 的返回碼

- 檢查程式自己起不來或被 signal 打斷，返回碼就是那個碼或 128+n，和任何程式一樣。
- require 叫的 `aos decl --check` 是子檢查：它的返回碼就是那條 require 的結果，和別的一樣。
