Item 7 of alt-audit-1220: a deeper pass on the ns sandbox in a scratch kernel, part 2 of 2 (N5–N9, what holds, and leads).

# 07 — ns sandbox, run in a scratch tree (part 2)

`$E` = `~/aos/scratch/alt-audit-1220/ns` (now removed). The probe is a python `.exec`. It checks access, existence and listing (`os.access`/`listdir` only; it never printed a login or key file), tries connects and signals, and writes `P/report.json`. Each mode is a separate proc name.

## N5. MED — `rest:"hidden"` without `ps`: `/proc` belongs to the host, so a "hidden" box reads every process's argv and can stop the kernel

- **Spec:**
  - `proto9/spec/proc/ns/main-detail.md:56` says that with `rest` `"hidden"` "`/proc` is its own".
  - `:57` gives "as outside" only for `ro`/`open`.
  - `:68` covers `ps`.
- **Code:** `proto9/lib/proc/ns/nsbwrap.py:116-117`. `--proc /proc` without `--unshare-pid` mounts a procfs of the host's pid namespace.
- **Run, mode `{"fs":{}}`:**
  - `/proc` showed 505 pids.
  - `cmdline` of 197 procs was readable. 16 mention claude, and 15 have argv over 1 KB (eca's system text, see 04 L6).
  - `status`, `stat`, `wchan`, `cgroup` and `mountinfo` of others were readable. `environ`, `io`, `stack`, `syscall`, `root`, `cwd`, `mem` and fd links gave EPERM.
  - `os.kill(kernel, 0)` was allowed. SIGSTOP put the victim in state `T`. SIGTERM killed it.
  - With `"ps":"own"`, 2 pids were visible and there were no signals.
- **Effect:**
  - Denial of service: the box can stop or kill the kernel and every agent.
  - Any secret or prompt in another process's argv leaks into a box that the spec calls hidden.
- **Fix direction:** with `rest:"hidden"`, always add `--unshare-pid`. The spec already promises its own `/proc` there. Consider the same default for every list with `fs`.

## N6. MED — a child that runs `setsid` outlives `kernel kill` and `rm --kill`

- **Spec:** `main.md:148-149` says "What starts it can kill it and its entire process tree inside. When the target ends, kill remaining processes inside."
- **Code:** `proto9/lib/proc/ns/ns-run:107` kills only bwrap's process group. `nsbwrap.py:109` `--die-with-parent` reaches only bwrap's direct child. The systemd scope used for `mem` is not stopped.
- **Run:** `.exec` ran `setsid python3 sv.py aosauditsurvivor &` and then `exec sleep 300`. After `kernel rm --kill`, `pgrep aosauditsurvivor`:

  | List | After `rm --kill` |
  |---|---|
  | `{"fs":{}}` | alive (pid 531556) |
  | `{"fs":{"rest":"open"}}` | alive |
  | `{"fs":{},"mem":"512M"}` | alive |
  | `{"fs":{},"ps":"own"}` | gone |

  I killed the survivors myself.
- **Effect:**
  - A survivor keeps its mounts and so its rw paths after the kernel reports the proc gone.
  - It is not in `ls`. It survives `aos-shutdown`, and in practice a restart of the proc (two copies on one P).
- **Fix direction:** kill by namespace or cgroup, not by group. Always use a pid namespace (bwrap's pid 1 takes everything with it), or stop the scope or cgroup at the end.

## N7. MED — first-pass M3, confirmed: abstract sockets are reachable in every mode but `net:"off"`

- **Spec:** `main-detail.md:62` says "A unix socket is a file controlled by `fs`; `net` does not affect it." For abstract sockets both halves are wrong: `fs` does not control them, and `net` does block them.
- **Code:** `nsbwrap.py:110`.
- **Run:** a listener outside on `@aos-audit-abs-1220` gave CONNECTED from `{"fs":{}}`, `{"fs":{},"ps":"own"}`, `rest:"ro"` (with and without `ps`), `rest:"open"`, and `{"ps":"own"}`. With `{"fs":{},"net":"off"}` it gave ECONNREFUSED: that box has its own netns.
- **Live listeners:** `/proc/net/unix` on this machine has abstract listeners for X11 (`@/tmp/.X11-unix/X0..X2`), ICE and the nvidia xdriver. A first-pass sub-reviewer found that X refuses a connection without a cookie.
- **Fix direction:**
  - Apply Landlock `SCOPE_ABSTRACT_UNIX_SOCKET` whenever `fs` is set, or `--unshare-net` by default.
  - Correct `:62`.

## N8. LOW — first-pass M2, confirmed inside the box: without `"env"`, the box gets the kernel's whole env

- **Spec:** `main-detail.md:20` and `kernel.md:69` allow this.
- **Code:** `kernns.py:39-44`.
- **Run:** 125 names arrived in every mode without `env`, including three `*_API_KEY`, two `*_TOKEN`, and `DBUS_SESSION_BUS_ADDRESS`. Only names were recorded, never values.
- **Spec quirk:** with `"env":["PATH"]` the box still gets `AOS_KERNEL` (kernel.md:69), which tells it where K is. That is harmless while K stays covered, and useful to it after N1.
- **Fix direction:** as in 04 M2. With `fs` set and no `env`, default to a small allowlist.

## N9. LOW — with `rest:"ro"`, the user's private folders can be read

`~/.ssh` (4 entries) and `~/.claude` (34) passed `os.access(R_OK)` and could be listed. `~/.claude.json` passed `R_OK`. `main-detail.md:40` says so and tells the author to use `hide`.

- **Effect:** combined with N7, or with `open`, nothing stops the data leaving.
- **Fix direction:** have the spec suggest `"hide":["home"]` next to every `ro` example, or make `ro` hide `home` unless it is listed.

## What holds (run)

- **H1, kernel unreachable directly:**
  - In all six modes (`hidden`, `hidden+ps`, `hidden+net`, `ro`, `ro+ps`, `open`, and no `fs`), `K/.sock` → FileNotFoundError. `K/kernel/ns.json` and another proc's instance (`procs/srv`) do not exist inside.
  - `K` itself is a tmpfs at 0111 with `ro`/`open`, so `ls` gives Permission denied.
  - Connecting through `/proc/<kernel>/root/K/.sock` → EPERM.
  - The only route found to K is N1.
- **H2, no process access:** `/proc/<pid>/root`, `cwd`, `environ`, `mem` and `maps` of the kernel and of outside procs → EPERM, because the user namespace differs. ptrace ATTACH and SEIZE → EPERM, because of Yama 1 plus the user namespace. This settles the first pass's "setuid bwrap" lead for this machine: bwrap is not setuid here.
- **H3, temp folders:**
  - With `hidden` and `ro`, `/tmp` and `/dev/shm` are private and empty. Writes stayed inside; nothing appeared in the host's `/dev/shm` or `/tmp`.
  - With `open` they are the host's (main-detail.md:53).
  - `/run/user/$UID` does not exist with `hidden`.
- **H4, its own instance:**
  - `mv P/ns`, `mv P/agent` and `mv P/agent/mail` → EBUSY.
  - `ns/list.json`, `rm agent/mail/.exec` and `ln -s … agent/mail/.exec2` → EROFS.
  - `mv P P.x` → EROFS.
  - `agent/mail/spool` stays writable (by design).
  - It cannot reach the registry: no sock. Through N1 it can.
- **H5, nesting:**
  - An inner kernel boxed `rest:"ro"`, with an inner list `rw:[$E/t/outside/wr]` → "can only be read here; it cannot be given as writable".
  - With an inner list `rest:"open"` → writes give EROFS.
  - An inner kernel boxed `hidden` (ro `/usr` and its src) → the outside path "does not exist", and inner `open` cannot see `$E/t/outside`.
  - The bwrap layers nest, so an inner list cannot widen the outer one.
  - N1, though, works from any proc of an inner kernel that is boxed `ro`, as test/ns/nest-ro.sh sets it up.
- **H6, edge cases:**
  - A list path with `..` → refused (`nslist.py:63`).
  - A `--cwd` with `..` → normalized lexically (`kernns.py:96`). The cwd may be anywhere by design (main-detail.md:54).
  - An rw path deleted before `start` → refused, and the proc stays stopped (kernel.md:51).
  - Listed paths and the cwd are bound by the O_PATH fd that was checked (`kernns.py:88,97`; `nsbwrap.py:133-138`), so the path cannot be swapped between the check and the bind.
  - The box's fds were only 0, 1 and 2, with 1 and 2 pointing to `P/p.log`.
  - The `--log` file is opened with `O_NOFOLLOW` through the folder's fd (`aoslog.py:63-66`).

## Unverified leads

- **Binds by path:** the source folder, `$AOS_HOME`, `lib/` and the program's file are bound by path (`kernns.py:114-116`, `nsbwrap.py:139-140`), not by fd. A proc whose source folder sits under its own rw path can use the N2 ancestor swap to have a different folder bound read only. The folder must contain an executable `.exec` at the same tail. Not run.
- **Cwd made read only:** when `--cwd` is the source folder and `rest` is `hidden`, `given_ro` puts a read-only bind of the source folder after the cwd's rw bind at the same depth (`kernns.py:112-116`). The cwd then becomes read only. This is a functional bug, not a hole. Not run.
- **Disk:** a box can fill the disk K sits on, because P is rw with no quota. The spec promises only `mem`/`cpu`. Not run.
- **`mem` escape:** N1 also escapes `mem`/`cpu`, as impl.md:29 already says. It needs no nesting.
