這份是基礎通用規範的支線「aos 指令」切出來的「代發請求」：`aos req` 找 X 收請求的地方、送出請求、印出回覆；簡化用的 `aos call` 先看 X，再照 `aos req` 或 `aos exec` 做。

# base：aos 指令的代發請求

← [cmd](readme.md)

請求、根基、框見 aos規範/base/req；「自己印的字與返回碼」「aos exec」見 [main.md](main.md)；「叫法」見 [call.md](../call.md)。下面的 X 是被操作的物件。

## aos req

`aos req X [argv…]`：照 aos規範/base/req 對 X 發請求。

### 找收請求的地方

照這個順序找：

- X 本身是 sock。
- X 的 meta 指的 `.sock`（aos規範/base/req 的「發請求的兩種方式」）。
- `X/.sock`。
- `X.sock`。
- `X/.in` 加 `X/.out`。
- `X.in` 加 `X.out`。

### 送與收

- 第一行照 aos規範/base/req 的「發請求的兩種方式」寫，stdin 接著送。
- 回覆一邊收一邊拆框（aos規範/base/req 的「返回碼與框」）：`o` 框印到 stdout，`e` 框印到 stderr，資料一到就印。收尾的 N 當返回碼。

### aos req 失敗時

說明照「自己印的字與返回碼」印在 stderr。

| 情況 | 返回碼 |
|---|---|
| 收請求的地方都沒有 | 127 |
| 連不上（見 aos規範/base/req 的「連不上」）：sock 拒絕連線或時限內沒回應、`.in`／`.out` 打不開 | 126 |
| 回覆不完整：沒收尾、框頭讀不懂、收尾之後還有東西 | 125 |

### 不改成跑

不看 X 底下有沒有 `.exec`：不收請求、連不上，都不會改成跑（aos規範/base/req 的「不替人挑邊」）。

## aos call

`aos call X [argv…]` 是在「叫法」那個樣子上面的簡化：它看 X 一次，替叫的人選 `aos req` 或 `aos exec`。

- 先找附的程式：X 是夾、自己沒有 exec 的 metatable，而第一個字指到的 `X/<字>` 是夾、有 exec 的 metatable（見 main.md 的「aos exec」）。有：之後就是 `aos exec X [argv…]`，X 收請求也一樣。
- 沒有：照「找收請求的地方」找收請求的地方。找到了：之後就是 `aos req X [argv…]`，「aos req 失敗時」也照樣。
- 都沒有：之後就是 `aos exec X [argv…]`。
- X 一定要給，沒給是用法錯（返回碼 2）。X 後面的字 `aos` 不解析。

### aos call 只選一次

送出或跑之前就選好，之後不再選。

- 選了請求之後：sock 連不上是 126，回覆不完整是 125。`aos` 不會接著去跑 X。
- 選了跑之後：X 跑不了時，結果照 `aos exec` 的。`aos` 不會接著去發請求。
- 附的程式把字轉成請求，是那支程式自己做的，不是 `aos` 再選一次。所以 `aos call X <領域> …` 叫得到要在叫的人這邊做的字，也叫得到那個領域別的字。
- 要自己指定是哪一種，打 `aos req` 或 `aos exec`。
