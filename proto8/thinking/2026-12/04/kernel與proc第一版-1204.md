# kernel 與 proc 介面：第一版（第 3 版，照裁定瘦身）

← [2026-12-04](README.md)｜原話：[aos底下與元表-1204](aos底下與元表-1204.md)（第 9～15 段）｜第一版：[kernel與proc第一版-1204](kernel與proc第一版-1204.md)｜待定：[kernel與proc第一版待定-1204](kernel與proc第一版待定-1204.md)｜第 2 版：[kernel與proc重想-1204](kernel與proc重想-1204.md)、[kernel與proc待定-1204](kernel與proc待定-1204.md)

（暫存原檔在公司機 `~/.aos/scratch/ideas-1204/seg9/v3/`（含小試驗 `demo/`），fable 擬；eca-aos 12-04 抄進來，只改了檔名互指與這行導覽。）

2026-12-04，fable 寫；依據使用者 12-04 第 9～15 段（逐字在 [aos底下與元表-1204](aos底下與元表-1204.md)）；這是第 3 版，第 2 版是 [kernel與proc重想-1204](kernel與proc重想-1204.md)。要使用者定的在 [kernel與proc第一版待定-1204](kernel與proc第一版待定-1204.md)。
**除了標「定」並附出處的，全部是【擬】。** 使用者說「我以為」「感覺」的兩句（第 15 段）照它寫，標成「看法」，還不是條文。沒有改 repo；小試驗在 `~/.aos/scratch/ideas-1204/seg9/v3/demo/`（第 7 節）。

## 0. 結論

1. **第一版只有兩個動作：起、kill。**（第 14 段：「普通人只要知道我能起、能kill，就這樣」）起＝call 那個東西，或 call 某個 kernel 的 `exec`。kill＝寫那個 kernel 的 `procs_ctl`。
2. **kernel 必須的只有 `exec`（定，第 15 段）。** 可選的四樣：名冊 `procs/`、`procs_ctl` 的 `kill`、`procs_ctl` 的 `add`、給裡面的 proc 用的入口。
3. **名冊只有活著的。** 一格在就是活著；被 kill、自己結束、當掉，那一格就沒了。沒有 `forget`、沒有死掉的格、沒有 `status`、名冊不記結束碼。
4. **結束碼只有一個去處：起它的那次 call 的回傳。** 背景起的也一樣（試過）。
5. **`add`＝在名冊放一個連結**，指到一個已經在跑、有 `.aos/proc` 的夾。納入之後 kernel 能做的只有：列出來、用名字走到它、kill 它。`stop`／`start` 不經 kernel，是那隻自己 `ctl` 的事，整件延後。
6. **proc 介面第一版剩三樣**：`.aos/proc`（必須）、`ctl`、`state`。第 2 版加的 `status` 拿掉、`src` 延後。
7. 跟舊裁定不合的有兩處（死掉的格、被 add 的服從程度），列在 [kernel與proc第一版待定-1204](kernel與proc第一版待定-1204.md)，沒有默默改。

## 1. call

| 目標 | call 它做什麼 | 出處 |
|---|---|---|
| 普通檔案，可執行 | exec（Linux 的 fork＋execve） | 定，第 10 段 |
| 資料夾 | 只看 `X/.aos/.meta/call`（執行檔、腳本或指到它的連結）；沒有就不能 call | 定，第 13 段（題 2 甲） |
| 其他（socket、具名管道、json 節點、記憶體） | 隨意；第一版＝不能 call | 第 10、11 段「隨意」「搞不好就是別的」 |
| 不可執行、沒有入口／不存在 | 退出碼 126／127 | 【擬】 |

- **call `X/m`**：先照定的查找順序（`X/.aos/<介面>`、物件本身、`.meta/index`）找到 `m` 在哪，再照上表分派。call `X` 自己不經過查找。
- **繼承**：被 call 的那隻拿到呼叫者的 namespace、cgroup、權限、環境變數、cwd、stdin／stdout／stderr。這些 Linux 的 fork 本來就給，kernel 不用做事（第 10 段：「用自己頭上的kernel，自己所處的環境，起另一個proc」）。只有 `AOS_SELF`、`AOS_NAME` 不算數（12-03 定的 `AOS_NAME_PID` 規則）。
- **同步**：參數與 stdin 進去，stdout 與退出碼回來。不等是呼叫者自己的事（殼的 `&`）；退出碼還是回到那次 call。
- **算誰的（定，第 12 段，題 1 甲）**：直接 call 出來的算呼叫者的一部分，名冊不多一格。它想被管，就自己擺夾、再 `add`（第 12、13 段；這個讀法使用者沒有單獨回，見 [kernel與proc第一版待定-1204](kernel與proc第一版待定-1204.md) 第 1 條）。
- **起在別的 kernel 上**＝call 那個 kernel 的 `exec`，它本身是一次普通的 call。**root**＝呼叫者在 aos 外面的那次 call 起出來的，頭上是 Linux。

## 2. kernel

**kernel＝call 它的 `exec`，就能讓一個東西在它給的環境裡跑起來。** 必須只有 `exec`（定，第 15 段）；最重要的是 namespace，其他隨意（定，第 2 段）。活的 kernel 自己也是一隻 proc。

**`exec` 為什麼「幾乎算是語法糖」**（第 13 段；以下讀法【擬】）：`K/exec X` 拆開是三步——組 K 的環境、在裡面 call X、K 有名冊的話把起出來的那隻放進名冊。後兩步就是「call 再 add」，呼叫者自己也做得到，所以是糖。它同時是「正規的起 proc 方式」：一步做完、父親是 K、不會有「起了還沒進名冊」的空檔。進不進名冊、名字怎麼取，由 K 自己定義（proto9 第 18 條，定）；建議進，名字 K 取。因為死了就沒了（第 3 節），全部進名冊也不會積。

| 可選的 | 做什麼 | 要被管的那隻具備什麼 | 沒有的後果 |
|---|---|---|---|
| `procs/` | 名冊。`procs/<名>` 走進去就是那隻的夾；只列活著的 | `.aos/proc`（K 起的由 K 擺） | 不知道底下有誰，退回 `ps`、`/proc`（12-01 定） |
| `procs_ctl` 的 `kill <名>` | 現在就收：對那一格 `.aos/proc` 指到的行程送 SIGKILL | 只要 `.aos/proc`；不用它配合，卡住也收得掉 | 用 Linux 的 `kill <PID>` |
| `procs_ctl` 的 `add <名> <路徑>` | 把一個已經在跑、具有 aos proc 介面的東西納入管理（第 12、13 段） | `<路徑>/.aos/proc` 走得進一支活的行程 | 名冊上只有 K 自己起的 |
| `/.aos/kernel/…`（放進裡面的入口） | 裡面的 proc 才 call 得到頭上的 `exec`、寫得到 `procs_ctl` | — | 裡面的只能直接 call（算自己的一部分），沒辦法 add 自己（11-29 定：選配） |

`procs_ctl` 第一版只有 `kill`、`add` 兩個字，一行一道，寫進去不等（11-25 定）。起東西只走 `exec`，`procs_ctl` 不再收 `exec`。

### `add` 推到底

- **它做的事**：確認 `<路徑>/.aos/proc` 走得進去、名字沒有被活著的佔走，然後在 `procs/` 放一個連結 `<名> -> <路徑>`。就這樣。
- **不換環境**：一隻 proc 在哪些 kernel 上，起之前就定好（proto9 第 22 條，定，11-27）。所以 add 給的是「有名字、列得到、kill 得到」，不是環境。**名冊上的不一定跑在這個 kernel 的環境裡**；第 2 版「位置就是歸屬」對 add 進來的不成立。
- **kill 靠 `.aos/proc` 的 PID，不靠它的 `ctl`**：`.aos/proc` 是 aos proc 唯一的必須（12-03 定），所以「具有 aos proc 介面」就一定 kill 得到。跟 11-25 定的分法一樣：強制的歸 kernel，客氣的寫它自己的 `ctl`。
- **`stop`／`start`**（第 15 段，看法：「感覺也是需要那個掛著的proc具備相關介面」）：名冊既然走得到它的夾，要停就直接對 `procs/<名>/ctl` 說，kernel 不用轉手。第一版 `procs_ctl` 不收這兩個字；整件延後（第 14 段）。
- **沒有 aos proc 介面的不能 add**（第 13 段字面）。門檻很低：替一支普通行程建一個夾、放 `.aos/proc -> /proc/<PID>`，兩行就有，誰都能替它擺。所以 `add` 只收路徑，不收單獨一個 PID。
- 邊緣：
  - **誰能寫 `procs_ctl`，誰就能借 kernel 的權限 kill。** 同帳號下沒有差別（本來就 kill 得到）；kernel 權限較大時才有差。11-25 定過「它自己說服從到哪」，這裡讀成「被 add 就是同意被 kill」，請確認（[kernel與proc第一版待定-1204](kernel與proc第一版待定-1204.md) 題 B）。
  - **只收得到那一支行程。** 它直接 call 出來的那些，沒有 cgroup 圈著就留下來（試過）。K 自己起的可以開 cgroup 一起收，是 K 的自由。
  - **PID 會被重用**：K 在 add 當下拿一個 pidfd，之後 kill 與「它死了沒」都用它，不會打到別人（實作，不是介面；試過）。
  - **跨 PID namespace** 的 `.aos/proc` 在 K 眼中會指到別的行程；第一版 add 只對同一個 PID namespace 成立。
  - 同一隻可以被 add 進兩個 kernel、有兩個名字；被 add 的那隻不一定知道自己叫什麼。自擔。

## 3. kill 後就沒了

使用者的看法（第 15 段）：「我以為kill後就直接沒了，不需要forget」。推到底的一句話：**名冊只有活著的；一格的 `.aos/proc` 走不進去，就等於沒有這一格。**

| 狀況 | 那一格 | 誰發現 |
|---|---|---|
| `kill <名>` | 行程一死就整格拿掉（試：2～7 ms）。「kill 成了沒」＝那格不見了；kill 一個不在的名字＝本來就成了 | kernel |
| K 起的，自己結束或當掉 | 一樣當場拿掉 | kernel：它是父親，Linux 會通知 |
| add 進來的，自己結束或當掉 | 拿掉連結；它自己的夾留不留是它的事 | kernel：等 pidfd 的通知，不用輪詢、不用對方配合（試過）。做不到的 kernel 等下次碰名冊時清 |
| kernel 自己死了 | 沒人清，格留著 | 沒有人。讀的人看 `.aos/proc` 還是判得對（試過） |
| 起不來 | 沒有格 | 呼叫者：退出碼 125（kernel 自己失敗）／126／127 |

所以規則寫成「以 `.aos/proc` 為準」，不寫成「kernel 保證會清」：kernel 死了、或忙不過來時，這句還是對的。

**結束碼**：

- 同步 call 直接拿到。背景起的（`K/exec X &`）那次 call 還掛在呼叫者手上，`wait` 一樣拿到（試：kill 之後呼叫者拿到 137，名冊上什麼都沒留）。
- 起的人不等就走了，結束碼就沒了。跟 Linux 一樣。
- add 進來的，kernel 本來就拿不到：Linux 只把結束碼給真正的父親（試過）。「名冊記結束碼」對 add 進來的從來做不到。
- 想留死因的 kernel 可以自己寫 log，是它的事，不進介面。

**連帶**：K 起的那一格是真的夾，也是那隻的 `AOS_SELF`；整格拿掉時，它寫在裡面的東西一起沒了。要留的放別處（11-25 定的詞：身體沒了就走不到，要留的放 persists；怎麼擺是後續）。

## 4. proc 介面第一版

| 成員 | 級 | 誰擺 |
|---|---|---|
| `.aos/proc -> /proc/<PID>` | 必須（12-03 定：動態只看它） | K 起的：K。其他（root、直接 call 出來想被管的）：自己 |
| `ctl`、`state` | 進主架構才要（12-04 第 7 段定：歸 aos proc） | 自己。沒有的後果：只能被 kill，不能客氣地叫它做事、看不到它在做什麼 |
| `AOS_SELF`、`AOS_NAME`、`AOS_NAME_PID` | K 起、有格的才有（12-03 定：誰起它誰設） | K |
| `.aos/decl`、`.aos/.meta/call` | 可選 | 自己 |

第一版不規定 `ctl` 一定要收哪些字（停、繼續是後續）。`status` 拿掉：它記的名字就是格的名字、PID 在 `.aos/proc`、活著沒就是格在不在，結束碼不記。`src` 延後：它是為「再起、搬走」準備的。

## 5. 例子

```
人在殼裡（aos 外面）
└ call ~/src/rootk                    → root。頭上＝Linux；自己擺 .aos/proc
  └ root： $AOS_ROOT/exec ~/src/sandbox → k1。進 root 的名冊
    └ k1： 自己的 exec ~/src/agent      → alice。進 k1 的名冊
      ├ alice 直接 call /usr/bin/rg     → 算 alice 的一部分，不在名冊
      └ alice 直接 call ~/src/agent     → 副手。它自己擺夾、add 之後，名冊多一格 helper

$AOS_ROOT/
├── .aos/proc -> /proc/4100           root 自己擺
├── exec                              必須
├── procs_ctl                         可選：kill、add
└── procs/
    └── k1/                           真夾（root 起的）＝k1 的 $AOS_SELF
        ├── .aos/proc -> /proc/4200   root 擺
        ├── ctl  state                k1 自己答
        ├── exec  procs_ctl
        └── procs/
            ├── alice/                真夾（k1 起的）：.aos/proc、ctl、state、say、ask…
            └── helper -> /run/user/1000/helper-4410/    add 進來的：一個連結
```

`echo "kill alice" > $AOS_ROOT/procs/k1/procs_ctl` 之後：`procs/alice` 不見了。`rg` 與 `helper` 還活著（k1 沒開 cgroup 的話）；`helper` 那格還在，因為它自己還活著。

## 6. 第 2 版 → 第 3 版

| | 哪些 | 依據 |
|---|---|---|
| **留下** | call 的分派、繼承、同步；直接 call 算呼叫者的一部分；資料夾只看 `.meta/call`；`exec` 是唯一的必須；`procs/`、`procs_ctl` 這兩個名字；`.aos/proc`、`ctl`、`state`；`AOS_SELF` 的規則；起在別的 kernel＝call 它的 `exec`；root 的定義；K 起的那隻的夾就是名冊那一格 | 第 10、12、13、15 段與 12-03 的定 |
| **拿掉** | 死掉的格留著；`forget`；`status`（`aos_phase`、`aos_code`、`aos_reason`、`aos_parent`）；起不來的格留著寫 `failed`；`procs_ctl` 的 `exec <名字>`；「會記生死的 kernel」那一級（題 4 甲的四樣） | 第 15 段（題 4 定乙；「kill後就直接沒了，不需要forget」是看法） |
| **延後** | 停與繼續（`stop`／`start`，要那隻自己有介面）；停著的格再 call 一次就回來；`src`；兩種樹同一套佈局、整棵搬走（遠期）；殘留（root 被 `kill -9`、add 進來的留下的夾）；服從程度與擋冒名；機制與環境的宣告（等 decl 新格式）；「其他東西」被 call；起的時候指定名字；只從名冊拿掉不殺 | 第 14、15 段 |
| **新的** | `add`＝放連結；名冊只有活著的、以 `.aos/proc` 為準；結束碼只回給那次 call | 第 12、13、15 段推出來的【擬】 |

第 14 段的「停」我讀成「還活著、暫停」（Linux 的 SIGSTOP 那種）；第 2 版的 `stopped` 是「結束了」。第 3 版裡結束了就是沒了，暫停是後續，兩個不再共用一個字。

## 7. 試過的

`~/.aos/scratch/ideas-1204/seg9/v3/demo/run3.sh`（玩具 kernel `k3.py` 122 行，入口 `kexec3.sh`，自己擺夾的 proc `ext3.sh`；跑一次約 4 秒；舊的 `demo/` 沒動）：

- 經 `K/exec` 背景起一隻，`kill` 它：7 ms 後那格不見；背景那次 call 拿到 137。
- K 起的自己結束（退 3）：呼叫者拿到 3，名冊當場空了。
- 一支沒有任何 kernel 起的 proc 自己擺夾，`add bob` 之後 `procs/bob` 是連結，走得到它的 `state`。沒有 `.aos/proc` 的夾、`.aos/proc` 斷掉的夾、已經有活著的同名：三種 add 都被拒。kill 不在的名字：沒事。
- `kill bob`：2 ms 後連結不見；kernel 拿不到它的結束碼；它自己的夾還在、`.aos/proc` 是斷的；它直接 call 出來的那支還活著。
- add 進來的自己結束（退 5）：起它的人拿到 5；kernel 1 ms 後拿掉那格，結束碼一樣拿不到。
- `kill -9` kernel 之後再死一隻：名冊還列著兩格，沒人清；逐格看 `.aos/proc`，活的死的判得對。

沒試的：cgroup（「連它的一部分一起收」）、跨 PID namespace 的 add、PID 被重用的情形（只用了 pidfd，沒有製造重用）、kernel 的 `exec` 把呼叫者的 stdin／stdout 接過去。
