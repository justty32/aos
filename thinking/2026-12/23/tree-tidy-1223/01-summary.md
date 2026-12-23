This file is the summary for the designer of tree-tidy-1223: the cases, what must survive, the root causes, the hard facts and the questions to answer (written by the leading opus from the two collections and the two cases).

# Summary for the designer

Sources: [collect-paths](collect-paths.md) (P), [collect-abilities](collect-abilities.md) (A), [cases/](cases/README.md). Claims below without a source are from those.

His order (12-23): 「以後這種整理樹的情況可能會有點常見，去想想看怎麼做一些方便的流程、工具、程式」. An older ruling that still holds (12-15): 「信箱位址這塊不用管，搬家之後跟agent講一聲就好」.

## 1. Cases that will recur

| # | Case | Today |
|---|---|---|
| C1 | Rename in one kernel | `kernel rename` (stopped only); users of the old path are not told |
| C2 | Move one proc under another kernel | by hand: 6 commands, not promised by the spec |
| C3 | Gather several under a new kernel (peer, llms) | C2 repeated + a new kernel + repointing; 15-25 commands |
| C4 | Split a kernel | the same as C3 seen from the other side |
| C5 | Move a whole sub-kernel with its children | never tried; every child's path changes, the children are asleep during it |
| C6 | Delete an emptied kernel or old procs | tar + `rm --kill`; needs his word |
| C7 | The same change on the other machine | the plan is mailed and redone by hand; shared tools must accept both layouts until then |
| C8 | Windows (win-fsm, win-kernel) | not examined; nothing there names a moved proc today |

## 2. What must survive, and does it with "exec --stopped, cp -a, start"

- Survives (inside the instance): history, mailbox and numbering, timers, tools, hooks, llm line, ext list, eca session id, ledgers, limits.
- Must be given again (only in the old kernel's registry.json, 0600): target, cwd, env values, `--ns`, `--log`. `kernel ls -j` hides env values and `--ns`.
- Changes with the new kernel: the sandbox list (`K/kernel/ns.json` of the new kernel applies).
- Lost: open eca screens (tmux name = hash of the root), slots held, sockets (remade), the CLI conversation if the cwd changed (it changes when the cwd is the instance itself).
- Trap: a stopped old copy still accepts letters, and the sender sees success. Between `cp -a` and `rm` letters can be lost silently.

## 3. Root causes

R1. The address of a proc IS its place in the tree (nested `kernel/procs/`). Regrouping for people's eyes therefore changes every address. There is no name apart from the place; base/ref.md says "There is no global registry of names".
R2. No call moves a stopped instance to another kernel ("no call claims a stopped instance yet"). The start facts live only in the parent's registry, not in the instance.
R3. Users store full paths, each in its own file, with its own command to change it: `agent llm set` (26 lines today), registry env (no command at all), eca/slot (runtime), window.json, peer conf, watch policy + crontab, ns.json in another repo, prompts, docs. Nothing lists them.
R4. Long-running processes hold the old path in argv or env (an open screen's `eca-run`; `AOS_LLM_KERNEL`). At 09:15 six `eca/slot` files still named the removed eca-kernel and nobody was told.
R5. Tools carry a fixed place: aos-top:46, llm-setup:31, peer-setup:206,341, spec_zh_call.py:68. (regroup-fix-1223 is patching these today by "new place, else old place".)
R6. Roles are found by place: an agent knows itself by "address ends in /procs/llm-proxy".

What did NOT hurt today, and why: the peers. Everybody writes `~/aos/peer/<machine>`, a link; repointing two links moved them. The eca-kernel and api-* had no such link, and cost 26 + n edits. This is the strongest hint in the material.

## 4. What the two regroupings cost

- Finding out: 3-7 minutes of an opus each, plus a scratch trial each. Carrying out: about 3 minutes each, by hand.
- Break in service: 0.76 s (api-proxy). So downtime is not the problem; finding out, repointing and dodging are.
- A throwaway repoint.py did the 26 llm lines; it could not reach the registry env of a stopped proc.
- By hand: dodging a peer sync, mailing other agents before and after, checking who has a screen open.
- Every regrouping also changes the watch: `aos-watch` sees direct children only, so crontab lines and policy files follow the grouping.

## 5. Things that exist and can be reused

- `kernel rename`: the checks (stopped, nothing alive under it), a journal finished or undone at load.
- `kernel add <path>`: a link `procs/<id> -> target`; requests and letters through it arrive by the code (not tried live). It refuses a target that does not answer at that moment, takes no name (id = basename), and shows in the mount as another entry. A plain symlink at the old place is followed too, but then blocks that name.
- `~/aos/peer/<m>`: a link outside the tree as a stable address. `~/aos/mnt/<kernel>/<proc>/@real`: follows moves, names still change.
- `mapping` with `$AOS_HOME/...`: the precedent of a stored path with a variable in front, folded when written, resolved when read; only for the install.
- `userask.py:20-31`: finds the nearest `kernel/procs/user` upward: the precedent of lookup by role.
- `kernel exec --stopped --like`: copies start facts, same kernel only.
- `aos-blueprint`: matches by proc id under the same kernel; only adds; no llm line, no goals, no timers, no `--ns`/`--log`; cannot move or rename.
- portable-move test: moves a whole tree, never one proc.

## 6. Constraints

- aos follows Unix/plan9 habits; small orthogonal calls; new function interfaces are for AI first (explicit arguments, no hidden magic).
- Content (letters, history) is never rewritten. The kernel handles only its own level; each domain changes its own files, through its own command.
- Two kernels are two processes, with a lock and a registry each. A parent may be asked to move its own child away while it is the child's kernel; the mover may itself be a descendant of what it moves (alt moving repo-aos): must be refused or thought through.
- Deleting needs his word; so do new names he will see. Program changes reach the tree only at the next swap.
- The user never types more than one regular command.

## 7. Questions to the designer

1. Which of R1-R6 are worth curing, and which only need a tool that shows them?
2. Options (a) checklist, (b) read-only "who names this path", (c) `kernel mv`-like call or `aos-mv`, (d) forwarding stub, (e) addresses that are not paths (or: a small set of stable links, as `~/aos/peer` does), (f) blueprint convergence: cost, what each leaves unsolved, what each makes needless.
3. If (c): whose call is it (old kernel, new kernel, or a program outside both)? What is the order of steps so that there is never zero or two, no letter is lost in the window, and a crash halfway is finished or undone? What does the spec promise?
4. How are references found and changed when each domain owns its file: a declared list of kept addresses per domain (as `PORTABLE_KEPT` does for the install), or a grep?
5. The smallest first step that would have made today's two regroupings cheap, usable before any swap.
6. What stays a choice of the user, with consequences?
