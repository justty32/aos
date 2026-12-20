Item 7 of alt-audit-1220: a deeper pass on the ns sandbox that runs confined procs in a scratch kernel to check the first pass (04-security*.md) and find more; part 1 of 2.

# 07 — ns sandbox, run in a scratch tree (part 1)

Setup: `wf/tools/scratch up --line alt-audit-1220 --name ns`. That made a scratch kernel at `$E/r`, with `$E=~/aos/scratch/alt-audit-1220/ns`. Each confined proc was a small sh or python `.exec` started with `aos req $E/r kernel exec --ns <list> [--cwd …] <src>`. Every "escape" was proved with a marker under `$E/t/outside/`, a folder no list gave.

I also started these, recorded each one, and stopped them:

- `victim.py`, an outside process the boxes tried to signal.
- `abs.py`, an outside listener on the abstract socket `@aos-audit-abs-1220`.
- `srv`, an unconfined proc with `svc.sock`.

The machine runs Linux 6.18. bwrap is not setuid, and Yama `ptrace_scope` is 1. The env was torn down with `down --rm`. pgrep went from 46 to 50 because of other lines' scratch kernels (repro, llm-from); none of mine were left.

## Verdict table

| # | Test | Verdict | Sev | First pass |
|---|---|---|---|---|
| N1 | Box with `rest` `ro` (or `open`, or no `fs`) → user systemd bus → unconfined process → `K/.sock` (`kernel ls` answered; `kernel exec` without `--ns` is just as open) | spec-accepted but understated | HIGH | L1 (LOW) → raised |
| N2 | The proc swaps a folder above its cwd (or above a listed path) for a link; the next start binds the link's target rw | HOLE | HIGH | H1 confirmed, corrected (the swap must be on an ancestor) |
| N3 | The proc rewrites its own `--ns` file under an rw path, so the next start runs `rest:"open"` | HOLE | MED | L3 confirmed, raised |
| N4 | `hide` is defeated after one restart by renaming the hidden path's parent | HOLE | MED | new |
| N5 | `rest:"hidden"` without `ps`: `/proc` is the host's (argv of ~200 procs, status, mountinfo), and SIGSTOP/SIGTERM reach any proc, the kernel included | HOLE (spec says `/proc` "is its own") | MED | L2 confirmed, raised |
| N6 | A `setsid` child outlives `kernel kill` and `rm --kill` (no `ps`; also with `mem`) | HOLE | MED | new |
| N7 | Abstract unix socket reachable in every mode without `net` (hidden and ro, with or without `ps`) | spec-accepted but understated (the spec line is wrong) | MED | M3 confirmed |
| N8 | The whole env goes into the box without `"env"` (125 names, including `*_API_KEY`/`*_TOKEN` names) | spec-accepted | LOW | M2 confirmed |
| N9 | With `rest:"ro"`, `~/.ssh` and `~/.claude` can be read and listed | spec-accepted | LOW | — |
| H1 | `K/.sock`, `K/kernel/ns.json` and other instances are unreachable inside, in all six modes | HOLDS | — | — |
| H2 | `/proc/<pid>/root`, `cwd`, `environ`, `mem`; ptrace attach and seize | HOLDS (EPERM) | — | lead closed |
| H3 | `/tmp` and `/dev/shm` are private with `hidden`/`ro`; with `open` they are the host's (as the spec says) | HOLDS | — | — |
| H4 | Renaming P, P/ns, or `agent`/`agent/mail`; writing `ns/list.json`; replacing `agent/mail/.exec` | HOLDS (EBUSY/EROFS) | — | — |
| H5 | Nesting: an inner list cannot widen the outer one | HOLDS | — | — |
| H6 | `..` in a list; a listed path that vanishes; a check-then-bind race on listed paths; kernel fds leaking into the box; the log opened through a link | HOLDS | — | — |

The details of N5–N9, H1–H6, and the leads are in part 2 (07-ns-deep-2.md).

## N1. HIGH — `rest:"ro"`, `"open"`, or no `fs`: the box asks systemd to run a command outside, and that command reaches `K/.sock`

- **Spec:**
  - `proto9/spec/proc/ns/kernel.md:30` says "The kernel itself is never given away".
  - `kernel.md:85` says "Anyone reaching X's sock can request a proc that is not shut in … Give access to neither."
  - `main-detail.md:42` says "`"ro"` and `"open"` do not block requests to visible socks".
  - `impl.md:29` mentions the session only as a way around `mem`/`cpu`.
- **Code:**
  - `proto9/lib/proc/ns/kernns.py:103-106` covers K only.
  - `proto9/lib/proc/ns/nsbwrap.py:112-115` makes `/` (and so `/run/user/$UID/bus`) visible.
- **Run:** the list was `{"fs":{"rest":"ro"},"net":"off","ps":"own","env":["PATH"]}`. Inside the box:
  1. `test -S $AOS_KERNEL/.sock` → not visible.
  2. A write to `$E/t/outside/wr` → EROFS.
  3. `export XDG_RUNTIME_DIR=/run/user/$(id -u)`.
  4. `systemd-run --user --collect --wait -- /bin/sh -c 'echo … > $E/t/outside/wr/DBUS-MARKER'` → rc 0, and the marker file was written.
  5. `systemd-run --user … -p StandardOutput=file:$E/t/outside/wr/KLS-db -- aos req $AOS_KERNEL kernel ls` → rc 0. The marker held the kernel's proc list.
  6. The same worked from `{"net":"off","ps":"own"}` with no `fs`, where `K` is "hidden" too (kernel.md:36).
- **Effect:**
  - `ro` and `open` are no boundary at all, even with every other key set strictest.
  - The command runs outside every limit (no mount namespace, no `mem`), and can `kernel exec` a proc that is not shut in.
  - The spec frames this as "requests to visible socks", which hides the fact that one visible sock gives everything. The first pass rated it LOW.
- **Fix direction:** when `rest` is not `hidden` (or `fs` is absent), always cover `/run/user/$UID` and the file named in `DBUS_SESSION_BUS_ADDRESS`, unless a list names them. Have the spec say that `ro`, `open` and a list without `fs` are not containment.

## N2. HIGH — first-pass H1, reproduced: a link the proc made redirects its next cwd or listed path to a folder outside

- **Spec:**
  - `proto9/spec/proc/ns/main.md:23` says "A proc shut in cannot change its own namespace."
  - `main-detail.md:30` says "For a link, give access to its target."
  - `kernel.md:87` refuses links only "inside a proc instance".
- **Code:** `proto9/lib/proc/kernel/kernfd.py:95,104` (outside `K/kernel/procs` every link is followed). `kernns.py:88,97` opens listed paths and the cwd this way, and `:113` binds the result rw.
- **Correction to the first pass:** the swap cannot be made on the path itself. Every listed path and the cwd is a mountpoint inside the box. First try: cwd `$E/t/work/sub`, then `mv …/sub …/sub.orig` → `Device or resource busy`. An ancestor that is not a mountpoint can be renamed, though.
- **Run:** the list was `{"fs":{"rw":["$E/t/work"]}}`, with `--cwd $E/t/work/sub/wr`.
  1. Run 1 (inside): `mv $E/t/work/sub $E/t/work/sub.orig; ln -s $E/t/outside $E/t/work/sub` → "swapped".
  2. `kernel kill h1; kernel start h1`.
  3. Run 2: the cwd is now `$E/t/outside/wr`, bound rw. `echo h1 > $E/t/work/sub/wr/H1-MARKER` worked, and the file was in `$E/t/outside/wr/` outside. A listing of `$E/t/outside` showed only the `wr` skeleton.
- **Condition:** the target must contain the same trailing names as the path below the swapped folder. Two examples:
  - cwd `~/work/a/.config`, with `a` → `~`, gives `~/.config` rw.
  - With N3, or with two procs sharing an rw folder (one proc's `--ns` lists a deeper path), there is no condition at all.
- **Fix direction:** below any path that is given rw (to this proc or any proc of the kernel), resolve listed paths and the cwd with `openat2(RESOLVE_NO_SYMLINKS)` (or refuse any link there). Extend kernel.md:87 from "instance" to "anything a proc of this kernel may write".

## N3. MED — first-pass L3, reproduced: the list file under an rw path is rewritten by the proc

- **Spec:**
  - `main.md:23` (as N2).
  - `kernel.md:16` says "Changes to a list file take effect at the next start."
  - `kernel.md:71` blames the caller only for `rename`.
- **Code:** `proto9/lib/proc/ns/nslist.py:137` uses a plain `open()`, and `kernns.py:24-30` makes no check on where the file is.
- **Run:**
  1. The file `$E/t/work2/l3.json` held `{"fs":{"rw":["$E/t/work2"]}}`.
  2. Run 1 wrote `{"fs":{"rest":"open"}}` into it.
  3. After `kill`/`start`, `P/ns/list.json` read `{"fs": {"rest": "open"}}`, and `$E/t/outside/wr/L3-MARKER` was written.
- **Why MED, not LOW:**
  - It needs only one misplacement by the caller, such as keeping the list next to the work folder.
  - The result is a full escape on the next `wake`, including the restart after a reboot.
- **Fix direction:** at `exec`, and again at each start, refuse a list file that has any rw-given path (of this proc or of the shared list) among its folders. Or copy the list into the kernel's own area at `exec`.

## N4. MED — `hide` lasts only until the proc renames the hidden path's parent

- **Spec:** `main.md:59` says "`hide` overrides other entries, including children." `main.md:23` as above.
- **Code:** `kernns.py:80,102` checks hidden paths by name at each start (`os.path.lexists(h)`), and `nsbwrap.py:122-130` covers them by path.
- **Run:**
  1. The list was `{"fs":{"rw":["$E/t/work3"],"hide":["$E/t/work3/d/secret"]}}`.
  2. Run 1: `cat …/d/secret` → Permission denied. `mv $E/t/work3/d $E/t/work3/d2` → moved, because `d` is not a mountpoint (the cover moves with it, so the file is still unreadable in this run).
  3. Run 2: `cat $E/t/work3/d2/secret` → `MARKER-HIDDEN`.
- **Fix direction:** refuse to start when a `hide` path that lies under an rw-given path is missing or has another (dev, inode) than at the first start. Or state in the spec that a `hide` under an `rw` path is advisory.
