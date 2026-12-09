#!/usr/bin/env python3
# tests/run.py: runs the spec's behaviours one by one (call dispatch, exec, kill, procs_ctl, add) and then the kernel-tree ones in t_tree.py.
import os, signal, sys
sys.dont_write_bytecode = True           # no __pycache__ in the repo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *                        # noqa: E402,F403
import t_tree                            # noqa: E402


def t_call():
    section("call dispatch (aos-call)")
    r = run([CALL, f"{SAMPLES}/agent", "x", "y z"])
    check("a folder: runs .aos/.meta/call with the args as they are; the entry knows its folder from argv[0]",
          r.returncode == 0 and f"agent: I am of {SAMPLES}/agent, args: x y z" in r.stdout, r.stdout.strip())
    os.makedirs(f"{T}/tree/.aos/.meta")
    with open(f"{T}/tree/.aos/.meta/call", "w") as f:
        f.write('#!/bin/sh\necho "argv0=$0"; cat; exit 7\n')
    os.chmod(f"{T}/tree/.aos/.meta/call", 0o755)
    r = run([CALL, f"{T}/tree"], input="eaten\n")
    check("a folder whose entry is a script: stdin in, stdout out, exit code 7 comes back",
          r.returncode == 7 and r.stdout == f"argv0={T}/tree/.aos/.meta/call\neaten\n", repr(r.stdout))
    os.makedirs(f"{T}/plain")
    check("a folder without .aos/.meta/call = 126", run([CALL, f"{T}/plain"]).returncode == 126)
    with open(f"{T}/noexec", "w") as f:
        f.write("echo should-not-run\n")
    check("a file that is not executable = 126", run([CALL, f"{T}/noexec"]).returncode == 126)
    os.chmod(f"{T}/noexec", 0o755)
    r = run([CALL, f"{T}/noexec"])
    check("an executable text file without #! = 126 (no guessing)", r.returncode == 126 and "should-not-run" not in r.stdout)
    os.mkfifo(f"{T}/fifo")
    check("a named pipe = 126 (cannot be called in this version)", run([CALL, f"{T}/fifo"]).returncode == 126)
    check("not there = 127", run([CALL, f"{T}/nothing"]).returncode == 127)
    check("a name not in PATH = 127", run([CALL, "no-such-cmd-xyz"]).returncode == 127)
    r = run([CALL, "sh", "-c", "echo $0 $1", "a", "b"])
    check("a name without a slash is looked up in PATH", r.returncode == 0 and r.stdout == "a b\n", r.stdout.strip())


def t_exec(R):
    section("behaviours 1, 2, 4, 5: start, kill one, end by itself, crash")
    check("a root places its own .aos/proc, pointing at the kernel", pid_of(R) == kernels[-1].pid and alive(R))
    check("places exec, procs/, procs_ctl", all(os.path.lexists(f"{R}/{n}") for n in ("exec", "procs", "procs_ctl")))
    g = bg([f"{R}/exec", f"{SAMPLES}/good-proc"])
    cell = f"{R}/procs/good-proc"
    wait_until(lambda: os.path.exists(f"{cell}/ctl"))         # good-proc writes state first, then makes ctl
    st = open(f"{cell}/state").read()
    check("1. exec: a cell (a real dir) on the roster, .aos/proc points at it, it placed its own ctl and state",
          roster(R) == ["good-proc"] and not os.path.islink(cell) and alive(cell)
          and os.path.exists(f"{cell}/ctl") and f"pid: {pid_of(cell)}" in st and "name: good-proc" in st)
    r = ctl(R, "kill", "good-proc")
    check("2. procs_ctl kill good-proc answers 0, and the cell is already gone when it does",
          r.returncode == 0 and roster(R) == [], r.stderr.strip())
    check("2. the exec call that started it (in the background) gets 137", g.wait(timeout=5) == 137)
    with open(f"{T}/w0", "w") as out:
        g = bg([f"{R}/exec", f"{SAMPLES}/worker"], out=out)
    hs = helpers(f"{T}/w0")
    check("worker is on the roster, in its own cgroup, its two helpers (one setsid) alive",
          roster(R) == ["worker"] and len(cgroups(kernels[-1].pid)) == 1 and all(pid_alive(h) for h in hs))
    r = ctl(R, "kill", "worker")
    check("2. kill worker answers 0; its helpers it called directly died with it, setsid one too",
          r.returncode == 0 and not any(pid_alive(h) for h in hs) and g.wait(timeout=5) == 137)
    check("2. its cgroup is removed too", cgroups(kernels[-1].pid) == [])
    check("2. kill a name that is not there: 0", ctl(R, "kill", "nobody").returncode == 0)
    r = run([f"{R}/exec", "sh", "-c", "sleep 300 >/dev/null 2>&1 & echo $!; exit 3"])
    check("4. ends by itself (exit 3): the caller gets 3, the cell is gone",
          r.returncode == 3 and roster(R) == [], r.stderr.strip())
    check("4. what it left running in the background died with it", not pid_alive(int(r.stdout)))
    g = bg([f"{R}/exec", f"{SAMPLES}/good-proc"])
    wait_until(lambda: os.path.exists(f"{cell}/ctl"))
    with open(f"{cell}/ctl", "w") as f:
        f.write("exit 4\n")
    check("asked politely through its own ctl (exit 4): gets 4, cell gone", g.wait(timeout=5) == 4 and roster(R) == [])
    check("5. crashes (SIGSEGV): the caller gets 139, the cell is gone",
          run([f"{R}/exec", "sh", "-c", "kill -SEGV $$"]).returncode == 139 and roster(R) == [])
    r = run([f"{R}/exec", "cat"], input="through the kernel\n")
    check("the started proc uses the caller's stdin and stdout", r.returncode == 0 and r.stdout == "through the kernel\n")
    r = run([f"{R}/exec", "sh", "-c", 'echo "$AOS_NAME $AOS_SELF $([ "$AOS_NAME_PID" = $$ ] && echo pid-ok)"'])
    check("sets AOS_NAME, AOS_SELF, AOS_NAME_PID", r.stdout == f"sh {R}/procs/sh pid-ok\n", r.stdout.strip())
    r1, r2 = run([f"{R}/exec", f"{T}/nothing"]), run([f"{R}/exec", f"{T}/plain"])
    check("1. cannot start: 127 / 126 come back, no cell left", r1.returncode == 127 and r2.returncode == 126 and roster(R) == [])
    r = run([f"{R}/exec", "sh", "-c", f'{CALL} sh -c "ls {R}/procs"'])
    check("1. what a proc calls directly is part of it: no extra cell", r.stdout == "sh\n", r.stdout.strip())
    a, b = bg([f"{R}/exec", f"{SAMPLES}/agent"]), bg([f"{R}/exec", f"{SAMPLES}/agent"])
    wait_until(lambda: len(roster(R)) == 2)
    check("1. the same target twice: the second name gets -2", roster(R) == ["agent", "agent-2"], roster(R))
    ok = ctl(R, "kill", "agent").returncode == 0 and ctl(R, "kill", "agent-2").returncode == 0
    check("both killed", ok and a.wait(timeout=5) == 137 and b.wait(timeout=5) == 137 and roster(R) == [])


def t_ctl(R):
    section("procs_ctl is a program you call (behaviour 8)")
    r = ctl(R, "frob")
    check("a line it cannot read: 2, with the usage on stderr", r.returncode == 2 and "usage" in r.stderr)
    check("kill without a name: 2", ctl(R, "kill").returncode == 2)
    check("no words at all: 2", ctl(R).returncode == 2)
    check("procs_ctl does not start things (exec is not one of its words): 2", ctl(R, "exec", "true").returncode == 2)
    before = open(f"{R}/procs_ctl", "rb").read()
    r = run(["sh", "-c", f'echo "kill x" > {R}/procs_ctl'])
    check("8. old habit `echo \"kill x\" > procs_ctl`: Permission denied, the program is untouched",
          r.returncode != 0 and "Permission denied" in r.stderr and open(f"{R}/procs_ctl", "rb").read() == before,
          r.stderr.strip())
    r = run(["sh", "-c", f'echo x > {R}/exec'])
    check("K/exec is read-only too", r.returncode != 0 and "Permission denied" in r.stderr)


def t_add(R):
    section("behaviours 6 and 10: add, zombies")
    bob = bg(["sh", "-c", f'mkdir -p {T}/bobP/.aos; ln -s /proc/$$ {T}/bobP/.aos/proc; echo "stage: idle" > {T}/bobP/state;'
              f' sleep 300 & echo $! > {T}/bobP/kid; wait'])
    wait_until(lambda: os.path.exists(f"{T}/bobP/kid") and open(f"{T}/bobP/kid").read().endswith("\n"))
    kid = int(open(f"{T}/bobP/kid").read())
    r = ctl(R, "add", "bob", f"{T}/bobP")
    check("6. add bob answers 0; the roster has a link that leads to its own state",
          r.returncode == 0 and os.readlink(f"{R}/procs/bob") == f"{T}/bobP"
          and open(f"{R}/procs/bob/state").read() == "stage: idle\n", r.stderr.strip())
    os.makedirs(f"{T}/deadP/.aos")
    os.symlink("/proc/4194999", f"{T}/deadP/.aos/proc")
    eve = bg([f"{SAMPLES}/self-placed", f"{T}/eveP"])
    wait_until(lambda: alive(f"{T}/eveP"))
    for why, words in (("no .aos/proc", ["x", f"{T}/plain"]), (".aos/proc broken", ["y", f"{T}/deadP"]),
                       ("name held by a live one", ["bob", f"{T}/eveP"]), ("relative path", ["z", "eveP"])):
        r = ctl(R, "add", *words)
        check(f"6. add refused ({why}): 1 with the reason on stderr; nothing placed",
              r.returncode == 1 and "refused" in r.stderr and os.readlink(f"{R}/procs/bob") == f"{T}/bobP"
              and not any(os.path.lexists(f"{R}/procs/{n}") for n in "xyz"), r.stderr.strip())
    zed = bg([f"{SAMPLES}/self-placed", f"{T}/zedP"])
    wait_until(lambda: alive(f"{T}/zedP"))
    os.kill(zed.pid, signal.SIGKILL)       # its parent (this test) does not reap it yet: a zombie
    wait_until(lambda: not alive(f"{T}/zedP"))
    check("10. a zombie: .aos/proc still leads in, but it does not count",
          os.path.isdir(f"{T}/zedP/.aos/proc/") and open(f"{T}/zedP/.aos/proc/stat").read().split(") ")[1][0] == "Z"
          and not alive(f"{T}/zedP"))
    r = ctl(R, "add", "zed", f"{T}/zedP")
    check("6/10. add a zombie: refused (1)", r.returncode == 1 and not os.path.lexists(f"{R}/procs/zed"), r.stderr.strip())
    zed.wait()
    r = ctl(R, "kill", "bob")
    check("6. kill bob answers 0; the link is already gone", r.returncode == 0 and "bob" not in roster(R))
    check("6. only the process .aos/proc points at died; what it called directly lives on",
          bob.wait(timeout=5) == -9 and pid_alive(kid))
    check("6. bob's own dir stays, its .aos/proc broken", os.path.exists(f"{T}/bobP/state") and not alive(f"{T}/bobP"))
    os.kill(kid, signal.SIGKILL)
    carol = bg([f"{SAMPLES}/self-placed", f"{T}/carolP", "5", "0.6"])
    wait_until(lambda: alive(f"{T}/carolP"))
    check("carol added", ctl(R, "add", "carol", f"{T}/carolP").returncode == 0 and "carol" in roster(R))
    code = carol.wait(timeout=5)
    ms = wait_until(gone(f"{R}/procs/carol"))
    check("an added proc ends by itself (exit 5): its starter gets 5; the kernel drops the link at once (pidfd)",
          code == 5 and ms is not None, f"{ms:.1f} ms after it ended" if ms is not None else "")
    eve.kill()
    eve.wait()


try:
    R = f"{T}/R"
    t_call()
    start_kernel(R)
    t_exec(R)
    t_ctl(R)
    t_add(R)
    t_tree.t_nested(R)
    t_tree.t_kernel_ends()
    t_tree.t_kernel_dies()
    t_tree.t_no_cgroup(R)
    check("in the end the root roster is empty", roster(R) == [], roster(R))
finally:
    cleanup()
finish()
