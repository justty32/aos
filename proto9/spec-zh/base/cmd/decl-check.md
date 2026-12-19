這份是基礎通用規範的支線「aos 指令」切出來的「查宣告」：`aos decl --check X [字…]` 拿 X 的宣告一條一條去問 X 的 `help`，列出對不上的。細項在檔尾。

# base：aos 指令的查宣告

← [cmd](readme.md)

「aos decl」「aos decl 不叫任何東西」「aos decl 的返回碼」見 [decl.md](decl.md)；`.decl` 與它的鍵見 base 的 [decl.md](../decl.md)；「help」「help 後面接字」見 [call-help.md](../call-help.md)；「aos help 問誰」見 [help.md](help.md)；「aos exec」見 [main.md](main.md)。下面的 X 是被問的物件。

## aos decl --check

`aos decl --check X [字…]` 拿 X 的宣告一條一條去問 X 的 `help`，列出對不上的。這是給寫宣告的那一方自己查的；叫的人不用先跑它。

```
$ aos decl --check X
mismatch	req a ls	help: declared "list all letters", aos req X help a has "list the letters"
not declared	req a stats	aos req X help a lists "stats [-j]"
summary	8 entries, 8 checked, 0 skipped	1 mismatch, 1 not declared
```

- 看哪幾條：不帶 `--check` 時印的那幾條裡 `exec`、`req`、`.` 的。操作的鍵不問。
- `req` 的一條：問它上一級的 `help`（`aos req X help <前面的字>`），找第一格第一個字是鍵的最後一個字的那一行，比 `"usage"` 與 `"help"`，有寫的才比。
- 它是動作、又有細項（`"args"` 裡有 `"usage"` 的項、`"stdin"` 是物件、`"example"`）：再照「help 後面接字」問那個動作，後面那幾行每一項要有一行，第一格是它的 `"usage"`（`stdin`、`example`），那句話是它的 `"help"`（`"stdin"` 的 `"help"`、`"example"` 本身）。
- `exec` 的一條：照「aos help 問誰」問被跑的那一邊（X 自己的 exec 的 metatable，或附的程式），比法一樣。照「aos exec」什麼都跑不起來的（沒有 exec 的 metatable，也沒有附的程式），算 mismatch。
- 不比的列成 skipped：`.`、只有 `exec` 或 `req` 一個字的、鍵裡有 `<名字>` 的、`"usage"` 與 `"help"` 都沒寫的、該問的那一級是工具或 `aos help` 自己列的附的程式。
- 另一個方向：每一條的上一級與再上面各級（帶字時只到那些字那一級；有 `<名字>` 的那一級與它底下的不問），`help` 列的字沒有一條宣告（那個字的一條，或它底下的條）的，列成 not declared。這只是告知：不宣告是可以的。`help` 這個字不算。
- 一件一行：種類（`mismatch`、`not declared`、`skipped`）、TAB、鍵、TAB、一句英文。最後一行是 `summary`。
- 它只叫 `help`。`req` 的條要 X 跑著；只看 `exec` 那邊的（例如 `aos decl --check X exec`）不用。

### aos decl --check 的返回碼

| 返回碼 | 什麼時候 |
|---|---|
| 0 | 沒有 mismatch |
| 1 | 有 mismatch；或跟不帶 `--check` 一樣，X 沒有宣告 |
| 2 | 叫法不對，跟不帶 `--check` 一樣；或 X 是介面檔 |
| 126、127 | 要問 `req` 的條時 X 連不上或不收請求，跟 `aos req` 一樣；stdout 是空的 |

## 細項

### aos decl --check

- 同一級的 `help` 只問一次。
- 問一級等不到回答，或它回的不是 0：要問那一級的每一條都是 mismatch，那一句寫出問了什麼、返回碼。等多久是實作的事。
- 問一個動作答回來的第一行是那個動作自己的那一行，不拿來比細項。
