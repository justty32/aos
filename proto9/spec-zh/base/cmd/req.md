這份是基礎通用規範的支線「aos 指令」切出來的「代發請求」：`aos req` 找 X 收請求的地方、送出請求、印出回覆。

# base：aos 指令的代發請求

← [cmd](readme.md)

請求、根基、框見 aos規範/base/req；「自己印的字與返回碼」見 [main.md](main.md)。下面的 X 是被操作的物件。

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
