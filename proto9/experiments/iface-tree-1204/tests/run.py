#!/usr/bin/env python3
# tests/run.py: starts a real kernel from ../kernel-first-1204 and checks aos-fits (folder and Lua-table carriers) against it, its procs, plain folders, Lua objects and the probes.
import os, signal, subprocess, sys
sys.dont_write_bytecode = True           # no __pycache__, here or in kernel-first-1204/tests
ME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # not HERE: lib has its own
sys.path.insert(0, os.path.join(os.path.dirname(ME), "kernel-first-1204", "tests"))
from lib import *                        # noqa: E402,F403  (kernel-first's helpers: T, start_kernel, check, cleanup...)

FITS = os.path.join(ME, "aos-fits")
IF, IFL, OBJ = f"{ME}/iface", f"{ME}/iface.lua", f"{ME}/tests/objects.lua"
NAMES = ["kernel-a01", "kernel-a02", "proc-a01", "agent-a01"]
ALICE = os.path.join(os.path.dirname(ME), "agent-first-1204", "alice")


def fits(obj, ifc):
    """obj, ifc: paths; a bare interface name means iface/<name>."""
    r = run([FITS, obj, ifc if "/" in ifc else f"{IF}/{ifc}"])
    return r.returncode, r.stdout + r.stderr


def mk(path, text=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def same(obj):
    """the folder interfaces and the Lua-table interfaces give the same answers for obj."""
    diff = [(n, fits(obj, f"{IF}/{n}"), fits(obj, f"{IFL}/{n}")) for n in NAMES]
    diff = [d for d in diff if d[1] != d[2]]
    check(f"same answers from iface/ and iface.lua: {obj.replace(T, '$T').replace(ME + '/', '')}", not diff, diff)


def t_kernel(R):
    section("a running kernel, its procs, a dead and a zombie proc")
    check("a running kernel fits kernel-a01 and kernel-a02", fits(R, "kernel-a01") == fits(R, "kernel-a02") == (0, ""))
    check("cross-carrier: the running kernel fits the Lua-table kernel-a02", fits(R, f"{IFL}/kernel-a02") == (0, ""))
    check("a root kernel also fits proc-a01 (it places its own .aos/proc)", fits(R, "proc-a01") == (0, ""))
    g = bg([f"{R}/exec", f"{SAMPLES}/good-proc"])
    cell = f"{R}/procs/good-proc"
    wait_until(lambda: os.path.exists(f"{cell}/ctl"))
    check("a started proc's folder fits proc-a01", fits(cell, "proc-a01") == (0, ""))
    check("a started proc does not fit kernel-a01", fits(cell, "kernel-a01") == (1, "exec: missing\n"))
    p = bg([f"{SAMPLES}/self-placed", f"{T}/bob"])
    wait_until(lambda: alive(f"{T}/bob"))
    check("procs_ctl add bob: 0", ctl(R, "add", "bob", f"{T}/bob").returncode == 0)
    check("with good-proc (a folder) and bob (a link) in procs/, the kernel fits kernel-a02 (each follows links)",
          roster(R) == ["bob", "good-proc"] and fits(R, "kernel-a02") == (0, ""))
    for x in [R, cell]:
        same(x)
    ctl(R, "kill", "bob"), ctl(R, "kill", "good-proc")
    g.wait(timeout=5), p.wait(timeout=5)
    r = fits(f"{T}/bob", "proc-a01")
    check("a dead proc's folder (broken .aos/proc) no longer fits proc-a01",
          not alive(f"{T}/bob") and r == (1, ".aos/proc: missing\n"), r)
    same(f"{T}/bob")
    z = subprocess.Popen(["true"])       # never waited for until below: a zombie
    wait_until(lambda: open(f"/proc/{z.pid}/stat").read().rsplit(")", 1)[1].split()[0] == "Z")
    os.makedirs(f"{T}/zed/.aos")
    os.symlink(f"/proc/{z.pid}", f"{T}/zed/.aos/proc")
    check("a zombie's folder still fits proc-a01 (existence only; the kernel would refuse it)",
          not alive(f"{T}/zed") and fits(f"{T}/zed", "proc-a01") == (0, ""))
    z.wait()
    check("agent-first's alice fits agent-a01, folder and Lua", fits(ALICE, "agent-a01") == fits(ALICE, f"{IFL}/agent-a01") == (0, ""))


def t_plain():
    section("plain folders and files")
    os.makedirs(f"{T}/empty")
    check("an empty folder fits none", all(fits(f"{T}/empty", n)[0] == 1 for n in NAMES))
    mk(f"{T}/only-exec/exec")
    check("a folder with only exec fits kernel-a01", fits(f"{T}/only-exec", "kernel-a01") == (0, ""))
    r = fits(f"{T}/only-exec", "kernel-a02")
    check("... but not kernel-a02, one line per missing member", r == (1, "procs: missing\nprocs_ctl: missing\n"), r)
    os.makedirs(f"{T}/exec-dir/exec")
    check("exec as a folder fits too: no kind check any more", fits(f"{T}/exec-dir", "kernel-a01") == (0, ""))
    r = fits(f"{T}/empty", "agent-a01")
    check("a missing .aos is reported once, not each member under it", r == (1, ".aos: missing\n"), r)
    mk(f"{T}/fake/exec"), mk(f"{T}/fake/procs_ctl"), mk(f"{T}/fake/procs/junk", "not a proc\n")
    r = fits(f"{T}/fake", "kernel-a02")
    check("each: procs/junk (a text file) in a fake kernel is caught", r == (1, "procs/junk/.aos: missing\n"), r)
    mk(f"{T}/a-file", "just text\n")
    check("an interface that is a single file demands nothing: anything fits it",
          fits(f"{T}/empty", f"{T}/a-file") == (0, ""))
    check("a single file as the object: kernel-a01 says exec: missing",
          fits(f"{T}/a-file", "kernel-a01") == (1, "exec: missing\n"))
    for x in ["empty", "only-exec", "exec-dir", "fake", "a-file"]:
        same(f"{T}/{x}")
    check("usage errors: 2", run([FITS]).returncode == 2 and run([FITS, f"{T}/nothing", IF]).returncode == 2)


def t_lua():
    section("Lua-table objects against the folder interfaces (cross-carrier)")
    check("a Lua kernel table fits iface/kernel-a01 and iface/kernel-a02",
          fits(f"{OBJ}/kernel", "kernel-a01") == fits(f"{OBJ}/kernel", "kernel-a02") == (0, ""))
    r = fits(f"{OBJ}/bad-kernel", "kernel-a02")
    check("each catches procs.junk (a string) in a Lua kernel", r == (1, "procs/junk/.aos: missing\n"), r)
    check("a Lua table whose metatable holds proc fits iface/proc-a01", fits(f"{OBJ}/proc", "proc-a01") == (0, ""))
    for x in ["kernel", "bad-kernel", "proc", "dot-aos-key", "list"]:
        same(f"{OBJ}/{x}")


def t_probes(R):
    section("probe: interface trees against themselves")
    check("iface/kernel-a01 fits kernel-a01 (layout cannot prove behaviour)", fits(f"{IF}/kernel-a01", "kernel-a01") == (0, ""))
    r = fits(f"{IF}/kernel-a02", "kernel-a02")
    check("iface/kernel-a02 does not fit itself: its needs asks for exec, which only a01's tree has", r == (1, "exec: missing\n"), r)
    r = fits(f"{IF}/proc-a01", "proc-a01")
    check("iface/proc-a01 no longer looks like a proc", r == (1, ".aos/proc: missing\n"), r)
    check("... but its own escape area iface/proc-a01/.aos does fit proc-a01 (one level down)",
          fits(f"{IF}/proc-a01/.aos", "proc-a01") == (0, ""))
    for n in NAMES:
        same(f"{IF}/{n}")
    section("probe: kernel and aos-call on interface folders")
    r = ctl(R, "add", "x", f"{IF}/proc-a01")
    check("procs_ctl add x <iface/proc-a01>: 1, refused; roster stays empty", r.returncode == 1 and roster(R) == [], r.stderr.strip())
    r = run([CALL, f"{IF}/agent-a01"])
    check("aos-call iface/agent-a01: 126, a folder without .aos/.meta/call", r.returncode == 126, r.stderr.strip())
    r = run([f"{R}/exec", f"{IF}/agent-a01"])
    check("K/exec iface/agent-a01: 126, no cell left", r.returncode == 126 and roster(R) == [], r.stderr.strip())
    section("probe: Lua keys")
    r = fits(f"{OBJ}/dot-aos-key", "proc-a01")
    check("a table with a key named .aos (no metatable) does not fit proc-a01: '.aos: missing'", r == (1, ".aos: missing\n"), r)
    mk(f"{T}/p/.aos/proc")
    check("an interface table with a key .aos is a second way to say the literal: a folder with .aos/proc fits it",
          fits(f"{T}/p", f"{OBJ}/dot-aos-iface") == (0, ""))
    r = fits(f"{OBJ}/proc", f"{OBJ}/dot-aos-iface")
    check("... while the Lua proc (metatable) does not", r == (1, ".aos: missing\n"), r)
    mk(f"{T}/one/1"), mk(f"{T}/if-one/1")
    r1, r2 = fits(f"{OBJ}/list", f"{T}/if-one"), fits(f"{T}/one", f"{OBJ}/list")
    check("number keys: Lua {'first','second'} has no member '1' for a folder interface; as an interface it asks a folder for 1 and 2",
          (r1, r2) == ((1, "1: missing\n"), (1, "2: missing\n")), (r1, r2))
    section("probe: needs loops")
    r = fits(f"{T}/one", f"{OBJ}/loop")
    check("Lua a needs b needs a: stopped by the depth guard", r == (1, "./: too deep (a needs/each loop?)\n"), r)
    shutil.copytree(IF, f"{T}/if2", symlinks=True)
    os.makedirs(f"{T}/if2/kernel-a01/.aos/needs")
    os.symlink("../../../kernel-a02", f"{T}/if2/kernel-a01/.aos/needs/kernel-a02")
    r = fits(R, f"{T}/if2/kernel-a02")
    check("folder a01 <-> a02 loop: even the running kernel gets 'too deep' (a false no)",
          r[0] == 1 and set(r[1].splitlines()) == {f"{x}: too deep (a needs/each loop?)" for x in ["./", "procs/", "procs_ctl/"]}, r)
    section("needs carries the whole of a01")
    mk(f"{T}/if2/kernel-a01/new")
    os.remove(f"{T}/if2/kernel-a01/.aos/needs/kernel-a02")
    r1, r2 = fits(f"{T}/only-exec", f"{T}/if2/kernel-a01"), fits(R, f"{T}/if2/kernel-a02")
    check("a01 grows a member 'new': a kernel no longer fits a02 either", (r1, r2) == ((1, "new: missing\n"), (1, "new: missing\n")), (r1, r2))


R = f"{T}/R"
k = start_kernel(R)
try:
    t_kernel(R)
    t_plain()
    t_lua()
    t_probes(R)
finally:
    k.send_signal(signal.SIGTERM)        # the kernel removes what it placed and its cgroups
    k.wait(timeout=5)
    cleanup()
finish()
