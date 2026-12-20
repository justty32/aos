這份是 base 規範「aos 指令」支線的入口：說明隨附的 `aos` 指令是什麼，以及這夾裡有什麼。

# cmd：aos 指令

← [base](../readme.md)

`aos` 是隨附的指令，照 base 主線定義的模型走：它依七個基礎操作分派，`aos which` 只說明不執行，`aos req` 代替使用者送請求，`aos call` 先看 X 的檔，再送請求或執行，`aos help` 說明 X 上有什麼可以叫，`aos decl --check` 判斷 X 合不合一個規範夾，只打 `aos` 就進入特殊模式。

這夾是 base 的一條支線，不是獨立的規範：要引用這裡的條，照以前的寫法，寫 aos規範/base 加上該條的標題。

如果你用 `aos` 指令，或要自己寫一個，請讀這夾。

## 夾裡有什麼

| 組 | 名稱 | 內容 |
|---|---|---|
| 主線 | [main.md](main.md) | 這條支線先讀什麼：子指令和輸出，依七個基礎操作分派 |
| 細項 | [main-detail.md](main-detail.md) | main.md 和 help.md 裡幾條規則的邊角情況，多半是印出的英文行 |
| 支線 | [req.md](req.md) | 拆出去：`aos req`，代替使用者送請求；`aos call`，先看再送請求或執行；細項在檔尾 |
| 支線 | [help.md](help.md) | 拆出去：`aos help`，看 X 一次，問接受請求的那一側和被執行的那一側，分組印出可以叫的東西 |
| 支線 | [decl.md](decl.md) | 拆出去：`aos decl --check X --spec Y`，對 X 跑 Y 的 decl 檔裡的 requires，逐條回報，還有返回碼；細項在檔尾 |
| 支線 | [which.md](which.md) | 拆出去：只說明不執行，`aos which` 說明一個操作會跑哪個 metatable，或 `aos call` 會選哪一側，什麼都不跑；細項在檔尾 |
| 支線 | [shell.md](shell.md) | 拆出去：特殊模式，只打 `aos` 就進入的 sub-zsh；細項在檔尾 |

可執行的檔：沒有；實作在這夾外面，在 `proto9/lib/base/cmd/` 裡的 aos 指令。
