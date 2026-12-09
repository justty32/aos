家機小實驗 T6（11-30）：把 kernel-exec-1129 的 `aos-run`（Python，約 130 行）照同一個命令列、同樣的行為再寫兩次：一次 C（靜態、只用 libc）、一次 POSIX sh。kernel-exec-1129 原本的 40 項檢查對三個版本都是 40 過、0 敗；`aos-run /usr/bin/true --kernel $AOS_ROOT` 從約 15 ms（Python）降到約 3.2 ms（C）、約 4.5 ms（sh），直接叫 daemon 的入口約 2.3 ms。**11-30 晚上又改了一次【擬】**：宣告檔的「第一行」定到位元組（使用者「都按照推薦」，選甲：ASCII、到第一個 `\n`、不去空白；規則寫在 [kernel-exec-1129〈宣告檔怎麼讀〉](../kernel-exec-1129/README.md#宣告檔怎麼讀11-30擬)），三個版本照它改：C 488→360 行、sh 249→233 行、Python 126→165 行；並排比對 46→73 種情況，三個版本全部逐位元組一樣，sh 不再有宣告上的「停下來」。見〈宣告檔的規則（11-30 之後）〉。**同一晚第一輪審查之後又改了一次【擬】**：讀檔一律有上限（說明檔 4096 個位元組、切掉不算錯）、C 與 Python 不阻塞地開檔再查是不是一般檔、說明裡的控制位元組印成 `?`、sh 的四個小問題；並排比對 73→92 種情況，另加 FIFO 換檔的競賽測試。見〈第一輪審查〉。狀態：改了、有測試、審過兩輪（第一輪三個中風險改了；第二輪沒有高、也沒有中風險，見最後〈第二輪審查〉）。

# aos-run-1130

← [proto9](../../../README.md)｜原本的：[kernel-exec-1129](../kernel-exec-1129/README.md) 的 `aos-run` 與 `run.py`｜計時用的 daemon 設定：[aos-boot-1130](../aos-boot-1130/README.md) 的 `root/daemon.json`（抄到暫存夾用）

> **12-02：跟上 proto9 spec 12-01 的改名。** 宣告夾 `.aos/interfaces` 改叫 `.aos/decl`，kernel 的入口從 `.aos/exec` 搬到 `.aos/kernel/exec`（使用者 12-01 定，當時寫在 [spec](../../../spec/README.md) 第一節；入口搬家見第 13～15 條）。這個夾的程式、測試與資料夾直接換成新名、不留舊名（只有 aos-daemon 那一版新舊都認）；這份 README 裡 12-01 以前的紀錄也一律改寫成新名（講的是同一個東西）；`results/` 裡的舊輸出照原樣留著，用的是舊名。
>
> **12-06：** 「`.aos/decl/<介面名>` 擺著就算有這個介面」那套已從 proto9 規範拿掉（現行出處：[spec](../../../spec/README.md)「一、`.aos`」開頭；「有沒有某個介面」改成拿介面去量，見 [iface.md](../../../spec/iface.md)），aos-daemon 的 `.aos/decl/` 與舊名 `.aos/interfaces`、`.aos/exec` 也拿掉了（說明改放 `.aosm`）。這個夾是當時的紀錄，程式與內文照舊不改。

第一次（T6）沒改這個夾以外的任何檔（`cpp/`、kernel-exec-1129、pack-1129、aos-boot-1130 都沒動，也沒重新 make 它們）。第二次（宣告規則）改了這個夾與 kernel-exec-1129（`aos-run`、它的 README、三個測試 kernel 的說明搬家、`run.py` 與 `procs/live_kernel.py` 寫說明的位置），`cpp/`、pack-1129、aos-boot-1130 沒動。沒用 sudo、沒裝東西。kernel-exec-1129 的 `run.py` 沒改，是 import 進來跑的；它的 `results/run.json` 沒被寫到（`run.py` 有一項檢查這件事）。

## 先講結論

下面三條是第一次（T6）的結論；宣告的部分（第三條的「發現」）11-30 晚上已照使用者選的規則改掉，見〈宣告檔的規則（11-30 之後）〉。

- **C 版**：`aos-run.c`（488 行，含註解）、`Makefile`，產出 `build/aos-run`（靜態，約 0.9 MB）。kernel-exec-1129 的 40 項全過；另外 46 種情況的並排比對（同一組參數、同一個環境，比退出碼、stdout、stderr 的每個位元組）加交給 aos-exec 的環境，跟 Python 版全一樣，包括 UTF-8 壞掉時 Python 印的那句 `'utf-8' codec can't decode …`。比 Python 快約 12 ms，比直接叫入口只多約 1 ms（多出來的大多是 aos-exec 本身，約 0.5 ms）。
- **sh 版**：`aos-run.sh`（249 行）。40 項全過；46 種情況裡 39 種跟 Python 一樣，6 種照設計停下來（印 `the sh version stops here`、退 2），1 種不一樣；環境少一個 `_`（見下）。平常的路上只用 shell 內建的，只多一次 fork（找自己所在的夾）。sh 做不到的地方見〈sh 做不到的〉。
- **宣告格式**：用 C 寫不難；用 sh 寫，難的不是格式本身，是「Python 版怎麼讀檔」被當成了規則（UTF-8、`\r`、錯誤訊息裡的 `repr`、讀不到時分 ENOENT 跟別的錯）。另外發現 `aos-run` 找說明的地方跟 daemon、pack、aos-boot 放說明的地方對不上。見〈宣告格式的發現〉。只記，沒改。

## 怎麼跑

```
cd proto9/experiments/aos-run-1130
make                      # build/aos-run（build/ 被 repo 的 .gitignore「build/」擋掉，不進 git）
python3 run.py            # 幾分鐘（第一輪審查加了 M2 的競賽，sh 卡住的每次等 0.5 秒）；PASS／FAIL 一行一項，最後一行 SUMMARY
python3 run.py --skip-kexec --n 5     # 不跑 kernel-exec-1129 那 40 項，只比對與計時
```

`run.py` 做五件事：

1. `make`。
2. **U**（並排比對）：在暫存夾做 60 多個小 kernel、92 種叫法（T6 時 46 種，宣告規則之後 73 種），三個版本用同樣的參數、環境、cwd 跑，aos-exec 換成一支只印參數與 `AOS_RUN_KERNEL` 的假程式（有一項用真的 aos-exec），比 `(退出碼, stdout, stderr)`；其中 50 種另外看 Python 的結果是不是宣告規則說的那樣。sh 的預期可以是一樣、停下來（要看到 `the sh version stops here`、退 2、stdout 空）、不一樣（印 `NOTE`，不算過或敗）；改照宣告規則之後全部都是「一樣」。再比一次交給 aos-exec 的環境變數。
3. **M2**（第一輪審查加的）：一條執行緒不停把 `exec/path`（另一輪是說明檔）用 rename 換成一般檔、換成 FIFO；Python、C 各叫 100 次（每次最多等 1 秒），sh 叫 50 次（每次最多等 0.5 秒）。Python、C 要 0 次卡住；sh 卡住的次數只印出來（規則寫明 sh 做不到）；三個版本都要「叫完的每一次不是跑了入口就是說了原因」「被停掉之後沒有留下別的行程」（留下的由 `run.py` 照 PID 收掉、算敗）。
4. **kernel-exec-1129 的 40 項**：用 importlib 載入它的 `run.py`，把模組裡的 `AOS_RUN` 換成要測的那個版本，各跑一次（Python 先跑當對照，再 C、sh）。它的 `open` 換成一個包裝：寫 `results/run.json` 時改寫到暫存夾。它用 `pack build` 組包時，凡是帶 `--at <kernel-exec-1129>=<同>` 的，都多加一條 `--at <這個夾>=<同>`（三個版本都加），因為 5d、K2、N2、D4、D5 是在 proc 的天空裡叫 aos-run，新版本的檔要看得到。它的成本那段用 `--n 3`（`--kexec-n` 可改）。
5. **計時**：起一個自己的 aos-daemon（aos-boot-1130 的 `daemon.json` 抄到暫存夾），每種叫法 30 次、輪流叫（避免機器忽快忽慢只影響某一種），取中位數；最後對它送 SIGTERM、等它結束，查沒有留下行程。

暫存夾在 `$TMPDIR`（沒設就是 `~/.aos/scratch/aos-run-1130`）底下的 `run-XXXX`，跑完刪掉（`--keep` 留著）。

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| `aos-run.c` | C 版。一個檔，只用 libc（380 行；T6 時 488 行，宣告規則之後 360 行） |
| `Makefile` | `cc -O2 -static`，產出 `build/aos-run` |
| `aos-run.sh` | sh 版（`#!/bin/sh`；這台的 `/bin/sh` 是 bash，沒有 dash 可以試；294 行，T6 時 249 行，宣告規則之後 233 行） |
| `run.py` | 測試與計時，印 PASS／FAIL 與 SUMMARY |
| `results/run-review-1.txt`、`run-review-2.txt` | 第一輪審查改了之後兩次 `python3 run.py` 的完整輸出（家目錄換成 `~`） |
| `results/run-rule-1.txt`、`run-rule-2.txt` | 改照宣告規則之後兩次 `python3 run.py` 的完整輸出（家目錄換成 `~`） |
| `results/run-1.txt`、`run-2.txt` | T6 時兩次 `python3 run.py` 的完整輸出（家目錄換成 `~`） |

## 數字

第一輪審查改了之後兩次 `python3 run.py`（`results/run-review-1.txt`、`-2.txt`）：兩次都 **279 passed, 0 failed**；kernel-exec-1129 的 40 項 py、C、sh 都 40/40；U 92 種情況，C＝Python、sh＝Python 都 92/92，其中 69 種另外對規則；M2 的 16 項都過，sh 卡住的次數兩次是 `path` 7／10、說明檔 12／10（50 次裡）。計時（30 次中位數，ms；「改之前」是同一個新 `run.py` 對 `git archive HEAD` 的舊三版跑的那次）：

| 叫法 | 改之前 | review-1 | review-2 |
|---|---|---|---|
| Python `aos-run /usr/bin/true --kernel $AOS_ROOT` | 15.58 | 13.88 | 13.81 |
| C `aos-run /usr/bin/true --kernel $AOS_ROOT` | 3.16 | 2.71 | 2.83 |
| sh `aos-run /usr/bin/true --kernel $AOS_ROOT` | 4.80 | 4.78 | 4.81 |
| 直接叫入口 `$AOS_ROOT/.aos/kernel/exec /usr/bin/true` | 2.27 | 2.01 | 2.06 |
| `aos-exec $AOS_ROOT/.aos/kernel/exec /usr/bin/true` | 2.79 | 2.53 | 2.53 |
| C `aos-run -h` | 0.25 | 0.27 | 0.26 |
| sh `aos-run -h` | 0.95 | 0.86 | 0.94 |

「改之前」那次機器比較忙（直接叫入口也慢了約 0.2 ms），三欄不能直接相減。另外手量了一次舊新六支輪流叫、各 200 次（不經 daemon：kernel 只有 `exec/path`，`AOS_EXEC_BIN=/usr/bin/true`）：sh 1.51 → 2.60 ms、C 0.43 → 0.34 ms、Python 10.92 → 11.25 ms。也就是 sh 每讀一個在的宣告檔多約 1.1 ms（叫一次 `od`）；C、Python 的差在雜訊內。

改照宣告規則之後（11-30 晚上）兩次 `python3 run.py`（`results/run-rule-1.txt`、`-2.txt`）：兩次都 **205 passed, 0 failed**；kernel-exec-1129 的 40 項 py、C、sh 都 40/40；U 73 種情況，C＝Python 73/73、sh＝Python 73/73、其中 50 種另外對規則寫的結果（退出碼與訊息）；環境 C＝Python。計時（30 次中位數，ms）：

| 叫法 | rule-1 | rule-2 | T6 的 run-1／run-2 |
|---|---|---|---|
| Python `aos-run /usr/bin/true --kernel $AOS_ROOT` | 14.80 | 14.61 | 15.14／15.43 |
| C `aos-run /usr/bin/true --kernel $AOS_ROOT` | 2.97 | 3.01 | 3.21／3.30 |
| sh `aos-run /usr/bin/true --kernel $AOS_ROOT` | 4.31 | 4.27 | 4.48／4.79 |
| 直接叫入口 `$AOS_ROOT/.aos/kernel/exec /usr/bin/true` | 2.16 | 2.14 | 2.26／2.42 |
| `aos-exec $AOS_ROOT/.aos/kernel/exec /usr/bin/true` | 2.77 | 2.66 | 2.79／2.92 |
| C `aos-run -h` | 0.23 | 0.23 | 0.27／0.27 |
| sh `aos-run -h` | 0.90 | 0.88 | 0.93／0.98 |

C、sh 都沒變慢（差在雜訊內；這條路上 daemon 有 `path`、沒有 `format`，sh 讀 `path` 只用內建的——第一輪審查之後不是了，sh 讀 `path` 要叫一次 `od`，見上）。

下面是 T6 時的數字。兩次 `python3 run.py`（家機，Linux 6.18.63）：

| | run-1 | run-2 |
|---|---|---|
| SUMMARY | 100 passed, 0 failed | 100 passed, 0 failed |
| kernel-exec-1129 的 40 項 | py 40/40、C 40/40、sh 40/40 | py 40/40、C 40/40、sh 40/40 |
| U：C 跟 Python 一樣 | 46/46＋環境 | 46/46＋環境 |
| U：sh 一樣／停下來／不一樣 | 39／6／1 | 39／6／1 |

計時（30 次的中位數，毫秒，從 `subprocess.run` 叫到它回來）：

| 叫法 | run-1 | run-2 |
|---|---|---|
| Python `aos-run /usr/bin/true --kernel $AOS_ROOT` | 15.14 | 15.43 |
| C `aos-run /usr/bin/true --kernel $AOS_ROOT` | 3.21 | 3.30 |
| sh `aos-run /usr/bin/true --kernel $AOS_ROOT` | 4.48 | 4.79 |
| 直接叫入口 `$AOS_ROOT/.aos/kernel/exec /usr/bin/true` | 2.26 | 2.42 |
| `aos-exec $AOS_ROOT/.aos/kernel/exec /usr/bin/true`（沒有 aos-run） | 2.79 | 2.92 |
| Python `aos-run -h`（只有起動） | 13.24 | 13.14 |
| C `aos-run -h` | 0.27 | 0.27 |
| sh `aos-run -h` | 0.93 | 0.98 |

Python 版這裡量到約 15 ms，比 kernel-exec-1129 README 寫的 13.5 ms 多；這次是在計時迴圈裡跟其他叫法輪流叫，沒查差在哪。

拆開看（手量，40 次中位數，不經 daemon：kernel 的入口就是 `/usr/bin/true` 的複本）：sh 1.71 ms（設了 `AOS_EXEC_BIN`）→ 2.06 ms（沒設，要找自己所在的夾，多一次 fork 約 0.35 ms）；C 0.78 ms；直接 `aos-exec 入口` 0.69 ms；`/usr/bin/true` 自己 0.22 ms。也就是：C 版 aos-run 本身約 0.1 ms，其餘是 aos-exec 與入口；sh 版約 1.0～1.4 ms，其中 bash 起動約 0.7 ms。

kernel-exec-1129 自己的成本表也跟著換了 aos-run（`--n 3`，只當參考）：`aos-run STAMP --kernel R`（到 exec 為止）run-1 Python 13.1、C 3.3、sh 4.5 ms；run-2 15.1、3.0、4.1 ms。

## 跟 Python 版不一樣的地方

（T6 時寫的。改照宣告規則之後，宣告與說明的部分三個版本一樣了：下面 C 的「`repr` 裡的非 ASCII 字」、sh 的「宣告檔第一行之後的內容不檢查」兩條已經沒有——錯誤訊息不再用 `repr`，第一行之後照規則誰都不看。其他照舊。）

兩個新版本共同的：

- **exec aos-exec 失敗時**：Python 印一大段 traceback、退 1。C 印一行 `aos-run: error: cannot run <路徑>: <原因>`、退 1。sh 是 shell 自己印 `aos-run.sh: line N: …`、退 127（找不到）或 126（不能執行）。
- **參數裡有不是 UTF-8 的位元組**：Python 在錯誤訊息裡印成 `\udcff` 這種跳脫，C 和 sh 照原樣印出位元組。
- **找 aos-exec 的相對位置**：Python 從 `aos-run` 檔所在的夾往上兩層找 `cpp/aos-exec/build/bin/aos-exec`；C 版的執行檔在 `build/` 裡，所以往上三層（`Makefile` 可改 `AOS_EXEC_REL`），結果是同一個檔。

C 版另外的：

- **`repr` 裡的非 ASCII 字**：錯誤訊息裡的 `%r`（`path` 是絕對路徑、`format` 不是 aos-exec 時）照 Python 的規則選引號、跳脫 `\t \n \r \\`、控制字元。非 ASCII 字 Python 用整張 Unicode 表判斷印不印得出來；C 只認得 C1 控制字元、各種空白、幾個常見的格式字元（U+00AD、U+200B～U+200F、U+2028～U+202F、U+205F～U+206F、U+FEFF）、私用區、非字元。其他「印不出來」的字（例如還沒分配的碼位）Python 會寫成 `\uXXXX`，C 照原樣印。測過 `café`、tab 一樣。
- **環境變數**：交給 aos-exec 的環境跟 Python 完全一樣（U 有一項比）。

sh 版另外的（U 印 `NOTE` 的兩項）：

- **宣告檔第一行之後的內容不檢查**：Python 讀第一行時其實是一次解碼 8 KiB，第二行有壞掉的 UTF-8 也會停（`cannot read …: 'utf-8' codec can't decode …`、退 2）；sh 只讀第一行，照常往下跑。第一行裡的 NUL 位元組 sh 也看不到（bash 的 `read` 直接丟掉）。
- **環境變數**：bash 不把 `_` 往下傳（Python 原樣傳），其他一樣。

## sh 做不到的

改照宣告規則之後只剩第 4 條（經 symlink 叫到又沒設 `AOS_EXEC_BIN`）；第 1～3 條是照 Python 的讀法才有的，規則改了就不用停。下面是 T6 時寫的。

遇到下面這些，sh 版印 `aos-run: error: <哪裡> (the sh version stops here; use the C or Python version)`、退 2，不猜：

1. **`path`、`format` 第一行有可印 ASCII 以外的位元組**（含 tab、非 ASCII、壞掉的 UTF-8）。要照 Python 那樣判斷 UTF-8 合不合法、錯在第幾個位元組、`repr` 怎麼跳脫，sh 內建的都做不到。
2. **宣告路徑上有解不開的 symlink**。Python：懸空的當作沒有這個檔（用預設），繞圈的是錯誤（`Too many levels of symbolic links`、退 2）。sh 的 `test` 兩種都只看得到「是 symlink、`-e` 不成立」，分不出來。
3. **說明檔不是合法 UTF-8，或有 NUL**。Python 把壞的位元組換成 U+FFFD 照印；sh 沒辦法換。（這條路是錯誤分支，用了 `wc`、`tr`、`iconv` 來檢查。）
4. **這支 sh 是經 symlink 叫到的，又沒設 `AOS_EXEC_BIN`**。Python 用 `realpath` 找到真正的檔再往上找 aos-exec；POSIX sh 沒有 `realpath`。

錯誤訊息裡的「原因」（`Permission denied`、`Not a directory`、`Is a directory`）sh 拿不到 errno，是先用 `test -x`／`-d`／`-e`／`-r` 一層一層判斷、再寫上對應的字。U 裡這幾種都跟 Python 逐字一樣，但這是推出來的，不是讀到的。

## 不順的

- **「跟 Python 一樣」其實是「跟 Python 的 io 模組一樣」**。原本的 `aos-run` 只有幾行讀檔，但 `open(…, encoding="utf-8").readline()` 背後有：嚴格 UTF-8、8 KiB 一塊解碼、`\r` 也算換行（universal newlines）、`.strip()` 去掉的是 Unicode 的空白（含 U+3000、U+00A0、`\x1c`～`\x1f`）、`errors="replace"` 每一段壞的換一個 U+FFFD。C 版大概三分之一的行數在抄這些。
- **錯誤訊息用 `%r`**：讓訊息跟 Python 的 `repr` 綁在一起。
- **`/bin/sh` 是 bash**：sh 版只在 bash（POSIX 模式）試過；沒有 dash 或 busybox 可以試。
- kernel-exec-1129 的 `run.py` 在同一個 Python 行程裡跑三次：它會改 `os.environ`（`TMPDIR`、刪掉 `AOS_*`），每次跑完要放回去，不然第二次的暫存夾會長在第一次的底下。
- 跑的時候另一個 agent 在重編 aos-daemon（`build/bin/aos-daemon` 的時間在兩次之間變過）；兩次都全過，沒遇到檔不見。

## 宣告格式的發現（T6 時只記；第 1～4 條 11-30 晚上關了）

第 1～3 條照使用者選的規則（甲）定了、三個版本改了（見下一節）；第 4 條三個版本都改成只讀 `.aos/decl/aos/description`。第 5、6 條沒動。下面是 T6 時寫的原文。

`.aos/decl/aos/exec/` 底下一個檔一個值（`path`、`format`），這本身對小程式很友善：C 是 open／read，sh 是 `read`。讓 C、sh 比較難照做的是這幾件：

1. **「第一行」沒有定義到位元組**。編碼、`\r`、NUL、行尾空白都沒說；現在的規則等於「Python 怎麼讀就怎麼算」。要是寫明「值是 ASCII（或任意位元組、不含 NUL），到第一個 `\n` 為止，不去空白」，sh 版就能整段照做，C 版可以少一百多行。
2. **讀不到時分兩種**：檔不在＝用預設，其他錯（沒權限、不是目錄、symlink 繞圈、UTF-8 壞）＝停下來。sh 拿不到 errno，只好一層一層用 `test` 推。要是規則是「讀不到就當作沒有」或「只要路徑存在但讀不到就停」，sh 一行就能寫對。
3. **空的 `path` 與空的 `format` 意思不一樣**：`path` 第一行是空的＝預設 `.aos/kernel/exec`；`format` 第一行是空的＝一種叫 `''` 的格式，拒跑、退 2。`format` 是 `aos-exec `（多一個空白）也拒跑。小程式照抄不難，但容易寫錯，而且規則上看不出是故意的。
4. **說明放的地方對不上**（這是 `aos-run` 的事，不是格式的事）：`aos-run` 在格式不對時，印 `.aos/decl/aos/exec/description`，沒有就印 `.aos/description`。可是 aos-daemon 的目錄、pack 夾、aos-boot-1130 的 `root/` 都把說明放在 `.aos/decl/aos/description`（`exec/` 的上一層），`aos-run` 不看那裡。所以這些 kernel 要是哪天宣告了別的 `format`，`aos-run` 會印 `(no description)`。kernel-exec-1129 的 `kernels/inst-format` 用的是 `.aos/description`，所以它的 6a 看不出這件事。
5. **`path` 可以指到 K 外面**（`../x`），只擋了開頭是 `/` 的。沒說是不是故意的；三個版本行為一樣。
6. **找 aos-exec 靠「從自己的檔往上數幾層」**：C 有 `/proc/self/exe`，sh 沒有 `realpath`。這不是宣告格式的事，是 `aos-run` 找 aos-exec 的方法；裝到 PATH 上或設 `AOS_EXEC_BIN` 就沒這個問題。

另記：daemon 的目錄有 `.aos/decl/aos/exec/path`（內容 `.aos/kernel/exec`），沒有 `format`（沒有＝aos-exec），所以計時那條路上 aos-run 每次讀一個檔、找不到一個檔。

## 宣告檔的規則（11-30 之後）

規則只寫在一個地方：[kernel-exec-1129〈宣告檔怎麼讀〉](../kernel-exec-1129/README.md#宣告檔怎麼讀11-30擬)（【擬】，使用者 11-30「都按照推薦」選甲；第一輪審查之後收緊）。一句話：值是檔裡到第一個 `\n`（或檔尾）的位元組，不去空白；每個位元組要是 0x20～0x7E；最多 4096 個；沒有這個檔（ENOENT）或值是空的＝預設；有但不是一般檔或讀不到＝停；不阻塞地開、開了再查是不是一般檔、最多讀 4097 個位元組；說明只看 `.aos/decl/aos/description`，印它前 4096 個位元組裡的第一行，控制位元組印成 `?`。

狀態：改了、有測試、審過兩輪（第一輪三個中風險改了；第二輪沒有高、也沒有中風險，見最後〈第二輪審查〉）。下面這一節是審查之前寫的，審查改了什麼見〈第一輪審查〉。

### 三個版本怎麼做

- **Python**（`kernel-exec-1129/aos-run`，126→165 行）：`os.stat`（只有 `FileNotFoundError` 算沒有）、不是一般檔就停、`open(…, "rb").read(4097)`、找 `\n`、掃位元組。說明用 bytes 讀、寫到 `sys.stderr.buffer`。不再用 UTF-8 解碼、`strip`、`%r`。
- **C**（`aos-run.c`，488→360 行）：`stat`、`open`、讀最多 4097 個位元組、`memchr` 找 `\n`、掃一遍。抄 Python 讀檔的那些（嚴格 UTF-8 解碼、8 KiB 一塊、universal newlines、Unicode 空白的 `strip`、`errors="replace"`、`repr`）全拿掉，約 130 行。
- **sh**（`aos-run.sh`，249→233 行）：平常的路上只用內建的：
  - 檔在：`[ -f ] && [ -r ]` 之後 `IFS= read -r`。bash 的 `read` 會把 NUL 丟掉，所以真正的長度從 `/proc/$$/fdinfo/<fd>` 的 `pos:` 讀（POSIX 規定 `read` 從可 seek 的檔讀完一行後，位置要停在那行的 `\n` 後面；bash 是這樣做的）。長度對不上（有 NUL）或 `case` 比到不可印的位元組，才叫 `od` 找出是哪個位元組、第幾個。檔放在 fd 4 上讀（大括號結束後放回呼叫者的 fd 4，交給 aos-exec 的 fd 不受影響），因為 fdinfo 是讀的那一刻才產生的，`read … < fdinfo/0` 會讀到 fdinfo 自己的位置。
  - 檔不在：所在的目錄可以進（`-d`、`-x`）、那個名字什麼都沒有（`! -e`、`! -L`）＝ENOENT，沒錯；目錄更上面缺一層也一樣一層一層用 `test` 判斷。
  - `test` 分不出來的（懸空或繞圈的 symlink、沒搜尋權限的目錄、中間一層是檔）：叫一次 `dd if=<檔> count=0`，取它錯誤訊息最後一個 `: ` 後面的字。`No such file or directory`＝沒有，其他＝照印、停。這只在平常不會走的路上。（原本這裡寫「`LC_ALL=C`，就是 `strerror`」是錯的：腳本裡的 `LC_ALL=C` 沒有 export，`dd` 拿到的是呼叫者的語系，德文、中文環境下訊息被翻譯，懸空的 symlink 變成「讀不到」、退 2。第一輪審查的 L2，改了。）
  - `/proc` 沒掛時退回 `head -n 1 | wc -c` 量長度（沒在這台試過沒有 `/proc` 的情況）。

### 測試先寫

`run.py` 的 U 從 46 種情況改成 73 種（不是 root 時；root 少 3 種），三個版本一律要逐位元組一樣（`(退出碼, stdout, stderr)`），其中 50 種另外檢查 Python 的結果是規則說的那樣（退出碼加訊息裡的字）。新加或改寫的：CRLF、中間的 `\r`、tab、0x7F、NUL（第一行裡與第一行之後）、非 ASCII、壞的 UTF-8（第一行、第二行、第一行後被切斷）、行尾空白是值的一部分（`path` 與 `format` 都有）、沒有 `\n` 結尾、空的第一行與空檔（`path`、`format` 各兩種）、4096 個位元組（有 `\n`、沒有）、4097 個、太長又有 tab、太長是因為 NUL、`.aos` 是檔、`path` 是目錄、是 FIFO（不能卡住）、沒有讀權限、`exec/` 沒有搜尋權限、symlink 繞圈、懸空的 symlink（`path`、`format`）、指到檔的 symlink；說明：只看新位置（舊的兩個位置放了東西也印 `(no description)`）、第一行不去空白、第一行空的、CRLF 留 `\r`、UTF-8 照印、不是 UTF-8 照印原位元組、NUL 拿掉、20000 個位元組一行、是目錄、讀不到。

對改之前的三個版本跑（新 `run.py`、`--skip-kexec`）：202 項 40 敗——28 項是 Python 的結果不是規則說的，12 項是 sh 跟 Python 不一樣（舊 sh 停下來或沒看到 NUL）；C 跟舊 Python 一項都沒差。改之後 0 敗。

kernel-exec-1129 的 40 項沒有改任何一項檢查。它的 6a 靠 `kernels/inst-format` 的說明，那個檔從 `.aos/description` 搬到 `.aos/decl/aos/description`（`inst-undeclared`、`picker` 的也搬了，`run.py` 給根 kernel 寫說明的位置、`procs/live_kernel.py` 寫說明的位置也改到新位置），所以三個版本都不用留舊位置的退路。它的 `results/run.json` 沒換（檢查沒變，用 `git checkout` 放回），這次的輸出另存 `kernel-exec-1129/results/run-rule-1130-1.txt`（40 passed）。

### 還是不一樣、或沒做的

- **sh 讀很長的第一行**：C、Python 最多讀 4097 個位元組；sh 的 `read` 會把整行讀進來再看長度。結果一樣，只是對一個很大、沒有 `\n` 的一般檔 sh 比較慢、比較吃記憶體。（審查量到的比這裡寫的嚴重：1 TiB 的稀疏檔 sh 要轉約 90 分鐘。第一輪審查之後 sh 改用 `od -N 4097`，這條沒有了。）
- **sh 的 `\n` 後的位置靠 `/proc`**：這是 Linux 的東西；沒有 `/proc` 時多叫兩個外面的程式。（第一輪審查之後不用 fdinfo 了，這條沒有了。）
- **sh 只在 `/bin/sh` 是 bash 的這台試過**：fdinfo 那招靠「`read` 完的位置停在 `\n` 後面」，POSIX 有規定，但 dash、busybox 沒試。
- **經 symlink 叫 sh 版又沒設 `AOS_EXEC_BIN`**：照舊停下來（POSIX sh 沒有 `realpath`），這是找 aos-exec 的事，不是宣告的事。
- **daemon、pack、aos-boot 跟這條規則的關係**（查了，沒改它們）：
  - aos-daemon 只寫、不讀宣告：`src/entry.cpp` 529、538 行寫 `.aos/decl/aos/exec/path`＝`.aos/kernel/exec\n`，`src/daemon.cpp` 1279～1281 行寫 `ctl/kind`＝`file\n`、`ctl/path`＝`ctl\n`、`ctl/commands`＝一行指令名加 `\n`，`proc`、`jsonpath` 是空檔；都是 ASCII、值在第一行、後面接 `\n`，合規則。入口程式 `entry/entry.c` 711～726 行只看 `ctl/kind`、`proc` 在不在，不讀內容。（12-01 改【擬】，決策審查第 3 題：daemon 拿掉 `ctl/kind`，改擺 `ctl/file/path`＝`ctl\n`、`ctl/file/busy`＝`EBUSY\n`、`ctl/file/error`＝`status aos_ctl_error\n`，`commands` 搬到 `procctl/commands`，入口改看 `ctl/file/path`；一樣合這條規則。見 aos-daemon README「介面宣告」。）
  - pack 工具不讀 `exec/path`、`exec/format`（只在 `pack` 300～301 行看子層有沒有 `.aos/decl/aos/exec`）。它讀的是說明與自己的 `.aos/at`：子層的 `.aos/decl/aos/description`（268～298 行：嚴格 UTF-8、最多 64 KiB、去頭尾空白、要一行）與 `.aos/at`（254、322 行，`read_line`＝整個檔去空白）。說明不歸這條規則管；`.aos/at` 是 pack 自己的提示檔，不在 `decl/` 底下，也沒歸進來。要是之後把 `.aos/at` 也算宣告，改的是 `read_line`（135 行）的用法。它寫的 `OUT/.aos/decl/aos/description`（788 行）是一行加 `\n`，`decl/aos/pack` 是空檔。
  - aos-boot-1130 的 `root/.aos/decl/aos/exec/format` 是 `aos-exec\n`，合規則。

## 第一輪審查（11-30 晚）

一個只讀的審查（看 `acb7d8b70`、`b0e8931af` 的規則與三個版本、`run.py`）：沒有高風險，三個中風險、四個低風險，加上規則沒寫到的幾處。全部照下面改了【擬】；規則的新條文在 [kernel-exec-1129〈宣告檔怎麼讀〉](../kernel-exec-1129/README.md#宣告檔怎麼讀11-30擬) 第 7、9～12 條。狀態：改了、有測試、審過兩輪（第一輪三個中風險改了；第二輪沒有高、也沒有中風險，見最後〈第二輪審查〉）。

| | 審查看到的 | 改成 |
|---|---|---|
| M1 | 讀檔沒有上限：說明檔三個版本都讀到第一個 `\n`，1 TiB 的稀疏說明檔三個都不回來，300 MB 沒換行的吃大量記憶體、往 stderr 寫 300 MB；sh 讀 `path`、`format` 時 `read` 先吃完整行才查 4096，1 TiB 的 `path` 要轉約 90 分鐘 | 說明檔最多讀 4096 個位元組、只印到第一個 `\n` 或第 4096 個位元組（切掉不算錯）；`path`、`format` 三個版本都最多讀 4097 個。C 是 `read` 到上限；Python 是 `os.read` 到上限（不再 `out += b`）；sh 改用 `od -An -v -tu1 -N 4097` 讀成數字、殼自己掃 |
| M2 | 「不會卡在 FIFO 上」靠的是先 `stat` 再 `open`：rename 不停把一般檔與 FIFO 換來換去，Python 300 次卡 63 次、C 20 次、sh 95 次；sh 還會卡在 `dd`、留下沒人收的 `dd` | C、Python：`stat` 之後用 `O_RDONLY|O_NONBLOCK|O_NOCTTY|O_CLOEXEC` 開，再 `fstat` 開到的檔，不是一般檔就照「不是一般檔」辦；說明檔一樣。sh：沒有不阻塞的開法，改成殼自己開檔（`4<檔`），開到之後 `[ -f /dev/fd/4 ]` 查 fd，`od` 讀那個 fd；換成 FIFO 時卡住的是殼自己、停掉後不留下別的行程。這是規則第 10 條寫明的 sh 限制 |
| M3 | 說明照原樣印，K 可以往呼叫者的 stderr 送終端機控制碼（ESC [2K、ESC [1A、OSC 視窗標題、BEL、CR），蓋掉 `aos-run` 自己印的字 | 0x20 以下與 0x7F 印成 `?`；UTF-8 的 C1（0xC2 0x80～0xC2 0x9F）印成一個 `?`；0x80 以上的其他位元組照印（中文說明照樣看得到）。三個版本都做得到、也都便宜，所以 C1 也收了 |
| L1 | sh 把讀檔的錯當成檔尾，跑了預設的入口（`ln -s /proc/self/mem $K/$D/path`：Python、C 退 2 說 `Input/output error`；sh 印 bash 自己的錯、退 0） | sh 的 `od` 讀失敗就停，原因取 `od` 訊息最後一個 `: ` 後面的字（`LC_ALL=C`），跟 C、Python 一字不差 |
| L2 | sh 判斷「沒有這個檔」靠 `dd` 的英文訊息，但腳本裡的 `LC_ALL=C` 沒有 export：`LANG=de_DE.UTF-8`、`zh_TW.UTF-8` 下懸空的 symlink 變成「讀不到」、退 2 | 叫外面程式的地方都寫成 `LC_ALL=C 程式 …`（`od`、`dd`、`ls`） |
| L3 | 宣告檔的 symlink 可以指到 K 外面的、每個行程看到不一樣的檔（`/proc/self/comm`），三個版本讀到三個不同的入口；規則沒說 | 只寫進規則第 12 條（可以，是 K 的主人的選擇），不加檢查 |
| L4 | sh 的 `AOS_EXEC_BIN` 沒有 `/` 時走 PATH 找（Python、C 是從 cwd 算）；`-` 開頭的值變成 `exec` 的選項 | 沒有 `/` 或 `-` 開頭時前面加 `./`。跟 Python、C 的差別只剩 aos-exec 看到的 `argv[0]` 多了 `./` |
| 規則 | 說明檔的上限、FIFO 的保證、`path` 與 `format` 的順序、symlink 與 `..` 沒寫；kernel-exec-1129 README 寫「三個版本…所有宣告的情況下逐位元組一樣」太滿；本 README 寫 `dd` 是 `LC_ALL=C` 是錯的 | 規則改第 7、9 條、加第 10～12 條；「所有情況下一樣」改成「`run.py` 試過的情況下一樣，sh 的第 10 條限制例外，沒試過的不保證」；`LC_ALL=C` 那句改正（見上面〈三個版本怎麼做〉） |

### sh 版現在怎麼讀

- 宣告檔：`[ -f 檔 ]`（不是一般檔、不在，跟以前一樣用 `test` 判斷）→ 殼自己開在 fd 4（開不了時叫 `dd` 問原因，只在這條路上）→ `[ -f /dev/fd/4 ]` → `LC_ALL=C od -An -v -tu1 -N 4097 <&4` → 殼掃數字：到 10（`\n`）為止，第 4097 個還不是 10 就是太長，第一個不在 32～126 的記下來（先查長度、再報壞位元組），可印的用一張 95 格的 `case` 表換回字元。`od` 照實給每個位元組，NUL 也算，所以原本的 fdinfo 位置、`head | wc`、壞位元組時另叫 `od` 都拿掉了。
- 路徑解不開（懸空、繞圈、沒搜尋權限、中間一層是檔）：原本叫 `dd`（會開檔，換成 FIFO 時會卡），改叫 `LC_ALL=C ls -dL`（只 `stat`、不開檔）取原因。
- 說明檔：同樣的開法、`od -N 4096`，殼把每個位元組寫成 `\ooo`（或 `?`）組成一個 `printf` 的格式字串再印，所以 0x80 以上的位元組原樣出去、`%` 與 `\` 不會被當成格式。
- POSIX sh 的 `read` 不能限位元組數（bash 的 `read -N` 可以，但 dash 沒有；公司 WSL 的 `/bin/sh` 是 dash），也會丟掉 NUL，所以選了 `od`：每個在的宣告檔多叫一次外面的程式。量到的代價：只讀一個 `path` 的 kernel、不經 daemon，sh 從 1.51 ms 到 2.60 ms（多約 1.1 ms）；經 daemon 的整個呼叫兩次都約 4.8 ms，跟改之前那次一樣（那次機器比較忙），見〈數字〉。bash 的 `read -N 4097` 加 fdinfo 可以留在內建的，但 dash 沒有 `-N`，沒選。

### 還留著的（sh）

- **開檔會卡**：`test` 與殼自己開檔之間被換成 FIFO，sh 卡在開檔上（M2 的測試裡 50 次卡 3～8 次），直到有人寫那個 FIFO 或呼叫的人停掉它；停掉後不留下別的行程（測試有查）。
- **`dd` 還有一個很窄的縫**：一般檔、殼開不了（例如沒有讀權限），在叫 `dd` 問原因之前又被換成 FIFO，`dd` 會卡住，殼被 SIGKILL 時它會留下。只有「開不了」的檔才會走到這裡，換檔的競賽測試走不到。
- 只在 `/bin/sh` 是 bash 的這台試過；`[ -f /dev/fd/4 ]` 在 dash 是 `stat("/dev/fd/4")`（Linux 上跟到開著的檔），沒試過。沒有 `/dev/fd` 的系統上每個宣告檔都會被說成「不是一般檔」（原本沒有 `/proc` 時的 `head | wc` 退路拿掉了），沒試過。

### 測試先寫

`run.py` 加了 19 種並排的情況（M1 三種：1 TiB 稀疏的說明與 `path`、每次最多等 5 秒、記憶體上限 1 GiB，5 MB 沒換行的說明另查 stderr 不超過 4696 個位元組；M3 四種：控制碼、C1、切在 C1 中間、中文切在 4096；順序兩種；L1 一種；L2 七種：`LANG=de_DE.UTF-8 LANGUAGE=de` 與 `LC_MESSAGES=zh_TW.UTF-8 LANGUAGE=zh_TW` 兩種環境，這台 `locale -a` 有這兩個語系；L4 兩種），改了三種舊的（說明的 `\r`、NUL、20000 個位元組，原本照「原樣印」寫），加 M2 的競賽（16 項）。也改了：叫的那一方逾時算敗（以前三個都逾時時「C＝Python」會過）。

對改之前的三個版本跑（`git archive HEAD` 抄到暫存夾、換上新的 `run.py`、`--skip-kexec`）：276 項 28 敗；新加或改寫的 83 項裡就是這 28 項敗，其餘 55 項在舊程式上就過（例如三個版本一樣地照原樣印控制碼時「C＝Python」「sh＝Python」會過，敗的是「Python 照規則」那一項；順序那兩種舊程式本來就對）。敗的：說明的規則 9 項（舊的三種改寫加 M3 四種、M1 兩種）、M1 的比對 3 項（三個都逾時也算敗）與 stderr 大小 1 項、L1 1 項、L2 7 項、L4 2 項、M2 4 項（Python `path` 100 次卡 10 次、C 2 次，說明檔 Python 8 次、C 3 次）加 sh 留下 `dd` 1 項（那次 sh `path` 50 次卡 23 次、留下的 `bash` 子殼與 `dd` 由 `run.py` 照 PID 收掉）。改了之後 0 敗。

## 第二輪審查（11-30 晚，fable 只讀，看 `added25f2a`）

沒有高風險、也沒有中風險。第一輪的 M1、M3、L1、L2、L4 與 C、Python 的 M2 都確認擋住（1 TiB 的空洞檔 0.03 秒內回來；用 `renameat2` 原子地換檔，C 與 Python 各 500 次 0 次卡住；2450 個隨機佈局、六種 locale，C 版開 ASan＋UBSan，三版只在宣告檔連到 `/proc/self/comm` 時不同——規則第 12 條寫了）。sh 版的位元組對照表 95 個可印字元都對、kernel 的位元組到不了 `printf` 的格式指令。

四個低風險，都沒改程式，只把話寫準（規則第 9、10 條各補了一段）：

1. **`dd` 那個縫比上面寫的寬**：一個沒有讀權限的一般檔與 FIFO 互換，sh 版 300 次裡卡 84 次，SIGTERM 之後其中 29 次留下一個子殼與卡住的 `dd`（SIGKILL：92 次卡、47 次留下）。上面「停掉後不留下別的行程」只對「殼自己卡在開檔上」那種成立。可以的改法：`open_reason` 不叫 `dd`，只用 `test` 與 `ls -dL` 判斷。還開著。
2. **`/dev/null` 開不了時 sh 版照跑預設入口**：`2>/dev/null` 失敗的訊息結尾也是 `No such file or directory`，被當成「宣告檔不存在」，`path` 與 `format` 兩個宣告都被略過；C 與 Python 照常拒。條件在呼叫者這邊（沒有 `/dev/null` 的環境），不在 kernel 那邊。還開著。
3. **「送不了終端機控制碼」只對 UTF-8 終端機成立**：單獨的 0x9B 這類位元組照印（UTF-8 終端機當壞字；8 位元終端機當控制碼）。把不合法的 UTF-8 換掉也擋不住（合法的中文裡本來就有 0x80～0x9F 的位元組），所以沒加；規則第 9 條寫明這個假設。
4. **環境不全時 sh 版的理由不準**：沒有 `/dev/fd` 時每個宣告檔都說「不是一般檔」；PATH 上沒有 `od` 或 `ls` 時停在 `command not found`（結果對、理由怪）。

沒試的：kernel 夾放在它主人控制的檔案系統上（FUSE、卡住的 NFS）時 `stat` 自己就會卡，三版都一樣，`O_NONBLOCK` 幫不上；被換成裝置檔時 C 與 Python 會先不阻塞地開它、`fstat` 才拒（只對有權限開裝置的呼叫者有差）。
