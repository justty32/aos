這份是 kernel 規範的「exec 的旗標」支線：`exec --cwd`、`exec --name`、`exec --env`，讓叫的人給 proc 一個 cwd、一個 proc id，和額外的環境變數；細項在最後。

# kernel：exec 的旗標

← [kernel](readme.md)

這三個旗標可以一起給，順序不限。

`exec` 本身、目標、proc id、`start`、`wake`、kernel 再起時：見主線。基礎操作 exec：見 aos規範/base。X 是 kernel 的根基。

## exec --cwd

`exec --cwd <absolute path> <target>`：把這個路徑當作目標一開始的 cwd。

沒有 `--cwd` 時，目標的 cwd 是它的本體夾。

## exec --name

`exec --name <name> <target>`：把 `<name>` 當作這個 proc 的 proc id；kernel 不會另外挑一個。`exec` 的 stdout 最後一行會印出它。

沒有 `--name` 時，kernel 自己挑 proc id。

## exec --env

`exec --env <name>=<value> <target>`：把這個變數加進目標一開始的 env。

- 如果 kernel 自己的 env 有同名的，用給的值。
- 可以給好幾個：`--env A=1 --env B=2`。
- 提醒：kernel 不展開 `~`。開頭是 `~/` 或只有 `~` 的值會被拒絕；要指 home 夾時，寫展開後的絕對路徑，例如 `--env CLAUDE_CONFIG_DIR=$HOME/.claude`。
- 這組環境變數跟著 proc 走：`start`、`wake`，以及 kernel 再起時的喚醒，都帶著同一組。起來之後不能改。

沒有 `--env` 時，什麼都不加。

## 細項

### exec --cwd

- 只收絕對路徑，認法依 aos規範/proc 的「絕對路徑怎麼認」。
- 給的路徑不存在、或不是夾，就回傳非零的返回碼，並在 stdout 用英文說明。
- 目標自己的規範可以定義沒有 `--cwd` 時用的 cwd。
- `--cwd` 跟著這個 proc 走：`start`、`wake`，以及 kernel 再起時的喚醒，都會保留它。

### exec --name

「`<name>`」的規則：

- 只收英文字母、數字，以及字元 `_`、`-`、`.`。
- 第一個字元不能是 `-` 或 `.`。
- 最多 64 個字元，且不能是空的。
- 因此絕不含 `/` 或空白，也絕不會是 `.` 或 `..`。
- 機器的檔案系統不能當夾名的名字也會被拒絕。在 Windows 上：結尾是 `.` 的名字，以及任何大小寫、有或沒有副檔名的保留裝置名（`con`、`prn`、`aux`、`nul`、`com1` 到 `com9`、`lpt1` 到 `lpt9`；還有 `nul.txt`）。

名字不合規，就回傳非零的返回碼，在 stdout 用英文說明，什麼都不起。不要建立 `X/kernel/procs/<name>`，也不要列在 `ls` 裡。

如果同名的 proc 已存在（跑著的、停了的、睡著的、或加入的，都算），或 `X/kernel/procs/<name>` 已存在，就回傳非零的返回碼，在 stdout 用英文說明，什麼都不起。不要改名，也不要加數字：名字是叫的人給的，悄悄改掉會讓他找不到這個 proc。檔案系統不分大小寫的地方（Windows），只有大小寫不同的名字，也算已存在。

### exec --env

目標的 env 一開始是 kernel 自己的 env（見 aos規範/base 的「exec」），再加上 `AOS_PROC_SELF` 和 `AOS_KERNEL`，但不含 `AOS_MT_BUSY`（見主線細項的「exec」）。

格式：

- 同一個名字給兩次，用後面的值。
- `<name>` 只收英文字母、數字和 `_`；第一個字元不能是數字，名字也不能是空的。
- `<value>` 是第一個 `=` 之後的全部：可以是空的，也可以再含 `=`，但不能含換行。
- `<value>` 不能以 `~/` 開頭，也不能只是 `~`：照原樣傳下去的話，用它的程式會把它當成相對路徑，成為 cwd 底下一個叫 `~` 的夾。
- `--env` 的參數不合這個格式（包括沒有 `=` 的），就回傳非零的返回碼，在 stdout 用英文說明，什麼都不起。

這些名字不收；如果給了其中一個，就回傳非零的返回碼，在 stdout 用英文說明，什麼都不起：

- `AOS_PROC_SELF`、`AOS_KERNEL`：由 kernel 自己設定。
- `AOS_MT_BUSY`：kernel 起 proc 時不帶它。
- `AOS_OBJ`、`AOS_OP`：由跑程式的人設定（見 aos規範/base 的「metatable 程式誰跑」）。

給的變數只進目標的 env：

- kernel 找目標的 exec metatable 時，用的是它自己的 `AOS_MTPP`。`--env` 給的 `AOS_MTPP` 不影響這一步。
- 目標自己的規範在起來時丟掉的變數，照那份規範做。

目標是 kernel 時（見主線的「kernel 底下的 kernel」），它起的 proc 會從它的 env 繼承同一組，一層一層往下。

值可能是機密：

- kernel 不印出值：log 和失敗說明只給名字。`ls` 和 `ls -l` 不列 env；`ls -j` 只列名字（見支線 [ls.md](ls.md)）。
- 存下來的登記名單只有擁有者能讀寫。存放位置由實作決定；見主線的「名單與狀態存在哪」。
- 登記名單的存檔關掉時（見支線 [registry.md](registry.md)），值只留在 kernel 的記憶體裡，絕不會寫到磁碟。重新啟動後，kernel 不認得這個 proc，所以沒有可以帶的一組；也不會自動喚醒。
