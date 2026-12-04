# kernel-first-1204：第一版 aos kernel 與 proc 介面，親手試的小原型

**結論：照 [kernel與proc第一版-1204](../../../proto8/thinking/2026-12/04/kernel與proc第一版-1204.md)（第 3 版）做出來了，能起、能 kill，就這樣。** 一支 `aos-call`（call 的分派）、一支最小的 kernel `aos-kernel`（Python 標準庫）：必須的 `exec`，加上可選的 `procs/`（只有活著的）與 `procs_ctl`（只有 `kill`、`add` 兩個字）。kill、自己結束、當掉，那一格當場沒了（約 1 ms）；結束碼只回給起它的那次 call；kernel 可以疊。`python3 tests/run.py` 43 項全過（最後一版連跑五次），跑完不留行程、不留暫存夾。

找到規格要再想的三處（細節在「規格裡有問題的地方」）：殭屍讓「`.aos/proc` 走得進去＝活著」不成立；kill 一個 kernel 時它底下的會變成沒人管、格也被刪掉的孤兒；kernel 死了以後寫它的 `procs_ctl` 會卡住。

## 兩分鐘試一遍

照抄就能跑（bash 或 zsh；kernel 說的話會印在同一個終端）：

```sh
cd proto9/experiments/kernel-first-1204
R=/tmp/aos-try/R
./aos-kernel $R &                              # 1. 起 root kernel
ls -A $R                                       #    .aos  .exec.sock  exec  procs  procs_ctl
$R/exec samples/good-proc &                    # 2. exec 一隻（背景等它）
ls $R/procs                                    # 3. good-proc
cat $R/procs/good-proc/state                   #    它自己擺的 state
echo "kill good-proc" > $R/procs_ctl           # 4. kill：那格當場不見；背景那次 call 結束，退出碼 137
ls $R/procs                                    #    （空的）
samples/self-placed /tmp/aos-try/bob &         # 5. 一支沒人起的 proc，自己擺夾
echo "add bob /tmp/aos-try/bob" > $R/procs_ctl #    add 進名冊
ls -l $R/procs                                 #    bob -> /tmp/aos-try/bob
echo "kill bob" > $R/procs_ctl                 #    一樣 kill 得到
ls $R/procs; ls -A /tmp/aos-try/bob            #    名冊空了；bob 自己的夾還在（.aos/proc 斷了）
kill %1; rm -rf /tmp/aos-try                   # 6. 收：停 root kernel、刪掉
```

想再試疊一層（在第 6 步之前）：

```sh
$R/exec samples/k1 &                           # k1＝一個資料夾，入口連到 aos-kernel
$R/procs/k1/exec samples/agent hello &         # 在 k1 裡起 agent
ls $R/procs/k1/procs; cat $R/procs/k1/procs/agent/state
echo "kill agent" > $R/procs/k1/procs_ctl      # 先收裡面的
echo "kill k1" > $R/procs_ctl                  # 再收 k1（順序反過來，agent 會變孤兒，見下）
```

## 用法

| 東西 | 怎麼用 | 退出碼 |
|---|---|---|
| `aos-call <目標> [參數…]` | 普通可執行檔＝exec；資料夾＝只看 `<目標>/.aos/.meta/call`；沒有斜線的名字照 PATH 找 | 目標自己的；126＝找到了不能 call；127＝找不到 |
| `aos-kernel <夾>` | 起一個 kernel，把夾擺出來。被別的 kernel 的 `exec` 起時不用給夾，用 `$AOS_SELF` | 正常不結束；125＝夾裡已住著別的活 proc |
| `K/exec <目標> [參數…]` | 請 K 起一隻：在 `K/procs/<名>/` 開一格、在 K 的環境裡 call 目標；呼叫者等它 | 那隻的（被訊號收＝128＋訊號）；126／127 同上；125＝kernel 出事 |
| `echo "kill <名>" > K/procs_ctl` | 對那格 `.aos/proc` 指到的行程送 SIGKILL | 寫進去不等 |
| `echo "add <名> <絕對路徑>" > K/procs_ctl` | 路徑底下要有走得進活行程的 `.aos/proc`；名冊放一個連結 | 寫進去不等；被拒的原因印在 kernel 的 stderr |
| `python3 tests/run.py` | 跑測試（約 5 秒） | 0＝全過 |

## 佈局

```
kernel-first-1204/
├── aos-call          call 的分派（Python）
├── aos-kernel        kernel（Python 標準庫，單檔）
├── aos-kexec         K/exec 的本體；kernel 起來時放 K/exec -> 這支
├── samples/
│   ├── good-proc     乖 proc：在格裡擺 ctl、state；ctl 只認「exit <碼>」
│   ├── agent/        資料夾形式的「原始碼樹」：.aos/.meta/call -> ../../start
│   ├── k1/           資料夾形式的 kernel：.aos/.meta/call -> aos-kernel
│   └── self-placed   沒人起的 proc：自己擺夾（.aos/proc、state），等人 add
└── tests/run.py      測試（lib.py 是它的小工具）
```

kernel 擺出來的夾：

```
K/
├── .aos/proc -> /proc/<PID>   root 自己擺；被別的 kernel 起的，那邊擺好了就不動
├── exec -> …/aos-kexec        必須
├── procs/                     名冊：exec 起的是真夾（就是那隻的 $AOS_SELF）；add 的是連結
├── procs_ctl                  具名管道
└── .exec.sock                 exec 跟 kernel 講話用的（實作，不是介面）
```

## 對照規格

| 規格 | 這裡 | 測到的項目 |
|---|---|---|
| 第 1 節 call 的分派表、126／127 | `aos-call` | 「call 的分派」9 項 |
| 第 1 節「直接 call 出來的算呼叫者的一部分」（定） | 被起的那隻直接 call，名冊不多一格 | 「exec…」第 11 項 |
| 第 2 節 `exec`（定：唯一必須）、`procs/`、`procs_ctl` 的 `kill`／`add`、`add` 推到底 | `aos-kernel`、`aos-kexec` | 「exec…」「add」兩段 |
| 第 3 節表格五列、結束碼 | 一格以 pidfd 盯著，一結束就拿掉；退出碼經 socket 回給那次 exec | kill 後 137、自己結束 3、add 進來的自己結束 5、kernel 被 kill -9 |
| 第 4 節 proc 介面（`.aos/proc` 必須；`ctl`、`state` 自己擺；`AOS_*` 三個由 K 設） | kernel 只擺 `.aos/proc`；`good-proc` 自己擺 `ctl`、`state` | 「exec…」第 3、9 項 |
| 第 5 節例子（`procs/k1/procs/alice`） | `samples/k1` | 「疊兩層 kernel」5 項 |
| 第 7 節試過的六件 | 全部重做一次 | 對應的各項 |

## 照還沒裁的【擬】做的

[kernel與proc第一版待定-1204](../../../proto8/thinking/2026-12/04/kernel與proc第一版待定-1204.md) 第 2 節 15 條都照推薦做；跟程式有關的是這幾條：

- 第 1 條：直接 call 出來又想被管的，自己擺夾再 `add`（`samples/self-placed` 就是這樣）。**使用者還沒單獨回過。**
- 第 2 條：`add` 只收路徑，不收單獨一個 PID。
- 第 3 條：自己死掉的格當場拿掉；死掉的格不佔名字。
- 第 4 條：`kill` 只收那一支（沒開 cgroup）；kill 不在的名字不算錯。
- 第 5 條：結束碼只回給那次 call；起不來 125／126／127。
- 第 6 條：`procs_ctl` 不收 `exec`。
- 第 7 條：`exec` 起的一律進名冊，名字＝目標的檔名，撞了加 `-2`、`-3`。
- 第 8 條：kernel 只擺 `.aos/proc`；死了整格刪掉。
- 第 10、11 條：連結跟到底再判；不可執行＝126、不猜格式；socket、具名管道不能 call；入口從 `argv[0]` 知道自己的資料夾；cwd 不動；入口本身是資料夾就再看一層。
- 第 12 條：call 資料夾要一支小工具（就是 `aos-call`）。
- 第 13 條：同步；不等是呼叫者自己的事（殼的 `&`）。
- 第 1 節表格的 126／127 本身也是【擬】。

## 我自己決定的（規格沒寫、又不得不決定）

1. **`aos-call` 用 Python 寫。** bash 的 `exec` 碰到沒有 `#!` 的可執行文字檔會自己拿 sh 去跑，等於猜格式；Python 的 `os.execv` 不會（回 126）。代價是慢（見量到的數字）。
2. **沒有斜線的名字照 PATH 找**（跟殼一樣），所以 `K/exec sleep 60` 可以；當前目錄的資料夾要寫 `./agent`。
3. 入口一層套一層最多 8 層，超過＝126。
4. **`K/exec` 跟 kernel 怎麼講話**：kernel 在夾裡多擺一個 `.exec.sock`（unix socket），`K/exec` 連上去、把自己的 stdin／stdout／stderr 交過去（SCM_RIGHTS），等一行退出碼。兩邊都先 `chdir` 再用相對路徑連，因為 unix socket 的路徑最長 107 字，疊幾層就超過。
5. **`exec` 起的那隻拿到什麼**：環境變數是 kernel 自己的（再加 `AOS_SELF`、`AOS_NAME`、`AOS_NAME_PID`）、cwd 是呼叫者的、stdin／stdout／stderr 是呼叫者的。「這裡組環境」在 `aos-kernel` 的 `build_env()`，第一版什麼都不包。
6. kernel 先開格、擺好 `.aos/proc`，才讓那隻開始跑（中間用一條 pipe 擋著），所以沒有「起了還沒進名冊」的空檔。代價：目標是 126／127 時，那一格會在幾 ms 內出現又消失（判斷是在那隻裡面的 `aos-call` 做的）。
7. `procs_ctl` 寫進去不等，沒有回話的地方；kernel 說的話（起了、沒了、add 被拒的原因）印在它自己的 stderr。看不懂的行印一句就略過。
8. `add` 的路徑要絕對路徑；名字不能空、不能有 `/`；路徑可以有空白（一行只切前兩刀）。
9. 判活不算殭屍（見下面第 1 個問題）。
10. 磁碟上留著死掉的格（例如上一個 kernel 被 kill -9）時，下次有人要用那個名字，kernel 先清掉再用；沒人要用就不動。kernel 起來時不掃。
11. kernel 的夾裡已經住著一支活的、又不是自己的 proc，就不起（退 125）。
12. `K/exec` 連不上 kernel、或 kernel 沒回碼就斷了＝125；按 Ctrl-C 只停得了 `K/exec` 自己（退 130），起出來那隻照跑，要收得寫 `kill`。
13. kernel 被 SIGTERM 就照預設死掉，不收底下的、不清格。

## 規格裡有問題的地方

1. **「`.aos/proc` 走得進去＝活著」碰到殭屍不成立。** 一支行程結束了、它的父親還沒收（`wait`），`/proc/<PID>` 還在、走得進去。例：`add` 進來的 bob 被 kill 之後，起它的殼還沒 `wait` 的那段時間，`bob/.aos/proc` 照樣走得進。kernel 自己用 pidfd 不受影響；讀的人要多看一眼 `/proc/<PID>/stat` 的狀態不是 `Z`（這裡的 `live_pid()`、測試的 `alive()` 都這樣做）。規則可能要寫成「走得進去、而且不是殭屍」。
2. **kill 一個 kernel，它底下的變成孤兒，格還被刪掉。** 第 2 節「kill 只收那一支」加上第 3 節「K 起的整格拿掉，裡面的一起沒了」，疊在 kernel 上：`kill k1` 只殺 k1 那支，k1 起的 agent 還活著（試過），但 agent 的格在 `procs/k1/procs/agent`，跟著 k1 那格被 root 刪掉——活著、沒有 `AOS_SELF`、名冊上找不到、只能用 Linux 的 `kill <PID>` 收。要不要 kernel 起的一律開 cgroup（或至少 process group）一起收，或 kill 一個 kernel 時先收它的名冊，要使用者定。
3. **kernel 死了以後，寫它的 `procs_ctl` 會卡住。** 具名管道沒人讀，`echo … > procs_ctl` 就停在 open 不回來。第 3 節「kernel 死了，讀的人看 `.aos/proc` 還是判得對」對讀成立；對寫，寫的人要先看 kernel 那格的 `.aos/proc`，或用不擋的方式開。
4. 小的：第 3 節「起不來＝沒有格」這裡只做到「幾 ms 內就沒了」（上面第 6 條）；要做到一格都不出現，kernel 得自己先判一次 126／127，等於把 `aos-call` 的判斷抄一份。
5. 小的：第 1 節說被 call 的繼承呼叫者的一切；`K/exec` 是「在 K 的環境裡 call」，哪些跟 K、哪些跟呼叫者，規格沒寫（上面第 5 條是我挑的）。從終端前景 `K/exec` 時，那隻不在終端的前景行程組裡：Ctrl-C 到不了它，它讀終端可能會被停住（後者推測，沒試）。

## 沒做的

- 規格說延後、或使用者說不做的：停／繼續（`stop`／`start`）、再起、`status`、`src`、`forget`、服從程度與擋冒名、起的時候指定名字、只從名冊拿掉不殺、搬走。
- call `X/m` 的查找（`X/.aos/<介面>`、物件本身、`.meta/index`）：`aos-call` 只做分派，不讀 aos 自己的格式。
- 放進裡面的入口 `/.aos/kernel/…`：沒有 namespace，裡面的 proc 本來就走得到 `K/procs_ctl` 的路徑。
- namespace、bwrap、cgroup、seccomp：`build_env()` 留了位置，沒包。跨 PID namespace 的 `add`、PID 被重用的情形也沒試（只用了 pidfd）。
- kernel 起來時清殘留、kernel 結束時收底下的。

## 量到的數字

`python3 tests/run.py` 最後一段量的，12-04 公司這台（WSL2），最後一版連跑五次：

| 量什麼 | 怎麼量 | 五次各自的中位數（範圍） |
|---|---|---|
| 直接跑 `/bin/true` | `subprocess.run` 20 次取中位數 | 1.0～4.1 ms |
| `aos-call true` | 同上 | 32～40 ms |
| `K/exec true` | 同上（root kernel 已起好） | 70～85 ms |
| 寫 `kill <名>` 到那格不見 | 背景起 `sleep 60`、寫 `procs_ctl`、每 1 ms 看一次那格在不在，10 次 | 約 1.3～1.6 ms（單次最大 3～11 ms） |

讀法：慢的是起 Python（這台 `python3 -c pass` 約 20～40 ms）；`K/exec` 等於起兩次 Python（`aos-kexec`、`aos-call`）。kernel 自己做事是 1 ms 等級。要快就把 `aos-call`、`aos-kexec` 換成 C 或 sh（11-30 的 [aos-run-1130](../aos-run-1130/README.md) 量過 C 約 3 ms）。

## 測試

`python3 tests/run.py`：在 `mktemp` 開的暫存夾裡起 kernel、擺假 proc，43 項；每支起的行程都帶一個環境變數記號，收尾時照記號殺光（正常只剩 root kernel 與「kernel 被 kill -9」那段故意留下的孤兒，共 2 支）、確認一支都不剩、刪掉暫存夾。不寫 `__pycache__`。
