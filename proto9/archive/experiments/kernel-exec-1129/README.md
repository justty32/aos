家機小實驗（11-29 深夜～11-30）：拿現成、一行沒改的 proto9 `aos-exec` 當「`aos-run xxx --kernel K`」的標準叫法，對六種 K（aos-daemon、pack、活 proc 當邊界、活 proc 自己決定、proc 從裡面叫、不是可執行檔的入口）真的跑過，附一支約 130 行的 `aos-run`、`run.py`（32 項：30 過、2 敗，兩次一樣；11-30 改了 aos-exec 之後 3a、3c 也過，32 項全過；11-30 daemon 自己擺入口（T3）之後 1a 翻過來、加 D1～D5，37 項全過；11-30 pack 改成裡外同一種佈局（`b47572ba1`）之後 5a～5f、K1b、K2b 改寫成新的樣子、加 5g、N1、N2，40 項全過，兩次一樣；11-30 晚上宣告檔的讀法定到位元組【擬】、`aos-run` 照它改、說明只讀 `.aos/decl/aos/description`，40 項沒改、照樣全過；同一晚第一輪審查之後規則收緊（讀檔有上限、不阻塞地開、說明的控制位元組印成 `?`）、`aos-run` 照改，40 項照樣全過）、三個後果的實際輸出、花費的時間與「要改現有程式才做得到的」清單。

# kernel-exec-1129

← [proto9](../../../README.md)｜想法出處：[深聊-極致自定義環境-1128 第 5 輪](../../../../thinking/2026-11/28/深聊-極致自定義環境-1128.md#第-5-輪11-29-深夜使用者直接跟-main-alt)｜用到的：[aos-exec](../../cpp/aos-exec/README.md)、[aos-daemon](../../cpp/aos-daemon/README.md)、[pack-1129](../pack-1129/README.md)（`pack build`、`run`、`run --in`）、[scenario 的小 init](../pack-1129/scenario/README.md#第二種擺法小-init-在前面agent-是普通-procmode-small-init11-29-傍晚)（照它的想法另寫了一支更小的）

> **12-02：跟上 proto9 spec 12-01 的改名。** 宣告夾 `.aos/interfaces` 改叫 `.aos/decl`，kernel 的入口從 `.aos/exec` 搬到 `.aos/kernel/exec`（使用者 12-01 定，當時寫在 [spec](../../../spec/README.md) 第一節；入口搬家見第 13～15 條）。這個夾的程式、測試與資料夾直接換成新名、不留舊名（只有 aos-daemon 那一版新舊都認）；這份 README 裡 12-01 以前的紀錄也一律改寫成新名（講的是同一個東西）；`results/` 裡的舊輸出照原樣留著，用的是舊名。
>
> **12-06：** 「`.aos/decl/<介面名>` 擺著就算有這個介面」那套已從 proto9 規範拿掉（現行出處：[spec](../../../spec/README.md)「一、`.aos`」開頭；「有沒有某個介面」改成拿介面去量，見 [iface.md](../../../spec/iface.md)），aos-daemon 的 `.aos/decl/` 與舊名 `.aos/interfaces`、`.aos/exec` 也拿掉了（說明改放 `.aosm`）。這個夾是當時的紀錄，程式與內文照舊不改。

使用者睡了，沒人可問；我自己定的都標【擬】。沒改 repo 裡任何現有的檔（aos-exec、aos-daemon、aos-procfs、pack 工具、scenario 都沒動；只在 `cpp/aos-exec`、`cpp/aos-daemon` 跑了 `make`，`build/` 不進 git）。沒用 sudo、沒裝東西、沒連網、沒叫模型。

## 先講結論

- **大致是**：`aos-run xxx --kernel K` ＝「讀 K 的宣告找出入口位置，再 `exec aos-exec K/.aos/kernel/exec xxx …`」。入口是可執行檔、JSON 陣列、JSON 字串轉向、沒有 `argv` 的 JSON 物件（一個 kernel 好幾種起法），這四種 aos-exec 都照原樣接得上，pid 一路不變（1c），aos-exec 自己只花約 0.5 ms。
- **對不上、而且要改現有程式才補得起來的兩處**：
  1. **`--kernel /proc/<PID>/cwd`（使用者說的 `$AOS_AGENT_1_CWD`）用不了**：aos-exec 把入口路徑 `realpath` 開，`/proc/<PID>/cwd` 解出來是那隻 proc **天空裡**的路徑，在呼叫的人這邊不存在，報 `aos-exec: error: Internal cannot cd into : No such file or directory`（3a）；要是呼叫的人這邊剛好有同一條路徑，**跑的是呼叫者這邊的另一個檔**（3c 真的跑出 `DECOY`）。改用那個夾在主機上的路徑就能跑（3b、4、K3）。**11-30 改了 aos-exec 之後**（照給的路徑開、不 realpath，【擬】使用者 11-30「都先按推薦」，見 [aos-exec README](../../cpp/aos-exec/README.md#入口照給的路徑開11-30)），3a、3c 都過：`/proc/<PID>/cwd` 現在跑得起來，跑的是那隻 proc 的入口。
  2. **同一個 pack，外面看與裡面看佈局不一樣**：11-29 是：外面 K＝pack 夾，沒有 `.aos/`（pack 的資訊在 `OUT/aos/`）；裡面 proc 的 `/.aos` 只有 `layers`、`pack`（`run --in` 的 child 多 `parent`），**沒有 `/.aos/kernel/exec`**，pack 工具也不准在 `/.aos` 底下放東西（`--at /.aos/kernel/exec=…` → `DST /.aos/kernel/exec may not be / or under /proc, /dev, /.aos`）。各層與 pack 自己的入口在 `/.aos/layers/<名>/kernel/exec`、`/.aos/pack/exec`、`/.aos/parent/exec`，`aos-run --kernel /.aos/layers/l1` 照預設找 `.aos/kernel/exec` 找不到（K2）。那時的 `/.aos/kernel/exec` 是我在 daemon 設定裡手加一條 bind 做出來的。**11-30 pack 改佈局之後**（`b47572ba1`，【擬】使用者 11-30「都先按推薦」「做」，見 [pack-1129〈裡外同一個樣子〉](../pack-1129/README.md#裡外同一個樣子pack-夾本身就是一個-kernel-的夾t411-30擬使用者-11-30都先按推薦做可以單獨撤)），這一條對不上的已經不在：外面 `OUT/.aos/kernel/exec` 是 `pack build` 寫的（`pack run`；有 `AOS_ROOT` 時 `--reuse`），`aos-run CMD --kernel OUT` 什麼都不用加就能跑（N1、K2b）；裡面 `/.aos` 是 `decl kernel layers pack`，`/.aos/kernel/exec` 是 `pack build --exec entries/inside_exec.py` 綁進去的（唯讀，`run.py` 不再自己加 bind），`aos-run CMD --kernel /` 直接能用（5d、N2）；`.aos/decl/aos/description` 裡外讀到同一份（5c）。子層自己的 `.aos/kernel/exec` 照舊在 `/.aos/layers/<名>/kernel/exec`、不升成 `/.aos/kernel/exec`（K2）。
- **其他對不上的**是規矩層面的，`aos-run` 補得了：aos-exec 只認入口檔、不認 K；入口在 `K/.aos` 裡跑（cwd 換掉）；字串轉向之後「從哪個 kernel 來」就沒了；不是可執行檔時 aos-exec 只報錯、不印 kernel 的說明。見〈跟現成 aos-exec 對不上的〉。
- **從裡面起同級的**：普通 proc 碰不到 daemon 的 `ctl`（5a），所以一定要有一個拿得到 `ctl` 的人代下。pack 工具 11-30 起只負責把入口放到 `/.aos/kernel/exec`，接的人還是要自己準備：這次留著小 init（`procs/kinit.py`），proc 跑天空裡的 `/.aos/kernel/exec xxx` 就經它的 socket 起一支同一包 pack 的同級 proc（5b、5d、N2）。scenario 那邊做同一件事的是 sinit：它的 `entry.py` 用 `pack build --exec` 綁在 agent 的 `/.aos/kernel/exec`，送的是跟 socket 一模一樣的 `start` 請求，檢查與額度都在 sinit（見 [scenario README](../pack-1129/scenario/README.md)）。
- **窄的 child 起寬的 proc**：11-29 是：`run --in` 的 child（`--pids 16`、在 par 底下）經 `/.aos/parent/exec` 起出一支用 par 那一包、不在 par 底下的最上層 proc（5e）。11-30 pack 改佈局之後，`/.aos/parent` 裡沒有 `exec`（5e 現在量的是「叫了是 127、什麼都沒起」），child 的 `/.aos/kernel/exec` 是工具的 `no-exec`（退 126、說原因，5f）；child 直接跑入口程式的複本，小 init 也拒（5g，小 init 11-30 改成跟 sinit 一樣只收最上層 proc 的請求）。
- **11-30 T3：daemon 自己擺入口了**（[aos-daemon README「入口」](../../cpp/aos-daemon/README.md)，【擬】使用者 11-30「都先按推薦」「做」）：daemon 的目錄有 `.aos/kernel/exec`、每隻 `procs/<名>/` 也有，一行沒改的 `aos-run`、aos-exec 對 `--kernel /proc/<PID>/cwd`、`--kernel /proc/<PID>/cwd/procs/<名>` 直接能用，init 經 `/aos` 也一樣（1a、D1～D5）。入口是 daemon 擺的靜態 C 程式，所以 `aos-run --kernel R` 從約 25 ms 降到約 13.5 ms（剩下的大多是 `aos-run` 自己的 Python）。旁邊那個夾（1b～1d）照留著比。
- **花費**：`aos-run` 本身是 Python，啟動約 10.5 ms；入口也是 Python 時再約 12.5 ms；daemon 從寫 `ctl` 到 exec 約 1.6 ms。所以 `aos-run xxx --kernel 根 kernel` 中位數約 25 ms，直接寫 `ctl` 約 1.65 ms。見〈數字〉。

## 怎麼跑

```
cd proto9/cpp/aos-exec && make          # build/bin/aos-exec（這次之前沒有 build）
cd ../aos-daemon && make                # build/bin/aos-daemon（這次 make 沒有東西要重編）
cd ../../experiments/kernel-exec-1129
python3 run.py                          # 約 18 秒；40 項 PASS／FAIL，最後一行 "N passed, M failed"；結果寫 results/run.json
python3 run.py --n 5 --keep             # 數字每種只量 5 次；留下暫存夾
```

暫存夾在 `$TMPDIR`（沒設就用 `~/.aos/scratch/kernel-exec-1129`）底下的 `run-XXXX`，跑完刪掉。`run.py` 起一個 aos-daemon（init＝`kinit.py`），另外 `pack run` 會各自起私用的 daemon；跑前跑後各查一次殘留（見最後一節）。

手動用 `aos-run`：

```
aos-run [--kernel K] CMD [ARGS...]      # 或照使用者的寫法：aos-run CMD --kernel K [ARGS...]
```

`K` 沒給就用 `$AOS_KERNEL`。入口位置＝`K/` 加上 `K/.aos/decl/aos/exec/path` 的值（沒有這個檔就是 `.aos/kernel/exec`）。`K/.aos/decl/aos/exec/format` 的值不是 `aos-exec` 時不跑，印 kernel 的說明（`K/.aos/decl/aos/description` 的第一行）與格式名、退出 2。其餘 `exec aos-exec -- K/<入口> CMD ARGS…`，環境多一個 `AOS_RUN_KERNEL=<K 的絕對路徑>`。K 在 `/proc/` 底下時先印一行提醒（`AOS_RUN_QUIET=1` 不印）。宣告檔的「值」怎麼讀見下一節。

## 宣告檔怎麼讀（11-30【擬】）

使用者 11-30「都按照推薦」，答「宣告檔的『第一行』定成什麼」選甲：**只收 ASCII，到第一個 `\n`（或檔尾）為止，不去空白**。下面的細節是照這句、用最簡單的寫法定的，每條都是【擬】。這裡是唯一寫規則的地方；`aos-run` 的三個版本（這裡的 Python、[aos-run-1130](../aos-run-1130/README.md) 的 C 與 sh）照這裡做，別的地方連過來。

管到的檔：`K/.aos/decl/aos/` 底下「一個檔一個值」的宣告，現在用到的是 `exec/path`、`exec/format`。說明檔只歸第 7、9～12 條管。第一輪審查之後（11-30 晚，【擬】）改了第 7、9 條，加了第 10～12 條，見〈第一輪審查〉。

1. **值**：檔裡從頭到第一個 `\n` 之前的位元組；沒有 `\n` 就到檔尾。不去空白、不轉碼。`aos-exec `（多一個空白）不是 `aos-exec`；`bin/run `（多一個空白）指的是叫 `bin/run ` 的檔。
2. **能用的位元組**：只有可印的 ASCII，0x20～0x7E（空白到 `~`）。其他的——NUL、tab、`\r`、其他控制字元、0x7F、0x80 以上（含 UTF-8 的中文、壞掉的 UTF-8）——值裡只要有一個就停，退 2，訊息說是哪個位元組、在第幾個位元組（從 0 數）：`aos-run: error: <檔>: byte 0x09 at offset 7 of the first line; a declaration's first line is printable ASCII (0x20-0x7e) up to the first \n`。
3. **`\r`**：就是一個不能用的位元組，沒有特別待遇；所以 CRLF 的檔會被拒，訊息多一句 `; 0x0d is \r: write the file with \n line ends, not \r\n`。
4. **長度**：值最多 4096 個位元組，再長就停，退 2：`<檔>: the first line is longer than 4096 bytes`。先看長度、再看位元組（太長又有壞位元組時說的是太長）。NUL 也算長度。
5. **第一個 `\n` 之後**：不讀、不檢查（後面有壞位元組、NUL 都沒關係）。
6. **空的值**（檔是空的，或第一個位元組就是 `\n`）：跟沒有這個檔一樣，用預設。`path` 與 `format` 同一條：`path` 空＝`.aos/kernel/exec`，`format` 空＝`aos-exec`。（以前 `format` 空的會被當成一種叫 `''` 的格式、拒跑。）
7. **沒有這個檔 vs 有但讀不到**：
   - 沒有＝照著路徑找（symlink 跟過去）得到「沒有這個檔」（ENOENT），包括懸空的 symlink → 用預設。
   - 其他找不到的原因（中間有一層不是目錄、目錄沒有搜尋權限、symlink 繞圈……）→ 停，退 2：`cannot read <檔>: <原因>`，原因就是系統的錯誤字（`Not a directory`、`Permission denied`、`Too many levels of symbolic links`）。
   - 找到了但不是一般檔（目錄、FIFO、裝置、socket）→ 停：`cannot read <檔>: not a regular file`。第 10 條說怎麼開才不會卡在 FIFO 上。
   - 是一般檔但打不開或讀不了（例如讀的時候出 `Input/output error`）→ 停：`cannot read <檔>: <原因>`。原因是英文的系統錯誤字，跟呼叫的人的語系無關。
8. **值裡的 `"` `'` `\`** 照原樣印：錯誤訊息裡的值用雙引號包起來（`"/abs/entry" must be relative to the kernel`、`has format "aos-inst/1"`），不跳脫。
9. **說明檔**（`K/.aos/decl/aos/description`，只看這一個地方）：自由文字，不歸上面第 1～6 條管。最多讀 4096 個位元組；要印的是到第一個 `\n` 或第 4096 個位元組為止（先到的那個），更長的切掉、不算錯（說明只是給人看的）。印的時候：0x20 以下的位元組（含 NUL、tab、`\r`、ESC）與 0x7F 都印成 `?`；UTF-8 的 C1 控制字元（兩個位元組 0xC2 0x80～0xC2 0x9F）也印成一個 `?`；其他位元組（0x80 以上，例如 UTF-8 的中文、壞掉的 UTF-8）照原樣印。所以 kernel 的說明送不出終端機的控制碼（清行、移游標、改視窗標題、響鈴、`\r` 回行首），蓋不掉 `aos-run` 自己印的字。切在一個字的中間時，最後半個字照原樣印。沒有、讀不到、不是一般檔、第一行是空的，都印 `(no description)`。 這一條假設呼叫者的終端機是 UTF-8 的（第二輪審查）：單獨一個 0x80～0x9F 的位元組照原樣印，UTF-8 終端機把它當壞字；8 位元（Latin-1）的終端機會把 0x9B 當控制碼，這種終端機上只有「只印 ASCII」才擋得住，沒做。雙向文字的控制字（如 E2 80 AE）也照印，只能在說明那一行裡把字的順序弄亂，動不了游標、蓋不到前面的字。
10. **怎麼開、讀多少**（`path`、`format`、說明檔都一樣）：先 `stat`，不是一般檔就不開；再用不阻塞的方式開（`O_NONBLOCK`），開到的檔再查一次是不是一般檔（`fstat`），不是就照「不是一般檔」辦。所以在兩步中間被換成 FIFO 也不會卡住。`path`、`format` 最多讀 4097 個位元組，說明檔最多讀 4096 個，檔再大也一樣快。**sh 版的限制**：POSIX sh 沒有不阻塞的開法，sh 版是殼自己開檔、開到之後查 fd 是不是一般檔，所以在 `test` 與開檔之間被換成 FIFO 時，sh 版會卡在開檔上，直到有人寫那個 FIFO 或呼叫的人把它停掉（卡住的是殼自己，停掉後不留下別的行程）。 第二輪審查補兩句：sh 版另有一個縫——殼自己開不了的一般檔（例如沒有讀的權限）在它叫 `dd` 問原因之前被換成 FIFO，`dd` 會卡住，這時呼叫者把 sh 版停掉會留下一個子殼與 `dd`（300 次裡卡 84 次、其中 29 次留下）；sh 版還要有 `/dev/null`、`/dev/fd` 與 PATH 上的 `od`、`ls`——`/dev/null` 開不了時它會把兩個宣告都當成沒有、照跑預設入口（另外兩版不受影響）。這兩處都還開著。
11. **順序**：先讀、查 `path`（含「不能是絕對路徑」），再讀、查 `format`，格式不是 `aos-exec` 時才讀說明檔；遇到第一個錯就停，後面的不讀。
12. **symlink 與 `..`**：宣告檔可以是 symlink，跟過去讀（K 的主人本來就決定 K 裡的一切）；指到 `/proc/self/…` 這種每個行程看到不一樣的檔時，三個版本讀到的會不一樣，這是 K 的主人的選擇，不另外擋。`path` 的值可以有 `..`、可以指到 K 外面，不另外擋（aos-run-1130 的發現第 5 條）。

為什麼這樣定：用 C 照做是 `stat`、`open(O_NONBLOCK)`、`fstat`、讀最多 4097 個位元組、掃一遍；用 sh 照做是殼自己開檔、`test -f /dev/fd/4`、`od -N 4097` 讀成數字再掃（POSIX sh 的 `read` 不能限位元組數、也會丟掉 NUL，所以每個在的宣告檔要叫一次 `od`；sh 的細節見 [aos-run-1130](../aos-run-1130/README.md#宣告檔的規則11-30-之後)）。三個版本在 aos-run-1130 的 `run.py` 試過的每一種情況下逐位元組一樣，只有第 10 條寫明的 sh 限制例外；沒試過的情況不保證。

### 第一輪審查（11-30 晚）

一個只讀的審查看了這條規則與三個版本（這裡的 Python、aos-run-1130 的 C 與 sh）：沒有高風險，三個中風險、四個低風險。上面第 7、9 條是照它改的，第 10～12 條是照它加的【擬】：

- **M1 讀檔沒有上限**：說明檔讀到第一個 `\n` 為止，1 TiB 的稀疏說明檔三個版本都不回來，300 MB 沒換行的往 stderr 寫 300 MB；sh 讀 `path` 時先吃完整行。→ 說明檔最多讀 4096 個位元組、切掉不算錯（第 9 條）；`path`、`format` 三個版本都最多讀 4097 個（第 10 條）。
- **M2 「不會卡在 FIFO 上」是先 `stat` 再 `open`**：中間被換成 FIFO 就卡（換檔的競賽裡三個版本都卡過）。→ 不阻塞地開、開了再 `fstat`（第 10 條）；sh 做不到，寫成 sh 的限制。
- **M3 說明照原樣印**：K 能往呼叫者的終端機送控制碼。→ 控制位元組與 C1 印成 `?`（第 9 條）。
- 低風險 L1～L4（sh 把讀檔錯誤當檔尾、sh 的錯誤訊息跟著語系、symlink 指到每個行程不一樣的檔、sh 的 `AOS_EXEC_BIN`）與規則沒寫到的順序、symlink、`..`：L3 與後兩者只寫進規則（第 11、12 條），其餘是 sh 版的事，見 [aos-run-1130〈第一輪審查〉](../aos-run-1130/README.md#第一輪審查11-30-晚)。
- 這裡原本寫「三個版本現在在所有宣告的情況下逐位元組一樣」，太滿，改成上一段的說法。

這個夾改的只有 `aos-run`（165→196 行：`open_regular` 先 `stat`、再 `os.open(O_NONBLOCK)`、再 `fstat`；`read_upto` 讀到上限；說明用 `bytes.translate` 把控制位元組換成 `?`、C1 先換），檢查在 aos-run-1130 的 `run.py`。狀態：改了、有測試、審過一輪（三個中風險改了、未再審）。

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| `aos-run` | 標準叫法的小程式（Python 標準庫，196 行；11-30 改照〈宣告檔怎麼讀〉之前 126 行、第一輪審查之前 165 行）：讀宣告、找入口、交給 aos-exec |
| `run.py` | 全部情形跑一遍、判 PASS／FAIL、量數字、查殘留 |
| `entries/daemon_entry.py` | 入口：經 daemon 的 `ctl` 起 CMD（最上層 `start -json`，或 `--in NAME` 用 `start -in`），等它結束、把輸出抄回來、退出碼傳回。根 kernel、轉向的目標、活 proc 當邊界都用它 |
| `entries/ask.py` | 入口：不自己起，把 CMD 送到 kernel 自己的 socket（`$AOS_CD/sock`），由那隻 proc 決定 |
| `entries/inside_exec.py` | proc 天空裡的入口，11-30 起由 `pack build --exec` 綁在 `/.aos/kernel/exec`（11-29 另外還在 `/.aos/pack/exec`、`/.aos/parent/exec`）：經 `/kreq/sock` 請小 init 起一支同級的 |
| `procs/live_kernel.py` | 在 daemon 底下跑的 proc，把自己的 cwd 做成 kernel（寫 `.aos/kernel/exec`）：`boundary`、`decider`、`trust` 三種 |
| `procs/kinit.py` | 這次的小 init（daemon 的 init，拿得到 `/aos/ctl`）：收 `/kreq/sock` 的請求，認出是哪隻 proc、用它的 `/.aos/pack` 那包起一支最上層的同級 proc；11-30 起只收最上層 proc 的請求、不再自己加 `/.aos/kernel/exec` 的 bind、不再看 `/.aos/parent`；另有一條線照 `run.py` 丟進 `/kreq` 的 `run-<N>.json` 自己跑一個命令（D4、D5：從 init 裡 `aos-run --kernel /aos`），結果寫 `/kout/run-<N>.out` |
| `kernels/inst-format`、`kernels/inst-undeclared`、`kernels/picker` | 第 6 種：入口不是可執行檔（宣告了格式的 JSON、沒宣告的 inst 單子）；沒有 `argv` 的 JSON 物件當「一個 kernel 好幾種起法」。說明 11-30 從 `.aos/description` 搬到 `.aos/decl/aos/description` |
| `layers/l1`、`layers/l2` | 各帶自己 `.aos/kernel/exec` 的兩個子層（疊 pack 那個後果用）；說明 11-30 搬到 `.aos/decl/aos/description` |
| `stamp.c` | 量時間用：一跑起來就印 `CLOCK_MONOTONIC`（`run.py` 用 `cc` 編到暫存夾） |
| `results/run-1130b-1.txt`、`run-1130b-2.txt` | 11-30 pack 改佈局（`b47572ba1`）之後、照新佈局改寫的兩次完整輸出，在 repo 裡直接跑；`results/run.json` 是第 2 次的 |
| `results/run-t3-1130-1.txt`、`run-t3-1130-2.txt` | 11-30 daemon 自己擺入口（T3）之後的兩次完整輸出（見最後一節：在暫存夾的複本裡跑、用 pack 改佈局之前的 pack-1129） |
| `results/run-1130-1.txt`～`run-1130-3.txt` | 11-30 改了 aos-exec 之後的三次完整輸出（見最後一節） |
| `results/run-1.txt`、`run-2.txt` | 兩次 `python3 run.py` 的完整輸出（11-29，改 aos-exec 之前）；`results/run.json` 是最後一次的結構化結果（main-alt 驗收時又跑了一次，一樣 30 過、2 敗，數字跟前兩次差在雜訊內；11-30 起被改了 aos-exec 之後的那次蓋掉） |

## 每種 K 跑出來怎樣

下面全部是 `run.py` 真的跑過的（家機，Linux 6.18.63，Landlock ABI 7）。「項」是 `run.py` 的項目代號。

| K 是什麼 | 入口是什麼 | 成不成 | 項 |
|---|---|---|---|
| 1. 跑著的 aos-daemon 的目錄本身（`/proc/<PID>/cwd`） | 11-29：放不進去（建 `.aos/kernel/exec` 是 `Permission denied`，aos-procfs 的唯讀節點）。**11-30 T3 起 daemon 自己擺**：`.aos/kernel/exec` 是 daemon 給的靜態 C 程式（照舊不能寫） | 11-29 不成（`has no entry at .aos/kernel/exec`）；**11-30 成**：`aos-run /bin/sh --kernel /proc/<PID>/cwd -c …` 起最上層的 proc（cgroup `…/aos-daemon-N.scope/p-exec-<pid>-<亂數>-N/self`），退出碼 7 傳回 | 1a（11-30 翻過來） |
| 1. 同上的 `procs/live1`（`/proc/<PID>/cwd/procs/live1`） | daemon 擺的同一支 | 成：`start -in live1`，看得到 live1 那包的 `hello`、cgroup `…/p-live1-N/p-exec-…/self`，退出碼 4；不用 `AOS_ROOT`。不在的 `procs/nosuch` 是 `aos-run` 的 `is not a directory`（退 2）；daemon 拒的（`/nonexistent/prog`）退 125、帶 daemon 的原因；stdin 是呼叫者的（`cat` 讀得到管線） | D1、D2、D3 |
| 1. init 從裡面：`--kernel /aos`、`--kernel /aos/procs/live1` | 同一支（init 天空裡的 `/aos/.aos/kernel/exec`） | 成：最上層的（退 3）、在 live1 裡的（看得到 `hello`） | D4、D5 |
| 1. 根 kernel：我放在旁邊的夾（`.aos/kernel/exec`＝`daemon_entry.py` 的複本、`.aos/daemon`→daemon 目錄的 symlink、`sky.json`） | 可執行檔 | 成：最上層的 proc（cgroup `…/aos-daemon-N.scope/p-kx-…/self`）、等它結束、退出碼 7 傳回；daemon 拒的回 125 帶原因 | 1b、1c、1d |
| 2. pack 夾（`pack build` 做的）；11-29 是我加的 `.aos/kernel/exec`（`recipe_entry.sh`），11-30 起是 `pack build` 自己寫的 `OUT/.aos/kernel/exec`，什麼都不加 | 可執行檔（`pack run`） | 成：沒有 `AOS_ROOT` 時起私用 daemon（那隻的 `/.aos` 是 `decl layers pack`，退出碼 9 照傳）；有的話 `--reuse` 進根 daemon | 2a、2b、N1 |
| 2. 同上，從外面一路到裡面：`AOS_ROOT=R aos-run CMD --kernel OUT`，CMD 裡再 `aos-run … --kernel /` | 外面 `OUT/.aos/kernel/exec`（`pack run --reuse`）、裡面 `/.aos/kernel/exec`（`--exec` 給的 `inside_exec.py`） | 成（11-30 起）：外面起的那隻（`p-pack-<pid>-N`）有 `/.aos/kernel/exec`，經小 init 起一支同一包的最上層 proc（`p-pack-<pid>.s3-N`），裡面的退出碼 8 傳回 | N2 |
| 2. pack 夾＋`.aos/kernel/exec` 是 JSON 字串 `"../../kernels/root/.aos/kernel/exec"` | 字串轉向到根 kernel 的入口 | 跑得起來，但用的是根 kernel 的天空：**「哪一包」沒帶過去** | 2d |
| 2. 同上，再加 `.aos/.env`：`AOS_KERNEL_RECIPE=${AOS_CD}/..` | 字串轉向＋`.env` | 成：根的入口照那一包起；但呼叫的人環境裡本來就有 `AOS_KERNEL_RECIPE` 時 `.env` 不蓋，用的是呼叫者那一包 | 2e、2f |
| 3. 活 proc 的目錄，用 `/proc/<PID>/cwd` 指 | JSON 陣列 `["…/daemon_entry.py", "--in", "live1"]`（proc 自己寫的） | 11-29 **不成**：`aos-exec: error: Internal cannot cd into : No such file or directory`。11-30 改了 aos-exec 之後成：`start -in live1`、cgroup `…/p-live1-N/p-kx-…/self`、退出 0 | 3a（11-29 FAIL，11-30 PASS） |
| 3. 同一個夾，用它在主機上的路徑指 | 同上 | 成：`start -in live1`，cgroup `…/p-live1-N/p-kx-…/self`、看得到 live1 那包的 `hello`、退出碼 4 傳回 | 3b |
| 3. 活 proc 天空裡的 cwd 路徑剛好在呼叫者這邊也存在 | aos-exec `/proc/<PID>/cwd/.aos/kernel/exec` | 11-29 **跑錯檔**：跑的是呼叫者這邊同路徑的 `.aos/kernel/exec`（印 `DECOY: the caller-side file at the same path ran`）。11-30 改了 aos-exec 之後跑的是那隻 proc 的入口，沒有 `DECOY`、退出 0 | 3c（11-29 FAIL，11-30 PASS） |
| 4. 活 proc 自己決定（主機路徑） | JSON 陣列 `["…/ask.py"]`，proc 在 `.aos/sock` 收 | 成：第 1 個請求照跑、輸出與退出碼傳回；第 2、4 個 `request N refused: this kernel refuses every second request`、第 3 個 `/usr/bin/rm is on this kernel's deny list`，退出 126。答應的那個在 proc 自己的 cgroup 裡跑（`…/p-live2-N/self`：它是那隻 proc 的一部分） | 4a、4b |
| 5. 從裡面：pack 裡的 proc 跑 `/.aos/kernel/exec CMD` | `inside_exec.py` → 小 init。11-29 是 `run.py` 在 daemon 設定裡手加 bind 到 `/.aos/kernel/exec`、另抄一份到 `OUT/aos/exec`（裡面 `/.aos/pack/exec`）；11-30 起是 `pack build --exec`，`run.py` 什麼都不加 | 成：`/.aos` 是 `decl kernel layers pack`、沒有 `/aos`（5a）；起了一支最上層、同一包的同級 proc（`…/p-par.s1-N/self`，看得到同一包的 `hello`，它也有 `/.aos/kernel/exec`），退出碼 6 傳回（5b）；`aos-run CMD --kernel /` 也一樣（退出 5，5d）。11-30 的 5c：`/.aos/decl/aos/description` 跟外面 `OUT/.aos/decl/aos/description` 一字不差、`/.aos/kernel/exec` 寫不進去（`Read-only file system`）、`/.aos/pack/exec` 不在（11-29 的 5c 是「`/.aos/pack/exec` 一樣能起」） | 5a～5d |
| 5. 套包的 child（`pack run --in par`）跑 `/.aos/parent/exec CMD` | 11-29：同一支，從 `/.aos/parent/exec` 叫 | 11-29 成：用 **parent 那一包**起了一支最上層的 proc（`p-kid.s4-N`，不在 par 底下）。**11-30 起不成**：`/.aos/parent` 只有 par 的 pack 資訊、沒有 `exec`，叫了是 `No such file or directory`、退 127，什麼都沒起 | 5e（11-30 改寫） |
| 5. 套包的 child 跑 `/.aos/kernel/exec CMD` | 11-29：從 par 的掛載樹抄來的 `inside_exec.py`；11-30 起：pack 工具的 `no-exec` 蓋在上面 | 11-29 被小 init 拒（child 的 `/.aos/pack` 是複本、旁邊沒有 `pack.json`）；11-30 起小 init 根本沒被問：`/.aos/kernel/exec: not offered here: this proc was started inside another proc's pack (a narrower child); …`，退 126 | 5f（11-30 改寫） |
| 5. 套包的 child 自己跑入口程式（`python3 …/entries/inside_exec.py CMD`，par 綁了實驗夾，child 看得到） | 繞過 `/.aos/kernel/exec` 的蓋子，直接連 `/kreq/sock` | 11-30 起小 init 拒：`kid was started inside par's pack; requests are taken only from top-level procs, …`，退 126；小 init 的記錄裡 kid 只有這一筆、沒起東西 | 5g（11-30 新加） |
| 6. 入口是 JSON 物件，宣告了格式 `aos-inst/1` | `aos-run` 不交給 aos-exec | 照規矩停下：印格式名與 kernel 的說明，退出 2，沒跑任何東西 | 6a |
| 6. 入口是 inst 單子（有 `argv` 的物件），沒宣告格式 | 交給 aos-exec | aos-exec 拒（`EntryBad … inst sheets are not supported in proto9`），但**不印 kernel 的說明** | 6b |
| 沒有 `argv` 的 JSON 物件 `{"_entry": […], "detached": […]}` | aos-exec 當資料夾往下挑 | 成：預設 `_entry`；呼叫者環境有 `AOS_ENTRY=detached` 就挑 `detached` | 6c |

## 跟現成 aos-exec 對得上的

都是量過的（`run.py`）：

- **可執行檔入口**直接 exec，`aos-run` → aos-exec → 入口是同一個 pid（1c：`aos-run pid 4007102, entry pid 4007102`），中間不留行程；入口的退出碼就是整個呼叫的退出碼（1b 的 7、3b 的 4、5b 的 6）。
- **JSON 陣列入口**：固定的參數寫在陣列裡、呼叫者給的接在後面（live1 的 `["daemon_entry.py", "--in", "live1"]` ＋ `CMD ARGS`）。活 proc 只要寫一行 JSON 就是一個 kernel。
- **JSON 字串轉向**：真的轉到另一個 kernel 的入口（2d）。
- **沒有 `argv` 的 JSON 物件**＝一個 kernel 好幾種起法（6c）。
- **inst 單子**照拒（6b）。
- aos-exec 自己很快：入口就是 `[stamp]` 時，從叫 aos-exec 到 exec 中位數 0.64／0.67 ms（直接起 `stamp` 是 0.17／0.13 ms）。

## 跟現成 aos-exec 對不上的

1. **經 `/proc/<PID>/cwd` 的路徑**（3a、3c，量的）。aos-exec 的 `locate` 用 `realpath`（`src/find/find.cpp` 的 `real()`），規則寫在 proto8 docs 01「一跳」第 2、4 步與 03 的 `AOS_CF`＝「解開捷徑的絕對路徑」。`/proc/<PID>/cwd` 是核心的 magic link，`readlink` 給的是那隻 proc 自己天空裡的路徑（這次是 `/home/k`）。呼叫者這邊沒有這條路徑時 `realpath` 失敗、`real()` 回空字串、接著 `enter("")` 報 `Internal cannot cd into : No such file or directory`（退出 1）；有的時候就跑到呼叫者這邊的那個檔（3c）。後一種不只是用不了：**指向一隻 proc，跑到的卻是另一個檔**。11-30 改了 aos-exec 之後（入口照給的路徑開、cd、exec，不 realpath；`AOS_CF`／`AOS_CD` 是給的路徑），這兩項都過，這一條對不上的已經不在；規則與變差的地方見 [aos-exec README](../../cpp/aos-exec/README.md#入口照給的路徑開11-30)。
2. **入口在 `K/.aos` 裡跑**（手測，不在 `run.py`）：aos-exec 一律 cd 進入口所在的夾。入口 `["/bin/sh","-c","echo cwd=$(pwd) AOS_WS=$AOS_WS arg=$1","sh"]`、在 `caller/` 裡叫 `aos-run ./data.txt --kernel ../k`，印 `cwd=…/k/.aos AOS_WS=…/caller arg=./data.txt`。所以 CMD、參數裡的相對路徑到了入口那邊是從 `K/.aos` 算；呼叫者的位置只剩 `AOS_WS`（aos-exec 給的絕對路徑）。
3. **CMD 怎麼讀，每個入口各自決定**（2c，量的）：同樣是不帶 `/` 的 CMD，pack 的入口（`pack run`）交給 daemon 被拒 `ConfigBad argv[0] must be an absolute path inside the ns`，根 kernel 的入口自己在 `/usr/local/bin:/usr/bin:/bin` 找到 `sh`。aos-exec 不管 CMD 是什麼（它只是入口的第一個參數），這是「只規定最基礎的」的直接後果。
4. **轉向之後「從哪個 kernel 來」沒了**（2d、2e、2f，量的）。字串轉向是「全新的一跳」（proto8 docs 02「種類」字串那條），`AOS_CF`／`AOS_CD` 換成目標的，目標的入口不知道是哪一包叫來的。能帶過去的只有環境變數：轉向前那一跳讀的 `.env` 會留到下一跳（2e 成）；但 `.env` 預設不蓋呼叫者已有的變數（docs 01「優先順序」），呼叫者環境裡剛好有同名變數時**默默用了呼叫者那一包**（2f：要 rec3 卻跑出 rec1 的 `greeting from hello`）。`aos-run` 另外 export 的 `AOS_RUN_KERNEL` 在轉向後照樣是原本的 K（2d 的輸出裡 `AOS_RUN_KERNEL …/packs/rec2`），這是 `aos-run` 的事，不是 aos-exec 的。
5. **不是可執行檔時**（6a、6b，量的）：aos-exec 只知道「這不是它收的種類」，報 `EntryBad`、退出 1，不知道 kernel 的說明在哪。沒有 `argv` 的 JSON 物件在 aos-exec 眼裡不是「其他 JSON」，是「往下挑的資料夾」：6a 的格式單子直接給 aos-exec 時錯的是 `is a JSON object without argv and has no _entry`。【推】要是那份單子剛好有一個叫 `_entry` 的鍵，aos-exec 會挑它來跑。所以「不認得就停」要靠宣告（`.aos/decl/aos/exec/format`），由 `aos-run` 先看，不能交給 aos-exec。
6. **呼叫者的 `AOS_ENTRY` 會改變挑哪一種起法**（6c，量的）：aos-exec 照當下的 `$AOS_ENTRY` 挑，這個變數從呼叫者的環境一路傳下來；呼叫者為了別的事設了它，`aos-run` 起東西的方式就跟著變。
7. **aos-exec 只認入口檔，不認 K**：`.aos/decl/aos/exec/path`、`format`、kernel 的說明、K 本身的路徑，aos-exec 都不讀，全在 `aos-run` 裡。
8. **退出碼撞在一起**【推，照 aos-exec README】：aos-exec 自己出錯退 1，入口跑起來的命令退 1 也是 1。3a 的「入口根本沒跑」與「命令自己失敗」從退出碼分不出來，只能看 stderr 的 `aos-exec: error:` 那行。

## 三個後果（實際輸出，節錄自 `results/run-2.txt`）

### 入口在呼叫者的天空裡跑

同一支入口，在一邊能跑、另一邊不能，兩個方向都有：

```
# 根 kernel 的入口：外面跑得起來（1b），pack 裡的 par 叫同一個檔（K1a）：
inside par: rc 125: daemon_entry: error: no daemon: neither $AOS_CD/daemon nor $AOS_ROOT (unset) has a ctl
# 反過來：pack 自己的入口（/.aos/pack/exec，外面是 OUT/aos/exec）裡面跑得起來（5c），外面叫（K1b）：
aos-exec OUT/aos/exec: rc 125: inside_exec: error: no answer from the init at /kreq/sock: [Errno 2] No such file or directory
aos-run --kernel OUT: rc 2: aos-run: error: kernel …/packs/p5 has no entry at .aos/kernel/exec (the default is .aos/kernel/exec; another place can be declared in .aos/decl/aos/exec/path)
```

根 kernel 的 `.aos/daemon` 指 `/proc/<外面的 PID>/cwd`，pack 裡沒有那個 PID 也沒有 daemon 的目錄；pack 的入口用 `/kreq/sock`，那只在 pack 的天空裡。

11-30 pack 改佈局之後（`results/run-1130b-2.txt`，K1b 改寫）：天空裡的入口照樣只在裡面能用，但外面的 K＝OUT 有了自己的 `.aos/kernel/exec`，是另一個檔（`pack run`），所以 `aos-run --kernel OUT` 能跑；私用 daemon 沒人接，裡面那隻的 `/.aos` 沒有 `exec`：

```
aos-exec <the --exec file>: rc 125: inside_exec: error: no answer from the init at /kreq/sock: [Errno 2] No such file or directory
aos-run --kernel OUT: rc 0: hello from the hello layer: greeting from hello
decl
layers
pack
pack: note: /.aos/kernel/exec left out: this private daemon has no init to answer it (pack run --reuse keeps it)
```

### 疊 pack：各層的 `.aos/kernel/exec` 還找不找得到

`pack build --base / layers/l1 layers/l2`（兩層各有 `.aos/kernel/exec`）之後在 proc 裡（K2；11-29 的輸出，11-30 的只差 `ls -A /.aos` 多一行 `decl`）：

```
$ ls -A /.aos; ls /.aos/layers
layers
pack
l1
l2
$ /.aos/layers/l1/kernel/exec a; /.aos/layers/l2/kernel/exec b
entry of layer l1 ran: a
entry of layer l2 ran: b
$ ls /.aos/kernel/exec                     → ls: cannot access '/.aos/kernel/exec': No such file or directory
$ aos-run x --kernel /.aos/layers/l1 → aos-run: error: kernel /.aos/layers/l1 has no entry at .aos/kernel/exec …
$ aos-run x --kernel /               → aos-run: error: kernel / has no entry at .aos/kernel/exec …
```

- 每一層的入口都還在，位置是 `/.aos/layers/<名>/kernel/exec`（每層的 `.aos` 整個綁在那裡，所以是 `<名>/exec`，不是 `<名>/.aos/kernel/exec`）；pack 自己的是 `/.aos/pack/exec`（要自己放進 `OUT/aos/`）；`run --in` 的 child 看得到 parent 那包的 `/.aos/parent/exec`（5e 用了）。這兩個是 11-29 的；11-30 起這個實驗不再放 `/.aos/pack/exec`（pack 自己的入口就是 `/.aos/kernel/exec`），`/.aos/parent` 裡也沒有 `exec`。
- **`/.aos/kernel/exec` 一個都沒有**：11-29 是：pack 工具不准在 `/.aos` 底下放東西（`pack build --at /.aos/kernel/exec=…` → `pack: error: … DST /.aos/kernel/exec may not be / or under /proc, /dev, /.aos`，手測），5 那組的 `/.aos/kernel/exec` 是 `run.py` 在 daemon 設定裡另加一條 bind 做的。11-30 起照舊沒有，但現在是工具定的規矩：子層的 `.aos/kernel/exec` 永遠不升成 `/.aos/kernel/exec`，`pack build` 印 `note: layer l1 has .aos/kernel/exec: it stays at /.aos/layers/l1/kernel/exec (a layer's entry is not /.aos/kernel/exec; give --exec FILE to put one there)`（K2 查了這行）；要 `/.aos/kernel/exec` 就 `pack build --exec FILE`（5 那組現在這樣做）。`--at /.aos/…` 照舊拒。
- 外面：11-29 是 pack 夾沒有 `.aos/`，`aos-run x --kernel <pack 夾>` 找不到入口（K2b）。11-30 起 pack 夾有 `.aos/kernel/exec`，是這包自己的（`pack run`），不是哪一層的：`aos-run /bin/sh --kernel <pack 夾> -c 'cat /etc/kx-l1 /etc/kx-l2'` 兩層的檔都讀得到、`entry of layer …` 沒印（K2b 改寫）。

### 信任：沙箱裡的 proc 寫的入口，用呼叫者的身分在沙箱外跑

live3 是 daemon 底下的普通 proc（自己的 Landlock domain、uid 0＝外面的使用者、天空裡沒有 `~/.aos/scratch`），它在自己可寫的 cwd 寫了一支 sh 的 `.aos/kernel/exec`。外面的人 `aos-run /usr/bin/true --kernel <那個夾>`（K3）：

```
entry runs as: 1000 lorkhan
outside path visible: yes
inside the proc that wrote this entry it was: no
```

也就是 proc 寫的程式在沙箱外、用呼叫者的身分跑，看得到 proc 自己看不到的路徑。照使用者的立場這是使用者自己的風險，`aos-run` 只印一行提醒【擬】：

```
aos-run: note: running /proc/4007293/cwd's entry as you (uid 1000); whoever can write that directory decides what runs
```

但只在 K 寫成 `/proc/…` 時印；同一個夾用主機路徑指（11-29 時唯一跑得起來的寫法；11-30 改了 aos-exec 之後 `/proc/…` 也跑得起來）就不印（K3b）。要對主機路徑也提醒，得知道「這個夾是哪隻 proc 寫得到的」，`aos-run` 不知道【推】。

## 從裡面起同級的（第 5 種）怎麼做、缺什麼

- 普通 proc 的天空裡沒有 daemon 的目錄（5a：`ls: cannot access '/aos'`），自己寫不了 `ctl`；這是 daemon 定的（只有 init 與外面寫得到）。
- 這次的做法【擬】：`kinit.py` 當 daemon 的 init，在 `/kreq/sock` 收請求；pack 把同一個主機夾唯讀綁在 `/kreq`。認人照 scenario 的做法：`SO_PEERCRED` 的 pid → `/proc/<pid>/cgroup` → 最後一段 `p-<名>-N`。**用哪一包**：init 在 daemon 記的 `procs/<名>/ns.json`（proc 改不了）裡找那隻 proc 的 `/.aos/pack` 綁的是哪個主機夾（11-30 起是 `OUT/.aos/pack`），`OUT/pack.json` 就是那一包。起的是最上層的 `start -json`、名字 `<問的人>.s<N>`，設定就是那份 `pack.json`（11-30 起它自己帶 `/.aos/kernel/exec` 的 bind，init 不再加），等它結束、輸出與退出碼回給問的人。
- 11-29 是：入口把自己被叫的路徑送過去（`/.aos/kernel/exec`、`/.aos/pack/exec`、`/.aos/parent/exec`），路徑在 `/.aos/parent/` 底下時 init 改用那隻 proc 的 `/.aos/parent` 那包。socket 分不出 proc 是經哪個路徑的入口叫的，入口送來的路徑是它自己說的。11-30 起 `/.aos/pack/exec`、`/.aos/parent/exec` 都沒有了，init 只看 `/.aos/pack`，送來的路徑只記在記錄裡。
- **只收最上層 proc 的請求**（11-30 起，跟 scenario 的 sinit 同一條）：cgroup 路徑上不只一隻 proc（問的人是 `run --in` 起在別隻 proc 包裡的）就拒，不管它說自己從哪個入口來。pack 工具的 `no-exec` 擋的是「照標準路徑叫」；child 自己跑入口程式的複本（5g）時，靠的是收的這一方拒。
- **5e 的觀察（11-29 量的）**：child 自己的包比較窄（`--pids 16`、cgroup 在 par 底下），經 `/.aos/parent/exec` 卻起出一支用 par 那一包、**不在 par 底下**的最上層 proc（`…/aos-daemon-N.scope/p-kid.s4-19/self`）。這是我那時定的規則「照入口所在的那包起」的結果。11-30 pack 改佈局之後，這條路兩邊都關了（pack 工具不提供 `/.aos/parent/exec`、`/.aos/kernel/exec` 蓋成 `no-exec`；小 init 不收 child 的請求），5e、5f、5g 現在量的是「叫不起來、說了原因」。
- 沒做的：在某隻 proc 的包裡起（`start -in`）的請求——child 那包（`--inside` 做的）init 一律拒。

## 數字

家機 Ryzen 7 9800X3D、Linux 6.18.63、Python 3.14；每種 20 次的中位數，兩次 `run.py` 各一欄。「到 exec」＝從叫的那一刻（`run.py` 拿 `CLOCK_MONOTONIC`）到命令 `stamp` 在 proc 裡讀到的 `CLOCK_MONOTONIC`；「整個」＝到呼叫回來。

| 怎麼叫 | 到 exec（ms） | 整個（ms） |
|---|---|---|
| `stamp` 直接起（對照） | 0.17／0.13 | 0.21／0.16 |
| `aos-exec SK/.aos/kernel/exec x`（入口＝`["stamp"]`，沒有 daemon） | 0.64／0.67 | 0.70／0.73 |
| `aos-run x --kernel SK`（同上，多 `aos-run`） | 11.30／11.14 | 11.36／11.19 |
| **直接寫 daemon 的 `ctl`**（`run.py` 自己 `start -json`，沒有 Python 啟動） | **1.64／1.66** | — |
| `aos-exec ROOT/.aos/kernel/exec stamp`（入口是 Python） | 14.19／14.40 | 16.61／16.86 |
| **`aos-run stamp --kernel ROOT`** | **25.26／24.88** | 27.75／27.49 |
| `aos-run stamp --kernel LIVE1`（`start -in`） | 24.56／24.31 | 26.91／26.70 |
| **11-30 T3：`aos-exec R/.aos/kernel/exec stamp`**（daemon 自己擺的入口，靜態 C） | **2.34／2.39** | 2.60／2.64 |
| **11-30 T3：`aos-run stamp --kernel R`** | **13.56／13.45** | 13.82／13.75 |
| 11-30 T3：`aos-run stamp --kernel R/procs/live1`（`start -in`） | 13.12／12.94 | 13.38／13.22 |
| 　其中：叫 `aos-run` → 入口寫 `ctl` 的那一刻 | 23.17／22.92 | — |
| **`pack run REC1 -- stamp`**（私用 daemon） | **75.42／75.74**（11-29：74.72／71.64） | 194.20／182.42（11-29：196.61／190.07） |
| `aos-run stamp --kernel REC1`（入口＝`pack run`；11-30 起是 `pack build` 寫的 `OUT/.aos/kernel/exec`，11-29 是我放的 `recipe_entry.sh`） | 91.08／93.72（11-29：87.25／87.09） | 207.77／210.09（11-29：207.00／201.83） |
| `pack run REC1 --reuse -- stamp`（根 daemon） | 67.06／72.43（11-29：66.39／65.96） | 72.93／79.30（11-29：73.09／71.59） |
| `aos-run stamp --kernel REC1`、有 `AOS_ROOT`（入口＝`pack run --reuse`，同上） | 82.78／79.03（11-29：75.77／77.81） | 89.13／85.61（11-29：82.69／84.99） |

怎麼讀（減法是我算的，各列是量的）：aos-exec 本身約 0.5 ms；`aos-run` 是 Python，啟動加讀宣告約 10.5 ms（11.2 − 0.65）；Python 的入口再約 12.5 ms（14.3 − 1.65）；daemon 從 `ctl` 到 exec 約 1.6 ms。所以「`aos-run` 對根 kernel」比直接寫 `ctl` 多約 23 ms，幾乎全是兩次 Python 啟動。11-30 T3 的三列（同一次 `run.py` 也重量了上面幾列，跟表上的差在 1 ms 內，沒改表）：daemon 自己的入口是 C，`aos-exec R/.aos/kernel/exec` 比直接寫 `ctl`（那次 1.68／1.66）多約 0.7 ms（入口交 fd、開 `events`、等 `exit`、`forget -k`）；`aos-run --kernel R` 再多約 11 ms，就是 `aos-run` 自己的 Python。pack 那條路本來就慢（`pack` 工具是 Python、私用 daemon 要起 scope），`aos-run` 加上去多 10～16 ms。11-30 pack 改佈局之後（`results/run-1130b-1.txt`、`-2.txt`）pack 那四列重量了、改在表上：入口從我的 `recipe_entry.sh` 換成 `pack build` 寫的 `OUT/.aos/kernel/exec`（兩支都是一行 `exec pack run …` 的 sh），`aos-run` 加上去多 7～18 ms，跟 11-29 的差都在這幾列本來的起伏裡（同一列兩次差到 5 ms）；其他列兩次都跟表上差在 1 ms 內，沒改。【推】`aos-run` 與入口改成 C 或 sh，可以降到接近 aos-exec 的 0.5 ms 加 daemon 的 1.6 ms。

## 【擬】（我自己定的，都可改）

- `aos-run` 的寫法：`aos-run [--kernel K] CMD [ARGS…]` 與使用者的 `aos-run CMD --kernel K [ARGS…]` 都收（`--kernel` 緊接在 CMD 後面時算 `aos-run` 的，其餘都是 CMD 的參數）；`K` 沒給用 `$AOS_KERNEL`，不預設 `./`。
- 宣告：`K/.aos/decl/aos/exec/path`（第一行，相對於 K，絕對路徑拒）；`…/exec/format`（沒有或 `aos-exec`＝交給 aos-exec，其他就停）；說明先讀 `…/exec/description`，沒有再讀 `K/.aos/description`。這次用到的格式名 `aos-inst/1` 是我取的。**11-30 改了**：「第一行」怎麼讀定到位元組（〈宣告檔怎麼讀〉）；`format` 空的＝`aos-exec`；說明只讀 `K/.aos/decl/aos/description`（daemon、pack、aos-boot 的 `root/` 放的地方），`…/exec/description` 與 `K/.aos/description` 不再讀。
- `aos-run` 自己出錯退 2；export `AOS_RUN_KERNEL`；`/proc/` 開頭的 K 印一行提醒、`AOS_RUN_QUIET=1` 不印；aos-exec 找法：`$AOS_EXEC_BIN` → proto9 的 build → PATH。
- 根 kernel＝daemon 旁邊我放的夾（11-29 時 daemon 的目錄放不進東西；11-30 T3 之後 daemon 自己有入口，這個夾留著給 1b～1d 比）。11-30 起 daemon 設定多寫 `exec_template`（就是這個 `sky.json` 的天空，cwd `/`），daemon 自己的入口起最上層的 proc 用它。這個夾裡有：`.aos/kernel/exec`、`.aos/daemon`（symlink）、`sky.json`（最上層 proc 的天空，`/usr`、`/etc`、`/dev`、`/proc`、`/tmp` 加 `stamp` 的夾）。
- `daemon_entry.py`：前景、等它結束、結束後才把輸出抄回來（不是邊跑邊印）；daemon 拒＝退 125、被訊號殺＝128＋N；CMD 不帶 `/` 時在呼叫者這邊的 `/usr/local/bin:/usr/bin:/bin` 找；名字 `kx-<pid>-<亂數>`、cwd `/`；輸出放 `$TMPDIR`（`--in` 時放 parent 的 `/tmp`、從外面經 `/proc/<PID>/root` 讀）；結束後 `forget -k`；`ctl` 回 `EBUSY` 時每 5 ms 再試、最多 200 次（小 init 也是）；先開 `events` 再 `start`，等 `exit <名>` 那行。
- pack 的可執行入口就是 `pack run`；有 `AOS_ROOT` 時 `--reuse`（11-29 是我的 `recipe_entry.sh`；11-30 起 `pack build` 自己寫一樣的 `OUT/.aos/kernel/exec`，`recipe_entry.sh` 刪了）。rec2、rec3 故意把工具寫的 `OUT/.aos/kernel/exec` 換成 JSON 字串轉向（2d～2f 要的），下次 `pack build` 會再寫回去。轉向帶「哪一包」用的變數名 `AOS_KERNEL_RECIPE`。
- `AOS_ROOT`＝根 kernel 的資料夾，從自己站的地方看過去：外面是 `/proc/<PID>/cwd`，daemon 的 init 是 `/aos`。11-30 起 aos-daemon 給 init 的變數也叫 `AOS_ROOT`（之前叫 `AOS_DAEMON`），pack 工具 `--reuse` 讀的也改成 `AOS_ROOT`，所以 `recipe_entry.sh` 不用再把 `AOS_ROOT` 轉成 `AOS_DAEMON`。這個實驗的腳本沒有靠「裡面沒有 `AOS_ROOT`」：只有小 init 拿到它，小 init 不起子行程、也不叫入口；一般 proc 照舊沒有（K1a 那行的 `(unset)` 不變）。
- 活 proc 把入口寫在自己可寫的 cwd（主機夾綁在 `/home/k`）；當邊界的入口要呼叫者給 `AOS_ROOT`（proc 不知道 daemon 在外面的路徑）。
- 自己決定的 proc：單數號照跑、雙數號拒、`/usr/bin/rm`、`dd`、`curl` 拒；拒＝退 126；答應的由它自己跑（在它的 cgroup 裡，算它的一部分）。
- 小 init：見上面〈從裡面起同級的〉；輸出經它可寫的 `/kout` 轉回；child 那包一律拒；11-30 起只收最上層 proc 的請求。
- `/.aos/kernel/exec` 在天空裡：11-29 是 `run.py`／小 init 在設定後面加一條 bind（pack 工具那時不准）；11-30 起是 `pack build --exec entries/inside_exec.py`，`run.py` 與小 init 都不加。
- 量時間：沒有 time namespace，所以裡外的 `CLOCK_MONOTONIC` 是同一個鐘。

## 要改現有程式才做得到的

11-30 的狀態：七條裡做了三條——第 1 條（aos-exec 照給的路徑開，`eed3eecd5`）、第 2 條（daemon 自己擺入口，`1af3f4f83`）、第 3 條（pack 裡外同一種佈局與 `--exec`，`b47572ba1`）；三個都是【擬】、改了、有測試（aos-exec 的審了三輪，另兩個未審）。還沒做的是第 4～7 條；第 5 條在 11-30 收窄之後對這個實驗用不到了（見那條）。

1. **aos-exec：經 `/proc/<PID>/cwd` 叫入口**（3a、3c）。**11-30 改了，`eed3eecd5`**（照給的路徑開，不 realpath；aos-exec 的測試 `tests/test_given_path.py`；這裡的 3a、3c 過了），下面是 11-29 寫的原文：要 aos-exec 對入口路徑不做 `realpath`（照給的路徑開、`AOS_CF`／`AOS_CD` 用給的路徑），或改成開 fd 後經 fd 走。不改的話只能用那個夾在主機上的路徑；daemon 的 `procs/<名>/ns.json` 有 `real`（主機路徑），`aos-run` 可以照它換，但要先知道是哪個 daemon、哪隻 proc（這次沒做）。
2. **aos-daemon：讓 `--kernel $AOS_ROOT` 直接能用**。**11-30 做了，`1af3f4f83`（T3，【擬】使用者 11-30「都先按推薦」「做」；改了、有測試、未審）**：daemon 自己擺 `.aos/kernel/exec` 與 `procs/<名>/.aos/kernel/exec`（見 [aos-daemon README「入口」](../../cpp/aos-daemon/README.md)），1a 翻過來、D1～D5 過。下面是 11-29 寫的原文：daemon 的目錄是 aos-procfs 的唯讀節點，放不進 `.aos/kernel/exec`（1a）。要 daemon 自己在目錄裡擺一個入口（或 `.aos/decl/aos/exec/path` 指到一個入口），`procs/<名>/` 也一樣（現在只有 `.aos/decl/aos/proc`），才能「指 daemon 就起最上層、指 `procs/<名>` 就 `start -in`」。
3. **pack 工具：`/.aos/kernel/exec`**。**11-30 做了，`b47572ba1`（T4，【擬】使用者 11-30「都先按推薦」「做」；改了、有測試、未審）**：外面 `OUT/.aos/kernel/exec`（`pack run`）、裡面 `pack build --exec FILE` 綁唯讀的 `/.aos/kernel/exec`（私用 daemon 拿掉）、子層的入口不升、child 蓋成 `no-exec`；這裡 5a～5g、K1b、K2、K2b、N1、N2 照新的樣子過（`run.py` 不再自己加 bind、不再寫 `OUT/aos/exec`、`OUT/.aos/kernel/exec`）。下面是 11-29 寫的原文：`DST_FORBID` 不准在 `/.aos` 底下放東西；要讓 proc 天空裡有 `/.aos/kernel/exec`（使用者說的位置），要 pack 工具自己放（例如收子層或 `OUT` 的入口、綁到 `/.aos/kernel/exec`），外面的 pack 夾也要有 `.aos/kernel/exec`（現在只有 `OUT/aos/`）。
4. **aos-daemon：普通 proc 起同級的**。**還沒做**：11-30 的 pack 只負責把入口放進天空，接的人還是 init（這裡的 `kinit.py`、scenario 的 sinit）；daemon 自己的入口（第 2 條）普通 proc 也碰不到（`1af3f4f83` 的測試：`/proc/1/cwd/.aos/kernel/exec` 是 `EACCES`）。下面是 11-29 寫的原文：現在只有 init 與外面寫得到 `ctl`，所以要有一支 init 代下（這次的 `kinit.py`、scenario 的小 init）；不想每次都放 init，要 daemon 給普通 proc 一個「只能用自己這包起同級」的指令（使用者說這是選配）。
5. **pack 工具：`run --in` 的 child 的 `/.aos/pack`** 是抄出來的複本、旁邊沒有 `pack.json`，init 認不出 child 那一包（11-29 的 5f）。要 pack 一起抄 `pack.json`，或 daemon 記下來。**還沒做**；11-30 起複本在 `PARENTOUT/.aos/pack/.children/<名>-XXXX/{pack,decl}`，照樣沒有 `pack.json`。但 11-30 收窄之後 child 本來就不該經入口起東西（工具蓋 `no-exec`、小 init 只收最上層的），這個實驗用不到了；要讓 child 在自己那包裡起同級的（`start -in`）才需要它。
6. **aos-exec：轉向帶原本的 kernel**。**還沒做。**字串轉向是全新的一跳，原本的入口位置不往下傳；要的話 aos-exec 得多 export 一個「第一跳的 `AOS_CF`」之類的變數。不改就只能靠 `.env`（有不蓋的問題，2f）或 `aos-run` 的 `AOS_RUN_KERNEL`。
7. **aos-exec：退出碼**。**還沒做。**自己出錯退 1，跟命令的 1 分不開；要分就得改 aos-exec 的退出碼規則。

## 哪些是量的、哪些是推的

- **量的**：上面的大表、〈對得上的〉、〈對不上的〉第 1、3～6 條、三個後果的輸出、〈數字〉每一列、5e 的觀察——都出自 `run.py` 的兩次完整執行（11-29 的 `results/run-1.txt`、`run-2.txt`；標了 11-30 的出自 `run-1130-*`、`run-t3-1130-*`、`run-1130b-*`）。〈對不上的〉第 2 條與 `pack build --at /.aos/kernel/exec` 的錯誤字是手測（命令與輸出照貼在那裡），不在 `run.py`。
- **推的**（標了【推】）：格式單子有 `_entry` 鍵會被 aos-exec 拿去跑；退出碼撞在一起（照 aos-exec README 的規則，3a 的 1 是量到的）；`aos-run` 對主機路徑的提醒做不到；`aos-run`／入口改寫成 C 或 sh 能省多少；小 init 那條「只指得到自己看得到的包」。
- 只在家機跑過；公司 WSL（6.6，Landlock ABI 3）沒試。

## 跑了幾次、殘留檢查

- **11-30 晚上第一輪審查之後**（〈宣告檔怎麼讀〉第 7、9 條改、第 10～12 條加，【擬】；改了、有測試、審過兩輪（第一輪三個中風險改了；第二輪沒有高、也沒有中風險，四個低風險寫進第 9、10 條與 aos-run-1130 的 README，sh 版的兩個還開著））：只改 `aos-run`（165→196 行）與這份 README，40 項檢查沒改。在 repo 裡直接跑 **40 passed, 0 failed**（`results/run-review-1130-1.txt`；`results/run.json` 被它重寫了，檢查沒變，用 `git checkout` 放回）。讀法的新檢查在 aos-run-1130 的 `run.py`（92 種並排情況加 FIFO 換檔的競賽），兩次 279 passed、0 failed，其中這 40 項三個版本各跑一次都 40/40。

- **11-30 晚上宣告檔的讀法定到位元組之後**（〈宣告檔怎麼讀〉，【擬】；改了、有測試、未審）：`aos-run` 改照規則讀（126→165 行）；三個測試 kernel（`inst-format`、`inst-undeclared`、`picker`）的說明從 `.aos/description` 搬到 `.aos/decl/aos/description`，`run.py` 給根 kernel 寫說明、`procs/live_kernel.py` 給活 proc 寫說明的位置也改到那裡（舊位置 `aos-run` 不再讀）。40 項檢查一項都沒改：讀法的檢查在 [aos-run-1130](../aos-run-1130/README.md#宣告檔的規則11-30-之後) 的 `run.py`（三個版本並排、73 種情況）。在 repo 裡直接跑 **40 passed, 0 failed**（`results/run-rule-1130-1.txt`；`results/run.json` 沒換，因為檢查沒變）。開發中有兩次 39 過、1 敗，敗的都是 `residue`：同時間別的 agent 的 daemon（`/tmp/pipack1130-…/daemon.json`）與別人起的一次 kernel-exec-1129 `run.py` 被算進來，跟這次的改動無關；另有一次 daemon 的執行檔正在被別的 agent 重編、`run.py` 一開始就停，等它編好再跑。aos-run-1130 的 `run.py` 用 Python、C、sh 各跑一次這 40 項，兩次都 40/40。

- **11-30 pack 改佈局（`b47572ba1`）之後**：兩個改動都在 repo 裡時，照舊的 `run.py` 是 30 過、7 敗（5a～5e、K1b、K2b，都是照舊佈局寫的）。這次只改這個夾：
  - `run.py`：p5 用 `pack build --exec entries/inside_exec.py` 組，par 的設定就是那份 `pack.json`（拿掉自己加的 `/.aos/kernel/exec` bind、拿掉抄進 `OUT/aos/exec` 的那份）；rec1 用工具寫的 `OUT/.aos/kernel/exec`（拿掉 `recipe_entry.sh`，檔也刪了）；`pack build` 不加 `-q`，K2 要看它印的 note。
  - 七項照現在的樣子改寫：5a（`/.aos` 是 `decl kernel layers pack`）、5b（`/.aos/kernel/exec` 是 `--exec` 給的、`run.py` 不加 bind、起出來的同級也有 `/.aos/kernel/exec`）、5c（從「`/.aos/pack/exec` 一樣能起」改成「裡外 `.aos/decl/aos/description` 一樣、`/.aos/kernel/exec` 唯讀、`/.aos/pack/exec` 不在」）、5d 沒改、5e（從「child 經 `/.aos/parent/exec` 起出用 parent 那包的 proc」改成「`/.aos/parent` 沒有 `exec`、叫了 127、什麼都沒起」）、K1b（從「外面 K=OUT 沒有 `.aos/kernel/exec`」改成「外面有自己的、是另一個檔，`aos-run --kernel OUT` 能跑；天空裡的入口在外面照樣不能用」）、K2 加「工具印了子層入口不升的 note」、K2b（從「l1＋l2 的 pack 夾沒有 `.aos/kernel/exec`」改成「有、是這包自己的、不是哪一層的」）。舊的 5f 在改之前那次沒有報敗，但它是碰巧過的：它找的拒絕訊息那次出自 5e 那行（child 的 `/.aos/kernel/exec` 已經是 `no-exec`），所以改成看 `no-exec` 的訊息與退出碼。
  - 新加三項：5g（child 自己跑入口程式，小 init 拒）、N1（`aos-run CMD --kernel OUT` 什麼都不加）、N2（`AOS_ROOT=R` 從外面經 `OUT/.aos/kernel/exec` 起、在裡面 `aos-run --kernel /` 起同級）。
  - `kinit.py`：`/.aos/pack` 的主機路徑現在是 `OUT/.aos/pack`，往上兩層找 `pack.json`；不再加 `/.aos/kernel/exec` 的 bind（`KINIT_EXEC_SRC` 拿掉）；不再看 `/.aos/parent`；只收最上層 proc 的請求。`layers/l1`、`l2` 的說明搬到 `.aos/decl/aos/description`。
  - 沒有哪一項是因為做不到而拿掉的。11-29 做得到、11-30 起做不到的只有 5e 那條（窄的 child 經入口起出用寬的那包的 proc），是 pack 工具與小 init 有意關掉的，5e、5f、5g 量的就是它被擋。
  - 在 repo 裡直接跑（`TMPDIR=~/.aos/scratch/kernel-exec-1129`），兩次都 **40 passed, 0 failed**（`results/run-1130b-1.txt`、`-2.txt`；`results/run.json` 是第 2 次的），每次約 18 秒；殘留檢查兩次都過（跑前看到的 `aos-daemon-*.scope` 是同時間別的 agent 的，`residue` 只算新多出來的）。開發中用 `--n 2` 跑過兩次：第一次是改之前（30 過、7 敗，同上），第二次 40 項全過。

- **11-30 daemon 自己擺入口（T3）之後**：`run.py` 改了三處——daemon 設定加 `exec_template`、1a 改成「daemon 的目錄有入口、`aos-run --kernel R` 成」、加 D1～D5（`--kernel R/procs/live1`、拒的、stdin、從 init 裡的 `--kernel /aos` 與 `/aos/procs/live1`）；`kinit.py` 多一條線照 `run.py` 的請求自己跑命令，kinit 那包多綁 aos-exec 的 build；花費多三列。先改 `run.py` 再改 daemon：對改之前的 daemon 跑，daemon 起不來（`unknown key "exec_template"`）。同一時間另一個 agent 在改 pack-1129（T4：pack 裡外同一種佈局），`pack` 工具本身改了，在 repo 裡跑是 30 過、7 敗，敗的 5a～5e、K1b、K2b 都是 pack 的 `/.aos` 新佈局（`/.aos` 多了 `kernel`、`decl`），這個 `run.py` 還照舊佈局寫，跟 daemon 的入口無關。所以正式的兩次是在暫存夾的複本裡跑的：`pack-1129` 用 HEAD（`git archive`），這個夾用工作中的那份，`cpp/` 連到 repo 的 build：兩次都 **37 passed, 0 failed**（`results/run-t3-1130-1.txt`、`-2.txt`；殘留檢查兩次都過）。

- 開發中用 `--n 3` 跑了三次：第一次 `pack build` 就停（暫存夾少建一個，沒跑到檢查）；第二次 26 過、6 敗，多出的 4 個是我自己的設定錯（`inside_exec.py` 少了 `+x`、小 init 的天空沒綁 pack 的夾），改了 `run.py` 與檔案權限；第三次 30 過、2 敗。
- **11-30 改了 aos-exec 之後**（只改 aos-exec，這個夾的程式與 `run.py` 沒改；3a、3c 本來就是照「該成」寫的）又完整跑了三次：第 1、3 次 **32 passed, 0 failed**；第 2 次 31 過、1 敗，敗的是最後一項 `residue`：多出一個 `aos-daemon-523829.scope`，看它的命令列是同時間另一個 agent 在跑的 aos-daemon 測試（`~/.aos/scratch/umountin-1130/…`），不是這個 `run.py` 起的，3a、3c 照樣過。輸出在 `results/run-1130-1.txt`～`3.txt`。aos-exec 自己的花費差不多（`aos-exec SK/.aos/kernel/exec x` 到 exec 三次 0.60／0.61／0.75 ms，11-29 是 0.64／0.67）。
- `--n 20` 完整跑了四次（11-29），四次都是 **30 passed, 2 failed**，失敗的都是 3a、3c（上面〈對不上的〉第 1 條）。前兩次〈數字〉表還沒有最上面三列（`stamp` 直接起、`SK` 兩列），輸出被後兩次蓋掉；`results/run-1.txt`、`run-2.txt` 是後兩次，每次約 16 秒。
- `run.py` 跑前跑後各查一次：命令列含這次暫存夾或 `kernel-exec-1129` 的行程、`/proc/self/mountinfo` 含 `kernel-exec-1129` 的行、`user@1000.service/app.slice/aos-daemon-*.scope`。兩次都是跑前 0、0、無，跑後 0、0、沒有新的 scope（最後一項 `residue` 過）。跑完後我另外手查：沒有 `aos-daemon-*.scope`、沒有相關掛載、`~/.aos/scratch/kernel-exec-1129/` 是空的。
