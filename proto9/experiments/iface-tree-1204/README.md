# iface-tree-1204：介面是一棵樹，資料夾或 Lua table 都可以，`.aos` 當跳脫

**用途：試使用者 12-04 第 24～27 段的說法——介面有名字（kernel-a01、kernel-a02…），介面本身是一棵樹，樹裡有什麼、物件同樣位置就要有什麼；樹不一定是資料夾，也可以是 Lua table；介面裡的 `.aos` 是跳脫、不算介面的一部分。** 丟掉也不可惜的小原型，不是正式設計。第二版；第一版見 commit 9bf0efa27。

檢查只寫一次：`fits.lua`（40 行，Lua 5.4 標準庫），只用三個動作——`list`（列成員，不含跳脫）、`get`（拿一個成員，沒有就是沒有）、`meta`（拿這個節點的跳脫區）。`aos-fits`（50 行）給它兩種載體：資料夾（跳脫區＝`.aos/` 夾）、Lua table（跳脫區＝metatable）。`aos-fits <物件> <介面>`：兩邊各是一個路徑，資料夾、檔，或 `檔.lua/成員/…`（那個 Lua 檔回傳的 table，再往下拿成員）。退出碼 0 合、1 不合（一條原因一行英文）、2 用錯。`python3 tests/run.py` 56 項全過，約 4 秒；會起一個 `../kernel-first-1204` 的真 kernel（借它的 `tests/lib.py`，那個夾沒動），跑完不留行程、cgroup、暫存夾。

## 兩分鐘試一遍

```sh
cd proto9/experiments/iface-tree-1204
D=$(mktemp -d); R=$D/R
../kernel-first-1204/aos-kernel $R & K=$!                       # 起一個 kernel
./aos-fits $R iface/kernel-a02; echo $?                         # 0
./aos-fits $R iface.lua/kernel-a02; echo $?                     # 0（同一個介面寫成 Lua table）
./aos-fits tests/objects.lua/kernel iface/kernel-a02; echo $?   # 0（Lua table 寫的 kernel 對資料夾介面）
$R/exec ../kernel-first-1204/samples/good-proc &                # 起一隻 proc
./aos-fits $R/procs/good-proc iface/proc-a01; echo $?           # 0
mkdir -p $D/fake/procs; touch $D/fake/exec $D/fake/procs_ctl $D/fake/procs/junk
./aos-fits $D/fake iface/kernel-a02; echo $?                    # procs/junk/.aos: missing / 1
./aos-fits iface/proc-a01 iface/proc-a01; echo $?               # .aos/proc: missing / 1（介面樹不再像 proc）
./aos-fits iface/kernel-a01 iface/kernel-a01; echo $?           # 0（還是合它自己，見「還沒解的」1）
kill $K; rm -rf $D                                              # kernel 收掉自己起的
```

## 規則（全部【擬】，派工的人照使用者的話讀出來的，使用者還沒定）

| | 規則 | 資料夾上 | Lua table 上 |
|---|---|---|---|
| 1 | 介面裡有的成員，物件同名的成員要「在」；只看在不在，不分檔或夾 | 路徑打得開才算在（連結走到底，斷了＝不在） | 那個 key 有值（rawget） |
| 2 | 跳脫區不算成員 | `.aos/` 不列 | metatable 不列 |
| 3 | 介面跳脫區裡的 `.aos`：物件自己的跳脫區裡要有這些（像 `\\` 表示一個 `\`） | `iface/proc-a01/.aos/.aos/proc` | `setmetatable({}, {[".aos"] = {proc = …}})` |
| 4 | `doc`：這個節點自己的說明（有成員的節點沒地方放文字），檢查不讀 | `procs/.aos/doc` | metatable 的 `doc` |
| 5 | `needs/<名>`：物件也要合那個介面 | `kernel-a02/.aos/needs/kernel-a01 -> ../../../kernel-a01` | metatable 的 `needs = {["kernel-a01"] = …}` |
| 6 | `each`：物件在這個位置的每一個成員都要合那個介面 | `kernel-a02/procs/.aos/each -> ../../../proc-a01` | metatable 的 `each` |

跳脫區裡只認這四個名字。檔（葉子）沒有成員也沒有跳脫區，內容是給人看的說明，檢查不讀。

```
iface/
├── kernel-a01/exec                       說明 exec
├── kernel-a02/.aos/needs/kernel-a01  ->  ../../../kernel-a01
├── kernel-a02/procs/.aos/doc             說明 procs/（名冊）
├── kernel-a02/procs/.aos/each        ->  ../../../proc-a01
├── kernel-a02/procs_ctl                  說明 procs_ctl
├── proc-a01/.aos/.aos/proc               說明 .aos/proc
└── agent-a01/.aos/.aos/.meta/call        說明 agent 的入口
iface.lua                                 同樣四個，寫成 Lua table
```

## 跑了看到的（都在 `tests/run.py` 裡）

- 真的 kernel 合 kernel-a01、kernel-a02；名冊裡有 kernel 起的 good-proc（真夾）和 add 進來的 bob（連結），`each` 照連結走進去，照樣合。
- 起了的 proc 合 proc-a01；**死掉的 proc 的夾（`.aos/proc` 斷了）現在不合**：`.aos/proc: missing`。
- 殭屍的夾還是合 proc-a01：連結走得進去，只看在不在就看不出殭屍（kernel 的 `add` 會擋）。
- `each` 抓得到假 kernel 的 `procs/junk`（一個文字檔）：`procs/junk/.aos: missing`。
- 同一個介面寫成資料夾、寫成 Lua table，對 17 個物件（真 kernel、proc、死 proc、普通夾、檔、Lua 物件、四棵介面樹）四個介面的答案一字不差。
- 跨載體：Lua table 寫的 kernel 合 `iface/kernel-a02`；真的 kernel 夾合 `iface.lua/kernel-a02`。
- `exec` 是個夾也合 kernel-a01（不再分檔或夾）。一個檔當物件：`exec: missing`。
- `needs` 帶的是整個 a01：抄一份 iface、給 a01 加一個成員 `new`，真 kernel 對 a01、a02 都說 `new: missing`。
- kernel 與 aos-call 碰到介面樹：`K/procs_ctl add x <絕對路徑>/iface/proc-a01` → 1，`refused, …/iface/proc-a01/.aos/proc does not lead into a live process`；`aos-call iface/agent-a01` 與 `K/exec iface/agent-a01` → 126，`a folder without .aos/.meta/call`，名冊沒留格。
- 介面樹對自己：`iface/kernel-a01` 合 kernel-a01；`iface/kernel-a02` **不合**自己（`exec: missing`，`needs` 要的 exec 只在 a01 那棵）；`iface/proc-a01` 不合 proc-a01（`.aos/proc: missing`）。**可是 `iface/proc-a01/.aos` 這個夾合 proc-a01**——撞的地方往下移了一層。

## 第一版撞到的（commit 9bf0efa27）

- 解掉了：介面樹看起來像 proc／agent（第一版 b，往下移一層，見上）；夾沒地方放說明（c，`doc`）；名字不固定的成員（d，`each`）；連結只帶過去一個檔（`needs`）；死 proc 照樣合。`.gitkeep` 特例也拿掉了（`procs/` 裡有 `.aos/`）。
- 還在：只看佈局說不出行為（a）；葉子的說明是什麼格式（e），現在連「葉子的說明放哪」也還在（見下 2）。

## 還沒解的（只列洞，每個最多兩個最簡單的做法，都還沒定）

1. **佈局證明不了行為**：`iface/kernel-a01` 合它自己，它的 exec 是文字、叫不動；殭屍合 proc-a01。
   - 介面裡標「要能執行」「要活著」→ 檢查不再只看在不在。
   - 不管，留給真的去叫的人（aos-call、kernel 本來就會擋）。
2. **葉子沒有跳脫區**：資料夾上，檔沒有 `.aos/`，`exec` 的格式標記、另外的說明沒地方放（現在它的內容就是說明）。
   - 放在父節點的跳脫區、用成員名字分（例如 `.aos/doc/exec`）→ `doc` 從檔變成夾，或多一個名字。
   - 葉子只能是說明，要更多就把它變成有成員的節點。
3. **介面本身是一個檔**：普通檔沒有成員也沒有跳脫區，等於什麼都不要求，什麼都合。`.lua` 檔能當一棵樹，是因為 `aos-fits` 看副檔名換成 Lua 載體——`檔.lua/成員` 這個寫法是這版自己編的。
   - 照副檔名（或檔頭）決定用哪個載體讀。
   - 介面一律是夾，檔只當葉子。
4. **Lua table 裡叫 `.aos` 的 key**：在 Lua 上它只是普通成員（跳脫區是 metatable）。拿來當介面，資料夾物件的 `.aos/proc` 會合它（等於第二種寫法），Lua 物件的 metatable 卻不合；拿來當物件，對 proc-a01 印 `.aos: missing`，看起來很怪。
   - Lua 載體也把 key `.aos` 當跳脫、不列。
   - Lua 載體的跳脫區改成 key `.aos`，不用 metatable（兩種載體一個寫法）。
5. **數字 key**：Lua 的 `{"first","second"}` 成員是數字 1、2，資料夾的成員名一定是字串 "1"。Lua 物件對有 `1` 的資料夾介面：`1: missing`；反過來資料夾 `get(夾, 1)` 照樣接成路徑，會合。
   - 名字一律先變字串再拿。
   - 只有字串 key 算成員。
6. **`needs` 繞圈**：Lua 的 a 要 b、b 要 a 會把堆疊用光；資料夾上路徑一圈長一段連結，Linux 一條路徑走超過 40 個連結就打不開。現在加了一行深度上限（32），可是 a01、a02 互相 `needs` 時，真的 kernel 也被說成 `./: too deep`——明明合，答「不合」。
   - 記住正在比的（物件，介面）對，再碰到就當合 → 資料夾上要先 realpath 才認得出是同一個。
   - 介面裡不准繞圈，碰到就算介面寫錯。
7. 資料夾載體用「打得開」判在不在：讀不了的檔算不在；具名管道會卡住。這版沒碰到。

## 佈局

```
iface-tree-1204/
├── fits.lua          檢查本身（不管載體）
├── aos-fits          指令：兩種載體＋讀參數
├── iface/            四個介面，資料夾寫的
├── iface.lua         同樣四個，Lua table 寫的
└── tests/run.py      56 項；tests/objects.lua 是 Lua 寫的物件與兩個怪介面
```
