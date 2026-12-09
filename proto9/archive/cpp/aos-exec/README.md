aos-exec（proto9）：從 proto8 的 aos-exec 抄進來、拿掉 `AOS_STACK` 與 inst 單子的「執行一個資料夾程式」小工具（C++20，不連 proto8 任何東西），其餘行為照舊，等下一輪再瘦。

# aos-exec（proto9，11-25）

← [proto9](../../../README.md)｜前身：[proto8 aos-exec](../../../../proto8/cpp/aos-exec/README.md)（規則全文在它的 `docs/01..05`）

## 它是什麼、跟 proto8 那支差在哪

`aos-exec [--ws WS] [--dotenv-override] XXX [ARGS...]`：XXX 是資料夾、檔、或 `檔#/指標`。它定好工作區（`AOS_WS`）、走進 XXX（cd、讀那裡的 `.env`）、照 `$AOS_ENTRY`（預設 `_entry`）挑出入口、設好 `AOS_CF`／`AOS_CD`／`AOS_CO`，然後 **exec** 入口（不留在中間，結束碼就是入口的、pid 也是同一個）。自己出錯時 stderr 一行 `aos-exec: error: 代號 原因`、退 1。

使用者 11-25 定的（原話）：aos-exec「抄進去瘦身」、「可能要大改」；proto9 不給 `AOS_STACK`；proc 入口先只收可執行檔與 argv 陣列。所以這一版只做了兩件事，其餘一行都沒改行為：

| 拿掉的 | 現在怎樣 |
|---|---|
| `AOS_STACK` | 沒有 `--stack`、`--stack-lazy`（連短名 `-s`）：給了＝`FlagUnknown`，原因多一句 `(proto9 has no AOS_STACK)`。不算預設值、不 export、不建任何資料夾（工作區裡不會冒出 `.stack`）、也不收空的 stack。呼叫者環境裡本來就有 `AOS_STACK` 的，原樣傳下去，aos-exec 不讀它（相對路徑不轉絕對、不在也不建）。`.env` 裡寫 `AOS_STACK=…` 就只是一個普通變數。 |
| inst 單子 | 有 `argv` 的 JSON 物件不再跑：`EntryBad`，原因 `bad entry: <檔[#指標]> is an inst sheet (a JSON object with argv); inst sheets are not supported in proto9`。`src/inst/`、aos-inst（C 庫）、跟著它們的時鐘、`timeout_*`、轉訊號、整群收、`run_inst`、`Result` 全部沒帶進來。 |

還留著的入口種類：有 `+x` 又看內容像程式的檔（`#!`、ELF、或整份不是 JSON）、非空 JSON 陣列（argv）；另外兩種「帶路」照舊：JSON 字串＝轉向（全新的一跳）、沒有 `argv` 的 JSON 物件＝當資料夾往下挑。

公開介面 `include/aos/exec.hpp` 只剩 `run_cli`（等同命令列，會 chdir、setenv，要在 fork 出來的子行程裡叫）與 `argv0`；錯誤代號收進內部的 `src/common/common.hpp`。

## 怎麼編、怎麼跑、怎麼測

```
cd proto9/cpp/aos-exec
make            # build/libaos-exec.a、build/bin/aos-exec；-Wall -Wextra 沒有警告
make test       # 另編測試用的 build/bin/resolve-check，再跑 python3 tests/run.py（全部）
python3 tests/run.py test_proto9_removed      # 只跑某一組
TMPDIR=~/.aos/scratch/xxx make test           # 測試的暫存夾放哪（照 Python tempfile 的 TMPDIR）
build/bin/aos-exec --help
```

argv 陣列的 `argv[0]` 帶 `/` 又 exec 不了時，會在前面插 `aos-exec` 再照 PATH 找；要用這條，`build/bin` 得在 PATH 上（測試自己會放）。

## 從哪裡帶進來什麼

全部是「抄過來再刪」，沒有新寫的邏輯；檔頭第一行都寫了出處。

| 這裡 | 從 proto8 哪裡 | 行數（這裡／原本） | 帶什麼、沒帶什麼 |
|---|---|---|---|
| `src/`（`cli`、`common`、`env`、`find`、`launch`、`main.cpp`）、`include/aos/exec.hpp` | `cpp/aos-exec` | 1,043／約 1,840 | 拿掉 `src/inst/`（675 行）、`setup_stack`／`drop_stack_if_empty`、旗標表的兩個旗標、`Kind::Inst` |
| `src/util/` | `cpp/aos-util`（`error`、`io`、`cli`、`files`、`text`，加 `dirs.cpp` 的 `is_dir`） | 583／1,048 | 只留 `Error` 與 5 個代號、`dumps`、`fail`、`parse_cli`、`usage_error`、`abspath`、`dirname`、`join`、`read_file`（`is_dir` 11-30 用不到了，拿掉）、`split_hash`、`is_utf8`、`space_at`、`lstrip`、`rstrip`；`proc`、`clock`、`signals`、原子寫入、`load_cfg`、`parse_sub_cli`、`read_stdin` 都沒帶 |
| `src/directive/` | `cpp/aos-directive`（`directive.hpp`、`internal.hpp`、`env`、`resolve`、`ref`、`md`） | 1,615／1,635 | 只留 `resolve` 用得到的；`resolve_shallow`、`resolve_keys`、`md_ls`、`md_tree`、命令列沒帶。`ref.cpp` 拆出 `spot.cpp`，926 行的 `md.cpp` 拆成 `md.hpp`＋`md_text`／`md_blocks`／`md_walk` 三份（每檔 ≤ 300 行） |
| `../third_party/nlohmann/` | `cpp/third_party/nlohmann`（json.hpp 3.12.0、LICENSE.MIT、VERSION） | 單檔標頭，原樣 | proto9 第一份 third_party |
| `tests/data/*.json` | `py/tests/md_path_cases.json`（只留 get／missing 兩種案例）、`py/tests/ref_path_cases.json` | 資料 | 給 `test_directive_*` 用 |

## 入口照給的路徑開（11-30）

【擬】使用者 11-30「都先按推薦」（[完全體規劃-1130](../../../../thinking/2026-11/30/完全體規劃-1130.md) 的題 3 甲：aos-exec 照給的路徑開、不解開）。起因是 [kernel-exec-1129](../../experiments/kernel-exec-1129/README.md) 的 3a、3c：經 `/proc/<PID>/cwd/…` 叫入口時，以前的 `realpath` 解出來是那隻 proc 自己 mount namespace 裡的路徑，呼叫者這邊沒有就 `Internal cannot cd into : …`，剛好有同一條路徑就跑了呼叫者這邊的另一個檔。

**規則**：XXX、資料夾裡挑到的入口、字串轉向的目標、`$ref` 的檔，一律照給的路徑開、cd、exec，不解開捷徑。相對的從目前目錄算（字串轉向從寫著它的那個檔所在的資料夾算，跟以前一樣）。印出來的路徑（`AOS_CF`、`AOS_CD`、錯誤訊息）整理字面時只拿掉 `.` 與重複的 `/`，`x/..` 只在 `x` 是真的、進得去的資料夾（`lstat` 看不是捷徑、有 x 權限）時才消掉，`x` 是捷徑（含 `/proc/<PID>/cwd`）、不在或進不去就留著 `..`（`src/util/files.cpp` 的 `shown_walk`）。找檔不照這個字串走，見下面〈審過一輪之後〉。

- `AOS_CF`＝入口檔照給的路徑（絕對、捷徑沒解開）；`AOS_CD`＝它所在的資料夾（也是 aos-exec cd 進去的那個）；`AOS_CO` 不變。以前兩個都是 `realpath` 過的。
- 入口檔是捷徑時，不再 cd 到它指到的資料夾，就在捷徑所在的資料夾跑（`AOS_CD` 也是那裡）；那邊的 `.env` 照舊不讀。
- 繞圈偵測（資料夾繞圈、字串轉向繞圈、`$ref` 繞圈）以前比的是 `realpath` 的字面，現在比身分（`stat` 的 `st_dev`＋`st_ino`；轉向與 `$ref` 另外加上「在哪個資料夾拿到」，見下面），經捷徑或 `..` 繞回來照樣抓得到（有測試）；錯誤訊息裡印的是給的路徑。
- 捷徑檔直接當 XXX（`aos-exec p/link`，`link` 指到 `real/t`）：在 `p` 跑、讀 `p/.env`，`AOS_CF=…/p/link`、`AOS_CD=…/p`（以前是 `real` 那邊、讀 `real/.env`）。跟資料夾裡挑到的捷徑入口同一條規則（有測試）。
- 測試：新加 `tests/test_given_path.py`（17 條）：沒 root 用 `unshare -Urm` 起一支小行程，在自己的 mount namespace 裡掛 tmpfs、cd 進去睡著，外面經 `/proc/<pid>/cwd/…` 叫資料夾、檔、JSON argv（含 `#/…` 與旁邊檔的 `$ref`）、字串轉向 `"../prog"`、`/proc/<pid>/cwd/../k/prog`，各兩組（呼叫者這邊同路徑沒有東西／放了會印 `DECOY` 的檔）；另有捷徑資料夾的 `AOS_CD`、四種經捷徑或 `..` 的繞圈。改之前 13 條敗（12 條 `/proc` 的、1 條捷徑資料夾），改之後全過。沒有 `unshare -Urm` 的機器那 12 條會 skip。

改了的舊測試（照舊規則寫的，換成新規則；沒有刪、沒有放寬）：

| 測試 | 以前要 | 現在要 |
|---|---|---|
| `test_kept.py` `test_symlinked_entry_cds_to_real_folder`，改名 `test_symlinked_entry_stays_in_link_folder` | `_entry` 是捷徑指 `real/t`：`CF=real/t`、`CD=real`、目前目錄 `real` | `CF=p/_entry`、`CD=p`、目前目錄 `p`（`real/.env` 照舊不讀） |
| `test_entry_missing.py` `test_relative_from_cwd` | `agents/../nope`（`agents` 不在）印 `…: <d>/nope` | 印 `…: <d>/agents/../nope`（`agents` 不在，`..` 不消；核心實際走的就是這條，以前印的 `<d>/nope` 可能是一個存在的檔） |

`make test`：改之前 75 條全過；加了新測試、還沒改程式時 92 條 79 過、13 敗；改了之後 92 條全過（`TMPDIR=~/.aos/scratch/aos-exec-1130`）。kernel-exec-1129 的 `run.py` 3a、3c 也過了（那邊 README 有數字）。

變差的、要知道的：

- **捷徑入口在捷徑那邊跑**：入口檔是捷徑時，cwd、`AOS_CD`、字串轉向與 `$ref` 的相對路徑都從捷徑所在的資料夾算，不是捷徑指到的那邊。靠「cd 到實際資料夾」找旁邊檔的捷徑入口會找不到。捷徑資料夾當 XXX 也一樣：`AOS_CD` 是捷徑的路徑，跟 `pwd -P` 不一樣。
- **`.md` 看寫的名字**：`$ref` 的檔是不是 md，看寫的路徑是不是 `.md` 結尾；`x.json` 是捷徑指 `x.md` 時，以前當 md 讀，現在當 JSON 讀（反過來也是）。
- **路徑裡會有 `..`**：`..` 前面那段是捷徑或不在時，`AOS_CF`／`AOS_CD`、錯誤訊息裡會留著 `..`。
- **中途被換掉**：11-30 審過一輪後改成 fd（見下一節）：資料夾開一次、之後都從它算，所以路徑上的捷徑、`/proc/<PID>/cwd` 在開完之後換掉不影響。還剩入口檔本身那一段：看種類與 exec 都是「那個資料夾裡的那個名字」各走一次，名字（或它是捷徑時指到的檔）在中間被換掉，exec 到的是新的那個（跟 `realpath` 時代一樣）。
- **經 `/proc/<PID>/cwd` cd 進去之後的目前目錄**：入口裡 `getcwd`／`pwd -P` 給的是那隻 proc 那邊的路徑（在呼叫者這邊不存在，或核心加 `(unreachable)`），入口要找自己資料夾裡的檔請用 `$AOS_CD`，或相對路徑（相對路徑照舊能用，cwd 本身是對的）。
- **沒改的**：`$ref` 字串本身的字面整理（`src/directive/spot.cpp` 的 `ref_spot`，`lexically_normal`）照舊會消 `..`（`sub/../x.json` 的 `sub` 是捷徑也照字面消）。這條規則跟 proto8 的 Python `refpath`、`ref_path_cases.json` 共用，沒動。11-30 審過一輪後，`$ref` 的起點改成相對的 `.`（入口檔所在的資料夾），所以 `/proc/<PID>/cwd` 正下方的檔寫 `{"$ref": "../x.json"}` 現在是核心從那個資料夾走的 `../x.json`，不再變成 `/proc/<PID>/x.json`（有測試）。

### 審過一輪之後（11-30）

一輪唯讀審查找到兩個中風險、四個低風險，都有重現。狀態見下一節〈審過兩輪之後〉。

| 審查 | 問題 | 現在怎樣 |
|---|---|---|
| M1（中） | 存起來的路徑字串在每次 cd 之後又照字面走一次，經 aos-exec **自己的** `/proc/self/cwd`、`/proc/<自己的 pid>/cwd` 的路徑中途變了意思：`aos-exec /proc/self/cwd/p` 給 `EntryMissing`；有 `p/p/_entry` 時默默跑了裡面那個、配的是外面的 `.env` | 資料夾一律用 fd：`openat(…, O_PATH\|O_DIRECTORY)` 開一次、`fchdir` 進去，之後這一跳的找檔（`.env`、`$AOS_ENTRY` 一段段、入口檔、`.json` 補找、種類、讀 JSON）都從那個 fd（或 cd 之後的目前目錄）算；exec 走 `./名字`（`execvp` 帶 `/` 不找 PATH，`#!` 與沒 `#!` 退回 sh 都照舊；pid、argv0 的規矩、結束碼不變；第二輪審查後改回一般情形 exec 絕對路徑，見下一節）。字串轉向的下一跳從寫著它的檔所在資料夾的 fd 算。argv 陣列與 JSON `.env` key 的 `$ref` 起點給相對的 `.`，不接成絕對字串 |
| M2（中） | 呼叫者站在別的 mount namespace 的資料夾裡（`cd /proc/<PID>/cwd` 之後）時，相對的 XXX 接的是 `getcwd()` 的字串，那是對方那邊的路徑：`aos-exec prog`、`./prog/_entry` 跑到呼叫者這邊同路徑的假檔，沒有就 `EntryMissing` | 相對的 XXX 從目前目錄的 fd（`open(".")`）算，不從字串算 |
| L1（低） | 捷徑檔直接當 XXX 讀的是捷徑所在資料夾的 `.env`，README 沒寫、沒測試 | 照新規則，寫進上面〈規則〉、加測試 |
| L2（低） | 硬連結：同一個檔放在兩個資料夾，相對路徑的意思不同，卻被當成轉向繞圈／`$ref` 繞圈 | 繞圈比「在哪個資料夾拿到（身分）＋哪個檔（身分）＋指標」；同一個資料夾裡經硬連結繞回來照樣是繞圈（有測試）。另加轉向次數上限 **64**【擬】：超過＝`EntryBad bad entry: too many redirects (more than 64): <檔>`（以前沒有上限；繞圈偵測不認跨資料夾的同一個檔之後，靠它保證停得下來）。`$ref` 沒加上限：資料夾、檔、指標都是有限的，鏈一定會撞到同一組 |
| L3（低） | 繞圈偵測每一步把前面每一個都再 `stat` 一次（3000 步的鏈 0.03 秒→2.17 秒） | 身分走到時記下、之後只比記下的。3000 層 `$ref` 的鏈：改之前 2.09 秒、改之後 0.013 秒（同一台、各量一次）；轉向有上限 64 |
| L4（低） | `given_path` 比核心寬：`a.json/`、`a.json/.` 會跑（核心是 `ENOTDIR`），`priv/../x.json`（`priv` 權限 000）先摺掉再開（核心不讓過） | 找檔交給核心照原字走，所以這兩種現在是 `EntryMissing`（跟 `realpath` 時代一樣） |

印出來的路徑（`AOS_CF`、`AOS_CD`、錯誤訊息）照舊是「照給的路徑」，只拿來看、放進環境，不再拿來找檔。**相對的 XXX** 印的是 `getcwd()` 的字串接上 XXX（跟之前一樣）。

這輪多了或變差的、要知道的：

- **經自己的 `/proc/self/cwd` 給的 XXX**：`AOS_CF`／`AOS_CD` 是照給的字串（例 `/proc/self/cwd/p/_entry`），入口那邊的 `/proc/self/cwd` 已經是 `p` 了，所以那個字串在入口裡指的是別的地方（`p/p/_entry`）。入口要找自己資料夾的檔用相對路徑（cwd 是對的）。
- **呼叫者在別的 mount namespace 裡、給相對的 XXX（M2 那種）**：入口跑的是對的，但 `AOS_CF`／`AOS_CD` 是對方那邊的路徑字串，在入口這邊指到別的地方（同路徑的假資料夾，或不存在）。**工作區**：沒給 `--ws`／`AOS_WS` 時工作區＝`getcwd()` 的字串，有字串轉向時下一跳會再檢查一次它在不在，這邊沒有就 `WsMissing`、有假的就用假的（測試裡那條明給 `AOS_WS` 繞開）。第二輪審查後下一跳不再照字串檢查，見下一節 L-b。
- **argv 陣列裡 `$ref` 的錯誤訊息**：路徑變成相對的（從入口檔所在的資料夾算，例 `$ref cannot read nope.json`），後面多一句 `(relative paths count from <AOS_CD>)`。`$ref` 繞圈的訊息也印相對路徑。`resolve-check`（測試小工具）給的起點是絕對的，訊息不變。
- **轉向的絕對目標經 `/proc/self/cwd`**：在那一刻的 cwd（寫著轉向的檔所在的資料夾）算，跟核心在那一刻開它一樣。
- **fd 沒關**：一跳開幾個 `O_PATH` 的 fd，帶 `O_CLOEXEC`，exec 時自動關；跳數有上限，資料夾繞圈會被擋，數量有限。（第二輪審查後改成用不到就關，見下一節 L-a。）
- `.md` 照寫的名字判斷、捷徑後面的 `..` 是指到的資料夾的上一層，這兩條照舊，這輪補了測試。

測試：`tests/test_given_path.py` 17→40 條（多 23 條：M1 五條〔資料夾、經自己 pid、檔、JSON argv 帶 `$ref`、轉向，旁邊都放了會跑錯的 `p/p`〕；M2 三條×兩組〔相對的 `prog`、`./prog/_entry`（一條兩個 subTest）、相對的轉向、`/proc/<PID>/cwd` 正下方的 `$ref "../top.json"`〕；L4 五條〔尾巴 `/`、進不去的 `priv/..`、根的 `..`、捷徑後面的 `..`、真資料夾的 `..` 摺掉〕；L1 一條；`.md` 照寫的名字兩條；L2 四條〔轉向、`$ref` 經別的資料夾的硬連結、同資料夾硬連結照樣是繞圈、轉向上限〕）。先寫測試、程式還沒改時對 HEAD（eed3eecd5）跑：115 條 95 過、20 敗（16 個測試方法；subTest 各算一次），敗的正是 M1、M2、L2、L4 那些；`.md`、L1、根與捷徑的 `..`、同資料夾硬連結那 7 條本來就過（補的是釘住現狀）。沒有 `unshare -Urm` 的機器 `/proc/<PID>/cwd` 那兩組現在共 18 條會 skip。改了之後 115 條全過（`make test` 與 `TMPDIR=~/.aos/scratch/aos-exec-1130` 各跑一次）。kernel-exec-1129 的 `run.py` 照舊 32 過、0 敗（跑完把它改寫的 `results/run.json` 還原）。程式由 opus 子 agent 寫，未再審。

### 審過兩輪之後（11-30）

第二輪唯讀審查（看上一節改的）：沒有高風險，一個中風險（M-new，有重現），三個低風險。狀態：**改了、有測試、審過三輪（第二輪的中風險修了；第三輪沒有高、也沒有中風險，五個低風險沒修，見〈第三輪審查〉）**。

| 審查 | 問題 | 現在怎樣 |
|---|---|---|
| M-new（中） | 上一節改成 exec `./名字` 之後，`#!` 腳本與沒 `#!` 的腳本拿到的 `$0` 變成相對的 `./_entry`（以前是入口的絕對路徑）：先 cd 再讀 `"$0"` 的腳本讀不到；python 的 `sys.argv[0]` 也是 `./py`；`/proc/<pid>/cmdline` 從 `/bin/sh /…/e/ps` 變 `/bin/sh ./ps`，`ps`、`pgrep -f` 看不出是哪個入口。ELF 的 `argv[0]` 本來就是 `./名字`，不受影響 | 【擬】exec 的路徑改成：照給的絕對路徑（`AOS_CF` 那個字串，`found.file`）**現在從這裡走、跟從資料夾 fd 找到的是同一個檔**（`stat` 那個字串與 `fstatat(資料夾 fd, 名字)` 的 `st_dev`＋`st_ino` 一樣）就 exec 它；不一樣或走不到（經 aos-exec 自己的 `/proc/self/cwd`、呼叫者站在別的 mount namespace 裡給相對的 XXX 這類）才退回 `./名字`。`argv[0]` 照舊一律 `./名字`。所以一般情形 `$0`、`sys.argv[0]`、cmdline 跟 eed3eecd5 之前一樣是絕對路徑；經別隻 proc 的 `/proc/<PID>/cwd/…` 給的，`$0` 就是那個字串（從入口那邊照樣開得到同一個檔） |
| L-a（低） | (1) `locate` 開不了資料夾一律說 `entry not found`，蓋掉 `EMFILE`、`EACCES`；(2) 資料夾 fd 一路留到 exec，`ulimit -n` 低時，很深的資料夾（1100 層 `_entry` 資料夾、ulimit 1024）或 64 次轉向（ulimit 64）失敗，以前的程式可以 | (1) 不在（`ENOENT`、`ENOTDIR`）照舊；fd 用完（`EMFILE`、`ENFILE`、`ENOMEM`）＝`Internal cannot open <路徑>: Too many open files`；其他（`EACCES`、`ELOOP`…）照舊 `EntryMissing`，後面多 `(Permission denied)` 這類原因。(2) `Dir` 的 fd 改成共用持有，最後一份不用了就關：往下走、轉向時上一層的 fd 關掉，繞圈偵測只留記下的身分。1100 層＠ulimit 1024、64 次轉向＠ulimit 64 現在都跑得起來（手動各試一次）；ulimit 5 以下才跑不了 |
| L-b（低） | 沒給 `--ws`／`AOS_WS`、呼叫者的目前目錄在別的 mount namespace 裡：`AOS_WS` 是 `getcwd()` 的字串，在呼叫者這邊指到別的資料夾（有同路徑的假資料夾就默默用它；有字串轉向時下一跳照字串再檢查一次，沒有就 `WsMissing`） | 修了一半：第一跳從真正的目前目錄（`.`）檢查工作區，記下那個字串；之後的跳碰到同一個字串就不再照字串 `stat`，所以不會再 `WsMissing`。**`AOS_WS` 的值照舊是 `getcwd()` 的字串**，在這種情形下指的是呼叫者這邊同路徑的資料夾（不存在或是假的）：從這邊沒有一條普通路徑能指到對方 mount namespace 裡的那個資料夾（`/proc/self/cwd` 會跟著入口的 cd 變、`/proc/<aos-exec 的 pid>/fd/N` exec 時就關了），所以沒辦法給一個對的字串。要正確就明給 `--ws`／`AOS_WS` |
| L-c（低，舊程式也一樣） | `$ref` 的鏈 60000 個檔把堆疊用完（當掉）；扇出的 `$ref` 陣列（每層 `[a, a]`）跑很久；每個 `$ref` 都重讀、重解析那份檔 | **沒改，只記在這**：`$ref` 沒有深度上限、沒有快取。加深度上限要動 `src/directive/`（跟 proto8 的 Python 規則共用），這輪不動。入口檔是自己人寫的，這幾種只在入口刻意寫壞時發生 |

測試：新加 `tests/test_exec_path.py`（13 條：`$0` 絕對〔`#!`、沒 `#!`、相對的 XXX〕、python `sys.argv[0]`、`/proc/$$/cmdline`、先 cd 再讀 `"$0"`、捷徑入口拿捷徑的路徑、ELF 的 `argv[0]` 照舊 `./_entry`、經自己的 `/proc/self/cwd` 退回 `./_entry`、argv 陣列與插進去的 aos-exec 不變；ulimit 32 走 120 層資料夾、ulimit 24 轉 60 次、`EACCES` 印出原因）；`tests/test_given_path.py` 40→44 條（`ProcCwd` 與 `ProcCwdWithDecoy` 各多兩條：經 `/proc/<PID>/cwd` 的 `$0`〔給絕對的＝那個字串、站在裡面給相對的＝`./_entry`，兩種都跑對的檔、從入口的目前目錄讀 `"$0"` 讀得到自己〕、沒給 `AOS_WS` 站在裡面的字串轉向）。先寫測試、程式還沒改時對 HEAD（8d146a568）跑：132 條 118 過、14 敗（M-new 10 條、L-a 3 條、L-b 沒有假資料夾那條）；本來就過的 4 條（ELF、`/proc/self/cwd` 退回、L-b 有假資料夾那條〔默默用假的，`AOS_WS` 照舊指著它〕）是釘住現狀。改了之後 132 條全過（`TMPDIR=~/.aos/scratch/aos-exec-1130`）。kernel-exec-1129 的 `run.py` 照舊 32 過、0 敗（跑完把 `results/run.json` 還原）。

這輪要知道的：

- **捷徑入口的 `$0`**：是捷徑的路徑（`…/p/_entry`），跟 eed3eecd5 起的規則一致；eed3eecd5 之前是捷徑指到的實際路徑。ELF 的 `argv[0]` 是 `./捷徑的名字`（之前是 `./實際的名字`）。
- **經自己的 `/proc/self/cwd`、或站在別的 mount namespace 裡給相對的 XXX**：`$0` 是 `./名字`，入口先 cd 到別處再讀 `"$0"` 會讀不到（要用 `$AOS_CD` 或不 cd）。這兩種的 `AOS_CF` 也指到別處（上一節）。
- **檢查與 exec 之間**：比完身分到 exec 之間，那個絕對路徑上的東西被換掉，exec 到的是新的那個（第三輪審查量過，比這裡原本寫的「跟 eed3eecd5 之前一樣」差：見〈第三輪審查〉第 1 條）。
- argv 陣列的 `argv[0]`（含插 aos-exec 的那條）照舊是寫的字（相對的從入口所在資料夾算），沒動；`$ref` 錯誤訊息是相對路徑那條（上一節）也沒改回來。
- 程式由 opus 子 agent 改，未再審。

### 第三輪審查（11-30，只讀，看 `e1ecf5db4`）

沒有高風險、沒有中風險。確認的：第二輪的 `$0` 修掉了；64 種平常的叫法跟 `eed3eecd5~1` 比，63 種輸出、環境變數、cwd、`$0`、退出碼一模一樣（差的一種是 symlink 後面的 `..` 不摺，本來就寫了）；第一輪的 M1、M2 沒有回來；同路徑、同 inode 號但不同檔案系統的假檔騙不過身分比對；`ulimit -n 7` 下 64 次轉向、9 段 `AOS_ENTRY`、40 層資料夾都跑得動。

五個低風險，都有重現，**都沒修**：

1. **檢查到 exec 之間換掉，比原本寫的差。** 握得住路徑字串的一方（`/proc/<PID>/cwd` 後面那隻 proc 一直換 cwd，或一條一直換指向的 symlink）可以讓「跑的檔」與「讀的 `.env`、cd 進去的夾」來自不同的夾：1500 次裡約 360～590 次混到；改之前與只握 fd 的那一版（`8d146a568`）是 0 次。真的把兩個資料夾對調（`renameat2`）則改之前也會（約一半）。握得住路徑的人本來就決定跑什麼，所以算低；要關掉得改成全程經 fd exec，腳本的 `$0` 就會變成 `/dev/fd/N`。
2. **fd 快用完時，有 `+x` 的 JSON 入口會被當成 shell 腳本跑。** `ulimit -n 5` 下，判斷「像不像程式」那一步開檔失敗就當成是程式（這段邏輯在這幾次改動之前就有；現在 aos-exec 自己多握兩個資料夾 fd，所以剩不到三個可用 fd 就會碰到）。
3. **上面寫「ulimit 5 以下才失敗」不準**：6 的時候多段 `AOS_ENTRY` 與巢狀資料夾也會失敗（錯誤訊息是對的），7 才都過。
4. **工作區那條只修了沒寫的預設**：站在別的 mount namespace、有轉向時，`--ws .`、`--ws sub` 還是 `WsMissing`。
5. **預設工作區在兩跳之間被刪掉不再被發現**：入口照跑，`AOS_WS` 指到不存在的夾（明寫 `--ws` 或 `AOS_WS` 的照舊報 `WsMissing`）。


## 測試（11-25 最後一次：75 條，75 過、0 敗；11-30：92 條，92 過、0 敗；11-30 審過一輪後：115 條，115 過、0 敗；審過兩輪後：132 條，132 過、0 敗）

`make test` 跑 `tests/run.py`（unittest，只用這個夾 `build/bin/` 裡的兩支）。

| 檔 | 條數 | 驗什麼 |
|---|---|---|
| `test_proto9_removed.py` | 12 | 這一版新加：拿掉的旗標都是 `FlagUnknown` 而且入口沒跑；沒有 `AOS_STACK` 時入口看不到它；工作區、資料夾裡不會冒出 `.stack`（含出錯時）；外面給的 `AOS_STACK`（相對、絕對、不在、空字串）原樣傳到入口、不建；inst 單子在檔、指標、物件裡、資料夾的 `_entry.json`、轉向之後、經插進去的 aos-exec、帶 `#!` 首行，一律 `EntryBad` |
| `test_cli.py` | 6 | 旗標只認 XXX 前面、XXX 後原樣給入口（抄 proto8 `aos-util/tests/test_parse_cli.py` 的 `test_exec_args_stay_raw`）、`--`、`--help`、`ArgumentsBad`／`FlagUnknown`／`WsMissing` 的整行 |
| `test_classify.py` | 6 | 抄 proto8 同名檔：種類看內容不只看 `+x`；`argv[0]` 是 `+x` 的 JSON 會插 aos-exec；其他 JSON 值 `EntryBad` |
| `test_entry_missing.py` | 3 | 抄 proto8 同名檔（11-30 改了一條的期望，見上一節） |
| `test_given_path.py` | 44 | 11-30 新加：入口照給的路徑開；審過一輪後多 23 條（見〈審過一輪之後〉），兩輪後多 4 條（見〈審過兩輪之後〉） |
| `test_exec_path.py` | 13 | 11-30 第二輪審查後新加：exec 的路徑（腳本的 `$0`、cmdline、ELF 的 `argv[0]`）、`ulimit -n` 低時走得深、開不了的原因（見〈審過兩輪之後〉） |
| `test_ref_hash.py` | 6 | 抄 proto8 同名檔：入口裡的 `#/…` 指入口檔自己；原本用 inst 單子的兩條改成 argv 陣列 |
| `test_kept.py` | 16 | 這一版新加，給之後砍東西當警報：`.env`（展開、不蓋／`--dotenv-override`、錯不印值、Unicode 空白、JSON `.env` key）、`AOS_ENTRY` 多段、資料夾贏 `.json`、`.json` 補找、`#/` 與 `AOS_CO`、兩種繞圈、轉向是新的一跳、插 aos-exec、PATH、結束碼、捷徑入口（11-30 改成留在捷徑所在的資料夾） |
| `test_directive_hash.py`、`test_directive_spot.py`、`test_directive_md.py`、`test_directive_md_cases.py` | 9＋10＋6＋1 | 帶進來的指示詞程式：抄 proto8 `aos-directive/tests` 三份（經測試小工具 `resolve-check`，等於 aos-directive 命令列的瘦身版）、`aos-json/tests/test_md_cases.py` 的 get／missing 部分（共 77 個 md 案例） |

proto8 沒搬過來的測試：

| 測試 | 為什麼 |
|---|---|
| `aos-exec/tests/test_stack_lazy.py`（4 條） | 整份在測 `--stack-lazy` 與 stack 的建立；換成 `test_proto9_removed.py` 的反向測試 |
| `aos-exec/tests/test_classify.py` 的 `test_zero_timeout…`、`test_timeout_ms…` 兩條、`test_argv0…` 裡 inst 那一半 | inst 單子拿掉了 |
| `aos-exec/tests/test_classify.py` 的 `test_daemon_ctl_same_rule` | 測的是 proto8 的 Python `daemon_ctl`，proto9 沒有 |
| `aos-json/tests/test_md_cases.py` 的 ls、tree 案例；miss 的原因字面比對 | `md_ls`／`md_tree` 沒帶進來；原因字面原本拿 proto8 的 Python `mdpath` 對，這裡只驗 `DirectiveBad` |
| `aos-util/tests/test_parse_cli.py` 其他條 | 測 aos-json、aos-lock、aos-loop，不是 aos-exec |
| `py/tests/` 裡提到 aos-exec 的二十來份（`apps/agent/test_add_dotenv.py`、`apps/daemon_ctl/test_envs_portable.py`、`apps/tools/test_pointer.py`、`test_hook_*`…）、`aos-daemon`、`aos-loop`、`aos-llm` 的測試 | 都是透過 proto8 的 daemon、loop、tools、hook 去叫 aos-exec，而且多半交給它 inst 單子；那些程式 proto9 沒有 |
| `py/tests/test_tool_entry_exec.py` | 查 proto8 `py/tools`、`templates` 的 `_entry` 有沒有 `+x`，跟這支程式本身無關 |

## 還能砍的

下一輪瘦身的候選，**這一版都沒動**，只量、只寫。行數是大約、只算 `src/`（不含測試）。

| 東西 | 約幾行 | 砍了以後什麼不能用 |
|---|---|---|
| `$ref` 指到 `.md`（`md.hpp`、`md_text`、`md_blocks`、`md_walk`，加 `ref.cpp` 的 `load_md`） | 985 | `{"$ref": "x.md#/標題"}` 讀不到，變 `DirectiveBad`（當 JSON 讀失敗）。全夾最大的一塊，佔現在 src 的三分之一 |
| 指示詞整套（`src/directive/` 全部，加 `launch.cpp` 的 `argv_of`、`dotenv.cpp` 的 `json_env` 裡解指示詞那幾行） | 1,640（含上一列） | argv 陣列只能寫字面字串，`{"$env": …}`、`{"$ref": …}`、`$path`、`$prefix` 都不認；JSON `.env` key 的值只能是字串。只留 `$env`＋`$path`／`$prefix` 的話約 80 行就夠 |
| 　└ `$ref` 陣列合併（`merge`、`Resolved`、`dir_of`） | 70 | `{"$ref": ["a.json", "b.json#/c"]}` 不再合成一份 |
| 　└ `#./`、`#../`（所在物件起算） | 50 | 只剩 `#/` 從根算 |
| `parse_cli` 的通用部分（短名表、`keep`、像負數的字、`--x=V`…） | 130 | 換成 aos-exec 自己 30～40 行的小解析；`-w` 這類短名、`--ws=V` 寫法看要不要留 |
| 沒有 `argv` 的 JSON 物件當資料夾（`classify` 的往下挑、`json_env`、記「最後讀的 `.env`」） | 60 | 一份 JSON 裝很多工具、`cfg.json` 照 `_entry` 一路往下挑不行了；JSON 的 `.env` key 跟著沒了 |
| `#/指標` 尋址（`split_hash`、`locate`、`classify` 的指標、`AOS_CO`） | 45 | `aos-exec cfg.json#/tools/t` 不能用；`AOS_CO` 永遠空（跟上一列一起砍就能整個拿掉 `AOS_CO`） |
| `$AOS_ENTRY` 多段（`sub/run`）與資料夾繞圈偵測 | 45 | `AOS_ENTRY` 只能是一個名字；`.env` 寫 `AOS_ENTRY=sub/run` 會找不到 |
| 字串轉向與繞圈偵測（`Kind::Redirect`、`Chain`、`run_cli` 的迴圈） | 35 | `_entry` 寫 `"../other"` 不再轉過去，變 `EntryBad`；要轉向就用捷徑（symlink）或可執行檔 |
| `AOS_WS`／`--ws` 與工作區（`check_ws`、`Layer` 的蓋回、`WsMissing`） | 35 | 入口拿不到 `AOS_WS`；`.env` 的 `${AOS_WS}` 變「沒設」報錯。proto9 的 proc 有自己的目錄（`AOS_MOUNT`），工作區這個想法可能整個用不到 |
| Python 樣式的 `dumps`（只在錯誤訊息裡印 JSON 用） | 45 | 換 nlohmann 的 `dump()`，錯誤訊息裡的 JSON 少了 `, `、`: ` 的空格 |
| `.env` 認 Unicode 空白（`text.cpp` 的 `space_at`、`lstrip`、`rstrip`） | 70 | 換成只認 ASCII 空白約 10 行；值頭尾的全形空白、不換行空白會留在值裡（跟 python-dotenv 不一樣） |
| 「最後讀的那份 `.env` 自己設了 `AOS_CF`／`AOS_CD`／`AOS_CO` 就不蓋」 | 15 | 這三個一律由 aos-exec 決定，`.env` 改不了 |
| `--dotenv-override` | 25 | `.env` 永遠蓋不過外面已有的變數。proto8 的 `ctl add` 會生 `["aos-exec", "--dotenv-override", "--", …]`，那種 argv 會變 `FlagUnknown` |
| `argv[0]` 帶 `/` 又不能 exec 就插 `aos-exec`（`argv0`） | 25 | `["tools/stamp", "a"]` 這種「argv 第一格是資料夾程式」會 `LaunchFailed`，要自己寫 `["aos-exec", "tools/stamp", "a"]` |
| `.json` 補找（`has_extension`、`locate` 與挑入口時補 `.json`） | 17 | `aos-exec tool` 找不到 `tool.json`、資料夾裡要叫 `_entry` 不能叫 `_entry.json` |
| ~~入口是捷徑時 cd 到實際的資料夾、不讀那邊 `.env`~~ | — | 11-30 已經拿掉（入口照給的路徑開，見〈入口照給的路徑開〉） |
| `AOS_ENTRY=.env`（`.env` 本身當入口） | 6 | 少一個很少用的寫法 |
| ENOEXEC → `/bin/sh` | 0（glibc 的 `execvp` 白送） | 砍反而要多寫：改用 `execve` 得自己照 PATH 找（約 30 行）。可以順手砍的是 `is_program` 裡「`+x` 又不是 JSON＝程式」那條（約 8 行，還要把整份檔讀進來試 JSON）；砍了 `+x` 沒 `#!` 的腳本會變 `EntryBad` |
| 靜態庫＋公開標頭（給 fork 後叫 `run_cli` 的人） | 30（含 Makefile） | 只剩命令列；之後 daemon 想不 exec 就直接在子行程叫 `run_cli` 的路沒了 |

## 留下來的東西裡，跟 proto9 想法對不上的

- **cd 會被 proc 自己蓋掉**：proto9 的 proc 起來後會 chdir 到自己掛出來的目錄（介面草稿：`/proc/<PID>/cwd` 就是它的目錄）。aos-exec 幫入口 cd 進資料夾這件事，只在 exec 那一刻有用；入口之後還要找自己資料夾裡的檔，要用 `$AOS_CD`（絕對路徑），不要靠目前目錄或相對路徑。11-30 起 `$AOS_CD` 是給的路徑、不解開捷徑，`/proc/<PID>/cwd/…` 這種也照樣能用。
- **`AOS_WS` 預設＝呼叫者的目前目錄**：沒給 `--ws`、外面也沒 `AOS_WS` 時，工作區就是叫它的人站的地方。proto9 的 daemon 站在自己的掛載目錄裡，從那裡叫 aos-exec，工作區會變成 daemon 自己的 FUSE 目錄；相對的 XXX 也從那裡算。接 daemon 時要明給絕對路徑。
- **環境變數的名字是 proto8 那套**：aos-exec 只認、只設 `AOS_WS`、`AOS_ENTRY`、`AOS_CF`／`AOS_CD`／`AOS_CO`；proto9 的 `AOS_ROOT`、`AOS_NAME`、`AOS_MOUNT`、`AOS_NAME_PID` 它不知道，原樣傳。`.env` 不加旗標蓋不掉它們（好），加了 `--dotenv-override` 蓋得掉（daemon 給的名字可能被 `.env` 改掉）。
- **「入口只收可執行檔與 argv 陣列」跟兩種帶路**：字串轉向、沒 `argv` 的 JSON 物件當資料夾，嚴格說不是入口種類，所以這次留著；要不要算進「先只收那兩種」，等使用者說。
- **插 `aos-exec` 要靠 PATH**：proto9 還沒談怎麼裝（`bin/` 放哪），argv 陣列的 `argv[0]` 是資料夾程式時，PATH 上得先有這支 aos-exec。
- **對得上的**：可執行檔與 argv 陣列都是 exec，pid 不變（插進去的 aos-exec 也是 exec），daemon 拿到的 pid 就是入口的 pid；拿掉 inst 單子之後 aos-exec 不再留在中間當監工，也不再有自己的行程群組與轉訊號。
