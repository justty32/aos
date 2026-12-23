p9ft：把一個 aos kernel 底下的 proc 掛成一棵唯讀的資料夾樹（FUSE），用 `cd`、`ls` 逛；這份是怎麼用、看到的是什麼、卡住怎麼收。

# p9ft：掛樹

← [proto9/tool](../README.md)｜來龍去脈：線 p9-fuse-tree-1209、p9-fuse-fix-1210 的回報（原本在 `wf/ws/eca-aos/` 底下，12-17 隨 `wf/ws/` 刪了，看 git 歷史）；使用者原話第 317～332、354 段

只用 Python 標準庫，直接講 `/dev/fuse` 的協定、經 `fusermount3` 掛上；從 repo 直接跑；install 只把 `p9ft` 與模組裝進 `lib/p9ft/` 給 `aos-mount`、`aos-unmount` 用（`p9ft.sh` 不裝）。給人用的，不是 agent 的工具。

給人打的前端是 `aos-mount`（`proto9/tool/p9ft/`，12-15）：`aos-mount <根>` 把 p9ft 丟到背景、等掛上、印出掛載點，`aos-unmount <掛載點>` 卸掉、等 p9ft 收掉；什麼路徑都不給時 `aos-mount` 把 `~/aos/run/root` 掛到 `~/aos/mnt`、`aos-unmount` 卸 `~/aos/mnt`（12-18；`~/aos/mnt` 已經掛著時不給路徑的 `aos-mount` 報錯退 1，第二種檢視要自己給掛載點，像 `~/aos/mnt-agent`，不自動取名；只給根時掛載點照舊是 `$XDG_RUNTIME_DIR/aos-mount/<根名>-<檢視>`）；這份是它底下那一層。`log()` 寫不出去（叫它的那頭關了管子）時照樣服務。

## 打法

```sh
P=~/repo/aos/proto9/tool/p9ft
$P/p9ft.sh up                        # 掛 ~/aos/run/root 到 ~/aos/scratch/p9ft/mnt；夾 normals（不篩）、agents（只留 agent）
cd ~/aos/scratch/p9ft/mnt/normals   # 照 kernel 一層層往下逛
$P/p9ft.sh status                    # up / down，殘留的掛載也會說
$P/p9ft.sh down                      # 卸掉
```

- `up` 後面的選項照原樣交給 `p9ft`：`--root K`（別的 kernel 根）、`--have a,b`（全部只留同時符合 a、b 的）、`--nohave q,k`（符合任一個的拿掉）、`--view p1,p2=x`（頂層夾；`p2=x` 再只留符合 x 的；所有 `--view` 合計剛好一項時沒有頂層夾，掛載點本身就是那棵樹，見下一條）、`--cache 秒`（見下面「多久看得到變化」）。
- **已經掛著時**：`up` 不帶選項＝印 `already up`、回 0；**帶了選項會回錯**（1），叫你先 `down` 再 `up`，或改用 `view` 換頂層夾——不會默默丟掉你的選項。
- 掛著時換頂層夾：`$P/p9ft.sh view`（列出）、`view agents=kernel`（換規則）、`view tmp=eca`（加）、`unview tmp`（拿掉）。**單一 `--view`**（如 `--view tree`）掛的：掛載點本身就是那棵樹（子節點、`@real`、`@state`、`.sock` 直接在掛載點下）；`view ag=agent` 加的出現在掛載點最上層，叫 `@-ag`（打的名字不帶 `@-`），`unview ag` 拿掉；`view tree=kernel` 當場換掛載點本身的篩法；`unview tree` 被拒（回 1）。形狀在掛的那一刻定：兩項以上掛的，`unview` 到剩一個仍是頂層夾。全域的 `--have`／`--nohave` 掛著時不能換（使用者 12-10 第 354 段：先不做）。
- `up` 失敗時印的是 log 裡這一次的最後一行 `error:`（例如 `bad interface name "a/b"`）。
- 掛載點換地方：`P9FT_MNT=~/somewhere/mnt $P/p9ft.sh up`。pid、log、控制 socket 都跟著掛載點放在旁邊：`<掛載點>.pid`、`<掛載點>.log`、`<掛載點>.ctl`，兩個掛載點不會互相認錯。
- 前景跑：`$P/p9ft --root K <掛載點>`，Ctrl-C 就卸；`$P/p9ft --help` 有全部選項。

## 規則當夾名（不用宣告，`ls` 不列）

```sh
cd ~/aos/scratch/p9ft/mnt/have=agent,eca             # 只留同時是 agent 和 eca 的
cd ~/aos/scratch/p9ft/mnt/nohave=kernel
cd ~/aos/scratch/p9ft/mnt/have=agent,nohave=kernel   # 逗號寫法，不用引號
cd ~/aos/scratch/p9ft/mnt/'have=agent;nohave=kernel' # 同上；; 要加引號，不然殼把它當成指令的結尾
```

單一 `--view` 掛的，規則夾寫在掛載點最上層、前面加 `@-`：`cd MNT/@-have=agent`（同樣不列）。兩種寫法都留（第 354 段）。跟全域的 `--have`／`--nohave` 疊加。寫錯的、或同一個名字又要又不要的（`have=a,nohave=a`），就當不存在（No such file or directory）——跟選項 `--have a --nohave a` 被拒絕一致。

## 看到的是什麼

- **只有一種樹**，照 kernel 排：節點 X 的子節點是 `X/kernel/procs/` 裡的每個資料夾（裡面的普通檔不列）。
- **被篩掉的節點不出現，它底下符合的往上提**到它的位置。撞名時**這一層本來的保留原名**，提上來的才改叫 `名字@P`（P 是它原本在底下的那個 proc）。
- **符不符合某個介面，不發任何呼叫**（第 354 段）：先看登記——本體的 `X/meta.json`（擴充通用規範第6條，位置固定、不看 `.aosm`；12-14 晚改）裡 `"ext"` 有列這個名字就算；沒登記（沒有 `X/meta.json`、讀不到、不是 JSON 物件、沒列）再看夾：`kernel` 看 `X/kernel/procs/` 是不是資料夾，其他名字 N 看 `X/N/`。介面名字沒寫死，`--have webchat`、`have=wca` 直接能用。樹裡沒有任何節點符合的名字，log 會印一行 warning（多半是打錯字），不擋：起來時查 `--have`／`--nohave`／`--view` 的、`view` 換規則時查新的、第一次走進規則夾（`have=bogus`）時查夾名裡的；規則夾裡的名字查過一次就不再查，不會每次查找都印。
- 每個節點夾裡：子節點、`@state`（真的 `X/state` 的**唯讀副本**，`cat @state` 看 running；停了就沒有）、`.sock`（藏著，連到真的 `X/.sock`）、`@real`（連到真的位置）。
- 節點夾裡還有四樣**唯讀、`ls` 不列、打名字才找得到**的（`ls -la` 跟以前一模一樣），讓 `aos` 在這裡找得到它在真夾找得到的：
  - `meta.json`：真的 `X/meta.json` 的副本；是普通檔、不超過 64 KB 才有（不給切半的 JSON）。
  - **面向夾** `N/`：本體清單 `X/meta.json` 有 `"ext-original"` 這個鍵（跑著的東西自己的清單才有；原始碼夾的清單沒有，不算），它的 `"ext"` 列了 N（面向），真的 `X/N` 又是資料夾，就有。裡面只有 `.exec`、`.sock` 兩條連結，連到真的 `X/N/.exec`、`X/N/.sock`，真的有才有。例如 eca 的節點夾裡有 `eca/.exec`、`agent/.sock`。名字只認單純的（不帶 `/`、不以 `.`、`@` 開頭、不叫 `meta.json`），別的不理。
  - `.exec`：真的 `X/.exec` 在時連到它；今天的 agent 本體都沒有。
  - `.decl`：真的 `X/.decl`（舊式宣告檔；現在沒有東西寫它，有就照連）。真的 `X/.decl` 是檔或資料夾（連結跟到底）時連到它，`cat .decl/agent.json` 讀到的就是真的；不在、或是指到空的連結就沒有。面向夾裡沒有 `.decl`。
- **撞名時子節點先**：節點帶著 kernel、底下剛好有一隻 proc 叫 `eca`（或 `agent`）時，這個名字給那隻 proc、沒有面向夾；要面向就打 `@real/eca`（例如 `aos exec @real/eca open`）。
- **`@real` 是讓你過去真的位置的：`cd @real` 之後就是真的本體，在那裡寫就是真的寫。** 掛載本身是唯讀的（`mkdir`、`touch`、`echo x > @state` 都被拒）。
- **繞圈**：連結指回路上已經走過的節點（例如 `lp/kernel/procs/back → lp`）不列，`find` 停得下來。同一個真位置在同一個夾裡只出現一次。
- **連結指進掛載本身**（在掛載裡的節點夾打 `aos req K kernel add $PWD` 就會有）：不列，log 記一行 warning；整個掛載不會卡住。

## 多久看得到變化

每個夾的清單留 1 秒（`--cache 秒` 調，0＝每次都讀碟）：proc 增減、登記改了（包括 `ext rm eca`、`ext add eca` 讓面向夾不見、回來），最慢一個快取時間後看得到；掛著時用 `view` 換規則是當場的。1000 個 proc 的 `ls -l` 從原本的約 60 秒變成不到 1 秒。

## 在節點夾裡叫那隻 proc

站在節點夾裡打 `aos req . agent say "hi"`（`.sock` 會把呼叫帶到那隻 proc）。面向夾的連結讓這些也通，跟在真夾裡打的一樣：

```sh
aos exec . eca open -a      # 開 eca 的畫面並接上這個終端機
aos exec eca open -a        # 同一件事（eca 是面向夾）
aos req agent status        # 經 agent/.sock
aos req kernel ls           # 帶著 kernel 的節點，清單有列 kernel 時
```

想少打字，可以自己把這個函式貼進殼設定（`~/.zshrc`、`~/.bashrc`），p9ft 不替你改：

```sh
say(){ aos req . agent say "$*"; }
```

之後在節點夾裡打 `say hello, how are you` 就行。光打 `say`、不用任何設定就能用的做法沒有做。

做不到的：

- 更裡面一層的程式（例如 `agent/mail/.exec`）沒有，只給第一層面向的 `.exec`、`.sock`。
- 程式拿到的 `AOS_OBJ` 是掛載裡的路徑；會存路徑的程式存到的是掛載路徑，卸了就指不到（eca 的 `eca/.exec` 不存）。
- meta 用 `"mapping"` 指到別處的、`AOS_MTPP` 前綴下的 metatable 不帶過來，只帶 `.exec`、`.sock`。
- 撞名時面向夾讓給子節點，打 `@real/<名>`。
- 清單沒列 kernel 的節點沒有 `kernel/` 面向夾，`aos req kernel ls` 不通，打 `aos req @real/kernel ls`。kernel 起來時會自己在 `K/meta.json` 登記 kernel（12-18 起），所以新版起的 kernel 節點都有；舊版起的、還沒用新版重起過的才沒有。

## 卡住或殘留時

- `aos-mount` 掛的：`aos-unmount <掛載點>`（`~/aos/mnt` 可以不寫）；有殼站在裡面時它退 1、列出是誰，加 `--lazy` 才硬卸；殘留的斷掉掛載也卸得掉，順手清掉 `<掛載點>.ctl`。
- `$P/p9ft.sh down` 卸不掉：`fusermount3 -u ~/aos/scratch/p9ft/mnt`；有殼站在裡面時加 `-z`。
- p9ft 跟它的看門行程一起被砍（例如 `kill -9` 兩個都砍）會留下一個斷掉的掛載（Transport endpoint is not connected）。這時 `p9ft.sh status`、`p9ft.sh up`、`p9ft` 都會直接印要打的那行：`fusermount3 -u <掛載點>`；`p9ft.sh down` 也會把它拿掉。只砍 p9ft 本身的話，看門行程會自己卸。

## 檔案

| 檔 | 做什麼 |
|---|---|
| `p9ft` | 主程式：讀選項、掛上、服務到收到 SIGTERM／Ctrl-C |
| `p9ft.sh` | 背景起停：up、down、status、view、unview |
| `aos-mount`、`aos-unmount` | 給人打的掛、卸（裝成 `bin/` 的指令） |
| `mntinfo.py` | 這兩支與 `ctl.py` 共用的：看掛載表、找服務某掛載點的 p9ft 行程、連超過 107 位元組的 socket 位置（`unix_addr`） |
| `fuselow.py` | FUSE 協定（不用 libfuse）：資料夾、連結、唯讀小檔 |
| `tree.py` | 樹長什麼樣：檢視、篩選、往上提、撞名、快取、面向夾 |
| `disk.py` | 怎麼讀真的樹：一步步跟連結（絕不碰到自己的掛載）、登記、符不符合、哪些是面向夾 |
| `rules.py` | 選項與規則夾名的寫法 |
| `ctl.py` | 掛著時換頂層夾的控制 socket（`<掛載點>.ctl`） |
