# tests/bench.py: problem 2 cost -- median ms of K/exec true per mode (interleaved rounds), and of the bare mechanism around fork+exec.
import ctypes, os, signal, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *                                           # noqa: E402,F403
sys.path.insert(0, HERE)
import kpids                                                # noqa: E402

libc = ctypes.CDLL(None, use_errno=True)
MODES = ["none", "term", "pdeathsig", "pgroup", "pidns", "cgroup", "cgroup,clone3", "subreaper"]


def exec_cost(rounds=25):
    """{mode: median ms of `R/exec true`}; one root kernel per mode, rounds interleaved so drift hits all alike."""
    ks = {}
    for m in MODES:
        if "cgroup" in m and not CG_OK:
            continue
        K = f"{T}/bench-{m.replace(',', '+')}"
        start_kernel(K, m)
        ks[m] = K
    times = {m: [] for m in ks}
    for _ in range(rounds):
        for m, K in ks.items():
            t0 = time.monotonic()
            r = run([f"{K}/exec", "/bin/true"])
            times[m].append((time.monotonic() - t0) * 1000)
            if r.returncode != 0:
                raise RuntimeError(f"{m}: exec true -> {r.returncode} {r.stderr}")
    return {m: median(v) for m, v in times.items()}


def _write(path, text):
    with open(path, "w") as f:
        f.write(text)


def one(kind, cg):
    """fork, apply one mechanism in the child, exec /bin/true, wait; return ms."""
    t0 = time.monotonic()
    sub = None
    if kind in ("cgroup", "clone3"):
        sub = f"{cg}/aos-bench-{os.getpid()}"
        os.mkdir(sub)
    pid = kpids.fork_into_cgroup(sub) if kind == "clone3" else os.fork()
    if pid == 0:
        try:
            if kind == "pgroup":
                os.setpgid(0, 0)
            elif kind == "pdeathsig":
                libc.prctl(1, signal.SIGKILL, 0, 0, 0)
            elif kind == "cgroup":
                _write(f"{sub}/cgroup.procs", "0")
            elif kind == "pidns":
                uid, gid = os.getuid(), os.getgid()
                os.unshare(0x10000000 | 0x20000000)
                _write("/proc/self/setgroups", "deny")
                _write("/proc/self/uid_map", f"{uid} {uid} 1")
                _write("/proc/self/gid_map", f"{gid} {gid} 1")
                d = os.fork()
                if d == 0:
                    os.execv("/bin/true", ["true"])
                os.waitpid(d, 0)
                os._exit(0)
            os.execv("/bin/true", ["true"])
        finally:
            os._exit(127)
    os.waitpid(pid, 0)
    if sub:
        os.rmdir(sub)
    return (time.monotonic() - t0) * 1000


def mech_cost(n=31):
    """spaced 50 ms apart like real starts: a cgroup move then pays a full RCU grace period each time."""
    cg = own_cgroup() if CG_OK else None
    kinds = ["plain", "pgroup", "pdeathsig", "pidns"] + (["cgroup", "clone3"] if cg else [])
    times = {k: [] for k in kinds}
    for _ in range(n):
        for k in kinds:
            time.sleep(0.05)
            times[k].append(one(k, cg))
    return {k: median(v) for k, v in times.items()}


def shell_unshare(n=21):
    out = {}
    for name, argv in (("sh: true", ["/bin/true"]),
                       ("unshare --user --pid --fork true", ["unshare", "--user", "--pid", "--fork", "/bin/true"]),
                       ("unshare -c --pid --fork --mount-proc true",
                        ["unshare", "--map-current-user", "--pid", "--fork", "--mount-proc", "/bin/true"])):
        ts = []
        for _ in range(n):
            t0 = time.monotonic()
            run(argv)
            ts.append((time.monotonic() - t0) * 1000)
        out[name] = median(ts)
    return out


def main():
    e = exec_cost()
    kill_marked()
    base = e.get("none")
    print("  K/exec /bin/true, median of 25 (ms), and extra vs none:")
    for m, v in e.items():
        print(f"    {m:<10} {v:6.1f}  {v - base:+5.1f}")
    mc = mech_cost()
    print("  bare fork+exec /bin/true with the mechanism, median of 31, 50 ms apart (ms), and extra vs plain:")
    for k, v in mc.items():
        print(f"    {k:<10} {v:6.2f}  {v - mc['plain']:+5.2f}")
    for k, v in shell_unshare().items():
        print(f"    {k:<42} {v:6.1f} ms")
    return e, mc


if __name__ == "__main__":
    try:
        main()
    finally:
        print(f"cleanup: {cleanup()} marked process(es) left after cleanup")
