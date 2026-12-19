這份是基礎通用規範的支線「aos 指令」切出來的「說出宣告」：`aos decl X [字…]` 去讀 X 在 `.decl` 裡宣告的，一條一行印出來，不叫 X；`--claims` 印 X include 了什麼；`--check` 在 decl-check.md；細項在檔尾。

# base：aos 指令的說出宣告

← [cmd](readme.md)

`.decl`、「一份宣告」「宣告的鍵」「哪一條宣告來答」「不指定哪一邊時」「宣告只是一句話」「誰寫宣告」見 [decl.md](../decl.md)；「include」「位址」見 [decl-include.md](../decl-include.md)；寫錯時怎樣見 [decl-detail.md](../decl-detail.md)；「help」「help 後面接字」見 [call-help.md](../call-help.md)；「aos help 問誰」見 [help.md](help.md)；「自己印的字與返回碼」見 [main.md](main.md)；`aos call` 怎麼用宣告見 [req.md](req.md) 的「aos call 先看宣告」。下面的 X 是被問的物件。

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

- 它照「.decl」找到 X 的宣告，展開 include，從那裡答。工具的夾照「誰寫宣告」當成一條 `exec`。答的是 X 說的，不是 `aos` 知道的。
- X 是名字以 `.json` 結尾的一般檔（介面檔）：當成一份宣告讀。
- 一條一行：鍵、一個 TAB、那一條的值寫成一行 JSON。
- 不帶字：全部印出來，`.` 在最前面，其他照鍵排。
- 帶字：鍵是這些字開頭的全部印出來。第一個字是 `exec` 或 `req`，只看那一邊；不是，兩邊都看，拿鍵裡 `exec`、`req` 後面的字來比；第一個字是另外六個基礎操作之一時，那個操作的鍵也看，從鍵的第一個字比起。鍵裡的 `<名字>` 對得上任何一個字。只帶一個 `.`：只印 `.` 那一條。
- 沒有這些字開頭的鍵：印「哪一條宣告來答」找到的那一條。第一個字不是 `exec` 或 `req` 時，照「不指定哪一邊時」兩邊各找，找到的都印。
- 寫錯的（讀不成的檔、兩份撞了的鍵、不合的條、寫錯或找不到的 include）：一件一行提醒，印在 stderr。返回碼不因為這些變。
- X 一定要給。沒給是用法錯。

### aos decl 不叫任何東西

對物件帶 `--check` 除外，那會問它的 `help`，見 [decl-check.md](decl-check.md) 的「aos decl --check」。

- 它不發請求，也不跑 X，也不跑別的程式。只讀檔。
- 沒跑著的 X 一樣問。
- 它不看 X 收不收請求、能不能跑，也不判那些字對不對。
- 宣告沒變，再問一次印的一樣。

### aos decl 的返回碼

| 返回碼 | 什麼時候 |
|---|---|
| 0 | 印出了至少一條 |
| 1 | X 在，對這些字沒有宣告。stdout 是空的，stderr 說一句 |
| 2 | 叫法不對：沒給 X、X 不存在、X 前面有 `--check`、`--claims` 以外的旗標，或兩個都有 |

X 沒有宣告的情況：沒有 `.decl` 又不是工具的夾、X 是名字不以 `.json` 結尾的檔、沒有一條來答（`.decl` 是空的夾也是）。

## aos decl --claims

`aos decl --claims X` 印 X 宣稱了什麼：X 的宣告做的每一個 include，與那些 include 進來的又 include 的。

```
$ aos decl --claims X
aos-spec/proc
aos-spec/agent	agent
/abs/path/to/common.json/a
```

- 一個 include 一行，照碰到的順序，同一個位址帶同樣的 `at` 只印一次：位址；掛在字底下的，後面一個 TAB 與 `at` 的字（一層層的接起來，外層在前）。
- `/`、`$AOS_HOME/`、`aos-spec/` 開頭的位址照寫的印；相對的印成它算到的絕對路徑。
- 找不到的 include 也印，提醒印在 stderr。寫錯的一項不印。
- 標記（沒有呼叫的介面）不加任何一條，要在這裡才看得到。

### aos decl --claims 的返回碼

| 返回碼 | 什麼時候 |
|---|---|
| 0 | 印出了至少一行 |
| 1 | X 沒有 include 任何東西；stdout 是空的，stderr 說一句 |
| 2 | 叫法不對，跟不帶 `--claims` 一樣；或 X 後面有字 |

## 細項

### aos decl

- `aos decl .` 問的是現在的資料夾。`aos decl X .` 只問 `.` 那一條。
- X 的寫法跟 `aos exec` 收的一樣，是路徑。X 後面的字不會被接成路徑，也不看 `X/<字>/.decl`。
- X 前面 `-` 開頭的字是旗標，只收 `--check` 或 `--claims`，別的返回碼 2。X 本身是 `-` 開頭的，前面放 `--`。
- 鍵照字元的順序排。
- 提醒行是 `aos: warning: ` 加一句，說是哪個檔、哪個鍵、為什麼不算。

### aos decl 的返回碼

- 那一句是一行 `aos: `：寫出 X 與那些字，說沒有宣告與為什麼，例 `aos: X a ls: nothing declared (X has no .decl)`。
- X 是面向夾、沒有 `.decl`：再多一行，見 aos規範/base/ext 的「面向夾的提示」。
