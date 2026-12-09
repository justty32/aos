線 p9-fuse-tree-1209 的回報：照 kernel 排、可以只留某個介面的唯讀 FUSE 樹原型（使用者 12-09 第 317～320 段），怎麼用、長什麼樣、替他定了什麼、測了什麼。

# 線 p9-fuse-tree-1209 回報：FUSE 樹原型

← [eca-aos 工作夾](../README.md)

**DONE**：做好了，能逛。不用裝任何東西（純 Python 標準庫，直接講 `/dev/fuse` 的協定，經 `fusermount3` 掛上）。只有**一種樹**（照 kernel 一層層往下），同一次掛載擺兩個頂層夾：`normals/` 不篩、`agents/` 只留符合 agent 介面的。在暫存 kernel 上 `test.sh` 66 項 PASS、0 FAIL；**第三版（第 327～330 段）：掛著時 `p9ft.sh view`／`unview` 當場換夾（甲），`have=…`、`nohave=…` 當夾名隨打隨有（乙）**；**第二版（第 324、325 段）加了 `--have`、`--nohave`、`--view` 可用逗號列**；對 `~/aos9/run/main` 唯讀掛過一次、看得到 `eca-claude`、已卸掉。

## 1. 使用者要打的幾行

```sh
P=~/repo/aos/proto9/tool/p9ft     # 第四筆起搬到這裡
$P/p9ft.sh up                        # 掛起來：根是 ~/aos9/run/main，掛在 ~/.aos/scratch/p9ft/mnt
cd ~/.aos/scratch/p9ft/mnt/normals   # 照 kernel 逛：ls、cd eca-claude …
cd ~/.aos/scratch/p9ft/mnt/agents    # 只看 agent
cd @real                             # 跳到真的位置（每個節點夾裡都有）
aoscall . agent say "hello, how are you"   # 站在節點夾裡直接對那隻下指令（見第 3 節第 6 條）
$P/p9ft.sh down                      # 卸掉（先 cd 出來比較乾淨；沒出來也卸得掉）
```

- 選項（第 324、325 段；`p9ft.sh up` 後面的照原樣交給 `p9ft`）：
  ```sh
  $P/p9ft.sh up --view normals,agents=agent,kernels=kernel        # 三個頂層夾
  $P/p9ft.sh up --have agent --view all,k=kernel                  # 全部只留 agent；k 再只留同時是 kernel 的
  $P/p9ft.sh up --nohave llm,kernel --view plain                  # 是 llm 或 kernel 的都拿掉
  $P/p9ft.sh up --root <別的 kernel 根> --have agent,eca --view ecas
  ```
  換全域的 `--have`／`--nohave` 要先 `down` 再 `up`（已經掛著時 `up` 不重掛）。
- 掛著時當場換夾（第 327、328 段，甲）：
  ```sh
  $P/p9ft.sh view                  # 列出現在的夾與規則（最後兩行是全域的 have、nohave）
  $P/p9ft.sh view agents=kernel    # 把 agents 這個夾的規則換掉；站在裡面的殼下一次 ls 就是新的
  $P/p9ft.sh view tmp=eca          # 當場多一個夾（逗號可一次列幾個：view a,b=x）
  $P/p9ft.sh view agents           # 沒有 =介面：改成不另外篩
  $P/p9ft.sh unview tmp            # 當場拿掉一個夾
  ```
- 夾名寫成規則、不用宣告（第 329、330 段，乙）：
  ```sh
  cd ~/.aos/scratch/p9ft/mnt/have=agent,eca         # 只留同時是 agent 和 eca 的
  cd ~/.aos/scratch/p9ft/mnt/nohave=kernel
  cd ~/.aos/scratch/p9ft/mnt/have=agent,nohave=kernel     # 不用引號的寫法
  cd ~/.aos/scratch/p9ft/mnt/'have=agent;nohave=kernel'   # 他給的寫法，要引號（不然 ; 把指令切成兩個）
  ```
- 前景跑：`$P/p9ft <掛載點>`，Ctrl-C 就卸。
- **萬一卡住**：`fusermount3 -u ~/.aos/scratch/p9ft/mnt`（有殼站在裡面時加 `-z`）；`$P/p9ft.sh status` 看還在不在。

## 2. 長什麼樣（暫存 kernel 上實跑）

暫存樹：kernel `K` 底下 `department-a`（kernel）、`boss`（只是 agent）；`department-a` 底下 `group-1`（kernel）、`lead-a`（agent 也是 kernel）；`group-1` 底下 `workman-1`（agent 也是 kernel）、`workman-2`（只是 agent）；`lead-a` 底下 `helper-1`（agent 也是 kernel）。「agent 也是 kernel」的用原型的 `defs/alice`（帶 as-kernel，起來就有 `kernel/procs/`），「只是 agent」的用 `defs/human`。名字照第 128 段的例子取。

```
$ cd tmnt && ls
    agents
    normals
$ cd tmnt/normals && ls
    @real  @state  boss  department-a
$ cd tmnt/normals/department-a && ls -l
    @real -> /home/guanyu/.aos/scratch/p9ft/K/kernel/procs/department-a
    @state -> /home/guanyu/.aos/scratch/p9ft/K/kernel/procs/department-a/state
    group-1
    lead-a
$ cd tmnt/normals/department-a/group-1 && ls
    @real  @state  workman-1  workman-2
$ cd tmnt/agents && ls                    # department-a、group-1 不是 agent：拿掉，底下的往上提
    @real  @state  boss  lead-a  workman-1  workman-2
$ cd tmnt/agents/lead-a && ls -A          # lead-a 是 agent 也是 kernel：它的下屬留在它底下
    .sock  @real  @state  helper-1
$ cd tmnt/normals/department-a/group-1/workman-1 && aoscall . agent say 'hello, how are you'; echo exit $?
    m1
    exit 0
```

對 `~/aos9/run/main`（16:14，唯讀，看完就卸）：`normals/`、`agents/` 底下都是 `eca-claude` 一隻；`normals/eca-claude` 裡只有 `@real`、`@state`（它雖然有 `kernel/procs/`，但是空的）。

## 3. 替使用者定的事

1. **只有一種樹，篩選是選項**（第 318～320 段；第二版照第 324、325 段，頂層的讀法）：
   - `--have a,b,c`：整個掛載只留**同時符合** a、b、c 的節點。
   - `--nohave q,k`：符合 q、k **任一個**的就拿掉。
   - `--view p1,p2,p3=x`：頂層夾的清單，逗號分開，`--view` 給幾次都收。`p1` 只套全域的 `--have`／`--nohave`；`p3=x` 再加上只留符合 x 的。一個夾只能寫一個介面（`p3=x+y` 回 2），也沒有各夾自己的 nohave。
   - 都不給時預設 `normals,agents=agent`。
   - **當場換（甲）**：`p9ft.sh view`／`unview` 經掛載點旁邊的控制 socket `<掛載點>.ctl`（預設 `~/.aos/scratch/p9ft/mnt.ctl`，權限 600）把話交給掛著的那隻；按掛載點找，不找行程、不放進唯讀的樹裡。`view` 不帶參數＝列出；`view 名字=介面` 換或加；`view 名字` 改成不另外篩；逗號一次列幾個。全域的 `--have`／`--nohave` 照樣疊在新規則上。沒掛著時：一行 `error: no p9ft is running on …`、返回 1。拿掉不在的夾：返回 1、列出現有的；**不准拿掉最後一個夾**（返回 1，先加一個再拿）；寫錯回 2；這些都什麼都不改。當場改全域的 `--have`／`--nohave` 沒做（他沒要）；做得到，控制 socket 多收兩個字、把每個夾的規則重算就好。
   - **規則當夾名（乙）**：掛載點底下 `have=…`、`nohave=…` 的夾隨打隨有，`ls` 不列。寫法：用 `;` 分兩段（`have=a,c;nohave=b`，他給的，殼裡要引號），或不用引號的別名 `have=a,c,nohave=b`（逗號分開的每一個字，帶 `=` 的開新的一組，不帶的接前一組；介面名不收 `=`，不會混）。順序不拘，同一個鍵只能出現一次。跟全域的 `--have`／`--nohave` 疊加。宣告的夾名本來就不收 `=`，不會撞。寫錯（不認得的鍵、空的、介面名有怪字、同鍵兩次）就當不存在：No such file or directory。裡面的節點、`@real`、往上提都跟宣告的夾一樣。我原本想用 `+` 接兩段，改照他的 `;` 與頂層建議的逗號。
   - 寫錯回 2、一行英文說明是哪一個：介面名字只收英文字母、數字、`_`、`-`；夾名不能有 `/`、`=`、`,`，也不能以 `.`、`@` 開頭；夾名重複；同一個介面同時在 `--have` 與 `--nohave`（那就什麼都不剩）。
2. **被篩掉的中間節點：往上提**（hoist）。不符合的節點不出現，它底下符合的接到它原本的位置。另一種做法是**留著當路過的夾**（例如 `agents/department-a/group-1/workman-1`，路過的夾裡不放 `.sock`），這版沒做，他試了想要再加。往上提時撞名，後來的叫 `名字@上一層名字`。
3. **「符合 kernel 介面」怎麼判：只讀檔**——`X/kernel/procs` 是資料夾（kernel 第14條）。符合的才往下逛，底下是 `X/kernel/procs/` 裡的每一項；不符合的是葉子。
4. **「符合 agent 介面」怎麼判：只讀檔**——`X/agent` 是資料夾（領域夾，基礎通用規範・呼叫第9條）。別的名字 N 也一樣，看 `X/N` 是不是資料夾，所以 `--view x=eca`、`x=llm` 也能用。規範沒有 kernel、agent 的介面檔（`$AOS_HOME/iface/` 只有 tooldef、tool、tools），所以沒走介面通用規範的檢查程式。**一個呼叫都沒發**（判斷與列樹只有 stat、listdir、readlink）。停了的 agent（`state`、`agent/status` 已拿掉）照樣算 agent，因為 `X/agent/` 夾還在。
5. **節點夾裡放什麼**：子節點（資料夾）＋ `@real`（連到真的位置，絕對路徑，`cd @real` 就過去）＋ `@state`（連到真的 `X/state`；停了就沒有這個連結，`cat @state` 看 running）＋ `.sock`（連到真的 `X/.sock`，藏著）。`@` 開頭的名字留給這些，`.` 或 `@` 開頭的 proc 不列。
6. **站在節點夾裡直接下指令：做得到，但要經 `aoscall`**。`aoscall .`（或在 `aoscall` 介面裡直接打 `agent say "…"`）找法照基礎通用規範・呼叫第4條找到藏著的 `.sock` 連結，連過去就是那隻 proc 本身。第 128 段那樣光打 `say "…"` 做不到：`say` 不是 shell 認得的指令，agent 那邊收的也是 `agent say …`，FUSE 只提供檔案、不會替他補 `agent`；替代打法是 `aoscall . agent say "…"`，或先打 `aoscall` 進那個介面再打 `agent say "…"`。
7. **每次都現讀**：沒有快取（項目與屬性的有效時間都是 0 秒），proc 增刪後馬上看得到。
8. **連結與繞圈**：`kernel add` 進來的連結照樣往下逛；同一個真的位置在同一個檢視裡只出現一次（防繞圈），最深看 16 層。
9. **夾名**：`normals`（他給的）、`agents`（我取的）；掛載點預設 `~/.aos/scratch/p9ft/mnt`，kernel 根預設 `~/aos9/run/main`。
10. **卸載**：SIGTERM、Ctrl-C、SIGHUP 都卸；有殼站在裡面時改用 lazy 卸（`-u -z`），3 秒後自己結束；被 `kill -9` 時由一隻掛載前就 fork 好的小看門行程卸（它在 p9ft 一結束就收工，不會留下來）。`fusermount3` 自帶的 `auto_unmount` 在這台（3.14、WSL）`kill -9` 後**沒有卸**，所以沒用它。

## 4. 測了什麼、沒測什麼、已知的坑

`test.sh`（66 項，約 20 秒）：在 `git archive HEAD` 的乾淨複本上起暫存 kernel，假模型 `fake-llm`，照 `tests/nocli.sh` 把 claude／codex／pi 從 PATH 拿掉，開頭清掉 `AOS_*`。測了：兩種檢視的內容、帶 as-kernel 的 agent 底下有下屬、`@real`／`@state`、唯讀（mkdir、touch 被拒）、從節點夾裡 `aoscall . agent say／ask`、`kernel ls`、`state`；新起的 proc 馬上出現、kill 的留著但 `@state`／`.sock` 消失、`rm --kill` 的馬上不見、`kernel add` 的連結出現、站著的節點被刪後 `ls .` 報錯；SIGTERM、Ctrl-C、外面 `fusermount3 -u`、殼站在裡面時 SIGTERM、`kill -9` 都卸乾淨、行程都結束；`--view kernels=kernel`；第二版：`--have agent,kernel` 要兩個都符合、`--nohave llm,kernel` 任一個就拿掉、`--have` 和 `k=kernel` 疊加、逗號列夾加上重複給 `--view`、六種寫錯的錯誤訊息；第三版：`view` 列出、`view agents=kernel` 後 `ls` 立刻變、站在那個夾裡的殼下一次 `ls` 是新的、一次加兩個夾、`view agents` 改成不篩、`unview`、拿掉不在的夾回 1、拿掉最後的夾被拒、寫錯回 2、沒掛著回 1；`have=agent` 不宣告也能進但 `ls` 不列、`have=agent,kernel`、`nohave=kernel`、`'have=agent;nohave=kernel'` 與 `have=agent,nohave=kernel` 結果一樣、規則夾裡 cd 與 `@real`、寫錯是 No such file、和 `--have kernel` 疊加；kernel 停著時照樣能掛、列得出 kernel 留著的 proc、頂層沒有 `@state`、`.sock`；參數錯回 2、掛載點不空拒絕。

沒測：在 `aoscall` 互動介面（zsh）裡站在節點夾 Tab 補完；很多 proc 時的速度（每一層都重新列，往上提的檢視要往下掃整棵）；namespace（其他 mount namespace 看不到這個掛載：只有掛的人那個 namespace 看得到，沒有 `allow_other`，別的帳號也看不到）。

已知的坑：
- **kernel 停著時**：樹照列（`kernel/procs/` 還在），只是沒有 `@state`、`.sock`；`aoscall .` 會回連不上。
- **proc 剛被 kill -9**：`X/state`、`X/.sock` 可能還在（kernel 還沒收），`@state` 會說 running、`aoscall .` 連不上；最上面的 kernel 被 kill -9 也一樣（agent-1207 README 第 297 段那條）。
- **站在被 `unview` 拿掉的夾裡**：下一次 `ls` 報 No such file（同節點被刪），`cd ..` 回掛載點就好；同名的夾再 `view` 回來，殼原地 `ls` 又看得到。
- **被 `kill -9` 時** `<掛載點>.ctl` 留著；下一次 `up` 發現沒人回就換掉它，不用手動清。
- **站著的節點被刪**：殼的 cwd 變成不存在的夾，`ls` 報 No such file；`cd ..` 回來就好。
- **原型不釋放節點編號**（FORGET 不處理），長時間掛著逛很多會慢慢吃一點記憶體；卸了重掛就清。
- 根或掛載點彼此在裡面會被拒絕；真的位置若連回掛載點本身，當作不在（不然會自己等自己）。
- 掛起來的瞬間，程式不能自己去碰掛載點（第一版就是在掛好後 `realpath(掛載點)` 卡死自己，已改成掛之前算好）。

## 5. 檔案與 commit

（第四筆起程式在 `proto9/tool/p9ft/`，這夾只留這份回報）原本在 `wf/ws/eca-aos/p9-fuse-tree-1209/`：`p9ft`（主程式）、`fuselow.py`（FUSE 協定）、`tree.py`（樹與篩選）、`ctl.py`（掛著時換夾的控制 socket）、`p9ft.sh`（起停）、`test.sh`（測試）、這份。每個檔都不到 300 行。第一版 commit `f077531de`；第二版（`--have`、`--nohave`、`--view` 逗號）`f7b3d077b`；第三版（甲、乙）見交件訊息。

## 第四筆：搬進 proto9/tool（使用者 12-09 第 331、332 段）

- **放哪**：`proto9/tool/p9ft/`，自成一個子夾，六個檔（`p9ft`、`fuselow.py`、`tree.py`、`ctl.py`、`p9ft.sh`、`test.sh`）是搬過去的，原夾只留這份回報。沒放進 `base/`（那裡一支一夾、照 tooldef 包給 agent），也沒動 `lib/aostool/`：它給人用、不包 tooldef，跟 README 裡「給人用的：`aoscall` 介面」同一類，所以在 README 那節後面補了一節「給人用的：`p9ft/` 掛樹」，「夾裡有什麼」的樹多一行 `p9ft/`。
- **路徑**：程式都照自己所在的夾找同伴（`p9ft` 用 `realpath(__file__)`，`p9ft.sh`、`test.sh` 用 `$(dirname "$0")`，`test.sh` 用 `git rev-parse` 找 repo 頂端），搬了不用改；預設掛載點 `~/.aos/scratch/p9ft/mnt`、預設根 `~/aos9/run/main`、控制 socket `~/.aos/scratch/p9ft/mnt.ctl` 都沒變。
- **使用者現在要打的**：
  ```sh
  P=~/repo/aos/proto9/tool/p9ft
  $P/p9ft.sh up                      # 或加 --have / --nohave / --view
  cd ~/.aos/scratch/p9ft/mnt/normals # 或 agents、have=agent,nohave=kernel、'have=agent;nohave=kernel'
  $P/p9ft.sh view agents=kernel      # 掛著時換；view 列出、view tmp=eca 加、unview tmp 拿掉
  $P/p9ft.sh down                    # 卡住：fusermount3 -u ~/.aos/scratch/p9ft/mnt
  ```
- **測試**：新位置 `proto9/tool/p9ft/test.sh` 整套重跑 66 PASS、0 FAIL（跟搬之前一樣）。**沒接進 `proto9/tool/test.sh`**（照頂層的傾向：那支的 113 是別的線的基準，沒動它），p9ft 的單獨跑。新加：沒有 `/dev/fuse` 或 `fusermount3` 時印 `SKIP: …` 與 `TOTAL: 0 PASS, 0 FAIL (skipped)`、退 0（用拿掉 `fusermount3` 的 PATH 試過）。
- **第 6 點，唯讀查的**：`proto9/install/install` **不會**把 p9ft 帶進版本夾。它從 `proto9/tool` 只抄 `base/`（→ `$AOS_HOME/tool/base/`）與 `lib/aostool/`（→ `$AOS_HOME/lib/aostool/`）兩處（`install` 第 71～74 行），不是整夾抄；所以下次裝新版，`~/aos9/home-…` 裡不會有 p9ft，使用者照舊從 repo 跑。要它進版本夾得另外改安裝程式（沒改）。
- **替他定的**：放 `proto9/tool/p9ft/`（理由見上）；測試不算進工具包的數字、沒 FUSE 就跳過；不進安裝。
