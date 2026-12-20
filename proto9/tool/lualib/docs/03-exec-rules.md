`.exec` 的幾種寫法、lualib 的規則、還沒做的。

← [README](../README.md)

## .exec 的幾種寫法

工具的 `exec` 收這一套（hook 也收這些節點，但 hook 的字串是路徑：在 `$AOS_HOME` 底下寫成小程式，其他是連結）：

```lua
exec = aos.exec "#!/bin/sh\n...\n"           -- the script itself
exec = "#!/usr/bin/env python3\n..."          -- a string must start with #! (it is the script)
exec = aos.cmd "python3 /opt/x/run.py --fast" -- one sh line: exec ... "$@"
exec = aos.cmd { "python3", "/opt/x y/run.py" } -- argv, each word quoted
exec = aos.cmd '"$AOS_HOME"/lib/agent/mail/mail_notify' -- an install program, portable (reads AOS_HOME when run)
exec = aos.link "/opt/x/prog"                 -- a link to a program outside the install (not for the install: it breaks when it moves)
exec = aos.copy "progs/greet.sh"             -- copy a program (its x bit kept)
```

不是 `#!` 開頭的字串一律拒絕（多半是把路徑寫成字串了：錯誤行會提示用 `aos.copy`／`aos.link`／`aos.cmd`）。

## 規則

- **換行**：使用者給的內容（字串、`aos.file`、`aos.exec`、`system`）照位元組寫，不補結尾換行。lib 自己產生的「一行」檔（`agent/llm`、`llm-timeout`、`meta.json`、`tooldef.json`）一律以一個 `\n` 結尾。
- **檔名**：不准空、`.`、`..`、含 `/`、NUL 或其他控制字元（換行、TAB…；這樣 show 的一行一項才不會亂）、超過 255 位元組。空白、引號、`$`、反斜線、萬用字元、中文、開頭 `-` 都可以。同一夾重名拒絕（`a:add`、兩個 `aos.meta`、工具名撞到鍵）。根目錄不准有 `.aos-lua-built`（標記檔的名字）。
- **引號**：所有給 sh 的字串都包在單引號裡（`'` 寫成 `'\''`），指令一律在路徑前放 `--`；build 的路徑不是 `/` 開頭就前面加 `./`。所以空白、單引號、`$`、反引號、`;`、換行、開頭 `-` 都原樣、不被 sh 解讀。**拒絕的字**：任何地方的 NUL；檔名、連結目標、`aos.cmd` 字串、一行檔裡的控制字元（換行等）。build 的路徑與 copy 的來源只拒 NUL（換行可以）。
- **JSON**：鍵照位元組排序；一行，分隔用 `", "` 與 `": "`（跟 python `json.dumps(…, sort_keys=True, ensure_ascii=False)` 一樣）。字串跳脫 `"`、`\`、`\b \f \n \r \t`，其他控制字元 `\u00XX`（小寫），其餘位元組原樣（UTF-8 照舊）。整數印成整數（`3.0` → `3`）；其他用讀回來相同的最短寫法（`0.1`、`2.5`）。NaN、無限拒絕。**絕對值超過 2^53 的數一律拒絕**（包括 `1e300` 這種大浮點）：lua 5.1 與 luajit 的數都是浮點、存不下這麼大的整數，同一份 lua 在四種直譯器上會寫出不同的東西；真要這麼大的數請寫成字串。weight、extra 的數字照同一條。**空表是 `{}`**；要空陣列寫 `aos.array{}`、明寫物件 `aos.object{}`。表裡 1..n 都在且沒有字串鍵＝陣列；有洞、混著字串鍵、自己包含自己、函式、夾節點都拒絕。`aos.null` 是 null。
- **build 與 force**：目標已經在就拒絕。`force = true` 只換掉「上次由 aos.build 寫出來的夾」：根有 `.aos-lua-built` 這個一般檔（build 每次都放）。沒有這個標記的夾、一個檔、一個連結（就算連到建好的夾）都**絕不蓋、絕不刪**。換的時候整夾換掉（舊夾裡多的檔不會留下）。上層夾要已經在（不自動建）。
- **不留半套**：先在目標旁邊建 `.<名>.aos-lua-tmp.<亂數>` 寫完整份（夾、檔、連結、抄、模式），最後一次 `rename` 進位置；force 時先把舊夾 rename 開、新夾 rename 進來、再刪舊的。任何一步失敗就刪掉暫存夾、舊夾不動，然後 `error`。暫存夾一建好先放標記檔。被 `kill -9` 或斷電留下的暫存夾：下次對**同一個目標** build 時順手清掉，條件全部要合——超過一小時沒動、是夾不是連結、名字正好是 `.<名>.aos-lua-tmp.<六位數字>`（或後面再加 `.old`）、裡面有標記檔或是空的；不合的一律不碰（例如沒有標記、裡面有東西的）。
- **錯誤**：一律 `error("aos: <哪個函式或路徑>: <為什麼>")`，前面不加 lua 的位置。`aos-lua` 印成一行 `aos-lua: aos: …`、退 1；目標是檔或連結時說 `(a link)` 或 `(a file or other non-folder)`（不是 aos 丟的錯才附 traceback）；用法錯退 2。
- **runtime**（agent 程式所在的夾）：`aos.agent{ runtime = "/…/lib/agent" }`（必須是絕對路徑），沒給就用 `$AOS_HOME/lib/agent`，兩個都沒有就報錯說要給哪個。不檢查那裡有沒有東西。在 `$AOS_HOME` 底下的 runtime 寫成小程式加 mapping（可搬）；其他的是絕對連結（不可搬）。
- **可搬**（`proto9/spec/proc/portable`）：產出的夾不放連到安裝的絕對連結：安裝裡的程式用 `$AOS_HOME/…` 小程式。`aos.link` 是明說要連結的逃生口，連到哪就是哪。
- **檔案模式**：一般檔 0644、可執行 0755、夾 0755，明寫設定（不看 umask）；copy 來的保留原本的。
- 外部指令：`sh`、`mkdir`、`ln`、`chmod`、`cp`、`rm`、`[`；lua 只用標準庫（`io`、`os`、`string`、`table`）。

## 還沒做的

- **`aos.read(路徑)`**（反向：從資料夾讀回表）：這一版不做，名字留給它；預定回傳 `aos.dir`，能 `aos.show` 出一樣的樹。
- 進安裝（`proto9/install` 還不帶 lualib）。
- 硬連結、FIFO、socket、擁有者這些不能表述。
