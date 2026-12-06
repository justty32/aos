家機做的小實驗：把幾個「長得像 `/`、帶 `.aos/` 的資料夾」照順序合併（不抄檔）成一份 aos kernel pack（aos-daemon 的 proc 設定拿掉 `argv`），再經 aos-daemon 真的起一隻 proc；四種子層（一般夾、帶遮蔽清單的夾、FUSE 夾、活行程顧著的夾）都在 proc 裡跑過，附測試與家機實測數字。

# kernel pack 合併工具（11-29，家機，小實驗）

> **12-02：跟上 proto9 spec 12-01 的改名。** 宣告夾 `.aos/interfaces` 改叫 `.aos/decl`，kernel 的入口從 `.aos/exec` 搬到 `.aos/kernel/exec`（使用者 12-01 定，當時寫在 [spec](../../spec/README.md) 第一節；入口搬家見第 13～15 條）。這個夾的程式、測試與資料夾直接換成新名、不留舊名（只有 aos-daemon 那一版新舊都認）；這份 README 裡 12-01 以前的紀錄也一律改寫成新名（講的是同一個東西）；`results/` 裡的舊輸出照原樣留著，用的是舊名。
>
> **12-06：** 「`.aos/decl/<介面名>` 擺著就算有這個介面」那套已從 proto9 規範拿掉（現行出處：[spec](../../spec/README.md)「一、`.aos`」開頭；「有沒有某個介面」改成拿介面去量，見 [iface.md](../../spec/iface.md)），aos-daemon 的 `.aos/decl/` 與舊名 `.aos/interfaces`、`.aos/exec` 也拿掉了（說明改放 `.aosm`）。這個夾是當時的紀錄，程式與內文照舊不改。

> **11-30（T4）：pack 夾的佈局改了【擬】，改了、有測試、審過一輪（低風險修了、未再審）。** pack 的資訊從 `OUT/aos/` 搬到 `OUT/.aos/pack/`（`OUT/aos` 留成指過去的 symlink 一版），`OUT/.aos/kernel/exec` 是這包的入口、`OUT/.aos/decl/aos/description` 是它的說明；proc 裡的 `/.aos` 多了 `decl/`，`/.aos/kernel/exec` 只在有人接時才有（`pack build --exec FILE`）；子層的說明改放 `.aos/decl/aos/description`（`.aos/description` 是舊位置，照讀）。見〈[裡外同一個樣子](#裡外同一個樣子pack-夾本身就是一個-kernel-的夾t411-30擬使用者-11-30都先按推薦做可以單獨撤)〉。下面 11-29 寫的各節與它們的實際輸出是改之前的樣子（`OUT/aos/…`、`/.aos` 只有 `layers pack`），沒有逐處改寫，對照那一節的表。

> **11-29 傍晚：審查找到的 H1、H2（高）與 M1～M4（中）修了、審過**（fable 只讀 `7f3b6f4ac`：沒有高風險；修之前測試失敗、修之後全過，見〈[安全審查修了什麼](#安全審查修了什麼11-29-傍晚等再審)〉）。再審新提的 M-a（中，只在父包的 OUT 放在父自己 `--rw` 底下時成立：抄 child 資訊那段照路徑建夾、chmod，父能把 `.children` 換成 symlink 讓工具 chmod 別的夾）再審之後也修了：抄、刪都改經資料夾的 fd、不跟 symlink；父包的 OUT 在父自己的 `--rw` 夾底下（或 `--rw` 夾在 OUT 底下）時 `pack run --in` 直接拒；同時修了低風險 L-b（`--in` 中途出錯時，PARENT `/tmp` 裡那兩個輸出檔也會刪）。**M-a 再審過了**（fable 只讀 `6222fafab`）：經資料夾 fd 抄與刪的做法站得住，M-a 關掉。這次再審另外找到兩條，**修了、有測試、未再審**（等下一次再審）：**H-1（高，以前就有）**——包的 OUT 放在自己的 `--rw` 夾底下時，包裡的 proc 改得到 `OUT/pack.json`（加一條綁任何主機夾的 bind、`net host`…），你下次 `pack run OUT` 就照它跑；現在 `build` 與 `run` 都拒（**OUT 絕對不能是包裡寫得到的地方**）。**M-1（中）**——`--in` 那個「父寫得到自己的 OUT 就拒」的檢查讀的是 `PARENTOUT/pack.json`，父能改掉它繞過；現在改看 daemon 記的、父改不到的 `procs/<名>/ns.json`。另修低風險 L-1～L-3。見〈[安全審查修了什麼](#安全審查修了什麼11-29-傍晚等再審)〉最後一段。其他低風險見那節。**第二次再審**（fable 只讀 `6a16440d6`）又找到三條，**修了、有測試、未再審**：**F-1（高，以前就有）**——包要綁的來源（`--rw`／`--at` 來源、子層、外層包的夾）放在同一個包的 `--rw` 夾底下時，包裡的 proc 能把它換成指到主機任何夾的 symlink，下次跑 daemon 就照著跟過去；**F-2（中）**——OUT 的路徑經過一個放在 `--rw` 夾裡的 symlink，proc 能改指那個 symlink、讓你下次跑到它做的 `pack.json`；**F-3（中）**——別的包寫得到這個包的 OUT 或子層。前兩條現在 `build`、`run` 都拒，第三條是規矩（見規矩 9）。

> ⚠ **使用者 11-29 約 17:22（手機，經 main，逐字）：「都按推薦，我人還在外面，繼續吧」。** 兩條等決定的照推薦：
>
> 1. **N-1（第三次再審的高風險）照乙：拒絕「蓋子不在可寫掛載第一層」的擺法**【擬】——daemon 與這個工具都要改。**工具這邊改了、有測試，審了三輪：第三輪沒有高、中風險**（daemon 那邊也改了，見 aos-daemon README「可寫掛載裡的掛載只能在第一層」）：`build`、`build --inside` 拒，`pack run`、`run --in` 也拒舊的包（看 `pack.json` 的 `ns`）；規矩見規矩 10，經過見〈[安全審查修了什麼](#安全審查修了什麼11-29-傍晚等再審)〉最後兩段（規矩 10 第一次審查找到的 H-1、M-1、L-1～L-4，第二次審查找到的 M-1、L-1～L-3 也修了、有測試、審查中；第三次審查沒有高、中風險，L-1～L-3 修了、有測試、未再審，L-4 只記）。審過之前，蓋子照舊只放在 `--rw` 夾的第一層。
> 2. **第五次再審的中風險 M-1：main 讀成「先丙」——不改程式、先照規矩用**【擬】（main 推薦先丙、main-alt 推薦甲；main 會跟使用者明講這個讀法，他要甲再改）。**規矩：包只用組它時的同一條路徑跑（`pack run`、`build --pack`、`build --inside` 都一樣），包也不要放在、或經過任何一個包寫得到的夾去叫它。** 原因：`pack run` 比的可寫來源是從它讀到的那份 `pack.json` 拿的；你給的路徑經過可寫夾（例 `R/W/build/../../packs/a`，或包本身放在可寫夾裡）時，proc 放一份不寫 `--rw`、另加 bind 或 `net host` 的 `pack.json`，檢查就過、照它的跑（重現過能整個逃出去）；`build --pack PD` 讀 PD 的 `build.json`、`build --inside PD` 讀 PD 的 `pack.json` 也是同一類。真正的修法等擬正式 pack 規格時連「包放哪」一起定。
>
> 審查經過：第三次再審（`6f81da483`）的高風險 N-1、中風險 N-2～N-5 → N-2～N-5 併成規矩 9 一條總規矩、一個共用檢查（`trust_problems`）；第四次（`02f7c2a15`）沒有高風險，M-A、M-B 照規矩 9 修了；第五次（`164a51365`）沒有高風險，M-2 與低風險修了，M-1 見上；**第六次（`e7d949474`）：除了上面兩條，沒有高風險、也沒有中風險**。N-1 的樣子：`--hide` 的路徑在 `--rw` 夾底下兩層以上時（例 `--rw /w=proj --hide /w/a/secret`），proc 這一次把 `/w/a` 改名、建一個新的 `/w/a`，下一次跑時蓋子蓋在新的空夾上，舊的 `secret` 讀寫得到；直接在 `--rw` 第一層的（`--hide /w/secret`）沒事。見〈[安全審查修了什麼](#安全審查修了什麼11-29-傍晚等再審)〉。

> **兩條設定規矩（洞還在，靠設定避開）**：使用者 11-29 18:42「都先按照推薦」【擬】——(1) 主機之後會掛東西的夾（`~/.gvfs`、`/media`、`/run/media`、`/mnt`…）不要 `--rw` 綁進包裡：proc 把那個空夾刪掉或改名，主機的掛載會被卸掉或搬走；(2) 要 `--hide` 的東西，所在的夾只綁一次：別處（或別的包）也可寫地綁到它，就等於大家都看得到、搬得動（工具組包時看到會提醒）。細節與實測見 [aos-daemon README「設定規矩」](../../cpp/aos-daemon/README.md#設定規矩洞還在靠設定避開)。

← [proto9](../../README.md)｜用的 daemon：[aos-daemon](../../cpp/aos-daemon/README.md)（設定檔格式、天空表、合併目錄 C、cgroup、疊 daemon）｜對照：[mini-sandbox](../../mini-sandbox/README.md)（`mini.py --kernels` 的遮蔽 kernel）｜背景：11-29 深聊第 4 輪（使用者經 main：「隨便指定幾個資料夾…只要他底下有.aos，並且符合指定介面…那他就能當kernel子層」「指定這幾個之後我們的程式會自動做合併覆蓋，配上指定的資源限制，最後弄出一層kernel pack」），使用者「都先按照推薦」，這裡照推薦做、選擇都標【擬】。

沒有改 `proto9/cpp/aos-daemon`、`proto9/mini-sandbox` 的任何檔；只在 aos-daemon 夾跑過 `make`（`build/` 不進 git）。不用 sudo。（之後幾輪照使用者的題改過 aos-daemon：overlay 的 lower 一層一層給、FUSE 不能當 lower、`start -in`；各自的 commit 與 aos-daemon 的 README 有寫。）

## 裡外同一個樣子：pack 夾本身就是一個 kernel 的夾（T4，11-30）【擬】（使用者 11-30「都先按推薦」「做」；可以單獨撤）

**狀態：改了、有測試、審過一輪（低風險修了、未再審）**（見〈[第一輪審查](#第一輪審查11-30)〉）。出處：[完全體規劃-1130](../../../proto8/thinking/2026-11/30/完全體規劃-1130.md) 第二節讀法 4、5、6 與第四節（kernel 的佈局：`K/.aos/kernel/exec`、`K/.aos/decl/aos/description`）、[kernel-exec-1129](../kernel-exec-1129/README.md) 量到的「同一包外面看與裡面看不一樣、裡面沒有 `/.aos/kernel/exec`」。這一節以前各節寫的 `OUT/aos/…` 現在都是 `OUT/.aos/pack/…`（`OUT/aos` 留成指過去的 symlink，見下），子層的說明改放 `.aos/decl/aos/description`；全部改動列在下面〈用法改了什麼〉那張表。

### 佈局

外面（`pack build -o OUT …` 做出來的）：

```
OUT/
├── pack.json
├── aos -> .aos/pack                  舊位置，留一版（見下〈OUT/aos 怎麼處理〉）
└── .aos/
    ├── exec                          這包的入口：OUT/.aos/kernel/exec CMD [ARGS…] ＝ pack run OUT -- CMD（有 $AOS_ROOT 時加 --reuse）
    ├── decl/aos/description    這包的說明（一行）
    ├── decl/aos/pack           空檔：這個 kernel 夾是一包 pack
    └── pack/                         這包的資訊（以前的 OUT/aos/）：description、layers、build.json、winners、hidden、
                                      notes、layer-descriptions、limits/、hide-file、hide-dir、no-exec（新，見〈收窄〉）；
                                      跑 --in 時另有 .children/
```

裡面（proc 的天空）：

```
/.aos/
├── exec          只在有人接的時候有（見下表）；唯讀
├── decl/        OUT/.aos/decl 唯讀綁進來：decl/aos/description、decl/aos/pack
├── pack/         OUT/.aos/pack 唯讀綁進來（照舊在 /.aos/pack）
├── layers/<名>/  各子層自己的 .aos（照舊）
└── parent/       只有 run --in 的 child 有：PARENT 的 /.aos/pack（照舊；裡面沒有 exec）
```

同一個相對路徑，裡外讀到同一份：`test.py` 拿 `.aos/decl/aos/description`、`.aos/pack/description`、`.aos/pack/limits/pids`、`.aos/pack/layers` 四個檔，外面從 `OUT` 讀、裡面從 `/` 讀，逐字一樣。不一樣的地方有兩個，都是故意的：

1. 外面沒有 `.aos/layers/`：子層在主機上就是它們自己的夾，列在 `.aos/pack/layers`。
2. 外面的 `.aos/kernel/exec` 跟裡面的 `/.aos/kernel/exec` 不是同一個檔：外面的是「用這包起一隻」（`pack run`），在主機上跑；裡面的是「請管我的那一方起一隻」，要有人接。

`run --in` 起的 child 看到的是它自己的 `decl/` 與 `pack/`（工具在主機上抄一份到 `PARENTOUT/.aos/pack/.children/<名>-XXXXXXXX/{decl,pack}`，跟以前抄 `aos/` 的做法一樣、同一個上限）。由 init 直接照 child 的 `pack.json` `start -in` 起的（scenario 的工具），看到的照舊是 PARENT 的 `decl/` 與 `pack/`（以前就是這樣，見〈換不過去〉第 1 條 (a)）。

### `OUT/aos` 怎麼處理：搬到 `.aos/pack`，舊位置留一個 symlink 一版

- 真的資料在 `OUT/.aos/pack/`；`OUT/aos` 是指到 `.aos/pack` 的相對 symlink，`pack build` 每次重做。
- 為什麼留：另一個同時在改的實驗（kernel-exec-1129 的 `run.py`）會寫 `OUT/aos/exec`，別的腳本和照 README 打的指令讀 `OUT/aos/…`。直接拿掉的話它們會壞，而且有一種壞法不會報錯：寫的一方先 `mkdir -p OUT/aos` 再寫，檔就落在一個沒人綁進去的普通夾。留一版，讀寫都還落在新位置。
- 工具自己一律用 `OUT/.aos/pack`，不經這個 symlink：`pack show`、`run --in` 抄 child 的資訊、讀外層的 `build.json` 都是一段一段開、不跟 symlink。
- 要注意的：用「會跟 symlink」的方式複製一包（Python `shutil.copytree` 的預設）會把 `aos` 抄成一個普通夾，之後改那份不生效；`cp -a`、`copytree(symlinks=True)` 沒這個問題。`test.py` 的 sec M1 那項就是這樣踩到的（改成直接改 `.aos/pack/build.json`）。
- 下一版拿掉，要不要拿等使用者。
- 11-29 以前組的包：`pack run` 照舊跑得起來（它的 `pack.json` 綁的是舊的 `OUT/aos`，裡面就是舊的樣子，沒有 `/.aos/decl`）；拿來當 `--pack` 外層、`--inside` 或 `run --in` 的 PARENT、`run --in` 的 child 都拒，訊息叫你重組（`--inside` 那條原本沒拒、退 0，審查 L6 之後才拒）。

### `/.aos/kernel/exec`：什麼時候有、是什麼

原則【擬】：**有人接才有**（「存在＝用得到」，aoslua）。私用 daemon 沒有 init，沒有人接，所以那時**沒有** `/.aos/kernel/exec`（不選「有、但一跑就拒」：那樣 `ls /.aos`、`aos-run --kernel /` 都會以為有入口）。

| 情形 | `/.aos/kernel/exec` |
|---|---|
| `pack run OUT`（私用 daemon、沒有 init） | 沒有。包組的時候給了 `--exec` 也拿掉，stderr 印 `pack: note: /.aos/kernel/exec left out: this private daemon has no init to answer it (pack run --reuse keeps it)`。拿掉之前照樣查（規矩 9），`--exec` 的檔被動過的包照拒 |
| `pack run OUT --reuse`（`$AOS_ROOT` 那份 daemon）、程式直接叫 `run_in`、init 照 `pack.json` 起 | 組的時候給了 `--exec FILE` 就是 FILE（唯讀 bind），沒給就沒有。工具不知道那份 daemon 有沒有人接，由組包的人決定 |
| scenario `--mode small-init` 的 agent | sinit 的 `entry.py`（`pack build --exec`）：送跟 socket 一模一樣的 `start` 請求，見 [scenario README〈/.aos/kernel/exec 接到小 init〉](scenario/README.md#aosexec-接到小-initt411-30擬) |
| scenario 預設（agent 自己是 init） | 沒有（沒給 `--exec`；agent 自己有 `/aos/ctl`） |
| 套包的 child（`run --in`，或 init `start -in` 一包 `--inside` 做的） | PARENT 有入口時：PARENT 的 `/.aos/pack/no-exec`，一跑就拒（退 126，stderr 說原因）；PARENT 沒有就沒有。見〈收窄〉 |
| 子層自己的 `.aos/kernel/exec` | 永遠不升成 `/.aos/kernel/exec`。它在 `/.aos/layers/<名>/kernel/exec`（照舊）；`build` 印 `note: layer <名> has .aos/kernel/exec: it stays at /.aos/layers/<名>/kernel/exec …` |

**`pack build --exec FILE`**（新選項）：把 FILE 唯讀綁在 `/.aos/kernel/exec`。這是放東西進 `/.aos` 的唯一一條路（`--at`、`--rw` 的 `DST` 照舊不准在 `/.aos` 底下）。FILE 要：在、是一般檔、可執行、是你或 root 的、group／others 不能寫（跟子層一樣）、照規矩 9 不在也不經過任何可寫來源（記真路徑，`pack run` 前再查一次，之後被換成 symlink 就拒）。誰在 `/.aos/kernel/exec` 看得到：`build` 印 `exec: /.aos/kernel/exec = FILE (--exec)`、`pack show` 列那條 bind、`.aos/pack/layers` 多一行 `- exec FILE /.aos/kernel/exec`、`build.json` 記 `exec`。外層包的 `--exec` 照帶過來（記錄的路徑跟其他記錄的路徑一樣查；`outer pack … gives` 那行會印 `exec FILE`）；這次也給了就用這次的、印一行 note。`--inside` 不收 `--exec`（child 沒有自己的入口）。

**外面的 `OUT/.aos/kernel/exec`**：`build` 寫的一支 sh（每次重寫）：`exec <pack 工具的真路徑> run <OUT 的真路徑> [--reuse] -- "$@"`。兩條路徑寫死在裡面（包照組它時的路徑跑，規矩 9 的 M-1）；`$AOS_ROOT` 有值就 `--reuse` 用那份 daemon（值不是一份活的 daemon 時 `pack run` 報 `cannot read …/status (daemon gone?)`、退 2，不退回私用的；手測過）；沒給 CMD 印用法、退 2；CMD 跟 `pack run` 一樣要是包裡的絕對路徑。實測：沒有 `AOS_ROOT` 時退出碼 7 照傳、輸出照印；有 `AOS_ROOT` 時那隻的 cgroup 在那份 daemon 的 scope 底下；`aos-exec OUT/.aos/kernel/exec /bin/echo …`（現成的 proto9 aos-exec）照跑。`--inside` 做的 child 包沒有 `.aos/kernel/exec`（它不能自己起，要 `pack run --reuse --in NAME`）。

### 收窄（規劃二-4，11-26 定的：新 proc 不能比請求者看得多、管得鬆）

kernel-exec-1129 的 5e 量到：比較窄的 child 經 `/.aos/parent/exec` 起出一支用 PARENT 那包、不在 PARENT 底下的 proc。這裡兩道都做：

1. **不提供**：
   - `/.aos/parent` 只有 PARENT 的 pack 資訊（`.aos/pack`），這個工具不在裡面放入口，所以沒有 `/.aos/parent/exec`。
   - child 從 PARENT 的掛載樹複製來的 `/.aos/kernel/exec`（PARENT 有的話）被蓋掉：`build --inside` 看到 PARENT 的 `pack.json` 有 `/.aos/kernel/exec`，就在 child 的 `ns` 加一條 `{"type": "bind", "src": "/.aos/pack/no-exec", "dst": "/.aos/kernel/exec"}`（路徑是 PARENT 天空裡的，跟 child 的遮蔽一樣）。`no-exec` 是工具寫在每包 `.aos/pack/` 裡的一支 sh：印 `/.aos/kernel/exec: not offered here: this proc was started inside another proc's pack (a narrower child); it may not start procs with the wider pack above it`、退 126。所以由 init 照 child 的 `pack.json` 起的工具也蓋得到。
   - `pack run --in` 另外看 daemon 記的、跑著的 PARENT 真有的掛載（`ns.json`）：PARENT 有 `/.aos/kernel/exec` 而 child 的 `pack.json` 沒蓋（舊的、手改的）就補上；PARENT 沒有就把那條拿掉（沒東西可蓋）；child 的 `pack.json` 在 `/.aos/kernel/exec` 綁別的東西就拒。
2. **收的那方拒**：scenario 的 sinit 本來就只收 cgroup 剛好是 agent 自己 `self/` 的連線；child 自己抄一份入口來跑，sinit 回 `refused: requests are taken only from agent agent itself, not from procs started in its pack`（scenario 測了）。蓋子擋的是「照標準路徑叫」，真正的關卡在收的那方（規劃讀法 4）。別人自製的 init 不守這條是使用者自己的風險。

測試：`test.py --sec` 的 t4 narrowing 4 項（`build --inside` 加了蓋子；PARENT `--reuse` 跑有 `/.aos/kernel/exec`；child 有蓋子、手改拿掉蓋子的 child 兩種都：`ls -A /.aos` 是 `decl,kernel,layers,pack,parent`、`/.aos/parent/exec` 不在、`/.aos/kernel/exec /bin/echo SIBLING` 退 126、`SIBLING` 沒印）；scenario small-init 2 項（見那邊）。

### 子層說明的位置

11-26 定的位置是 `.aos/decl/aos/description`；這個工具 11-29 用的 `.aos/description` 是 main-alt 自己擬的【擬】，現在是**舊位置**。

- 兩個都收，先看定的那個：`.aos/decl/aos/description` 在就用它；不在才讀 `.aos/description`，`build`／`check` 印 `layer <名>: description at the old place .aos/description (read; the decided place is .aos/decl/aos/description)`；兩個都在時用定的那個，印 `layer <名>: .aos/description (old place) is not used: …`。
- 定的那個讀得跟舊的一樣小心（安全審查 M2）：從子層的 `.aos` 開 `decl/aos/description`，路上任何一段是 symlink 都拒（openat2 `RESOLVE_NO_SYMLINKS`），不是一般檔（FIFO）不等、拒，最多 64 KiB、嚴格 UTF-8、一行。
- repo 自己的 15 個子層都搬了（`layers/` 6 個含 `bad`、`scenario/layers/` 7 個、`intercept/layers/gate`、`miniswap/layers/mstools`），舊的 `.aos/description` 拿掉；會現做子層的腳本（`layers/fuselayer.c`、`intercept/sched.py`、`miniswap/run.py`、`verify/run.py`、`scenario/run.py` 的 llm kernel 夾）也改寫新位置。`test.py` 裡現做的子層多數照舊寫舊位置（順便測「舊位置照讀」與舊位置的 M2 檢查）；`bench.py` 也照舊寫舊位置（這次沒跑 bench，沒改它）。kernel-exec-1129 的 `layers/l1`、`l2` 不是這裡的，沒動（舊位置照讀）。
- 順帶看到的：`.aos/decl/aos/` 底下的名字向來當成「宣告了哪幾種介面」來列（miniswap 的 probe 列 `$AOS_ENV/.aos/decl/aos`）；說明放進來之後，那張列表會多一個 `description`。miniswap 那項檢查改成不算 `description`（下面表裡有）。這是定位置時就帶進來的，要不要另外處理等使用者。

### 新檔與信任規矩（規矩 9、10）

先想了惡意子層與可寫來源能拿新檔做什麼，先寫測試（對改之前的工具 26 項 24 項失敗，見〈測試〉），再改：

| 想擋的 | 怎麼擋 | 測試（`test.py --sec`，t4 sec） |
|---|---|---|
| 子層帶自己的 `.aos/kernel/exec`（還宣告了 `decl/aos/exec/path`），想變成包的入口 | 不升：只在 `/.aos/layers/<名>/kernel/exec`；`build` 印 note；有 `--exec` 時 `/.aos/kernel/exec` 是 `--exec` 那個檔 | 2 項：沒 `--exec` 時 `/.aos/kernel/exec` 不在、子層的照跑在原位、note 有印；有 `--exec` 時 `/.aos/kernel/exec` 是它、唯讀（寫、chmod 都 `Read-only file system`、掛載 `ro`）、`build` 與 `pack show` 講明是哪個檔 |
| `--exec` 的檔放在可寫來源裡（包裡的 proc 改得到它，下次就跑它的） | 規矩 9：在 `--rw` 來源底下、經過裡面的 symlink、是指進去的 symlink 都拒；另外 group 可寫、是夾、不在也拒 | 1 項（6 種，都退 2、沒有 `pack.json`） |
| 組好之後 `--exec` 的檔被換成 symlink | `pack run` 前照每條 bind 來源查（F-1），拒；私用 daemon 會拿掉 `/.aos/kernel/exec`，但拿掉之前先查 | 1 項（`RAN` 沒印） |
| 組好之後 `OUT/.aos`、`.aos/pack`、`.aos/decl` 被換成 symlink（指到假的資訊） | 一樣是 bind 來源，`pack run` 拒 | 1 項（3 種） |
| 重組時 `OUT/.aos` 已經是一個 symlink | 拒（`/.aos/pack`、`/.aos/decl` 的來源會經過它），沒寫進它指的夾 | 1 項 |
| 子層的 `decl/aos/description` 是指到主機檔的 symlink、或 FIFO | 拒、不等、不抄進 `layer-descriptions` | 1 項 |
| 外層包的 `build.json` 記一個在這次 `--rw` 裡的 `exec` | 記錄的路徑照命令列一樣查（規矩 9），拒；正常的照帶、`outer pack … gives` 印出來 | 1 項 |
| 用 `--at`、`--rw` 放東西到 `/.aos/kernel/exec`、`/.aos/decl`、`/.aos` | 照舊拒（`DST` 不准在 `/.aos` 底下） | 1 項（以前就擋，回歸用；對改之前的工具也過） |
| 私用 daemon 也放了 `/.aos/kernel/exec`（沒人接、叫了只會卡或報奇怪的錯） | 拿掉、印 note | 1 項 |
| 窄的 child 經入口起出寬的 proc | 見〈收窄〉 | 4 項 |

守住的前提照舊：OUT、`--exec` 的檔、子層都不能放在任何一包寫得到的地方（規矩 9 的跨包那段，工具只看得到這一包與 `--in` 的 PARENT）。`/.aos` 底下放的東西都是唯讀 bind，來源是 OUT（工具寫的）、子層的 `.aos`（照舊）、`--exec` 的檔（你給的、查過的）。

### 用法改了什麼（舊 → 新）

| 舊 | 新 |
|---|---|
| `OUT/aos/`（pack 的資訊：description、layers、build.json、winners、hidden、notes、layer-descriptions、limits/、hide-file、hide-dir、.children/） | `OUT/.aos/pack/`（同樣的檔，另加 `no-exec`）；`OUT/aos` 變成指到 `.aos/pack` 的 symlink，留一版 |
| `OUT/aos/interfaces/aos/pack`（空檔） | `OUT/.aos/decl/aos/pack`；裡面是 `/.aos/decl/aos/pack` |
| （沒有）pack 自己的說明在 kernel 佈局的位置 | `OUT/.aos/decl/aos/description`；裡面 `/.aos/decl/aos/description`（`OUT/.aos/pack/description` 照舊也有） |
| （沒有）pack 夾的入口 | `OUT/.aos/kernel/exec CMD [ARGS…]`（`pack run`；有 `$AOS_ROOT` 時 `--reuse`）；`--inside` 的 child 包沒有 |
| 裡面 `/.aos` 是 `layers pack`（child 多 `parent`） | `decl layers pack`（child 多 `parent`；有入口時多 `kernel`） |
| 裡面沒有 `/.aos/kernel/exec`，工具也不准放 | `pack build --exec FILE` 放；私用 daemon 的 `pack run` 拿掉；套包的 child 是拒絕的 `no-exec` |
| `run --in` 的 child 抄到 `PARENTOUT/aos/.children/<名>-XXXX/`、綁那個夾到 `/.aos/pack` | 抄到 `PARENTOUT/.aos/pack/.children/<名>-XXXX/{pack,decl}`，分別綁到 `/.aos/pack`、`/.aos/decl` |
| `--pack` 讀外層的 `aos/build.json`；沒有就拒 | 讀 `.aos/pack/build.json`；沒有（含 11-29 的 `aos/build.json`）就拒、叫你重組；`build.json` 多一個鍵 `exec`（版號照舊 1） |
| 子層說明 `.aos/description` | `.aos/decl/aos/description`（舊的照讀，印 note） |
| 子層的 `.aos/description` 在包裡是 `/.aos/layers/<名>/description` | `/.aos/layers/<名>/decl/aos/description`（子層搬了才是；沒搬的照舊） |
| `pack show` 讀 `OUT/aos/` | 讀 `OUT/.aos/pack/`（`.aos` 與 `pack` 都不跟 symlink） |
| `pack check` 印說明 | 照印，另印 note（舊位置）與 `entry:`（子層有 `.aos/kernel/exec` 時） |

### 測試

先寫測試、對改之前的工具跑（`PK_TEST_T4_ONLY=1 python3 test.py`，只跑 T4 那兩組）：**26 項 24 項失敗**，過的兩項是 `--at /.aos/…` 被拒（以前就擋）與殘留檢查。scenario：預設那種新加的 1 項失敗（25 項 24 過）；small-init 在組 agent 的包時就停（`unrecognized arguments: --exec`）。改完：

| 跑什麼 | 之前 | 之後 |
|---|---|---|
| `python3 test.py` | 155 全過 | **180 全過**（＋11 t4、＋14 t4 sec） |
| `python3 test.py --sec` | 87 全過 | **101 全過**（＋14 t4 sec） |
| `scenario/run.py`（預設） | 24 全過 | **25 全過**（＋1） |
| `scenario/run.py --mode small-init`（`TMPDIR=/tmp/t4-1130`） | 101 全過 | **110 全過**（＋9） |
| `intercept/run.py` | 31 全過 | 31 全過（沒改檢查） |
| `verify/run.py` | 30 全過 | 30 全過（改了 2 項的寫法，見下） |
| `miniswap/run.py` | 27 全過 | 27 全過（改了 1 項，見下） |

`test.py`、`--sec` 的暫存夾照舊在 `/tmp/pk1129t-*`（家目錄是 0700，uid 1 的 proc 要讀包，所以不放 `~/.aos/scratch`）；跑完殘留 0。`bench.py` 沒跑。

改成新樣子的既有檢查（沒有放寬）：

| 檔 | 檢查 | 改了什麼 |
|---|---|---|
| `test.py` | `.aos: / has only layers and pack under /.aos` | 要 `decl layers pack` |
| `test.py` | `.aos: layer content readable there (hider/hide, hello/description)` | 讀 `/.aos/layers/hello/decl/aos/description` |
| `test.py` | `kind 3 FUSE via --at …` | 讀 `/.aos/layers/fusemnt/decl/aos/description`（`fuselayer.c` 改了位置） |
| `test.py` | `--pack: /.aos has only layers and pack …` | 最後三個要是 `decl layers pack`（以前只看最後兩個） |
| `test.py` | `--pack: an old pack without aos/build.json is refused …` | 訊息要有 `.aos/pack/build.json`；另加一種：只有 11-29 的 `aos/build.json` 也拒、叫你重組 |
| `test.py` | `--in: … /.aos holds layers, pack, parent` | 要 `decl,layers,pack,parent` |
| `test.py` | `--in: after the run the copy is gone …` 等 5 項看 `.children` 的 | 看 `.aos/pack/.children` |
| `test.py` | `sec L-iii: a refused build makes no OUT/aos …` | 也不能有 `OUT/.aos`；重組被拒時 `.aos/` 與 `.aos/pack/` 都不變；OUT 裡是 `.aos aos pack.json` |
| `test.py` | `sec L-1 (round 5): pack show does not follow an OUT/aos symlink` | 換成 `OUT/.aos/pack`、`OUT/.aos` 兩種 symlink |
| `test.py` | 讀寫 `X/aos/…` 的約 30 處（`winners`、`build.json`、`limits`、`layer-descriptions`…） | 改讀寫 `X/.aos/pack/…`（sec M1 那項非改不可：`copytree` 把 symlink 抄成夾，改的那份沒被讀到） |
| `scenario/run.py` | `the agent waits for its procs with one wait request each …` | init 記的 `dead` 次數＝agent 量的次數＋T4 那段多出來的（agent 記在 `entry.extra_dead_waits`，這次 18） |
| `scenario/run.py` | `seen from the init: refused peers only at the malicious agent's socket …` | agent 的 socket 准**剛好一個**被拒的連線，而且要是 T4 故意的 `p-agent.kidx-N`；evil 那邊的條件不變 |
| `verify/run.py` | `rofiles --at …`、`sshfs --at …` | 讀 `…-mnt/decl/aos/description` |
| `verify/run.py` | `build: /proc/interrupts, /proc/stat get a bind of the empty file …` | 來源要以 `/.aos/pack/hide-file` 結尾 |
| `miniswap/run.py` | `part1 declared kinds: … pack only llm` | 列種類時不算 `description`（跟 `layer` 一樣） |

### 對別的實驗的影響（沒動它們）

- **kernel-exec-1129**（另一個 agent 正在改）：它的 `run.py` 有幾項寫的是舊樣子，照它的原文判斷，改了之後應該會變：K2b（「l1＋l2 做出來的 pack 夾沒有 `.aos/kernel/exec`」）、K1b 那項的後半（「外面 K=OUT 根本沒有 `.aos/kernel/exec`」）、5a（`/.aos` 只有 `kernel layers pack`，現在多 `decl`）；它在 `OUT/.aos/kernel/exec` 寫自己的入口會蓋掉工具寫的那支（照樣能跑）；寫 `OUT/aos/exec` 經 symlink 落在 `.aos/pack/exec`，裡面照樣是 `/.aos/pack/exec`。**沒跑它**（它的結果檔不是這裡的）。
- `bench.py`：子層照舊寫舊位置，沒跑。

### 要審的人可以從這裡打

1. `write_out` 換夾的順序（`.aos`、`aos` 兩個名字先搬開、再放新的，中途失敗時放回）與 `OUT/aos` symlink：有沒有一種擺法讓工具寫進別人的夾，或讓 `pack run` 讀到舊的。
2. `read_small_beneath`（openat2 從子層的 `.aos` 開說明）跟舊路的差別；FUSE 子層上的行為。
3. `--exec`：規矩 9 有沒有漏一種來源（例：FILE 經 bind mount 的別名在可寫來源裡、FILE 是硬連結到可寫來源裡的檔——後者工具看不出來，跟子層裡的檔一樣）。
4. 私用 daemon 拿掉 `/.aos/kernel/exec`、`--reuse` 留著：有 `AOS_ROOT` 但那份 daemon 沒有 init 時，留著的入口叫了會怎樣（scenario 的 `entry.py` 會報 `no answer from the init`、退 125）。
5. 收窄：蓋子靠 `build --inside` 時 PARENT 的 `pack.json`、`run --in` 時 daemon 的 `ns.json`；init 照 child 的 `pack.json` 起、PARENT 的包在 child 組好之後才加了 `--exec` 的情形，蓋子不在，只剩收的那方拒。
6. child 抄 `decl/` 多了一個夾：`.children` 的上限、權限、刪的路是不是都照舊。

### 第一輪審查（11-30）

**狀態：改了、有測試、審過一輪（低風險修了、未再審）。** 一次只讀審查（審 `b47572ba1`）：沒有高風險、沒有中風險，六條低風險（L1～L6）加一條附註，每條都有重現。全部照下面改了；新測試先寫、對改之前的工具跑過，會失敗的都失敗（見最後）。

| 項 | 審查看到的 | 現在怎樣 |
|---|---|---|
| L1（會丟資料，先修） | `write_out` 不看 `OUT/.aos`、`OUT/aos` 是誰的就搬開刪掉：`pack build -o L2 --base / L2`（OUT 是子層夾）退 0，之後 `L2/.aos` 只剩 `decl kernel pack`，子層自己的宣告沒了；別人夾裡的 `U/.aos/precious/file`、`U/aos/mydata/f` 不說一聲就不見 | **改了。** 動手之前先看 OUT 裡要被換掉的三樣：`.aos` 要是 pack 寫的（有 `.aos/decl/aos/pack` 檔與 `.aos/pack/` 夾）；`aos` 要是指到 `.aos/pack` 的 symlink，或 11-29 那種有 `interfaces/aos/pack` 的夾；`pack.json` 要是檔、而且旁邊有前兩種之一。不是就拒（退 2，`OUT …: refused, nothing touched`，說哪一樣 `was not written by pack`），什麼都不動。另外 OUT 不能是輸入的子層、在子層裡、或裝著子層（`--base` 只拒「就是它」與「OUT 裝著它」），`--inside` 的 OUT 不能是 PARENT 或在它的 `.aos`、`aos` 裡。蓋在 pack 以前組的包上（這個工具的、11-29 的 `OUT/aos` 實夾）照舊可以 |
| L2 | `--exec` 的檔在某個 `--rw` 來源裡另有一個硬連結名字：proc 經可寫來源往裡加幾行，每個用這個入口的包都跑到；檔是 0555 也沒用（同一個主機 uid 能 chmod） | **改了。** `--exec` 的檔 `st_nlink > 1` 就拒，訊息講原因（`it has N hard links: another name of the same file … where the other name is cannot be told`）。`pack run` 前再查一次（組好之後才多出來的名字）：`/.aos/kernel/exec` 的來源與這包自己的 `hide-file` 有第二個名字就拒、什麼都沒跑。其他工具綁的單一檔：`hide-file`、`no-exec`、`.aos/decl/aos/description` 都是工具每次在 OUT 裡新寫的（建的時候只有一個名字），OUT 又照規矩 9 不在任何包寫得到的地方，要多一個名字只能是主機上的人自己去連；`hide-file` 加進 `pack run` 的檢查，`description` 不是單獨綁的（綁的是整個 `decl/` 夾），`no-exec` 只在 child 裡經 PARENT 的天空綁、`run --in` 沒查它的連結數（沒修，理由同上）。子層的說明在組的時候就讀進來抄一份，硬連結不影響。**查不到的**：同一個檔經 bind mount 的別名（例：主機上把 `--rw` 來源裡的某個檔 bind 到 `--exec` 的路徑）跟硬連結是同一種形狀，`st_nlink` 看不出來；沒測（要 root） |
| L3 | child 包在 PARENT 加 `--exec` 之前組的，`pack.json` 沒有 `no-exec` 蓋子；init 自己照它起（`ctl start -in par -json <child 的 ns>`）時，child 的 `/.aos/kernel/exec` 是真的入口（`pack run --in` 會補蓋子，init 不會） | **寫明、scenario 的 init 改了。** **自己照 child 的 `pack.json` 起 child 的 init，要跟 `pack run --in` 做一樣的事，不然就拒**：PARENT（它天空裡真有的掛載）有 `/.aos/kernel/exec` 時，child 的 `ns` 沒有 `{"type": "bind", "src": "/.aos/pack/no-exec", "dst": "/.aos/kernel/exec"}` 就補上；PARENT 沒有就拿掉那條；child 在 `/.aos/kernel/exec` 綁別的東西就拒；PARENT 是 11-30 以前組的（沒有 `no-exec`）就拒、叫人重組。這個工具管不到別人的 init，只能寫在這裡。scenario 的 `sinit.py` 從 `pack.json` 起 child（agent 的工具包、watcher 包），現在照這樣做（`exec_cover`），small-init 把工具包的蓋子先拿掉再跑，看它補上（見 [scenario README](scenario/README.md#aosexec-接到小-initt411-30擬)） |
| L4 | scenario 的 `entry.py` 不接訊號：SIGINT 印 KeyboardInterrupt 的 traceback，起的那隻還活著，`/tmp/<名>.out`、`.err` 留著；輸出整份讀進記憶體、最後才印；沒有 stdin | **改了**（在 scenario）：SIGINT、SIGTERM、SIGHUP 時經同一個 socket（另開一條連線）kill 那隻、等它死（最多約 5 秒）、`forget`、刪兩個輸出檔、退 128＋N、不印 traceback；輸出改成邊跑邊印（每 0.5 秒的 `wait` 之間把檔新長的部分抄出來）。stdin 沒做：init 的 `start` 沒有 stdin 可以帶，CMD 拿不到呼叫者的 stdin（寫在 scenario README） |
| L5 | `write_out` 換到一半失敗會留下混的樣子（新 `.aos`、舊 `pack.json`、`.pack.json.tmp`、舊 `.aos` 被刪），例：`OUT/pack.json` 是一個不空的夾 | **改了。** 能先查的先查（上面 L1 的檢查也看 `pack.json` 是不是檔），不行就什麼都不動；舊的 `.aos`、`aos` 搬開後一直留著，`pack.json` 最後一次 rename 換上；這之前任何一步失敗，就把新放上的拿掉、舊的搬回原名、刪 `.pack.json.tmp`（搬不回去時舊的留在 `.aos-old-*`、印一行，不刪）。rename 本身擋不住的（例：搬到一半被 SIGKILL）照舊會留半套 |
| L6 | README 寫 `pack build --inside <11-30 以前的 PARENT>` 會拒，其實退 0，只有 `run --in` 拒 | **改了（改成拒）。** PARENT 的 `pack.json` 裡 `/.aos/pack` 的來源要是 `PARENT/.aos/pack`、而且 `PARENT/.aos`、`PARENT/.aos/pack` 都是實夾，不然退 2：`its pack info is not in …/.aos/pack (a parent pack built before 11-30): rebuild it` |
| 附註 | `pack check` 把子層的說明原樣印出來（終端機控制字元照過）；`build` 與 `show` 已經過濾 | **改了。** `check` 印的說明、note、hide、at、失敗訊息都經同一個過濾（控制字元寫成 `\x1b` 這種樣子） |

還開著的：bind mount 別名（L2，查不到，要 root 才能測）；`run --in` 沒查 PARENT 的 `no-exec` 的連結數；別人寫的 init 照 child 的 `pack.json` 起時要不要補蓋子，只能靠上面那段寫明；`entry.py` 不帶 stdin；`write_out` 在 rename 之間被殺掉的情形。〈要審的人可以從這裡打〉第 1、3、5 條分別對到 L1／L5、L2、L3。

測試（新加的都在 `test.py` 的 `t4fix_tests`，`--sec` 也跑；`PK_TEST_T4FIX_ONLY=1 python3 test.py` 只跑這組）：先對改之前的工具跑（`PK_TEST_PACK=<HEAD 的 pack 複本>`）：**11 項 9 項失敗**，過的兩項是「蓋在以前組的包上照舊可以」（回歸用，本來就過）與殘留檢查。scenario 新加的兩項 in-process 檢查（`check_exec_cover`、`check_entry_signals`）對改之前的 `sinit.py`、`entry.py` 都失敗（前者沒有 `exec_cover`；後者三種訊號都是 traceback、退 -N、輸出沒先印）；small-init 那項 narrowing 改成工具包沒有蓋子、要 init 補：在 repo 外的複本裡換回改之前的 `sinit.py` 跑 small-init，那項失敗（child 的 `/.aos/kernel/exec` 是真的入口，被 init 以「只收 agent 本人」拒、退 125，不是 126），之後的 in-process 那項因為沒有 `exec_cover` 停下。

| 跑什麼 | 之前 | 之後 |
|---|---|---|
| `python3 test.py` | 180 全過 | **190 全過**（＋10） |
| `python3 test.py --sec` | 101 全過 | **111 全過**（＋10） |
| `scenario/run.py`（預設） | 25 全過 | **25 全過**（新的兩項只在 small-init 跑） |
| `scenario/run.py --mode small-init`（`TMPDIR=/tmp/t4fix-1130`） | 110 全過 | **112 全過**（＋2 項 in-process） |
| `kernel-exec-1129/run.py`（只跑、結果檔還原） | 40 passed | **40 passed、0 failed** |

`--sec` 第一次跑是 111 項 110 過：失敗的是殘留檢查，抓到的 scope 是另一個 agent 同時在跑的 aos-daemon 測試的（這次的 daemon 是別的 PID），那邊跑完後再跑一次全過。scenario 預設與 kernel-exec 的 `TMPDIR` 是 `~/.aos/scratch/t4fix-1130/`。intercept、verify、miniswap、bench 這次沒跑。

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| `pack` | 工具本體（Python 3 標準庫，一個檔）：`check`、`build`、`show`、`run` 四個子指令；輸出、訊息都是英文 |
| `common.py` | `test.py`、`bench.py` 共用：載入 `pack`、起與收 FUSE 夾和活行程夾、跑前跑後的殘留檢查 |
| `test.py` | 端到端測試（11-30：180 項，約 40 秒；`--sec` 只跑安全審查那些＋殘留檢查，101 項；`PK_TEST_T4_ONLY=1` 只跑 T4 那兩組），結果寫 `results/test.json`（`--sec` 寫 `results/test-sec.json`，不進 git） |
| `bench.py` | 量數字（約 13 秒；`--quick` 約 9 秒），結果寫 `results/bench.json`，表印到 stdout（這次的存在 `results/bench.txt`） |
| `layers/hello` | 一般子層：`/usr/local/bin/hello`（印 `/etc/greeting`）、`/etc/greeting` |
| `layers/hello-alt` | 故意跟 hello 撞名：另一份 `/etc/greeting` |
| `layers/hider` | 帶遮蔽清單：`.aos/hide` 遮 `/etc/hostname`（檔）與 `/usr/share/doc`（夾）；另有 `/etc/hider-note` |
| `layers/tools` | 加一個新的最上層夾 `/aostools/bin/hi`（pack 套 pack 的測試用） |
| `layers/inner-etc` | 自己的 `/etc/inner-note` 和另一份 `/etc/greeting`（pack 套 pack 時跟外層的 `/etc` 合、故意撞名） |
| `layers/bad` | 缺 `.aos/decl/aos/layer`（`check` 要擋下的例子） |
| `layers/liveproc.py` | 活行程子層：顧一個夾，每 0.5 秒重寫 `status`，開一個路徑型 unix socket `sock`，每次連線回一行 |
| `layers/fuselayer.c` | FUSE 子層（自己寫的，fuse3 高階 API）：`.aos/` 三個檔（說明在 `.aos/decl/aos/description`，11-30 起）、`/hello`、每次開都不同的 `/counter`；沒有 `allow_other` |
| `results/` | 這次跑出來的 `test.json`、`bench.json`、`bench.txt` |
| `verify/run.py` | 補驗（見「補驗（verify/）」一節）：真的 FUSE（rofiles-fuse、sshfs）當活子層與 overlay 下層、`--cg io.max`、遮 `/proc` 底下的檔；34 項，約 12 秒，結果寫 `verify/result.json` |

## 子層的 `.aos`（最小介面）

一個值一個檔，檔在＝有：

```
layers/hider/
├── .aos/
│   ├── decl/aos/description  一行說明（必要；11-30 起放這裡，11-26 定的位置。舊位置 .aos/description 照讀、build 印一行 note；兩個都有時用這裡的，見〈裡外同一個樣子〉）
│   ├── decl/aos/layer     空檔，說「這個夾是子層」（必要；照現有的 .aos/decl/aos/<種類> 慣例）
│   ├── exec                     可選：子層自己的入口；在包裡是 /.aos/layers/<名>/kernel/exec，不會變成 /.aos/kernel/exec（build 印一行 note）
│   ├── hide                     可選：一行一個絕對路徑，合併後遮掉（/proc、/dev、--at／--rw 綁進來的夾底下的也行，{uid} 換成跑 pack 的 uid；見「合併怎麼做」第 6 條）
│   └── at                       可選：活子層建議掛的位置（只當提示印出來，不自動用）
└── etc/hider-note               其他就是長得像 / 的內容
```

- **介面只在 `build`（與 `check`）時查**，跑的時候不再查。
- **靜態還是活的**：看那個夾的 `statfs` 檔案系統種類，FUSE（`0x65735546`）或 procfs（`0x9fa0`）算活的。活的夾放在位置參數會被拒，訊息叫你改用 `--at DST=SRC`，有 `.aos/at` 就順便印出建議位置。用 `--at` 給的一律當活的、整個夾綁在 DST，不參加疊。
- 注意：`liveproc.py` 顧的夾在 `/tmp`（tmpfs）上，`statfs` 看不出它是活的；放在位置參數會被當靜態夾疊進去（也能用，但檔是疊在 overlay 的下層，看到的是同一個 inode 的新內容；`status` 用改名換檔寫，所以要綁整個夾、不能只綁那個檔）。活不活只能靠使用者用 `--at` 說。

## 合併怎麼做（不抄檔）

靜態子層照命令列順序，**後面的蓋前面的**；`--base /` 是最底層；有 `--pack` 時外層 pack 的子層排在這次的下面、一起合（見「pack 套 pack」）。對每個最上層的名字（`/etc`、`/usr`…）：

1. 只有一層有 → 一條唯讀 `bind`（檔或夾）。
2. 最上面那層是 symlink → 一條 `symlink`；是檔 → `bind` 那個檔；下面的記成「誰贏」。
3. 好幾層都是夾 → 一條 `overlay`（`lower` 第一個在最上面），同一個路徑在兩層以上都有（不是「都是夾」）就記「誰贏」。
4. **一條 overlay 放不下時才往下一層拆**：放不下＝超過 500 層（Linux 的上限）；Linux 6.8 以前是超過 12 層（見下）。放不下就改成對這個夾底下的每個名字各做一次 1～4（掛載點由 daemon 在根的 tmpfs 裡建），印一行 `note`。
   以前（11-29 白天）還有一條「lower 路徑接起來超過 **255 位元組**也拆」：那時 aos-daemon 把全部 lower 接成一個字串交給 `fsconfig(FSCONFIG_SET_STRING, "lowerdir")`，Linux 對這種字串最多收 255 位元組（實測：255 回 `ENOENT`＝長度收了、256 回 `EINVAL`），10 個子層、或套 pack 時 `/etc` 五層就超過，拆出幾百條 `bind`。11-29 晚 aos-daemon 改成一層一層給（第 10 題甲；Linux 6.13 起直接給 fd、6.8 起一次一個 `/proc/self/fd/N`），路徑多長都沒關係，這條拿掉了。Linux 6.8 以前 daemon 還是一整串，但串的是 `/proc/self/fd/N`（每層約 17 字，約 14 層放得下），所以工具在那種 Linux 上 12 層以上就拆（照 `uname` 判斷，【擬】）。
5. 最上層的 `.aos`、`proc`、`dev`、`tmp` 一律不從子層拿：pack 一定放 `proc /proc`、`dev /dev`、`tmpfs /tmp`（64m）。`--base /` 另外不拿 `dev proc sys run tmp home root mnt media srv boot lost+found`；主機的 symlink（`/bin → usr/bin` 等）照抄成 `symlink`。
6. 遮蔽在合併之後：`.aos/hide` 的每個路徑在合併結果裡是夾 → 唯讀綁一個空夾 `OUT/aos/hide-dir`；是檔 → 唯讀綁一個空的一般檔 `OUT/aos/hide-file`（不用 `/dev/null`：daemon 的 bind 一律 `nodev`）；不在 → 記 `absent`；是 symlink → 不遮、記一行。
   **在 `--at`／`--rw` 的位置底下的**（11-29 晚加）：路徑落在某個 `--at`／`--rw` 的 `DST` 底下（或就是 `DST`），就到那條的來源夾去看（`DST` 換成 `SRC`、後面照接；好幾條都蓋得到取最深的那條），是夾綁空夾、是檔綁空檔，`hidden` 那行後面多一個 `(--at /run)`／`(--rw /work)`。遮蔽條目本來就排在 `--at`、`--rw` 後面，所以蓋得上去。路上（最後一段以前）有 symlink 就不遮、記一行 `note`（裡面的 symlink 是 daemon 在 pack 的根裡解的，跟主機上解的不一定一樣）。活的夾是 build 時看的，跑的時候那個路徑換了種類（夾變檔）daemon 會掛不上。
   **`--hide PATH`**（可重複，11-29 晚加）：命令列直接給遮蔽路徑，跟子層的 `.aos/hide` 一行一樣處理，`hidden` 那行的「哪層」寫 `--hide`。給 `--at /run=/run` 這種不是子層、沒有自己 `.aos/hide` 的夾用。路徑裡的 `{uid}`（`.aos/hide` 也一樣）換成跑 `pack build` 的那個 uid（主機上的，跟 mini 的 mask 寫 `/run/user/{uid}` 同一個意思）；`build.json` 記的是換之前的寫法。
   `/proc/…`、`/dev/…` 不是從子層來的（pack 自己放一份 procfs、daemon 的小 `/dev`），以前一律記成 `absent`、沒遮到；11-29 補驗起改成：`/proc/…` 照這台主機的 `/proc` 看是檔還是夾（同一個核心，檔名一樣），`/dev/…` 照 daemon 的 `dev` 放的那幾個（null、zero、full、random、urandom 是檔，fd、stdin、stdout、stderr 是 symlink、不遮），`hidden` 那行後面多一個 `(procfs)`／`(dev)`。遮蔽的條目本來就排在 `proc`、`dev` 那兩條後面，所以蓋得到 procfs 的檔（例：`/proc/interrupts`、`/proc/stat`，見「補驗」3）。`/tmp` 是新的空 tmpfs，照舊 `absent`。
7. 每層的 `.aos` 不進合併結果，各自唯讀綁在 `/.aos/layers/<名>`（名＝夾的 basename，重名加 `-2`、`-3`；`--base /` 叫 `host`）；pack 自己產生的資訊唯讀綁在 `/.aos/pack`。所以 proc 裡的 `/.aos` 底下只有 `layers`、`pack`（套了別的 pack 也一樣，外層的子層也列在 `layers` 底下）；`pack run --in` 起的 child 多一個 `parent`（PARENT 的 `/.aos/pack`，見「在另一隻 pack 的包裡起」）。
8. 同一個夾出現兩次（外層 pack 跟這次都有，或命令列寫了兩次）只算一次，放在比較高的那個位置、用第一次的名字，印一行 `note`。原因：overlayfs 不收同一個夾當兩個 lower（實測 `Too many levels of symbolic links`）。
9. 合併結果全部唯讀；要寫的地方另外用 `--rw DST=SRC`（可寫的 `bind`）。**一條總規矩（第三次再審之後，11-29 晚；第四次再審之後說得更完整）：工具信得過的每一個路徑，都不能在這個包任何一個可寫來源底下、不能就是它、也不能包住它，而且整條路都不能經過可寫來源（`..` 也算）：路徑照你給的樣子一段一段走到底，`..` 不先照字面消掉，跟核心一樣真的走進去再退出來；symlink 每一跳都走（symlink 指到的路上再有 symlink 也走，最多 40 跳）；走過的每一個夾（走進去又走出來的、`..` 退出來的、放著 symlink 的）都不能在可寫來源底下或就是它**（不然包裡的 proc 能把那個夾換成 symlink）。走到不存在的名字之後還有 `..` 就拒（會走到哪裡要看之後建了什麼）。**這條規矩管不到 `pack run` 讀到的那份 `pack.json` 本身（M-1，第五次再審，等使用者決定）**：`run` 比的可寫來源是從它讀到的 `pack.json` 拿的，路徑經過可寫夾時，proc 放的 `pack.json` 把 `--rw` 拿掉就沒東西可比；在決定之前，**包只用組它時的同一條路徑跑，包也不要放在、或經過任何一個包寫得到的夾去叫它**。路徑存在時，照你給的樣子 `stat` 到的檔跟走到的真路徑要是同一個（裝置號＋inode；擋 `/proc/<pid>/root` 這種看起來是 `/` 其實不是的魔術連結）。比法：`realpath` 字串，加上裝置號＋inode 兩個方向都比。「工具信得過的路徑」＝OUT、工具的暫存夾（`TMPDIR`）與這次跑放在裡面的設定檔和輸出檔、每個子層的根與它的 `.aos`、`--base`、每個 `--at`／`--rw` 來源、每個 `--pack` 外層的夾（裡面的檔都在它底下）、`--inside` 的 PARENT 夾、`/.aos/pack` 的來源、`--in` 時 child 的 OUT 與 PARENT 的夾、包要綁的每個來源與 overlay 的 lower、**外層包 `build.json` 記的路徑（`--base`、子層的根、`--at`、`--rw` 來源；當成你給的一樣去走，而且每一個都還要是它自己的真路徑，不然 `build --pack` 拒）**、**工具自己的夾（`pack` 所在的夾）與 daemon 執行檔（`$AOS_DAEMON_BIN` 或預設那支）**（這兩個只查「不在可寫來源底下、不是它」）；都照你給的樣子（還沒解 symlink 的）去走。「可寫來源」＝自己的 `--rw`、外層包的 `--rw`；`--in` 時是跑著的 PARENT 真有的可寫 bind（daemon 記的 `ns.json`）。兩個地方只查「不在底下、不是它」：暫存夾（工具只用裡面自己取名的檔，那幾個檔照總規矩查）、`--base`（它帶進來的頂層夾，例 `/usr`，照總規矩查；不然 `--base /` 包住一切）。`--rw` 來源走到的終點跟**別的** `--rw` 來源比（同一個夾給兩次可以；aos-daemon 准的「原地釘住」`--rw /w=H --rw /w/sub=H/sub` 工具照舊拒，理由見〈child 的可寫來源不能放到別處（跟 daemon 的【擬】，11-29 晚）〉），但它路上經過的夾跟每一個可寫來源比、它自己也算（第五次再審 M-2：`--rw /w=W/sub/..`、`W/me -> .` 這種經過自己的寫法要拒）。走路時只有「不存在」（`ENOENT`）才當成還沒建，別的錯（例：沒權限）就拒；路中間碰到一般的檔、後面還有名字，也拒（核心會回 `ENOTDIR`）。`build`、`build --inside`、`run`（daemon 起之前）、`run --in` 都用同一個函式查（`trust_problems`）。`--rw`、`--at`、`--pack`、`--inside` 與 OUT 都記 `realpath`，`run` 前另查每個綁的來源還是它自己的 `realpath`。**跨包（工具不查，你要守）**：同一條規矩放到所有包上——任何包的 OUT、子層、外層包的夾，都不能放在任何一個包（不只自己）寫得到的地方（F-3）；工具只看得到這個包（與 `--in` 的 PARENT）的可寫來源。**這條規矩管不到 `--hide`**：`--hide` 的路徑在包的天空裡、蓋在可寫夾底下兩層以上時，proc 改名上層就能躲開（N-1）；這一條另外是規矩 10。
10. **蓋子只能放在可寫夾的第一層，或可寫夾外面**（N-1，使用者 11-29 約 17:22 照推薦選乙）【擬】：包天空裡任何一條「蓋上去的」條目——遮蔽（`--hide`、子層的 `.aos/hide`、外層包的）、`--at` 與子層的唯讀 bind、overlay、另一條 `--rw`、symlink——它的 `DST` 落在某條 `--rw` 的 `DST` 底下兩層以上（例 `--rw /w=proj` 的 `/w/a/secret`），就拒。原因：proc 能把中間那層（`/w/a`）改名、再建一個同名的新夾；蓋子本來跟著被改名的夾走，但下一次起（或 `--in` 的 child 重放天空時）是照路徑掛的，就蓋在新的空夾上，舊的 `secret` 在改名後的夾裡讀寫得到。第一層的（`/w/secret`）蓋子本身就是掛載點，proc 改不了名（`EBUSY`，測試裡真的試過）。要的遮蔽不在、或是 symlink 的也一樣拒（擺法本身就躲得開）。怎麼改：把 `--rw` 指深一層，讓蓋子落在它的第一層（`--rw /w/a=proj/a --hide /w/a/secret`），或整個遮掉第一層那個夾（`--hide /w/a`），或把蓋子放到可寫夾外面；錯誤訊息會照你的路徑寫出這兩種改法。算「蓋子在哪一層」時，看的是**照掛的順序、在它之前最後掛上、又包住它的那一條**（可寫的、唯讀的都算；daemon 照順序一條一條掛，後掛的蓋先掛的，所以不是看最深的那條；第一次審查這條規矩的 H-1）：`--rw /w=W --rw /w/a=A --hide /w/a/secret` 是 `/w/a` 的第一層，可以。工具寫 `ns` 時把 `--at` 與 `--rw`（外層包的與這次的）一起**照深淺排，淺的先**（一樣深時照原來的順序），所以 `--rw /w/a=B --rw /w=W`、外層包的 `--rw /w/a` 加這次的 `--rw /w`、`--at /w/a=A --rw /w=W` 都變成先掛 `/w`、再掛 `/w/a`，跟你想的一樣；`build --inside` 的 `--rw` 也照深淺排。**一條條目被排在它後面、又包住它的條目蓋掉**（手改的或以前組的 `pack.json`，或子層的條目被後面的 `--rw` 蓋掉，或 child 的條目蓋掉 PARENT 的條目），一律拒，不會是你要的。PARENT 自己的條目之間不比（`run --in` 讀到的是 daemon 照 mountinfo 列的 `ns.json`，不是掛的順序；PARENT 組與跑的時候查過），在 PARENT 的條目裡找包住它的那條時照舊看最深的。另外幾件也拒：`DST`（與遮蔽的路徑）經過天空裡的 symlink 條目（例子層有 `x -> /w/a`，`--rw /x/secret=…` 或 `--hide /x/secret`；daemon 掛的時候會跟著 symlink 走，這個比字面的檢查看不到）；`DST`（與遮蔽的路徑）經過**來源夾裡面**的 symlink（不是 `ns` 條目：`--rw /w=W` 而 `W/a -> deep/er` 時的 `--at /w/a=X`、`--at` 來源裡的 `X/l -> /w/deep`、`--base /` 時主機的 `/var/run -> ../run`；daemon 照樣跟著走，蓋子就落到可寫夾的深處或別的地方）——工具把每條條目的 `DST` 一段一段走：每一段找照掛的順序在最上面的那條，看它的來源在那裡放的是什麼（`lstat`），有一段是 symlink 就拒，訊息講哪一段、叫你寫真的路徑；`build` 查，`pack run` 每次起之前再查一次（來源夾裡的東西組完之後會變）；`DST` 最後一段本身是 symlink 的也拒；遮蔽路徑本身是 symlink 時，在 `--rw` 可寫夾裡的拒（proc 本來就能改它指哪裡），在別的地方（例 `/proc/self`、唯讀的子層與 `--at`）照舊只記一筆「沒遮」加一行 note；`pack.json` 裡的 `DST` 不是已經整理好的絕對路徑（有 `.`、`..`、`//`、結尾的 `/`）。`build --inside` 的 child 遮自己 `--rw` 夾裡的東西時，PARENT 的路徑（例 `--rw /c=/w --hide /c/a` 時的 `/w/a`）在 child 裡照樣看得到（PARENT 的天空先重放），組的時候印一行 note 說，不拒。**同一個東西在包裡出現在兩個地方時，遮蔽只遮你給的那條路**（第三次審查 L-1）：`--rw /w=W --rw /w2=W --hide /w/secret` 時 `/w2/secret` 照樣讀寫得到；child `--inside P --rw /c=/w --hide /w/d1` 時 `/c/d1` 也是。組的時候，對每個落在 `--at`／`--rw` 地方裡的遮蔽，看別的 bind（`--at`、`--rw`、子層的 bind 與 overlay 的 lower；child 是自己的 `--rw` 與 PARENT 的 bind）的來源裡有沒有同一個東西（或它裡面的夾），沒被別的遮蔽蓋到的，每個地方印一行 note（也寫進 `aos/notes`），說那條路沒遮、要遮就加 `--hide`。不自動加遮蔽、也不拒（「同一個來源可寫兩次」daemon 那邊也還等使用者決定）。比的是記下的真路徑字串；不在 `--at`／`--rw` 地方裡的遮蔽（合併的子層裡的）不比。**遮蔽在另一個遮蔽底下**（`--hide /w/a --hide /w/a/b`，第三次審查 L-2）：深的那個的掛載點在唯讀的空夾 `hide-dir` 裡，daemon 起不來（`EROFS`），而且上面那個已經整個遮掉了：組的時候拿掉深的那個（給的順序反過來也一樣），印一行 note，`aos/hidden` 那行記 `under-hide <上面那個>`。child 的 bind 來源（PARENT 天空裡的路徑，`--rw` 的 `SRC`）也一段一段走，有一段是 symlink（最後一段也算）就拒（第三次審查 L-3；`build --inside` 與 `run --in` 都查；daemon 起 child 時本來也會拒，這裡先講清楚是哪一段）。**檢查跟掛不是同一刻**（第三次審查 L-4，只記）：`pack run`／`run --in` 查完到 daemon 掛之間，來源夾裡的東西被換成 symlink，工具管不到，要 daemon 在掛的時候拒（child 的 bind 來源是 symlink 時凍結的 daemon 會回 `StartFailed`，測試裡看到過；`DST` 路上的 symlink daemon 怎麼處理沒查）。**這條只把 `bind rw` 算成可寫的地方**：工具自己寫的包只有這種（加上每次起都是新的 `/tmp` 與根）；手改的 `pack.json` 或 `extra_ns` 裡別種跨次留著的可寫掛載不在這條管的範圍。這條比的是天空裡的路徑（`norm_abs` 之後），不是主機路徑，所以跟規矩 9 分開，一個小函式 `deep_cover_problems`：`build`（寫任何東西之前）、`build --inside`（PARENT 的條目與 child 自己的 `--rw` 都算可寫夾）、`pack run`（daemon 起之前，`run_in` 再查一次；看讀到的 `pack.json` 的 `ns`，以前組的包也拒）、`run --in`（PARENT 那邊看 daemon 記的 `ns.json`）都叫它。各種條目算不算：

    | 條目 | 算不算蓋子 | 為什麼 |
    |---|---|---|
    | 遮蔽（`--hide`、`.aos/hide`、外層包記的） | 算 | 就是 N-1 本身 |
    | `--at`、子層的唯讀 bind、overlay | 算 | 蓋住可寫夾裡原本那個夾；改名後原本的內容露出來 |
    | 另一條 `--rw`（巢狀） | 算 | 同上；第一層可以 |
    | 子層的 symlink 條目 | 算 | 同一個原則，照路徑放的都算 |
    | `/proc`、`/dev`、`/.aos/*` | 碰不到 | `--rw` 的 `DST` 本來就不能是 `/` 或在這三個底下 |
    | 包自己的 `/tmp`（tmpfs）當「可寫夾」 | 不算 | 每次起都是新的空 tmpfs（`--in` 的 child 也拿一塊新的），改名留不到下一次；同一次裡蓋子跟著夾走、內容照樣蓋著。所以 `--at /tmp/x/y=…`（miniswap 的 llm 夾）照收 |
    | 天空的根 | 不算 | 唯讀，也每次新的 |

條目順序：合併出來的（照路徑排，上層先）→ `proc`、`dev`、`tmp` → `--at` 與 `--rw`（照深淺排，淺的先；一樣深時 `--at` 先）→ 遮蔽 → `/.aos/pack` → `/.aos/layers/*`。完全一樣的條目只留第一條。遮蔽排在 `proc`、`dev` 後面，`/proc`、`/dev` 底下的遮蔽才蓋得上去（daemon 照順序掛，後掛的蓋先掛的）。

## pack.json

aos-daemon 的 proc 設定拿掉 `argv`、`name`、`cwd`、`stdout`、`stderr`，多一個 `description`（`run` 交給 daemon 前拿掉）。收的鍵：`description env ns root_size uid locks net`。`env` 留在 pack 當底。下面是 `build -o OUT --base / layers/hello layers/hello-alt layers/hider --cpu 20% --mem 256M --pids 64` 實際產生的（節錄；`ns` 一行一條）：

```json
{
  "description": "pack of host, hello, hello-alt, hider",
  "env": {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp", "AOS_PACK": "/.aos/pack"},
  "locks": {"cgroup": {"cpu.max": "20000 100000", "memory.max": "268435456", "memory.swap.max": "0", "pids.max": "64"}},
  "net": "none",
  "ns": [
    {"type": "symlink", "target": "usr/bin", "dst": "/bin"},
    {"type": "overlay", "lower": [".../layers/hider/etc", ".../layers/hello-alt/etc", ".../layers/hello/etc", "/etc"], "dst": "/etc"},
    {"type": "symlink", "target": "usr/lib", "dst": "/lib"},
    {"type": "bind", "src": "/opt", "dst": "/opt"},
    {"type": "overlay", "lower": [".../layers/hello/usr", "/usr"], "dst": "/usr"},
    {"type": "bind", "src": "/var", "dst": "/var"},
    {"type": "proc", "dst": "/proc"},
    {"type": "dev", "dst": "/dev"},
    {"type": "tmpfs", "dst": "/tmp", "size": "64m"},
    {"type": "bind", "src": "OUT/aos/hide-file", "dst": "/etc/hostname"},
    {"type": "bind", "src": "OUT/aos/hide-dir", "dst": "/usr/share/doc"},
    {"type": "bind", "src": "OUT/aos", "dst": "/.aos/pack"},
    {"type": "bind", "src": ".../layers/hello/.aos", "dst": "/.aos/layers/hello"},
    {"type": "bind", "src": ".../layers/hello-alt/.aos", "dst": "/.aos/layers/hello-alt"},
    {"type": "bind", "src": ".../layers/hider/.aos", "dst": "/.aos/layers/hider"}
  ]
}
```

`OUT/aos/`（在 proc 裡是 `/.aos/pack`）：`limits/`（上限，見下）、`description`、`layers`（一行一層：`名 種類 來源 位置`，種類 `base`／`static`／`live`／`rw`；外層 pack 的子層也列，另外每個合進來的外層 pack 一行 `- pack 夾 -`）、`build.json`（給之後的 `--pack` 讀的紀錄，見「pack 套 pack」）、`winners`（`路徑 贏的 over 輸的,…`）、`hidden`（`路徑 做法 哪層`）、`notes`、`layer-descriptions`、`hide-file`、`hide-dir`、`decl/aos/pack`（空檔）；有 child 經 `pack run --in` 跑著時另有 `.children/`（每個 child 自己那份 `aos/` 的複本，跑完刪）。

資源：`--cpu 20%` → `cpu.max` `20000 100000`；`--mem 512M` → `memory.max`（位元組）加 `memory.swap.max` `0`；`--pids 64` → `pids.max`；`--cg 檔=值` 照原樣放。

### 上限寫在哪：`OUT/aos/limits/`（proc 裡是 `/.aos/pack/limits/`，11-29 晚加）

讓裡面的程式讀得到自己的上限（proc 裡沒有 `/sys`、看不到 `pack.json`）。`--in` 起的 child 讀 `/.aos/pack/limits/` 是自己的（`--inside` build 時跟 PARENT 合過、取緊的），PARENT 的在 `/.aos/parent/limits/`（11-29 加，見「在另一隻 pack 的包裡起」）。照 `.aos` 的慣例：一個值一個檔、檔尾換行、**檔在＝有設，沒設就沒有那個檔**。寫的是**生效的值**（有 `--pack` 時是合過、取緊的那份，跟 `pack.json` 的 `locks.cgroup` 一樣）。每次 build 整個夾重寫。

```
limits/
├── cgroup/<檔名>   pack 交給 aos-daemon 的每個 cgroup 檔，值照原樣（cpu.max、memory.max、memory.swap.max、pids.max、--cg 給的）
├── cpu            cpu.max 換成 --cpu 的寫法：20%；cpu.max 是 max 就寫 max
├── mem            memory.max 換成 --mem 的寫法：能整除就用 G／M／K（268435456 → 256M），不然位元組數；max 就寫 max
├── pids           pids.max
├── net            none 或 host（一定有）
├── uid            proc 的 uid（只有 --uid 或外層 pack 給了才有）
└── tmp            /tmp 那個 tmpfs 的大小（一定有，預設 64m）
```

`test.py` 實際跑出來的（`--cpu 20% --mem 128M --pids 16 --cg memory.high=100M`；proc 裡逐檔 `cat`；右邊是同一時間主機上讀 daemon 的 `procs/<名>/cgroup/` 的值）：

| 檔 | proc 裡讀到 | daemon 設到 cgroup 的 |
|---|---|---|
| `cpu` `mem` `pids` `net` `tmp` | `20%` `128M` `16` `none` `64m` | — |
| `cgroup/cpu.max` | `20000 100000` | `20000 100000` |
| `cgroup/memory.max` | `134217728` | `134217728` |
| `cgroup/memory.swap.max` | `0` | `0` |
| `cgroup/pids.max` | `16` | `16` |
| `cgroup/memory.high` | `100M` | `104857600` |

`--cg` 給的值照原樣記（`memory.high=100M` 就是 `100M`，Linux 自己把它換成位元組），所以只有這種檔兩邊寫法不同，數值一樣。另一份 `--uid 1 --net host --cg cpu.max=max 100000`、沒給記憶體與行程數：只有 `cgroup/cpu.max`（`max 100000`）、`cpu`（`max`）、`net`（`host`）、`tmp`、`uid`（`1`）五個檔。注意：這是 pack 叫 daemon 設的值，不是 proc 實際受的全部限制（上面還有 daemon 自己那個 scope、使用者帳號的限制，proc 裡讀不到）。

## 用法（下面都是真的跑過的，輸出節錄）

```
cd proto9/experiments/pack-1129
(cd ../../cpp/aos-daemon && make)          # 要 build/bin/aos-daemon；別處的用 AOS_DAEMON_BIN 指

$ ./pack check layers/hello layers/hider layers/bad
ok layers/hello: hello layer: a hello command and a greeting
  kind: static
ok layers/hider: hider layer: hides /etc/hostname and /usr/share/doc
  kind: static
  hide: /etc/hostname /usr/share/doc
FAIL .../layers/bad: .aos/decl/aos/layer is missing (an empty file says this folder is a layer)

$ ./pack build -o /tmp/pk1129-demo/p --base / layers/hello layers/hello-alt layers/hider --cpu 20% --mem 256M --pids 64
built /tmp/pk1129-demo/p/pack.json in 0.7 ms
layers: host(base), hello(static), hello-alt(static), hider(static)
entries: 23 (bind 13, dev 1, overlay 2, proc 1, symlink 5, tmpfs 1)
winners: 1
  /etc/greeting: hello-alt wins over hello
hidden: /etc/hostname empty-file hider; /usr/share/doc empty-dir hider
cgroup: cpu.max=20000 100000, memory.max=268435456, memory.swap.max=0, pids.max=64

$ ./pack run /tmp/pk1129-demo/p -- /bin/sh -c 'hello; cat /etc/hostname; ls /usr/share/doc | wc -l; ls /.aos /.aos/layers; touch /etc/x'
hello from the hello layer: greeting from hello-alt
0
/.aos:
layers
pack

/.aos/layers:
hello
hello-alt
hider
touch: cannot touch '/etc/x': Read-only file system
pack: pack-919918 exit: code 1 (5.0 ms from start to dead)

$ ./pack build -o /tmp/pk1129-demo/x layers/hello /proc
pack: error: layer check failed:
  /proc is live (proc file system): live layers are not stacked; give it a place with --at DST=/proc
  /proc: no .aos/ folder

$ ./pack build -o /tmp/pk1129-demo/q layers/tools layers/inner-etc --pack /tmp/pk1129-demo/p --mem 1G --cpu 50%
built /tmp/pk1129-demo/q/pack.json in 1.0 ms
layers: host(base, from p), hello(static, from p), hello-alt(static, from p), hider(static, from p), tools(static), inner-etc(static)
entries: 26 (bind 16, dev 1, overlay 2, proc 1, symlink 5, tmpfs 1)
winners: 1
  /etc/greeting: inner-etc wins over hello-alt, hello
hidden: /etc/hostname empty-file hider; /usr/share/doc empty-dir hider
cgroup: cpu.max=20000 100000, memory.max=268435456, memory.swap.max=0, pids.max=64
note: cgroup cpu.max: kept the outer pack's 20000 100000 (tighter than 50000 100000)
note: cgroup memory.max: kept the outer pack's 268435456 (tighter than 1073741824)

$ ./pack run /tmp/pk1129-demo/q -v -- /bin/sh -c 'hello; cat /etc/hider-note /etc/inner-note; printf "hostname=[%s]\n" "$(cat /etc/hostname)"; /aostools/bin/hi; ls /.aos/layers; cat /.aos/pack/winners'
hello from the hello layer: greeting from inner-etc
the hider layer was here
the inner-etc layer was here
hostname=[]
hi from the tools layer
hello
hello-alt
hider
inner-etc
tools
/etc/greeting inner-etc over hello-alt,hello
pack: pack-1179736 exit: code 0 (4.7 ms from start to dead)

$ ./pack show /tmp/pk1129-demo/p          # 天空表一行一條（daemon 的寫法，symlink 也列），加 cgroup、layers、winners、hidden、notes
```

活子層（`test.py` 裡做的，路徑換成自己的）：

```
./pack build -o OUT --base / --at /live/fuse=/tmp/.../fusemnt          # FUSE 夾
./pack build -o OUT --base / --at /live/proc=/tmp/.../liveproc         # 活行程顧的夾
./pack build -o OUT --base / layers/hello --rw /work=/home/me/work     # 可寫的地方
```

留主機的 `/run`、只遮 `/run/user/<uid>`（mini 的 `aos/base` mask 遮的那個；11-29 晚加 `--hide`；暫存夾名字縮短了、mountinfo 節錄）：

```
$ ./pack build -o /tmp/pk1129-man/p --base / --at /run=/run --hide '/run/user/{uid}' --mem 256M --cpu 20% --pids 64
hidden: /run/user/1000 empty-dir --hide (--at /run)
cgroup: cpu.max=20000 100000, memory.max=268435456, memory.swap.max=0, pids.max=64
note: --at /run=/run has no .aos/ (taken as is)
$ grep run /tmp/pk1129-man/p/pack.json
    {"type": "bind", "src": "/run", "dst": "/run"},
    {"type": "bind", "src": "/tmp/pk1129-man/p/aos/hide-dir", "dst": "/run/user/1000"},
$ ./pack run /tmp/pk1129-man/p -- /bin/sh -c 'ls -A /run | wc -l; ls -A /run/user/1000 | wc -l; touch /run/user/1000/x; XDG_RUNTIME_DIR=/run/user/1000 busctl --user list; grep " /run" /proc/self/mountinfo; cat /.aos/pack/limits/mem'
38
0
touch: cannot touch '/run/user/1000/x': Read-only file system
Failed to connect to user scope bus via local transport: No such file or directory
782 820 0:25 / /run ro,nosuid,nodev,relatime - tmpfs run rw,mode=755,inode64
783 782 0:33 / /run/credentials/systemd-journald.service ro,… - tmpfs none …
784 782 0:54 / /run/user/1000 ro,nosuid,nodev,relatime - tmpfs tmpfs rw,…,uid=1000,gid=1001,inode64
785 784 0:63 / /run/user/1000/doc ro,nosuid,nodev,relatime - fuse.portal portal rw,…
786 784 0:34 /pk1129-man/p/aos/hide-dir /run/user/1000 ro,nosuid,nodev,noatime - tmpfs tmpfs rw,inode64
256M
```

daemon 那邊什麼都不用改：`/run` 的 bind 本來就連底下的掛載（`/run/user/1000` 那個 tmpfs、裡面的 `doc` FUSE）一起帶（`open_tree` 加 `AT_RECURSIVE`），遮蔽那條的掛載點 `mkpoint` 看到夾已經在就直接用（唯讀的地方也行），再蓋上去。proc 的能力全清，拆不掉上面那層。系統 D-Bus（`/run/dbus/system_bus_socket`）照樣看得到，跟 mini 一樣（mini 的 mask 也只遮 session 那個）。

`pack run OUT [--name N] [--cwd D] [--timeout S] [--reuse] [-v] -- CMD...`：每次起一個私用的、沒有 init 的 aos-daemon（daemon 設定檔只有 `{"cgroup": "auto"}`，經 `systemd-run --user --scope` 拿 cgroup，上限才真的生效），寫出完整設定（pack＋`name`、`argv`、`cwd`、暫存夾裡的 `stdout`／`stderr` 檔），`ctl` 寫 `start`，等 `procs/<名>/state` 變 `dead`，印它的 stdout／stderr，`forget -k`，對自己起的那個 PID 送 SIGTERM 收掉 daemon，刪暫存夾；退出碼＝那隻的（被訊號殺是 128＋N）。`--reuse` 改用 `$AOS_ROOT` 指的現成 daemon（不收它）。

## 測試：`python3 test.py`

（11-30：180 項全過、`--sec` 101 項，見〈裡外同一個樣子〉〈測試〉。下面是 11-29 的。）100 項全過（11-29 傍晚加 17 項安全審查的、再審後補 3 項 M-a／L-b，再審 `6222fafab` 之後補 5 項 H-1／M-1／L-2，第二次再審 `6a16440d6` 之後補 8 項 F-1／F-2／L-b／L-c／L-e／L-1，見〈安全審查修了什麼〉；`python3 test.py --sec` 只跑這 33 項加殘留檢查）；之前 92 項、87 項、84 項；以前是 67 項全過（`results/test.json`；11-29 第 4 題甲加 3 項：`--net proc:NAME`；11-29 晚加了 8 項：`--hide` 在 `/run` 底下 4 項、`limits/` 4 項；之後加 11 項：在另一隻 pack 的包裡起，見那一節；再之後 child 讀得到自己的 `/.aos/pack`：原本「看到的是 PARENT 的」那項換成 5 項、另加 uid 1 的 PARENT 1 項、PARENT 不是那個 pack 時拒 1 項，共＋6）。跑前跑後各做一次殘留檢查：`pgrep -u 1000 -f pk1129`（只讀）、`/proc/self/mountinfo` 裡有 `pk1129` 的行（含 FUSE 的 `fsname`）、`user@1000.service/*/aos-daemon-*.scope`、`/tmp/pk1129*`；兩次都是 0、0、0、0。

| 項目 | 結果 |
|---|---|
| `check`：範例層過、`bad` 擋下、FUSE 夾放位置參數被拒並提示 `--at`（附 `.aos/at` 的 `/live/fuse`） | 過 |
| **1 一般夾**（`--base /` ＋ hello）：`hello` 跑得起來、讀得到 `/etc/greeting`、主機的 `/usr/bin/python3` 在 | 過 |
| 撞名：build 印 `/etc/greeting: hello-alt wins over hello`、寫進 `aos/winners`、proc 看到的是 hello-alt 的 | 過 |
| **2 帶遮蔽清單**（＋hider）：`/etc/hostname` 是空的（主機是 `nien`）、`/usr/share/doc` 0 個（主機 295 個）、其他合併內容還在、遮的夾也是唯讀 | 過 |
| `.aos`：`/.aos` 只有 `layers`、`pack`；`/.aos/layers/hello`、`hider` 讀得到各自的 `.aos` | 過 |
| 合併結果唯讀（`/etc`、`/usr/local/bin`、`/` 三處寫入都 `Read-only file system`）；`--rw /work=…` 寫得進去、落在主機那個夾 | 過 |
| **3 FUSE 夾 `--at`**（uid 0 的 proc）：`/counter` 兩次讀不同（`count 3…`、`count 4…`）、`.aos` 在 `/.aos/layers/fusemnt` | 過 |
| FUSE 夾，uid 1 的 proc（`--uid 1`）：`Permission denied`（沒有 `allow_other`，跟 11-29 早上的實測一樣） | 照預期 |
| **4 活行程夾 `--at`**：`status` 0.7 秒後變了、從 proc 裡連 `/live/proc/sock` 拿到 `liveproc pid … answer 1`；uid 1 的 proc 也行 | 過 |
| **`--at /run=/run --hide /run/user/{uid}`**：build 印 `/run/user/1000 empty-dir --hide (--at /run)`，那條排在 `/run` 那條後面；proc 裡 `/run` 有主機的 38 個名字，`/run/user/1000` 0 個、`touch` 是 `Read-only file system`、`/run/user/1000/bus` 不在、`connect` 回 `No such file or directory`（主機上那個 socket 在） | 過 |
| `--hide` 跟著 `--pack` 帶過去：記在 `build.json` 的 `hide`（`/run/user/{uid}`、`from` 外層），裡面那包 build 時一樣遮 | 過 |
| **`limits/`**：proc 裡 `/.aos/pack/limits/cgroup/` 的 `cpu.max`、`memory.max`、`memory.swap.max`、`pids.max` 跟 daemon 設進 `procs/<名>/cgroup/` 的一字不差，`memory.high` 寫法不同、數值一樣（`100M`／`104857600`），檔名剛好那五個；`cpu 20%`、`mem 128M`、`pids 16`、`net none`、`tmp 64m`、沒有 `uid` | 過 |
| `limits/`：`--uid 1 --net host --cg cpu.max=max 100000` → 只有 `cgroup/cpu.max`、`cpu`（`max`）、`net`（`host`）、`tmp`、`uid`（`1`） | 過 |
| `limits/` 跟 `--pack`：裡面那包讀到合過的 `512M,20%,64,536870912,300M` | 過 |
| cgroup：`procs/<名>/cgroup/` 讀到 `cpu.max 20000 100000`、`memory.max 134217728`、`memory.swap.max 0`、`pids.max 16`、`memory.high 104857600`；`pids.max 16` 時 fork 了 15 個之後 `Resource temporarily unavailable`；`memory.max 128M` 配 400 MB 被 `SIGKILL` | 過 |
| build 時 pack 套 pack（見下）：外層（`--base /`＋hello＋hider＋活行程夾 `--at`）套進 tools＋inner-etc——一條 `/etc` overlay 四個 lower（inner-etc、hider、hello、主機）；外層的 `/etc/hider-note` 與這次的 `/etc/inner-note` 都在；`/etc/greeting` 是 inner-etc 的、build 印 `/etc/greeting: inner-etc wins over hello`；`/etc/hostname`、`/usr/share/doc` 還是遮著；`/live/proc/status` 還在；`env` 照鍵蓋；cgroup 取緊的；`/.aos/layers` 列出外層與這次的全部、沒有 `/.aos/outer` | 過 |
| 三層套（C＝`--base /`＋hello、B＝hider `--pack C`、A＝inner-etc `--pack B`）：A 的 `aos/layers` 攤平成 host、hello、hider、inner-etc，合併、遮蔽、C 的 `pids.max 32` 都還在 | 過 |
| 外層遮的路徑、內層的子層也有（暫時做一個帶 `/etc/hostname` 的子層）：照樣遮掉、build 印一行 `note` | 過 |
| 同一個子層外層、內層都有（hider 套進有 hider 的 pack）：只算一次、跑得起來 | 過 |
| 沒有 `aos/build.json` 的舊 pack 當 `--pack`：退出 2、訊息說要重新 build | 過 |
| 跑的時候疊（proc 裡再 `pack run`，見下） | 照預期失敗，原因記下 |
| `pack run` 命令列：輸出照印、退出碼 7 照傳、私用 daemon 收掉 | 過 |
| 在另一隻 pack 的包裡起（`--inside`、`--in`，見下）：child pack 只有自己的 3 條；`--in par` 跑得起來、cgroup 在 `p-par-N/p-kid-M/self`、兩個遮蔽在 PARENT 的天空裡生效、`--rw /work/sub=/work/sub`（原地釘住）落在主機、舊寫法 `--rw /out=/work/sub` 在 `build --inside` 就拒（訊息講 daemon 的規則與原地的寫法）、手改成舊寫法的 child `pack.json` 在 `run --in` 由工具先拒（不是 daemon 的 `ConfigBad`）、child 的 `pids.max 8`（生了 7 個）、沒有自己上限的 child 被 PARENT 的 40 管住（生了 38 個）；child 的 `/.aos/pack/limits/pids` 是 `8`、`/.aos/parent/limits/pids` 是 `40`、`AOS_PACK_PARENT=/.aos/parent`、`/.aos` 是 `layers`、`pack`、`parent`；往 `/.aos/pack`、`/.aos/parent` 寫 5 次都 `Read-only file system`、那裡每個掛載都 `ro`；`/.aos/parent/.children` 是空的；跑完 PARENT 的 `aos/.children` 不在；uid 1 的 PARENT 裡 uid 1 的 child 讀到自己的 5、PARENT 的 30；五種拒（多的一種：child pack 是 `--inside` 別的 pack 做的、PARENT 不是從那個 pack 起的）；量了起的代價；殺 PARENT 時 child 跟著走、`pack run` PARENT 那支回來 | 過 |

## 在另一隻 pack 的包裡起（`--inside`、`--in`；11-29，使用者第 5 題甲）

> **第三次審查（11-29，fable 只讀 `b99e666f4`）：沒有高風險。** `start -in` 與 `net {proc}` 沒有中、高風險；剩下的 `ctl mount`／`umount` M1～M3（今天以前就有的程式）已在 `d236481f1` 修掉並審過（沒有高風險）；當時列的是：M1（中，uid 0 的 proc 可以趁 `ctl mount` 暫時拿掉根的唯讀時一直開著寫入，讓根恢復唯讀失敗、從此可寫，`spawn.cpp:1364` 沒檢查回傳）、M2（中，`ctl umount` 的路徑中段會跟著 proc 放的 symlink，卸到別的掛載）、M3（低～中，`ctl mount` 建掛載點時用 daemon 的權限跟著 proc 的 symlink 建空夾／空檔）、L1～L3（低）。都要管理者下 `ctl mount`／`umount` 才會觸發。細節：[thinking pack實驗-1129 第 14.3 節](../../../proto8/thinking/2026-11/29/pack實驗-1129.md#143-第三次審查fable只讀-b99e666f4沒有高風險)。下面是第二次審查那一輪改了哪些（N1～N5，已過第三次審查）。

> 第二次審查（11-29，審 2b1631ab6）的 N1～N5 這一輪改了哪些（改完的程式過了第三次審查）：N1（高，PARENT 開自己的 user namespace 再 `chroot`，daemon 照 `/proc/<pid>/root` 把那裡當它的根）的前提已經被 a299b44a5 擋住（PARENT 的主行程離開 daemon 的 user namespace 就不起；測試在 a299b44a5 上就拒、在 2b1631ab6 上只開 user namespace 的那隻照起），這一輪再加：不用 `/proc/<pid>/root`、對根是 daemon 給 PARENT 組的那塊（tmpfs、唯讀、掛載 id 一樣）、根上的掛載不經 symlink 開並對掛載 id、抄 PARENT 的根最多 4096 個條目；N2（中，`ctl mount` 同樣照 `/proc/<pid>/root`）同樣改；N3（低，`stdout`／`stderr` 是 PARENT 放的 FIFO 會卡 10 秒）改成先看過是一般的檔才開；N4（低，child 的掛載點跟著 PARENT 放的 symlink、用 daemon 的權限建）改成不准經過 symlink、在 PARENT 的掛載上用 PARENT 的 uid 建；N5（小事）`setfsgid` 也查、child 進的 network namespace 要是 PARENT 起動時那份。細節：[aos-daemon 的 README](../../cpp/aos-daemon/README.md)「在另一隻的包裡起」、[thinking pack實驗-1129 第 14.2 節](../../../proto8/thinking/2026-11/29/pack實驗-1129.md#142-第二次審查fable只讀-2b1631ab6一個新的高風險)。

> **第一次審查（11-29）的 6 條**（aos-daemon 那邊：child 的天空改成進 PARENT 的 mount namespace、照它真的掛載樹複製，不再照路徑字串重放；child 給的路徑在 PARENT 裡開、一段 symlink 都不准經過、用 PARENT 的 uid 算權限）：PARENT 放 symlink、改資料夾名字、靠掛載先後，都拿不到 PARENT 自己沒有的了。跟著改的一樣：child 的 `stdout`、`stderr` 現在也是 PARENT 天空裡的路徑，`pack run --in` 把它們放在 PARENT 的 `/tmp/.pack-<名>.out`／`.err`、從外面經 `/proc/<PARENT 的 PID>/root` 讀（PARENT 看得到、改得到這兩個檔）（11-29 傍晚改：檔名加亂數 `/tmp/.pack-<名>-<亂數>.out`，用 openat2 從 PARENT 的根開、一段 symlink 都不跟、`O_EXCL` 新建，讀回用同一個開著的檔，見〈安全審查修了什麼〉H2）。留下的限制（Landlock ABI 小於 6 時 abstract socket 兩邊互通；child 沒自己的 `memory.max` 時能把整包推到 OOM）與細節見 [aos-daemon 的 README](../../cpp/aos-daemon/README.md)「在另一隻的包裡起」、[thinking pack實驗-1129 第 14 節](../../../proto8/thinking/2026-11/29/pack實驗-1129.md#14-第-1-題甲start--in做完與審查結果)。

aos-daemon 加了 `start -in PARENT CONFIG`（見 [aos-daemon 的 README](../../cpp/aos-daemon/README.md)「在另一隻的包裡起」）：child 的 cgroup 開在 PARENT 的夾底下、天空是 PARENT 那棵掛載樹的複本再加 child 自己的條目（**路徑是 PARENT 天空裡的**）、PARENT 是 `net none` 時進同一份 network namespace、先上 PARENT 的 seccomp、PARENT 死了 child 跟著走。pack 這邊接上兩樣：

- **`pack build -o OUT --inside PARENTPACK …`**：做一份「只收窄」的 child pack。最簡單的做法【擬】：**不收子層**（位置參數、`--base`、`--at`、`--pack`、`--tmp-size` 都拒：天空已經是 PARENT 的，daemon 會複製過來），只收這幾樣，路徑都照 PARENT 的天空寫：
  - `--hide PATH`：照 PARENT 的 `pack.json` 查那個路徑是什麼（蓋在上面最深的那條：bind 看主機的來源、overlay 從上層往下找、`/proc` 看主機的、`/dev` 看 daemon 放的那幾個；PARENT 的 tmpfs 在 child 裡本來就是空的，記 `absent`），是夾就綁 **PARENT 的 `/.aos/pack/hide-dir`**、是檔就綁 `/.aos/pack/hide-file`（主機上的那兩個不在 PARENT 的天空裡，綁不到）；落在自己的 `--rw` 位置底下的到那個來源查。
  - `--rw DST=SRC`：SRC 要在 PARENT 一條可寫的 bind 底下（不然 build 就拒）。**SRC 在那條可寫 bind 的夾裡面（不是整個夾）時，DST 要跟 SRC 一樣**（`--rw /work/sub=/work/sub`：同一個夾在原地再綁一次，變成掛載點，proc 改不了它的名）；`--rw /out=/work/sub` 這種放到別處的拒。原因與出處見下面〈child 的可寫來源不能放到別處（跟 daemon 的【擬】）〉。整個夾換個地方（`--rw /c=/work`）可以（同一個夾兩次不算巢狀）。
  - `--cpu`、`--mem`、`--pids`、`--cg`：寫在 child 自己的夾上；PARENT 的上限在上一層照樣管（兩層都算）。`aos/limits/` 寫兩邊合過、取緊的值。
  - `--uid`（要跟 PARENT 一樣，或 PARENT 是 uid 0）、`--net none`（PARENT 是 `host` 時才有意義；PARENT 是 `none` 時寫 `host` 就拒）、`--env`（接在 PARENT 的 `env` 後面）、`--desc`。
  - `pack.json` 多一個鍵 `inside`（PARENT pack 夾的絕對路徑；`run` 交給 daemon 前拿掉）。這種 pack 不能當別人的 `--pack`。
- **`pack run OUT --reuse --in NAME -- CMD`**：在 `$AOS_ROOT` 那份 daemon 裡跑著的 proc NAME 的包裡起（`ctl start -in NAME …`）。一定要 `--reuse`（PARENT 要已經在那份 daemon 裡跑）；`--inside` 做的 pack 只能用 `--in` 跑，`--in` 也只收這種 pack（一般 pack 的路徑是主機的，換不過去）。
- **child 的 `/.aos/pack` 是它自己的，PARENT 的在 `/.aos/parent`**（11-29 加【擬】，daemon 沒改）。難處：child 自己的 `OUT/aos/` 在主機上，而 `start -in` 的 bind 來源只能是 PARENT 天空裡、落在 PARENT 某條 bind 上的路徑（落在 PARENT 的根、tmpfs、`proc`、`dev`、overlay 上的都 `ConfigBad`；見 aos-daemon README「在另一隻的包裡起」），主機的夾綁不進去。做法：PARENT 的 `/.aos/pack` 本來就是一條 bind（主機的 `PARENTOUT/aos/`，唯讀），bind 看到的是那個夾現在的內容，所以 `pack run --in` 每次：
  1. 在**主機上**把 child 的 `OUT/aos/` 整個抄到 `PARENTOUT/aos/.children/<名>-XXXXXXXX/`（夾改 0755、檔 0644，因為 daemon 用 PARENT 的 uid 開來源，uid 1 的 PARENT 也要讀得到）。抄和刪都經資料夾的 fd（M-a）：`PARENTOUT/aos` 開一次（`O_NOFOLLOW`，是 symlink 就拒），`.children` 對著它建、開（`O_NOFOLLOW`，要是這個使用者的），那個夾用隨機名對著 `.children` 的 fd 建，檔一個一個用 `O_CREAT|O_EXCL|O_NOFOLLOW` 建，刪用 `rmtree(dir_fd=…)`；中途有人把 `.children` 換成 symlink，工具也不會跟過去。**PARENT 包的 OUT 不能在 PARENT 自己的 `--rw` 夾底下**（`--rw` 夾也不能在 OUT 底下）：看的是 daemon 記的、跑著那隻 PARENT 真的有的可寫掛載（`$AOS_ROOT/procs/<NAME>/ns.json` 裡 `"rw": true` 那幾條的 `real`；PARENT 改不到，`PARENTOUT/pack.json` 它可能改得到，所以不看那份；事後 `ctl mount` 加的、`--rw` 來源是 symlink 的也算進去），`PARENTOUT` 照真的路徑一段一段開、不跟 symlink，比路徑也比裝置號＋inode（同一個夾 bind 到別處、路徑不同也抓得到），重疊就拒（`OUT must not be under, or hold, a --rw source of the parent`）；**child 自己的 OUT 也照同一條查**（在 PARENT 寫得到的地方就拒；`build --inside` 先照 PARENT 的 `pack.json` 擋一次）；PARENT 包自己是 `--inside` 做的也拒。child 的 `aos/` 抄過去有上限：一個檔 64 KiB、全部 256 個名字、1 MiB、8 層夾，超過就拒。不經 `/proc/<PID>/root` 寫，只用它**對一次**：`/proc/<PARENT 的 PID>/root` 開成根 fd，從那裡用 openat2（不跟 symlink、不出根）開 `/.aos/pack/.children/<那個夾>`，看 PARENT 看到的是不是同一個夾（裝置號＋inode 一樣），不是就拒（`was it started from pack …?`，例：child pack 是 `--inside` 別的 pack 做的），抄的刪掉。
  2. child 的設定**最前面**多三條（都唯讀，接著才是 child pack 自己的條目；`pack.json` 裡沒有，`pack show` 看不到）：PARENT 的 `/.aos/pack` → `/.aos/parent`；PARENT 的 `/.aos/pack/hide-dir` → `/.aos/parent/.children`（別的同時在跑的 child 的那份看不到）；`/.aos/pack/.children/<那個夾>` → `/.aos/pack`。`env` 多一個 `AOS_PACK_PARENT=/.aos/parent`（`AOS_PACK` 照舊是 `/.aos/pack`，現在指的是自己的）。
  3. 跑完（不管成功、失敗、逾時）刪掉那個夾，`.children` 空了也刪。`pack run` 那支被 `kill -9` 時會留下，要自己刪（PARENT 重 build 不會清，因為可能還有 child 在用）。
  - 誰寫得到：child 不行（兩邊都是唯讀 bind，`touch`、`echo >`、`mkdir` 都 `Read-only file system`）；**PARENT 也不行**（那份在它唯讀的 `/.aos/pack` 底下；比原本想的放在 PARENT 的 `--rw` 夾好，也不用 PARENT 有 `--rw`）；**PARENT 讀得到**（它的 `/.aos/pack/.children/` 列出正在跑的每個 child 的那份，內容是 child 的上限、遮了什麼、說明）——PARENT 本來就比 child 大、child 的天空它都看得到，算可以。主機上跑 `pack` 的那個使用者改得到（本來就改得到 child 的 `OUT/`）。
  - 用 Python 呼叫 `run_in(…, inside=NAME)` 時要給 `pack_dir=child 的 OUT` 才會這樣做；不給就照舊（child 看到 PARENT 的 `/.aos/pack`、沒有 `/.aos/parent`）。命令列一定給。
  - 順手修的：uid 1 的 PARENT 以前 `--in` 起不來（`StartFailed stdout /tmp/.pack-<名>.out in <PARENT>'s ns: open for writing: Permission denied`：工具從外面先建好這兩個檔，擁有者是 daemon 裡的 0、0644，daemon 用 PARENT 的 uid 1 開寫不進去）；現在建好後改 0666（在 PARENT 自己的 `/tmp`，PARENT 本來就看得到、改得到）。

```
export AOS_ROOT=/proc/<PID>/cwd                       # 一份已經起好的 daemon
./pack build -o /tmp/par --base / layers/hello layers/hider --pids 40 --rw /work=$HOME/work
./pack run /tmp/par --reuse --name par -- /usr/bin/sleep 600 &
./pack build -o /tmp/kid --inside /tmp/par --pids 8 --hide /etc/greeting --hide /work/secret --rw /work/sub=/work/sub
./pack run /tmp/kid --reuse --in par --name kid -- /bin/sh -c 'cat /proc/self/cgroup; hello; echo w > /work/sub/w'
```

`test.py` 實際跑出來的（節錄）：`/tmp/kid/pack.json` 的 `ns` 只有三條（`/work/sub` → `/work/sub` 可寫、`/.aos/pack/hide-file` → `/etc/greeting`、→ `/work/secret`）；child 裡 `/proc/self/cgroup` 是 `…/aos-daemon-<PID>.scope/p-par-20/p-kid-21/self`、`hello` 印 `hello from the hello layer: `（greeting 遮掉了）、`/work/secret` 空、`/work/sub/f` 讀得到、寫 `/work/sub/w` 落在主機的 `work/sub/w`、fork 到第 8 個被擋（生了 7 個）；另一個沒有自己上限的 child 被 PARENT 的 `pids.max 40` 管住（生了 38 個：PARENT 的 `sleep` 與 child 自己各佔 1）；`kill par KILL` 後 child 的行程不見、背景那支 `pack run par` 回來。child 裡：`own=8 parent=40 env=/.aos/parent`（`/.aos/pack/limits/pids`、`/.aos/parent/limits/pids`、`$AOS_PACK_PARENT`）、`/.aos/pack/description` 是 `pack inside par`、`/.aos/parent/description` 是 `pack of host, hello, hider`、`ls -A /.aos` 是 `layers pack parent`、`/.aos/parent/.children` 0 個；`/proc/self/mountinfo` 裡 `/.aos/pack`（兩行：PARENT 那條的複本、上面蓋的自己那份）、`/.aos/parent`、`/.aos/parent/.children` 都是 `ro,nosuid,nodev,noatime`。

**多花多少**（家機、同一份 daemon、同一片天空＝PARENT 的 pack、`/bin/true`、start→dead、N＝20 的中位數；`results/test.json` 的 `inside_cost_ms`）：最上層起 **2.41 ms**、在包裡起 **2.20 ms**（另兩次 2.31／2.16、2.33／2.25）。**在包裡起沒有比較慢，還快約 0.1～0.2 ms**：最上層 `net none` 每次要開一份 network namespace、打開 lo，在包裡是進 PARENT 那一份。另外量了一次 N＝30（`net none` 2.28、`net host` 2.14、在包裡 2.14 ms）：扣掉開 network namespace 那段，`start -in` 多做的（換路徑、多建一個 `self/` 夾、開 controller）量不出來。**加了自己的 `/.aos/pack` 之後**（child 多三條 bind）重量兩次：最上層 2.38／2.42 ms、在包裡 2.54／2.48 ms，變成慢約 0.1 ms；整個 `run_in`（含在主機上抄 child 的 `aos/`、跑完刪掉）中位數最上層 2.65 ms、在包裡 3.10 ms（`inside_cost_ms` 的 `*_wall_median`），抄與刪約 0.4 ms。

### child 的可寫來源不能放到別處（跟 daemon 的【擬】，11-29 晚）

aos-daemon 加了一條規則「可寫的來源不能一個在另一個裡面」（`11e3f452f`，**main 加的【擬】，可以單獨撤**；見 [aos-daemon 的 README](../../cpp/aos-daemon/README.md) 可寫來源巢狀那節）。`start -in` 的 child 也管：child 的 `--rw` 來源在 PARENT 可寫 bind 的夾裡面、卻掛到別處（`--rw /out=/work/sub`），daemon 回 `ConfigBad writable bind at /out: its source /work/sub is inside the folder of the writable mount at /work (writable sources may not be nested)…`。原因：child 經自己那份 `/work` 能把 `sub` 連同掛在別處的那份、和裡面的蓋子一起改名搬走。掛在它本來就出現的地方（`--rw /work/sub=/work/sub`）可以：同一個夾在原地看兩次，那裡變成掛載點，改名會 `EBUSY`。

工具這邊照同一條先查（`child_nest_problems`），讓你在組的時候就看到、不用等到起的時候：

- `build --inside`：child 每條 `--rw DST=SRC`，SRC 嚴格在 PARENT 某條可寫 bind 的夾裡面時，DST 要等於 SRC；SRC 在 child 自己先掛的另一條 `--rw` 的來源裡面時，DST 要是它在那條裡出現的位置（`--rw /w/x=/w/x --rw /w/x/y=/w/x/y` 可以；`--rw /c=/w --rw /w/x=/w/x` 拒，daemon 也拒，量過）；SRC 包住 PARENT 或自己另一條可寫來源的夾也拒（daemon 那邊有一個例外：PARENT 自己已經原地釘好巢狀的可寫 bind；工具組的 PARENT 不會有，規矩 9 不准，所以沒照做，比 daemon 嚴）。同一個夾兩次（`--rw /c=/work`、`--rw /c/a=/w --rw /c=/w`）不算。訊息照 daemon 的說法，附原地的寫法（`--rw /work/sub=/work/sub`）。
- `run --in`：同一個檢查，PARENT 那邊看 daemon 記的 `ns.json`（以前組的、手改的 child 包也在 `start -in` 之前由工具拒，什麼都沒起）。
- 規矩 10（蓋子要在第一層）對 child 自己的 `--rw` 給的「指深一層」建議，改成原地的寫法（`instead of --rw /c=/w use --rw /w/a=/w/a`），照它改就過得了這條。
- **規矩 9（最上層，主機路徑）不跟著放寬**：daemon 准 `--rw /w=H --rw /w/sub=H/sub`（原地釘住，daemon 第一層規則的建議也這樣寫），工具照舊拒（兩個 `--rw` 來源一個在另一個裡面）。理由：規矩 9 管的是「下一次 `build`／`run` 信得過的主機路徑」，釘住只在那隻 proc 活著、而且釘子還在的時候有效；兩次之間、別的包也寫得到 `H` 時、或管理者 `ctl umount` 拿掉釘子之後，`H/sub` 都改得了名或換成 symlink（`run` 前雖然會再走一次，查完到掛之間還有空窗）。要兩個可寫的地方，用不互相包含的兩個夾；規矩 10 的建議本來就寫「instead of」。child 的來源是 PARENT 天空裡的路徑、本來就是 PARENT 的東西（PARENT 寫得到），所以 child 這邊照 daemon 的釘住規則就夠，跟規矩 9 不衝突。
- **跟 daemon 綁在一起**：daemon 這條是 main 的【擬】、可以單獨撤；**撤的話，工具這個檢查（`pack` 的 `child_nest_problems` 與它在 `build_inside`、`run_in` 的兩處呼叫、`CHILD_NEST`、規矩 10 對 child 的那段建議）也要一起撤**，不然工具會拒 daemon 收的擺法。測試裡改過的幾項（`--in` 那組改用 `--rw /work/sub=/work/sub`、`--sec` 的 r2 H-1／L-2、r2 L-3、r4 L-3 改了擺法）撤了也照樣過；新加的兩項（舊寫法 `build --inside` 拒、`run --in` 拒）要一起拿掉。
- 測試：`test.py` 新加 2 項（上面兩項）；改擺法、不刪的 4 項：`--in` 那組 child 從 `--rw /out=/work/sub` 改成 `--rw /work/sub=/work/sub`（照樣測「PARENT 可寫 bind 底下的地方落在主機的夾」）；`--sec` 的 r2 H-1／L-2 從 `--rw /c/a=/w/x --rw /c=/w --hide /c/a/secret` 改成 `--rw /c/a=/w --rw /c=/w --hide /c/a/x`（照樣分得出「照最上面那條的來源找」：照 `/c` 找會是不存在的 `/w/a/x`、不會有遮蔽條目）；r2 L-3 從 `--rw /c=/w/a --hide /c/secret` 改成 `--rw /c=/w --hide /c/a`；r4 L-3 的 child 從 `--rw /c=/w/x` 改成 `--rw /w/x=/w/x`。改之前用現在的 daemon 是 153 項 10 項失敗（`--in` 那 9 項起不來，加一項殘留，見下一條）。改完用現在的 daemon：`test.py` 155 項、`--sec` 87 項全過（含殘留檢查；`test.py` 跑了三次，中間那次殘留檢查抓到一個同時在跑的 aos-daemon 測試〔`/tmp/aosd-test-…`〕的 scope、不是 pack 的，其餘 154 項過，另兩次 155 項全過；`results/test.json` 是最後那次），`intercept/` 31、`verify/` 30、`miniswap/` 27 全過。用凍結的 `~/.aos/scratch/init-1129/aos-daemon-refer`（沒有這條規則）跑 `test.py`：155 項全過——舊寫法那兩項照樣過，證的是工具自己就拒、不靠 daemon。
- 另：改之前用現在的 daemon 跑 `test.py` 時殘留檢查失敗的那個 scope（`aos-daemon-607591.scope`）不是 `test.py` 的 daemon（那次是 `aos-daemon-602357`），是同時在跑的 `--sec` 那份；單獨重現「`start -in` 被 daemon 拒」那條路（`ConfigBad` 之後 PARENT 收掉、daemon 收掉），scope 都馬上沒了，daemon 也沒留那隻 child（`forget` 回 `ProcUnknown`），工具這條路沒有留東西，沒改。

換不過去、跟原本以為的不同的：

1. ~~child 的 `/.aos/pack` 是 PARENT 的~~：11-29 做了，見上面「child 的 `/.aos/pack` 是它自己的」。還差的：(a) 只有經 `pack run --in` 起才有，管理者直接 `ctl start -in` 用 child 的 `pack.json` 起的照舊看到 PARENT 的；(b) PARENT 讀得到每個 child 的那份；(c) 要寫得進 PARENT pack 的 `OUT/aos/`（別人的 pack 不行，`cannot make the child's pack info`）；(d) PARENT 起動之後 `PARENTOUT/aos/` 被刪掉重建（例 `rm -rf` 再 build；平常重 build 是原地改、不換夾）就對不上，會拒；(e) 在 child 的包裡再起（孫子）工具本來就不收（`--inside` 一個 `--inside` 做的 pack 會拒：它沒有 `/.aos/pack` 那條）。要 daemon 幫忙才能更好的：daemon 收「外面的路徑」當 child 的 bind 來源（只給唯讀、只給管理者叫的 `start -in`），就不用抄、PARENT 也看不到——這是放寬 `start -in`「來源只能在 PARENT 天空裡」那條，沒做，要使用者定。
2. 只能「收窄」：child 拿得到的只有 PARENT 天空裡已經有的東西（加上新的空 tmpfs；`proc`、`dev` 要 PARENT 也有才給，11-29 審查之後）；PARENT 的唯讀處不能變可寫；PARENT 可寫的地方 child 也是可寫（要唯讀就 `--hide` 整個夾）。
3. PARENT 的 `/tmp`（tmpfs）在 child 裡是**新的一塊、空的**（daemon 分不過來內容）；要共用暫存就讓 PARENT 用 `--rw` 綁主機夾。
4. PARENT 起來之後 `ctl mount` 的變化不會跟到已經起了的 child。
5. 從 PARENT 裡面叫不了（PARENT 沒有 `ctl`）：只有外面（`--reuse`）與 init 叫得到，使用者定的。

## pack 套 pack

**build 時（`--pack 另一個OUT`，可重複）是真的合併**（第 9 題甲，【擬】）：

1. **紀錄**：每次 build 都寫 `OUT/aos/build.json`（JSON），記攤平後的：`base`（夾）與 `base_from`、`static`（靜態子層，從下到上，每層 `name`、`root`、`hide`、`from`＝最早是哪個 pack 放進來的，這次自己的是 `null`）、`at`（`name src dst from`）、`rw`（`dst src from`）、`hide`（`--hide` 給的，`path` 照寫的、`{uid}` 不換，`from`）、`packs`（合進來的外層 pack 夾，最裡面的在前）、`tmp_size`、`version`（現在 1）。`cgroup`、`env`、`net`、`uid`、`root_size` 不另記，直接讀外層的 `pack.json`。沒有 `build.json` 的舊 pack 拿來 `--pack` 會被拒（`no aos/build.json … rebuild that pack with this tool first`），不猜。
2. **順序**：`base` → 外層 pack 的靜態子層（照它記的順序；好幾個 `--pack` 照命令列順序）→ 這次的靜態子層。全部進**同一次合併**，所以同名的夾疊在同一條 overlay 裡（超過 500 層才往下一層拆），「誰贏」也會算到跨外層與這次的撞名。外層的子層這次會再查一次介面、重讀 `.aos/hide`（跟記的不同就印一行 `note`，用現在的）。
3. **套好幾層**：外層的 `build.json` 本來就是攤平的，所以 A 套 B、B 套 C 時，A 讀 B 的紀錄就拿到 C 的子層，不用遞迴去讀 C。
4. **遮蔽**：所有子層（外層的、這次的）的 `.aos/hide` 與所有 `--hide`（外層的、這次的）都在整個合併**之後**才做。所以外層遮的路徑，就算這次的子層也有，一樣遮掉（印 `note: hide /etc/hostname (from hider) also hides what shadow, a layer above it, has there`）。想讓內層的東西露出來，得換一個沒遮的外層 pack。【擬】
5. **base**：外層有、這次沒給 `--base` → 用外層的；兩邊都有又不一樣 → 用這次的，印一行 `note`；好幾個外層 pack 各有 → 後面那個的。【擬】
6. **`--at`、`--rw`**：外層的照帶過來（`--at` 的夾一樣綁到 `/.aos/layers/<名>`）；同一個 `DST` 這次的取代外層的，印一行 `note`。
7. **cgroup**：`cpu.max`、`memory.max`、`memory.swap.max`、`pids.max` 取緊的（緊的不是這次的就印 `kept the outer pack's …`）；其他 cgroup 檔這次的蓋外層的、印一行。**net**：有一邊 `none` 就 `none`。**env**：預設值 → 外層的 → 這次的 `--env`，一個鍵一個鍵蓋（蓋掉外層不同的值印一行 `note`）。**uid**：這次沒給就用外層的。**`--tmp-size`**：這次沒給就用外層的，都沒有就 `64m`。
8. **名字**：外層子層用原本的名字，這次的撞名加 `-2`；同一個夾兩邊都有只算一次（見「合併怎麼做」第 8 條）。`/.aos/layers/` 列全部子層，原本的 `/.aos/outer/…` 拿掉了（外層的條目不再原樣搬進來，沒東西可放）。

實測（`test.py`）：外層＝`--base /`＋hello＋hider＋活行程夾 `--at /live/proc`，這次＝tools＋inner-etc：`/etc` 是一條四個 lower 的 overlay（inner-etc、hider、hello、主機），`hello` 印 `greeting from inner-etc`，`/etc/hider-note`、`/etc/inner-note` 都讀得到，`/etc/hostname` 空、`/usr/share/doc` 0 個，`/live/proc/status` 在，`/aostools/bin/hi` 跑得起來。上面「用法」那個例子外層多一層 hello-alt，`/etc` 是一條五個 lower 的 overlay（路徑接起來 288 位元組；11-29 白天 daemon 還有 255 位元組上限時這裡拆成一個名字一條 `bind`、266 條，daemon 改成一層一層給之後是 26 條）。

**跑的時候疊**（pack 起的 proc 裡再跑 `pack run`；把 `proto9/` 與暫存夾用 `--at` 綁在原路徑，daemon 執行檔、pack、子層都看得到）：

| proc 的 uid | 結果 | 原因 |
|---|---|---|
| 0 | `aos-daemon: error: could not write the uid/gid maps of the daemon`，退出 2 | aos-daemon README「疊 daemon」第 1 道：對照表含上一層的 0 號要 `CAP_SETFCAP`，proc 的 caps 是 0 |
| 1 | `aos-daemon: error: make mounts slave: Operation not permitted`，退出 2 | 第 2 道：proc 在 Landlock domain 裡，Linux 不准 `mount` 一族 |

跟 README 寫的一致；沒改 daemon，所以就停在這。另外第 4 道（天空的 `/dev` 沒有 `fuse`）這次沒走到。

## 數字（家機 Ryzen 7 9800X3D 16 執行緒、Linux 6.18.63、Python 3.14；`results/bench.json`；中位數；11-29 晚 aos-daemon 改成一層一層給 lower 之後重跑，舊數字附在括號裡）

**a. build 時間**（每個合成子層 20 個小檔在 `usr/share/packbench/<i>/`，另加一個大家都有的 `usr/share/packbench/shared.txt`；N=5；「整支」含 Python 起動，「本身」是 `build` 函式自己量的；「起 true」是用這份 pack 在跑著的 daemon 裡起 `/bin/true` 到死，N=5）：

| 子層數 | `--base /` | 整支 ms | 本身 ms | 條目數 | winners | 起 true ms | 做法 |
|---|---|---|---|---|---|---|---|
| 1 | 無 | 32.1 | 0.3 | 6 | 0 | （沒有 `/bin/true`） | bind |
| 1 | 有 | 31.8 | 0.5 | 19 | 0 | 2.35 | overlay |
| 10 | 無 | 32.4 | 1.2 | 15（舊 25） | 1 | — | overlay（舊：拆到下一層） |
| 10 | 有 | 33.1 | 1.5 | 28（舊 362） | 1 | 2.65（舊 6.06） | overlay（舊：拆到下一層） |
| 100 | 無 | 40.5 | 8.9 | 105（舊 205） | 1 | — | overlay（舊：拆到下一層） |
| 100 | 有 | 42.6 | 10.8 | 118（舊 542） | 1 | 4.91（舊 8.20） | overlay（舊：拆到下一層） |

daemon 改之前，10 層就超過 255 位元組（暫存路徑每條約 33 字），都拆到下一層；加 `--base /` 時拆到 `/usr/share` 要把主機的幾百個名字各綁一條，條目 362、542，起 true 6～8 ms。改了之後 10 層、100 層都是 `/usr` 一條 overlay，條目剩 28、118（100 層那份裡有 100 條是各層的 `.aos` 綁到 `/.aos/layers/<名>`），起 true 2.65、4.91 ms。100 層的 build 本身反而慢一點（7.2 → 10.8 ms），應該是「誰贏」要把每一層整棵走一遍【估】。

**b. 起動**（daemon 已經在跑、pack＝`--base /`＋hello，19 條）：

| 量什麼 | N | 中位數 |
|---|---|---|
| `ctl` 寫 `start` 到回來（daemon 等到 exec 才回） | 20 | 1.39 ms（舊 1.17） |
| 寫 `start` 到 `/bin/true` 死（`state` 每 1 ms 看一次） | 20 | 2.53 ms（最少 2.10、最多 3.08；舊 2.31） |
| 同上，`/bin/echo x` | 20 | 2.21 ms（舊 2.09） |
| daemon 起到 `export` 那行出來、`status` 讀得到（含 `systemd-run --scope`） | 5 | 10.9 ms（這次第一個 38 ms） |
| daemon 收到 SIGTERM 到起動那一層結束（含清 cgroup） | 5 | 163.6 ms（舊 113.6） |
| `pack run OUT -- /bin/true` 整支（Python＋起 daemon＋proc＋收） | 10 | 161 ms |

**c. 開檔成本**（`lat`：照 `mini-sandbox/perf/lat.c` 的做法另寫一份，編進暫存夾、用 `--at /lat=…` 綁進去；每項先熱 50 次再量 N=5000，FUSE N=1000；單位微秒）：

| 情況 | open+read+close | stat | stat 不在的名字 |
|---|---|---|---|
| 主機直接讀子層的檔 | 0.60 | 0.21 | 0.30 |
| 一條 bind（1 層） | 0.61 | 0.18 | 0.27 |
| overlay 2 層：檔在最上／最下 | 0.92／0.92 | 0.21／0.22 | 0.15 |
| overlay 10 層：檔在最上／最下 | 0.97／0.94 | 0.22／0.22 | 0.14 |
| overlay 100 層，經 daemon（pack 一條 overlay；舊：放不進、拆成一檔一條 bind，123 條，0.61／0.61） | 0.93／0.96 | 0.22／0.22 | 0.15 |
| 參考：overlay 100 層（不經 daemon，`unshare -Urm` 裡用 `mount(2)`，選項字串上限 4 KiB） | 0.92／0.96 | 0.25／0.25 | 0.17 |
| FUSE 夾，主機直接：`counter`（direct_io）／`hello` | 5.78／3.35 | 0.22 | 0.16 |
| FUSE 夾經 `--at`：`counter`／`hello` | 6.22／3.51 | 0.41／0.21 | 0.16 |
| 活行程夾 `status`，主機直接 | 0.58 | 0.20 | 0.29 |
| 活行程夾經 `--at` | 0.61 | 0.19 | 0.28 |

overlay 開檔比 bind 多約 0.3 µs，層數 2、10、100 幾乎一樣（100 層現在經 daemon 也量到了，跟不經 daemon 的參考值一樣）、檔在上在下也一樣；stat 不在的名字 overlay 反而比較快（0.14 µs，overlay 自己的負快取）。FUSE 每次開都要問服務（3～6 µs），經不經 daemon 差不多。

**d. 記憶體與行程數**（一隻 `sleep 1` 跑著時）：起動那一層 4.8 MB、daemon 4.3 MB、proc 2.1 MB（RSS）；scope 裡 3 個行程（起動那一層、daemon、proc），scope 的 `memory.current` 3.3 MB（舊：daemon 5.0 MB、scope 4.5 MB）。mini 同樣跑一隻 `sleep`：3 個行程（`mini.py`、遮蔽 kernel 的 Python、`sleep`），RSS 合計 36 MB。

**e. user namespace 層數**（從主機對那隻的 `/proc/<PID>/ns/user` 一直做 `NS_GET_PARENT` 數到頂）：pack 起的 proc **1 層**（就是 daemon 那層；proc 不再開）、daemon 自己 1 層；mini（`--kernels t/hider`）最裡那隻 **2 層**（`--explain` 也說 `2 needed`）。主機這裡實測還能疊 33 層（每層把 0 對到上一層，第 34 次 `ENOSPC`），所以 pack 的 proc 底下剩 32 層、mini 的剩 31 層。不過 uid 0 的 pack proc 實際上連 1 層帶對照表的都開不了（`CAP_SETFCAP` 那道，見上面「跑的時候疊」），剩幾層只對 subuid 的 proc 有意義。

**f. 跟 mini 比**（同樣遮 `/etc/hostname`、`/usr/share/doc`；mini 用 `MINI_KERNELS_PATH` 指到暫存夾裡自己寫的 `t/hider.json`：`/etc/hostname` `null`、`/usr/share/doc` `tmpfs`；`--no-auto-mask`；pack＝`--base /`＋hider）：

| 量什麼 | N | mini | pack |
|---|---|---|---|
| 一次 `true` 整支（mini：`mini.py … -- true`；pack：`pack run … -- /bin/true`） | 10 | 165 ms（舊 120） | 187 ms（舊 193） |
| daemon 已經在跑時起 `/bin/true` | 10 | （沒有對應的） | 2.4 ms |
| open `/usr/lib/os-release`（主機 0.64） | 5000 | 0.64 µs | 0.70 µs（`/usr` 是一條 bind） |
| open `/etc/passwd`（主機 0.65） | 5000 | 0.65 µs | 1.06 µs（`/etc` 是 overlay `hider/etc:/etc`） |
| stat `/usr/lib/os-release`／`/etc/passwd`（主機 0.20／0.17） | 5000 | 0.18／0.17 µs | 0.20／0.22 µs |
| user namespace 層數 | — | 2 | 1 |
| 遮到了沒（`[hostname]`、doc 個數） | — | `[]`、0 | `[]`、0 |

比不公平的地方：mini 從主機的 `/` 開始、只把要遮的遮掉，其他全漏（`/home`、`/run` 都在）；pack 從空的根開始，只放 `--base /` 挑過的最上層夾，所以「同一份遮蔽」兩邊看得到的東西本來就不一樣多。一次 `true` 的整支時間，pack 多出來的主要是收 daemon（約 110～160 ms，SIGTERM 到起動那一層清完 cgroup 結束），不是起 proc。mini 每次都是新起，沒有「daemon 已在跑」的對應數字。

## 安全審查修了什麼（11-29 傍晚，等再審）

審查（只讀，審 `606bae2df` 之前的 HEAD）找到 2 高、4 中、幾個低。每一條都先寫測試、拿 `606bae2df` 的工具跑看它失敗（`PK_TEST_PACK=<舊的 pack> python3 test.py --sec`：17 項裡 16 項失敗，`--cg ../x=1` 以前就擋了），再改，現在全過；整套 `test.py` 84 項全過、殘留 0。只改 `pack`、`test.py`、`intercept/` 與這份 README（aos-daemon 的測試玩具 `toys.py` 只加註解）。

- **H1（高）外層／PARENT 包的 cgroup 鍵名能指到任何檔**：`write_limits` 照鍵名在 `limits/cgroup/` 底下開檔，鍵名寫 `../../../../家/.ssh/authorized_keys` 就以你的身分寫主機上的檔。現在 `load_pack`（`--pack`、`--inside`、`show`、`run` 都經過它）檢查 `locks.cgroup`：鍵名要像 `memory.high`（`[a-z][a-z0-9_]*` 加一段以上 `.xxx`）、不能是 `cgroup.*`，值是一行短字串或數字；`--cg` 用同一條；`write_limits` 再擋一次 `/`、`.`、`..`。測試：外層包的鍵名放 `../`，`--pack` 與 `--inside` 都退出 2、OUT 外面沒有多出檔（以前兩個檔都寫出來了）。
- **H2（高）`pack run --in` 經 `/proc/<PARENT 的 PID>/root/tmp/…` 照路徑開檔**：PARENT 在自己的 `/tmp` 放 `.pack-<名>.out` → 主機絕對路徑的 symlink，工具就清空那個主機檔（讀回時也會讀主機檔、放 FIFO 會卡住）。現在：開一次 `/proc/<PID>/root`（`O_PATH`，開完再對一次 daemon 記的 PID 與 `alive`），之後全部用 openat2（`RESOLVE_IN_ROOT|RESOLVE_NO_SYMLINKS|RESOLVE_NO_MAGICLINKS`，Python 沒有，用 ctypes 叫 437 號）從那個 fd 開：先開 PARENT 的 `/tmp`，再在裡面用 `O_CREAT|O_EXCL|O_NOFOLLOW|O_NONBLOCK` 建 `/tmp/.pack-<名>-<12 位亂數>.out`／`.err`、`fchmod 0666`；檔一直開著，跑完從同一個開著的檔讀（最多 64 MiB，多的截掉並加一行說明），刪也是從 `/tmp` 的 fd `unlinkat`。daemon 那邊本來就只開一般的檔（第二次審查 N3）。測試：PARENT 放兩個指到主機檔的 symlink 與一個 FIFO，主機檔沒動、child 照跑、輸出拿得回來（以前主機檔被清空、FIFO 那次卡到逾時）。
  - **child 讀得到自己的 pack 資料（`606bae2df` 加的）也照這樣看過**：確認「跑著的 PARENT 看得到那份」原本是 `os.stat("/proc/<PID>/root/.aos/pack/.children/…")`（會跟 symlink；只是 stat，PARENT 的 `/.aos/pack` 又是唯讀 bind，實際打不到），改成同一個 openat2 開（`O_PATH|O_DIRECTORY`）再 `fstat` 比裝置號＋inode；`PARENTOUT/aos/.children` 是 symlink 就拒。`rmtree` 的對象是工具自己 `mkdtemp` 出來的夾、名字前綴是驗過的 `--name`，沒改。stdout 檔的 0666 照舊，但現在是 `fchmod` 自己開著的檔，不經路徑。**再審之後（M-a）又改**：主機那邊的抄與刪也不再照路徑做——開 `PARENTOUT/aos` 一次（不跟 symlink），`.children` 與每個 child 的夾都經開好的夾建、開，`copy_tree_fd` 用 `O_CREAT|O_EXCL|O_NOFOLLOW` 抄、在開好的檔上設權限，刪用 `shutil.rmtree(..., dir_fd=…)`；PARENTOUT 跟父的任何可寫 bind 重疊就拒 `--in`。
- **M1（中）`--pack` 把外層包當命令列一樣信**：現在外層的 `aos/build.json` 照命令列的規矩查（`rw`、`at` 的 `DST` 要絕對、正規化、不是 `/`、不在 `/proc`、`/dev`、`/.aos` 底下；`rw` 的來源要在；`base`、`static` 的 root 要是絕對路徑；`hide` 絕對；`tmp_size` 要像大小；格式不對退出 2、不吐 traceback），命令列的 `--at`／`--rw` 也加同一條 `DST` 規矩。每次 build 有 `--pack` 就在 stderr 印一行（`-q` 也印）：`pack: outer pack <夾> gives: base /; rw /work=…; at …; net host; uid 0; root_size …; env A,B`。**外層包跟命令列一樣可信——用它就是你選擇照它跑**；工具不問、不擋合法的內容，只把它給了什麼印出來。【擬】34
- **M2（中）讀子層 `.aos/` 的檔會跟 symlink**：`description` 指到主機的一行檔，那行會抄進 `/.aos/pack/layer-descriptions`、包裡看得到；`/dev/zero` 吃光記憶體、FIFO 卡住、壞 UTF-8 吐 traceback。現在 `.aos` 本身是 symlink 就拒；`description`、`hide`、`at` 用 `O_NOFOLLOW|O_NONBLOCK` 開、`fstat` 要是一般的檔、最多 64 KiB、嚴格 UTF-8，不合就列成問題（`check` 退出 1、`build` 退出 2）；`decl/aos/layer` 是 symlink 也不算。
- **M3（中）子層在檢查與使用之間被換掉**：現在子層與 `--base` 的路徑只 `realpath` 一次、檢查、記下的就是真的路徑（`build.json`、`pack.json` 都是）；子層的根與它的 `.aos` 要是你或 root 的、group 與 others 不能寫，不然拒並印原因（`… is writable by group or others (mode 775) … (chmod go-w it)`）。**還留著的**：build 到 daemon 起 proc 之間，daemon 照 `pack.json` 裡的路徑開 bind 來源；路徑上有人換成 symlink，daemon 還是會跟。（這裡原本寫「只有你自己或 root 換得掉」，**不對**：子層、`--at`／`--rw` 來源放在同一個包的 `--rw` 夾底下時，包裡的 proc 也換得掉，見下面第二次再審的 F-1，現在 `build`、`run` 都拒；別的包的 `--rw` 蓋到這裡時，那個包裡的 proc 也換得掉，見 F-3，是規矩、工具不查。）要關掉得在 daemon 那邊用 `openat2(RESOLVE_BENEATH…)`／`open_tree` 開來源，沒改 daemon，先記下。
- **M4（中）排程器 `intercept/sched.py` 沒上限**（另一個子 agent 做，`intercept/run.py` 31 項全過，見〈攔截示範〉）：一行超過 256 位元組就斷線；名字只准 1～64 個英數與 `. _ + -`、pid 只准 1～10 位數字，不合就回 deny、不寫進 log 與 status；同一個 client pid 最多 16 條連線、全部最多 256 條（`--max-per-peer`、`--max-conns`），超過的在 accept 時回 deny 並關掉；連上 5 秒沒送 run 也關掉（`--idle`）。status 改成先寫一個隨機的新暫存檔（`O_EXCL`、不跟 symlink）再改名蓋過去，寫不了就跳過、下一拍再試，不會讓排程器死掉；socket 建出來就是 0666，不再事後照路徑 chmod。
- **低風險，修了的**：L2 開頭的 `//` 收成 `/`（`--hide`、`--at`、`.aos/hide`）；L3 外層 `static` 的名字只有點（`..`）時改叫 `layer`，不會變成 `/.aos/layers/..`；L4 `--name`、`--in` 用 `fullmatch`（以前 `$` 放得過結尾的換行，會變成第二行 ctl 指令；`--in` 以前完全沒驗、`../` 能讓工具讀 daemon 夾外的檔），暫存夾路徑有空白就拒；L5 壞掉的 `pack.json`／`build.json`（不是物件、`ns` 不是串列、`env` 值不是字串…）都是退出 2 加一行訊息。`gate.c`：`AOS_GATE_TIMEOUT` 改成 `strtod` 嚴格解析，不是正常的正數（`inf`、`nan`、`0.5x`、0 或負數）就用預設 2 秒，其他夾在 0.05～3600 秒；`fork` 前後擋住 TERM／INT／HUP／QUIT，這段時間來的訊號不會丟、會轉給真程式。
- **還剩的低風險**：排程器的 client 沒有身分檢查，在上限內一個 proc 仍能排 16 個等待名額，很多個行程合起來能把 256 條佔滿、拖慢別人（pack 的 `pids.max` 限住它能用的行程數）；Python 版啟動器 `gate.py` 的 timeout 還是舊的解析（壞值會出錯，但一樣不跑真程式）；`fork` 那段的訊號沒有測試；`--in` 讀 PARENT 的 PID 到開 `/proc/<PID>/root` 之間 PID 被重用的窗很小（開完再對一次）；`toys.py` 的假網路 proc 只給測試用（不查誰連進來、開的 netns 不收、外層沒過濾），註解寫了。

**再審 `6222fafab`（fable 只讀）之後：M-a 關掉；新找到的 H-1、M-1 與 L-1～L-3 修了、有測試、未再審。** 先寫 5 項測試，拿 `6222fafab` 的工具跑（`PK_TEST_PACK=<舊的 pack> python3 test.py --sec`）5 項都失敗，改完全過；`test.py` 92 項全過、`--sec` 25 項加殘留檢查全過，`intercept/` 31、`verify/` 30、`miniswap/` 27 全過。只改 `pack`、`test.py` 與這份 README。

- **H-1（高，以前就有）包的 OUT 在自己的 `--rw` 夾底下**：包裡的 proc 改寫 `OUT/pack.json`（多一條綁任何主機夾的可寫 bind、`net host`、`uid`、`env`、`aos/` 的內容），你下次 `pack run OUT` 就照著跑。**規矩：OUT 絕對不能是包裡寫得到的地方**——不能在任何 `--rw` 來源底下、也不能包住一個 `--rw` 來源（外層 `--pack` 帶來的 `--rw` 一樣算）。現在 `build` 碰到就拒（退出 2、不寫 `pack.json`）；`run` 起之前也查一次（以前做的、別處做的、被改過的包），查 `OUT` 與 `/.aos/pack` 來源的上一層對所有可寫 bind 來源。比法見 L-1。`build --inside` 也照 PARENT 的 `pack.json` 擋 child 的 OUT 在 PARENT 的 `--rw` 底下。測試：`build` 的 OUT 在 `--rw` 底下、經 symlink 指過去、OUT 包住 `--rw` 來源、`--pack` 外層的 `--rw` 包住 OUT，四種都拒、沒寫出 `pack.json`；`pack.json` 的 `--rw` 來源改成 OUT 本身或 OUT 的上一層，`run` 拒、沒跑（以前跑了、在 OUT 裡寫出檔）。
- **M-1（中）`--in` 的重疊檢查讀 `PARENTOUT/pack.json`**：寫得到自己 OUT 的 PARENT 把裡面的 `"rw": true` 拿掉就繞過。現在改看 daemon 記的 `procs/<NAME>/ns.json`（`"rw": true` 那幾條的 `real`，讀完再對一次 PID）；`PARENTOUT` 先 `realpath`、再從 `/` 用 openat2（`RESOLVE_NO_SYMLINKS`）開，檢查用的就是這個 fd（往上用 `..` 走、比裝置號＋inode），`aos` 也從這個 fd 開。測試：PARENT（舊式、OUT 寫得到）跑起來後把 `pack.json` 的 `rw` 拿掉，`--in` 照樣拒、沒做 `.children`（以前 child 跑了）。
- **L-1（低）只比 `realpath` 字串**：同一個夾用 bind mount 掛在別處，路徑不同。現在另外比裝置號＋inode：OUT 與它上面每一層對每個可寫來源，可寫來源與它上面每一層對 OUT。沒有測試（要 bind mount，這台不用 sudo 做不到）。
- **L-2（低）child 自己的 OUT 沒查、`copy_tree_fd` 沒上限**：child 的 OUT 在 PARENT 寫得到的地方，就照同一條拒；抄 child 的 `aos/` 一個檔最多 64 KiB、全部最多 256 個名字、1 MiB、8 層夾，超過就拒（不是截掉）、抄了一半的刪掉。測試：child OUT 在 PARENT 的 `--rw` 底下（`build --inside` 拒；搬過去的 `run --in` 拒）；child `aos/` 多一個 70 KiB 的檔、或 600 個檔，都拒，正常的 child 照跑。
- **L-3（低）刪 child 的那份前沒對身分**：建好那個夾時記下裝置號＋inode，刪之前 `lstat` 對一次，不一樣就不刪、印一行。沒有測試。
- **還留著的**：`ns.json` 讀完到抄完之間，PARENT 若有辦法叫 daemon `ctl mount`（例：它拿得到 daemon 的 ctl）加一條可寫的 bind，這次不會看到（之後的 `--in` 會）；`run` 的 H-1 檢查到 daemon 開 bind 來源之間，你自己（或 root）換掉路徑，daemon 還是照路徑開（跟 M3 留著的同一件事）。

**第二次再審 `6a16440d6`（fable 只讀）之後：F-1、F-2、F-3 與低風險 L-b、L-c、L-e 修了、有測試、未再審**（F-3 只寫成規矩）。先寫測試，拿 `6a16440d6` 的工具跑（`PK_TEST_PACK=<舊的 pack> python3 test.py --sec`），新加的 8 項有 7 項失敗（L-e 那項看的是本來就對的 `open_in_root`，舊的也過；L-1 那項舊的失敗只因為沒有新的 `under_rw`，舊的 `rw_overlap` 那兩個方向本來就抓得到；改過的 M-1 那項舊的也過，它只是把測試改準），改完全過：`test.py` 100 項全過、`--sec` 33 項加殘留檢查全過，`intercept/` 31、`verify/` 30、`miniswap/` 27 全過（殘留檢查偶爾被同時在跑的 scenario 的 `/tmp/pk1129s-*` 與它的 daemon scope 弄失敗，重跑就過）。只改 `pack`、`test.py` 與這份 README。

- **F-1（高，以前就有）綁的來源在同一個包的 `--rw` 夾底下**：例 `--rw /w=proj --rw /c=proj/cache --at /ro=proj/ro`：第一次跑時 proc 把 `/w/cache`、`/w/ro` 換成指到主機秘密夾的 symlink，第二次跑 daemon 照路徑開來源、跟著 symlink 過去，`/ro` 讀得到、`/c` 寫得到那個秘密夾。子層放在 `--rw` 夾裡（`--rw /w=proj proj/tools`）也一樣（記下的 bind 來源 `proj/tools/…` 換得掉）。現在 `build` 時，`--base`、每個子層的根、每個 `--at` 來源、每個 `--pack` 外層的夾，只要在某個 `--rw` 來源底下或就是它，就拒；一個 `--rw` 來源在另一個 `--rw` 來源底下也拒（同一個夾給兩次不算）。比法跟 H-1 一樣：`realpath` 字串，加上裝置號＋inode（那個 `--rw` 夾在不在這條路徑往上的每一層裡）。`--rw`、`--at` 的來源現在記 `realpath`，OUT 也照 `realpath` 記（`/.aos/pack` 的來源）。`run` 起之前（以前做的、被改過的包）對 `pack.json` 裡每個 bind 來源與 overlay 的 lower 查兩件事：`realpath` 還是它自己（路徑上沒有 symlink 混進來），不在任何 `--rw` 來源底下也不是它（`--rw` 之間照上面那條）。`build` 寫檔前也對做出來的 `ns` 查同一次。測試：三種 `build` 都拒、沒寫 `pack.json`；把做好的包的 `/ro` 來源改成 `--rw` 夾底下、或多加一條在 `--rw` 夾底下的 `--rw`，`run` 拒、沒跑；`--at` 來源做好後換成 symlink，`run` 拒。
- **F-2（中）OUT 經過 `--rw` 夾裡的 symlink**：`proj/packs -> store`、`pack build -o proj/packs/A --rw /w=proj`：H-1 只看 OUT 的 `realpath`（`store/A`，不在 `proj` 底下）所以放過；proc 在 `/w/evil/A/pack.json` 寫一份、把 `/w/packs` 改指 `evil`，你下次 `pack run proj/packs/A` 就跑它那份。現在把 OUT 的路徑一段一段走，碰到 symlink 就看放它的那個夾在不在 `--rw` 來源底下（或就是它），在就拒：`build` 對自己的 `--rw`、`build --inside` 對 PARENT 的 `--rw`、`run` 對包記的 `--rw`（`run` 也改成照 `realpath` 讀 `pack.json`）、`run --in` 對跑著的 PARENT 真有的可寫 bind（child 的 OUT 與 PARENTOUT 都查）。`run` 這關靠的是第一次跑時讀到的還是真的那份（它記的 `--rw` 是實話），所以第一次就擋下；你一直用真的路徑跑、之後才去走 proc 做出來的 symlink，那就是 F-3 的規矩。測試：`build` 拒、沒寫 `pack.json`；同一個包直接做在 `store/B`，經 `proj/packs/B` 跑拒、沒跑，用真的路徑跑照常。
- **F-3（中）別的包寫得到這個包**：H-1、F-1 只擋「包寫自己」；包 B 的 `--rw` 蓋到包 A 的 OUT、外層包的夾或子層，B 裡的 proc 就改得到 A。工具不記所有包（不做登記表），只寫成規矩 9：任何包的 OUT 與子層，都不能放在任何包寫得到的地方。`--pack` 外層的夾與子層對這次 `--rw` 的檢查算在 F-1 裡。
- **L-b（低）`path_ids` 對不在的路徑回了上一層的 id**（文件說回 None）：不在的 `--rw` 來源會因此誤判成重疊。現在不在就回 None；`--rw` 來源不在就直接說 `rw source missing`。測試：不在的路徑沒有自己的 id；`pack.json` 的 `--rw` 來源改成不在的夾，`run` 拒、訊息是 missing。
- **L-c（低）daemon 的 `ns.json` 裡可寫的 bind 沒有 `real` 時被跳過**：現在拒（tmpfs、proc、dev 本來就沒有 `real`，照舊不看）。測試：假的 `ns.json` 一條沒有 `real` 的可寫 bind，拒。
- **L-e（低）測試補強**：M-1 那項改成 PARENT 只寫得到自己的 OUT、寫不到 child 的 OUT，並確認拒的訊息是 PARENTOUT 那條（`its own pack folder`；以前兩條都會中，看不出是哪條擋的）；`open_in_root` 碰到路徑中間的 symlink 回 `ELOOP`；L-1 的別名補了測試：用 `unshare -Urm`（不用 sudo）在自己的 user＋mount namespace 裡把 `data/packs` bind 到 `mnt`，經 `mnt/A` 對 `data/packs`、經 `data/packs/A` 對 `mnt` 都抓得到（H-1 的 `rw_overlap` 與 F-1 的 `under_rw`）。所以上面 L-1 那條「沒有測試」現在有了。
- **L-a（低，只記下）**：同一個夾用 bind mount 掛在別處時，從別名往上走 `..` 走到的是掛載點的上層，不是原本那個夾的上層；所以 OUT 經別名給、`--rw` 是原本那個夾**更上面**的一層時，裝置號＋inode 比不到（`realpath` 字串也不同）。要比得到得看 mountinfo，沒做。
- **還留著的**：`run` 的檢查到 daemon 開來源之間仍有空窗（跟 M3、H-1 留著的同一件事，要在 daemon 那邊不跟 symlink 開來源才關得掉）；F-3 靠你守規矩；以前做的包裡 `--rw`／`--at` 來源若是經 symlink 記的，`run` 現在會拒（重新 `build` 就好）。

**第三次再審 `6f81da483`（fable 只讀）之後：N-2～N-5 併成一條規矩，與低風險 L-i、L-ii、L-iii、L-iv、L-vii 一起修了、有測試、未再審**（等第四次再審；高風險 N-1 不在這次，等使用者決定，見開頭 ⚠）。main 要的是不再一條一條補：前三輪的高風險都是同一家——工具信得過的東西（OUT、子層的根、綁的來源、外層包的夾、子層的 `.aos`、暫存夾）放在包自己的 proc 寫得到的地方，proc 就能改掉下一次 `build`／`run` 給出去的東西。現在只有一條規矩（規矩 9）和一個檢查 `trust_problems`：先列出這次信得過的每個路徑（照你給的樣子）與這個包每個可寫來源，每個路徑用 `walk_path` 一段一段走（`readlink` 一跳一跳，最多 40 跳），記下每個放著 symlink 的夾與最後的真路徑；真路徑在某個可寫來源底下、就是它、或包住它，或者放 symlink 的夾在某個可寫來源底下或就是它，就拒。比法沿用 `rw_overlap`（`realpath` 字串加裝置號＋inode，兩個方向；多一個只看「在底下」的選項）。`build`（寫任何東西之前）、`build --inside`、`run`（`pack run` 在 daemon 起之前，`run_in` 再查一次）、`run --in`（拿 daemon 記的 PARENT 可寫 bind）都呼叫它；`build` 寫檔前、`run` 前對整份 `ns` 的檢查（`source_problems`）也只是「每個來源還是自己的 `realpath`」加上同一個 `trust_problems`。舊的 `under_rw`、`rw_nested`、`symlink_dirs`、`symlink_in_rw` 拿掉了；`--in` 對打開的那個夾（fd）再比一次 `rw_overlap` 照舊留著（同一條規矩，比的是打開的那個夾，不是路徑）。

- **N-2（中）`--rw` 來源放在外層包的夾或子層的 `.aos` 裡面**：外層包的夾、子層的根與 `.aos` 都是信得過的路徑，「包住可寫來源」也算，所以 `--pack outer --rw /o=outer/aos`、`--rw /x=layer/.aos`、`--rw /x=layer` 都拒。
- **N-3（中）一串 symlink**：`l1 → proj/l2 → store`、`l1` 在 `--rw` 夾外：舊的只記第一跳放的夾、接著用 `realpath` 跳過去，看不到 `proj`。`walk_path` 每一跳都走、每個放 symlink 的夾都記，OUT 與 `--at` 來源經這串都拒。
- **N-4（中）OUT 以外的路徑參數經 `--rw` 夾裡的 symlink**：`--at`、`--rw` 來源、子層、`--base`、`--pack`、`--inside` 都照你給的樣子列進信得過的路徑，每一種都拒（`--inside` 拿 PARENT `pack.json` 記的可寫來源比；`--rw` 來源是跟**別的** `--rw` 來源比）。`--pack`、`--inside` 現在也記 `realpath`。
- **N-5（中）暫存夾在 `--rw` 夾底下**：暫存夾（只查「不在底下、不是它」）與這次跑放在裡面的 `<名>.json`、`.out`、`.err` 都在信得過的路徑裡；`pack run` 在起 daemon 之前就查，`run --in` 拿 PARENT 的可寫 bind 查。設定檔與輸出檔現在都先刪掉舊的、再用 `O_EXCL | O_NOFOLLOW` 新建（`write_new`），放在那裡的 symlink 不會被跟。
- **L-i（低）頂層 `run` 的輸出整份讀進記憶體**：改成跟 `--in` 一樣，輸出檔建好就拿著 fd、跑完從 fd 讀，最多 `OUT_MAX`（64 MiB），多的截掉並加一行說明。
- **L-ii（低）`--in` 抄 child 的 `aos/` 時照路徑再開一次**：改成從剛查過的那個夾的 fd 用 `openat` 開 `aos`（不跟 symlink）。
- **L-iii（低）`build` 被拒時留下空的 `OUT/aos`、重組時先改掉 `aos/*` 再換 `pack.json`**：現在所有檢查都在寫任何東西之前；`aos/` 寫在 OUT 裡一個新的暫存夾，寫完才換上去（舊的先移開、最後刪），`pack.json` 最後換（`write_out`）。被拒的 `build` 什麼都不留；被拒的重組舊包原封不動。
- **L-iv（低）`root_size` 沒驗**：`pack.json` 的 `root_size` 要是大小字串（例 `64m`）或不小於 0 的整數，不然拒。
- **L-vii（低）規矩 9 的說法**：改寫成上面那條總規矩。
- **規矩管不到、另外記的**：N-1（`--hide` 在可寫夾底下兩層以上，蓋子跟著路徑走；比的不是主機路徑，是包天空裡的路徑被改名，這條規矩管不到，等使用者決定）；L-a（bind 別名在可寫來源的**上層**時比不到，要看 mountinfo，照舊沒做）；檢查到 daemon 開來源之間的空窗（照舊，要改 daemon）；F-3 跨包（工具只看得到這個包與 `--in` 的 PARENT 的可寫來源，別的包寫得到的地方照舊靠你守）；`--inside` 時比的可寫來源取自 PARENT 的 `pack.json`，這份本身就是經你給的路徑讀到的（若那條路徑被改指到假的 PARENT，`build` 會放過，但 `run --in` 會發現跑著的 PARENT 看不到 child 的資訊夾而拒）。
- **規矩比以前嚴的地方**（以前會過、現在拒）：`--at` 來源、子層、外層包的夾**包住** `--rw` 來源（例 `--at /d=proj --rw /w=proj/out`）；子層 `.aos` 包住 `--rw` 來源；`--base` 帶進來的頂層夾（例 `/var`）包住 `--rw` 來源。
- 測試先寫：`test.py --sec` 新加 7 項（N-2 三種、N-3 OUT 與 `--at`、N-4 六種參數、N-5、L-i、L-iii 兩種、L-iv），拿 `6f81da483` 的工具跑 7 項全失敗、其餘 34 項照過；改完：`test.py` 107 項全過（第一次跑殘留檢查撞到同時在跑的 scenario 留下的 `/tmp/pk1129s-*` 與它的 daemon scope 而失敗，不是這次的東西，重跑全過）、`--sec` 41 項（含殘留檢查）全過，`intercept/` 31、`verify/` 30、`miniswap/` 27 全過（opus 子 agent 跑，用現在的 daemon）。另把 M-a 那項 child 改成在父的 `pack.json` 被改之前組（現在 `build --inside` 本身就會拒那種父），L-1 那項的 `under_rw` 換成 `rw_overlap(..., holds=False)`。只改 `pack`、`test.py` 與這份 README。

**第四次再審 `02f7c2a15`（fable 只讀）之後：沒有高風險；中風險 M-A、M-B 與低風險 L-1、L-3～L-6 修了、有測試、未再審**（等第五次再審；N-1 照舊等使用者）。照 main 的要求沒有另外加一條一條的補丁，改的是規矩 9 那一個檢查（`walk_path`、`trust_problems`）本身：

- **M-A（中，重現過能整個逃出去）路徑裡的 `..` 被照字面消掉**：`walk_path` 以前先 `abspath`，`$WORK/build/../../packs/out` 被當成 `packs/out`，可是核心真的會走進 `$WORK/build` 再退出來；`--rw /w=$WORK` 時 proc 把 `/w/build` 換成 symlink，下一次 `pack run "$OUT"` 就讀到 proc 做的 `pack.json`（而檢查查的是字面那條）。同一個根：symlink 指到 `W/sub/../..` 會過（走過的真夾沒記），`W/missing/../../x` 會過（不存在的名字後面整段照字面消）。現在：路徑從目前的夾接上、不先消 `..`（`given_path`），走過的每一個夾都記下來跟放 symlink 的夾一樣比（規矩變成「整條路不經過可寫來源」），不存在的名字後面有 `..` 就拒；`run` 只走一次，讀 `pack.json` 與後面的檢查用同一個走到的真路徑（你給的那條也照樣查）；`build`、`build --inside`、`show` 也都改用走到的真路徑；`trust_problems` 另外比對「你給的路徑 `stat` 到的」與「走到的真路徑」是同一個檔（裝置號＋inode），這也擋掉 `/proc/<pid>/root` 那種魔術連結（第三次的 L-2）。
- **M-B（中，重現過）外層包記的路徑沒照「你給的」查**：外層包 `build.json` 記的 `--base`、子層的根、`--at`、`--rw` 來源以前先 `realpath` 再查，記的那個字串後來變成 symlink 就默默跟過去。現在這些字串照你給的一樣進規矩 9 的檢查，而且每一個走完都要還是它自己（跟 `run` 時查綁的來源一樣），不然 `build --pack` 拒、叫你重組那個外層包。
- **L-1（低）工具自己的夾與 daemon 執行檔**：也算信得過的路徑（只查不在可寫來源底下、不是它），`build` 與 `run` 都查。
- **L-3（低）讀 `pack.json`、`build.json`、`show` 印的檔沒防 FIFO 與大檔**：改成跟讀子層 `.aos` 一樣，`O_NONBLOCK | O_NOFOLLOW` 開、要是一般的檔、最多 16 MiB（`read_capped`）。
- **L-4（低）`OUT/.pack.json.tmp` 固定的名字會跟 symlink**：改用 `write_new`（先刪那個名字、再 `O_EXCL | O_NOFOLLOW` 建）。另記：包跑著的時候重組它，之後對那隻跑著的 PARENT 下 `run --in` 會拒（PARENT 看到的 `aos/` 是舊的那個夾、工具開的是新的），要重起 PARENT。
- **L-5（低）**：`build --inside` 取 PARENT `/tmp` 大小時驗型別。**L-6（低）**：`run_in` 沒有暫存夾（接別處起的 daemon）時給一句清楚的錯。L-7 沒做（審查標選做）。
- 測試先寫：`test.py --sec` 新加 7 項（M-A 三項：OUT 用 `..` 經過可寫夾、`build` 與照攻擊做法的 `run` 都要拒且沒跑；symlink 指到經可寫夾的 `..`、不存在的名字後面的 `..`；`/proc/<pid>/root` 的 `stat` 比對；M-B 外層包記的 `--at`、`--rw` 來源變 symlink；L-1；L-3 FIFO 的 `pack.json` 不卡；L-4 放好的 `.pack.json.tmp` symlink 不跟），拿 `02f7c2a15` 的工具跑 7 項全失敗（L-3 那項是卡到 20 秒逾時）、殘留檢查過；改完的結果：`test.py` 114 項全過（第一次跟 `--sec`、`intercept/`、`verify/`、`miniswap/` 同時跑，殘留檢查看到別的測試正在用的行程與掛載而失敗，單獨重跑全過）、`--sec` 48 項全過（第一次有一項舊測試找的是訊息裡「OUT must not be under」這句，改寫規矩 9 的訊息時拿掉了，放回去後全過）、`intercept/` 31、`verify/` 30、`miniswap/` 27 全過。程式由 opus 子 agent 寫。

**第五次再審 `164a51365`（fable 只讀）之後：沒有高風險；中風險 M-2 與低風險 L-1～L-7 修了、有測試（L-6、L-7 沒有專門的測試）、未再審；中風險 M-1 還開著，等使用者決定**（N-1 照舊等使用者）。改的照舊是規矩 9 那一個檢查（`walk_path`、`trust_problems`）本身，沒有另外的補丁：

- **M-1（中，重現過能整個逃出去；沒修，等決定）`pack run` 信它讀到的 `pack.json`**：`run` 比的可寫來源是從它走到的那份 `pack.json` 拿的。你給的路徑經過一個可寫夾時（例 `R/W/build/../../packs/a`，或包本身放在可寫夾裡），proc 先換掉路上的夾、放一份自己的 `pack.json`，裡面**不寫 `--rw`**，另外加別的 bind、`net host`；這樣沒有可寫來源可比，檢查就過了，照它的設定跑。真的修法要嘛靠 proc 寫不到的東西（主機上另記「組過的包與它們的可寫來源」），要嘛改行為（你給的路徑不是它自己的真路徑就不跑），都要使用者決定。**在決定之前：包只用組它時的同一條路徑跑，包也不要放在、或經過任何一個包寫得到的夾去叫它。** 第四次的 M-A 測試改成放的 `pack.json` 拿掉 `--rw`，記成 `KNOWN M-1` 一項：它驗的是**現在的行為（會跑）**，不是修好了；原本「放的 `pack.json` 還帶著 `--rw` 時要拒」那項照留。
- **M-2（中，重現過）`--rw` 來源經過它自己**：以前 `--rw` 來源路上經過的夾只跟「別的」可寫來源比，所以 `--rw /w=R/W/sub/..`（記成 `R/W`）會過，proc 把 `W/sub` 換成指到秘密夾的 symlink，下一次重組就把秘密夾記成可寫；`W/me -> .` 再寫 `--rw /w=R/W/me` 也一樣。現在路上經過的夾跟**每一個**可寫來源比、它自己也算；「只跟別的比」只留在終點那一比（同一個夾給兩次可以）。
- **L-1（低）`show` 跟 `aos` symlink**：`OUT/aos` 用 `O_NOFOLLOW | O_DIRECTORY` 開，裡面的檔從那個 fd 讀。
- **L-2（低）外層包 `build.json` 的 `from`、`base_from`、`packs` 沒驗型別**：以前不是字串的 `from` 在包寫好之後才炸 traceback，`packs` 裡帶換行會在 `aos/layers` 多一行。現在寫任何東西之前就驗：`from`、`base_from` 要是絕對路徑，`packs` 每一個要是一行的絕對路徑，各項的名字等欄位不能有換行。
- **L-3（低）路中間是一般的檔**：`R/file/../outx` 以前被當成夾走過去，現在跟核心一樣拒（`ENOTDIR`）。
- **L-4（低）`lstat` 的錯都當「不存在」**：現在只有 `ENOENT` 算不存在，別的錯（例：沒權限）就拒。
- **L-5（低）**：`main` 接住 `OSError`，印一行 `pack: error …`，不再 traceback。
- **L-6（低）**：`build --inside` 的檢查也放進工具自己的夾與 daemon 執行檔。
- **L-7（低）**：`run --in` 打開 PARENT 的夾之前，先查 child 記的 `inside` 還是它自己的真路徑（跟外層包記的路徑同一個檢查 `recorded_problems`）。
- 測試先寫：`test.py --sec` 新加 5 項（M-2 兩種寫法加上 `--rw /w=W` 照樣能組；L-1；L-2 三種；L-3；L-4／L-5 沒權限的夾），拿 `164a51365` 的工具跑（`PK_TEST_PACK=<舊的 pack>`，`AOS_DAEMON_BIN` 指到現在的 daemon）新的 5 項全失敗，`--sec` 整套 54 項裡就是這 5 項失敗（`KNOWN M-1` 那項舊的也過，因為它驗的就是現在的行為）、殘留檢查過；另加 `KNOWN M-1` 一項。改完的結果（現在的 daemon）：`test.py` 120 項全過、`--sec` 54 項全過（都含殘留檢查），`intercept/` 31、`verify/` 30、`miniswap/` 27 全過。還開著：M-1（等使用者）、N-1（等使用者）；L-6、L-7 沒有專門的測試；上面第三、四次列的「規矩管不到的」照舊。程式由 opus 子 agent 寫。

**第六次再審 `e7d949474`（fable 只讀）：M-2 關了；除了等使用者的 N-1、M-1，沒有高風險、也沒有中風險**（副本裡 test.py 120、--sec 54 全過）。M-2 試了十幾種寫法（`W/sub/..`、`W/me → .`、`W/../W`、外面的 symlink 指進 `W/sub/..`、一串 symlink、懸空 symlink）都拒，`W`、`W/`、`W/.`、放在 W 外面指向 W 的 symlink 照樣能用；第五輪的低風險 L-1～L-7 都對。新的低風險 6 條（當時沒修、只記；後來修了便宜的 4 條，見下面的清單）：外層包 `build.json` 裡的孤立 surrogate、`inside` 裡的 NUL、很深的 JSON 會變 traceback（不是安全問題，這些檔在受信任的夾）；外層包靜態子層的 `hide` 字串沒查換行（只拿來比、不寫出去）；`R/file/` 結尾斜線沒當 ENOTDIR（後面別的檢查會拒）；`pack show` 把控制字元原樣印到終端；**M-1 同一類還有兩個入口：`build --pack PD` 讀 PD 自己的 `build.json`、`build --inside PD` 讀 PD 的 `pack.json` 拿可寫清單**——經過可寫夾叫 PD 時一樣能被換掉，M-1 怎麼決定（登記處或規矩）要連這兩個一起管（`run --in` 不受影響，它讀 daemon 的 `ns.json`）；每條路經過的夾都要跟每個可寫來源比，路深、來源多時的代價還沒量。

第六次再審的 6 條低風險，後來一條一條看（main 派的小清理，只改 `pack`、`test.py` 與這份 README）：

- **L-1 孤立 surrogate、NUL、很深的 JSON → traceback：修了。** 新的 `fs_ok()`：字串不能有 NUL、要能轉成檔名的位元組；外層 `build.json` 的路徑與名字、`pack.json` 的 `inside`、`--at`／`--rw` 的 `DST` 都用它查；讀 `pack.json`、`build.json`、daemon 的 `ns.json` 時很深的 JSON 也當讀不了；`main` 再多接 `ValueError`、`RecursionError`，印一行 `pack: error`。
- **L-2 外層包靜態子層的 `hide` 沒查一行：修了。** 每一條都要是絕對路徑、沒有換行與 NUL，不合就拒（正常組出來的本來就是這樣）。
- **L-3 `R/file/` 結尾斜線沒當 ENOTDIR：修了。** `walk_path` 遇到結尾的 `/` 就要求最後一個名字是夾（跟核心一樣）；`R/dir/`、還不在的 `R/new/` 照舊。
- **L-4 `pack show` 原樣印控制字元：修了。** 印之前把印不出來的字元寫成跳脫（`\x1b`），換行與 tab 留著。
- **L-5 M-1 同一類的兩個入口（`build --pack`、`build --inside`）：不修。** 跟 M-1 一起等設計（登記處或規矩）；現在靠開頭那條規矩（包只用組它時的同一條路徑叫、不放在或經過包寫得到的夾）。
- **L-6 每個經過的夾都跟每個可寫來源比的代價：量了，不修。** 量法：`hello` 一層加 N 條 `--rw`、OUT 與每個來源都在 20 層深的路徑底下，計 `pack build` 的時間（這台機器）：1 條短的約 47 ms；30 條淺的（1 層）約 650 ms；20 層深 5 條約 250 ms、10 條約 750 ms、30 條 5.7～7.7 秒。時間大致跟來源數的平方走，幾乎都花在 `trust_problems` 裡一再叫 `rw_overlap`（30 條深的那次：約 2,760 次、每次把每個來源的 `path_ids` 從頭沿 `..` 走到根重算，合計約 8.8 萬次、240 萬次 `lstat`、510 萬次 `fstat`）。要快得在同一次 build 裡記住每個來源的 id 串，但那是安全檢查、記住的東西會跟實際脫節，算新設計，不是小修；一般用法（幾條 `--rw`）不到 1 秒。

測試先寫：`test.py --sec` 新加 4 項（L-1 四種：外層 `packs` 的孤立 surrogate、`inside` 的 NUL 走 `run --reuse --in`、很深的 `pack.json` 走 `pack show`、很深的 `build.json` 走 `build --pack`；L-2 換行與非絕對兩種；L-3 直接叫 `walk_path`：`R/file/`、指向檔案的 symlink 加 `/`、`R/file/.` 要拒，`R/dir/`、`R/new/`、`R/file` 照走；L-4 說明與 `aos/notes` 裡的 ESC、BEL）。拿 HEAD（`18b515f90`）的工具跑（`PK_TEST_PACK`，凍結的 daemon）4 項全失敗（L-1 那項失敗在 surrogate 與兩種很深的 JSON 的 traceback；`inside` 的 NUL 在舊的工具上是「沒有這個 proc」先擋下，沒走到會 traceback 的地方）。只跑這幾項：`PK_TEST_ROUND6_ONLY=1 python3 test.py --sec`。改完（同一份凍結的 daemon）：`test.py` 133 項、`--sec` 67 項全過（都含殘留檢查；`test.py` 頭兩次的殘留檢查撞到同時在跑的 daemon 測試留下、一下就收掉的 aos-daemon scope 而失敗，第三次單獨跑全過），`intercept/` 31、`verify/` 30、`miniswap/` 27 全過。正常用法的輸出沒變（`pack show` 只在有控制字元時不同）。

**N-1（第三次再審的高風險）：使用者 11-29 約 17:22 照推薦選乙，工具這邊改了、有測試、審查中**（daemon 那邊另一條線在改，拒同樣的擺法）。規矩寫在規矩 10【擬】：蓋子（遮蔽、`--at` 與子層的唯讀 bind、overlay、巢狀 `--rw`、symlink 條目）的 `DST` 在某條 `--rw` 的 `DST` 底下兩層以上就拒，第一層照收；包自己的 `/tmp` 與根不算可寫夾（每次起都是新的）。沒有另外補在規矩 9 裡：規矩 9 比的是主機路徑，這條比的是包天空裡的路徑，所以是一個新的小函式 `deep_cover_problems`（約 50 行），`build`、`build --inside`、`pack run`／`run_in`（看 `pack.json` 的 `ns`，以前組的包也拒）、`run --in`（PARENT 看 daemon 的 `ns.json`）都叫它；錯誤訊息寫出兩種改法（`--rw` 指深一層、或整個遮掉第一層那個夾）。測試先寫：`test.py --sec` 新加 9 項（審查的重現 `--rw /w=W --hide /w/a/secret`；同一個遮蔽從子層 `.aos/hide` 來；經外層包（外層的 `--rw` 加這次的 `--hide`、外層 `build.json` 記著深的遮蔽）；手改成深遮蔽的舊 `pack.json`，`pack run` 與 `run_in` 都拒；第一層的 `--hide /w/secret` 照樣遮得到、proc `mv` 它得到 busy；`--at`、巢狀 `--rw` 在第二層拒、第一層與改法照組；`/tmp` 底下深的 `--at` 照組；`build --inside` 對 PARENT 的與 child 自己的 `--rw`；手改的舊 child 包 `run --in` 拒），拿 HEAD（`3ec40d22e`）的工具跑（`PK_TEST_PACK`，`AOS_DAEMON_BIN` 指凍結的那份 `~/.aos/scratch/init-1129/aos-daemon-refer`，所以證的是工具自己拒、不靠 daemon）：該拒的 7 項全失敗，第一層與 `/tmp` 那 2 項本來就過（`--sec` 整套 63 項裡就是這 7 項失敗，殘留檢查過）。改完（同一份凍結的 daemon）：`test.py` 129 項、`--sec` 63 項全過（都含殘留檢查），`intercept/` 31、`verify/` 30、`miniswap/` 27 全過。只跑這幾項：`PK_TEST_N1_ONLY=1 python3 test.py --sec`。現有的例子沒有一個踩到：`test.py`、`verify/`、`intercept/` 的 `--rw` 底下沒有第二層的蓋子，`miniswap/` 的 `--at <llm 夾>` 在包自己的 `/tmp` 底下三層（`TMPDIR` 預設時），照上面的表不算，沒改。還開著：`--in` 時 PARENT 本身（跑著的）能在 child 起之前把 child 的遮蔽路徑改掉，連第一層也是（遮蔽掛在 child 的 mount namespace，PARENT 那邊不是掛載點）——但 PARENT 本來就讀寫得到那些東西、要給 child 也能直接抄過去，不算多給；天空裡經 symlink 走進 `--rw` 夾的蓋子（例子層有 `/x -> /w/a`、`--hide /x/secret`）這個函式只比字面路徑、看不到，要 daemon 在掛的時候拒（daemon 的 N4 規則管 `start -in` 與 `ctl mount`，一般 `start` 有沒有管沒查）；別的包（或主機上的行程）同時寫同一個 `--rw` 來源時改名的事，跟 F-3 一樣靠你守。程式由 opus 子 agent 寫。

**規矩 10 的第一次審查（只讀）之後：H-1、M-1、L-1～L-4 修了、有測試、審查中（第二次審查接著來）。**

- **H-1（高）找「包住蓋子的那條」時看最深的，沒看掛的順序**：daemon 照 `ns` 的順序一條一條掛，淺的 `--rw` 後掛就把先掛的深條目蓋掉，遮蔽（永遠排在後面）就落在淺的可寫 bind 裡兩層。審查重現了四種：`--rw /w/a=B --rw /w=W --hide /w/a/secret`；外層包的 `--rw /w/a` 加這次的 `--rw /w=W --hide /w/a/secret`（外層的先寫）；`--at /w/a=A --rw /w=W --hide /w/a/secret`（`--at` 以前都寫在 `--rw` 前面）；`build --inside --rw /c/a=/w/x --rw /c=/w --hide /c/a/secret`。選的做法：**兩個都做**——工具寫 `ns` 時把 `--at` 與 `--rw` 照深淺排（淺的先，一樣深照原順序），這四種因此照你想的掛（先 `/w` 再 `/w/a`），照組、而且安全（`/w/a` 是掛載點，proc 改名得到 busy）；檢查改成照掛的順序找「在它之前最後掛上、又包住它的那條」，另外「被排在後面、又包住它的條目蓋掉」的條目一律拒（手改的、以前組的 `pack.json`，子層條目被後面的 `--rw` 蓋掉，child 的條目蓋掉 PARENT 的）。只拒不排會讓 `--at /w/a=A --rw /w=W` 這種合理的寫法沒辦法表達（`--at` 一定寫在前面），只排不拒擋不住手改或以前組的包，所以兩個都要。`place_of`（找遮蔽在哪個 `--at`／`--rw` 夾裡）照同一個順序。PARENT 自己的條目之間不比順序（`run --in` 拿到的是 daemon 照 mountinfo 列的 `ns.json`，`/dev/null` 這種會排在 `dev /dev` 前面；第一版這樣比，`--in` 的三項舊測試就拒了），在 PARENT 裡找包住它的那條照舊看最深的。
- **M-1（中）經過天空裡 symlink 的 `DST` 與遮蔽看不到**：子層有 `x -> /w/a`，`--rw /x/secret=B` 會被 daemon 跟著 symlink 掛到 `/w/a/secret`，檢查只比字面；`--hide /x/secret` 也悄悄變成「absent」沒遮。改成：任何條目的 `DST`、要的遮蔽路徑，前面有一段是 `ns` 裡的 symlink 條目（PARENT 的也算），就拒，訊息叫你寫 symlink 指到的路徑。遮蔽路徑本身就是 symlink 的照舊只記「skipped-symlink」加一行 note（第二次審查之後改了：在 `--rw` 可寫夾裡的拒，見下面）。
- **L-1**：`--inside` 時包住蓋子的是 PARENT 的 `--rw`，以前的建議 `--rw /w/a=<PARENT 的主機路徑>/a` 是錯的；現在只建議 `--hide <第一層的夾>`（不是遮蔽的蓋子則建議放到第一層或可寫夾外面），並說可寫夾是 PARENT 的。
- **L-2**：`build --inside` 的遮蔽去哪裡查用的是最後一條對得上的 `--rw`，不是蓋在最上面的那條；child 的 `--rw` 現在也照深淺排，最後一條對得上的就是最上面那條。上面第四種擺法以前查到 `/w/a/secret`（不在）就不遮，`/c/a/secret`（其實是 `/w/x/secret`）露出來。
- **L-3**：child 遮自己 `--rw` 夾第一層的東西，PARENT 的路徑在 child 裡照樣看得到（`--rw /c=/w/a --hide /c/secret` 時 `/w/a/secret`）。不拒，組的時候印一行 note，規矩 10 加一句。
- **L-4**：手改 `pack.json` 的 `DST` 帶 `..`，檢查先照字面消掉、daemon 真的走。現在 `DST`（與遮蔽路徑）不是已經整理好的絕對路徑（`.`、`..`、`//`、結尾 `/`）就拒，別的都不比。凍結的 daemon 自己拒 `.`、`..`，不拒 `//` 與結尾 `/`。

測試先寫：`test.py --sec` 新加 10 項（H-1 四種擺法各一項，第一種在 proc 裡真的試 `mv /w/a` 得到 busy；手改成壞順序的 `pack.json`，`pack run` 拒；`deep_cover_problems` 直接叫三種；M-1 `--rw`、`--hide`、`--inside --hide` 經 symlink；L-1；L-3；L-4 四種寫法；L-2 跟 H-1 的 `--inside` 那項同一項：遮蔽要真的有寫進 `ns`），拿 HEAD（`621e9af5e`）的工具跑（`PK_TEST_PACK`，`AOS_DAEMON_BIN` 指凍結的 `~/.aos/scratch/init-1129/aos-daemon-refer`）：10 項全失敗，殘留檢查過。只跑這幾項：`PK_TEST_N1R2_ONLY=1 python3 test.py --sec`。改完（同一份凍結的 daemon）：`test.py` 143 項、`--sec` 77 項全過（都含殘留檢查；`test.py`、`--sec` 頭一次的殘留檢查撞到同時在跑的 daemon 測試的短命 aos-daemon scope 而失敗，單獨重跑全過），`intercept/` 31、`verify/` 30、`miniswap/` 27 全過；整套跑 HEAD 時 `--sec` 77 項裡就是新的 10 項失敗。程式由 opus 子 agent 寫。
還開著（交第二次審查）：（這段的第一條第二次審查之後修了，見下一段）子層夾**裡面**的 symlink（不是 `ns` 條目，在 bind 或 overlay 裡面的，例子層有 `w/l -> /etc`）經過的 `DST` 還是看不到，遮蔽那邊以前就記「skipped-symlink」，`--at`／`--rw` 的 `DST` 沒查；`--base /` 帶進來的 `/lib`、`/bin` 這種頂層 symlink 現在也算 symlink 條目，子層 `.aos/hide` 或 `--hide` 寫 `/lib/...` 會被拒（以前照主機的 symlink 查、daemon 也跟著走，等於遮了 `/usr/lib/...`），要改寫成 `/usr/lib/...`；shadow 那條拒也會拒「子層帶進來的條目被後面的 `--rw` 蓋掉」，以前是悄悄蓋掉，現有測試與例子沒有踩到。順手看了反方向：child 的 `--rw /c=/w` 會不會讓 PARENT 遮掉的 `/w/secret` 在 `/c/secret` 露出來（daemon bind 不帶底下的掛載）——用凍結的 daemon 試了一次，`/c/secret` 是空的、沒露，沒做成測試。

**規矩 10 的第二次審查（只讀，`33bf4f0ff`）之後：沒有高風險；M-1、L-1～L-3 修了、有測試、審查中（第三次審查見下一段）；L-4 只記。**

- **M-1（中，重現三種）來源夾裡面的 symlink**：上面「還開著」的第一條。`--base / --rw /w=W --at /w/a=X` 而 `W/a -> deep/er`（X 落在 `/w/deep/er`，可寫夾的第三層）；唯讀 `--at` 來源裡的絕對 symlink `X/l -> /w/deep`，`--rw /w=W --at /d=X --at /d/l/er=Y`（Y 落在 `/w/deep/er`）；`--base /` 時主機的 `/var/run -> ../run` 在 `/var` 那條 bind 裡面，`--rw /run=R --at /var/run/user/1000=EMPTY` 落在 `/run/user/1000`。daemon 一般起的時候會跟著這種 symlink 走。改成：新的小函式 `inner_symlink_problems`（`deep_cover_problems` 叫它），把這個包每條條目（不含 PARENT 的）的 `DST` 與每個要的遮蔽一段一段走，每一段找照掛的順序在最上面的那條（PARENT 的條目裡取最深的），看它的來源在那裡是什麼（bind 看來源加剩下的路，`lstat`；overlay 看第一個有的 lower；`proc` 看主機的 `/proc`；`dev` 看 `DEV_NODES`；tmpfs 與根不看；child 的來源是 PARENT 天空裡的路徑，再到 PARENT 的條目裡找；`run --in` 時 PARENT 的條目用 daemon 記的 `real`），有一段是 symlink 就拒。`build`、`build --inside`、`pack run`（每次起之前，來源會變）、`run --in` 都查。
- **L-1**：遮蔽路徑本身是 symlink、在可寫夾第一層時只記一筆，README 卻寫拒。選了拒（跟 M-1 一致）：在 `--rw` 可寫夾裡的拒；別的地方的照舊只記（`verify/` 有一項要 `/proc/self` 記「skipped-symlink」，改成全拒會壞那項，而且唯讀的地方 proc 改不了它）。順手修了一個印 note 時的格式錯誤（`--at` 裡遮蔽是 symlink 時以前會 traceback）。
- **L-2**：`run_checks` 給規矩 10 的額外條目只留 bind 與 overlay，現在全給（例 tmpfs）。
- **L-3**：建議「`--rw` 指深一層」照字面加上去（留著 `--rw /w=W` 再加 `--rw /w/a=W/a`）會被規矩 9 拒（可寫來源巢狀），而且規矩 9 那幾行印兩次（同一個來源在信得過的清單裡出現兩次）。現在建議寫「instead of --rw /w=W use --rw /w/a=W/a」並說兩個都留會被規矩 9 拒；`trust_problems` 與 `deep_cover_problems` 一樣的行只印一次。
- **L-4（只記，沒修）**：PARENT 自己的條目之間不比誰蓋誰。daemon 的 `ns.json` 有 `by` 與 `at`，但 `at` 是天空組好的時間（同一次起的都一樣）、`by` 是誰掛的，排不出掛的順序；要做得 daemon 多記一個順序號，不在這次。PARENT 組的時候與 `pack run` 時照它自己的 `pack.json` 查過順序；`ctl mount` 後加的掛載不在這個檢查裡。

測試先寫：`test.py --sec` 新加 5 項（M-1 三種重現擺法 `build` 拒，`/var/run` 那種只在主機的 `/var/run` 是 symlink 時跑；組好之後把 `W/a` 換成 symlink，`pack run` 拒、什麼都沒跑；L-1 `--hide /w/ln`；L-2 直接叫 `run_checks` 帶一個 tmpfs；L-3 建議的字與規矩 9 的行不重複），拿 HEAD（`33bf4f0ff`）的工具跑（`PK_TEST_PACK`，`AOS_DAEMON_BIN` 指凍結的 `~/.aos/scratch/init-1129/aos-daemon-refer`）：5 項全失敗（L-1 那項在 HEAD 是 traceback，就是上面那個格式錯誤；M-1 run 那項在凍結的 daemon 下真的把 X 掛到了 `/w/deep/er`），殘留檢查過。只跑這幾項：`PK_TEST_N1R3_ONLY=1 python3 test.py --sec`。改完（同一份凍結的 daemon）：`test.py` 148 項、`--sec` 82 項全過（都含殘留檢查），`intercept/` 31、`verify/` 30、`miniswap/` 27 全過；整套 `--sec` 跑 HEAD 時 82 項裡新的 5 項失敗，另外殘留檢查失敗在一個同時在跑的 daemon 測試（`aos-daemon --init /tmp/aosd-test-…/stuck`）留著的 scope，不是 pack 的。還開著（交第三次審查）：`build --inside` 時 child 的來源在 PARENT 天空裡怎麼解，照的是 PARENT 的 `pack.json`（`run --in` 時照 daemon 的 `ns.json`），PARENT 天空裡 overlay、tmpfs 底下的東西看不到；來源夾裡的 symlink 在 `build` 與 `pack run` 之間、或 `pack run` 檢查完到 daemon 掛之前被換掉（檢查跟掛不是同一刻，要 daemon 那邊管）；`DST` 路上「不存在」的那段之後就不再看（daemon 會建夾，不會是 symlink）。程式由 opus 子 agent 寫。

**規矩 10 的第三次審查（只讀，`933fc3159`）之後：上一輪的 M-1 在工具這邊關掉；沒有高、中風險；L-1～L-3 修了、有測試、未再審；L-4 只記。** L-1：同一個夾綁在兩個地方（`--rw /w=W --rw /w2=W`，或 child 的 `--rw /c=/w`），遮蔽只遮給的那條路、別條照樣讀得到，以前什麼都沒說——現在組的時候每條沒遮到的路印一行 note（不拒、不自動加，見規矩 10）。L-2：`--hide /w/a --hide /w/a/b` 組得出來、起不來（daemon `EROFS`）——現在拿掉深的那個並印 note。L-3：`run --in` 沒查 child 的 `--rw` 來源經不經過 PARENT 天空裡的 symlink（只有凍結的 daemon 擋）——`inner_symlink_problems` 現在也走 child 每條 bind 的來源，`build --inside` 與 `run --in` 都拒。L-4（查完到掛之間）只寫進規矩 10。另在規矩 10 寫明只把 `bind rw` 算成可寫的地方。測試先寫：`test.py --sec` 新加 5 項（L-1 兩項：兩個 `--rw` 同一個來源、child `--rw /c=/w`，要有 note；L-2 組得出來、`/w/a/b` 不在 `ns`、`pack run` 起得來；L-3 兩項：`build --inside` 的 `--rw /c=/w/ln`、組好之後把 `W/x` 換成 symlink 再 `run --in`，要工具自己拒、不是 daemon 的 `StartFailed`），拿 HEAD（`933fc3159`）的工具跑（`PK_TEST_PACK`，凍結的 daemon）：5 項全失敗（最後那項舊的工具放行、由 daemon 回 `StartFailed`）。只跑這幾項：`PK_TEST_N1R4_ONLY=1 python3 test.py --sec`。改完（同一份凍結的 daemon）：`test.py` 153 項、`--sec` 87 項全過（都含殘留檢查；`--sec` 第一次的殘留檢查撞到一個一下就收掉的 `aos-daemon-*.scope`，不是 pack 的，單獨重跑全過），`intercept/` 31、`verify/` 30、`miniswap/` 27 全過。還開著：遮蔽的「同一個東西在別處」只比 `--at`／`--rw` 地方裡的遮蔽、只比字串（硬連結、別的掛載看不到）；L-4 要 daemon。

## 沒做成的、跟原本以為的不同的

1. **一條 overlay 最多 255 位元組的 lower**（11-29 白天；晚上 daemon 改了，Linux 6.8 以上已經沒有這個上限）：那時 aos-daemon 用 `fsconfig` 一次給整串，Linux 的字串參數上限 256 含結尾；repo 裡的子層路徑每條約 66 字，3 層加主機的 `/etc` 就用了約 210 位元組，bench 的暫存路徑約 33 字，10 層就超過，工具只好往下一層拆（條目變多、起動慢幾 ms）。使用者定第 10 題甲之後 aos-daemon 改成一層一層給：Linux 6.13 起 `fsconfig(FSCONFIG_SET_FD, "lowerdir+")` 直接給量過的 fd（家機 6.18 實測，`O_PATH` 的 fd 也收），6.8～6.12 是 `lowerdir+` 一次一個 `/proc/self/fd/N`，最多 500 層；更舊（公司 WSL 的 6.6）還是一整串，但串的是 `/proc/self/fd/N`，約 14 層。（這裡早先寫「overlayfs 6.5 起的 `lowerdir+`」是記錯了：`lowerdir+` 是 6.8 起、用 fd 給層是 6.13 起，照 Linux 的變更記錄，家機只驗得到 6.18。）工具也改回一個名字一條 overlay，只有超過 500 層（6.8 以前超過 12 層）才拆。
2. **套 pack 更容易碰到 255 位元組**（11-29 白天；daemon 改了之後不再碰到）：外層加這次的子層一起疊，同一個夾的 lower 變多，repo 裡的路徑 5 層就超過、拆成一個名字一條 `bind`（上面例子 266 條，現在 26 條）。（早先「build 時套 pack 是照順序蓋、這次的 `/etc` 整個蓋掉外層的 `/etc`」那個問題，現在改成真的合併了，見「pack 套 pack」。）
3. **同一個夾不能當兩個 lower**：overlayfs 回 `ELOOP`（`Too many levels of symbolic links`），所以同一個子層出現兩次只算一次。
4. **FUSE 夾 uid 1 的 proc 讀不到**（沒有 `allow_other`；`/etc/fuse.conf` 沒開 `user_allow_other`）。uid 0 的 proc 可以。同一個 FUSE 夾當成 overlay 的下層時，uid 1 的 proc 原本**讀得到**（overlayfs 用掛它的人＝daemon 那層的 0＝主機 1000 的身分讀下層）；使用者 11-29 第 3 題甲之後 aos-daemon 直接拒絕 FUSE 當 lower（`StartFailed … is a FUSE mount: refused`，commit `f2660d6d1`），工具本來也不讓。
5. **跑的時候疊 daemon 不行**（uid 0：對照表；uid 1：Landlock 擋 mount），跟 daemon README 寫的一樣。
6. **遮夾用唯讀空夾，不是小 tmpfs**：daemon 的 `tmpfs` 一定可寫（mode 1777），會跟「合併結果唯讀」衝突，所以改綁 `OUT/aos/hide-dir`（唯讀空夾）。【擬】
7. `--at /hostproc=/proc` 綁進來的是 **daemon 那個 PID namespace 的 `/proc`**（只看得到 4 個行程、1 號是 aos-daemon），不是主機的。daemon 握著的那一層的 `/proc` 已經換成自己的了。
8. `liveproc.py` 顧的夾在 tmpfs 上，`statfs` 判斷不出是活的（見「子層的 `.aos`」）。
9. 路徑型 unix socket 在唯讀 bind 底下照樣連得上（Linux 只對一般檔、夾、symlink 擋唯讀），`net none` 的 proc 也連得上（路徑型 socket 不看 network namespace）。

## 【擬】（我自己定的，都可改）

1. 指令名 `check`、`build`、`show`、`run`；選項名 `--at`、`--rw`、`--cpu`、`--mem`、`--pids`、`--cg`、`--pack`、`--net`、`--uid`、`--hide`（11-29 晚），另加 `--env NAME=VALUE`、`--desc`、`--tmp-size`（預設 `64m`）、`-q`；`run` 另加 `--timeout`、`--reuse`、`-v`。
2. 輸出是一個夾：`OUT/pack.json`＋`OUT/aos/`（不是單一檔），因為遮蔽要用的空檔、空夾與 `/.aos/pack` 的資訊要有地方放。
3. `--base` 收任何夾，不只 `/`；排除清單只對 `--base` 那層用。
4. 最上層的 `proc`、`dev`、`tmp` 一律不從任何子層拿（pack 自己放）。
5. 好幾層都是夾才 overlay；最上面是檔或 symlink 就整個取它，下面的夾也蓋掉（記 winners）。
6. overlay 放不下（超過 500 層；Linux 6.8 以前超過 12 層，照 `uname` 判斷）就往下一層拆，印一行 `note`。
7. 「誰贏」只記「同一路徑、不是都是夾」；`--base /` 那層不整棵走，只對子層有的路徑去主機看一下。
8. 遮夾＝唯讀空夾（不是 tmpfs，見上面「沒做成的」第 6 條）；遮檔＝唯讀空檔；symlink 不遮、記一行；合併結果裡沒有的記 `absent`。
9. 每層 `.aos` 綁在 `/.aos/layers/<basename>`，重名加 `-2`；`--base /` 叫 `host`；`--at` 的夾也綁（沒有 `.aos` 的照收、記一行 `note`）；外層 pack 的子層也綁在這裡，用它們在外層的名字。
10. `--at` 的夾有 `.aos` 就查介面，沒有 `.aos`（例如 procfs）照收。
11. `env` 預設 `PATH=/usr/local/bin:/usr/bin:/bin`、`HOME=/tmp`（根是唯讀的）、`AOS_PACK=/.aos/pack`。
12. `net` 預設 `none`（跟 daemon 一樣）；`uid` 不給就不寫（daemon 預設 0）。
13. pack 套 pack（第 9 題甲）：讀外層的 `aos/build.json`，外層的靜態子層在下、這次的在上，同一次合併；`build.json` 用 JSON、放在 `OUT/aos/`；舊 pack 沒有它就拒絕，不從 `aos/layers` 猜。
14. 遮蔽在整個合併之後：外層遮的路徑，這次的子層有也一樣遮。
15. `base` 兩邊都有就用這次的；`--at`、`--rw` 同一個 `DST` 這次的取代外層的；`env` 一個鍵一個鍵、這次的蓋外層的；四個上限取緊的，其他 cgroup 檔這次的贏；`net` 任一邊 `none` 就 `none`；`uid`、`--tmp-size` 這次沒給就用外層的。
16. 外層的子層這次 build 會再查介面、重讀 `.aos/hide`（用現在的、不同就記一行），不是只信紀錄。
17. 同一個夾出現兩次只算一次，放在高的那個位置、用第一次的名字。
18. `/.aos/outer/` 拿掉；外層 pack 只在 `aos/layers` 留一行 `- pack 夾 -`。
19. `pack run` 每次起私用 daemon（`{"cgroup": "auto"}`、沒有 init）、名字預設 `pack-<PID>`、`cwd` 預設 `/`、stdout／stderr 寫進暫存夾、等的時候每 1 ms 讀一次 `state`、結束後 `forget -k`；收 daemon 只送 SIGTERM 給自己起的 PID，10 秒不走才 SIGKILL 同一個 PID。
20. 暫存夾都以 `pk1129` 開頭（殘留檢查就找這個）；FUSE 掛的 `fsname` 是 `pk1129fuse`。
21. FUSE 範例：`entry_timeout`、`attr_timeout`、`negative_timeout` 都 1 秒；`/counter` 用 direct_io（每次開都問服務）。
22. bench 的 overlay 層放在很短的暫存路徑（`/tmp/pk1129XXXXXXXX/<i>/b`；當初是為了 10 層放得進 255 位元組，daemon 改了之後不需要了，沒改）；100 層的 overlay 現在經 daemon 量，不經 daemon 的參考值照留。
23. `.aos/hide` 寫 `/proc/…`、`/dev/…` 時（補驗 3）：`/proc` 底下照主機的 `/proc` 判斷是檔是夾，`/dev` 底下照 daemon `dev` 放的那幾個判斷；symlink（`/proc/self`、`/dev/fd`…）不遮、記一行；遮蔽一律排在 `proc`、`dev` 後面。工具只改了這一處（`Merger.lookup` 多兩個分支、遮蔽迴圈多一段、加 `DEV_NODES` 表），`test.py` 沒動。
24. `verify/` 的暫存夾、FUSE 的 `fsname`、sftp-server 的 `-d` 參數都帶 `pk1129v`，殘留檢查只看自己的（同一個夾有別的 agent 同時在跑）；daemon 的 scope 只對自己起的那個 PID 查 `aos-daemon-<PID>.scope`。
25. 補驗裡把 FUSE 夾放成 overlay 下層是**手改 `pack.json`**（先用來源夾 build，再把那個 lower 換成掛載點）；工具照舊拒絕把活的夾放在位置參數。要不要改成允許，等使用者（見「補驗」1 的 uid 1 那條）。
26. （11-29 晚）遮蔽路徑落在 `--at`／`--rw` 的 `DST` 底下就到那條的來源夾看，取最深的那條；路上有 symlink 不遮、記一行。`--hide PATH` 可重複、跟 `.aos/hide` 一行一樣；`hidden` 的「哪層」寫 `--hide`，`--at`／`--rw` 裡的多一個 `(--at DST)`。
27. `{uid}` 換成跑 `pack build` 的主機 uid（`os.getuid()`），子層的 `.aos/hide` 與 `--hide` 都換；`build.json` 記換之前的，所以拿 `--pack` 套時是套的人的 uid。沒有別的變數（`{name}`、`{home}`…）。
28. `--hide` 記在 `build.json` 的 `hide`，`--pack` 時跟著帶、同一路徑只算一次；格式版號照舊 1（多一個鍵，舊的 `build.json` 沒有就當空的）。
29. 上限寫在 `OUT/aos/limits/`（一值一檔、檔在＝有設）：`cgroup/<檔>` 照交給 daemon 的原樣，另加 `cpu`、`mem`、`pids` 三個照 `--cpu`、`--mem`、`--pids` 的寫法，`net` 一定有，`uid` 有設才有，多一個 `tmp`（`/tmp` 大小）；寫生效（合過）的值。檔名、要不要再加（`root_size`、`/tmp` 以外的）都可改。
30. （11-29，第 5 題甲）在包裡起的 child pack 用 `pack build --inside PARENTPACK` 做、只收窄（不收子層）；遮蔽綁 PARENT 天空裡的 `/.aos/pack/hide-dir`、`hide-file`；`pack.json` 多一個 `inside` 鍵；`pack run --in NAME` 一定要 `--reuse`；`--inside` 的 pack 只能 `--in` 跑、`--in` 只收這種 pack。`--uid` 不寫＝PARENT 的、`--net` 不寫＝PARENT 的、`env` 接在 PARENT 的後面。
31. 順手修的：`pack run --reuse` 以前每次在 `/tmp` 留一個空的 `pk1129-d-*` 夾（`Daemon(existing=…)` 也開了暫存夾、沒人刪）；現在用現成 daemon 時不開。
32. （11-29，第 4 題甲）`--net proc:NAME`＝`pack.json` 的 `"net": {"proc": "NAME"}`：aos-daemon 起它時向**正在跑的網路 proc NAME** 要一個自己的 network namespace（見 aos-daemon README「向網路 proc 要網路」）。合併（`--pack` 套）取嚴的：`none` ＞ `proc:X` ＞ `host`；兩個不同的網路 proc 拒（要用 `--net` 自己挑一個也拒，因為外層的照樣算）；`limits/net` 寫 `proc:NAME`。`--inside` 的 child 不能寫 `proc:`（daemon 不准包裡要網路 proc）；PARENT 是 `proc:X` 時 child 的 `net` 記 `none`、實際跟 PARENT 同一個 netns（notes 記一行）。`test.py` 加 3 條（只驗 build：`pack.json`、`limits/net`、合併、拒），沒有起網路 proc 跑一遍（假的網路 proc 在 aos-daemon 的 `tests/toys.py netproc`，那邊 `netproc` 組驗過真的拿到網路）。
33. （11-29）`--in` 起的 child 的 `/.aos/pack` 是自己的、PARENT 的在 `/.aos/parent`：在主機上抄到 `PARENTOUT/aos/.children/<名>-XXXXXXXX/`（不是 PARENT 的 `--rw` 夾）、經 PARENT 唯讀的 `/.aos/pack` 綁進來；三條放在 child 條目的最前面；`/.aos/parent/.children` 用 PARENT 的 `hide-dir` 蓋掉；`env` 加 `AOS_PACK_PARENT`；PARENT 看到的不是同一個夾就拒；跑完刪。名字（`parent`、`.children`、`AOS_PACK_PARENT`）都可改。PARENT 的 stdout／stderr 檔改 0666 讓 uid 1 的 PARENT 也起得來。
34. （11-29 傍晚，安全審查）外層包跟命令列一樣可信，工具不問、只在 stderr 印一行它給了什麼（`-q` 也印）；`DST` 不准 `/`、`/proc`、`/dev`、`/.aos` 底下（命令列與外層同一條）；子層的根與 `.aos` 要是你或 root 的、group／others 不能寫；`.aos/` 裡的檔最多 64 KiB、嚴格 UTF-8；`--in` 的輸出最多讀回 64 MiB、檔名 `/tmp/.pack-<名>-<12 位亂數>.out`。數字與規矩都可改。

## 攔截示範：同一路徑換成小啟動程式（intercept/）

11-29 加的小示範，全部在 `intercept/`，沒改 `pack`、`test.py`、`common.py`。想法：pack 裡某個程式的**原本路徑**（`/usr/bin/git`、`/usr/local/bin/work`）放一支小啟動程式 `gate`，真的程式放在另一個路徑；`gate` 先經路徑型 unix socket 問一隻在主機上跑的活行程「排程器」，拿到 `go` 才跑真的程式。這樣「什麼時候能跑、同時跑幾支」由排程器管，proc 裡的人照常打 `git`、`work`，不用知道有排程。

### 怎麼擺

```
intercept/
├── gate.c                    啟動程式（C）；run.py 編成 layers/gate/.../aos-gate/gate（不進 git，intercept/.gitignore）
├── sched.py                  排程器：活行程，顧一個夾（主機上跑，--at 綁進 pack）
├── inproc.py                 在 proc 裡跑的測試小工具（burst：同時起 N 支；one：跑一支計時；lat：量延遲）
├── run.py                    端到端測試（22 項，約 14 秒），結果寫 results/run.json、results/run.txt
└── layers/gate/              子層（照 / 擺）
    ├── .aos/description、.aos/decl/aos/layer
    ├── usr/bin/git                     → ../local/libexec/aos-gate/gate   （symlink：蓋掉主機的 /usr/bin/git）
    ├── usr/local/bin/work、noop、nope   → ../libexec/aos-gate/gate
    ├── usr/local/bin/noop-py           → ../libexec/aos-gate/gate.py      （Python 版，比啟動成本用）
    └── usr/local/libexec/
        ├── work.real                   真的 work（sh：印 start 時間、睡 WORK_SLEEP 秒（預設 0.3）、印 end 時間）
        └── aos-gate/
            ├── gate（編出來的）、gate.py
            └── real/<名字>             真的程式在哪：work → ../../work.real、git → /real/usr-bin/git、
                                        noop、noop-py、nope → /usr/bin/true
```

排程器的夾（`sched.py DIR` 自己建，綁在 `/live/sched`）：`.aos/description`、`.aos/decl/aos/layer`、`.aos/at`（`/live/sched`）、`status`（每次有變化與每 0.5 秒改名換檔重寫：`max`、`running`、`queue`、`served`、`denied`、`left_line`、`running_jobs`、`waiting_jobs`…）、`log`（一件事一行：時間、`arrive`／`go`／`done`／`gone`／`deny`、名字、proc 裡的 PID、主機的 PID）、`sock`。

**接法**：`--base /` 讓 `/usr` 是一條 overlay（gate 子層在上、主機在下），gate 的 `usr/bin/git`（symlink）蓋掉主機的 `/usr/bin/git`，build 印 `/usr/bin/git: gate wins over host`。真的 git 用 `--at /real/usr-bin=/usr/bin` 把主機的 `/usr/bin` 整個唯讀綁在 `/real/usr-bin`。`gate` 用 `getauxval(AT_EXECFN)`（被 exec 的路徑，例如 `/usr/bin/git`）的最後一段當名字，去跑 `/usr/local/libexec/aos-gate/real/<名字>`，argv 原樣傳。所以攔一支新的程式＝子層裡加兩個 symlink，不用改 `gate`。真的主機程式 `/usr/bin/git` 攔得到，沒有不好做的地方。

### 協定（一行一句，文字）

```
gate → 排程器   run <名字> <PID>          PID 是 proc 裡看到的；排程器另外用 SO_PEERCRED 拿主機看到的 PID
排程器 → gate   wait <第幾個>             要排隊時馬上回一次，之後排著的每 0.5 秒再送一次（心跳）
               go                        輪到了
               deny <原因>                不給跑（範例：sched.py --deny nope）
gate → 排程器   done <wait 狀態>，關連線   真的程式結束後；只關連線也算放掉名額
```

- **名額怎麼放【擬】**：`gate` 拿到 `go` 之後 `fork`，子行程 `exec` 真的程式（環境多一個 `AOS_GATE_HELD=1`），`gate` 自己留著連線、把 TERM／INT／HUP／QUIT 轉給子行程、`waitpid`、送 `done`、關連線，退出碼照子行程的（被訊號殺是 128＋N）。排程器看到 `done` 或連線斷（`gate` 被殺也一樣）就放掉名額、下一個 `go`。沒選「直接 exec、把 socket fd 留給真的程式，結束時 Linux 關 fd 就等於放掉」：那樣少一支行程，但 fd 會跟著傳給真的程式和它的子行程，有的程式會把用不到的 fd 全關掉（名額提早放）、有的會把它留給背景子行程（名額一直不放）。
- **失敗時一律不跑（fail closed）【擬】**：連不上（socket 不在、`Connection refused`）、`go` 之前連線斷、超過 `AOS_GATE_TIMEOUT` 秒（預設 2）一行都沒收到（心跳也算一行）→ 印 `gate: <名字>: scheduler not reachable at /live/sched/sock: <原因>; refusing to run (fail closed)` 或 `... did not answer in 2.0 s ...`，退出 75，真的程式不跑；`deny` → 退出 77；`real/<名字>` 不在 → 127。`connect` 也用同一個秒數（`SO_SNDTIMEO`；排程器的等待佇列滿時 `connect` 會卡住，這條沒實測）。
- **排得久不算當掉**：等 `go` 的時間沒有上限，只看「多久沒聲音」；排程器每 0.5 秒送 `wait`，所以排 1.4 秒、`AOS_GATE_TIMEOUT=1` 照樣跑得到。
- **環境變數**：`AOS_GATE_SOCK`（預設 `/live/sched/sock`）、`AOS_GATE_TIMEOUT`、`AOS_GATE_VERBOSE=1`（stderr 一行：等了多久、最後排第幾）、`AOS_GATE_HELD=1`（設了就直接跑真的程式，不問；`gate` 給子行程設，避免「拿著名額的程式又叫一次被攔的名字，等自己的名額」卡死）。
- 排程器的政策：最多 `--max` 支（預設 2）同時跑，其他照到的順序排（FIFO）；`go` 之前斷線的離開隊伍（`left_line`）。

### 跑過的指令（照貼可跑）

```
cd proto9/experiments/pack-1129
python3 intercept/run.py                  # 22 項全過；跑前跑後殘留 0、0、0，私用 daemon 的 cgroup 收掉

# 手動一遍（run.py 做的是同一件事，暫存夾換成 mkdtemp 的 /tmp/pk1129i-XXXX）
cc -O2 -Wall -o intercept/layers/gate/usr/local/libexec/aos-gate/gate intercept/gate.c
mkdir -p /tmp/pk1129i-demo/sched
python3 intercept/sched.py /tmp/pk1129i-demo/sched --max 2 --deny nope & SCHED=$!
sleep 0.2                                 # 等它開好 sock
./pack build -o /tmp/pk1129i-demo/p --base / intercept/layers/gate --at /live/sched=/tmp/pk1129i-demo/sched \
    --at /real/usr-bin=/usr/bin --at /demo=$PWD/intercept -q
TMPDIR=/tmp/pk1129i-demo ./pack run /tmp/pk1129i-demo/p -- /bin/sh -c "AOS_GATE_VERBOSE=1 git --version; nope; echo nope exit \$?; (sleep 0.15; grep -E \"^(running|queue|served) \" /live/sched/status) & python3 /demo/inproc.py burst 6 work >/dev/null; wait"
git version 2.56.1
nope exit 77
running 2
queue 4
served 3
gate: git: go after 0.000 s (last place in line 0)
gate: nope: denied by the scheduler: nope is not allowed by this scheduler
kill $SCHED; wait $SCHED
TMPDIR=/tmp/pk1129i-demo ./pack run /tmp/pk1129i-demo/p -- /usr/local/bin/work x; echo exit $?
gate: work: scheduler not reachable at /live/sched/sock: No such file or directory; refusing to run (fail closed)
pack: pack-1269660 exit: code 75 (2.4 ms from start to dead)
exit 75
rm -rf /tmp/pk1129i-demo
```

（`TMPDIR=` 只是讓 `pack run` 自己的暫存夾也落在 `pk1129i-demo` 底下，方便收；平常不用。`pack run` 的命令要絕對路徑，`work x` 會被 daemon 以 `ConfigBad argv[0] must be an absolute path inside the ns` 擋下。）

### 結果（`results/run.txt`，家機，22 項全過；11-29 傍晚加安全審查 M4 與 gate 的 9 項後 31 項全過，見〈安全審查修了什麼〉）

| 項目 | 結果 |
|---|---|
| 接法：proc 裡 `readlink /usr/bin/git`＝`../local/libexec/aos-gate/gate`、`command -v git`＝`/usr/bin/git`；`git --version` 與 `/real/usr-bin/git --version` 都是 `git version 2.56.1`；排程器 `log` 有 `arrive git`、`go git`、`done git`；`/.aos/pack/winners` 是 `/usr/bin/git gate over host` | 過 |
| `deny`：`nope` 退出 77、`denied by the scheduler: nope is not allowed by this scheduler` | 過 |
| **(a) 排隊**：一隻 proc 同時起 6 支 `work`（真的那支睡 0.3 秒）：6 支都退出 0；用各支自己印的 start／end 時間算，最多同時 **2** 支；全部 **0.909 秒**（3 輪 × 0.3）；`go` 的順序＝到的順序；主機讀 `status` 最多 `queue 4`、`running 2`，proc 裡讀 `/live/sched/status` 也看到 `queue 4` | 過 |
| (a) 排隊時多花的就是等的時間：6 支各等 0.000、0.000、0.302、0.302、0.605、0.605 秒 | 過 |
| 排得比 `AOS_GATE_TIMEOUT` 久不算當掉：`AOS_GATE_TIMEOUT=1`、睡 0.7 秒、6 支，最久等 1.405 秒，全部跑完 | 過 |
| **(b1) 排程器途中被殺**：睡 1 秒的 6 支、排程器顯示 2 跑 4 排時 `SIGKILL` 它：跑著的 2 支照樣跑完、退出 0（最後的 `done` 送不出去，不管）；排著的 4 支馬上收到斷線，印 `connection closed while waiting in line; refusing to run (fail closed)`、退出 75、真的程式沒跑 | 過 |
| (b1) 排程器死了、`sock` 檔還在（被 `SIGKILL` 留下的）：`Connection refused`，0.5 ms 就拒、退出 75 | 過 |
| 同一個夾重新起排程器（它先刪舊的 `sock`）：同一份 pack 不用重 build 又能跑（綁的是整個夾，新的 `sock` 看得到） | 過 |
| (b1) 排程器正常停掉（`SIGTERM`，`sock` 刪掉）：`No such file or directory`、退出 75 | 過 |
| **(b2) 排程器活著但不回**（`sched.py --hang`：收連線、不讀不回）：預設 **2.002 秒**後拒、`did not answer in 2.0 s`、退出 75；`AOS_GATE_TIMEOUT=0.5` → 0.501 秒；Python 版 0.510 秒 | 過 |
| (b2) 排程器被 `SIGSTOP` 凍住（Linux 照樣替它收連線進佇列）：`AOS_GATE_TIMEOUT=1` → 1.002 秒後拒；`SIGCONT` 之後排程器讀到那條已經斷的連線、放掉，`running 0`、`queue 0`，下一支照常跑 | 過 |
| 殘留：跑前跑後 `pgrep -f pk1129i-`、`/proc/self/mountinfo` 裡有 `pk1129i-` 的行、`/tmp/pk1129i-*` 都是 0；私用 daemon 的 cgroup 夾不在了 | 過 |

**多花多少時間**（proc 裡用 Python `subprocess.run` 一支一支起、五種輪流、各 N=200、先熱 10 次；排程器閒著；單位 ms）：

| 怎麼跑 | 中位數 | p90 | 最少 |
|---|---|---|---|
| `/usr/bin/true` 直接 | 0.189 | 0.288 | 0.137 |
| `noop` 經 `gate`（C） | 0.453 | 0.611 | 0.365 |
| `noop-py` 經 `gate.py`（Python） | 9.515 | 10.090 | 8.915 |
| `git --version` 直接（`/real/usr-bin/git`） | 0.387 | 0.651 | 0.303 |
| `git --version` 經 `gate`（`/usr/bin/git`） | 0.686 | 0.954 | 0.549 |

C 的 `gate` 每次多約 **0.26～0.30 ms**（中位數差；多一次 exec、一來一回 unix socket 問 Python 寫的排程器、一次 fork），Python 版多約 9.3 ms（幾乎都是 Python 起動）。兩次重跑數字差不多（C 版多 0.26～0.32 ms）。排隊時的成本就是等的時間（上表 (a)：0、0.3、0.6 秒），跟這 0.3 ms 比完全是兩個量級。

### 意外、沒做的

1. **排程器死掉時跑著的程式管不到**：`gate` 拿到 `go` 之後就不再看連線，排程器死了照樣跑完。新起的排程器不知道它們，所以重起之後那段時間最多可能同時跑「舊的還沒完的＋新的 2 支」（照設計推得，沒實測）。要準就得讓排程器把名額記在檔裡、或讓 `gate` 重連報到。
2. **這不是擋人用的**：真的程式就在 `/real/usr-bin/git`、`/usr/local/libexec/aos-gate/real/*`，proc 裡直接打這些路徑、或設 `AOS_GATE_HELD=1`，都不經排程器。這個做法是「照常打名字的人會被排」，要真的擋得把真的程式藏起來（例如只讓 `gate` 看得到），pack 現在沒有「只給某支程式看」的條目。
3. git 自己叫的子指令走 `/usr/lib/git-core`，不經 `/usr/bin/git`，所以不會被攔第二次；就算被攔，`AOS_GATE_HELD=1` 也讓它直接過。
4. `SIGSTOP` 的排程器 Linux 照樣替它收連線（進 `listen` 佇列），所以 `connect` 成功、要靠「多久沒聲音」才發現；`--hang` 同理。
5. `--at /real/usr-bin=/usr/bin` 跟 `--at /demo=...` 沒有 `.aos/`，`pack build` 照收、印 `note`；在 `aos/layers` 裡名字是 `bin`、`intercept`（照夾名）。
6. 同時有別的 agent 跑 `test.py` 的話，它的殘留檢查找的是 `pk1129` 開頭的一切，會看到這裡正在跑的 `pk1129i-` 暫存夾與排程器行程；兩邊別同時跑。

### 【擬】（都可改）

1. 被攔的程式＝子層裡一個 symlink 指到 `gate`；真的程式＝`/usr/local/libexec/aos-gate/real/<名字>`（symlink 或檔）；名字取 `AT_EXECFN` 的最後一段。
2. 排程器的 socket 在 `/live/sched/sock`（`--at /live/sched=排程器的夾`）；不用 abstract socket（daemon 的 Landlock 擋）。
3. 協定是一行一句的文字：`run`／`wait`／`go`／`deny`／`done`；名額用「連線還開著」表示，`done` 只是多說一聲。
4. `gate` 用 fork＋wait 留著連線，不直接 exec（理由見上）。
5. 失敗一律不跑：連不上、斷線、沒聲音超過 `AOS_GATE_TIMEOUT`（預設 2 秒）都退出 75；`deny` 退出 77。
6. 排程器排著的每 0.5 秒送 `wait` 當心跳，等多久沒上限。
7. `AOS_GATE_HELD=1` 讓拿著名額的程式的子行程直接過，不排第二次。
8. 排程器政策只有「最多 N 支、FIFO、`--deny 名字`」；N 預設 2。
9. 啟動程式用 C（`gate.c`，約 180 行）；Python 版 `gate.py` 只是拿來比啟動成本，同樣的協定與退出碼。
10. 暫存夾都以 `pk1129i-` 開頭，`run.py` 的殘留檢查只看自己的。

## 補驗（verify/）：真的 FUSE、io.max、遮 /proc 底下的檔

11-29 下午，家機（Linux 6.18.63、使用者 lorkhan 1000:1001、systemd 262）。補「沒驗的」四件。一次跑完：

```
cd proto9/experiments/pack-1129
python3 verify/run.py        # 34 項全過，約 12 秒；結果 verify/result.json；跑前跑後殘留 0、0、0，自己那個 daemon 的 scope 也不在了
```

殘留檢查只看自己的：`pgrep -u 1000 -f pk1129v`、`/proc/self/mountinfo` 裡有 `pk1129v` 的行、`/tmp/pk1129v*` 與 `~/.cache/pk1129v*`、`user@1000.service/*/aos-daemon-<自己 daemon 的 PID>.scope`。全部用一個私用 daemon（`pack` 裡的 `Daemon`），proc 都經它起。工具改了一處（第 3 件要用），`test.py`、`common.py` 沒動，也沒在這次跑 `test.py`。

### 1. 真的 FUSE 當子層（rofiles-fuse、sshfs）

以前只用過自己寫的小 FUSE 程式。這次用兩個現成的：

- **rofiles-fuse**（ostree 帶的）：把一個夾照原樣鏡出來（檔唯讀、夾可寫）。`rofiles-fuse 來源 掛載點 -f -o fsname=pk1129vrofiles`。
- **sshfs**（3.7.7）：家機沒有 sshd，改用 `-o ssh_command=假ssh`。假 ssh 是兩行 shell，不管參數、直接 `exec /usr/lib/ssh/sftp-server`，sftp 協定走 stdin／stdout，不經網路：

```
printf '#!/bin/sh\nexec /usr/lib/ssh/sftp-server -d %s\n' "$SRC" > fake-ssh; chmod +x fake-ssh
sshfs -f -o ssh_command=$PWD/fake-ssh,fsname=pk1129vsshfs localhost:$SRC $MNT
```

兩個都沒有 `allow_other`（`/etc/fuse.conf` 沒開 `user_allow_other`）。被鏡的夾放 `.aos/description`、`.aos/decl/aos/layer`、`.aos/at`（`/live/rofiles`／`/live/sshfs`），和 `vdata/` 底下幾個小檔。手動版（路徑換成自己的，`$T/mnt` 是 rofiles、`$T/smnt` 是 sshfs）：

```
$ ./pack build -o $T/p1 --base / --at /live/ro=$T/mnt --at /live/ssh=$T/smnt
$ ./pack run $T/p1 -- /bin/sh -c 'cat /live/ro/data/f.txt /live/ssh/data/f.txt; ls /.aos/layers; grep live /proc/self/mountinfo'
v1
s1
mnt
smnt
816 855 0:59 / /live/ro ro,nosuid,nodev,relatime - fuse pk1129vro rw,user_id=1000,group_id=1001
817 855 0:60 / /live/ssh ro,nosuid,nodev,relatime - fuse.sshfs pk1129vssh rw,user_id=1000,group_id=1001
$ ./pack build -o $T/p2 --base / --at /live/ro=$T/mnt --at /live/ssh=$T/smnt --uid 1 -q
$ ./pack run $T/p2 -- /bin/sh -c 'cat /live/ro/data/f.txt; cat /live/ssh/data/f.txt'
cat: /live/ro/data/f.txt: Permission denied
cat: /live/ssh/data/f.txt: Permission denied
$ ./pack build -o $T/x --base / $T/smnt
pack: error: layer check failed:
  .../sshfs-mnt is live (fuse file system): live layers are not stacked; give it a place with --at DST=.../sshfs-mnt (its .aos/at suggests /live/sshfs)
$ fusermount3 -u $T/mnt; fusermount3 -u $T/smnt
```

| 項目 | rofiles-fuse | sshfs |
|---|---|---|
| `pack check 掛載點` 說是活的（`fuse`）；放位置參數 build 被拒、提示 `--at` 與 `.aos/at` | 過 | 過 |
| `--at`，uid 0 的 proc：讀得到檔、讀得到 `/.aos/layers/<名>-mnt/description` | 過 | 過 |
| `--at`，uid 1 的 proc：`Permission denied`（連 `ls` 掛載點都不行） | 照預期 | 照預期 |
| 主機那邊改檔（原地重寫、變長），proc 每 50 ms 讀一次：看到新內容 | 寫完後 0.016 s | 0.010 s |
| 同上，但改完 1.2 s 才第一次讀、之後每 0.5 s | 1.21 s 就是完整的新內容 | 1.21 s 讀到**只有前 10 個字**（`version 3,`＝舊檔的長度），1.71 s 才完整 |
| 當 overlay 下層（手改 `pack.json`，見【擬】25）：11-29 第 3 題甲之後 aos-daemon 拒絕（`is a FUSE mount: refused`）；之前的實測是上下兩層都讀得到、uid 1 也讀得到 | 拒絕（過） | 拒絕（過） |
| 當 overlay 下層，**uid 1 的 proc 讀得到**（`--at` 時讀不到） | 讀得到 | 讀得到 |
| 當 overlay 下層，主機改檔 | 0.010 s 看到 | 0.011 s 看到 |
| `fusermount3 -u` 卸掉、FUSE 行程（自己用 `-f` 起的）結束 | 過 | 過 |

**開檔成本**（`lat`，跟 bench 同一支；open+read+close／stat；N=2000；中位數；微秒；兩次跑的範圍）：

| 情況 | rofiles-fuse | sshfs |
|---|---|---|
| 主機直接讀被鏡的夾（在 tmpfs） | 0.59～0.60／0.21 | 0.59～0.62／0.21 |
| 主機經掛載點 | 5.94～5.98／0.24 | 22.7～23.3／0.24 |
| proc 經 `--at` | 5.97～6.06／0.23 | 22.5～23.6／0.23 |
| proc 經 overlay（FUSE 是最上面的下層） | 6.06～6.12／0.25 | 22.5～24.2／0.24～0.25 |

意思：

- 現成的 FUSE 跟自己寫的小程式一樣：`--at` 綁進來，uid 0 讀得到、subuid 讀不到。經不經 daemon、經不經 overlay，開檔成本差不到 0.2 µs；成本幾乎都在 FUSE 服務本身（rofiles 約 6 µs、sshfs 約 23 µs，每次開都要問服務）；stat 有核心 1 秒的快取，0.24 µs。
- **sshfs 有自己的快取**：主機改了檔、過了核心 1 秒的屬性快取之後，sshfs 回的還是舊的長度（它自己的 stat 快取，預設 `dcache_timeout` 20 秒），所以讀到被截掉的內容。在主機上直接 `cat` 掛載點也一樣（手動重做：改成更長的內容、1.2 s 後 `cat` 讀到 `version 2 `，10 個字），不是 pack 或 daemon 造成的。這次 0.5 s 後就好了，什麼時候好不一定。要即時大概得掛的時候加 `-o dir_cache=no`（沒驗）。
- **overlay 會繞過 `allow_other`**：FUSE 沒有 `allow_other` 時只讓掛它的那個帳號進來。`--at` 是 bind，proc 用自己的身分去碰 FUSE，subuid 被擋。overlay 是 daemon 那層的 0 號（＝主機 1000）掛的，overlayfs 用掛的人的身分去讀下層，FUSE 看到的是 1000，所以 uid 1 的 proc 照樣讀得到（overlay 自己那道權限位元照樣檢查，檔是 644 所以過）。使用者 11-29 選了擋（第 3 題甲）：工具本來就拒絕把活的夾放成下層，現在 aos-daemon 起 overlay 時也看 lower 的檔案系統種類，FUSE 一律拒絕；`verify/run.py` 改成驗「被拒絕」（30 項全過）。

### 2. `--cg io.max` 真的限得住嗎：這台限不了

```
$ ./pack build -o $T/pio -q --base / --cg "io.max=259:0 rbps=1048576"
$ ./pack run $T/pio -v -- /bin/sh -c 'echo hi'; echo rc=$?
pack: error: ctl 'start /tmp/pk1129-r-…/pack-….json': Input/output error: CgroupLimitFailed io.max=259:0 rbps=1048576: No such file or directory (that controller is not delegated here)
rc=2
```

- `/home` 在 `/dev/nvme0n1p5`（259:4）。`io.max` 只收整顆碟，所以寫 259:0（`/sys/dev/block/259:4/partition` 在，上一層的 `dev` 是 259:0）。
- proc 沒起來：daemon 的 `procs/` 沒多一筆、daemon 的 cgroup 底下沒留 `p-*`（`verify/run.py` 查過）。
- 原因：這台的 `io` 控制器**連最上面都沒開**。`/sys/fs/cgroup/cgroup.controllers` 有 `io`，但 `/sys/fs/cgroup`、`user.slice`、`user-1000.slice`、`user@1000.service` 的 `cgroup.subtree_control` 都只有 `cpu memory pids`；`systemctl show user@1000.service` 是 `Delegate=yes`、`DelegateControllers=cpu memory pids`（發行版的 `/usr/lib/systemd/system/user@.service` 寫 `Delegate=pids memory cpu`）。daemon 經 `systemd-run --user --scope -p Delegate=yes` 拿到的 scope 也只有這三個，所以 `io.max` 那個檔根本不在。核心這邊沒問題：`CONFIG_BLK_DEV_THROTTLING=y`、`CONFIG_CGROUP_WRITEBACK=y`；碟的排程器是 `none`，`io.max` 走 blk-throttle，跟排程器無關。
- **使用者要做的**（要 root，這次沒做）：

```
sudo mkdir -p /etc/systemd/system/user@.service.d
printf '[Service]\nDelegate=pids memory cpu io\n' | sudo tee /etc/systemd/system/user@.service.d/delegate-io.conf
sudo systemctl daemon-reload
# 讓 user@1000.service 重起：全部登出再登入，或 sudo systemctl restart user@1000.service（會關掉這個帳號所有的 user 服務與桌面）
cat /sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/cgroup.controllers   # 要看到 io
```

  systemd 會自己把 `io` 一路開到 `/sys/fs/cgroup`、`user.slice`、`user-1000.slice` 的 `subtree_control`；`systemd-run --user --scope -p Delegate=yes` 給 daemon 的 scope 就會有 `io`，daemon 原本「把 `cgroup.controllers` 列的都開給底下」那段不用改。`verify/run.py` 已經寫好有 `io` 時的那條路（在 `~/.cache/pk1129vio-*` 寫 4 MiB、proc 裡 `dd iflag=direct` 讀，應該 ≥3 秒），這台走不到、沒跑過。
- 開了也要知道：`io.max` 只管真的到碟的 I/O；頁快取裡已經有的不算，所以要量得用 `O_DIRECT` 或沒讀過的檔。一般的寫入是回寫時才算到 cgroup（要 `memory` 與 `io` 都開）。不用 root 的替代沒有：user 的 systemd 給不出它自己沒拿到的控制器。

### 3. 遮 `/proc` 底下的檔（旁路攻擊那個想法）：遮得到，`ps`／`top`／`vmstat` 壞一部分

工具改了一處（見「合併怎麼做」第 6 條、【擬】23）。子層的 `.aos/hide` 寫：

```
/proc/interrupts
/proc/stat
/proc/self
/proc/nothere
/dev/full
```

```
$ ./pack build -o $T/pp --base / $T/prochide
hidden: /proc/interrupts empty-file prochide (procfs); /proc/stat empty-file prochide (procfs); /proc/self skipped-symlink prochide; /proc/nothere absent prochide; /dev/full empty-file prochide (dev)
note: hide /proc/self: it is a symlink in the pack's proc; not hidden
$ grep proc $T/pp/pack.json
    {"type": "proc", "dst": "/proc"},
    {"type": "bind", "src": ".../pp/aos/hide-file", "dst": "/proc/interrupts"},
    {"type": "bind", "src": ".../pp/aos/hide-file", "dst": "/proc/stat"},
$ ./pack run $T/pp -- /bin/sh -c 'wc -c /proc/interrupts /proc/stat /proc/loadavg; grep " /proc" /proc/self/mountinfo'
0 /proc/interrupts
0 /proc/stat
24 /proc/loadavg
850 889 0:34 /pk1129v…/pp/aos/hide-file /proc/interrupts ro,nosuid,nodev,noatime - tmpfs tmpfs rw,inode64
851 889 0:34 /pk1129v…/pp/aos/hide-file /proc/stat ro,nosuid,nodev,noatime - tmpfs tmpfs rw,inode64
889 888 0:73 / /proc rw,nosuid,nodev,noexec,relatime - proc none rw
```

- **daemon 讓綁在 procfs 的檔上面**，不用改 daemon：`mkpoint` 看到檔已經在就直接用，`move_mount` 到 procfs 的檔上 Linux 允許（跟 runc 的 `maskedPaths` 同一招）；proc 起得來，`ns_check` 是 `ok`。
- 裡面 `/proc/interrupts`、`/proc/stat` 都是 0 個字（主機上 16216、3387 字）；寫 `/proc/stat` 是 `Read-only file system`；`/dev/full` 也是 0 個字，`/dev/zero` 照舊。
- **壞了什麼**（同樣 `--base /`，沒遮 vs 遮了，`verify/run.py` 一個一個比）：

| 指令 | 沒遮 | 遮了 `/proc/stat` |
|---|---|---|
| `top -bn1` | 正常 | 退出 0，但上面的摘要只剩 `Tasks:` 一行：時間與負載、`%Cpu(s)`、`MiB Mem`／`Swap` 都沒了，`%MEM` 欄是 `?` |
| `vmstat` | 正常 | 退出 1，`vmstat: Unable to create system stat structure` |
| `ps aux` | 正常 | 退出 1，`ps: Unable to get system boot time`，印到第一個行程一半就停 |
| `ps -o pid,lstart` | 正常 | 同上（開機時間 `btime` 在 `/proc/stat`） |
| `ps -e`、`uptime`、`free -m`、`getconf _NPROCESSORS_ONLN`、`nproc` | 正常 | 不變 |
| Python `os.getloadavg()`、`os.cpu_count()` | 正常 | 不變（讀 `/proc/loadavg`、`sched_getaffinity`） |

- 只遮這兩個擋不住多少：`/proc/loadavg`、`/proc/softirqs`、`/proc/meminfo`、`/proc/pressure/*`、`/proc/vmstat`、`/proc/diskstats` 都還在，也都是整台機器的數字。要遮哪些、`ps aux` 壞掉能不能接受，等使用者；工具現在遮得到 `/proc` 底下任何檔或夾。
- 副作用（【憶】，沒實測）：proc 裡要再掛一份新的 procfs 時，Linux 要求現有的 `/proc` 沒被別的掛載蓋住，遮了之後在裡面疊 daemon 會多一道擋（今天疊 daemon 本來就不行，見「pack 套 pack」）。

### 4. inotify 上限（main-alt 先前量的，這次沒重做）

照 [pack實驗-1129 第 9 節](../../../proto8/thinking/2026-11/29/pack實驗-1129.md)：每個 user namespace 各一份 inotify 上限，新開的 ns 裡 `max_inotify_instances` 從 2147483647 起算（不繼承外面的 1024）；ns 的 root 能自己改小；上一層的上限照樣管底下（外層設 2，裡面再開一層看到的也是 2147483647，開第 3 個一樣 `EMFILE`）；沒對照的子帳號讀得到、寫不了。對 pack：daemon 起的 proc 能力全清，自己改不了，要「每包 inotify 上限」得由 daemon 在放掉能力前替它寫（要新欄位、改 daemon，沒做）。

## 拿 mini 現有的東西換成 pack（miniswap/）

把 mini-sandbox 今天有的兩樣東西真的換成 pack，同一組問題兩邊各問一次，換不過去的照實寫差在哪：

1. **`aos/base` 那一包**（`proto8/kernels/aos/base/`：cg 20%／512M／64、mask 蓋 `/run/user/<uid>`、`aos/llm/fake`）→ 一份 pack：`--base /`、`--cpu/--mem/--pids`、可寫的 `/work`（`HOME`、cwd），再把 mini 的 llm kernel 在主機上起起來、整個夾綁進 pack。
2. **mini 的 llm kernel** → pack 裡的一個活夾：`llm_kernel.py` 原封不動在主機上跑，`pack build --at /llm=<它的夾>`，從 pack 起的 proc 經 unix socket 問劇本腦：200、403、429、額度一路往下。

當時沒改 `pack`、`test.py`、`common.py`（11-29 晚為了補下面「換不過去的」第 1、2 條，`pack` 加了 `--hide` 與 `limits/`，`run.py` 跟著改兩段，見那一節）；沒改 `proto9/mini-sandbox`、`proto9/cpp/aos-daemon`、`proto8/kernels`；mini 的 kernel 設定抄到暫存夾、用 `MINI_KERNELS_PATH` 指過去（`AOS_HOME` 拿掉）。沒有呼叫真的模型。

| 檔 | 是什麼 |
|---|---|
| `miniswap/run.py` | 兩段從頭跑到尾，印 PASS／FAIL、對照表、數字，前後各做一次殘留檢查；`--quick`（N=5）、`--keep`（留暫存夾）。結果寫 `miniswap/results/run.txt`、`run.json` |
| `miniswap/layers/mstools/` | 一個子層（照 `/` 擺、帶 `.aos`）：`/usr/local/lib/miniswap/llm_ask.py`（找 socket：`--sock`，或照「先看 `$AOS_ENV`、沒設看 `/`」找 aos/llm 宣告；`where`／`ask`／`demo`／`bench`／`peek`）與 `probe.py`（印這隻看得到什麼，`--limits` 再試 pids 與記憶體上限）。放 `lib/` 不放 `bin/`：repo 的 `.gitignore` 擋 `bin/`，例外只開給 `pack-1129/layers/**/bin/` |
| `miniswap/results/` | 這次跑出來的 `run.txt`、`run.json` |

`python3 miniswap/run.py`：**27 項全過，約 50 秒**（N=20；11-29 晚重跑：原本「換不過去」的那一項改成「換得過去」、多一項讀上限）。暫存全在 `/tmp/pk1129m-*`；三隻 llm kernel 各在自己的 scope `pk1129m-llm-<名>-<PID>.scope`；mini 用 `--name pk1129m`（scope `mini-pk1129m-<PID>.scope`）；aos-daemon 是 `run.py` 自己起的私用那隻（`pack` 模組的 `Daemon`，暫存夾指到自己的）。

### llm kernel 怎麼單獨起

`llm_kernel.py` 只會當「包裝」：一定要 `$AOS_ENV`（它要讀外層的 `.aos/kernels`，抄一份成自己的夾），一定要有下一層可以起。所以：

- 自己做一個空的 run 夾：`<run>/0-root/.aos/kernels`（空檔），`AOS_ENV` 指它；下一層給 `sleep 86400`，socket 就一直開著。它照常在 `<run>/1-llm-<PID>/` 放 `sock`、`status`、`relay`、`.aos/`，在 `<run>/1-llm-<PID>.state/` 放 `budget.json`、`ledger.jsonl`。
- **一定要先給它自己的 cgroup**：它起來時會把「自己所在的 cgroup 裡的所有行程」搬進子 cgroup `k-llm`（`nest.cg_split`，給 mini 的 scope 用的）。直接在 shell 裡起，會把同一個 cgroup 的別的行程（呼叫它的 shell 等）一起搬走。所以包在 `systemd-run --user --scope -p Delegate=yes` 裡。
- 它的夾在主機上是我們的，可以直接寫：補 `.aos/description`（一行）與空的 `.aos/decl/aos/layer`，就過得了 pack 的子層介面，不用另外包一層夾。
- 收：對 `systemd-run` 那個 PID（`--scope` 會 exec，就是 llm kernel 本身）送 SIGTERM，它轉給 `sleep`、印一行帳、刪 `sock`。

它自己寫的 `.aos`（加上 run.py 補的兩個）：

```
.aos/description                      ← run.py 補的
.aos/decl/aos/layer             ← run.py 補的
.aos/decl/aos/llm/{api,base,description,kind,layer,limit,models,name,network,path,protocol,relay,status}
.aos/kernels                          （一行 llm pk1129m-llm-llm3）
```

宣告內容：`{"kind": "socket", "path": "/tmp/pk1129m-…/llm-llm3/1-llm-N/sock", "protocol": "http/1.1", "api": "openai-completions", "base": "/v1", "models": "fake-model", "limit": "3", "status": "/tmp/pk1129m-…/1-llm-N/status"}`——`path`、`status`、`relay` 都是**主機上的絕對路徑**。

### 自己照著打（真的跑過；bash；`pack run` 的 argv[0] 要絕對路徑）

```
cd proto9/experiments/pack-1129
R=/tmp/pk1129m-demo; mkdir -p $R/llm/0-root/.aos $R/work && : > $R/llm/0-root/.aos/kernels
AOS_ENV=$R/llm/0-root systemd-run --user --scope --quiet --collect --unit pk1129m-llm-demo.scope -p Delegate=yes -- \
  python3 -I ../../mini-sandbox/llm_kernel.py --name pk1129m-llm-demo \
  --json '{"upstream":"fake","models":["fake-model"],"limit":3}' -- sleep 86400 > $R/llm.log 2>&1 < /dev/null &
LP=$!; sleep 1; L=$(echo $R/llm/1-llm-*[0-9])
echo 'mini llm kernel, fake brain, budget 3' > $L/.aos/description; : > $L/.aos/decl/aos/layer

# 換法二：活夾綁在 /llm
./pack build -o $R/p --base / miniswap/layers/mstools --at /llm=$L
./pack run $R/p -- /usr/bin/python3 /usr/local/lib/miniswap/llm_ask.py --sock /llm/sock --status /llm/status demo fake-model gpt-x

# 換法一：aos/base 的樣子（llm 夾綁在主機同一路徑、AOS_ENV 指它）
./pack build -o $R/base --base / miniswap/layers/mstools --at $L=$L --rw /work=$R/work \
  --cpu 20% --mem 512M --pids 64 --env HOME=/work --env AOS_ENV=$L
./pack run $R/base --cwd /work -- /bin/sh -c 'python3 /usr/local/lib/miniswap/probe.py --limits; python3 /usr/local/lib/miniswap/llm_ask.py ask fake-model hi'

# mini 那邊（設定抄到暫存夾，不動 repo）
mkdir -p $R/k/aos/llm && cp -r ../../../proto8/kernels/aos/base $R/k/aos/ && cp ../../../proto8/kernels/aos/llm/fake.json $R/k/aos/llm/
env -u AOS_HOME MINI_KERNELS_PATH=$R/k python3 ../../mini-sandbox/mini.py --kernels aos/base -- \
  python3 $PWD/miniswap/layers/mstools/usr/local/lib/miniswap/probe.py --limits

kill $LP; wait $LP; rm -rf $R      # llm kernel 印：3 answered (fake), 3 refused, …; 3 of 3 used
```

（照打時第二個 pack 的 `ask` 回 429：前面 `demo` 已經用完 3 次，同一隻 llm kernel 的額度跨 pack 累計，見下面「換不過去的」第 6 條；mini 那次是它自己新起的 llm kernel，`0 of 50 used`。）

### 換法一的結果：同一支 probe，兩邊看到什麼

mini：`mini.py --name pk1129m --cwd <暫存>/minicwd --kernels aos/base -- python3 …/probe.py …`。pack：上面那行 `build`（`entries: 22`、`cgroup: cpu.max=20000 100000, memory.max=536870912, memory.swap.max=0, pids.max=64`），`--cwd /work`。

| 看什麼 | mini `--kernels aos/base` | pack | 差在哪 |
|---|---|---|---|
| uid／對照表 | 0；`0 0 1`、`1 1 65536`（mini 兩層 user namespace） | 0；`0 1000 1`、`1 100000 65535`（daemon 那一層） | 都是「裡面的 0＝外面的你」 |
| cwd | 叫 mini 的那個夾（可寫） | `/work`（可寫，主機上是暫存夾的 `work`） | pack 預設 `/`、唯讀，所以加 `--rw /work`、`--cwd /work`【擬】 |
| HOME | 你真的家目錄，可寫 | `/work`（`--env HOME=/work`）【擬】 | mini 整個家都在；pack 沒有 `/home` |
| 環境變數 | `AOS_ENV HOME LANG LOGNAME MINI_UNIT PATH TERM USER` | `AOS_ENV AOS_NAME AOS_PACK HOME LC_CTYPE PATH` | pack 的 `LC_CTYPE` 是 Python 自己補的（C locale 轉換）；沒有 `LANG`、`USER`、`TERM`，要的話 `--env` |
| `/` 最上層 | 主機的 25 個全在 | 主機的去掉 `dev proc sys run tmp home root mnt media srv boot lost+found`，加 `.aos`、`work` | `--base /` 的排除清單（`/data`、`/snap`、`/swapfile` 這些照樣進來） |
| `/` 可寫 | 否 | 否 | |
| `/tmp`：可寫／看得到主機的 `/tmp` | 是／是 | 是／否（自己的 64m tmpfs） | |
| `/home`、repo | 看得到、看得到 | 沒有、沒有 | |
| `/run` | 主機的 38 個 | **沒有** | |
| `/run/user/1000` | 空的（mask 蓋上的 tmpfs） | 沒有（整個 `/run` 沒進來） | 遮的目的達到，做法不同；要「留 `/run`、只遮這個」：11-29 晚起 `--at /run=/run --hide /run/user/{uid}` 做得到（見下第 1 條），這份 pack 沒加【擬】 |
| 系統 D-Bus `/run/dbus/system_bus_socket` | 看得到 | 沒有 | mini 的 mask 只蓋 session bus |
| `/sys` | 有 | 沒有 | |
| `/dev` | 主機的 218 個 | 9 個（daemon 的 `dev`） | |
| `/proc` 裡看到幾隻行程 | 1（自己是 1 號） | 2（daemon 是 1 號、自己） | |
| 網路 | 只有 `lo` | 只有 `lo` | 一樣 |
| hostname | `nien` | `nien` | 兩邊都沒開 UTS namespace |
| `/proc/self/cgroup` | `0::/agent`（自己的 cgroup namespace） | `0::/user.slice/…/aos-daemon-N.scope/p-ms1-1` | pack 的 proc 沒有 cgroup namespace，看得到自己在主機的哪裡 |
| 讀得到自己的上限嗎 | `/sys/fs/cgroup/memory.max` 是 `max`（上限在看不到的祖先），但 `$AOS_ENV/.aos/decl/aos/cgroup/` 寫 `20%`、`512M`、`64`，`effective/` 有攤平後的值 | 當時**讀不到**（沒有 `/sys`、`pack.json` 沒綁進去）；11-29 晚起 `/.aos/pack/limits/` 有 `cpu 20%`、`mem 512M`、`pids 64`、`cgroup/memory.max 536870912`… | 地方不同：mini 在 `$AOS_ENV/.aos/`，pack 在 `/.aos/pack/`（見下第 2 條） |
| pids 64：fork 到被拒 | 60 個 | 63 個 | mini 的 llm kernel（主執行緒＋服務執行緒）與 leaf 的 `unshare` 跟 agent 在同一個 cgroup，吃掉額度；pack 的 llm kernel 在主機另一個 scope，不算 pack 的 |
| 512M：子行程填 600 MB | `SIGKILL` | `SIGKILL` | 一樣 |
| `$AOS_ENV` | mini run 夾裡的 `3-llm-N` | llm kernel 的夾（照主機路徑綁進來） | 【擬】 |
| `$AOS_ENV/.aos` | `decl effective host_subuid host_uid kernels lock.json` | `decl description kernels` | 沒有 `effective/`、`lock.json`、`host_*`；`description` 是 run.py 補的 |
| `$AOS_ENV/.aos/decl/aos` | `cgroup llm mask` | `llm`（＋run.py 補的 `layer`） | 只有 llm kernel 自己真的跑了 `nest.new_env`，所以只有它那一格 |
| `/.aos` | 沒有 | `layers`、`pack` | pack 自己的資訊在這裡，跟 `$AOS_ENV` 是兩套 |
| aos/llm 的 `path` 在不在 | 在 | 在（綁在同一路徑才在） | 綁到 `/llm` 就不在了，見換法二 |
| 照 `$AOS_ENV` 找到 socket 問一次 | 200，額度 0→1／50 | 200，額度 0→1／50 | 一樣（同一支 `llm_ask.py ask`） |

### 換法二的結果：從 pack 裡問 llm kernel（節錄）

```
$ pack build -o …/pack-llm --base / miniswap/layers/mstools --at /llm=…/llm-llm3/1-llm-1300826
  layers: host(base), mstools(static), 1-llm-1300826(live)
  entries: 21 (bind 12, dev 1, overlay 1, proc 1, symlink 5, tmpfs 1)
$ pack run …/pack-llm -- sh -c 'ls -A /llm; llm_ask.py --sock /llm/sock --status /llm/status demo fake-model gpt-x; …'
.aos  relay  sock  status
{"step": "before", "budget": {"requests_used": 0, "requests_limit": 3}}
{"step": "good", "code": 200, "answer": "FAKE OK (llm kernel in fake mode; no model was called)", "budget_after": {"requests_used": 1, "requests_limit": 3}}
{"step": "bad-model", "model": "gpt-x", "code": 403, "error": "llm kernel: model 'gpt-x' is not allowed (allowed: fake-model)", "budget_after": {"requests_used": 1, …}}
{"step": "until-429", "code": 200, "budget_after": {"requests_used": 2, …}}
{"step": "until-429", "code": 200, "budget_after": {"requests_used": 3, …}}
{"step": "until-429", "code": 429, "error": "llm kernel: request budget used up (3 of 3)", "budget_after": {"requests_used": 3, "requests_limit": 3}}
peek /llm/..                     → 沒有 *.state
peek <主機上的 1-llm-N.state>    → {"exists": false}（還有它底下的 budget.json）
AOS_ENV=/llm llm_ask.py where    → {"sock": "/tmp/pk1129m-…/1-llm-1300826/sock", "found_by": "declaration /llm/.aos/decl/aos/llm", "sock_exists": false}
```

主機上的帳本（`1-llm-N.state/ledger.jsonl`）五行都在：`fake n1`、`refused/model gpt-x`、`fake n2`、`fake n3`、`refused/budget used 3`，`peer_pid` 都是 pack 那隻在主機上的 PID；`budget.json` 是 `{"used": 3, "limit": 3}`。

- `net none` 的 proc 照樣連得上路徑型 unix socket（跟上面「沒做成的」第 9 條一樣）；`--at` 綁的是唯讀的，socket 照樣能連。
- **llm kernel 把狀態藏起來這件事**：mini 底下，狀態夾在那（`/tmp/aos-mini-…/1-llm-N.state`），但被蓋成一個空的 tmpfs，裡面看不到 `budget.json`（實測 `entries: []`、讀 `budget.json` 是 `No such file or directory`）。pack 底下根本沒綁進來：主機路徑在 pack 裡不存在、`/llm` 旁邊也沒有。fake 上游沒有上游 socket 可藏；接別的 llm kernel 當上游時，mini 會把上游的 socket 蓋成 `/dev/null`，pack 只要不綁那個夾就一樣看不到【估，沒實測】。llm kernel 自己在 stage2 做的遮蔽與唯讀鎖只在它包的那隻 `sleep` 的 namespace 裡，對 pack 沒作用、也不需要。
- mini 同一件事（`--kernels t/llm3`＝`aos/llm/fake` 額度改 3）：200（0→1）、403（不扣）、200、200、429（3／3），一模一樣；mini 自動在最裡面加了 `aos/mask/run-user`。

### 數字（家機，N=20，中位數；`results/run.json`）

（下表是當時那一輪。11-29 晚加 `--hide`、`limits/` 後重跑一次 N=20，`results/run.*` 現在是那一輪的：一次 `true` mini `aos/base` 796.5 ms、`pack run` 183.0 ms、daemon 已在跑 2.23 ms；來回 主機直接 0.17 ms、pack `/llm` 0.25 ms、pack aos-base 0.24 ms、mini 0.22 ms；跑 `sleep` 時 mini RSS 33.0 MB、pack 39.6 MB。跟下表同一個量級。）

| 量什麼 | mini | pack |
|---|---|---|
| 一次 `true` 從起到結束 | `aos/base` **826 ms**（拿掉 llm kernel 288 ms；只有 llm kernel＋自動遮蔽 617 ms） | `pack run`（起私用 daemon、Python、收 daemon）**172 ms**，不含 llm kernel |
| daemon 已經在跑時起 `/bin/true` | 沒有對應的 | 2.54 ms |
| llm kernel 起到 socket 在 | 包在每次起動裡 | 72、33、36 ms（主機上起一次，可以給很多次 `pack run` 用） |
| 一次請求來回（劇本腦，先熱 2 次） | `aos/base` 0.35 ms（上一輪 0.20） | 綁在 `/llm`：0.18、0.18 ms（上一輪 0.23、0.18）；aos-base 那份經 `$AOS_ENV`（20% CPU）0.28 ms（上一輪 0.18）；參考：主機直接連 0.38、0.17 ms（上一輪 0.18、0.18） |
| 跑一隻 `sleep` 時 | 3 隻行程（llm kernel 24.4 MB、leaf 的 `unshare` 4.3 MB、`sleep` 4.2 MB），RSS 33 MB，scope 的 `memory.current` 17 MB；`mini.py` 本身在 scope 外，沒算 | 5 隻（daemon 兩隻 4.7＋4.0 MB、`sleep` 1.8 MB、llm kernel 24.7 MB＋它包的 `sleep` 4.3 MB），RSS 40 MB，兩個 scope 的 `memory.current` 合計 15.5 MB；`run.py` 本身沒算 |

- 來回時間兩邊都在 0.2～0.4 ms，同一種量兩輪就能差一倍，**差別比雜訊小**；pack 多一層 bind、mini 多一層 namespace，對 unix socket 的來回都看不出來。
- mini 的 `aos/base` 慢在 llm kernel 的收尾：agent 結束後它 `srv.shutdown()`，要等 `socketserver` 的 `serve_forever` 那一圈（每 0.5 秒看一次）轉完。單獨量 llm kernel 收到 SIGTERM 到結束：465、264、64、364 ms。所以 mini 每次跑多約 0.3～0.5 秒【估，照這個量法推的】。pack 這邊 llm kernel 長住，這段不在每次起動裡；pack 自己多出來的主要是收 daemon（上面「數字」b 那段）。

### 換不過去的（照實寫）

（11-29 晚對照使用者說的「五處換不過去」：第 1、2 條補上了；第 5 條寫了 mini 該怎麼改、沒動 mini；第 4、6 條使用者 11-29 說「都先按照推薦」，照推薦定了（先，不是定案）。）

1. **「留著 `/run`、只遮 `/run/user/<uid>`」——11-29 晚起做得到。** 當時：pack 的遮蔽只看合併出來的靜態子層，`--at` 綁進來的夾整個照給；`--base /`＋一個 `.aos/hide` 寫 `/run/user/1000` 的子層＋`--at /run=/run`，build 記 `/run/user/1000 absent hide-run-user`，proc 裡 `/run/user/1000` 有 27 個名字，`XDG_RUNTIME_DIR=/run/user/1000 busctl --user list` 回得出 session bus 的名單（`net none` 擋不住路徑型 socket，這就是 mini 用 mask 要關的那條路，經 systemd --user 跳出去）。只差在工具：遮蔽路徑落在 `--at`／`--rw` 底下時改到那條的來源夾去看、排在它後面（見「合併怎麼做」第 6 條），另加 `--hide`（`/run` 不是子層，沒有自己的 `.aos/hide`）與 `{uid}`。daemon 沒改、也不用改。現在 `run.py` 跑 `--base / --at /run=/run --hide /run/user/{uid}`：build 記 `/run/user/1000 empty-dir --hide (--at /run)`，proc 裡 `/run` 38 個名字、`/run/user/1000` 0 個、系統 D-Bus 的 socket 在（跟 mini 一樣）、`busctl --user list` 回 `Failed to connect to user scope bus via local transport: No such file or directory`。上面對照表那份 aos/base pack 還是不帶 `/run`（比 mini 緊）；要不要改成帶 `/run`＋遮 `/run/user/{uid}`、跟 mini 一樣，等使用者【擬：先不帶】。
2. **agent 讀不到自己的上限——11-29 晚起讀得到。** mini 有 `$AOS_ENV/.aos/decl/aos/cgroup/` 與 `effective/`；pack 當時沒有 `/sys`、`pack.json` 不在裡面、`/.aos/pack/` 沒寫 cgroup。現在 build 寫 `OUT/aos/limits/`（見「上限寫在哪」），proc 裡 `/.aos/pack/limits/` 讀得到：`run.py` 實測 `cpu=20%`、`mem=512M`、`pids=64`、`net=none`、`tmp=64m`、`cgroup/cpu.max=20000 100000`、`cgroup/memory.max=536870912`、`cgroup/memory.swap.max=0`、`cgroup/pids.max=64`。跟 mini 不同的地方：位置是 `/.aos/pack/limits/` 不是 `$AOS_ENV/.aos/effective/cgroup/`，也沒有 mini 那種「誰定的」（`blame`）；兩邊要不要統一成同一個地方，連到通用介面那一題，等使用者。
3. **`.aos/effective/`、`.aos/lock.json`、`.aos/kernels`、`host_uid` 這套一層一層抄下來的宣告夾**：pack 沒有對應的；pack 有的是 `/.aos/pack/`（layers、build.json、winners…）與 `/.aos/layers/<名>/`。這次 `$AOS_ENV/.aos` 裡只有 llm kernel 自己那一格，因為只有它真的跑了 mini 的那套。
4. **llm kernel 不受 pack 的上限管——使用者 11-29 先照推薦（頁上第 4 題乙）：不算進 pack，llm kernel 自己一包。** 理由：它是好幾包共用的服務，算進某一包分不清該算給誰；它自己起在一包裡、有自己的上限。原本列的選項：它在主機另一個 scope，CPU、記憶體、pids 都不算進 pack 的 20%／512M／64（mini 是算進去的，所以 mini 的 agent 少 3 個 pids）；那個 scope 也沒設上限。可以選的：甲、llm kernel 自己的 scope 另外給上限（`systemd-run -p CPUQuota=… -p MemoryMax=…`），跟 pack 分開算；乙、算進 pack 的上限（要讓 llm kernel 跟 pack 的 proc 在同一個 cgroup 底下，例如 daemon 起它、或 pack 帶一個「起活子層」的步驟，牽到 daemon）；丙、照現在不管。實驗裡還是用 `systemd-run` 起它（沒給上限）；照推薦，正式做時它也由 daemon 用一包 pack 起、帶自己的上限。
5. **宣告裡是主機的絕對路徑**：llm kernel 寫的 `path`、`status`、`relay` 都是主機路徑（mini 讓內層看得到主機的 `/tmp`，所以在 mini 裡對得上）。綁到 `/llm` 時，照 `$AOS_ENV` 規矩找宣告的程式（`relay.js`、`llm_ask.py where`）找得到宣告、找不到 socket；所以換法一把夾綁在主機同一路徑。要綁在別的地方又要宣告對，得 llm kernel 寫相對路徑（mini 該怎麼改見下「宣告的路徑：mini 該怎麼改」，沒動 mini）。pack 綁的時候改寫不做：綁的是唯讀的活夾，改寫就得抄一份宣告、跟 llm kernel 自己後來的改動脫鉤。
6. **生命週期不同——使用者 11-29 先照推薦（頁上第 5 題甲）：額度跟著 llm kernel。** 一隻 llm kernel＝一筆預算，一直開著就一直累計；要重算就重起它或換一個 `state` 夾（跟 mini 的 `state` 留著跨次的額度同一個意思，不用改程式）。原本列的選項：mini 每次跑都起一隻新的 llm kernel，額度每次重算；這裡 llm kernel 長住、給好幾次 `pack run` 共用，額度累計（換法一那隻 50 次被 `ask`＋bench 用掉 23 次；照打的那段第二個 pack 問的時候已經 3／3，回 429）。可以選的：甲、額度就是跨次累計（一隻 llm kernel＝一筆預算，多包共用）；乙、每次 `pack run` 重起一隻（額度每次重算，但每次多 30～70 ms 起動、要有人管它的生命週期）；丙、llm kernel 加「每個連線者／每次 run 分開算」（改 mini）。
7. **llm kernel 不能單獨跑**：一定要 `$AOS_ENV`、一定要包一個下一層、一定要自己的 cgroup（見「llm kernel 怎麼單獨起」）；所以這裡包了一隻 `sleep 86400`，多一隻行程。
8. 其他照樣不同、沒去拉近的：mini 看得到主機的 `/sys`、`/dev`（218 個）、自己的 cgroup namespace；pack 沒有 `/sys`、`/dev` 只有 9 個、沒有 cgroup namespace（`/proc/self/cgroup` 看得到主機上的路徑）。

### 宣告的路徑：mini 該怎麼改（11-29 晚寫的建議，沒改 mini）

> **11-29 傍晚：照 D，先不動 mini，等通用介面的路徑寫法一起改。** 試改時發現會牽連 mini 現有的承諾：llm kernel 在最內層時（`--no-auto-mask`、或使用者自己寫了 mask 在它前面），`leaf.py` 原樣交出 `$AOS_ENV`，agent 讀的就是 llm kernel 自己那份宣告，改成相對會讓 mini README 第 906 行與 `llm_test.py:147` 的 pi 起法（`node "$(cut -d" " -f1 …/relay)"`）變成 `node relay` 而失敗；README 多處「`path`、`status` 是絕對路徑」的承諾、`probe.py`（讀值不解相對路徑）、`mini.py:293`（mini 在沙箱裡再起時抄外層 `.aos`）都要一起改。使用者 11-28 說過「具體的kernel的定義格式，接口，規範等，後續有空我們再來規劃」，路徑寫法正是那一題的一部分（11-28 介面提案規矩 7：`/` 開頭絕對、否則相對宣告夾），所以等那題定了，mini、aos-daemon、pack 一次改齊。**在那之前：把 llm kernel 的夾接在主機的同一路徑**（換法一就是這樣做的）。下面是當初的建議，留作那時的參考。

**誰寫了絕對路徑**：`proto9/mini-sandbox/llm_kernel.py` 的 `declare`（296 行起）——299 行 `"path": K.sock`、305 行 `"status": K.status`、306～308 行 `relay` 那句話裡兩次 `K.relay`；三個值都是 335 行 `os.path.join(env, …)` 拼出來的主機絕對路徑。299 行的註解寫了為什麼：「absolute: inner layers get a copy of this folder elsewhere」——`nest.py` 的 `new_env`（216 行）在 228 行把外層的整個 `.aos` 用 `shutil.copytree` 原樣抄進新的夾（同一個 run 夾裡的兄弟夾，例如 `2-mask-N`），相對路徑抄過去就會對到新的夾（`2-mask-N/sock`，不在）。

**讀的那邊已經會解相對的**：`llm_kernel.py` 的 `read_decl` 95 行 `os.path.join(d, out["path"])`（`d`＝放 `.aos` 的那個夾；絕對的照舊）；`relay.js` 48 行 `path.resolve(llm, read("path"))`（`llm`＝`--llm` 或 `$AOS_ENV`）；這裡的 `miniswap/…/llm_ask.py` 57 行也是。aos-daemon 的 `aos/ctl/path` 本來就寫相對的 `ctl`（aos-daemon README 584 行；12-01 起在 `aos/ctl/file/path`，內容不變），pi-sandbox 的 `aos/llm/path` 寫 `sock`（pi-sandbox-1127 README 97 行）。這幾處都把「宣告所在的夾」讀成**放 `.aos/` 的那個夾**（`$AOS_ENV`），不是 `.aos/decl/aos/llm/` 那一格；11-28 通用介面草稿 5.3 第 7 條「`/` 開頭是絕對，否則以宣告所在的夾起算」照這個讀法就對得上。

**建議的改法（兩處，合起來約 15～20 行）**：

1. `llm_kernel.py` `declare`：299 行改 `"path": "sock"`、305 行改 `"status": "status"`、306～308 行 `relay` 那句的開頭與 `node %s` 改成相對的 `relay`（約 3 行）。llm kernel 自己的夾（`1-llm-N`）裡的宣告從此是相對的，那個夾綁到哪（`--at /llm=…`）都對。
2. `nest.py` `new_env`：228 行抄完之後，把新夾 `.aos/decl/*/*/` 底下 `path`、`status` 兩個檔（第 3 條規矩每格固定有 `status`）裡**不是 `/` 開頭的**值改寫成 `os.path.join(outer, 值)`（`outer`＝抄的來源夾），`relay` 只改第一個字（約 10～12 行，一個小函式＋一行呼叫）。內層看到的跟今天一樣是絕對路徑，所以 `llm_test.py` 147 行、mini README 906 行那種 `cut -d" " -f1 …/relay` 的用法不用改；已經是絕對的值照舊（一層層抄下去不會再動）。
3. 另外一行（這邊的）：`miniswap/layers/mstools/usr/local/lib/miniswap/llm_ask.py` 60 行讀 `status` 時也照 57 行的做法解相對路徑（現在只解 `path`）。
4. mini README 561 行「先記下」那一節的「路徑相對還是絕對」改成已定（相對、抄進內層時換成絕對），`net_kernel.py` 595 行的 `status` 同一類，要不要一起改跟著那一題。

不能只做第 1 條：抄進內層的相對值會對到內層自己的夾（找不到 socket）。也不能改寫成兄弟夾的相對路徑（`../1-llm-N/sock`）：在 mini 裡對，但 pack 綁到 `/llm` 時會變成 `/1-llm-N/sock`。改完要重跑 mini 的 `llm_test.py`（劇本腦那幾組就夠，不用真的模型）與這裡的 `miniswap/run.py`（換法二那項「`AOS_ENV=/llm` 找得到宣告、路徑是主機的」會變成找得到 socket，要跟著改期望）。【估】行數照上面數的，沒實際改。

### 【擬】（這次自己定的）

1. llm kernel 原封不動、包 `sleep 86400`、每隻一個自己的 scope（`pk1129m-llm-<名>-<PID>.scope`、`Delegate=yes`、`--collect`）；`$AOS_ENV` 指自己做的空 `0-root`（只有空的 `.aos/kernels`，不寫 `host_uid`）。
2. 子層介面要的 `.aos/description`、`.aos/decl/aos/layer` 直接寫進 llm kernel 的夾，不另包一層夾。
3. aos/base 換法：llm 夾用 `--at <主機路徑>=<主機路徑>` 綁在同一路徑、`--env AOS_ENV=<那個夾>`，讓照規矩找宣告的程式不用改；換法二照題目綁 `/llm`、用 `--sock`。
4. 可寫的地方＝`--rw /work=<暫存>/work`，`HOME=/work`，cwd `/work`；不帶 `/home`、不帶 `/run`。
5. aos/base 的 llm 設定照抄 `aos/llm/fake.json`（`fake-model`、50 次、劇本）；示範 403／429 用一隻額度 3 的（mini 那邊是暫存夾裡的 `t/llm3`）；bench 另起一隻額度 100000 的。
6. 量 mini 拿掉 llm kernel 的起動用暫存夾裡的 `t/base-nollm`（`{"use": "aos/base", "without": ["aos/llm/fake"]}`）。
7. 工具子層放 `usr/local/lib/miniswap/`（不放 `bin/`，原因見上）。
9. （11-29 晚）`run.py` 的「留 `/run`」那項改用 `--at /run=/run --hide /run/user/{uid}`（拿掉原本那個只帶 `.aos/hide` 的暫時子層），期望從「換不過去」改成「換得過去」；另加一項在 aos/base 那份 pack 裡讀 `/.aos/pack/limits/`。aos/base 那份 pack 本身照舊不帶 `/run`。
10. 殘留檢查只認自己的：`pgrep -f pk1129m`、mountinfo 裡有 `pk1129m` 的、`pk1129m-*.scope` 與 `mini-pk1129m-*.scope`、`/tmp/pk1129m*`；新的 `aos-daemon-*.scope`、`/tmp/aos-mini-*` 只印出來（可能是別人的），結束後最多等 5 秒讓 scope 收掉。這次前後都是 0、0、0、0，資訊那兩項也是 0。

### 意外

1. mini 的 `aos/base` 起一次 `true` 要 0.8 秒，大半是 llm kernel 收尾等 `serve_forever` 的 0.5 秒那一圈（見「數字」）。
2. llm kernel 會把它所在 cgroup 的**所有**行程搬進 `k-llm`：在 mini 的 scope 裡沒事，自己在 shell 裡起就會搬到別人；單獨起一定要先給它一個 scope。
3. pids：同樣 64，mini 的 agent 只 fork 得到 60 個、pack 63 個——mini 的 llm kernel 與 `unshare` 跟 agent 共用同一份額度。
4. `--at /run=/run` 就把 session bus 帶回來了，`.aos/hide` 只記 `absent`、不報錯（11-29 晚改了：遮蔽會到 `--at` 的來源夾看，見「換不過去的」第 1 條）。
5. pack 的 proc 看得到自己在主機上的 cgroup 路徑（`/proc/self/cgroup`），mini 的只看到 `/agent`。

## 情境示範：深聊第 1 輪的故事走一遍（scenario/）

11-29 加的，全部在 [`scenario/`](scenario/README.md)，沒改 `pack`、`test.py`、`common.py`、aos-daemon、mini-sandbox。把使用者 11-28 深聊第 1 輪的故事用真的機制串起來：`/usr/local/bin/tool` 由 a、b、c 三層蓋（c 贏，c 的那份是丟紙條的小啟動程式 `drop`）；agent 是 aos-daemon 的 **init**（pack 1：cpu 50%、512M、pids 64、`net none`、遮兩處），自己經 `/aos/ctl` 用 `start -in agent` 把工具起在自己的包裡（pack 2，`--inside`：25%、128M、16、再遮三處）；工具跑 d 層的 `/opt/x/helper1` 與主機的 `sha256sum`，讀 e 層的 `/data/a`、活行程夾 `/live/b`、可寫的 `/work/c`；紙條丟進 agent 的籃子 `/work/basket`（不等），agent 包裡的 watcher proc 每 0.2 秒看一次、經 unix socket 通知 agent，agent 經 `/llm`（mini 的 llm kernel，假上游）問一次。

`python3 scenario/run.py`：**24 項全過，約 11 秒**，跑前跑後殘留 0。數字：`start -in` 跟最上層 `start` 一樣快（2.75／2.83 ms）；啟動程式多 0.26 ms（丟紙條本身 28 µs）；watcher 延遲中位數 89 ms（每 0.2 秒看）、20 ms（每 0.05 秒）；工具呼叫到 agent 收到通知 12～200 ms，工具死時 agent 還在處理（工具沒等）。

新發現（daemon 的事，沒改）：daemon 的 Landlock 規則沒處理 `REFER`，**每隻非 init 的 proc 跨夾 `rename` 都是 `EXDEV`**（同夾改名可以）；init 給的 `ctl start` 設定檔路徑要是主機路徑。其他做不到的、用替身的（假 agent、工具讀不到自己的上限、紙條能被造假或繞過、沒用 pi、只做 `net none`）列在 [scenario/README](scenario/README.md)「做不到的／用替身的」。
