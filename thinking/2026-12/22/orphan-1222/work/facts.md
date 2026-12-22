orphan-1222 第 1 步的事實：scratch 實驗（kernel 被 kill -9 再起）看到什麼，kernel 怎麼記 proc、靠什麼認舊行程，相關的別塊。

# 事實

← [README](../README.md)

## 實驗（scratch `~/aos/scratch/orphan-1222/t1`，HEAD 140bae837）

腳本 `~/aos/scratch/orphan-1222/exp/run.sh`、`run2.sh`，輸出 `out1.txt`、`out2.txt`（不進 repo）。最上層 kernel R 底下 exec 一個 kernel `k1`，k1 底下 exec `lr`（bash 起 `sleep 900 &` 再 `exec sleep 901`）。

| 步 | 看到的 |
|---|---|
| `kill -9` k1 | R 的 `ls -l`：`k1 stopped`。lr 兩支行程都活著，父行程變成 WSL 的 `/init`（pid 895），pgid、sid 都是 lr 自己的。 |
| R `start k1` | k1 的 log：`lr was running when this kernel was cut off: it starts again with the sleeping ones`，接著 `lr did not wake: ... pid 1229995 is alive ...: not started a second time`。`ls -l` 寫 `lr sleeping`，`ls -j` 沒有 pid。實際上 lr 在跑。 |
| k1 `kill lr` | 退 0，lr 改記 `stopped`；行程沒被碰，還活著。 |
| k1 `start lr` | 退 1：舊的還活著，不起第二支（此時還靠記住的 pid 認得出）。 |
| R `kill k1`（正常停） | k1 照規矩把「跑著的」放去睡；lr 不在它眼裡，照樣活著。 |
| 再 `start k1`、`start lr` | **起了第二支**：舊的 1229995 和新的 1239880 同時在同一個根上跑。前一步 `kill` 把名冊的 `pid` 清成 null，lr 又沒有 `.sock`，`still_there` 兩樣都認不出。 |

結論：
1. 缺口不只在 `registry: off`（`main-detail-restart.md:30` 那條）。名冊開著（預設）時 kernel 認得名字、記得 pid，但只用來「不起第二支」；舊行程沒人收、`ls` 說它在睡、`kill` 說成功卻沒殺。
2. 有一條真的違規：對「睡著的孤兒」`kill` 之後 pid 被丟掉，下一次 `start` 在同一個根上起第二支（規範 impl.md「never two on one root」）。只在 proc 沒開 `.sock` 時發生；開著 `.sock` 的會被 `sock_answers` 擋下。
3. 上一層 kernel（R）只看見 k1 結束、記 `stopped`；k1 底下整串都逃出去，R 不知道。

## kernel 怎麼記 proc（程式）

- 起：`kernlib.launch` 用 `subprocess.Popen(..., start_new_session=True)`：每個 proc 自己一個 session 與行程群組；env 帶 `AOS_PROC_SELF=P`、`AOS_KERNEL=K`。一個 thread `watch` 在 `p.wait()` 等它結束，再清入口、記 `stopped`（kernlib.py:225、`watch`）。
- 停：`terminate` 對 pgid 送 SIGTERM，5 秒（proc 本身是 kernel 時 20 秒）後 `killpg` SIGKILL。只打那一群；proc 自己再開 session 的孫子不在裡面。
- 名冊：`K/kernel/registry.json`（0600），每個 proc 存 `status`、`since`、`pid` 等（agent-ops-1222 第 2 步 f74c4b420 加的 `since`、`exit`、`ran`、`by`）。起來時 `load()` 把記 `running` 的改成 `sleeping`，`wake_all` 再起。
- 認舊行程：`kernold.still_there`：名冊的 pid 活著且 env 裡 `AOS_PROC_SELF` 是這個根，或 `P/.sock` 接得通（impl.md:24）。只用 pid，不比開始時間。
- 根上的鎖：`K/kernel/pid` flock，fd 不傳給 proc，kernel 一死鎖就放（kernold.take_root）。
- 沒用的：pidfd、`PR_SET_CHILD_SUBREAPER`、`PR_SET_PDEATHSIG`、cgroup（kernel 本身不開）。kernel 被硬殺後，孤兒交給最近的 subreaper，這台是 WSL 的 `/init`。

## 已有、可以借的

- `kernold.procs_under(root)`：掃 `/proc`，用 env（`AOS_PROC_SELF`／`AOS_KERNEL` 在根上或底下）找出「這棵樹的行程」。`aos-shutdown`、`aos-boot`、`kernel rename` 已在用：**找孤兒的辦法已經有了**，只是沒人拿來收。
- `lib/base/req/aos_kill.py`：用 (pid, 開始時間) 認行程、經 pidfd 送訊號，`killtree` 先 SIGSTOP 凍住整串再一起 SIGKILL。不會打到換了人的 pid。
- eca-kernel 的前例（`spec/agent/eca/kernel/main.md`「orphan」「When the eca kernel starts again」）：連線斷了但 scope 裡還有 CLI 的行程 → 名額記成 orphan，行程走了才還；eca-kernel 重起後什麼都不記，由還活著的持有者自己 `take --again` 回來登記。
- `lib/proc/ns`：`exec --ns` 有 mem、cpu 時用 `systemd-run --user --scope` 開一個 cgroup；`nsinner` 用 bwrap `--die-with-parent`。

## 這台的環境

- cgroup v2、systemd user session 在；`aos.slice/aos-eca.slice/` 底下一槽一個 scope。
- 活樹最上層 kernel（`~/aos/run/root/kernel/pid`）所在的 cgroup 是某個 eca 槽的 scope（`aos-eca-4-4504.scope`），不是它自己的；它起的 proc 也都在那裡。實驗裡的 lr 也一樣落在我這個 session 的 scope。也就是說現在「一個 kernel 一個 cgroup」不成立，誰起 kernel 就沿用誰的。
- Windows（win-eca-1222 在做）沒有 cgroup、沒有 subreaper；對應的是 job object。

## 相關的線

- agent-ops-1222：`ls -j` 的 `since`、`exit`、`by`，`start/kill --if-since`；看門狗 `aos-watch` 靠這些分「掛了」與「被停的」。孤兒被記成 `sleeping`／`stopped` 會讓看門狗以為它沒在跑。
- eca-kernel 的 scope（costs/scope）：一槽一個 cgroup，量 cpu、mem。
- rf-talk-1222「收拾」：佔著的一死就放、留著的不自動刪、沒人管的往上一層交（他 12-22 第 31 句）。
