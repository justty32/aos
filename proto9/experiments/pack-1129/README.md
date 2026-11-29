家機做的小實驗：把幾個「長得像 `/`、帶 `.aos/` 的資料夾」照順序合併（不抄檔）成一份 aos kernel pack（aos-daemon 的 proc 設定拿掉 `argv`），再經 aos-daemon 真的起一隻 proc；四種子層（一般夾、帶遮蔽清單的夾、FUSE 夾、活行程顧著的夾）都在 proc 裡跑過，附測試與家機實測數字。

# kernel pack 合併工具（11-29，家機，小實驗）

← [proto9](../../README.md)｜用的 daemon：[aos-daemon](../../cpp/aos-daemon/README.md)（設定檔格式、天空表、合併目錄 C、cgroup、疊 daemon）｜對照：[mini-sandbox](../../mini-sandbox/README.md)（`mini.py --kernels` 的遮蔽 kernel）｜背景：11-29 深聊第 4 輪（使用者經 main：「隨便指定幾個資料夾…只要他底下有.aos，並且符合指定介面…那他就能當kernel子層」「指定這幾個之後我們的程式會自動做合併覆蓋，配上指定的資源限制，最後弄出一層kernel pack」），使用者「都先按照推薦」，這裡照推薦做、選擇都標【擬】。

沒有改 `proto9/cpp/aos-daemon`、`proto9/mini-sandbox` 的任何檔；只在 aos-daemon 夾跑過 `make`（`build/` 不進 git）。不用 sudo。

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| `pack` | 工具本體（Python 3 標準庫，一個檔）：`check`、`build`、`show`、`run` 四個子指令；輸出、訊息都是英文 |
| `common.py` | `test.py`、`bench.py` 共用：載入 `pack`、起與收 FUSE 夾和活行程夾、跑前跑後的殘留檢查 |
| `test.py` | 端到端測試（39 項，約 25 秒），結果寫 `results/test.json` |
| `bench.py` | 量數字（約 13 秒；`--quick` 約 9 秒），結果寫 `results/bench.json`，表印到 stdout（這次的存在 `results/bench.txt`） |
| `layers/hello` | 一般子層：`/usr/local/bin/hello`（印 `/etc/greeting`）、`/etc/greeting` |
| `layers/hello-alt` | 故意跟 hello 撞名：另一份 `/etc/greeting` |
| `layers/hider` | 帶遮蔽清單：`.aos/hide` 遮 `/etc/hostname`（檔）與 `/usr/share/doc`（夾）；另有 `/etc/hider-note` |
| `layers/tools` | 加一個新的最上層夾 `/aostools/bin/hi`（pack 套 pack 的測試用） |
| `layers/inner-etc` | 自己的 `/etc/inner-note` 和另一份 `/etc/greeting`（pack 套 pack 時跟外層的 `/etc` 合、故意撞名） |
| `layers/bad` | 缺 `.aos/interfaces/aos/layer`（`check` 要擋下的例子） |
| `layers/liveproc.py` | 活行程子層：顧一個夾，每 0.5 秒重寫 `status`，開一個路徑型 unix socket `sock`，每次連線回一行 |
| `layers/fuselayer.c` | FUSE 子層（自己寫的，fuse3 高階 API）：`.aos/` 三個檔、`/hello`、每次開都不同的 `/counter`；沒有 `allow_other` |
| `results/` | 這次跑出來的 `test.json`、`bench.json`、`bench.txt` |

## 子層的 `.aos`（最小介面）

一個值一個檔，檔在＝有：

```
layers/hider/
├── .aos/
│   ├── description              一行說明（必要）
│   ├── interfaces/aos/layer     空檔，說「這個夾是子層」（必要；照現有的 .aos/interfaces/aos/<種類> 慣例）
│   ├── hide                     可選：一行一個絕對路徑，合併後遮掉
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
7. 每層的 `.aos` 不進合併結果，各自唯讀綁在 `/.aos/layers/<名>`（名＝夾的 basename，重名加 `-2`、`-3`；`--base /` 叫 `host`）；pack 自己產生的資訊唯讀綁在 `/.aos/pack`。所以 proc 裡的 `/.aos` 底下只有 `layers`、`pack`（套了別的 pack 也一樣，外層的子層也列在 `layers` 底下）。
8. 同一個夾出現兩次（外層 pack 跟這次都有，或命令列寫了兩次）只算一次，放在比較高的那個位置、用第一次的名字，印一行 `note`。原因：overlayfs 不收同一個夾當兩個 lower（實測 `Too many levels of symbolic links`）。
9. 合併結果全部唯讀；要寫的地方另外用 `--rw DST=SRC`（可寫的 `bind`）。

條目順序：合併出來的（照路徑排，上層先）→ `proc`、`dev`、`tmp` → `--at` → `--rw` → 遮蔽 → `/.aos/pack` → `/.aos/layers/*`。完全一樣的條目只留第一條。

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

`OUT/aos/`（在 proc 裡是 `/.aos/pack`）：`description`、`layers`（一行一層：`名 種類 來源 位置`，種類 `base`／`static`／`live`／`rw`；外層 pack 的子層也列，另外每個合進來的外層 pack 一行 `- pack 夾 -`）、`build.json`（給之後的 `--pack` 讀的紀錄，見「pack 套 pack」）、`winners`（`路徑 贏的 over 輸的,…`）、`hidden`（`路徑 做法 哪層`）、`notes`、`layer-descriptions`、`hide-file`、`hide-dir`、`interfaces/aos/pack`（空檔）。

資源：`--cpu 20%` → `cpu.max` `20000 100000`；`--mem 512M` → `memory.max`（位元組）加 `memory.swap.max` `0`；`--pids 64` → `pids.max`；`--cg 檔=值` 照原樣放。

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
FAIL .../layers/bad: .aos/interfaces/aos/layer is missing (an empty file says this folder is a layer)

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

`pack run OUT [--name N] [--cwd D] [--timeout S] [--reuse] [-v] -- CMD...`：每次起一個私用的、沒有 init 的 aos-daemon（daemon 設定檔只有 `{"cgroup": "auto"}`，經 `systemd-run --user --scope` 拿 cgroup，上限才真的生效），寫出完整設定（pack＋`name`、`argv`、`cwd`、暫存夾裡的 `stdout`／`stderr` 檔），`ctl` 寫 `start`，等 `procs/<名>/state` 變 `dead`，印它的 stdout／stderr，`forget -k`，對自己起的那個 PID 送 SIGTERM 收掉 daemon，刪暫存夾；退出碼＝那隻的（被訊號殺是 128＋N）。`--reuse` 改用 `$AOS_DAEMON` 指的現成 daemon（不收它）。

## 測試：`python3 test.py`

39 項全過（`results/test.json`）。跑前跑後各做一次殘留檢查：`pgrep -u 1000 -f pk1129`（只讀）、`/proc/self/mountinfo` 裡有 `pk1129` 的行（含 FUSE 的 `fsname`）、`user@1000.service/*/aos-daemon-*.scope`、`/tmp/pk1129*`；兩次都是 0、0、0、0。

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
| cgroup：`procs/<名>/cgroup/` 讀到 `cpu.max 20000 100000`、`memory.max 134217728`、`memory.swap.max 0`、`pids.max 16`、`memory.high 104857600`；`pids.max 16` 時 fork 了 15 個之後 `Resource temporarily unavailable`；`memory.max 128M` 配 400 MB 被 `SIGKILL` | 過 |
| build 時 pack 套 pack（見下）：外層（`--base /`＋hello＋hider＋活行程夾 `--at`）套進 tools＋inner-etc——一條 `/etc` overlay 四個 lower（inner-etc、hider、hello、主機）；外層的 `/etc/hider-note` 與這次的 `/etc/inner-note` 都在；`/etc/greeting` 是 inner-etc 的、build 印 `/etc/greeting: inner-etc wins over hello`；`/etc/hostname`、`/usr/share/doc` 還是遮著；`/live/proc/status` 還在；`env` 照鍵蓋；cgroup 取緊的；`/.aos/layers` 列出外層與這次的全部、沒有 `/.aos/outer` | 過 |
| 三層套（C＝`--base /`＋hello、B＝hider `--pack C`、A＝inner-etc `--pack B`）：A 的 `aos/layers` 攤平成 host、hello、hider、inner-etc，合併、遮蔽、C 的 `pids.max 32` 都還在 | 過 |
| 外層遮的路徑、內層的子層也有（暫時做一個帶 `/etc/hostname` 的子層）：照樣遮掉、build 印一行 `note` | 過 |
| 同一個子層外層、內層都有（hider 套進有 hider 的 pack）：只算一次、跑得起來 | 過 |
| 沒有 `aos/build.json` 的舊 pack 當 `--pack`：退出 2、訊息說要重新 build | 過 |
| 跑的時候疊（proc 裡再 `pack run`，見下） | 照預期失敗，原因記下 |
| `pack run` 命令列：輸出照印、退出碼 7 照傳、私用 daemon 收掉 | 過 |

## pack 套 pack

**build 時（`--pack 另一個OUT`，可重複）是真的合併**（第 9 題甲，【擬】）：

1. **紀錄**：每次 build 都寫 `OUT/aos/build.json`（JSON），記攤平後的：`base`（夾）與 `base_from`、`static`（靜態子層，從下到上，每層 `name`、`root`、`hide`、`from`＝最早是哪個 pack 放進來的，這次自己的是 `null`）、`at`（`name src dst from`）、`rw`（`dst src from`）、`packs`（合進來的外層 pack 夾，最裡面的在前）、`tmp_size`、`version`（現在 1）。`cgroup`、`env`、`net`、`uid`、`root_size` 不另記，直接讀外層的 `pack.json`。沒有 `build.json` 的舊 pack 拿來 `--pack` 會被拒（`no aos/build.json … rebuild that pack with this tool first`），不猜。
2. **順序**：`base` → 外層 pack 的靜態子層（照它記的順序；好幾個 `--pack` 照命令列順序）→ 這次的靜態子層。全部進**同一次合併**，所以同名的夾疊在同一條 overlay 裡（超過 500 層才往下一層拆），「誰贏」也會算到跨外層與這次的撞名。外層的子層這次會再查一次介面、重讀 `.aos/hide`（跟記的不同就印一行 `note`，用現在的）。
3. **套好幾層**：外層的 `build.json` 本來就是攤平的，所以 A 套 B、B 套 C 時，A 讀 B 的紀錄就拿到 C 的子層，不用遞迴去讀 C。
4. **遮蔽**：所有子層（外層的、這次的）的 `.aos/hide` 都在整個合併**之後**才做。所以外層遮的路徑，就算這次的子層也有，一樣遮掉（印 `note: hide /etc/hostname (from hider) also hides what shadow, a layer above it, has there`）。想讓內層的東西露出來，得換一個沒遮的外層 pack。【擬】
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

## 沒做成的、跟原本以為的不同的

1. **一條 overlay 最多 255 位元組的 lower**（11-29 白天；晚上 daemon 改了，Linux 6.8 以上已經沒有這個上限）：那時 aos-daemon 用 `fsconfig` 一次給整串，Linux 的字串參數上限 256 含結尾；repo 裡的子層路徑每條約 66 字，3 層加主機的 `/etc` 就用了約 210 位元組，bench 的暫存路徑約 33 字，10 層就超過，工具只好往下一層拆（條目變多、起動慢幾 ms）。使用者定第 10 題甲之後 aos-daemon 改成一層一層給：Linux 6.13 起 `fsconfig(FSCONFIG_SET_FD, "lowerdir+")` 直接給量過的 fd（家機 6.18 實測，`O_PATH` 的 fd 也收），6.8～6.12 是 `lowerdir+` 一次一個 `/proc/self/fd/N`，最多 500 層；更舊（公司 WSL 的 6.6）還是一整串，但串的是 `/proc/self/fd/N`，約 14 層。（這裡早先寫「overlayfs 6.5 起的 `lowerdir+`」是記錯了：`lowerdir+` 是 6.8 起、用 fd 給層是 6.13 起，照 Linux 的變更記錄，家機只驗得到 6.18。）工具也改回一個名字一條 overlay，只有超過 500 層（6.8 以前超過 12 層）才拆。
2. **套 pack 更容易碰到 255 位元組**（11-29 白天；daemon 改了之後不再碰到）：外層加這次的子層一起疊，同一個夾的 lower 變多，repo 裡的路徑 5 層就超過、拆成一個名字一條 `bind`（上面例子 266 條，現在 26 條）。（早先「build 時套 pack 是照順序蓋、這次的 `/etc` 整個蓋掉外層的 `/etc`」那個問題，現在改成真的合併了，見「pack 套 pack」。）
3. **同一個夾不能當兩個 lower**：overlayfs 回 `ELOOP`（`Too many levels of symbolic links`），所以同一個子層出現兩次只算一次。
4. **FUSE 夾 uid 1 的 proc 讀不到**（沒有 `allow_other`；`/etc/fuse.conf` 沒開 `user_allow_other`）。uid 0 的 proc 可以。
5. **跑的時候疊 daemon 不行**（uid 0：對照表；uid 1：Landlock 擋 mount），跟 daemon README 寫的一樣。
6. **遮夾用唯讀空夾，不是小 tmpfs**：daemon 的 `tmpfs` 一定可寫（mode 1777），會跟「合併結果唯讀」衝突，所以改綁 `OUT/aos/hide-dir`（唯讀空夾）。【擬】
7. `--at /hostproc=/proc` 綁進來的是 **daemon 那個 PID namespace 的 `/proc`**（只看得到 4 個行程、1 號是 aos-daemon），不是主機的。daemon 握著的那一層的 `/proc` 已經換成自己的了。
8. `liveproc.py` 顧的夾在 tmpfs 上，`statfs` 判斷不出是活的（見「子層的 `.aos`」）。
9. 路徑型 unix socket 在唯讀 bind 底下照樣連得上（Linux 只對一般檔、夾、symlink 擋唯讀），`net none` 的 proc 也連得上（路徑型 socket 不看 network namespace）。

## 【擬】（我自己定的，都可改）

1. 指令名 `check`、`build`、`show`、`run`；選項名 `--at`、`--rw`、`--cpu`、`--mem`、`--pids`、`--cg`、`--pack`、`--net`、`--uid`，另加 `--env NAME=VALUE`、`--desc`、`--tmp-size`（預設 `64m`）、`-q`；`run` 另加 `--timeout`、`--reuse`、`-v`。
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
