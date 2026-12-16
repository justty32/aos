這份是 mail 規範主線的細項：每一節的標題就是主線那一條的標題。

# mail：細項

← [mail](../readme.md)

## put

- `"title"` 要一行，不空，不含 TAB 與其他控制字元。
- 有 `"topic"` 的，`"topic"` 要是字串，一行，不空，最多 80 字，不含 TAB 與其他控制字元。
- 其他鍵的格式不查。`"to"` 不比對。

## R 跑著與停著時

先放好的信收進信箱時不重查控制字元，所以信箱裡的 `"title"`、`"topic"` 可能含控制字元；`ls`、`mail_notify` 印的時候換成空白。

## send

`-j` 的 JSON：

- `"id"`、`"from"`、`"at"` 由信箱填，不能自己給。
- `"to"`、`"status"` 也不能放進 JSON，只能用 `--to`、`--status` 給。
- `"re"` 只能給一次：`--re` 與 JSON 裡的 `"re"` 不能同時給。

## send 的回信與 topic

- `--re` 只認收到的：給的號碼是自己寄出的那封，返回碼非 0，stdout 用英文說明。
- 那一封已經讀完不在了，`--re` 找不到；要回就用 `--to`，`"re"` 自己放進 `-j` 的 JSON。

## ls

一行一封：

```
號碼 TAB in|out TAB new|seen|- TAB status TAB 對方 TAB at TAB 標題
```

信有 `"topic"` 的，標題後面多一欄 TAB topic（沒有的不多這一欄）。標題與 topic 裡的控制字元印成空白，欄數不變。

## show 與 rm

- `show`：一行一個「鍵: 值」，內文放最後；`-j` 印原樣。
- 有 `"re"` 而信箱裡還有那一封，多印一行它的號碼與標題。

## mail_notify

印的那句例如：

```
[mail] 2 new: #7 REQUEST from main/repo-aos/main (/…/run/main/kernel/procs/repo-aos/kernel/procs/main) [dept-1212]: <標題>; #8 DONE from bob (/…/bob): <標題>. Read: mail show <n> (gone after reading; add --keep to keep it). Reply: mail send --re <n>.
```

- 寄件人寫短名，括號裡寫完整的根基，不截短。短名：根基裡第一個 `kernel/procs` 緊鄰前面的那一段（只一段，不是整個前綴），接上每個 `kernel/procs` 後面那一段，用 `/` 隔開（上例 `main/repo-aos/main`）；根基裡沒有 `kernel/procs` 的，取最後兩段。
- 信有 `"topic"` 的，寄件人後面寫 `[topic]`。標題與 topic 裡的控制字元印成空白。
- 有 `"unread"` 的，接著寫 `N unread from before:` 與同樣的一封一項；`"letters"` 空的就只寫這段。
