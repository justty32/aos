這份是 base 規範的「aos 指令」支線中分出來的「只解釋不執行」：`aos which` 說某個操作會跑哪個 metatable，或 `aos call` 會選哪一邊，什麼都不跑；細項在檔尾。

# base：aos 指令的只解釋不執行

← [cmd](readme.md)

「參數怎麼分」、「aos mv」見 [main.md](main.md)；metatable、meta 見 base 的主線；「aos call 指令」見 [req.md](req.md)。以下 X 是目標物件。

## aos which

只解釋，什麼都不跑：不跑 metatable，也不送請求。

### 照操作字解釋

`aos which <operation word> [arguments…]`：參數跟你真正要跑的指令一樣，例如 `aos which rm X/a`。接受的操作字：stat、ls、read、cat、write、create、touch、mkdir、remove、rm、wstat、mv、exec。

- 找法跟「參數怎麼分」到「aos mv」一樣，每個路徑印一行。
- 有 metatable 返回 0，沒有返回 1。有好幾個路徑時，只要有一個有就返回 0。

### -a：列出找過的位置

`aos which -a <operation word> [arguments…]`：每個路徑，照順序列出找過的每個位置。

### --any：這一夾有沒有

`aos which --any <folder>`：這一夾對七個操作中的任何一個有 metatable（meta 指到的也算），就返回 0，否則返回 1。什麼都不印。

### call：aos call 會選哪一邊

`aos which call X [words…]`：說 `aos call X [words…]` 會選哪一邊、憑什麼選，依「aos call 指令」（看檔）。一行。

- `aos call` 會送請求或跑東西就返回 0，不會就返回 1：兩邊都回應、兩邊都不回應，或 X 不是夾而且沒東西可跑。
- `-a` 不收 `call`：是用法錯誤。
- X 是 `call` 後的第一個字；跟 `aos call`、`aos exec`、`aos req` 一樣不收旗標：以 `-` 開頭的字，連 `--` 也是 X。

## 細項

### 照操作字解釋

每個路徑印的那一行：

- 有 metatable：`<operation> <path>: <absolute path of the metatable file>`。X 的 meta 指到它時（見 base 主線的「檔名與找法」），行尾加 ` (mapping in <absolute path of the meta>)`。
- 沒有：`<operation> <path>: default (<default command>)`。

### -a：列出找過的位置

- 每行一個 `<place> <yes|no>`。yes 是這個位置算數（見 base 主線細項的「算數的條件」）；no 是不在那裡或不算數。照順序第一個 yes 就是會跑的那個。
- meta 指到的位置排第一。行尾跟「照操作字解釋」一樣。

### call：aos call 會選哪一邊

印的那一行，`<X>` 照輸入的寫：

- 選了一邊：`call <X>: <exec|req>, by <absolute path>`：是 `aos exec` 會跑的東西，或收請求的地方；`.in`/`.out` 寫成 `<…>.in and <…>.out`。
- 兩邊都有：`call <X>: refused, both ways (exec: <…>; req: <…>)`。每一邊的寫法跟上一行「by」後面一樣。
- 兩邊都沒有，X 是夾：`call <X>: nothing (it takes no requests now, and there is nothing to run)`。
- 兩邊都沒有，X 不是夾：`call <X>: exec, default (<X>)`。
