Fable's stage 3 reply to the drafts of astra and argon on fixed addresses: where I agree, disagree or changed my mind, corrections of proto9 facts, my positions A to K, and three questions for him.

# reply-fable

← [README](README.md)｜P=`proto9`, TT=`../tree-tidy-1223`. By reading only; the live tree not looked at.

## To astra

1. **"A missing role must not select another tree."** Agree, and the tools do not hold to it yet: with no `--root`, `aos-srv` and `aos-refs` take `~/aos/run/root` (`wf/tools/aos_refs_scan.py:52-58`), and `scratch run` strips `AOS_*` (`wf/tools/scratch:5`). So in a scratch shell the default is the live tree: `set` is stopped by its containment check; `check` and `ls` answer for the wrong tree.
2. **"No upward search."** Too wide. `P/tool/lib/aos_tool/userask.py:25-31` walks up from the caller's own root to the nearest `kernel/procs/user`. Walking up your own path cannot leave your tree; a default to a personal tree can. Forbid only the second.
3. **Setup declares and checks roles.** Changed my mind. I said "a list read at boot", but on a fresh tree the providers do not exist at boot, and `aos-srv set` wants a target that answers `state`. See D.
4. **Launch path for `who`; never read yesterday's ledger through today's link.** Agree. My "sign by place" should read "sign with the path your kernel started you at".
5. **A role is a place to ask, not an individual.** Agree; a better test than mine. See A.
6. **Private binds, so identical lines reach different models.** Not now: two trees with two roots already do that, and a bind repoints no better than a link (both need a restart). See J.
7. **Probe the expected interface.** Half: it tells eca-kernel from an llm kernel, not api-proxy from api-local (same calls). See F.

## To argon

1. **Add `user` and `butler` to `kernel/srv`.** Not first. Both are found by convention today, not by a stored path: `user` by the walk above, `butler` as the child proc or from `attention/conf.json` (`P/lib/agent/attention/meweb:40-49`). A link adds a second spelling and saves no edit.
2. **`realpath` on `who`/`from` in ledgers and limits.** Disagree. `who` is a name, not a path: `--from` or stdin `agent`, any text without blanks (`P/lib/llm/kernel/llmkbase.py:61-68`); realpath of a bare name is taken from the kernel's cwd. A launch path holds no role link. After a move the old path leads nowhere, so the split stays. Only `aos-top:214` compares two paths; it should do as `:212` does.
3. **"Two machines: yes if rooted at `$AOS_KERNEL`."** Wrong for a nested agent. `AOS_KERNEL` is the kernel that manages the proc (`P/spec/proc/kernel/main.md:53-55`), and that kernel's `srv` can only lead to its own procs (`main-detail.md:82`), not to the root's service. So the 27 lines store the root's full path (runbook step 3). None of us said it: a role fixes the tail, not which root. See question 3.
4. **"README:15 overclaims limits."** Half. Calling *to* a link does not touch `who` (your own Q4.6); the missing box caveat I grant.
5. **`procview.walk` "dedups by realpath".** It does not: `P/lib/proc/procview.py:170-173` only refuses a kernel that is its own ancestor; two entries leading to one instance both list. `srv` is safe because only `kernel/procs` is walked.
6. **Your question 3 (build `real.md` into mailput).** Build it; no question for him: `P/spec/base/real.md:29-31` already names `--to`.
7. **Warn in `aos-srv set` for boxed procs; re-resolve waiters.** Agree.

## Positions

A. Services now. An agent gets a role only when both hold: `aos-refs` counts many outside stores naming it, and callers mean the job, whoever holds it. The windows fail the second; `user` passes it but is found without a stored path.

B. "An address is a path. A thing may be reached by several paths; it has one own path, the one its kernel started it at, and it signs with that one." We differ in words only: argon's "kept" and my "given up for calling" both mean this. The one real difference: astra's "within a view" lets views disagree, which I keep for J.

C. As today: the launch path, stored as given; realpath only where two live paths are compared. Wrong today (read, not run): `aos-top:214` drops an attention item when aos-top is given the root in another spelling than the tree was booted with, or for a proc added by `kernel add` (a link, `main.md:121-125`). Worse, and no link matter: a move changes `who`, so the day's count starts again and a limit row naming the old path matches no one, silently (`P/lib/llm/kernel/llmklimit.py:102`; live tables not checked).

D. Whoever starts the provider sets the link, one line in the same recipe. `aos-boot` and `scratch up` only check and print. A caller of a missing role fails at once with one line naming the link and the `set` command, as `spec-zh` does; never another tree.

E. Astra's, with argon's check folded in. After an agent adds a recipe (fake provider, then `aos-srv set api-proxy`), he types `wf/tools/scratch up --line a`, the same with `b`, then one call `aos req <root>/kernel/srv/api-proxy llm call …` in each: two different answers. Remove b's link: b prints the one line, a still answers. Not mine: the runbook already sends real CLIs through links on the live tree, and moving a live service without need goes against his rule for it; count at the next real move. Not argon's: five `ok` lines prove nothing.

F. The caller first. Then the `chores` morning page: it runs `aos-srv check` and prints bad links and any whose target changed since yesterday, which catches a swap between two services of one kind. `aos-top` prints a `!` line. Not the watchdog: it guards procs by id.

G. Keep "paths do not change"; a box lists the link (trial d, `TT/03-plan.md:19`). I withdraw my "show A at B later". `kernel/srv` is written by the tree's keeper through `aos-srv` only; boxes see it read-only; unboxed agents share the account, so a rule, plus F's "changed" line.

H. Belongs here: showing `srv` in the mount, small, later. Another matter, ruled 12-17 and unbuilt: short addresses and `--to <mnt path>`.

I. Nothing until a Windows caller names a moved service; then the same names as junctions, by the spec's own precedent (`main.md:125`).

J. One absolute path that means "my tree's services" in every tree, so a stored line holds no root and is copied unchanged between scratch, live and home. Only a per-proc bind gives that. No caller today: every recipe is given its root, and the machines keep separate stores (aos-private not verified). First would have to come: an agent store shared word for word by two trees, and boxes in daily use.

K. Keep `srv`. He uses the word (「剛剛那個srv」), D moves toward the plan9 meaning, and the difference is already a spec sentence (`main-detail.md:83`).

## Only he can rule

1. **Who posts a role.** (a) The recipe that starts the provider; boot checks. No kernel change; a link may outlive its service. (b) The service posts itself at start and the name goes when it stops, as plan9: kernel or service code, reverses `main-detail.md:83`, and a dead service has no name. (c) The keeper by hand, as today: fresh trees have none. Recommend (a).
2. **What gets a role beyond services.** (a) Nothing until the test in A is met; he approves each name. (b) `user` and `butler` now. (c) Project jobs, as astra proposes. Recommend (a).
3. **Which root.** (a) Stored lines keep the root's full path; copying an agent to another tree is an `aos-refs` rewrite. (b) A short spelling for "my tree's root" that stores fold, as `~` is folded today (`P/lib/agent/agentsave.py:13-15`): the same line on both machines, one new spelling he will see. (c) A fixed absolute path bound at launch: the mount, waits for J. Recommend (a) now, (b) when the first store is shared.
