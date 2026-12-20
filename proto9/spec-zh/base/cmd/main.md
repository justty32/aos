這份是 base 規範的「aos 指令」支線：隨附的 `aos` 指令有哪些子指令、它自己印什麼字、怎麼照七個基礎操作轉派；其他子指令另外拆出去了：req.md、help.md、cost.md、decl.md、which.md、shell.md。

# base：aos 指令

← [cmd](readme.md)

主線定義模型；`aos` 是照它做、隨附的指令。它是工具，不是基礎操作本身；別的實作可以提供自己的。這份只定義看得到的行為；怎麼做由實作決定。

「主線」指 base 的主線（上一層的 main.md 和 main-metatable.md）；metatable、`AOS_MTPP`、`AOS_OBJ`、`AOS_OP`、`AOS_MT_BUSY`：見主線 的「檔名與找法」、「metatable 程式誰跑」和「防遞迴」。請求、根基和 frame：見 aos規範/base/req。下面 X 是目標物件；P 是要建立、移除或改名的名字的路徑。

## 子指令與印的字

### 子指令

| 打的 | 做的 |
|---|---|
| `aos stat [options] [X]` | stat |
| `aos ls [options] [X]` | read |
| `aos read X`、`aos cat X` | read；X 是夾時，跟 `aos ls X` 一樣 |
| `aos write X` | write；內容從 stdin 來 |
| `aos create [-d] P`、`aos touch P`、`aos mkdir P` | create；`create -d` 和 `mkdir` 做一個夾 |
| `aos remove [options] P`、`aos rm [options] P` | remove |
| `aos wstat P name=<new name>`、`aos wstat P mode=<octal>` | wstat |
| `aos mv A B` | wstat；見「aos mv」 |
| `aos exec X [argv…]` | exec；見「aos exec」 |
| `aos req X [argv…]` | 不是基礎操作：送出請求；見 [req.md](req.md) 的「aos req：送請求」 |
| `aos call X [argv…]` | 不是基礎操作：先看 X，再送請求或跑它；見 [req.md](req.md) 的「aos call：看了再送或跑」 |
| `aos help [X [words…]]` | 不是基礎操作：說明 X 上能叫什麼；見 [help.md](help.md) 的「aos help」 |
| `aos cost X [words…]` | 不是基礎操作：印出 X 宣告叫一次要花多少；見 [cost.md](cost.md) 的「aos cost」 |
| `aos decl --check X --spec Y [--test] [-v]` | 不是基礎操作：在 X 上跑 Y 的 decl 檔裡的 requires 並回報；見 [decl.md](decl.md) 的「aos decl」 |
| `aos which …` | 只說明，什麼都不跑；見 [which.md](which.md) 的「aos which」 |
| `aos`（沒有參數） | 特殊模式；見 [shell.md](shell.md) 的「進出特殊模式」 |

- 不認得的子指令，在 stderr 印用法說明，返回碼 2。
- `aos` 不給別人加子指令的辦法。

### 自己印的字與返回碼

- `aos` 自己印的錯誤和提示，一律是英文，一行，以 `aos: ` 開頭，印在 stderr。
- 被跑的程式的輸出和請求的回覆，照常印在 stdout。
- 用法說明一個子指令一行：`aos -h` 和 `aos help` 印在 stdout，少了子指令或子指令不認得時印在 stderr。

| 返回碼 | 什麼時候 |
|---|---|
| 2 | 用法錯誤或拒絕 |
| 125、126、127 | 見 req.md 的「找與跑」、「aos exec」、「aos req：送請求」和「aos call：看了再送或跑」，以及 shell.md 的「進出特殊模式」 |
| 1 | 想不到的錯誤；`aos which` 的返回碼 0 和 1 見 which.md 的「aos which」；`aos cost` 的返回碼 1 見 cost.md 的「aos cost 的返回碼」；`aos decl` 的返回碼 0、1 和 2 見 decl.md 的「aos decl 的返回碼」 |
| 130 | Ctrl-C |
| 其他 | 被跑的程式或請求的返回碼 |

### 參數怎麼分

stat、ls、read、cat、remove、rm、create、touch、mkdir：不以 `-` 開頭的都是路徑；`--` 後面的也都是路徑；剩下的是旗標，照原來的順序留著。

- 沒給路徑時，ls 和 stat 對 cwd 做。
- write 只收一個路徑；多給是用法錯誤。
- wstat 收 P 加一個 `name=…` 或 `mode=…`。
- mv 見「aos mv」；exec 見「aos exec」。

## 照七個基礎操作轉派

### 找與跑

- 照主線 的「metatable」和「檔名與找法」，找出用誰的 metatable、哪個檔；`AOS_MTPP` 取自叫的人的 env。
- 找到了，而且「防遞迴」沒擋下，就跑它，不跑預設的。
- 跑之前，照「metatable 程式誰跑」設好 `AOS_OBJ` 和 `AOS_OP`，再照「防遞迴」在 `AOS_MT_BUSY` 加一筆（exec 不加）。
- 找到要跑的檔後，`aos` 把手交給那個程式，不留包一層：stdin、stdout、stderr、終端機和返回碼都是那個程式的，就像直接跑它一樣。系統允許的話，`aos` 直接換成那個程式，所以訊號也直接送到它。

### metatable 拿到的 argv

對 `aos` 來說，主線 的「metatable 程式誰跑」裡的 argv 是：

- stat、ls、read、cat、write：使用者給的其餘參數（路徑除外），不改、順序不變。
- exec：X 後面的全部。
- create、touch、mkdir、remove、rm、wstat：第一個參數是名字（P 去掉所在的夾）；create 做夾時，第二個是 `-d`；其餘旗標接在後面。wstat 拿到名字加上 `name=…` 或 `mode=…`。

### 沒有 metatable 時

照主線 的「預設的做法」，`aos` 這樣做：

| 操作 | `aos` 做什麼 |
|---|---|
| stat、ls | 對 PATH 上的 `stat`、`ls`，參數原封不動傳過去 |
| read、cat | X 是檔，就把內容原樣印到 stdout。X 是夾，就跟 ls 一樣 |
| write | 把 stdin 全部寫成 X 的內容；X 不存在就建立。X 是 sock 或夾，或 X 不存在而它所在的夾有 create metatable，就不寫，返回碼 2 |
| create、touch | 用 `touch`；`create -d` 和 mkdir 用 `mkdir` |
| remove、rm | `rm` |
| wstat | `name=<new name>`：在同一個夾裡改名；新名字含 `/` 是用法錯誤（返回碼 2）。`mode=<octal>`：`chmod` |
| exec | 見「aos exec」 |

上面說的指令是 unix 的；沒有這些指令的系統，見細項。

### 一次給好幾個路徑

- 都沒有 metatable，就把整串原封不動交給一般指令。read 和 cat 沒有對得上的一般指令，所以照「沒有 metatable 時」一個一個處理（檔印內容，夾像 ls）。
- 只要有任何一個要走 metatable，就拒絕、什麼都不做，返回碼 2。

### aos mv

`aos mv A B`：

- 在同一個夾裡改名（A 和 B 在同一個夾，B 不是現有的夾）：走 wstat，用 A 所在夾的 metatable。有的話，用 argv `<name of A> name=<name of B>` 跑它，不帶旗標；沒有的話，用一般的 `mv`，參數不改。
- 其他情況（跨夾，或 B 是現有的夾）：來源夾或目的夾（B 是現有的夾時就是 B 本身）只要有任何 remove、create 或 wstat 的 metatable，就拒絕，返回碼 2。兩邊都沒有，才用一般的 `mv`，參數不改。

### aos exec

`aos exec X [argv…]`：

- 一定要給 X；少了是用法錯誤（返回碼 2）。X 後面每個字都是 argv；`aos` 不去解讀。
- X 後面的字是參數，不會接成路徑。唯一的例外是附帶的程式，在往下兩條。
- X 是有 exec metatable 的夾，就跑它（見「找與跑」）；「防遞迴」不適用。
- X 是沒有 exec metatable 的夾，而 X 後面第一個字指到的夾 `X/<word>` 有 exec metatable，就跑那一個，`<word>` 後面的字當 argv（見 [call.md](../call.md) 的「要在叫的人這邊做的字」）。只看第一個字：`aos exec X a b` 絕不會跑 `X/a/b`。
- X 是可執行的檔，就跑它，並拿掉繼承來的 `AOS_OBJ` 和 `AOS_OP`。
- 被跑的程式，stdin、stdout、stderr 直接接到叫的人的；stderr 不混進 stdout（見主線 的「exec」）。
