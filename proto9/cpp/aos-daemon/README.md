aos-daemon：照「daemon 只提供資訊與工具、判斷全交給 init」重做的第一版 daemon（C++20，不用 root）：自己開 user／PID／mount namespace 當 1 號，擺出一個資訊與工具的目錄（外面走 `/proc/<PID>/cwd`、init 在自己天空裡的 `daemon_path`（預設 `/aos`）讀寫，不給它任何權限），自己住進只有這個目錄的小世界，先起 init（有設定的話），其他 proc 由 `start` 起、各進一個 Landlock domain、預設各有自己的 network namespace（只有 lo）、每隻（含 init）各有自己的 IPC namespace（SysV IPC 與 POSIX mqueue 碰不到外面與兄弟）、每隻（含 init）exec 前都上一層 seccomp（預設內建的擋單）；每隻 proc 的資訊是一個真的夾 `procs/<名>/`，`forget` 就消失；停止訊號只收外面與 init 送的；目錄的 `.aos/decl/` 擺 aoslua 的介面宣告（`aos/ctl`、`aos/jsonpath`、`aos/proc`；舊寫法 `__meta/__interfaces` 11-27 改名，12-01 再改名 `decl`）；入口在 `.aos/kernel/exec`（12-01 搬家；舊名這一版還擺，見「舊名」）；`kill` 送給整個 cgroup；bind 可以限定「從某個夾往下開」、天空表記下實際開到的位置；daemon 握著的外面那一層跟著外面的掛卸走；`start -in` 在另一隻 proc 的包裡起一隻（cgroup 開在它底下、天空是它的重放再加自己的、同一個 network namespace、先上它的 seccomp；它死了裡面的跟著走）；目錄與每隻 `procs/<名>/` 各擺一個入口 `.aos/kernel/exec`（跑它＝在這裡起 CMD，前景、拿呼叫者的 stdin/stdout/stderr（檔與管子由入口轉）、傳回退出碼；11-30 T3【擬】）；正式要求 Linux 6.12，舊版照跑、`status` 講明風險。

# aos-daemon（proto9，11-26）

← [proto9](../../README.md)｜設計：[daemon職責-1126](../../../proto8/thinking/2026-11/26/daemon職責-1126.md)（第 1～8 條；「實作時定的」第 1～37 條；第 39～45、50 條＝疊 daemon 等新版 Linux、舊版照跑講明風險、不用 bwrap、`beneath`／`real`、init 重起前清舊 cgroup、外面那一層改 slave、收掉 `daemon_access: ptrace`、審查小事；第 38、47 條還在跟使用者談；第 48 條（`events`）11-29 照推薦做了【擬】；第 46 條（看得到什麼是路由、行程之間是牆）是立場，其中「每隻自己一個 PID namespace」先不做；第 49 條（FUSE kernel）是待辦；見下面「還沒做的」）、[daemon當容器-1125](../../../proto8/thinking/2026-11/25/daemon當容器-1125.md)（五樣）｜前身：[sky-1125 小實驗](../../experiments/sky-1125/README.md)（Python 玩具，這裡照它的做法改寫成 C++）｜用的庫：[aos-procfs](../aos-procfs/README.md)

舊的 proto9 aos-daemon（照舊前提做的：判卡住、自動重起、register）11-26 使用者說收掉，最後一版在 commit `068bfb2fb`；這支原本叫 aos-daemon2，收掉舊的後改名。

**init**＝daemon 起的第一隻（地位像 Linux 的 1 號），判斷都歸它。使用者 11-26 定名 init（原本叫主 kernel、main kernel）：設定鍵、參數、`status` 的行、訊息、測試全改了，**舊名不再收**（daemon 設定檔的 `kernel`、`on_kernel_exit` 是不認得的鍵，`--kernel`、`--on-kernel-exit` 是不認得的參數，都是退出碼 2）。init 在 `procs/` 底下的名字照它設定的 `name`（測試裡叫 `main`）。

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| `src/main.cpp` | 入口與「起動那一層」：讀 daemon 設定檔與參數（參數蓋過檔）、需要時經 `systemd-run --user --scope` 拿一個 cgroup、開 namespace、用 `newuidmap`／`newgidmap` 寫對照表、把訊號轉給 daemon、daemon 結束後清 cgroup |
| `src/daemon.cpp` | daemon 本體（1 號）：握住要的 fd、擺目錄、換根進小世界、起 init、收屍、init 死了照起動參數做（重起前清掉舊 init 的 cgroup）、`procs/<名>/` 的建與拿、工具檔的六個指令（`kill` 送給整個 cgroup 或行程組；`start -in` 在另一隻的包裡起，那隻死了包裡的跟著走、`forget` 連包裡的一起拿）、停止訊號的寄件人、介面宣告、舊版 Linux 的警告、事件流 `events`（收屍、起、`kill`、`forget`、init 重起、結束時各推一行） |
| `src/spawn.cpp` | 起一隻 proc：子行程先在小世界拿 daemon 的目錄（init 才要）、進原本那一層拿來源（`beneath` 時從那個夾往下開）並量出真實位置、根從零組天空（每隻開自己的 IPC namespace；`net none` 時也開自己的 network namespace、打開 lo；在包裡起的進 parent 的那一份；在包裡起的先進 parent 的 mount namespace 複製它整棵掛載樹、用 parent 的 uid 開 child 的來源與 stdout／stderr，掛好後卸掉 daemon 的目錄、parent 的 tmpfs 上蓋新的）、換根、進 cgroup（夾底下的 `self/`）、上鎖（在包裡起的先上 parent 的 seccomp）、exec；跑的時候掛、卸 |
| `src/inpack.cpp` | `start -in` 的設定檢查：uid、`net`、網路 proc（`role`、`scoped`）、`proc`／`dev`、child 設定裡的路徑（parent 天空裡的）要在 parent 的 bind 上（照它的表先擋明顯不行的、換出給人看的外面路徑）；天空表該有的 parent 那幾行 |
| `src/ns.cpp` | 天空表：讀那隻的 `/proc/<PID>/mountinfo`，一個掛載一行，對回設定標上來源 |
| `src/config.cpp` | 讀設定檔（json）與天空的每一行（含 `beneath`、`size`、`root_size`）；太深的 json 不解；init 的 `daemon_path` 與 cgroup 夾的位置 |
| `src/seccomp.cpp` | seccomp 過濾器（手寫 BPF）：內建的擋單、使用者名單檔、x86_64 系統呼叫名字表（`make` 時產生的 `build/gen/syscalls_x86_64.inc`）、`locks` 檔的那一行 |
| `Makefile` | 編譯；另外從編譯器找得到的 `asm/unistd_64.h` 產生系統呼叫名字表（見下面「seccomp」的名單檔） |
| `src/entry.cpp`、`src/entry.hpp` | 入口（11-30 T3【擬】）：把 `aos-daemon-entry` 讀進記憶體、擺成 `.aos/kernel/exec` 與每隻的 `procs/<名>/.aos/kernel/exec`、宣告與說明、`exec_template` 的檢查與 `.aos/entry/template.json`、收呼叫者 stdin/stdout/stderr 的 `.aos/entry/stdio`（等著被 `start` 拿走的 fd；只收 socket、終端機、`/dev/null` 一類；起了之後看著那條連線，斷了就殺那隻） |
| `entry/entry.c` | 入口本身（`build/bin/aos-daemon-entry`，靜態連結的 C）：在呼叫者的天空裡跑，找旁邊的 `ctl`、交出 fd（檔與管子換成 socket、自己轉）、`start -json`／`start -in`、等 `events` 的 `exit`、`forget -k`、傳回退出碼 |
| `src/util.cpp` | 小工具：經起動前握住的根讀外面的檔、時間、記錄、訊號名字 |
| `src/common.hpp` | 共用的型別 |
| `tests/run.py` | 測試（`make test`） |
| `tests/toys.py` | 測試時在天空裡跑的小程式 |
| [`vs-codex-srt.md`](vs-codex-srt.md) | 跟 Codex 的 Linux 沙箱、sandbox-runtime（srt）逐條對照的三張表、加進擋單的、給使用者挑的、從他們測試改寫的測項（11-27） |

aos-procfs 的原始碼在 `make` 時編進 `build/obj/procfs/`，不動 `../aos-procfs` 的任何檔（含它的 `build/`）。JSON 用 `../third_party/nlohmann`。

## 怎麼編、怎麼跑

```
cd proto9/cpp/aos-daemon
make            # build/bin/aos-daemon 與 build/bin/aos-daemon-entry（入口，靜態連結：要 glibc 的 libc.a，Arch 的 glibc、Ubuntu 的 libc6-dev 都有）；
                # -Wall -Wextra 沒有警告；要 Linux 的標頭（Arch 的 linux-api-headers、Ubuntu 的 linux-libc-dev）
make test       # tests/run.py：約 80 秒（grace 組要等寬限、stuck 組照實等三次 10 秒逾時）；只跑某幾組：python3 tests/run.py basic restart
                # slave、notmp 兩組要 unshare（util-linux），沒有就跳過
```

手動玩（`init.json` 的寫法見下面「設定檔」；也可以 `build/bin/aos-daemon daemon.json &`，見下面「daemon 設定檔」）：

```
$ build/bin/aos-daemon --init /path/to/init.json &
export AOS_ROOT=/proc/12345/cwd          # 外面（使用者）用的；init 拿到的 AOS_ROOT 是它的 daemon_path（預設 /aos）
$ cat /proc/12345/cwd/status
$ echo "start /path/to/worker.json" > /proc/12345/cwd/ctl
$ cat /proc/12345/cwd/procs/worker/ns
$ echo "kill worker TERM" > /proc/12345/cwd/ctl
$ echo "forget worker" > /proc/12345/cwd/ctl
$ kill %1        # daemon 結束，底下整片跟著走
```

**寫 `ctl` 前先對一下 PID**（審查小事 9）：`export AOS_ROOT=/proc/<PID>/cwd` 這個路徑會過期——daemon 結束、那個 PID 被別的行程拿去之後，`echo … > $AOS_ROOT/ctl` 會在別人的工作目錄裡建一個叫 `ctl` 的普通檔。手動用時先 `grep pid_host $AOS_ROOT/status`，對得上 export 那行的數字再寫（讀不到 `status` 就是 daemon 已經不在）。腳本裡同理。（固定位置的連結 `$XDG_RUNTIME_DIR/aos-daemon/<名字>` 這版沒做：daemon 還沒有名字設定。）

**印完 export 那行就放開 stdout**【擬】（11-30；完全體規劃網頁的題「`eval "$(aos-boot root/)"` 要不要直接能用」，使用者答「都按照推薦」＝甲）。狀態：改了、有測試、審過一輪（fable 只讀，11-30：沒有高、也沒有中風險——init、proc、`start -in` 的 child、入口起的 CMD 拿到的 fd 新舊兩版一樣；那一行只印一次、EOF 不會早於它；沒有東西靠 fd 1 一直開著。三個低風險：呼叫者那邊的 `/dev/null` 是 FIFO 時起動那一層卡在開它上面（這次改出來的）、沒有 `/dev/null` 時悄悄退回不放開——兩個都改了：不阻塞地開、開了查它真的是裝置 (1,3)，不是或沒有就改把 `/` 的 O_PATH fd 擺上 fd 1（寫它只會 EBADF），`outeof` 組加 7 項、對改之前 3 項失敗；第三個是測試沒蓋到 stdout 是 socket、fd 0 與 2 也關著這幾種，還開著。低風險改了、未再審）。另記審查順手看到的、不是這次改的：`2>&-` 起的時候 daemon 自己的 fd 會落在 2 號、整份 log 悄悄丟掉（fd 1 有補、0 與 2 沒有），還開著。
- 以前：daemon 印完那行之後 fd 1 一直開著，起動那一層（launcher）也一直拿著同一個 fd 1（init 與 proc 的 stdout 本來就是 `/dev/null` 或設定給的檔，不拿 daemon 的）。所以讀 stdout 的人讀完那行等不到 EOF。
- 現在：起動那一層 clone 出 daemon 之後馬上把自己的 fd 1 換成 `/dev/null`（它自己不印 stdout）；daemon 寫完那一行也把 fd 1 換成 `/dev/null`（換根之前先開好）。用 `dup2` 不用 `close`：之後誤寫 fd 1 不會落到別的開檔裡。stderr 不動。讀 stdout 的人讀到那一行就到 EOF，daemon 照跑。
- 叫的時候 fd 1 關著（`>&-`）：起動那一層一開始先補一個 `/dev/null` 到 fd 1。以前這種情形 daemon 握著的 `/proc`（`O_PATH`）會拿到 1 號，export 那行寫進它（寫不出去）；現在換 `/dev/null` 不會蓋掉 daemon 自己握著的 fd。
- **`eval "$(aos-daemon daemon.json)"`（不帶 `&`）照樣不回來**：sh、bash、zsh 的 `$(…)` 讀到 EOF 之後還要等裡面那個行程結束（為了 `$?`），而起動那一層要一直在（轉訊號、等 daemon、清 cgroup）。這一半這次沒改（要改得讓起動那一層印完就退、daemon 交給別人收，退出碼、訊號轉送、cgroup 收尾都會跟著變，要使用者定）。現在能用的寫法：
  ```
  eval "$(build/bin/aos-daemon daemon.json 2>daemon.log &)"   # 約 0.01～0.05 s 回來；以前永遠不回來
  grep pid_host "$AOS_ROOT/status"
  kill <起動那一層的 PID>                                       # = /proc/<daemon PID>/stat 的 ppid；它轉 SIGTERM、收尾
  ```
  `aos-boot-1130` 那種經 `aos-exec root/` 起的一樣：`eval "$(aos-exec root/ 2>boot.log &)"`。

起動參數：

| 參數 | 意思 |
|---|---|
| `DAEMON_CONFIG`（位置參數，最多一個） | daemon 設定檔，見下面「daemon 設定檔」；下面的參數寫了就蓋過檔裡的值 |
| `--init CONFIG` | init 的設定檔（跟 `start` 同一種格式）；相對路徑從起動時的 cwd 算。**沒給 daemon 設定檔時一定要給**（只用參數又沒 `--init`：退出碼 2，說明裡提示「要沒有 init 的 daemon，給一份不寫 `init` 的 daemon 設定檔」，見下面「沒有 init」） |
| `--on-init-exit restart\|exit` | init 死了：`restart`（預設）重起；`exit` daemon 直接結束 |
| `--restart-limit N`、`--restart-window S` | `S` 秒內死超過 `N` 次就不再起（預設 5、60）；之後怎樣看 `--on-restart-limit` |
| `--on-restart-limit exit\|stay` | 到重起上限：`exit`（預設）daemon 以 1 結束；`stay` daemon 留著、沒有 init，見下面「到重起上限」 |
| `--exit-code init\|own` | `on_init_exit exit` 時 daemon 的退出碼：`init`（預設）用 init 的；`own` 用自己的 **3**，見下面「退出碼」 |
| `--cgroup auto\|off\|PATH` | `auto`（預設）：不在交給自己的 cgroup 裡，就用 `systemd-run --user --scope -p Delegate=yes` 重跑自己；沒有 systemd --user 就當 `off`。`PATH`（絕對路徑）：用這個已經交給自己的 cgroup v2 夾，見下面「cgroup」 |
| `--subuid auto\|off` | `auto`（預設）：`/etc/subuid`、`/etc/subgid` 有範圍又有 `newuidmap`／`newgidmap` 就接在 1 號後面 |
| `--exit-grace S` | 收到 SIGTERM／SIGINT／SIGHUP 時先只對 init 送 SIGTERM、最多等 `S` 秒再全部 SIGKILL（預設 0＝馬上），見下面「結束」 |
| `--on-parent-death exit\|stay` | 起動那一層死了：`exit`（預設）daemon 跟著走；`stay` 留著，見下面「起動那一層死了」 |

### daemon 設定檔（使用者 11-26 定）

`aos-daemon daemon.json`：一個位置參數＝daemon 設定檔的路徑（相對路徑從 cwd 算，`status` 的 `config` 寫成絕對路徑）。一個 JSON 物件，每個鍵都可不寫，不寫＝下面的預設（跟命令列的預設一樣）；**不寫 `init` 就是沒有 init 的 daemon**（使用者 11-26 定，見下面「沒有 init」）：

```json
{
  "init": "init.json",
  "on_init_exit": "restart",
  "restart_limit": 5,
  "restart_window": 60,
  "on_restart_limit": "exit",
  "exit_code": "init",
  "exit_grace": 0,
  "on_parent_death": "exit",
  "cgroup": "auto",
  "subuid": "auto"
}
```

| 鍵 | 型別與值 | 對到的參數 |
|---|---|---|
| `init` | 字串：init 設定檔的路徑，相對路徑**從 daemon.json 所在的夾算**（絕對路徑也行）；或物件：整份 init 設定直接寫在這裡（跟 `start` 同一種格式）；不寫＝沒有 init | `--init` |
| `on_init_exit` | `"restart"`／`"exit"` | `--on-init-exit` |
| `restart_limit` | 整數 ≥ 0（`2.5`、`"5"` 都拒） | `--restart-limit` |
| `restart_window` | 數字 ＞ 0（秒） | `--restart-window` |
| `on_restart_limit` | `"exit"`／`"stay"` | `--on-restart-limit` |
| `exit_code` | `"init"`／`"own"` | `--exit-code` |
| `exit_grace` | 數字 ≥ 0（秒，可以有小數） | `--exit-grace` |
| `on_parent_death` | `"exit"`／`"stay"` | `--on-parent-death` |
| `cgroup` | `"auto"`／`"off"`／絕對路徑（已經交給自己的 cgroup 夾，起動那一層看到的路徑；相對路徑拒） | `--cgroup` |
| `subuid` | `"auto"`／`"off"` | `--subuid` |
| `exec_template` | 物件：入口 `.aos/kernel/exec` 起最上層 proc 用的設定（跟 `start` 同一種格式，但不寫 `name`、`argv`、`stdout`、`stderr`、`stdio`、`daemon_access`、`daemon_path`）；或字串：放這份設定的檔的路徑（相對路徑從 daemon.json 所在的夾算）；不寫＝沒有範本。起動時檢查，錯了起不來（退出碼 2）。見下面「入口」（11-30 T3【擬】(使用者 11-30「都先按推薦」「做」；可以單獨撤)） | 沒有參數 |

- **參數蓋過檔**：`aos-daemon daemon.json --exit-grace 10` 用檔裡的其他值、`exit_grace` 用 10。檔裡有 `init` 又給了 `--init`：用 `--init`（檔裡沒有 `init` 而給了 `--init` 也一樣有 init）。只給參數不給檔（`aos-daemon --init init.json …`）照舊能用，`status` 的 `config` 寫 `-`。
- 不認得的鍵（含舊名 `kernel`、`on_kernel_exit`）、型別不對、值不對、檔讀不到、不是 JSON、**同一個物件裡重複的鍵、超過 64 層**（11-29 起，跟 proc 設定同一套查法，審查 L3；以前重複的鍵默默用後面那個）、最上層不是物件、給了兩個位置參數、只用參數又沒有 `--init`：起不來，退出碼 2，stderr 一行英文說明（跟其他起動錯誤一樣）。init 設定本身寫錯（路徑那份或內嵌那份）照舊由 daemon 讀時拒、退出碼 2。
- **內嵌的 init 設定**：`procs/<名>/config` 寫 **`<daemon.json 的絕對路徑>#/init`【擬】**（JSON pointer 的寫法，指到檔裡那一格）；init 重起時用起動時讀到的那份，不再讀檔（路徑那種也一樣）。
- `"cgroup": "off"` 時 `status` 寫 `cgroup: off ("cgroup": "off" in the daemon config)`；命令列的 `--cgroup off` 照舊寫 `off (--cgroup off)`。
- `--cgroup auto` 經 `systemd-run` 重跑自己時，daemon 設定檔與 `--init` 的路徑先換成絕對路徑，其他參數（含蓋過檔的）照原樣帶過去；重跑後再讀一次檔。

### 沒有 init（使用者 11-26 定）

daemon 設定檔不寫 `init`（也沒給 `--init`）：daemon 照樣起來、擺目錄、印 export 那行，但不起任何 proc。

- 沒有人拿到 `AOS_ROOT`（`start` 起的 proc 本來就不給）；目錄只有外面走 `/proc/<daemon PID>/cwd` 碰得到，`ctl` 的指令照用（`start`、`kill`、`forget`…都由外面的人寫；`restart-init` 是 `EINVAL NoInit`）。
- `status`：`init: -`、`init_state: none (no init in the daemon config)`、`init_access: -`；`on_init_exit`、`restart_limit`、`on_restart_limit`、`exit_code` 照印設定的值，但用不到；`init_restarts` 一直是 0。stderr 記一行 `no init (the daemon config has no "init") …`。
- 收到 SIGTERM／SIGINT／SIGHUP：沒有人可給寬限，**直接全部 SIGKILL**、以 0 結束（`exit_grace` 設了也一樣）；stderr 寫 `exiting (got SIGTERM, no init)`。
- **只用參數（沒有 daemon 設定檔）又沒給 `--init`：照舊拒**（退出碼 2，說明裡提示寫一份不含 `init` 的 daemon 設定檔，例如只有 `{}`）**【擬】**：只用參數起的人多半是忘了 `--init`，悄悄起一個沒有 init 的 daemon 反而意外；要沒有 init 就明寫一份 daemon 設定檔。
- `{}`（空物件）是合法的 daemon 設定檔：全部預設、沒有 init。

### 到重起上限（`on_restart_limit`，使用者 11-26 定）

- `exit`（預設，照以前）：init 在 `restart_window` 秒內死超過 `restart_limit` 次，daemon 以 1 結束、整片收掉。
- `stay`：daemon **不結束**，其他 proc 照跑，外面的人照樣用 `ctl`。
  - init 不再起；死掉的那筆**留在表上**（`procs/<名>/` 在、`state` 是 `dead`、`exit` 記著最後一次怎麼死的）**【擬】**，要拿掉就 `forget`（之後同名的 `start` 是一般 proc，不是 init）。
  - `status`：`init` 照寫它的名字；`init_state: gone (restart limit reached: init died N times within W s, more than --restart-limit L; on_restart_limit stay)`；`init_restarts`、`init_last_exit` 照記。stderr 記 `… on_restart_limit stay: not restarting it, the daemon keeps running without init`。
  - 要 init 再起：`ctl` 寫 `restart-init`（使用者 11-26 定，見下面「`restart-init`」）。`start` 收的設定就算寫成 init 那份，起來的也只是一般 proc（進 Landlock、不給 `AOS_ROOT`；設定裡有 `daemon_access`、`daemon_path` 還會被拒）。
  - 之後收到結束訊號：沒有 init 可等，直接全部 SIGKILL、以 0 結束。

### `restart-init`（使用者 11-26 定，daemon職責「實作時定的」第 33 條）

`echo restart-init > $AOS_ROOT/ctl`（不帶參數）：

- **只在 init 不在時能用**：表上的 init 已經死了（到重起上限而 `stay` 的 `gone`）、或已經 `forget` 掉、或還沒起過。init 活著：寫入當場 `EINVAL`、`aos_ctl_error` 是 `InitAlive …`。daemon 設定沒有 init：`EINVAL`、`NoInit the daemon config has no init`**【擬：當場拒，跟其他寫錯的一樣】**。帶參數：`EINVAL ArgumentsBad`。表上同名的是一般 proc（`forget main` 之後有人 `start` 了一隻叫 `main` 的）：`EINVAL ProcExists … (forget it first)`**【擬】**。
- 照 daemon 設定的 init（起動時讀到的那份，跟自動重起一樣不再讀檔）起一隻**真正的 init**：掛 `daemon_path`（與旁邊的 `cgroup`）、給 `AOS_ROOT`、照它的 `locks.landlock`、`net`、`seccomp`。
- 表上舊的那筆先拿掉（`procs/<名>/` 整個拿掉，跟自動重起一樣）；**重起次數歸零**：`init_restarts` 與 `init_deaths_in_window` 都回到 0（重起的時間窗重新算）**【擬：兩個都歸零】**，`gone` 的狀態清掉；`init_last_exit` 照留（是上一隻的事）。stderr 記 `restart-init: starting init main (restart count reset)`。
- 起來之後照平常的規則：再死就照 `on_init_exit`／`restart_limit` 走。
- **起不來**（例：init 天空的 bind 來源不見了）：寫入 `EIO`、原因在 `aos_ctl_error`，**不自動再試**、daemon 照跑、沒有 init，`init_state` 寫 `gone (restart-init failed: <原因>)`**【擬】**（自動重起那條「起不來也算死一次」是給 daemon 自己判的；這裡是有人下指令，失敗就回給他，要不要再試由他定）。修好後再寫一次 `restart-init` 就好。
- 寫入等做完才回：回來時 init 已經 `alive`（跟 `start` 一樣等 exec）。
- 實測（`rinit` 組）：活著 `EINVAL InitAlive`；`--restart-limit 1 --on-restart-limit stay` 死兩次成 `gone` 後 `restart-init` 回 done、新的 init `alive`、兩個次數是 0、讀得到 `/aos/status`、天空有 `/aos`；再死一次又被自動重起（時間窗重算了）；`forget main` 之後也能用；bind 來源刪掉時 `EIO`、`gone (restart-init failed …`、daemon 照跑，補回來再寫就好；同名的一般 proc 在表上 `EINVAL ProcExists`；沒有 init 的 daemon `EINVAL NoInit`。

### 結束（`exit_grace`，使用者 11-26 定）

- **只收外面與 init 送的**（使用者 11-26 定，daemon職責「實作時定的」第 35 條）：signalfd 讀到的寄件人要是下面兩種之一才收尾，其他的不理、stderr 記一行（例 `ignored SIGTERM from pid 6 (s) in the daemon's PID namespace: stop signals are taken only from outside the namespace or from init`）：
  - `ssi_pid` 是 0（daemon 的 PID namespace 外面送的：起動那一層轉的、使用者直接 `kill` daemon 的 PID），而且 `ssi_code` 是 `SI_USER`（`kill()`）或 `SI_KERNEL`（終端機的 Ctrl-C、關終端機的 SIGHUP）。天空裡的 proc 用 `rt_sigqueueinfo` 能自己把寄件人填成 0，但那種的 `ssi_code` 一定是負的（`SI_QUEUE`），所以不收（`sigsrc` 組驗了）。
  - `ssi_pid` 是 init 在 daemon 這一層的 PID（或剛死掉、還沒處理完的那隻 init 的 PID），而且 `ssi_code` 是 `SI_USER` 或 `SI_TKILL`（`kill()`／`tgkill()`：寄件人 PID 由核心填）**【擬】**——別的 proc 用 `rt_sigqueueinfo` 填 init 的 PID，`ssi_code` 是負的，不收（`sigsrc` 組驗了）。
  - 不收的訊號完全不影響 daemon（不算進寬限、不重設什麼）。一般訊號同號的還沒讀走時再送會被核心併掉，所以連送很多也只記幾行。
  - 這擋的是「天空裡的 proc 停掉整台 daemon」。uid 0 的 proc 殺 init 與兄弟這一半擋不住，見下面「已知限制：uid 0 的 proc」。
- 收到（收下的）SIGTERM、SIGINT、SIGHUP（三個一樣）：先**只對 init** 送 SIGTERM（不送給它的行程組、不送給其他 proc），最多等 `exit_grace` 秒；init 先結束就馬上不等；時間到或 init 結束了，照舊 `kill(-1, SIGKILL)` 收掉其餘全部。退出碼照舊 0。
- 等的時候：init 結束了**不重起**（`on_init_exit` 是 `restart` 也一樣，`status` 的 `init_last_exit` 照記）；主循環照跑，`ctl` 照用（init 可以在這段用 `kill`、`forget` 收別的 proc；`start` 也還收，最後一樣被 SIGKILL）；用 monotonic 時鐘算期限。
- 等的時候再收到結束訊號：**不管，照樣等到期限【擬】**（在終端機按 Ctrl-C 時 daemon 與起動那一層同一個行程組，daemon 會收到兩次 SIGINT：自己一次、起動那一層轉一次；第二次要是算「馬上收」，寬限就沒用了）。要馬上收就 `kill -9` daemon。
- `exit_grace` 0（預設）：對 init 送 SIGTERM 後馬上全部 SIGKILL，等於以前的做法。**也就是預設不通知 init**：那個 SIGTERM 送出去的下一刻 init 就被 SIGKILL 了，它來不及做什麼（審查小事 8）。要 init 收到通知、好好收，就給 `exit_grace`。
- 沒有 init 可等（設定沒有 init、到重起上限而 `stay`、或 init 剛好不在）：直接全部 SIGKILL，退出碼 0。
- daemon 是因為 init 已經死了才結束的（`on_init_exit exit`、到重起上限而 `exit`）：沒有 init 可等，直接 SIGKILL 其餘的，退出碼見下面「退出碼」。
- stderr 記：`got SIGTERM: sent SIGTERM to init …, waiting up to N s`，結束時 `exiting (got SIGTERM; init … within the exit grace)` 或 `… init was still running after exit_grace N s`。

### 起動那一層死了（`on_parent_death`，使用者 11-26 定）

- `exit`（預設，照以前）：daemon 設 parent-death signal（SIGKILL；現在在等起動那一層的 pipe 之前就設，中間死了也不漏），起動那一層被 `kill -9` 時 daemon 跟著走，PID namespace 的 1 號走了 Linux 收掉整片；cgroup scope 空了由 systemd 收。
- `stay`：不設 parent-death signal。起動那一層被 `kill -9` 時 daemon 與底下的 proc 照跑（daemon 被外面那層的 init 或 subreaper 收養），目錄照樣走 `/proc/<daemon PID>/cwd`，`ctl` 照用。要停就直接對 daemon 的 PID（export 那行裡的數字）送 SIGTERM（照上面「結束」、有寬限），daemon 的退出碼沒人收。
  - **cgroup 的收尾**：平常起動那一層在 daemon 結束後清 cgroup（刪漏的 `p-*`、關 controller、搬回 scope、刪 `daemon/`）。`stay` 而起動那一層已經死了，這段沒人做：daemon 結束前照舊自己刪它開的 `p-*`；剩下的 `daemon/` 與開著的 controller 留著，**scope 裡的行程走光時 systemd 把整個 scope（連同 `daemon/`）收掉、unit 也消失**（`--collect`；`pdeath` 組驗了）。沒有 cgroup（`off`）就沒有這段。
  - scope 在起動那一層死了之後還在（裡面還有 daemon 與 proc），`systemctl --user list-units 'aos-daemon-*'` 看得到，直到 daemon 結束。
  - SIGHUP 照舊是結束訊號：daemon 跟起動那一層同一個行程組（沒有 `setsid`），終端機關掉時一樣會收到。

### 退出碼（`exit_code`，使用者 11-26 定）

| 情形 | `exit_code init`（預設） | `exit_code own` |
|---|---|---|
| 收到 SIGTERM／SIGINT／SIGHUP（有寬限、沒有 init 也一樣） | 0 | 0 |
| init 結束了而 `on_init_exit exit` | init 的退出碼（被訊號殺是 128＋訊號） | **3【擬】**（固定；init 自己的碼只在 `status` 的 `init_last_exit` 與 stderr） |
| 到重起上限而 `on_restart_limit exit` | 1 | 1 |
| 起不來（含 init 設定用了保留的位置、uid 不是 0、壞的 `daemon_path`） | 2 | 2 |

0／1／2 的意思不變；3 只在 `own` 時出現。`exit_code init` 時 init 自己用 0～2 退出，daemon 也是 0～2，分不出是誰——要分就用 `own`。stderr 記 `exiting (init code 4, on_init_exit exit, exit_code own), code 3`。

## Linux 版本：正式要求 6.12 以上（使用者 11-26 定，daemon職責第 40 條）

aos-daemon 正式要求 **Linux 6.12 以上**（Landlock ABI 6）。比較舊的 Linux（例如公司 WSL 的 6.6，Landlock ABI 3）上照樣能跑、功能照常，但用的人要承擔下面這些風險：

| 風險 | 為什麼 | 6.12 以上 |
|---|---|---|
| 天空裡 uid 相同的 proc 能互送訊號 | Landlock ABI 6 以前不管訊號。預設 uid 0 的 proc 殺得掉 init 與其他 uid 0 的 proc（init 在時間窗裡死超過上限次，daemon 照 `on_restart_limit` 結束）；daemon 本身不理天空裡 init 以外送的停止訊號，這條擋住了（見「結束」） | 每隻 proc 的 domain 加上管訊號，送不到 domain 外的行程（程式照 ABI 自動加） |
| abstract unix socket 擋不住 | Landlock ABI 6 以前不管 abstract socket。`"net": "none"`（預設）的 proc 有自己的 network namespace，本來就連不到外面的 abstract socket；`"net": "host"` 的 proc 連得到外面那層所有的 abstract socket（X11、部分 D-Bus 等） | domain 加上管 abstract socket（程式自動加）。聽 `127.0.0.1` 的服務 `net host` 的 proc 照樣連得到，那是 network namespace 的事，跟版本無關 |
| 不能疊 daemon（proc 裡再起 daemon） | 6.6 的 Landlock domain 一定要管一種檔案權限，管了 Linux 就不准 `mount`；見「疊 daemon」 | 可以只管訊號與 abstract socket、不管檔案（沒實測） |

- ABI 小於 6 時 `status` 多一行 `landlock_warning`（緊接在 `landlock_abi` 後面），daemon 起來時 stderr 也記一行 `warning: …`：

  ```
  landlock_warning: Landlock ABI 3 is older than 6 (Linux 6.12), which aos-daemon requires; it runs anyway, at these risks: procs with the same uid in the sky can signal each other (uid-0 procs can kill init), abstract unix sockets are not blocked (for procs with "net": "host"), and a daemon cannot run inside a proc
  ```

  行名叫 `landlock_warning`、ABI 6 以上這行不在**【擬】**。`oldlinux` 組驗了（ABI 3：有這行、位置、提到 6.12 與三種風險、stderr 也有）。
- Landlock ABI 1（Linux 5.13～5.18）沒有 REFER：普通 proc 裡跨夾 rename／link 照舊 `EXDEV`、`locks` 寫明（見「跨夾搬與連（REFER）」）。
- 沒有 Landlock 的 Linux（ABI 0）：init 以外的 proc 一律起不來（daemon職責「實作時定的」第 20 條），警告行照印。
- uid 0 的普通 proc 的 `locks` 檔另有一行 `signals: …`（見「已知限制：uid 0 的 proc」）。
- overlay 的 lower 怎麼交給 Linux 也跟版本有關（11-29，見「合併目錄」C；版本 12-01 照 Linux 原始碼更正【擬】）：6.15 以上直接給 fd、6.7 以上一次給一層 `/proc/self/fd/N`，都沒有 255 字的上限（最多 500 層）；更舊（6.6 主線；公司 WSL 的 6.6.114 有 backport、照 6.7 那種走）還是整串最多 255 字，約 14 層。不印警告。正式要求的 6.12 落在第 2 種（`/proc/self/fd/N`）：54ccfb4ff 以前只在第 1 種回 `EINVAL` 時換，6.12～6.14 的第 1 種回的是 `EBADF`，所以那段時間 6.12 上的 overlay 每次都 `StartFailed`，54ccfb4ff 一起修了（以前記的「6.13 起直接給 fd」不對，見「合併目錄」C）。

## 為什麼不用 bwrap（使用者 11-26 定，daemon職責第 41 條）

以前（daemon當容器第六輪）定過「daemon 起 proc 那一步直接用 bwrap 或 runc／crun，我們只寫上面那層」。改成自己寫，因為下面這些 bwrap 做不到：

- **同一個 user namespace 裡換成 subuid**：daemon 的 user namespace 已經把 subuid 範圍對照進來，proc 直接 `setresuid` 成第 N 個；bwrap 一次自己開一層 user namespace，`--uid` 只是那一層裡的號碼，要換成外面看得到的另一個帳號得再疊一層。
- **進 Landlock**：bwrap 沒有 Landlock 的選項。
- **exec 前停下來量天空表**：daemon 要在 proc 組好天空、還沒 exec 時讀它的 `mountinfo` 做 `ns`／`ns.json`／`ns_check`；bwrap 組好就直接 exec（`--block-fd` 只能停在組天空之前）。
- **跑的時候掛進去**（`ctl mount`）：bwrap 起了之後就不管那個天空。
- **從 daemon 握著的那一層取來源**：daemon 自己住進小世界，外面的檔只經起動前握住的那一層 mount namespace 碰；bwrap 照它自己看到的路徑解。

代價：`/dev`、終端機、seccomp 清單這些事要自己維護。seccomp 清單對照的現成清單記在 `src/seccomp.cpp` 擋單上面的註解（也見下面「seccomp」）。

**跟 Codex、srt 的對照**（11-27，使用者定「照 A」之後做的）：全文在 [vs-codex-srt.md](vs-codex-srt.md)（版本：Codex `fe6dca342`、srt 0.0.83 `0bbebed0a`）。摘要：
- 三邊都擋 io_uring、都丟光 caps、都設 no_new_privs、都跑在外面之外的 user namespace 裡（我們是 daemon 那一份，大家共用）、每隻自己一份 mount namespace，都不開 UTS、cgroup namespace。
- IPC namespace：Codex 每次開，srt 沒開；我們 11-27 起每隻開。PID namespace：兩邊每次開，我們沒有（daemon職責第 46 條）。
- seccomp：我們擋得最多（44 個，兩邊都沒擋的 37 個），他們多靠「沒有 caps」。他們擋、我們原本沒擋的：`AF_VSOCK`（**11-27 加了【擬】**）；srt 的 `AF_UNIX` 與「再開 namespace、mount 那一族」、Codex 的連網那一組沒加（pi 要連 `/llm/sock`、使用者定了要能疊 daemon），列在那份的「給使用者挑」。
- 看得到哪些檔：他們從整台唯讀開始再遮（`.git`、`.bashrc`、憑證這類清單），我們從零組；`.git` 唯讀由天空表多蓋一筆唯讀 bind 做到（`escape` 組驗了）。
- 從他們的測試照意思改寫了 `escape` 組與 `seccomp` 組的十幾條（測試旁註明 `idea from …`，沒有逐字抄）。

**bwrap／runc 有、我們還沒有的**（待辦；bwrap 照本機 0.9.0 的 `--help` 與實際跑 `--dev` 看到的東西，runc 照 OCI runtime spec 與它的預設設定，本機沒裝 runc、沒實跑）：

| 東西 | bwrap／runc 怎麼做 | 我們現在 |
|---|---|---|
| `/dev/pts` 與終端機 | bwrap `--dev` 放 devpts（新的一份）＋`/dev/ptmx`→`pts/ptmx`、`/dev/tty`；runc `terminal: true` 時開一個 pty，經 `--console-socket` 把主端交給呼叫的人 | `dev` 只有 null、zero、full、random、urandom 與 fd、stdin、stdout、stderr；沒有 pts、tty、ptmx，proc 開不了 pty，stdin 一律 `/dev/null` |
| `/dev/shm` | bwrap `--dev` 給一塊 tmpfs；runc 預設 tmpfs `size=65536k` | 沒有（要的話自己放一條 `tmpfs`，`dst` 寫 `/dev/shm`，要排在 `dev` 那條後面） |
| `/dev/fuse` 等其他裝置 | bwrap `--dev-bind`；runc 的 devices 清單＋devices cgroup | 沒有；`bind` 一律 `nodev` |
| `/dev/mqueue` | bwrap `--mqueue`；runc 預設掛 | 沒掛（11-27 起每隻有自己的 IPC namespace，`mq_open` 照用，只是天空裡沒有可以 `ls` 的 `/dev/mqueue`） |
| tmpfs 大小上限 | bwrap `--size`；runc 照 mount 選項 | **這版有了**：`tmpfs` 條目與根的 `size`（見「設定檔」） |
| UTS、cgroup namespace | bwrap `--unshare-uts`／`--unshare-cgroup`、`--hostname`；runc 照 spec 開 | 沒開：共用 daemon 那層的 hostname；`/proc/self/cgroup` 看得到外面的路徑。（IPC namespace 11-27 起每隻都開了，見「IPC namespace」） |
| 每隻自己一個 PID namespace（加一支收屍的 1 號） | bwrap `--unshare-pid`（自帶收屍的，`--as-pid-1` 可不要）；runc 預設開 | 沒有（daemon職責第 46 條：先不做）；proc 看得到彼此的命令列 |
| 起動的人死了跟著死 | bwrap `--die-with-parent` | daemon 有 `on_parent_death`；proc 跟著 daemon 走 |
| 新的 session、擋 TIOCSTI | bwrap `--new-session` | 每隻都 `setsid`，stdin 是 `/dev/null`（沒有終端機可塞字） |
| 不准再開 user namespace | bwrap `--disable-userns` | 刻意准（為了疊 daemon，daemon職責「實作時定的」第 29 條） |
| 把一段資料變成天空裡的檔 | bwrap `--file`、`--bind-data`、`--ro-bind-data` | 沒有（先在外面寫成檔再 `bind`） |
| 遮掉 `/proc` 裡危險的地方 | runc `maskedPaths`（`/proc/kcore`、`/proc/keys`、`/proc/timer_list`、`/sys/firmware` 等）與 `readonlyPaths`（`/proc/sys`、`/proc/sysrq-trigger`、`/proc/irq` 等） | 沒遮；proc 沒有 caps，`/proc/sys` 多半寫不了，但讀得到 |
| `/sys` | runc 預設掛一份唯讀的 sysfs | 沒有（要的話自己 bind） |
| rlimit、oom_score_adj、umask | runc 照 spec 設 | 沒有（跟 daemon 一樣） |
| 在跑著的天空裡再起一支（`runc exec`） | runc `exec` | 沒有（`start` 只起新的天空） |
| 暫停、恢復、改上限 | runc `pause`／`resume`／`update` | 有：`procs/<名>/cgroup/` 的 `cgroup.freeze`、`memory.max` 等直接寫 |
| seccomp 的多架構、比參數、notify | runc 照 spec（libseccomp） | 只有 x86_64、只比號碼（`personality` 例外）、沒有 notify |
| 擋 `/proc/self/exe` 被改寫 | runc 用 memfd 複製自己（CVE-2019-5736 之後） | 用不到：proc 跑的是天空裡的檔，daemon 自己的執行檔不在天空裡 |
| hooks（起動前後跑外面的程式） | runc `hooks` | 沒有（判斷歸 init） |

哪些要做、怎麼做，要使用者定。

## 資訊與工具的目錄

外面是 `/proc/<daemon PID>/cwd/`；init 的天空裡是它設定的 `daemon_path`（預設 `/aos/`，見下面「init」）。其他 proc 碰不到（擋住它們的是各自的 Landlock domain，不是帳號規則，見下面「為什麼普通 proc 進不去 daemon 的目錄」）；沒有 init 時只有外面碰得到。

| 路徑 | 內容 |
|---|---|
| `status` | daemon 的資訊：`pid_ns`（1）、`pid_host`、`started_at`、`config`（daemon 設定檔的絕對路徑，只用參數起是 `-`）、`init`（init 的名字；沒有 init 是 `-`）、`init_state`（`alive`、`dead`、`starting`、`none (no init in the daemon config)`、`gone (restart limit reached: …; on_restart_limit stay)`、`gone (restart-init failed: …)`）、`on_init_exit`、`restart_limit`、`on_restart_limit`（`exit`／`stay`）、`exit_code`（`init`／`own`）、`exit_grace`（`N s`）、`on_parent_death`（`exit`／`stay`）、`init_restarts`、`init_deaths_in_window`、`init_last_exit`、`landlock_abi`、`landlock_warning`（只在 ABI 小於 6 時有，見上面「Linux 版本」）、`cgroup`（外面的路徑或 `off (原因)`）、`subuid`、`init_access`（`mount <daemon_path>`，沒有 init 是 `-`；以前另有 `ptrace /proc/1/cwd`，11-26 收掉）、`procs`、`events`（事件流的狀況：`last_seq N, first_kept N, kept N, bytes N, readers N, waiting N, dropped N`，見下面「事件流 `events`」；11-29 加），加上 ctl 回饋四行 `aos_ctl_cmd`／`state`／`error`／`count` |
| `ctl` | 工具：一次寫一行，見下 |
| `events` | 事件流（0444）：讀的時候沒有新的就等，一行一則（proc 起、送訊號、死、拿掉、init 重起、daemon 結束），見下面「事件流 `events`」（缺口 2 乙【擬】；改了、有測試、審查中） |
| `.aos/decl/` | aoslua 的介面宣告（靜態、唯讀），見下面「介面宣告」：`aos/ctl/file/`（夾：`path`、`busy`、`error`；12-01 拿掉 `kind`【擬】）、`aos/procctl/commands`（12-01 從 `aos/ctl/commands` 搬來【擬】）、`aos/jsonpath`（空檔）、`aos/description`（11-30 入口）。11-27 從舊寫法 `__meta/__interfaces/` 改名；12-01 照 proto9 spec 第一節改名 `decl`，以前的 `aos/exec/path` 拿掉（見「舊名」） |
| `.aos/kernel/` | 有這個夾＝這個目錄是 kernel（proto9 spec 第 13 條）；有沒有入口都擺 |
| `.aos/kernel/exec` | 入口（0555，靜態的 `aos-daemon-entry`）：`.aos/kernel/exec CMD [ARGS…]` 起一隻最上層的 proc，見下面「入口」（11-30 T3【擬】；12-01 從 `.aos/exec` 搬來，spec 第 14 條） |
| `.aos/exec`、`.aos/interfaces` | **舊名，只留這一版**：`.aos/exec` 是跟 `.aos/kernel/exec` 同一份內容的另一個節點，`.aos/interfaces` 是指到 `decl` 的 symlink，見下面「舊名」 |
| `.aos/entry/` | 入口用的：`stdio`（unix socket，入口把 stdin/stdout/stderr 交給 daemon；被刪掉 daemon 一秒內重擺）、`template.json`（`exec_template`，有寫才有）。這個夾准 bind socket（0755），普通檔照樣建不了 |
| `procs/<名>/` | 一隻 proc 的資訊（真的夾：`start` 成功時建，`forget`、init 重起時連同底下整個拿掉；`ls procs/` 列出來的就是表上還在的名字），每個一個檔：`name`、`pid`（`ns: N` 是 daemon 那一層、也就是天空裡 `/proc` 看到的；`host: N` 是起 aos-daemon 的那一層）、`state`（`alive`／`dead`）、`exit`（`-`、`code N`、`signal N SIGNAME`）、`started_at`、`ended_at`（UTC）、`ns`（天空表，一行一個掛載的文字）、`ns.json`（同一張表的 JSON，見下）、`ns_check`（`ok` 或對不上的地方）、`uid`（`ns: N`、`host: N`）、`locks`（上了哪些鎖，一行一種）、`config`（設定檔路徑）、`.aos/decl/aos/proc`（介面宣告，空檔）、`.aos/kernel/exec`（入口：在它的包裡起 CMD；12-01 從 `.aos/exec` 搬來）與 `.aos/decl/aos/description`（11-30 T3【擬】）、舊名 `.aos/exec`、`.aos/interfaces`（只留這一版）；`start -in` 起的多一個 `parent`（PARENT 的名字）；有 cgroup 時還有 `cgroup` → 那隻的 cgroup 夾（行程在它底下的 `self/`，見「cgroup」）（`cpu.max`、`memory.max`、`pids.max`、`cgroup.freeze`、`cgroup.kill` 直接寫就是開關；相對連結 `../../../cgroup/p-…`，外面、init 的 `daemon_path` 底下都通） |

`ns` 是 Plan 9 的意思（這隻 proc 的天空表），跟 Linux 的 `/proc/<PID>/ns/`（namespace 連結的資料夾）不是同一個東西；使用者 11-26 定名。

工具（`ctl`）：

| 指令 | 做什麼 |
|---|---|
| `start CONFIG_PATH` | 照設定檔起一隻。路徑是起 daemon 那一層看到的絕對路徑【擬】 |
| `start -in PARENT CONFIG_PATH` | 在 PARENT（活著的 proc）的包裡起一隻，見下面「在另一隻的包裡起」（使用者 11-29 第 5 題甲）。PARENT 不在 `EINVAL ProcUnknown`、死了 `EINVAL ProcDead`；設定換不過去 `EIO ConfigBad` |
| `start [-in PARENT] -json {…}` | 設定整份放在指令裡（一行、一次寫入、最多 128 KiB），不讀設定檔；其餘跟上面兩行一模一樣。**設定裡的 bind 來源、`locks.seccomp` 名單檔照舊是外面的路徑**。見下面「`start -json`」（使用者 11-29 18:42「都先按照推薦」【擬】；改了、有測試、審查中） |
| `kill NAME SIGNAL` | 送訊號（`TERM`、`SIGTERM`、`15` 都認）給**它整個 cgroup**（它與它生的、還在它 cgroup 夾裡的行程；`SIGKILL` 寫 `cgroup.kill`，其他訊號照 `self/cgroup.procs` 一隻一隻送）；**`KILL`、`TERM` 送給它整個包**（連在它包裡起的，見「在另一隻的包裡起」），其他訊號只送它自己的；**沒有 cgroup 時送給它的行程組**（每隻起動時 `setsid` 過，行程組號就是它的 PID；孩子自己 `setsid` 出去的就收不到）。使用者 11-26 定（daemon職責第 50 條）。那隻本身要還活著（死了 `EINVAL ProcDead`；它留下的孩子用 `forget -k` 收）。沒有「好好停」：要好好收，由 init 先送 TERM、等多久它定、再送 KILL |
| `mount NAME [-w] SRC DST` | 把外面的 SRC 掛進一隻跑著的 proc 的天空 DST（預設唯讀）；DST 不在就建掛載點：在唯讀的根裡經根的私有可寫複製建（那隻的根一直是唯讀的），在別處用那隻的 uid 建，DST 路上不准有 symlink（見「`ctl mount`／`umount` 只進 daemon 開的那份」的第三次審查那段）。init 天空裡 daemon 放的兩個地方（`daemon_path` 與 `dirname(daemon_path)/cgroup`，預設 `/aos`、`/cgroup`）、它們底下、**它們的上層**（例 `daemon_path` `/run/aos` 時的 `/run`；審查小事 5）都不收（`EINVAL`、`PathReserved <那個地方> …`／`PathReserved /run in init's ns is above /run/aos, …`）；照 init 設定的位置算，`/aos` 不是 `daemon_path` 時就不保留。`ns.json` 的新那筆有 `real`（見「天空表的寫法」）；這個指令沒有 `beneath`（見「還沒做的」）。**那隻的主行程自己開了 mount 或 user namespace 時不收**（`EIO`、`MountFailed its main process is in a … namespace that is not the one the daemon made …`；見下面「`ctl mount`／`umount` 只進 daemon 開的那份」） |
| `umount NAME DST` | 從它的天空卸掉 DST；init 的那兩個地方、底下與上層同上不收；主行程自己開了 mount 或 user namespace 時同上不收（`UmountFailed …`）；DST 路上不准有 symlink，卸的要是 daemon 放在 DST 的那個掛載（同上那段）；`start -in` 的 child 從 PARENT 複製來的掛載不卸（`EIO`、`UmountFailed … copied from the parent's ns …`；見「child 從 PARENT 複製來的掛載 `ctl umount` 不卸」【擬】） |
| `forget NAME` | 把死掉的從表上拿掉、`procs/<名>/` 連同底下整個拿掉（還活著就拒）；它的 cgroup 夾裡還有它留下的行程時也拒（`EIO`、`CgroupNotEmpty`，說明裡提示 `forget -k`；先寫 `cgroup.kill` 或用 `forget -k`）。在它包裡起的（都死了的）跟它一起拿掉；還有活著的就拒（`EIO`、`ProcAlive <那隻> (started inside NAME) …`），`-k` 時一起殺掉再拿 |
| `restart-init` | init 不在時照 daemon 設定的 init 起一隻真正的 init，見下面「`restart-init`」（使用者 11-26 定） |
| `forget -k NAME` | 跟 `forget` 一樣，但它的 cgroup 夾裡還有行程時，daemon 先寫 `cgroup.kill`、等到夾空了（最多 **5 秒【擬】**，monotonic）再照 `forget` 拿掉；逾時是 `EIO`、`aos_ctl_error` 寫 `Timeout … still has processes 5 s after writing cgroup.kill`，`cgroup.kill` 寫不進去是 `EIO`、`CgroupKillFailed`。那隻本身還活著照舊拒（`EINVAL`、`ProcAlive`：`forget` 是給死掉的，`-k` 只清它留下的孩子）。沒有 cgroup（`cgroup off`）時跟 `forget` 一樣（沒東西可清，留下的孩子照跑，daemon 結束時一起收）。使用者 11-26 定 |

**寫入等做完才回**（使用者 11-26 定；用 aos-procfs 的「做完才回」ctl，`Ctl::reply_when_done()`）：`start` 等那隻 exec 成功才回（寫入回來時 `procs/<名>/` 已經在、`state` 是 `alive`），`mount`／`umount` 等掛好、卸好，`kill` 等訊號送出（不等它死），`forget` 等從表上拿掉（寫入回來時 `procs/<名>` 已經走不到；`-k` 也等清完）。

- 寫錯的（不認得的字、參數不對、名字不在、`kill` 死掉的、`forget` 活著的、路徑不是絕對路徑、`-json` 的內容有控制字元、一次寫入超過 128 KiB）：寫入當場失敗 `EINVAL`，`aos_ctl_state: rejected`（不變）。
- 收下之後做的時候才失敗的（設定檔讀不到、json 不對、`locks.seccomp` 的名單檔讀不到或寫錯、init 以外的設定寫了 `daemon_access` 或 `daemon_path`、`net` 不對、同名的已經在、exec 失敗、組天空失敗、cgroup 上限寫不進去、掛不上、卸不掉）：寫入失敗 **`EIO`【擬】**（殼裡是 `write error: Input/output error`）。寫入帶不了字，原因照舊在 `status` 的 `aos_ctl_error`（`aos_ctl_state: failed`），daemon 也寫到 stderr。
- 寫入一回來，`status` 的 `aos_ctl_*` 已經是這一道的結果，不用再等。
- 等的時候按 Ctrl-C（或 `kill` 寫的那支）：寫的人當場拿到 `EINTR` 放開，指令照做，結果只在 `aos_ctl_*`。daemon 等的時候結束了：寫的人拿到連線斷掉的錯（`ECONNABORTED`／`ENOTCONN` 之類，沒進測試）。
- 一道還在做時（例 `start` 在組天空），別人寫 `ctl` 照舊當場 `EBUSY`；讀 `status` 不受影響。
- 最久等多久：`start` 的組天空、exec 各有 10 秒逾時；做事的線把事交給主執行緒後，60 秒內主執行緒還沒拿去做（前面排著別的事）就回 `EIO`＋`Timeout the main thread did not take the command within 60 s (cancelled, not done)`，**那件事標成取消，之後輪到它也不做**（審查小事 2：以前會「回報失敗、proc 卻起來了」）；已經拿去做了就等它做完（做的事自己都有上面的逾時）。之外沒有別的逾時。
- `stat` 看到 `ctl` 的大小是 1073741824：aos-procfs「做完才回」的 ctl 都這樣報（讓先開好檔的第二個人當場拿到 `EBUSY`，見 aos-procfs 的 README）。

#### `start -json`（缺口 1 乙；使用者 11-29 18:42「都先按照推薦」【擬】；改了、有測試、審查中）

`start [-in PARENT] -json {整份設定}`：設定不放在檔裡、直接寫在指令裡。舊寫法 `start [-in PARENT] CONFIG_PATH` 照留，行為不變（下面「兩種寫法都跟著變的」那幾條除外）。背景：以前 `start` 一定要一個設定檔的**外面的路徑**，daemon 從起動前那一層的根去讀（`read_host_file`），所以小 init 要先把設定寫到自己天空裡、再拼出外面的路徑（示範的 `host_chan`）。

- **只差設定的字從哪來**：`-json` 不讀檔，`-json` 之後整段原樣拿（照位置切，不照空白切的字）；之後兩種寫法走同一段程式（`daemon.cpp` 的 `start_config`）：解析（`parse_config`）、`locks.seccomp` 名單檔（`load_seccomp_list`）、交給主執行緒起（`start_proc`：同名、網路 proc 的規則、`daemon_access`／`daemon_path` 只給 init、`-in` 的包、可寫掛載裡只能在第一層、可寫來源不能巢狀……）。檔拒的，`-json` 拒得一模一樣（errno、`state`、錯誤字；`jstart` 組對 15 種設定逐字比過）。
- **-json 不等於不用外面的路徑**：只有「設定檔本身的路徑」不用了。設定裡的 bind `src`（與 `beneath`）、overlay 的 `lower`、`locks.seccomp` 的名單檔、頂層 `start` 的 `stdout`／`stderr`，**照舊是起 daemon 那一層看到的外面路徑**（`-in` 時 bind 來源、`stdout`、`stderr` 照舊是 PARENT 天空裡的路徑，見「在另一隻的包裡起」）。小 init 的 `host_chan` 可以拿掉，`host_packs`（pack 組包時寫的外面路徑）還在。
- **甲（路徑照寫的人的天空解，daemon職責第 47 條）是方向題、還沒定**，這次沒做。
- **一行、一次寫入、最多 128 KiB**（131072 位元組，連行尾換行）：`-json` 之後的內容不准有生的控制字元（位元組 0x00～0x1f；0x7f 照 json 的規則是合法的、照收；字串裡的換行要寫成 `\n`，`json.dumps` 寫的一行本來就沒有）——有就當場 `EINVAL`、`ArgumentsBad the -json config has a control character (byte 0x.. at N) …`。換行 ctl 本來就拒（`LinesTooMany`）。所以「`start -json {…}` 換行或 CR 之後再接 `kill init`」帶不進第二道指令：整次寫入拒、什麼都沒起、什麼都沒殺（`jstart` 組驗了 `\n`、`\r`、tab、NUL、字串裡的 0x01、`{…} kill main KILL`（`ConfigBad not json … expected end of input`））。
- **超過 128 KiB**：整次寫入當場 `EINVAL`、`WriteTooBig at least N bytes in one write (at most 131072)`，後半截**不會被當成另一道指令**。這是 aos-procfs 改的（所有 ctl、所有指令都一樣，見 aos-procfs README）：以前核心照 32 頁一次切請求，寫的人的緩衝不對齊頁時連 128 KiB 以內的寫入也會被切成兩次 WRITE，後半截就是一道新指令——改之前量到 `start -json {…}` 後面墊 20 萬個空白再接 `kill main KILL`，`start` 起來了、接著 `kill` 也照做（在 scratch 用拿掉這段的 build 跑 `jstart`、用 HEAD 的 aos-procfs 跑它的 `ctl_wait.py big`，都重現）。現在 FUSE 起動時談 `FUSE_MAX_PAGES`（Linux 4.20 起），max_write 是 128 KiB 加一頁，剛好 131072 位元組不管緩衝在頁裡哪裡都一次到（`jstart` 驗了頁內位置 0、1、2049、4095），再大的第一段就超過上限、整次拒。Linux 沒談成 `FUSE_MAX_PAGES` 的（4.20 以前）沒這層保護【估，沒試】。
- **`status` 不印設定**：ctl 回饋的 `aos_ctl_cmd` 從第一個「看起來是設定」的字起換成長度：`start -json <669 bytes>`、`start -in pa -json <613 bytes>`。「看起來是設定」＝`-json` 開頭、或**哪裡帶** `{`、`[`、`"` 的字（審查 M1，11-29 改：以前只看開頭是不是 `{`、`[`，所以 `start "{…}"`、`start x{…}`、`start -jsn '{…}'` 這種寫錯的行整行照印，env 就在裡面）；拒掉的（多行、太大、寫法不對、`-json` 後面沒空白）也一樣。沒有這種字的照原樣（舊寫法照印 `start /路徑`）。**`start` 這一道更嚴**（第二輪審查 L-d，11-29 改；改了、有測試、審查中）：只照印 `start [-in 名字] -json <N bytes>` 與 `start [-in 名字] /一個路徑`（路徑不帶 `{ [ " ' : =`、控制字元、不超過 256 位元組）；其餘從那裡起一律 `<N bytes>`——打錯的旗標（`start -jsn name:a1 TOKEN=…` → `start <N bytes>`）、兩個字以上（`start /a/b TOKEN=…`）、不是絕對路徑（`start 'name':'a1','TOKEN':'…'`）、帶 `=` 的路徑、兩行的寫入（`start` 換行 `TOKEN …`，ctl 拒 `LinesTooMany`）、`-in` 後面不像名字的。用的是 aos-procfs 新加的 `Ctl::show`。`procs/<名>/config` 寫 `-json (N bytes)`（舊寫法照寫檔的路徑）。查過其他會印東西的地方：`ns`、`ns.json`、`locks`、`ns_check` 不帶 env（bind 的來源照舊在 `ns.json`，那是天空表本來就寫的）；daemon 的 log（stderr）不記指令。
- **錯誤字不照抄設定**（審查 M1、L2，11-29 改；改了、有測試、審查中）。寫錯的行（少了 `start -json `、`-json` 黏著 `{`、引號包著、路徑後面黏著、整份設定放在 `kill`／`forget`／`mount`／`umount` 的名字或訊號的位置、`-in` 後面）以前會把那個字原樣放進 `aos_ctl_error`，整份設定、env 的值都在裡面。現在：
  - 指令裡的字（proc 名字、訊號、路徑）放進錯誤字之前先過 `shown_word`：超過 64 位元組（路徑 256）、或帶 `{`、`[`、`"`、`'`、`:`、`=`、控制字元的，換成 `<N bytes>`（例 `ProcUnknown <663 bytes>`、`PathNotAbsolute <665 bytes> (…)`、`ConfigUnreadable <665 bytes>: No such file or directory`）；像名字、一般路徑的照舊（`ProcUnknown nosuch`、`ConfigUnreadable /nonexistent/plain.json: …`）。用在 `ProcUnknown`／`ProcDead`／`ProcAlive`（含 `ProcUnknown net proc`、`-in` 的 PARENT、`mount`／`umount` 的名字）、`SignalUnknown`、`PathNotAbsolute`、`ConfigUnreadable`、`ConfigTooBig`。`'`、`:`、`=` 是第二輪審查 L-d 加的（`start 'name':'a1','TOKEN':'…'`、`start /a/TOKEN=…` 這種沒有大括號的寫法）；代價是真的帶 `:`、`=` 的路徑在錯誤字裡也只剩長度。
  - **不認得的指令**（`CommandUnknown <字>`）是 aos-procfs 寫的錯誤字，daemon 這邊管不到；**要 aos-procfs 一起改**（`src/ctl.cpp` 同一條規則，見下面「還要 aos-procfs 改的」）。沒改之前，一行 `{"name":…,"env":{…}}`（忘了寫 `start -json `）或 `-json{…}` 整份照印在 `aos_ctl_error`。
  - 設定裡的**值**不照抄：`role`、`root_size`、tmpfs `size` 寫錯只說型別與長度（`not a string of 9 bytes`；數字、true／false 照寫）；ns 條目寫錯只說第幾條（`entry 3 of ns, counting from 0`），不再印整條的 json；env 名字帶 `=` 的（`"TOKEN=值"` 這種寫錯）只印等號前面；數字太大的 `number overflow parsing '<原文>'` 換成 `number overflow (a number too big)`；`daemon_path`、`net.socket`、`locks.seccomp`、路徑類的值超過 256 位元組或帶 `{ [ "` 的換成長度。
  - 設定裡的**鍵**（不認得的鍵、ns 條目的 `type`、`locks` 底下的鍵、`locks.cgroup` 的檔名、重複的鍵）：1～32 個英文字母、數字、`_`、`.` 的照抄（`unknown key bogus`、`duplicate key "name"`），其餘 `<N bytes>`。所以**短的、像名字的鍵照舊會印出來**——把值寫在鍵的位置（`{"s3cr3t": 1}`）還是看得到。
  - **`StartFailed` 帶的路徑**（第二輪審查 L-a、L-b，11-29 改；改了、有測試、審查中）：`exec <argv[0]>`、`open <stdout／stderr>`、`chdir <cwd>`、`bind source <src>`（與 `beneath`、`-in` 時 PARENT 天空裡的來源）、`overlay lower <路徑>` 也過 `shown_word`（上限 256）：以前 `argv[0]` 是 6 KB 的 `{"…` 就整串進 `aos_ctl_error` 與 log，現在 `StartFailed exec <6013 bytes>: No such file or directory`；一般的短路徑照印（`StartFailed exec /nonexistent/prog: No such file or directory`，要靠它查錯）。argv 其他項本來就不印。`locks.cgroup` 的值寫不進去時以前是 `CgroupLimitFailed memory.max=<值>: …`，現在只印檔名與值的長度：`CgroupLimitFailed memory.max (a value of 15 bytes): Invalid argument`。
  - **照舊會印的**：`ns.json` 裡的 bind 來源（天空表本來就寫的）；`ctl mount`／`umount` 的路徑。
  - 測試（`jstart`，先寫，對改之前的程式 22 條失敗）：上面每一種寫錯的行（22 種）都查 `status` 與 log 找不到 env 的值、也找不到數字原文；300 位元組的名字是 `ProcUnknown <300 bytes>`、短名字照印；300 位元組的不認得的鍵是 `<300 bytes>`。其中 2 條（`CommandUnknown`）要 aos-procfs 那條改了才過。
- **還要 aos-procfs 改的**（daemon 這邊做不到）：`src/ctl.cpp` 的 `reject("CommandUnknown " + c.words[0])` 改成同一條規則——超過 64 位元組、或帶 `{ [ "`、控制字元的字換成 `<N bytes>`。改法在 scratch 試過、`jstart` 全過。
- **壞的 json 都乾淨地拒、daemon 照跑**（`EIO`、`ConfigBad …`）：語法錯、不是物件、**同一個物件裡重複的鍵**（`ConfigBad duplicate key "name" (a key may appear only once in an object)`；以前 nlohmann 默默留後面那個）、超過 64 層（`json_depth_ok` 先掃、不進解析器；`[` 7 萬層的 13 萬位元組照樣當場拒）。nlohmann 的解析器本身不遞迴（自己的堆疊），64 層的限制擋的是之後 `dump()` 這類會遞迴的地方。
- **兩種寫法都跟著變的**（因為走同一條）：設定檔、init 的設定檔（`--init`、daemon 設定的 `init`）、`locks.seccomp` 名單檔裡**重複的鍵現在拒**（舊設定裡寫了兩次的鍵以前默默用後面那個，現在起不來；11-29 掃過 repo 裡 git 管的 549 個 `.json`，能用嚴格 json 讀的都沒有重複的鍵；測試與 pack 的設定都是程式從 dict 寫的，不會有）；**daemon 自己的設定檔**（`aos-daemon daemon.json`）11-29 起也走同一套查法（`json_problem`：太深、語法、重複的鍵，審查 L3；錯了照舊退出碼 2，`the daemon config … is not JSON: …` 或 `…: duplicate key "init" …`）；`not json` 的錯誤字少了 `last read` 那段；`start` 寫法錯的 `ArgumentsBad usage: …` 字變長（多列 `-json` 寫法）；一次寫入超過 128 KiB 的 ctl 指令（任何指令）現在整次拒。
- **兩種寫法的大小上限不一樣**：設定檔最多 1 MiB（`ConfigTooBig`），`-json` 整行最多 128 KiB（ctl 一次寫入的上限）。比 128 KiB 大的設定只能用檔。
- **`-json` 只收一行**：排版過、有換行的 json（`json.dumps(c, indent=2)`、`jq .` 的輸出）會被拒（`LinesTooMany`，或帶 tab、CR 的 `ArgumentsBad … control character`）；寫成緊湊的一行（`json.dumps(c)`、`jq -c .`）。設定檔沒有這個限制。
- **一次寫完**（審查 L1）：一道指令要一次 `write()`。shell 的 `printf '%s\n' "start -json $cfg" > ctl` 在一行超過 4096 位元組時，bash 會分幾次 `write()`（4096 一段），每次都被當成一道指令。第一段是沒寫完的 json，當場拒（`EIO`、`ConfigBad not json … missing closing quote`），bash 的 `printf` 拿到錯誤就停（`printf: write error: Input/output error`、退出碼 1），後面的段不會送，什麼都沒起（11-29 量的：2 萬位元組的設定，`aos_ctl_count` 只多 1）。所以「拿到錯誤就停」的寫法是安全的；不停的寫法（忽略錯誤再寫下一段）後面那段會被當成另一道指令。大的設定用一次寫入：python 的 `os.write(fd, line)`（128 KiB 以內一次到），或 `printf '%s\n' "start -json $cfg" | dd of=ctl bs=256k iflag=fullblock conv=notrunc status=none`（`iflag=fullblock`：讀滿一塊或讀到尾才寫，一次寫出；11-29 量過 2 萬位元組照起）。
- **一個開檔寫一次最穩**（第二輪審查 L-e、L-f，11-29 寫；aos-procfs 的行為，細節見 aos-procfs README「做完才回的 ctl」底下「一次 `write()` 不會變成兩道指令」那段）：
  - **不要用 `splice`／`sendfile`／`copy_file_range` 寫 ctl**。這幾種經核心的管子搬，一次最多 64 KiB：比 64 KiB 大的**一定被切開**，前 64 KiB 照樣當一道指令（`-json` 的前段是沒寫完的 json，拒 `ConfigBad not json`），後段拒 `WriteSplit`，`sendfile` 回 65536、**不報錯**（呼叫的人只看得到「寫短了」）；同一個開檔 `splice` 第二次，到的位置是前一次的長度（例 4096），`EINVAL`、`WriteSplit`，而且這個開檔之後的 `write()` 也一律拒到關掉為止（11-29 用這次的 build 量的：`sendfile` 60000、65536 位元組一道照做，65550、100000 位元組前段做、後段拒；兩次 `splice` 再一次 `write` 是 4096、`EINVAL`、`EINVAL`）。用 `write()`（python `os.write`、上面的 `dd`）一次寫完；要再寫就重開。
  - **`writev` 的緩衝別太多**：35 個以上（沒有 `FUSE_MAX_PAGES` 的舊核心 32 個以上）核心會切開，**前段照樣當一道指令跑、而且可能被截短**——例 `start /a/b/conf.json` 切在 `conf` 後面，前段就是 `start /a/b/conf`（那個檔剛好在就照起）；後段拒 `WriteSplit`、`writev` 回短的長度。這修不掉：核心給的請求裡沒有「後面還有」的記號，前段看不出被切過（要核心加旗標）。保證的只是「一次 `write()` 最多一道指令」。一道指令就用一個緩衝寫。
- **誰能叫**不變：只有 init（經它天空裡的 `daemon_path`）與外面讀寫得到 `ctl`；普通 proc 照舊沒有 daemon 的目錄（`jstart` 驗了 init 經 `$AOS_ROOT/ctl` 用 `-json` 起得來）。
- `kill`、`mount` 這些別的指令沒有 `-json`。

#### `ctl mount`／`umount` 只進 daemon 開的那份（審查 F2，11-29）

> **第三次審查的 M1～M3（11-29）：修了，審過（fable 只讀 `d236481f1`：沒有高風險，三個都關掉，沒有新的中、高風險）。** 審查剩下的低風險：記的 mount id 是會重用的那種（`ctl umount` 逾時後可能留舊紀錄；改記 unique id 或每次對 mountinfo 清）；跟著 SRC 帶進來的子掛載記在 proc 可能影響的路徑；helper 用 `fs_as` 建掛載點時還帶著 daemon 的附加群組、不看 proc 的 Landlock（最多多一個空夾）；掛載點查了兩次（第二次照樣不准 symlink、只在 proc 自己的 ns）；設定裡的 tmpfs 底下新建掛載點改用 proc 的 uid，uid N 的 proc 在 0755、屬 0 的 tmpfs 底下會 EACCES（比以前嚴）。**DST 經 symlink 一律拒（使用者 11-29 下午定，原話：「乙」）**：`ctl mount`／`umount` 的目標路徑經過天空裡的 symlink 就拒（`ELOOP`），要寫真的路徑（例：`/lib -> usr/lib` 時寫 `/usr/lib/x`，不是 `/lib/x`）；沒採用的甲是「只跟 daemon 照設定建、唯讀根上的 symlink」。 三個都是 `ctl mount`／`umount` 一開始就有的程式，都要管理者下指令才會觸發。`livemount` 組（16 條，先寫、對改之前的程式跑有 7 條失敗）：
>
> - **M1（中）根被弄成一直可寫**：以前 `ctl mount` 的 DST 不在而根是唯讀時，daemon 暫時拿掉 proc 的根的唯讀、建好掛載點再改回，改回沒檢查。uid 0 的 proc（根那個夾屬於它）一直試 `open("/x", O_CREAT|O_WRONLY)`，開到就握著，改回唯讀會 `EBUSY`，根從此可寫。實測改之前：三個行程一起試，6 次裡 6 次在第 1 個 `ctl mount` 就開到、之後建得了 `/y`。現在：proc 的根從頭到尾不改；daemon 用 `open_tree` 複製一份根那塊掛載（不帶底下的掛載、沒掛在哪裡、只有 daemon 拿著 fd），只把這份改成可寫，經它建夾或空檔（同一塊 tmpfs，建了 proc 那邊就看得到），建完就關掉。複製不出來就 `EIO`，不退回去改 proc 的根。改之後 40 次 `ctl mount` 都 done、根一直唯讀（`/y` 是 `EROFS`）。全程式裡清掉唯讀旗標的只剩這份複製（起動時把根與 `/dev` 設成唯讀那兩處有查回傳）。
> - **M2（中）`ctl umount` 卸到別的掛載**：以前照路徑字串 `umount2(DST, MNT_DETACH|UMOUNT_NOFOLLOW)`，只有最後一段不跟 symlink。proc 在可寫的地方改名、放 symlink，就能讓 `/w/tmp/.git` 走到 `/w/proj/.git` 那層唯讀的 bind，daemon 把它卸掉、proc 就寫得進外面的 `.git`（實測改之前兩種都卸掉了、寫得進去）。現在：從它的根往下開 DST（`openat2` 的 `RESOLVE_IN_ROOT|RESOLVE_NO_SYMLINKS|RESOLVE_NO_MAGICLINKS`），開到的要是一個掛載的根（`statx` 的 `STATX_ATTR_MOUNT_ROOT`），而且是 **daemon 放在 DST 的那一個**：daemon 替每隻記著「掛載 id → 放的位置」（起動時從 exec 前的 mountinfo 量；`ctl mount` 加上新的那個，記在 DST；`ctl umount` 之後拿掉已經不在的），再經那個 fd 卸（`/proc/self/fd/N`）。路上有 symlink：`EIO UmountFailed umount DST (a symlink is on the way; give the real path)`；不是 daemon 放在那裡的：`EIO UmountFailed umount DST: the mount there is not the one the daemon put at DST (did the proc rename or move something on the way?); not unmounted`。**連帶的**：proc 自己把掛載所在的夾改名搬走之後，新位置與舊位置都卸不了（daemon 記的是放的位置）【擬】。
> - **M3（低～中）`ctl mount` 用 daemon 的權限跟著 proc 的 symlink 建掛載點**：現在照 `start -in` 的 N4 規則（見「在另一隻的包裡起」）：DST 路上一段 symlink 都不准經過（`EIO MountFailed mount point DST (a symlink is on the way; give the real path)`）；要建夾或空檔時，在根（daemon 做的那塊）裡用 daemon 的權限（經上面 M1 的複製），在其他掛載上（bind 進來的夾、`tmpfs`）用那隻的 uid（`fs_as`：fsuid／fsgid 換成它的、只留 `CAP_SYS_ADMIN`、`CAP_SYS_CHROOT`）。它自己建不了的地方 daemon 不替它建（`EIO MountFailed mount point DST: Permission denied`）。uid 0 的 proc 照舊建得了使用者自己的夾；uid N 的 proc 在 `/tmp`（1777）與自己寫得了的夾照舊可以，在唯讀的根裡也照舊可以。實測改之前：uid 1 的 proc 放 `/w/l -> own`，`ctl mount … /w/l/new` 在外面使用者 0755 的 `own/` 裡建出 `new`；改之後拒、什麼都沒建。
> - 一般用法不變：`mount`、`merge`、`real`、`nsby`、`slave`、`dpath`、`access`、`stuck`、`livens` 這些用到 `ctl mount`／`umount` 的組都照過。看得到的差別只有上面那幾種情形（DST 路上有 symlink、proc 自己建不了的地方、proc 搬走了的掛載）會被拒。

`mount`／`umount` 是經那隻主行程的 `/proc/<PID>/ns/mnt`（11-29 第二次審查以前還有 `/proc/<PID>/root`）進它的天空做的。**以前**主行程自己 `unshare(CLONE_NEWUSER | CLONE_NEWNS)` 之後（內建 seccomp 不擋），daemon 會跟進**它自己開的那份** mount namespace：那份屬於它自己的 user namespace，它在裡面有 `CAP_SYS_ADMIN`，daemon 掛進去的東西又沒被鎖住（Linux 只在「把一整份 namespace 抄給權限較少的 user namespace」時鎖旗標），所以它用 **`mount_setattr(2)` 清掉唯讀**就寫得進去。**普通 proc（預設的鎖）也中**：Landlock 擋 `mount`、`umount`、`move_mount`、`pivot_root`、`MS_REMOUNT`，**不擋 `mount_setattr`**。實測（`livens` 組，修之前）：普通 proc `MS_REMOUNT|MS_BIND` 是 `EPERM`（Landlock 擋了），`mount_setattr` 清唯讀 `ok`、之後寫檔 `ok`，外面那個本來唯讀給它的夾裡多了檔；`scoped` 的 proc 兩種都 `ok`、都寫得進去。這是 `ctl mount` 一開始就有的洞（不是 `net {"proc"}` 才有的）。

現在：
- 每隻起動時（組好天空、還沒 exec），子行程自己量自己的 mount namespace（dev、inode）回報給 daemon 記著。
- `mount`／`umount` 的幫手先開好那隻的 `ns/mnt`，再查兩件：`ns/mnt` 是記著的那份；主行程還在 daemon 的 user namespace 裡。哪個不對就不進去，`EIO`、`MountFailed`／`UmountFailed its main process is in a mount namespace that is not the one the daemon made for it (it unshared its own); not followed`（或 `… user namespace that is not the daemon's …`）。查第二件是因為只開 user namespace 就能 `chroot`（`CAP_SYS_CHROOT` 在自己的 user namespace 裡就夠），`/proc/<PID>/root` 就不是 daemon 給的根了，daemon 照它建掛載點就會落在別處。user namespace 離開了就回不來，所以先開 fd 再查：查過就表示 fd 是在那之前拿的。
- **根不再從 `/proc/<PID>/root` 拿**（第二次審查 N2，11-29）：幫手 `setns` 進那份 mount namespace 之後，自己的根就是那份的根（Linux 換 namespace 時一起換），再對一次：根的掛載 id 要跟那隻起動時量的一樣（子行程 exec 前跟 mount namespace 一起回報；有 `STATX_MNT_ID_UNIQUE` 就用不會重用的那種 id），不一樣就 `EIO … the root of its ns is not the one the daemon made for it; not followed`。所以就算上一條哪天沒擋到，掛載點也只會照 daemon 組的那個根建。`livens` 組多一條：主行程只開 user namespace、`chroot` 到自己可寫的 bind（外面的夾）之後，`ctl mount`、`ctl umount` 都 `EIO`，外面那個夾裡什麼都沒多（改之前的程式也過：上一條的 user namespace 檢查就擋了）。
- `start -in PARENT` 同一條：PARENT 的主行程自己開了 mount／user namespace 就不起（`StartFailed PARENT: its main process is in …`）。
- 代價：網路 proc（自己開 user＋network namespace 的）不能再 `ctl mount`／`umount`，也不能當 `start -in` 的 PARENT（本來就不准）。主行程沒自己開 namespace 的照舊（`mount` 組照過）。

#### 事件流 `events`（缺口 2 乙；使用者 11-29 18:42「都先按照推薦」【擬】；改了、有測試、審查中）

daemon 目錄裡多一個 `events`：**讀的時候沒有新的就等**，有了吐一行。用的是 aos-procfs 的事件流（`Fs::add_events`，等著的讀怎麼留、訊號、poll 都見 aos-procfs README「事件流 `events`」）。一個 fd 看全部 proc 的起、死、拿掉，不用每隻一直讀 `state`，也不碰 `ctl` 的鎖。

**怎麼用**：init 裡 `cat /aos/events`（`daemon_path` 不是 `/aos` 時照它的位置），外面 `cat /proc/<daemon PID>/cwd/events`。Python 的阻塞 `os.read`、`select`／`poll` 都行。

**誰讀得到**：跟 `status` 一樣——讀得到 daemon 目錄的才讀得到：init（天空裡的 `daemon_path`）與外面。普通 proc 沒有這個目錄（`/aos/events` 是 `ENOENT`，`/proc/1/cwd/events`、`/proc/1/root/aos/events` 被 Landlock 擋，`events` 組驗了）。檔是 0444。內容本來就在 `procs/` 裡看得到，沒有多露東西。小 init 擺法下要讓 agent 知道「你起的那隻結束了」，由小 init 讀、只轉 agent 自己起的那些（示範的事，不是 daemon 的）。

**一行的樣子**：`<序號> <時間> <事件>`，序號由庫加（從 1 起、一則加 1），時間是 UTC（跟 `started_at` 同格式）。例：

```
17 2026-11-29T11:21:21.578Z start w pid 12
18 2026-11-29T11:21:22.003Z kill w signal 9 SIGKILL
19 2026-11-29T11:21:22.010Z exit w pid 12 signal 9 SIGKILL
20 2026-11-29T11:21:22.400Z forget w
```

| 事件 | 什麼時候推 | 看到時保證什麼 |
|---|---|---|
| `daemon started pid <外面的 PID>` | 起來時第一則（序號 1），mount 之前 | 見下面「daemon 重起」：照現在的「從現在讀」，沒有人讀得到這行 |
| `start <名> pid <ns PID>`［` init`］［` in <PARENT>`］ | `start`（含 `-json`、`-in`）、init 起動與重起，exec 成功、`procs/<名>/` 擺好之後 | `procs/<名>/` 已經在、`state` 是 `alive`（除非接著就死了）；同一隻的 `exit` 一定在這行之後（收屍跟起都在主執行緒） |
| `kill <名> signal <N> <SIGNAME>` | `ctl kill` 送出之後（還拿著表的鎖） | 只是「送了」；同一隻的 `exit` 一定在這行之後。在包裡起的跟著 PARENT 死（daemon 自己送的 SIGKILL）不推 `kill`，只有它們各自的 `exit` |
| `exit <名> pid <ns PID> code <N>`／`… signal <N> <SIGNAME>` | 收屍、拿著表的鎖標成死的同時（11-29 晚第 2 輪審查 L-2：以前是放開鎖之後才推） | **讀到這行再讀 `procs/<名>/state`，一定是 `dead`**（讀 `state` 要同一把鎖）、`exit` 跟這行一樣（`events` 組 5 隻各驗一次）。pid 是死掉那一刻的 ns PID（同名重起的分得出來） |
| `forget <名>` | `ctl forget`（`-k` 也是；包裡的每隻各一行，先包裡的、再它）、init 重起前拿掉舊 init 與它包裡的 | `procs/<名>/` 已經不在；**同一隻的 `exit` 一定在這行之前**（`forget` 要在表的鎖底下看到它死了才拿，而標成死的與推 `exit` 是同一段鎖裡做的） |
| `init-restart <名> auto`／`ctl` | init 死了照規則自動重起（`auto`）、`ctl restart-init`（`ctl`），在拿掉舊的之前 | 接著是舊的（與它包裡的）`forget`、新的 `start <名> pid N init` |
| `init-gone <名>` | 到了重起上限而 `on_restart_limit stay`、或 `restart-init` 起不來 | `status` 的 `init_state` 是 `gone (…)` |
| `daemon exiting code <N>` | daemon 正常結束（停止訊號、init 結束、到上限而 `exit`）最開始，接著事件流結束 | 最後一行；等著的讀拿到它之後 EOF（`cat` 退 0）。原因不寫（可能帶路徑），在 daemon 的 log |

不推的：`ctl mount`／`umount`（帶外面的路徑）、被拒或失敗的指令（結果在 `status` 的 `aos_ctl_*`）、daemon 結束時一起收掉的 proc（不再各推 `exit`）。行裡**不放 env、設定內容、設定檔路徑、外面的路徑**（`events` 組查過 env 值、設定檔的夾、`.json` 都不在任何一行）。名字最多 64 個字（設定的規矩），一行最多 1024 byte（`max_line`，daemon 的行都遠短於此）。

**新開的從哪讀**：從「現在」（只看開檔之後的；庫的預設）。要不漏：**先開 `events`、再讀一次 `procs/`、再開始讀**。理由見 aos-procfs README（開檔就倒舊事件，等「某隻結束」的人可能撞到同名上一隻的 `exit`）。

**留多少、幾個人**：庫的預設——留最近 1024 則、合計最多 256 KiB（先碰到哪個算哪個），只在記憶體；同時最多 16 個開著，第 17 個 `EBUSY`；**一個開檔最多一條線在等**，同一個 fd 第二條線也在等時那次讀當場 `EBUSY`（aos-procfs 11-29 晚第 2 輪審查 N-1；以前一個 fd 開 16 條線一起讀，就讓別人的讀都 `EBUSY`）。讀得慢或不讀的人**不會讓 daemon 的記憶體變大**：滿了丟最舊的，那個人下次讀先拿到一行 `lost A..B`（A 到 B 丟了），再從還留著最舊的讀（`events` 組：開著不讀、推 1100 則，拿到 `lost 22..98` 再 1024 行；一直在讀的沒有缺號）。`status` 多一行 `events: last_seq N, first_kept N, kept N, bytes N, readers N, waiting N, dropped N`。

**16 個位子是 init 與外面共用的（11-29 晚第 2 輪審查 L-1，照寫、沒改程式）**：先開先佔，不分誰。外面讀得到 daemon 目錄的（同一個使用者、能進 `/proc/<daemon PID>/cwd`）開滿 16 個，init 再開 `/aos/events` 就 `EBUSY`，反過來也一樣；status 的 `readers` 看得到開了幾個。沒有替 init 留位子：FUSE 的請求帶開檔的人的 pid 與 uid，但 init 與外面常常是同一個 uid（init 是 ns 裡的 0，對到外面就是起 daemon 的人），照 pid 分要先換算 PID namespace，不划算；而且能開滿的外面那個人本來就能 `kill` daemon、寫 `ctl`，擋這件不多擋什麼。要用的人：**開一個、一直開著讀**，別每次開新的不關；需要的話開檔前先看 `status` 的 `readers`。

**等的時候**：等著的讀不佔回答的線（16 個開著、2 個在等時，init 經 `/aos/ctl` 的 `start`、`kill`、`forget` 與讀 `/aos/status` 都照常回，`events` 組驗了）；讀的人收到訊號當場放開（`timeout 0.5 cat events` 0.5 秒結束）。

**daemon 結束、重起**【擬】：
- 正常結束時先推 `daemon exiting code N` 再結束事件流：正在等的讀拿到這行、接著 EOF（`cat` 退 0，`events` 組驗了）；剛好不在讀（例 `cat` 正在寫 stdout）的那些，下一次讀在 daemon 還沒走完前也拿到 EOF，走完之後拿到核心的錯（`ENOTCONN`）。daemon 被 `SIGKILL`（例起動那一層死了的 `on_parent_death exit`）時沒有最後一行，讀的人拿到核心的錯——跟正常結束分得出來。aos-procfs 那邊「卸載給 EOF、不給 `ECONNABORTED`」對 daemon 這邊照收：正常結束本來就該讓 `cat` 退 0。
- 重起的 daemon 序號從 1 來，而且是另一個 PID（外面的路徑 `/proc/<PID>/cwd` 也就不同）、init 也是新的一隻；讀的人一定是重開了檔，所以分得出來。`daemon started pid N` 那行照協調的要求推了，**但「從現在讀」之下沒有人讀得到它**（推的時候還沒掛上；從最舊讀才看得到）——要確認是不是同一個 daemon 看 `status` 的 `started_at`、`pid_host`。要不要改成「從最舊讀」或庫加「開檔先給一行目前的 daemon」是開著的問題。

**沒做的**：缺口 2 的甲（`state` 給 poll）、丙（`ctl wait NAME`）沒做；沒有「從某個序號接著讀」；不分讀的人只看哪幾隻（init 自己挑）。

daemon 不做的：自動重起（init 以外）、判卡住、准不准、kernel 登記表（判斷都歸 init）。

## 設定檔【擬】

```json
{
  "name": "worker",
  "argv": ["/usr/bin/python3", "/toys/toys.py", "sleep"],
  "env": {"PATH": "/usr/bin:/bin"},
  "cwd": "/",
  "ns": [
    {"type": "bind", "src": "/usr", "dst": "/usr"},
    {"type": "bind", "src": "/etc", "dst": "/etc"},
    {"type": "symlink", "target": "usr/bin", "dst": "/bin"},
    {"type": "symlink", "target": "usr/lib", "dst": "/lib"},
    {"type": "symlink", "target": "usr/lib64", "dst": "/lib64"},
    {"type": "dev", "dst": "/dev"},
    {"type": "proc", "dst": "/proc"},
    {"type": "tmpfs", "dst": "/tmp", "size": "64m"},
    {"type": "bind", "src": "/home/me/toys", "dst": "/toys"},
    {"type": "bind", "src": "/home/me/work/out", "dst": "/out", "rw": true, "beneath": "/home/me/work"}
  ],
  "root_size": "1m",
  "uid": 0,
  "locks": {"cgroup": {"memory.max": "64M", "pids.max": "50"}},
  "net": "none",
  "stdout": "/home/me/out/worker.log"
}
```

init 的設定（`init`／`--init`）多收兩個鍵，見下面「init」；其他 proc 的設定寫了任一個，`start` 就失敗（`EIO`、`ConfigBad`）：

- **`daemon_access`**：只收 `"mount"`（不寫也一樣；現在只剩這一種做法）。**`"ptrace"` 11-26 收掉了**（使用者定，daemon職責第 45 條）：init 的設定寫了 `"ptrace"`，daemon 起不來（退出碼 2，跟其他設定錯一樣），stderr 寫 `daemon_access "ptrace" was removed (11-26): init reaches the daemon's directory only where it is mounted in its ns ("daemon_path", default /aos); leave "daemon_access" out`。鍵本身留著、只收 `"mount"`**【擬】**（以前寫 `"mount"` 的設定照用）。
- **`daemon_path`**（使用者 11-26 定）：daemon 的目錄在 init 天空裡的位置，不寫＝`/aos`。要是絕對、乾淨（沒有 `.`、`..`、空段、尾巴的 `/`）、不是 `/`，而且 `dirname(daemon_path)/cgroup` 不能等於它（例 `/cgroup`、`/x/cgroup` 都拒）；錯了 daemon 起不來（退出碼 2）。

- `name`：字母、數字、`_ - .`，1～64 字，不以 `.` 開頭。同名的還在表上（活的或死了沒 forget）就拒。
- `argv[0]`：天空裡的絕對路徑。
- `env`：不給就是 `PATH=/usr/local/bin:/usr/bin:/bin`、`HOME=/`。一律加上 `AOS_NAME=<名>`。`AOS_ROOT` 只給 init（它的 `daemon_path`、預設 `/aos`）；沒有 init 時誰都沒有；其他 proc 讀不到 daemon 的目錄，所以不給，設定裡寫了也拿掉【擬】。
- `ns`：根一定是一塊新的空 tmpfs（組好後改唯讀），每條一個 JSON 物件（**使用者 11-26 定**；不再收字串，字串當設定錯拒），照順序做：`{"type": "bind", "src": SRC, "dst": DST}`（預設唯讀，加 `"rw": true` 才可寫；`rw` 可不寫、只有 bind 收、要是布林；SRC 是外面的路徑；可選 `"beneath"`，見下面）、`{"type": "tmpfs", "dst": DST}`（mode 1777；可選 `"size"`，見下面）、`{"type": "proc", "dst": DST}`、`{"type": "dev", "dst": DST}`（tmpfs 加 null、zero、full、random、urandom 與 fd、stdin、stdout、stderr 四個 symlink，組好後唯讀）、`{"type": "symlink", "target": TARGET, "dst": DST}`、`{"type": "overlay", "lower": [TOP, …, BOTTOM], "dst": DST}`（使用者 11-26 定，見下面「合併目錄」C：起動時疊好、唯讀、起動後不能加層；`lower` 是外面的絕對路徑，**至少兩個【擬】**（Linux 的唯讀 overlay 沒有 upper 時要兩層）、最多 500 個（Linux 的上限，多了 `ConfigBad`）、**第一個在最上面【擬】**（跟 overlayfs 的 `lowerdir` 同序）；不收 `rw`、`src`）。不認得的鍵、缺的鍵、型別不對、不認得的 `type` 都拒（`ConfigBad`，說明哪一條哪裡錯；`start` 是 `EIO`、`--init` 的檔是退出碼 2）。天空裡的 symlink 只在天空裡解（`openat2` 的 `RESOLVE_IN_ROOT`），寫成絕對路徑也不會碰到外面。
- **bind 的 `beneath`**（使用者 11-26 定，daemon職責第 42 條）：`{"type": "bind", "src": "/home/me/work/out", "dst": "/out", "beneath": "/home/me/work"}`＝SRC 要從 `beneath` 這個外面的夾往下開。daemon 先照一般的方式開 `beneath`（它自己路徑上的 symlink 照跟），再用 `openat2` 的 `RESOLVE_BENEATH`（加 `RESOLVE_NO_MAGICLINKS`**【擬】**）開 SRC 剩下的那段：`..` 走出去、symlink 帶出去（絕對路徑的 symlink 一律算出去）、`/proc/<PID>/root` 那種 magic link，都失敗。用途：「只能往下傳自己有的」的判斷歸 init（daemon職責第 42 條），init 給孩子一個路徑時用 `beneath` 寫上「只准在這個夾裡」，proc 自己在可寫的夾裡放一個指到外面的 symlink 也帶不出去（sky-1125 實測交出過整個 home 的那條路）。
  - 規則：`beneath` 要是乾淨的絕對路徑，SRC 要等於它或在它底下（照字串比，兩個都是乾淨的路徑；不是就 `ConfigBad … is not under its "beneath" …`）**【擬】**；只有 bind 收（tmpfs 等寫了是不認得的鍵）；`beneath` `/` 也行（只擋 magic link）。
  - 出界：`start` 寫入 `EIO`、`StartFailed bind source <SRC> beneath <夾> (a .. or a symlink leads out of <夾>): Invalid cross-device link`；magic link 是 `… (a /proc magic link or too many symlinks)`；`beneath` 不在是 `StartFailed bind beneath <夾>: …`。
  - 沒寫 `beneath` 照舊：SRC 照一般的方式開，symlink 照跟。
  - `ns.json` 那筆照寫 `beneath`；`ctl mount` 沒有這個選項（見「還沒做的」）。`beneath` 組驗了（夾裡的檔、夾裡的 symlink、SRC＝beneath、beneath `/` 都行；指到 `/etc` 的絕對 symlink、`../outside`、`in/../../outside` 三種都 `EIO … leads out of`、不留 `procs/` 的夾；不寫 `beneath` 同一個 symlink 照跟、`real` 是 `/etc`；`/proc/self/root` beneath `/proc` 是 magic link；不在的 beneath；五種寫錯 `ConfigBad`）。
- **`tmpfs` 的 `size` 與天空的根的 `root_size`**（使用者 11-26 定，daemon職責第 50 條）：`{"type": "tmpfs", "dst": "/tmp", "size": "64m"}`、設定最上層 `"root_size": "1m"`。值是字串「數字＋可選的 `k`／`m`／`g`」（大小寫都行，例 `"64m"`、`"1G"`、`"4096"`）或正整數（位元組），照原樣交給 tmpfs 的 `size=`**【擬】**；`0`、`"0k"`、負數、小數、`%`、空字串、其他型別都拒（`ConfigBad`；tmpfs 的 `size=0` 是「不限」，跟不寫意思不同，免得看錯）。**不寫＝不給 `size=`**，也就是 Linux 的預設（實體記憶體的一半），daemon 不另外限。根組好後是唯讀的，`root_size` 只管得到跑的時候 `ctl mount` 經根的可寫複製建掛載點那一下；要擋「一隻 proc 寫掉半台機器的記憶體」看的是可寫的 `tmpfs` 條目（或 `memory.max`：tmpfs 的頁算在寫的人的 cgroup 上）。`dev` 那塊 tmpfs 不收 `size`（唯讀、只有幾個檔）。`ns.json` 的根那筆與 `tmpfs` 那筆有寫才多 `"size"`。`tsize` 組驗了（1m 的 tmpfs `statvfs` 是 1 MiB、寫 100 kB 可以、再寫 2 MB `ENOSPC`；`root_size` 2m 的根是 2 MiB；不寫的比 2 MiB 大；位元組數也行；七種壞值、bind 帶 `size`、壞的 `root_size` 都 `ConfigBad`）。
- `uid`：0＝天空裡的 0 號（外面的使用者本人）；N＞0＝subuid 範圍的第 N 個（外面是 subuid 起點＋N−1），gid 同號。
- `locks.cgroup`：起動前寫進那隻 cgroup 夾的檔與值（不收 `cgroup.*`）。沒有 cgroup 時給了就拒。`locks.landlock` 只能是 `true`（不能關）或 `"scoped"`（網路 proc 用、不管檔案系統，要同時寫頂層的 `"role": "net"`，11-29，見下面「向網路 proc 要網路」）：init 以外的 proc 寫不寫都進自己的 Landlock domain；**init 寫了 `true` 才進**（不寫＝不進，照以前；使用者 11-26 定，見下面「init」）。`locks.seccomp`（使用者 11-26 定）：不寫＝內建的擋單、`"off"`＝不上、絕對路徑＝自己的名單檔，見下面「seccomp」。
- `net`（使用者 11-26 定）：`"none"`（**預設**）＝自己一個新的 network namespace，裡面只有 lo、而且已經打開（`127.0.0.1`、`::1` 能用，連不到外面，也連不到外面那層的 `127.0.0.1`）；`"host"`＝跟 daemon 同一個 network namespace，也就是外面的網路（以前的做法）。init 也一樣（預設 `none`）。別的值、不是字串都拒（`ConfigBad`）。**預設改了**：要網路的 proc 現在要寫 `"net": "host"`。見下面「網路」。 11-29 加 `{"proc": "名字"}`（可加 `"socket"`）＝向那隻網路 proc 要一個自己的 network namespace，見下面「向網路 proc 要網路」。
- `stdout`、`stderr`：外面的路徑（附加寫）；不給就是 `/dev/null`（**使用者 11-26 定**；不再跟 daemon 的 stderr，init 也一樣；只給一條，另一條也是 `/dev/null`）。stdin 一律 `/dev/null`。
- 不認得的鍵一律拒。
- **太深的 json 不解**（審查小事 14）：設定檔與 `locks.seccomp` 的名單檔，`[`／`{` 疊超過 64 層（字串裡的不算）就拒（`ConfigBad nested deeper than 64 levels of [ ] or { }`；init 的就退出碼 2）**【擬：64 層】**。起因：設定檔由 daemon（1 號）本身解析，json 函式庫印錯誤訊息用的 `dump()` 是遞迴的，一份疊幾十萬層的檔會把做事的線的堆疊用光、整個 daemon 當掉、底下整片跟著走。`jdepth` 組驗了（疊 20 萬層的設定 `EIO`、daemon 還在；字串裡的括號不算；名單檔疊 100 層、init 設定疊 100 層都拒）。

## 天空表的寫法【擬】

一個掛載一行：`種類 來源 天空裡的位置 ro|rw [locked]`，例：

```
tmpfs - / ro
bind /usr /usr ro
bind /usr/lib/wsl/lib /usr/lib/wsl/lib ro locked
dev - /dev ro
bind /dev/null /dev/null rw
proc - /proc rw
bind /home/me/out /out rw
overlay /home/me/top:/home/me/bottom /tools ro
```

overlay 那行的來源是 `lower` 用 `:` 接起來（只給人看；路徑裡本來有 `:` 時分不清，以 `ns.json` 的陣列為準）**【擬】**。

表是在 proc 組好天空、exec 之前從它的 `mountinfo` 量出來的（跑的時候掛、卸之後重量一次），每行對回設定標上來源，所以跟 mountinfo 一行對一行。`locked`＝設定沒寫、是 bind 來源底下外面那層掛的、被迫一起帶進來的（公司 WSL 的 `/usr` 底下有三個）。量的跟設定對不上（少了、多了、唯讀可寫不同）就寫在 `ns_check`。**`ns_check` 是 `ok` 不等於「設定沒寫的東西都沒進來」**（審查小事 11）：被迫帶進來的子掛載有標 `locked`、不算對不上；init 要判「這隻多看到了什麼」就自己看 `locked` 那幾行（`ns.json` 的 `"locked": true`／`"by": "locked"`）。路徑裡的空白、tab、換行、反斜線照 mountinfo 寫成 `\040` 這種八進位。symlink 不是掛載，不在表上。

同一張表另有 JSON 版 `procs/<名>/ns.json`（使用者 11-26 定：設定檔的 `ns` 每條一個 JSON 物件；資訊有 `ns`（一行一行的文字）與 `ns.json`（同一張表的 JSON）共存）。兩個檔是同一次量的、掛／卸之後一起換，永遠是同一張表；`ns_check` 還是文字。格式：`[` 單獨一行、每個物件一行（除了最後一個，行尾有逗號）、`]` 單獨一行、結尾有換行；鍵跟設定的一條一樣（`type`、`src`、`dst`、`rw`；overlay 是 `lower` 陣列、沒有 `src`），`rw` 一定有，`locked: true` 只有 locked 的才有，文字行上是 `-` 的 `src` 不寫；路徑是一般 JSON 字串（不寫 `\040`，mountinfo 的八進位跳脫會解開）。

**每筆多 `real`**（使用者 11-26 定，daemon職責第 42 條；文字的 `ns` 不加）：daemon 實際開到的真實位置，**是 daemon 握著的那一層（起 daemon 的那一層、daemon 的「外面」）看到的路徑**，不是天空裡的、也不一定是寫 `ctl` 的人看到的。做法：子行程進了那一層後先用 `O_PATH` 開來源（`beneath` 時照上面的規則開），讀 `/proc/self/fd/<那個 fd>` 得到路徑，再從**同一個 fd** 複製掛載（`open_tree` 加 `AT_EMPTY_PATH`），所以 `real` 跟實際掛進去的是同一個東西（中間被換掉的 symlink 騙不了）。

| 種類 | `real` |
|---|---|
| `bind`（含 `dev` 底下的裝置檔、`ctl mount` 掛的） | 字串：symlink 解開後的位置（例 `src` 寫 `/home/me/la`、它是指到 `a` 的 symlink，`real` 是 `/home/me/a`） |
| `locked` | 帶它進來的那條 bind 的 `real` 接上後面那段 |
| `overlay` | 陣列，跟 `lower` 一一對應，每層解開後的位置；疊 overlay 時交給 Linux 的就是量這些時開的那個 fd（見「合併目錄」C） |
| `cgroup`（init 的） | daemon 起動時開的 cgroup 夾（`status` 的 `cgroup`） |
| `tmpfs`、`proc`、`dev`、`aos` | 沒有（不是從哪裡開來的） |

`real` 開不到、讀不到時那筆就不寫 `real`（照理不會）。路徑不在那一層的根底下時是 Linux 給的樣子（例 `(unreachable)`）。`real` 組驗了（init 每條 bind 都有、跟 `src` 一樣；`locked` 的也有；tmpfs、proc、dev、aos 沒有；cgroup 那筆是 `status` 的 `cgroup`；經 symlink 的 bind 與 overlay 的每層解開；`ctl mount` 經 symlink 的新那筆也有；重量表後舊的那幾筆的 `real` 不變）。

**每筆多 `by` 與 `at`**（使用者 11-26 定，daemon職責「實作時定的」第 30 條；文字的 `ns` 不加）：

| `by` | 意思 |
|---|---|
| `start` | 起動時照設定的 `ns` 放的（根的 tmpfs、`dev` 底下的裝置檔也算） |
| `mount` | 跑的時候 `ctl` 的 `mount` 掛的 |
| `daemon` | daemon 自己加的、設定裡沒有：init 的 daemon 目錄（`aos`）與 cgroup 夾（`cgroup`） |
| `locked` | 設定沒寫、bind 來源底下外面那層掛的、被迫一起帶進來的（同時有 `locked: true`） |

- `at`：放上天空的時間，UTC，寫法同 `started_at`（例 `2026-11-26T07:54:56.964Z`）。起動時放的都是「天空組好、exec 前量表」那一刻**【擬】**（同一隻的 `start`、`daemon` 各筆一樣）；`ctl mount` 的是掛好那一刻；`locked` 的跟帶它進來的那條 bind 一樣。之後掛／卸重量表，其他筆的 `by`、`at` 不變（`nsby` 組驗了）。
- 分不出是誰寫的 `ctl`（外面寫的人 PID 看到 0），所以只有 `mount`，不分 init 或外面的使用者（能寫的本來也只有這兩個）。
- 量到、但對不上設定的掛載（文字行種類是 `unknown`、`ns_check` 寫 `unexpected mount`）**沒有 `by`、`at`【擬】**：`by` 只有上面四種值，不另造一種；照理不會出現（proc 自己沒有 caps 動不了天空）。

例：

```
[
{"type": "tmpfs", "dst": "/", "rw": false, "by": "start", "at": "2026-11-26T07:54:56.964Z"},
{"type": "bind", "src": "/usr", "dst": "/usr", "rw": false, "real": "/usr", "by": "start", "at": "2026-11-26T07:54:56.964Z"},
{"type": "bind", "src": "/usr/lib/wsl/lib", "dst": "/usr/lib/wsl/lib", "rw": false, "locked": true, "real": "/usr/lib/wsl/lib", "by": "locked", "at": "2026-11-26T07:54:56.964Z"},
{"type": "proc", "dst": "/proc", "rw": true, "by": "start", "at": "2026-11-26T07:54:56.964Z"},
{"type": "tmpfs", "dst": "/tmp", "rw": true, "size": "64m", "by": "start", "at": "2026-11-26T07:54:56.964Z"},
{"type": "bind", "src": "/home/me/work/out", "beneath": "/home/me/work", "dst": "/out", "rw": true, "real": "/home/me/work/out", "by": "start", "at": "2026-11-26T07:54:56.964Z"},
{"type": "overlay", "lower": ["/home/me/top", "/home/me/bottom"], "dst": "/tools", "rw": false, "real": ["/home/me/top", "/home/me/bottom"], "by": "start", "at": "2026-11-26T07:54:56.964Z"},
{"type": "bind", "src": "/home/me/live", "dst": "/live", "rw": false, "real": "/home/me/live", "by": "mount", "at": "2026-11-26T07:54:57.015Z"}
]
```

鍵的順序：`type`、`src`（或 `lower`）、`beneath`（有寫才有）、`dst`、`rw`、`size`（有寫才有）、`locked`（只有 locked 的）、`real`、`by`、`at`。

init 的 daemon 目錄與 cgroup 夾兩條在 `ns.json` 也一樣有，`by` 是 `daemon`，位置照它的 `daemon_path`（預設 `{"type": "aos", "dst": "/aos", "rw": true, "by": "daemon", …}`、`{"type": "cgroup", "src": "…", "dst": "/cgroup", "rw": true, "by": "daemon", …}`；`daemon_path` `/run/aos` 時是 `/run/aos` 與 `/run/cgroup`）。

## 做法

### 起動（不用 root）

1. 起動那一層用 `clone(CLONE_NEWUSER | CLONE_NEWPID | CLONE_NEWNS)` 生出 daemon；daemon 先停在一根 pipe 上。
2. 起動那一層自己叫 `newuidmap <PID> 0 <uid> 1 1 <subuid 起點> <數量>`、`newgidmap` 同樣（不靠 `unshare` 的參數：util-linux 2.39 只認最後一個 `--map-users`）；沒有 subuid 就直接寫 `uid_map`、`setgroups deny`、`gid_map` 一段。寫好了把 daemon 在外面的 PID 等幾個數字從 pipe 送過去。
3. 起動那一層留著：把 SIGTERM／SIGINT／SIGHUP 轉給 daemon，等它結束、清 cgroup、用它的退出碼結束。`on_parent_death exit`（預設）時 daemon 設了 parent-death signal（SIGKILL），起動那一層被 `kill -9` 時 daemon 跟著走；`stay` 不設（見上面「起動那一層死了」）。
4. daemon 是 1 號：SIGCHLD、SIGTERM、SIGINT、SIGHUP 擋下來由 signalfd 收（1 號沒裝處理的訊號會被丟掉；擋著的訊號外面那層也送得進來）；收到後三個先看寄件人（只收外面與 init 送的），收下的就照上面「結束」做（先給 init `exit_grace` 秒）。結束前自己 `kill(-1, SIGKILL)`、收完屍、刪掉開過的 cgroup 夾；被 `kill -9` 時 Linux 照樣收掉整片（PID namespace 的 1 號走了）。

### 小世界

1. 還在原本那一層（自己 mount namespace 裡的那份）時，先把整片掛載的傳播設成 **slave**（見下面「daemon 握著的那一層跟著外面走」），再握住：根的 O_PATH fd、外面的 procfs、cgroup 夾，再掛上自己 PID namespace 的 procfs、握住它與這個 mount namespace 本身（`/proc/self/ns/mnt`）。這一層就是「daemon 握著的那一層」：之後所有來源都從這裡取，`ns.json` 的 `real` 也是照這一層寫的路徑。
2. 再 `unshare(CLONE_NEWNS)` 開小世界：一塊 64k 的 tmpfs，裡面只有 `aos/`（aos-procfs 的 FUSE 掛載，`fusermount3` 在 user namespace 裡可以用）與 `cgroup/`（交給 daemon 的 cgroup 夾的 bind）；改成唯讀後 `pivot_root` 進去、舊的根整片卸掉、站進 `/aos`。這塊 tmpfs 先**墊在 `/proc` 上**組（這份 mount namespace 裡蓋住 `/proc` 不影響別人，要的 procfs 第 1 步已經握住了；`fusermount3` 要一個路徑，所以得掛在一個一定在的夾上）。以前墊在 `/tmp`，外面沒有 `/tmp`（例：疊 daemon 時天空裡沒放）就起不來（審查小事 7）；`/proc` 本來就一定要在（daemon 要在那裡掛自己的 procfs）**【擬】**。`notmp` 組驗了：在 `unshare -Urm` 裡 `pivot_root` 進一個沒有 `/tmp` 的根再起 daemon，起得來、init 讀得到目錄、`start` 照用、小世界照樣只有 `aos`。
3. 之後 daemon 碰外面只經握住的 fd：讀設定檔用 `openat2(根, 路徑, RESOLVE_IN_ROOT)`；組天空、跑的時候掛時，子行程先 `setns` 回原本那一層再拿來源（`open_tree(OPEN_TREE_CLONE)` 只認呼叫者自己 mount namespace 裡的掛載，原本那一層要一直活著，所以握的是 namespace 而不只是根的 fd）。
4. 沒設 non-dumpable：`/proc/<PID>/root` 從外面看只有 `aos`、`cgroup` 兩個夾（測試驗了），`/proc/<PID>/cwd` 照樣能用。

#### daemon 握著的那一層跟著外面走（使用者 11-26 定，daemon職責第 44 條）

- 以前那一層設成 **private**＝起動那一刻的快照：daemon 起來之後外面新掛的（隨身碟、sshfs、WSL 後來才掛的磁碟），`start` 的 bind 來源看不到，只看到底下的空夾；外面卸掉的，daemon 這份還掛著，那個檔案系統放不掉。
- 現在設成 **slave**：外面（起 daemon 的那一層）之後的掛、卸都會傳進來，daemon 這邊的不往外傳。daemon 在 user namespace 裡，Linux 本來就把外面 shared 的掛載在這份裡降成 slave；以前的 private 是把這條路切斷，現在只是不切斷。
- **複製進天空的那份照舊 private**：起 proc 時每個 bind／overlay 在掛進天空前用 `mount_setattr` 把傳播設成 private（`ctl mount` 也一樣）。不設的話，複製出來的 bind 會跟原來那份一樣是 slave，外面之後掛的東西會在背後出現在天空裡（實測過，見下）。天空只在 `start` 與 `ctl mount`／`umount` 時變。
- 實測（`slave` 組）。一般使用者在真的外面掛不了 tmpfs，所以用 `unshare -Urm --propagation shared` 開一層當 daemon 的「外面」，daemon 在那層裡起：
  - 外面在 `sl/m` 掛一塊新 tmpfs、放一個 `hello`：之後 `start` 的 proc（bind `sl/m`）看得到 `hello`（daemon 握著的那一層收到了）；先起的 init（天空裡 bind 了 `sl`）的 `/sl/m` 照舊是空的（天空沒在背後變）；`ctl mount main sl/m /late` 掛進去的是新的 tmpfs。
  - 外面卸掉：之後 `start` 的 proc 看到空夾（那一層跟著卸了）；init 的 `/late` 照舊有 `hello`（天空裡的那份不跟）。
  - init 的 `mountinfo` 裡沒有 `shared:`、`master:`（都是 private）。
  - 對照：把 daemon 那一層改回 private 跑同一組，「之後的 proc 看得到」「ctl mount 掛到新的」「`/late` 照舊」三條失敗；只拿掉天空那份的 private，「init 的 `/sl/m` 照舊是空的」「`mountinfo` 沒有 `master:`」兩條失敗（init 的 `/sl/m` 冒出 `hello`）。
- 收得到的前提是外面那層的掛載是 shared（systemd 開機的機器 `/` 預設是 shared；公司 WSL 也是）。外面那個地方是 private 的話，Linux 不往任何地方傳，daemon 照樣收不到——那是外面的設定，daemon 不改。
- 外面掛的、在某個 bind 來源底下的新掛載，進到 daemon 那一層時 Linux 會把它鎖住（從權限比較高的那層傳來的），所以之後 bind 那個來源時跟其他「被迫帶進來」的一樣標 `locked`。

### 起一隻 proc

只有主執行緒 fork 與收屍；工具檔的做事的線把要 fork 的事交給主執行緒做、等它回話。子行程：

0. 只有 init：還在小世界時把小世界的 `/aos`（有 cgroup 時加 `/cgroup`）`open_tree(OPEN_TREE_CLONE)` 成還沒掛上的掛載（見下面「init」）。
1. 進原本那一層（daemon 握著的那一層）；讀外面的 procfs 的 `self` 拿到自己在外面的 PID；開 stdin／stdout／stderr。
2. 每個 bind 的來源先 `O_PATH` 開（有 `beneath` 就照它的規則開，見「設定檔」）、讀 `/proc/self/fd/N` 得到真實位置（`real`），再從同一個 fd `open_tree(OPEN_TREE_CLONE | AT_EMPTY_PATH)`；被拒（EINVAL：來源底下有鎖住的子掛載）就連子掛載一起（`AT_RECURSIVE`）。overlay 每層也一樣先 `O_PATH` 開、讀出真實位置，再把同一批 fd 交給 `fsopen`／`fsconfig`／`fsmount` 疊成還沒掛上的掛載（見上面「合併目錄」C），疊好才關。真實位置一條一行（`R<第幾個>` 加跳脫過的路徑）先經 pipe 告訴 daemon。
3. `unshare(CLONE_NEWNS)`、`unshare(CLONE_NEWIPC)`（每隻都開，見下面「IPC namespace」）；`net none` 時再 `unshare(CLONE_NEWNET)`、用 `ioctl(SIOCSIFFLAGS)` 打開 lo（見下面「網路」）。用 `fsopen`／`fsmount` 開一塊新 tmpfs 當根（`root_size` 有寫就帶 `size=`），**直接 `move_mount` 蓋在這份 mount namespace 的 `/` 上面**（不靠外面要有哪個夾當墊腳；以前墊在 `/tmp`，審查小事 7）**【擬】**；照設定一條一條做：bind 用 `mount_setattr` 設 nosuid、nodev、唯讀與**傳播 private**再 `move_mount`；`tmpfs`、`proc`、`dev` 也用 `fsopen`／`fsconfig`（`mode`、`size`）／`fsmount` 開好再 `move_mount` 到掛載點的 fd（不經 `/proc/self/fd/N` 的路徑）；init 再把第 0 步拿的兩個掛到 `daemon_path` 與 `dirname(daemon_path)/cgroup`（可寫，中間缺的夾在根的 tmpfs 裡建）。根改唯讀，`fchdir` 到根、`pivot_root(".", ".")`、舊的根（疊在新根上面）卸掉。
4. 進自己的 cgroup（`p-<名>-<流水號>/self`，上限 daemon 先寫在 `p-<名>-<流水號>`，見「cgroup」）。
5. 告訴 daemon「組好了」，daemon 趁它停著讀 mountinfo 做天空表，再叫它走。
6. 上鎖：清附加群組；securebits（noroot、no_setuid_fixup、keep_caps_locked、no_cap_ambient_raise，全部鎖住）；清空 bounding set；設 uid/gid；caps 清成 0（init 也是）；no_new_privs；進一個自己的 Landlock domain（init 只有設定寫了 `locks.landlock: true` 才進）；chdir、接好 0／1／2；**最後上 seccomp**（`locks.seccomp` 不是 `off` 的話；過濾器 fork 之前就組好）。exec。哪一步失敗，原因經 pipe 回 daemon，`start` 記 `failed`、不留在表上。

Landlock 的 domain 管兩種檔案系統的權限：建 block 裝置（本來就做不到，哪裡都不給）與 REFER（跨夾 rename／link，在自己的 `/` 往下全給，見下面「跨夾搬與連（REFER）」）：要的是「自己一個 domain」帶來的隔開——不能讀 daemon、init 與旁邊 proc 的 `/proc/<PID>/root`、`cwd`、`environ`（domain 裡的行程不能 ptrace、也就不能看 domain 外的行程）。ABI 6 以上再加擋訊號與 abstract unix socket；公司 WSL（6.6，ABI 3）擋不住訊號，測試照實記下（同帳號的 proc 送得出訊號；daemon 自己不理天空裡 init 以外送的停止訊號，見上面「結束」；舊版的風險整理在上面「Linux 版本」）。

#### 跨夾搬與連（REFER，使用者 11-29 照推薦准；改了、有測試、fable 只讀審過（沒有高風險；舊的中風險 M-1 見下））

以前 domain 只管 MAKE_BLOCK、沒有規則。Linux 對每個管檔案系統的 domain 都預設不准 REFER（沒列進 handled 也一樣），所以普通 proc（與 `locks.landlock: true` 的 init）裡**跨夾的 `rename()`／`link()` 一律 `EXDEV`**，同一個夾裡的才行。量到壞掉的（11-29，`~/.aos/scratch/refer-1129/before/`）：pip 從原始碼建、uv、cargo 的 library crate、git push 到本機的庫、`git branch -m` 到子夾、`git mv` 跨夾、`git clone --local`、tar 的跨夾 hardlink、先寫別的夾的暫存檔再 `os.replace`。

現在：ABI 2 以上，REFER 列進 handled，再加**一條規則：在 proc 自己的 `/` 往下只給 REFER**（`open("/", O_PATH)` 在 pivot_root 之後、上鎖時開）。多出來的只有「同一個掛載裡跨夾搬與連」：

- 掛載邊界、唯讀、夾的權限都是 VFS 在 Landlock 之前查：兩個掛載之間（`--rw` bind 與 `/tmp`、同一個主機檔案系統的兩個 bind）照樣 `EXDEV`；唯讀的 bind 裡照樣 `EROFS`；從唯讀的地方搬或連到可寫的夾是兩個掛載，照樣 `EXDEV`。
- 蓋住的路徑叫不到名字：叫到的是蓋在上面那個掛載（從它搬出來是兩個掛載，`EXDEV`；底下的檔 `ENOENT`），掛載點本身搬不動（`EBUSY`）。
- 這個 domain 裡每個地方的權限都一樣（REFER 哪裡都給、MAKE_BLOCK 哪裡都不給），搬過去拿不到新的權限；Landlock 自己「搬了不能多拿權限」的檢查照樣跑：proc 自己再疊一層規則不一樣的 Landlock 時，從權限少的夾搬或連到權限多的夾照樣 `EXDEV`。
- 規則掛在 `/` 這個 inode 上，Landlock 從路徑往上走一定經過它，所以之後 `ctl mount` 加的掛載也算在內；從根外面拿到的 fd（例如別人經 socket 交來的夾）往上走不經過 `/`，在那裡跨夾照舊 `EXDEV`（只是更嚴）。
- 沒變的：網路 proc（`locks.landlock: "scoped"`，只管訊號與 abstract socket、不管檔案系統）本來就能跨夾，照舊；沒有 Landlock 的 init 照舊；`locks.landlock: true` 的 init 跟普通 proc 一樣拿到 REFER。
- **ABI 1（Linux 5.13～5.18）沒有 REFER**（列進 handled 會 `EINVAL`）：照舊只管 MAKE_BLOCK、不加規則，跨夾照舊 `EXDEV`**【擬】**；`locks` 寫 `no refer (needs ABI 2): cross-directory rename and link fail with EXDEV`。不另印警告（這條是「做不到」，不是「擋不住」）。這台是 ABI 7，ABI 1 那條路沒實測。
- `locks` 檔的 landlock 那行：`fs: make_block handled, refer: cross-directory rename and link inside one mount (one rule on /, refer only); …`。
- 規則靠的是「`/` 上面不會再掛東西」：設定的 `dst "/"` 與 `ctl mount … /` 現在都拒。哪天准了，蓋上來的掛載的根不是那個 inode，規則就悄悄對不到——往關的方向壞（跨夾又變回 `EXDEV`），不會變鬆；`spawn.cpp` 那條規則旁邊有註解提醒。
- 測試：`refer` 組、`refer2` 組（審查只手動量過的幾條補成測試，見「測試」）。

**審查（fable 只讀，審 28dd36a78，11-29）：沒有高風險。** 審查手動量過、現在有測試的（`refer2` 組，L-1）：`ctl mount` 後來加的掛載也拿到 REFER（`-w` 的裡面跨夾行；跟 `/w`、`/tmp` 之間 `EXDEV`；`/w` 底下後來掛的唯讀：搬出來 `EXDEV`、掛載點 `EBUSY`）；`start -in` 的 child（在它 rw bind 的 parent 夾裡跨夾行；到 `/tmp`、`/out`、別的抄來的掛載 `EXDEV`；抄來的唯讀遮罩照舊 `EROFS`；`mknod` `EACCES`）；daemon 在根外面開的 stdio fd（`linkat("/proc/self/fd/N", AT_SYMLINK_FOLLOW)` 到 `/out`、`/tmp` 都 `EXDEV`）；`/proc`、`/dev` 連出來 `EXDEV`、`/dev` 裡 `EROFS`；蓋單一個檔的唯讀 bind（link `EXDEV`、rename `EBUSY`）；`locks.landlock: true` 的 init（`/aos` 裡 `EACCES`、`/cgroup` 裡 `EPERM`，一個都沒成）；蓋住的地方放了東西（底下原本的檔照樣叫不到）。

**M-1（中，舊的：改 REFER 之前就一樣，不是這次引進的）多層的遮罩繞得過去。使用者 11-29 照推薦選了下面的 (b)「拒」（原話：「都按推薦，我人還在外面，繼續吧」）：改了、有測試、審查中，見下一節「可寫掛載裡的掛載只能在第一層」；這種設定現在起不來、`ctl mount` 也拒，下面這段留著說明為什麼。** 例：`/w` 是可寫的 bind（主機上的夾 H），`/w/sub/git` 是蓋在上面的唯讀 bind。proc 把 `/w/sub` 改名成 `/w/sub.old`（同一個夾裡改名，本來就准，不用 REFER），唯讀那層跟著夾一起走到 `/w/sub.old/git`；proc 再建 `/w/sub/git/hooks/…`、寫檔，主機上的人之後在 `H/sub/git` 看到的就是 proc 寫的（例：git hook，主機上的人下次 `git commit` 就跑它）。`tmpfs` 遮罩不在可寫掛載的根正下方時也一樣，但只有「完整」這一半：底下原本的檔跟著遮罩走、照樣叫不到，proc 能做的是在原本的路徑放自己的東西。**繞不過去的樣子**：遮罩的掛載點就在可寫掛載的根正下方（例 `/w/git`）——掛載點本身搬不動（`EBUSY`），上面沒有 proc 改得了名字的夾。`refer2` 組以前有兩條照當時的行為寫、標 `KNOWN M-1`（繞得過去＝PASS）；現在改成「這種設定起不來」，另一條驗繞不過去的樣子照起。當時列的兩種修法（11-29 選了 (b)；(a) 的量測在 `~/.aos/scratch/m1-pin-1129/RESULT.md`：每一層都釘才擋得住，代價是釘住的夾跨出跨入變 `EXDEV`）：
  - (a) 起動與 `ctl mount` 時，把可寫掛載的根到遮罩之間的每一層夾 bind 到自己身上（釘住），這樣跨過這幾層的改名都變成兩個掛載之間、`EXDEV`／`EBUSY`；代價是 proc 改不了這幾層夾的名字、天空表多幾行。
  - (b) `start`／`ctl mount` 時遇到遮罩的掛載點不是某個可寫掛載的根的直屬子夾，就拒或警告（`locks`／`ns_check` 寫一行），讓寫設定的人改成繞不過去的樣子。

**審查的低風險（不改，記著）**：
- **L-2**：`locks.landlock: true` 的 init 現在跨夾的 rename、link 會走到 FUSE（`/aos`）與 cgroup 那邊的處理：兩邊都拒（`/aos` 回 `EACCES`、`/cgroup` 回 `EPERM`，`refer2` 組驗了）。aos-procfs 的信箱那種節點會接受 `tmp/` → `new/` 的改名，但 daemon 現在沒有把那種節點放出來。
- **L-4**：一隻 proc 拿到某個主機夾比較大的一段（bind 得比較上層）時，能把另一隻 proc bind 的那個比較小的夾整個搬走（從它自己看，那只是自己可寫掛載裡的一個夾）；拿著小 bind 的那隻還是只看得到原本那個夾往下（掛載跟著夾走），拿不到更多。跟以前同一個夾裡改名能做到的一樣，沒有多拿到什麼。
- **L-5**：hardlink 要兩個名字在同一個掛載裡。主機 `fs.protected_hardlinks=0` 時，subuid 的 proc 能在共用的可寫 bind 裡替別人的檔建 hardlink（把它釘住、讓刪不掉）；同一個夾裡建 link 本來就能做到，不是這次多出來的。

**疊的層數**（審查小事 12）：Linux 的 Landlock 一個行程最多疊 **16 層** domain，比 user namespace 的 32 層先到。每疊一層 daemon，裡面的 proc 就多一層 domain（外面那份給的加上裡面那份給的），所以「proc 裡再起 daemon」最多疊到十幾層就會在建 domain 時失敗（`start` 回 `EIO`、`landlock restrict`）；疊 daemon 現在本來就起不來（見「疊 daemon」），這條是將來的上限。

#### 可寫掛載裡的掛載只能在第一層（M-1，使用者 11-29 照推薦選 (b)；改了、有測試、審查中）

**規則【擬】**：一個掛載落在**可寫掛載**裡時，它的掛載點要在那個可寫掛載的**第一層**（掛載點的上一層夾就是可寫掛載的根；例 `/w` 可寫，`/w/git` 行、`/w/sub/git` 不行）。不合的：

- **起動**（`start`、init、`start -in` 的 child 自己的條目）：起不來，`EIO`，`ConfigBad mount at /w/sub/git is 2 levels below /w, the root of the writable mount it is in: …`，訊息裡寫怎麼改（見下）。init 的設定不合時 daemon 照「init 起不來」那條走。
- **`ctl mount`**：`EIO MountFailed mount at … is N levels below …`，同樣的訊息。
- **反過來的順序**：`ctl mount -w` 的 DST 底下已經有掛載（例 `/q/a/b` 有 tmpfs，再 `ctl mount -w … /q/a` 或 `/q`）：拒，`MountFailed mount at /q/a would hide the mount at /q/a/b under it …`。可寫的掛到遮罩的上面，遮罩就被整個蓋掉（proc 看到的是新掛上的那份），也就沒有「遮罩在可寫掛載裡」這回事，只會更糟，所以一起拒。疊在同一個位置上（DST 本身已經是掛載、底下沒有別的掛載）照准。
- **查的時機**：每個掛載**掛之前**查（還沒建掛載點，所以拒的時候外面的夾裡不會多出空夾）。查的是 daemon 實際會走到的位置：設定裡的 symlink、bind 來源（外面的夾）裡的 symlink 都照 daemon 掛的時候一樣跟過去，再看落在哪個掛載上、在那個掛載的第幾層（例：設定有 `/lw -> w`，`tmpfs` 寫 `/lw/a/s`，實際在 `/w/a/s`，拒，訊息寫 `mount at /w/a/s (given as /lw/a/s)`）。`start -in` 與 `ctl mount` 本來就一段 symlink 都不准經過，經過的照舊是 `a symlink is on the way` 那句（先報這句）。
- **掛上之後再查一次**（11-29 第 2 輪審查 L3；改了、沒有測試、審查中）：掛之前照路徑查，查完到真的掛上之間有一小段時間。這段時間裡，跑著的那隻（`ctl mount` 時）或 `start -in` 的 PARENT（child 抄的是同一批夾）可以改名：例它自己的 tmpfs 裡 `/t/p/w` 是一條可寫 bind，查 `/t/q/w/a/b` 時 `/t/q` 還只是 tmpfs 裡的夾（自己的 tmpfs，多深都准），查完它把 `/t/p` 改名成 `/t/q`，新掛載就落在那條可寫 bind 的第二層；或把要掛的那個夾在可寫掛載裡搬到第二層以下。所以每個掛載（`attach`、`mount_fs`）`move_mount` 之後照**掛載點底下那個夾本身**（建掛載點時開的 fd，不是路徑）再查：它所在的掛載可寫（同一個定義）、它又不是那個掛載的根時，它的上一層要正好是那個掛載的根（經現在的路徑開上一層、要是那個掛載的根，從那裡往下那個名字走到的要是新掛載）；「可寫來源不能巢狀」靠「同一個夾看兩次」准的，掛上之後掛載點底下要正好是來源那個夾。不對就**把剛掛的卸掉再拒**（`mount at … something on the way was renamed while it was being mounted … taken back, try again`；起動時整片天空跟著那個行程沒了）。為什麼掛上之後查一次就夠：掛上之後那個夾在**這份** mount namespace 裡是掛載點、改不了名（`EBUSY`），它的上一層是不是可寫掛載的根就再也變不了（第一層的永遠在第一層，兩層以上的上一層不可能變成根），所以這次查完不會再被 proc 改名推翻。**`start -in` 的 PARENT 例外**（11-29 第 3 輪審查 L-2 更正：以前這裡寫 PARENT 也碰到 `EBUSY`，錯）：核心的 `EBUSY` 只看改名那隻自己那份 namespace，PARENT 在它那份裡照樣改得了 child 掛載點底下那個夾（或上面幾層）的名字、也能拿一個空夾改名蓋過去（後者把 child 的那個掛載整個卸掉）。這是 PARENT 本來就寫得到的地方，照下一節「PARENT／child」那幾條接受，沒改程式。
- **掛上之後也對落點**（11-29 第 3 輪審查 L-1；改了、有測試、審查中）：同樣那段時間裡，那隻（`ctl mount` 時）或 PARENT 把 DST 那個夾改名成別的名字、再建一個空的同名夾（例 `/w/x` → `/w/y`、`mkdir /w/x`），新掛載會落在被搬走的那個夾上（`/w/y`，還是第一層，第一層規則照守）。舊版照樣回 `done`、`ns.json` 記在 `/w/x`，之後 `ctl umount /w/x` 卸不掉（它只卸 daemon 放在 DST 的那個），init 以為 `/w/x` 有東西其實沒有。現在 `move_mount` 之後經新掛載的 fd 讀它的真路徑，要正好是要的地方：`ctl mount` 與 `start -in` 的 child 條目（路上不准有 symlink，DST 是乾淨的絕對路徑）就是 DST 本身——不用掛之前算的落點，因為算的時候讀到的那個夾也可能剛好被改了名；一般起動（天空裡還沒有別人）用掛之前算的落點（設定裡的 symlink 照跟）。不是就卸掉剛掛的再拒（`mount at /w/x: something on the way was renamed while it was being mounted, and it landed at /w/y instead of /w/x; taken back, try again`）。讀真路徑之前先等做到一半的改名做完：核心的 rename 先查「是不是掛載點」再搬，中間只鎖著上一層夾（搬夾時不鎖夾本身），`move_mount` 剛好插在中間時，掛上了、夾照樣被搬走（測試量到過：對的時候是 `/w/x`、之後在 `/w/y`，約一千多次一次）。所以先在新掛載現在的上一層查一個不存在、每次不同的名字（要拿那一層的鎖；拿到時做到一半的改名已經做完，之後的改名都看得到掛載點、`EBUSY`），再讀一次真路徑來對。這招靠核心的鎖：快取裡沒有的名字要走慢的查找，那會拿上一層夾的 `i_rwsem`（共享），rename 在 `lock_rename` 裡拿同一把（獨佔），從查掛載點到搬完都拿著。上一層開不了、或查的結果不是「沒有這個名字」（`ENOENT`，例如 `EACCES`、`EINTR`，可能根本沒拿到那把鎖）時，就不知道改名做完了沒有：舊版不管結果照樣往下對，現在當成「不知道落在哪」，卸掉再拒（`cannot tell where it landed (...); taken back`；11-29 第 4 輪審查 N-1，加固；改了、整組測試照過、審查中，那種失敗測試排不出來）。掛上之後 proc 在 daemon 自己開的 tmpfs 裡把掛載點上面幾層改名（那裡准）的，紀錄一樣對不上、`ctl umount` 照舊路徑卸不掉——那是 proc 自己事後搬的，照第三次審查 M2 的規矩（只卸 daemon 放在 DST 的）不卸，沒改。`landed` 組驗（有時間差、抓不準：那隻一直換名字，`ctl mount` 試最多 300 次或 20 秒，要一次「`done` 卻落在別處」都沒有、`done` 的都卸得掉；舊版一輪約 50 次落在 `/w/y`；只對路徑、沒等改名做完的那版 4 輪裡 1 輪有 1 次；現在的連跑 20 輪（6000 次）0 次——只是量的，沒證明）。`ctl mount -w` 的「會不會蓋住底下已有的掛載」沒有掛後再查：要在查完之後把一個掛載搬進 DST 底下，只能在 proc 自己的 tmpfs 裡搬（可寫 bind 裡的第一層掛載點改不了名、跨掛載改名是 `EXDEV`），被蓋掉的就只是它自己 tmpfs 裡、本來就搬得動的掛載，它沒多拿到什麼。沒有測試：要在查與掛之間那一下子改名，測試排不出來。
- 深度從「最近的那個可寫掛載」算：中間已經有別的掛載（例 `/w/sub` 本身是一個 bind）就從它算。落在唯讀的地方（唯讀 bind、overlay、天空的根、`/dev`）與 daemon 自己替這隻開的 `tmpfs` 不管多深都不查——唯讀的夾改不了名字；自己的 tmpfs 改了名誰也看不到（見下）。
- **起動時不查反方向**（審查 6b0b00618 第 3 條，程式裡有註解）：起動時每個掛載都照「不是 `-w`」查，設定裡後列的可寫 bind 疊在先掛的遮罩上面（或上層）照准。這不是洞：後掛的那個把遮罩**整個蓋住**（遮罩沒被搬走、原路徑也沒空出來給 proc 寫），proc 看到的就是設定最後寫的那份外面的夾，等於設定自己不要那個遮罩，proc 沒多拿到什麼。`ctl mount -w` 不一樣：起動時立的遮罩是 daemon 答應過的，事後被蓋掉就沒了，所以拒。
- **bind 來源帶進來的子掛載也查**（審查 6b0b00618 第 2 條，11-29 加；改了、有測試、審查中）：可寫 bind 掛上之後，看它連同底下帶進來的每個可寫掛載，裡面的掛載要在第一層，不然拒（起動 `ConfigBad`、`ctl mount -w` 先卸掉剛掛的再 `MountFailed`；訊息 `writable bind at /w brings along the mount at /w/a/b from under its source, 2 levels below /w …`）。會帶進來的只有兩種：daemon 不帶底下的複製被核心拒（`EINVAL`：來源底下有鎖住的掛載，例 daemon 跑在別人開的 user namespace 裡）時改連底下的一起複製；`start -in` 的 PARENT 來源一定連底下的一起複製（PARENT 起動時查過，正常不會有兩層的）。理由跟上面一樣，而且量過**比上面更糟**：掛載跟著夾（dentry）走，proc 在自己的 mount namespace 裡改中間那層夾的名字，**外面（主機）那份的同一個掛載也跟著搬**，主機上的人在原本的路徑看到的是 proc 寫的（`unshare -Urm` 量：A 在 `x/a/m` 掛 tmpfs，B 在另一份 namespace 把 `x/a` 改名成 `x/b`，A 那邊的掛載跟到 `x/b/m`、`x/a/m` 是 B 寫的）。第一層的照准：掛載點本身在 proc 那份裡是掛載點，改不了名（`EBUSY`）。整個家目錄 rw 綁進來、裡面有 `~/.gvfs` 這類**第一層**的掛載照樣起得來；有更深的（例 `~/mnt/usb`、podman 的 `~/.local/share/containers/…`）、而且 daemon 在會走到 `EINVAL` 的環境，就起不來，要改綁那幾層夾或不綁整個家。`submnt` 組驗。只查**可寫**的 bind 就夠（11-29 第 2 輪審查 L2 問的，查過）：唯讀的 bind 掛上之前用 `AT_RECURSIVE` 設 `MOUNT_ATTR_RDONLY`，帶進來的子掛載（主機那邊可寫的也一樣）全部跟著變唯讀，裡面改不了名，也就沒有「可寫掛載裡兩層」這回事；`submnt` 多一條驗唯讀綁 H 時帶進來的 `/w/a/b` 是 `ro`（這條對改之前的程式本來就過，是防退步用的）。

**什麼算「可寫掛載」【擬】**：proc 改得了裡面夾的名字、而且改名會被外面看到的掛載＝`rw` 的 bind（設定的、`ctl mount -w` 的、`start -in` 從 PARENT 抄來的 rw bind、bind 來源底下被帶進來的可寫子掛載；來源在主機上的 tmpfs 裡也算，例主機的 `/tmp`、`/dev/shm` 底下的夾）。不算的：唯讀的、`proc`、sysfs、cgroup（夾不能照一般的方式改名，裡面也不准放設定的條目）；天空的根與 `/dev` 那塊（組天空時還可寫、組好就改唯讀）；**daemon 自己替這隻開的 `tmpfs`**（設定的 `tmpfs` 條目、`start -in` 蓋在 PARENT 那塊上的新 tmpfs；11-29 審查 6b0b00618 第 1 條之後改，以前算）。

**為什麼自己開的 tmpfs 不算**（改了、有測試、審查中）：它沒有外面的夾在底下，每次起都是一塊新的，proc 在裡面改名、寫，主機與別隻都看不到，跟天空的根、`/dev` 那塊一樣。遮罩底下就算有外面的 bind（例 tmpfs `/t` 裡 `/t/a/b/x` 綁了主機的夾，再在 `/t/a/b` 蓋遮罩），改 `/t/a` 的名字時兩個掛在同一串夾上、一起搬，底下的 bind 照樣被遮住、露不出來；原路徑空出來，proc 放進去的東西只有它自己（與它的 child）看得到——proc 本來就能在自己的 tmpfs 放任何東西。`start -in` 那邊想過的：child 的天空裡，PARENT 的可寫 tmpfs 抄過來後上面一律蓋一塊新的（`scrub_copied`），child 自己的條目落在新的那塊上（不是 PARENT 那塊）；PARENT 的 tmpfs 本來就不能當 bind 來源給 child（`bind src /tmp is on pa's tmpfs …`），child 綁 PARENT 的 rw bind 時，裡面帶到的 PARENT 的 tmpfs 也照樣蓋一塊新的。所以 child 碰不到 PARENT 那塊 tmpfs 的夾，改不了它的名字。怎麼認：daemon 起這隻時記下自己開的每塊 tmpfs 的裝置號（核心每塊新 tmpfs 給一個新的），`ctl mount` 時從起動時的紀錄拿；同一個裝置號的才不算，所以主機 tmpfs 綁進來的照算。**`ctl umount` 之後重整這份紀錄**（11-29 第 2 輪審查 L1；改了、有測試、審查中）：`ctl umount` 卸得掉設定裡的 tmpfs（它是 daemon 放在 DST 的那個），卸掉後那塊檔案系統沒了、裝置號放回去，之後主機上新開的 tmpfs 很可能拿到同一個號碼（核心給最小的空號）；紀錄沒改的話，那塊主機 tmpfs 再 `ctl mount -w` 綁進來，會被當成 daemon 自己的、裡面多深都准。現在卸完在那隻的 namespace 裡對一次 mountinfo，只留還有掛載用著的號碼（還有掛載用著，那塊檔案系統就還在、號碼不會給別人）；卸的時候逾時（不知道卸了沒有）就一個都不留（只會更嚴）。沒改成「掛載 id＋裝置號」：mountinfo 的掛載 id 也會重用。**蓋在 PARENT tmpfs 上的那塊不准 `ctl umount`**（11-29 第 3 輪審查 L-3；改了、有測試、審查中）：`start -in` 時 daemon 蓋在 PARENT 的可寫 tmpfs 上的新 tmpfs（例 child 的 `/tmp`、PARENT 設定裡的 tmpfs `/s`）也是「daemon 放在那裡的」，舊版 `ctl umount <child> /s` 照卸，卸了底下 PARENT 那塊就露給 child（child 讀得到、寫得進、改得了名——跟上面「PARENT 的可寫 tmpfs 一律蓋一塊新的」那句相反）。現在 daemon 起 child 時記下這幾塊的掛載 id（起動回報帶出來，存在那隻的紀錄裡）。**更正（11-29 第 4 輪審查 L-A；改了、有測試、審查中）**：舊的說法「這幾塊一直掛著，id 不會給別人」不對——卸掉上層（例 `ctl umount <child> /a`，`/a` 底下有 PARENT 的 tmpfs `/a/t` 與 daemon 蓋上去的那塊）時這塊跟著走，它的掛載 id 放出來，之後 `ctl mount` 新掛的會拿到（量過：6 次裡 2 次），舊版沒清那份紀錄，新掛的就被當成「蓋在 PARENT tmpfs 上的」、`ctl umount` 卸不掉。現在 `ctl umount` 成功後跟其他掛載紀錄一樣，照 mountinfo 把已經不在的拿掉；`ctl mount` 時這次新出現的 id（掛之前沒有、掛之後有，加上新掛載自己的）與已經不在的 id 的舊紀錄也都丟掉（防 PARENT 那邊改名把 child 的掛載卸掉、id 放出來那種，那時沒有 `ctl umount`）。沒改用 `STATX_MNT_ID_UNIQUE`（6.8 起有、不會重複）：其他紀錄與 mountinfo 都是舊的 id，兩種混著比反而容易錯。起動回報那一行（B 行）後面帶的改照欄位切（第 4 輪審查 N-2；改了、整組測試照過、審查中）：前 6 欄固定，之後每欄第一個字是種類（`S` 蓋在 PARENT tmpfs 上的掛載 id、`P` daemon 開的 tmpfs 的 dev），不再在整行裡找 ` S`、` P`；寫的格式沒變，`ctl umount` 碰到就拒：`EIO UmountFailed umount /s: the tmpfs there is the fresh one the daemon put over the parent's tmpfs when it started this proc in the parent's pack; unmounting it would show the parent's tmpfs to the proc, so it stays`。child 設定裡自己的 tmpfs 照樣卸得掉；卸掉整個上層（例 PARENT 抄來的 `/w`，裡面帶著蓋過的 tmpfs）是連上面那塊一起走，露不出東西，不擋。`landed` 組驗（舊版兩個都卸得掉）。`submnt` 驗：卸掉設定的 `/s` 後，daemon 那份 namespace 裡一塊一塊疊新 tmpfs 直到拿到同一個號碼，`-w` 綁到 `/m`，在 `/m/a/b` 掛東西要拒（改之前的程式照准），自己的 `/tmp` 裡兩層照舊准。

**什麼算「遮罩」（會被查的那一方）——原則：proc 改它上面某一層夾的名字時會出事的，都算【擬】**：

| 掛載的種類 | 算不算 | 為什麼 |
|---|---|---|
| 唯讀 bind（蓋整個夾） | 算 | 改上一層的名字，唯讀那層跟著走，原本的路徑空出來、proc 可以寫，外面的人在那個路徑看到 proc 寫的（M-1 的例子：`.git/hooks`） |
| 蓋單一個檔的 bind | 算 | 同上：上一層夾一改名，檔跟著走，原本的檔名 proc 可以重建 |
| `tmpfs`（遮住） | 算 | 底下原本的檔跟著遮罩走、照樣叫不到，但原本的路徑 proc 可以放自己的東西，外面看得到（例 `.ssh/authorized_keys`） |
| overlay | 算 | 唯讀，跟唯讀 bind 一樣 |
| `proc`、`dev` | 算 | 照原則一樣會被搬走、原本的路徑空出來；照設定放在可寫掛載裡兩層以上的本來就少，一起查比另外列例外單純 |
| `rw` bind（另一個夾、或同一個夾的一段） | 算 | 設定的意思是「那個路徑換成這個夾」；被搬走後 proc 可以在原本的路徑寫外面的夾（那條路徑設定沒給它）。同一個外面的夾的一段（「釘住」那種）放在第一層就是建議的改法 |
| init 的 daemon 目錄與 cgroup 夾（`daemon_path`） | 算 | 一樣是 daemon 放的掛載；放在可寫掛載裡兩層以上一樣拒 |
| `start -in` 從 PARENT 抄來的整棵樹（PARENT 的遮罩、子掛載） | 不另外查 | 它們在 PARENT 起的時候查過；抄來的子樹只會比原本淺（掛在可寫掛載第一層的，抄過來還是第一層）。child **自己的**條目照查（落在抄來的 rw bind 裡也算） |
| bind 來源底下被帶進來的子掛載（`locked`） | 算（11-29 審查 6b0b00618 第 2 條之後；以前不查） | 以前寫「外面的人看到的照舊是那個掛載」是錯的：量過，proc 改中間那層夾的名字，外面那份的同一個掛載也跟著搬（見上面「bind 來源帶進來的子掛載也查」）。只拒兩層以上的，第一層的照准，所以「可寫 bind 整個家目錄、第一層有 `~/.gvfs`」照樣起得來 |
| symlink 條目 | 不查 | 不是掛載 |
| `ctl mount` 唯讀的、掛在已有掛載的上面（DST 底下有掛載） | 不拒【擬】 | 只有 `-w` 拒；唯讀的蓋在遮罩上面同樣讓遮罩看不到（露出新掛的那份的內容），但那份是管理者明講要給的，先照舊。要不要一起拒是待審的問題 |

**怎麼改設定**（錯誤訊息也這樣寫）：

- **把可寫掛載往下指**：讓遮罩上面每一層夾都是自己的掛載。例 `/w` 可寫、要遮 `/w/sub/git` → 多一條 `{"type": "bind", "src": "H/sub", "dst": "/w/sub", "rw": true}`（放在遮罩前面；**來源要是那裡原本的那個夾、掛在它原本的位置**，不然被下一節「可寫來源不能巢狀」拒），遮罩就在 `/w/sub` 的第一層；三層（`/w/a/b/s`）就要 `/w/a`、`/w/a/b` 兩條。代價跟量過的「釘住」一樣（`RESULT.md` 第 b 節）：這幾個夾自己不能改名、不能刪（`EBUSY`），從外面搬進搬出、建 hardlink 變成兩個掛載之間（`rename`／`link` `EXDEV`，`mv` 悄悄改成複製；`git clone --local` 跨過去會失敗）。`cover` 組驗了照這樣改的設定起得來、改名 `EBUSY`、寫遮罩 `EROFS`。
- **整個第一層的夾一起遮**：例不要 `/w/sub/git`，改遮 `/w/sub`（proc 就看不到 `sub` 裡的其他東西）。
- 或把可寫的範圍縮小（例 `/w` 不給整個 H，只給 H 裡真的要寫的夾）。

**跟「可寫來源不能巢狀」的關係**（那一件見下一節【擬，main 加；可以單獨撤】）：這一節管的是**天空裡的位置**（掛載點離可寫掛載的根幾層）；那一件管的是**外面的來源**（兩條可寫的 bind 的來源一個在另一個底下）。量過的 A5（`RESULT.md` 第 a 節）：`/up` 是 H 的上一層（可寫）、`/w` 是 H（可寫）、遮罩在 `/w/git`（第一層，這一節准），proc 經 `/up` 改 `H` 自己的名字（`/w` 這個掛載的根不是掛載點，改得動），整個 `/w` 連遮罩一起走，再在 `/up/H/git` 寫——這一節擋不到，要靠那一件。反過來，那一件也擋不到這一節的（同一條可寫 bind 裡兩層的遮罩不牽涉兩個來源）。照建議的改法加的「同一個外面的夾的一段、rw、放在第一層」（`H` → `/w`、`H/sub` → `/w/sub`）兩個來源就是巢狀的：那一件要准這種「同一棵、位置也對得上」的，不然兩件會互相打架——那一件准的正是這種（見下一節），錯誤訊息也寫明「把原本的夾掛回它自己的位置」。

**看得到的差別**：daemon 自己的測試改了 5 處（見「測試」11-29 M-1 那段）；pack 實驗的 `miniswap/run.py` part 1（`--at` 的唯讀 bind 落在包自己的 `/tmp` tmpfs 裡三層，預設 `TMPDIR` 時）照最早那版會起不來，自己開的 tmpfs 不算之後又起得來（沒拿新 daemon 跑過那個實驗）。

#### 可寫來源不能巢狀（【擬，main 加；可以單獨撤】；改了、有測試、審查中）

這條是 main 加的，使用者沒有另外被問過；改動只在 `spawn.cpp` 的 `SrcId`、`src_id`、`nest_problem` 與叫它們的四處（`clone_src` 多一個參數、`attach` 多一個參數、`child()` 的 `sids`、`live_mount`），上一節錯誤訊息多的那半句，測試的 `nestsrc` 組與 `host_dir`，可以單獨撤（撤了上一節照舊能用，只是 A5 又擋不到）。

**為什麼**：量過的 A5（`~/.aos/scratch/m1-pin-1129/RESULT.md` 第 a 節）：`/up` 是 H 的上一層（可寫）、`/w` 是 H（可寫）、遮罩在 `/w/git`。proc `rename /up/H /up/H.old` 成功（H 是 `/w` 這個掛載的根，在 `/up` 那邊只是一個普通的夾、不是掛載點），`/w` 連同遮罩跟著走；proc 再建 `/up/H/git/hooks/…`，主機在 `H/git/hooks` 看到的是 proc 寫的。上一節（第一層）與「每層都釘」都擋不到。而且不改名也行：經 `/up/H/git` 直接走過去，根本沒經過 `/w/git` 那個遮罩。

**規則【擬】**：同一隻 proc 天空裡，一條可寫的 bind（新掛的，叫它 B）跟天空裡已經有的任何一個可寫掛載（A）：

- B 的來源在 A 的夾**底下**（不含相等）：拒——**只有一種准**：B 正好掛在它的來源在 A 裡出現的位置（例 A＝H 在 `/w`，B＝`H/sub` 掛在 `/w/sub`），而且掛之前那個位置上的夾就是 B 的來源（同一個 dev、ino）。這叫「同一個夾看兩次」：掛上去之後 `H/sub` 這個夾本身是掛載點，同一份 mount namespace 裡經哪條路改它的名字都是 `EBUSY`（核心照「這個夾在這份裡是不是掛載點」判斷，不管經哪個掛載走到它），經 `/w` 走到 `/w/sub` 進的也是 B。中間隔好幾層時，每一層都要是自己的掛載（上一節本來就要求），例 `/up`＝P、`/up/H`＝H、`/up/H/sub`＝`H/sub` 全都准。
- B 的來源是 A 的夾的**上層**：拒（外面那條要先掛，裡面那條掛在它的位置上；所以設定裡兩條的先後有差：外面的要寫在前面）。**只有一種准**：B 自己帶進來的那份裡（B 是連來源底下的掛載一起複製的時候：`start -in` 的 child 綁 PARENT 天空裡的夾一律這樣，外面的夾底下有鎖住的子掛載時也是），A 的夾那個位置本來就掛著同一個夾，中間每一層也都是掛載的根。那樣那個夾在這份裡是掛載點（改名 `EBUSY`），經 B 走過去進的是帶進來的那個掛載（連它的遮罩）。例：PARENT 有 `/work`＝proj、`/work/a`＝`proj/a`（釘住），child 綁 PARENT 的 `/work` 到 `/w2`（`inpacksec` 第 1 條）。
- 相等（同一個夾可寫地掛兩次，例 `/w`、`/w2` 都是 H）：**不算巢狀**，准（行為照舊，沒改）。理由：兩邊都是掛載的根，上一層夾 proc 走不到，改不了名。但遮罩只蓋一條路徑（`RESULT.md` A4：`/w/git` 的遮罩經 `/w2/git` 繞得過去）。**第 2 輪審查（11-29）指出這跟這一節的理由不一致**：這一節拒巢狀，理由之一就是「經另一條可寫的路繞過遮罩」，相等的兩條正好也能這樣繞；只是改名搬不走（兩邊都是掛載的根）。**待使用者定**，兩個做法：(1) daemon 拒「遮罩落在一個被可寫地掛了兩次（以上）的夾裡」（起動、`ctl mount` 都查；代價：同一個夾給兩個位置、其中一個有遮罩的設定起不來）；(2) 不改程式，寫成設定規矩（「同一個夾可寫地給兩次時，遮罩兩邊都要蓋」），由寫設定的人（pack 這類工具）負責。沒定之前照舊准。
- 唯讀的 bind 不算（來源在可寫來源底下、或包著可寫來源都准）：唯讀的掛載改不了裡面的名字，也寫不進去。
- 「可寫掛載 A」跟上一節同一個定義（rw bind；天空的根、`/dev` 那塊、daemon 自己替這隻開的 tmpfs、proc、sysfs、cgroup 不算——自己開的 tmpfs 11-29 審查 6b0b00618 之後才不算，它的裝置號本來就不會跟哪個 bind 來源一樣，對這一節沒有實際差別），比的是**同一塊檔案系統裡的位置**：A 取天空 mountinfo 的 dev 與 root 欄（那個掛載的根在它那塊檔案系統裡的路徑），B 取 daemon 開到的那個來源 fd 所在掛載的同一兩樣，再接上掛載點底下那段（`src_id`）。所以 symlink、經別的 bind 換過的名字都照真的算；不同檔案系統的不比（主機上 H 底下另外掛著別的檔案系統、B 的來源在那裡面時，A 的那一份裡帶進來的子掛載本身就是一個可寫掛載，照它比）。「同一個夾」另外用 stat 的 dev、ino 對，位置用天空裡實際開到的路徑對（設定裡的 symlink 照 daemon 掛的時候一樣跟）。
- 只算這隻天空裡的掛載（組天空時墊在底下的舊根不算）；同一個位置上又疊了一個的（`start -in` 蓋在 PARENT 可寫 tmpfs 上的那塊新 tmpfs）底下那個不算。

**什麼時候查**：每條可寫的 bind **掛之前**（還沒建掛載點，被拒時主機上不多空夾）：起動時設定裡的（含 init 的設定）、`start -in` 的 child 自己的、`ctl mount -w`。先查上一節的位置，過了再查這條。起動時拒是 `ConfigBad`（`EIO`），`ctl mount` 是 `MountFailed`。訊息（英文）寫兩條各掛在哪、哪條的來源在哪條底下、proc 能做什麼，並給改法：例 `writable bind at /w: its source …/p/H is inside the folder of the writable mount at /up (writable sources may not be nested): … Bind it exactly where that folder already shows, at /up/H (the same folder seen twice is pinned: it cannot be renamed), or use folders that do not contain each other`；反過來的是 `… holds the folder of the writable mount already at /w … List this outer one first and bind the inner one exactly where its folder shows inside it …`。

**`start -in` 的 child 怎麼算（定的）**：照「proc 能不能把一整個夾連它的遮罩一起搬走」來判斷——

- child 自己的可寫 bind，來源在 PARENT 抄過來的可寫掛載（例 PARENT 的 `/w`＝H）裡、掛在別處（`/c`）：**算**，拒。child 天空裡也有一份 `/w`，child 經它就能改 `/w/sub` 的名字、把 `/c` 連 child 的遮罩一起搬走（或直接經 `/w/sub/…` 繞過遮罩）。掛在 `/w/sub` 自己的位置（同一個夾看兩次）照准。
- child 自己的可寫 bind 是 PARENT 某個可寫掛載的上層：**算**，拒（child 經它搬得動 PARENT 抄來的那個掛載與 PARENT 的遮罩）。
- child 的可寫 bind 就是 PARENT 的 `/w` 本身（相等）：不算，准（同上「相等」）。
- PARENT 那隻（另一份 mount namespace）改 child 的來源的名字：不在這條管。child 的掛載跟著夾走、遮罩也跟著走，child 看到的照舊有遮罩；PARENT 本來就寫得到那裡，沒多拿到什麼。核心的 `EBUSY` 只看改名的那隻自己那份 namespace，所以 PARENT 照樣改得動——這是預期的。
- **PARENT 拿一個空夾改名蓋到 child 的掛載點上**（11-29 第 3 輪審查 L-2 補；量過，照上一條接受，沒改程式）：例 child 在 `/w/sub` 有遮罩（`/w` 是從 PARENT 抄來的可寫 bind），PARENT 在它那份裡 `mkdir /w/e`、`rename /w/e /w/sub`：`/w/sub` 在 PARENT 那份不是掛載點，改名照過，原本那個夾被換掉，核心就把**別份 namespace 裡掛在它上面的掛載卸掉**（detach）——child 的遮罩沒了，child 在 `/w/sub` 看到的是 PARENT 放的那個空夾。跟上一條一樣：那裡 PARENT 本來就寫得到（遮罩擋的是 child，不是 PARENT），PARENT 要給 child 什麼本來就能直接放，沒多拿到什麼；child 那邊少一個 daemon 答應過的遮罩，`ns.json` 照舊列著。上面「掛上之後再查一次」說的「掛上之後改不了名」只在 child 自己那份成立。
- **起 child 的那一下子 PARENT 正在改名：`done` 了，child 卻沒有那個掛載**（11-29 第 4 輪審查要查的；查了，是上一條那種，沒改程式）：審查的測法是 PARENT 一直把 `/w/x` 與 `/w/a/x` 換來換去，`start -in` 的 child 要在 `/w/x` 掛 tmpfs 或唯讀 bind；`done` 的 21 次裡 3 次 child 的天空裡 `/w` 底下一個掛載都沒有。重跑時在主機那個夾上看 inotify：沒有掛載的那幾次，daemon 都建了一個新的 `/w/x`（建的時候那個夾剛好在 `/w/a/x`，`/w/x` 不在，照 `start -in` 的規則用 PARENT 的 uid 建一個空的），掛上、對落點也對（`/w/x`），回 `done`；之後 PARENT 的下一個 `rename /w/a/x /w/x` 把那個空夾**蓋掉**（目標是空夾、改名照過），核心就把別份 namespace 裡掛在它上面的 child 掛載卸掉——正是上一條「PARENT 拿一個空夾改名蓋到 child 的掛載點上」，只是那個空夾是 daemon 剛建的。主機上只剩原本那個夾、沒有留下別的，也不是 `take_back` 沒回報（`take_back` 失敗會讓起動失敗，不會 `done`）。另外 `done` 裡也有幾次掛載在 `/w/a/x`（`DEEP`）：掛上之後 PARENT 把夾改名，child 的掛載跟著走（同上上一條）。都是 PARENT 本來就寫得到的地方，照接受；child 的 `ns.json` 照舊列著 `/w/x`。
- **兄弟 proc 也一樣**（11-29 第 2 輪審查提的；照 PARENT／child 那條接受，沒改）：兩隻各自起、都把 H 可寫地掛著，其中一隻（甲）在 `H/git` 有遮罩、另一隻（乙）沒有。乙在自己那份 namespace 裡 `H/git` 不是掛載點，改得了名：把 `H/git` 改名成 `H/git.old`、再建一個新的 `H/git`。甲的遮罩跟著原本那個夾走（甲在 `/w/git.old` 看到遮罩），`/w/git` 換成乙建的、沒有遮罩的夾，甲照那個路徑讀寫到的是乙做的東西。乙也可以不搬、直接拿一個空夾改名蓋到 `H/git` 上（同上一條 PARENT 那種），甲的遮罩就被卸掉（11-29 第 3 輪審查 L-2 補）。乙沒多拿到什麼（H 本來就整個給它寫）；吃虧的是甲以為 `/w/git` 有遮罩。daemon 擋不到（`EBUSY` 只看改名那隻自己那份），要的話是設定規矩：同一個夾可寫地給好幾隻時，遮罩要每隻都蓋，或不要把有遮罩的夾同時給別隻寫。
- 比的時候 child 的來源照 PARENT 那份 mount namespace 量（來源本來就在那裡開），A 照 child 天空裡抄來的那些掛載量；同一塊檔案系統、同一套 root 欄，比得起來。

**對現有設定的影響**：最常見的是「可寫的 `/out` 是某個夾、另一條可寫的 bind 是那個夾底下的子夾」——這就是巢狀，現在起不來。daemon 自己的測試大多是這樣（`base_ns` 的 `/out` 是測試的夾，各組的「外面的夾」以前放在它底下），改成放在 `host_dir()`（測試暫存夾裡、`/out` 外面），見「測試」11-29 那段。pack 實驗沒看（不在本夾；pack 工具自己本來就有這條）。

**開著的問題（交審查）**：相等的來源（A4）准不准（待使用者定，見上面「相等」）；唯讀的 bind 包著可寫來源准（沒有新的路）；比位置是比 mountinfo 的 root 欄字串，btrfs 子卷、被刪掉的夾（`//deleted`）這些少見的寫法沒特別處理（比不出來就照「不在底下」算——會漏，不會多拒；開不出來源的位置則拒）；查到掛之間有一點時間：「同一個夾看兩次」准的那種，掛上之後再對一次掛載點底下是不是來源那個夾（見上一節「掛上之後再查一次」，11-29 第 2 輪審查 L3），其他的（來源在不在 A 的夾底下）照掛之前查的算——來源是 daemon 開好的 fd，改名不會換掉它是哪個夾；proc 只能經自己天空裡的可寫掛載改名，來源要是在那裡面，掛之前就已經被拒（或走「看兩次」那條、掛上之後再對），不在那裡面的它搬不動（別的 proc 在主機那邊搬的，見下面「兄弟 proc」那類）；PARENT 起來之後才被蓋住的 PARENT 的可寫掛載（不在同一個位置疊上去的）照樣算，可能多拒；「釘住」准的那種裡，B 的來源與 A 的夾之間隔好幾層、中間某層落在**唯讀**的掛載裡（例 `/w/a` 是 `H/a` 的唯讀 bind、B 在 `/w/a/c/b`）時，中間那層 `H/a/c` 不是掛載點——經唯讀的 `/w/a` 改不了它的名字、經 `/w` 又進不到它（`/w/a` 蓋著），我想不出別的路，但沒證明、也沒測；PARENT 已經釘住 `H/sub`（`/w/sub`），child 再把 `/w/sub` 綁到 `/c` 時照這條拒（改名其實已經 `EBUSY`，剩下的是「遮罩只蓋一條路徑」那個問題），可能多拒。

#### 為什麼普通 proc 進不去 daemon 的目錄（11-26 實測改寫，daemon職責「實作時定的」第 36 條）

**擋住它的是它自己的 Landlock domain，不是帳號規則。** 以前這裡（與 daemon職責第 2、12 條）寫「其他 proc 也沒有權限／用 subuid 的帳號，光這條就進不去」，那只對 `/proc/1/cwd` 成立（daemon 有全部 caps，caps 0 的 proc 照「自己的 caps 要包含對方的」就讀不到）。經 init 走就不一樣：

- init 是 uid 0、caps 0；預設的 proc（設定沒寫 `uid`）也是 uid 0、caps 0。照帳號與 caps 的規則，同 uid、對方 caps 不比自己多，就讀得到對方的 `/proc/<PID>/root`、`cwd`；FUSE 只認「跟 daemon 同 uid」，`ctl` 是 0200、主人是 0 號，它也過。所以單看帳號規則，uid 0 的普通 proc 走 `/proc/<init 在那一層的 PID>/root/aos/ctl` 是寫得進去的。
- 實際寫不進去，是因為普通 proc 一定在自己的 Landlock domain 裡，domain 裡的行程不能看 domain 外的行程（Landlock 的 ptrace 限制）。`ipath` 組實測（ABI 3）：uid 0 的普通 proc 讀 `/proc/<init>/root/aos/status`、`/proc/<init>/cwd/aos/status`、`/proc/<init>/root/aos/procs`、`/proc/<init>/root`、`/proc/<init>/cwd`，寫 `/proc/<init>/root/aos/ctl`、`/proc/<init>/cwd/aos/ctl`，**全部 `EACCES`**、沒有東西被起起來；init 設 `locks.landlock: true`（init 也在自己的 domain、但普通 proc 的 domain 不在它底下）時一樣全部 `EACCES`。
- 所以這是整套裡最要緊的一道，而且只有一道：哪天為了別的事（例如疊 daemon，見「要使用者定的」第 6 條）讓某隻 uid 0 的 proc 不進 Landlock，它就寫得到 init 的 `ctl`（等於拿到使用者整個帳號）。用 subuid 的 proc（`"uid": N`）才多一道帳號規則（FUSE 與 `ctl` 的權限位擋掉）。
- 沒有 Landlock 的 Linux 上 init 以外的 proc 一律起不來（daemon職責第 20 條），理由也是這個。

#### 已知限制：uid 0 的 proc（11-26 先接受，daemon職責「實作時定的」第 35 條）

- 預設的 proc 是 uid 0（外面的使用者本人）。Landlock ABI 6 以前擋不住訊號，所以它**殺得掉 init 與其他 uid 0 的 proc**（`kill(-1, SIGKILL)` 一次就全部）；init 在 `restart_window` 秒內死超過 `restart_limit` 次（預設 60 秒內第 6 次），照 `on_restart_limit` 預設 daemon 以 1 結束、整片收掉。
- 停掉 daemon 本身這一條擋住了：daemon 不理天空裡 init 以外送的停止訊號（見上面「結束」）。
- `locks` 檔照實寫：uid 0 的普通 proc 在 ABI 小於 6 時多一行 `signals: can signal init and other uid-0 procs (Landlock ABI 3 has no signal scoping; the daemon ignores stop signals from it)`。只寫在普通 proc 上**【擬】**（init 本來就是管它們的那一方；subuid 的 proc 是別的帳號，送不到 uid 0 的）。
- 擋法（都沒做，要使用者挑）：設定寫 `"uid": N` 用 subuid；每隻 proc 自己一個 PID namespace；等 Linux 6.12 以上（ABI 6，程式會自動加上擋訊號）。

#### 天空裡看得到的外面資訊（審查小事 10）

天空擋的是「碰得到哪些檔」，下面這些外面的資訊在天空裡照樣看得到（設定放了 `proc` 的話）：

- `/proc/self/mountinfo`：每個 bind 的來源在它那個檔案系統裡的路徑（mountinfo 的 root 欄，通常就是外面的位置，例 `/home/me/work/out`）與外面的裝置。
- `/proc/self/cgroup`：外面的 cgroup 路徑（含 systemd 的 scope 名，裡面有 daemon 起動那一層在外面的 PID）。
- 所有 proc 的命令列：天空裡的 `/proc` 是 daemon 那一層 PID namespace 的，`/proc/<PID>/cmdline` 大家互相讀得到（`root`、`environ`、`cwd` 有 Landlock 擋，`cmdline` 沒擋）。**祕密（token、密碼）不要放在 `argv`**，放 `env`（別的 proc 讀不到 `environ`）或檔裡。
- 外面那層的 hostname（沒開 UTS namespace，見「為什麼不用 bwrap」的待辦）。SysV IPC 與 POSIX mqueue 11-27 起每隻自己一份，看不到外面的（見「IPC namespace」）。

### init

- daemon 掛好目錄、印出 export 那行後第一件事起它（daemon 設定檔沒有 `init` 就不起，見上面「沒有 init」）。預設它是唯一不進 Landlock 的 proc（設定寫 `locks.landlock: true` 就進，見下面）。
- **怎麼碰 daemon 的目錄**（使用者 11-26 定，[daemon職責-1126](../../../proto8/thinking/2026-11/26/daemon職責-1126.md)「實作時定的」第 2 條；只剩一種做法）：目錄在自己天空裡的 **`daemon_path`**（預設 `/aos`），有 cgroup 時 cgroup 夾在 **`dirname(daemon_path)/cgroup`**（預設 `/cgroup`）；**一個 cap 都沒有**（bounding set 也清空），跟其他 proc 一樣；`AOS_ROOT` 是 `daemon_path`。
- **`daemon_access: ptrace` 收掉了**（使用者 11-26 定，daemon職責第 45 條；審查「值得想」第 9 條）：以前另有一種「留 CAP_SYS_PTRACE、走 `/proc/1/cwd`」的做法（第 2 條的「保留 A」），代價是 init 能 ptrace daemon；掛進天空的做法已經完全取代它，留著只多一條要測、要守的路。現在設定寫 `"ptrace"` daemon 起不來（退出碼 2，見「設定檔」）；程式裡留 CAP_SYS_PTRACE 的那段、`locks` 的那兩行、`status` 的 `ptrace /proc/1/cwd`、測試都拿掉了。
- **怎麼掛進去**：daemon 的目錄是小世界裡的一個 FUSE 掛載，只在 daemon 的 mount namespace 裡。起 init 的子行程 fork 出來時還在小世界，**先 `open_tree(OPEN_TREE_CLONE)` 把小世界的 `/aos`（與 `/cgroup`）複製成還沒掛上的掛載**，再進原本那一層拿天空的來源；組天空時（根改唯讀之前）用 `mount_setattr`（nosuid、nodev、可寫）＋`move_mount` 掛到天空的 `daemon_path`、`dirname(daemon_path)/cgroup`。還沒掛上的掛載可以掛進別的 mount namespace（天空的 bind 本來就這樣做），所以不用任何新權限。FUSE 只放跟 daemon 同 uid 的行程進來、`ctl` 是 0200，init 用天空裡的 0 號就讀寫得到，跟 caps 無關。實測（`access` 組）：caps 全 0、讀得到 `/aos/status`、寫 `/aos/ctl` 的 `start` 等到 `alive` 才回、失敗是 `EIO`、原因在 `/aos/status`、`kill`／`forget` 後 `/aos/procs/<名>` 走不到；讀 `/proc/1/cwd` 是 `EACCES`。
- **`daemon_path`**（使用者 11-26 定）：目錄放哪由 init 的設定定，cgroup 夾一定放在它旁邊的 `cgroup`（`daemon_path` `/run/aos` → cgroup 夾在 `/run/cgroup`）。**為什麼 cgroup 夾跟著放旁邊**：`procs/<名>/cgroup` 是相對連結 `../../../cgroup/p-…`。小世界裡 `/aos` 旁邊是 `/cgroup`，init 的天空擺成一樣（目錄旁邊就是 `cgroup`），連結在兩邊都通（外面走 `/proc/<PID>/cwd` 時解在 daemon 的根裡，照舊通；`dpath` 組驗了 `/run/aos/procs/w/cgroup/pids.max` 讀得到）。所以 init 的天空設定不能自己用這兩個地方與底下：daemon 起不來（退出碼 2，說明原因）；`ctl` 的 `mount`／`umount` 也不准動這兩個地方（照設定的位置算，`daemon_path` 不是 `/aos` 時 `/aos` 就是一般的地方）。天空設定在這兩個地方的**上面**放東西可以（例 `{"type": "tmpfs", "dst": "/run"}` 再 `daemon_path` `/run/aos`）；放的是唯讀的 bind（例 `daemon_path` `/usr/aos` 而 `/usr` 是唯讀 bind）就建不了掛載點，init 起不來，照「起不來也算死一次」走重起規則。
- **天空表**多兩行：`aos - <daemon_path> rw` 與 `cgroup <cgroup 夾外面的路徑> <dirname(daemon_path)/cgroup> rw`（`ns_check` 照樣對）；`locks` 檔寫 `capabilities: none (bounding set empty)` 與 `daemon directory: <daemon_path> in its ns, cgroup directory at …`；`status` 的 `init_access` 是 `mount <daemon_path>`（只剩這一種值，行留著給人看 `daemon_path`**【擬】**）。
- 沒有 Landlock 的 init 讀得到 **uid 0 的**其他 proc 的 `/proc/<PID>/root`（對方 caps 是 0、同 uid；Landlock 只擋 domain 裡的往外，不擋外面的往裡）。**用 subuid 的 proc（`"uid": N`）讀不到**：那是別的帳號，init 沒有 caps（審查小事 6）。
- **`locks.landlock: true`**（使用者 11-26 定；預設不進，照以前）：init 也進一個自己的 Landlock domain，規則跟其他 proc 一樣（只管建 block 裝置）。`locks` 檔第一行寫 `landlock: own domain (ABI N); …; init asked for it (locks.landlock true)`。實測（`ilandlock` 組，ABI 3）：caps 照舊 0、讀得到 `$AOS_ROOT/status`、經 `/aos/ctl` `start`、`kill`、`forget` 照用、讀得到 `procs/w/cgroup/pids.max`、寫 `cgroup.freeze` 凍得住（Landlock 只擋建 block 裝置，不擋讀寫這些檔）；**代價**：其他 proc 的 domain 不在它底下，init 讀不到它們的 `/proc/<PID>/root`（`EACCES`，測試照實記下）。沒有 Landlock 的 Linux 上 init 寫了 `true`：daemon 起不來（退出碼 2）。uid 0 的要求照舊。
- init 要用天空裡的 0 號（uid 0）：`ctl` 是 0200、FUSE 也只放跟 daemon 同 uid 的行程進來。init 設定的 uid 不是 0，daemon 起不來（退出碼 2，說明原因；重起 init 時不再讀設定檔，所以只在起動時檢查）——使用者 11-26 定。
- 它死了：`restart`（預設）就重起；`--restart-window` 秒內死超過 `--restart-limit` 次（預設 60 秒內超過 5 次，即第 6 次）就不再起，照 `on_restart_limit`：`exit`（預設）daemon 以 1 結束、整片收掉；`stay` daemon 留著（見上面「到重起上限」）。起不來（exec 失敗之類）也算死一次。重起時舊的那筆從表上拿掉（`procs/<名>/` 整個拿掉）、用同一個名字起新的（新的 `procs/<名>/`）；
  - **重起前先把舊 init 的 cgroup 整個殺乾淨**（使用者 11-26 定，daemon職責第 43 條；等於自動做一次 `forget -k`）：舊 init 自己生、還留在它 cgroup 夾裡的行程（例：它 `setsid` 出去的孩子），daemon 寫那個夾的 `cgroup.kill`、等到夾空（最多 **2 秒【擬】**，monotonic）、刪夾，再起新的。stderr 記 `init restart: wrote cgroup.kill of the old init's cgroup p-main-1 (what it left behind)`。等不到空（卡在核心裡的）就記下來、之後再刪（跟「bind 來源卡住時」同一套），照樣起新的。以前這些孩子會繼續跑、表上沒有、新的 init 找不到，舊的 cgroup 夾留到 daemon 結束，每重起一次多一批。`restart-init` 也一樣先清（到上限而 `stay` 時死掉的 init 留在表上，它的孩子還在；`restart-init` 先清掉）**【擬：restart-init 也清】**。
  - **沒開 cgroup 時做不到**：沒有東西圈得住舊 init 生的全部行程，它留下的孩子照跑、表上沒有，直到 daemon 結束時一起收掉（PID namespace 的 1 號走了）。這版沒有改用「殺它的行程組」這種只收得到一部分的做法**【擬】**。
  - `irestart` 組驗了：第一次起來生一個 `setsid` 的孩子就以 5 結束的 init，重起一次後那個孩子不見、stderr 有那行、舊的 `p-main-1` 夾刪了、新的 init 在 `p-main-2`；`--restart-limit 0 --on-restart-limit stay` 時孩子還在、`restart-init` 回 done 後孩子不見；`--cgroup off` 時孩子照跑、daemon 結束時一起走。
  - `status` 的 `init_restarts`、`init_last_exit` 記著。`exit`：daemon 直接結束，退出碼照 `exit_code`（見上面「退出碼」）。

### seccomp（`locks.seccomp`，使用者 11-26 定）

每隻 proc（**init 也一樣**）在 exec 前最後一步上一層 seccomp 過濾器：在 no_new_privs、Landlock 之後，所以 daemon 自己的預備（組天空、`unshare`、`mount`、`pivot_root`、Landlock）不受影響；daemon 本身與起動那一層不上。過濾器是手寫的 classic BPF（`linux/filter.h`、`linux/seccomp.h`、`linux/audit.h`，沒有用 libseccomp，這台也沒裝）。

| `locks.seccomp` | 意思 | `locks` 檔那一行 |
|---|---|---|
| 不寫（**預設**）或 `"builtin"`【擬】 | 內建的擋單（下表），擋的回 `EPERM` | `seccomp: builtin (44 syscalls denied with EPERM, personality limited to safe values, AF_VSOCK sockets denied; other arch and x32 calls kill the process)` |
| `"off"` | 不上 | `seccomp: off` |
| `"/abs/list.json"` | 自己的名單檔（路徑照起 daemon 那一層看，跟 `start` 的路徑一樣經握住的根讀） | `seccomp: /abs/list.json (default allow, N denied with EPERM; …)` 或 `(default deny, N allowed, the rest EPERM; …)` |

**不擋建 namespace 與 mount 那一族**（使用者 11-26 定：要能在 proc 裡再起 daemon，一層疊一層）：`unshare`、`clone`、`clone3`（含 `CLONE_NEW*` 的 user、mount、pid、net、uts、ipc、cgroup）、`setns`、`mount`、`umount2`、`pivot_root`、`open_tree`、`move_mount`、`mount_setattr`、`fsopen`、`fsconfig`、`fsmount`、`fspick` 都放；外面那層的掛載本來就鎖住，user namespace 裡的 mount 只動得到自己那份。也不擋 `seccomp`（疊上去的 daemon 要再上一層）、`landlock_*`、`prctl`、`capset`。

內建的擋單（x86_64 號碼；44 個一律 `EPERM`，`personality`、`socket`、`socketpair` 看參數）：

| 系統呼叫 | 為什麼擋 |
|---|---|
| `init_module`、`finit_module`、`delete_module`、`create_module`、`get_kernel_syms`、`query_module` | 載入／卸下核心模組（後三個是早就拿掉的舊呼叫，順手擋） |
| `kexec_load`、`kexec_file_load` | 換核心 |
| `reboot` | 重開機、關機 |
| `swapon`、`swapoff` | 動整台的 swap |
| `settimeofday`、`clock_settime`、`clock_adjtime`、`adjtimex` | 改整台的時鐘（時間不分 namespace；x86_64 沒有 `stime`） |
| `acct` | 整台的行程記帳 |
| `quotactl`、`quotactl_fd` | 檔案系統配額 |
| `bpf` | 載 eBPF 程式（核心攻擊面大） |
| `perf_event_open` | 效能計數器，可看到別的行程與核心的資訊 |
| `userfaultfd` | 常被拿來把核心的競爭條件拉長（攻擊手法） |
| `keyctl`、`add_key`、`request_key` | 核心的 keyring 不分 namespace |
| `ptrace` | 追蹤、改別的行程 |
| `process_vm_readv`、`process_vm_writev` | 直接讀寫別的行程的記憶體 |
| `kcmp` | 比對兩個行程的核心物件（跟 ptrace 同一類的窺看）【擬：擋】 |
| `pidfd_getfd` | 從別的行程拿 fd（要 ptrace 權限的那種）【擬：一起擋】 |
| `open_by_handle_at`、`name_to_handle_at` | 用 file handle 開檔，可繞過路徑（Docker 早年逃出容器的手法） |
| `lookup_dcookie` | 舊的 profiling 介面，洩漏路徑 |
| `iopl`、`ioperm` | 直接碰 I/O port |
| `syslog` | 讀核心的訊息緩衝（dmesg） |
| `uselib`、`vhangup`、`nfsservctl`、`_sysctl` | 舊的或用不到的（`uselib` 是 a.out 時代的、`vhangup` 掛斷終端機、後兩個核心早拿掉了） |
| `move_pages`、`migrate_pages` | 搬別的行程的記憶體頁（NUMA）【擬：擋；只動自己的 `mbind`、`set_mempolicy`、`get_mempolicy` 放】 |
| `io_uring_setup`、`io_uring_enter`、`io_uring_register` | io_uring：核心漏洞多，Docker 現在預設也擋【擬：擋】 |
| `personality` | 只放 `0`、`0x8`（PER_LINUX32）、`0x20000`（UNAME26）、`0x20008`、`0xffffffff`（只查不改），跟 Docker 一樣；別的值（例 `ADDR_NO_RANDOMIZE`）`EPERM` |
| `socket`、`socketpair` 的 `AF_VSOCK`（40） | **11-27 照 Codex、srt 加【擬】**（兩邊都擋，見 [vs-codex-srt.md](vs-codex-srt.md)）：vsock 是「虛擬機與它的主機之間」的 socket，**不分 network namespace**——`net none` 的 proc 照樣連得到這台機器的 hypervisor（WSL2 就是 Windows 那一邊、VM 裡就是外面的主機）上聽 vsock 的服務。只比第一個參數的低 32 位（核心把 domain 當 `int`，上半有東西也照樣是 vsock）；其他 family（`AF_UNIX`、`AF_INET`、`AF_INET6`、`AF_NETLINK`…）照放。io_uring 本來就擋（Codex 的註解：io_uring 不經 `socket()` 也開得出 vsock） |

- **架構檢查**：`seccomp_data.arch` 不是 `AUDIT_ARCH_X86_64`（例 `int 0x80` 進來的 i386 呼叫），或號碼帶 x32 的位元（`0x40000000`）：**整個行程殺掉**（`SECCOMP_RET_KILL_PROCESS`，那隻記 `signal 31 SIGSYS`）**【擬】**——不然 i386／x32 的入口能繞過整張表；32 位元或 x32 的程式在 proc 裡本來就不支援，殺掉比「每個呼叫都 EPERM、半死不活」清楚。名單檔也一樣有這段。
- **擋的回 `EPERM`**（使用者 11-26 定），不殺。
- **名單檔**（格式【擬】）：`{"default": "allow", "deny": ["ptrace", "bpf"]}`（列的回 `EPERM`、其餘放）或 `{"default": "deny", "allow": [...]}`（列的放、其餘 `EPERM`；兩種都做了）。名字是 x86_64 的系統呼叫名：**`make` 時從編譯器找得到的 `asm/unistd_64.h` 產生**（`build/gen/syscalls_x86_64.inc`；家機 11-27 標頭 7.2 是 385 個，公司 Ubuntu 的標頭在 `/usr/include/x86_64-linux-gnu/asm/`，編譯器自己找得到）。以前是手抄進 `src/seccomp.cpp` 的 373 個，跟不上新 Linux：11-27 家機 6.18 上 `uretprobe`（6.11 加的）等 12 個名字不認得，寫了就 `ConfigBad`。現在表跟編的那台的標頭一樣新；標頭更新了 `make` 會重產生。所以「認不認得某個名字」看的是**編 daemon 那台的標頭**，不是跑的那台的 Linux：標頭比 Linux 舊時，Linux 有、標頭沒有的名字照舊 `ConfigBad`（要不要放寬見「要使用者定的」第 7 條）。重複的算一個。不認得的名字、`default` 不是 `allow`／`deny`、清單的鍵跟 `default` 對不上（`allow` 配 `allow`）、多的鍵、項目不是字串、不是 JSON、讀不到：`start` 寫入失敗 `EIO`、`ConfigBad locks.seccomp list …`、不留 `procs/` 的夾；init 的就 daemon 起不來（退出碼 2）。名單檔**不疊在內建的擋單上**【擬】：寫了名單就只照名單（要內建的那些就自己列進去）。`default deny` 的名單要放 `execve` 等 exec 要的呼叫，不然 `start` 是 `EIO`、`StartFailed exec …: Operation not permitted`。
- `locks.seccomp` 不是字串、不是 `"off"`／`"builtin"`／乾淨的絕對路徑：`ConfigBad`。
- init 的名單檔只在 daemon 起動時讀一次，重起 init 用同一份（跟 init 設定一樣）。
- init 照內建的擋單跑得好好的（整套測試的 init 都上了；它要的都沒擋）。
- 實測（`seccomp` 組）：init 與一般 proc 試 `ptrace`、`bpf`、`init_module`、`finit_module`、`kcmp`、`personality(ADDR_NO_RANDOMIZE)`、`keyctl`、`userfaultfd`、`io_uring_setup`、`name_to_handle_at`、`syslog`、`process_vm_readv`、`reboot`、`swapon`、`acct`、`clock_settime` 都是 `EPERM`；`off` 時 `kcmp`、`personality(ADDR_NO_RANDOMIZE)`、對自己的 `process_vm_readv` 照通（核心本來就放）；x32、i386 的 `getpid` 被殺（`SIGSYS`），`off` 時照通；`/proc/<PID>/status` 的 `Seccomp_filters` 比外面多 1（`off` 不多）；init（沒有 Landlock）裡 `unshare` 七種 namespace、`mount`、`umount2`、`setns` 都行。
- 11-27 加的 `AF_VSOCK` 與補的測項（`seccomp` 組）：`net none`、`net host` 的 proc 用 `socket()` 開 `AF_VSOCK` 的 stream、dgram、seqpacket、domain 暫存器上半有東西的、`socketpair(AF_VSOCK)` 都是 `EPERM`；`AF_UNIX`、`AF_INET`、`AF_INET6`、`AF_NETLINK` 照開；`off` 時 `AF_VSOCK` 不是 `EPERM`（家機開得出來：這台的 vsock 模組在）。被擋的呼叫多試 `io_uring_enter`、`io_uring_register`、對 PID 1（daemon）的 `process_vm_writev` 與 `ptrace(PTRACE_ATTACH)`，都 `EPERM`（idea from srt `test/sandbox/seccomp-vsock-block.test.ts`、`pid-namespace-isolation.test.ts` 與 Codex `seccomp_tests.rs::x32_preserves_allowed_calls_and_socket_conditions`）。家機上 pi 會用的 node、bash、python3、git、curl 照預設的鎖跑過一次（node 的 unix socket、python3、`git status`／`log`／`diff`、`curl file://` 都行；`.git` 唯讀時 `git commit` 照預期失敗、`curl` 連外照預期失敗），沒進測試。
- 只有 x86_64：別的架構編不過（`#error`）**【擬】**。
- **對照的現成清單**（daemon職責第 41 條）：(1) systemd 255 的 `systemd-analyze syscall-filter`，11-26 在公司 WSL 上印出來逐組比過——`@module`、`@reboot`、`@swap`、`@clock`、`@raw-io`、`@keyring` 在 x86_64 有的全擋；`@debug` 擋 `ptrace`、`perf_event_open`、`pidfd_getfd`、`lookup_dcookie`；`@obsolete` 只擋 `create_module`、`get_kernel_syms`、`query_module`、`uselib`、`_sysctl`；`@privileged` 只擋 `acct`、`bpf`、`quotactl`、`quotactl_fd`、`open_by_handle_at`、`vhangup`、`nfsservctl`、`_sysctl`（`setuid` 這類、`chroot`、`pivot_root`、`sethostname` 不擋）；`@resources` 只擋 `move_pages`、`migrate_pages`；`@aio` 只擋 `io_uring_*`；`@mount` 整組不擋；`@cpu-emulation` 的 `modify_ldt` 沒擋。(2) Docker（moby）預設的 `profiles/seccomp/default.json` 的精神：`syslog`、`userfaultfd`、`kcmp`、`name_to_handle_at`、`process_vm_readv`／`writev` 在 systemd 的群組裡不算危險，照 Docker「要 `CAP_SYS_PTRACE`／`CAP_SYSLOG` 等才放」擋；`personality` 的五個值照它。本機沒有 docker，沒有逐行比對某一版的 `default.json`。逐條寫在 `src/seccomp.cpp` 擋單上面的註解。
- **比 6.6 新的 Linux 加的呼叫沒有加進內建的擋單【擬】**（11-27 家機標頭 7.2 比公司 WSL 多的 12 個：`uretprobe`、`uprobe`、`mseal`、`setxattrat`、`getxattrat`、`listxattrat`、`removexattrat`、`open_tree_attr`、`file_getattr`、`file_setattr`、`listns`、`rseq_slice_yield`）：多半只動自己的行程或檔，`open_tree_attr` 是不擋的 mount 那一族。`listns` 列得出這隻看得到的 namespace（有點像窺看），這輪沒拿新版的 systemd、Docker 清單對照過它，先不擋；要擋就加進擋單（44 → 45）。

### 疊 daemon（proc 裡再起 daemon；11-26 量的）

使用者 11-26 要的：照預設的鎖（`net none`、內建 seccomp、Landlock、uid 0、沒有 caps、no_new_privs）起一隻 proc，裡面跑 `build/bin/aos-daemon`（binary 綁進天空），帶自己的 daemon.json 與 init。**量的結果：照預設的鎖起不來，有兩道是根本的，這版沒有放寬任何預設**（`nest` 組把這些界線寫成測試）：

1. **uid 0 對照不了自己**：裡面那份要開新的 user namespace，對照表得把外面那層的 uid 0（proc 自己）放進去。Linux 5.12 起（`verify_root_map`），對照表裡有「上一層的 0 號」時，寫的人要在上一層有 **CAP_SETFCAP**（或建 namespace 的人當時有）；proc 的 caps 全清了，所以 `uid_map` 寫入 `EPERM`。實測：uid 0 的 proc 跑裡面那份，它以 2 結束、`could not write the uid/gid maps of the daemon`；`unshare -U` 本身行（seccomp 不擋），只是寫 `0 0 1` 被拒。用 subuid 的 uid（例 `"uid": 1`）就過得了這關（對照 `0 1 1` 不含上一層的 0 號，實測 OK）。`newuidmap` 也幫不上：no_new_privs 讓它的 setuid 不作用。
2. **Landlock 不准動掛載**：只要 domain 管了任何一種檔案系統的權限（這裡管「建 block 裝置」），Linux 就不准 `mount`、`umount`、`pivot_root`、`move_mount`（Landlock 文件的已知限制；**`mount_setattr` 不在裡面**，11-29 審查 F2 實測，見「`ctl mount`／`umount` 只進 daemon 開的那份」）；init 以外的 proc 一定進 Landlock。實測：`"uid": 1` 的 proc 跑裡面那份，對照表寫得進去，下一步 `make mounts slave: Operation not permitted`、以 2 結束；`seccomp` 關掉也一樣（是 Landlock 不是 seccomp）；拆開試：uid 1 的 proc `unshare` 後 `uid_map` OK、`mount` 一塊 tmpfs `EPERM`。這台 6.6（ABI 3）沒辦法做「不管檔案系統的 Landlock domain」（建 ruleset 至少要一種權限，ABI 6 以上才有只管 signal／abstract socket 的 scoped；新核心那樣的 domain 擋不擋 mount 沒實測）。
3. **init 那條路也不通**：init 預設不進 Landlock，但它一定要 uid 0（使用者 11-26 定），撞上第 1 道。實測：init 跑裡面那份，以 2 結束（`could not write the uid/gid maps`），`--on-init-exit exit` 時外面那份也以 2 結束。
4. 另外一道小的：天空的 `dev` 只有 null、zero、full、random、urandom，**沒有 `/dev/fuse`**；`bind` 一律 `nodev`，自己綁 `/dev/fuse` 也開不了。裡面那份的資訊目錄是 FUSE，要 `/dev/fuse`。

**拿掉這幾道之後量的**（在 scratch 用改過的一份 build 量，沒進程式）：proc 不進 Landlock、`"uid": 1`、天空的 `/dev` 多 `fuse` 時，裡面那份 **起得來**：印 export 那行、init 讀得到自己的 `$AOS_DAEMON/status`、經 `/aos/ctl` `start` 一隻 proc（`done`；那隻的 `locks` 照樣有 Landlock、內建 seccomp，`Seccomp_filters` 疊成兩層，Landlock、seccomp 疊上去都沒擋到裡面那份）、外面那份收 SIGTERM 時整片走光（用 exe 的 dev＋inode 找，沒有留下）。要的參數：`--subuid off`（no_new_privs 下 `newuidmap` 沒用；uid 1 在 `/etc/passwd` 對到別的名字，`auto` 本來也找不到範圍）、`--cgroup off`，或用下面的 `--cgroup PATH`。

**cgroup**：裡面那份可以用外面給那隻 proc 的 cgroup 夾，量過能用，但要三件事：
- 裡面那份要能「用這個已經交給我的夾」：**做了**（`--cgroup PATH`／daemon.json `"cgroup": "/path"`，見下面「cgroup」；`cgpath` 組在最外層用 systemd-run 給的 scope 測）。
- 外面那份把 `p-<名>-<流水號>` 夾**交給那隻的 uid**（chown 夾與 `cgroup.procs`、`cgroup.subtree_control`、`cgroup.threads`；因為第 1 道，它是 uid 1，不是夾的主人 0 號），並把夾綁進它的天空（可寫）。實測這樣裡面那份的 `status` 寫 `cgroup: /cg`、開得了 cpu／memory／pids、建 `p-iinit-1`、`p-w-2`。**沒做**：疊 daemon 本身照預設起不來，先不加。
- 外面那份收尾時要**由深到淺刪**它那隻夾底下裡面那份建的夾（那些夾的主人是 subuid，起動那一層沒有權限刪，要 daemon 自己刪）；不然 systemd 收掉 unit 後 cgroup 夾留著（實測留下過，已清掉）。**沒做**，理由同上。（11-29 起 daemon 刪夾一律由深到淺，為了 `start -in`；主人是 subuid 的夾照樣刪得掉與否沒試。）

要放寬哪一道是使用者的事，見下面「要使用者定的」第 6 條。

### 合併目錄（使用者 11-26 定，daemon職責「實作時定的」第 31 條）

想讓一隻 proc 在一個地方看到好幾個來源的東西（例如好幾個工具夾），有三種做法，daemon 都撐得住：

- **A. 不合併，各放各的資料夾，用 `PATH` 串起來**（不用 daemon 做任何事）：每個來源各一條 bind，再在設定的 `env` 把它們接進 `PATH`。例：

  ```json
  "ns": [
    {"type": "bind", "src": "/home/me/tools-a/bin", "dst": "/tools/a"},
    {"type": "bind", "src": "/home/me/tools-b/bin", "dst": "/tools/b"},
    …
  ],
  "env": {"PATH": "/tools/a:/tools/b:/usr/bin:/bin"}
  ```

  名字撞了照 `PATH` 的順序先找到的算。天空表一條一行，看得出每個東西從哪來。
- **B. 起動時留一個空的 `tmpfs`，跑的時候用 `ctl` 的 `mount` 把單一個檔一個一個掛進去**：設定放 `{"type": "tmpfs", "dst": "/merged"}`，之後 `mount NAME /外面/某個檔 /merged/tool-a`、`mount NAME /別處/另一個檔 /merged/tool-b`。掛載點（空檔）由 daemon 在那塊可寫的 tmpfs 裡建，所以夾一定要是可寫的 tmpfs（唯讀的根底下 daemon 會經根的私有可寫複製建掛載點，但放進 tmpfs 比較乾淨）。每個檔在天空表各一行、`ns.json` 的 `by` 是 `mount`。`umount` 掉之後**留下一個空的掛載點檔**（實測；daemon 不刪）。`merge` 組驗了（init 的 `/merged` 掛兩個不同夾來的檔，列得出兩個、內容對、`ns_check` ok）。
- **C. overlay**：設定的 `ns` 寫 `{"type": "overlay", "lower": ["/外面/上層", "/外面/下層"], "dst": "/tools"}`。起動時疊好（同名的取上面那層），**唯讀**、**起動後不能再加層**（沒有改層的指令；`ctl mount` 只能在上面再蓋一條 bind）。做法：子行程還在原本那一層時每層 `O_PATH` 開（量 `real` 的那個 fd），用 `fsopen("overlay")`、`fsconfig` 一層一層交 lower（下面三種給法）、設 `ro`、`fsmount` 成一個還沒掛上的掛載，再跟 bind 一樣 `move_mount` 進天空（user namespace 裡可以掛 overlay，Linux 5.11 起）。lower 不在或疊不起來：`start` 寫入 `EIO`、`StartFailed overlay lower …`／`StartFailed create overlay …`。天空表一行 `overlay 上層:下層 /tools ro`，`ns.json` 寫 `"lower": [...]`。
  **lower 怎麼交給 Linux**（11-29，使用者定第 10 題甲：一層一層給，拿掉 255 字的上限）：以前是把全部路徑用 `:` 接成一個 `lowerdir` 字串，Linux 收這種字串最多 255 字，路徑長一點三到八層就放不下。現在照 Linux 新舊挑：
  1. Linux 6.15 起：`fsconfig(FSCONFIG_SET_FD, "lowerdir+", fd)`，一次一層、直接給 fd（`O_PATH` 的 fd 收；家機 6.18 實測）。mountinfo 裡是 `lowerdir+=<真實路徑>`。
  2. Linux 6.7～6.14（也有 backport 到更舊的：公司 WSL 的 6.6.114 就收）：上面那種第一層就失敗，改成 `FSCONFIG_SET_STRING "lowerdir+" "/proc/self/fd/N"`，一次一層；overlay 跟著這個連結走到同一個夾。mountinfo 裡是 `lowerdir+=/proc/self/fd/N`。
  3. 更舊、兩種 `lowerdir+` 都不收的：一個 `lowerdir`，值是 `/proc/self/fd/N:…` 整串；整串還是最多 255 字（每層約 17 字，約 14 層），放不下就 `StartFailed overlay: N layers do not fit this Linux's 255-byte lowerdir option (Linux 6.7+ takes them one by one) …`（括號裡的提示只在第 1 種是因為不認得 `lowerdir+` 才換過來時給；第 1 種是在 create 才敗的，這句只附在 `[...]` 裡、不帶提示；12-01 第二輪審查 L-1【擬】）。
  **版本怎麼來的**（12-01 審查 M2，照 Linux 原始碼更正【擬】；以前寫的 6.13、6.8 是照變更記錄記的，不對）：overlay 的 `lowerdir+` 是 6.7 加的（只收字串），6.13 起也收 fd；可是 `fsconfig` 的 `FSCONFIG_SET_FD` 到 6.14 都用 `fget` 拿 fd（`O_PATH` 的 fd 拿不到、回 `EBADF`），6.15 才改成 `fget_raw`。所以第 1 種要 6.15 起，6.7～6.14 回 `EBADF` 換第 2 種；6.5～6.6 主線第 2 種第一層回 `EINVAL`（overlay 已走新的掛載介面，不認得 `lowerdir+`）換第 3 種；6.4 以前見下一段。**正式要求的 6.12 落在第 2 種**：54ccfb4ff 以前只在 `EINVAL` 時換，6.12 上的 overlay 每次都 `StartFailed overlay lower 1 (…): Bad file descriptor`（跟公司 WSL 一樣），那次加上 `EBADF` 時一起修了。
  **什麼時候換下一種**（12-01 改【擬】；可以單獨撤）：只在「這版 Linux 不認這種給法」的那幾種失敗時換：第 1 種**第一層**回 `EBADF`（上面說的 `fget`；公司 WSL 6.6.114 量到的，同一台給一般開的 fd 是 `EINVAL`）或 `EINVAL`；第 2 種**第一層**回 `EINVAL`；第 2 種在 **`create overlay`** 回 `EINVAL`（審查 M1，12-01 加【擬】）——6.4 以前 overlay 還走舊的掛載介面，`fsconfig` 對任何字串鍵都只先存起來、回 0（`legacy_parse_param`），每層 `lowerdir+` 都「成功」，到 `FSCONFIG_CMD_CREATE` overlay 自己解析才因為不認得 `lowerdir+` 回 `EINVAL`；以前只看 `overlay lower 1`，這種 Linux 上 overlay 永遠 `StartFailed create overlay`。這台 6.6 驗不到 6.4 以前的，是照原始碼推的。其他 errno、或第二層以後才失敗，照舊當真的錯回報，不換（6.4 以前層數多到 `lowerdir+=/proc/self/fd/N` 一層一層存起來超過一頁、約 150 層以上時，第 2 種會在後面某層回 `EINVAL` 而不換；換了第 3 種也放不下，只是訊息不是 `do not fit`）。
  **都失敗時報哪個**（審查 L1，12-01 改【擬】）：報第一個失敗的 step 與 errno，其他幾種的原因附在後面的 `[…]` 裡；只有第 1 種的 `EBADF`（只說「這版 `fsconfig` 不收 `O_PATH` 的 fd」）在後面還有試的時候不當主要的。例：第一層的檔案系統 overlay 不收、又有 20 層，以前最後報第 3 種的 `do not fit …: Argument list too long`，把真原因蓋掉；現在是 `StartFailed overlay lower 1 [as lowerdir+ /proc/self/fd/N; the other forms failed too: lowerdir+ fd: overlay lower 1: Bad file descriptor; one lowerdir string: overlay: 20 layers do not fit …: Argument list too long] (…): Invalid argument`。限制：換下一種的那幾個 `EINVAL` 分不出是「不認這種給法」還是真的錯，所以 6.6 以前的 Linux 上單純層數太多時，主要的那個是第 2 種的 `EINVAL`、`do not fit` 在 `[…]` 裡（正式要求的 6.12 以上不會這樣）。
  三種都是交量過的那個 fd，不照外面的路徑再解一次（量完到疊之間路徑被換掉騙不了）；路徑裡的 `:`、`\` 不用再跳脫。家機只能實測第 1 種；第 2、3 種是在家機上把程式改成直接從那一種開始試過（`overlay`、`ovlayers`、`real` 三組全過，第 3 種 20 層照預期 `StartFailed`）；第 2 種 12-01 在公司 WSL 的 6.6.114 實測過（同三組全過）。`ovlayers` 組驗了（見「測試」）。
  **FUSE 不能當 lower**（11-29，使用者定第 3 題甲）：overlay 讀下層時用的是掛 overlay 的人（daemon，外面的那個使用者）的身分，FUSE 自己「只有掛的那個人能進」的檢查（沒開 `allow_other`）就被繞過，subuid 的 proc 經 overlay 讀得到它直接讀不到的 FUSE 檔（pack 小實驗 verify 量到的）。所以每層開好後 `fstatfs` 看一下，是 FUSE 就 `start` 寫入 `EIO`、`StartFailed overlay lower <路徑> is a FUSE mount: refused (overlay would read it as the daemon, bypassing FUSE's own access check; bind it instead): Operation not permitted`。看的是開好的 fd，經 symlink 指到 FUSE 的也擋得到。要用 FUSE 的東西就 bind 進去（bind 不換身分，FUSE 照樣自己檢查）。只擋 FUSE：其他檔案系統（ext4、tmpfs、procfs 等）的權限是看 inode 上的 uid／mode，overlay 照樣會檢查讀的人，只有 FUSE 是「整塊只給掛的人」這種 overlay 不知道的規則；目前只量到 FUSE 有這個問題。
  `overlay` 組驗了（兩層都看得到、同名取上層、寫新檔與改舊檔都 `EROFS`、mountinfo 是 `overlay` 而且 `ro`、六種寫錯 `ConfigBad`、lower 不在 `StartFailed`、lower 是 FUSE 夾或指到它的 symlink 都 `StartFailed … FUSE mount: refused`、同一個 FUSE 夾 bind 照樣 done）。
- D. 用 FUSE 現算的合併目錄不在 daemon：歸某個 kernel 提供（使用者：「就當以後有人想提供這個介面」）。

### 介面宣告（aoslua，使用者 11-26 定，daemon職責「實作時定的」第 34 條、[kernel-1126](../../../proto8/thinking/2026-11/26/kernel-1126.md) 第 2 條）

daemon 的目錄照 aoslua「存取得到＝有這個介面」擺靜態宣告（aos-procfs 的唯讀節點：夾 0555、檔 0444，寫、建、刪都 `EACCES`）。

**舊寫法 `__meta/__interfaces/` 改名了**（使用者 11-27 定，[pi沙箱-1127](../../../proto8/thinking/2026-11/27/pi沙箱-1127.md)「定了的」第 3 條）：元表的夾照 Linux「點開頭＝隱藏」叫 `.aos`，夾保留給 aos 之後裡面的名字不再加 `__`，所以當時是 `.aos/interfaces/…`（以後有 `__index`、`__call` 這類，同理寫成 `.aos/index`、`.aos/call`）。daemon 的目錄與每隻 `procs/<名>/` 都改了；舊的 `__meta` 不留（proto 一律當成沒有舊版）。llm kernel 等別的宣告照同一種寫法（`.aos/decl/aos/llm/` 之類）。**12-01 再改名 `.aos/decl/`**（proto9 spec 第一節，使用者 12-01 定）；舊名這一版還讀得到，見下面「舊名」。

| 路徑（以 daemon 的目錄起算） | 內容 |
|---|---|
| `.aos/decl/aos/ctl/` | 夾：這個目錄收一行一行的指令（`aos/ctl` 只講**怎麼送一行**；一種講法一個子夾，12-01【擬】） |
| `.aos/decl/aos/ctl/file/` | 夾：講法是「寫檔」——寫一行進那個檔（一次 write）、做完才回、失敗在寫入那一下回 errno。daemon 只有這種 |
| `.aos/decl/aos/ctl/file/path` | `ctl`（以放 `.aos` 的目錄起算：外面是 `/proc/<PID>/cwd/ctl`、init 是 `/aos/ctl`） |
| `.aos/decl/aos/ctl/file/busy` | `EBUSY`（寫入回這個 errno＝別人那一道還在做、這一行沒收，**自己過一下再寫**；daemon 不排隊）【擬】 |
| `.aos/decl/aos/ctl/file/error` | `status aos_ctl_error`（寫入失敗時原因去哪讀：兩個字，前面是檔、以放 `.aos` 的目錄起算，後面是那個檔裡那一行的名字；daemon 的是 `status` 的 `aos_ctl_error: …` 那行）【擬】 |
| `.aos/decl/aos/procctl/commands` | `start kill mount umount forget restart-init`（`aos/procctl`＝**有哪些指令**：起、殺、掛、卸、忘、重起 init 這一套；實際收的指令，空白分開；程式裡跟 ctl 用同一張表寫。12-01 從 `aos/ctl/commands` 搬來，內容不變【擬】） |
| `.aos/decl/aos/jsonpath` | 空檔：底下可以用 `#` 加 JSON Pointer 存取 json 檔（例 `procs/w/ns.json#/0/src`；解析由讀的人做，daemon 只宣告） |
| `procs/<名>/.aos/decl/aos/proc` | 空檔：每隻 proc 的夾符合 `aos/proc` |
| `.aos/decl/aos/description`、`procs/<名>/.aos/decl/aos/description` | 說明（規劃第四節第 4、5 條）：入口做什麼、前景、退出碼、CMD 怎麼讀、設定從哪來（英文，程式產生的字） |

- 小檔的內容後面有一個換行**【擬】**（跟其他資訊檔一樣；`$(cat …)` 會去掉）。
- 宣告是靜態的：不隨狀態變（例 init 活著時 `restart-init` 會被拒，`commands` 照樣列著——列的是「收這個字」，不是「現在一定成功」）。
- `aos/daemon` 不做（kernel-1126 第 2 條改成共同介面 `aos/ctl`）。
- init 從自己天空的 `daemon_path` 讀得到：`iface` 組實測 init 讀 `/aos/.aos/decl/aos/ctl/file/path`（`ctl`）、`busy`、`error`、`aos/procctl/commands`、`aos/jsonpath`、`/aos/procs/w/.aos/decl/aos/proc` 都行，`ctl/kind` 是 `ENOENT`；寫 `ctl/file/path`、在 `ctl/` 建 `kind` 都是 `EACCES`。`procctl/commands` 列的每個字寫進 `ctl` 都不是 `CommandUnknown`（`iface` 組驗了）。

**宣告的形狀（12-01 改【擬】，決策審查第 3 題；使用者 12-01「同步好狀況、準備好html後，就都先按照推薦做，我先忙公司的事情」，全文在 [kernel-1126](../../../proto8/thinking/2026-11/26/kernel-1126.md) 第 2 條「改【擬】」；可以單獨撤）**：

- **一種講法一個子夾、拿掉 `kind` 檔**：以前是 `aos/ctl/kind`＝`file` 加 `aos/ctl/path`；現在講法本身就是子夾名，`aos/ctl/file/path`，將來有 socket 那種就是 `aos/ctl/socket/path`（同一個目錄兩種都給就兩個子夾都在）。只會寫檔的程式直接找 `aos/ctl/file/`，不用先讀 `kind` 再分支。daemon 只有寫檔這種，所以只擺 `aos/ctl/file/`。
- **寫檔那種寫明「忙」與「原因在哪」**：`busy`＝`EBUSY`、`error`＝`status aos_ctl_error`，各一行字，跟 `path` 同一種寫法（一個小檔、值在第一行、相對路徑以放 `.aos` 的目錄起算）。選這樣的理由：(1) 跟現有的 `path`、`commands`、`exec/path` 一樣是「一個鍵一個小檔、一行字」，讀的人 `cat` 一下就拿到、不用解析說明文；(2) 機器讀得懂——`busy` 是 errno 的名字，程式拿寫入失敗的 errno 比就知道要不要重試；`error` 給「檔 鍵」兩個字，程式照著去讀那個檔裡那一行；(3) 寫進說明檔（`description`）只有人看得懂，而說明檔是入口的、不是 ctl 的。沒寫的（重試間隔、重試多久）不規定：入口自己是每 5 ms 一次、最多 2 秒。
- **「怎麼送一行」與「有哪些指令」分開命名**：`aos/ctl` 只講怎麼送；起、殺、掛、卸、忘、`restart-init` 這一套指令另叫 **`aos/procctl`**，`commands` 搬到 `aos/procctl/commands`（內容不變）。`aos/procctl` 的指令經同一個目錄的 `aos/ctl` 送。
- **init 給別人的 ctl（第 3 條）這次不做**：推薦是 init 第一版用 socket（init 沒 FUSE），宣告寫成 `aos/ctl/socket/path`、回一行 `ok` 或 `err <原因>`，配一支小工具讀宣告自動選講法；還沒有 init 程式，等寫 init 時照做。
- 跟 11-30 的關係：起東西的共同起點已經改成 `/.aos/kernel/exec`（[完全體規劃-1130](../../../proto8/thinking/2026-11/30/完全體規劃-1130.md) 題 2 甲【擬】），`aos/ctl` 退成 daemon（與以後的 init）自己的宣告，所以這次只動 daemon 自己擺的宣告與讀它的入口；proto9 其他程式都不讀 `aos/ctl` 的宣告（12-01 grep 過）。
- **入口照新的形狀認 daemon 的目錄**：上一層有 `ctl` 與 `.aos/decl/aos/ctl/file/path`；只有舊的 `ctl/kind` 的照拒（`entry` 組：入口的真複本放進只有 `kind` 的假目錄，退 125、`neither a daemon's directory (no ctl, no .aos/decl/aos/ctl/file/path)`；同一個假目錄改成新形狀就認得、停在後面的「沒有範本」）。
- **入口不讀 `path`、`busy`、`error` 的內容，值寫死在 `entry.c`**（12-01 審查 L6，加了測試【擬】）：`CTL_PATH`＝`"ctl"`、`CTL_BUSY`＝`EBUSY`、`CTL_ERROR_FILE`＋`CTL_ERROR_KEY`＝`"status"`＋`"aos_ctl_error"` 四個 `#define`（以前散在程式裡的字面值）。`entry` 組多 1 條：讀 `entry.c` 的這四個，跟起來的 daemon 擺的 `ctl/file/{path,busy,error}` 逐一比，編好的入口裡也要有 `\naos_ctl_error: ` 那串；哪邊改了沒跟著改就失敗（改之前的 `entry.c` 沒有這四個 `#define`，這條失敗）。

### 入口：`.aos/kernel/exec` 與 `procs/<名>/.aos/kernel/exec`（完全體規劃 T3【擬】(使用者 11-30「都先按推薦」「做」；可以單獨撤)；改了、有測試、審過三輪（三輪都沒有高風險；第一輪一個中風險修了；低風險改了、未再審））

背景：[完全體規劃-1130](../../../proto8/thinking/2026-11/30/完全體規劃-1130.md) 第四節說 kernel 是一個有入口 `K/.aos/kernel/exec` 的目錄，`aos-run CMD --kernel K` 就是跑那個入口，起東西的標準起點是入口，`ctl` 變成 daemon 自己藏在入口後面的做法。daemon 的目錄是 aos-procfs 的唯讀節點，以前放不進入口（[kernel-exec-1129](../../experiments/kernel-exec-1129/README.md) 的 1a），實驗只好在 daemon 旁邊另放一個夾。現在 daemon 自己擺。這一節的選擇都是【擬】(使用者 11-30「都先按推薦」「做」；可以單獨撤)。

**用法**（外面與 init 一樣，init 把 `$AOS_ROOT` 換成它的 `/aos`）：

```
$AOS_ROOT/.aos/kernel/exec CMD [ARGS...]                 # 起一隻最上層的 proc
$AOS_ROOT/procs/<名>/.aos/kernel/exec CMD [ARGS...]      # 在 <名> 的包裡起（start -in <名>）
aos-run CMD --kernel $AOS_ROOT                    # kernel-exec-1129 的 aos-run、aos-exec 一行沒改就能用
aos-run CMD --kernel $AOS_ROOT/procs/<名>
```

**入口是什麼**：一支靜態連結的 C 程式 `aos-daemon-entry`（`entry/entry.c`，約 820 行，793 KB）。理由：入口在呼叫者的天空裡、用呼叫者的身分跑，不能假設那裡有 Python、sh 或函式庫（init 的天空可能只有幾個夾）。daemon 起來時把跟自己同一個夾（`/proc/self/exe` 的夾）的 `aos-daemon-entry` 讀進記憶體，用 aos-procfs 新加的 `add_file`（內容固定、權限 0555、報真長度、走頁快取，所以 exec 得了）擺在 `.aos/kernel/exec` 與每隻的 `procs/<名>/.aos/kernel/exec`，全部共用同一份記憶體。讀不到（沒 make 出來）daemon 照起，只是不擺這兩種入口檔，stderr 記一行。

**掛載旗標**：daemon 目錄的 FUSE 掛載是 `rw,nosuid,nodev`（fusermount3 給的，沒有 `noexec`；11-30 看 mountinfo）；init 天空裡那份是複製出來再 `mount_setattr` 成 nosuid、nodev，也沒有 `noexec`。外面經 `/proc/<PID>/cwd/.aos/kernel/exec`、init 經 `/aos/.aos/kernel/exec` 都 exec 得了（`entry` 組兩邊都跑過）。

**它怎麼找到 `ctl`**：照自己所在的位置，不讀環境變數。argv[0] 帶 `/` 就用它的夾，不帶（aos-exec 是 cd 進入口所在的夾、跑 `./exec`）就用目前的夾（12-01 起是 `K/.aos/kernel`，舊名 `K/.aos/exec` 這一版還在時是 `K/.aos`；是哪一種看夾本身、不看 argv[0]：上一層的 `kernel` 就是它＝新位置，`K` 再上兩層；上一層的 `.aos` 就是它＝舊位置，`K` 是上一層；都不是就退 125）；那個夾的 `exec` 是 symlink 就拒（不跟過去看；審查 L4）；天空裡有 `/proc` 時再對一次那個 `exec` 就是正在跑的這個檔（st_dev＋st_ino），對不上就拒，找到的 `ctl` 也要跟正在跑的這個檔在同一個檔案系統（st_dev 一樣，都是 daemon 目錄的節點），不然拒。`K` 有 `ctl` 與 `.aos/decl/aos/ctl/file/path`＝daemon 的目錄（起最上層的；12-01 以前認的是 `ctl/kind`，見上面「宣告的形狀」）；`K` 有 `.aos/decl/aos/proc` 與 `name`＝`procs/<名>/`（名字讀 `name`，daemon 的目錄再上兩層）。之後 `ctl`、`events`、`status`、`.aos/entry/stdio` 都相對那個目錄開。

**一次呼叫做的事**：

1. CMD：絕對路徑照用（是 proc 天空裡的路徑）；不帶 `/` 的名字在**呼叫者這邊**的 `/usr/local/bin:/usr/bin:/bin` 找（照實驗的 `daemon_entry.py`）；相對路徑拒。
2. 設定：最上層的用 `exec_template`（見下），呼叫者環境有 `AOS_EXEC_CONFIG` 時改用它指的檔（呼叫者這邊的路徑）；兩個都沒有就拒（`this daemon has no template for top-level procs ("exec_template" in its daemon config) and AOS_EXEC_CONFIG is not set; nothing started`，退出 125，`ctl` 沒被寫）。`procs/<名>/` 的不用設定：child 拿 parent 的天空，入口只給 `name`、`argv`、`stdio`，parent 是 uid N（N≥1）時加 `"uid": N`（`start -in` 要同 uid）；有 `AOS_EXEC_CONFIG` 就加上那個檔的鍵（那時 uid 要自己寫）。範本可以排版成多行，入口把字串外的空白拿掉變成一行。
3. 名字：`exec-<入口的 pid>-<8 個十六進位亂數>`。
4. 交 fd：連 `.aos/entry/stdio`（SOCK_SEQPACKET），每個串流說一個字：照原樣交的（終端機、socket、`/dev/null` 一類）說 `fd`、用 SCM_RIGHTS 附上那個 fd；要轉的（檔、管子這類）說 `pipe`，管子由 daemon 開（見下面「前景、輸出、退出碼」與「`.aos/entry/stdio`」）。daemon 回一個 32 位十六進位的 token，要了管子的附上入口那一頭。這條連線開到入口結束。
5. 先開 `events`，再寫一道 `start [-in <名>] -json {"name":…,"argv":[…],"stdio":"<token>",…範本的鍵}`（一次 write；`EBUSY` 每 5 ms 再試、最多 2 秒）。寫的這段時間 SIGINT 等先擋著，寫完才放。
6. 等 `events` 的 `exit <名> pid … code N`／`… signal N …`；中間收到 SIGINT、SIGTERM、SIGHUP、SIGQUIT 就寫 `kill <名> <號>`（送給它整個 cgroup），繼續等。讀到 `lost A..B` 就改讀 `procs/<名>/state`、`exit`。
7. `forget -k <名>`（它留下的孩子一起清掉）；stdin 是普通檔時把 CMD 沒讀到的還回去（檔的位置往回移）；把 stdout、stderr 剩下的抄完（有時限，見下）；退出。

**前景、輸出、退出碼**：前景。終端機、socket、`/dev/null` 一類（1 號主設備的 null、zero、full、random、urandom）照原樣交給 CMD（同一個開檔）。普通檔、管子（匿名的與 FIFO）、塊設備、其他字元設備**不交出去，由入口轉**（審查 M1，見下面「審查第一輪」）：**管子由 daemon 開**（審查第二輪，見下面「審查第二輪」），CMD 拿到一頭，入口拿另一頭，入口在自己這邊把呼叫者的 fd 與它那頭之間的資料抄過去——stdin 是「呼叫者的 fd → 管子」，stdout、stderr 是「管子 → 呼叫者的 fd」，都是對呼叫者那個 fd 直接 `read`／`write`，所以 `>>` 照樣附加、檔的位置照樣往前走。`< file`、`> file`、`>> file`、`2> file`、`> f 2>&1`、`>> f 2>> f`、管線都照常（`entry` 組）。CMD 經 `/proc/self/fd/N`（`/dev/stdin`、`/dev/stdout`、`/dev/stderr`）再開，開到的是同一條轉送的管子，所以 `echo x > /dev/stderr`、`tee /dev/stderr`、`-o /dev/stdout`、`cat /dev/stdin` 照用；開不到呼叫者的檔或管子（M1 照樣擋住，見「審查第二輪」）。細節：

- stdout 與 stderr 是同一個開檔（`> f 2>&1`，用 `kcmp` 認）時兩個給同一條管子，先後順序跟 CMD 寫的一樣。是同一個普通檔開兩次、兩個都是附加、旗標一樣（`>> f 2>> f`）時也給同一條（審查第二輪 L-c）：附加的寫一律寫到檔尾，經哪一個開檔寫結果都一樣；只差 fd 2 那個開檔自己的位置不會往前走（附加的寫用不到它）。同一個檔開兩次、不是附加（`> f 2> f`）時照舊兩條，兩邊的先後不保證（不經入口時兩個開檔也是各寫各的位置、互相蓋掉）。
- 呼叫者的 stdin 到底，入口把它那頭（寫的那頭）關掉，CMD 讀到 EOF。CMD 不讀 stdin、提早結束，入口都不等 stdin 到底：CMD 一結束就不再讀。
- stdin 是普通檔時，CMD 沒讀到的部分還給呼叫者：daemon 另給入口一份 stdin 管子讀的那頭（入口自己不讀它），CMD 結束、`forget -k` 之後，入口用它問管子裡還剩多少（`FIONREAD`），把那個檔的位置往回移「入口手上還沒送出的＋管子裡還剩的」那麼多，但**最多移回入口從那個檔讀了的那麼多**（CMD 能經 `/proc/self/fd/0` 往自己的 stdin 管子寫東西，多出來的不算；最壞是位置退回到入口開始讀的地方，呼叫者再讀一次 CMD 已經讀過的，那本來就是拿到檔的程式自己 `lseek` 就做得到的事）。所以 `while read x; do .aos/kernel/exec CMD; done < file` 照常。限制：沒有 cgroup 時 CMD 留下的孩子可能還在讀那條管子，量的那一刻之後它再讀的就不準。stdin 是管子時做不到：入口先讀了、CMD 沒讀的那一段就沒了（跟 `ssh` 一樣）；不要 CMD 碰 stdin 就給 `< /dev/null`。
- CMD 結束後，入口先 `forget -k`，再把 stdout、stderr 剩下的抄完才退出：那一刻已經在管子裡的（`FIONREAD` 量的）不設時限一定抄完（等呼叫者那邊讀，例 `| less`）；之後才寫進來的只可能來自 CMD 留下的行程（沒有 cgroup、`setsid` 出去的孩子），從 CMD 結束起**總共 2 秒**，過了就切掉、印一行 `aos-daemon entry: note: stdout of exec-…: something it left (no cgroup to end it) still held it 2 s after exec-… exited; cut off …`（審查第二輪 L-d；以前是「2 秒沒有新東西」才停，一直寫的孩子會讓入口永遠不走）。切掉之後那個孩子再寫就是 SIGPIPE／`EPIPE`。
- 寫到呼叫者的管子一次最多 4096 位元組、先等 `POLLOUT`，呼叫者那邊讀得慢時入口不會卡在 `write` 裡（照樣轉送 Ctrl-C）；呼叫者那個 fd 的旗標不動（別人可能共用它）。
- 呼叫者那邊讀的人走了（`| head`）：入口不再抄、把它那頭（讀的那頭）關掉，CMD 再寫就跟直接拿管子一樣被 SIGPIPE 殺掉（退 141；忽略 SIGPIPE 的拿到 `EPIPE`）。正卡在寫的時候也是 SIGPIPE（管子在讀的人都走了時會送訊號；第一輪用 socket 時這種情形只有 `EPIPE`，`yes` 退 1，現在 `entry` 組連跑五次都是 141）。
- 寫不進呼叫者的檔（`ENOSPC`、`EFBIG`、`EIO` 這類，不含讀的人走了的 `EPIPE`）：入口印一行 `aos-daemon entry: note: writing stdout of exec-… to the caller's fd failed: File too large; the rest of it is dropped …`，不再抄那個串流（關掉它那頭，CMD 再寫就 SIGPIPE／`EPIPE`），**CMD 退 0 時入口退 1**（跟 `cat`、`head` 寫不出去時一樣是 1；CMD 自己不是 0 就照 CMD 的）。讀呼叫者的 stdin 出錯也一樣（印一行、CMD 讀到 EOF、退 1 的規則一樣），只有 `EBADF`（那個 fd 根本不能讀）例外：CMD 讀到 EOF，不印、不改退出碼（審查第三輪 L2；常見的情形下面那條先擋掉了）。入口忽略 SIGXFSZ（呼叫者的檔超過 `ulimit -f` 時拿到 `EFBIG`、照上面處理，不會被訊號殺掉、留下沒 `forget` 的 proc）（審查第二輪 L-a）。
- **開反了方向的串流不轉**（審查第三輪 L2）：stdin 是只寫的（`0>f`，或交來的是管子寫的那頭）、stdout 或 stderr 是只讀的（`1<f`、`2<f`）時，入口不要管子，改交一個同方向開的替身：stdin 給只寫的 `/dev/full`，stdout、stderr 給只讀的 `/dev/null`。所以 CMD 只有真的去讀 stdin、寫 stdout 時才拿到 `EBADF`，跟不經入口時一樣：`true 0>f` 退 0、`cat 0>f` 印 `cat: -: Bad file descriptor` 退 1、`echo hi 1<f` 印 `write error: Bad file descriptor` 退 1，入口自己不多說話（`entry` 組跟直接跑逐項比退出碼，`cat 0>f` 連 stderr 都一樣）。還在的不同：不經入口時 CMD 能往只寫的 stdin 寫（`echo x >&0` 寫進 f），經入口是 `ENOSPC`（`/dev/full`；選它而不是 `/dev/null`，是不讓寫的東西悄悄不見）；不經入口時能從只讀的 stdout 讀到 f 的內容，經入口讀到 EOF；`/proc/self/fd/0` 指的是 `/dev/full`，不是 f。
- CMD 看到的 0、1、2 是管子，不是檔：要 `lseek`、`mmap` stdout 或檢查「是不是普通檔」的程式會不一樣（拿管子時本來也做不到）；`> /dev/stdout` 開的是管子，不會把呼叫者的檔清空，位置也不跟呼叫者的開檔共用。

退出碼：CMD 的；被訊號 N 殺掉是 128＋N；CMD 結束後入口還在把它的輸出抄給呼叫者時，入口收到 SIGINT、SIGTERM、SIGHUP、SIGQUIT（N）就停、印一行 `aos-daemon entry: note: signal N while copying what exec-… wrote to the caller; the rest of its output is dropped`、退 128＋N（審查第三輪 L3；以前照 CMD 的退出碼，輸出少了也退 0；12-01 補上訊號碰上就緒的 fd 時也照這樣，見下面「訊號碰上就緒的 fd」）；CMD 退 0 但呼叫者那邊讀寫出錯是 1（見上）；**125＝什麼都沒起**（入口自己的錯、daemon 拒的、fd 交不出去），原因印在 stderr（`aos-daemon entry: error: …`；daemon 拒的照抄 `status` 的 `aos_ctl_error`，例 `the daemon refused (Input/output error): StartFailed exec /nonexistent/prog: No such file or directory`）。說明檔（`.aos/decl/aos/description`）寫了同樣的規則。實驗的 `daemon_entry.py` 是「跑完才把輸出抄回來」，而且輸出檔要寫外面的路徑，init 給不出來；交 fd（與轉）兩邊都一樣。

**`exec_template`**（daemon 設定檔的新鍵，見上面「daemon 設定檔」的表）：物件或檔的路徑；內容是一份 `start` 的設定，少了 `name`、`argv`、`stdout`、`stderr`、`stdio`（`daemon_access`、`daemon_path` 是 init 的，也不收）。起動時照 `start` 的規矩完整檢查一次（補一個假的 name、argv 交給 `parse_config`，讀 `locks.seccomp` 名單檔），寫錯 daemon 起不來（退出碼 2，訊息帶 `"exec_template"`；`entry` 組試了帶 name、argv、stdout、stdio、不認得的鍵、數字六種）。擺在 `.aos/entry/template.json`（一行的 json，0444），入口從那裡讀；init 與外面都讀得到，裡面的 `env` 也一樣（讀得到 daemon 目錄的人本來就能起任何 proc）。沒有對應的命令列參數。

**`stdio`（`start` 設定的新鍵）與 `.aos/entry/stdio`**：

- `"stdio": "<token>"`：stdin、stdout、stderr 用經 `.aos/entry/stdio` 交來、這個 token 底下的三個 fd。跟 `stdout`／`stderr` 一起寫是 `ConfigBad`；init 的設定寫了 daemon 起不來；token 不在（沒交過、用過了、過期）是 `EIO`、`StdioUnknown …`。用一次就沒了：`start` 起得來、起不來，那三個 fd 在這道指令之後都關掉。
- `.aos/entry/stdio` 是 daemon 在自己目錄裡 bind 的 SOCK_SEQPACKET socket。一個連線送一則：`stdio S0 S1 S2`（stdin、stdout、stderr 各一個字），`fd`＝附上那個 fd（照原樣交），`pipe`＝daemon 開一條管子（`pipe2`，權限 0666，見「審查第二輪」），proc 拿一頭、另一頭交回來；S2 可以是 `pipe1`＝stderr 用 stdout 那條（stdout 要是 `pipe`）。SCM_RIGHTS 附的 fd 個數要剛好是 `fd` 的個數。舊的寫法 `stdio` 加 3 個 fd 照收（＝`stdio fd fd fd`）。daemon 回 `ok <token>`（要了管子的，用 SCM_RIGHTS 附上入口那幾頭，照串流的順序：stdin 是寫的那頭加一份讀的那頭——入口拿來在 CMD 結束後量還剩多少沒讀——stdout、stderr 是讀的那頭；`pipe1` 不另附）或 `error <原因>`。交回的那幾頭 daemon 送出去就關掉自己的複本（不然 stdin 永遠不到底、stdout 的讀的人永遠在）。`fd` 的**只收** socket、終端機（`isatty`）、`/dev/null` 一類（1 號主設備的 3、5、7、8、9）；普通檔、管子與 FIFO、塊設備、其他字元設備、其他種類（審查 M1：proc 能經 `/proc/self/fd/N` 用更大的權限再開；不分 proc 的 uid，一律拒；daemon 分不出送來的管子是新開的還是呼叫者自己的，所以送來的管子也拒，要管子就說 `pipe`）、夾、O_PATH、daemon 目錄或 cgroup 夾上的檔（交出去等於把 `ctl` 或 cgroup 的開關交給那隻 proc）都拒，例 `error stdin is a regular file: the proc could open it again through /proc/self/fd with more access than this fd gives (write a file handed over for reading, read one handed over for appending); ask for a pipe instead ("stdio pipe ...": the daemon makes it, and the daemon's entry copies between it and the caller's fd)`。寫錯的（`pipe1` 不在 stderr、stdout 不是 `pipe`、不認得的字、字數不對、fd 個數不對）回 `error`。
- **連線要開著**：`start` 之前連線一斷，那一組 fd 當場丟掉。所以入口被殺、或 `start` 在 `ctl` 收指令那一刻就被拒（例 `procs/<死掉的>/.aos/kernel/exec`：`ProcDead` 沒走到用 token 那一步），daemon 都不會多拿著呼叫者的東西。先寫的測試抓到過這個：沒有這條時 `subprocess.run` 等不到 EOF、卡到逾時。另外 60 秒沒被拿走也丟；同時最多 64 組在等，第 65 組回 `error 64 fd sets are already waiting for their start; try again later`。
- **`start` 起來之後，連線一斷就殺那隻**（審查 L5，11-30【擬】(可以單獨撤)）：daemon 接著看那條連線；連線斷了而那隻還活著（入口被 SIGKILL、整個呼叫者沒了），就像 `kill <名> KILL` 一樣殺掉它整個包，`events` 有一行 `kill <名> signal 9 KILL`、log 記原因。表上那筆照留（`dead`），要人 `forget`。所以自己講這個 socket 的程式也要把連線開到那隻結束。
- 收 fd 的是 daemon 裡另一條線：連上的各條各有 2 秒的期限（期限內沒送 fd 就關掉那一條），一起 `poll`，一條不送東西不會擋到別條（審查 L1）；還沒送的最多 64 條，再多的當場回 `error 64 connections are already waiting to send their fds; try again later` 關掉：daemon 先把對方已經送來的那則收掉（附的 fd 關掉）再關，入口送不出去（`EPIPE`）或讀回覆拿到 `ECONNRESET` 時也再讀一次回覆，所以入口印的是這一句（審查第二輪 L-e；以前印的是 `Connection reset by peer`、`Broken pipe`）。`accept` 出錯（例 `EMFILE`）不停掉這條線，歇 200 ms 再收，同一種錯 10 秒記一行（審查 L2）。`.aos/entry/stdio` 被刪掉（外面與 init 刪得了）或換成別的東西，這條線每秒看一次，發現了就刪掉那裡的、重新 bind，log 記一行（審查 L2）；在那一秒內跑的入口會失敗（125）。token 是 getrandom 的 16 個位元組；`status` 的 `aos_ctl_cmd` 照舊只寫 `start -json <N bytes>`，看不到 token。

**權限沒變**：入口只是 `ctl` 的方便寫法。它在呼叫者那邊、用呼叫者的身分跑，只寫它旁邊那個 `ctl`、只連它旁邊那個 socket；寫不了 `ctl` 的人（普通 proc）用它什麼都起不了。`entry` 組驗了：普通 proc 直接跑 `/proc/1/cwd/.aos/kernel/exec`、連 `/proc/1/cwd/.aos/entry/stdio` 都是 `EACCES`（擋它的照舊是它自己的 Landlock domain，見「為什麼普通 proc 進不去 daemon 的目錄」）；設定把入口的複本 bind 進它的天空，跑起來退 125（旁邊沒有 daemon 的目錄）；它在自己可寫的夾裡擺一份假的 daemon 目錄（假的 `ctl`、`events`、宣告）再跑複本，也只碰那份假的、退 125；前後 daemon 的 `aos_ctl_count` 只多了起它那一道，`procs/` 只多它自己。daemon 這邊新多的兩樣（`stdio` 鍵、`.aos/entry/stdio`）也只有寫得了 `ctl`、進得了 daemon 目錄的人（外面、init）碰得到。

**看得到的改變**（對現有的使用者，11-30 當時；12-01 的搬家見「舊名」）：daemon 目錄的 `.aos/` 多了入口、`entry/`，宣告夾 `aos/` 多了 `exec/`（入口位置的宣告，12-01 拿掉）、`description`，每隻 `procs/<名>/` 多了入口、`exec/`、`description`（`iface` 組兩條目錄清單跟著改）；daemon 設定與 `start` 設定各多一個鍵，不認得的鍵的錯誤字裡的清單多了那個字；`make` 多編一支。其他行為沒變（全部組照過）。

**要知道的**（給審查的人）：

- **同時最多約 16 個入口在跑**：每個在跑的入口開著一個 `events`，`events` 同時最多 16 個開著，而且跟 init、外面其他讀的人共用（第 17 個入口退 125，`cannot open the daemon's events: Device or resource busy (16 readers already; try again later)`）。
- **入口被 SIGKILL**（或整個呼叫者沒了）：daemon 看到交 fd 的連線斷了就殺掉 CMD（上面「`start` 起來之後，連線一斷就殺那隻」）；表上那筆（`dead`）要人 `forget`。daemon 沒在看的時候（例 daemon 自己卡住）CMD 照跑。
- **終端機照原樣交出去，不轉**（互動要能用）。CMD 拿到呼叫者的終端機能做的事（審查量的，家機 Linux 6.18）：讀呼叫者打的字；改終端機設定（`TCSETS`、`TIOCSWINSZ`）；把 line discipline 設成 `N_NULL`（那個終端機就壞了）；proc 是 uid 0 時還能 `fchmod` 那個終端機（`/dev/pts/N` 是呼叫者的，11-30 量：`unshare -r` 裡 `fchmod(0, 0666)` 成功、外面看到 0666，別的使用者就能寫進去）。`TIOCSTI`（往終端機塞輸入）這台是 `EIO`（`/proc/sys/dev/tty/legacy_tiocsti` 是 0），`TIOCSCTTY` 是 `EPERM`；公司 WSL 沒看。內建的 seccomp 擋單不過濾 `ioctl`。**從終端機跑不信的 CMD：把它的 stdin、stdout、stderr 重導向（檔、管子會被轉），或給它一個它自己的 pty。**
- 交出去的 socket 是呼叫者的就照原樣交：socket 經 `/proc/self/fd/N` 再開是 `ENXIO`（11-30 量），CMD 拿到的就是那個 fd 給的（socket 本來就能讀也能寫）。
- `forget -k` 會一起殺掉 CMD 自己放到背景的孩子；沒有 cgroup（`cgroup off`）時清不到 `setsid` 出去的孩子，它們可能還拿著呼叫者交出去的終端機或 socket（轉的那幾種只拿得到轉送的管子：入口在 CMD 結束後最多再抄 2 秒，之後關掉，它們再寫就 SIGPIPE／`EPIPE`）。
- `.aos/entry/` 准 bind socket，外面與 init 可以在裡面多 bind 自己的 socket（aos-procfs 的節點，沒有數量上限）。
- CMD 不帶 `/` 時是在呼叫者這邊找的，天空裡不一定有同一條路徑；CMD 自己以 125 結束跟「沒起」分不出來。
- 參數要是合法的 UTF-8（`start -json` 的 json 檢查；不合法的 daemon 拒、退 125）；整道 `start` 最多 131072 位元組（`ctl` 一次 write 的上限），超過入口先拒、退 125。
- 入口檔是 daemon 起來那刻讀進來的；之後重新 `make`，已經在跑的 daemon 擺的照舊是舊的那份。
- CMD 的環境不帶呼叫者的環境（照範本的 `env`，沒寫就是 daemon 的預設）。

**審查第一輪**（11-30，只讀審查，對 `1af3f4f83`）：沒有高風險；一個中風險（M1），修了；低風險 L1、L2、L4、L5 修了，L7 記著。

- **M1（中，修了）**：以前 0、1、2 一律把呼叫者的 fd 交給 CMD。`.aos/kernel/exec python3 cmd.py < input.txt >> log.txt`，兩個檔都是 0600、在 proc 的天空外，proc 照預設是 uid 0（ns 裡的 0＝外面的使用者，擁有那兩個檔）：CMD 用 `O_WRONLY|O_TRUNC` 再開 `/proc/self/fd/0`，把呼叫者只開來讀的 `input.txt` 蓋掉；用 `O_RDONLY` 再開 `/proc/self/fd/1`，讀到只准附加的 log 先前的內容；也能 `fchmod` 那兩個檔。Landlock 沒有檔的讀寫規則管這個，只看檔的擁有者；uid 5 的 proc 兩種再開都是 `EACCES`。stdout 那一半在舊的 `"stdout": 路徑` 設定也有，stdin 那一半與「照例把呼叫者任何檔交出去」是入口帶來的。11-30 量了哪幾種能再開（`unshare -r` 裡，呼叫者的檔、管子交進去再開 `/proc/self/fd/N`）：普通檔讀、寫、讀寫都開得了；**匿名管子也開得了另一頭**（stdin 的管子開成可寫、stdout 的管子開成可讀；跟「匿名管子再開不了」的說法相反）；FIFO 一樣；字元設備（`/dev/null`、終端機）開得了；socket 是 `ENXIO`。改法：入口把普通檔、管子、FIFO、塊設備、非終端機的字元設備換成 socket pair 自己轉（第二輪改成 daemon 開的管子，見「審查第二輪」）（上面「前景、輸出、退出碼」）；daemon 對任何送來的這幾種一律拒（不看 uid，規則簡單）。修完 `entry` 組驗：同一個例子 `input.txt` 內容與權限不變、CMD 讀不到 log 先前的內容（再開是 `ENXIO`），管子那個例子也開不到另一頭。
- **L1（修了）**：收 fd 的線以前一個連線一個連線處理、每個最多等 2 秒，3 條不送東西的連線就讓一個入口約 6 秒後失敗（測試量到 6.4 秒、退 125）。現在一起 `poll`、各條各有期限。
- **L2（修了）**：`.aos/entry/stdio` 被外面或 init 刪掉後，入口一律失敗到 daemon 重起；一次 `accept` 出 `EMFILE` 這條線就永遠停了。現在每秒看一次、不見了就重擺；`accept` 出錯歇 200 ms 再收。`EMFILE` 那條沒有測試（要讓 daemon 的 fd 用完）。
- **L4（修了）**：入口以前判斷「我是不是 daemon 的入口」時跟著 symlink 走：別人做一個假的夾、裡面的 `.aos/kernel/exec` 指到真的入口，入口會把它當成 daemon（呼叫者的 fd 送到假的 socket、`start` 寫到假的 `ctl`）。審查評低（呼叫者本來就跑了別人夾裡的路徑）。現在 `exec` 是 symlink 就拒，`ctl` 也要跟正在跑的入口在同一個檔案系統。
- **L5（修了，【擬】）**：入口被 SIGKILL 時 CMD 照跑、拿著呼叫者的管子，`forget -k` 說 `ProcAlive`（要先 `kill`）。現在 daemon 看著交 fd 的連線，斷了就殺。
- **L7（記著，沒改）**：同時約 16 個入口、參數要合法 UTF-8、`start` 最多 131072 位元組，見上面。
- 這一輪改的由第二輪審過（下面）。

**審查第二輪**（11-30，只讀審查，對 `d9901bfda`）：沒有高風險，沒有中風險；低風險 L-a～L-e，大多是「CMD 的 0、1、2 變成 socket」帶來的。這一輪改了 L-a、L-b、L-c、L-d、L-e（【擬】），改的還沒再審。

- **L-b（低，常會碰到；改了，【擬】）**：轉成 socket 之後 `/dev/stdin`、`/dev/stdout`、`/dev/stderr`、`/proc/self/fd/N` 開不了（`echo hi > /dev/stderr` 是 `No such device or address`，`tee /dev/stderr`、`-o /dev/stdout` 都壞）；讀的人走了（`yes | head`）是 `EPIPE`、退 1，不是 SIGPIPE、141；`lseek`、`mmap` 不一樣。改法：**轉送用普通的管子，由 daemon 開**。CMD 經 `/proc/self/fd/N` 再開這種管子，開到的只是同一條轉送的管子，碰不到呼叫者的檔或管子，所以 M1 照樣擋住，而 `/dev/stdout` 這類照用、SIGPIPE 跟一般管線一樣。為什麼要 daemon 開：daemon 分不出送來的管子是新開的還是呼叫者自己的，所以入口一律不送管子（送來的照舊拒），要轉的串流說 `pipe`，daemon 開好、自己留 proc 那頭、把另一頭交回入口（上面「`.aos/entry/stdio`」）。管子的權限設 0666：管子屬於 daemon 的 uid，uid 5 的 proc 再開自己的 `/proc/self/fd/1` 要過這一關（`entry` 組驗了 uid 5 的 `/dev/stdout`、`/dev/stdin`）；別人要碰到這條管子，得先進得了拿著它的行程的 `/proc/<PID>/fd`，所以這個權限不多給誰什麼。（審查第三輪 L5 改正：這裡原本寫「ptrace 的規矩：同 uid 或 root」，說得不對。uid 0 的 proc 都是外面的同一個使用者、沒有任何 capability，光看 uid 的 ptrace 規矩並不擋它們互開對方的 `/proc/<PID>/fd`；實際擋住的是每隻各自的 Landlock domain 的 ptrace 範圍限制（Landlock 只准 ptrace 自己 domain 裡的行程），見下面「審查第三輪」L5。）
- **M1 用管子照樣擋住（實驗，11-30，家機）**：`.aos/kernel/exec python3 probe.py < input.txt >> log.txt`（兩個檔 0600），uid 0 與 uid 5 的 proc 各一次，再用呼叫者的兩條管子各一次。CMD 對 `/proc/self/fd/0` 用 `O_WRONLY|O_TRUNC`、`O_RDWR` 再開，對 `/proc/self/fd/1` 用 `O_RDONLY`、`O_RDWR` 再開，對 `/proc/self/fd/2` 用 `O_RDONLY` 再開：**全部開得到，開到的 inode 都是 CMD 自己那三條轉送管子的**，跟呼叫者那兩條管子的 inode 不同；`input.txt` 內容、權限（0600）、mtime 都沒變；`log.txt` 先前的內容 CMD 讀不到、權限沒變；`fchmod(0／1, 0666)` uid 0 的成功、但改的是管子（`entry` 組驗了檔的權限照舊 0600），uid 5 的是 `EPERM`。CMD 往自己的 stdin 管子寫（`INJECTED`）：之後它讀 stdin 讀到「呼叫者的資料＋INJECTED」，只是塞給自己；入口不讀那條管子，不受影響；stdin 是普通檔時，還回去的量最多是入口讀了的那麼多，所以呼叫者的檔的位置不會退到入口開始讀之前（`entry` 組：從位置 3 開始、CMD 塞 100 位元組什麼都不讀，結束後位置是 3）。CMD 從自己的 stdout 管子讀（先寫 `STEAL-ME` 再從再開的那頭讀）：讀得到自己剛寫的，那段就不會到呼叫者那邊（呼叫者拿到的少了那段），等於 CMD 自己沒寫；呼叫者其他的東西碰不到。
- **L-a（低；改了）**：呼叫者的輸出檔寫不進去時（`trap '' XFSZ; ulimit -f 64; .aos/kernel/exec sh -c 'head -c 150000 /dev/zero' > lim.out`，代替 `ENOSPC`），以前入口退 0、檔只有 32768 位元組、什麼都沒說（不經入口時 `head` 會說、退 1）。現在印一行 note（串流與錯誤）、不再抄那個串流（CMD 再寫是 SIGPIPE／`EPIPE`）、CMD 退 0 時入口退 1；入口忽略 SIGXFSZ（上面「前景、輸出、退出碼」）。
- **L-c（低；改了一半）**：`>> f 2>> f`（同一個檔開兩次）以前是兩條轉送，stdout、stderr 的先後亂掉（`> f 2>&1` 是準的）。兩個都是附加、旗標一樣時現在合成一條（先後照 CMD 寫的，`entry` 組 200 對交錯的行）；不是附加的（`> f 2> f`）照舊兩條、先後不保證，寫在上面。
- **L-d（低；改了）**：`"cgroup": "off"` 時 CMD 留下一個 `setsid` 出去、每秒寫一次的孩子，入口在 CMD 結束後永遠不走（以前的 2 秒只看「沒有新東西」）。現在從 CMD 結束起總共 2 秒，之後切掉、印一行；那一刻已經在管子裡的照抄完、不設時限（上面「前景、輸出、退出碼」）。
- **L-e（低；改了）**：64 條連線在等時，入口以前印 `Connection reset by peer`／`Broken pipe`，不是 daemon 回的那句。原因：daemon 回了 `error` 就關，對方送來的那則還沒讀，Linux 讓對方讀回覆時拿到 `ECONNRESET`。現在 daemon 先把送來的收掉再關，入口遇到 `EPIPE`／`ECONNRESET` 也再讀一次回覆（`entry` 組連三次都是那句）。
- **跟 `d9901bfda` 比，沒了的不同**：`/dev/stdin`、`/dev/stdout`、`/dev/stderr`、`/proc/self/fd/N` 開不了；`yes | head` 退 1；CMD 的 0、1、2 是 socket（現在是管子，跟直接拿呼叫者的管子時一樣，只是不是呼叫者那條）。**還在的不同**：CMD 拿不到呼叫者的檔本身（`lseek`、`mmap`、`> /dev/stdout` 不清空呼叫者的檔）；stdin 是管子時入口先讀了、CMD 沒讀的那段會丟（跟 `ssh` 一樣）；stdin 是普通檔時還回去的量在沒有 cgroup、CMD 留下的孩子還在讀時不準；`> f 2> f`（不是附加）先後不保證。**新的不同**：CMD 退 0 但呼叫者那邊寫不進去時入口退 1；沒有 cgroup 時 CMD 留下的孩子最多再寫 2 秒；**直接講 `.aos/entry/stdio` 的程式**：舊的寫法（`stdio` 加 3 個 fd）照收，但檔與管子照舊要自己轉——要 daemon 開管子就用新的寫法 `stdio pipe …`，交回的那一頭自己讀寫，連線照舊要開到 proc 結束。
- 這一輪改的由第三輪審過（下面）。

**審查第三輪**（11-30，只讀審查，對 `4aa237c14`）：沒有高風險，沒有中風險。審查試過的：M1 用管子對 uid 0、uid N、`-in` 起的孩子都照樣擋住；試過的每種組合，經 `/proc/<別隻>/fd` 碰別隻的轉送管子都是 `EACCES`；stdin 還回去的量在 13 種刻意搗亂的情形都沒超過上限；4,500 個寫錯或丟下的請求之後 daemon 的 fd 數沒變；3,920 次正常的呼叫輸出逐位元組、退出碼都對；全部測試 1229 過、0 敗。低風險五條：L1～L3 改了（先寫測試、對 `4aa237c14` 都敗），L4、L5 只寫進這裡。改的還沒再審。

- **L1（低；改了）**：daemon 收到一則**長度 0、帶著 fd** 的訊息時，那些 fd 留在 daemon 裡、永遠不關。原因：`serve()` 收到長度 0 就當成「對方關了」直接關連線，沒看附帶的控制資料（SEQPACKET 收到 0 不一定是對方關了，也可能是一則空的訊息）；64 條連線在等時當場拒的那條路（`refuse()`）也一樣。審查量的：30 則各帶 8 個 fd，daemon 的 fd 從 58 變 298、不會回去。改法：每次 `recvmsg` 之後不管長度、不管有沒有截斷（`MSG_CTRUNC`：控制區太小時放得下的那幾個已經裝進 daemon 了），先把附帶的 fd 全拿出來，提早回去之前關掉。`entry` 組：30 則各帶 8 個、15 則各帶 12 個（超過控制區，截斷）、64 條在等時 15 則各帶 8 個，之後 daemon 的 fd 數回到原來的（改之前 13→253→373）。daemon 裡另一個 `recvmsg`（`spawn.cpp` 跟網路小幫手要 fd）本來就不管長度先收 fd，沒改。
- **L2（低；改了）**：`true 0>file` 不經入口退 0，經入口退 1（入口印 `reading the caller's stdin failed: Bad file descriptor`，把 CMD 的 0 改成 1，雖然 CMD 根本沒讀 stdin）。改法見上面「開反了方向的串流不轉」：入口先看開檔的方向，方向反了就交同方向的替身（`/dev/full`、`/dev/null`，daemon 照收），CMD 去讀、去寫時才拿到 `EBADF`，跟不經入口一樣；萬一讀時才拿到 `EBADF`，當成 EOF、不印、不改退出碼。這裡沒照審查建議的「stdin 一律當成馬上 EOF」：那樣 `cat 0>f` 經入口會退 0，不經入口是 `EBADF`、退 1；替身的做法兩邊一樣。`entry` 組：`true 0>f`、`cat 0>f`、`true 1<f`、`echo 1<f`、`echo >&2 2<f` 五種，經入口與直接跑退出碼一樣、入口不印東西（改之前 `true 0>f` 退 1 帶 note）。
- **L3（低；改了）**：CMD 寫了 180,000 位元組就退 0，讀的人讀得慢，入口正在抄剩下的時候收到 SIGTERM：以前退 0、呼叫者只拿到 65,536 位元組、什麼都沒說（`relay_drain` 看到訊號就停，`main` 照回 CMD 的退出碼）。現在退 128＋N、印一行（上面「退出碼」）；那一刻已經沒有要抄的就照回 CMD 的。`entry` 組：CMD 寫 120,000 位元組（daemon 的管子與呼叫者的管子各 64 KiB 裝得下，CMD 一定先結束；180,000 時入口手上那一段不一定滿，CMD 可能卡住），等它被 `forget` 之後送 SIGTERM：退 143、一行 note、輸出少了（改之前退 0、沒有 note）；不送訊號時 120,000 位元組全到、退 0。
- **L4（低；只寫明，沒改）管子的額度與記憶體算在誰頭上**：轉送的管子是 daemon 開的，管子的緩衝算在外面那個使用者的 `pipe-user-pages-soft`（這台 16384 頁＝64 MiB，整個使用者共用，不只 aos）。proc 拿著自己那一頭就能用 `F_SETPIPE_SZ` 把它放大到 `pipe-max-size`（1 MiB），三條各 1 MiB 是 768 頁，同時約 22 個存心這樣做的入口就讓這個使用者超過軟上限；超過之後這個使用者**新開的每一條管子**（包括 aos 以外的程式）都只有 2 頁（8 KiB）：變慢、不會壞（`pipe-user-pages-hard` 這台是 0＝不設）。記憶體：管子的頁算在寫的那個行程的 cgroup。stdin 管子是入口寫的，算在呼叫者的 cgroup；proc 可以用 `tee(2)` 把那些頁接到自己開的別的管子（不複製），讓它們留著、算在呼叫者頭上而不在自己的 `memory.max` 裡，上限是上面的管子額度，`forget -k` 殺掉之後就放掉。沒有一行就能擋、又不會弄壞正常用法的改法（擋 `F_SETPIPE_SZ` 要改 seccomp 的擋單，會擋到正常放大管子的程式），所以沒改。
- **L5（低；只改說明）轉送管子在 proc 之間的隔離只靠 Landlock**：uid 0 的 proc 都是外面的同一個使用者、沒有 capability，ptrace 那條「同 uid」的規矩不擋它們；擋住 A 打開 `/proc/<B 的 PID>/fd/N`（B 的轉送管子）的是每隻各自的 Landlock domain 的 ptrace 範圍限制。所以在沒有 Landlock 的核心上（`status` 會講明的舊版），uid 0 的 proc 能互開對方的轉送管子——跟 `"stdout": 路徑` 的 proc 互開對方的輸出檔是同一回事，不是入口新帶來的。上面「審查第二輪」L-b 那句原本寫「ptrace 的規矩：同 uid 或 root」，改正了。

**訊號碰上就緒的 fd（12-01，公司 WSL 補驗找到的；改了、有測試、未審；可以單獨撤）**：入口收到 SIGTERM 等轉送的訊號時可能不停。
- 現象：L3 那條（CMD 寫完 120,000 位元組退 0、送 SIGTERM 之後讀的人馬上讀）在公司 WSL 四次都退 0、120,000 位元組全到。CMD 一直寫、讀的人一直讀時，入口收到 SIGTERM 之後還繼續轉 4～550 MB、0.1～6 秒才把訊號轉給 CMD，有一次 6 秒內都沒轉。
- 原因：轉送的四個訊號平常擋著，只在 `ppoll` 裡打開。`ppoll` 因為有 fd 就緒回正數時，核心直接把原本的遮罩放回去、不跑處理函式，訊號留在 pending；下一次 `ppoll` 又馬上有 fd 就緒就又一樣。所以只要每次 `ppoll` 都有 fd 就緒（呼叫者一直讀、CMD 一直寫，或 CMD 結束後剩下的輸出一直抄得動），訊號就一直沒被處理：`relay_drain` 抄完照回 CMD 的退出碼，`wait_exit` 一直不轉給 CMD。這是 `ppoll` 在每個 Linux 上的行為（不是 6.6 才有）；家機沒碰到是時機不同。
- 改法：`relay_drain` 與 `wait_exit` 每一圈開頭（就是每次 `ppoll` 回來之後）用 `sigtimedwait`（等 0 秒）收一個 pending 的轉送訊號，當成處理函式收到的（`take_pending`）。沒有 pending 的訊號時它馬上回 `EAGAIN`、什麼都不變，所以 `ppoll` 會被訊號叫醒的那種情形（家機平常的情形）跟以前一樣。
- **只在會留下 pending 的時候收**（12-01 審查 L3，改了、整組照過【擬】）：以前每一圈都多一次 `sigtimedwait`。現在只在上一次 `ppoll` 沒回 `EINTR`（回正數，或 `relay_drain` 有時限時回 0）之後、以及每個迴圈第一圈之前收：訊號只有這時候會被留在 pending；擋著的時候（兩次 `ppoll` 之間、起動、轉送）來的，下一次 `ppoll` 一打開遮罩就會處理（回 `EINTR`），或又被它留下、它回來之後收。`relay_drain` 第一圈照收（`wait_exit` 最後一次 `ppoll` 可能留下一個），所以效果跟每圈都收一樣，只是 `ppoll` 回 `EINTR` 的那幾圈少一次系統呼叫。
- **呼叫者本來擋著的不收**（12-01 審查 L2，改了、有測試【擬】）：`ppoll` 打開的是入口起動時的原遮罩，呼叫者本來就擋著的轉送訊號（例：起入口的程式擋著 SIGTERM，遮罩跨 `exec` 帶進來）在 `ppoll` 裡也照擋、從來不轉；`take_pending` 以前用的是全部四個，會把它收走轉給 CMD。現在用四個扣掉原遮罩裡擋著的那幾個（`TAKE`），跟加 `take_pending` 以前一樣不轉。`entry` 組多 2 條：擋著 SIGTERM 起入口、CMD 先睡 1 秒再印兩行，送 SIGTERM：退 0、兩行都到、stderr 空（改之前退 143、只有一行）；同樣擋著 SIGTERM、送了之後再送 SIGINT：照轉、退 130（改之前也過，防扣過頭）。
- 測試（`entry` 組多 2 條）：測試把入口排成每次都碰上這種情形——入口用 `SCHED_IDLE`、跟測試釘在同一顆 CPU，測試讀的時候入口跑不到，送訊號後入口再跑到時，呼叫者的管子已經被讀空、`ppoll` 一定回正數。`relay_drain`：L3 同樣的跑法，要 143、note、輸出短；`wait_exit`：CMD 是釘在同一顆 CPU 的 `cat /dev/zero`，要 143、送訊號後轉的不到 1 MiB（改之後每次都是 196,608＝三個 64 KiB，本來就在管子裡的）。拿改之前的入口跑兩次，兩條都失敗（另加原本的 L3 也失敗）；改之後跑兩次都過。

**花費**（kernel-exec-1129 的 `run.py`，家機，每種 20 次的中位數，兩次）：`aos-exec R/.aos/kernel/exec STAMP` 到 exec 2.34／2.39 ms（直接寫 `ctl` 是 1.68／1.66 ms）；`aos-run STAMP --kernel R` 13.56／13.45 ms（實驗的 Python 入口 `--kernel ROOT` 是 25.08／25.44 ms）；`--kernel R/procs/live1`（`start -in`）13.12／12.94 ms。剩下的大多是 `aos-run` 自己（Python，約 11 ms）。審查第一輪、第二輪改成轉檔與管子之後的花費見「測試」那節 11-30 那兩段（起動量不出差別；第二輪改成管子後 `cat` 20 MiB 檔對檔約 7.5 ms）。

**沒做的**：背景（起了就回）的寫法；轉送 SIGTSTP、SIGWINCH 等其他訊號；`aos-run` 本身照舊是實驗那支 Python。

### 舊名 `.aos/interfaces` 與 `.aos/exec`（12-02，只留這一版、之後拿掉）

proto9 spec 12-01 定了兩個改名：宣告夾 `.aos/interfaces` 改叫 `.aos/decl`（第一節），kernel 的入口從 `.aos/exec` 搬到 `.aos/kernel/exec`（第 13～15 條；`.aos/exec` 從此不再定義）。新名是主要的；**舊名這一版還擺、還讀得到**，好讓還沒跟上的東西不會壞：

| 舊名（daemon 的目錄與每隻 `procs/<名>/` 都有） | 怎麼擺 |
|---|---|
| `.aos/interfaces` | 指到 `decl` 的 symlink（相對路徑，外面經 `/proc/<PID>/cwd`、init 經 `/aos` 都走得到），經它讀到的跟 `.aos/decl` 一模一樣 |
| `.aos/exec` | 入口的另一個節點，跟 `.aos/kernel/exec` 共用同一份記憶體（`add_file` 同一個 `shared_ptr`），不是 symlink（入口不從 symlink 跑，審查 L4）；從這裡跑，入口認得出自己在舊位置（上一層的 `.aos` 就是它所在的夾），照舊找 `ctl` |

以前的 `aos/exec/path`（內容 `.aos/exec`，「入口在哪」的宣告，完全體規劃第四節第 1 條）**拿掉了、不搬到 `decl`**：spec 第 15 條附註說舊第 15 條跟著入口搬到 `.aos/kernel/` 不再適用，有 `.aos/kernel` 就是 kernel、入口固定在 `.aos/kernel/exec`；唯一會讀它的是擱著的 aos-run（[aos-run-1130](../../experiments/aos-run-1130/README.md)、[kernel-exec-1129](../../experiments/kernel-exec-1129/README.md)），新的 aos-run 沒有這個宣告就用預設 `.aos/kernel/exec`；還沒跟上的舊 aos-run 經舊名讀不到它，就用它自己的預設 `.aos/exec`，那裡這一版也還在，結果一樣。

**之後拿掉要改的地方**（都在這個夾）：

- `src/entry.hpp`：`OLD_DECL`、`OLD_EXEC` 兩個常數，與 `ROOT_DESCRIPTION`、`PROC_DESCRIPTION` 最後講舊名的那句。
- `src/daemon.cpp`：兩處 `add_symlink(… OLD_DECL, "decl")`（daemon 的目錄、`make_proc_nodes`）。
- `src/entry.cpp`：`entry_nodes`、`entry_proc_nodes` 裡兩處 `add_file(… OLD_EXEC …)`。
- `entry/entry.c`：`above_kernel_dir` 裡「the old place K/.aos/exec」那一段（拿掉後只認 `K/.aos/kernel`）；檔頭講舊名的那幾句。
- `src/main.cpp`：說明裡「Old names, this version only」那兩行。
- `tests/run.py`：`iface` 組的 `.aos` 清單（拿掉 `exec`、`interfaces`）、舊名 symlink 那條、每隻 `procs/<名>/.aos` 那條、init 經舊名讀那條；`entry` 組的「the old name .aos/exec」與「the old names still work」兩條。
- 這份 README：上面的表、這一節、`.aos/` 一覽表裡舊名那一列。

### bind 來源卡住時（使用者 11-26 定，daemon職責「實作時定的」第 37 條）

- 起 proc 的子行程（拿 bind 來源、組天空、exec）與跑的時候掛、卸的幫手，都可能卡在一個不回應的檔案系統上（卡住的 FUSE、WSL 的 `/mnt/c`、NFS）。請求一旦送到 FUSE 伺服器手上，Linux 要等它回來才讓那個行程死，**SIGKILL 也沒用**（行程停在 `D`）。
- 以前：主執行緒 10 秒逾時後送 SIGKILL，再用會一直等的 `waitpid` 等它——主執行緒就跟著卡死（不收屍、不處理 `ctl`、不理 SIGTERM）。
- 現在：逾時（或其他失敗）送 SIGKILL 之後**最多等 0.5 秒【擬】**（WNOHANG 輪詢，monotonic；平常死得掉的當場收掉），還沒走就**直接回失敗**，stderr 記 `start sb: pid 6 did not exit 0.5 s after SIGKILL (stuck in the kernel?); not waiting for it, the main loop reaps it when it goes`。那個 PID 留給主循環平常的收屍：`reap_all` 收到不認得的 PID 就略過（`stuck` 組驗了：放開後兩隻卡住的都被收掉、沒有殭屍）。幫手正常寫完結束時也一樣最多等 1 秒、不無限等。
- 它的 cgroup 夾：先照樣刪；子行程還在夾裡（已經進了 cgroup 才卡住，例如卡在 exec）刪不掉時記一筆（`cgroup p-sx-3 not removed yet (its process has not gone); will retry`），主循環每圈再試（有等著的夾時 poll 每秒醒一次），刪掉時記 `removed cgroup p-sx-3 (left over from a failed start)`；daemon 結束時也會再刪一次。卡在進 cgroup 之前（拿 bind 來源時）的夾是空的，當場就刪掉。
- 寫 `ctl` 的人：`start` 拿到 `EIO`、`Timeout building the ns took more than 10 s`（卡在拿來源、組天空）或 `Timeout exec took more than 10 s`（卡在 exec）；`mount` 拿到 `EIO`、`MountFailed Timeout mount took more than 10 s`。這 10 秒裡主執行緒照舊在等（其他 `start` 排著、SIGTERM 晚一點處理），之後馬上回來做事。
- 卡住的行程放開（FUSE 伺服器回答或死掉）之前一直在：daemon 收到 SIGTERM 時照舊 `kill(-1, SIGKILL)`、最多等 5 秒就結束，但 **Linux 要等 PID namespace 裡卡住的行程都走了，daemon 這個行程才真的消失**（起動那一層會一直等到那時）。這版沒處理（要處理得去中止那個 FUSE 連線，daemon 不知道是哪個）。
- 實測（`stuck` 組；測試自己起一支故意不回答的 FUSE：`toys.py stuckfuse`，用 `fusermount3` 掛、回答 `INIT`、`GETATTR`，名字以 `stuck` 開頭的 `LOOKUP` 讀了不回）：bind 來源在它上面的 `start` 10.5 秒回 `EIO Timeout building the ns`、FUSE 收到那個 lookup、子行程在 SIGKILL 之後仍是 `D`、daemon 當場讀得到 `status`、另一個 `start` 0.05 秒就 done、cgroup 夾當場刪掉；程式在 FUSE 上的 `start` 10.5 秒回 `EIO Timeout exec`、子行程 `D`、cgroup 夾留著等之後刪；`ctl mount` 來源在 FUSE 上 10.5 秒回 `EIO MountFailed Timeout`、幫手 `D`、`ctl` 照用；殺掉 FUSE 伺服器後三隻都走、被收掉（`/proc/<PID>` 不見）、留著的 cgroup 夾刪掉、daemon 收 SIGTERM 以 0 結束。
- 測試的 FUSE 伺服器要開 `FUSE_PARALLEL_DIROPS`：不然同一個夾的 lookup 一次一個，第二個卡在核心裡等第一個，FUSE 收不到。

### IPC namespace（11-27，最小方案第 5 節第 8 條【擬：每隻都開、不做開關】）

- 每隻 proc（**含 init**、`net host` 的也一樣）起的時候都開自己一份 IPC namespace：子行程 `unshare(CLONE_NEWNS)` 之後馬上 `unshare(CLONE_NEWIPC)`（還在 daemon 的 user namespace 裡、caps 還在時做；新的這份屬於 daemon 的 user namespace）。沒有設定鍵、關不掉。
- 管到的：**SysV 共享記憶體（`shmget`）、號誌（`semget`）、訊息佇列（`msgget`）與 POSIX mqueue（`mq_open`）**。每隻只看得到自己這份：外面建的它看不到、它建的外面看不到、兄弟之間也互相看不到（兩隻用同一個 key 各建各的）。那隻的最後一個行程走了，它那份裡的東西跟著消失。
- 沒管到的：POSIX 共享記憶體（`shm_open`）其實是 `/dev/shm` 底下的檔，歸天空管——天空沒放 `/dev/shm` 就沒有（預設的 `dev` 沒有）；放了一塊自己的 `tmpfs` 就是自己的；bind 外面的 `/dev/shm` 進來就共用外面的。
- 為什麼開：11-27 [channels-1127](../../experiments/channels-1127/README.md) 實測，沒開時 SysV 與 mqueue「proc→外面、proc→兄弟、外面→proc」三個方向全通，「除了檔案沒有別的路」不成立。代價：兄弟之間也不能用 SysV IPC 共用東西，要共用就經 kernel 給的路（檔案、socket）。
- 天空裡沒有掛 `/dev/mqueue`（`ls` 不到 mqueue；`mq_open` 照用，核心自己有一份內部的掛載）。
- `locks` 檔多一行 `ipc: own ipc namespace (SysV shm, semaphores, message queues and POSIX mqueues are its own)`。
- `ipc` 組驗了（家機 6.18）：外面先建 shm、sem、msg、mqueue；init 看不到外面的；a 在自己那份建四樣、讀得回來，看不到外面的四樣，`/proc/sysvipc` 只列自己的三個 key；b 用跟 a 一樣的 key 與 mqueue 名字加 `IPC_EXCL`／`O_EXCL` 建，四樣都成功、讀回的是自己的；外面看不到 a、b 建的（`/proc/sysvipc`、`/dev/mqueue` 也沒有）；後起的 c 看不到 a、b 的；`net host` 的 h 也看不到外面的；main、a、b、c、h 與外面是六個不同的 `ns/ipc`；daemon 結束後外面沒有留下任何一個。

### 網路（`net`，使用者 11-26 定）

- 每隻 proc（含 init）的設定 `net`：`"none"`（預設）或 `"host"`。`locks` 檔多一行：`net: none (own netns, loopback only)` 或 `net: host (the daemon's network namespace)`。
- `none` 怎麼做：子行程在 daemon 的 user namespace 裡（還有全部 caps 時）`unshare(CLONE_NEWNET)`，新的 network namespace 屬於這個 user namespace，所以用一個 `AF_INET` socket 的 `ioctl(SIOCGIFFLAGS／SIOCSIFFLAGS)` 把 lo 設成 UP（要 CAP_NET_ADMIN，之後才丟 caps）；lo 打開時核心自己加上 `127.0.0.1/8` 與 `::1`。不用外面的 `ip`。
- 實測（`net` 組）：`none` 的 proc 連外面那層 `127.0.0.1` 上聽著的 TCP port 是 `ECONNREFUSED`（它自己的 lo 上沒人聽）、自己的 `127.0.0.1` bind／connect／收發可以、`/proc/net/dev` 只有 `lo`、`/proc/<PID>/ns/net` 跟外面不同；`host` 的連得到外面那個 port、介面跟外面一樣、`ns/net` 跟外面同一個。init 預設也是 `none`；寫 `"host"` 就跟 daemon 同一個。
- daemon 自己一直在外面的 network namespace（它不開新的）；`ctl` 的 `mount`／`umount` 不碰網路。

#### 向網路 proc 要網路（`"net": {"proc": 名字}`，使用者 11-29 第 4 題甲）

- 設定寫 `"net": {"proc": "X"}`（可加 `"socket": 路徑`，預設 `/run/aos-net/ctl`，是 X 天空裡的路徑）：這隻要一個**自己的** network namespace，由**網路 proc** X 開好交過來（不是跟別隻共用一份）。init 不能這樣寫（daemon 起不來，`ConfigBad`）；X 不能是 init、uid 要 ≥ 1、設定要寫 `"role": "net"`（審查 F3，見下面；沒寫的 `ConfigBad X has no "role": "net" in its config, so it cannot be a net proc`，daemon 不連它的 socket）、要活著（死了的回 `NetProcDead`、不在的 `ProcUnknown`）；這隻的 uid 不能跟 X 一樣（同 uid＝它會是 X 那個 user namespace 的擁有者，對拿到的 netns 有全部 caps）。`start -in` 起的不能寫（照舊跟 PARENT 的網路走），也不能在網路 proc 的包裡起。
- 怎麼要：起這隻的子行程（還在 daemon 的 user namespace、還有全部 caps）經 X 的 `/proc/<PID>/root` 找那個 socket（`openat2 RESOLVE_IN_ROOT`，X 天空裡的 symlink 帶不出去；最後一段 `O_NOFOLLOW` 開、要真的是 socket，再經 `/proc/self/fd/N` connect 那個 inode——名字直接 connect 的話，最後一段是 symlink 時會照起動那一層的根解、連到外面的 socket），連上、送一行 `attach <名字> <PID>`，等 `ok` 加一個 fd（SCM_RIGHTS）或 `err <原因>`；收送各最多 **5 秒**（整個起動照舊 10 秒）。fd 要過四關才 `setns`：是 network namespace；屬於的 user namespace 的上一層是 daemon 的；那個 user namespace 的擁有者是 X 的 uid；不是 X 自己現在那份。進去後打開 lo，接著照常組天空、上鎖。哪一關不過、X 回 `err`、不回答，`start` 都是 `EIO`（`StartFailed net proc X …`），不留 `procs/<名>/`。
- X 那邊要做的：自己開一個 user namespace（只對應自己的 uid：`0 N 1`）＋network namespace，每次 `attach` 再開一個新的 network namespace（在它的 user namespace 底下）、接好網路，把 fd 送回來。之後 X 對那份 netns 有全部 caps（它本來就管這隻的網路）；這隻自己沒有。
- **X 死了**：它開的外層 netns 跟著沒了，接過去的 veth 也沒了，這隻**照跑、只是沒網路**（fail closed）；要不要重起、重接，init 決定。daemon 不自己重接。
- **網路 proc 自己的設定要寫 `"role": "net"`**（審查 F3，使用者 11-29「scoped 的 Landlock 只給網路 proc」）：`role` 只有這一種值（別的值、不是字串都 `ConfigBad role must be "net" …`）。寫了的：uid 要 ≥ 1（`ConfigBad "role": "net" needs a uid of 1 or more`）、不能是 init（init 一定是 uid 0，所以寫了 daemon 起不來：`ConfigBad "role": "net" needs a uid of 1 or more`；起 init 時 daemon 再擋一次）、不能用 `start -in` 起（`ConfigBad a net proc ("role": "net") cannot be started inside another`）、也不能當 `start -in` 的 PARENT（`ConfigBad X is a net proc ("role": "net"); procs cannot be started inside it`，有沒有 `scoped` 都一樣）。`role` 本身不放寬任何鎖：只寫 `role` 的 proc，`locks` 跟普通 proc 一字不差（`netproc` 組驗了）。起它的照舊只有外面與 init（普通 proc 沒有 `ctl`）。
- 網路 proc 要的兩樣（只有寫了才有，普通 proc 不變；**都要先有 `"role": "net"`**）：
  - **`locks.landlock: "scoped"`**：Landlock domain 不管檔案系統（只管訊號與 abstract socket；要 ABI 6，舊的回 `LandlockUnavailable`），所以它能在**自己開的** namespace 裡 mount（pasta 要）；只給寫了 `"role": "net"` 的（沒寫的 `ConfigBad locks.landlock "scoped" is only for a net proc ("role": "net" in its config)`），所以 uid ≥ 1、不是 init、不在包裡也跟著成立。照舊讀不到 init 與旁邊 proc 的 `/proc/<PID>/root`、送不了訊號給 init（Landlock 的 ptrace 與 signal 限制跟檔案系統無關）。`locks` 第一行寫 `landlock: own domain (ABI N), scoped (net proc): no fs access handled, so it may mount inside namespaces it makes; …`。
  - **`{"type": "dev", "dst": "/dev", "tun": true}`**：`/dev` 多一個 `net/tun`（從外面 bind、不設 nodev）；只給 `"role": "net"` 而且 `locks.landlock: "scoped"` 的（沒有 role 的 `ConfigBad dev "tun" is only for a net proc ("role": "net" in its config, …)`，有 role 沒有 scoped 的 `ConfigBad dev "tun" is only for a proc with locks.landlock "scoped"`）；`locks` 多一行 `dev: /dev/net/tun (net proc)`。包裡重放 PARENT 的 `/dev` 時不帶 tun。
- 這隻的 `locks` 寫 `net: own netns from net proc X (asked at /run/aos-net/ctl in its ns)`。
- **11-29 審查之後加的**（`netrev` 組）：
  - **在它包裡起的也不能跟 X 同 uid**（F1）：`start -in` 起的跟這隻在同一份 netns，uid 跟 X 一樣就擁有那份 netns 的 user namespace、對它有全部 caps。daemon 記著每隻拿網路的是哪個網路 proc、它的 uid；`start -in` 時沿著包一層一層往上查，碰到就 `EIO ConfigBad uid N is the uid of net proc X (whose network namespace C uses, and a proc started inside P shares; it would own it)`。以前只查拿網路的那隻自己。
  - **連到的 socket 要是 X 的**（F4）：connect 之後看 `SO_PEERCRED`，聽的那邊的 uid（照 daemon 這層算）不是 X 的 uid 就什麼都不送，`StartFailed net proc X: PATH in its ns is held by uid N, not the net proc's uid (M); nothing sent`。以前 `socket` 寫成 X 天空裡看得到的別的 socket（例：使用者 bind 進去的、自己的 0600 socket）就會連過去、送 `attach`。找 socket 的 `openat2` 也多了 `RESOLVE_NO_MAGICLINKS`（`/proc/<PID>/fd/N` 這種連結不准經過；`openat2_in` 是共用的，組天空時找路徑也一起收緊）。沒做：「聽的行程在 X 的 cgroup 裡」這條（同 uid 已經夠擋使用者的 socket；X 同 uid 的別隻 proc 開的 socket 擋不到，見【擬】）。
  - **第四關讀不到 X 自己那份就不算過**（F6）：以前讀 `/proc/<X 的 PID>/ns/net` 失敗時當成「不是它自己那份」放過。實測 X 把自己設成不可 dump 時 daemon 照樣讀得到（`netrev` 那條改之前也過），所以這條是照程式改、沒有重現。
  - **收到的 fd 先確認是 nsfs 的檔才下 ioctl**（F7，`fstatfs` 的 `f_type` 要是 `NSFS_MAGIC`；別種檔的同號 ioctl 不知道會做什麼）；X 回的 `err` 原因只留**可印的 ASCII**（別的換成 `?`，最多 200 字），因為這段會進 `status` 的 `aos_ctl_error`。以前非 ASCII 的位元組照抄，`status` 就不是合法的 UTF-8（測試讀它時直接出錯）。
- **不回答的網路 proc 會讓 daemon 停一下**（F5，照記不改）：問網路 proc 是在起動的子行程裡等、但主執行緒在等那個子行程，收送各最多 5 秒，所以 X 不回答時**每一次 `start` 拿它網路的，主執行緒就停約 5 秒**（這段時間別的 `start`、`kill`、收屍都排著；`netproc` 組量的 5.0～5.1 秒）。壞掉或故意不回的網路 proc 能這樣拖慢 daemon，但拖不過 10 秒的起動逾時，也不影響已經起來的。
- **誰能寫 `scoped`**（F3，11-29 收緊）：以前 init 以外、uid ≥ 1、不在包裡的**任何設定**加一個鍵就拿得到 `scoped`（與 tun）。現在要設定**明寫自己是網路 proc**（`"role": "net"`，見上面），而且別人的 `net {"proc": X}` 也只認有這個 role 的 X。起 proc 的照舊是外面或 init，所以「誰是網路 proc」還是由叫 `start` 的人決定，只是不會因為設定多寫一個 `locks` 的值就悄悄拿到。`scoped` 放寬的是什麼（照舊）：這隻的 Landlock 不管檔案系統，它能在**自己開的** user＋mount（＋network）namespace 裡 `mount`／`umount`／`move_mount`／`pivot_root`，也就是**整個核心的掛載介面**（tmpfs、proc、overlay、bind、`mount_setattr`…）都對它開著；檔案的讀寫照舊只看 uid 與 daemon 給的天空（唯讀的 bind、唯讀的根在它自己的 namespace 裡被 Linux 鎖住、清不掉）。核心掛載程式有洞時，`scoped` 的比普通 proc 多曝露這一塊。
- 實測（`netproc` 組，用假的網路 proc `toys.py netproc`：`ip`、`unshare`、`nsenter` 接 veth，不用 pasta）：見下面測試表。
- mini 的 net kernel 換成真的網路 proc（pasta）**還沒做**：這台沒有 pasta。

### `procs/<名>/`：真的夾（使用者 11-26 定，「實作時定的」第 4 條）

- 表是「名字 → 那隻」。`start` 成功時建 `procs/<名>/` 與底下每個檔；`forget`（與 init 重起時的舊那筆）用 aos-procfs 的 `remove_tree` 連同底下整個拿掉。以前的 `slots/<i>/`＋symlink 拿掉了。
- 每個檔的內容由那隻自己的記錄產生（檔抓著那隻記錄的 `shared_ptr`）；夾拿掉時跟著放。
- 「表」與「目錄」一起改（一把只在放上表、拿掉時拿的鎖）：主執行緒的 `start`、init 重起，跟做事的線的 `forget` 不會交錯。回答的線不拿這把鎖，所以拿著它叫 `remove_tree`（要跟核心講話）不會卡住回答的線。
- `forget` 只拿它看過、確定死掉的那一筆：中間 init 剛好被重起成同名的新一隻，就不動新的那隻。
- 拿掉之後：寫入一回來，`procs/<名>` 就走不到（核心的快取也丟了）；同名馬上再起，看到的是新的；拿掉前已經開著的檔照舊讀得到開檔那刻的內容（`dirs` 組驗了）。

### cgroup

- `--cgroup auto`：先用 `systemctl --user show -p Version` 確認有 systemd --user，再 `systemd-run --user --scope --quiet --collect -p Delegate=yes --unit=aos-daemon-<PID> -- 自己 參數…` 重跑自己（PID 不變）。
- 在 scope 裡：起動那一層把自己搬進 `scope/daemon/`（cgroup v2 規定開了 controller 的夾不能直接放行程），再把 `cgroup.controllers` 列的都寫進 `cgroup.subtree_control`（這台有 cpu、memory、pids 等）。每隻 proc 一個 `scope/p-<名>-<流水號>/`。
- **每隻的夾都是同一個樣子**（11-29，為了 `start -in`）：夾 P＝`p-<名>-<流水號>` 寫上限（`locks.cgroup`）、本身不放行程；行程放在 **`P/self/`**；P 有的 controller 全寫進 `P/cgroup.subtree_control` 開給底下。在它包裡起的開在 **`P/p-<名>-<流水號>/`**，同一個樣子（所以可以一層一層疊）。為什麼不讓行程直接住在 P：cgroup v2 規定**有行程的夾不能把 memory、io 這類 controller 開給底下**（「no internal processes」），行程住在 P 就沒辦法在 P 底下開一個有上限的夾。P 的上限管 P 底下全部（它自己的 `self/` 與包裡每一隻），所以 `memory.max`、`pids.max` 是整個包一起算；包裡那隻自己的上限再加在它自己的夾上，兩層都算（取緊的）。`procs/<名>/cgroup` 照舊指 P（`cgroup.freeze` 凍住整個包、`cgroup.kill` 殺整個包）；**看它的行程要讀 `cgroup/self/cgroup.procs`**（P 本身的 `cgroup.procs` 是空的）。`/proc/<PID>/cgroup` 是 `…/p-<名>-<N>/self`。開不了某個 controller 不算起不來（記一行 log，之後在包裡寫那種上限時才 `CgroupLimitFailed`）。
- 刪夾一律由深到淺（`self/`、包裡的夾先刪）：`forget`、init 重起前、起不來時、daemon 結束前、起動那一層收尾都一樣。
- 收尾：daemon 結束前刪它開的 `p-*`（連同底下）；起動那一層再刪一次漏的（連同底下）、關掉 controller、搬回 scope、刪 `daemon/`，scope 由 systemd 收。起動那一層被 `kill -9` 時 systemd 也會整個收掉（測試驗了）；`on_parent_death stay` 時 scope 留到 daemon 結束、裡面空了才由 systemd 整個收（見上面「起動那一層死了」）。
- **關 controller 一次寫完【擬】（11-30）**：起動那一層收尾關 controller 時，原本一個一個寫 `-pids`、`-memory`、`-cpu`。核心每次寫 `cgroup.subtree_control` 前都先等上一次關掉的 controller 在 `daemon/` 裡收完（要過一輪 RCU），所以一個一個寫要多等兩三輪：daemon 走了以後起動那一層還要 50～180 ms 才結束（整個起停的時間大多花在這裡；`--cgroup off` 時約 6 ms）。現在改成一次寫 `-pids -memory -cpu`（照開的倒過來），寫不成才照舊一個一個寫；結束時留下的樣子、訊息、退出碼不變。量到的：剛起過 proc 就停時，daemon 走了到起動那一層結束 0～1 ms（原本 40～165 ms）；閒了一陣子才停時多等核心一輪 RCU，約 20～40 ms（原本 130～200 ms）。刪 `p-*` 的重試（每 20 ms 一次，最多 100 次）沒改：量到的都是第一次就刪掉（daemon 被收屍時裡面的行程都已經走了）。`forget -k`、init 重起前等 cgroup 空的迴圈（每 10 ms 查一次）沒改。改了、有測試（`teardown` 組）、審過一輪（fable 只讀，11-30：沒有高、也沒有中風險——核心對一次寫是全做或全不做、順序無關，實測過；一次寫不成的只有「子夾自己還開著 controller」這種，退回一個一個寫後留下的樣子跟舊程式一樣；舊新兩版在三種 `--cgroup PATH` 情況下退出碼、stderr、留下的夾都相同；同一個路徑停了馬上再起 5 次都成。兩個低風險都在測試上：門檻 20 ms 太貼近「閒 50 ms 以上才停」時的 20～35 ms，改成 50 ms；沒看到 daemon 先走時原本記 0 ms，改成從送訊號算起。低風險改了、未再審）。
- 沒有 systemd --user：`status` 寫 `cgroup: off (原因)`，設定給了 `locks.cgroup` 就拒，其餘照常。
- **`--cgroup PATH`／`"cgroup": "/path"`**（為了疊 daemon 加的【擬】）：用一個已經交給自己的 cgroup v2 夾（例：外面那層給的、systemd 的 `Delegate=yes`），不經 `systemd-run`、不看名字。路徑先 `realpath`（`status` 的 `cgroup` 寫解開的）；要有 `cgroup.procs`、`cgroup.subtree_control` 可寫；之後跟 scope 一樣：起動那一層搬進 `PATH/daemon/`、把 `cgroup.controllers` 列的都開給底下、每隻一個 `PATH/p-<名>-<流水號>/`、收尾刪掉。路徑不在、不是可管的 cgroup 夾、搬不進去：**起不來（退出碼 2）**（明講要用的夾用不了，不悄悄變 `off`）；相對路徑拒（退出碼 2）。`--cgroup auto`／`off` 蓋過檔裡的路徑，`--cgroup PATH` 蓋過檔裡的 `auto`／`off`。

### 在另一隻的包裡起（`start -in`，使用者 11-29 第 5 題甲）

> **第三次審查（11-29，fable 只讀 `b99e666f4`）：沒有高風險。** `start -in` 與 `net {proc}` 沒有中、高風險；剩下的 `ctl mount`／`umount` M1～M3（今天以前就有的程式）已在 `d236481f1` 修掉並審過，見「`ctl mount`／`umount` 只進 daemon 開的那份」；當時列的是：M1（中，uid 0 的 proc 可以趁 `ctl mount` 暫時拿掉根的唯讀時一直開著寫入，讓根恢復唯讀失敗、從此可寫，`spawn.cpp:1364` 沒檢查回傳）、M2（中，`ctl umount` 的路徑中段會跟著 proc 放的 symlink，卸到別的掛載）、M3（低～中，`ctl mount` 建掛載點時用 daemon 的權限跟著 proc 的 symlink 建空夾／空檔）、L1～L3（低）。都要管理者下 `ctl mount`／`umount` 才會觸發。**M1～M3 修了、等審查**（見「`ctl mount`／`umount` 只進 daemon 開的那份」開頭那段）。細節：[thinking pack實驗-1129 第 14.3 節](../../../proto8/thinking/2026-11/29/pack實驗-1129.md#143-第三次審查fable只讀-b99e666f4沒有高風險)。下面是第二次審查那一輪改了哪些（N1～N5，已過第三次審查）。

> 第二次審查（11-29，審 2b1631ab6）找到 N1（高）、N2（中）、N3～N4（低）、N5（小事），下面是這一輪改了哪些；改完的程式過了第三次審查。細節：[thinking pack實驗-1129 第 14.2 節](../../../proto8/thinking/2026-11/29/pack實驗-1129.md#142-第二次審查fable只讀-2b1631ab6一個新的高風險)。
>
> 第二次審查的 N1～N5 這一輪做了什麼（`inpacksec` 組新加 13 條、`livens` 1 條；先寫測試、對改之前的程式跑）：
> - **N1（高）PARENT 開自己的 user namespace 再 `chroot`，daemon 照 `/proc/<PID>/root` 把那裡當它的根**：a299b44a5（審查 F2 的修補）已經擋掉前提——PARENT 的主行程不在 daemon 的 user namespace 就不起，而 `chroot` 一定要先開自己的 user namespace。新測試（uid 1 的 PARENT `unshare(CLONE_NEWUSER)` 後 `chroot` 到自己可寫、底下有遮罩、天空裡有 `/proc` 的 bind；另一隻只開 user namespace）在 a299b44a5 上就是兩隻都 `EIO StartFailed … user namespace that is not the daemon's`、不留結果、bind 裡沒多東西；在 2b1631ab6 上只開 user namespace 那隻照起。這一輪再照審查建議加四道：(1) 不用 `/proc/<PID>/root`，`setns` 進 PARENT 的 mount namespace 後的 `/` 就是根；(2) mount namespace 的身分（起 PARENT 時量的）在起 child 的子行程裡、做任何事之前先對；(3) 根要是 daemon 給 PARENT 組的那塊：tmpfs、唯讀、掛載 id 跟 PARENT 起動時量的一樣、mountinfo 裡在 `/`，不然 `StartFailed the root of PARENT's ns is not the read-only tmpfs the daemon made for it`；(4) 根上的每個掛載改成 `openat2(RESOLVE_IN_ROOT | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS)` 開、確認開到的就是 mountinfo 那一筆（或疊在它上面同一位置的），再從 fd `open_tree`；(5) 抄 PARENT 根那塊 tmpfs 最多 4096 個條目，超過就不起（`StartFailed copy the parent's root: it holds more than 4096 entries …`）。(1)、(3)、(4) 在前提被擋住時碰不到，所以沒有能從外面觸發的測試，只驗了正常的 `start -in` 都過這幾道。
> - **N2（中）`ctl mount`／`umount` 照 `/proc/<PID>/root`**：同樣已被 a299b44a5 擋住；這一輪也改成 `setns` 後的 `/`、再對根的掛載 id（見「`ctl mount`／`umount` 只進 daemon 開的那份」）。
> - **N3（低）`stdout`／`stderr` 是 PARENT 放的 FIFO 時卡到 10 秒逾時**：改成先 `O_PATH` 開（不真的打開），確認是一般的檔、不在 proc、sysfs、cgroup、FUSE 上，再經 `/proc/self/fd` 照同一個 inode 開來寫；沒有才建（`O_EXCL | O_NONBLOCK | O_NOCTTY`）。測試：改之前 10.0 秒逾時，改之後當場 `StartFailed … is not a plain file`。
> - **N4（低）child 的掛載點跟著 symlink 走、用 daemon 的權限建**：`start -in` 時建 child 的掛載點一段 symlink 都不准經過（`StartFailed mount point … (a symlink is on the way; give the real path)`）；要建夾、空檔或 child 設定裡的 symlink 時，在從 PARENT 拿來的掛載上用 PARENT 的 uid 建（PARENT 自己建不了的就 `Permission denied`），只有在 daemon 這次新開的（child 的根、tmpfs、`proc`、`dev`、蓋在 PARENT tmpfs 上的那塊）才用 daemon 的權限。測試：PARENT 在可寫的 `/work` 放 `dl -> sub`、child 掛在 `/work/dl/x`，改之前起得來、外面的 `proj/sub/x` 被建出來；uid 1 的 PARENT、child 掛在 uid 1 寫不了的夾裡，改之前 daemon 替它建了（child 的 symlink 條目放在那裡也一樣）。
> - **N5（小事）**：`setfsgid` 也確認換到了（以前只查 `setfsuid`）；child 進的 PARENT 的 network namespace 要是 PARENT 起動時量的那份（不一樣就 `StartFailed … not the one it started with`；前提同樣被 a299b44a5 擋住，沒有測試）。

> **第一次審查（11-29，審 7557211f2）的 6 條**（`inpacksec` 組 18 條，改之前 10 條失敗；這段說的是第一次的）：以前 child 的天空是照 PARENT 的設定與掛載表的**路徑字串**重放，PARENT 能靠子掛載、可寫處的 symlink、改資料夾名字、掛載的先後、外面後來掛的，讓 child 拿到 PARENT 自己沒有的（例：PARENT 唯讀的 `.git` 在 child 裡可寫、PARENT 用 tmpfs 遮住的東西 child 看得到）。現在改成**進 PARENT 的 mount namespace、照它「現在真的」那棵掛載樹複製**，所以遮罩、唯讀的子掛載都在它們真的在的地方。審查的 8 條：1～5 修了；6（stdout／stderr 寫到 PARENT 外面、加 PARENT 沒有的 `proc`／`dev`）修了；7、8 是限制，寫在下面。細節：[thinking pack實驗-1129 第 14 節](../../../proto8/thinking/2026-11/29/pack實驗-1129.md#14-第-1-題甲start--in做完與審查結果)。

`start -in PARENT CONFIG_PATH`：在跑著的 PARENT 的「包」裡起一隻（下面叫 child）。使用者 11-29 經 main「先照推薦」定的：殺 PARENT 連包裡一起殺、PARENT 死了包裡的跟著走、child 設定裡的路徑是 PARENT 天空裡的路徑、uid 要跟 PARENT 一樣（或 PARENT 是 uid 0）、先只給 init 與外面叫（普通 proc 本來就沒有 `ctl`，不用另外擋）。`inpack` 組驗了下面每一條。

- **天空＝PARENT 那棵掛載樹的複本＋child 自己的**（daemon 起 child 時組，之後不跟著 PARENT 變）：
  - 起 child 的子行程（還有 daemon 的權限）先 `setns` 進 PARENT 的 mount namespace（進去後的 `/` 就是 PARENT 的根，先對過是 daemon 組的那塊，見上面 N1）：根那塊 tmpfs（唯讀）不帶掛載複製一份（最多 4096 個條目）、把裡面的夾、空檔、symlink 抄進 child 自己的新根（所以 `root_size` 照 child 的設定）；根上的每個掛載用 `open_tree(OPEN_TREE_CLONE | AT_RECURSIVE)` **連底下的一起複製**，掛回同一個位置。每個掛載自己的旗標照留（唯讀的還是唯讀、nosuid、nodev 照舊），只把傳播改 private。PARENT 怎麼改名、在哪放 symlink、掛載誰蓋誰，複本都跟 PARENT 當下看到的一樣（遮罩跟著它真的那個夾走）。PARENT 的天空是 private 的，外面在 PARENT 起來之後才掛的進不了 PARENT，也就進不了 child。
  - 複製完整理兩件事：**daemon 的目錄（aos-procfs）與 cgroup 夾卸掉**（照裝置號認，不照路徑；留下的空夾在根上就拿掉）：init 的 child 沒有 `/aos`、`/cgroup`、`AOS_ROOT`。**PARENT 自己的每塊可寫 tmpfs 上面蓋一塊新的空 tmpfs**（大小跟 PARENT 那塊一樣；內容不分給 child，例 PARENT 的 `/tmp` 裡的東西 child 看不到）——PARENT 那塊照樣墊在底下，因為它可能是一個遮罩（例 pack 的 `--hide`）。外面 bind 進來、剛好是 tmpfs 的夾（例外面 `/tmp` 底下的夾）不算，照原樣。蓋了新的，PARENT 在那塊 tmpfs 底下掛的東西 child 也看不到（只會少給）。
  - child 自己的條目接在後面。bind 的 `src`（與 `beneath`）、overlay 的 `lower`、**`stdout`、`stderr`** 都是 **PARENT 天空裡的路徑**，同樣在 PARENT 的 mount namespace 裡、從它的根往下開：**一段 symlink 都不准經過**（`openat2` 的 `RESOLVE_IN_ROOT | RESOLVE_NO_SYMLINKS | RESOLVE_NO_MAGICLINKS`；經過的 `EIO StartFailed … (a symlink is on the way; give the real path)`）。bind 也**連底下的掛載一起複製**（PARENT 在 `/work` 底下唯讀的 `.git`、遮住的夾，經 `src: /work` 拿到的照樣唯讀、遮著），複製來的也照上一條整理；要 `rw` 時那裡在 PARENT 要是可寫的（不然 `StartFailed … is read-only in PARENT's ns`）。overlay 看不到下層夾底下的掛載（會露出被蓋住的），所以**下層所在的那個掛載底下有別的掛載就不收**（`StartFailed overlay lower … (an overlay would show what it covers); bind it instead`）；FUSE 照舊不收。
  - 開這些路徑時**用 PARENT 的 uid 算權限**：fsuid／fsgid 換成它的，effective 的 cap 只留複製掛載要的 `SYS_ADMIN` 與 `SYS_CHROOT`（`DAC_OVERRIDE`、`SYS_PTRACE` 這些拿掉）——PARENT 自己進不去、寫不了的地方，daemon 不替它的 child 進、寫。`stdout`、`stderr` 用 PARENT 的 uid 建、開（先 `O_PATH` 看過，要是一般的檔，FIFO、裝置、在 proc、sysfs、cgroup、FUSE（含 daemon 的目錄）上的都拒，再照同一個 inode 開來寫，見上面 N3）。child 自己條目的**掛載點**也一樣：路上不准有 symlink，在 PARENT 的掛載上用 PARENT 的 uid 建（見上面 N4）。
  - 先擋掉明顯不行的（`EIO ConfigBad`，照 PARENT 的天空表看）：找蓋在那個路徑上**最上面**的掛載——表照掛上的先後排，蓋住它的裡面**最後掛的**那個在最上面（後掛的 `dst` 比較短也一樣蓋住先掛的；以前取 `dst` 最長的，審查第 4 條）。bind 的來源、overlay 的層要在 bind 上（落在 PARENT 的根、`tmpfs`、`proc`、`dev`、overlay、`aos`、`cgroup` 上的都 `ConfigBad … is on PARENT's …`），`rw` 要那個 bind 可寫（`ConfigBad … is read-only in PARENT's ns`）；`stdout`、`stderr` 要在可寫的 bind 或 PARENT 的 `tmpfs` 上。`child` 的 `proc`、`dev` 只在 PARENT 也有時收（不然 `ConfigBad proc at … : PARENT has no proc in its ns …`：新開的 proc 看得到整個 daemon 的 PID namespace、dev 給五個裝置檔，PARENT 沒有就是多給）；`tmpfs`、`symlink` 照收（一塊新的空 tmpfs 碰不到誰的檔，頁算在 child 的 cgroup，在 PARENT 的底下）**【擬】**。
  - `ns.json`：PARENT 那幾行 `by` 是 `parent`（每個 tmpfs 位置多一行：蓋上去的那塊新的）；child 自己的 bind 的 `src`、`real` 是照 PARENT 的表換出來的外面路徑（只給人看；真的來源是上面那樣在 PARENT 裡開的）。PARENT 起來後改過名的，`ns_check` 會照實寫對不上。
  - **照舊是外面的路徑**【擬】：`CONFIG_PATH` 本身（或用 `start -in PARENT -json {…}` 不給檔，見「`start -json`」）、`locks.seccomp` 的名單檔（叫的人是外面或 init，本來就給得了外面的路徑）。**`stdout`、`stderr` 11-29 改成 PARENT 天空裡的路徑**（審查第 6 條：以前 daemon 照外面的路徑建、寫，child 寫得到 PARENT 外面）；pack 的 `run --in` 改放在 PARENT 的 `/tmp`、從外面經 `/proc/<PID>/root` 讀。
- **cgroup**：child 的夾開在 PARENT 的夾底下（`P/p-<名>-<N>`，行程在 `self/`，見「cgroup」），PARENT 的上限管整包、child 自己的上限再加在自己的夾上。`procs/<child>/cgroup` 是 `../../../cgroup/p-<PARENT>-<N>/p-<child>-<M>`。可以一層一層疊（`-in` 一隻 child）。
- **網路**：PARENT 是 `net none` → child **進 PARENT 那一份 network namespace**（`127.0.0.1` 互通；`locks` 寫 `net: PARENT's network namespace (loopback only)`），child 寫 `"net": "host"` 就 `ConfigBad`。PARENT 是 `host` → child 照自己的設定（`none` 自己開一份、`host` 跟 daemon 同一份）。
- **uid**：跟 PARENT 一樣，或 PARENT 是 uid 0（child 什麼 uid 都行）；不然 `ConfigBad uid …`。包（一層一層往上）裡有用 `net {"proc": X}` 的，child 不能是 X 的 uid（同一份 netns，會擁有它；審查 F1，見「向網路 proc 要網路」）。
- PARENT 的主行程自己開了 mount 或 user namespace（`unshare`）就不起（`StartFailed PARENT: its main process is in …`；審查 F2，見「`ctl mount`／`umount` 只進 daemon 開的那份」）。
- **seccomp**：先上 PARENT 上過的那幾層（照它當時的順序），再上自己的；Linux 每一層都看、最嚴的算，所以 child 寫 `locks.seccomp: "off"` 照樣被 PARENT 的擋單擋（`Seccomp_filters` 多一層；`inpack` 組：`kcmp` 照樣 `EPERM`）。PARENT 的名單擋了 `seccomp` 呼叫本身、child 又有自己的過濾器時會起不來（`StartFailed seccomp`；沒測，內建的擋單不擋 `seccomp`）。
- **Landlock**：child **自己一個 domain，跟 PARENT 是兄弟、不在 PARENT 的 domain 裡面**（daemon 沒辦法把別的行程放進某個 domain；規則跟每隻一樣）。所以 PARENT 讀不到 child 的 `/proc/<PID>/root`、ABI 6 以上也送不了訊號給它，反過來一樣——比「PARENT 自己 fork 的孩子」隔得更開，沒有放寬。
- **限制（審查第 7、8 條，照記不修）**：Landlock ABI 小於 6（公司 WSL 的 6.6）時 PARENT 與 child 在同一份 network namespace，**abstract unix socket 兩邊互通**（ABI 6 以上各自的 domain 會擋）；child 沒寫自己的 `memory.max` 時，它用的記憶體算在 PARENT 的夾的上限裡，**child 能把整包推到 OOM、被殺的也可能是 PARENT**（要隔開就給 child 自己的 `locks.cgroup`）。
- **IPC namespace、mount namespace**：每隻自己一份，跟以前一樣（不跟 PARENT 共用【擬】）。之後對 PARENT 的 `ctl mount`／`umount` 不會跟著到 child（要就對 child 再做一次）。
- **死、殺、忘**：
  - PARENT 死了（不管怎麼死：自己結束、被外面殺、`kill`），daemon 收屍時對包裡每隻送 SIGKILL（有 cgroup 寫它那個夾的 `cgroup.kill`，連它包裡的一起），stderr 記 `proc PARENT is gone: killed the procs started inside it: …`。PARENT 自己 `self/` 裡留下的孩子照舊不動（跟每隻一樣，用 `forget -k` 收）。
  - `kill PARENT KILL` 寫 P 的 `cgroup.kill`（整包）；`TERM` 送給整包每個行程（P 底下每個夾的 `cgroup.procs`）；其他訊號只送 PARENT 自己的（`self/`）——PARENT 因此死了的話，包裡的照上一條被 SIGKILL**【擬】**。沒有 cgroup 時 `KILL`／`TERM` 送 PARENT 的行程組加包裡每隻的行程組。
  - `forget PARENT`：包裡的（都死了的）跟它一起拿掉、夾由深到淺刪；包裡還有活的就拒（`EIO ProcAlive <那隻> (started inside PARENT) …`），`-k` 時一起殺掉再拿**【擬】**。因為 PARENT 一死包裡的就被殺，「PARENT 死了、包裡還活著」只在收屍前那一下子看得到（沒測到這條拒）。包裡那隻自己可以單獨 `forget`。
  - init 重起（自動與 `restart-init`）：舊 init 包裡的跟舊 init 一起從表上拿掉（它們的夾在舊 init 的夾底下，重起前那次 `cgroup.kill` 一起殺了）。
- 錯的：PARENT 不在 `EINVAL ProcUnknown`、死了 `EINVAL ProcDead`、`start -in`／`start -x a b` 這種 `EINVAL ArgumentsBad`。
- 多花多少：pack 實驗量的（同一片天空、`/bin/true`、start→dead 中位數）見 [pack-1129](../../experiments/pack-1129/README.md)「在另一隻 pack 的包裡起」。

#### child 從 PARENT 複製來的掛載 `ctl umount` 不卸（【擬】(使用者 11-30「都先按推薦」；可以單獨撤)；改了、有測試、只讀審查一輪（fable，11-30，`307b68021`）沒有高、也沒有中風險；低風險一條沒修：起動回報那行沒檢查寫短，id 表極長又碰上中斷時理論上會漏記、沒能觸發）

原本是「要使用者定的」第 11 條（11-29 第 4 輪審查 L-B），使用者 11-30 照推薦選甲。

- **拒的**：`start -in` 起的 child，`ctl umount <child> DST` 開到的掛載如果是起 child 時從 PARENT 複製來的，一律不卸：PARENT 的遮罩（蓋在夾上、檔上的唯讀 bind）、不是遮罩的唯讀 bind 與可寫 bind（例 `/usr`、`/data`、`/w`）、PARENT 的 `proc`、`dev` 這些，還有 child 自己的 bind 從 PARENT 那裡**連底下一起帶進來的子掛載**（例 child 把 PARENT 的 `/w` 綁到 `/cw`，`/cw/.git` 是 PARENT 的遮罩，也不卸）。`EIO`、`aos_ctl_error` 是 `UmountFailed umount DST: the mount there was copied from the parent's ns when the daemon started this proc in the parent's pack; unmounting it could show the proc what the parent's config hides from the parent, so it stays (stop the proc to drop it)`。要拿掉就把 child 停掉、改設定重起。
- **照舊卸得掉的**：child 自己設定的條目（`tmpfs`、`bind` 等；自己的 bind 卸掉時底下帶進來的 PARENT 遮罩一起走，不會露出什麼）；之後 `ctl mount` 到 child 的，包括疊在複製來的掛載上面的（卸掉的是上面那層，再卸一次就碰到複製來的、拒）；不是用 `start -in` 起的 proc（包括 PARENT 自己）跟以前一樣。
- 蓋在 PARENT tmpfs 上的那幾塊新 tmpfs 照舊是 L-3 那條拒（`over the parent's tmpfs`），訊息不變。
- **怎麼認**：起 child 的子行程複製完 PARENT 的樹、整理完（卸 daemon 的目錄、蓋新 tmpfs）之後，量一次 mountinfo，把那幾個掛載與它們底下的掛載 id 記下（蓋上去的新 tmpfs 不算）；child 自己的 bind 掛上之後，它底下帶進來的也記（最上面那個是 child 自己的，不記）。這些 id 在 exec 前的回報（B 行的 ` C<id>,…`）帶回 daemon，存在 `Spawned::copied_mnt`。`ctl umount` 照舊從 child 的根往下開 DST（不准經過 symlink），開到的那個掛載的 id（`statx` 的 `STATX_MNT_ID`）在這份裡就拒；所以換個路徑寫法、經 symlink、把東西搬走都繞不過去（那些本來就被前面幾道擋：路徑要乾淨、不准 symlink、要是 daemon 放在 DST 的那個）。
- 掛載 id 卸了會放出來給新掛的：跟 `scrub_mnt` 一樣，`ctl mount` 時丟掉這次新出現的 id 的舊紀錄、`ctl umount` 之後丟掉已經不在的（不然 `ctl mount` 新掛的拿到放出來的 id 會被當成複製來的、卸不掉）。
- **看得到的差別**：以前 `ctl umount` child 的這些掛載照卸（卸了 PARENT 的遮罩或唯讀 bind，child 就看得到、寫得到 PARENT 那份底下的東西）；現在拒。`landed` 組 L-A 那條以前用「卸 child 複製來的 `/a`」放出 id，現在改成卸 child 自己的 bind `/b`（PARENT 的 `/a` 綁進來的）放出同樣的兩個 id，測的事不變。
- 測試：`umountin` 組（見「測試」）。

## 測試

`make test`（公司 WSL：Linux 6.6.114.1-microsoft-standard-WSL2、Landlock ABI 3、cgroup v2、有 systemd --user、`/etc/subuid` 有範圍）：**648 PASS、0 FAIL**（11-26 第 40～45、50 條：加 `oldlinux`、`beneath`、`real`、`irestart`、`slave`、`notmp`、`killgrp`、`tsize`、`jdepth` 九組共＋92 條（4＋18＋10＋9＋11＋5＋12＋17＋6），`access` 拿掉 ptrace 模式的 6 條、init uid 5 的兩條併成一條、加「寫 ptrace 起不來」「寫 mount 照收」2 條（33→28），`dpath` 加擋 `daemon_path` 上層的 2 條（23→25），`nest` 的訊息改成 `make mounts slave`，比 `ns.json` 的地方不看 `real`；在那之前 559；11-26 審查三條與五樣：加 `sigsrc`、`ipath`、`stuck`、`nsby`、`overlay`、`merge`、`rinit`、`iface` 八組共＋115 條（14＋20＋17＋10＋15＋9＋13＋17），`basic`、`access`、`dirs` 的目錄清單多 `__meta`，`mount`、`dpath` 比 `ns.json` 時不看 `by`／`at`，在那之前 444；11-26 seccomp、疊 daemon、`--cgroup PATH`：加 `seccomp`、`nest`、`cgpath` 三組共＋71 條（47＋10＋14），`leftovers` 改用 exe 的 dev＋inode 也找天空裡的那份，在那之前 373；11-26 主 kernel 改名 init、五個選項、`net`：加 `rename`、`noinit`、`rlstay`、`dpath`、`ilandlock`、`exitcode`、`net` 七組共＋94 條，`dconf` 的「沒有 `kernel`」那條拿掉（沒有 `init` 現在是合法的），在那之前 280；11-26 加 daemon 設定檔、結束寬限、`on_parent_death`、`forget -k` 四組 `dconf`、`grace`、`pdeath`、`forgetk` 共＋91 條，在那之前 189；11-26 proc 的 stdout／stderr 沒設改 `/dev/null`、加 `stdio` 組＋10 條，在那之前 179；11-26 設定檔 `ns` 改物件、加 `ns.json` 與 `nsconf` 組共＋22 條；在那之前 157：init 改走 `/aos`、`procs/<名>/` 改成真的夾後 155；再加 init uid 不是 0 要拒的 2 條），約 80 秒（grace 組照實等寬限、stuck 組照實等三次 10 秒逾時），清 build 跑一次加連跑 3 次都一樣。

**11-27 最小方案 #1、#2 與對照 Codex、srt 之後（家機）：716 PASS、0 FAIL**（清 build 後連跑 3 次，每次約 100 秒，前後 `ipcs` 一樣）：加 `ipc`（40）、`escape`（27）兩組；`seccomp` 47→52（`AF_VSOCK` 5 條，被擋的呼叫多試的 4 個併在原本的兩條裡）；`iface` 17→18（舊的 `__meta` 不在）；`leftovers` 多 1 條（`ipc` 組的 SysV key 與 mqueue）；共＋74。`basic`、`access`、`dirs` 的目錄清單裡 `__meta` 改成 `.aos`（條數不變）。公司 WSL 這輪沒跑，照上面的條數推是 722（648＋74，`escape` 的 sudo 那條沒有 setuid 的 `/usr/bin/sudo` 或沒有 subuid 時換成一條 skip）。

**11-29 overlay 的 lower 一層一層給（第 10 題甲）之後（家機，Linux 6.18.63）：726 PASS、0 FAIL**（約 70 秒）：加 `ovlayers`（10）。公司 WSL（6.6）這輪沒跑；那邊 `ovlayers` 的 20 層換成「`StartFailed … do not fit`」一條，那組是 5 條（家機 10 條）。

**11-29 FUSE 不能當 overlay lower（第 3 題甲）之後（家機，Linux 6.18.63）：729 PASS、0 FAIL**：`overlay` 15→18（FUSE 夾、指到它的 symlink 都 `StartFailed`，同一個夾 bind 照樣 done）。

**11-29 `net {"proc"}`（第 4 題甲）之後（家機，Linux 6.18.63）：828 PASS、0 FAIL**（約 80 秒）：加 `netproc`（46）。`landlock`、`nest`、`net`、`seccomp`、`ipath`、`escape` 六組 138 條跟改之前一字不差（改之前的 build 先跑一次存下來比；沒有放寬普通 proc 的哪道鎖）。

**11-29 `start -in` 審查修完之後（家機，Linux 6.18.63）：846 PASS、0 FAIL**（約 80 秒）：加 `inpacksec`（18；先寫、對改之前的程式跑有 10 條失敗）；`inpack` 53 條照過，其中「經 PARENT 可寫處的 symlink」兩條的錯誤訊息從 `leads out of` 改成 `a symlink is on the way`（現在一段 symlink 都不准）。`landlock`、`nest`、`net`、`seccomp`、`ipath`、`escape`、`netproc` 七組 184 條跟改之前（HEAD 273a80f9b 的 build）逐行相同（只有 `netproc` 逾時那條印的秒數 5.0／5.1 不同）。pack 實驗 `test.py` 61 項全過、殘留 0。

**11-29 第二次審查 N1～N5 與 F3 改完之後（家機，Linux 6.18.63，Landlock ABI 7）：894 PASS、0 FAIL**（第三次審查沒有高風險）：`inpacksec` 加 13（對改之前 a299b44a5 的 build 跑 5 條失敗：N3、N4 三條、4096 條目；N1 的 6 條在 a299b44a5 上已經過，在 2b1631ab6 上「只開 user namespace」那隻照起）、`livens` 加 1（N2；a299b44a5 上也過）、`netproc` 加 11（F3；網路 proc 的設定都加了 `"role": "net"`，「tun 沒 scoped」那條改成「tun 沒 role」並另加「有 role 沒 scoped」）。`landlock`、`nest`、`net`、`seccomp`、`ipath`、`escape`、`netrev`、`inpack` 八組 200 條跟改之前（HEAD a299b44a5 的 build）逐行相同；`netproc`、`livens`、`inpacksec` 原有的條目除了上面說的那條改字、`netproc` 逾時那條 5.1 對 5.0 秒，也逐行相同。pack 實驗 `test.py` 61 項全過、殘留 0。

**11-29 第三次審查 M1～M3 改完之後（家機，Linux 6.18.63）：910 PASS、0 FAIL**：加 `livemount`（16；先寫，對改之前（HEAD 041b9a1dc 的 build）跑有 7 條失敗：M1 一條、M2 三條、M3 三條；最後加的「卸設定裡的 `/tmp`」一條兩邊都過）。`landlock`、`nest`、`net`、`seccomp`、`ipath`、`escape`、`netproc`、`netrev`、`livens`、`inpack`、`inpacksec` 與用到 `ctl mount`／`umount` 的 `mount`、`merge`、`real`、`nsby`、`slave`、`dpath`、`access`、`stuck` 共十九組 425 條跟改之前逐行相同（只有 `netproc` 逾時那條 5.2 對 5.1 秒）。pack 實驗 `test.py` 61 項全過、殘留 0。

**11-29 REFER 審查（fable 只讀）之後補測試（家機，Linux 6.18.63，Landlock ABI 7）：962 PASS、0 FAIL**：加 `refer2`（24 條，daemon 的行為沒改，`spawn.cpp` 只加註解）。同一組對改 REFER 之前（28dd36a78^ 的 `spawn.cpp`）的 build 跑：21 過、8 失敗，失敗的都是「本來 Landlock 就先回 `EXDEV`」（後來掛的 `-w` 與 child 的 rw bind 裡跨夾、主機上看；掛載點與蓋單一個檔的 bind 改名 `EBUSY` 那幾個以前是 `EXDEV`；init 的 `/aos` `EACCES`、`/cgroup` `EPERM` 以前是 `EXDEV`）；兩條 `KNOWN M-1` 在改之前也過＝M-1 是舊的，不是 REFER 引進的。

**11-30 daemon 自己擺入口（完全體規劃 T3【擬】）之後（家機，Linux 6.18.63，Landlock ABI 7）：1192 PASS、0 FAIL**（改了、有測試、未審）：改之前 1144。加 `entry`（48 條；先寫，對改之前的 build 跑：daemon 設定的 `exec_template` 是不認得的鍵、起不來，整組停在第 2 條）；`iface` 兩條目錄清單多了 `description`、`exec/`（條數不變；改之前的 build 這兩條與 `procs/w` 那條失敗）。同一時間另一個 agent 在跑 pack-1129 的測試、用的也是這份 `build/bin/aos-daemon`，在 repo 裡跑 `make test` 時 `nest` 與 `leftovers` 的「沒有我們這支的行程」數到了它們（1190 過、2 敗，列出的行程是 `/tmp/pk1129v-…/daemon.json`）；把 `aos-daemon` 夾整個抄到暫存夾、用那份 build 跑（inode 不同）是 1192 全過。aos-procfs `make test` 照過（多了 `add_file`，它自己的測試沒加，用法在 `entry` 組）。

**11-30 入口審查第二輪的修正（L-a～L-e；轉送改經 daemon 開的管子）之後：1229 PASS、0 FAIL**（家機，Linux 6.18.63；`make test`，在 repo 裡跑；改了、有測試、審過兩輪（第二輪沒有高中風險；低風險改了、未再審））：`entry` 組 71→85 條。新的 14 條：L-b 三條（經管子轉時 `/dev/stdout`、`/dev/stderr`、`/proc/self/fd/1`、`cat /dev/stdin`、`tee /dev/stderr` 照用；檔對檔時 `cat /dev/stdin > /dev/stdout`、`>> /dev/stdout`；python `open('/dev/stdout')`）、uid 5 的 proc 裡 `/dev/stdout`、`/dev/stdin` 照用、`yes | head` 連五次都是 141、CMD 往自己的 stdin 管子塞 100 位元組時呼叫者的檔的位置只退回入口讀的那麼多、L-a（`ulimit -f` 的 note 與退出碼）、L-c（`>> f 2>> f` 200 對交錯的行先後不亂）、L-e（64 條連線在等時連三次印 daemon 那句）、送管子照舊拒（舊寫法與新寫法）、新寫法 `stdio pipe pipe pipe1` 拿回三個管子、用它的 token 起的 proc 經它們讀寫、寫錯的請求拒、L-d 兩條（`cgroup off` 的 daemon 起得來；`setsid` 的孩子一直寫時入口約 2 秒後退 0、印 cut off）。改了的舊檢查 4 條（原本寫死「socket」或第一輪的行為）：M1 `< input.txt` 那條改成「寫的方式再開 stdin 開到的只是 CMD 自己的轉送管子；檔的內容、大小、mtime 不變」（以前要求 `wrote0` 不出現）；M1 管子那條改成比 inode（CMD 的 0、1、2 與再開開到的都不是呼叫者那兩條管子；以前要求再開是 `ENXIO`）；`yes | head` 那條只收 141（以前 141 或 `EPIPE`、退 1 都收）；proc 看到的種類 `socket socket /dev/null` 改成 `pipe pipe /dev/null`。先寫的測試對改之前（HEAD `d9901bfda`）的 build 跑：`entry` 組 75 過、15 敗（L-b 四條含 uid 5、M1 管子那條、`yes | head` 兩條、種類、塞 stdin（`ENXIO`）、L-a、L-c、L-e、新寫法兩條、L-d）；過的新檢查是寫錯的請求那條（舊的也拒）。單跑 `entry` 組連三次都全過。aos-procfs 沒改。

花費（家機，每種 25 次的中位數，兩輪；同一個時段裡改之前（HEAD 的 build 抄到暫存夾）／改之後）：`.aos/kernel/exec /usr/bin/true` 從叫到退出，stdout 是 `/dev/null` 2.03、2.00／2.09、2.08 ms，是管子 2.13、2.04／2.19、2.05 ms，是檔（`> f 2>&1`）2.12、2.06／2.05、2.13 ms，量不出差別。`cat` 20 MiB `< 檔 > 檔`（7 次中位數）改之前（socket）8.01、7.96 ms，改之後（管子）7.42、7.61 ms（約 2.7 GB/s）。上一段第一輪量的 12.6、12.1 ms 這次在同一份 HEAD 的 build 上量是 8.0 ms，原因沒查（同一份程式這次量是 8.0 ms，可能是當時機器比較忙）。

**11-30 入口審查第三輪的修正（L1～L3）之後：1235 PASS、0 FAIL**（家機，Linux 6.18.63；`make test`，在 repo 裡跑；改了、有測試、審過三輪（三輪都沒有高風險；第一輪一個中風險修了；低風險改了、未再審））：`entry` 組 85→91 條。新的 6 條：L1（空訊息帶 fd 的三條路之後 daemon 的 fd 數回到原來的）、L2 三條（開反了方向的五種跟直接跑退出碼一樣、入口不印；`cat 0>f` 的 stderr 跟直接跑一樣；`2<f` 時 stdout 照到）、L3 兩條（抄到一半收到 SIGTERM 退 143 帶 note；不送訊號時全到、退 0）。先寫：把 `4aa237c14` 的程式抄到暫存夾、配新的 `tests/run.py` 只跑 `entry` 組，4 條敗（L1、L2 的第一、二條、L3 的第一條：fd 數 13→253→373、`true 0>f` 退 1 帶 note、`cat 0>f` 多一行 note、SIGTERM 之後退 0、只到 65,536 位元組），其他照過；改之後 `entry` 組 96 過、0 敗。

**11-30 入口審查第一輪的修正（M1、L1、L2、L4、L5）之後：1215 PASS、0 FAIL**（家機；改了、有測試、審過一輪（中風險修了、未再審））：`entry` 組 48→71 條（多 23 條：M1 的重現（`< input.txt >> log.txt`、uid 0、內容與權限、管子那一例）、轉的對不對（3 MiB 二進位經檔與經管子、`>> f 2>&1` 附加與先後、`2> file`、CMD 被 SIGKILL 前寫的有到、寫 5 MiB 立刻結束全部到、不讀 stdin 的 CMD 遇到一直不關的管子、讀不完 stdin 就結束、stdin 是檔時沒讀到的還回去、`| head` 讀的人走了、proc 看到的是 socket、終端機照交）、daemon 對自己講 socket 的程式拒檔、管子、FIFO（收 socket 與 `/dev/null`）、L5、L1、L4、L2）；舊的三條跟著改：daemon 目錄的檔當 stdout 經入口現在是轉（退 0），自己交才被拒；直接講 socket 的測試改用 socketpair，而且連線開到 proc 結束。先寫的測試對改之前的 build 跑：`entry` 組 60 過、11 敗（M1 四條、proc 看到的種類、daemon 拒、L5、L1（6.4 秒後退 125）、L4（入口連上了假的 socket）、L2（刪掉之後一直 `No such file or directory`），加上改過的 daemon 目錄那條）。在暫存的複本裡跑（`~/.aos/scratch/t3fix-1130`，因為同一時間另一個 agent 在用 repo 的 build）。aos-procfs 沒改。

花費（家機，每種 25 次的中位數，兩輪；改之前／改之後）：`.aos/kernel/exec /usr/bin/true` 從叫到退出，stdout 是 `/dev/null` 2.16、2.03／2.11、2.06 ms，是管子 2.15、2.06／2.11、2.00 ms，是檔（`> f 2>&1`）2.13、2.10／2.09、2.05 ms——起動多開一對 socket 的花費量不出來。大量資料才看得到：`cat` 20 MiB `< 檔 > 檔`（7 次中位數）改之前 8.42、8.50 ms（`cat` 直接在兩個檔之間抄），改之後 12.6、12.1 ms（經入口轉，約 1.6 GB/s）。

**11-30 `AOS_DAEMON` 改回 `AOS_ROOT`（完全體規劃題 4【擬】）之後（家機，Linux 6.18.63，Landlock ABI 7）：1144 PASS、0 FAIL**（改了、有測試、未審；`make test`）：改之前 1143。只改名（init 拿到的變數、export 那行、設定裡寫了要拿掉的那個），`access` 組多一條（設定寫 `AOS_ROOT`、`AOS_NAME`、`AOS_DAEMON` 給一般 proc：前兩個拿掉、`AOS_DAEMON` 照傳），init 那份設定也改成自己寫 `AOS_ROOT=/bogus`（照樣拿到 `/aos`）。下面各段的數字是當時的。

**11-30 child 從 PARENT 複製來的掛載不卸（「要使用者定的」第 11 條甲【擬】）之後（家機，Linux 6.18.63，Landlock ABI 7）：1143 PASS、0 FAIL**（改了、有測試、審過一輪無高中風險；`make test`，在 repo 裡跑）：改之前同一台 1126 PASS、0 FAIL。加 `umountin`（17 條；先寫，對改之前的 build 跑 10 條失敗：拒的那 7 條、疊在上面卸掉之後再卸複製來的那條、child 的複本還在那條、經 symlink 那條（前面的卸掉了 `/w`，跟著失敗））；`landed` 的 L-A 那條換了做法（見「測試」表），條數不變。其他各組跟改之前逐行相同（只差暫存夾的名字、`ipc` 的 mqueue 名字、`landed` 的次數統計）。

**12-01 公司 WSL 補驗找到的四件修完之後（公司 WSL，Linux 6.6.114.1-microsoft-standard-WSL2，Landlock ABI 3，/bin/sh 是 dash）：1198 PASS、0 FAIL**（`make clean && make` 沒有警告；`make test` 在 repo 裡跑一次約 110 秒；改到的 `overlay`、`ovlayers`、`real`、`outeof`、`entry` 五組另外單獨跑兩次，都 157 過、0 敗）。修之前同一台 1162 過、11 敗：`overlay`、`ovlayers`、`real` 的 overlay 每次 `StartFailed overlay lower 1 (…): Bad file descriptor`（見「合併目錄」C 的「什麼時候換下一種」）、`ovlayers` 照版本號預期 6.6 要 `do not fit`（改成照試出來的）、`outeof` 的 `$((` 在 dash 是算術開頭（測試的 sh 字串改成 `$( (`，只改測試）、`entry` 的 L3 （見「入口」的「訊號碰上就緒的 fd」）。條數的變化：`overlay` 5→18、`ovlayers` 5→11（多一條「試出來了」；這台收 `lowerdir+` 字串、不收 `O_PATH` fd，所以走 20 層 done 那幾條）、`real` 7→10（以前 overlay 起不來後面的沒跑到）、`outeof` 19→20、`entry` 91→93（新的 2 條）。照設計跳過的只有 `netproc`、`netrev` 兩組（Landlock ABI 3 小於 6）。家機（6.18）這輪沒跑。

**12-02 `.aos/interfaces` 改名 `.aos/decl`、入口搬到 `.aos/kernel/exec`（proto9 spec 第一節、第 13～15 條）之後（公司 WSL，Linux 6.6.114.1-microsoft-standard-WSL2，Landlock ABI 3）：1220 PASS、0 FAIL**（改了、有測試、未審；在暫存夾 `make clean && make` 沒有警告，`tests/run.py` 約 118 秒）。改之前同一台、同一份 HEAD 1212 PASS、0 FAIL。`iface` 多 6 條（`.aos` 的清單、舊名 symlink 讀到的一樣、`.aos/kernel` 0555、每隻 `procs/<名>/.aos` 兩條、init 經舊名讀得到），`entry` 多 2 條（舊名 `.aos/exec` 是同一份內容、經舊名起最上層的與在 w 裡起的都還行）；「`exec/path` 說 `.aos/exec`」那條換成「沒有 `aos/exec/` 了」。

**12-02 只讀審查（3027d8c5b，fable，沒有安全洞）修完之後（公司 WSL，Linux 6.6.114.1-microsoft-standard-WSL2，Landlock ABI 3）：1223 PASS、0 FAIL**（入口新位置也比對上一層是 K 的 `.aos`；entry 組多 3 條：`F/xxx/kernel/exec` 兩種要被擋、舊位置 `.aos/exec` 是 symlink 要被擋；改了、有測試、未再審；在暫存夾 `make clean && make`）

**12-01 只讀審查（54ccfb4ff、861c9d947，沒有高風險）的 M1、M2、L1、L2、L3、L6 修完之後（公司 WSL，Linux 6.6.114.1-microsoft-standard-WSL2，Landlock ABI 3，/bin/sh 是 dash）：1212 PASS、0 FAIL**（使用者 12-01「都先按照推薦做」【擬】；改了、有測試、未審；`make clean && make` 沒有警告；`make test` 約 107 秒；只跳過照設計不跑的 `netproc`、`netrev`）。改之前 1208：`ovlayers` 多 1 條（L1）、`entry` 多 3 條（L6 1 條、L2 2 條）。`overlay`、`ovlayers`、`real`、`entry`、`iface`、`inpacksec` 另外單獨跑兩次，都 200 過、0 敗。新加的 4 條對改之前的程式（`HEAD` 861c9d947 另編一份、配新的 `run.py`）跑 3 條失敗（L1、L6、L2 第一條；L2 第二條照過，見「入口」）。M1（6.4 以前在 `create overlay` 換）、M2（版本號）這台驗不到，照 Linux 原始碼推的；L4（兩個訊號同時到漏一個）、L5（測試靠排程）照審查不修。aos-boot-1130 31/31、pi-pack-1130 `--real no` 42/0（沒叫模型）。

**12-01 `aos/ctl` 宣告改形狀（決策審查第 3 題【擬】）之後（公司 WSL，Linux 6.6.114.1-microsoft-standard-WSL2，Landlock ABI 3）：1208 PASS、0 FAIL**（改了、有測試、未審；`make clean && make` 沒有警告；`make test` 約 106 秒；只跳過照設計不跑的 `netproc`、`netrev`）。改之前 1198。`iface` 18→24 條（新形狀、`kind` 不在、`busy`／`error`／`procctl/commands` 的內容、init 讀得到、`ctl/kind` 是 `ENOENT`、寫與建都 `EACCES`），`entry` 多 4 條（入口的真複本放進假目錄：只有舊的 `ctl/kind` 的拒、新形狀的認得，最上層與 `procs/w/` 各一條）；`entry` 的 L4 與 toys 裡假目錄的擺法改成新形狀（判斷的不是形狀，條數不變）。`iface`、`entry` 另外單獨跑兩次，都 126 過、0 敗。新加與改過的那幾條對改之前的程式（`HEAD` 的 `daemon.cpp`、`entry.c`，另編一份）跑 8 條失敗（`iface` 3 條加它跟著停掉的其餘、`entry` 新加的 4 條），其他都過。

**11-29 晚事件流第 2 輪審查（N-1、N-2、L-1、L-2）之後（家機，Linux 6.18.63，Landlock ABI 7）：1126 PASS、0 FAIL**（改了、有測試、審查中；`make test`，在 repo 裡跑，aos-procfs 是同一次改動的）。daemon 這邊只改 L-2：收屍時 `exit` 那行改在拿著表的鎖、標成死的同時推（`push` 只拿事件流自己的鎖、不等 FUSE，`kill` 本來就這樣推），所以 `forget` 那行一定在同一隻的 `exit` 之後。`events` 加 1 條：40 次「起、`KILL`、一看到死了就 `forget`」，每隻都是 `start`→`kill`→`exit`→`forget`。這條**對改之前的程式也過**（縫很小：審查的人的 `l2.py` 在這台對改之前的也是 150 次 0 次顛倒），改動是照推理做的、測試只防退步。L-1 照寫（「事件流」那節的「16 個位子是 init 與外面共用的」）。aos-procfs 那邊 N-1（一個開檔最多一個等著的讀）、N-2（卸載後再掛上）的改動也編進來了；它的 `make test`：`fields-test` 5、`run.py` 40、`ctl_wait.py` 45、`ctl_split.py` 35、`mail.py` 36、`tree.py` 36、`events.py` 65、`events_race.py` 16，全過。

**11-29 `start -json` 第二輪審查 L-a～L-f 之後（家機，Linux 6.18.63，Landlock ABI 7）：1125 PASS、0 FAIL**（改了、有測試、審查中；`make test`，在 HEAD a045813b8 的乾淨複製（`git archive`）上放這次的 aos-daemon 改動跑，aos-procfs 是 HEAD 的）。`jstart` 加 14。先寫：對改之前的程式（同一份乾淨複製、HEAD 的 build）跑 14 條裡 11 條失敗（過的 3 條是不該變的：短的 `argv[0]` 照印、`ProcAlive j1` 照印、`start /一般路徑` 的 cmd 與錯誤字照印）。`ProcDead`／`ProcAlive`／`ProcUnknown net proc` 那幾處（L-c）照理碰不到：找得到的名字一定是合法的 proc 名字、`net.proc` 解析時就查過名字，所以只是統一經 `shown_word`，沒有會失敗的測試。

**11-29 `start -json` 審查 M1、L1～L5 之後（家機，Linux 6.18.63，Landlock ABI 7）：1111 PASS、0 FAIL**（改了、有測試、審查中；`make test`，在 HEAD a476d4d0a 的乾淨複製上放這次的 aos-daemon 改動＋aos-procfs `ctl.cpp` 的 `CommandUnknown` 那條改動跑）。`jstart` 加 26、`dconf` 加 2。先寫：對改之前的程式（HEAD 的 build）跑這 28 條裡 25 條失敗（過的 3 條：`start -jsn '{…}'` 那行剛好在 `{"TOKEN"` 之前就被舊規則遮掉、短名字照印、最後「哪裡都沒有」那一刻最後一道指令不帶 env）。aos-procfs 那條還沒改時（只放 aos-daemon 的改動）：1109 PASS、2 FAIL，失敗的就是 `CommandUnknown` 兩條。

**11-29 事件流 `events`（缺口 2 乙【擬】）之後（家機，Linux 6.18.63，Landlock ABI 7）：1083 PASS、0 FAIL**（改了、有測試、審查中；`make test`，約 90 秒）：加 `events`（31 條：檔在、0444；init 與外面各開一個在等；普通 proc 碰不到；兩個在等時 `ctl start` 約 3 ms 回；`start`、`kill`、`exit`、`forget` 的行與順序；讀到 `exit` 當場讀 `state` 是 `dead`（5 隻）；行裡沒有 env 值與設定檔路徑；開到第 17 個 `EBUSY`、關一個就開得了；16 個開著、2 個在等時 init 的 `start`、`kill`、`forget`、讀 `status` 都回；不讀的人在 1100 則之後拿到 `lost` 再 1024 行、一直讀的沒缺號；`timeout 0.5 cat` 放開；init 被殺時 `kill`→`exit`→`init-restart auto`→`forget`→`start … init`；daemon 收 SIGTERM 時等著的 `cat` 拿到 `daemon exiting code 0`、退 0，讀的線拿到 EOF；到上限 `stay` 的 `init-gone`、`restart-init` 的 `init-restart ctl`）；`basic`、`access` 的目錄清單多了 `events`（條數不變）。先寫：對改之前的程式（工作樹裡當時的 build，19:10 編的）跑 `events basic access`，4 條失敗（`basic`、`access` 的清單，`events` 的「清單有 events」「檔在」，之後那組就停了）。`events basic access` 改完連跑 3 次都全過。aos-procfs 沒改，它的 `make test` 照過（`fields-test` 5、`run` 40、`ctl_wait` 45、`mail` 36、`tree` 36、`events` 65）。程式由 opus 子 agent 寫。

**11-29 `start -json`（缺口 1 乙【擬】）之後（家機，Linux 6.18.63，Landlock ABI 7）：1052 PASS、0 FAIL**（改了、有測試、審查中；`make test`，約 90 秒）：加 `jstart`（46 條）。先寫：對改之前的程式（HEAD 6319252d9 的 aos-daemon＋aos-procfs，乾淨複製編的）跑 46 條裡 41 條失敗（過的 5 條是「daemon 起得來」、舊寫法兩條、多行照舊被拒、一條「看的那一刻沒露 env」（那一刻最後一道指令剛好不帶 env，不算數））。同一個工作樹裡當時另有人在改 aos-procfs（`events`），所以 1052 在兩處各跑一次：工作樹（含那份還沒交的 `events`）與「HEAD＋只有這次的改動」的乾淨複製，都是 1052／0。aos-procfs 的 `make test`（乾淨複製）：fields-test 5、`run.py` 40、`ctl_wait.py` 45（加 `big` 8 條）、`mail.py` 36、`tree.py` 36，全過。

**11-29 第 4 輪審查（4c6e71b05，沒有高、也沒有中風險）的 N-1、L-A、N-2 之後（家機，Linux 6.18.63，Landlock ABI 7）：1006 PASS、0 FAIL**（改了、有測試、審查中；`make test`，在另一份複製的 build 跑，之後才在這裡 `make`）：`landed` 3→4 條（L-A；對改之前的程式（HEAD 4c6e71b05 的 build）失敗：拿到放出來的 id 的 2 個 `ctl umount` 被拒），其他組沒改、照過。N-1（探查失敗就拒）與 N-2（B 行照欄位切）沒有專門的測試（N-1 那種失敗排不出來；N-2 寫的格式沒變），整組照過＝沒有多拒現有的設定；審查的競速腳本（`ctl mount` 換名字、釘住的來源、`start -in` 時 PARENT 改名）重跑：沒有 `done` 卻落在別處、沒有拒了還留著掛載、也沒有一次走到新加的 `cannot tell where it landed`。L-B 只寫文件（「要使用者定的」第 11 條）；第 4 題（`start -in` 時 child 沒有掛載）查了是已接受的 PARENT 改名那類，只寫文件。

**11-29 第 3 輪審查（a3cc85330）的 L-1～L-3 之後（家機，Linux 6.18.63，Landlock ABI 7）：1005 PASS、0 FAIL**（改了、有測試、審查中；`make test`，在另一份複製的 build 跑）：新組 `landed` 3 條（起得來＋L-1＋L-3；兩條對改之前的程式（HEAD a3cc85330 的 build）都失敗：L-1 一輪 54 次 `done` 落在 `/w/y`，L-3 的 `/s`、`/tmp` 都卸得掉），其他組沒改、照過。L-2 只改註解與 README。

**11-29 第 2 輪審查的 L1～L3 之後（家機，Linux 6.18.63，Landlock ABI 7）：1002 PASS、0 FAIL**（改了、有測試、審查中；`make test`）：`submnt` 5→7——L1（`ctl umount` 卸掉設定的 tmpfs 後重整 daemon 自己開的 tmpfs 的紀錄；對改之前的程式（HEAD 1d7eb1a82 的 build）失敗：同一個號碼的主機 tmpfs 裡兩層照准）、L2（唯讀綁 H 帶進來的 `/w/a/b` 是 `ro`；改之前本來就過，防退步）。L3（掛上之後再查一次）沒有測試（排不出那一下子的改名），整組跑過＝沒有多拒現有的設定。`submnt` 的 daemon 改用 `unshare -Urm --propagation shared` 起，並在起 daemon 之前留一個 sh 在那份 namespace 裡等測試的信號再開 tmpfs（daemon 握著的那一層是 slave，主機那份要是 shared 才收得到）。

**11-29 審查 6b0b00618 的三條建議之後（家機，Linux 6.18.63，Landlock ABI 7）：1000 PASS、0 FAIL**（改了、有測試、審查中；`make test`）：daemon 自己開的 tmpfs 不算可寫掛載、bind 來源帶進來的子掛載兩層以上拒、起動時不查反方向的理由寫成註解。`cover` 26→27（「`/tmp` 裡兩層的 bind 拒」改成「自己開的 tmpfs 裡多深都照起」，`ctl mount` 在 `/tmp` 裡兩層從拒改成 done、多驗 `-w`，加 `start -in` child 在新 tmpfs 裡深的照起）；加 `submnt`（5 條）。先寫：`cover submnt` 對改之前的程式（HEAD 11e3f452f 的 build）跑 32 條裡 5 條失敗（`cover` 那 3 條、`submnt` 的兩條拒）。改了之後 `cover nestsrc refer2 inpacksec livemount mount` 122 過、0 失敗。

**11-29 可寫來源不能巢狀（【擬，main 加；可以單獨撤】）之後（家機，Linux 6.18.63，Landlock ABI 7）：994 PASS、0 FAIL**（改了、有測試、審查中；`make test`）：加 `nestsrc`（11 條）。先寫：`nestsrc` 對改之前的程式（這次改之前的 build）跑 11 條裡 6 條失敗（A5 與它反過來的先後、`H/sub` 掛在別處、`ctl mount -w` 上層夾與別處的子夾、`start -in` child 綁 `/w/sub` 到 `/c`）；准的那些（釘住、同一個夾兩次、唯讀的、`ctl mount -w` 掛在原位）改之前也過。被擋到的現有測試改擺法、不刪：`ns`、`escape`、`inpacksec`（`proj`、`other`、`nopriv`、`okw`、`proj2`）、`livens`（`w-ch2`）、`livemount`（M2 的 `m2a`／`m2b`、M3）、`refer`、`refer2`、`cover` 的外面的夾從 `d.dir`（可寫的 `/out`）底下搬到 `host_dir()`；`livemount` M3 的 `own` 從 `/own` 改掛在原位 `/w/own`（「uid 1 建不了」那條改成 `/w/own/new`，`/w/own` 現在自己是掛載、在它的第一層）；`refer2` 第 2 段 PARENT 的 `/w` 從 `pa` 改成 `pa/sub`、child 綁整個 `/w` 到 `/c`（以前綁 `/w/sub`）；`cover` 最後一條 child 的 rw bind 從 `/c` 改到原位 `/w/sub`、遮罩在 `/w/sub/a/u`；`cover` 第一條多驗訊息有「onto themselves」。沒有留不住的。改過的測試拿去對改之前的程式（HEAD 6b0b00618 的 build）跑 `ns escape inpacksec livens livemount refer refer2 cover mount nestsrc`：202 過、7 失敗＝`nestsrc` 那 6 條與 `cover` 第一條（多驗的那半句訊息是這次才加的）；其餘改過擺法的在改之前也過。

**11-29 M-1 乙（可寫掛載裡的掛載只能在第一層）之後（家機，Linux 6.18.63，Landlock ABI 7）：983 PASS、0 FAIL**（改了、有測試、審查中）：加 `cover`（21 條＋`leftovers`）；`refer2` 24→25（兩條 `KNOWN M-1` 改成「這種設定起不來」，`/w/top` 那條拆出來另起一隻，多一條「外面什麼都沒寫」）；`livemount` 16→15（M2 改成 `/w/proj`、`/w/tmp` 各自是可寫的 bind：「proc 把 `/w/tmp` 改名」「把 `/w/proj` 改名成 `/w/tmp`」「搬到 `/w/tmp0/.git` 的也拒」做不出來了，改成「路上有 proc 放的 symlink 拒」與「改名 `EBUSY`、卸的是 daemon 放的那個」兩條；M3「uid 1 建不了」改掛 `/own/new`）。改了版面、照樣驗原本要驗的：`inpacksec` 的 PARENT（`/work/a`、`/work/b` 各自可寫的 bind）、N4（`dl -> .`、`/work/x`）、N1（`/work2/a` 可寫的 bind），`mount` 的 `-w`（`/out/live`）。先寫：`cover`、`refer2`、`mount`、`livemount`、`inpacksec` 五組對改之前的程式（HEAD 3ec40d22e 的 `spawn.cpp`）跑：93 過、17 失敗——`cover` 21 條裡 15 條（拒的那些；照起的那 6 條改之前也過）、`refer2` 的兩條「起不來」；改過版面的那幾條在改之前也過（版面本身在兩邊都行）。

**11-29 Landlock 准 REFER 之後（家機，Linux 6.18.63，Landlock ABI 7）：938 PASS、0 FAIL**（改了、有測試；之後 fable 只讀審過，見「跨夾搬與連（REFER）」）：加 `refer`（28；先寫，對改之前（HEAD e3cbbc443 的 spawn.cpp）跑有 10 條失敗：同一個 bind 與 `/tmp` 裡跨夾、主機上看、搬夾後的 `mknod`、掛載點 `EBUSY`（改之前是 Landlock 的 `EXDEV`）、自己疊的層裡同權限與少權限的搬、`locks` 兩條、`locks.landlock: true` 的 init、ABI 1 shim 的 `locks` 字）。`netproc` 兩條拿 `ordinary_locks()` 比 `locks` 檔一字不差的，那個函式的 fs 那段跟著改成新的字（對改之前的程式跑這兩條失敗，就是這段字）。`landlock`、`ilandlock`、`nest`、`net`、`seccomp`、`ipath`、`escape`、`inpack`、`inpacksec`、`livens`、`livemount`、`netrev`、`mount`、`merge` 十四組 294 條跟改之前逐行相同。改之前與改之後的量測（pip、uv、cargo、git、tar 等，在 pack 實驗的包裡跑）在 `~/.aos/scratch/refer-1129/before/`、`after/`。

**11-29 審查 `net {"proc"}`（F1～F7）修完之後（家機，Linux 6.18.63）：869 PASS、0 FAIL**：加 `livens`（14；先寫、對改之前的程式跑有 8 條失敗——普通 proc 與 `scoped` 的都寫進了唯讀的夾、只開 user namespace 又 chroot 的那隻 `ctl mount` 照掛）、`netrev`（9；改之前 F1 兩條、F4、F7 失敗）。`landlock`、`nest`、`net`、`seccomp`、`ipath`、`escape`、`netproc`、`inpack`、`inpacksec` 九組 255 條跟改之前（HEAD 2b1631ab6 的 build）逐行相同（`netproc` 逾時那條兩邊都是 5.1 秒）。pack 實驗 `test.py` 61 項全過、殘留 0。

**11-29 `start -in`（第 5 題甲）之後（家機，Linux 6.18.63）：782 PASS、0 FAIL**（約 75 秒）：加 `inpack`（53）；`cgroup`、`forgetk` 改讀 `self/cgroup.procs`（`cgroup` 那條多驗「P 本身的 `cgroup.procs` 是空的」），條數不變。`nest`、`landlock` 兩組的 22 條跟改之前一字不差（沒有放寬哪道鎖）。

**家機**（Manjaro、Linux 6.18、Landlock ABI 7、cgroup v2、有 systemd --user、`/etc/subuid` 有範圍、有 `unshare`、`fusermount3`）11-27：**642 PASS、0 FAIL**（清 build 後連跑 3 次）。比公司 WSL 少 6 條，都是照環境換條數的，沒有哪組被跳過：
- `sigsrc` 14 → 11（−3）：ABI 6 以上天空裡的 proc 送不出停止訊號（`EPERM`），「每個記一行 ignored」與兩條「冒名的寄件人不理」只在 ABI 小於 6 時驗。
- `oldlinux` 4 → 2（−2）：ABI 小於 6 驗警告行的三條，ABI 6 以上換成「沒有這行」一條。
- `nsby` 10 → 9（−1）：「`/usr` 底下 locked 的那幾筆是 `locked`」只在 `/usr` 底下有子掛載時驗（WSL 有 `/usr/lib/wsl/…`，家機沒有）。

條數同、內容照環境換的還有 `landlock` 的訊號那條、`ns` 的 locked 那條。缺東西時會整組或部分跳過、只記一條 `(skip)` 的：`procs`（沒有 subuid）、`cgroup`／`forgetk`／`irestart`／`killgrp` 的 cgroup 部分（沒有 cgroup）、`landlock`／`ilandlock`／`ipath`（沒有 Landlock）、`slave`／`notmp`（沒有 `unshare`）、`stuck`（做不出卡住的 FUSE）；兩台都沒跳（`cgpath` 沒有 `systemd-run` 是記一條失敗，不是跳過）。

11-27 家機第一次跑是 619 過、4 失敗（共 623）：名字表缺 `uretprobe`，`seccomp` 組的 `default deny` 名單起不來，後面讀 `procs/ud/locks` 拋例外、整組後半 20 條沒跑（−20＋「raised」1 條＝642−19＝623）；它起的 daemon 也沒收，下一組 `nest` 最後「什麼都沒留下」看到的兩支就是 `seccomp` 組留下的起動那一層與 daemon（不是 `nest` 自己的，daemon 收尾沒問題）。改了名字表（見「seccomp」），`run.py` 也改成某組拋例外時先收掉它留下的 daemon（先 SIGTERM、10 秒不走再 SIGKILL，印一行 `NOTE`），不再拖累下一組。

等待一律用 monotonic 時鐘、等到條件成立（WSL2 的牆上時鐘每 32 秒左右往回跳 1.6 秒）。

| 組 | 驗什麼 |
|---|---|
| `basic` | 一般使用者起得來；export 那行；daemon 在自己的 PID namespace 是 1 號（NSpid）；uid 對照表；經 `/proc/<PID>/cwd` 讀 `status`；`/proc/<PID>/root` 只有小世界、看不到 `/etc`、`/usr`；目錄裡只有 `.aos/`、`ctl`、`procs/`、`status`（沒有 `slots/`、沒有舊的 `__meta/`）；init 讀得到 `$AOS_ROOT/status`、`AOS_ROOT` 是 `/aos`、caps 是 0；SIGTERM 後退出碼 0 |
| `procs` | start／kill／forget；`start` 的寫入回來時那隻已經在表上、`alive`；`pid` 兩層對得上 NSpid；forget 活的、kill 不在的、壞訊號、不認得的字、相對路徑都寫入失敗 `EINVAL`；同名、讀不到設定、關 Landlock、exec 失敗都是寫入失敗 `EIO`＋`failed`＋原因；退出碼 7、SIGTERM 記對；uid 1001 在外面是 subuid；init 自己寫 `/aos/ctl` 起一隻（寫入回來時已經 `alive`），起不來的它拿到 `EIO` |
| `nsconf` | 設定的 `ns` 物件寫法能起（`rw` 可不寫）；字串條目、不認得的鍵、缺 `dst`／`src`、`rw` 不是布林或用在非 bind、不認得的 `type`、`dst` 不是字串都是 `EIO`＋`ConfigBad` 且不留 `procs/` 的夾；`--init` 的檔寫字串條目退出碼 2 |
| `ns` | `ns.json` 是 JSON、版面（`[`、一行一物件、`]`）、條數與 `ns` 行數一樣、type／dst／rw／locked 對得上、`rw` 一定有、含空白的路徑是一般字串（文字檔仍是 `\040`）、掛／卸之後 `ns.json` 跟著換；天空表的行數、掛載點、唯讀可寫跟 mountinfo 一樣；每個 bind 的來源跟掛載點是同一個檔（dev＋inode）；WSL 的 `/usr` 子掛載記成 `locked`；唯讀的地方寫不進去、`-w` 的寫得進去而且落在外面的夾；根裡只有設定放的東西 |
| `landlock` | init 以外的 proc 讀不到 `/proc/1/cwd`、`/proc/1/root`、旁邊 proc 的 `/proc/<PID>/root` 與 `environ`，自己的 `/proc/self/root` 可以；能不能對 daemon 送訊號照 ABI 記（ABI 3：能）；init 讀得到旁邊 proc 的 `/proc/<PID>/root`；`locks` 檔；caps 0、no_new_privs |
| `cgroup` | `procs/<名>/cgroup` 可用、行程在裡面、`memory.max`／`pids.max` 照設定、`cgroup.freeze` 凍住再解凍、forget 刪掉夾、不認得的上限檔 `EIO`＋`failed`、daemon 結束後 scope 不見 |
| `mount` | 跑的時候掛進去、看得到、表多一行且仍跟 mountinfo 一樣；`-w`（11-29 M-1 乙之後掛在 `/out/live`，以前是 `/out/sub/live`）；卸掉後不見、表也拿掉；來源不在、卸沒掛的地方都是 `EIO`＋`failed`；相對路徑寫入失敗 `EINVAL` |
| `modes` | `--cgroup off --subuid off`：對照表只有一段、給 cgroup 上限或 uid 5 都 `EIO`＋`failed`、一般 proc 照起、`locks` 寫 groups kept |
| `restart` | 前兩次起來就死的 init 被重起兩次後活著；`--restart-limit 3` 起 4 次後 daemon 以 1 結束並說明原因；`--on-init-exit exit` 以 init 的 4 結束、不重起；`--restart-limit 0` 第一次死就結束 |
| `teardown` | `kill -9` daemon：底下 4 隻 1 秒內全不見、起動那一層以 137 結束；`kill -9` 起動那一層：daemon 與底下跟著走；SIGTERM（4 隻在各自的 cgroup）：起動那一層退 0、daemon 走了以後清 cgroup 五次的中位數在 20 ms 內、scope 不見 |
| `access` | `status` 寫 `init_access: mount /aos`；init 的 CapInh／Prm／Eff／Bnd／Amb 全 0；`AOS_ROOT=/aos`（init 的設定 `env` 自己寫了 `AOS_ROOT=/bogus` 也一樣）、讀得到 `/aos/status`、讀 `/proc/1/cwd` 是 `EACCES`；天空表有 `aos - /aos rw` 與 cgroup 那行、`ns_check` ok；mountinfo 裡 `/aos` 是 `fuse.aosproc`；`locks` 寫 caps none、目錄在 `/aos`；列 `/aos`；寫 `/aos/ctl` 的 `start` 回來時已經 `alive`、讀 `/aos/procs/w/state`；起不來的是 `EIO`、原因在 `/aos/status`；經 `/aos/procs/w/cgroup` 讀到 `pids.max`；`ctl` 卸 `/aos`、掛蓋 `/aos` 都 `EINVAL`（`PathReserved`）；`kill`、`forget` 後 `/aos/procs/w` 走不到。init 以外的：沒有 `/aos`、`/cgroup`，讀不到 `/proc/1/cwd`，沒有 `AOS_ROOT`（有 `AOS_NAME`）；設定的 `env` 寫了 `AOS_ROOT`、`AOS_NAME` 被拿掉（`AOS_NAME` 換成 daemon 給的）、舊名 `AOS_DAEMON` 照傳；設定寫 `daemon_access` 是 `EIO`＋`ConfigBad`；外面的 `/proc/<PID>/cwd` 照通。init 設定寫 `daemon_access: ptrace`（收掉了）：退出碼 2、說明 removed；寫 `mount` 照起。init 天空自己用 `/aos`：daemon 以 2 結束並說明；init uid 5：daemon 以 2 結束、說明要 uid 0 |
| `dirs` | `procs/x` 是夾不是 symlink、裡面是那幾個檔；`ls procs/`；先讓核心快取那條路、開著一個檔，`forget` 回來時 `procs/x` 與底下都走不到、`ls procs/` 只剩 main、開著的檔照讀；同名再起是新的那隻；10 次 start／forget 每次都建、拿；最後 `procs/` 與 `status` 的 `procs` 對 |
| `outeof` | 印完 export 那行就放開 stdout（11-30【擬】）：stdout 是管子時讀到那一行就到 EOF、只有那一行，起動那一層與 daemon 照跑、`status` 讀得到、init 起來了；兩個的 fd 1 是 `/dev/null`、fd 2 照舊是 log 檔；init 的 fd 1 照舊 `/dev/null`；之後 `ctl` 的 `start` 照用；SIGTERM 起動那一層退 0、log 最後一行照舊。`sh -c 'eval "$(aos-daemon daemon.json &)"; …'` 10 秒內回來、`AOS_ROOT` 用得了，shell 走了 daemon 照跑、對起動那一層送 SIGTERM 兩個都停；`eval "$( (aos-daemon … &) \| head -n 1)"` 同樣（這種以前就回得來，當不退步的檢查）。stdout 是檔：檔裡只有那一行、fd 1 換成 `/dev/null`、退 0。stdout 關著（`>&-`）：起得來、`ctl` 照用、退 0，daemon 的 fd 1 是 `/dev/null`（以前是它自己握的 `/proc`）。13 項，對改之前的程式 5 項失敗 |
| `dconf` | 只用參數起照舊、`status` 的 `config` 是 `-`、`exit_grace`／`on_parent_death` 的預設；daemon.json 給 `init` 絕對路徑（`config` 是那個檔、`procs/main/config` 是 init 路徑、`cgroup auto` 經重跑照樣有 cgroup）；相對路徑從 daemon.json 的夾算（cwd 是 `/`）；daemon.json 本身給相對路徑（`config` 寫絕對、重跑也帶得過去）；內嵌的 init（`init` 是它的名字、`procs/<名>/config` 是 `<檔>#/init`、讀得到 `$AOS_ROOT/status`）；每個鍵都讀（`status` 各行，含 `on_restart_limit`、`exit_code`）；參數蓋過檔（`--on-init-exit`、`--restart-limit`、`--on-restart-limit`、`--exit-code`、`--exit-grace`、`--on-parent-death`、`--cgroup auto` 蓋過、`restart_window`／`subuid` 留檔裡的）；`--init` 蓋過 `init`；不認得的鍵、型別不對、值不對、`init` 是數字、不是 JSON、最上層不是物件、init 檔不在、內嵌的缺 `argv`、檔讀不到、兩個位置參數、`--exit-grace` 壞值、`--on-parent-death` 壞值都是退出碼 2＋說明；11-29 加：重複的鍵（`duplicate key "init"`）、100 層的陣列（`nested deeper`）也是（跟 proc 設定同一套 `json_problem`，審查 L3） |
| `grace` | `--exit-grace 5`：收 SIGTERM 會收尾的 init 收完（檔在）、daemon 以 0 結束、init 一結束就不等（< 3 秒）、其他 proc 被殺、沒重起；不理 SIGTERM 的 init＋`--exit-grace 2`：等的時候 init 與其他 proc 都還活著、約 2 秒後以 0 結束、全收掉、說明原因；寬限裡以 3 結束的 init 不重起、daemon 馬上以 0 結束；init 在寬限裡經 `ctl` `kill`＋`forget`；寬限裡外面的 `start` 與 init 的 `kill` 照用、第二個 SIGTERM 不會提早收、3 秒後以 0 結束；預設 0：不收尾、馬上結束；SIGINT 一樣有寬限；`on_init_exit exit`、到重起上限時不等 |
| `pdeath` | `--on-parent-death stay`：`status` 寫 `stay`；`kill -9` 起動那一層後 daemon 還在、`/proc/<PID>/cwd/status` 讀得到、proc 照跑、`ctl` 照用、scope 還在；對 daemon 送 SIGTERM 後 daemon 與 proc 都不見、scope 與 unit 由 systemd 收掉 |
| `forgetk` | 死掉的 proc 在 cgroup 裡留了孩子：`forget` 照舊 `EIO`＋`CgroupNotEmpty`（提示 `forget -k`）、夾還在、孩子還在；`forget -k` 回 done、`procs/<名>` 不見、孩子不見、cgroup 夾刪掉、記了 `cgroup.kill`；活的 `EINVAL`＋`ProcAlive`、不在的 `ProcUnknown`、用法錯 `ArgumentsBad`；cgroup 空的照樣 done；init 經 `/aos/ctl` 寫 `forget -k`；`--cgroup off`：`-k` 跟 `forget` 一樣、孩子照跑、daemon 結束時一起走 |
| `rename` | `--init` 起得來；`status` 有 `init`、`init_state alive`、`on_init_exit`、`on_restart_limit exit`、`exit_code init`、`init_restarts`、`init_deaths_in_window`、`init_last_exit`、`init_access`（預設值）且沒有一行名字帶 `kernel`；stderr 記 `started main (… , init)`；舊鍵 `kernel`、`on_kernel_exit`，舊參數 `--kernel`、`--on-kernel-exit`，`on_restart_limit`／`exit_code`／`--on-init-exit`／`--on-restart-limit`／`--exit-code` 壞值，只用參數沒 `--init`（說明提示不寫 `init` 的 daemon 設定檔）都是退出碼 2＋說明；`--help` 講 init、沒有 main kernel、`--kernel` |
| `noinit` | daemon.json 沒有 `init`（`exit_grace` 5）：起得來、`init: -`、`init_state none`、`init_access: -`、`procs/` 空、stderr 說沒有 init；外面 `start` 一隻：沒有 `AOS_ROOT`（有 `AOS_NAME`）、沒有 `/aos`、讀不到 `/proc/1/cwd`；外面 `kill`、`forget`；SIGTERM 馬上（< 2 秒）以 0 結束、proc 不見、stderr 說 no init；同一份檔加 `--init` 就有 init |
| `rlstay` | `--restart-limit 1 --on-restart-limit stay`：`status` 寫 `stay`；`kill main KILL` 第一次重起、第二次之後 daemon 還在、`init_state` 寫 gone（restart limit reached、stay）、`init` 還是 main、`init_restarts` 1；死掉的 init 留在表上（`dead`、`signal 9 SIGKILL`）、沒再起、stderr 說 not restarting；另一隻 proc 照跑；外面 `start` 照用；`forget main` 可以；SIGTERM 馬上以 0 結束 |
| `dpath` | init `daemon_path` `/run/aos`（天空另放一塊 tmpfs 在 `/aos`）：`init_access: mount /run/aos`；`AOS_ROOT=/run/aos` 讀得到 status；天空表 `aos - /run/aos rw`、`cgroup … /run/cgroup rw`、`ns_check` ok、`ns.json` 也有；`locks` 寫這兩個位置；`/aos` 是它自己的空 tmpfs；經 `/run/aos/ctl` 起一隻；`/run/aos/procs/w/cgroup/pids.max` 讀得到（相對連結解到 `/run/cgroup`）、`/run/cgroup` 裡有那隻的夾；`ctl` 卸 `/run/aos`、掛到 `/run/cgroup/x` 都 `EINVAL PathReserved <那個位置>`；卸 `/run`、掛到 `/run`（上層）也 `EINVAL PathReserved /run … above /run/aos`；掛蓋 `/aos` 可以了；非 init 設定寫 `daemon_path` 是 `EIO ConfigBad`；init 天空用了 `/run/aos` 退出碼 2；`daemon_path` 相對、`/`、尾巴 `/`、`..`、`/cgroup`、`/x/cgroup`、數字、跟 `daemon_access: ptrace`（收掉了）一起都退出碼 2 |
| `ilandlock` | init `locks.landlock: true`：`locks` 寫 own domain、init asked for it；caps 0；讀得到 `$AOS_ROOT/status`；經 `/aos/ctl` 起一隻、讀它的 `state`、讀 `cgroup/pids.max`、寫 `cgroup.freeze` 凍得住；實測讀不到那隻的 `/proc/<PID>/root`（`EACCES`）；`kill`、`forget` 照用 |
| `exitcode` | `--on-init-exit exit --exit-code own`：init 以 4 結束 → daemon 3、stderr 寫 exit_code own；init 被 SIGKILL → 3（不是 137）；`--exit-code init` → 4；`own` 時 `status` 寫 own、SIGTERM 照舊 0；`own` 時到重起上限照舊 1 |
| `net` | 外面在 `127.0.0.1` 開一個 TCP port：init 預設 `net none`（`locks`、`ns/net` 跟外面不同）；預設的 proc 連那個 port 失敗（`ECONNREFUSED`）、自己的 `127.0.0.1` 收發可以、`/proc/net/dev` 只有 `lo`、`locks` 寫 none、`ns/net` 跟外面不同；`"net": "host"` 連得到、自己的 lo 也行、介面跟外面一樣、`locks` 寫 host、`ns/net` 跟外面同一個；`net` 是 `"maybe"`、`5` 都 `EIO ConfigBad`；init `"net": "host"` 跟外面同一個 |
| `seccomp` | init（內建的擋單）試 20 個被擋的呼叫（11-27 多 `io_uring_enter`、`io_uring_register`、對 PID 1 的 `process_vm_writev`、`ptrace(PTRACE_ATTACH)`）都 `EPERM`、`getpid`／`getppid`／`personality(0xffffffff)` 照通、`locks` 那行、`Seccomp: 2` 且過濾器比外面多 1、init 照樣讀 `$AOS_ROOT/status` 與經 ctl 起一隻、daemon 自己沒多上；一般 proc 預設同上；`"builtin"` 跟不寫一樣；`off`：`kcmp`、`personality(ADDR_NO_RANDOMIZE)`、`process_vm_readv` 照通、`locks` 寫 off、沒多過濾器；x32、i386 的呼叫被 `SIGSYS` 殺、`off` 時照通；名單 `default allow`（重複算一個、不疊內建的）、`default deny`（全部名字減 `getppid`）、`default deny` 沒放 `execve` 是 `EIO`＋exec 失敗；名單寫錯七種、`seccomp` 值錯五種都是 `EIO`＋`ConfigBad`；init 名單有不認得的名字退出碼 2、init `off`、init 用自己的名單；init 裡 `unshare` 七種 namespace、`mount`、`umount2`、`setns` 都行（`uid_map` 寫 `0 0 1` 是核心拒的 `EPERM`）；`AF_VSOCK`（11-27）：`net none`／`host` 都擋五種開法、其他四種 family 照開、`off` 時不擋 |
| `nest` | 疊 daemon 量到的界線（見「疊 daemon」）：uid 0 的 proc 跑裡面那份以 2 結束（對照表寫不進去）；uid 1 的以 2 結束（`make mounts slave: Operation not permitted`）、seccomp 關掉也一樣；拆開試 uid 0／uid 1／uid 1＋seccomp off 的 `unshare`、`uid_map`、`mount`；SIGTERM 後沒有留下（exe 的 dev＋inode）；init 跑裡面那份以 2 結束、外面那份也以 2 結束 |
| `cgpath` | `systemd-run --user --scope -p Delegate=yes` 給一個 scope，`--cgroup <那個夾>`：`status` 的 `cgroup` 是它、daemon 在 `<夾>/daemon`、proc 的上限在 `<夾>/p-w-…`、結束後夾不見；`--cgroup` 給不在的、不是 cgroup 的、相對的路徑，daemon.json `"cgroup"` 給相對、數字、不在的路徑都退出碼 2＋說明 |
| `sigsrc` | 天空裡的 uid 0 proc 對 daemon（1 號）送 SIGTERM、SIGHUP、SIGINT：ABI 3 送得出去、daemon 不停、`status` 照讀、stderr 每個記一行 `ignored … from pid N (s)`；冒名（`rt_sigqueueinfo`、`SI_QUEUE`）寄件人填 0、填 init 的 PID 都不理；之後 `ctl` 照用；uid 0 的普通 proc 的 `locks` 有 `signals: can signal init and other uid-0 procs`（ABI < 6），init 與 subuid 的沒有；init 送 SIGTERM：daemon 收尾、以 0 結束、不算 ignored；外面經起動那一層送 SIGTERM、直接對 daemon 的 PID 送 SIGHUP：以 0 結束 |
| `ipath` | uid 0 的普通 proc 經 `/proc/<init 在那一層的 PID>/root`、`cwd` 讀 `aos/status`、`aos/procs`、`root`、`cwd`，寫 `aos/ctl`：全部 `EACCES`（測試名字帶著量到的錯誤）、沒有東西被起起來；init 設 `locks.landlock: true` 時再驗一次 |
| `stuck` | 故意不回答的 FUSE 先掛好再起 daemon：bind 來源在上面的 `start` 約 10 秒 `EIO Timeout building the ns`、子行程 SIGKILL 後仍 `D`、daemon 馬上能讀 `status`、另一個 `start` 馬上 done、表上沒有它、stderr 說沒等、cgroup 夾當場刪；程式在 FUSE 上的 `start` `EIO Timeout exec`、子行程 `D`、cgroup 夾留著等之後刪；`ctl mount` 來源在上面 `EIO MountFailed Timeout`、幫手 `D`、`ctl` 照用；FUSE 伺服器死掉後卡住的都被收掉（`/proc/<PID>` 不見）、cgroup 夾刪掉、SIGTERM 以 0 結束 |
| `nsby` | `ns.json` 每筆有 `by`、`at`；`at` 是 UTC 時間；設定的是 `start`、被迫帶進來的是 `locked`；init 的 `/aos`、`/cgroup` 是 `daemon`；`ctl mount` 的是 `mount`、`at` 另記；重量表後其他筆不變；文字 `ns` 沒有 by／at |
| `overlay` | `{"type": "overlay", "lower": [上, 下], "dst": "/ov"}`：兩層都看得到、同名取上層；新檔、舊檔都 `EROFS`；天空表 `overlay 上:下 /ov ro`；`ns.json` 有 `lower` 陣列、`rw` false、`by` start、沒有 `src`；`ns_check` ok；mountinfo 是 `overlay`、`ro`；一層、不是陣列、相對路徑、缺 `lower`、帶 `rw`、帶 `src` 都 `EIO ConfigBad`；lower 不在 `EIO StartFailed`；lower 是 FUSE 夾（借 `stuck` 組那個 FUSE，先掛好再起 daemon、只碰它的根）或指到它的 symlink：`EIO StartFailed overlay lower … is a FUSE mount: refused`、表上沒有；同一個夾 bind 照樣 done（11-29）；沒有 `fusermount3` 時這 3 條換成一條 skip |
| `ovlayers` | lower 一層一層給（11-29）：20 層、路徑共約 3500 字、每層一個自己的檔加同名的 `common`：done、20 個檔都看得到、`common` 取最上層、`ns.json` 的 `lower`／`real` 都 20 筆、`ns_check` ok、mountinfo 是 `lowerdir+`（Linux 收 `O_PATH` fd 的是真實路徑、只收字串的是 `/proc/self/fd/N`；兩種都不收的這條換成 `StartFailed … do not fit`）——**收哪種照實際試出來的，不看版本號**（12-01：公司 WSL 的 6.6.114 有 backport 的 `lowerdir+`，照版本號會預期 `do not fit` 而失敗）：測試先在另一個 python 裡開 user＋mount namespace、`fsopen("overlay")` 後各試一次兩種 `fsconfig`（不掛東西），多一條「試出來了」；一層的路徑本身就超過 255 字（家機 334 字）done、兩層都看得到；12-01 審查：「試出來了」改成試到 `FSCONFIG_CMD_CREATE`（M1：6.4 以前只試 `fsconfig` 會誤判成收），多一條 L1：`/proc` 加另外 19 層（這台 `/proc` 當 lower 是 `create overlay` 回 `EINVAL`），報的要是那個真原因、`do not fit` 只在 `[…]` 裡（直接給 fd 的 Linux 上不能有 `do not fit`；兩種 `lowerdir+` 都不收的不驗；改之前的程式報 `create overlay … Invalid argument`、沒有 `[…]`，這條失敗）；夾名帶 `:` 與 `\` done、`ns.json` 照原名；501 層 `EIO ConfigBad`（at most 500） |
| `merge` | 合併目錄 B：init 的空 tmpfs `/merged`，`ctl mount` 兩個不同夾來的單一個檔：都 done、列得出兩個、內容對、天空表各一行、`by` mount、`ns_check` ok；卸一個後留下空的掛載點檔 |
| `rinit` | `restart-init`：init 活著 `EINVAL InitAlive`、帶參數 `ArgumentsBad`；`gone` 後回 done、新 init alive、兩個次數 0、是真的 init（`AOS_ROOT=/aos`、讀得到 status、天空有 `/aos`）、stderr 有記；時間窗重算（再死一次被自動重起）；`forget main` 之後也行；bind 來源不見時 `EIO`、`gone (restart-init failed …)`、daemon 照跑，補回再寫 done；同名一般 proc `EINVAL ProcExists`；沒有 init 的 daemon `EINVAL NoInit` |
| `iface` | 舊的 `__meta/` 不在（daemon 的目錄與 `procs/main/`）；`.aos/decl/aos` 有 `ctl/`、`procctl/`、`jsonpath`（與入口的 `description`；12-01 起沒有 `exec/`）；`.aos` 有 `decl/`、`kernel/`（0555）、`entry/` 與舊名 `exec`、`interfaces`（指到 `decl` 的 symlink，經它讀到的一樣；每隻 `procs/<名>/.aos` 也是，只是沒有 `entry/`）；`ctl/` 只有 `file/`、沒有 `kind`（12-01）；`ctl/file/` 有 `path`（ctl，指得到）、`busy`（EBUSY）、`error`（`status aos_ctl_error`，`status` 有那行）；`procctl/` 只有 `commands`（六個，含 restart-init）；每個字 ctl 都認得、沒列的是 `CommandUnknown`；`jsonpath` 空檔；夾 0555、檔 0444，寫四個宣告檔、建夾、建檔（含 `ctl/kind`）、刪都 `EACCES`；每隻 `procs/<名>/.aos/decl/aos/proc` 空檔；init 從 `/aos` 讀得到 `ctl/file/` 三個檔與 `procctl/commands`（經舊名也讀得到 `ctl/file/path`）、`ctl/kind` 是 `ENOENT`、寫 `ctl/file/path` 與建 `ctl/kind` 都 `EACCES` |
| `oldlinux` | ABI 小於 6：`status` 有 `landlock_warning`、緊接在 `landlock_abi` 後、提到 6.12 與三種風險、stderr 也記了；ABI 6 以上沒有這行 |
| `beneath` | 見「設定檔」的 `beneath`：夾裡、夾裡的 symlink、SRC＝beneath、beneath `/` 都 done；`ns.json` 有 `beneath` 與 `real`、文字 `ns` 照舊；三種帶出去的 symlink `EIO … leads out of`、不留夾；不寫 beneath 照跟 symlink；magic link；beneath 不在；五種寫錯 `ConfigBad` |
| `real` | init 的 bind 都有 `real`、`locked` 也有、tmpfs／proc／dev／aos 沒有、cgroup 那筆是 `status` 的 `cgroup`；經 symlink 的 bind、overlay 每層解開；`ctl mount` 經 symlink 的新那筆有 `real`、`by` mount；重量表後舊的不變 |
| `irestart` | 見「init」：重起前清掉舊 init 的 cgroup（孩子不見、log、舊夾刪、新的在 `p-main-2`）；`stay` 後 `restart-init` 也先清；`--cgroup off` 時孩子照跑、跟 daemon 走 |
| `slave` | 見「daemon 握著的那一層跟著外面走」：在 `unshare -Urm --propagation shared` 那層起 daemon；外面掛的新 tmpfs 之後的 proc 看得到、先起的 init 天空不變、`ctl mount` 掛到新的；外面卸掉之後的 proc 看到空夾、天空裡的照舊；init 的 mountinfo 沒有 `shared:`／`master:`；關 stdin 後 daemon 以 0 結束 |
| `notmp` | 在 `unshare -Urm` 裡 `pivot_root` 進一個沒有 `/tmp` 的根再起 daemon：起得來、init 讀得到目錄、起動那一層的根真的沒有 `/tmp`、小世界只有 `aos`、`start` 一隻 `ns_check` ok、SIGTERM 以 0 結束 |
| `killgrp` | 有 cgroup：`kill` TERM／KILL 送給整個 cgroup，孩子（同行程組或 `setsid` 出去的）跟著走、`exit` 記對、KILL 走 `cgroup.kill`；`--cgroup off`：送給行程組，同組的孩子跟著走、`setsid` 出去的收不到（daemon 結束時一起走） |
| `tsize` | 見「設定檔」的 `size`／`root_size` |
| `jdepth` | 見「設定檔」的「太深的 json 不解」 |
| `ipc` | 見「IPC namespace」：外面建的 shm／sem／msg／mqueue，init、a、b、`net host` 的 h 都看不到；a 建的讀得回來、`/proc/sysvipc` 只列自己的；b 用同 key 同名 `EXCL` 照建得成；外面看不到 a、b 建的（`/proc/sysvipc`、`/dev/mqueue` 也沒有）；後起的 c 看不到 a、b 的；六個 `ns/ipc` 都不同；`locks` 有 `ipc:` 那行；daemon 結束後外面什麼都沒留 |
| `escape` | 照 Codex、srt 的逃脫測試的意思改寫（每條出處見 [vs-codex-srt.md](vs-codex-srt.md)）：可寫的 `/work` 上蓋唯讀的 `/work/.git`，`.git` 裡寫、建 hook、換名、刪、經 symlink 寫都不行，外面沒變；`.git` 是指到外面的 symlink 時 `start` `EIO`（fail closed）；symlink 指到 `/etc`、外面真的路徑寫不出去；`/usr` 唯讀；硬連結到 `/etc/passwd` `EXDEV`；`mkfifo` 可以；`umount /proc`、卸／重掛 `.git` 那層、掛 tmpfs 都 `EPERM`；daemon 與 init 的 `/proc/<PID>/mem` 開不了；`/dev` 五個裝置；`net none` 連 `1.1.1.1` `ENETUNREACH`；uid 1 跑 `sudo` 拿不到 root |
| `inpack` | 見「在另一隻的包裡起」：PARENT（`net none`、`pids.max` 12、多綁一個夾與一個檔）裡起的 child 看得到 PARENT 的 bind（唯讀、可寫的、檔）與自己用 PARENT 路徑寫的 bind、PARENT 的 `/tmp` 是空的、`procs/c1/parent`、`locks` 的 `inside:`、`ns_check` ok、`ns.json` 的 `by parent`、同一個 `ns/net`；PARENT 的行程在 `self/`、child 在 `P/p-c1-N/self`、`cgroup` 連結；child 連得到 PARENT 在 `127.0.0.1` 聽的 port；child `seccomp off` 照樣 `kcmp` `EPERM`、過濾器多一層，自己有擋單多兩層；孫子（`-in c1`）看得到兩層的 bind、夾在兩層底下；child 自己的 `pids.max` 2（只生得出 1 個）、PARENT 的 12 管整包（`pids.current` 12）；五種 `ConfigBad`（外面的路徑、PARENT 的 tmpfs、唯讀上要 rw、overlay 的層在 proc 上、`net host`）、兩種經 PARENT 可寫處的 symlink `StartFailed … a symlink is on the way`、都不留夾；uid 1 的 PARENT 下 uid 0 拒、uid 1 可以、uid 0 的 PARENT 下 uid 2 可以；不在的 PARENT、用法錯；init 經 `/aos/ctl` `start -in main`：child 沒有 `/aos`、`/cgroup`、`AOS_ROOT`；`kill` PARENT `KILL`／`TERM` 整包、`USR1` 只給 PARENT（child 再被 SIGKILL）；外面 `kill -9` PARENT → child 被殺、stderr 有記；死掉的 PARENT `ProcDead`；`forget` child 單獨、`forget` PARENT 連 child、夾刪掉；child 留下行程時 `forget` PARENT `CgroupNotEmpty`、`-k` 全收；daemon 結束後 scope 不見；`--cgroup off` 時照起、`TERM` 經行程組到 child |
| `inpacksec` | 審查 11-29 的 1～6（修之前 18 條裡 10 條失敗：1 的兩條、2、3、4、5、6 的 stdout 兩條與 proc、dev；那時 stdout 寫 PARENT 的路徑也失敗）：PARENT `/work` 可寫、`.git` 唯讀蓋上、兩個夾用 tmpfs 遮住（11-29 M-1 乙之後 `/work/a`、`/work/b` 各自是可寫的 bind、遮罩在它們的第一層；N1 的 `/work2/a` 同樣；N4 的 symlink 改成 `dl -> .`、照真的路徑掛在 `/work/x`，以前是 `dl -> sub`、`/work/sub/y`）、`/m/sub` 先掛可寫的別處再被唯讀的 `/m` 蓋住。child `src: /work` rw 時 `.git` 寫入 `EROFS`、遮住的看不到（經 `/work` 與經 `/work/a`）；overlay 的層在有子掛載的掛載上拒；經 PARENT 可寫處相對 symlink 指到 `.git` 的 bind 拒、沒寫進去；PARENT 把遮住的夾改名、原處放空的誘餌後，child 在新名字底下照樣看不到；`/m/sub` rw 拒、別處沒寫進去；`stdout` 是 PARENT 天空外的路徑拒、沒建出來，`/out/…` 可以、落在 PARENT 的 `/out`，`stderr` 在唯讀的 `.git` 拒；PARENT 沒有 `proc`、`dev` 時 child 的 `ConfigBad`、`tmpfs` 可以；在 `unshare -Urm --propagation shared` 裡、PARENT 起來後外面才在 PARENT 綁的夾底下掛的 tmpfs，child（自己再綁那個夾）看不到。**第二次審查 N1～N4（11-29 加 13 條，改之前 5 條失敗：N3、N4 三條、4096 條目；N1 的 6 條在 a299b44a5 上已經過）**：PARENT 的 `stdout` 位置放 FIFO → 當場拒（改之前 10 秒逾時）；PARENT 在可寫的 `/work` 放 `dl -> sub`，child 掛在 `/work/dl/x` → 拒、外面沒建 `sub/x`，照真的路徑 `/work/sub/y` 照起；uid 1 的 PARENT、child 掛在 uid 1 寫不了的夾 → `Permission denied`、沒被建，child 的 symlink 條目放在那裡也一樣，寫得了的夾照起；uid 1 的 PARENT `unshare(CLONE_NEWUSER)` 後 `chroot` 到自己可寫、底下有遮罩的 bind（天空裡有 `/proc`）、另一隻只開 user namespace → `start -in` 都 `EIO`、沒有結果檔、bind 裡沒多東西；PARENT 的根有 4100 個 symlink → 拒 |
| `netproc` | 見「向網路 proc 要網路」：網路 proc（`scoped`、tun、uid 1）有 `/dev/net/tun`、`locks` 寫 scoped 與 tun；它在自己 user namespace 裡有 caps 照樣讀不到 init 與旁邊 proc 的 `/proc/<PID>/root`（`EACCES`）、送不了訊號給 init（`EPERM`）；`scoped` 的 proc 在自己的 user＋mount namespace 裡 mount tmpfs 可以；拿網路的那隻有 `eth0`、`lo`，經 veth 連得到網路 proc 外層的 echo；它的 netns 跟網路 proc、daemon 的都不同，屬於網路 proc 的 user namespace，它自己還在 daemon 的 user namespace；網路 proc 收到 `attach c1 <PID>`；第二隻拿到另一份；超過 `max_attach` `EIO`、不留夾；同 uid、init、不在的、uid 0 的當網路 proc、tun 沒 scoped、scoped uid 0、四種寫錯的 `net`、包裡寫 `net proc`、在網路 proc 的包裡起，都拒；網路 proc 回錯的 fd（daemon 那層的 netns、daemon 開的 netns、它自己的外層、`/dev/null`、兩個 fd）都拒；socket 的位置是指到外面 socket 的 symlink：拒、外面那個 socket 沒被連；不回答的約 5 秒 `EIO`、daemon 照常；殺掉網路 proc：那隻的 `eth0` 沒了、它照跑，再要 `NetProcDead`；普通 proc 的 `locks` 跟以前一字不差（seccomp 的條數不比）、在自己的 user＋mount namespace 裡 mount 照樣 `EPERM`、沒有 `/dev/net/tun`；init 寫 `net proc` daemon 起不來。**審查 F3（11-29 加 11 條）**：網路 proc 的設定都寫 `"role": "net"`；沒有 role 的 `scoped`、tun（有沒有 scoped）都 `ConfigBad`；有 role 沒有 scoped 的 tun `ConfigBad`；`role` 寫 `"web"`、`1` 都 `ConfigBad`；role net 而 uid 0 `ConfigBad`；`net {"proc": X}` 的 X 是活著、uid 2、沒有 role 的普通 proc → `ConfigBad … has no "role": "net"`（改之前是去連它的 socket、`StartFailed`）；只寫 role 的 proc `locks` 跟普通 proc 一字不差；在它包裡起、把有 role 的設定 `start -in` 都 `ConfigBad`；init 寫 role net daemon 起不來 |
| `livens` | 見「`ctl mount`／`umount` 只進 daemon 開的那份」（審查 F2；修之前 6 條失敗）：普通 proc（預設的鎖、uid 0）與 `scoped` 的 proc（uid 2）的主行程自己 `unshare` user＋mount namespace 之後，`ctl mount` 一個唯讀的夾、`ctl umount /tmp` 都 `EIO`（`not the one the daemon made`）；在普通那隻的包裡 `start -in` 也 `EIO`、不留 `procs/`；它之後試 `mount_setattr` 清唯讀、`MS_REMOUNT` 再寫檔，那個夾裡都沒多東西（修之前：普通的 `mount_setattr` 清得掉、寫得進去，`scoped` 的兩種都行）。第二次審查 N2（11-29 加 1 條）：只開 user namespace、`chroot` 到自己可寫的 bind（外面的夾）的那隻，`ctl mount`、`ctl umount` 都 `EIO`、外面那個夾裡沒多東西（a299b44a5 上也過） |
| `livemount` | 第三次審查 M1～M3（見「`ctl mount`／`umount` 只進 daemon 開的那份」開頭那段；先寫，對改之前的程式跑有 7 條失敗）：uid 0 的 proc 三個行程一直試 `open("/x", O_CREAT)`，`ctl mount` 40 次到根底下新的位置：根一直唯讀（`/y` `EROFS`）、40 次都 done、都掛上了；可寫的 `/w` 底下 `/w/proj`、`/w/tmp` 各自是可寫的 bind（11-29 M-1 乙之後要這樣：遮罩要在可寫掛載的第一層；以前沒有這兩條），`/w/proj/.git` 是唯讀的 bind、`/w/tmp/.git` 是 `ctl mount` 的：proc 放 `/w/l -> proj`，`ctl umount /w/l/.git` `EIO`（路上有 symlink）、`.git` 那層還在、寫不進去；proc 改 `/w/tmp`、`/w/proj`、`/w/proj/.git` 的名字都 `EBUSY`，`ctl umount /w/tmp/.git` 卸的是 daemon 放在那裡的那個、`.git` 那層還在（以前「proc 把 `/w/tmp` 改名再放 symlink」「把 `/w/proj` 改名成 `/w/tmp`」「搬到 `/w/tmp0/.git` 的那個也 `EIO`」三條：這種設定現在起不來，做不出來了）；uid 1 的 proc 放 `/w/l -> own`、`/w/la -> /w/own`，經它們的 `ctl mount` `EIO`、使用者的 `own/` 裡沒東西；`/own/new`（`own` 另外可寫地 bind 在 `/own`；uid 1 寫不了；以前是 `/w/own/new`，現在先被位置的規則拒）`EIO Permission denied`、沒建；`/w/new`（0777 的夾）done、掛載點屬於 uid 1；唯讀的根裡 `/rootp/deep` 與 `/tmp/t3` done、`ctl umount /rootp/deep` done；`ctl umount /tmp`（設定裡的、底下還有 `/tmp/t3`）done |
| `netrev` | 見「向網路 proc 要網路」的「11-29 審查之後加的」（修之前 F1 兩條、F4、F7 失敗，F7 是 `status` 不是 UTF-8、讀的時候出錯）：拿網路的 c（uid 0）的包裡起 uid 1（網路 proc 的 uid）的 `ConfigBad`、uid 0 的照起、再往下一層的 uid 1 也 `ConfigBad`；`socket` 寫成網路 proc 天空裡起測試的人的 socket：拒、那個 socket 沒收到 `attach`；網路 proc 設成不可 dump 再回自己那份：照樣拒；回的 `err` 帶控制字元與非 ASCII：`aos_ctl_error` 只剩可印的 ASCII |
| `refer` | 見「跨夾搬與連（REFER）」（改了、有測試、fable 只讀審過；先寫，對改之前的程式（HEAD e3cbbc443 的 spawn.cpp）跑 28 條裡 10 條失敗）：普通 proc 在 `--rw` bind 與 `/tmp` 裡跨夾 rename、link、搬夾都行，主機上看檔真的搬了、連的是同一個 inode；搬夾前後在裡面 `mknod` 區塊裝置都 `EACCES`（Landlock 的 MAKE_BLOCK 沒被搬掉）；唯讀 bind → 可寫 `EXDEV`、唯讀 bind 裡 `EROFS`、`/usr` → `/tmp` `EXDEV`，主機上的檔沒動；兩個掛載之間（`--rw` bind 與 `/tmp`、同一個主機檔案系統的兩個 `--rw` bind）rename、link 都 `EXDEV`；tmpfs 蓋住的 `/w/hid`：從它搬出 `EXDEV`、底下的檔 link `ENOENT`、掛載點搬不動 `EBUSY`，主機上的檔沒動；proc 自己再疊一層規則不一樣的 Landlock（lo 沒有 WRITE_FILE、hi 有）：那層生效（lo 裡不能建檔）、lo → hi 的 rename 與 link `EXDEV`（Landlock 自己的「不能多拿權限」）、hi → lo 與 lo → lo/s 行；`locks` 寫 refer；網路 proc（scoped）跨夾照舊行、`mknod` `EPERM`、`locks` 沒寫 refer；沒有 Landlock 的 init 照舊行、`EPERM`；`locks.landlock: true` 的 init 跟普通 proc 一樣行、`EACCES`、`locks` 寫 refer；ABI 1：用 `LD_PRELOAD` 的小 shim 讓 daemon 以為是 ABI 1（問版本回 1，handled 帶 REFER 回 `EINVAL`）：`status` 是 `landlock_abi: 1` 加警告行、proc 照起（沒有 `EINVAL`）、跨夾 `EXDEV`、`locks` 寫 `no refer (needs ABI 2)`（沒有 `cc` 時換成一條 skip） |
| `refer2` | REFER 審查（fable 只讀，11-29）只手動量過的補成測試（ABI 2 以下整組跳過）：`ctl mount` 後來掛的 `-w /late` 裡跨夾 rename、link、搬夾都行（主機上看是同一個 inode），`/late` 跟 `/w`、`/tmp` 之間 `EXDEV`；後來掛在 `/w/lro` 的唯讀：搬出來 `EXDEV`、裡面 `EROFS`、掛載點 `EBUSY`；`start -in` 的 child 在 rw bind 的 parent 夾 `/c` 裡跨夾行，到 `/tmp`、`/out`、`/w2`、`/w`（同一個主機夾的另一個掛載）`EXDEV`，抄來的唯讀遮罩 `EROFS`，`mknod` `EACCES`；stdio 三個 fd（`/dev/null` 與 daemon 開的兩個檔）經 `/proc/self/fd/N` `linkat(AT_SYMLINK_FOLLOW)` 到 `/out`、`/tmp` 都 `EXDEV`、主機上沒多東西；`/proc`、`/dev` → `/tmp` `EXDEV`，`/dev` 裡 `EROFS`；蓋單一個檔的唯讀 bind：link `EXDEV`、rename `EBUSY`；`tmpfs` 遮罩裡 proc 自己放了同名的檔、唯讀 bind 遮罩裡本來就有同名的檔：叫到的都是遮罩裡那個（搬、連 `EXDEV`），主機上原本的檔沒動；M-1 的兩種設定（唯讀 bind 在 `/w/sub/git`、`tmpfs` 在 `/w/sub2/hid`，在可寫的 `/w` 裡兩層）起不來（`ConfigBad mount at … is 2 levels below /w`、外面什麼都沒寫；11-29 M-1 乙以前這兩條標 **`KNOWN M-1`**、照「繞得過去」寫）、繞不過去的樣子（根正下方的遮罩 `/w/top`，另起一隻）照起、`EBUSY`；`locks.landlock: true` 的 init 在 `/aos` 跨夾 `EACCES`、`/cgroup` 裡 `EPERM`（cgroup 關著時那條跳過），一個都沒成 |
| `nestsrc` | 見「可寫來源不能巢狀」（【擬，main 加；可以單獨撤】；改了、有測試、審查中；先寫，對改之前的程式跑 11 條裡 6 條失敗）：外面的夾放在 `host_dir()`。A5（`/up`＝H 的上一層 rw、`/w`＝H rw、遮罩 `/w/git`）起不來、訊息寫 `/up/H`、外面沒多東西；兩條反過來寫也起不來；`H/sub` rw 掛在 `/s`（不在 `/w/sub`）起不來、訊息寫 `/w/sub`；一路釘住（`/up`＝P、`/up/H`＝H、`/up/H/sub`＝`H/sub`、遮罩 `/up/H/sub/git`）起得來，`rename /up/H`、`/up/H/sub`、`/up/H/sub/git` 都 `EBUSY`、寫遮罩 `EROFS`、裡面建夾改名照常；同一個夾 rw 兩次、唯讀的 bind 在可寫來源底下照起；`ctl mount -w` 上層夾、別處的子夾都 `MountFailed`，唯讀的上層夾、掛在原位 `/w/sub` 的 `-w` done；`start -in` 的 child 綁 PARENT 的 `/w/sub` 到 `/c` 拒，到 `/w/sub`（原位）、綁整個 `/w` 照起 |
| `cover` | 見「可寫掛載裡的掛載只能在第一層」（改了、有測試、審查中；先寫，對改之前的程式跑 26 條裡 15 條失敗）：可寫的 `/w` 裡兩層的唯讀 bind（`/w/sub/git`）、三層的 `tmpfs`（訊息列出 `/w/a` 與 `/w/a/b`）、蓋單一個檔的 bind、兩層的 `rw` bind（`/w` 是主機 `/tmp` 底下的夾＝主機 tmpfs 綁進來的，照算可寫）、經設定裡的 symlink（`/lw -> w`）與外面夾裡的 symlink（`H/lnk -> l0`）落到兩層的：都起不來（`ConfigBad`，訊息寫真的位置與「given as」；外面沒建出掛載點）；第一層的唯讀 bind、`tmpfs`、單一個檔照起；唯讀 bind 與唯讀的根上多深都照起；daemon 自己開的 tmpfs（`/tmp`、設定的 `/s`）裡多深都照起（審查 6b0b00618 第 1 條之後；以前拒）；照訊息改的（`/w/sub` 自己是可寫的 bind、遮罩在 `/w/sub/git`）起得來、改名 `EBUSY`、寫遮罩 `EROFS`；`ctl mount` 在 `/w` 裡兩層（含 `-w`）拒、沒建掛載點，在 `/w` 第一層、唯讀 bind 裡兩層、自己的 `/tmp` 裡兩三層（唯讀與 `-w`）done；`ctl mount -w` 在已有掛載的上面（`/q/a`、`/q` 上面有 `/q/a/b`；`/r` 本身是掛載、底下有 `/r/a/b`）拒、疊在 `/q/a/b` 同一個位置 done；`start -in` 的 child 自己的 `tmpfs` 在 PARENT 可寫的 `/w` 裡兩層拒、一層照起，child 在蓋在 PARENT `/tmp` 上的新 tmpfs 裡兩三層的照起，child 自己的 rw bind `/c` 裡兩層的 bind 拒 |
| `submnt` | 見「可寫掛載裡的掛載只能在第一層」的「bind 來源帶進來的子掛載也查」（審查 6b0b00618 第 2 條；改了、有測試、審查中）：daemon 用 `unshare -Urm sh -c 'mount -t tmpfs … H/a/b; exec aos-daemon …'` 起，H 底下的掛載在 daemon 那份裡是鎖住的、會被連帶複製：rw 綁 H 到 `/w`（那塊在 `/w/a/b`）起不來、訊息有 `brings along the mount at /w/a/b`；rw 綁 `H/a`（在第一層）、唯讀綁 H 照起；`ctl mount -w` H 拒、拒了 proc 的 mountinfo 裡沒留 `/m`；唯讀綁 H 時帶進來的 `/w/a/b` 是 `ro`（第 2 輪審查 L2）；`ctl umount` 卸掉設定的 tmpfs `/s` 後，daemon 那份 namespace 裡疊新 tmpfs 到拿到 `/s` 的號碼、`-w` 綁到 `/m`，`/m/a/b` 拒、自己的 `/tmp/a/b` 照准（L1；改之前的程式照准 `/m/a/b`） |
| `landed` | 11-29 第 3 輪審查（a3cc85330）的 L-1 與 L-3（改了、有測試、審查中；先寫，對改之前的程式（HEAD a3cc85330 的 build）跑兩條都失敗）：L-1——proc 一直把 `/w/x` 改名成 `/w/y`、再建空的 `/w/x`（再換回來），`ctl mount` 到 `/w/x`（唯讀與 `-w` 輪流）最多 300 次或 20 秒：一次「`done` 卻落在別處」都不能有、拒了不留掛載、`done` 的都 `ctl umount` 得掉（有時間差：一輪裡約 30～40 次 `done`、80～90 次 `landed at /w/y instead of /w/x` 拒、其餘是掛載點不在之類；舊版約 50 次 `done` 落在 `/w/y`）；L-3——PARENT 設定有 tmpfs `/s`（裡面放了檔），`start -in` 的 child：`ctl umount` child 的 `/s`、`/tmp`（都是 daemon 蓋在 PARENT tmpfs 上的新 tmpfs）拒、訊息寫 `over the parent's tmpfs`、兩處照舊疊兩塊；child 自己設定的 tmpfs `/t` 照卸得掉。toys.py 加 `swap` 模式。11-29 第 4 輪審查 L-A 加一條（改了、有測試、審查中；對改之前的程式（HEAD 4c6e71b05 的 build）失敗）：PARENT 可寫綁 `/a`、設定裡 tmpfs `/a/t`，`start -in` 的 child `ctl umount /a`（daemon 蓋在 `/a/t` 上的那塊跟著走）之後 `ctl mount` 6 次、再一個一個 `ctl umount`：都要卸得掉（舊版拿到那塊放出來的 id 的那幾個卸不掉）。11-30 起 child 從 PARENT 複製來的 `/a` 不准卸（見「child 從 PARENT 複製來的掛載 `ctl umount` 不卸」），這條改成 child 自己把 PARENT 的 `/a` 可寫綁到 `/b`、`ctl umount /b`（帶進來的 `/b/t` 與 daemon 蓋在上面的那塊一起走），其餘照舊；把 `copied_mnt` 在 `ctl mount`、`ctl umount` 兩處的整理都拿掉的 build 跑，這條失敗（新掛的拿到放出來的 id、卸不掉） |
| `umountin` | 見「child 從 PARENT 複製來的掛載 `ctl umount` 不卸」（【擬】；改了、有測試、審過一輪無高中風險；先寫，對改之前的程式（HEAD d4eb54745 的 build）跑 17 條裡 10 條失敗）：PARENT 可寫綁 `/w`、上面蓋唯讀的 `/w/.git`（夾）與 `/w/secret.txt`（檔）、唯讀綁 `/data`；child 自己有 tmpfs `/t` 與 bind（PARENT 的 `/w` 到 `/cw`）。拒、而且還掛著的：`/w/.git`、`/w/secret.txt`、`/cw/.git`、`/cw/secret.txt`（跟著 child 自己的 bind 帶進來的）、`/data`、`/w`、`/usr`；經 symlink（`/w/lnk -> .git`）照舊 `ELOOP`、遮罩照在；`ctl mount` 疊在 `/data` 上，第一次 `umount /data` 只卸上面那層、第二次拒。照舊卸得掉：`/t`、`ctl mount` 的 `/m`、`/cw`（底下帶進來的遮罩一起走）；PARENT 自己的 `/w/.git`、`/data` 照卸，child 的複本還在 |
| `jstart` | 見「`start -json`」（缺口 1 乙【擬】；改了、有測試、審查中；先寫，對改之前的程式跑 46 條裡 41 條失敗）：`start -json {…}` 起得來、env 真的進了那隻（`/proc/<PID>/environ`）、`status` 的 `aos_ctl_cmd` 是 `start -json <N bytes>`、`procs/<名>/config` 是 `-json (N bytes)`、env 不出現在 `status`、`procs/*/` 的資訊檔、daemon 的 log；舊寫法照起、`aos_ctl_cmd` 照原樣；15 種設定檔與 `-json` 拒得逐字一樣（role、網路 proc 是 init、網路 proc 不在、可寫 bind 裡兩層、可寫來源巢狀、不認得的鍵、init 以外的 `daemon_path`、名單檔寫錯、名單檔不在、重複的鍵兩種、沒關的字串（錯誤字不帶 env 的值）、尾巴的逗號、不是物件、100 層）；`start -in pa -json` 起得來、`-in` 的拒也一樣；`-in` 不在的 PARENT；`\n kill main KILL`（`LinesTooMany`）、`\r`、tab、NUL、字串裡的 0x01、`{…} kill main KILL` 都帶不進第二道、`main` 照活；沒內容、`-json` 後沒空白、沒 `-json` 的 JSON、JSON 當 PARENT、兩個 `-json`，`status` 都不露；剛好 131072 位元組在頁內位置 0、1、2049、4095 都一次到、131073 `WriteTooBig`、20 萬空白後的 `kill main KILL` 不做；13 萬位元組的 `[[[…` 當場 `ConfigBad nested deeper`；init 經 `$AOS_ROOT/ctl` 用 `-json` 起得來。11-29 審查 M1、L2 加 26 條（先寫）：22 種寫錯的行（沒寫 `start -json `、`-json{…}`、`start "{…}"`、`start x{…}`、`start /x{…}`、`start -jsn '{…}'`、`kill {…} KILL`、`kill main {…}`、`forget [-k] {…}`、`mount`／`umount {…}`、`start -in x{…} -json {}`、值是秘密的 `role`、`root_size`、tmpfs `size`、ns 條目（不是物件、沒 type、type 不是字串、不認得的 type）、`TOKEN=值` 當 env 名字、數字太大）各自的錯誤字對、`status` 與 log 都找不到 env 的值與數字原文；300 位元組的名字 `ProcUnknown <300 bytes>`、短名字照印、300 位元組的不認得的鍵 `<300 bytes>`；最後 env 哪裡都沒有。`CommandUnknown` 兩條要 aos-procfs 一起改。11-29 第二輪審查 L-a～L-d 加 14 條（先寫，對改之前 11 條失敗）：`argv[0]`、`stdout`、`cwd`、bind `src` 是 6 KB 的 `{"…` 時 `StartFailed exec／open／chdir／bind source <6013 bytes>`、`status` 與 log 找不到那串；短的 `argv[0]` 照印；`locks.cgroup` 的值寫不進去時 `CgroupLimitFailed memory.max (a value of N bytes)`、值不出現（沒有 cgroup 時略過）；`ProcAlive j1` 照印；`start -jsn name:a1 TOKEN=…`、`start 'name':'a1','TOKEN':'…'`、`start -in main -jsn TOKEN=…`、`start /a/b TOKEN=…`、`start /a/TOKEN=…`、兩行的 `start`＼n`TOKEN …` 的 cmd 都是 `start [-in main] <N bytes>`、錯誤字與 log 都沒有那個值；`start /nonexistent/plain.json` 的 cmd 與錯誤字照印 |
| `leftovers`（最後一定跑） | 沒有留下行程（daemon、起動那一層、天空裡的 toys.py；exe 跟 `build/bin/aos-daemon` 是同一個檔（dev＋inode）的也算，天空裡的那份 readlink 看到的是天空裡的路徑）、systemd unit、`aos-daemon-*` cgroup、掛載、`ipc` 組用的 SysV key 與 mqueue（11-27） |

## 【擬】（不清楚時選保守的，之後可改）

- **入口（11-30 T3，【擬】(使用者 11-30「都先按推薦」「做」；可以單獨撤)）**，細節見「入口：`.aos/kernel/exec` 與 `procs/<名>/.aos/kernel/exec`」：入口是靜態連結的 C 程式、daemon 讀進記憶體擺出來；前景、交呼叫者自己的 stdin/stdout/stderr（`.aos/entry/stdio`＋設定的 `stdio` 鍵；普通檔、管子這類經 daemon 開的管子由入口轉（審查 M1、審查第二輪；`/dev/stdout` 這類照用、SIGPIPE 照常），daemon 收來的 fd 只收 socket、終端機、`/dev/null` 一類；呼叫者那邊寫不進去時印一行、CMD 退 0 的改退 1；沒有 cgroup 時 CMD 結束後最多再抄 2 秒；stdin 是普通檔時把沒讀到的還回去；交 fd 的連線在 `start` 之後斷了就殺那隻，審查 L5）、125＝沒起、128＋N＝訊號；最上層的設定是 daemon 設定的 `exec_template` 或呼叫者的 `AOS_EXEC_CONFIG`，兩個都沒有就拒；`procs/<名>/` 的不用設定；名字 `exec-<pid>-<亂數>`；結束後 `forget -k`；不帶 `/` 的 CMD 在呼叫者這邊的 `/usr/local/bin:/usr/bin:/bin` 找；同時最多 64 組 fd 在等、60 秒過期。
- 設定檔的格式（json 鍵、天空每條一個 JSON 物件的寫法、`uid` 的意思、`locks` 的樣子）。
- `start` 的路徑是起 daemon 那一層看到的絕對路徑（init 住在自己的天空裡，未必知道那些路徑）。
- 天空表一行的寫法（`種類 來源 位置 ro|rw [locked]`），從 mountinfo 量、對回設定。
- init 天空裡放 daemon 目錄的位置預設叫 `/aos`；有 cgroup 時 cgroup 夾放旁邊的 `cgroup`（跟小世界一樣的擺法，`procs/<名>/cgroup` 的相對連結才通）。這兩個地方 init 的天空設定不能用（用了 daemon 起不來），`ctl` 的 `mount`／`umount` 也不准動。**（使用者 11-26 定：照這樣；11-26 再定位置可由 init 設定的 `daemon_path` 改，cgroup 夾跟著放 `dirname(daemon_path)/cgroup`）**
- 選舊做法的設定鍵叫 `daemon_access`（`mount`／`ptrace`，預設 `mount`），放在 init 的設定檔裡；其他 proc 的設定寫了就拒。**（使用者 11-26 定：照這樣；11-26 再定 `ptrace` 收掉，鍵只收 `mount`）**
- `status` 多一行 `init_access`**（使用者 11-26 定：留著；原名 `main_kernel_access`，11-26 改名）**；天空表的兩行寫成 `aos - <daemon_path> rw`、`cgroup <外面的路徑> <dirname(daemon_path)/cgroup> rw`。
- 小世界裡除了 `aos/` 還有 `cgroup/`（cgroup 夾的 bind）；`procs/<名>/cgroup` 是相對 symlink `../../../cgroup/p-…`，外面走 `/proc/<PID>/cwd/…`、init 走 `<daemon_path>/…` 都通。
- 工具檔叫 `ctl`，回饋在 `status` 的 `aos_ctl_*` 四行。
- 做的時候失敗的寫入回 `EIO`（原因只在 `aos_ctl_error`）；`kill` 的「做完」是訊號送出、不等它死；`start` 的「做完」是 exec 成功。
- init 重起時舊的那筆直接拿掉、同名起新的；它死的情形記在 `status`。
- init 起不來也算死一次，照重起規則走。
- ~~daemon 結束時不另給寬限~~、~~起動那一層被殺時 daemon 跟著走~~：**使用者 11-26 定**做成參數、預設照以前（`exit_grace` 0、`on_parent_death exit`）。參數名 `--exit-grace`、`--on-parent-death` 是 eca-aos 擬的（daemon職責「實作時定的」第 17 條）；daemon 設定檔的鍵名照第 19 條。
- 寬限裡再收到結束訊號不管、照樣等到期限（見「結束」）。
- `status` 多 `exit_grace`（`N s`）、`on_parent_death` 兩行（`config` 一行是使用者定的）。
- 內嵌的 init 設定，`procs/<名>/config` 寫 `<daemon.json>#/init`。
- daemon 設定檔沒有 `init` 但給了 `--init`：有 init。兩邊都沒有：有 daemon 設定檔就是沒有 init 的 daemon（使用者 11-26 定），只用參數就拒（見下）。
- `forget -k` 最多等 5 秒；不帶 `-k` 的 `forget` 碰到 cgroup 裡還有行程照舊是 `EIO`（做下去才知道，跟以前一樣），不是 `EINVAL`。
- `--cgroup auto` 重跑自己時只把 daemon 設定檔與 `--init` 的路徑換成絕對路徑，其他參數照原樣。
- proc 的 stdout／stderr 沒設就是 `/dev/null`（**使用者 11-26 定**；含 init；daemon 自己的 stdout 只印 export 那行（印完 daemon 與起動那一層都把 fd 1 換成 `/dev/null`，11-30【擬】，見上面「印完 export 那行就放開 stdout」）、stderr 只有 daemon 自己的訊息）；stdin 是 `/dev/null`；每隻 `setsid`。
- `AOS_ROOT` 只給 init（`daemon_path` 或 `/proc/1/cwd`）；其他 proc 不給（讀不到 daemon 的目錄），設定裡寫了也拿掉。`AOS_NAME` 每隻都給。**（使用者 11-26 定：照這樣）**
- 名字的意思是「根 kernel 的資料夾」（從自己站的地方看過去：init 是 `daemon_path`，外面是 `/proc/<PID>/cwd`）。11-26～11-30 這個變數叫 `AOS_DAEMON`（11-26 從 `AOS_ROOT` 改過去，見 [daemon職責-1126](../../../proto8/thinking/2026-11/26/daemon職責-1126.md) 第 8 條）；11-30 改回 `AOS_ROOT`【擬】（使用者 11-30「都先按推薦」，[完全體規劃-1130](../../../proto8/thinking/2026-11/30/完全體規劃-1130.md) 題 4），daemon 印的 export 那行也跟著改成 `export AOS_ROOT=…`。舊名 `AOS_DAEMON` 現在沒有特殊意思【擬】：設定的 `env` 寫了就當一般環境變數照傳（init 與其他 proc 都照拿到，daemon 不拿掉它）。proto8 的 `AOS_DAEMON` 是 proto8 自己的，跟這裡無關。
- `forget` 時那隻的 cgroup 夾裡還有它留下的行程就拒；`forget -k` 先清（**使用者 11-26 定**）。
- Landlock 的規則只管「建 block 裝置」一種，用意只在進一個自己的 domain；沒有 Landlock 的核心上 init 以外的 proc 一律起不來。
- subuid 最多用 65535 個（uid 0～65535）。
- 退出碼的分法（0／init 的碼／1／2）；`exit_code own` 時 init 結束的那種是 3。
- **以下是 11-26 init 改名、五個選項、`net` 這一輪 eca-aos 自己挑的**（使用者定的是：改名 init、舊名不收、`init` 可不寫、`on_restart_limit`、`daemon_path`、init 的 `locks.landlock`、`exit_code`、`net` 與它的預設 `none`）：
- 只用參數（沒有 daemon 設定檔）又沒給 `--init`：照舊拒、退出碼 2，說明裡提示寫一份不含 `init` 的 daemon 設定檔（例如 `{}`）；理由：只用參數多半是忘了 `--init`。
- 沒有 init 時 `status` 寫 `init: -`、`init_state: none (no init in the daemon config)`、`init_access: -`；其餘設定行照印（用不到）。
- `status` 多 `init_state`（`alive`／`dead`／`starting`／`none (…)`／`gone (restart limit reached: …; on_restart_limit stay)`）、`on_restart_limit`、`exit_code` 三行。
- `on_restart_limit stay` 時死掉的 init 留在表上（`dead`），要拿掉就 `forget`；要再起就 `restart-init`（使用者 11-26 加的）。
- `exit_code own` 的固定碼是 3（0／1／2 已有意思，3 是下一個）。
- ~~`daemon_path` 跟 `"daemon_access": "ptrace"` 一起寫就拒~~（`ptrace` 11-26 收掉，寫了本來就拒）。
- `daemon_path` 要「乾淨」（尾巴的 `/`、`.`、`..`、空段都拒），不幫忙改寫；在唯讀 bind 底下的 `daemon_path` 不先擋，起的時候建不了掛載點就照「起不來也算死一次」。
- init 寫了 `locks.landlock: true` 而 Linux 沒有 Landlock：daemon 起不來（退出碼 2）。
- `locks` 檔的寫法：`net: none (own netns, loopback only)`／`net: host (the daemon's network namespace)`；init 進 Landlock 時第一行尾巴加 `init asked for it (locks.landlock true)`、沒進時寫 `landlock: none (init)`。
- 打開 lo 用 `ioctl(SIOCSIFFLAGS)`（不用 netlink、不用 `ip`）；在子行程 `unshare(CLONE_NEWNS)` 之後、丟 caps 之前做。
- daemon 的 stderr 訊息裡 init 寫作 `init`（例 `started main (pid …, init)`、`restarting init main`）；`--restart-limit` 的說明文字照舊寫 `more than --restart-limit N`。
- **以下是 11-26 seccomp、疊 daemon 這一輪 eca-aos 自己挑的**（使用者定的是：每隻 proc 預設上內建的擋單、擋的回 `EPERM`、建 namespace 與 mount 那一族不擋（為了疊 daemon）、`"off"`、自己的名單檔、init 也一樣、`locks` 檔那一行）：
- 擋單裡的取捨：`kcmp`、`pidfd_getfd` 擋（跟 ptrace 同一類）；`move_pages`、`migrate_pages` 擋、`mbind`／`set_mempolicy`／`get_mempolicy` 放（只動自己）；`io_uring_*` 擋（使用者沒列，照 Docker 現在的預設）；`personality` 照 Docker 只放五個值；`create_module`、`get_kernel_syms`、`query_module`、`_sysctl` 這些核心早拿掉的也列（不花什麼）。
- 別的架構（i386 的 `int 0x80`）與 x32 的號碼：整個行程殺掉（`KILL_PROCESS`），不是 `EPERM`。
- `"seccomp": "builtin"` 也收（跟不寫一樣）。
- 名單檔的格式 `{"default": "allow", "deny": [...]}`／`{"default": "deny", "allow": [...]}`，兩種都做了；名單不疊在內建的擋單上；重複的算一個；名字只認 x86_64 的；只能 x86_64 編（別的架構 `#error`）。
- `locks` 那行的寫法：`seccomp: builtin (44 syscalls denied with EPERM, personality limited to safe values, AF_VSOCK sockets denied; other arch and x32 calls kill the process)`、`seccomp: off`、`seccomp: <路徑> (default allow, N denied with EPERM; …)`／`(default deny, N allowed, the rest EPERM; …)`。
- seccomp 上在 chdir、接好 0／1／2 之後、`execve` 前一刻（使用者說的是「Landlock 之後、exec 前最後一步」）。
- `--cgroup PATH`／`"cgroup": "/path"`：給的夾用不了就起不來（退出碼 2），不悄悄變 `off`；路徑要絕對；`status` 寫 `realpath` 後的路徑。
- 疊 daemon 的界線寫成 `nest` 組的測試（照實記下「起不來、在哪一步」），沒有為了讓它起來放寬任何預設。
- **以下是 11-26 審查三條與五樣這一輪自己挑的**（使用者定的是：停止訊號只收外面〔`ssi_pid` 0 且 `SI_USER`／`SI_KERNEL`〕與 init 送的、uid 0 殺得掉 init 與兄弟先接受並寫進 README 與 `locks`、測普通 proc 寫不到 init 的 ctl、卡住時不再無限等、`ns.json` 的 `by`／`at` 四種值、overlay、合併目錄 B 的測試與 A 的寫法、`restart-init` 的規則、介面宣告的位置與三個檔）：
- init 送的停止訊號另外要 `ssi_code` 是 `SI_USER` 或 `SI_TKILL`（寄件人 PID 由核心填）；剛死掉的那隻 init 的 PID 也認（它死前送的訊號可能在收屍後才讀到）。
- 不理的停止訊號每個記一行 log（寫寄件人 PID、表上的名字、`si_code`）。
- `locks` 的 `signals:` 那行只寫在 uid 0 的普通 proc 上（init、subuid 的不寫），寫法 `signals: can signal init and other uid-0 procs (Landlock ABI N has no signal scoping; the daemon ignores stop signals from it)`。
- 逾時或失敗時送 SIGKILL 後最多等 0.5 秒（幫手正常結束最多等 1 秒），沒走就留給主循環；刪不掉的 cgroup 夾主循環每秒再試、daemon 結束時再刪。
- `ns.json` 的 `at`：起動時的各筆都用「天空組好、量表」那一刻；`locked` 跟帶它進來的 bind 同一刻；對不上設定的 `unknown` 筆沒有 `by`、`at`。
- overlay：`lower` 至少兩個（最多 500 個是 Linux 的上限，不是【擬】）、第一個在最上面；文字表的來源用 `:` 接；只收 `type`、`lower`、`dst`。
- `restart-init`：沒有 init 的 daemon、同名的一般 proc 在表上都是當場 `EINVAL`；`init_restarts` 與 `init_deaths_in_window` 都歸零；起不來回 `EIO`、不自動再試、`init_state` 寫 `gone (restart-init failed: …)`。
- 介面宣告的三個小檔內容後面帶換行；`commands` 照收的字列、不隨狀態變。
- **以下是 11-26 第 40～45、50 條這一輪自己挑的**（使用者定的是：正式要求 6.12、舊版照跑、`status` 多一行英文警告；不用 bwrap、記原因、列待辦、seccomp 註解記對照的清單；bind 的可選 `beneath`（`RESOLVE_BENEATH`）、`ns.json` 的 `real`；init 重起前殺舊 init 的 cgroup、沒 cgroup 時寫明做不到；外面那一層改 slave、天空那份 private、要實測；收掉 `daemon_access: ptrace`、寫了起動就拒；`kill` 送給整個 cgroup、沒 cgroup 送給行程組；`tmpfs` 與根的 `size`、預設不限；審查小事照建議修）：
- 警告行叫 `landlock_warning`、緊接在 `landlock_abi` 後、ABI 6 以上不出現；起動時 stderr 也記一行。
- `beneath`：SRC 要等於 `beneath` 或在它底下（照字串比）；`beneath` 自己照一般方式開（它路徑上的 symlink 照跟）；另加 `RESOLVE_NO_MAGICLINKS`；只有 bind 收；`ctl mount` 不加這個選項（ctl 的格式還在談）；`ns.json` 照寫 `beneath`。
- `real`：bind 與 `ctl mount` 是字串、overlay 是跟 `lower` 對應的陣列、init 的 cgroup 那筆是 cgroup 夾、tmpfs／proc／dev／aos 沒有；`locked` 的接在帶它進來那條的 `real` 後面；overlay 疊的時候交量過的那個 fd（Linux 6.14 以前是 `/proc/self/fd/N`；12-01 照原始碼更正，以前寫 6.8～6.12）；bind 與 overlay 都從同一個 fd 量與複製。
- `size`／`root_size`：值收「數字＋k／m／g」的字串或正整數、照原樣給 tmpfs；`0` 與 `%` 拒；根的叫 `root_size`、放設定最上層（不在 `ns` 裡加一條 `dst` `/` 的寫法）；`dev` 那塊不收；不寫＝Linux 的預設（實體記憶體的一半），不另外限。
- `kill`：`SIGKILL` 寫 `cgroup.kill`、其他照 `cgroup.procs` 逐一送（寫 `cgroup.kill` 失敗就退回逐一送）；那隻本身要活著（死了照舊 `ProcDead`）；拿著表的鎖送，收屍改成先 `waitid(WNOWAIT)` 看、拿鎖、再收（小事 1，沒有改用 pidfd）。
- init 重起前清 cgroup：最多等 2 秒；等不到空就記下來之後再刪、照樣起新的；`restart-init` 也清；沒 cgroup 時不做「殺行程組」的半套。
- 小世界墊在 `/proc`；起 proc 時根的 tmpfs 直接蓋在那份 mount namespace 的 `/` 上、再 `pivot_root(".", ".")`；`tmpfs`／`proc`／`dev` 改用 `fsopen`／`fsmount`。
- `daemon_access` 鍵留著、只收 `"mount"`；`status` 的 `init_access` 行留著（只剩 `mount <daemon_path>`）。
- `ctl` 交給主執行緒的事：60 秒還沒拿去做就取消、回 `Timeout … (cancelled, not done)`；已經在做就等做完。
- 擋 `daemon_path` 與 cgroup 夾的上層：`mount`／`umount` 的 DST 是它們的上層就 `PathReserved <DST> in init's ns is above …`。
- json 最多疊 64 層（設定檔、名單檔、init 設定）。
- 「天空裡看得到的外面資訊」、`ns_check` 不管 `locked`、Landlock 16 層、`exit_grace` 0 等於不通知：只寫進 README，程式沒改。
- **以下是 11-27 家機修測試這一輪自己挑的**（使用者交代的是：補齊名字表、評估改成編的時候產生、不改「不認得的名字」的行為、nest 殘留查清楚再修）：
- 系統呼叫名字表改成 `make` 時從 `asm/unistd_64.h` 產生（經編譯器的 `-E -dM`，不寫死標頭的路徑，Arch 與 Ubuntu 都找得到）；產生的不到 300 個就當沒裝標頭、`make` 失敗；每次 `make` 都重算一次，內容不同才換掉（11-29 改：原本靠標頭的修改時間判斷，11-28 pacman 把 linux-api-headers 更新到 7.3 卻保留舊的修改時間，表少了 `fchroot` 沒跟上，`seccomp` 組 3 項失敗；內容沒變時表的修改時間不動，`seccomp.o` 不會重編）。
- 比 6.6 新的 12 個呼叫（含 `listns`）沒加進內建的擋單（見「seccomp」）。
- `run.py`：某組拋例外時先收掉它起了還在跑的 daemon（SIGTERM、10 秒後 SIGKILL）、印一行 `NOTE`（不算一條測試）；`nest` 的「什麼都沒留下」照舊看全部（不只看自己起的），等待照舊 3 秒——查過不是等太短（見「測試」）。
- **以下是 11-27 最小方案 #1、#2 與對照 Codex、srt 這一輪自己挑的**（使用者定的是：照 A、aos-daemon 照最小方案做；元表的夾改 `.aos`、裡面不加 `__`；最小方案第 5 節第 8 條「IPC namespace 每隻都開、不做開關」是 fable 擬、使用者照方案放行的）：
- IPC namespace 每隻都開，init 與 `net host` 的也開；在 `unshare(CLONE_NEWNS)` 之後、開 network namespace 之前做；`locks` 多一行 `ipc: own ipc namespace (…)`；天空裡不另外掛 `/dev/mqueue`。
- 宣告夾（當時叫 `interfaces/`，12-01 改名 `decl/`）照搬舊的三樣，內容不變；舊的 `__meta` 不留（不做相容）。
- 跟 Codex、srt 對照後加進擋單與沒加的，見 [vs-codex-srt.md](vs-codex-srt.md)。
- **以下是 11-29 FUSE 不能當 overlay lower 這一輪自己挑的**（使用者定的是第 3 題甲：daemon 也拒 FUSE 當 lower）：
- 只擋 FUSE（`fstatfs` 的 `f_type` 是 `FUSE_SUPER_MAGIC`，含 fuseblk），其他檔案系統照收（理由見「合併目錄」C）；看開好的 fd（解開 symlink 之後）；錯誤碼 `EPERM`、`start` 照舊是 `EIO StartFailed`；`fstatfs` 本身失敗也當 `StartFailed overlay lower …`。bind 與 `ctl mount` 不擋。

- **以下是 11-29 `start -in`（第 5 題甲）這一輪自己挑的**（使用者定的是：殺 PARENT 連包裡、PARENT 死了包裡跟著走、路徑是 PARENT 天空裡的、uid 規則、先只給 init 與外面）：
- 每隻 proc 的夾都改成「夾寫上限、行程在 `self/`」（不只有包的那隻）：一律同一個樣子，`-in` 時不用搬行程；代價是讀行程要多一層 `self/`。
- `kill` 的 `KILL`、`TERM` 送整包，其他訊號只送 PARENT 自己的。
- `forget PARENT` 連包裡（死了的）一起拿；包裡有活的就拒、`-k` 一起殺。init 重起時舊 init 包裡的一起拿掉。
- PARENT 死時只殺包裡的 proc，不殺 PARENT 自己 `self/` 裡留下的孩子（跟以前「死了的 proc 留下的孩子用 `forget -k` 收」一樣）。
- （11-29 審查之後改）PARENT 的天空不再照字串重放，改成進它的 mount namespace 複製整棵樹（見「在另一隻的包裡起」）；PARENT 的可寫 tmpfs 上蓋一塊一樣大的新的、PARENT 那塊留在底下；daemon 的目錄與 cgroup 夾照裝置號認、卸掉；child 的路徑在 PARENT 裡開、一段 symlink 都不准；用 PARENT 的 uid、effective 只留 `SYS_ADMIN`、`SYS_CHROOT`；overlay 的層所在的掛載底下有別的掛載就拒；`proc`、`dev` 要 PARENT 也有，`tmpfs` 照收；`by` 寫 `parent`。
- `CONFIG_PATH`、`locks.seccomp` 名單檔照舊是外面的路徑；`stdout`、`stderr` 11-29 審查之後改成 PARENT 天空裡的路徑（可寫的 bind 或它的 tmpfs 上、一般的檔）。
- IPC namespace 不跟 PARENT 共用；seccomp 先上 PARENT 的、再上自己的。
- `procs/<名>/parent` 只有 `-in` 起的才有（`dirs` 組的檔案清單不用改）；沒加 `children`。
- 開不了某個 controller 給 `self/` 與包裡用時不算起不來，只記一行 log。
- **以下是 11-29 `net {"proc"}`（第 4 題甲）實作時挑的**：socket 預設 `/run/aos-net/ctl`；一問一答的格式（`attach <名字> <PID>`／`ok`＋一個 fd／`err <原因>`）；收送各 5 秒；fd 的四關（netns、user namespace 上一層是 daemon 的、擁有者是網路 proc 的 uid、不是它自己那份；**不查**兩隻拿到同一份——那是網路 proc 自己的事）；`locks.landlock: "scoped"` 與 `tun` 只給設定寫了 `"role": "net"` 的（11-29 審查 F3 收緊；以前誰都能寫），`role` 只有 `"net"` 一種、是頂層的鍵（不放進 `locks`：它不是一道鎖，是「這隻是什麼」）；`tun` 還要 `scoped`；包裡不准 `net proc`、不准在網路 proc 的包裡起、網路 proc 不准在包裡起；跟網路 proc **同 uid 的別的 proc** 也是它 user namespace 的擁有者（手上沒有那些 namespace 的 fd 就用不到；建議網路 proc 自己一個 uid），daemon 沒擋——11-29 審查 F1 之後只擋「跟它在同一份 netns 的」（拿網路那隻自己與在它包裡起的），別處同 uid 的照舊沒擋。
- **以下是 11-29 第三次審查 M1～M3 修補時挑的**：根的可寫複製只在「要建的那一層在根那塊掛載上、而且是 `EROFS`」時才做，根以外唯讀的地方照舊 `EROFS`（以前也建不了）；`ctl mount` 的「daemon 新做的」只算根（`tmpfs` 條目是 1777，用那隻的 uid 建得了）；路上逐段開用 daemon 的權限，只有「建」用那隻的 uid（跟 N4 一樣）；`ctl umount` 認「掛載 id＋放的位置」，id 用 mountinfo 那種（會重用，但只有 daemon 能在那份 namespace 裡掛卸，卸了就從記著的拿掉）；proc 搬走的掛載兩個位置都卸不了；拒的代號照舊 `MountFailed`／`UmountFailed`，`errno` 分別是 `ELOOP`（symlink）、`EACCES`、`EPERM`（不是 daemon 放的）、`EINVAL`（那裡沒掛東西）。
- **以下是 11-29 審查（F1～F7）修補時挑的**：F1 的拒用 `ConfigBad`（跟拿網路那隻自己同 uid 的那條同一種），不另開代號；F2 的拒是 `EIO`＋`MountFailed`／`UmountFailed`／`StartFailed`，主行程只開 user namespace（沒開 mount namespace）也拒；F4 只比 uid、不比「聽的行程在 X 的 cgroup 裡」；`RESOLVE_NO_MAGICLINKS` 加在共用的 `openat2_in`（組天空、跑的時候掛時找掛載點也一起收緊，跑過的測試都沒碰到）；F7 的 `err` 原因非 ASCII 換 `?`。

- **以下是 11-29 M-1 乙（可寫掛載裡的掛載只能在第一層）實作時挑的**：可寫的 `tmpfs` 也算可寫掛載（包自己的 `/tmp` 裡兩層以上的掛載一樣拒；外面看不到 tmpfs 裡寫的，但 proc 與在它包裡起的 child 看到的會被換掉）——**審查 6b0b00618 之後改成 daemon 自己開的 tmpfs 不算**（見那一節；主機 tmpfs 綁進來的照算）；bind 來源帶進來的子掛載**之後也查**（兩層以上拒）；`rw` bind、`proc`、`dev`、init 的 daemon 目錄也算要查的那一方；bind 來源帶進來的子掛載、`start -in` 抄來的 PARENT 的樹不查；只有 `ctl mount -w` 才查「會不會蓋住底下已有的掛載」（唯讀的照舊准）；起動時的拒用 `ConfigBad`（`EIO`），`ctl mount` 照舊 `MountFailed`；路上有 symlink 的（`start -in`、`ctl mount`）先報 symlink 那句；查不出落在哪個掛載上（照理不會）就拒。
- **overlay 換給法的 errno（12-01，可以單獨撤）**：第一層就失敗時只對 `EINVAL`（兩種 `lowerdir+`）與 `EBADF`（只有直接給 fd 那種）換下一種，另外 `/proc/self/fd/N` 那種在 `create overlay` 回 `EINVAL` 也換（審查 M1，6.4 以前）；其他照舊當真的錯；都失敗時報第一個（第 1 種的 `EBADF` 除外）、其他附在後面（審查 L1）。見「合併目錄」C 的「什麼時候換下一種」「都失敗時報哪個」。
- **`aos/ctl` 宣告的形狀（12-01，決策審查第 3 題，使用者「都先按照推薦做」；可以單獨撤）**：一種講法一個子夾（`aos/ctl/file/`）、拿掉 `kind`；寫檔那種多 `busy`（`EBUSY`）、`error`（`status aos_ctl_error`）兩個一行的小檔——這兩個檔的名字與內容寫法是這輪自己挑的；指令表搬到 `aos/procctl/commands`；入口改認 `ctl/file/path`。見「介面宣告」的「宣告的形狀」。
- **入口自己收 pending 的轉送訊號（12-01，可以單獨撤）**：`relay_drain`、`wait_exit` 每一圈用等 0 秒的 `sigtimedwait` 收；沒選 signalfd（要多一個 fd 一起 poll、改動較大）；見「入口」的「訊號碰上就緒的 fd」。

## 設定規矩（洞還在，靠設定避開）

使用者 11-29 18:42（經 main，逐字）「都先按照推薦」：下面兩個舊洞**選了寫規矩、不改程式**【擬】。daemon 不擋這兩種擺法；寫設定的人（或 pack 工具）要自己避開。**這兩條不是「已修」，洞都還在。**

1. **主機之後會掛東西的夾，不要可寫地綁進去**（例：家目錄裡的 `~/.gvfs`、`/media`、`/run/media`、`/mnt`，以及 sshfs、USB 自動掛載常用的夾）。
   - 原因：proc 起來**之後**主機才在那個夾底下掛上的東西，不會進 proc 的天空；proc 看到的是底下的空夾。proc 對那個空夾 `rmdir` 或改名，主機上的那個掛載就被卸掉（lazy）或搬走；它還能在原位置放自己的檔，主機以為那是掛載的內容。Linux 3.18 起，別的 mount namespace 裡刪掉或改名一個掛載點，掛在上面的會被拆掉。
   - 11-29 實測（經 daemon，`unshare -Urm --propagation shared` 當主機、proc 照預設的鎖、Landlock ABI 7、seccomp 都在）：`rmdir /w/m` 成功、主機那個掛載不見；`rename /w/m /w/m2` 再建 `/w/m` 寫檔，主機的掛載跑到 `H/m2`、主機在 `H/m` 看到 proc 寫的檔；深一層（`deep/m`）改名 `deep` 一樣搬走。**proc 起來時就已經在的掛載沒事**：會帶進天空、是掛載點，`rmdir`／改名都 `EBUSY`。Landlock、seccomp 都不擋。
   - 不改程式的原因：唯一的程式做法是可寫 bind 連底下的一起遞迴複製、設成 slave（主機之後掛的也會出現在天空裡、變成掛載點），等於推翻「天空不在背後跟著外面變」的決定，而且掛在第二層以下的照樣搬得動。
2. **要遮的東西，所在的夾只綁一次**。同一個主機夾可寫地綁在兩個地方（`/w` 與 `/w2`）時，只在 `/w` 遮了 `secret`，`/w2/secret` 照樣看得到、改得動；兩隻 proc 可寫地綁同一個夾、只有一隻有遮罩時，另一隻能把被遮的夾改名（遮罩跟著搬走），或拿一個空夾改名蓋掉遮罩的掛載點，讓有遮罩的那隻看到它做的夾。**別的 proc 也可寫地綁到它，就等於大家都看得到、搬得動。**
   - 不改程式的原因：綁兩次通常是故意要兩條路都通；跨 proc 的那種 daemon 本來就管不到（每隻 proc 各自一份 mount namespace）。pack 工具組包時遇到「同一個東西在別處還看得到」會印提醒（見 pack 實驗夾 README 規矩 10）。

## 還沒做的

- **可寫來源不能巢狀**：【擬，main 加；可以單獨撤】改了、有測試、審查中，見同名一節；相等的來源（A4，遮罩只蓋一條路徑）待使用者定（見那一節「相等」）。
- **可寫 bind 的來源底下、proc 起來之後主機才掛上的掛載（中風險，11-29 第 2 輪審查經 daemon 量過；待使用者定，還沒改）**：**更正**：之前這裡寫「daemon 複製來源時不帶底下的掛載」，對 proc 起來時已經在的掛載是錯的——第 2 輪審查拿 daemon 量（`unshare -Urm --propagation shared` 裡起 daemon，審查的腳本在 main 的暫存夾 `exp/d.py`）：起動時來源底下已經有的掛載**有帶進天空**、在 proc 那份裡是掛載點，`rmdir`、改名都 `EBUSY`（第一層的照准、兩層以上的照「bind 來源帶進來的子掛載也查」拒）。審查那次是 daemon 跑在別人開的 user namespace 裡（走 `EINVAL` 那條）；照「daemon 握著的那一層跟著外面走」那節，外面的掛載進到 daemon 那一層時本來就會被鎖住，所以平常 daemon 應該也是走連底下的一起複製（「bind 來源帶進來的子掛載也查」那段說「只有兩種」可能說窄了）——這點沒另外量。**真的洞**是 proc 起來**之後**主機才在可寫綁進來的夾底下掛上的東西（插 USB、`sshfs`、gvfs 這類）：天空不跟外面的掛卸（使用者定的「天空不在背後跟著外面變」，複製來的掛載設 private），proc 那份裡那個位置只是一個普通的空夾；proc 對它 `rmdir` 或改名照准，核心照 dentry 處理，**主機上的那個掛載就被卸掉（`rmdir`）或跟著搬走（改名）**，原路徑空出來、proc 可以在那裡放自己的東西，主機上的人照原路徑看到的是 proc 放的。Landlock 與 seccomp 都擋不到（`rmdir`、`rename` 在 proc 可寫的夾裡本來就准）。可能的改法：(1) 可寫 bind 一律連底下的一起複製、而且設成 slave（主機後來掛的也傳進來，在 proc 那份裡是掛載點、`EBUSY`）——等於推翻「天空不在背後跟著外面變」那個決定（天空表會在背後變、proc 看得到主機後來掛的內容），而且傳進來的若在兩層以上，照樣能搬走中間那層（第一層規則管不到之後才來的），只擋得住第一層的；(2) 不改程式，寫成設定規矩：「主機之後會在底下掛東西的夾（家目錄、`/media`、`/run/user/…` 這類）不要可寫地整個綁進去」，只綁真的要寫的子夾。等使用者定。
- `start -in` 的 child 看不到 PARENT 的 `tmpfs` 裡的東西（蓋一塊新的空的；PARENT 在它的 tmpfs 底下掛的東西也看不到）；PARENT 剛好在改名時起 child 可能 `StartFailed … try again`（對不上就失敗、不猜）；child 在 PARENT 可寫的 bind 底下的 `dst` 若不在，daemon 照舊用自己的權限建掛載點（空夾或空檔，不是照 PARENT 的 uid）；PARENT 起來之後 `ctl mount`／`umount` 的變化不會跟到已經起了的 child；普通 proc 自己叫不了 `start -in`（沒有 `ctl`；要給的話是另一題）；「PARENT 死了、包裡還活著」時 `forget` 的拒沒有測試（只在收屍前那一下子）。

- seccomp 只有 x86_64；名單只認名字（不收號碼、不看參數；內建的擋單只有 `personality` 看參數）。
- **疊 daemon 照預設的鎖起不來**（見「疊 daemon」）；放寬要使用者定。外面那份把 proc 的 cgroup 夾交給它、綁進天空：量過、沒做（由深到淺刪 11-29 為 `start -in` 做了）。
- 網路只有 `none`（只有 lo）與 `host` 兩種；要「有網路但不是外面那個」（veth、slirp、指定介面）這版沒有。
- 擋訊號、abstract socket：要 Landlock ABI 6（Linux 6.12 以上）；這台 6.6 擋不住，程式在 ABI 6 以上會自動加。
- `start` 的路徑用天空裡的路徑（照 init 自己的天空換算）：這版只收外面的路徑。`start -json`（11-29）只拿掉了「設定檔本身要外面的路徑」，設定裡的 bind 來源、名單檔照舊是外面的路徑；照寫的人的天空解（甲，第 47 條）是方向題、還沒定。
- 天空表只在起動與跑的時候掛／卸之後量；proc 自己改不了天空（沒有 caps），所以這兩個時候以外不會變。
- 一個很慢的天空（例如 bind 的來源卡在別的 FUSE 上）會讓主執行緒等到 10 秒逾時，這段時間其他 `start` 也排著（之後不再卡：見「bind 來源卡住時」）。卡住的行程沒放開前，daemon 結束時 Linux 要等它們走，daemon 才真的消失。
- 6.6 上 uid 0 的 proc 殺得掉 init 與兄弟（先接受，見「已知限制：uid 0 的 proc」）。
- **bwrap／runc 有、我們還沒有的**：見上面「為什麼不用 bwrap」那張表（`/dev/pts` 與終端機、`/dev/shm`、UTS／cgroup namespace、每隻自己的 PID namespace、遮 `/proc`、rlimit 等；IPC namespace 11-27 做了）。
- `ctl mount` 沒有 `beneath`（只有設定檔的 bind 有）；`overlay` 的 `lower` 也沒有。
- daemon 在 `$XDG_RUNTIME_DIR/aos-daemon/<名字>` 放固定位置的連結（daemon職責第 50 條）：daemon 還沒有名字設定，這版沒做；先照上面「寫 `ctl` 前先對一下 PID」。
- daemon職責第 38 條（proc 預設用 subuid、除 init 禁 uid 0）、第 47 條（`start`／`mount` 的路徑照寫的人的天空解）：還在跟使用者談，這版沒動；第 48 條（`events`）11-29 照調查的乙做了【擬】（見「事件流 `events`」；甲 `ctl wait`、丙 `state` 給 poll 沒做）；`aos/ctl` 宣告的形狀 12-01 照推薦做了【擬】（見「介面宣告」的「宣告的形狀」；第 3 條 init 的 socket 等寫 init 時做）。第 49 條（FUSE kernel）：待辦。
- `on_main` 取消那條沒有測試（要讓主執行緒卡 60 秒以上才碰得到）。
- 審查小事 13 的另一半（`daemon當容器-1125` 被取代的舊紀錄標註）在 proto8/thinking，不在這個夾，這輪沒動。
- 沒試過：沒有 Landlock 的核心（含 init 寫 `locks.landlock: true` 時的拒）、沒有 systemd --user 而 `--cgroup auto`（照程式會寫 `off (no systemd --user …)`）、cgroup v1、沒開 IA32／x32 的核心（`seccomp` 組的「`off` 時照通」那兩條會不一樣）。

## 要使用者定的

1. ~~ctl 的錯誤要不要等做完才回~~：使用者 11-26 定「要」。aos-procfs 加了「做完才回」的 ctl，這裡用上了（見上面「寫入等做完才回」）；還要看的只剩 errno 挑 `EIO` 可不可以。
2. ~~init 留 CAP_SYS_PTRACE 可以嗎~~：使用者 11-26 選「掛進 init 的天空、不給權限」，並保留舊做法；11-26 再定舊做法（`daemon_access: ptrace`）收掉（第 45 條）。做好了（見上面「init」）；`/aos`、`/cgroup`、`daemon_access`、init 以外不給 `AOS_DAEMON`（改名自 `AOS_ROOT`；11-30 又改回 `AOS_ROOT`【擬】）、`init_access`，使用者 11-26 都說照這樣。
3. **ABI 3 擋不住訊號**：~~init 以外的 proc 能對 daemon 送 SIGTERM（daemon 一收就整片收掉）~~ 使用者 11-26 定：daemon 只收外面與 init 送的停止訊號（做好了，見「結束」）；uid 0 的 proc 殺得掉 init 與兄弟**先接受**（README「已知限制：uid 0 的 proc」、`locks` 檔照實寫）。預設 uid 要不要改成 subuid 是另一題（使用者還沒定）。
4. ~~小世界裡放 `cgroup/`~~：使用者 11-26 定「照現在這樣」。開關照第 7 條「直接擺進資訊」，這版是把 cgroup 夾 bind 進小世界、用相對 symlink 指過去；所以 `/proc/<PID>/root` 會看到 `aos`、`cgroup` 兩個夾。
5. ~~資訊夾用 `slots/<i>/` 加 symlink~~：使用者 11-26 定 `procs/<名>/` 是真的夾、`forget` 就消失。aos-procfs 加了 `remove_tree`，這裡用上了（見上面「`procs/<名>/`：真的夾」）。
6. **疊 daemon 要放寬哪一道**（11-26 量的，見「疊 daemon」）：照預設的鎖，proc 裡的 daemon 起不來。能選的（各有代價，都沒做）：
   - a. 讓某隻 proc 不進 Landlock（例 `locks.landlock: false` 只准給要疊 daemon 的 proc；現在使用者定的是「不能關」）——代價：那隻讀得到旁邊 proc 的 `/proc/<PID>/root` 這類東西少了一道擋。或等 Landlock ABI 6 以上（Linux 6.12+），改成只管 signal／abstract socket、不管檔案系統的 domain：照 Linux 原始碼，新的核心只在 domain 管了檔案系統權限時才擋 mount（**沒實測**，這台 6.6 做不到）。
   - b. uid：疊 daemon 的 proc 用 subuid 的 uid（`"uid": 1` 之類，現在就能寫），或給它留 CAP_SETFCAP（讓 uid 0 對照得了自己）。前者不用改程式。
   - c. 天空的 `dev` 加 `/dev/fuse`（例 `{"type": "dev", "dst": "/dev", "fuse": true}`）。
   - d. cgroup：外面那份把那隻的 cgroup 夾交給它的 uid、綁進它的天空、收尾由深到淺刪（裡面那份的 `--cgroup PATH` 已經做了）。
   量過 a＋b（uid 1）＋c 一起放寬時，裡面那份起得來、init 讀得到目錄、能 `start` 一隻、收 SIGTERM 時整片走光；再加 d 時 cgroup 也用得了。
7. **seccomp 名單寫了 daemon 不認得、但跑的那台 Linux 有的名字，怎麼辦**（11-27 提）：名字表現在跟**編 daemon 那台的標頭**一樣新（見「seccomp」），所以這種情形只剩「標頭比 Linux 舊」（例：Ubuntu 標頭 6.8、核心換成 6.11 以上的 HWE），或名單檔從新的機器帶到舊的機器編的 daemon。現在一律 `ConfigBad`（`start` 是 `EIO`、init 的名單就 daemon 起不來）。能選的：
   - a. **照現在：一律拒**。明確、打錯字馬上知道；代價是名單檔換台不一定能用，要重編 daemon（裝新標頭）或改名單。
   - b. **一律略過、`locks` 那行記下略過了哪些**。名單檔到處能用；代價是 `default allow` 的 `deny` 清單裡被略過的呼叫**其實沒擋**（Linux 有它就放行了，寫的人以為擋了），打錯字也只在 `locks` 看得到。
   - c. **看方向**：`default deny` 的 `allow` 清單裡不認得的略過（那個呼叫照樣 `EPERM`，只會更嚴）、記在 `locks`；`default allow` 的 `deny` 清單照舊拒（不悄悄少擋）。代價：`allow` 清單打錯字時程式跑起來才 `EPERM`，要看 `locks` 才知道。
   - d. **名單也收號碼**（例 `335` 或 `"nr:335"`）：標頭沒有的名字由寫的人自己給號碼，不認得的名字照舊拒。代價：格式多一種寫法；號碼寫錯不會被發現。可以跟 a 或 c 合用。
8. **跟 Codex、srt 對照後「他們擋、我們沒擋」的那幾樣**（11-27）：`AF_VSOCK` 已經加了【擬】；其餘（srt 擋「再開 user／mount namespace 與 mount 那一族」、srt 擋 `AF_UNIX`、Codex 擋連網那一組、兩邊都有的每隻自己一個 PID namespace、`.git` 以外的點檔自動唯讀）各有衝突或代價，選項寫在 [vs-codex-srt.md](vs-codex-srt.md)「給使用者挑」。**使用者 11-27 午經 main 轉述「都先用推薦」**：第 1 條（再開 user／mount namespace）甲＝照舊不擋、第 4 條（每隻自己一個 PID namespace）等要同時跑好幾隻 pi 時再做、第 5 條（`.git` 以外的點檔）`aos-pi` 先只鎖 `.git`；第 2、3 條本來就建議不做。
9. ~~**可寫綁進去的夾底下，proc 起來之後主機才掛的東西**~~（11-29 第 2 輪審查，中風險）：使用者 11-29 18:42「都先按照推薦」→ **寫成設定規矩、不改程式**【擬】，見「設定規矩（洞還在，靠設定避開）」第 1 條。**洞還在。**
10. ~~**同一個夾可寫地掛兩次（A4）**~~：使用者 11-29 18:42「都先按照推薦」→ **寫成設定規矩、不改程式**【擬】，見「設定規矩（洞還在，靠設定避開）」第 2 條；daemon 照舊准。**洞還在。**
11. ~~**`ctl umount` 卸 `start -in` 的 child 從 PARENT 抄來的掛載**~~（11-29 第 4 輪審查 L-B）：使用者 11-30「都先按推薦」→ 甲【擬】，見「在另一隻的包裡起」底下「child 從 PARENT 複製來的掛載 `ctl umount` 不卸」（改了、有測試、未審）。
