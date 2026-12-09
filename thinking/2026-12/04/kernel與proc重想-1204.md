# 從「call＝類似 fork」重想 kernel 與 proc 介面（第 2 版）

← [2026-12-04](README.md)｜原話：[aos底下與元表-1204](aos底下與元表-1204.md)（第 9～11 段）｜重想：[kernel與proc重想-1204](kernel與proc重想-1204.md)｜待定：[kernel與proc待定-1204](kernel與proc待定-1204.md)｜前一批：[物件與元表架構-1204](物件與元表架構-1204.md)、[物件與元表待定-1204](物件與元表待定-1204.md)

（暫存原檔在公司機 `~/.aos/scratch/ideas-1204/seg9/`（含上一版 `*.v1.md` 與小試驗 `demo/`），fable 擬；eca-aos 12-04 抄進來，只改了檔名互指與這行導覽。）

2026-12-04，fable 寫；依據使用者 12-04 第 9～11 段（[aos底下與元表-1204](aos底下與元表-1204.md)）。第 10 段修正第 9 段「指定 kernel 啟動」那一塊，這一版照它重寫；上一版留底在暫存夾 `rethink.v1.md`。要使用者定的題在[kernel與proc待定-1204](kernel與proc待定-1204.md)。
**除了標「定」並附原話的，這份全部是【擬】。** 沒有改 repo；只在暫存夾寫了這兩份檔與小試驗（`demo/`，第 11 節）。

## 0. 結論先講

1. **起東西的動作，從「對某個 kernel 下手」變成「對那個東西 call」。** call＝在呼叫者頭上的 kernel、呼叫者所處的環境裡，起另一個 proc（第 10 段）。沒有「指定 kernel」這一步：一隻 proc 在哪個 kernel 上，是沿著「誰 call 誰」一路繼承下來的。
2. **最小的 call 不需要 kernel 配合**：Linux 的 fork 本來就把 namespace、cgroup、環境變數、cwd 交給小孩（試過，第 11 節）。不會跟著走的只有「自己」：`AOS_SELF`、`AOS_NAME`——12-03 定的 `AOS_NAME_PID` 規則正好擋住。
3. **要起在別的 kernel 上＝call 那個 kernel 的 `exec`**（`K/exec <東西>`），它本身也只是一次普通的 call。「kernel 一層疊一層」就是 call 鏈上經過了幾個 `exec`。**root＝呼叫者在 aos 外面的那一次 call 起出來的**，繼承到的「頭上」是 Linux；規則沒有不同。
4. **分派**：普通檔案＝exec（第 10 段）；資料夾＝`X/.aos/.meta/call`（使用者打了問號，題 2）；其他東西隨意。call 預設同步：參數與 stdin 進去，stdout 與退出碼回來。
5. **名冊上多不多一格，看這次 call 有沒有經過某個 kernel 的成員。** 直接 call 的，kernel 不知道，照 11-29 定的話算呼叫者的一部分；經 `/.aos/kernel/exec` 或 `procs_ctl` 的，kernel 才開格（這個讀法對不對是題 1）。
6. **第 11 段的邊界**：動態的判準定成 `.aos/proc -> /proc/<PID>`，所以「名冊上有一格、有 `ctl`／`state`、kernel 收得掉」只對起了 Linux 行程的 call 成立。不起行程的 call 沒有新的 proc；交給一隻活著的 proc 代做的，跑在**對方**的環境裡——第 10 段的「自己所處的環境」只對起行程的那種成立。
7. **v1 的四個大題**：題 2 被第 10 段答掉；題 1 不再單獨成立，剩下的部分改寫成新的題 1；題 3、題 4 留下。新增題 2。現在大題 4 題、小【擬】27 條。
8. **沒有推翻裁定。** 一處說法重疊要使用者確認（第 10 段對上 proto9 第 20 條，就是題 1）。v1 的 proc 樹（兩半、`src`、`status`、死掉與殘留）都還在，只是「只對有格的那些」成立。

### 第 10、11 段改了 v1 的什麼

| v1 怎麼說 | 現在 |
|---|---|
| 指定＝對那個 kernel 下手：`K/exec <原始碼>` 或寫 `K` 的 `procs_ctl` | 預設不指定：直接 call 那個東西，kernel 與環境用呼叫者的。對 kernel 下手變成「要換 kernel、或要名冊上一格」時才做的事，而且它自己也是一次 call |
| 起一隻＝kernel 在自己的 `procs/` 開一格 | 只在經 kernel 的成員起的時候才這樣。直接 call 的不開格 |
| root＝不在任何 kernel 名冊上的那一隻 | root＝頭上沒有 aos kernel 的那一隻。不在名冊上的現在很多（每個直接 call 出來的都是） |
| kernel 的 `exec` 起的東西「不進名冊」 | 進不進由那個 kernel 自己定義（proto9 第 18 條，定）；aos-daemon 的入口就是前景、同時進名冊 |
| 題 1（跑在哪個 kernel：一個還是兩個） | 不再單獨成立：kernel 與環境是一起從呼叫者繼承來的；「誰記它的生死」改問成題 1 |
| 題 2（指定 kernel 寫不寫進原始碼樹） | **已被第 10 段答掉**：不寫，也不用指定（原話見第 1 節） |
| 「資料夾形式的原始碼怎麼被起」沒擬 | 2.2 節：`.aos/.meta/call` |

## 1. 原話怎麼讀

第 9 段（v1 讀過的；括號裡「指定」那句被第 10 段修正）：

> 有了：就是說，aoslua，你知道的，普通lua運行於lua vm上，那我們aoslua也是，其最底層就是linux，但kernel一層疊一層。想像一下，原始碼就是一個aoslua樹，啟動之後(假如全都乖乖按照aos體系走)，他運行期間的proc，也會是一個aoslua樹，也就是符合aos proc介面的可訪問樹。就是說，一個aoslua樹想要運行，需要指定他跑在哪個kernel上(以啥方式啟動、被誰管)，不指定就是普通linux(只有root會這樣)(也就是說他的生死不受aos kernel管轄)。從這個角度去重新思考aos kernel和proc介面？

第 10 段：

> 啊，指定某kernel來啟動某個aoslua樹，這塊我要修正一下。應該說，aoslua的call，如果其目標就是一個普通檔案，那自然就是exec，如果是資料夾，那就看資料夾有沒有.aos/.meta/call或exec(應該是這樣？)，如果是其他東西那就隨意，這在lua中，就是普通的函數呼叫，只是lua vm中，函數呼叫就是跳到指定記憶體位址執行，但aoslua中，這個call，其實就是fork(類似啦)，也就是用自己頭上的kernel，自己所處的環境，起另一個proc。

第 11 段：

> 這很特別，也就是aoslua中的call，他會有不同行為，如果物件是所謂的檔案系統的東西，那他就是起proc，如果是普通的其他東西，那搞不好就是別的

| 原話 | 我的讀法【擬】 | 接到哪句已經定的話 |
|---|---|---|
| 第 9 段「其最底層就是linux，但kernel一層疊一層」 | kernel 對 aoslua 的地位＝Lua VM 對 Lua；最底下那層是 Linux | 11-27「環境套環境」 |
| 第 9 段「原始碼就是一個aoslua樹…運行期間的proc，也會是一個aoslua樹」 | 沒跑的是一棵靜態的樹；跑著的對外是一個夾，裡面是 aos proc 介面的成員 | 12-03「AOS_SELF，就是一個放著針對自己的ctl/state的地方」 |
| 第 10 段「指定某kernel來啟動…這塊我要修正一下」 | 「需要指定他跑在哪個kernel上」那句收回；起東西的動作改成 call | — |
| 「目標就是一個普通檔案，那自然就是exec」 | 這句當成定的 | 12-04 第 6 段 exec↔call |
| 「資料夾，那就看資料夾有沒有.aos/.meta/call或exec(應該是這樣？)」 | **沒定**（使用者自己打問號）。「或exec」有三種讀法，題 2 | 11-26 定用 `call` 取代 `_entry`；12-03 定位置 `.aos/.meta/` |
| 「其他東西那就隨意」 | 不替使用者定；只挖邊緣狀況（2.7） | 12-04 第 2 段「json也可以，甚至普通的記憶體也可以」 |
| 「這個call，其實就是fork(類似啦)」 | 像的地方：小孩帶著父親的環境。「類似啦」不當成定的；哪裡不像見 2.3 | — |
| 「用自己頭上的kernel，自己所處的環境，起另一個proc」 | kernel 與環境都是繼承來的，不是誰指定的 | 11-29（proto9 第 20 條）有一句幾乎同樣的話，講的是選配的那種：題 1 |
| 第 11 段「檔案系統的東西，那他就是起proc」 | 讀成「普通檔案與資料夾」；socket、具名管道這些在檔案系統裡的歸到「其他」 | — |
| 「普通的其他東西，那搞不好就是別的」 | **沒定**（「搞不好」）。2.7 只列它會碰到哪些邊界 | — |

## 2. call

### 2.1 分派

| 目標 `X` 是 | call 它做什麼 | 出處 |
|---|---|---|
| 普通檔案，可執行 | exec：Linux 的 fork＋execve | 第 10 段 |
| 普通檔案，不可執行 | 不能 call（退出碼 126）。裡面是什麼格式、要不要有人讀懂再跑，是 proto9 第 16、17 條那條路，擱著 | 【擬】 |
| 資料夾 | `X/.aos/.meta/call` 在就跑它；不在就不能 call（126） | 第 10 段，打了問號；題 2 |
| 連結 | 跟到底再判；`argv[0]` 留連結的路徑 | 【擬】 |
| 檔案系統裡別的東西（socket、具名管道、裝置） | 隨意；第一版＝不能 call | 第 10 段「隨意」 |
| 不是檔案系統循址到的（json 裡的節點、記憶體） | 隨意；不一定起 proc（2.7） | 第 11 段 |
| 不存在 | 127 | 【擬】 |

call 的目標是 `X/m`（`X` 的成員）時：先用 12-04 第 7 段定的查找順序找到 `m` 在哪（先 `X/.aos/<介面>`、再物件本身、最後 `.meta/index`），再對找到的地址照上表分派。**查找回答「在哪」，分派回答「怎麼跑」，兩件事不混。** call `X` 自己不經過查找，直接看 `X/.aos/.meta/call`（「物件與元表架構-1204」第 3 節已經這樣寫）。

### 2.2 資料夾怎麼被 call

已經定的：名字 `call`（11-26，取代 `_entry`）、位置 `.aos/.meta/`（12-03）。沒定的：它是什麼形式。以下【擬】：

- **形式：一個可執行的東西（執行檔、`#!` 腳本），或指到它的連結。** 理由：proto9 第 29 條（定）「根基是一般的腳本與執行檔」；第 16 條（定）入口兩種共存、aos 自己的格式那種先擱著。
- `call X a b`＝在呼叫者的環境裡 exec `X/.aos/.meta/call a b`。這支行程就是那隻 proc 的身體。
- **入口怎麼知道自己是哪個資料夾的**：`argv[0]` 就是 `X/.aos/.meta/call`，unix 本來就給。Lua 的 `__call` 第一個參數也是那張表自己（試過）。不加環境變數。
- **cwd 不動**：它是呼叫者的。入口要進 `X` 做事自己 `cd`。
- `call` 本身是資料夾 → 再看它的 `.meta/call`（Lua 5.4 的 `__call` 也可以是另一張有 `__call` 的表，試過）；繞圈自擔（比照 proto9 第 24 條）。
- `call` 在但不可執行 → 126，不猜格式。
- **沒有 `call` → 不能 call**，跟殼對資料夾說 `Is a directory`、Lua 說 `attempt to call a table value`（試過）一樣。不去猜 `main`、`run.sh` 這些名字。
- **接上 v1 沒擬的那一項**：原始碼樹 `S` 擺一個 `S/.aos/.meta/call`，`call S` 就起得來。原始碼想自己挑 kernel，就在這支入口裡再 call 一次那個 kernel 的 `exec`——v1 題 2 的乙（原始碼寫預設 kernel）不需要任何新名字。

「或 exec」的三種讀法與推薦在題 2。邊緣：

- **一棵 kernel 原始碼被 call，是「把它起成活的 kernel」還是「借它的環境跑 CMD」？** 兩個都是 call。先例是 aos-boot-1130 的入口用參數分（沒給 CMD＝開機留著；給了 CMD＝起、跑、收）。由寫那個 kernel 的人定（第 18 條）。
- **名冊的一格也是資料夾**：call 一隻活著的 proc 的夾是什麼意思，隨它自己（agent 可以擺成 `ask` 的另一個名字）；call 一格停著的，接到題 3。
- **借住在普通資料夾上的 `.aos`**：`~/proj-a/.aos/.meta/call` 是「call 這個工作區」，不是 call 住在裡面的 agent。兩種物件都只看這一個位置。
- **普通程式不認得**：對資料夾 `execve` 只會失敗。所以 call 資料夾要一支認得 `.meta/call` 的小工具或函式庫（試驗裡 16 行 bash）。它只做分派、不讀 aos 自己的格式；跟第 30 條「aos-exec 先放著」的關係請看第 10 節。
- 資料夾的 `x` 權限是「走得進去」，不是「可以 call」；能不能 call 看 `.meta/call` 那個檔的 `x`。

### 2.3 「類似 fork」：繼承什麼

| 東西 | 被 call 的那隻拿到 | 為什麼 |
|---|---|---|
| namespace（看到的世界）、cgroup、seccomp、帳號 | 跟呼叫者同一個 | Linux 的 fork 本來如此（試過）。這就是「頭上的 kernel、所處的環境」 |
| 環境變數、cwd、開著的 stdin／stdout／stderr | 照抄 | 同上；參數與回傳值走這裡 |
| 頭上 kernel 的入口 `/.aos/kernel/…`（有的話） | 同一個 | 它在 namespace 裡 |
| `AOS_ROOT` | 照抄 | 還在同一棵樹 |
| `AOS_SELF`、`AOS_NAME` | **不算數** | 12-03 定：`AOS_NAME_PID` 不等於自己的 PID 就不算數（試過：直接 call 出來的那隻拿到呼叫者的 `AOS_SELF`，照規則判成不算數）。新的由開格的那一方設 |
| 自己的那一格（proc 樹） | 沒有，除非有人給 | 12-03 定「誰起它誰設」。經 kernel 起的 kernel 給；直接 call 的看題 1 |
| 記憶體、變數 | 不共用 | 是另一個行程 |

不像 fork 的地方（我讀成「類似啦」蓋到的）：fork 回兩次、小孩從同一行繼續跑、帶著父親整份記憶體；call 是小孩從頭跑另一支程式（fork＋exec，像 `posix_spawn`），只帶參數與環境。

### 2.4 等不等、回什麼

- **預設同步**：呼叫者停著等，回來的是退出碼與 stdout（「物件與元表架構-1204」1a 節已寫：參數、stdin 進去；stdout、退出碼出來）。跟 Lua 的函數呼叫、殼的前景命令一樣。
- **不等**是呼叫者自己的事（殼的 `&`）。這時手上只有 PID；定的是「用名字不用 PID」，要名字就得有一格。
- **被 call 的自己留下來不走**（回了退出碼，卻留一支行程活著）：回傳值只能是它印在 stdout 的那句「我在哪」（先例：aos-boot 印 `export AOS_ROOT=…`）。留下的那支不再是呼叫者的小孩；kernel 沒開 cgroup 或 PID namespace 就沒有人知道它。
- **經 kernel 的 `exec`**：前景或背景、回什麼，由 kernel 自己定義（第 18 條，定）。建議的預設是同步、退出碼照傳。
- **寫 `procs_ctl`** 是 write 不是 call：不等、沒有回傳值，結果看那一格的 `status`（11-25 定）。
- 邊緣：長時間跑的東西（agent）被同步 call，呼叫者就一直卡著。Lua 那邊對應的是 coroutine，不是函數呼叫。

### 2.5 算誰的：呼叫者的小孩，還是名冊上的兄弟（題 1）

Linux 自己兩個都是：行程表是平的（每一隻都是獨立的一筆），父子只是其中一欄。aos 這一層得選，因為一格有成本、要 kernel 配合。

- **v1 把兩件事疊在一起**（只有 kernel 會起東西，所以「誰起的」＝「誰管的」）。第 10 段把它們分開了：**歸屬**（在哪個 kernel 的環境裡）沿 call 繼承；**血緣**（誰 call 的）是呼叫者。
- **管轄也跟著繼承，但是粗的**：kernel 開了 cgroup 或 PID namespace，收掉呼叫者那一格會連它 call 出來的一起收；沒開就漏掉（試過）。細的（一隻一格、記結束碼）要有格。這正是 11-25 那句「你如果不提供，其實daemon也可以管理，不過手段就會很粗糙」。
- 推薦的讀法（題 1 甲）：直接 call 出來的算呼叫者的一部分；要名冊上獨立的一隻，改 call 頭上 kernel 的入口。

### 2.6 起在別的 kernel 上；root

- **`K/exec X 參數…` 是一次普通的 call**：目標是普通檔案 `K/exec`，`X` 是參數。`K/exec` 那支行程由呼叫者起、在呼叫者的環境裡；它組好 `K` 的環境，再在裡面 call `X`。所以 `K` 的環境疊在呼叫者的上面（11-27 定：環境套環境），`X` 那隻的「頭上」是 `K`。
- **只用得到自己看得到的 kernel。** 循址不到就 call 不到——沙箱的牆就是這個。裡面的 proc 沒有「到更外面那層去起」的動作，除非那一層把自己的入口放進來。
- **`/.aos/kernel/exec X`**（`K` 就是自己頭上那個）跟直接 call `X` 差在四點：環境是 kernel 重新組的那一份（我改過的 cwd、加的環境變數不一定在）；父親是 kernel 不是我；名冊上有一格；kernel 不給入口就做不到（選配，第 20 條）。
- **root 不是一種特別的起法**：規則一樣是「繼承呼叫者的」，只是呼叫者在 aos 外面（人、殼、systemd），繼承到的是 Linux。第 9 段「不指定就是普通linux(只有root會這樣)」照第 10 段讀成：沒有人需要指定；頭上是 Linux 的只有 root，與它直接 call 出來、算它一部分的那些。
- 邊緣：在某個 kernel 底下的殼裡 call 一棵「root kernel 的原始碼」，它頭上其實是那個 kernel。它自己不一定知道（`/.aos/kernel` 是 kernel 願意給才有，沒有不等於頭上沒人），繼承到的 `AOS_ROOT` 還指著外面那棵，要自己重設。root 是「從哪棵樹看」的說法。

### 2.7 第 11 段：哪些 call 會在名冊上多一格

| call 的目標 | 誰來跑 | 起不起 Linux 行程 | 跑在誰的環境 | 名冊多不多一格 |
|---|---|---|---|---|
| 普通檔案、資料夾（直接 call） | Linux | 起 | 呼叫者的 | 不多（題 1 甲） |
| kernel 的 `exec`（`K/exec X`） | `K` | 起 | `K` 的，疊在呼叫者的上面 | 由 `K` 定義 |
| 寫 `procs_ctl`（不是 call，放這裡對照） | 那個 kernel | 起 | 那個 kernel 的 | 多 |
| 活著的 proc 擺出來的工具（`bob/ask`、`bob/ctl stop`） | 一支很短的小程式起在呼叫者這邊；真正的事 bob 做 | 起一支短的；bob 那邊不多起 | 小程式：呼叫者的。事情：bob 的 | 不多 |
| json 節點、記憶體裡的東西，呼叫者自己解讀 | 呼叫者自己，同一個行程 | 不起 | 就是呼叫者自己 | 不多 |
| 同上，交給一支解讀程式（先例：proto9 的 aos-exec 讀 JSON 陣列） | 那支程式 | 起 | 呼叫者的 | 跟第一列一樣 |
| 同上，由掛著那棵樹的那隻 proc 來跑；或 socket 那頭的 proc | 對方 | 不起 | **對方的** | 不多 |

挖到的邊緣（都不替使用者定「其他東西」是什麼）：

- **「檔案系統的東西」不等於「路徑寫得出來的」。** FUSE 掛出來的可執行檔照樣是 exec；但 socket、具名管道也有路徑，call 它不會起 proc。
- **同一個東西，兩條路進來行為會不一樣。** 一份 json 用 `檔#/位置` 循址是「其他東西」；把它掛成檔案系統之後，同一個節點變成「檔案系統的東西」。照第 11 段的字面，call 的行為跟著循址的方式走，不是跟著東西走。
- **不起行程的 call 沒有新的 proc。** 自己解讀的：算呼叫者自己，kernel 的限制（cpu、記憶體）記在呼叫者頭上，要停它只能停呼叫者。交給對方做的：記在對方頭上、用的是對方看得到的世界——沙箱裡的 agent 用 `ask` 請外面代做事就是這條路，kernel 的牆管不到，要管得在對方那邊管。
- **動態的判準只認 Linux 行程**（12-03 定：`.aos/proc -> /proc/<PID>`）。哪天要讓不是行程的東西（行程裡的一段、記憶體裡的 coroutine）也算 aos proc、也有 `ctl`／`state`，這條判準得擴。現在不用，只記下第 11 段會走到這裡。
- **回傳值的種類不同**：起 proc 的 call 回退出碼與一串位元組；不起 proc 的可以回任何東西。aoslua 寫起來是同一個字。
- **`src` 寫不下**：解讀程式跑的是「某個檔裡的某個位置」，一個連結只能指到檔。

## 3. 完整例子：root → k1 → alice

### 3.1 原始碼樹（靜態）

```
~/src/
├── rootk/                        root kernel 的原始碼
│   ├── .aos/.meta/call           入口：call 這棵樹時跑它
│   └── .aos/decl                 宣告檔（定，格式待設計）
├── sandbox/                      k1 的原始碼；同時是一個「配方」
│   ├── .aos/.meta/call           入口：把它起成一隻活的 kernel
│   ├── exec                      不起它也能用：sandbox/exec X＝在它給的環境裡 call X
│   └── ns                        它給的環境怎麼組（位置待 decl 新格式）
└── agent/                        alice 的原始碼
    ├── .aos/.meta/call
    └── prompts/ tools/ …
```

原始碼樹裡沒有「我跑在哪個 kernel 上」——第 10 段：那是繼承來的。

### 3.2 誰 call 了誰

```
人在殼裡（aos 外面）
└ call ~/src/rootk                               → root。頭上＝Linux；自己擺樹
  └ root： $AOS_ROOT/exec ~/src/sandbox          → k1。頭上＝root；root 開格（root 的定義：進名冊）
    └ k1： 自己的 exec  ~/src/agent              → alice。頭上＝k1；k1 開格
      ├ alice 直接 call /usr/bin/rg …            → 頭上＝k1（繼承）。不在 aos 的樹上，算 alice 的一部分
      ├ alice 直接 call ~/src/agent（當副手）     → 同上。它想擺 ctl／state，格誰給看題 1
      ├ alice call /.aos/kernel/exec ~/src/agent → alice2。頭上＝k1；k1 開格。k1 給了入口才做得到
      ├ alice call ~/src/sandbox/exec ~/src/tool → 環境＝sandbox 疊在 k1 上；行程是 alice 的小孩；不在名冊
      ├ alice call alice2 那格的 ask "…"          → 起一支短的小程式（alice 的一部分）；事情在 alice2 裡做
      └ alice 在自己行程裡 call 一個 json 節點    → 沒有新的行程
```

### 3.3 運行期樹（只有「有格的」在上面）

```
$AOS_ROOT/                              root 的 proc 樹。沒有人替它開格：自己開、自己擺
├── .aos/proc -> /proc/4100             root 自己擺的
├── src -> ~/src/rootk
├── ctl   state                         root 自己答
├── exec  procs_ctl                     kernel 的成員
└── procs/                              root 的名冊
    └── k1/                             ← k1 眼中的 $AOS_SELF；root 開的格
        ├── .aos/proc -> /proc/4200     root 擺的
        ├── src -> ~/src/sandbox        root 擺的：被 call 的那個目標
        ├── status                      root 記的：aos_name: k1 ／ aos_phase: running ／ aos_pid: 4200
        ├── ctl   state                 k1 自己答
        ├── exec  procs_ctl  ns         k1 是 kernel，所以多這幾樣
        └── procs/
            ├── alice/                  ← alice 眼中的 $AOS_SELF；k1 開的格
            │   ├── .aos/proc -> /proc/4300     k1 擺的
            │   ├── src -> ~/src/agent          k1 擺的
            │   ├── status              k1 記的：aos_name: k1/alice …
            │   ├── ctl   state         alice 自己答
            │   └── say  ask  listen …  agent 介面的成員
            ├── alice2/                 經 /.aos/kernel/exec 起的：跟 alice 同級
            │   └── status              可以多一欄 aos_parent: k1/alice（誰 call 的）
            └── old/                    死掉的：沒有 .aos/proc（＝靜態的）
                └── status              aos_phase: stopped ／ aos_code: 137
```

**不在這棵樹上的**：alice 直接 call 出來的 `rg`、副手、在 sandbox 配方裡跑的 tool。它們只在 Linux 那一半看得到（`alice/.aos/proc/task/4300/children` 列出小孩的 PID，試過）。

### 3.4 同一隻 alice，幾個看法

| 誰在看 | 看到的位置 |
|---|---|
| 樹外的人、root | `$AOS_ROOT/procs/k1/procs/alice/` |
| k1 | `$AOS_SELF/procs/alice/` |
| alice 自己 | `$AOS_SELF/`（k1 組給它的 namespace 裡，例 `/run/aos/self/`）；頭上的入口 `/.aos/kernel/exec`（k1 願意給才有） |
| alice 直接 call 出來的那些 | 拿到的 `AOS_SELF` 還是 alice 的那一格，但對它們不算數 |
| Linux | `/proc/4300/` |
| **不變的身分** | **名字路 `k1/alice`**（11-25 定）。沒有格的沒有名字路，只有 PID |

## 4. 推到底的八條

**① 歸屬沿 call 繼承。** 一隻 proc 頭上是誰＝起它的那次 call 的呼叫者頭上是誰；只有經過某個 `exec` 才換。往回追一定追到一個 root。

**② 位置就是歸屬——對有格的。** proc 樹在誰的 `procs/` 底下就是誰記的（v1 原樣）。沒有格的，歸屬是它在 Linux 上的祖先裡最近有格的那一隻。

**③ 血緣另算。** 誰 call 的不等於誰管的。樹的形狀只表示歸屬；血緣要記就記成 `status` 裡的一欄。

**④ 開格＝靜態變動態；死＝動態變回靜態**（v1 原樣，只對有格的）。開格的一方擺 `.aos/proc`、收 `.aos/proc`、記結束碼。12-03 定的「動態＝`.aos/proc` 走得進去」不用改。

**⑤ 兩半**（v1 原樣）：開格的一方答的（`.aos/proc`、`src`、`status`）與它自己答的（`ctl`、`state`、其餘）。不乖的程式只有前一半。客氣的字寫它自己的 `ctl`，強制的寫 kernel 的 `procs_ctl`（11-25 定）。

**⑥ kernel 就是給環境的東西。** 必須只有 `exec`（定）。生死分粗細：粗的跟著環境繼承（kernel 開了 cgroup 就整組收得掉）；細的要名冊。只有 `exec` 的配方沒有活的身體，用它起的行程就是呼叫者的小孩——v1 題 1 要問的事，照 fork 的讀法直接有答案。

**⑦ 活的 kernel 是 proc；配方是它的原始碼**（11-29 定：兩個是同一種東西）。兩種用法都是 call：`call sandbox/`（起成活的）、`call sandbox/exec X`（借環境）。

**⑧ 同像（題 3）。** 原始碼樹與 proc 樹同一套佈局，差在活的多 `.aos/proc`。現在多一個具體的長相：停著的那一格是資料夾，「再起一次」可以就是 call 它。

## 5. kernel 介面

**一句話：kernel 是「call 它的 `exec`，就能讓另一個東西在它給的環境裡跑起來」的東西；有名冊的 kernel 還記它起的每一隻的生死。**

| 成員 | 操作 | 級 | 是什麼 |
|---|---|---|---|
| `exec` | exec（call） | **必須（定）** | `K/exec <目標> [參數…]`：在 `K` 的環境裡 call 目標（目標照 2.1 分派）。前景背景、進不進名冊由 `K` 定義（第 18 條）；建議同步、退出碼照傳 |
| `procs/` | read（走、列） | 記生死才要 | 名冊。一格一隻，格就是那隻的 proc 樹；死的也在，`forget` 才拿掉（11-26 定） |
| `procs_ctl` | write（一行一道） | 記生死才要 | 字：`exec <名字> <目標> [參數…]`（開格、在我的環境裡起）、`kill <名字>`、`forget <名字>`；可選 `add`、`stop`、`start`。字是 11-25、12-03 定的；`exec` 帶名字是【擬】 |
| `ns`、機制的宣告 | read | 可選 | 待 decl 新格式（12-03 的 `decl/ns` 是「在＝有」的寫法，已被第 7 段帶到） |
| proc 樹的成員 | — | 活的 kernel 才有 | 它是下層的一隻 proc，所以有 `.aos/proc`、`src`、`status`、`ctl`、`state` |

kernel 給它起的 proc 的環境裡：

| 東西 | 怎麼給 | 級 |
|---|---|---|
| 被 call 的那個目標 | namespace 裡看得到、能執行 | 必須（不然跑不起來） |
| 它自己的那一格 | `AOS_SELF`、`AOS_NAME`、`AOS_NAME_PID`（12-03 定：誰起它誰設） | 開格才要 |
| 頭上的入口 | `/.aos/kernel/exec`（proto9 第 25 條【擬】） | 可選（11-29 定）。沒有它，裡面的 proc 照樣能 call，只是要不到新的一格 |

兩級（題 4）：有 `exec` 就是 kernel（定）；「記得了生死」再加 `procs/`、`procs_ctl`、自己有 `ctl`／`state`。

## 6. proc 介面

**一句話：一隻有格的 proc 對外是一個夾；開格的一方擺一半（它活著沒、從哪來），它自己擺一半（叫它做事、看它在做什麼）。**

| 成員 | 操作 | 誰擺 | 級 | 是什麼 |
|---|---|---|---|---|
| `.aos/proc -> /proc/<PID>` | read（走） | 開格的一方；root 自己 | **必須（定：動態只看它）** | 活著才有 |
| `src` | read（走） | 同上 | 進主架構才要【擬】 | 連結，指到起它時被 call 的那個目標（檔案或資料夾） |
| `status` | read | 同上 | 有名冊的 kernel 起的才有 | 純文字「名稱: 值」：`aos_name`（名字路）、`aos_phase`（11-25 定的五個值）、`aos_pid`、`aos_started_at`；停了加 `aos_code`、`aos_reason`；可選 `aos_parent` |
| `ctl` | exec（`ctl stop`…） | 自己 | 進主架構才要（12-04 定歸 aos proc） | 客氣的字 |
| `state` | read | 自己 | 同上 | 它在做什麼 |
| `.aos/decl` | read | 自己 | 可選 | 宣告檔（定） |
| `.aos/.meta/call` | exec | 自己或開格的一方 | 可選 | call 這個夾時做什麼（2.2 的邊緣、題 3） |
| `exec`、`procs_ctl`、`procs/` | 見第 5 節 | 自己 | 它也是 kernel 才有 | — |

- **指回原始碼**：`src`。反方向不要（原始碼常是唯讀、共用、在 git 裡）。
- **指回頭上的 kernel**：不用新成員。外面看是樹上的位置（`../..`）；裡面看是 `/.aos/kernel`。
- **它 call 出來的那些**：不用新成員。經 kernel 起的在 kernel 的 `procs/`；直接 call 的漏給 Linux。
- **沒有格的 proc**（直接 call 出來的）：它在 aos 這邊什麼都沒有，除非自己擺。這就是 v1 第 7 節「只照一半」的另一半。

## 7. 啟動、失敗、死掉、殘留

| 時刻 | 樹上的樣子 | 怎麼判 |
|---|---|---|
| 目標不能 call（資料夾沒有入口、檔不可執行、不存在） | 沒有新行程、沒有格 | 退出碼 126／127 |
| 經 kernel 起：格開了、行程還沒起 | 有格、有 `src`、`status` 是 `starting`、沒有 `.aos/proc` | 格在不等於活著 |
| 行程起了、還沒擺好 | 多了 `.aos/proc`；`ctl`、`state` 還不在 | 活著＝`.aos/proc` 走得進去；準備好＝`ctl` 在 |
| 起不來（名字撞了） | 沒有新格 | 經 `exec`：退出碼 125。寫 `procs_ctl`：看 kernel 自己 `state` 裡的回饋行（11-25 定） |
| 起不來（環境組不起來、起了馬上死） | 格留著、`status` 是 `failed` 加原因 | 是一筆靜態的記錄 |
| 正常結束或被收掉 | 開格的一方拿掉 `.aos/proc`、`status` 寫 `stopped` 與結束碼；格留到 `forget` | 它自己那一半還留著舊內容，讀的人一律先看 `.aos/proc` |
| 呼叫者死了，它直接 call 出來的還活著 | 樹上什麼都沒變（本來就沒有格）；Linux 把它過繼給別人 | kernel 開了 cgroup 或 PID namespace 才收得到（試過：沒開就留著） |
| 管它的 kernel 死了，開了 PID namespace | 底下全部跟著死（proto9 第 36 條定） | 整棵變靜態 |
| 管它的 kernel 死了，沒開 | 底下還活著、沒人記（11-25 定：自行承擔）；`status` 停在 kernel 死前寫的樣子 | `status` 信不信得過，看擺它的那個 kernel 活著沒 |
| root 被 `kill -9` | 整個夾留著、`.aos/proc` 是斷的 | 沒有人替它收；照 12-03 的鎖與起動時間判 |

**能不能換 kernel**：活著的不能（11-27 定）。停著的那一格可以搬到另一個名冊再起；或者直接 call 那一格——那是在**呼叫者**的環境裡起，不是原來那個 kernel 的（題 3）。

**每一層只擔保自己開的那一格**（v1 原樣）。

## 8. 只照一半的

| 情況 | 算什麼 | 後果 |
|---|---|---|
| 經 kernel 起、自己也擺 `ctl`／`state` | 完整的 aos proc | 全部能用 |
| 經 kernel 起、自己什麼都沒擺 | 最小的 aos proc：只有開格那一半 | 看得到生死、收得掉；不能客氣地停 |
| 直接 call 出來的、什麼都沒擺（`rg`、`ls`） | 呼叫者的一部分 | aos 這邊看不到；跟著呼叫者那格被粗的收 |
| 直接 call 出來的、自己擺了 `ctl`／`state` | 呼叫者的一部分，但自己有一個夾 | 不在名冊；格誰給、放哪見題 1 的連帶 |
| 呼叫者在 aos 外面 | 一個 root | 生死只有 Linux 與起它的人管 |
| 被收編的（`add`） | 名冊上一個連結 | kernel 能對它做什麼照它自己說的（11-25 定） |
| 起了之後自己脫離（背景化） | 呼叫者與 kernel 都以為它結束了 | 要 cgroup 或 PID namespace 才抓得住 |
| 擺了樹、行程卻不照樹上寫的做 | 照樣被相信 | 出事自己擔（12-03 定） |

## 9. 跟 Lua 對照：對得上的與會斷的

用這台的 Lua 5.4 試過的標「試」。

| Lua | aos |
|---|---|
| VM；宿主與作業系統 | 活的 kernel；Linux |
| `f(...)`：跳到那個位址，在呼叫者的 coroutine 裡跑，回傳值馬上回來 | call 檔案或資料夾：fork＋exec，在呼叫者的 kernel 與環境裡，同步，回退出碼與 stdout |
| 對 table 呼叫：看 `__call`，第一個參數是那張表自己（試） | call 資料夾：`.aos/.meta/call`，`argv[0]` 帶著自己的位置 |
| 沒有 `__call` 的 table：`attempt to call a table value`（試） | 沒有入口的資料夾：不能 call |
| `load(src, name, mode, env)` 的 `env`（試：裡面看不到 `os`） | `K/exec X`：呼叫者挑一個 kernel，再在裡面 call |
| `coroutine.create(f)`，排程器收進自己的表 | 經 kernel 起成名冊上的一隻 |
| 主線程：不是誰 `create` 出來的（試） | root |
| 呼叫一個 C 函數：VM 看不到它裡面 | 不起行程的 call、交給別人做的 call |
| 死掉的 coroutine 留著錯誤（試） | 停掉的那一格留著結束碼 |

會斷的：

1. **環境是誰的。** Lua 的函數用的是它**定義的地方**的環境（試：沙箱裡看不到 `os`，但呼叫外面傳進來的函數，那個函數看得到）；aoslua 的 call 用的是**呼叫者**的環境。這一點不同是好事：沙箱裡的 proc 沒辦法靠 call 別人跑出去。例外正是 2.7 那種「交給對方做」的 call，它像 Lua。
2. **Lua 的呼叫共用同一份記憶體、可以回任何值**；起 proc 的 call 只過參數與位元組。
3. **Lua 沒有「已經回來了，但還有東西活著」**；aos 有（背景化）。
4. **Lua 的 coroutine 沒有主人**，誰拿著誰就能 resume；aos 這邊記生死的只有一個 kernel。相同的一點有用：Lua 的排程器是使用者自己寫的——正是「允許自行設計 kernel」。
5. **VM 關掉裡面全沒了；kernel 死了底下不一定死**（開 PID namespace 才一樣）。
6. **`_ENV` 可以中途換；namespace 起來就定了**，只能往下再包一層。

## 10. 跟既有規劃、裁定的關係

**不變的（都是定的）**：查找順序；動態只看 `.aos/proc`；`ctl`／`state` 歸 aos proc；`AOS_SELF` 的定義與 `AOS_NAME_PID` 規則；`.aos/decl` 是宣告檔；kernel 的必須只有 `exec`、最重要的是 namespace；`procs_ctl`、`procs/` 的名字；配方與活的 kernel 同一種；起之前定好 kernel；環境套環境；用名字不用 PID；元表項的名字 `call`。

**v1 改過、這一版照舊的**（都只動到以前的【擬】）：經 kernel 起的 proc，夾就是名冊那一格（不再預設自己放 `$XDG_RUNTIME_DIR/aos/proc/<PID>/`）；`.aos/proc` 由開格的一方擺與收；加 `src`、`status` 兩個名字；`procs_ctl` 的 `exec` 帶名字。

**請確認的四處（沒有一處是我要推翻；第 1 處是題 1，第 2 處是題 2）：**

1. **proto9 第 20 條（定，11-29）對上第 10 段。** 第 20 條原話：「假如我是一支某層kernel pack下的proc，我可以隨意執行任何我有權限執行的檔案，那執行這東西會起proc，這支proc算是我的一部分對吧。那我如果想要用我頭上那個kernel pack，產一個跟我同級的proc，……應該是走ctl那塊，不過我覺得這會是一個選配功能。畢竟大多時候前者就夠了。」第 10 段：「用自己頭上的kernel，自己所處的環境，起另一個proc」。兩句都說「用頭上的 kernel 起」，但 11-29 那句指的是選配的那種。我照「fork」讀成前一種（算我的一部分），這樣兩句都成立；讀成後一種就得改第 20 條。
2. **11-26 定的名字 `call` 對上第 10 段的「或exec」。** 如果「或exec」是想把元表那一項改叫 `exec`，會動到 11-26 定的名字。
3. **proto9 第 15 條（`K/.aos/kernel/decl/cmd` 在＝可以寫成 `K CMD`）**是「檔在＝有」的寫法，12-04 第 7 段說這種寫法丟棄。`K CMD` 現在有一個不靠宣告檔的做法（`K` 擺 `.aos/.meta/call`），見題 2。不是這份造成的衝突，只是接得上。
4. **proto9 第 30 條（定，12-01）「aos-run、aos-exec 先放著」對上「call 資料夾要一支小工具」。** 普通程式對資料夾 exec 只會失敗，所以一定要有一支認得 `.meta/call` 的東西。我讀成不衝突：它只做分派，不讀 aos 自己的格式。但它確實是一支新的小程式，請知道有這件事。

## 11. 試過的與沒做的

**這一版新試的（`demo/run-call.sh`；新增 `call.sh` 16 行、`kexec.sh` 8 行、`caller.sh` 9 行，`kernel.sh` 改成 22 行並多了 `procs_ctl` 與 `exec` 兩個成員；跑一次約 3 秒）：**

- 分派：call `/bin/true` 回 0；call 一個有 `.aos/.meta/call` 的資料夾回 7（入口自己退 7），入口從 `argv[0]` 認出自己是哪個資料夾的；沒有入口的資料夾、具名管道、不可執行的 json 檔都回 126；`x.json#/run` 這種位址回 127（路徑上沒有這個東西，要另外有人解讀）。
- 繼承：root → k1 → alice，alice 對同一個資料夾做三次 call。直接 call 的那隻：cwd、mount namespace 跟 alice 一樣，父親是 alice，拿到的 `AOS_SELF` 是 alice 的那一格、照 `AOS_NAME_PID` 規則判成不算數；k1 的名冊沒有多一格。經 k1 的 `exec` 的那隻：名冊多了 `peer` 一格，`AOS_SELF` 是那一格、算數，父親是 k1；alice 兩次都同步拿到退出碼 7，k1 那格記著 `aos_code: 7`。
- 留著不走的：alice 直接 call 出一支不結束的；它在 Linux 列的 alice 的小孩裡、不在名冊。`kill -9` alice 之後 k1 記下 alice 死了（137），那一支還活著、父親換成別的行程，沒有任何名冊提到它。
- 沙箱：用 bwrap 開一個新的 mount namespace，在裡面 call 同一個資料夾：被 call 的那隻的 mount namespace 跟裡面的呼叫者同一個、跟外面不同。沒有人去問 kernel。
- Lua 5.4：`__call` 的第一個參數是表自己；沒有 `__call` 的表不能呼叫；`__call` 可以是另一張有 `__call` 的表；沙箱裡呼叫外面傳進來的函數，那個函數看得到外面的 `os`。

**v1 試的（`demo/run.sh`）重跑過，結果一樣**：連穿兩層讀得到 alice 的 Linux 那一半；`kill -9` alice 後格留著、`status` 寫 `stopped`／137、它自己寫的 `state` 還是舊的；`kill -9` k1 後 alice2 還活著、`status` 停在 `running`；`kill -9` root 後 `.aos/proc` 是斷的連結。（`run.sh` 只改了兩處：開頭清掉環境裡的 `AOS_*`、收行程從 `pkill` 改成只收自己那棵行程樹。v1 的四支原樣留在 `demo.v1/`。）

**沒做的：**

- 試驗裡 kernel 的 `exec` 沒有把呼叫者的 stdin／stdout 接過去（aos-daemon 的入口有做）；也沒有記「誰 call 的」（真的要做得靠 socket 對端的身分）。
- 試驗沒有 cgroup，所以「粗的管轄會連直接 call 出來的一起收」這句沒有試，只試了反面（沒開就漏）。
- 沒有碰 FUSE；沒有試「json 掛成檔案系統後 call 它」。
- 不起行程的 call 一個都沒做，2.7 是推出來的。
- `status`、`src`、`aos_parent` 都只是候選的名字。
- decl 新格式要寫得出「這棵原始碼跑起來會是什麼」；只記下需求。
- 沒有量任何效能數字。
