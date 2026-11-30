家機小實驗 T6（11-30）：把 kernel-exec-1129 的 `aos-run`（Python，約 130 行）照同一個命令列、同樣的行為再寫兩次：一次 C（靜態、只用 libc）、一次 POSIX sh。kernel-exec-1129 原本的 40 項檢查對三個版本都是 40 過、0 敗；`aos-run /usr/bin/true --kernel $AOS_ROOT` 從約 15 ms（Python）降到約 3.2 ms（C）、約 4.5 ms（sh），直接叫 daemon 的入口約 2.3 ms。

# aos-run-1130

← [proto9](../../README.md)｜原本的：[kernel-exec-1129](../kernel-exec-1129/README.md) 的 `aos-run` 與 `run.py`｜計時用的 daemon 設定：[aos-boot-1130](../aos-boot-1130/README.md) 的 `root/daemon.json`（抄到暫存夾用）

沒改這個夾以外的任何檔（`cpp/`、kernel-exec-1129、pack-1129、aos-boot-1130 都沒動，也沒重新 make 它們）。沒用 sudo、沒裝東西。kernel-exec-1129 的 `run.py` 沒改，是 import 進來跑的；它的 `results/run.json` 沒被寫到（`run.py` 有一項檢查這件事）。

## 先講結論

- **C 版**：`aos-run.c`（488 行，含註解）、`Makefile`，產出 `build/aos-run`（靜態，約 0.9 MB）。kernel-exec-1129 的 40 項全過；另外 46 種情況的並排比對（同一組參數、同一個環境，比退出碼、stdout、stderr 的每個位元組）加交給 aos-exec 的環境，跟 Python 版全一樣，包括 UTF-8 壞掉時 Python 印的那句 `'utf-8' codec can't decode …`。比 Python 快約 12 ms，比直接叫入口只多約 1 ms（多出來的大多是 aos-exec 本身，約 0.5 ms）。
- **sh 版**：`aos-run.sh`（249 行）。40 項全過；46 種情況裡 39 種跟 Python 一樣，6 種照設計停下來（印 `the sh version stops here`、退 2），1 種不一樣；環境少一個 `_`（見下）。平常的路上只用 shell 內建的，只多一次 fork（找自己所在的夾）。sh 做不到的地方見〈sh 做不到的〉。
- **宣告格式**：用 C 寫不難；用 sh 寫，難的不是格式本身，是「Python 版怎麼讀檔」被當成了規則（UTF-8、`\r`、錯誤訊息裡的 `repr`、讀不到時分 ENOENT 跟別的錯）。另外發現 `aos-run` 找說明的地方跟 daemon、pack、aos-boot 放說明的地方對不上。見〈宣告格式的發現〉。只記，沒改。

## 怎麼跑

```
cd proto9/experiments/aos-run-1130
make                      # build/aos-run（build/ 被 repo 的 .gitignore「build/」擋掉，不進 git）
python3 run.py            # 約 3 分鐘；PASS／FAIL 一行一項，最後一行 SUMMARY
python3 run.py --skip-kexec --n 5     # 不跑 kernel-exec-1129 那 40 項，只比對與計時
```

`run.py` 做四件事：

1. `make`。
2. **U**（並排比對）：在暫存夾做 30 多個小 kernel、46 種叫法，三個版本用同樣的參數、環境、cwd 跑，aos-exec 換成一支只印參數與 `AOS_RUN_KERNEL` 的假程式（有一項用真的 aos-exec），比 `(退出碼, stdout, stderr)`。sh 有三種預期：一樣、停下來（要看到 `the sh version stops here`、退 2、stdout 空）、不一樣（印 `NOTE`，不算過或敗）。再比一次交給 aos-exec 的環境變數。
3. **kernel-exec-1129 的 40 項**：用 importlib 載入它的 `run.py`，把模組裡的 `AOS_RUN` 換成要測的那個版本，各跑一次（Python 先跑當對照，再 C、sh）。它的 `open` 換成一個包裝：寫 `results/run.json` 時改寫到暫存夾。它用 `pack build` 組包時，凡是帶 `--at <kernel-exec-1129>=<同>` 的，都多加一條 `--at <這個夾>=<同>`（三個版本都加），因為 5d、K2、N2、D4、D5 是在 proc 的天空裡叫 aos-run，新版本的檔要看得到。它的成本那段用 `--n 3`（`--kexec-n` 可改）。
4. **計時**：起一個自己的 aos-daemon（aos-boot-1130 的 `daemon.json` 抄到暫存夾），每種叫法 30 次、輪流叫（避免機器忽快忽慢只影響某一種），取中位數；最後對它送 SIGTERM、等它結束，查沒有留下行程。

暫存夾在 `$TMPDIR`（沒設就是 `~/.aos/scratch/aos-run-1130`）底下的 `run-XXXX`，跑完刪掉（`--keep` 留著）。

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| `aos-run.c` | C 版。一個檔，只用 libc |
| `Makefile` | `cc -O2 -static`，產出 `build/aos-run` |
| `aos-run.sh` | sh 版（`#!/bin/sh`；這台的 `/bin/sh` 是 bash，沒有 dash 可以試） |
| `run.py` | 測試與計時，印 PASS／FAIL 與 SUMMARY |
| `results/run-1.txt`、`run-2.txt` | 兩次 `python3 run.py` 的完整輸出（家目錄換成 `~`） |

## 數字

兩次 `python3 run.py`（家機，Linux 6.18.63）：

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
| 直接叫入口 `$AOS_ROOT/.aos/exec /usr/bin/true` | 2.26 | 2.42 |
| `aos-exec $AOS_ROOT/.aos/exec /usr/bin/true`（沒有 aos-run） | 2.79 | 2.92 |
| Python `aos-run -h`（只有起動） | 13.24 | 13.14 |
| C `aos-run -h` | 0.27 | 0.27 |
| sh `aos-run -h` | 0.93 | 0.98 |

Python 版這裡量到約 15 ms，比 kernel-exec-1129 README 寫的 13.5 ms 多；這次是在計時迴圈裡跟其他叫法輪流叫，沒查差在哪。

拆開看（手量，40 次中位數，不經 daemon：kernel 的入口就是 `/usr/bin/true` 的複本）：sh 1.71 ms（設了 `AOS_EXEC_BIN`）→ 2.06 ms（沒設，要找自己所在的夾，多一次 fork 約 0.35 ms）；C 0.78 ms；直接 `aos-exec 入口` 0.69 ms；`/usr/bin/true` 自己 0.22 ms。也就是：C 版 aos-run 本身約 0.1 ms，其餘是 aos-exec 與入口；sh 版約 1.0～1.4 ms，其中 bash 起動約 0.7 ms。

kernel-exec-1129 自己的成本表也跟著換了 aos-run（`--n 3`，只當參考）：`aos-run STAMP --kernel R`（到 exec 為止）run-1 Python 13.1、C 3.3、sh 4.5 ms；run-2 15.1、3.0、4.1 ms。

## 跟 Python 版不一樣的地方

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

## 宣告格式的發現（只記，沒改）

`.aos/interfaces/aos/exec/` 底下一個檔一個值（`path`、`format`），這本身對小程式很友善：C 是 open／read，sh 是 `read`。讓 C、sh 比較難照做的是這幾件：

1. **「第一行」沒有定義到位元組**。編碼、`\r`、NUL、行尾空白都沒說；現在的規則等於「Python 怎麼讀就怎麼算」。要是寫明「值是 ASCII（或任意位元組、不含 NUL），到第一個 `\n` 為止，不去空白」，sh 版就能整段照做，C 版可以少一百多行。
2. **讀不到時分兩種**：檔不在＝用預設，其他錯（沒權限、不是目錄、symlink 繞圈、UTF-8 壞）＝停下來。sh 拿不到 errno，只好一層一層用 `test` 推。要是規則是「讀不到就當作沒有」或「只要路徑存在但讀不到就停」，sh 一行就能寫對。
3. **空的 `path` 與空的 `format` 意思不一樣**：`path` 第一行是空的＝預設 `.aos/exec`；`format` 第一行是空的＝一種叫 `''` 的格式，拒跑、退 2。`format` 是 `aos-exec `（多一個空白）也拒跑。小程式照抄不難，但容易寫錯，而且規則上看不出是故意的。
4. **說明放的地方對不上**（這是 `aos-run` 的事，不是格式的事）：`aos-run` 在格式不對時，印 `.aos/interfaces/aos/exec/description`，沒有就印 `.aos/description`。可是 aos-daemon 的目錄、pack 夾、aos-boot-1130 的 `root/` 都把說明放在 `.aos/interfaces/aos/description`（`exec/` 的上一層），`aos-run` 不看那裡。所以這些 kernel 要是哪天宣告了別的 `format`，`aos-run` 會印 `(no description)`。kernel-exec-1129 的 `kernels/inst-format` 用的是 `.aos/description`，所以它的 6a 看不出這件事。
5. **`path` 可以指到 K 外面**（`../x`），只擋了開頭是 `/` 的。沒說是不是故意的；三個版本行為一樣。
6. **找 aos-exec 靠「從自己的檔往上數幾層」**：C 有 `/proc/self/exe`，sh 沒有 `realpath`。這不是宣告格式的事，是 `aos-run` 找 aos-exec 的方法；裝到 PATH 上或設 `AOS_EXEC_BIN` 就沒這個問題。

另記：daemon 的目錄有 `.aos/interfaces/aos/exec/path`（內容 `.aos/exec`），沒有 `format`（沒有＝aos-exec），所以計時那條路上 aos-run 每次讀一個檔、找不到一個檔。
