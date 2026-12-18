這份是基礎通用規範的支線「aos 指令」切出來的「說出宣告」：`aos decl X [字…]` 去讀 X 在 `.decl` 裡宣告的，一條一行印出來，不叫 X；`--check` 拿它一條一條去問 X 的 `help`；細項在檔尾。

# base：aos 指令的說出宣告

← [cmd](readme.md)

`.decl`、「一份宣告」「宣告的鍵」「哪一條宣告來答」「不指定哪一邊時」「宣告只是一句話」「誰寫宣告」見 [decl.md](../decl.md)；寫錯時怎樣見 [decl-detail.md](../decl-detail.md)；「help」「help 後面接字」見 [call-help.md](../call-help.md)；「aos help 問誰」見 [help.md](help.md)；「自己印的字與返回碼」見 [main.md](main.md)；`aos call` 怎麼用宣告見 [req.md](req.md) 的「aos call 先看宣告」。下面的 X 是被問的物件。

## aos decl

`aos decl X [字…]` 印出 X 宣告它能被怎麼叫。

```
$ aos decl X
.	{"help": "a mail box"}
req a ls	{"help": "list the letters", "changes": false}
req a send	{"help": "send a letter, the text on stdin"}

$ aos decl X a
req a ls	{"help": "list the letters", "changes": false}
req a send	{"help": "send a letter, the text on stdin"}

$ aos decl X req a send --to /abs/root hello
req a send	{"help": "send a letter, the text on stdin"}
```

- 它照「.decl」找到 X 的宣告，從那裡答。工具的夾照「誰寫宣告」當成一條 `exec`。答的是 X 說的，不是 `aos` 知道的。
- 一條一行：鍵、一個 TAB、那一條的值寫成一行 JSON。
- 不帶字：全部印出來，`.` 在最前面，其他照鍵排。
- 帶字：鍵是這些字開頭的全部印出來。第一個字是 `exec` 或 `req`，只看那一邊；不是，兩邊都看，拿鍵裡 `exec`、`req` 後面的字來比。鍵裡的 `<名字>` 對得上任何一個字。只帶一個 `.`：只印 `.` 那一條。
- 沒有這些字開頭的鍵：印「哪一條宣告來答」找到的那一條。第一個字不是 `exec` 或 `req` 時，照「不指定哪一邊時」兩邊各找，找到的都印。
- 寫錯的（讀不成的檔、兩份撞了的鍵、不合的條）：一件一行提醒，印在 stderr。返回碼不因為這些變。
- X 一定要給。沒給是用法錯。

### aos decl 不叫任何東西

`--check` 除外，見「aos decl --check」。

- 它不發請求，也不跑 X，也不跑別的程式。只讀檔。
- 沒跑著的 X 一樣問。
- 它不看 X 收不收請求、能不能跑，也不判那些字對不對。
- 宣告沒變，再問一次印的一樣。

### aos decl 的返回碼

| 返回碼 | 什麼時候 |
|---|---|
| 0 | 印出了至少一條 |
| 1 | X 在，對這些字沒有宣告。stdout 是空的，stderr 說一句 |
| 2 | 叫法不對：沒給 X、X 不存在、X 前面有 `--check` 以外的旗標 |

X 沒有宣告的情況：沒有 `.decl` 又不是工具的夾、X 是檔、沒有一條來答（`.decl` 是空的夾也是）。

## aos decl --check

`aos decl --check X [字…]` 拿 X 的宣告一條一條去問 X 的 `help`，列出對不上的。這是給寫宣告的那一方自己查的；叫的人不用先跑它。

```
$ aos decl --check X
mismatch	req a ls	help: declared "list all letters", aos req X help a has "list the letters"
not declared	req a stats	aos req X help a lists "stats [-j]"
summary	8 entries, 8 checked, 0 skipped	1 mismatch, 1 not declared
```

- 看哪幾條：跟不帶 `--check` 時印的那幾條一樣。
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
| 2 | 叫法不對，跟不帶 `--check` 一樣 |
| 126、127 | 要問 `req` 的條時 X 連不上或不收請求，跟 `aos req` 一樣；stdout 是空的 |

## 細項

### aos decl

- `aos decl .` 問的是現在的資料夾。`aos decl X .` 只問 `.` 那一條。
- X 的寫法跟 `aos exec` 收的一樣，是路徑。X 後面的字不會被接成路徑，也不看 `X/<字>/.decl`。
- X 前面 `-` 開頭的字是旗標，只收 `--check`，別的返回碼 2。X 本身是 `-` 開頭的，前面放 `--`。
- 鍵照字元的順序排。
- 提醒行是 `aos: warning: ` 加一句，說是哪個檔、哪個鍵、為什麼不算。

### aos decl 的返回碼

- 那一句是一行 `aos: `：寫出 X 與那些字，說沒有宣告與為什麼，例 `aos: X a ls: nothing declared (X has no .decl)`。
- X 是面向夾、沒有 `.decl`：再多一行，見 aos規範/base/ext 的「面向夾的提示」。

### aos decl --check

- 同一級的 `help` 只問一次。
- 問一級等不到回答，或它回的不是 0：要問那一級的每一條都是 mismatch，那一句寫出問了什麼、返回碼。等多久是實作的事。
- 問一個動作答回來的第一行是那個動作自己的那一行，不拿來比細項。
