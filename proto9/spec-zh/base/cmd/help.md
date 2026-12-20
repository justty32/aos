這份是基礎規範的「aos 指令」支線裡拆出來的「說出什麼能叫」：`aos help X [words…]` 查 X，問它的請求面與執行面，再把兩邊的答案合起來。

# base：說出什麼能叫的 aos 指令

← [cmd](readme.md)

`help`、「help 後面接字」、「被跑的夾只收到 help 時只印」、「附的程式的 help」：見 [call-help.md](../call-help.md)。「要在叫的人這邊做的字」：見 [call.md](../call.md)。「找出哪裡收請求」、「aos call 怎麼叫」：見 [req.md](req.md)。「aos exec」、「自己印的字與返回碼」：見 [main.md](main.md)。工具、`tooldef.json`：見 aos規範/llm 的 tooldef 支線。下面的 X 是被問的物件。

## aos help

`aos help X [words…]` 印出 X 上能叫的東西。要找出來，打 `help`，不用打 `req` 或 `exec`。在 X 後面加字，可以往深處看。

這份是建議出貨的 `aos help` 怎麼做，不是硬性要求。其他 `aos` 實作也該這樣做，但查法和印法可以不同。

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

- 像 `aos call` 一樣只看 X 一次，不試著叫。然後問每一個能用的面，再把答案合起來。
- 被問的每一面仍自己回答 `help`。`aos help` 只挑面、合答案，並用一句話說明哪些答案拿不到。
- 沒給 X 時，印 `aos` 的用法（見「自己印的字與返回碼」）。
- 字裡沒有 `/` 時，`aos help <word>` 解釋 `aos` 的子指令。要查同名的物件，字裡要有 `/`，例如 `./ls`。

### aos help 問誰

依序套用每一個符合的列；不符合的跳過。

| X | `aos help` 做什麼 | 標頭行 |
|---|---|---|
| 收請求（依「找出哪裡收請求」） | 對 X 送 `help [words…]` | `# aos req X [words…]` |
| 有 exec metatable 的夾，沒有 `tooldef.json` | 用 argv `help [words…]` 跑 | `# aos exec X [words…]` |
| 有 exec metatable 又有 `tooldef.json` 的夾：一個工具 | 什麼都不跑；讀 `tooldef.json`，印一行 | `# aos exec X` |
| 沒有 exec metatable 的夾；沒給字 | 什麼都不跑；列出有 exec metatable 的夾 `X/<word>` | `# aos exec X` |
| 沒有 exec metatable 的夾；第一個字指到有 exec metatable 的 `X/<word>` | 對 `X/<word>` 套用上面兩個可執行夾的列，字用 `<word>` 後面的 | `# aos exec X <word> […]` |
| 不收請求的檔 | 什麼都不跑；見「aos help 遇到不能叫的」 | 無 |

- 第一列和別的列可以同時符合，例如跑著的東西附了程式。兩組都印，請求的先印。
- `X/<word>` 的列照「aos exec」的路由走：只看第一個字。
- 工具不收字。它那一行要說明這點，說明參數是 stdin 上的 JSON，再給描述的第一句。
- 在 `X/<word>` 的清單裡，用法就是 `<word>`。工具用描述的第一句；不是工具就寫這裡附了一個程式。各行照名字排序。
- `X/<word>` 的清單看 X 的夾列出的名字，也看 X 的面向清單裡的名字，讀法照 aos規範/base/ext 的「面向夾是什麼」：掛載點可能沒列出面向夾，但用名字還是找得到。名字還是要有一個帶 exec metatable 的夾才會列出來。
- 不要列 X 底下跑著的東西：每一個都是另一個物件。不要列其他基礎操作的 metatable；那些由 `aos which` 說明。

### aos help 印什麼

- 每一組都以 `# aos req …` 或 `# aos exec …` 開頭：就是打的指令，把 `help` 換掉。X 照打的樣子保留。
- 後面接被問那一面原封不動的「用法 TAB 一句話」行，依 `help` 的規定。
- 要叫的話，把標頭的 `# ` 去掉，再接上某一行的用法。如果字已經停在一個動作上，標頭本身就是那個叫法。
- 這些印在 stdout。`aos` 自己的訊息依「自己印的字與返回碼」走 stderr。
- 對沒變的 X 重複查，印出同樣的答案。

### aos help 不起任何東西

- 最多送一個請求、最多跑一個程式。`X/<word>` 的清單只看項目、讀 `tooldef.json`。
- 不起、不叫醒任何東西；只查 X 現在的狀態。
- 給程式空的 stdin。兩邊都不要無限等；放棄並在 stderr 說明。逾時多久由實作決定。
- 絕不跑檔，就算它能執行也一樣。

### aos help 遇到不能叫的

X 存在，但既不收請求，自己也沒有 exec metatable。除非第一個字指到有 exec metatable 的 `X/<word>`（依「aos help 問誰」查），否則套用這條。

- 在 stderr 印一句話，說 X 是什麼、接著該打什麼。例如：一個停掉的東西；一個普通的夾，用 `aos ls X` 查看。
- 夾沒給字時，還是要在 stdout 的標頭下印 `X/<word>` 清單：工具箱列出它的工具。如果什麼都沒附，stdout 就是空的。
- 可執行檔，依檔自己的約定建議 `aos exec X`；不然建議 `aos read X`。
- 返回碼 1。

### aos help 的返回碼

| 返回碼 | 什麼時候 |
|---|---|
| 0 | 印出了一組，而且「aos help 遇到不能叫的」不適用 |
| 1 | X 本身不能叫；見「aos help 遇到不能叫的」 |
| 2 | 叫錯了：X 不存在，或被問的面都不認得這些字 |

- 一面有答案、另一面不認得這些字時，只印有答案的那組，返回 0。
- 一面有答案、另一面是別的失敗時，印有答案的那組，在 stderr 用一句話說明另一面的失敗，返回 0。
- 沒有任何一面認得這些字時，把被問各級的 stdout 原封不動送出，不加標頭。
