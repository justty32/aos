這份是基礎通用規範的支線「aos 指令」切出來的「代發請求」：`aos req` 找 X 收請求的地方、送出請求、印出回覆；簡化用的 `aos call` 先看 X，再照 `aos req` 或 `aos exec` 做；細項在檔尾。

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

`aos call X [argv…]` 是在「叫法」那個樣子上面的簡化：它看 X 一次，只有一邊叫得到時，替叫的人選 `aos req` 或 `aos exec`。

先看 X 的宣告（見「aos call 先看宣告」）。宣告沒有替這些字答的、或 X 沒有宣告，才照下面看檔案：

- exec 那邊：`aos exec X [argv…]` 有東西可跑（見 main.md 的「aos exec」）。也就是有附的程式（X 是夾、自己沒有 exec 的 metatable，而第一個字指到的 `X/<字>` 是夾、有 exec 的 metatable），或 X 自己跑得動（X 是夾、有 exec 的 metatable，或 X 是可執行檔）。
- req 那邊：照「找收請求的地方」找得到收請求的地方。
- 只有 exec 那邊：之後就是 `aos exec X [argv…]`。
- 只有 req 那邊：之後就是 `aos req X [argv…]`，「aos req 失敗時」也照樣。
- 兩邊都有：不選，返回碼 2，什麼都不送、不跑；stderr 一行說兩邊各憑哪個檔，要人打 `aos exec X [argv…]` 或 `aos req X [argv…]`（見下面細項的「aos call」）。
- 兩邊都沒有：X 是夾，返回碼 126（見下面細項的「aos call」）；X 不是夾，之後就是 `aos exec X [argv…]`。
- X 一定要給，沒給是用法錯（返回碼 2）。X 後面的字 `aos` 不解析。

### aos call 先看宣告

X 有宣告時（見 base 的 [decl.md](../decl.md)），`aos call` 先拿 X 後面的字照那裡的「不指定哪一邊時」兩邊各找一次。宣告只是讀檔，不叫 X。

- 只有一邊有答的那一條：就是那一邊。檔案看起來兩邊都有也一樣。
- 兩邊都有：跟檔案兩邊都有時一樣不選：返回碼 2，什麼都不送、不跑。那一行裡兩邊各寫成 `"<鍵>" in <宣告檔的絕對路徑>`，例 `exec: "exec a open" in /r/X/.decl/a.json`。
- 兩邊都沒有：照上面看檔案。
- 宣告寫錯的，跟 `aos decl` 一樣一件一行提醒（見 [decl.md](decl.md) 的「aos decl」）。

照宣告選了一邊，`aos` 自己送不出、跑不起來（`aos req` 或 `aos exec` 自己印了失敗的那一行）：再多印一行，說照哪一條選的。X 回的返回碼不算，不多印。

```
aos: aos call chose aos <exec|req> by the declaration "<鍵>" in <宣告檔的絕對路徑>
```

### aos call 只選一次

送出或跑之前就選好，之後不再選。

- 選了請求之後：sock 連不上是 126，回覆不完整是 125。`aos` 不會接著去跑 X。
- 選了跑之後：X 跑不了時，結果照 `aos exec` 的。`aos` 不會接著去發請求。
- 照宣告選的也一樣：宣告過期、那一邊失敗，就是失敗，不換邊。
- 附的程式把字轉成請求，是那支程式自己做的，不是 `aos` 再選一次。X 跑著時附的程式與收請求的地方都在，`aos call X <領域> …` 是兩邊都有：要在叫的人這邊做的字打 `aos exec`，別的字打 `aos exec` 或 `aos req` 都行。
- 要自己指定是哪一種，打 `aos req` 或 `aos exec`。

## 細項

### 送與收

- stdin 是終端機時不特別處理，照樣直接讀。
- 對方先關了連線時，還沒送完的 stdin 安靜丟掉，不算錯。
- sock 的路徑長過系統對 sock 位址的限制，也照樣連得上。

### aos req 失敗時

- 收請求的地方都沒有：`aos: <X> takes no requests now (no .sock, no .in/.out there): it is not running, or it never takes requests`
- 連不上：`aos: <X> is not running (cannot connect: <原因>)`
- 回覆不完整：照 aos規範/base/req 的「回覆不完整」說明，請人去看對方的 log，例 `aos: the reply from <X> ended without its closing frame "x N" …`、`aos: the reply from <X> is not in frames …`。這行排在回覆內容全部印完之後，印在 stderr。

### aos call

X 是夾，收請求的地方都沒有，`aos exec` 也沒有東西可跑：返回碼 126，那一行把兩樣都說出來。

```
aos: <X> takes no requests now and has no exec metatable: it is not running, and there is nothing to run
```

兩邊都有（見本檔的規則「aos call」）：返回碼 2，什麼都不送、不跑，那一行說兩邊各憑什麼。

```
aos: <X> answers both ways (exec: <檔>; req: <地方>); nothing done, aos call does not choose: type aos exec <X> <字…> or aos req <X> <字…>
```

`<檔>` 是 `aos exec` 會跑的那支的絕對路徑；`<地方>` 是 sock，或 `.in` 與 `.out`；`<字…>` 是 X 後面的字，照殼的引號規矩寫。

其他的失敗，印的跟 `aos req` 或 `aos exec` 一樣。

X 是面向夾時，上面幾種失敗與 `aos help` 會多印一行：見 aos規範/base/ext 的「面向夾的提示」。
