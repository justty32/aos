這份是基礎通用規範的支線「aos 指令」：出廠的 `aos` 這支指令怎麼照七個基礎操作轉派、怎麼代發請求、怎麼只解釋不執行，與只打 `aos` 進的特殊模式（在 cmd-shell.md）。

# base：aos 指令

← [base](readme.md)

主線定的是模型，`aos` 是照模型做的那一支出廠指令。它是工具，不是基礎操作本身，別的實作可以自己寫一支。這份只寫看得到的行為，怎麼做到是實作。

「主線」指 base 的主線（main.md）；metatable、`AOS_MTPP`、`AOS_OBJ`、`AOS_OP`、`AOS_MT_BUSY` 見主線「檔名與找法」「metatable 程式誰跑」「防遞迴」。請求、根基、框見 aos規範/base/req。下面的 X 是被操作的物件；P 是要建、要刪、要改名的那個名字的路徑。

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
| `aos req X [argv…]` | 不是基礎操作：發請求，見「aos req」 |
| `aos which …` | 只解釋，不執行，見「aos which」 |
| `aos`（不帶參數） | 特殊模式，見 [cmd-shell.md](cmd-shell.md) 的「進出特殊模式」 |

- 不認得的子指令：印用法，返回碼 2。
- `aos` 不提供讓別人加子指令的機制。

### 自己印的字與返回碼

- `aos` 自己印的錯誤與說明一律英文、一行、開頭 `aos: `，印在 stderr。
- 被跑的程式的輸出、請求的回覆照舊走 stdout。
- 用法：`aos -h`、`aos help` 與用法錯時印，一行一個子指令。

| 返回碼 | 什麼時候 |
|---|---|
| 2 | 用法錯或被拒絕 |
| 125、126、127 | 見「找與跑」「aos exec」「aos req」，與 cmd-shell.md 的「進出特殊模式」 |
| 1 | 沒料到的錯；`aos which` 的 0 與 1 見「aos which」 |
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
- 找到要跑的檔之後，`aos` 直接把自己換成那支程式，不留一層包裝。所以訊號、終端機都跟直接跑一樣。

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
- X 後面的字不會被接成路徑：`aos exec X a b` 的 `a b` 一律是參數。要跑深的就把路徑寫出來。
- X 是夾、有 exec 的 metatable：跑它（見「找與跑」），不套「防遞迴」。
- X 是可執行檔：跑它，把繼承來的 `AOS_OBJ`、`AOS_OP` 拿掉。
- 跑起來的程式，stdin、stdout、stderr 直接接叫的人的，stderr 不混進 stdout（見主線「exec」）。

## 代發請求

### aos req

`aos req X [argv…]`：照 aos規範/base/req 對 X 發請求。

#### 找收請求的地方

照這個順序找：

- X 本身是 sock。
- X 的 meta 指的 `.sock`（aos規範/base/req 的「發請求的兩種方式」）。
- `X/.sock`。
- `X.sock`。
- `X/.in` 加 `X/.out`。
- `X.in` 加 `X.out`。

#### 送與收

- 第一行照 aos規範/base/req 的「發請求的兩種方式」寫，stdin 接著送。
- 回覆一邊收一邊拆框（aos規範/base/req 的「返回碼與框」）：`o` 框印到 stdout，`e` 框印到 stderr，資料一到就印。收尾的 N 當返回碼。

#### aos req 失敗時

說明照「自己印的字與返回碼」印在 stderr。

| 情況 | 返回碼 |
|---|---|
| 收請求的地方都沒有 | 127 |
| 連不上：sock 拒絕連線、`.in`／`.out` 打不開 | 126 |
| 回覆不完整：沒收尾、框頭讀不懂、收尾之後還有東西 | 125 |

#### 不改成跑

不看 X 底下有沒有 `.exec`：不收請求、連不上，都不會改成跑（aos規範/base/req 的「不替人挑邊」）。

## 只解釋不執行

### aos which

只解釋，不執行：不跑任何 metatable，也不發請求。

#### 照操作字解釋

`aos which <操作字> [參數…]`：參數跟真的要打的那一串一樣，例 `aos which rm X/a`。操作字收 stat、ls、read、cat、write、create、touch、mkdir、remove、rm、wstat、mv、exec。

- 照「參數怎麼分」到「aos mv」同一套找法，每個路徑印一行。
- 有 metatable 回 0，沒有回 1。好幾個路徑時，其中一個有就回 0。

#### -a：列出找過的位置

`aos which -a <操作字> [參數…]`：每個路徑照順序列出找過的每個位置。

#### --any：這一夾有沒有

`aos which --any <夾>`：七個操作任何一個在這個夾有 metatable（meta 指的也算）就回 0，否則回 1。不印東西。
