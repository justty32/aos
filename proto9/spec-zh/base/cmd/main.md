這份是基礎通用規範的支線「aos 指令」：出廠的 `aos` 這支指令有哪些子指令、自己印什麼、怎麼照七個基礎操作轉派；其他子指令切出去了：req.md、help.md、cost.md、decl.md、decl-check.md、which.md、shell.md。

# base：aos 指令

← [cmd](readme.md)

主線定的是模型，`aos` 是照模型做的那一支出廠指令。它是工具，不是基礎操作本身，別的實作可以自己寫一支。這份只寫看得到的行為，怎麼做到是實作。

「主線」指 base 的主線（上一層的 main.md、main-metatable.md）；metatable、`AOS_MTPP`、`AOS_OBJ`、`AOS_OP`、`AOS_MT_BUSY` 見主線「檔名與找法」「metatable 程式誰跑」「防遞迴」。請求、根基、框見 aos規範/base/req。下面的 X 是被操作的物件；P 是要建、要刪、要改名的那個名字的路徑。

## 子指令與印的字

### 子指令

| 打的 | 做的 |
|---|---|
| `aos stat [選項] [X]` | stat |
| `aos ls [選項] [X]` | read |
| `aos read X`、`aos cat X` | read；X 是夾時同 `aos ls X` |
| `aos write X` | write，內容走 stdin |
| `aos create [-d] P`、`aos touch P`、`aos mkdir P` | create；`create -d`、`mkdir` 建夾 |
| `aos remove [選項] P`、`aos rm [選項] P` | remove |
| `aos wstat P name=新名`、`aos wstat P mode=八進位` | wstat |
| `aos mv A B` | wstat，見「aos mv」 |
| `aos exec X [argv…]` | exec，見「aos exec」 |
| `aos req X [argv…]` | 不是基礎操作：發請求，見 [req.md](req.md) 的「aos req」 |
| `aos call X [argv…]` | 不是基礎操作：先看 X，再發請求或跑它，見 [req.md](req.md) 的「aos call」 |
| `aos help [X [字…]]` | 不是基礎操作：說出 X 能叫什麼，見 [help.md](help.md) 的「aos help」 |
| `aos cost X [字…]` | 不是基礎操作：印出 X 宣稱一次呼叫要花多少，見 [cost.md](cost.md) 的「aos cost」 |
| `aos decl [--check \| --claims] X [字…]` | 不是基礎操作：印出 X 宣告它能被怎麼叫，見 [decl.md](decl.md) 的「aos decl」；`--claims` 印 X include 了什麼，見「aos decl --claims」；`--check` 拿宣告去對 X，並列出解不開的 include 與衝突的鍵，見 [decl-check.md](decl-check.md) 的「aos decl --check」 |
| `aos which …` | 只解釋，不執行，見 [which.md](which.md) 的「aos which」 |
| `aos`（不帶參數） | 特殊模式，見 [shell.md](shell.md) 的「進出特殊模式」 |

- 不認得的子指令：在 stderr 印用法，返回碼 2。
- `aos` 不提供讓別人加子指令的機制。

### 自己印的字與返回碼

- `aos` 自己印的錯誤與說明一律英文、一行、開頭 `aos: `，印在 stderr。
- 被跑的程式的輸出、請求的回覆照舊走 stdout。
- 用法一行一個子指令：`aos -h`、`aos help` 印在 stdout，沒給子指令或不認得時印在 stderr。

| 返回碼 | 什麼時候 |
|---|---|
| 2 | 用法錯或被拒絕 |
| 125、126、127 | 見「找與跑」「aos exec」、req.md 的「aos req」「aos call」，與 shell.md 的「進出特殊模式」 |
| 1 | 沒料到的錯；`aos which` 的 0 與 1 見 which.md 的「aos which」；`aos cost` 的 1 見 cost.md 的「aos cost 的返回碼」；`aos decl` 的 1 見 decl.md 的「aos decl 的返回碼」 |
| 130 | Ctrl-C |
| 其餘 | 被跑的程式或請求的返回碼 |

### 參數怎麼分

stat、ls、read、cat、remove、rm、create、touch、mkdir：不以 `-` 開頭的都是路徑；`--` 之後的全部是路徑；其餘是選項，原順序保留。

- 沒給路徑時，ls、stat 的目標是 cwd。
- write 只收一個路徑，多給是用法錯。
- wstat 是 P 加一個 `name=…` 或 `mode=…`。
- mv 見「aos mv」，exec 見「aos exec」。

## 照七個基礎操作轉派

### 找與跑

- 照主線「metatable」「檔名與找法」找誰的、找哪個檔；`AOS_MTPP` 照叫的人的 env。
- 找到了，而且「防遞迴」沒擋下，就跑它，不做預設的。
- 跑之前照「metatable 程式誰跑」設 `AOS_OBJ`、`AOS_OP`，照「防遞迴」在 `AOS_MT_BUSY` 記一筆（exec 不記）。
- 找到要跑的檔之後，`aos` 交給那支程式，不留一層包裝：stdin、stdout、stderr、終端機、返回碼都是那支程式的，跟直接跑一樣。系統做得到的，`aos` 直接把自己換成那支程式，訊號也就直接到它。

### metatable 拿到的 argv

主線「metatable 程式誰跑」的 argv，在 `aos` 上是這樣：

- stat、ls、read、cat、write：使用者給的其餘參數（路徑以外的），原樣、原順序。
- exec：X 後面的全部。
- create、touch、mkdir、remove、rm、wstat：第一個是名字（P 去掉所在的夾）；create 建夾時第二個是 `-d`；後面接其餘選項。wstat 是名字加 `name=…` 或 `mode=…`。

### 沒有 metatable 時

主線「預設的做法」，`aos` 這樣做：

| 操作 | `aos` 做的 |
|---|---|
| stat、ls | PATH 上的 `stat`、`ls`，參數原樣交下去 |
| read、cat | X 是檔：內容照原樣印到 stdout。X 是夾：同 ls |
| write | stdin 整串寫成 X 的內容，不存在就建。X 是 sock、是夾，或不存在而所在的夾有 create 的 metatable：不寫，返回碼 2 |
| create、touch | `touch`；`create -d`、mkdir 是 `mkdir` |
| remove、rm | `rm` |
| wstat | `name=新名`：同一個夾裡改名，新名含 `/` 是用法錯（返回碼 2）。`mode=八進位`：`chmod` |
| exec | 見「aos exec」 |

表裡點名的是 unix 的指令；沒有這些指令的系統見細項。

### 一次給好幾個路徑

- 每個都沒有 metatable：整串原樣交給普通指令。read、cat 沒有對應的普通指令，每個路徑照「沒有 metatable 時」依序做（檔印內容、夾照 ls）。
- 其中任何一個會經過 metatable：拒絕，什麼都不做，返回碼 2。

### aos mv

`aos mv A B`：

- 同一個夾裡改名（A、B 在同一個夾，B 不是已存在的夾）：走 wstat，找 A 所在的夾的。有 metatable 就跑它，argv 是 `<A 的名字> name=<B 的名字>`，選項不帶；沒有就照普通 `mv`，參數原樣。
- 其他情況（跨夾，或 B 是已存在的夾）：來源所在的夾、目的所在的夾（B 是已存在的夾時就是 B）只要有 remove、create、wstat 任何一個 metatable，就拒絕，返回碼 2。都沒有才照普通 `mv`，參數原樣。

### aos exec

`aos exec X [argv…]`：

- X 一定要給，沒給是用法錯（返回碼 2）。X 後面的字全部是 argv，`aos` 不解析。
- X 後面的字是參數，不會被接成路徑。唯一的例外是附的程式，見往下第二點。
- X 是夾、有 exec 的 metatable：跑它（見「找與跑」），不套「防遞迴」。
- X 是夾、找不到 exec 的 metatable，而 X 後面第一個字指到的 `X/<字>` 是夾、有 exec 的 metatable：跑那一個，argv 是 `<字>` 後面的字（見 [call.md](../call.md) 的「要在叫的人這邊做的字」）。只看第一個字：`aos exec X a b` 不會去跑 `X/a/b`。
- X 是可執行檔：跑它，把繼承來的 `AOS_OBJ`、`AOS_OP` 拿掉。
- 跑起來的程式，stdin、stdout、stderr 直接接叫的人的，stderr 不混進 stdout（見主線「exec」）。
