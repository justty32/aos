線 p9-fuse-tree-1209 的回報：照 kernel 排、可以只留某個介面的唯讀 FUSE 樹原型（使用者 12-09 第 317～320 段），怎麼用、長什麼樣、替他定了什麼、測了什麼。

# 線 p9-fuse-tree-1209 回報：FUSE 樹原型

← [eca-aos 工作夾](../README.md)

**DONE**：做好了，能逛。不用裝任何東西（純 Python 標準庫，直接講 `/dev/fuse` 的協定，經 `fusermount3` 掛上）。只有**一種樹**（照 kernel 一層層往下），同一次掛載擺兩個頂層夾：`normals/` 不篩、`agents/` 只留符合 agent 介面的。在暫存 kernel 上 `test.sh` 38 項 PASS、0 FAIL；對 `~/aos9/run/main` 唯讀掛過一次、看得到 `eca-claude`、已卸掉。

## 1. 使用者要打的幾行

```sh
P=~/repo/aos/wf/ws/eca-aos/p9-fuse-tree-1209
$P/p9ft.sh up                        # 掛起來：根是 ~/aos9/run/main，掛在 ~/.aos/scratch/p9ft/mnt
cd ~/.aos/scratch/p9ft/mnt/normals   # 照 kernel 逛：ls、cd eca-claude …
cd ~/.aos/scratch/p9ft/mnt/agents    # 只看 agent
cd @real                             # 跳到真的位置（每個節點夾裡都有）
aoscall . agent say "hello, how are you"   # 站在節點夾裡直接對那隻下指令（見第 3 節第 6 條）
$P/p9ft.sh down                      # 卸掉（先 cd 出來比較乾淨；沒出來也卸得掉）
```

- 別的 kernel 或別的篩法：`$P/p9ft.sh up --root <kernel 根> --view normals --view agents=agent --view kernels=kernel`。
- 前景跑：`$P/p9ft <掛載點>`，Ctrl-C 就卸。
- **萬一卡住**：`fusermount3 -u ~/.aos/scratch/p9ft/mnt`（有殼站在裡面時加 `-z`）；`$P/p9ft.sh status` 看還在不在。

## 2. 長什麼樣（暫存 kernel 上實跑）

暫存樹：kernel `K` 底下 `department-a`（kernel）、`boss`（agent）；`department-a` 底下 `group-1`（kernel）、`lead-a`（帶 as-kernel 的 agent）；`group-1` 底下 `workman-1`、`workman-2`（agent）；`lead-a` 底下 `helper-1`（agent）。名字照第 128 段的例子取。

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

1. **只有一種樹，篩選是選項**（第 318～320 段）：`--view 名字` 不篩；`--view 名字=介面` 只留符合那個介面的。一個檢視只認一個介面，不做排除、不做多條件。預設兩個頂層夾：`normals`（不篩）、`agents=agent`。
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

`test.sh`（38 項，約 15 秒）：在 `git archive HEAD` 的乾淨複本上起暫存 kernel，假模型 `fake-llm`，照 `tests/nocli.sh` 把 claude／codex／pi 從 PATH 拿掉，開頭清掉 `AOS_*`。測了：兩種檢視的內容、帶 as-kernel 的 agent 底下有下屬、`@real`／`@state`、唯讀（mkdir、touch 被拒）、從節點夾裡 `aoscall . agent say／ask`、`kernel ls`、`state`；新起的 proc 馬上出現、kill 的留著但 `@state`／`.sock` 消失、`rm --kill` 的馬上不見、`kernel add` 的連結出現、站著的節點被刪後 `ls .` 報錯；SIGTERM、Ctrl-C、外面 `fusermount3 -u`、殼站在裡面時 SIGTERM、`kill -9` 都卸乾淨、行程都結束；`--view kernels=kernel`；kernel 停著時照樣能掛、列得出 kernel 留著的 proc、頂層沒有 `@state`、`.sock`；參數錯回 2、掛載點不空拒絕。

沒測：在 `aoscall` 互動介面（zsh）裡站在節點夾 Tab 補完；很多 proc 時的速度（每一層都重新列，往上提的檢視要往下掃整棵）；namespace（其他 mount namespace 看不到這個掛載：只有掛的人那個 namespace 看得到，沒有 `allow_other`，別的帳號也看不到）。

已知的坑：
- **kernel 停著時**：樹照列（`kernel/procs/` 還在），只是沒有 `@state`、`.sock`；`aoscall .` 會回連不上。
- **proc 剛被 kill -9**：`X/state`、`X/.sock` 可能還在（kernel 還沒收），`@state` 會說 running、`aoscall .` 連不上；最上面的 kernel 被 kill -9 也一樣（agent-1207 README 第 297 段那條）。
- **站著的節點被刪**：殼的 cwd 變成不存在的夾，`ls` 報 No such file；`cd ..` 回來就好。
- **原型不釋放節點編號**（FORGET 不處理），長時間掛著逛很多會慢慢吃一點記憶體；卸了重掛就清。
- 根或掛載點彼此在裡面會被拒絕；真的位置若連回掛載點本身，當作不在（不然會自己等自己）。
- 掛起來的瞬間，程式不能自己去碰掛載點（第一版就是在掛好後 `realpath(掛載點)` 卡死自己，已改成掛之前算好）。

## 5. 檔案與 commit

`wf/ws/eca-aos/p9-fuse-tree-1209/`：`p9ft`（主程式）、`fuselow.py`（FUSE 協定）、`tree.py`（樹與篩選）、`p9ft.sh`（起停）、`test.sh`（測試）、這份。每個檔都不到 300 行。程式與這份第一版：commit `f077531de`。
