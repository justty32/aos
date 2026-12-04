# iface-tree-1204：介面用資料夾樹來寫，拿一支小程式比佈局

**用途：試使用者 12-04 的說法「介面有名字（kernel-a01、kernel-a02…），介面本身是一棵資料夾樹，樹裡有什麼、物件同樣位置就要有什麼」，看做起來哪裡順、哪裡卡。** 這不是正式設計（使用者說之後會另外好好設計），只是丟掉也不可惜的小原型。

一支程式 `aos-fits <物件夾> <介面夾>`（35 行，Python 標準庫）：照介面樹逐一看物件同位置有沒有東西，介面是夾的地方物件要是夾、介面是檔的地方物件要「不是夾」；只看佈局，不讀說明文字。退出碼 0 合、1 不合、2 用錯；不合的每一條印一行英文。`python3 tests/run.py` 24 項全過，約 1.3 秒；會起一個 `../kernel-first-1204` 的真 kernel（借它的 `tests/lib.py`，那個夾沒動），跑完不留行程、cgroup、暫存夾。

## 兩分鐘試一遍

```sh
cd proto9/experiments/iface-tree-1204
D=$(mktemp -d); R=$D/R
../kernel-first-1204/aos-kernel $R &               # 起一個 kernel
./aos-fits $R iface/kernel-a01; echo $?            # 0
./aos-fits $R iface/kernel-a02; echo $?            # 0
mkdir $D/x; touch $D/x/exec
./aos-fits $D/x iface/kernel-a01; echo $?          # 0
./aos-fits $D/x iface/kernel-a02; echo $?          # procs: missing / procs_ctl: missing / 1
$R/exec ../kernel-first-1204/samples/good-proc &   # 起一隻 proc
./aos-fits $R/procs/good-proc iface/proc-a01; echo $?   # 0
./aos-fits iface/kernel-a01 iface/kernel-a01; echo $?   # 0（介面樹自己也合，見 a）
kill %1; rm -rf $D                                 # 收：kernel 收掉自己起的
```

## `iface/` 長怎樣

```
iface/
├── kernel-a01/exec               說明 exec（markdown 5 行）
├── kernel-a02/
│   ├── exec -> ../kernel-a01/exec    連結＝「要先滿足 kernel-a01」
│   ├── procs/                     （裡面只有 .gitkeep，見下）
│   └── procs_ctl                  說明 procs_ctl（markdown）
├── proc-a01/.aos/proc            說明 .aos/proc（要連到 /proc/<PID>、走得進去、不是殭屍）
└── agent-a01/.aos/.meta/call     說明 agent 的入口（為了試 b 做的）
```

我自己定的（【擬】）：

1. **連結不算夾**（兩邊都是）。物件的 `.aos/proc` 是連到 `/proc/<PID>` 這個「夾」的連結；要是照連結走到底再判，它會算成夾、跟介面的檔對不上，proc 一隻都合不了。
2. **介面裡叫 `.gitkeep` 的檔跳過**。git 存不了空夾，`kernel-a02/procs/` 不放東西 clone 下來就不見，a02 會悄悄變成「exec＋procs_ctl」；放了別的名字，那個名字就變成物件的 `procs/` 裡也要有。這是唯一的特例名字。
3. 物件少了一個夾，只印那個夾一行，不再往下列它底下的每一條。
4. 用法錯（參數不是兩個、任一邊不是夾）回 2。

## 邊緣狀況

### a. 介面樹自己「合」它自己

跑了看到：`./aos-fits iface/kernel-a01 iface/kernel-a01` → 0；`iface/kernel-a02` 合 a01 也合 a02。可是它的 `exec` 是一段說明文字，叫不動：

```
$ ../kernel-first-1204/aos-call iface/kernel-a01/exec true
aos-call: …/iface/kernel-a01/exec: not executable                      # 126
（抄一份 chmod +x 再叫）aos-call: …/exec: exec failed (Exec format error)   # 126
```

推論：只看佈局時，任何一棵介面樹都合它自己，所以「合 kernel-a01」說不上「是 kernel」；要分得出來，就得讀說明（「要能執行」）或真的叫一次。

### b. 介面樹裡的 `.aos/` 跟真的 proc、agent 撞在一起

跑了看到：

- `K/procs_ctl add x <絕對路徑>/iface/proc-a01` → 1，名冊不變，kernel 說：`add x: refused, …/iface/proc-a01/.aos/proc does not lead into a live process (zombies do not count)`。kernel 本來就照「走得進去、不是殭屍」判，文字檔走不進去，擋住了。
- `aos-call iface/agent-a01` → 126：`…/iface/agent-a01/.aos/.meta/call: not executable`。`K/exec iface/agent-a01` 一樣 126，名冊沒留格。
- 可是 `aos-fits iface/proc-a01 iface/proc-a01` → 0：照佈局它「是 proc」。

推論：會動的那幾支（kernel、aos-call）都擋住了，是因為它們本來就要真的走進去或真的執行；只看佈局的東西（`aos-fits`、`ls`、別的掃 `.aos/` 的程式）會把介面樹當成一隻壞掉的 proc／agent。例如 agent-first-1204 的 `aos-here` 會不會掃到它，沒試。

### c. 夾本身要說明，可是夾裝不了文字

這版 `kernel-a02/procs/` 沒有任何說明（只有一個空的 `.gitkeep`），誰也不知道「procs/ 是名冊、只有活著的」。沒有解，下面只列最簡單的幾個放法，都還沒定：

1. 介面裡放一個跟夾同層的檔（例如 `procs.md`）→ 照「樹裡有什麼物件就要有什麼」，kernel 也得擺一個 `procs.md`，除非這個名字定成特例。
2. 夾裡放一個固定名字的檔（例如 `procs/.about`）→ 物件的 `procs/` 裡也得有它；名冊裡會多一格不是 proc 的東西，也佔掉一個 proc 名字。
3. 寫在上一層某個檔裡（例如 `procs_ctl` 的說明順便講）→ 佈局不再自己說話，要另外約定「誰的說明寫在哪」。

### d. 名字不固定的成員（`procs/<名>` 每一格都要合 proc-a01）

跑了看到：一個夾只有空的 `exec`、空的 `procs_ctl`、`procs/junk`（一段文字）→ 合 kernel-a02（0）。佈局說不出「procs/ 底下每一個都要合 proc-a01」。最簡單的幾個做法，都還沒定、沒做：

1. 約定一個萬用名字（例如 `procs/*` 或 `procs/_each`），它底下（或它連到 `../../proc-a01`）就是每一格要合的樣子 → 那個名字變成特例，真的物件裡叫那個名字的格就分不出來。
2. 寫在 `procs/` 的說明裡（要先解 c）→ 檢查的程式得讀說明文字，不再只看佈局。
3. 不檢查，留給 kernel 自己保證（名冊本來就只有活著的）→ 檢查的程式最簡單，但 `aos-fits` 說「合」不代表名冊裡是 proc。

### e. 說明檔怎麼講自己是哪種格式（檔名得叫 `exec`）

這版只有 markdown，沒做。最簡單的幾個做法，都還沒定：

1. 第一行標（例如 `format: json` 或 `#!aos-json`）→ 檔不再是純 JSON，用 JSON 工具前要先剝掉第一行。
2. 旁邊放一個檔（例如 `exec.format`）→ 跟 c 第 1 條同一個撞：照佈局，物件也得有 `exec.format`。
3. 看內容猜（能解析成 JSON 就是 JSON，否則當 markdown）→ 不用多約定，但是是猜的；aos-call 這一路一向不猜。
4. 整棵介面樹共用一種（例如由它合的那個「介面的介面」決定，使用者說的 `iface/iface/file-01`）→ 一棵樹裡不能混用。

## 另外看到的

- **a02 用連結講「要先滿足 a01」，只帶過去 `exec` 一個檔，不是整個 a01**（測過）：抄一份 iface、給 a01 加一個成員 `new`，一個夾就變成不合 a01（`new: missing`）卻還合 a02。要讓 a02 跟著 a01 長，得每加一個成員就在 a02 補一條連結，或換別的講法（例如 a02 裡放一個連到 `../kernel-a01` 的東西，那就是新的約定）。
- 死掉的 proc 的夾（`.aos/proc` 斷了）照樣合 proc-a01（測過）：佈局看不出「走得進去、不是殭屍」，那幾個字只在說明裡。
- 一個 root kernel 同時合 kernel-a01、kernel-a02、proc-a01（它自己擺 `.aos/proc`）；agent-first-1204 的 `alice/` 合 agent-a01。
- 空的介面夾＝什麼都不要求，任何夾都合（推論，沒寫進測試）。

## 佈局

```
iface-tree-1204/
├── aos-fits        比佈局的那支程式
├── iface/          四個介面樹（上面）
└── tests/run.py    24 項：真 kernel、真 proc、普通夾、a／b／d 與連結那條
```
