這份是基礎通用規範的支線「aos 指令」切出來的「說出能叫什麼」：`aos help X [字…]` 看 X 一次，收請求的那邊與被跑的那邊都問，把答的分組印出來。

# base：aos 指令的說出能叫什麼

← [cmd](readme.md)

`help`、「help 後面接字」「被跑的夾只收到 help 時只印」「附的程式的 help」見 [call-help.md](../call-help.md)；「要在叫的人這邊做的字」見 [call.md](../call.md)；「找收請求的地方」「aos call」見 [req.md](req.md)；「aos exec」「自己印的字與返回碼」見 [main.md](main.md)；工具、`tooldef.json` 見 aos規範/llm 的支線 tooldef。下面的 X 是被問的物件。

## aos help

`aos help X [字…]` 印出 X 能叫什麼。不知道能對 X 做什麼，就把 `req`／`exec` 換成 `help`。要深看，把字接在 X 後面。

這份寫的是出廠的 `aos help` 做什麼。這是建議的做法，不是一定要的：別的 `aos` 指令建議照做，也可以問得、印得不一樣。

```
$ aos help X
# aos req X
ls	list what is here
a	the domain a
# aos exec X
a	a program attached here

$ aos help X a
# aos req X a
open [--wait [S]]	open it
close	close it
# aos exec X a
open -a	open it and put this terminal on it
```

- 它看 X 一次（跟 `aos call` 一樣只看），不試。然後有的那幾邊都問，合起來印。
- `help` 還是誰被問誰答。`aos help` 只選邊、把答的合起來、替不會答的說一句。
- 不帶 X 的 `aos help` 印 `aos` 自己的用法（見「自己印的字與返回碼」）。
- `aos help <字>`：字裡沒有 `/`，又是 `aos` 的子指令，就講那個子指令。物件剛好叫那個名字，寫成帶 `/` 的，例如 `./ls`。

### aos help 問誰

成立的每一列都問，照這個順序；不成立的跳過。

| X | `aos help` 做什麼 | 標頭行 |
|---|---|---|
| 收請求（照「找收請求的地方」） | 對 X 發請求 `help [字…]` | `# aos req X [字…]` |
| 夾，有 exec 的 metatable，沒有 `tooldef.json` | 帶著 argv `help [字…]` 跑它 | `# aos exec X [字…]` |
| 夾，有 exec 的 metatable，也有 `tooldef.json`：工具 | 不跑。讀 `tooldef.json`，印一行 | `# aos exec X` |
| 夾，沒有 exec 的 metatable；沒帶字 | 不跑。有 exec 的 metatable 的每個夾 `X/<字>` 印一行 | `# aos exec X` |
| 夾，沒有 exec 的 metatable；第一個字指到的夾 `X/<字>` 有 | 對 `X/<字>` 照上面「夾，有 exec 的 metatable」那兩列做，帶 `<字>` 後面的字 | `# aos exec X <字> […]` |
| 不收請求的檔 | 不跑；見「aos help 遇到不能叫的」 | 無 |

- 第一列與後面其中一列可以同時成立，例如跑著的東西又有附的程式。兩組都印，請求那組在前。
- `X/<字>` 那兩列照「aos exec」的轉法：只看第一個字。
- 工具不收字。它那一行寫明這件事、寫明參數是 stdin 的 JSON，再給它描述的第一句。
- 列 `X/<字>` 時，用法是 `<字>`。工具的那一句話是它描述的第一句；別的寫這裡附著一支程式。各行照名字排。
- `X/<字>` 那份清單看 X 的夾列出的名字，也看 X 的面向清單裡的名字，讀法照 aos規範/base/ext 的「面向夾是什麼」：掛載可以不列面向夾，但照名字找得到。名字照樣要指到有 exec 的 metatable 的夾才列。
- 不列 X 底下跑著的東西：那是另一個物件。別的基礎操作的 metatable 也不列：那是 `aos which` 講的。

### aos help 印什麼

- 每一組開頭一行標頭：`# aos req …` 或 `# aos exec …`。它就是叫的人打的那行把 `help` 換掉。X 照他打的寫。
- 底下是被問的那一邊印的行，原樣：照「help」的「用法 TAB 一句話」。
- 要叫：標頭行去掉 `# `，後面接某一行的用法。字走到一個動作時，標頭行本身就是那個呼叫。
- 這些都在 stdout。`aos` 自己的話照「自己印的字與返回碼」在 stderr。
- 再問一次沒變的 X，印出來一樣。

### X 不收請求時讀宣告

X 現在不收請求（沒有收請求的地方，或連不上），又有 `.decl` 時，請求那一組改從宣告印。X 收請求時照舊問它，不看宣告；沒有宣告也照舊。`.decl` 與「哪一條宣告來答」見 [decl.md](../decl.md)。

- 標頭行是 `# aos req X [字…] (from the declaration <.decl 的路徑>, not from X: it takes no requests now)`。要叫時去掉括號那一段。
- 字走到一級：`req` 加這些字後面緊接的每個字一行，照鍵排。那個字自己有一條的，印那一條的 `"usage"`（沒寫就是那個字）與 `"help"`；只是更深的條經過的，那句話寫 `(a level; what is under it is declared)`。
- 字走到一個動作（有一條剛好是這些字，底下沒有更深的條）：照「help 後面接字」印。先是那一條的那一行，再來 `"args"` 裡有 `"usage"` 的每一項一行；`"stdin"` 是物件的多一行 `stdin`，有 `"example"` 的多一行 `example`。
- 沒寫 `"help"` 的，那句話寫 `(declared without a sentence)`。
- 宣告對這些字沒有 `req` 的條：請求那一組不印，其餘照舊。
- 連不上時，stderr 照舊說一句。宣告寫錯的，跟 `aos decl` 一樣一件一行提醒在 stderr。
- 只有 `tooldef.json` 的工具夾不算有宣告。
- 從宣告印出了一組，就不是「aos help 遇到不能叫的」：返回碼 0。

### aos help 不起任何東西

- 它最多發一個請求、跑一支程式。列 `X/<字>` 時只看那裡有什麼、讀 `tooldef.json`。
- 它不起、不叫醒任何東西：X 現在是什麼樣就問什麼樣。
- 它跑的程式拿到空的 stdin。兩邊 `aos` 都不會一直等：等不到就放棄，在 stderr 說一句。等多久是實作的事。
- 檔一律不跑，能不能執行都一樣。

### aos help 遇到不能叫的

X 在，但 X 自己兩種都不能叫：不收請求，自己也沒有 exec 的 metatable。第一個字指到的夾 `X/<字>` 有 exec 的 metatable 時不算這一條；那時照「aos help 問誰」問那支程式。

- stderr 一句，說 X 是什麼、接著打什麼。例：沒跑著的東西；一般的夾，用 `aos ls X` 看裡面。
- X 是夾、又沒帶字時，`X/<字>` 那份清單照樣印在 stdout，上面有它的標頭行：工具箱會列出每個工具。底下沒附東西，stdout 就是空的。
- X 是檔時，那一句對可執行檔說用 `aos exec X` 跑、收什麼照它自己的約定，對其他的檔說用 `aos read X` 讀。
- 返回碼 1。

### aos help 的返回碼

| 返回碼 | 什麼時候 |
|---|---|
| 0 | 印出了一組，而且不是「aos help 遇到不能叫的」 |
| 1 | X 自己不能叫；見「aos help 遇到不能叫的」 |
| 2 | 叫法不對：X 不存在，或被問的每一邊都不認得那些字 |

- 一邊答了、另一邊不認得那些字：只印答了的那組，返回碼 0。
- 一邊答了、另一邊因為別的原因失敗：印答了的那組，另一邊在 stderr 說一句，返回碼 0。
- 每一邊都不認得那些字：被問的那一級在 stdout 印的說明原樣交出來，不加標頭行。
