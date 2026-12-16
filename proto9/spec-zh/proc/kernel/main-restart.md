這份是 kernel 規範的主線後半：名單與狀態（停了之後留著什麼、kernel 記的狀態與存在哪、`ls -l`）、再起（`start`、`sleep`、`wake`、kernel 自己停與再起）、收拾（proc 結束時、kernel 沒來得及收就死了）、多層 kernel。

# kernel：主線（停了再起）

← [kernel](readme.md)

proc、state、`ctl stop` 見 aos規範/proc；根基、收請求的入口見 aos規範/base/req；`exec`、`kill`、`add`、`rm`、`ls`、proc id、`AOS_KERNEL`、`AOS_PROC_SELF` 見 [main.md](main.md)。下面的 X 是 kernel 的根基，P 是底下一隻 proc 的本體（`X/kernel/procs/<proc id>`）。

## 名單與狀態

### 停了之後留著

exec 起的 proc 停了之後，`X/kernel/procs/<proc id>` 與裡面的東西留著，名單上也留著。

要刪用 `rm --kill <proc id>`；對停掉的，就是只刪本體。

### 每隻 proc 的狀態

kernel 替每隻 exec 起的 proc 記一個狀態：

| 狀態 | 意思 |
|---|---|
| `running` | 在跑 |
| `stopped` | 停了 |
| `sleeping` | 睡了，kernel 再起時自動叫醒 |

`kill` 之後記 `stopped`。proc 自己結束的（`ctl stop`、當掉）也記 `stopped`。

### 名單與狀態存在哪

存在哪是實作，放在 `X/kernel/` 底下（照 aos規範/base/req 的「根基的頂層建議包好」）。

### ls -l

`ls -l`：一行一個，三欄用 TAB 隔開：

```
<proc id> TAB running|stopped|sleeping TAB <target>
```

不帶 `-l` 的 `ls` 照「ls」，一行一個 proc id；停掉、睡著的也列。

### ls -l 裡 add 進來的

add 進來的 proc，`ls -l` 的第二欄寫 `added`。所以第二欄是 `running`、`stopped`、`sleeping`、`added` 其中一個。

- kernel 不替 add 進來的記狀態：「每隻 proc 的狀態」只管 exec 起的。它的起停不歸 kernel 管。
- 列的時候也不碰它：不讀它的 `P/state`、不叫它。
- 要它真的狀態，自己讀那隻的 `P/state`（見 aos規範/proc 的「state」）。

## 再起

### start

`start <proc id>`：用原本體再起一次。同一個 proc id、同一個本體，target 與起法照當初 exec 的。`stopped`、`sleeping` 都可以。

返回碼與一秒內回完照「exec」；成功時 stdout 不輸出東西。

### sleep 與 wake

- `sleep <proc id>`：當場收掉（收法同 `kill`），記 `sleeping`。
- `wake <proc id>`：叫醒 `sleeping` 的，做法同 `start`。不是 `sleeping` 的，返回碼非 0；停掉的用 `start`。

### start、sleep、wake 只管 exec 起的

- 對 add 進來的：返回碼非 0。它的起停不歸 kernel 管。
- 對正在跑的 `start`、`wake`，對已經停的 `sleep`：返回碼非 0。
- 失敗時 stdout 用英文說明。

### kernel 停時與再起時

- kernel 停時：還在跑的 proc 一起收掉，記 `sleeping`。
- kernel 再起時：自動叫醒記 `sleeping` 的。

kernel 沒來得及收就死了（例如被 `kill -9`）：它起的 proc 留下的，kernel 不另外收拾，見「kernel 自己沒來得及收就死了」。

## 收拾

### proc 結束時收拾

exec 起的 proc 一結束，kernel 就把它的本體 P 上留下的收請求的入口拿掉（入口見 aos規範/base/req 的「發請求的兩種方式」），連同它的 `P/state`（aos規範/proc 的「state」：結束了的 proc 不留 state）。

- `.sock` 這幾個名字認名字、不認檔案型態：是 unix socket 或普通檔就拿掉，因為 sock 可以是普通檔（aos規範/base/req 細項「sock」的指標檔）。`.in`、`.out` 這幾個名字只拿 FIFO。資料夾、連結不碰。`P/state` 是普通檔，照拿。
- 先收拾，再記 `stopped` 或 `sleeping`。
- 正常停的 proc 已經自己拿掉，kernel 找不到就算了，不算錯。

### add 進來的不收拾

add 進來的 proc：起停不歸 kernel 管，kernel 不替它收拾。

### kernel 自己沒來得及收就死了

kernel 自己沒來得及收就死了：它起的 proc 留下的照舊留著。kernel 再起時不另外掃。

## 多層 kernel

### kernel 底下的 kernel

kernel 自己也可以被另一個 kernel 用 exec 起，成為它底下的一隻 proc：照「exec」，不帶 argv，以 `AOS_PROC_SELF` 為自己的根基。

- 它照 aos規範/proc 答必答的呼叫：`ctl stop`、`state`（`status`）、`log`。最上層的 kernel 也一樣。
- 它起的 proc 拿到的 `AOS_KERNEL` 是它自己的根基。
- 被上一層 `kill`、`sleep`，或自己 `ctl stop`，就是「kernel 停時」：還在跑的先收掉、記 `sleeping`，再結束。
- 被上一層 `start`、`wake`，就是「kernel 再起時」：叫醒記 `sleeping` 的，一層層往下。
