Design of srv-self-1223: a proc is given a role once; its kernel puts kernel/srv/<role> up when the proc starts and takes it away when it ends.

# Design: services post themselves in `kernel/srv`

← [README](README.md)｜[plan](plan.md)｜what the reviewers changed: [review](review.md)

His ruling: 「乙 服務自己掛、自己收」. T is the top root, K the kernel a service runs under, P its instance.

## The mechanism

One new call, one new kept key, one new module (`kernsrv.py`):

- `K kernel srv <id> <role>`: this proc serves that role. Kept in K's registry (key `srv`), shown by `ls -j`. If the proc runs, the link goes up now, without a restart. `K kernel srv --rm <id>` takes link and role away.
- **Start** (exec'd proc, by `start`, `wake`, or waking with K): K makes `T/kernel/srv/<role>` -> P (relative text), under its lock and only while the proc is still the running one.
- **End** (order, crash, kill -9, K stopping): in `mark_ended`, before the state is recorded, K removes the link if it leads to P.
- **K starts**: for each of its procs with a role: taken back alive, the link is put up if missing; otherwise it is taken down.
- **T sweeps** once at start, then every 2 s: a link is removed when the kernel it leads to is not running (`kernel/pid` not locked), that kernel's registry gives the proc this role, and the recorded process (pid, start time, boot id) is gone. Also run once before `rename` or `rm --kill` takes an instance away.

Lock order: K's lock, then `flock` on the folder T/kernel; under the flock only link, pid and registry reads, no /proc scan, no socket probe. A failure in this code is one log line, never a failed start or end; the sweep repairs it.

## The seven questions

1. **Who acts: the kernel of the service, backed by the top kernel.** A service cannot remove its own link after kill -9; its kernel is told of every end. As plan9, where the kernel owns the entry. When K is killed, its services live on and their links stay right; when one of them then dies, T notices within 2 s. Left over: **T itself dead while a service dies** (kill -9 of T, or a reboot until `aos-boot`). Nothing runs then that could take the link away; callers are refused, `aos-srv check` says `bad`, and T removes it as it starts, before it wakes anything.
2. **Role and refusal.** The role sits in the registry beside `--log` and `--ns`, not in the source: api-proxy and eca-claude are one program. Names: `ROLES` in `lib/base/aos_srv.py`, today the three he approved; another name is refused, and adding one is a commit that quotes his approval. First wins: the call is refused (exit 1, says who holds the role, nothing recorded) when any other proc in the tree has the role, running or not, or a hand-made link leads elsewhere. Only a `staging` entry may repeat a role, for `aos-mv`. At a *start*, if something else sits there, the service matters more than its link: it runs, no link, one line in K's log; `aos-srv check` reports it. A link already leading to P, whoever made it, is taken over. A link that leads nowhere is replaced.
3. **Life cycle.** A service that is down has no link, whether stopped, crashed or about to be restarted. It is the option he chose (up on start, away on stop), and it costs callers nothing: read in the code, eca-run waits 30 s for eca-kernel in both cases and one that holds a place keeps running and takes it again; `aos req` exits 127 in both. The one difference: a letter `--to` the link is refused, not spooled; write letters to the real path. Watchdog restart, sleep/wake, nested stop: all are a start or an end. `rename` needs a stopped proc: the next start posts the new path. `exec --like` does not copy the role. `aos-mv` declares the role on the new entry, and again just before it deletes the old one, so a cut move keeps it; a hand-made link it repoints as today.
4. **Which root: T only.** One `/srv` per system; a service's address then does not change when it moves to another kernel, which is what the links are for. T is found by going up while the path is exactly `X/kernel/procs/<id>`; a root elsewhere, say a scratch tree inside an instance, is its own top. A kernel shut in cannot write there: the call says so.
5. **By hand.** `aos-srv set` stays for a proc that holds no role (an older kernel, an added proc); `set` and `rm` refuse a link its service holds and print the `kernel srv` command. `check` gets a last column, `service` or `by hand`, and reports every role that has no link: its proc is down, or was refused.
6. **Compatibility.** No role declared: a kernel touches no link, so after the version swap the three hand-made links and the 27 llm lines work as before. Then alt runs three `kernel srv` calls, no restart; undo is `--rm` and `aos-srv set`. Going back to an older version: undo first; an older kernel drops the key, and the links are hand-made ones again. A kernel with its registry off refuses the call, since it would forget it.
7. **Spec.** A new branch page `srv.md` with a test; `main.md`, `main-detail.md`, `ls.md`, `portable`, `base/real` touched up. The sentence of this morning, "the kernel neither makes … nor removes them", is narrowed to links whose proc holds no role. Whoever never calls `srv` finds every old rule true, so no new address.

## Not done

A flag on `exec` (the call covers it), a list in the tree, retrying a lost claim when the holder goes, several roles for one proc, roles for added procs.

## Default tree of the tools (own commit)

`aos-srv` and `aos-refs` without `--root` use `$AOS_REFS_ROOT`, else the top of `$AOS_KERNEL`, else, when `$AOS_HOME` is not `~/aos/home`, refuse; else the live tree as today.
