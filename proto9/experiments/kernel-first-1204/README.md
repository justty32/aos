# kernel-first-1204：第一版 aos kernel 與 proc 介面，親手試的小原型

**結論：照 [kernel與proc第一版-1204](../../../proto8/thinking/2026-12/04/kernel與proc第一版-1204.md)（第 3 版，12-04 午照第 21、22 段改過的）做出來了：能起、能 kill，就這樣。** 三支程式：`aos-call`（call 的分派）、`aos-kernel`（最小的 kernel，Python 標準庫）、`aos-kclient`（`K/exec` 與 `K/procs_ctl` 背後的那支小程式）。kernel 起的每一隻各放進自己的 cgroup，所以 kill 一隻＝連它直接 call 出來的一起收，kill 一個 kernel＝底下一整棵一起收，`setsid` 也逃不掉。`procs_ctl` 是 call 的小程式，會回結果碼；kernel 死了馬上回 125。規格第 8 節十條行為都跑得出來（下面「介面與行為」）。`python3 tests/run.py` 73 項全過，約 20 秒，跑完不留行程、cgroup、暫存夾。

12-04 午改版（使用者第 21 段「都按照推薦」、第 23 段「極輕量、單純，KISS原則」）：`procs_ctl` 從具名管道改成 call 的小程式；kill 改成用 cgroup 圈；判活加「不是殭屍」。具名管道那套整個刪了；`aos-kexec` 併進 `aos-kclient`。

## 兩分鐘試一遍

照抄就能跑（bash；kernel 說的話印在同一個終端）：

```sh
cd proto9/experiments/kernel-first-1204
D=$(mktemp -d); R=$D/R
./aos-kernel $R &                              # 1. 起 root kernel
ls -A $R                                       #    .aos  .sock  exec  procs  procs_ctl
$R/exec samples/worker &                       # 2. exec 一隻（背景等它）；它印出兩個小幫手的 PID，一個用了 setsid
ls $R/procs                                    #    worker
$R/procs_ctl kill worker; echo $?              # 3. 0；背景那次 exec 結束、退出碼 137
ls $R/procs; ps -p <剛印的兩個 PID>             #    名冊空了；兩個小幫手也都沒了
samples/self-placed $D/bob &                   # 4. 一支沒人起的 proc，自己擺夾
$R/procs_ctl add bob $D/bob; echo $?           #    0
ls -l $R/procs                                 #    bob -> …/bob
$R/procs_ctl kill bob; ls -A $D/bob            #    名冊空了；bob 自己的夾還在（.aos/proc 斷了）
echo "kill x" > $R/procs_ctl                   # 5. Permission denied（procs_ctl 是唯讀的程式）
kill %1; ls $D                                 # 6. 收：root kernel 收掉自己起的、整個 R 夾刪掉
rm -rf $D
```

想再試疊一層（在第 6 步之前）：

```sh
$R/exec samples/k1 &                           # k1＝一個資料夾，入口連到 aos-kernel
$R/procs/k1/exec samples/worker &              # 在 k1 裡起 worker
ls $R/procs/k1/procs                           # worker
$R/procs_ctl kill k1; echo $?                  # 0；k1、worker、兩個小幫手全沒，R/procs/k1 整個夾不見
```

## 介面與行為

**介面**（kernel 必須的只有 `exec`，其餘可選；proc 必須的只有 `.aos/proc`）：

| 誰的 | 成員 | 用法 | 回什麼 |
|---|---|---|---|
| kernel | `K/exec <目標> [參數…]` | 在 K 裡起一隻，等它結束 | 它的退出碼（被訊號收掉＝128＋訊號）；126／127＝不能 call／找不到；125＝kernel 沒在答 |
| kernel | `K/procs/` | 名冊，只有活著的；K 起的是真夾（＝那隻的 `$AOS_SELF`），add 的是連結 | — |
| kernel | `K/procs_ctl kill <名>` | 現在就收：K 起的連同它直接 call 出來的、它是 kernel 的話連底下一整棵；add 的只收 `.aos/proc` 那一支 | 0 成了（那格已經不見；名字不在也是 0）；1 被拒（這台圈不了）；2 寫錯；125 kernel 沒在答 |
| kernel | `K/procs_ctl add <名> <絕對路徑>` | 把已經在跑、有 `.aos/proc` 的夾放進名冊（一個連結） | 0；1 被拒（原因印在 stderr）；2；125 |
| proc | `.aos/proc -> /proc/<PID>` | 算不算數＝走得進去、而且不是殭屍 | — |
| proc | `ctl`、`state` | 那隻自己擺、自己答（`samples/good-proc`：`ctl` 只認 `exit <碼>`） | — |

**行為**（規格第 8 節十條；`R` 是一個 root kernel 的夾，指令照抄、`#` 後面是會看到的）：

| | 行為 | 指令 | 會看到 |
|---|---|---|---|
| 1 | 起 | `$R/exec sh -c 'exit 3'; echo $?` | `3`；跑的時候 `$R/procs/sh/` 在，結束就不見。直接 call（不經 exec）名冊不多一格 |
| 2 | kill 一隻 | `$R/exec samples/worker & sleep 1; $R/procs_ctl kill worker; echo $?` | `0`；`$R/procs/worker` 已經不見；兩個小幫手（含 setsid 的）也沒了；背景那次 exec 拿到 137 |
| 3 | kill 一個 kernel | `$R/exec samples/k1 & sleep 1; $R/procs/k1/exec samples/worker & sleep 1; $R/procs_ctl kill k1; echo $?` | `0`；`$R/procs/k1` 整個夾不見；k1、worker、小幫手全沒；呼叫 k1 那次拿到 137，呼叫 k1/exec 那次拿到 125 |
| 4 | 自己結束 | `$R/exec sh -c 'sleep 300 >/dev/null & echo $!; exit 0'` 然後 `ps -p <印的 PID>` | 那格當場不見；它留在背景的 `sleep` 也沒了 |
| 5 | 當掉 | `$R/exec sh -c 'kill -SEGV $$'; echo $?` | `139`；那格不見 |
| 6 | 被 add 的 | `samples/self-placed /tmp/bob & sleep 1; $R/procs_ctl add bob /tmp/bob; echo $?` | `0`，`$R/procs/bob -> /tmp/bob`；`add` 一個沒有 `.aos/proc`／斷的／殭屍／名字被佔的 → `1` 加原因；kill bob 只收那一支，它自己的夾留著；K 結束時 bob 照活，只少了那條連結 |
| 7 | kernel 死了再下指令 | `kill -9 <R 的 PID>; $R/procs_ctl kill x; echo $?` | 馬上 `125`（約 45 ms，起 Python 的時間）；`$R/exec true` 也是 125。有上層的 kernel 死了，路徑已經不在：殼回 127（dash 說 `not found`，bash 說 `No such file or directory`） |
| 8 | 舊習慣 | `echo "kill x" > $R/procs_ctl` | `Permission denied`，什麼都沒發生 |
| 9 | root 被 `kill -9` | `kill -9 <R 的 PID>; ls $R/procs` | 從殼起的 root 沒被圈：底下的照活、格留著、沒人清；讀的人照 `.aos/proc` 判還是對的 |
| 10 | 殭屍 | 父行程不收屍時看那隻自己的夾：`cat $P/.aos/proc/stat` | 走得進去，狀態欄是 `Z`：不算數；`add` 它回 1。名冊不受影響（kernel 用 pidfd，殭屍也算結束） |

另外：`K/procs_ctl frob` → 2 與用法；kernel 被 SIGTERM／Ctrl-C → 收掉自己起的（整棵）、刪掉自己擺的東西、夾空了就連夾刪掉，退 143；被 add 的不動。

## 佈局

```
kernel-first-1204/
├── aos-call          call 的分派
├── aos-kernel        kernel（單檔）
├── aos-kclient       K/exec 與 K/procs_ctl 背後的程式：kernel 起來時抄兩份、設唯讀，用 argv[0] 分是哪個
├── samples/
│   ├── good-proc     乖 proc：在格裡擺 ctl、state；ctl 只認「exit <碼>」
│   ├── worker        直接 call 兩個小幫手放背景（一個 setsid），印出它們的 PID，然後等著
│   ├── agent/        資料夾形式的「原始碼樹」：.aos/.meta/call -> ../../start
│   ├── k1/           資料夾形式的 kernel：.aos/.meta/call -> aos-kernel
│   └── self-placed   沒人起的 proc：自己擺夾（.aos/proc、state），等人 add
└── tests/            run.py（逐項）、t_tree.py（kernel 疊起來的那幾條）、lib.py（小工具）
```

kernel 擺出來的夾：`.aos/proc`（root 自己擺；被別的 kernel 起的，那邊擺好了）、`exec`、`procs_ctl`（兩份唯讀的 `aos-kclient`）、`procs/`、`.sock`（`exec`、`procs_ctl` 跟 kernel 講話用的，實作不是介面）。

## 圈法：cgroup v2，孩子起來後把自己寫進 `cgroup.procs`

kernel 起來時看自己所在的 cgroup 能不能寫（這台：systemd 交給帳號的那棵，在 `user@1000.service` 底下，抄 kernel-kill-1204 的找法）。能寫，每起一隻就在自己的 cgroup 底下開一個 `aos-<kernel PID>-<名>`，孩子 fork 出來第一件事把自己寫進那裡的 `cgroup.procs`，然後才 exec。kill＝`cgroup.kill`（連底下一層層的一起）；那隻結束時也寫一次 `cgroup.kill` 收掉它留下的，再由深到淺刪掉 cgroup 目錄。被疊的 kernel 開的 cgroup 在上層替它開的那個底下，所以上層一刀收整棵。

**為什麼挑這個、不挑 clone3**：寫 `cgroup.procs` 是一行，誰看都懂；clone3（`CLONE_INTO_CGROUP`）要用 ctypes 自己組系統呼叫的結構，約多 25 行，而且繞過 Python 的 fork。代價是每次 `exec` 多約 **38 ms**（這是公司 WSL2 的數字：有 cgroup 114 ms、沒有 76 ms；Linux 搬行程進 cgroup 要等一輪 RCU，kernel-kill-1204 量過 25～55 ms；clone3 量不出多花）。家機（Manjaro，Linux 6.18）重跑（12-04 晚）：這裡的測試是連續快速起，有沒有 cgroup 都約 21～23 ms，量不到差別；可是 kernel-kill-1204 隔 50 ms 起一次的量法，家機也是多 24～29 ms，所以要看起的節奏。要快再換 clone3，介面不變。

找不到能寫的 cgroup：`exec` 照常能用，`procs_ctl kill` 一律回 1 並說這台圈不了（含 add 進來的）【擬】；kernel 起來時也印一句。

## 我自己決定的（【擬】）

除了上面兩條：

1. **`exec` 與 `procs_ctl` 是同一支程式的兩份唯讀副本**（不是連結：連結的話 `echo >` 會順著連結把 repo 裡的程式蓋掉）。跟 kernel 講話走同一個 `.sock`；`procs_ctl` 送的字前面加 `ctl`，所以 `procs_ctl exec …` 進不來（回 2）。
2. **`procs_ctl kill` 等到那格真的不見才回 0**：回 0 時名冊已經沒有它、它整棵都死了、cgroup 也刪了。整次 call 約 40～45 ms（大多是起 Python）。
3. kill 送 SIGKILL：對那支用 pidfd 送（PID 被重用也打不到別人），K 起的再加 `cgroup.kill`（孩子還沒搬進 cgroup 的那一瞬間也收得到）。
4. kill 一個 kernel 時，正在等 k1 的 `exec` 的那些 call 拿到 **125**（它們的 kernel 沒回碼就斷了），不是 137。
5. **kernel 結束（SIGTERM、SIGINT）**：收掉自己起的整棵、刪掉自己擺的（`exec`、`procs_ctl`、`procs/`、`.sock`、`.aos/proc`），夾空了就連夾刪；不 `rm -rf` 整個夾（root 的夾是使用者給的，裡面可能有別的東西）。退 143。被 kill -9 就什麼都不做（沒辦法）。
6. kernel 的夾裡已經住著一支活的、又不是自己的 proc，就不起（退 1）。
7. 舊的（照 12-04 早上的待定第 2 節 15 條）照留：`aos-call` 用 Python、沒有斜線照 PATH 找、入口最多套 8 層；`exec` 起的一律進名冊、名字＝目標的檔名、撞了加 `-2`；kernel 擺好 `.aos/proc`、進了名冊才讓那隻開始跑；環境變數是 kernel 的再加 `AOS_SELF`、`AOS_NAME`、`AOS_NAME_PID`，cwd 與 stdin／stdout／stderr 是呼叫者的；`add` 要絕對路徑；磁碟上留著死掉的格，有人要那個名字時先清掉。

## 規格裡有問題的地方

前一版找到的三處都已解（第 21 段）：

1. ~~殭屍讓「`.aos/proc` 走得進去＝活著」不成立~~ **已解**：規則加「而且不是殭屍」，照做。
2. ~~kill 一個 kernel，底下的變孤兒、格還被刪~~ **已解**：整棵跟著死，用 cgroup 圈。
3. ~~kernel 死了以後寫 `procs_ctl` 會卡住~~ **已解**：`procs_ctl` 改成 call 的小程式，死了回 125。

還在的與新發現的：

4. **同帳號的 proc 自己寫上層的 `cgroup.procs` 就逃出圈**（kernel-kill-1204 試過）。規格第 8 節第 3 條只說「`setsid`、換行程群組逃不掉」，這句對；但不是「什麼都逃不掉」。
5. **找不到 cgroup 時 kill 一律回 1**（照派工的【擬】），可是規格說 add 進來的 kill 只要 `.aos/proc`、不用圈。要不要「圈不了時，add 進來的照收」，規格沒寫。
6. 規格只寫了 kernel 被 kill，沒寫 kernel「自己好好結束」（SIGTERM）時要怎樣；上面第 5 條是我挑的。第 3 節「整個夾一起刪」對 root 的夾有風險（夾是使用者給的），我只刪自己擺的。
7. 小的：第 8 節第 1 條「起不來：沒有格」這裡只做到「幾 ms 內就沒了」：126／127 是在那隻裡面的 `aos-call` 判的，格先開了。
8. 小的：從終端前景 `K/exec` 時，那隻不在終端的前景行程組裡，Ctrl-C 只停得了 `K/exec` 自己（退 130），那隻照跑，要收得 `procs_ctl kill`。
9. 小的：kill 一個 kernel 時，正在等它 `exec` 的呼叫者拿到 125（上面第 4 條）；規格只說了「起 k1 的那次拿到 137」。

## 已知的洞（這版不防）

- root 從殼起，沒被圈：root 被 kill -9 時底下全活、格與 cgroup 目錄留著（規格「建議圈，不強制」）。要圈就從外面把 root 起在自己的 cgroup 裡（例如 `systemd-run --user --scope`，沒試）。
- PID 被重用：kernel 自己用 pidfd 不會打錯；可是「讀的人看 `.aos/proc`」會被騙。跨 PID namespace 的 `add` 沒試。

## 沒做的

- 規格說延後、或使用者說不做的：停／繼續、再起、`status`、`src`、`forget`、服從程度與擋冒名、起的時候指定名字、只從名冊拿掉不殺、搬走。
  - （12-05 晚補：obey 定了——一組開關 `stop`、`kill`、`tree`，add 時設定，沒寫只有 `kill`；見 [12-05 第 61～63 段](../../../proto8/thinking/2026-12/05/介面表示規範-1205.md)。）
- call `X/m` 的查找、放進裡面的入口 `/.aos/kernel/…`、namespace。

## 量到的數字

12-04 公司這台（WSL2，負載高），`tests/run.py` 最後一段印的：直接跑 `/bin/true` 約 1 ms；`aos-call true` 約 38 ms；`K/exec true` 有 cgroup 約 114 ms、沒有約 76 ms；`procs_ctl kill`（整次 call，回來時那格已經不見）約 41 ms；kernel 死了 `procs_ctl` 回 125 約 45 ms。慢的都是起 Python（`K/exec` 起兩次：`aos-kclient`、`aos-call`）。

家機重跑（12-04 晚，Manjaro，Linux 6.18，`/bin/sh` 是 bash）：`/bin/true` 0.2 ms；`aos-call true` 10.7 ms；`K/exec true` 有 cgroup 23.1 ms、沒有 21.5 ms；`procs_ctl kill` 中位數 11.4 ms。

## 測試

`python3 tests/run.py`：要一棵能寫的 cgroup v2（沒有就印一句退出）。在 `mktemp` 開的暫存夾裡起 kernel、擺假 proc，73 項，約 20 秒；每支起的行程都帶一個環境變數記號，收尾時照記號殺光（正常只剩 root kernel 與「kernel 被 kill -9」那段故意留下的一支）、刪掉留下的 cgroup 目錄與暫存夾，再確認一個都不剩。不寫 `__pycache__`。

家機重跑（12-04 晚，Manjaro，`/bin/sh` 是 bash，在自己的 `systemd-run --user --scope` 裡）：73 項全過。原本第 7 項等著 dash 的字樣 `not found`，在 bash 底下敗；改成只看退出碼 127。
