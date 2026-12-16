這份是基礎通用規範的支線「aos 指令」切出來的「只解釋不執行」：`aos which` 說出一個操作會跑哪個 metatable，什麼都不跑。

# base：aos 指令的只解釋不執行

← [cmd](readme.md)

「參數怎麼分」「aos mv」見 [main.md](main.md)；metatable、meta 見 base 的主線。下面的 X 是被操作的物件。

## aos which

只解釋，不執行：不跑任何 metatable，也不發請求。

### 照操作字解釋

`aos which <操作字> [參數…]`：參數跟真的要打的那一串一樣，例 `aos which rm X/a`。操作字收 stat、ls、read、cat、write、create、touch、mkdir、remove、rm、wstat、mv、exec。

- 照「參數怎麼分」到「aos mv」同一套找法，每個路徑印一行。
- 有 metatable 回 0，沒有回 1。好幾個路徑時，其中一個有就回 0。

### -a：列出找過的位置

`aos which -a <操作字> [參數…]`：每個路徑照順序列出找過的每個位置。

### --any：這一夾有沒有

`aos which --any <夾>`：七個操作任何一個在這個夾有 metatable（meta 指的也算）就回 0，否則回 1。不印東西。
