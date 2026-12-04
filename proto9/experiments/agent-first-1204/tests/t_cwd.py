# tests/t_cwd.py: "kept on the aos side, found by cwd" — records, aos-here, several in one cwd, kill -9, a reused PID, K/exec.
import os, signal, subprocess, sys
from lib import ALICE, HERE, T, W, bg, check, run, section, start_agent, start_kernel, stop, wait_until

AOS_HERE = os.path.join(HERE, "aos-here")
CWD = f"{T}/cwd"                               # next to $AOS_AGENT_RUN = T/run
sys.path.insert(0, os.path.join(HERE, "lib"))
import cwdreg  # noqa: E402


def here(*args, cwd=W, **kw):
    return run([AOS_HERE, *args], cwd=cwd, **kw)


def found(*args, **kw):
    """The P lines aos-here prints."""
    return here(*args, **kw).stdout.split()


def wait_found(n, *args, timeout=5, **kw):
    """The record is written just after say appears; wait for it."""
    return wait_until(lambda: len(found(*args, **kw)) == n, timeout=timeout) is not None


def tree():
    """Files and links under CWD (relative), folders left out."""
    out = []
    for d, ds, fs in os.walk(CWD):
        out += [os.path.relpath(os.path.join(d, x), CWD) for x in fs + [x for x in ds if os.path.islink(f"{d}/{x}")]]
    return sorted(out)


def t_one():
    section("cwd records: one agent (direct call, kept on the aos side)")
    p, P = start_agent()
    check("aos-here in the same cwd prints its P", wait_found(1) and found() == [P], found())
    t = tree()
    k = cwdreg.key(W, "pct")
    check("the record is CWD/<pct-encoded cwd>/<PID>@<START> -> P, plus .path; nothing in the work area",
          len(t) == 2 and t[0] == f"{k}/.path" and t[1].startswith(f"{k}/{p.pid}@")
          and os.readlink(f"{CWD}/{t[1]}") == P and os.listdir(W) == [], t)
    d = f"{CWD}/{k}"
    check(".path holds the cwd as text", open(f"{d}/.path").read() == W + "\n")
    r = here("-l")
    f = r.stdout.strip().split("\t")
    check("-l: P, PID, name, stage, cwd now", f[1:] == [str(p.pid), "alice", "idle", W], f)
    r = here("ask", "found by cwd")
    check("aos-here ask: only one here, so it is asked", r.returncode == 0 and r.stdout == "answer to: found by cwd\n",
          r.stdout)
    r = here("say", "hello")
    check("aos-here say: prints the id", r.returncode == 0 and "-" in r.stdout)
    r = here("-C", T)
    check("another folder (-C): none, exit 1", r.returncode == 1 and r.stdout == "")
    r = here("-C", T, "say", "x")
    check("say where nobody is: exit 3", r.returncode == 3, r.stderr.strip())
    stop(p)
    check("polite end: the record and the now empty key folder are gone", tree() == [] and os.listdir(CWD) == [],
          tree())


def t_many():
    section("cwd records: two and three in the same cwd")
    ps = [start_agent() for _ in range(3)]
    check("three in one cwd: three lines, oldest first",
          wait_found(3) and found() == [P for _, P in ps], found())
    r = here("say", "who?")
    check("aos-here say with three: exit 5, nothing said, all three listed on stderr",
          r.returncode == 5 and r.stderr.count("/say") == 3, r.stderr.splitlines()[0])
    stop(ps[2][0])
    check("two left: two lines", found() == [ps[0][1], ps[1][1]], found())
    r = here("ask", "x")
    check("still more than one: exit 5", r.returncode == 5)
    stop(ps[1][0])
    r = here("ask", "now only one")
    check("one left: aos-here ask goes to it", r.returncode == 0 and found() == [ps[0][1]], r.stdout.strip())
    stop(ps[0][0])


def t_dead():
    section("cwd records: kill -9 leaves a record; a reused PID")
    p, P = start_agent()
    wait_found(1)
    os.kill(p.pid, signal.SIGKILL)
    p.wait()
    left = [x for x in tree() if "@" in x]
    check("SIGKILL: the record is still on disk (nobody to remove it)", len(left) == 1, left)
    r = here()
    check("aos-here: not printed (P/.aos/proc does not walk in), removed, exit 1",
          r.returncode == 1 and r.stdout == "" and "removed 1 dead" in r.stderr and tree() == [],
          r.stderr.strip())
    check("the self-placed P of the killed one stays (as before; aos-here does not touch it)", os.path.isdir(P))
    # A reused PID, made by hand: a record for a PID that now belongs to some other process (a sleep).
    s = bg(["sleep", "30"])
    fakeP = f"{T}/fakeP"
    os.makedirs(f"{fakeP}/.aos")
    os.symlink(f"/proc/{s.pid}", f"{fakeP}/.aos/proc")
    d = os.path.join(CWD, cwdreg.key(W, "pct"))
    os.makedirs(d)
    rec = f"{d}/{s.pid}@1"                     # START 1: what the dead one had, not the sleep's
    os.symlink(fakeP, rec)
    no_start = cwdreg.alive(rec, check_start=False)[0]
    with_start = cwdreg.alive(rec)[0]
    check("reused PID: without the START check the stale record looks alive; with it, dead",
          no_start and not with_start, (no_start, with_start))
    check("aos-here (with START check) does not print it and removes it", found() == [] and tree() == [], tree())
    s.kill()
    s.wait()


def t_kernel_rec():
    section("cwd records and K/exec: --cwd-rec=self (default) vs all")
    K = f"{T}/K2"
    kp = start_kernel(K)
    cell = f"{K}/procs/alice"
    g = bg([f"{K}/exec", ALICE])
    wait_until(lambda: os.path.lexists(f"{cell}/say"))
    check("K/exec alice (cwd-rec=self): no record, aos-here finds nothing",
          not wait_found(1, timeout=0.5) and tree() == [])
    with open(f"{K}/procs_ctl", "w") as f:
        f.write("kill alice\n")
    g.communicate(timeout=5)
    g = bg([f"{K}/exec", ALICE, "--cwd-rec=all"])
    check("K/exec alice --cwd-rec=all: recorded under the caller's cwd; aos-here prints the kernel slot",
          wait_found(1) and found() == [cell], found())
    r = here("ask", "via the slot")
    check("aos-here ask reaches it", r.stdout == "answer to: via the slot\n", r.stdout)
    with open(f"{K}/procs_ctl", "w") as f:
        f.write("kill alice\n")
    g.communicate(timeout=5)
    r = here()
    check("after procs_ctl kill: the record is left, aos-here sees the slot gone, removes it",
          r.stdout == "" and "removed 1 dead" in r.stderr and tree() == [], r.stderr.strip())
    p, P = start_agent("--cwd-rec=off")
    check("--cwd-rec=off: no record", not wait_found(1, timeout=0.5) and tree() == [])
    stop(p)
    kp.send_signal(signal.SIGTERM)
    try:
        kp.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass


def all_cwd():
    t_one()
    t_many()
    t_dead()
    t_kernel_rec()
