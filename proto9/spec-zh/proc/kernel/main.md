這份是 kernel 規範的主線前半：收請求（含它自己的清單）、exec 與 kill（含 target 一起來就結束、`AOS_KERNEL`、只收絕對路徑）、共通的規矩、add、rm、ls、procs、本體放哪。

# kernel：主線

← [kernel](readme.md)

proc、起它的那一方、target、state 見 aos規範/proc；請求、根基、返回碼、收尾、`.sock`、`.in`／`.out` 見 aos規範/base/req；基礎操作 exec、「字的順序」、「共通的返回碼」、`help` 見 aos規範/base。kernel 就是 aos規範/proc 說的起它的那一方。下面的 X 是 kernel 的根基。

## 收請求

### 在哪收請求

kernel 的領域名是 `kernel`。叫它是對 X 叫，字以 `kernel` 開頭：`X kernel <子指令>`（見 aos規範/base 的「字的順序」，與 aos規範/base/req 的「在哪收請求由各領域寫」）。

kernel 的東西放在 `X/kernel/` 底下。走這個路徑叫，是對 X 的同一個呼叫換一種寫法：

- `X/kernel/` 底下只開 `X/kernel/.sock` 一個，各子指令不另開 sock。它收同樣的子指令，字裡不帶 `kernel`。它是 X 多一個收請求的地方，不是另一個根基。X 的清單列了 `kernel` 時，`X/kernel` 是 X 的 kernel 面向夾（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。
- 規範與例子都寫字的寫法：寫 `X kernel kill <proc id>`，不寫 `X/kernel kill <proc id>`。`X/kernel/kill <proc id>` 這種根本不收。

### 它自己的清單

跑起來的 kernel 跟任何物件一樣是一隻 proc，也有本體裡的清單（見 aos規範/base/ext 的「本體裡的清單」）。最上層的、kernel 底下的都一樣。

- X 這一級帶的就是 `kernel`：`X/kernel/.sock` 開好之後在 `X/meta.json` 登記。第一次起來 `"ext"`、`"ext-original"` 都是 `["kernel"]`。
- 所以 `X/kernel` 是 X 的 kernel 面向夾（見 aos規範/base/ext 的「面向夾是什麼」）。
- `X ext ls` 印 `kernel`。`ext add` 別的帶不上，`ext rm kernel` 拿不掉：返回碼 1，什麼都不動。
- `X/.sock` 開好之後，它在 `X/.decl/` 宣告它收的字：`x.json` 是它自己頂層的字，`kernel.json` 是 kernel 領域的（見 aos規範/base/decl 的「跑著的物件怎麼寫」）。

### 成敗

成敗看返回碼。跑（exec）、`.sock`、`.in`／`.out` 都一樣（見 aos規範/base/req 的「返回碼與框」）。

失敗時 stdout 用英文說明原因，幾行都可以。

## exec 與 kill

### exec

`exec <target>`：啟動一隻 proc。`<target>` 不限於 unix 路徑。

- 返回碼 0 表示啟動成功。stdout 的最後一行必須是 proc id，之後用它找到這隻 proc。
- 從發起端開始寫入算起，一秒內必須回完。
- 怎麼啟動：kernel 對 `<target>` 做一次 exec（見 aos規範/base 的「exec」），不帶 argv，env 多一個 `AOS_PROC_SELF`，值是這隻 proc 的根基。target 在那裡開 `.sock`、寫 `state` 等，成為執行期本體。

所以 `kernel exec` 是對 kernel 發的一個請求，加上 kernel 那邊的一次 exec。

### target 一起來就結束

target 一起來就結束（`exec` 還沒回就沒了）時，`exec` 失敗：

- 返回碼非 0，stdout 用英文說明它起來就結束了（結束碼或訊號）。
- 這隻不算起來了：不給 proc id，不列在 `ls` 裡。

### AOS_KERNEL

exec 時 env 再多一個 `AOS_KERNEL`，值是這個 kernel 的根基（絕對路徑）。proc 要找管它的 kernel 就用這個，例如要再起一隻 proc。

### target 是 unix 路徑時只收絕對路徑

`exec` 與 `add` 的 `<target>` 是 unix 路徑時，只收絕對路徑，照 aos規範/proc 的「絕對路徑怎麼認」認。

- 是 unix 路徑卻是相對路徑：返回碼非 0，stdout 用英文說明，並提醒改用絕對路徑（例如 `$(realpath x)`）。
- 不是 unix 路徑的（例如 `xxx://…`），收不收看各 kernel。

### kill

`kill <proc id>`：砍掉底下的 proc。返回碼 0 表示成功；成功時 stdout 不輸出東西，失敗照「成敗」。

### kill 先讓它自己停

`kill <proc id>` 先讓那隻 proc 自己停，給它最多 5 秒回完手上的呼叫（見 aos規範/proc 的「停之前先回完手上的呼叫」）。5 秒到了還沒結束，才強制收掉。

## 共通的規矩

### 可以自己加參數

kernel 的每個子指令都可以自行加上參數與修正，例如 `kill --xxx <proc id> yyy`。

### 指令不往 stderr 印

kernel 的指令一律不往 stderr 印東西。

### 子指令不認得

`X kernel` 後面的子指令不認得，或沒給子指令：返回碼 2，不做任何事。stdout 用英文說明 `kernel` 收什麼，或請人叫 `help`。同 aos規範/proc 的「不認得的呼叫」。

## add、rm、ls、procs

### add 與 rm

`add <target>`：把符合 proc 介面的物件納入管理。stdout 的最後一行是它的 proc id。

`<target>` 要收請求：有 `.sock`，或 `.in` 與 `.out`（見 aos規範/base/req 的「發請求的兩種方式」）。

`rm <proc id>`：把那隻 proc 移出管理，除此之外不做任何動作。要一併砍掉時用 `rm --kill <proc id>`。

### ls

`ls`：列出底下的 proc，一行一個 proc id。

### procs

`procs <proc id> <argv...>`：等同以那隻 proc 的執行期本體為根基，發請求 `<argv...>`。kernel 把請求轉給那隻 proc 的 sock。

- 返回碼就是那隻 proc 回的。
- kernel 找不到這隻 proc：返回碼 127，stdout 用英文說明。這是這份規範點名的例外：照 aos規範/base 的「共通的返回碼」，127 本來只由叫的那一邊給；這裡 kernel 就是送不到請求的那一邊。

## 本體放哪

### 本體在 X/kernel/procs

以 X 為根基，`X/kernel/procs/<proc id>` 就是那隻 proc 的執行期本體：直接對它發請求、讀它的檔。

### add 進來的本體是連結

add 進來的 proc：本體實際放在 kernel 自己決定的地方，`X/kernel/procs/<proc id>` 連過去。所以 `rm` 只拿掉這個連結，本體不受影響。

連結是符號連結，或系統拿來代替它的東西：在 Windows 上 junction 也算，因為那裡建符號連結要特權。

### exec 起的本體就在這裡

exec 起的 proc：`X/kernel/procs/<proc id>` 就是它的執行期本體，不另放別處再連過去。`AOS_PROC_SELF` 由 kernel 決定，指的就是這個本體。

### rm 不刪 exec 起的

對 exec 起的 proc，不帶 `--kill` 的 `rm` 一律拒絕：返回碼非 0，stdout 用英文說明它是 exec 起的、本體就在這裡，要刪請用 `rm --kill <proc id>`。

add 進來的照「add 與 rm」「add 進來的本體是連結」：只拿掉連結，本體不受影響。
