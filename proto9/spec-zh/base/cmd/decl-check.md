這份是基礎通用規範的支線「aos 指令」切出來的「查宣告」：`aos decl --check X [字…]` 把 X 的宣告連起來查：每一條（自己的或 include 進來的）去對 X 的 `help` 或 metatable 檔，再列出解不開的 include 與衝突的鍵。細項在檔尾。

# base：aos 指令的查宣告

← [cmd](readme.md)

「aos decl」「aos decl 不叫任何東西」「aos decl 的返回碼」「aos decl --claims」見 [decl.md](decl.md)；`.decl`、它的鍵、「宣告只是一句話」見 base 的 [decl.md](../decl.md)；「位址」「同一個鍵出現兩次」「找不到」「繞圈」見 [decl-include.md](../decl-include.md)；「檔名與找法」見 [main-metatable.md](../main-metatable.md)；「help」「help 後面接字」見 [call-help.md](../call-help.md)；「aos help 問誰」見 [help.md](help.md)；「aos exec」見 [main.md](main.md)。下面的 X 是被問的物件。

## aos decl --check

`aos decl --check X [字…]` 拿 X 的宣告去對 X，列出對不上的、解不開的、衝突的。這是寫宣告的那一方自己的工具。沒有誰會替你跑它：X 起來時、被叫時都不查，叫的人也不用先跑它。

```
$ aos decl --check X
mismatch	req a ls	help: declared "list all letters", aos req X help a has "list the letters"
mismatch	read	declared, but X has no read metatable (looked for X/.ls, X/.read)
not declared	req a stats	aos req X help a lists "stats [-j]"
unresolved	aos-spec/agent/mail (at a)	included by X/.decl: no aos-spec/agent/mail in /opt/aos/iface
clash	req a rm	A.json and B.json disagree on it (met in X/.decl); it is not declared
summary	9 entries, 9 checked, 0 skipped	2 mismatch, 1 not declared, 1 unresolved, 1 clash
```

- 看哪幾條：不帶 `--check` 時印的那幾條。include 進來的跟 X 自己的一樣查，鍵用 X 那邊的樣子（帶著 `at` 的字）；它對不上時，那一句也寫出它是從哪一份宣告來的。
- `req` 的一條：問它上一級的 `help`（`aos req X help <前面的字>`），找第一格第一個字是鍵的最後一個字的那一行，比 `"usage"` 與 `"help"`，有寫的才比。
- 它是動作、又有細項（`"args"` 裡有 `"usage"` 的項、`"stdin"` 是物件、`"example"`）：再照「help 後面接字」問那個動作，後面那幾行每一項要有一行，第一格是它的 `"usage"`（`stdin`、`example`），那句話是它的 `"help"`（`"stdin"` 的 `"help"`、`"example"` 本身）。
- `exec` 的一條：照「aos help 問誰」問被跑的那一邊（X 自己的 exec 的 metatable，或附的程式），比法一樣。照「aos exec」什麼都跑不起來的（沒有 exec 的 metatable，也沒有附的程式），算 mismatch；只有 `exec` 一個字的鍵也一樣。
- 操作的鍵（第一個字是 `stat`、`read`、`write`、`create`、`remove`、`wstat`）：X 要有那個操作的 metatable，照「檔名與找法」找，而且能執行。不然算 mismatch，那一句寫出找過哪些檔。不問它的 `help`。
- 不比的列成 skipped：`.`、只有 `exec` 或 `req` 一個字的、鍵裡有 `<名字>` 的、`"usage"` 與 `"help"` 都沒寫的、該問的那一級是工具或 `aos help` 自己列的附的程式。
- 另一個方向：每一條的上一級與再上面各級（帶字時只到那些字那一級；有 `<名字>` 的那一級與它底下的不問），`help` 列的字沒有一條宣告（那個字的一條，或它底下的條）的，列成 not declared。這只是告知：不宣告是可以的。`help` 這個字不算。
- `unresolved`：照「找不到」解不開的每個 include，與照「繞圈」又碰到的每一份宣告。鍵那一格是 `aos decl --claims` 印的那個位址，掛在字底下的再接 ` (at <字>)`。
- `clash`：照「同一個鍵出現兩次」，兩份宣告給的不一樣（兩個 include，或 `.decl` 夾裡的兩個檔）而沒有宣告的每個鍵。鍵那一格是 X 那邊會有的樣子；那一句寫出是哪幾份宣告。
- X 是介面檔（名字 `.json` 結尾的一般檔案）：不問任何跑著的東西，也不找 metatable。每一條都算 skipped，不各印一行；`unresolved` 與 `clash` 照列。
- 一件一行：種類（`mismatch`、`not declared`、`skipped`、`unresolved`、`clash`）、TAB、鍵、TAB、一句英文。最後一行是 `summary`。
- 它只叫 `help`。`req` 的條要 X 跑著；只看 `exec` 那邊的（例如 `aos decl --check X exec`）不用。

### aos decl --check 的返回碼

| 返回碼 | 什麼時候 |
|---|---|
| 0 | 沒有 mismatch、unresolved、clash（`not declared` 與 `skipped` 不算） |
| 1 | 有 mismatch、解不開的 include 或 clash；或跟不帶 `--check` 一樣，X 對這些字沒有宣告，也沒有解不開的、衝突的 |
| 2 | 叫法不對，跟不帶 `--check` 一樣 |
| 126、127 | 要問 `req` 的條時 X 連不上或不收請求，跟 `aos req` 一樣；stdout 是空的 |

## 細項

### aos decl --check

- 同一級的 `help` 只問一次。
- 問一級等不到回答，或它回的不是 0：要問那一級的每一條都是 mismatch，那一句寫出問了什麼、返回碼。等多久是實作的事。
- 問一個動作答回來的第一行是那個動作自己的那一行，不拿來比細項。
- 操作的鍵後面還有字的（`stat x`），照只有那個操作來查：metatable 是 X 上那個操作的。找過的地方都沒有能執行的檔時，點名第一個有檔的，說它不能執行。
- `unresolved` 與 `clash` 不管帶什麼字都列：它們說的是這份宣告，不是某一條。帶的字沒有一條答時也照列，連同 summary。
- 介面檔的 summary 是 `N entries, 0 checked, N skipped`。
