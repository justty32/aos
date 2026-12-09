# kernel-kill-1204：kill 一個 kernel 時底下怎麼辦，加兩個小問題，各條路實際跑過

**結論（這裡只寫量到的，選哪條是使用者的事）**

- **② kill 一個 kernel，底下的怎麼辦**：試了 7 條路加 3 種組合。**能讓「整棵連同直接 call 出來的一起沒」、而且不靠底下 kernel 配合的，只有 PID namespace 和 cgroup 兩條。** pidns 一個都逃不掉，但被 SIGTERM 時不理（要自己裝處理），裡面看到的 PID 全變了；cgroup 在這台做得到（帳號有一棵自己的 cgroup 子樹），同帳號的 proc 卻能自己跳出去，而且照一般做法每次 exec 多約 25～55 ms，改用 clone3 直接生在 cgroup 裡就幾乎不多。process group、PR_SET_PDEATHSIG、收 SIGTERM 先收底下，各漏一塊。「被上層收養」做得到，但搬格之後每一隻的 `AOS_SELF` 都指到不存在的地方。「不管」就是原型現在的樣子：3 隻活著卻不在任何名冊上。
- **① 殭屍**：kernel 自己起的，殭屍只活 0.04～0.13 ms（中位數，最長 4～19 ms）；kernel 死了，底下的被 init 收養，殭屍也是幾 ms 內就收。**只有「add 進來的、它的父行程不收屍」會一直卡著**：試的那隻卡了整整 1.5 秒，也就是父行程活多久就卡多久，這段時間它自己夾裡的 `.aos/proc` 照樣走得進去，`kill -0` 也說它還在。名冊那一格（連結）kill 後 1.1 ms 就拿掉了，不受影響。
- **③ kernel 死後寫 `procs_ctl`**：`echo … > procs_ctl` 確實永遠卡住，路徑被刪掉也叫不醒已經卡住的那個人。不卡的寫法：`O_NONBLOCK` 開（0.1 ms 回 ENXIO，但殼做不到）、用 `<>` 開（不卡，可是那一行無聲無息丟了）、上層把那格刪掉（2.5～8 ms 回「沒有這個檔」，但只限有上層的 kernel）、改成 socket（殼的 `echo >` 連活著時都寫不進去）、改成一支 call 的小程式（死了 33～86 ms 回 125，活著時還會回結果碼）。

`python3 tests/run.py` 一次全跑，大約 2 分鐘，最後印結果表。跑完不留行程、不留暫存夾、不留 cgroup、不寫 `__pycache__`；總表有 ERROR 的格、或有例外時退出碼不是 0。**`kernel-first-1204/` 一個檔都沒改**：`aos-call` 直接用它的（相對路徑），`aos-kernel` 抄了一份過來改。`aos-kexec` 原本也用它的，但 kernel-first-1204 後來（`d2b964b52`）把它併進 `aos-kclient` 刪掉了，所以 12-04 晚把當時那支（`d2b964b52^`）抄回這個夾，只把訊息改成英文。

## 兩分鐘試一遍

```sh
cd proto9/experiments/kernel-kill-1204
python3 tests/run.py                       # 全部（約 2 分鐘）
python3 tests/tree.py "none;pidns;cgroup"  # 只跑 ② 的某幾條（用分號隔開）
python3 tests/zombie.py                    # 只跑 ①
python3 tests/ctl.py                       # 只跑 ③
```

自己動手看某一條路（以 cgroup 為例；`AOS_KILL_MODE` 換成下表任一個）：

```sh
R=$(mktemp -d)/R
AOS_KILL_MODE=cgroup ./aos-kernel $R &          # root kernel
mkdir -p /tmp/kk/k1/.aos/.meta && ln -sf $PWD/aos-kernel /tmp/kk/k1/.aos/.meta/call
$R/exec /tmp/kk/k1 &                            # k1：root 起的 kernel
$R/procs/k1/exec sh -c 'setsid sleep 1000 & sleep 1000' &   # k1 底下一隻，還 call 了一個想逃的
echo "kill k1" > $R/procs_ctl                   # 收 k1
pgrep -a sleep                                  # cgroup：一支都不剩；換成 none 就兩支都在
kill %1; rm -rf /tmp/kk $(dirname $R)
```

## 佈局

```
kernel-kill-1204/
├── aos-kernel     kernel（抄自 kernel-first-1204，訊息改英文，加了 AOS_KILL_MODE 的掛鉤）
├── killmodes.py   各條路的開關：term、pdeathsig、pgroup、pidns、cgroup、clone3、subreaper、dropfirst、ctlsock
├── kpids.py       PID 小工具：判活（不算殭屍）、/proc 的號碼與自己 namespace 的號碼互換、clone3 直接生進 cgroup
├── aos-kexec      K/exec 的本體（kernel-first-1204 在 d2b964b52 之前的那支，訊息改英文）
├── aos-kctl       ctlsock 模式的 procs_ctl：一支 call 的小程式（③ 的選項之一）
├── samples/worker 一隻 proc：直接 call 三個小幫手（普通的 kid、setsid 的 sid、自己跳 cgroup 的 cgh），然後等著
└── tests/
    ├── run.py     全跑，最後印總表
    ├── tree.py    ②：R > k1 > (a1, k2 > a2)，kill k1 或 R，看誰活著、有沒有格
    ├── bench.py   ②：每次 exec 多花多少（整條 K/exec，與單看機制）
    ├── pidns.py   ②：pidns 的副作用（能疊幾層、裡面看到的 PID、重掛 /proc、跨 namespace 的 add）
    ├── zombie.py  ①
    ├── ctl.py     ③
    └── lib.py     共用小工具
```

`AOS_KILL_MODE` 可以用逗號組合（例 `term,pgroup`）；底下的 kernel 從環境變數繼承同一個模式。

## ② kill 一個 kernel，底下的怎麼辦

**試法**：root kernel R 起 k1（kernel），k1 起 a1（proc）和 k2（kernel），k2 起 a2（proc）。a1、a2 各自直接 call 三個小幫手：`kid`（什麼都不做）、`sid`（先 `setsid` 換 session 想逃）、`cgh`（把自己搬到別的 cgroup 想逃）。然後四種殺法：kill k1 用 SIGTERM（從外面 `kill`）、kill k1 用 SIGKILL（照規格寫 R 的 `procs_ctl`：`kill k1`）、R 本身被 SIGTERM、R 本身被 SIGKILL。看還活著的有幾隻、活著的有沒有在任何名冊上、`AOS_SELF` 還在不在。

**總表**（12-04 公司 WSL2 這台，`tests/run.py` 最後印的；「格內 / 小幫手」＝ 還活著的 proc 幾隻／直接 call 出來的小幫手幾隻。kill k1 時底下的 proc 是 a1、k2、a2 共 3 隻；kill R 時再加 k1 共 4 隻；小幫手共 6 隻）：

| 路 | `AOS_KILL_MODE` | kill k1，SIGTERM | kill k1，SIGKILL（procs_ctl） | R 被 SIGTERM | R 被 SIGKILL |
|---|---|---|---|---|---|
| (g) 不管（原型現狀） | `none` | 3/6，**3 隻沒有格** | 3/6，**3 隻沒有格** | 4/6 | 4/6 |
| (a) 收到 SIGTERM 先收底下 | `term` | 0/6 | 3/6，3 隻沒有格 | 0/6 | 4/6 |
| (b) PR_SET_PDEATHSIG | `pdeathsig` | 0/6 | 0/6 | 0/6 | 0/6 |
| (c) 行程群組 | `pgroup` | 3/6，3 隻沒有格 | 3/6，3 隻沒有格 | 4/6 | 4/6 |
| (a)+(c) | `term,pgroup` | 0/2（剩 setsid 的兩隻） | 3/6，3 隻沒有格 | 0/2 | 4/6 |
| (d) PID namespace | `pidns` | **k1 不理 SIGTERM** | 0/0 | **R 不理 SIGTERM** | 0/0 |
| (d)+(a) | `pidns,term` | 0/0 | 0/0 | 0/0 | 0/0 |
| (e) cgroup | `cgroup` | 0/2（剩跳 cgroup 的兩隻） | 0/2 | 4/6 | 4/6 |
| (e) cgroup，生在裡面 | `cgroup,clone3` | 0/2 | 0/2 | 4/6 | 4/6 |
| (f) 被上層收養 | `subreaper` | 3/6，格搬到 R，`AOS_SELF` 全斷 | 同左 | 4/6 | 4/6 |

R 被殺時「4/6」的意思是：底下全活著，R 的夾還在、格都還在，只是沒有 kernel 了（等於 (g)）。

**逐項回答**（數字是六次量的範圍；這台負載平均 17 上下，整條 `K/exec` 本身 77～113 ms，跳動 ±5 ms 以內看成量不出來）：

| 路 | SIGTERM | SIGKILL | 疊三層 | 直接 call 出來的 | 每次 exec 多花（整條／只看機制） | 要特權嗎 | 逃得掉嗎 | 跟已定的話 |
|---|---|---|---|---|---|---|---|---|
| (g) 不管 | 底下全活，格跟著被刪 | 同左 | 一樣全活 | 全活 | 0 | 不用 | — | 跟「名冊只有活著的」對不上的反面：**活著卻不在名冊**；k2 還活著，可是它的夾（`AOS_SELF`）不見了 |
| (a) term | 一層一層往下傳，proc 全收 | **擋不住**：k1 沒機會做事 | SIGTERM 時傳得下去（k2 也裝了同樣的處理） | **漏**：kid、sid、cgh 都活著（bash 收到 SIGTERM 就死，它的背景小孩留下） | −4～+4（雜訊）／0 | 不用 | 不用逃，本來就收不到 | 要每一層 kernel 都配合；規格的 kill 是 SIGKILL，所以照規格 kill 時這條等於沒做 |
| (b) pdeathsig | proc 全收 | proc 全收 | 收得到：每一層 kernel 都替自己的孩子設，所以一層連一層 | **漏**：設定不會傳給孫子 | −4～+6（雜訊）／約 0 | 不用 | proc 自己 `prctl(PR_SET_PDEATHSIG, 0)` 就取消（沒實測，man page 記載）；執行 setuid 程式時被清掉 | 要每一層 kernel 都配合；「父親」指的是 fork 它的那條執行緒，多執行緒的 kernel 要小心（沒實測） |
| (c) pgroup | 只收 k1 自己那一群 | 同左 | **收不到**：每一隻都自己一群，群不會疊 | 留在同一群的收得到（加 term 時 kid、cgh 死了） | +2～18（雜訊）／約 0 | 不用 | `setsid` 就逃掉（試過） | 群只有一層，跟「kernel 可以疊」本質上合不來 |
| (d) pidns | **不理**：namespace 的 1 號沒裝處理就不收 SIGTERM，連父 namespace 送來的也一樣 | 全收，連 `setsid`、跳 cgroup 的都死 | 全收（試到 R > k1 > k2 > a2；不用 root 這台最多疊到約 30 層） | 全收 | −3～+33（跳很兇）／+2.0～3.9 | 不用 root，要能開 user namespace（這台可以） | **逃不掉**（同帳號也逃不出 PID namespace） | 「直接 call 出來的算呼叫者的一部分」——它們真的跟呼叫者一起死；副作用見下 |
| (d)+(a) | 全收 | 全收 | 全收 | 全收 | 同 (d) | 同 (d) | 逃不掉 | 同 (d) |
| (e) cgroup | 全收（k1 一死，R 對 k1 那一組寫 `cgroup.kill`） | 全收（`kill k1` 就是寫 `cgroup.kill`） | 全收（cgroup 一層包一層） | 收得到，只有自己跳出去的 `cgh` 活著 | 搬進去：+27～55／+25～35；生在裡面（clone3）：−5～+6（雜訊）／約 0 | 不用 root，要有一棵自己能寫的 cgroup v2 子樹（這台有：systemd 給帳號的那棵） | **同帳號的 proc 自己寫上層的 `cgroup.procs` 就逃掉**（試過） | root 被殺時沒人收（R 自己的 cgroup 是外面給的），而且 R 替底下開的 cgroup 目錄留著沒人刪（試：4 個）；要 root 也收，root 得被起在自己的 cgroup 裡、由外面收 |
| (f) subreaper | k1 的孩子（a1、k2）歸 R，R 把格搬進自己的名冊 | 同左 | a2 跟著 k2 的夾一起搬（它的父親 k2 還在） | 不受影響（它們的父親還活著） | +0～10（雜訊）／0 | 不用 | — | **底下全部 `AOS_SELF` 斷了**（夾搬家了）；被收養的 k2 再 exec 時，照舊路徑建格，**R 的名冊裡憑空又長出一個 `k1/` 夾**（試過）；撞名時改名（R 自己已有 a1，收養的變 `a1-2`，試過），那隻自己的 `AOS_NAME` 就對不上了；R 自己被殺時沒有更上層可以收養（孤兒歸 init，這台是 WSL 的 `Relay(1093)`）；R 還得自己收那些不在名冊上的孤兒的屍（做了，不然殭屍會堆在 R 底下） |

**pidns 的副作用**（`tests/pidns.py`）：

- 裡面的 proc：`$$=1`、`AOS_NAME_PID=1`（kernel 在孩子裡算，所以自動對）；**`/proc/$$` 指到的是 systemd**（/proc 沒重掛，看到的是外面的號碼）；`$AOS_SELF/.aos/proc` 由 kernel 寫外面的號碼，從裡面、外面走都是它自己。
- 重掛 /proc（`--mount-proc`）之後：外面寫的 `/proc/<外面的號碼>` 在裡面變成「找不到」，`/proc/1` 變成自己。所以**這條路要定「不重掛 /proc」，`.aos/proc` 一律寫最外面的號碼**；kernel 拿號碼要靠 pidfd 的 fdinfo（`kpids.top_pid`），不能用 `getpid()`。
- add：外面的 proc 不能 add 進 namespace 裡的 kernel（kernel 看不到它，拒絕）；namespace 裡的 proc 可以 add 進外面的 kernel。
- 每一隻 proc 都是 namespace 的 1 號：要替自己的孤兒收屍（bash 會，別的程式不一定）、沒裝處理的訊號一律不收（連 Ctrl-C 的 SIGINT 也是，沒實測）。
- 每一隻 proc 都在自己的 user namespace 裡：裡面跑 `sudo`、setuid 程式不會成功（沒實測，機制如此）。
- 這裡的寫法（Python）每一隻 proc 多一支「中繼」行程（`aos-nsrelay`，在外面等 1 號結束、把結束碼傳回來）；用 C 的 `clone(CLONE_NEWPID)` 可以省掉，沒做。

**cgroup 為什麼貴**：把一支已經在跑的行程寫進 `cgroup.procs`，Linux 要等一輪 RCU，這台約 25～35 ms。連續快速搬時看不出來（bare 連續搬約 +0.8 ms），隔 50 ms 搬一次就每次都要等（`tests/bench.py` 故意隔開量）。用 `clone3(CLONE_INTO_CGROUP)` 讓孩子一出生就在那個 cgroup 裡，就不用等（`cgroup,clone3`）。

**沒試的**：被 `add` 進 k1 的 proc 在 k1 死時怎樣（照機制推：它不是 k1 的孩子、不在 k1 的 cgroup 或 namespace 裡，除了 (a) 以外每一條都不會收它，只有 k1 的格裡那條連結跟著消失）；pidns 與 cgroup 疊著用；cgroup 的 root 怎麼起（`systemd-run --user --scope` 之類）。

## ① 殭屍那一小段時間

`tests/zombie.py`：

| 情況 | 量到的 |
|---|---|
| kernel 自己起的，自己結束（20 次） | 殭屍 0.04～0.13 ms（中位數），最長 3.7～19 ms；格比殭屍晚一點拿掉，「格還在而那支已經死了」0.08～0.37 ms（中位數），最長約 3～11 ms |
| 同上，改成先拿格再收屍（`dropfirst`） | 殭屍 0.3～0.4 ms、格還在而已死 0.3 ms：跟原本量不出差別 |
| add 進來的，父行程一直不收屍（父行程活 1.5 秒） | kill 後**名冊的連結 1.1 ms 就拿掉**（kernel 用 pidfd，殭屍也算結束）；但它自己夾裡的 `.aos/proc` **還走得進去**，`kill -0` 說它在；殭屍卡了 1.5 秒＝父行程活多久就多久；這時再 `add` 它會被拒（原型判活時排除了殭屍） |
| kernel 被 kill -9，之後它起的那支死了 | 那支早被 init 收養（這台是 WSL 的 `Relay(1093)`），殭屍 0～3.3 ms；可是格沒人清，一直留著 |
| 判活的成本 | Python：`exists` 2～4 µs、讀 `/proc/<PID>/stat` 19～26 µs；bash：`[ -e ]` 7～11 µs、讀 stat 再判 119～136 µs |

| 候選 | 試的結果 | 後果 |
|---|---|---|
| 規則加一句「而且不是殭屍」 | 原型本來就這樣判（`live_pid`）；bash 一行就判得到：`read -r s < $P/.aos/proc/stat; s=${s##*) }; [ "${s%% *}" != Z ]` | 判得對；代價是不能只用 `ls`、`cd`、`[ -e ]`，要讀一個檔，慢約 10 倍（仍是 µs 級） |
| kernel 用 pidfd 一知道就拿掉格 | 原型本來就用 pidfd；換成「先拿格再收屍」量不出差別 | 名冊本來就對（1 ms 內）；但管不到「直接看那隻自己的夾」的人，也管不到 kernel 已經死了的時候 |
| 不改規則：殭屍算「還在」，直到它的父行程收屍 | Linux 自己就是這樣（`kill -0` 成功） | 規則最簡單；add 進來的、父行程不收屍的，會被當成活著，最久等於父行程的壽命 |

## ③ kernel 死後寫它的 `procs_ctl`

`tests/ctl.py`（「卡住」＝ 等 1 秒還沒回來就算卡住並收掉）：

| 寫法 | 結果 | 花多久 | 備註 |
|---|---|---|---|
| 具名管道，`echo kill x > procs_ctl` | **卡住** | 永遠 | 現狀 |
| 具名管道，`open(O_WRONLY｜O_NONBLOCK)` | ENXIO | 0.1 ms | 殼沒有這種開法；要工具或小程式 |
| 具名管道，`echo kill x 1<> procs_ctl`（讀寫開） | 回 0 | 6 ms | **不卡，可是那一行無聲無息丟了**，寫的人以為成了 |
| 具名管道，`timeout 0.2 bash -c 'echo … > procs_ctl'` | 124 | 0.2 s | 每個寫的人都要記得包 |
| 先看 `[ -e K/.aos/proc ]` 再寫 | 不寫（1） | 2～4 ms | 看完到寫之間 kernel 可能剛好死（沒製造出來）；碰到殭屍會判錯（①） |
| 上層 kernel 把死掉 kernel 的格刪掉，再 `echo > …/procs_ctl` | 「沒有這個檔」（1） | 2.5～8 ms | 只對有上層的 kernel 成立；root 的 `procs_ctl` 還是卡 |
| 已經卡住的寫的人，之後路徑被刪 | **還是卡著** | — | 刪路徑叫不醒它 |
| kernel 結束前自己刪掉 `procs_ctl`（夾留著），再 `echo >` | 回 0 | 2 ms | **殼新建一個普通檔**，無聲無息沒效果，還留下垃圾 |
| 活著的 kernel，具名管道（對照） | 回 0 | 2～10 ms | 不回話，成不成要自己看名冊 |
| 改成 unix socket，`echo > procs_ctl`（kernel 活著） | 失敗（ENXIO） | 2 ms | **活著也寫不進去**：殼不會開 socket，要 `nc -U` 之類 |
| 改成 unix socket，`echo … \| nc -U`（活著／死了） | 回 0／Connection refused | 5～10 ms／4～10 ms | 死了馬上知道；要多一支 client |
| 改成一支 call 的小程式，`K/procs_ctl kill x`（活著） | 回 0；`add` 壞路徑回 1 | 42～50 ms（負載高時一次量到 157） | 慢在起 Python；**會回結果碼**，被拒的原因也回得到呼叫者 |
| 同上（kernel 死了） | 125 | 33～86 ms | 馬上失敗 |
| 同上，有人照舊習慣 `echo … > procs_ctl` | 回 0 | 2.5 ms | **把那支程式本身覆蓋掉了**（試在副本上）；把程式設成唯讀就會變成「Permission denied」（另外試過） |

後兩種把 `procs_ctl` 從「寫進去的」改成「call 的」或「連上去的」，動到 11-25 定的「一行一道，寫進去不等」。

## 這台機器的限制

- 12-04 公司 WSL2（Linux 6.6.114.1-microsoft-standard-WSL2）、沒有 root。user namespace 開得起來（`unshare --user --pid --fork` 不用 root），最多疊約 30 層（`os.unshare` 在第 30 層回 ENOSPC）。cgroup v2，帳號有一棵 systemd 交給它的子樹（`user@1000.service` 底下），所以 cgroup 這條**這台做得到**；別台沒有 systemd 使用者服務、或在容器裡，可能就沒有能寫的子樹（`tests/run.py` 會偵測，做不到就印 unavailable）。Ubuntu 24.04 桌面版預設用 AppArmor 擋沒有 root 的 user namespace，那裡 pidns 這條可能起不來（這台沒擋，沒試別台）。
- 家機重跑（12-04 晚，Manjaro，Linux 6.18.63，真的 systemd、cgroup v2，在自己的 `systemd-run --user --scope` 裡）：`tests/run.py` 68 秒跑完、退 0。② 的總表 40 格跟上面公司那張**一格不差**；cgroup 搬進去每次 exec 多 +29.3 ms（只看機制 +24.0），clone3 +0.7；user+pid namespace 疊到第 32 層停；殭屍數字同一個量級；③ 裡 `nc` 那兩列這台沒裝 `nc`（127），小程式 `K/procs_ctl` 活著約 8 ms、kernel 死了 125 約 9 ms。
- 這台同時跑著別的東西（負載平均約 17），整條 `K/exec` 的時間跳得很兇（none 自己就在 77～113 ms 之間），所以「每次多花」以「只看機制」那欄為準，整條那欄只用來看 cgroup 搬家與 pidns 這種量得出來的。
- 孤兒被收養給 WSL 的 init（`Relay(1093)`），不是 systemd，所以跟一般 Linux 不完全一樣。

## 做的時候又發現的規格問題

1. **`AOS_NAME_PID` 在 pidns 裡要寫裡面的號碼（1），`.aos/proc` 要寫最外面的號碼**：同一隻的兩個號碼不同。規格現在說「`AOS_NAME_PID` 等於自己的 PID 才算數」，沒說是哪一層的 PID。
2. **namespace 的 1 號不收沒裝處理的訊號**：走 pidns 時，「從外面 `kill <PID>`（SIGTERM）」對每一隻 proc 都沒效，只剩 SIGKILL。規格的 kill 是 SIGKILL 所以不受影響，但「客氣地叫它走」要走它自己的 `ctl`。
3. **「kill 一個 proc」與「它自己結束」在 cgroup／pidns／pgroup 之下都會連它的背景小孩一起收**：照「直接 call 出來的算呼叫者的一部分」這是對的，可是一隻故意在背景留東西的 proc 會發現東西沒了。第一版待定第 4 條（「只收那一支，收不收得到看 kernel 有沒有開 cgroup」）要跟著改寫。
4. **搬格（被收養、或以後的「整棵搬走」）會讓 `AOS_SELF` 失效**：`AOS_SELF` 是起的時候寫死的絕對路徑；kernel 自己的 `procs/` 也是絕對路徑，搬了之後還會在舊位置重建夾。
5. **`procs_ctl` 改成程式的話，`echo >` 會覆蓋程式本身**，除非它是唯讀的。
6. **kernel 自己刪 `procs_ctl` 反而更糟**（殼會建一個普通檔）；要刪就整個夾一起刪。
7. 小的（實作，不是規格）：疊著的 cgroup 要從最裡層往外刪；只刪自己那層會失敗（`EBUSY`），一開始的版本就這樣留下空目錄，手動試的時候才發現，已修。

## 跟 kernel-first-1204 的差別

- `aos-kernel`：訊息改英文；`.aos/proc` 寫「我們看得到的 /proc 的號碼」（靠 pidfd 的 fdinfo），在 pidns 裡也對；`add` 先把 /proc 號碼換成自己 namespace 的號碼，換不到就拒；被別的 kernel 起的時候用 `/proc/self` 的號碼判斷夾裡住的是不是自己；其餘照抄。各條路的程式在 `killmodes.py`，預設 `none` 的行為跟原型一樣。
- 原型的規格問題 4、5（起不來的格會閃一下、`K/exec` 哪些跟 kernel 哪些跟呼叫者）這裡沒處理。
