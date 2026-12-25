p9ft：把一個 aos kernel 底下的 proc 掛成一棵唯讀的資料夾樹（FUSE），用 `cd`、`ls` 逛；這份是怎麼用、看到的是什麼、卡住怎麼收。

# p9ft：掛樹

← [proto9/tool](../README.md)｜來龍去脈：線 p9-fuse-tree-1209、p9-fuse-fix-1210 的回報（原本在 `wf/ws/eca-aos/` 底下，12-17 隨 `wf/ws/` 刪了，看 git 歷史）；使用者原話第 317～332、354 段

只用 Python 標準庫，直接講 `/dev/fuse` 的協定、經 `fusermount3` 掛上；從 repo 直接跑；install 只把 `p9ft` 與模組裝進 `lib/p9ft/` 給 `aos-mount`、`aos-unmount` 用（`p9ft.sh` 不裝）。給人用的，不是 agent 的工具。

給人打的前端是 `aos-mount`（`proto9/tool/p9ft/`，12-15）：`aos-mount <根>` 把 p9ft 丟到背景、等掛上、印出掛載點，`aos-unmount <掛載點>` 卸掉、等 p9ft 收掉；什麼路徑都不給時 `aos-mount` 把 `~/aos/run/root`（它不是 kernel 根、`~/aos/run` 是的時候用 `~/aos/run`）掛到 `~/aos/mnt`、`aos-unmount` 卸 `~/aos/mnt`（12-18；`~/aos/mnt` 已經掛著時不給路徑的 `aos-mount` 報錯退 1，第二種檢視要自己給掛載點，像 `~/aos/mnt-agent`，不自動取名；只給根時掛載點照舊是 `$XDG_RUNTIME_DIR/aos-mount/<根名>-<檢視>`）；這份是它底下那一層。`log()` 寫不出去（叫它的那頭關了管子）時照樣服務。

| 分檔 | 涵蓋的段 |
|---|---|
| [01-打法與規則夾](docs/01-打法與規則夾.md) | 打法、規則當夾名（不用宣告，`ls` 不列） |
| [02-看到的是什麼](docs/02-看到的是什麼.md) | 看到的是什麼、收納用的資料夾（`folder`）、多久看得到變化 |
| [03-叫proc與卡住](docs/03-叫proc與卡住.md) | 在節點夾裡叫那隻 proc、卡住或殘留時 |

## 檔案

| 檔 | 做什麼 |
|---|---|
| `p9ft` | 主程式：讀選項、掛上、服務到收到 SIGTERM／Ctrl-C |
| `p9ft.sh` | 背景起停：up、down、status、view、unview |
| `aos-mount`、`aos-unmount` | 給人打的掛、卸（裝成 `bin/` 的指令） |
| `mntinfo.py` | 這兩支、`p9ft` 與 `ctl.py` 共用的：看掛載表、限時問掛載答不答、切斷不回應的掛載、找服務某掛載點的 p9ft 行程、預設的根、連超過 107 位元組的 socket 位置（`unix_addr`；只縮短上層夾：掛載點自己的名字超過約 87 位元組就開不出控制 socket） |
| `fuselow.py` | FUSE 協定（不用 libfuse）：資料夾、連結、唯讀小檔 |
| `tree.py` | 樹長什麼樣：檢視、篩選、往上提、撞名、快取、面向夾 |
| `disk.py` | 怎麼讀真的樹：一步步跟連結（絕不碰到任何 p9ft 掛載）、登記、符不符合、哪些是面向夾 |
| `rules.py` | 選項與規則夾名的寫法 |
| `ctl.py` | 掛著時換頂層夾的控制 socket（`<掛載點>.ctl`） |
| `docs/` | 這份的分檔：打法、看到的是什麼、叫 proc 與卡住時怎麼收 |
