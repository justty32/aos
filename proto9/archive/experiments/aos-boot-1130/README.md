家機小實驗 T5（11-30）：「`aos-boot root/`」能不能就是一行沒改的「`aos-exec root/`」——一個 `root/` 夾（30 行，五個檔），用現成的 aos-exec 跑它就起出根 kernel（現成的 aos-daemon＋一個小 init）、印出 `export AOS_ROOT=/proc/<PID>/cwd`；之後 kernel-exec-1129 的 `aos-run CMD --kernel $AOS_ROOT`（與 `…/procs/<名>`）照用。11-30 傍晚加：`root/.aos/kernel/exec` 改成一支 sh（乙【擬】），給了 CMD 就「起一個私用 daemon、在裡面跑 CMD、收掉」，所以 `aos-run CMD --kernel root/` 也是「在這裡跑 CMD」。`run.py` 31 項，兩次都 31 過、0 敗。

# aos-boot-1130

← [proto9](../../../README.md)｜計畫：[完全體規劃-1130](../../../../thinking/2026-11/30/完全體規劃-1130.md)（T5）｜用到的（一行都沒改）：[aos-exec](../../cpp/aos-exec/README.md)、[aos-daemon](../../cpp/aos-daemon/README.md)（入口 `.aos/kernel/exec`、`exec_template`）、[kernel-exec-1129](../kernel-exec-1129/README.md) 的 `aos-run`

> **12-02：跟上 proto9 spec 12-01 的改名。** 宣告夾 `.aos/interfaces` 改叫 `.aos/decl`，kernel 的入口從 `.aos/exec` 搬到 `.aos/kernel/exec`（使用者 12-01 定，當時寫在 [spec](../../../spec/README.md) 第一節；入口搬家見第 13～15 條）。這個夾的程式、測試與資料夾直接換成新名、不留舊名（只有 aos-daemon 那一版新舊都認）；這份 README 裡 12-01 以前的紀錄也一律改寫成新名（講的是同一個東西）；`results/` 裡的舊輸出照原樣留著，用的是舊名。
>
> **12-06：** 「`.aos/decl/<介面名>` 擺著就算有這個介面」那套已從 proto9 規範拿掉（現行出處：[spec](../../../spec/README.md)「一、`.aos`」開頭；「有沒有某個介面」改成拿介面去量，見 [iface.md](../../../spec/iface.md)），aos-daemon 的 `.aos/decl/` 與舊名 `.aos/interfaces`、`.aos/exec` 也拿掉了（說明改放 `.aosm`）。這個夾是當時的紀錄，程式與內文照舊不改。

沒改任何現有的程式或檔（`cpp/` 底下、kernel-exec-1129、pack-1129 都沒動，也沒重新 make）。沒用 sudo、沒裝東西。我自己定的標【擬】。

> **11-30 傍晚：入口改了（乙【擬】）**。使用者對 main-alt 推薦的乙說「好，都先按照着你說的」。`root/.aos/kernel/exec` 從一行 JSON argv 改成一支 50 行的 sh：給了 CMD 就起私用 daemon、跑 CMD、收掉；不給 CMD（或第一個字是 `-` 開頭）照舊開機、留著。見第 3 題〈定了的：乙【擬】〉與第 5 題。下面「先講結論」第一條講的 `.aos/kernel/exec` 是一行 JSON argv，那是改之前的樣子；現在那支 sh 在不給 CMD 時做的是同一件事（`exec aos-daemon …/daemon.json "$@"`），B1～B4、R2～R4 照過。

## 先講結論

- **成**：`aos-exec root/` 就是開機。aos-exec 照 `root/_entry`（一行 JSON 字串 `".aos/kernel/exec"`）轉到 `root/.aos/kernel/exec`（改之前是一行 JSON argv：`["../../../../cpp/aos-daemon/build/bin/aos-daemon", "../daemon.json"]`；現在是 sh，不給 CMD 時 exec 同一個 aos-daemon），exec 進 aos-daemon；daemon 照 `root/daemon.json` 起來（init＋`exec_template`），stdout 第一行印 `export AOS_ROOT=/proc/<PID>/cwd`（B1～B3）。之後 `aos-run /bin/sh --kernel $AOS_ROOT -c …` 起最上層的 proc、輸出與退出碼 7 傳回（K1、K2）；`aos-run … --kernel $AOS_ROOT/procs/init` 在 init 的包裡起（`start -in`，K3）。
- **要改現有程式才好的**：沒有非改不可的。不順手的有三件（〈不順或要知道的〉第 1～3 條）：export 那行之後 daemon 不關 stdout，所以 `eval "$(aos-exec root/)"` 永遠不回來；aos-exec 預設找 `_entry`、kernel 的入口叫 `.aos/kernel/exec`，要多一個 `_entry` 才能 `aos-exec root/`；`aos-run --kernel root/`（配方）跟 `--kernel $AOS_ROOT`（活的）是同一個叫法、做的是兩件不同的事（11-30 傍晚照乙改了入口，現在兩個都是「在這裡跑 CMD」，見第 3 題）。

## 怎麼跑

```
cd proto9/experiments/aos-boot-1130
python3 run.py                    # PASS／FAIL 一行一項，最後一行 SUMMARY
python3 run.py --n 5 --boots 2 --m 3   # 少量幾次（--m：量 aos-run CMD --kernel root/ 的次數，預設 10）
```

給 CMD（乙【擬】）：

```
$ proto9/experiments/kernel-exec-1129/aos-run /bin/sh --kernel proto9/experiments/aos-boot-1130/root -c 'echo hi; exit 7'
hi                                                   # 退 7；daemon 起、跑、收，都在這一行裡
$ proto9/experiments/aos-boot-1130/root/.aos/kernel/exec /bin/sh -c 'echo hi'   # 不經 aos-run 也一樣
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
| `root/_entry` | 1 行：`".aos/kernel/exec"`。aos-exec 給資料夾時預設找 `_entry`，這行把它轉到 kernel 的入口 |
| `root/.aos/kernel/exec` | 50 行 sh（11-30 傍晚，乙【擬】）：給 CMD 就起私用 daemon、跑 CMD、收掉；不給就 exec aos-daemon（照舊開機）。aos-daemon 的路徑從這支 sh 所在的夾算（`../../../../cpp/aos-daemon/build/bin/aos-daemon`）。改之前是 1 行 JSON argv |
| `root/daemon.json` | 26 行：`init`（內嵌，`/usr/bin/sleep infinity`，天空只有 `/usr`、`/lib64`、`/dev`、`/proc`）與 `exec_template`（最上層 proc 的天空：`/usr`、`/etc`、`/bin` 等 symlink、`/dev`、`/proc`、16m 的 `/tmp`）；其他鍵都用預設。`/lib64` 指 `usr/lib64`（12-01【擬】：以前指 `usr/lib`，只有 Arch 對——Ubuntu 的 ELF 載入器只在 `/usr/lib64/`、`/usr/lib/` 底下沒有；Arch 的 `/usr/lib64` 本身是指到 `lib` 的 symlink，所以兩邊都通，跟 aos-daemon 測試的 `exec_template` 同一種寫法） |
| `root/.aos/decl/aos/description` | 1 行說明：給 CMD 時做什麼（起、跑、收，退出碼、125、訊號）、不給時做什麼（開機、留著） |
| `root/.aos/decl/aos/exec/format` | 1 行：`aos-exec`（`aos-run` 看這個決定要不要交給 aos-exec；sh 檔 aos-exec 也照跑，所以沒改） |
| `run.py` | 測試：31 項（11-30 傍晚加 E1～E11、改 R1），印 PASS／FAIL 與 SUMMARY，量花費，查殘留 |
| `results/run-1.txt`、`run-2.txt` | 兩次 `python3 run.py` 的完整輸出（11-30 傍晚改入口之後重跑，家機） |

**小 init 沒用 kernel-exec-1129 的 `kinit.py`**【擬】：它要一個外面可寫的夾（`KINIT_HOST_KOUT`、綁在 `/kreq`、`/kout`），那是每次跑時才有的路徑，寫不進放在 repo 裡、固定不變的 `daemon.json`（daemon 設定不展開環境變數）。這次的 init 只是 `sleep infinity`：開機這件事用不到它做任何事（`aos-run` 經 daemon 自己的入口，不經 init）。要 init 真的做事，`root/` 就得多帶 init 的程式與它可寫的地方。

## 五個問題

### 1. 現成的 aos-exec 不改能不能開機？`root/` 要有什麼？

能（B1～B3、R4）。`root/` 五個檔、共 30 行（上表；11-30 傍晚入口改成 sh 之後 79 行）。真正做事的只有兩個：`.aos/kernel/exec`（1 行，現在 50 行）與 `daemon.json`（26 行）。`_entry` 是為了 `aos-exec root/` 這種寫法才要的（見〈不順或要知道的〉第 2 條）；`aos-exec root/.aos/kernel/exec` 不用它（R4）。兩個說明檔是給 `aos-run` 與人看的，開機用不到。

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

照佈局算：有 `.aos/kernel/exec`、`.aos/decl/aos/description`、`.aos/decl/aos/exec/format`（L1）。開機就是跑它的入口（B1、R4）。

改之前（入口是一行 JSON argv 的時候），兩種意思疊在同一個叫法上，**會撞**（當時的 R1、R3，量的）：

| 叫法 | K 是什麼 | 入口做的事 |
|---|---|---|
| `aos-run CMD --kernel $AOS_ROOT` | 活的 kernel（daemon 的目錄） | 在這個 kernel 裡起 CMD，等它結束 |
| `aos-run CMD --kernel root/` | 配方 | **起一個新的 daemon**（新的根 kernel），CMD 被 daemon 當成第二個設定檔拒掉：`only one daemon config file may be given (../daemon.json, /usr/bin/true)`，退 2 |
| `aos-exec root/`（不給 CMD） | 配方 | 起一個新的 daemon，前景、不回來；再跑一次就是第二個根（R3：兩個 daemon、兩個 `AOS_ROOT`） |

也就是：同一個 `--kernel K`，K 是活的時入口的意思是「在我裡面跑 CMD」，K 是配方時入口的意思是「把我起起來」。後者不收 CMD、不會結束、每跑一次多一個。pack 那邊是另一種做法：pack 夾（配方）的 `.aos/kernel/exec` 是 `pack run`，「起一個私用 daemon、跑 CMD、收掉」，所以 `aos-run CMD --kernel <pack 夾>` 照樣是「跑 CMD」的意思。根配方要是也照 pack 那樣（入口＝起 daemon、跑 CMD、收掉），`--kernel root/` 就跟 `--kernel $AOS_ROOT` 對得上。這是方向題，當時列了甲（照舊）、乙（照 pack）、丙（配方不算 kernel）三條給使用者（完全體規劃第七節）。

#### 定了的：乙【擬】（11-30 傍晚）

使用者對 main-alt 推薦的乙說「好，都先按照着你說的」。所以：**配方與活的 kernel 是同一種東西**，`aos-run CMD --kernel X` 不管 X 是配方還是活的 kernel，意思都是「在 X 裡跑 CMD」。

`root/.aos/kernel/exec` 現在是一支 sh，規則：

| 叫法 | 做的事 |
|---|---|
| `root/.aos/kernel/exec`（沒有字），或第一個字是 `-` 開頭（`--cgroup off` 這類 daemon 旗標） | 照舊開機：`exec aos-daemon …/daemon.json "$@"`，前景、印 export 那行、留著到收到 SIGTERM（B1～B4、R2～R4 照過） |
| `root/.aos/kernel/exec CMD [ARGS…]`（第一個字不是 `-` 開頭） | 起一個私用 daemon（同一個 `daemon.json`）、等 export 那行、跑 `$AOS_ROOT/.aos/kernel/exec CMD [ARGS…]`（daemon 自己的入口，前景、拿呼叫者的 stdin／stdout／stderr）、CMD 結束後對 daemon 的起動那一層（launcher，只認它的 PID）送 SIGTERM、等它結束、用 CMD 的退出碼結束 |

旗標的規則【擬】選最省的：第一個字是 `-` 開頭就全部當 daemon 旗標、不收 CMD。所以**給 CMD 時不能帶 daemon 旗標**（`root/.aos/kernel/exec --cgroup off /usr/bin/true` 會被 daemon 當成第二個設定檔拒掉、退 2）。aos-daemon 的旗標每個都帶一個值，要做成「前面成對的 `-X 值` 給 daemon、後面是 CMD」也做得到，sh 裡要多十來行，這次沒做。

量到的（E1～E11）：

- `aos-run /bin/sh --kernel root/ -c 'echo out; echo err >&2; …; exit 7'`：退 7；stdout 只有 CMD 的、stderr 只有 `err`（daemon 的 log 不出來，見下）；CMD 在一個新的 `aos-daemon-<PID>.scope` 底下的 `p-exec-…`（E1）。`true` 0、`false` 1、CMD 被 SIGTERM 殺 143（E2）。
- CMD 不在：125，stderr 是 daemon 入口那行 `the daemon refused …: StartFailed exec /nonexistent/prog: No such file or directory`（E3，跟 daemon 入口一樣）。
- stdin／stdout 經管線：10 萬行經 `tr` 照轉回來；`seq 200000 | aos-run /usr/bin/wc --kernel root/ -l | cat` 得 200000（E4）。sh 把 CMD 放背景跑時明寫 stdin（非互動 shell 的背景命令預設 stdin 是 `/dev/null`）；呼叫者把 stdin 關掉時給 `/dev/null`（手試）。
- CMD 跑著的時候：對入口的 PID 送 SIGTERM → 轉給 daemon 入口（它再 `kill` 給 CMD）→ 退 143；對入口的行程組送 SIGINT（跟終端機按 Ctrl-C 一樣）→ 130；兩種都在約 0.11～0.16 秒內結束，送訊號前在它底下的 5 個行程（launcher、daemon、init、daemon 入口、CMD）全沒了（E5、E6）。daemon 與 daemon 入口都用 `setsid` 開在自己的 session，所以 Ctrl-C 只到 sh，sh 轉一次，CMD 只收到一次。
- 入口被 SIGKILL：sh 來不及收。launcher 是經 `setpriv --pdeathsig TERM` 起的，sh 一死核心就對 launcher 送 SIGTERM，daemon 照「結束」收掉，5 秒內全沒了（E7）。
- daemon 起不來（`daemon.json` 寫一個不認得的鍵）：退 125，stderr 一行 `aos-boot-1130 root entry: error: the daemon did not boot; its log:`，接著 daemon 自己的錯；沒留下行程（E8）。
- 兩個同時跑：各自一個 daemon、各自的 scope、輸出不混、都退 0（E9）。
- 跑完全部 E：沒有 root/ 的 daemon、沒有多出來的 `aos-daemon-*.scope`（E11）。
- 不給 CMD 照舊開機、`aos-run --kernel $AOS_ROOT` 照用：B1～B4、K1～K4、R2～R4、G1～G5 照過。

**改了的舊檢查**：只有 R1。以前要「`aos-run /usr/bin/true --kernel root/` 被 daemon 拒、退 2」（那時的事實，就是這次要改掉的那個撞），現在要「退 0、沒有 daemon 的錯」。其餘 19 項的檢查內容沒動（B3 看 launcher 的命令列是 `…/aos-daemon …/root/.aos/../daemon.json`、cwd 是 `root/.aos`，sh `exec` 進 aos-daemon 後照樣成立）。

**先寫的測試對改之前的入口**：31 項 20 過、11 敗——10 項新的 E1～E10 與改過的 R1；E11（跑完沒留東西）改之前也過（舊入口一下就退 2，本來就不留）。

**它花的**（見第 4 題）：`aos-run /usr/bin/true --kernel root/` 中位數約 155 ms，比 `--kernel $AOS_ROOT`（約 14 ms）多 140 ms。手拆過：開機到 export 那行約 10～12 ms、daemon 入口跑 CMD 約 2 ms、對 launcher 送 SIGTERM 之後 daemon 的目錄約 6 ms 就沒了，**launcher 結束卻要 80～160 ms**；`--cgroup off` 時 launcher 跟 daemon 一起在約 6 ms 結束。原因在 aos-daemon 的 `main.cpp` `cleanup_cgroup`：daemon 結束後刪 `p-*` cgroup 夾，剛被殺的行程還沒放開 cgroup 時 `rmdir` 失敗，每 20 ms 再試一次（最多 100 輪）。入口等 launcher 結束才回（回來時什麼都不留）；不等的話快 100 多 ms，但入口回來時 launcher 還在收 cgroup。**沒改 aos-daemon，記在這**。

### 4. 花費（家機 Ryzen 7 9800X3D、Linux 6.18.63；兩次 `run.py`）

入口改成 sh（11-30 傍晚）之後重跑的兩次（`results/run-1.txt`、`run-2.txt`）：

| 量的 | 第 1 次 | 第 2 次 |
|---|---|---|
| `aos-exec root/` → 讀到 export 那行，每次 run 的第一個（B1） | 43.4 ms | 41.9 ms |
| 同上，之後連續 5 次的中位數 | 11.8 ms（11.1～15.6） | 12.0 ms（11.4～13.1） |
| 對照：`aos-daemon root/daemon.json` 直接起，5 次中位數 | 10.3 ms | 9.6 ms |
| **`aos-run /usr/bin/true --kernel $AOS_ROOT`**，20 次中位數 | **13.49 ms**（13.02～15.00） | **14.19 ms**（13.11～22.94） |
| 對照：`$AOS_ROOT/.aos/kernel/exec /usr/bin/true`（不經 `aos-run`），20 次中位數 | 2.10 ms | 2.14 ms |
| **`aos-run /usr/bin/true --kernel root/`**（乙：起、跑、收），10 次中位數 | **156.7 ms**（90.0～189.9） | **155.1 ms**（93.2～176.5） |
| 對照：`root/.aos/kernel/exec /usr/bin/true`（不經 `aos-run`），10 次中位數 | 135.0 ms（86.7～166.7） | 103.4 ms（86.5～183.4） |

`--kernel root/` 那 90～190 ms 大多是 launcher 收 cgroup（第 3 題〈定了的：乙〉最後一段）。開機比直接起 daemon 多約 1.5～2 ms，是 sh（這台的 `/bin/sh` 是 bash）啟動與 `cd`／`dirname`。

改入口之前的兩次（當時的 `results/`，已被上表那兩次蓋掉）：

| 量的 | 第 1 次 | 第 2 次 |
|---|---|---|
| `aos-exec root/` → 讀到 export 那行，每次 run 的第一個（B1） | 56.5 ms | 31.5 ms |
| 同上，之後連續 5 次的中位數 | 10.0 ms（9.4～10.5） | 9.9 ms（9.5～10.1） |
| 對照：`aos-daemon root/daemon.json` 直接起，5 次中位數 | 9.4 ms | 10.1 ms |
| **`aos-run /usr/bin/true --kernel $AOS_ROOT`**，20 次中位數 | **14.02 ms**（13.36～15.51） | **13.62 ms**（13.14～15.09） |
| 對照：`$AOS_ROOT/.aos/kernel/exec /usr/bin/true`（不經 `aos-run`），20 次中位數 | 2.04 ms | 2.11 ms |

（以下是改入口之前寫的。）aos-exec 多花的看不出來（跟直接起 daemon 差在雜訊內，kernel-exec-1129 量過 aos-exec 本身約 0.5 ms）。開機的時間大多是 daemon 自己（經 `systemd-run` 重跑、組小世界、掛 FUSE）。第一次比較慢的原因沒查。`aos-run` 那 11～12 ms 是它自己的 Python 啟動（跟 kernel-exec-1129 的 T3 那列一樣）。

### 5. 不順或要知道的

1. **export 那行之後 stdout 不關**（G1）：daemon 印完那行沒關 fd 1，起動那一層（launcher）也一直拿著同一個 fd 1（手查：兩個的 `/proc/<PID>/fd/1` 都指著呼叫者給的那個檔；init 的是 `/dev/null`），`$(…)`、`| head -n 1` 這種「讀到 EOF」的寫法永遠等不到。要像 `eval "$(aos-boot root/)"` 這樣用，得改 aos-daemon（daemon 與 launcher 印完都把 stdout 換成 `/dev/null`，或給一個「起好就回」的背景模式）。**這次沒改，記在這**。src 裡寫 fd 1 的只有印這一行的那一處（`daemon.cpp` 的 `write(1, …)`），所以換掉不會少東西。
2. **aos-exec 預設找 `_entry`，kernel 的入口是 `.aos/kernel/exec`**：`aos-exec root/` 要多一個 `_entry`（轉向到 `.aos/kernel/exec`）。另一種寫法是 `root/.env` 寫 `AOS_ENTRY=.aos/kernel/exec`；兩種都靠呼叫的人環境裡沒有 `AOS_ENTRY`（有的話 aos-exec 照它挑，`.env` 也不蓋它；kernel-exec-1129 的 6c 量過）。要乾淨，得改 aos-exec 讓資料夾預設也找 `.aos/kernel/exec`（或 `aos-boot` 自己就是 `aos-exec "$1/.aos/kernel/exec"`）。**沒改，記在這**。
3. **配方與活的 kernel 同一個叫法、意思不同**（第 3 題）。11-30 傍晚照乙改了入口，`--kernel root/` 與 `--kernel $AOS_ROOT` 現在都是「在這裡跑 CMD」；乙留下的不順在下面第 8～14 條。
4. **那行來時 init 還沒好**（第 2 題）：B2 量到 `starting`。對 `aos-run` 沒影響。
5. **配方裡的路徑**：`.aos/kernel/exec` 寫的是相對 repo 的 `../../../../cpp/aos-daemon/build/bin/aos-daemon`，`root/` 搬走就壞；JSON argv 沒有 `$PATH` 之外的找法（`aos-daemon` 不在 PATH 上）。換成 sh 之後照舊：路徑從 sh 所在的夾算，搬走一樣壞（E8 為了測壞的 `daemon.json`，在暫存夾裡複製 `root/` 時另放一個 `cpp` symlink 才跑得動）。`daemon.json` 的天空寫的是主機的絕對路徑（`/usr`、`/etc`），換機器要照那台改。
6. **背景只能靠 `setsid -f`**，停它要從 export 那行的 PID 找父行程（第 2 題）；沒有固定位置記 PID，PID 過期的問題照 daemon README「寫 `ctl` 前先對一下 PID」。
7. `aos-run` 對 `/proc/…` 的 K 每次印一行 `note: running … as you`（kernel-exec-1129 的【擬】），`$AOS_ROOT` 一定是 `/proc/…`，所以每次都印；要安靜就 `AOS_RUN_QUIET=1`。
8. **（乙）每叫一次就是一個新的根 kernel**：`aos-run CMD --kernel root/` 起的 daemon 跑完就收，兩次之間什麼都不留（`/tmp` 是那次的 tmpfs）。要留著用，還是得不給 CMD 開機、拿 `$AOS_ROOT`。入口不看呼叫者環境裡的 `AOS_ROOT`（pack 的入口有 `$AOS_ROOT` 時會 `--reuse` 那份 daemon）【擬】：根配方本來就是「起一個新的根」，接到別的 daemon 上就不是這份 `daemon.json` 了。
9. **（乙）慢**：一次約 90～190 ms，大多花在等 launcher 收 cgroup（第 3 題最後一段；aos-daemon 的 `cleanup_cgroup` 每 20 ms 重試 `rmdir`）。要快得改 aos-daemon（例如收 cgroup 時等 `cgroup.events` 的 `populated 0` 而不是固定睡 20 ms），或入口不等 launcher 結束（回來時 launcher 還在收）。**沒改，記在這**。
10. **（乙）給 CMD 時不能帶 daemon 旗標**：第一個字 `-` 開頭就整串當旗標、當成開機（第 3 題）。`--cgroup off` 這種在沒有 cgroup 的機器上要用的旗標，現在只能開機時給。
11. **（乙）daemon 的 log 看不到**：給 CMD 時 daemon 的 stderr 寫進一個暫存檔，開機失敗才印出來（E8）；成功時丟掉（E1 的 stderr 只有 CMD 的）。暫存夾在 `$TMPDIR`（沒設就 `/tmp`）底下 `aos-boot.XXXXXX`，放一個 fifo（讀 export 那行）與 log 檔，兩個都開好之後馬上整個刪掉，所以入口被 SIGKILL 也不留檔。
12. **（乙）靠 util-linux 的 `setsid` 與 `setpriv --pdeathsig`**：入口被 SIGKILL 時 daemon 跟著停靠的是 `setpriv --pdeathsig TERM`（E7）。parent-death signal 跟的是起它的那個執行緒（這裡是 sh，單執行緒，沒問題）；沒有 `setpriv` 的機器這支 sh 起不了 daemon（會走 E8 那條：`did not boot`）。
13. **（乙）訊號**：CMD 跑著時入口只轉 SIGINT、SIGTERM、SIGHUP、SIGQUIT（跟 daemon 入口轉的一樣），其他的（SIGTSTP、SIGWINCH、SIGUSR1…）不轉。等 export 那行的時候收到這四個：停 daemon、退 128＋N。sh 的 `wait` 被訊號打斷時會先回 128＋N，入口會再 `wait` 一次拿 CMD 真的退出碼（E5、E6 量到的 143、130 是 CMD 的）；入口自己的 `trap` 與 `wait` 的寫法照 bash（這台 `/bin/sh` 是 bash），沒在 dash 上試。
14. **（乙）同一個入口兩種用法，看第一個字**：沒有字或 `-` 開頭＝開機、留著；其他＝跑 CMD、收掉。CMD 是 `-` 開頭的名字跑不了（`aos-run` 本來也不收 `-` 開頭的 CMD）。

## 跑了幾次、殘留

- 開發中 `--n 5 --boots 2` 跑過一次（18 過、2 敗：B3 我沒想到 daemon 經 `systemd-run` 重跑時把路徑換成絕對的；K3 init 的天空沒有 `/proc`，包裡的 `cat /proc/self/cgroup` 讀不到——給 init 的天空加了 `/proc`）；改了等待那行的輪詢間隔後跑兩次，B2 兩次都敗（那行來時 init 還是 `starting`，就是第 2 題那條），改成等到 `alive` 並記下時間。
- 定稿的兩次（當時的 `results/run-1.txt`、`run-2.txt`）：**20 passed, 0 failed**。
- 11-30 傍晚（乙【擬】）：先在 `run.py` 加 E1～E11、改 R1，對還沒改的入口跑（`--n 5 --boots 2 --m 3`）：**31 項 20 過、11 敗**（E1～E10 與 R1）。改入口之後同樣的小量跑一次：30 過、1 敗——E4 是測試寫錯（`aos-run /usr/bin/wc -l --kernel K`，`aos-run` 只認 CMD 後面緊接的 `--kernel`，改成 `wc --kernel K -l`）。再跑預設量兩次（現在的 `results/run-1.txt`、`run-2.txt`）：**31 passed, 0 failed**。
- 每次最後一項 `residue` 查：命令列含暫存夾或 `aos-boot-1130` 的行程、`run.py` 記下的 launcher PID、名字是 `aos-daemon-<那些 PID>.scope` 的 cgroup，兩次都是零。跑完另外手查一次：沒有命令列含 `aos-boot-1130` 的行程（11-30 傍晚那幾次也查了，一樣）。E 組另外用 E11 查：跑完沒有 root/ 的 daemon、`aos-daemon-*.scope` 沒比 E 組開始前多。機器上一直在跑的 `aos-daemon --enable-logs daemon.json` 沒碰。
