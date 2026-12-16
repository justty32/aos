這份是 namespace 規範的支線「kernel 怎麼關」：kernel 照哪些清單把它起的 proc 關起來：`exec --ns`、共用的清單、不把 kernel 自己交出去、外面的人從 P 跑的程式、停了再起時重關、`ls -j` 的 `ns`；細項在檔尾。

# ns：kernel 怎麼關

← [ns](readme.md)

kernel、`exec`、`start`、`wake`、`add`、`ls -j`、proc id、本體、`AOS_KERNEL`、kernel 底下的 kernel、as-kernel 見 aos規範/proc/kernel；清單、合併、只能往內縮、做不到就不起、登記見主線。X 是 kernel 的根基，P 是底下一隻 proc 的本體（`X/kernel/procs/<proc id>`）。

## exec --ns

`exec --ns <清單檔> <target>`：照這份清單把這隻 proc 關起來。`<清單檔>` 是一個清單檔的絕對路徑。

- 可以給好幾個：`--ns /a.json --ns /b.json`，照主線「合併」合成一份。
- 跟 `--cwd`、`--name`、`--env`、`--log` 一起給，順序不拘。
- `--ns` 跟著這隻 proc：`start`、`wake`、kernel 再起時叫醒都沿用。起了之後不能改給哪幾個檔。
- kernel 記的是路徑，每次起之前重讀。所以改了清單檔，再起一次就照新的。

不給 `--ns`、也沒有共用的清單時，不關。

## 共用的清單

`X/kernel/ns.json` 在時，這個 kernel 起的每一隻 proc 都關起來。它是一份清單，格式同主線「清單」。

- 每一隻都套它。`--ns` 給的跟它照主線「合併」合成一份：它寫的限制（`hide`、`rest`、`net`、`ps`、`mem`、`cpu`）`--ns` 鬆不掉，`--ns` 只能替那一隻多給路徑與 `env` 的名字。
- kernel 每次起一隻之前讀它。跑著時放上去、改掉、拿掉，下一隻起就算；已經在跑的不變。
- add 進來的不關：它不是這個 kernel 起的。

帶了 kernel 領域的 agent 也一樣：清單在它自己的 `X/kernel/ns.json`。

## 不把 kernel 自己交出去

關著的 proc 看不到管它的 kernel。X 底下除了它自己的本體 P，其餘都看不到，清單怎麼寫都一樣。只有一個例外：清單明寫、落在別隻子 proc 本體裡面的路徑看得到。在 Windows 上：清單沒寫 `fs`（只有 `mem`、`cpu`、`env`）照樣起，裡面的程式看得到也叫得動 kernel；寫了 `fs` 就看不到。

- `rest` 是 `"ro"`、`"open"`，或給了包住 X 的路徑：X 底下 P 以外的照樣看不到。
- `ro`、`rw` 直接列到 X 或 X 底下 P 以外的：不起。別隻 proc 本體裡面的夾或檔可以列。
- 清單都沒寫 `"fs"`：路徑照外面，但 X 底下 P 以外的照樣看不到。主線「fs 一定給的」只在寫了 `"fs"` 時給。
- 它拿到的 `AOS_KERNEL` 照舊是 X，但連不上。

要 kernel 替它做事，由外面的人發請求。它要自己起東西，就讓它帶 kernel 領域：它起的掛在 P 底下，照主線「只能往內縮」。

## 外面的人從 P 跑的程式

P 底下有些程式是外面的人在自己的行程裡跑的，不是發請求：例如別份規範定在本體裡某個位置的投遞程式。關著的 proc 換得掉它，就等於讓自己的程式在外面跑。

kernel 關起來的每一隻，這些程式都由 kernel 在每次起之前自己放好。裡面的讀得到、跑得了，改不了、換不掉、搬不走。

## 停了再起時重關

`start`、`wake`、kernel 再起時叫醒，都重讀清單（共用的與 `--ns` 的）、重關、重寫登記。

- 那時清單做不到的（主線「做不到就不起」），那一隻不起：`start`、`wake` 返回碼非 0，stdout 用英文說明，狀態照舊。
- kernel 再起時叫醒遇到的：那一隻記 `sleeping`，kernel 的 log 記一句英文，其他的照樣叫醒。
- `kill`、`sleep`、kernel 停時照 aos規範/proc/kernel 收；關著的連裡面整串一起收。

## ls -j 的 ns

`ls -j` 多一個鍵 `"ns"`：關著起的才出現，值是用到的清單檔的路徑，一串，共用的清單排第一個。

`ls`、`ls -l` 不變。

## 細項

### exec --ns

- `<清單檔>` 只收絕對路徑，照 aos規範/proc 的「絕對路徑怎麼認」認。相對路徑、不在、不是普通檔的：返回碼非 0，stdout 用英文說明，什麼都不起。
- 同一個檔給兩次算一次。
- 清單做不到的照主線「做不到就不起」，跟 aos規範/proc/kernel 的「target 一起來就結束」一樣不算起來：不給 proc id，不列在 `ls`，本體不留。
- 主線「fs 一定給的」的 cwd：`--cwd` 給的那個；沒給就是本體 P。
- 清單的 `env` 管的是 kernel 自己的 env。kernel 替這一隻另外給的照給：`AOS_PROC_SELF`、`AOS_KERNEL`，與 `--env` 給的。
- target 的原始碼夾裡帶的清單，kernel 不讀。關不關由叫 `exec` 的人與 kernel 定，不由被關的那一方定。
- `rename` 之後，`--ns` 記的路徑 kernel 不改。指到舊本體裡面的，叫的人自己負責。
- 名單存檔關掉時：kernel 再起後不認得這隻，也就沒有 `--ns` 可沿用。

### 共用的清單

- 它讀不了、不是清單、或做不到時：一隻也不起，到修好或拿掉為止。`exec`、`start`、`wake` 都是返回碼非 0，stdout 用英文說明。
- 這個檔 kernel 自己不寫、不刪。
- 它的 `ro`、`rw` 每一隻都給。每隻的本體、cwd、暫存夾照主線「fs 一定給的」，各是各的。
- 它管的是這個 kernel 起的，不是 kernel 自己。要關 kernel 自己，由起它的那一方關。
- kernel 底下的 kernel：上一層可以把它關起來；它自己可以再有一份 `ns.json`，照主線「只能往內縮」。
- 帶了 kernel 領域的 agent 拿掉 kernel 之後，`X/kernel/` 留著，`ns.json` 也留著；再帶回來照舊套。

### 不把 kernel 自己交出去

- 碰得到 X 的 sock，就能請 kernel 起一隻沒關的；碰得到 `X/kernel/ns.json`，就能改清單。所以都不給。
- 給了別隻 proc 的 sock，就是讓這隻能對它發請求。給不給由寫清單的人負責。
- 列到這個 kernel 底下 proc 本體裡的路徑時，路上有連結的不收：本體裡的東西，那隻 proc 自己改得了。
- `P/ns/list.json` 與 `P/ns` 這個名字，裡面的改不了、搬不走。
- 只擋這個 kernel 自己。別的 kernel 的 sock 看不看得到，照清單。

### 外面的人從 P 跑的程式

- 其中一支：aos規範/agent/mail 的投遞程式 `P/agent/mail/.exec`。在裡面，`P/agent/mail` 除了放信的地方都只能讀。
- 不管那隻是不是 agent 都做：不是 agent 的也可以在同一個位置放一支程式。
- 放不好的，照主線「做不到就不起」。

### 停了再起時重關

- 暫存夾每次起之前清空，照主線細項「fs 一定給的」。
- 重關用的是當下的清單檔。清單檔不在了，照「做不到就不起」。

### ls -j 的 ns

- 只列路徑，不列內容。合併後的內容讀 `P/ns/list.json`。
- 沒關著起的沒有這個鍵。
