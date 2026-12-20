這份講「替使用者發請求」，是從基礎規範的「aos 指令」支線分出來的：`aos req` 發請求並印回覆；`aos call` 先看 X，再選 `aos req` 或 `aos exec`；細項在檔尾。

# base：替使用者發請求的 aos 指令

← [cmd](readme.md)

請求、根基、框見 aos規範/base/req。「自己印的字與返回碼」和「aos exec」見 [main.md](main.md)。「叫法」見 [call.md](../call.md)。下面的 X 是目標物件。

## aos req

`aos req X [argv…]`：照 aos規範/base/req 向 X 發請求。

### 找收請求的地方

照這個順序找：

- X 本身是 sock。
- X 的 meta 指到的 `.sock`（見 aos規範/base/req 的「發請求的兩種方式」）。
- `X/.sock`。
- `X.sock`。
- `X/.in` 加 `X/.out`。
- `X.in` 加 `X.out`。

### 收發

- 第一行照 aos規範/base/req 的「發請求的兩種方式」寫，再送 stdin。
- 把來的回覆切成框（見 aos規範/base/req 的「返回碼與框」）。`o` 的資料馬上印到 stdout，`e` 的資料馬上印到 stderr。用結束框裡的 N 當返回碼。

### aos req 失敗時

照「自己印的字與返回碼」在 stderr 印一則說明。

| 情況 | 返回碼 |
|---|---|
| 找不到請求入口 | 127 |
| 連不上（見 aos規範/base/req 的「連不上」）：sock 拒絕或逾時，或 `.in` / `.out` 打不開 | 126 |
| 回覆不完整：缺結束框、讀不了框頭，或結束框後面還有資料 | 125 |

### 不改成跑

X 不能收請求或連不上時，不要去看 X 有沒有 `.exec`，也不要改成跑（見 aos規範/base/req 的「不替人挑邊」）。

## aos call

`aos call X [argv…]` 簡化「叫法」：只看 X 一次，只有一邊能叫時，替叫的人選 `aos req` 或 `aos exec`。

看檔：

- exec 這邊：`aos exec X [argv…]` 有東西可跑（見 main.md 的「aos exec」）。那是附掛的程式（X 是沒有自己 exec metatable 的夾，且第一個字指到一個有的 `X/<word>` 夾），或是 X 自己跑（X 是有 exec metatable 的夾，或 X 是可執行的檔）。
- req 這邊：照「找收請求的地方」找到請求入口。
- 只有 exec 這邊：用 `aos exec X [argv…]`。
- 只有 req 這邊：用 `aos req X [argv…]`，含「aos req 失敗時」。
- 兩邊都有：兩邊都不選。返回碼 2，不送也不跑；在 stderr 印一行，說出兩邊各靠哪個檔，並請人用 `aos exec X [argv…]` 或 `aos req X [argv…]`（見下面細項的「aos call 的訊息」）。
- 兩邊都沒有：X 是夾就返回碼 126（見下面細項的「aos call 的訊息」）；不然用 `aos exec X [argv…]`。
- X 一定要給；沒給是用法錯誤（返回碼 2）。`aos` 不解析 X 後面的字。

### aos call 只選一次

送或跑任何東西之前先選。選了就不再選。

- 選了請求後，連不上返回 126，回覆不完整返回 125。之後不要再跑 X。
- 選了跑之後，X 跑不起來就用 `aos exec` 定的結果。之後不要再發請求。
- 附掛的程式會自己把字當請求轉出去，這不算 `aos` 再選一次。X 跑著時，它的附掛程式和請求入口都在，所以 `aos call X <domain> …` 會兩邊都找到：叫的人這邊的字請打 `aos exec`，領域的其他字請打 `aos exec` 或 `aos req`。
- 想自己指定，就用 `aos req` 或 `aos exec`。

## 細項

### 收發

- stdin 是終端機時，不做特別處理，照常直接讀。
- 對方先關連線時，還沒送出的 stdin 默默丟掉；這不算錯。
- sock 路徑比系統對 sock 位址的上限還長，仍然可以連上。

### aos req 失敗時

- 沒有收請求的地方：`aos: <X> takes no requests now (no .sock, no .in/.out there): it is not running, or it never takes requests`
- 連不上：`aos: <X> is not running (cannot connect: <reason>)`
- 回覆不完整：照 aos規範/base/req 的「回覆不完整」說明，並請讀的人去看另一邊的 log，例如 `aos: the reply from <X> ended without its closing frame "x N" …`、`aos: the reply from <X> is not in frames …`。這一行要等所有回覆內容都印完，再印在 stderr。

### aos call 的訊息

X 是夾，沒有收請求的地方，`aos exec` 也沒東西可跑：返回碼 126，那一行要說出兩邊都沒有。

```
aos: <X> takes no requests now and has no exec metatable: it is not running, and there is nothing to run
```

兩邊都有（見本檔 aos call 那一條）：返回碼 2，不送也不跑；那一行要說出兩邊各靠什麼。

```
aos: <X> answers both ways (exec: <file>; req: <place>); nothing done, aos call does not choose: type aos exec <X> <words…> or aos req <X> <words…>
```

`<file>` 是 `aos exec` 會跑的絕對路徑；`<place>` 是 sock，或 `.in` 和 `.out`；`<words…>` 是 X 後面的字，加上 shell 引號。

其他失敗都印 `aos req` 或 `aos exec` 印的東西。

X 是面向夾時，上面有些失敗和 `aos help` 會多印一行：見 aos規範/base/ext 的「面向夾的提示」。
