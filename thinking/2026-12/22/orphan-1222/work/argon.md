orphan-1222 argon 的短審（原文照存，英文）：pidfd 要先開再比對、開機後要當不在、停著的 kill 不要改意思、第 4 步會卡死。

**(a) Wrong, unsafe, or not smallest**
- **Step 2 (`pidfd` + `killpg`):** Open `pidfd_open(pid)` *before* verifying `(start_time, boot_id, env)`, then confirm the pidfd is still open—otherwise PID reuse races verify-to-open. `terminate`'s `killpg(pgid)` (`facts.md:28`) has no pidfd guard and can hit a recycled pgid if the leader just exited.
- **Step 3 (reaping under a stopped kernel):** Overloading `kill` on a stopped proc breaks `"is stopped already"` (exit 1) and duplicates sub-kernel registry logic in the parent. Taking `k1/kernel/pid` flock under parent locks risks deadlock with `start k1` (use `LOCK_NB` outside parent locks), and misses nested stopped sub-kernels (`k1 -> k2`).
- **Step 4 (two saves per launch):** Doubles registry saves per launch for a sub-ms window and permanently wedges a proc ("neither start nor kill") if K dies between `Popen` and saving `pid`.
- **Step 5 (`killtree`):** `ppid`-based `killtree` misses `setsid` grandchildren already reparented to `/init` after their parent exited; only cgroups (Step 6) or env scan catches them.

**(b) Missing traps**
- **Dead leader, live children:** If an orphan's leader exits while K is down (or when `pidfd` wakes on self-exit) leaving background children (`sleep 900`, `facts.md:9`), Step 2 marks `stopped` and lets `start` or `rm --kill` run over live processes.
- **Reboot mismatch & live `.sock`:** Step 1 must treat mismatched `(boot_id, start_time)` as *dead* and clear `pid`, not `"unverified -> exit 1"` (wedging procs after reboot). Keep an answering `P/.sock` blocking `rm --kill` too.

**(c) Disagreement on "要他裁的"**
- **Q2:** Disagree with overloading `kill` on a stopped kernel proc. Keep `kill` exiting 1 (listing live children); under Step 2, `start k1` already reclaims orphans so normal `kill k1` stops them cleanly, or confine forced reaping to `rm --kill`.

## opus 怎麼收

全部收進 plan.md：第 1 步開機 id 或開始時間不符就當不在、清掉 pid，接得通的 `.sock` 也擋 `rm --kill`；第 2 步先開 pidfd 再比對，送訊號經 pidfd，帶頭的結束後根上還有活的就照樣擋 `start`；第 3 步改成不動 `kill` 的意思，`rm --kill` 在根底下還有活的時退 1 並列出來，要收就 `start` 再 `kill`（第 2 題的建議跟著改）；第 4 步延後；第 5 步註明 killtree 收不到已經交給 /init 的。
