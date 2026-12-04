# tests/t_cwd.py: found by cwd -- aos-here scans the self-placed P folders and reads P/.aos/proc/cwd; nothing extra is kept.
import os, signal
from lib import ALICE, HERE, T, W, bg, check, run, section, start_agent, start_kernel, stop, wait_until

AOS_HERE = os.path.join(HERE, "aos-here")


def here(*args, cwd=W):
    return run([AOS_HERE, *args], cwd=cwd)


def found(cwd=W):
    return here(cwd=cwd).stdout.split()


def t_basic():
    section("found by cwd: one, two, none")
    p, P = start_agent()
    check("aos-here in the agent's cwd prints its P; nothing was written in the cwd", found() == [P] and os.listdir(W) == [])
    r = here("ask", "found by cwd")
    check("aos-here ask: exactly one here, so it is asked", r.returncode == 0 and r.stdout == "answer to: found by cwd\n",
          r.stdout)
    check("aos-here say: prints the id", here("say", "hello").returncode == 0)
    r = here(cwd=T)
    check("another folder: prints nothing, exit 1", r.returncode == 1 and r.stdout == "")
    check("say where nobody is: exit 3", here("say", "x", cwd=T).returncode == 3)
    check("a word that is not say/ask: exit 2 with the usage", here("frob").returncode == 2)
    q, Q = start_agent()
    check("two in the same cwd: two lines", sorted(found()) == sorted([P, Q]), found())
    r = here("ask", "who?")
    check("aos-here ask with two: exit 5, nothing said, both listed on stderr",
          r.returncode == 5 and r.stderr.count("/ask") == 2, r.stderr.strip())
    stop(q)
    check("one stopped politely: its P is gone, one line left, ask goes through",
          not os.path.exists(Q) and found() == [P] and here("ask", "x").returncode == 0)
    os.kill(p.pid, signal.SIGKILL)
    p.wait()
    check("kill -9: its P stays on disk with a .aos/proc that does not lead in", os.path.isdir(P))
    r = here()
    check("aos-here: does not print it, leaves that P alone (it only reads), exit 1",
          r.returncode == 1 and r.stdout == "" and os.path.isdir(P))


def t_paths():
    section("found by cwd: symlinked cwd, subfolder, renamed cwd")
    os.makedirs(f"{T}/real/sub")
    os.symlink(f"{T}/real", f"{T}/link")
    p, P = start_agent(cwd=f"{T}/link")
    check("started in a cwd reached through a symlink: found from the symlink and from the real path",
          found(cwd=f"{T}/link") == [P] and found(cwd=f"{T}/real") == [P])
    check("from a subfolder: the agent in the folder above is not found", found(cwd=f"{T}/real/sub") == [])
    os.rename(f"{T}/real", f"{T}/moved")
    check("the cwd renamed while it runs: found under the new name (it reads the cwd now, keeps no record)",
          found(cwd=f"{T}/moved") == [P], found(cwd=f"{T}/moved"))
    stop(p)


def t_kernel():
    section("found by cwd: one started by a kernel is not (find it in that kernel's procs/)")
    K = f"{T}/K2"
    kp = start_kernel(K)
    g = bg([f"{K}/exec", ALICE])
    wait_until(lambda: os.path.lexists(f"{K}/procs/alice/say"))
    check("K/exec alice in the same cwd: aos-here does not list it", found() == [] and os.path.isdir(f"{K}/procs/alice"))
    check("procs_ctl kill alice: 0", run([f"{K}/procs_ctl", "kill", "alice"]).returncode == 0)
    g.communicate(timeout=5)
    kp.send_signal(signal.SIGTERM)
    kp.wait(timeout=5)


def all_cwd():
    t_basic()
    t_paths()
    t_kernel()
