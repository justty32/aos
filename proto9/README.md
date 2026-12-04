proto9＝aos 第九版原型的起點：以「aos proc 介面」（一個 proc 的目錄長什麼樣、每個檔的格式）為中心從頭做；目前有介面草稿、一個 FUSE 小實驗（玩具）、C++ 小庫 aos-procfs（含活著收信的信箱）、一台最小的 daemon（aos-daemon）與瘦身過的 aos-exec；還沒有 agent。

# proto9

← [AGENTS.md](../AGENTS.md)｜上一版：[proto8](../proto8/README.md)（現在住的活樹還是 proto8）

## 為什麼開這一版

使用者 11-24、11-25 口述了 aos 下一步的形狀：一個 aos proc 就是一個活著的行程加上它擺出來的一個目錄，別人靠讀寫那個目錄裡的檔跟它往來（Plan 9／9P 的想法）。談了兩輪之後他說（逐字）：

- 「落檔...不算，我們直接起proto9」（11-25 下午；「落檔」指 ctl、status 是硬碟上的普通檔、proc 每隔一拍自己去讀的做法，proto8 的 aos-loop 就是）
- 問他範圍是不是「proto8 的 aos-loop、daemon 不改造成新介面，新介面在 proto9/ 從頭做」：「1.對。」
- 第一步用哪種做法（每隻 proc 用 FUSE 把自己的目錄掛出來）：「2.好，先用a.。」

原話全文、每一輪定了什麼：[9P proc 談話紀錄](../proto8/thinking/2026-11/25/9p-proc-1125.md)。事前查的十六份現況與對照報告：[架構規劃入口](../proto8/thinking/2026-11/25/aos-proc介面架構規劃-1125/README.md)。

## 現在有什麼

| 東西 | 狀態 |
|---|---|
| [spec/](spec/README.md) | proto9 自己的概念（[concept.md](spec/concept.md)）與規範（[README.md](spec/README.md)），12-01 起；kernel＝有 `.aos/kernel`、入口 `.aos/kernel/exec`、宣告夾改名 `.aos/decl`（12-02 程式跟上了；aos-daemon 這一版還認舊名 `.aos/interfaces`、`.aos/exec`，之後拿掉）；頂層 [spec/](../spec/README.md) 的概念、總原則、第 1 條在這裡一樣成立；每條附使用者原話，開發途中斟酌擢升到頂層 |
| [docs/01-aos-proc介面草稿.md](docs/01-aos-proc介面草稿.md) | 草稿第 1 版：兩輪談話定下來的寫成一頁，沒定的標出來；含小實驗查到的 |
| [docs/02-可以抄的現成做法.md](docs/02-可以抄的現成做法.md) | 介面每一塊可以抄哪個現成做法（Plan 9、Maildir、cgroup、varlink、s6、systemd、FUSE 實務）；原始報告在 `docs/refs/` |
| [docs/pages/interfaces-1203/](docs/pages/interfaces-1203/urls.txt) | 12-03 五層介面（元介面 `.aos/.meta`、schema、aos proc、agent、kernel；18 題 12-03 傍晚已裁定，小事仍【擬】）的五頁 artifact 源檔與網址（`urls.txt`）；文字版在 [五層介面規劃-1203](../proto8/thinking/2026-12/03/五層介面規劃-1203.md)，裁定結果在 [五層介面待定-1203](../proto8/thinking/2026-12/03/五層介面待定-1203.md) |
| [docs/pages/ideas-1204/](docs/pages/ideas-1204/urls.txt) | 12-04 腦力激盪頁「aos 物件與元表」源檔與網址：疊層（循址→樹→基礎操作→介面→宣稱｜aos proc、aos kernel、agent）、兩種物件（純 aos／普通資料夾＋`.aos` 偏移）、查找順序（已定）、read/write/exec↔get/set/call【擬】、`.aos/decl` 當 meta 宣告檔（已定）、外面怎麼做、還開著的題；文字版在 [物件與元表架構-1204](../proto8/thinking/2026-12/04/物件與元表架構-1204.md)、[物件與元表待定-1204](../proto8/thinking/2026-12/04/物件與元表待定-1204.md) |
| [experiments/schema-1203/](experiments/schema-1203/README.md) | 12-03 傍晚：schema 檢查第一版（使用者「iface...改叫schema吧，然後可以配合json schema相關工具做檢查」）：`aos-tree2json` 把資料夾轉成 JSON、`aos-check <名> <路徑>` 拿 `schema/aos/{meta,proc,agent,kernel}/schema.json`（draft 2020-12）去驗；14 項測試；量到 `aos-check` 約 180 ms（大多是載 `jsonschema`）；轉法的細節【擬】 |
| [cpp/aos-procfs/](cpp/aos-procfs/README.md) | 第一塊正式程式：C++20 小庫（不靠 FUSE 的函式庫），讓一支行程把自己的目錄掛出來、照介面回答（`status`、`ctl` 的鎖與回饋、symlink、目錄裡的 unix socket）；另有 Maildir 式的信箱 `mailbox/`（proto8 的 `aos-post send` 原樣寄得進來）；附範例 proc 與 154 條測試；ctl 可選「做完才回」（做下去失敗＝寫入回 EIO，11-26）；掛上後可用 `remove_tree` 拿掉整個資料夾；狀態類檔案的欄位各宣告一次（`include/aos/fields.hpp`），純文字與 json 都由它產生 |
| [cpp/aos-daemon/](cpp/aos-daemon/README.md) | daemon（原本叫 aos-daemon2，11-26，照 [daemon職責-1126](../proto8/thinking/2026-11/26/daemon職責-1126.md)）：不用 root 開 user／PID／mount namespace、自己當 1 號；資訊與工具擺在 `/proc/<PID>/cwd`、自己住進小世界；工具是一個可寫檔 `ctl`（`start`、`kill`、`forget`、`mount`、`umount`）；主 kernel 由參數指定、唯一不進 Landlock，死了照 `restart`（有上限）或 `exit`；cgroup 資料夾直接當開關；`ctl` 做完才回；主 kernel 從天空裡的 `/aos` 讀寫、零權限；`procs/<名字>/` 是真的夾；每隻 proc 預設套內建 seccomp 清單（擋 44 個呼叫、不擋開 namespace 與 mount）；daemon 裡疊 daemon 在預設鎖下起不來（原因與選項見 README）；停止訊號只認外面與 init 送的；bind 來源卡住最多等約 10 秒就回 `EIO`、不拖住 daemon；`ns.json` 每筆記 `by`／`at`；`ns` 可疊 overlay；ctl 加 `restart-init`；daemon 目錄與每隻 `procs/<名字>/` 有介面宣告（`aos/ctl/file/`、`aos/procctl`、`aos/jsonpath`、`aos/proc`；12-01 起 `aos/ctl` 只講怎麼送一行、一種講法一個子夾、拿掉 `kind`，指令表另叫 `aos/procctl`【擬】）；舊版 Linux（Landlock ABI<6）照跑、`status` 多警告；bind 可選 `beneath`、`ns.json` 每筆有 `real`；init 重起前殺舊 init 的 cgroup；握著的外面改 slave；ptrace 做法收掉；`kill` 送整個 cgroup；tmpfs／根可設大小；11-27 起每隻 proc 自己一份 IPC namespace、宣告夾從 `__meta/__interfaces/` 改成 `.aos/` 底下（12-02 起叫 `.aos/decl/`，入口搬到 `.aos/kernel/exec`；舊名這一版還在）、內建擋單多擋 `AF_VSOCK`，鎖與測項跟 Codex、srt 逐條對照（[vs-codex-srt](cpp/aos-daemon/vs-codex-srt.md)）。716 條測試。【擬】的與等使用者選的列在 README |。舊的 aos-daemon（判卡住、自動重起、register，73 條測試）11-26 使用者說收掉，最後一版在 commit `068bfb2fb`
| [cpp/aos-exec/](cpp/aos-exec/README.md) | 從 proto8 的 aos-exec 抄進來瘦身的「執行一個資料夾程式」小工具：拿掉 `AOS_STACK` 與 inst 單子，其餘行為照舊，不連 proto8；75 條測試。README 有一張「還能砍的」表，等使用者挑。還沒接上 daemon 的 `add`。用到的 json 標頭在 `cpp/third_party/` |
| [experiments/fuse-proc-1125/](experiments/fuse-proc-1125/README.md) | FUSE 小實驗（玩具 proc 與玩具 daemon，Python 標準庫）：這台不靠函式庫掛得起來、鎖做得出來；坑在死掉的掛載要有人卸、proc 卡住會拖住讀它的人 |
| [experiments/sky-1125/](experiments/sky-1125/README.md) | 天空小實驗（玩具 daemon 當 PID namespace 的 1 號，Python 標準庫加 unshare／setpriv，不用 root）：照純文字設定替每隻 proc 從零組天空、表跟 mountinfo 一對一；名字交給 kernel、只能往下傳自己有的、依賴鏈、llm proxy 當唯一出口、跑的時候改、上鎖、一起死、subuid、cgroup 凍結，`python3 run.py` 十項全過；發現同 uid 的 proc 會走 /proc/<PID>/root 看進 daemon 與別人的天空（daemon 自己 non-dumpable 擋得住；兄弟之間要不要每隻加 Landlock，等使用者選） |
| [experiments/channels-1127/](experiments/channels-1127/README.md) | 封路小實驗（家機 6.18，C 探測程式＋`python3 run.py`，七種設定 × 191 條路）：量 aos-daemon 底下的 proc 除了檔案路徑還碰得到什麼——預設設定下 SysV IPC 與 POSIX mqueue 三個方向全通（沒開 IPC namespace）、`/proc/1/net` 看得到外面整台的 socket 表、照 PID 改得動兄弟與 daemon 的 nice／上限；訊號、ptrace、網路、危險系統呼叫都擋住了；封路建議五條等使用者挑 |
| [experiments/pi-sandbox-1127/](experiments/pi-sandbox-1127/README.md) | pi 住進沙箱的原型（家機，`python3 run.py`；`--fake` 不花錢）：pi coding agent 整隻跑在 aos-daemon 的一隻 proc（預設的鎖、`net none`），腦只能經天空裡的 `/llm`（unix socket＋介面宣告、proxy 數次數與擋模型），read／write／edit／bash 都通，連外網、讀工作夾外的檔、繞過 `/llm` 都做不到；天空要的只有 `/usr`、`/dev`、node、pi 套件、可寫 HOME、工作夾、`/llm`；要使用者定的三題在 README 最後 |
| [experiments/pack-1129/](experiments/pack-1129/README.md) | 「資料夾＋資源限制→一包 kernel pack」小實驗（11-29 家機，`pack check／build／show／run`，Python 標準庫＋aos-daemon）：幾個照 `/` 擺、帶 `.aos` 的資料夾不搬檔合成一份 aos-daemon proc 設定（拿掉 argv），普通夾、帶遮蔽清單、FUSE、活 proc 的夾四種子層都真的跑過，`python3 test.py` 28 項全過；組一包 <40 ms、起一支 2.3 ms、overlay 開檔多 0.3 µs、佔 1 層；發現 daemon 的 overlay 路徑上限 255 字 |
| [experiments/kernel-exec-1129/](experiments/kernel-exec-1129/README.md) | 「`aos-run xxx --kernel K`＝跑 K 的入口 `.aos/kernel/exec`」小實驗（11-29 深夜，家機；想法出自深聊第 5 輪，都還沒定）：拿一行沒改的 aos-exec 當標準叫法，對 aos-daemon、pack、活 proc 當邊界、活 proc 自己決定、proc 從裡面叫、不是可執行檔的入口六種真的跑過，`python3 run.py` 32 項 30 過、2 敗（敗的兩項都是經 `/proc/<PID>/cwd` 指活 proc：aos-exec 把路徑解成那隻 proc 天空裡的路徑，找不到或跑到呼叫者這邊同路徑的另一個檔）；pack 裡外都沒有入口、daemon 的目錄放不進入口（11-29 當時）；直接寫 `ctl` 1.65 ms、經 `aos-run` 約 25 ms（幾乎全是兩次 Python 啟動）；要改現有程式才做得到的七處列在 README |
| [experiments/aos-boot-1130/](experiments/aos-boot-1130/README.md) | 「`aos-boot root/` 就是 `aos-exec root/`」小實驗（11-30，家機；都還沒定）：一個 `root/` 夾（5 個檔 30 行）用沒改過的 aos-exec 起出 aos-daemon 與 init、印出 `export AOS_ROOT=…`，之後 `aos-run CMD --kernel $AOS_ROOT` 通；`python3 run.py` 20 項全過；到印出那行約 10 ms；不順的四處與「配方的入口是起 daemon、活的入口是起 proc」這題寫在 README |
| [experiments/aos-run-1130/](experiments/aos-run-1130/README.md) | `aos-run` 用 C 與 sh 各重寫一次的小實驗（11-30，家機）：Python 約 15 ms → C 約 3.2 ms、sh 約 4.5 ms（直接叫入口約 2.3 ms）；kernel-exec-1129 的 40 項三版都過，`python3 run.py` 100 項全過；跟 Python 版不一樣的地方與對宣告格式的六個發現寫在 README |
| [experiments/pi-pack-1130/](experiments/pi-pack-1130/README.md) | 真的 agent（pi）住進 pack 的小實驗（11-30，家機）：pi 的 `shellPath` 指到一支小 sh，bash 工具每道命令經 `/.aos/kernel/exec` 由 kernel 另起一支 proc；`python3 run.py --real no` 42 項、含真模型（非 claude，經本機 LiteLLM）50 項全過；另起一支跟當孩子的差別、proto8 那十樣這次都沒用到、現有程式要改的清單寫在 README |
| [pi-sandbox/](pi-sandbox/README.md) | 原型搬正（最小方案 #3～#6，11-27 家機）：`aos_pi.py`（aos-pi：給工作夾、一句交代、模型、次數，照標準佈局起 daemon、llm kernel、pi，看 json 事件判做完）、`llm_kernel.py`（宣告在 `.aos/decl/aos/llm/`，上游可以是另一個 `/llm`＝kernel 疊 kernel）、`/llm/relay`、驗收 `accept.py --fake`（約 10 秒）、`compare.py`（同一支 probe 放進 srt、Codex 的對照表）；四個工具、兩隻帳本對帳、用完時下面 0 次都過；配上新 daemon 後必過項全過（SysV、mqueue、vsock 也擋住） |
| [mini-sandbox/](mini-sandbox/README.md) | 更小的原型（使用者 11-27 下午定的四題，11-27 家機）：底層就是一行 `systemd-run --user --scope`（cpu、mem、pids）＋`unshare -UrmpnC`，`mini.py` 讀一份 json 組出來跑（`--dry-run` 印那一行）；可選的網路 kernel `net_kernel.py`（兩層 netns：pasta 接外網、nft 白名單與總量、tc 上下行頻寬，宣告在 `.aos/decl/aos/net/`、狀態檔每秒更新）；`uid: N` 切 subuid（預設關）；檔案、IPC、`/run/user` 全部漏給 Linux（使用者「反正就給他漏」；pi 經 D-Bus 叫 systemd 就跳出前兩層，實測）；驗收 `accept.py` 31 項兩次全過，pi `--fake` 經網路 kernel 跑通四個工具；第二段（11-27 晚）加 `mini.py --kernels 名字…`：每個 kernel 是一支包裝程式、在自己設好的環境裡起下一層（cgroup、網路、檔案遮蔽、uid，寫在前面的是外層，每層經 `$AOS_ENV` 讀外層的 `.aos` 宣告、再宣告給內層），檔案遮蔽 kernel 蓋掉 `/run/user/<uid>` 就關住 D-Bus 那條逃生路；層疊實測 `stack_test.py`（同一種疊兩層取較緊的、pi 在裡面再起 mini 也鬆不過外層、uid 不放最後會起不來）兩次全過；第三段（11-27 夜，六題照推薦）：kernel 設定搬到 `$AOS_HOME/kernels/`（[proto8/kernels](../proto8/kernels/README.md)）、`--kernels a,b,c` 逗號分隔、沒寫就不裝、裝了上限／網路／llm kernel 自動在最裡面加 `aos/mask/run-user`（`--no-auto-mask` 關），llm kernel 也改成嵌套的一層（`llm_kernel.py`：proxy 留在自己那層、pi 沒網路也經 socket＋relay 問得到腦、記帳／限模型／額度用完 429、帳本夾藏起來、llm 疊 llm），`llm_test.py` 11 項兩次全過、真模型 `chatgpt-gpt-6-luna-nothink` 一次（5 次請求、四個工具全過）；`accept.py` 31 項、`stack_test.py` 22 項各兩次全過 |

## 跟 proto8 的關係

- proto8 照常跑、照常修；不為新介面改造它（使用者 11-25）。
- 基礎先用 C++ 做（使用者 11-25），放 `cpp/<專案>/`，各夾自己的 Makefile；怎麼裝、agent 的身體放哪還沒談。
