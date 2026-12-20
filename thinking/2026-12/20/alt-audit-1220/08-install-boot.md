Audit findings for item 7 (areas not covered yet), part 1: the installer (proto9/install, spec/base/home) and aos-boot / aos-shutdown, checked by reading and by installing into scratch folders under /tmp (nothing booted, aos-boot not run).

# alt-audit-1220 / 08 — installer, boot and shutdown

Snapshot: HEAD moved from `dcbc9c4e4` to `396f1a78d` while I worked; the install scripts did not change in between. Installs were made with `proto9/install/install /tmp/aud8.*/…`. Findings that are already in 01-base (F5 transitional `bin/` names, F10 white-space folder made before refusal), 06 (M1 prerequisites, L5 upgrade steps) or 04/07 (env, umask) are not repeated.

## MED

### M1. Installed programs write `__pycache__` into `$AOS_HOME` whenever they run under another `python3` than the one install used
- Spec: `proto9/spec/base/home/main.md:66` "Everything in `$AOS_HOME` is installed content; aos's programs do not write into it." Also `main-detail.md:31`.
- Code: `proto9/install/install-end:6-16` compiles `lib/` once, for whichever `python3` is first on the installer's PATH. Only some entries set `sys.dont_write_bytecode`: aos-boot, aos-shutdown, decl-check, quotes, aos-mount, and the tool `.exec` files. About 38 do not. Among them are `lib/proc/kernel/kernel:10-21`, `lib/agent/agent-src`, `lib/llm/kernel/llm-kernel`, `lib/agent/eca/eca-llm`, `lib/agent/timer/timerproc`, `lib/agent/mail/mail-put` and `lib/webchat/webchat`. `lib/base/aospath.py` does not set it either. `aos-boot:158-162` passes the caller's PATH on (it only puts `bin/` first), and every entry starts with `#!/usr/bin/env python3`.
- Run: I installed with python 3.14 (153 `.pyc`, all `cpython-314`). Then I ran `src/human/.exec help` and `lib/proc/kernel/kernel help` with a python 3.12 first on PATH. Result: 142 new `*.cpython-312.pyc` files under `$H/lib/proc`, `lib/llm` and `lib/base`. The tree is owner-writable (`install-end:19` takes only `go-w`), so nothing stops it.
- When it bites: on a rolling distro (this machine is Manjaro, python 3.14) the next python minor upgrade does it on the first boot. It also happens when a venv, uv or conda `python3` is first on PATH while the user runs `aos-boot`.
- Fix: `aos-boot` puts `PYTHONDONTWRITEBYTECODE=1` into the kernel's env (every proc inherits it), or `aospath.py` sets `sys.dont_write_bytecode = True` (every entry imports it first).
- Confidence: verified by running.

## LOW

### L1. An install that is killed part way leaves a tree that looks complete, and aos-boot accepts it
- Spec: `proto9/spec/base/home/main.md:76` (refuse a non-empty target; to install, delete and install again). `install:24`: "1 a step failed (the half-made tree is left for you to look at)". That covers a failed step, but a killed install prints nothing.
- Code: `install:72-79` runs the copy, then `bin/`, then writes `doc/installed-from` (`:76`), and only then compiles and runs chmod (`install-end`). There is no completion marker. `aos-boot:58` checks only that `bin/aos-kernel` exists.
- Run: I sent SIGTERM to the install's process group after 10, 30, 60, 100 and 150 ms:
  - At 60 ms or later: all 27 `bin/` links, `bin/aos-kernel` and `doc/installed-from` were there, but only 0, 5 or 13 of the 30 `__pycache__` folders.
  - At 10–30 ms: `lib/` was partly copied, and there was no `bin/`.
  - The only sign of the late cases is the missing bytecode, and a run with the same python then writes it into the tree (see M1).
- Fix: write `doc/installed-from` as the very last step, after `install-end`, and have `aos-boot`/`aos-shutdown` refuse a home that lacks it.
- Confidence: verified by running.

### L2. install's compile step imports Python modules from the caller's current folder
- Code: `install-end:6`: `python3 - "$D/lib" <<'EOF' … import compileall, os, sys`. With `-`, `sys.path[0]` is `''` (the cwd).
- Run: a `compileall.py` in the folder I ran install from (it prints a line and stubs `compile_file`). Output: `PLANTED compileall ran`, then `installed: …`, exit 0, and 0 `__pycache__` folders in the tree.
- Effect: running install from a folder that someone else can write (a shared `/tmp`, a downloaded archive) runs their code. The bytecode step is also silently skipped.
- Fix: `python3 -I -`.
- Confidence: verified by running.

### L3. `--commit` is not checked against anything, and with it "dirty no" is written whatever the working tree holds
- Code:
  - `install:63`: `if [ -n "$COMMIT" ]; then DIRTY=no`. It does not check that the hash names the commit or that the files match it.
  - `:47` accepts any hex string (`--commit abc` gave `from: commit abc, dirty no`).
  - `install --commit` with nothing after it: the loop at `:43` does not run (`$# -gt 1` is false), so `--commit` becomes the destination. `mkdir: unrecognized option '--commit'`, `error: install: cannot make --commit`, exit 1. Bad use should give exit 2.
- Effect: `doc/installed-from`, which `install/handbook/home.md:106` tells agents to read, can claim a clean, known commit for an install from a dirty checkout. Without `--commit`, the dirty test uses `git status --porcelain` (`:66`), which does not see ignored files. The repo's `.gitignore` ignores any `bin/` and `build/` folder, so such a folder under `proto9/lib`, `src` or `tool` would be copied with `dirty no` (none exists today).
- Confidence: verified by running (`--commit abc`, bare `--commit`); the ignored-file case is by reading.

### L4. An `AOS_HOME` with `:` in it is installed, then breaks PATH everywhere
- Spec: `proto9/spec/base/main-metatable.md:71` "The value is an absolute path with no spaces". `:` is not ruled out.
- Code: `install:59` refuses only `[[:space:]]`. `install:83` prints `export … PATH=$AOS_HOME/bin:$PATH`. `aos-boot:161-162` builds the kernel's PATH as `hb + ':' + path`.
- Run: `install /tmp/aud8.Hmyj/a:b/h` → exit 0. PATH then holds `/tmp/aud8.Hmyj/a` and `b/h/bin`, so `aos`, which the system texts tell agents to type, is not found.
- Fix: refuse `:` in install and aos-boot. Also say "no `:`" in main-metatable.
- Confidence: install verified by running. The PATH split is by reading (not booted).

### L5. The kernel, aos-boot and aos-shutdown recognise a root's processes only by the exact path string, so a root reached through a link is two different roots
- Spec: `proto9/spec/proc/kernel/impl.md:24`: the old process counts as alive when its env has `AOS_PROC_SELF` set to this endpoint. `main-restart.md:70-75`. `aos-shutdown`'s docstring: "waits until it has ended and nothing it ran is left".
- Code: `lib/proc/kernel/kernold.py:24` (`pid_on`) and `:80,104` (`procs_under`) compare the bytes of the env value with the path given. `aos-boot:124` and `aos-shutdown:113` use `abspath`, not `realpath`. Only `aos-shutdown:100-101` (`is_top_kernel`) compares real paths.
- Run (snippet, temp folders): a `sleep` started with `AOS_PROC_SELF=<T>/link/root/kernel/procs/a`, where `link` → `real`:
  - `still_there(<T>/link/…/a, pid)` gives `pid … is alive`.
  - `still_there(<T>/real/…/a, pid)` gives `None`.
  - `procs_under(<T>/real/root)` gives `[]`.
- Effect, when the tree was booted as `~/aos/run/root` and HOME or a parent is a link, and the other spelling is used later:
  - `aos-shutdown <other spelling>` says nothing is left and exits 0 while processes of the tree run (`aos-shutdown:152-164`).
  - `aos-boot`'s "still alive from an earlier run" note misses them (`:151-152`).
  - After a kernel `kill -9`, a reboot through the other spelling starts a second copy of any surviving proc that has no answering `.sock` (`kernlib.py:173-176`).
- Fix: `realpath` the root in aos-boot and aos-shutdown before anything else (the kernel then gets one spelling), and compare real paths in `procs_under`.
- Confidence: verified by running the snippet. The three effects are by reading.

### L6. aos-boot starts a top kernel on the instance of a nested kernel; aos-shutdown refuses the same root
- Code: `aos-boot:128-150` accepts any folder with a `kernel/` in it, and checks only the lock and `state`. `aos-shutdown:126-128` refuses a root whose lock holder carries `AOS_PROC_SELF=<root>` ("run by the kernel above it").
- Effect: `aos-boot ~/aos/run/root/kernel/procs/work` while `work` (a kernel under the root kernel) is sleeping or stopped starts an unmanaged top kernel there. The root kernel's later `kernel wake work` is refused "still running from before this kernel started" (`kernlib.py:173-176`, through its `.sock`), and its registry keeps `sleeping`.
- Fix: refuse a root whose parent folder is `…/kernel/procs` of a folder with `kernel/registry.json` that lists it.
- Confidence: verified by reading (aos-boot not run, as briefed).

### L7. Ctrl-C on aos-boot or aos-shutdown gives a traceback and no word on the kernel, which keeps going
- Code: neither `aos-boot:106-201` nor `aos-shutdown:105-164` handles `KeyboardInterrupt`/SIGTERM. The kernel runs in its own session (`aos-boot:166` `start_new_session=True`), so it keeps starting, or keeps stopping. The docstrings list exits 0/1/2 only; this gives 130.
- Fix: catch it and print one line: `interrupted; the kernel (pid N) was not stopped, check with aos req <root> state`.
- Confidence: verified by reading.

## Checked, no finding

- Copies, not links: no absolute link and no link leaving the tree. No `/home/…/repo` or `proto9/` path is used at run time (only in comments and help text). Editing the repo does not change an install.
- Modes: no file or folder group- or world-writable. 73 executables. `iface/` is byte-for-byte `proto9/spec`.
- `spec/base/home/decl.json`: all 9 requires pass on a fresh install.
- Install twice: the second gives exit 2 and changes nothing. A relative path, a non-ASCII path (`日本語/h`), and TAB or newline in the path (refused, exit 2). A read-only parent gives exit 1 with mkdir's reason.
- Every Python file under `lib/` and `tool/` compiles under 3.11. 3.11–3.14 all install. No minimum version is stated anywhere (06 M1).
- Neither install nor aos-boot checks for tmux, bwrap or fusermount3 (06 M1). install's leftover check: every name in `install-bin` and `install-copy` exists. `tool_not_installed` names `speccheck`, which has no tracked file (a dev checkout holds only `__pycache__`). No `--base` or in-place upgrade exists; the only path is rm and install (`main-detail.md:35`).
- Kernel start: a damaged registry (not JSON, wrong types, bad id) gives one `error:` line before output goes away (`kernreg.py:80-100`). `kernel/pid` as a link or FIFO is refused. Root socket paths of 100 bytes or more go through `/proc/self/fd` (`aossock.py:17`).

## Unverified leads

- `K/kernel/registry.json` replaced by a FIFO: `kernreg.read` opens it blocking (`kernreg.py:84`) before the kernel quiets its output. aos-boot would wait 15 s and say "did not come up … not killed" while the kernel holds the lock. aos-shutdown can still SIGTERM it.
- install into a destination inside `proto9/lib` or `proto9/src` would copy a folder into itself. Not tried, because it writes into the repo.
