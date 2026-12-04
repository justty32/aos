#!/usr/bin/env python3
# tests/run.py: starts a real kernel from ../kernel-first-1204, checks aos-fits against it, its procs and plain folders, and runs edge probes a, b, d.
import os, signal, sys
sys.dont_write_bytecode = True           # no __pycache__, here or in kernel-first-1204/tests
ME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # not HERE: lib has its own
sys.path.insert(0, os.path.join(os.path.dirname(ME), "kernel-first-1204", "tests"))
from lib import *                        # noqa: E402,F403  (kernel-first's helpers: T, start_kernel, check, cleanup...)

FITS = os.path.join(ME, "aos-fits")
IF = os.path.join(ME, "iface")
ALICE = os.path.join(os.path.dirname(ME), "agent-first-1204", "alice")


def fits(obj, name):
    r = run([FITS, obj, f"{IF}/{name}"])
    return r.returncode, r.stdout


def mk(path, text=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def t_kernel(R):
    section("a running kernel and its procs")
    check("a running kernel fits kernel-a01", fits(R, "kernel-a01") == (0, ""))
    check("a running kernel fits kernel-a02", fits(R, "kernel-a02") == (0, ""))
    check("a root kernel also fits proc-a01 (it places its own .aos/proc)", fits(R, "proc-a01")[0] == 0)
    g = bg([f"{R}/exec", f"{SAMPLES}/good-proc"])
    cell = f"{R}/procs/good-proc"
    wait_until(lambda: os.path.exists(f"{cell}/ctl"))
    check("a started proc's folder fits proc-a01 (.aos/proc is a link to a folder: counted as a non-folder)",
          fits(cell, "proc-a01") == (0, ""))
    check("a started proc does not fit kernel-a01", fits(cell, "kernel-a01") == (1, "exec: missing\n"))
    ctl(R, "kill", "good-proc")
    g.wait(timeout=5)
    p = bg([f"{SAMPLES}/self-placed", f"{T}/bob"])
    wait_until(lambda: alive(f"{T}/bob"))
    p.kill(), p.wait()
    check("a dead proc's folder (broken .aos/proc) still fits proc-a01: layout cannot see dead",
          not alive(f"{T}/bob") and fits(f"{T}/bob", "proc-a01") == (0, ""))
    check("agent-first's alice fits agent-a01", fits(ALICE, "agent-a01") == (0, ""))


def t_plain():
    section("plain folders")
    os.makedirs(f"{T}/empty")
    check("an empty folder fits none", all(fits(f"{T}/empty", n)[0] == 1 for n in os.listdir(IF)))
    mk(f"{T}/only-exec/exec")
    r = fits(f"{T}/only-exec", "kernel-a02")
    check("a folder with only exec fits kernel-a01", fits(f"{T}/only-exec", "kernel-a01") == (0, ""))
    check("... but not kernel-a02, one line per missing member", r == (1, "procs: missing\nprocs_ctl: missing\n"), r)
    os.makedirs(f"{T}/exec-dir/exec")
    r = fits(f"{T}/exec-dir", "kernel-a01")
    check("exec as a folder does not fit", r == (1, "exec: want a non-folder, found a folder\n"), r)
    r = fits(f"{T}/empty", "proc-a01")
    check("a missing folder is reported once, not each member under it", r == (1, ".aos: missing\n"), r)
    check("usage errors: 2", run([FITS]).returncode == 2 and run([FITS, f"{T}/nothing", IF]).returncode == 2)


def t_probes(R):
    section("probe a: an interface tree fits itself")
    check("iface/kernel-a01 fits kernel-a01 (its exec is a text file)", fits(f"{IF}/kernel-a01", "kernel-a01") == (0, ""))
    check("iface/kernel-a02 fits kernel-a01 and kernel-a02",
          fits(f"{IF}/kernel-a02", "kernel-a01")[0] == 0 and fits(f"{IF}/kernel-a02", "kernel-a02")[0] == 0)
    r = run([CALL, f"{IF}/kernel-a01/exec", "true"])
    check("... but its exec cannot run: aos-call says 126", r.returncode == 126, r.stderr.strip())
    section("probe b: .aos/ in an interface tree")
    r = ctl(R, "add", "x", f"{IF}/proc-a01")
    check("procs_ctl add x <iface/proc-a01>: 1, refused; roster stays empty",
          r.returncode == 1 and roster(R) == [], r.stderr.strip())
    r = run([CALL, f"{IF}/agent-a01"])
    check("aos-call iface/agent-a01: 126 (its .aos/.meta/call is a text file)", r.returncode == 126, r.stderr.strip())
    r = run([f"{R}/exec", f"{IF}/agent-a01"])
    check("K/exec iface/agent-a01: 126, no cell left", r.returncode == 126 and roster(R) == [], r.stderr.strip())
    section("probe d: what is inside procs/ is not checked")
    mk(f"{T}/fake/exec"), mk(f"{T}/fake/procs_ctl"), mk(f"{T}/fake/procs/junk", "not a proc\n")
    check("exec, procs_ctl as empty files and procs/junk a text file: fits kernel-a02",
          fits(f"{T}/fake", "kernel-a02") == (0, ""))
    section("the a02 -> a01 link carries one file, not the whole of a01")
    shutil.copytree(IF, f"{T}/if2", symlinks=True)
    mk(f"{T}/if2/kernel-a01/new")
    r1, r2 = run([FITS, f"{T}/fake", f"{T}/if2/kernel-a01"]), run([FITS, f"{T}/fake", f"{T}/if2/kernel-a02"])
    check("a01 grows a member 'new': fake no longer fits a01 but still fits a02",
          (r1.returncode, r1.stdout, r2.returncode) == (1, "new: missing\n", 0))


R = f"{T}/R"
k = start_kernel(R)
try:
    t_kernel(R)
    t_plain()
    t_probes(R)
finally:
    k.send_signal(signal.SIGTERM)        # the kernel removes what it placed and its cgroups
    k.wait(timeout=5)
    cleanup()
finish()
