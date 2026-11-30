家機小實驗 T5（11-30）：「`aos-boot root/`」能不能就是一行沒改的「`aos-exec root/`」——一個 `root/` 夾（30 行，五個檔），用現成的 aos-exec 跑它就起出根 kernel（現成的 aos-daemon＋一個小 init）、印出 `export AOS_ROOT=/proc/<PID>/cwd`；之後 kernel-exec-1129 的 `aos-run CMD --kernel $AOS_ROOT`（與 `…/procs/<名>`）照用。`run.py` 20 項，兩次都 20 過、0 敗。

# aos-boot-1130

← [proto9](../../README.md)｜計畫：[完全體規劃-1130](../../../proto8/thinking/2026-11/30/完全體規劃-1130.md)（T5）｜用到的（一行都沒改）：[aos-exec](../../cpp/aos-exec/README.md)、[aos-daemon](../../cpp/aos-daemon/README.md)（入口 `.aos/exec`、`exec_template`）、[kernel-exec-1129](../kernel-exec-1129/README.md) 的 `aos-run`

沒改任何現有的程式或檔（`cpp/` 底下、kernel-exec-1129、pack-1129 都沒動，也沒重新 make）。沒用 sudo、沒裝東西。我自己定的標【擬】。

## 先講結論

- **成**：`aos-exec root/` 就是開機。aos-exec 照 `root/_entry`（一行 JSON 字串 `".aos/exec"`）轉到 `root/.aos/exec`（一行 JSON argv：`["../../../../cpp/aos-daemon/build/bin/aos-daemon", "../daemon.json"]`），exec 進 aos-daemon；daemon 照 `root/daemon.json` 起來（init＋`exec_template`），stdout 第一行印 `export AOS_ROOT=/proc/<PID>/cwd`（B1～B3）。之後 `aos-run /bin/sh --kernel $AOS_ROOT -c …` 起最上層的 proc、輸出與退出碼 7 傳回（K1、K2）；`aos-run … --kernel $AOS_ROOT/procs/init` 在 init 的包裡起（`start -in`，K3）。
- **要改現有程式才好的**：沒有非改不可的。不順手的有三件（〈不順或要知道的〉第 1～3 條）：export 那行之後 daemon 不關 stdout，所以 `eval "$(aos-exec root/)"` 永遠不回來；aos-exec 預設找 `_entry`、kernel 的入口叫 `.aos/exec`，要多一個 `_entry` 才能 `aos-exec root/`；`aos-run --kernel root/`（配方）跟 `--kernel $AOS_ROOT`（活的）是同一個叫法、做的是兩件不同的事。

## 怎麼跑

```
cd proto9/experiments/aos-boot-1130
python3 run.py                    # PASS／FAIL 一行一項，最後一行 SUMMARY
python3 run.py --n 5 --boots 2    # 少量幾次
```

暫存夾在 `$TMPDIR`（沒設就是 `~/.aos/scratch/aos-boot-1130`）底下的 `run-XXXX`，跑完刪掉。`run.py` 起的每個 daemon 都經 `aos-exec root/`（或它的變形）起，停的時候只對起它的那個 PID 送 SIGTERM；最後一項 `residue` 查沒有留下行程、沒有留下 scope。repo 裡不寫任何東西（`results/` 是我手動把兩次輸出存下來的）。

手動：

```
$ proto9/cpp/aos-exec/build/bin/aos-exec proto9/experiments/aos-boot-1130/root/ > boot.out 2> boot.log &
$ eval "$(head -n 1 boot.out)"                       # export AOS_ROOT=/proc/<PID>/cwd
$ proto9/experiments/kernel-exec-1129/aos-run /bin/sh --kernel $AOS_ROOT -c 'echo hi; exit 7'
$ kill %1                                            # 停：對 aos-exec 的 PID 送 SIGTERM
```

bash 也可以這樣，不用暫存檔（G2）：`exec 3< <(aos-exec root/ 2>boot.log); read -r l <&3; eval "$l"`，停用 `kill $!`。

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| `root/_entry` | 1 行：`".aos/exec"`。aos-exec 給資料夾時預設找 `_entry`，這行把它轉到 kernel 的入口 |
| `root/.aos/exec` | 1 行 JSON argv：aos-daemon 與 `../daemon.json`（相對路徑從 `root/.aos` 算） |
| `root/daemon.json` | 26 行：`init`（內嵌，`/usr/bin/sleep infinity`，天空只有 `/usr`、`/lib64`、`/dev`、`/proc`）與 `exec_template`（最上層 proc 的天空：`/usr`、`/etc`、`/bin` 等 symlink、`/dev`、`/proc`、16m 的 `/tmp`）；其他鍵都用預設 |
| `root/.aos/interfaces/aos/description` | 1 行說明：跑這個入口會起一個新的 daemon，入口不收 CMD |
| `root/.aos/interfaces/aos/exec/format` | 1 行：`aos-exec`（`aos-run` 看這個決定要不要交給 aos-exec） |
| `run.py` | 測試：20 項，印 PASS／FAIL 與 SUMMARY，量花費，查殘留 |
| `results/run-1.txt`、`run-2.txt` | 兩次 `python3 run.py` 的完整輸出（11-30，家機） |

**小 init 沒用 kernel-exec-1129 的 `kinit.py`**【擬】：它要一個外面可寫的夾（`KINIT_HOST_KOUT`、綁在 `/kreq`、`/kout`），那是每次跑時才有的路徑，寫不進放在 repo 裡、固定不變的 `daemon.json`（daemon 設定不展開環境變數）。這次的 init 只是 `sleep infinity`：開機這件事用不到它做任何事（`aos-run` 經 daemon 自己的入口，不經 init）。要 init 真的做事，`root/` 就得多帶 init 的程式與它可寫的地方。

## 五個問題

### 1. 現成的 aos-exec 不改能不能開機？`root/` 要有什麼？

能（B1～B3、R4）。`root/` 五個檔、共 30 行（上表）。真正做事的只有兩個：`.aos/exec`（1 行）與 `daemon.json`（26 行）。`_entry` 是為了 `aos-exec root/` 這種寫法才要的（見〈不順或要知道的〉第 2 條）；`aos-exec root/.aos/exec` 不用它（R4）。兩個說明檔是給 `aos-run` 與人看的，開機用不到。

aos-exec 在這裡做的事：cd 進 `root/.aos`、exec aos-daemon，PID 不變。aos-daemon 用 `--cgroup auto`（預設）經 `systemd-run --scope` 重跑自己時，把設定檔路徑換成絕對路徑，所以 `ps` 看到的是 `aos-daemon …/root/.aos/../daemon.json`（B3）。`root/` 後面再給的字照樣交給 daemon 當參數：`aos-exec root/ --cgroup off` 起一個沒有 cgroup 的（R2）。

### 2. 前景還是背景？呼叫的人怎麼拿到 `AOS_ROOT`？呼叫的 shell 走了 daemon 怎樣？

- **前景**：aos-exec 的 PID 就是 daemon 的起動那一層（launcher），daemon 是它的孩子（B2）。對這個 PID 送 SIGTERM，daemon 與 init 都結束、退 0（B4）。
- **`AOS_ROOT`**：daemon 在 stdout 印一行 `export AOS_ROOT=/proc/<daemon PID>/cwd`，然後 **stdout 一直開著**。所以呼叫的人只能讀第一行、不能讀到 EOF：`eval "$(aos-exec root/ | head -n 1)"` 3 秒後還在等（G1，`head` 走了，daemon 還拿著管子寫的那頭）。行得通的：stdout 導到檔再讀第一行（`run.py` 這樣做）；bash 的 `exec 3< <(aos-exec root/); read -r l <&3; eval "$l"`（G2）。
- **那行來的時候 init 還沒起好**：daemon 先印那行、再起 init。兩次的 B2 都是那行來時 `init_state: starting`，約 1.4～2.6 ms 後才 `alive`。`aos-run --kernel $AOS_ROOT` 不經 init，不受影響；要靠 init 的人得自己等。
- **呼叫的 shell 走了**：
  - 互動 shell 裡 `aos-exec root/ > f &`（背景工作），終端機關掉：bash 收到 SIGHUP、轉給它的工作，daemon 結束（log `exiting (got SIGHUP), code 0`，G3）。在前景跑、按 Ctrl-C 也一樣會結束（daemon README「結束」）。
  - 非互動的 shell（腳本）結束時不送 SIGHUP，背景的 daemon 照跑，成了沒人管的行程，要自己記 PID 停。
  - **現成就有的背景寫法**：`setsid -f aos-exec root/ > f 2> log`。終端機關掉之後 daemon 還在，`aos-run --kernel /proc/<PID>/cwd` 照用（G4）；停它要對 launcher 送 SIGTERM，launcher 是 export 那行的 PID 的父行程（G5）。daemon 自己沒有「起好就回」的模式，也沒有固定的位置記它的 PID（daemon README 寫了 `$XDG_RUNTIME_DIR/aos-daemon/<名字>` 這版沒做）。

### 3. `root/` 本身照佈局算不算 kernel？「開機」是不是就是「跑根配方的入口」？

照佈局算：有 `.aos/exec`、`.aos/interfaces/aos/description`、`.aos/interfaces/aos/exec/format`（L1）。開機就是跑它的入口（B1、R4）。

但兩種意思疊在同一個叫法上，**會撞**（R1、R3，量的）：

| 叫法 | K 是什麼 | 入口做的事 |
|---|---|---|
| `aos-run CMD --kernel $AOS_ROOT` | 活的 kernel（daemon 的目錄） | 在這個 kernel 裡起 CMD，等它結束 |
| `aos-run CMD --kernel root/` | 配方 | **起一個新的 daemon**（新的根 kernel），CMD 被 daemon 當成第二個設定檔拒掉：`only one daemon config file may be given (../daemon.json, /usr/bin/true)`，退 2 |
| `aos-exec root/`（不給 CMD） | 配方 | 起一個新的 daemon，前景、不回來；再跑一次就是第二個根（R3：兩個 daemon、兩個 `AOS_ROOT`） |

也就是：同一個 `--kernel K`，K 是活的時入口的意思是「在我裡面跑 CMD」，K 是配方時入口的意思是「把我起起來」。後者不收 CMD、不會結束、每跑一次多一個。pack 那邊是另一種做法：pack 夾（配方）的 `.aos/exec` 是 `pack run`，「起一個私用 daemon、跑 CMD、收掉」，所以 `aos-run CMD --kernel <pack 夾>` 照樣是「跑 CMD」的意思。根配方要是也照 pack 那樣（入口＝起 daemon、跑 CMD、收掉），`--kernel root/` 就跟 `--kernel $AOS_ROOT` 對得上，但那就不是「開機後留著」。這是方向題，我沒定，給使用者：
- 配方與活的 kernel 用同一個入口名、同一個叫法，入口自己的意思不同（現在這樣）；
- 配方的入口照 pack 那樣「起、跑 CMD、收」，開機另外一個名字或旗標；
- 配方不算 kernel（`.aos/exec` 不放在配方上，開機用 `aos-exec root/` 只靠 `_entry`）。

### 4. 花費（家機 Ryzen 7 9800X3D、Linux 6.18.63；兩次 `run.py`）

| 量的 | 第 1 次 | 第 2 次 |
|---|---|---|
| `aos-exec root/` → 讀到 export 那行，每次 run 的第一個（B1） | 56.5 ms | 31.5 ms |
| 同上，之後連續 5 次的中位數 | 10.0 ms（9.4～10.5） | 9.9 ms（9.5～10.1） |
| 對照：`aos-daemon root/daemon.json` 直接起，5 次中位數 | 9.4 ms | 10.1 ms |
| **`aos-run /usr/bin/true --kernel $AOS_ROOT`**，20 次中位數 | **14.02 ms**（13.36～15.51） | **13.62 ms**（13.14～15.09） |
| 對照：`$AOS_ROOT/.aos/exec /usr/bin/true`（不經 `aos-run`），20 次中位數 | 2.04 ms | 2.11 ms |

aos-exec 多花的看不出來（跟直接起 daemon 差在雜訊內，kernel-exec-1129 量過 aos-exec 本身約 0.5 ms）。開機的時間大多是 daemon 自己（經 `systemd-run` 重跑、組小世界、掛 FUSE）。第一次比較慢的原因沒查。`aos-run` 那 11～12 ms 是它自己的 Python 啟動（跟 kernel-exec-1129 的 T3 那列一樣）。

### 5. 不順或要知道的

1. **export 那行之後 stdout 不關**（G1）：daemon 印完那行沒關 fd 1，起動那一層（launcher）也一直拿著同一個 fd 1（手查：兩個的 `/proc/<PID>/fd/1` 都指著呼叫者給的那個檔；init 的是 `/dev/null`），`$(…)`、`| head -n 1` 這種「讀到 EOF」的寫法永遠等不到。要像 `eval "$(aos-boot root/)"` 這樣用，得改 aos-daemon（daemon 與 launcher 印完都把 stdout 換成 `/dev/null`，或給一個「起好就回」的背景模式）。**這次沒改，記在這**。src 裡寫 fd 1 的只有印這一行的那一處（`daemon.cpp` 的 `write(1, …)`），所以換掉不會少東西。
2. **aos-exec 預設找 `_entry`，kernel 的入口是 `.aos/exec`**：`aos-exec root/` 要多一個 `_entry`（轉向到 `.aos/exec`）。另一種寫法是 `root/.env` 寫 `AOS_ENTRY=.aos/exec`；兩種都靠呼叫的人環境裡沒有 `AOS_ENTRY`（有的話 aos-exec 照它挑，`.env` 也不蓋它；kernel-exec-1129 的 6c 量過）。要乾淨，得改 aos-exec 讓資料夾預設也找 `.aos/exec`（或 `aos-boot` 自己就是 `aos-exec "$1/.aos/exec"`）。**沒改，記在這**。
3. **配方與活的 kernel 同一個叫法、意思不同**（第 3 題）。
4. **那行來時 init 還沒好**（第 2 題）：B2 量到 `starting`。對 `aos-run` 沒影響。
5. **配方裡的路徑**：`.aos/exec` 寫的是相對 repo 的 `../../../../cpp/aos-daemon/build/bin/aos-daemon`，`root/` 搬走就壞；JSON argv 沒有 `$PATH` 之外的找法（`aos-daemon` 不在 PATH 上）。`daemon.json` 的天空寫的是主機的絕對路徑（`/usr`、`/etc`），換機器要照那台改。
6. **背景只能靠 `setsid -f`**，停它要從 export 那行的 PID 找父行程（第 2 題）；沒有固定位置記 PID，PID 過期的問題照 daemon README「寫 `ctl` 前先對一下 PID」。
7. `aos-run` 對 `/proc/…` 的 K 每次印一行 `note: running … as you`（kernel-exec-1129 的【擬】），`$AOS_ROOT` 一定是 `/proc/…`，所以每次都印；要安靜就 `AOS_RUN_QUIET=1`。

## 跑了幾次、殘留

- 開發中 `--n 5 --boots 2` 跑過一次（18 過、2 敗：B3 我沒想到 daemon 經 `systemd-run` 重跑時把路徑換成絕對的；K3 init 的天空沒有 `/proc`，包裡的 `cat /proc/self/cgroup` 讀不到——給 init 的天空加了 `/proc`）；改了等待那行的輪詢間隔後跑兩次，B2 兩次都敗（那行來時 init 還是 `starting`，就是第 2 題那條），改成等到 `alive` 並記下時間。
- 定稿的兩次（`results/run-1.txt`、`run-2.txt`）：**20 passed, 0 failed**。
- 每次最後一項 `residue` 查：命令列含暫存夾或 `aos-boot-1130` 的行程、`run.py` 記下的 launcher PID、名字是 `aos-daemon-<那些 PID>.scope` 的 cgroup，兩次都是零。跑完另外手查一次：沒有命令列含 `aos-boot-1130` 的行程。機器上一直在跑的 `aos-daemon --enable-logs daemon.json` 沒碰。
