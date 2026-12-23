This file is the designer's answer for tree-tidy-1223: what to build so that regrouping a live aos tree is cheap, what to reject, the order of work and the choices left to the user.

# Design: tidying a live tree

Based on [01-summary](01-summary.md) (R1-R6, C1-C8); checked in code: `kernrename.py`, `kernreg.py:203-231`, `kernold.py:139-161`, `mailput.py:82-90`. Names in `code` are proposals (§6).

## 1. Judgment

Today's cost was not the move (0.76 s) but finding who names the old path, changing 26 + n stores one by one, and tools that knew a place. So: cure R2 with two small kernel calls (one `rename(2)` across kernels, never a copy); cure R5, R6 and most of R3, R4 with a handful of role links per tree, which is what made the peers painless; only *show* the rest with one read-only program. R1 stays: an address is a place. Four pieces: `aos-refs`, `kernel/srv` links with `aos-where`, `kernel release`/`claim`, a thin `aos-mv` over them. No framework, no name service.

## 2. Options

| Option | Concretely | Leaves unsolved / cost | Verdict |
|---|---|---|---|
| (a) Checklist | a runbook page for what no program knows: a peer sync about to run, who to mail, his word for deletes | everything mechanical | **Now**, short |
| (b) Who names this path | `aos-refs`, §3.1; one file and a table | changes only what a domain command can | **Now, first** |
| (c) Move call | `kernel release` + `claim` (§3.3), `aos-mv` on top (§3.4); a spec page, tests, one swap | references elsewhere (that is b) | **Yes**, after b. Rejected forms: a kernel calling the other under its lock; an outside program editing two registries; anything that copies (the silent letter loss came from `cp -a`) |
| (d) Forwarding stub | a link left at the old place | puts old names back in the mount he tidied, blocks the name, hides stale stores | **Never**; his 12-15 ruling stands: tell the agents |
| (e1) Addresses that are not paths | ids, a name service | rewrites mail, ref.md, every store | **Never** here: a change of direction |
| (e2) Stable links | `K/kernel/srv/<role>`, §3.2 | procs nobody gave a role | **Yes, now** (hand links need no install) |
| (f) Blueprint convergence | declare the tree, a tool moves to match | no llm line, timers, env values, `--ns`; matches by place, so a move looks like delete + add | **Never for moves**; `aos-mv --dry` is the plan to mail |
| (g) Start facts always in the instance (12-18) | the instance holds how to start | changes where truth lives | **Later, his** (open since 12-20); the release file of §3.3 has that shape |
| (h) Find by asking the tree | walk `kernel/procs`, match id or ext | 0 or 2 answers (two procs carry `llm`) | **Hint only** |

## 3. Design

### 3.1 `aos-refs`: who names this path (read-only)

`aos-refs [--root R] [--also DIR]... [--table FILE]... [--to NEW [--do]] [-j] OLD`

- OLD is an absolute proc path that need not exist any more. A value matches when it is OLD, starts with `OLD/`, or holds it as a word of a command line.
- Walks every instance under R on disk: files only, stopped procs included, links not followed. Stdlib only, so it runs from the repo against any tree.
- Found by a **declared table, plus a grep for what the table misses**. A row is `domain, file glob, keys (JSON pointers, "text" or "link"), class, change template`; one JSON file beside the tool, and `--table` adds rows of domains outside the repo. A small file with a hit and no row is class `unknown`, so an undeclared store shows.
- One line per hit, `domain  holder  file#key  how`, under its class:

| Class | Rows | How it changes |
|---|---|---|
| `cmd` | `agent/save.json`: `llm`, `tools`, hook targets and argv, `cwd_set`; `agent/timer/list.json` | the domain's call on a running holder (`agent llm set`, `cwd set`, hook and timer rm + add); a stopped holder is listed "after it starts", nothing is stored for later |
| `entry` | `registry.json`: target, cwd, env (name, never value), nsopt | `release` + `claim --subst` in place; before that swap "exec anew" |
| `link` | `kernel add` links, `kernel/srv/*`, `~/aos/peer/*` | `ln -sfn`; `kernel rm` + `add` |
| `restart` | own-user `/proc/*/environ`, `cmdline`; `eca/slot` with a live holder | restart the holder (`eca close`, `eca open`) |
| `hand` | `llm/window.json`, `peer/conf.json`, ns list files, `~/aos/watch/*.json`, `crontab -l`, `~/aos/peer/.src/*/agent/llm`, tracked files of each `--also` repo | printed as file:line, never edited |
| `content` | history, letters, ledgers, logs | a count per holder; ends with one ready `mail send` line |

- `--to NEW` prints the exact command per line; `--do` runs classes `cmd` and `link` only, then scans again. Exit 0 when only `content` remains, else 1.

### 3.2 Role links `K/kernel/srv/<role>`, and "defaults, never constants"

A role is a short name for a proc that tools or many agents call: today `eca-kernel`, `api-proxy`, `api-local`, `window`. `K/kernel/srv/<role>` is a relative symbolic link to it, made with `ln -s` (precedents: plan9 `/srv`, `~/aos/peer/<m>`). No kernel code; not shown in the mount.

Lookup, one function in `lib/base` and the program `aos-where <role> [--from K]`:

1. the tool's own option or env (`--eca-kernel`, `SPEC_ZH_PROXY`: kept);
2. `$AOS_SRV/<role>` when `AOS_SRV` is set (another whole map, for tests);
3. the nearest `kernel/srv/<role>` going up from K (default `$AOS_KERNEL`, else the root argument), as `userask.py` finds `user`; a sub-kernel may hang its own;
4. none: exit 1 with one line naming the three, then the hint of (h) and the `ln -s` line.

It prints the link path, so a store keeps the link.

The rule of 12-23 (「以後都不要寫死，就用預設」), its three questions:

- *Where do defaults live, so a regrouping changes one place?* In the link: a tool's default is the word `<role>`, its place is `kernel/srv/<role>` of that tree, and `aos-mv` repoints it.
- *Can a tool ask the tree?* It asks `aos-where <role>`, which reads a link. A search answers 0, 1 or many, so it only helps whoever makes the link: none or two is said, never guessed.
- *What replaces "new place, then old place"?* `ECA_KERNEL_PLACES` (aos-top) and `live_proxy()` (spec_zh_call.py) become `where('eca-kernel')`, `where('api-proxy')`. `llm-setup` and `peer-setup` keep `--under`/`--name` for a first run, post the link at the end, and on a rerun start from where the link points (replacing `check_second`). Both machines run the same text and each tree's links point into its own layout, so the two-place lists go once both trees have links.

Stores use the link too: `eca-llm --eca-kernel <root>/kernel/srv/eca-kernel`. An open screen keeps that text and follows at its next retry (§7). Mail to a link arrives; `from` stays the real path.

### 3.3 `kernel release` and `kernel claim`

Each kernel changes only its own registry; neither calls the other. The folder is renamed once: one instance at every moment.

`K kernel release <id>`
- Refused (non-zero, English, nothing changed) unless: an exec proc, `stopped` or `sleeping`, no call on it in flight, not `staging`, root a real folder, nothing alive at or under it (`rename`'s checks, which also see an eca screen and a caller living there).
- Writes `<instance>/.release.json` (0600; refused if that name is taken): `v`, `from`, `id` and the whole entry (`env` with values, `nsopt`, `log`, status and end facts). Then sets `released` in the entry and saves. A file without the flag at load is removed (undone).
- A released entry shows `released` in `ls -l`/`-j`; `start`, `wake`, `rename` are refused and name `claim`; `rm --kill` still deletes; the name stays taken. Once its folder is gone the kernel drops the entry at its next call or load, with a log line.

`K kernel claim <path> [--name <id>] [--cwd <abs>] [--subst <old>=<new>]...`
- `<path>`: absolute, a folder with a readable `.release.json`.
- In place (`<path>` is this kernel's own released `<id>`): clear the flag, delete the file, apply `--cwd`/`--subst`, save. This undoes a release, and is the missing call that changes a stopped entry's cwd or env. `--name` is refused here (use `rename`).
- Otherwise, under the lock: the name (`--name`, else the recorded id) valid and free in registry and on disk; the resulting cwd exists; this kernel is not at or under `<path>`; nothing alive under `<path>`. Then journal `{from, to}`, `os.rename(<path>, procs/<name>)`, entry from the file (status as recorded), delete the file, save, drop the journal. A failed rename (other file system) changes nothing. At load, a journal whose `to` exists without an entry is finished from the file inside; otherwise it is dropped.
- `--subst <old>=<new>` (absolute): in target, cwd, every env value and `--ns` path, a value that is `<old>` or starts with `<old>/` gets `<new>` (a path inside a longer string is not touched; refs still shows it). It prints the names changed, never values; the last stdout line is the proc id. No `--env`: another value still means a new proc.
- A cut-off move is released at the old place (`claim` in place undoes, the other kernel's `claim` finishes), or claimed.

What follows without more code:
- Letters in the window: a stopped proc takes letters into its spool, which moves inside the folder; a sender already inside delivers by folder fds into the same inode; after the rename the sender gets "nothing is at R: not sent". No silent loss.
- Sub-kernel: its registry and children are inside the folder; `kill` puts the children to sleep, `start` wakes them. Their entries naming the old tree are `entry` lines of refs.
- The top kernel cannot be released. The new kernel's `kernel/ns.json` applies at the next start (the mover compares, not the kernel). Slots, sockets, `AOS_*` env are made anew.

### 3.4 `aos-mv`: one line for the whole move

`aos-mv [--stop] [--ns-change] [--dry] [--also DIR]... OLD NEW`. OLD = `KO/kernel/procs/a`, NEW = `KN/kernel/procs/b`: the full new path, as `rename(2)`; NEW must not exist. A script over the calls above; it keeps no state, so the same line run again continues from what the tree shows.

1. Checks, read-only. Unless all hold it prints why and exits 2:
   - both kernels answer; OLD is an exec proc of KO; b is free; one file system; KN is not at or under OLD;
   - the caller is not at or under OLD (its and its ancestors' `AOS_PROC_SELF`, `AOS_AGENT_SELF`, `AOS_KERNEL`): "you live inside what you move; run this line from outside". No detached self-move;
   - a is stopped, or `--stop` is given;
   - no screen alive under OLD (`release` would refuse it): the `eca close` line is printed;
   - `KO/kernel/ns.json` and `KN/kernel/ns.json` are the same, or `--ns-change` is given.
   Notices: the coding CLI starts a new conversation when the cwd is the instance (cwd null, or `cwd_set` under OLD); peer wire names change at the next sync.
2. `aos-refs OLD --to NEW`. With `--dry` stop here, every later command printed.
3. `KO kernel kill a` if running (`--stop` covers OLD and what is under it).
4. `KO kernel release a`; `KN kernel claim OLD --name b --subst OLD=NEW`. If the claim fails: `KO kernel claim OLD`, start it if it ran, exit 1. When KO is KN: `kernel rename a b`.
5. `KN kernel start b` if it ran.
6. `aos-refs OLD --to NEW --do`: links first (`srv`, `~/aos/peer`), then `cmd` lines, the moved proc's own included. `entry` lines of stopped holders: `release` + `claim --subst` in place; under OLD with `--stop` the children are killed, fixed and started; other running holders are printed.
7. The rest by heading: "restart to take effect", "cannot change, do by hand", "unknown", "content: tell these agents", "to go back: `aos-mv NEW OLD`". An emptied KO: the `rm --kill` line, marked as needing the user's word. Exit 0 once moved; the last line counts what is left.

Gathering (C3, C4) is `kernel exec --name <group> <kernel src>` plus one `aos-mv` per proc; C7 is the `--dry` text with the other root; C6 loses its cause, as no old copies remain.

## 4. What the spec should promise

- **proc/kernel**, new branch `move.md`: "`release <id>` marks a stopped proc as leaving and writes what the kernel keeps about its start into its instance; `claim <path>` takes a released instance under this kernel by one rename of its folder. Never two procs on one instance; a move cut off is released at the old place or claimed, and `claim` at either kernel completes it."
- **proc/kernel/exec.md**, "exec --env": "...cannot be changed after start, except that `claim --subst` replaces a path prefix in the kept values."
- **proc/portable/main.md**, "Found again": last sentence becomes "X released and claimed by another kernel of the same tree keeps working as after a rename." Table: "Sandbox lists: the new kernel's shared list applies." Links: "links in `X/kernel/srv/` are relative and stay inside X's tree."
- **base/ref.md**: "A path stored through a link names what the link points to when followed. `K/kernel/srv/<role>` is such a link for a proc many others call: a map of the tree kept by hand, resolved by the file system alone." **base/real.md**: "A path through `kernel/srv/` is kept as given: the link is the address."
- **spec/impl**: "A tool names a proc by role: its option, then `AOS_SRV`, then the nearest `kernel/srv/<role>` upward. It holds no place in the tree."

## 5. Order of work

1. **`aos-refs`, its table, the runbook page.** No install: `python3 proto9/tool/tidy/aos-refs`. Proof: on today's old paths it reproduces collect-paths §0 (six slots, stale argv, `.src` lines, control_sender's env name) and plan-b's 26 llm lines; `--to --do` replaces `repoint.py`.
2. **Role links by hand on both machines**, after his word (§6) and the trial (§7): `ln -s`, then `aos-refs <real> --to <link> --do`. No install. From here a service moves by one `ln -sfn`.
3. **`where()` and `aos-where`**; aos-top, spec-zh, llm-setup, peer-setup default through it; the stop-gap lists go; setups post links. Next swap.
4. **`kernel release` / `claim`**: code, `move.md`, tests (refusals, same inode, env and `--ns` kept, a kill between steps, letters sent during the move, a sub-kernel with children). A swap.
5. **`aos-mv`** over 1 and 4; `aos-refs` installed in `bin`.
6. Later, own lines: one recursive watch policy keyed `llms/api-proxy` (today each regrouping edits policies and crontab; refs lists them); Windows; (g) if he decides it.

## 6. The user's choices

1. **Role links.** (A) `<root>/kernel/srv/<role>`: per tree, moves with it, works in scratch trees, not in his mount view. (B) `~/aos/srv/<role>`: short, like `~/aos/peer`, but one per machine and wrong for a second tree. (C) none: each regrouping repoints the 26 lines again and tools keep place lists. Pick A.
2. **Names he will see.** `release`/`claim` (the spec's own word "claims"), or `export`/`import` (zpool), or `detach`/`attach`; programs `aos-mv`, `aos-refs`, `aos-where`; folder `srv`. Pick the first of each.
3. **Old addresses after a move.** (A) gone, agents are told (his 12-15 ruling; pick). (B) a link kept some days: old names stay in the mount.
4. **Switch the live llm lines to links now** (step 2), here and at home. Pick yes; the two trees then need not be grouped alike.

The rest is settled above by precedent (`rename(2)`, `/srv`, zpool).

## 7. Weak points, and what a short trial should check

- **Calls through a link** (least sure; step 2 rests on it). In a scratch tree: an eca with `--eca-kernel <link>` takes and returns a slot; `aos req <link> llm call` answers; repoint the link while a screen waits and see it reach the new kernel; a proc shut in by ns lists calls through the link (lists name real paths).
- **Checkers**: does a decl reject `kernel/srv` in a kernel's folder, or a relative link leaving "X's own part"?
- **Rename under senders**: letters sent in a loop during `claim` are each in the new spool or reported failed.
- **Lazy drop**: a released folder gone for another reason (a hand `rm`) is forgotten too; only a log line guards it.
- **The table** is as good as its rows (hook argv, timer writers: "not confirmed"); `unknown` is the guard. Try it read-only on the live tree.
- **A peer sync about to run** and **Windows** (renaming an open folder fails: refused, undone) stay in the runbook.
