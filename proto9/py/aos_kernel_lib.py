# aos_kernel_lib: the parts of aos-kernel that keep no state -- proc links, cgroups, obey words, clearing an added kernel.
"""Imported by aos-kernel (same folder); split out to keep each file under 300 lines (user 12-02). Not a program."""
import os, re, signal, subprocess, sys, time
from contextlib import suppress

WORDS = {"stop", "kill", "tree"}
CLEAR_WAIT = 5                                 # seconds an added kernel gets to clear its roster (12-05 seg. 69)


def say(msg):
    print(f"aos-kernel[{os.getpid()}]: {msg}", file=sys.stderr, flush=True)

def live_pid(link):
    """a .aos/proc counts if it leads into a process that is not a zombie: return its PID, else None."""
    try:
        m = re.fullmatch(r"/proc/(\d+)", os.readlink(link))
        with open(f"{link}/stat") as f:
            state = f.read().rsplit(")", 1)[1].split()[0]
    except (OSError, IndexError):
        return None
    return int(m.group(1)) if m and state not in ("Z", "X") else None


def cgroup_of(pid="self"):
    """the cgroup v2 dir a process is in, or None."""
    try:
        with open(f"/proc/{pid}/cgroup") as f:
            return "/sys/fs/cgroup" + next(l[3:].strip() for l in f if l.startswith("0::"))
    except (OSError, StopIteration):
        return None


def my_cgroup():
    """my cgroup v2 dir if I may make cgroups under it and move processes into them; else None."""
    cg = cgroup_of()
    return cg if cg and os.access(cg, os.W_OK) and os.access(f"{cg}/cgroup.procs", os.W_OK) else None


def inside(cg, top):
    return cg == top or cg.startswith(top.rstrip("/") + "/")


def obey_words(words):
    """a list of obey words -> (set, tree cgroup or None), or None if one is not known."""
    got, tree_cg = set(), None
    for w in words:
        if w.startswith("tree=") and len(w) > 5:
            tree_cg, w = w[5:], "tree"
        if w == "none" and len(words) == 1:
            continue
        if w not in WORDS:
            return None
        got.add(w)
    if "tree" in got:
        got.add("kill")                        # tree takes it with the rest
    return got, tree_cg


def write(path, text):
    with open(path, "w") as f:
        f.write(text)


def fence_down(cg):
    """kill what is left in a cgroup and below it, wait until it is empty, remove the dirs deepest first."""
    with suppress(OSError):
        write(f"{cg}/cgroup.kill", "1")
        for _ in range(1000):
            with open(f"{cg}/cgroup.events") as f:
                if "populated 0" in f.read():
                    break
            time.sleep(0.002)
    for d, _, _ in os.walk(cg, topdown=False):
        try:
            os.rmdir(d)
        except OSError as e:
            say(f"cannot remove cgroup {d} ({e.strerror})")


def tree_check(name, path, pid, tree_cg):
    """tree on an added proc: the cgroup it gave, else it must be a kernel. Returns (refusal or None, cgroup, kernel dir)."""
    if tree_cg:
        cg = os.path.realpath(tree_cg)
        his, mine = cgroup_of(pid), cgroup_of()
        if not inside(cg, "/sys/fs/cgroup") or cg == "/sys/fs/cgroup":
            return f"add {name}: refused, {tree_cg} is not a cgroup under /sys/fs/cgroup", None, None
        if not his or not inside(his, cg):
            return f"add {name}: refused, it is not in {tree_cg}", None, None
        if not os.access(f"{cg}/cgroup.kill", os.W_OK):
            return f"add {name}: refused, this kernel cannot kill {tree_cg}", None, None
        if not mine or inside(mine, cg):
            return f"add {name}: refused, this kernel is in {tree_cg} itself", None, None
        return None, cg, None
    if os.path.isdir(f"{path}/procs") and os.access(f"{path}/procs_ctl", os.X_OK):
        return None, None, path
    return f"add {name}: refused, tree needs tree=<its cgroup> unless it is a kernel (procs/ and procs_ctl)", None, None


def clear_then_kill(r):
    """an added kernel with tree: in a grandchild (I do not wait), ask it to kill each on its roster
    (at most CLEAR_WAIT s in all), then kill it. Whatever it would not clear stays."""
    pid = os.fork()
    if pid:
        os.waitpid(pid, 0)                     # the child leaves at once; the grandchild is nobody's to wait for
        return
    try:
        if os.fork():
            os._exit(0)
        os.closerange(3, r["fd"])
        os.closerange(r["fd"] + 1, 1 << 16)
        end = time.monotonic() + CLEAR_WAIT
        with suppress(OSError):
            for n in sorted(os.listdir(f"{r['kdir']}/procs")):
                left = end - time.monotonic()
                if n.startswith(".") or left <= 0:
                    continue
                with suppress(OSError, subprocess.TimeoutExpired):
                    subprocess.run([f"{r['kdir']}/procs_ctl", "kill", n], timeout=left,
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with suppress(OSError):
            signal.pidfd_send_signal(r["fd"], signal.SIGKILL)
    finally:
        os._exit(0)
