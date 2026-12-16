這份是 kernel 規範的支線「exec 的旗標」：`exec --cwd`、`exec --name`、`exec --env`，叫的人替這隻 proc 給 cwd、proc id、多幾個環境變數；細項在檔尾。

# kernel：exec 的旗標

← [kernel](readme.md)

這三個旗標可以一起給，順序不拘。

`exec` 本身、target、proc id、`start`、`wake`、kernel 再起時見主線；基礎操作 exec 見 aos規範/base。X 是 kernel 的根基。

## exec --cwd

`exec --cwd <絕對路徑> <target>`：target 起來時的 cwd 就是它。

不給 `--cwd` 時，target 的 cwd 是它的本體夾。

## exec --name

`exec --name <名字> <target>`：這隻 proc 的 proc id 就是 `<名字>`，kernel 不另取。`exec` 的 stdout 最後一行印的就是它。

不給 `--name` 時，proc id 由 kernel 自己取。

## exec --env

`exec --env <名字>=<值> <target>`：target 起來時的 env 多這一個。

- kernel 自己 env 裡有同名的，用給的這個。
- 可以給好幾個：`--env A=1 --env B=2`。
- 提醒：kernel 不展開 `~`。值以 `~/` 開頭或就是 `~` 的不收；要家目錄就寫展開後的絕對路徑，例如 `--env CLAUDE_CONFIG_DIR=$HOME/.claude`。
- 這組 env 跟著這隻 proc：`start`、`wake`、kernel 再起時叫醒，都帶同一組。起了之後不能改。

不給 `--env` 時沒有多的。

## 細項

### exec --cwd

- 只收絕對路徑，照 aos規範/proc 的「絕對路徑怎麼認」認。
- 給的路徑不存在或不是資料夾：返回碼非 0，stdout 用英文說明。
- target 自己的規範可以再定沒給 `--cwd` 時用什麼。
- `--cwd` 跟著這隻 proc：`start`、`wake`、kernel 再起時叫醒都沿用。

### exec --name

`<名字>` 的規矩：

- 只收英文字母、數字與 `_`、`-`、`.` 這幾個字。
- 第一個字不能是 `-` 或 `.`。
- 最長 64 個字，不能是空的。
- 所以不會有 `/`、空白，也不會是 `.` 或 `..`。
- 這台機器的檔案系統不能拿來當資料夾名的名字也不收。在 Windows 上：結尾是 `.` 的名字，與保留的裝置名，不分大小寫、帶不帶副檔名都算（`con`、`prn`、`aux`、`nul`、`com1` 到 `com9`、`lpt1` 到 `lpt9`；`nul.txt` 也是）。

不合的：返回碼非 0，stdout 用英文說明，什麼都不起。`X/kernel/procs/<名字>` 不建，`ls` 裡沒有。

已經有同名的 proc（跑著、停著、睡著、add 進來的都算），或 `X/kernel/procs/<名字>` 已經在：返回碼非 0，stdout 用英文說明，什麼都不起。不替它改名、不加編號：名字是叫的人給的，悄悄換掉他會找不到。檔案系統不分大小寫的地方（Windows），跟已有的名字只差大小寫的，算已經在。

### exec --env

target 的 env 本來就是 kernel 自己的 env（見 aos規範/base 的「exec」），再加 `AOS_PROC_SELF`、`AOS_KERNEL`，不帶 `AOS_MT_BUSY`（見主線細項「exec」）。

寫法：

- 同一個名字給兩次，用後面那個。
- `<名字>` 只收英文字母、數字與 `_`，第一個字不能是數字，不能是空的。
- `<值>` 是第一個 `=` 後面的全部：可以是空的、可以再有 `=`，不能有換行。
- `<值>` 不能以 `~/` 開頭，也不能就是 `~`：照原樣傳下去，用的程式會把它當成相對路徑，落在 cwd 底下的 `~` 夾。
- 不合的（含沒有 `=`）：返回碼非 0，stdout 用英文說明，什麼都不起。

不收的名字，給了就返回碼非 0，stdout 用英文說明，什麼都不起：

- `AOS_PROC_SELF`、`AOS_KERNEL`：kernel 自己給的。
- `AOS_MT_BUSY`：kernel 起 proc 時不帶的。
- `AOS_OBJ`、`AOS_OP`：跑的那一方自己設的（見 aos規範/base 的「metatable 程式誰跑」）。

只進 target 的 env：

- kernel 找 target 的 exec metatable 時，用的是 kernel 自己的 `AOS_MTPP`。`--env` 給的 `AOS_MTPP` 不影響這一步。
- target 自己的規範起來時會丟掉的變數，照它的規範。

target 是 kernel 時（見主線「kernel 底下的 kernel」），它起的 proc 從它的 env 拿到同一組，一層層往下。

值可能是密鑰：

- kernel 不把值印出來：log、失敗時的說明都只寫名字。`ls`、`ls -l` 不列 env；`ls -j` 只列名字（見支線 [ls.md](ls.md)）。
- 名單存檔只讓擁有者讀寫。存在哪是實作，見主線「名單與狀態存在哪」。
- 名單存檔關掉時（見支線 [registry.md](registry.md)）：值只在 kernel 的記憶體裡，不落地。kernel 再起後不認得這隻 proc，也就沒有這組可帶；再起時的叫醒也不發生。
