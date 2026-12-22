orphan-1222 第 2 步：kernel 被硬殺後孤兒 proc 的四種收法，各自的前例與在 aos 的代價（opus 整理，給三方當起點）。

# 四種收法與前例

← [README](../README.md)｜事實 [facts.md](facts.md)

## A：重起的 kernel 從磁碟認回自己的

- 做法：名冊除了 pid 再記開始時間（`/proc/<pid>/stat` 第 22 欄）；重起時 pid、開始時間、env 的 `AOS_PROC_SELF` 三樣都對才算「還是它」，記回 `running`，用 pidfd 等它結束（pidfd 對非子行程也能 poll，Linux 5.3 起）。
- 前例：systemd 的 `daemon-reexec`／重起時把每個 unit 的主 pid 寫進狀態、起來再接回；runit 的 `supervise/pid`、s6 的 `supervise/status` 把 pid 記在檔裡；eca-kernel 反過來，由持有者自己 `take --again` 回來登記。
- 代價：不是自己的子行程，拿不到結束碼（`exit` 只能記不知道）；pid 會被重用，所以一定要比開始時間（`aos_kill.py` 已經這樣做）。proc 自己再開 session 的孫子，靠 env 掃（`procs_under`）才找得到。
- 好處：認回來的就是原主，`ls`、`kill`、停 kernel 時放去睡，全都照現有規範走，不必新名字。

## B：上一層 kernel 收養

- 做法甲：每個 kernel 設 `PR_SET_CHILD_SUBREAPER`；下一層 kernel 被硬殺時，它的孤兒變成上一層的子行程，上一層 `wait` 得到、拿得到結束碼。
- 做法乙：上一層看到下一層 kernel 結束（它本來就知道），用 env 掃出底下還活著的，列進自己的帳。
- 前例：Unix 孤兒交給 init（或最近的 subreaper：systemd --user、tini、docker 的 init）；rf-talk 的提案。
- 代價：上一層收了以後，下一層重起時要「還回去」：subreaper 拿到的子行程沒辦法交回別人（Linux 沒有改父行程的呼叫），只能由上一層替它看著；兩層的帳要對。最上層被硬殺時沒有上一層，照樣落到 `/init`，所以 B 一定還要 A 或 D 補最上層。
- subreaper 的副作用：所有孫子行程（proc 自己 fork 的、已經跟 proc 脫鉤的）結束時都變成 kernel 的殭屍要收；Python 的 `subprocess` 只 wait 自己 Popen 的，得另加一個收殭屍的迴圈。

## C：殺掉

- 做法甲：重起時用 A 的辦法認出來，殺掉，再照常起新的（等於「睡過一次」）。
- 做法乙：die-with-parent：`PR_SET_PDEATHSIG`（bwrap `--die-with-parent` 就是這個）。坑：它跟著**起它的那條 thread** 走，不是行程；kernel 在處理請求的 thread 裡 Popen，那條 thread 一結束 proc 就收到訊號。要用得先改成固定一條 thread 起所有 proc。
- 前例：supervisord 自己被硬殺時子行程就變孤兒，重起後不認、會起第二份（常見的抱怨）；Erlang 的 link：主管死了子程式跟著死；Windows job object 的 `KILL_ON_JOB_CLOSE`。
- 代價：proc 若正在做事（agent 在一輪中、寫到一半），殺掉就是「做了一半」，照他的「出錯」規則要先查清楚，不自動重來。

## D：cgroup（Windows：job object）圍起來

- 做法：每個 proc 起在自己的 cgroup（`systemd-run --user --scope`，或在委派給這個帳號的子樹裡自己 mkdir）；重起時讀 `cgroup.procs` 就知道誰還在，連重開 session、double fork 的孫子也跑不掉；`cgroup.kill` 一次殺乾淨。
- 前例：systemd 的 `KillMode=control-group`，就是為了「主行程死了，底下的不能逃」；eca-kernel 一槽一個 scope；`exec --ns` 有 mem、cpu 時已經這樣開。
- 代價：只在有 cgroup v2 又有委派時能用（這台有；容器、別的發行版不一定）；Windows 要另做 job object。開 scope 要叫 systemd-run，每次起 proc 多一點時間；scope 名字要能從名冊找回。
- 現況：活樹的 kernel 自己就在某個 eca 槽的 scope 裡（facts.md「這台的環境」），整棵樹的帳都記在那槽上。

## 粗看

| | 認得回 | 結束碼 | 孫子跑不掉 | 最上層被殺 | 平台 | 新名字 |
|---|---|---|---|---|---|---|
| A | 是 | 不知道 | 要掃 env | 可以 | 全部 | 不必 |
| B | 由上層 | 甲：知道 | 甲：是 | 不行 | Linux | 可能要 |
| C | 不必 | — | 要掃 env | 可以 | 全部 | 不必 |
| D | 是 | 不知道 | 是 | 可以 | 要 cgroup／job | 不必 |
