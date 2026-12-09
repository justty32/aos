#!/usr/bin/env python3
# tests/real.py: aos-fits against a real kernel from ../kernel-first-1204 (its tests/lib.py is borrowed, nothing there is changed).
import os, signal, subprocess, sys
sys.dont_write_bytecode = True           # no __pycache__, here or in kernel-first-1204/tests
ME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # this prototype's folder (not HERE: lib has its own)
EXP = os.path.dirname(ME)
sys.path.insert(0, f"{EXP}/kernel-first-1204/tests")
from lib import *                        # noqa: E402,F403

FITS, IJ = f"{ME}/aos-fits", f"{ME}/iface.json"
OWN = f"{ME}/iface/procs-a01/.aos/.meta/call"
ALICE = f"{EXP}/agent-first-1204/alice"


def fits(obj, ifc):
    r = run([FITS, obj, ifc])
    return r.returncode, r.stdout


def own(obj):
    r = run([OWN, obj])
    return r.returncode, r.stdout


R = f"{T}/R"
k = start_kernel(R)
try:
    section("a running kernel and its procs, new-style interfaces")
    check("a running kernel fits kernel-a01 and kernel-a02 (by name)", fits(R, "kernel-a01") == fits(R, "kernel-a02") == (0, ""))
    check("... and the same interfaces written as one JSON file each", fits(R, f"{ME}/iface/kernel-a01.json") == fits(R, f"{ME}/iface/kernel-a02.json") == (0, ""))
    check("a root kernel also fits proc-a01", fits(R, "proc-a01") == (0, ""))
    g = bg([f"{R}/exec", f"{SAMPLES}/good-proc"])
    cell = f"{R}/procs/good-proc"
    wait_until(lambda: os.path.exists(f"{cell}/ctl"))
    check("a started proc's folder fits proc-a01", fits(cell, "proc-a01") == (0, ""))
    check("a started proc does not fit kernel-a01", fits(cell, "kernel-a01") == (1, "exec: missing\n"))
    check("... the same answers from JSON: proc-a01 in iface.json, kernel-a01.json",
          fits(cell, f"{IJ}#/proc-a01") == (0, "") and fits(cell, f"{ME}/iface/kernel-a01.json") == (1, "exec: missing\n"))
    A02 = f"{T}/i-proc-a02"                 # a made-up 'proc-a02': .aos/.aos/proc.aif, ctl.aif, state.aif
    os.makedirs(f"{A02}/.aos/.aos")
    for n in [".aos/.aos/proc.aif", "ctl.aif", "state.aif"]:
        open(f"{A02}/{n}", "w").close()
    wait_until(lambda: os.path.exists(f"{cell}/state"))
    r = fits(cell, A02)
    check("a started proc fits a 'proc-a02' (ctl, state + literal .aos/proc; no table name, so no table)", r == (0, ""), r)
    B = f"{T}/i-proc-b"                     # the same without the literal .aos/proc: ctl.aif, state.aif
    os.makedirs(B)
    for n in ["ctl.aif", "state.aif"]:
        open(f"{B}/{n}", "w").close()
    r = fits(cell, B)
    check("... and one with only ctl, state: the live proc's .aos/proc is not a table either", r == (0, ""), r)
    os.makedirs(f"{T}/i-tproc/.aos")
    for n in ["ctl.aif", "state.aif"]:
        open(f"{T}/i-tproc/{n}", "w").close()
    with open(f"{T}/i-tproc/.aos/table", "w") as f:
        f.write("proc\n")
    r = fits(cell, f"{T}/i-tproc")
    check("KNOWN: an author who names the table proc gets the live proc's .aos/proc (/proc/<PID>) as the table",
          r == (1, ".aos/proc/ctl: missing\n.aos/proc/state: missing\n"), r)
    os.makedirs(f"{T}/ws4/.aos")
    os.symlink(cell, f"{T}/ws4/.aos/proc")
    r = fits(f"{T}/ws4", "proc-a01")
    check("KNOWN: a workspace whose .aos/proc links to a live proc's folder fits proc-a01 (the literal place exists)", r == (0, ""), r)
    r = ctl(R, "add", "ws4", f"{T}/ws4")
    check("... but procs_ctl add ws4 <it>: refused (the kernel reads .aos/proc/stat)", r.returncode == 1 and "ws4" not in roster(R), (r.returncode, r.stderr.strip()))
    p = bg([f"{SAMPLES}/self-placed", f"{T}/bob"])
    wait_until(lambda: alive(f"{T}/bob"))
    check("procs_ctl add bob: 0", ctl(R, "add", "bob", f"{T}/bob").returncode == 0)
    check("procs-a01's own check passes on the roster: good-proc (a folder) and bob (a link)",
          roster(R) == ["bob", "good-proc"] and own(f"{R}/procs") == (0, ""), own(f"{R}/procs"))
    os.makedirs(f"{T}/ws/.aos")
    os.symlink(R, f"{T}/ws/.aos/kernel")
    check("a plain folder whose .aos/kernel links to the kernel fits a01 and a02 (one table); its roster passes procs-a01",
          fits(f"{T}/ws", "kernel-a01") == fits(f"{T}/ws", "kernel-a02") == own(f"{T}/ws/.aos/kernel/procs") == (0, ""))
    check("... the same by the JSON interfaces (their table name is kernel too)",
          fits(f"{T}/ws", f"{ME}/iface/kernel-a02.json") == fits(f"{T}/ws", f"{IJ}#/kernel-a02") == (0, ""))
    os.makedirs(f"{T}/ws3/.aos")
    os.symlink(R, f"{T}/ws3/.aos/kernel")
    os.makedirs(f"{T}/i-notab")
    open(f"{T}/i-notab/exec.aif", "w").close()
    r = fits(f"{T}/ws3", f"{T}/i-notab")
    check("an interface with exec and no table name does not look in .aos/kernel", r == (1, "exec: missing\n"), r)
    r = run([f"{T}/ws/.aos/kernel/exec", "/bin/true"])
    check("... and is usable through that path: .aos/kernel/exec /bin/true -> 0", r.returncode == 0, r.stderr.strip())
    os.makedirs(f"{T}/ws2/.aos")
    os.symlink(R, f"{T}/ws2/.aos/kernel-a01")
    r = fits(f"{T}/ws2", "kernel-a01")
    check("a plain folder with only a full-name .aos/kernel-a01 -> the kernel: not a table any more", r == (1, "exec: missing\n"), r)
    ctl(R, "kill", "bob"), ctl(R, "kill", "good-proc")
    g.wait(timeout=5), p.wait(timeout=5)
    r = fits(f"{T}/bob", "proc-a01")
    check("a dead proc's folder no longer fits proc-a01", not alive(f"{T}/bob") and r == (1, ".aos/proc: missing\n"), r)
    z = subprocess.Popen(["true"])
    wait_until(lambda: open(f"/proc/{z.pid}/stat").read().rsplit(")", 1)[1].split()[0] == "Z")
    os.makedirs(f"{T}/zed/.aos")
    os.symlink(f"/proc/{z.pid}", f"{T}/zed/.aos/proc")
    check("a zombie's folder still fits proc-a01 (existence only; still a hole)",
          not alive(f"{T}/zed") and fits(f"{T}/zed", "proc-a01") == (0, ""))
    z.wait()
    check("agent-first's alice fits agent-a01, folder and JSON", fits(ALICE, "agent-a01") == fits(ALICE, f"{IJ}#/agent-a01") == (0, ""))

    section("probes")
    check("the tree iface/kernel-a01 does not fit kernel-a01 any more", fits(f"{ME}/iface/kernel-a01", "kernel-a01") == (1, "exec: missing\n"))
    check("the tree iface/kernel-a02 does not fit kernel-a02", fits(f"{ME}/iface/kernel-a02", "kernel-a02") == (1, "exec: missing\nprocs_ctl: missing\n"))
    check("iface/proc-a01 and its .aos do not fit proc-a01",
          fits(f"{ME}/iface/proc-a01", "proc-a01")[0] == 1 and fits(f"{ME}/iface/proc-a01/.aos", "proc-a01") == (1, ".aos/proc: missing\n"))
    r = ctl(R, "add", "x", f"{ME}/iface/proc-a01")
    check("procs_ctl add x <iface/proc-a01>: 1, refused; roster stays empty", r.returncode == 1 and roster(R) == [], r.stderr.strip())
    r = run([CALL, f"{ME}/iface/agent-a01"])
    check("aos-call iface/agent-a01: 126", r.returncode == 126, r.stderr.strip())
    r = run([CALL, f"{ME}/iface/procs-a01", f"{R}/procs"])
    check("aos-call iface/procs-a01 <the kernel's roster>: the interface is callable, its own check answers 0", r.returncode == 0, r.stdout + r.stderr)
    r = run([CALL, f"{ME}/iface/kernel-a02", R])
    check("aos-call iface/kernel-a02: 126 (that interface carries no check of its own)", r.returncode == 126, r.stderr.strip())
    os.makedirs(f"{T}/fake/procs")
    for n in ["exec", "procs_ctl", "procs/junk"]:
        open(f"{T}/fake/{n}", "w").close()
    check("the fake kernel fits kernel-a02 by layout", fits(f"{T}/fake", "kernel-a02") == (0, ""))
    r = run([CALL, f"{ME}/iface/procs-a01", f"{T}/fake/procs"])
    check("aos-call iface/procs-a01 <its roster>: 1, junk caught", r.returncode == 1 and r.stdout == "junk: .aos: missing\n", r.stdout + r.stderr)
finally:
    k.send_signal(signal.SIGTERM)
    k.wait(timeout=5)
    cleanup()
finish()
