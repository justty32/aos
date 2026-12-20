這份是 kernel 規範的「主線」前半：收請求（含它自己的清單）、exec 與 kill（含 target 一起來就結束、`AOS_KERNEL`、只收絕對路徑）、共通的規矩、add、rm、ls、procs，還有本體放哪。

# kernel：主線

← [kernel](readme.md)

proc、誰來起它、target、state：見 aos規範/proc。請求、根基、返回碼、結束框、`.sock`、`.in`/`.out`：見 aos規範/base/req。基礎操作 exec、「字的順序」、「共通的返回碼」、`help`：見 aos規範/base。kernel 就是 aos規範/proc 說的起 proc 的那一個。下面的 X 是 kernel 的根基。

## 收請求

### 在哪收請求

kernel 的領域名是 `kernel`。叫它時，在 X 上帶以 `kernel` 開頭的字：`X kernel <subcommand>`（見 aos規範/base 的「字的順序」，以及 aos規範/base/req 的「在哪收請求由各領域寫」）。

kernel 的東西都放在 `X/kernel/` 底下。走這條路徑叫，和在 X 叫是同一個呼叫，只是寫法不同：

- 在 `X/kernel/` 底下，只開 `X/kernel/.sock`；各子指令不自己開 sock。它收的子指令和上面一樣，只是不帶 `kernel` 這個字。它只是 X 多一個收請求的地方，不是另一個根基。X 的清單有 `kernel` 時，`X/kernel` 就是 X 的 kernel 面向夾（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。
- 規範和範例寫的是字：`X kernel kill <proc id>`，不寫 `X/kernel kill <proc id>`。像 `X/kernel/kill <proc id>` 這種寫法完全不收。

### 它自己的清單

跑著的 kernel 和任何物件一樣是一個 proc，也和任何物件一樣有本體裡的清單（見 aos規範/base/ext 的「本體裡的清單」）。最上面的 kernel 和 kernel 底下的 kernel 都一樣。

- X 這一級帶的是 `kernel`：`X/kernel/.sock` 一開，就登記在 `X/meta.json`。第一次起的時候，`"ext"` 和 `"ext-original"` 都是 `["kernel"]`。
- 所以 `X/kernel` 就是 X 的 kernel 面向夾（見 aos規範/base/ext 的「面向夾是什麼」）。
- `X ext ls` 印出 `kernel`。`ext add` 不能再加別的，`ext rm kernel` 也拿不掉它：返回碼 1，什麼都不做。

### 成敗

成功或失敗看返回碼。跑（exec）、`.sock`、`.in`/`.out` 都是一樣的做法（見 aos規範/base/req 的「返回碼與框」）。

失敗時，stdout 用英文說原因，幾行都可以。

## exec 與 kill

### exec

`exec <target>`：起一個 proc。`<target>` 不限於 unix 路徑。

- 返回碼 0 表示起成功。stdout 最後一行一定是 proc id，之後用它找這個 proc。
- 回覆要在一秒內完成，從叫的人開始寫起算。
- 要起它時，kernel 對 `<target>` 做一次 exec（見 aos規範/base 的「exec」），不帶 argv，另外多加一個 env 變數 `AOS_PROC_SELF`，值是這個 proc 的根基。target 在那裡開 `.sock`、寫 `state` 等等，就成了一個 runtime 本體。

所以 `kernel exec` 是對 kernel 的一個請求，再加上 kernel 這邊的一次 exec。

### target 一起來就結束

target 一起來就結束（在 `exec` 回答之前），`exec` 就失敗：

- 回非 0 的返回碼，並在 stdout 用英文說明它一起來就結束了，要包含結束狀態或訊號。
- 這不算起成功：不給 proc id，`ls` 也不列它。

### AOS_KERNEL

exec 時，env 多一個變數 `AOS_KERNEL`，值是這個 kernel 的根基（絕對路徑）。proc 用它找管它的 kernel，例如去起另一個 proc。

### target 是 unix 路徑時只收絕對路徑

`exec` 或 `add` 的 `<target>` 是 unix 路徑時，只收絕對路徑，照 aos規範/proc 的「絕對路徑怎麼認」來認。

- 相對的 unix 路徑，回非 0 的返回碼，並在 stdout 用英文說明，提醒叫的人要用絕對路徑（例如 `$(realpath x)`）。
- target 不是 unix 路徑（例如 `xxx://…`）收不收，由各個 kernel 自己決定。

### kill

`kill <proc id>`：殺掉這個 kernel 底下的一個 proc。返回碼 0 表示成功；成功時 stdout 是空的；失敗照「成敗」。

### kill 先讓它自己停

`kill <proc id>` 先讓 proc 自己停，最多給它 5 秒回完手上的呼叫（見 aos規範/proc 的「停之前先回完手上的呼叫」）。5 秒後還沒結束，才強制殺掉。

## 共通的規矩

### 可以自己加參數

kernel 每個子指令都可以自己再加參數和修飾，例如 `kill --xxx <proc id> yyy`。

### 指令不往 stderr 印

kernel 的指令從不往 stderr 印任何東西。

### 子指令不認得

`X kernel` 後面的子指令不認得或沒給，回返回碼 2，什麼都不做。stdout 用英文說 `kernel` 收哪些，或是說去叫 `help`。這照 aos規範/proc 的「不認得的呼叫」。

## add、rm、ls、procs

### add 與 rm

`add <target>`：把一個符合 proc 介面的物件收進來管。stdout 最後一行是它的 proc id。

`<target>` 一定要能收請求：有 `.sock`，或有 `.in` 和 `.out`（見 aos規範/base/req 的「發請求的兩種方式」）。

`rm <proc id>`：把那個 proc 從管理裡拿掉，其他什麼都不做。要連它一起殺，用 `rm --kill <proc id>`。

### ls

`ls`：列出這個 kernel 底下的 proc，一行一個 proc id。

### procs

`procs <proc id> <argv...>`：等於以那個 proc 的 runtime 本體當根基，送出請求 `<argv...>`。kernel 把請求轉給那個 proc 的 sock。

- 返回碼就是那個 proc 回的返回碼。
- kernel 找不到那個 proc，就回返回碼 127，並在 stdout 用英文說明。這是本規範指明的例外，aos規範/base 的「共通的返回碼」裡 127 本來只在叫的人這邊給：這裡是 kernel 這一邊沒辦法把請求送到。

## 本體放哪

### 本體在 X/kernel/procs

以 X 為根基，`X/kernel/procs/<proc id>` 就是那個 proc 的 runtime 本體：可以直接對它送請求，也可以直接讀它的檔。

### add 進來的本體是連結

add 進來的 proc，本體實際放在 kernel 決定的地方，`X/kernel/procs/<proc id>` 連到那裡。所以 `rm` 只拿掉這個連結，本體不受影響。

這個連結是符號連結，或系統提供的替代品：在 Windows 上，junction 也算，因為那裡的符號連結要有權限。

### exec 起的本體就在這裡

exec 起的 proc，`X/kernel/procs/<proc id>` 就是它的 runtime 本體；不是放在別處再連過來。kernel 把 `AOS_PROC_SELF` 設成指向這個本體。

### rm 不刪 exec 起的

exec 起的 proc，沒帶 `--kill` 的 `rm` 一律拒絕。回非 0 的返回碼，並在 stdout 用英文說明它是 exec 起的，本體就在這裡，要刪請用 `rm --kill <proc id>`。

add 進來的 proc 照「add 與 rm」和「add 進來的本體是連結」：只拿掉連結，本體不受影響。
