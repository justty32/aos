This file is the implementation plan of tree-tidy-1223: what the scratch trial showed, what it changes in the design, the steps to build, the runbook, and what is left to the user.

# Plan: tidying a live tree

Reviewed by Argon ([05-argon](05-argon.md)) and corrected ([04-adoption](04-adoption.md)). The move with `--staging` below is the corrected form: read from code, **not yet run**; the trial ran the plain form.

Refines [02-design](02-design.md). KO, KN = old and new kernel; OLD = `KO/kernel/procs/a`, NEW = `KN/kernel/procs/b`; K = a kernel root.

**In short.** The direction holds, but the kernel calls, `aos-where` and most change classes are not needed: today's calls plus one `rename(2)` move a proc. Left: two programs (no swap), three links per tree, two small tool fixes, some spec text.

## 1. Trial (scratch tree, fake models; scripts and output in `~/aos/scratch/tree-tidy-1223/trial/`)

| Check | Result |
|---|---|
| a. Through `K/kernel/srv/<role>` (relative link): `state`; an agent's llm line `aos req <link> llm call work`; an eca slot taken and given back; a letter | **passed** |
| b. After `ln -sfn`: the next call | **passed**, reaches the new one |
| b. A running CLI that *holds* a slot | **passed**: when the old eca-kernel stopped, it was held at the new one within 4 s |
| b. A caller *waiting* for a slot | **failed**: it stays in the old line and ends with 75 when the old kernel stops; the CLI does not start. It follows the link only if the old kernel was killed hard (read in `ecakhold.py`, not run) |
| c. With `kernel/srv/`: sub-kernel restarted, whole tree shut down and booted; checkers `proc/kernel` and `proc/portable` on the root | **passed** |
| d. A caller shut in with `--ns` whose list names `<link>/.sock` | **passed**. With only the real path listed, the link is not visible inside (127) |
| e. `base/real.md` "Store real paths only" | **no conflict** (read): it is about folders holding an `@real` link, because a mount can go away; `srv/` has none |
| f. Added: move with today's calls only: kill, `KN kernel exec --stopped --name b ...`, `mv -T OLD NEW`, `rm --kill a`, start | **passed**: same inode; mail, timer, llm line, env kept; 0.46 s. All 61 letters reported sent by a loop meanwhile are in the new mailbox |
| f. How the letters were counted | titles in the new `save.json` against `sent.txt`: 61 = 61 (16 sent to the old path, 45 to the new). `m.out` says "arrived 0" by a fault of the script; this check's output was not saved and failed sends were not recorded, so step 2's test must count again |
| f. A sub-kernel with a child; a cut after the `mv` with the whole tree restarted | **passed**: the child woke; after the cut the old entry cannot start (no folder), `rm --kill` drops it, the new one starts |
| f. `agent llm set` with `''`, quotes, a newline, a 60,000 character word | **passed**, stored exactly |

Not tried: real CLIs and screens, a kernel with its own `ns.json`, Windows, the mount (by `p9ft/disk.py:169` it hides `srv`).

## 2. Faults in the design, and the corrections

1. **`kernel release`/`claim` are not needed: dropped.** `exec --stopped` makes the entry and an empty folder; `rename(2)` onto it is atomic. No copy, no registry edited from outside, never two instances, no swap.
2. **They also had holes.** `claim` deletes `.release.json` before saving the registry: a crash between loses env, `--ns`, `--log`. If KO dies between the file and the flag, KN can still claim, and KO keeps a dead entry. And no lock is shared: KO can undo the release and start `a` between KN's check and its rename. Today's calls keep only that last race, a few ms, if a third party runs `kernel start a`; `aos-mv` looks for live processes again after the rename.
3. **A waiting caller does not follow the link** (trial b). Move an eca-kernel only when its queue says `waiting 0`.
4. **`aos-refs` would go blind once links are used**: llm lines name the link, not OLD. It must also look for links that lead to OLD (`via`).
5. **An absolute-path search misses `$R/kernel/procs/llms` in crontab** and the other machine's `/home/lorkhan/...`: outside the tree, search for the tail `kernel/procs/...`.
6. **Too many change classes.** Live today, outside llm lines: one hook argument, one timer, four env values. Re-adding a timer or hook can lose it halfway. So `--do` changes only llm lines and links. No `--table` file.
7. **`--do` safety.** Send the word list, never a shell line; replace only whole words that are OLD or start with `OLD/`; list a path inside a longer word (`Bash(/x/y status)`) for hand work. NEW must exist first: `llm set` checks only the first word. And when NEW is a link to OLD (step 3), links must be left alone, or the link would be pointed at itself.
8. **`aos-where`, `AOS_SRV` and the upward search go**: every caller knows its root. `llm-setup` and `peer-setup` got `--under`/`--name` today: leave them.
9. **`aos-mv` would close an open screen**: stopping an agent closes it, so check before the kill.
10. **Step 1 alone does not make today's cases cheap**: it cures finding and repointing (most of the llms case), not the moves (most of the peers case). Steps 1 and 2 do.

## 3. Steps

In this order. The programs go in `wf/tools`, so git brings them to the other machine.

### Step 1. `wf/tools/aos-refs` (about 230 lines) and the runbook

`aos-refs [--root R] [--also PATH]... [--to NEW [--do]] [-j] OLD`

- `--root`: default `~/aos/run/root` if it has `kernel/`, else `~/aos/run`. `--also`: files or folders outside the tree, added to `~/aos/watch`, `~/aos/peer` and `crontab -l`. Git repos only when given (`git grep`).
- OLD: absolute, need not exist. A match ends at the end of the text, at `/`, or at a character no proc id has (`sol` is not `sol2`).
- Read-only without `--do`. Follows no links; skips sockets, FIFOs and files over 20 MB (says which).
- One line per hit: `class  holder  file#key  detail`. Env: the name only. llm lines: the word number and the matched word only.

| Class | From | `--do` |
|---|---|---|
| `llm` | `agent/save.json` key `llm` | `agent llm set` with the whole word list; a stopped holder is printed: start it, run again |
| `link` | `*/kernel/srv/*`, `kernel add` links, links in `--also` folders | `srv` and `--also` links: new link beside it, then `os.replace`; a relative one stays relative, refused if it would leave its kernel's folder. None if NEW leads to OLD. `kernel add` links: printed |
| `hand` | `save.json` hooks, tools, `cwd_set`; `agent/timer/list.json`; `registry.json` target, cwd, env, nsopt; `llm/window.json`; `peer/conf.json`; every hit outside the tree | printed |
| `restart` | own-user `/proc` cmdline and environ, not itself or its ancestors; `eca/slot` (one whose pid is dead is marked `stale, harmless`); `ns/list.json` of a running sandboxed proc, which holds the old socket until restarted, also after a link moved | printed |
| `via` | a store naming a link that leads to OLD | none needed |
| `content` | history, mail, `original`, logs, ledgers, files rewritten at start (`eca/mcp.json`, settings) | one count per holder: whom to tell |
| `unknown` | any other file | printed |

- `--do` needs `--to`. NEW must be a folder or a link to one; and must answer `state`; otherwise exit 2. It rereads the llm line just before setting it, reads it back after, sends it with `aos_req.capture` from `$AOS_HOME/lib` (no shell, no size limit), then scans again.
- Exit: 0 nothing left but `via` and `content`; 1 something left or failed; 2 bad use.

Also `wf/workflows/dev-env/07-tidy-tree.md` (section 4) and its row in `wf/workflows/dev-env.md`.

**Test** `wf/tools/test_aos_refs.py`, on a made-up folder tree: each class once; `sol`/`sol2`; a path inside a longer word; `$R/kernel/procs/x` in an `--also` file; NEW a link to OLD; env values never printed.
**Verify**: read-only on the live tree. The old eca-kernel path must show the six stale slots, the running arguments, two `peer/.src` lines; the old llm-proxy path, `fsm-text`'s env name; `unknown` empty. `--do`: in step 2's test.
**Swap**: no. **May be dropped**: no, steps 2 and 3 call it.

### Step 2. `wf/tools/aos-mv` (about 220 lines)

`aos-mv [--stop] [--close-screen] [--ns-change] [--env NAME=VALUE]... [--also PATH]... [--dry] OLD NEW`

Imports `aos_req`, `kernreg` and `kernold` from `$AOS_HOME/lib`, so env values never appear in a command line. Same kernel or another: one code path.

1. **Checks**; any failure: exit 2, nothing changed.
   - Both kernels answer; `a` is an exec entry of KO; `b` is free in KN's list and on disk; same device; KN not at or under OLD.
   - The caller is not at or under OLD (`AOS_AGENT_SELF`, `AOS_PROC_SELF`, `AOS_KERNEL`, its ancestors' too).
   - `a` is stopped, or `--stop`. A tmux screen at or under OLD (found in `/proc`) needs `--close-screen`. An eca-kernel must have `waiting 0`.
   - The two `kernel/ns.json` are the same or both absent, or `--ns-change`.
   - The entry's target, cwd and `--ns` files are not under OLD (`exec` would refuse; none live today). For a sub-kernel the same holds for its children's entries, env values too: they would wake with old paths. List them, refuse.
   - Neither kernel has its registry switched off (`kernreg.registry_on`).
   - Notice only: cwd null, so the CLI starts a new conversation.
2. Read the entry with `kernreg.read`, which unfolds `$AOS_HOME` (`exec` refuses the folded form; `ls -j` hides env values and `--ns`). Env values that are OLD or start with `OLD/` get NEW; `--env` wins over both.
3. `--dry`: print the plan (env names only) and `aos-refs OLD --to NEW`; stop.
4. `KO kernel kill a` if running. Then `kernold.procs_under(OLD)` must be empty, else start `a` again and exit 1.
5. `KN kernel exec --stopped --staging --name b.mv [--cwd] [--log] [--env]... [--ns]... <target>`; TMP is its folder. A staging entry cannot be started or woken.
6. `os.rename(OLD, TMP)`. If it fails: `KN kernel rm --kill b.mv` only when TMP is an empty folder and OLD is still there; start `a` if it ran; exit 1.
7. `kernold.procs_under` of OLD and TMP again. Something alive means somebody started `a` in between: rename back, remove the empty `b.mv`, exit 1.
8. Only if OLD is not there (`lexists`) and TMP has the inode OLD had: `KO kernel rm --kill a`. It deletes a list entry and no content.
9. `KN kernel rename b.mv b` publishes it. Repoint `srv` and `--also` links. `KN kernel start b` if it ran; if that fails, print why and the way back (`aos-mv NEW OLD`); exit 1.
10. `aos-refs OLD --to NEW --do`, and its output. Then reminders: watch policies, whom to tell, an emptied KO (deleting needs his word).

**Run again after a cut** (it cannot know whether `a` ran before): a staging entry `b.mv` is the mark. TMP empty, OLD there, same start facts: go on at 6. TMP full, OLD gone: go on at 7. `b` published but links not done: go on at 9. All print the start line and do not start. Anything else in the way: refuse.
Exit: 0 moved, nothing left; 1 something left or failed (the last line says which); 2 refused.

**Test** `wf/tools/test_aos_mv.sh`, run with `scratch run`, fake llm: an agent with env, log and timer moved while letters are sent (as `trial/m.sh`); a sub-kernel with a child; stop after 5, 6 and 8, then run again (a test-only env variable says where); refused: from inside, running without `--stop`. It counts letters sent, failed and arrived, and guards what the move relies on: `exec --stopped` leaves an empty folder.
**Verify**: the test; then `--dry` of the first real move.
**Swap**: no. **May be dropped**: yes, for the runbook.

### Step 3. Role links by hand, on each machine (no code; after his word, section 6)

1. `mkdir <root>/kernel/srv`, then `ln -s ../procs/llms/kernel/procs/eca-kernel <root>/kernel/srv/eca-kernel`; likewise `api-proxy`, `api-local`. At home they point into its own layout.
2. `aos-refs <real> --to <link> --do` for each: 26 lines at the company.

Rules: a link is relative and points at or under its own kernel's `procs/` (the portable checker refuses others). Only what several agents or tools call gets a role. The links live in the top kernel only. A sandboxed proc must list the link itself, does not start while the link leads nowhere, and must be restarted after it moves (none runs today).
**Verify**: `aos-refs <real>` shows only `via` and `content`; one real call through each llm. **Undo**: the two paths swapped.
**Swap**: no. **May be dropped**: yes; see section 6, C.

### Step 4. Tools use the link by default (about 25 lines)

- `proto9/lib/proc/top/aos-top`: `ECA_KERNEL_PLACES` goes; new option `--eca-kernel PATH`, default `<kernel>/kernel/srv/eca-kernel`; none there: one stderr line naming both. Change the `-q` cases in `proto9/test/misc/p-top.sh`. **Needs a swap.**
- `wf/tools/spec_zh_call.py`: `live_proxy()` returns `<root>/kernel/srv/api-proxy`; `SPEC_ZH_PROXY` still wins; no link: an error with the `ln -s` line. Fix the help in `wf/tools/spec-zh`. No swap, but **both machines need their links before the pull**.

**Verify**: `p-top.sh`; one `spec-zh gen` on a short page. **May be dropped**: yes, but the place lists stay, against his rule of 12-23. Needs step 3.

### Step 5. Spec text (English, about 12 lines; no code)

The `exec.md` and `real.md` lines can go in now. The promise in `portable` and the exception in `rename.md` wait until `aos-mv` has passed its test and moved something on the live tree.

- `proc/portable/main.md`, "Found again": replace the last sentence with: "X alone can go to another kernel of the same tree on the same file system: stop it, `exec --stopped --staging` it there under a temporary name with the same target and flags, rename X's folder over the empty one, `rm --kill` the old entry once its folder is gone, `rename` the new one to its name, start. It keeps working as after a rename; the new kernel's shared ns list applies." "Links into the install": allow a relative link into X's own `kernel/procs/` (the checker does already, the text does not).
- `proc/kernel/exec.md`: `--stopped` leaves an empty folder. `proc/kernel/rename.md`: that sequence is the one exception to "do not move a folder directly".
- `base/real.md`: "An ordinary link, such as `K/kernel/srv/<role>`, is no stand-in folder and is kept as given."

**Verify**: `python3 proto9/spec/spec/.exec proto9/spec`. **Swap**: goes with the next one. **May be dropped**: yes; the move works but is not promised.

## 4. Runbook draft (`wf/workflows/dev-env/07-tidy-tree.md`)

> This page is the window's checklist for moving, renaming and gathering procs in the live tree.
> With the tools: `wf/tools/aos-mv --dry --stop OLD NEW`, then without `--dry`. By hand:
>
> ```sh
> aos=~/aos/home/bin/aos; KO=...; a=...; KN=...; b=...; OLD=$KO/kernel/procs/$a; NEW=$KN/kernel/procs/$b
> ```
> 1. You are not `a` nor under it. New group: `$aos req <parent> kernel exec --name <group> ~/aos/home/src/kernel`.
> 2. **Who names it**: `grep -rlF "$OLD" <root> --include={save,registry,list,window,conf}.json`; `crontab -l`; `ls -l ~/aos/peer`.
> 3. **Is it quiet**: `$aos req $OLD agent status`. Stopping closes its open screen: ask who uses it. An eca-kernel: `$aos req $OLD eca-kernel queue` says `waiting 0`. A port: `$aos exec $OLD/peer status` shows no sync running.
> 4. **Start facts**: entry `a` in `$KO/kernel/registry.json`: target, cwd, env, log, nsopt (keep secrets out of logs). Compare the two `kernel/ns.json`.
> 5. **Move**, each line only if the one before succeeded:
>    ```sh
>    $aos req $KO kernel ls -l      # `a` running: the next line; stopped already: skip it
>    $aos req $KO kernel kill $a    # an error: stop here, something is still alive
>    T=$KN/kernel/procs/$b.mv; I=$(stat -c %i $OLD)
>    $aos req $KN kernel exec --stopped --staging --name $b.mv [--cwd D] [--log log] [--env N=V]... [--ns F]... <target>
>    python3 -c 'import os,sys; os.rename(*sys.argv[1:])' $OLD $T    # never cp or mv: they may copy, and a stopped copy still takes letters
>    [ ! -e $OLD ] && [ ! -L $OLD ] && [ "$(stat -c %i $T)" = "$I" ] && $aos req $KO kernel rm --kill $a    # the entry only
>    $aos req $KN kernel rename $b.mv $b
>    ln -sfn <new> <each link to it>
>    $aos req $KN kernel start $b
>    ```
>    `rm --kill` deletes the folder of that name with everything in it. Cut off or an error: do NOT clean up first. Look where the content is (`ls -A $OLD $T`), then carry on from the first line not done. Only if the rename failed, `$OLD` is still there and `$T` is empty: `$aos req $KN kernel rm --kill $b.mv`, start `a`.
> 6. **Repoint**: `$aos req <agent> agent llm set <all words>` for each llm line. Many: a copy of tree-tidy-1223's `cases/repoint.py` with another `NEW` table.
> 7. **Change an env value** of a proc: step 5 to a temporary name with the new `--env`, then back.
> 8. **Watch**: edit the policy files (keyed by id) and crontab, or it reports `missing`.
> 9. **Tell** the agents that write to it. Letters are not rewritten.
> 10. **Check**: `$aos req $NEW state`; a letter arrives. Screens left open name an old eca-kernel: reopen them.
> 11. **Deleting** an emptied kernel or an old proc (`rm --kill`): his word first.

## 5. What cures what

| Hurt | Cured by |
|---|---|
| Finding out: 3-7 minutes and a trial each | 1; `--dry` of 2 |
| 15-25 commands by hand | 2 |
| 26 llm lines, throwaway script | 1; none for a role after 3 |
| Env of a stopped proc | 1 shows it; 2 changes the moved proc's own; another's: runbook 7 |
| Open screens; dodging a peer sync | 2; the sync: runbook only |
| Mailing others; watch policies and crontab follow the grouping | **not cured**: shown or reminded |
| R1 an address is a place | **not cured**; 3 softens it for roles |
| R2 no call moves an instance | 2, with calls that exist; 5 promises it |
| R3 stores in many files | 1 shows all, changes llm lines and links |
| R4 running processes hold the old path | 3 for slot holders; a waiting caller fails once; the rest: shown, restart |
| R5 tools carry a place | 4 |
| R6 an agent knows itself by its place | **not cured**: one line in `llm_proxy/AGENTS.md`, by hand |

## 6. For the user to choose

1. **Role links in the tree?**
   - (A) `<root>/kernel/srv/eca-kernel`, `api-proxy`, `api-local`: a later move changes one link, and running screens follow.
   - (B) `~/aos/srv/...`, beside `~/aos/peer`: shorter, but wrong for a second tree.
   - (C) none: each move rewrites all llm lines, screens must be reopened, and `aos-top` keeps its list of places.
   - Pick **A**.
2. **When to switch the live llm lines to the links (A or B only)?** (A) Once step 1 is verified, company first, then home: 26 running agents get a new line, undone by one command. (B) At the next regrouping. Pick **A**.

Only to be told: the names `aos-refs`, `aos-mv`, `srv`.
